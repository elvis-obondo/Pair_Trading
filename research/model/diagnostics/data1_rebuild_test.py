"""HL-DATA1 PART C: hide-and-rebuild test of a synthetic mid built from fills only. Brief: docs/prompts/HL_DATA1_HOLES_AND_SYNTHETIC.md (Part C). DIAGNOSTIC: builds nothing in the dataset, changes no saved
file. The vault label file is never opened; vault_loader is never imported. No uncertainty intervals (user, 2026-11-25). Describes; the user decides whether the synthetic mid is good enough, and where.
The S3 pull needs the user's own yes in the builder's chat (given 2026-11-26: "yes for all AWS data downloads that HL-DATA1 needs (Parts B and C)") and the checker's review of this code first.

MODES   `--select-only`  local only: picks the 6 days, prints the download size and cost, stops before the first S3 request.
        (no flag)        pulls the node fills of the 6 days (skips a day whose reduced file already exists), runs the receipt and the test.

SAMPLE DAYS (rule fixed before any result; uses G8 completeness only, never a synthetic result)
  A day is COMPLETE if it has a G8 slim file, its share of in-scope coin-minutes WITHOUT a good G8 row (mid > 0, not crossed; in scope = the coin's first..last bar in the build2 1-minute cache, as Part A)
  is <= (the median of that share over the window's G8 days) + MAX_ABOVE (1.0 percentage point), and the saved listing has all 24 hourly node_fills_by_block files of the day and hour 0 of the next day.
  Why relative: the first draft used a flat 1% and left only 4 test-month days, because the test months carry a steady 2-5% of coin-minutes with no good G8 row on ordinary days (median 3.06%), while
  2025-07..11 ordinary days sit near 0%. The hole days stand out in both (W1 up to 58.6%, W3 up to 48.8%). This choice was made from the missing-share distribution only, before any fills were read.
  Three windows, the brief's: W1 2025-10 and 2025-11 (days outside the holes), W2 2025-07-28 .. 2025-09-30 (by-block format only; 07-27 has both formats), W3 test months (from the first test block start
  to 2026-07-11). In each window the complete days, sorted by date, give n days; the sample is the days at positions int(n/3) and int(2n/3) (0-based). 2 + 2 + 2 = 6 days. All coins in the cache on those days.

FILLS   s3://hl-mainnet-node-data/node_fills_by_block/hourly/{day}/{h}.lz4 (requester pays, ap-northeast-1): day D hours 0..23 and (D+1) hour 0, read as build2_fills.py reads them (same perp-name filter, same
  hour-boundary assertion, only fills with time in [D, D+1) kept). A trade = the fills sharing a tid; only trades with exactly ONE taker fill (crossed) and a taker dir in ONBOOK are used (build2's rule).
  Assumption: a tid never straddles two hourly files (a trade is inside one block); the receipt R1 below would show it if not. No raw file is stored: each file is streamed (aws s3 cp - | lz4 -dc) and reduced to its
  taker on-book fills; the reduced per-day file goes to research/model/logs/data1/fills_{day}.parquet (data, never committed).
RECEIPT R1 the reduced fills, rebuilt into 1-minute open / close / volume per (coin, minute), must equal the build2 1-minute cache bar of that minute (coin in the cache, bar volume > 0). The run stops before the
  test if fewer than 99% of coin-minutes match on any of open, close, volume.

SYNTHETIC MID (the brief, with the alignment below)
  Buy-initiated = on-book taker fill with side B (it prints at the ask); sell-initiated = taker fill with side A (it prints at the bid). For a stamp minute s and a look-back L in {1, 5} minutes:
  ask_hat = price of the LAST buy-initiated fill with time in [s - L min, s), bid_hat = price of the last sell-initiated fill in the same window ("last" = latest time, ties by execution order). Defined only when both exist.
  mid_hat = (ask_hat + bid_hat) / 2. half-spread_hat (bp of mid_hat) = max(ask_hat - bid_hat, 0) / 2 / mid_hat * 1e4; the number of stamps where the floor applied is printed.
  ALIGNMENT  The G8 slim row (coin, minute s) is the book snapshot with the minimum exchange time inside minute s, i.e. the book at the START of minute s (build8_l2.py docstring). The brief's window "ending at the
  minute's end" is therefore the window ending at the start of the NEXT G8 stamp: the synthetic value for stamp s uses fills before the start of minute s, and is compared with G8 row s. Using fills of minute s itself
  against that snapshot would look forward (a few seconds to a minute) and flatter the result. Fills between the start of minute s and the snapshot are not used; G8 slim keeps no snapshot offset, so that gap is not measured.
  STAMPS     minutes 00:05 .. 23:59 of each sample day (1,435), the same for both L, so that a 5-minute look-back never needs the previous day.
  UNIT       one coin-minute = one coin at one stamp. Population = in-scope coin-minutes WITH a good G8 row (the only ones where an error can be computed).
  COVERAGE   share of the population with a synthetic value. ERRORS over the coin-minutes with both a synthetic value and a G8 row: mid error = |mid_hat / mid_G8 - 1| * 1e4 (bp of the mid);
             half-spread error = |half-spread_hat - spread_bp_G8 / 2| (bp). Median and 90th percentile. Tiers: the COSTS1 test-period tier mapping as Part A (a grouping label, not point-in-time).
  PRINTS     overall by L and by liquidity tier and L (planner, 2026-11-26: no by-day or by-window split); per day the receipt R1 and counts.
"""
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE, os.path.join(os.path.dirname(MODEL), "hyperliquid")]
import size1_dislocation as S1D  # noqa: E402  (log, sha, T = logs/profit1/)
import harness as H  # noqa: E402
from build2_fills import ONBOOK, HOUR_MS, category, loads  # noqa: E402

log, sha = S1D.log, S1D.sha
T = S1D.T
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
C1 = os.path.join(MODEL, "logs", "costs1") + os.sep
RAW = os.path.join(MODEL, "logs", "data1") + os.sep
LISTING = os.path.join(os.path.dirname(MODEL), "hyperliquid", "logs", "build2_listing.txt")
BUCKET, REGION = "hl-mainnet-node-data", "ap-northeast-1"
FMT = {"old": "node_fills/hourly", "block": "node_fills_by_block/hourly"}
D0, D1 = pd.Timestamp("2025-05-25", tz="UTC"), pd.Timestamp("2026-07-11", tz="UTC")
MAX_ABOVE = 0.01
LOOKBACKS = (1, 5)
FIRST_STAMP = 5                      # minute of the day
R1_GATE = 0.99
TIERS = ["most liquid third", "middle third", "least liquid third", "no tier"]
USD_PER_GB = (0.09, 0.114)           # assumed AWS data transfer out to the internet, low and high per GB (printed as a range; no AWS price lookup is made)


def emin(day):
    return int(pd.Timestamp(day, tz="UTC").value // 60_000_000_000)


def listing_files():
    """(fmt, day, hour) -> bytes for every hourly node-fills file in the saved listing (no S3 request); fmt "block" = node_fills_by_block/hourly, "old" = node_fills/hourly."""
    out = {}
    for l in open(LISTING):
        p = l.split()
        if len(p) < 4:
            continue
        k = p[3].split("/")
        if k[0] in ("node_fills_by_block", "node_fills"):
            out[("block" if k[0] == "node_fills_by_block" else "old", k[2], int(k[3].split(".")[0]))] = int(p[2])
    return out


def listing_sizes():
    """(day, hour) -> bytes for node_fills_by_block, from the saved listing (no S3 request)."""
    return {(d, h): n for (f, d, h), n in listing_files().items() if f == "block"}


def load_scope():
    files = sorted(f for f in os.listdir(T + "build2_1m_cache") if f.endswith("-1m.feather"))
    coins, lo, hi = [], [], []
    for f in files:
        d = pd.read_feather(T + "build2_1m_cache/" + f, columns=["date"])
        m = d["date"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[m]").astype(np.int64)
        coins.append(f[:-len("-1m.feather")]); lo.append(int(m.min())); hi.append(int(m.max()))
    return coins, np.array(lo), np.array(hi)


def g8_day(day, cid):
    """(mid, spread_bp, good) arrays [coin, 1440] for the day; good = mid > 0, not crossed, spread finite."""
    base = emin(day)
    n = len(cid)
    mid = np.full((n, 1440), np.nan); sp = np.full((n, 1440), np.nan); good = np.zeros((n, 1440), bool)
    d = pq.read_table(S2 + f"g8_slim/{day}.parquet", columns=["coin", "minute", "mid", "spread_bp", "crossed"]).to_pandas()
    c = d["coin"].map(cid)
    q = d["minute"].to_numpy().astype(np.int64) - base
    ok = c.notna().to_numpy() & (q >= 0) & (q < 1440)
    c = c.to_numpy()[ok].astype(np.int64); q = q[ok]
    m = d["mid"].to_numpy(float)[ok]; s = d["spread_bp"].to_numpy(float)[ok]; x = d["crossed"].to_numpy()[ok]
    g = (m > 0) & (x == 0) & np.isfinite(s)
    mid[c, q] = m; sp[c, q] = s; good[c, q] = g
    return mid, sp, good


def select_days(coins, lo, hi, sizes):
    cid = {c: i for i, c in enumerate(coins)}
    g8days = sorted(f[:8] for f in os.listdir(S2 + "g8_slim") if f.endswith(".parquet"))
    test0 = H.TEST_BLOCK_STARTS[1].strftime("%Y%m%d")
    windows = [("W1 2025-10/11", "20251001", "20251130"), ("W2 2025-07..09", "20250728", "20250930"), ("W3 test months", test0, "20260711")]
    chosen = []
    for name, a, b in windows:
        cand = [d for d in g8days if a <= d <= b]
        ok_days, shares = [], []
        for d in cand:
            nxt = (pd.Timestamp(d) + pd.Timedelta(days=1)).strftime("%Y%m%d")
            if not (all((d, h) in sizes for h in range(24)) and (nxt, 0) in sizes):
                continue
            _, _, good = g8_day(d, cid)
            base = emin(d)
            scope = (base + np.arange(1440))[None, :]
            ins = (scope >= lo[:, None]) & (scope <= hi[:, None])
            share = 1.0 - float((good & ins).sum()) / float(ins.sum())
            shares.append(share)
            ok_days.append(d)
        cut = float(np.median(shares)) + MAX_ABOVE
        elig = [d for d, sh in zip(ok_days, shares) if sh <= cut]
        n = len(elig)
        pick = [elig[int(n / 3)], elig[int(2 * n / 3)]]
        log(f"[DATA1C] {name}: G8 days {len(cand)}, with the node-fills files {len(shares)}, complete (missing share <= window median + {MAX_ABOVE:.0%} = {cut:.2%}) {n}; missing share of the days with files: "
            f"min {min(shares):.2%}, median {np.median(shares):.2%}, max {max(shares):.2%}; picks (positions int(n/3), int(2n/3)): {pick[0]}, {pick[1]}")
        chosen += [(name, d) for d in pick]
    return chosen


def day_files(day):
    nxt = (pd.Timestamp(day) + pd.Timedelta(days=1)).strftime("%Y%m%d")
    return [(day, h) for h in range(24)] + [(nxt, 0)]


def reduce_hour(dd, h, t_lo, t_hi, wid, seq, stats, fmts=("block",), keep_dir=None):
    """Stream one hour of node fills and reduce it to its taker on-book fills with exactly one taker per tid and time in [t_lo, t_hi) ms; returns (frame, seq). Shared by Part C and HL-FILL1.
    fmts: the source formats to read for this (day, hour): "block" = node_fills_by_block (one block per line), "old" = node_fills (one [wallet, fill] per line), as build2_fills. With both, one fill is kept per
    (tid, wallet), the by-block copy first, as build2_fills does; the number of copies removed is added to stats["dup_tid_wallet"].
    keep_dir (HL-FILL1): if given, the raw .lz4 file is kept at keep_dir/{fmt}/{day}/{hour}.lz4 (downloaded once, then read locally), so a later run needs no S3 request for it. Data, never committed."""
    fh = int((pd.Timestamp(dd, tz="UTC") + pd.Timedelta(hours=h)).value // 10**6)
    tid, cr, co, px, sz, sd, tm, dr, wl, sq, fb = [], [], [], [], [], [], [], [], [], [], []
    for fmt in fmts:
        if keep_dir:
            path = os.path.join(keep_dir, fmt, dd, f"{h}.lz4")
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                subprocess.run(["aws", "s3", "cp", f"s3://{BUCKET}/{FMT[fmt]}/{dd}/{h}.lz4", path + ".part", "--request-payer", "requester", "--region", REGION, "--only-show-errors"], check=True)
                os.replace(path + ".part", path)
            cmd = f"lz4 -dc '{path}'"
        else:
            cmd = f"aws s3 cp s3://{BUCKET}/{FMT[fmt]}/{dd}/{h}.lz4 - --request-payer requester --region {REGION} --only-show-errors | lz4 -dc"
        p = subprocess.Popen(["bash", "-o", "pipefail", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for line in p.stdout:
            o = loads(line)
            for w, f in (o["events"] if fmt == "block" else (o,)):
                stats["fills_read"] += 1
                t = f["time"]
                off = t - fh
                if off < 0:
                    stats["max_early_ms"] = max(stats["max_early_ms"], -off)
                elif off >= HOUR_MS:
                    stats["max_late_ms"] = max(stats["max_late_ms"], off - HOUR_MS + 1)
                if not (-HOUR_MS <= off < HOUR_MS):
                    raise SystemExit(f"[ABORT] fill time {t} outside [hour-1h, hour+1h) of {fmt}/{dd}/{h}")
                if t < t_lo or t >= t_hi:
                    continue
                c = f["coin"]
                if category(c) != "perp":
                    continue
                tid.append(f["tid"]); cr.append(bool(f["crossed"])); co.append(c); px.append(float(f["px"])); sz.append(float(f["sz"]))
                sd.append(f["side"] == "B"); tm.append(t); dr.append(f["dir"]); wl.append(wid.setdefault(w, len(wid))); sq.append(seq); fb.append(fmt == "block"); seq += 1
        rc = p.wait()
        if rc != 0:
            raise SystemExit(f"[ABORT] read of {fmt}/{dd}/{h} failed rc={rc} {p.stderr.read()[:300]}")
    F = pd.DataFrame({"tid": np.asarray(tid, np.int64), "crossed": np.asarray(cr, bool), "coin": co, "px": np.asarray(px), "sz": np.asarray(sz),
                      "buy": np.asarray(sd, bool), "time": np.asarray(tm, np.int64), "dir": dr, "wallet": np.asarray(wl, np.int64), "seq": np.asarray(sq, np.int64), "fmt_block": np.asarray(fb, bool)})
    if len(fmts) > 1:
        F = F.sort_values("fmt_block", ascending=False, kind="stable")
    dup = F.duplicated(["tid", "wallet"], keep="first")
    stats["dup_tid_wallet"] += int(dup.sum())
    if len(fmts) > 1:
        F = F[~dup]
    stats["perp_kept_in_day"] += len(F)
    tk = F.groupby("tid").crossed.sum()
    bad = tk.index[tk != 1]
    stats["bad_tids"] += len(bad)
    K = F[F.crossed & ~F.tid.isin(bad) & F.dir.isin(ONBOOK)][["coin", "time", "px", "sz", "buy", "seq"]]
    K = K.assign(coin=K.coin.astype("category"))
    return K, seq


def new_stats():
    return {"fills_read": 0, "perp_kept_in_day": 0, "bad_tids": 0, "max_early_ms": 0, "max_late_ms": 0, "dup_tid_wallet": 0}


def pull_day(day):
    """Stream the day's files and reduce to taker on-book fills with exactly one taker per tid."""
    d0ms = int(pd.Timestamp(day, tz="UTC").value // 10**6)
    d1ms = d0ms + 24 * HOUR_MS
    parts, seq, wid = [], 0, {}
    stats = new_stats()
    t0 = time.time()
    for dd, h in day_files(day):
        K, seq = reduce_hour(dd, h, d0ms, d1ms, wid, seq, stats)
        parts.append(K)
    R = pd.concat(parts, ignore_index=True)
    R["coin"] = R["coin"].astype(str)
    R = R.sort_values(["time", "seq"], kind="stable").reset_index(drop=True)
    stats["taker_onbook_fills"] = int(len(R)); stats["seconds"] = round(time.time() - t0, 1)
    os.makedirs(RAW, exist_ok=True)
    R.to_parquet(RAW + f"fills_{day}.parquet", index=False)
    return R, stats


def receipt_r1(day, R, coins, hours_ok=None, tag="DATA1C", detail=False):
    """Rebuilt 1-minute open / close / volume against the build2 1-minute cache (bar volume > 0). hours_ok (HL-FILL1): only the hours of the day in this set are compared, on both sides."""
    base = emin(day)
    R = R[R.coin.isin(set(coins))].assign(minute=lambda x: x.time // 60_000 - base)
    if hours_ok is not None:
        R = R[(R.minute // 60).isin(hours_ok)]
    R = R.sort_values(["coin", "time", "seq"], kind="stable")
    g = R.groupby(["coin", "minute"])
    mine = pd.DataFrame({"open": g.px.first(), "close": g.px.last(), "volume": g.sz.sum()}).reset_index()
    cache = []
    for c in coins:
        d = pd.read_feather(T + f"build2_1m_cache/{c}-1m.feather", columns=["date", "open", "close", "volume"])
        m = d["date"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[m]").astype(np.int64) - base
        s = (m >= 0) & (m < 1440) & (d["volume"].to_numpy(float) > 0)
        if hours_ok is not None:
            s &= np.isin(m // 60, list(hours_ok))
        cache.append(pd.DataFrame({"coin": c, "minute": m[s], "c_open": d["open"].to_numpy(float)[s], "c_close": d["close"].to_numpy(float)[s], "c_volume": d["volume"].to_numpy(float)[s]}))
    cache = pd.concat(cache, ignore_index=True)
    mm = mine.merge(cache, on=["coin", "minute"], how="outer", indicator=True)
    both = mm[mm._merge == "both"]
    only_mine, only_cache = int((mm._merge == "left_only").sum()), int((mm._merge == "right_only").sum())
    ok_o = float((np.abs(both.open / both.c_open - 1) <= 1e-9).mean())
    ok_c = float((np.abs(both.close / both.c_close - 1) <= 1e-9).mean())
    ok_v = float((np.abs(both.volume / both.c_volume - 1) <= 1e-6).mean())
    share_both_mine = len(both) / max(len(mine), 1)
    share_both_cache = len(both) / max(len(cache), 1)
    log(f"[{tag}] R1 {day}: rebuilt coin-minutes {len(mine):,}, cache bars with volume > 0 {len(cache):,}, in both {len(both):,} ({share_both_mine:.4%} of rebuilt, {share_both_cache:.4%} of cache); "
        f"only rebuilt {only_mine:,}, only cache {only_cache:,}; in both: open equal {ok_o:.4%}, close equal {ok_c:.4%}, volume equal {ok_v:.4%}")
    if detail:
        return {"open": ok_o, "close": ok_c, "volume": ok_v, "share_mine": share_both_mine, "share_cache": share_both_cache}
    return min(ok_o, ok_c, ok_v, share_both_mine, share_both_cache)


def last_fill_price(t_, p_, s_ms, L):
    """Price of the last fill with time in [s - L min, s) for each stamp s (ms); NaN when there is none. t_ sorted ascending (time, seq). Shared by Part C and HL-FILL1."""
    arr = np.full(len(s_ms), np.nan)
    if len(t_):
        k = np.searchsorted(t_, s_ms, side="left") - 1
        okk = (k >= 0) & (t_[np.maximum(k, 0)] >= s_ms - L * 60_000)
        arr[okk] = p_[k[okk]]
    return arr


def ask_bid_hat(g, s_ms, L):
    """ask_hat / bid_hat per stamp from one coin's taker on-book fills g (sorted by time, seq; None = no fills): the last buy-initiated (side B) and the last sell-initiated fill in [s - L min, s).
    The synthetic mid is (ask_hat + bid_hat) / 2 where both exist. Shared by Part C and HL-FILL1."""
    if g is None:
        return np.full(len(s_ms), np.nan), np.full(len(s_ms), np.nan)
    b, s = g[g.buy], g[~g.buy]
    return last_fill_price(b.time.to_numpy(), b.px.to_numpy(), s_ms, L), last_fill_price(s.time.to_numpy(), s.px.to_numpy(), s_ms, L)


def synth_day(day, window, R, coins, lo, hi, tier_of):
    """Rows for every in-scope coin-minute with a good G8 row on stamps FIRST_STAMP..1439, for each L."""
    cid = {c: i for i, c in enumerate(coins)}
    base = emin(day)
    mid, sp, good = g8_day(day, cid)
    out = []
    by = {c: g for c, g in R.groupby("coin", sort=False)}
    stamps = np.arange(FIRST_STAMP, 1440)
    s_ms = (base + stamps) * 60_000
    for c in coins:
        i = cid[c]
        ins = (base + stamps >= lo[i]) & (base + stamps <= hi[i])
        pop = ins & good[i, stamps]
        if not pop.any():
            continue
        g = by.get(c)
        for L in LOOKBACKS:
            ask, bid = ask_bid_hat(g, s_ms, L)
            valid = np.isfinite(ask) & np.isfinite(bid)
            mh = (ask + bid) / 2
            floored = valid & (ask < bid)
            hs = np.maximum(ask - bid, 0) / 2 / mh * 1e4
            m_g8, s_g8 = mid[i, stamps], sp[i, stamps]
            out.append(pd.DataFrame({"day": day, "window": window, "coin": c, "tier": tier_of.get(c, "no tier"), "L": L, "valid": valid[pop], "floored": floored[pop],
                                     "mid_err": np.where(valid, np.abs(mh / m_g8 - 1) * 1e4, np.nan)[pop], "hs_err": np.where(valid, np.abs(hs - s_g8 / 2), np.nan)[pop]}))
    return pd.concat(out, ignore_index=True)


def summarise(X, by, title):
    log(f"[DATA1C] ----- {title}")
    log(f"[DATA1C] {'group':<28} {'L':>2} {'coin-min':>10} {'coverage':>9} {'floored':>8} {'mid err bp med':>14} {'mid err p90':>11} {'half-sp err med':>15} {'half-sp err p90':>15}")
    keys = [(k if isinstance(k, tuple) else (k,)) for k in sorted(X.groupby(by).groups)] if by else [()]
    for k in keys:
        sub = X if not by else X[np.logical_and.reduce([X[b] == v for b, v in zip(by, k)])]
        for L in LOOKBACKS:
            s = sub[sub.L == L]
            v = s[s.valid]
            lab = " / ".join(str(x) for x in k) if k else "all"
            if len(v) == 0:
                log(f"[DATA1C] {lab:<28} {L:>2} {len(s):>10,} {'0.00%':>9} {'-':>8} {'-':>14} {'-':>11} {'-':>15} {'-':>15}")
                continue
            log(f"[DATA1C] {lab:<28} {L:>2} {len(s):>10,} {len(v) / len(s):>9.2%} {float(v.floored.mean()):>8.2%} {np.percentile(v.mid_err, 50):>14.2f} {np.percentile(v.mid_err, 90):>11.2f} "
                f"{np.percentile(v.hs_err, 50):>15.2f} {np.percentile(v.hs_err, 90):>15.2f}")


def main():
    select_only = "--select-only" in sys.argv
    log(f"[DATA1C] script sha256 {sha(__file__)}; mode {'select-only (no S3 request)' if select_only else 'full (S3 pull)'}")
    coins, lo, hi = load_scope()
    sizes = listing_sizes()
    log(f"[DATA1C] scope: {len(coins)} coins (build2 1-minute cache); node-fills listing read from the saved file (no S3 request): {len(sizes):,} by-block hourly files")
    chosen = select_days(coins, lo, hi, sizes)
    tot = 0
    for name, d in chosen:
        b = sum(sizes[k] for k in day_files(d))
        tot += b
        log(f"[DATA1C]   sample day {d} ({name}): {len(day_files(d))} files, {b / 1e6:,.0f} MB lz4")
    gb = tot / 1e9
    log(f"[DATA1C] DOWNLOAD: {len(chosen)} days, {sum(len(day_files(d)) for _, d in chosen)} files (GET requests), {gb:.2f} GB; transfer cost at an assumed {USD_PER_GB[0]:.3f}-{USD_PER_GB[1]:.3f} USD/GB (typed in the script, not looked up) = "
        f"{gb * USD_PER_GB[0]:.2f}-{gb * USD_PER_GB[1]:.2f} USD (GET request charges are a few cents per 100,000 and not counted); nothing is stored raw, each file is streamed")
    if select_only:
        log("[DATA1C] select-only: stopped before the first S3 request")
        return
    tc = json.load(open(C1 + "costs_analysis_conservative.json"))["tier_coins"]["test"]
    tier_of = {c: t for t, cs in tc.items() for c in cs}
    rows = []
    for name, d in chosen:
        pth = RAW + f"fills_{d}.parquet"
        if os.path.exists(pth):
            R = pd.read_parquet(pth)
            log(f"[DATA1C] {d}: reduced fills file exists ({len(R):,} taker on-book fills), no pull")
        else:
            R, st = pull_day(d)
            log(f"[DATA1C] {d}: pulled {st['fills_read']:,} fills in {st['seconds']}s; perp fills in the day {st['perp_kept_in_day']:,}; bad tids (not exactly one taker) {st['bad_tids']:,}; "
                f"taker on-book fills kept {st['taker_onbook_fills']:,}; duplicate (tid, wallet) {st['dup_tid_wallet']}; max early / late offset vs the folder hour {st['max_early_ms']} / {st['max_late_ms']} ms")
        worst = receipt_r1(d, R, coins)
        if worst < R1_GATE:
            raise SystemExit(f"[STOP] R1 receipt {d}: worst match {worst:.4%} < {R1_GATE:.0%}; the fills reduction does not reproduce the 1-minute cache; the test is not run")
        rows.append(synth_day(d, name, R, coins, lo, hi, tier_of))
    X = pd.concat(rows, ignore_index=True)
    log("[DATA1C] ===== RESULTS: synthetic mid from fills only, against the G8 mid and half-spread of the same stamp =====")
    log(f"[DATA1C] population: in-scope coin-minutes with a good G8 row, stamps 00:{FIRST_STAMP:02d} .. 23:59, {X.day.nunique()} days, {len(X) // len(LOOKBACKS):,} coin-minutes; "
        f"floored = share of synthetic values where ask_hat < bid_hat so the half-spread was set to 0")
    summarise(X, [], "ALL COINS AND DAYS, by L")
    summarise(X, ["tier"], "BY LIQUIDITY TIER and L (the COSTS1 test-period tiers; a grouping label, not point-in-time)")
    log("[DATA1C] caveats: on-book taker fills only (build2's rule); the synthetic value uses fills strictly before the stamp's minute start while the G8 row is the first snapshot of that minute (G8 slim keeps no snapshot offset, so the gap between them is not measured); "
        "errors are over coin-minutes with a synthetic value, so they do not describe the minutes with no value; tiers are the test-period grouping applied to all days; 6 days, not a random sample of the window.")
    assert "vault_loader" not in sys.modules
    log("[DATA1C] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
