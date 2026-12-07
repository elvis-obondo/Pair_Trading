"""HL-FILL1: one filled 1-minute mid table, real first, synthetic only for the small training-month remainder. Brief: docs/prompts/HL_FILL1_REAL_AND_SYNTHETIC_MIDS.md.
Builds a DATA table (research/model/logs/fill1/mids/{day}.parquet, never committed). No label, trigger or input is rebuilt. The vault label file is never opened; vault_loader is never imported.
Any S3 request needs the user's own yes in the builder's chat; step 2 needs a second yes after the plan of step 1 is printed.

MODES   (no flag)  STEP 1 only: downloads the missing ctxs day files 2025-05-25 .. 2025-12-19 from OUR bucket into research/model/logs/data1/ctxs/ (skips files already there), builds the real-mid table,
                   prints the Part A table, the A2 receipt and the step 2 PLAN (days, hourly fill files, size, cost), writes the real-only day files, and stops before any node-fills request.
        --step2    STEP 1 again (nothing is downloaded: the files are local) and then STEP 2: pulls the planned node-fills hourly files, builds the synthetic mids, rewrites the day files, prints the per-month result.

STEP 1  Window 2025-05-25 .. 2026-07-11, the 195 coins of the build2 1-minute cache (data1_holes.load_bars). Real mid per (coin, minute), the label build's order: (src 1) a ctxs row stamped at the exact minute (second 0)
        with mid_px > 0, else (src 2) a good G8 slim row (mid > 0, crossed == 0). The ctxs file of day D is read from the local cache (logs/profit1/ctxs_cache, from 2025-12-20) or from logs/data1/ctxs/ (downloaded);
        cells are set from each row's own timestamp, not the file name; of several rows for one cell the FIRST in file order is kept (counted), and a row for a cell already set by an earlier file is skipped (counted). Output rows are every real mid of the 195 coins (in scope or not);
        the table counts in-scope coin-minutes only (the coin's first..last bar in the cache), as Part A. Table rows come from data1_holes.table, the same code as Part A and A2.
        RECEIPT  the step 1 rows for 2025-10 and 2025-11 (all coins and by tier) are compared with the A2 section of data1_holes_a2.log; they must be identical, else the run stops.
DROPPED DAY  2026-07-08 (no ctxs, no G8) is dropped by the user's ruling "drop 8 july" (2026-11-26): no table file is written for it and the log says so; the month tables still count its in-scope minutes as missing.
STEP 2  Scope: in-scope coin-minutes still without a real mid with t in 2025-05-25 .. 2025-12-20 (before the first test block start). Test months get NO synthetic value (2026-07-08, with no G8 and no ctxs, stays empty).
        Synthetic mid, as Part C at L = 5 (shared code: data1_rebuild_test.ask_bid_hat / last_fill_price / reduce_hour): ask_hat = price of the last buy-initiated taker fill (on-book, one taker per tid), bid_hat =
        the last sell-initiated one, each with time in [s - 5 min, s), fills ordered by (time, seq); mid = (ask_hat + bid_hat) / 2; only when both exist. No half-spread is written (the label build's rule stays).
        FILES  a stamp s needs the hourly node-fills files (folder hours) h0 .. h1 + 1, with h0 = (s - 5 min) hour, h1 = (s - 1 ms) hour: the extra folder holds fills stamped up to a few hundred ms before its folder
        hour (Part C: max early offset 186 ms). Only the distinct files these stamps need are pulled (hours, not whole days); the plan prints the days, the files, the size and the cost before the pull.
        SOURCE FORMATS  as build2_fills: node_fills/hourly (old, 2025-05-25..2025-07-27, one [wallet, fill] per line) and node_fills_by_block/hourly (blocks with events [[wallet, fill], ...]). The plan takes each
        needed (day, hour) from the saved listing in whichever format exists (shared reader data1_rebuild_test.reduce_hour, fmt argument); an hour in BOTH formats (2025-07-27 hour 8) is read from both with build2's (tid, wallet) dedupe, by-block copy first; an hour in neither stops the run before any pull.
        seq = folder hour index * 1e9 + position in the file, so the order across files is the files' order. Fills are kept in a small cache by folder hour and dropped once no later day needs them.
        RECEIPT R1 (as Part C): for each processed day, the fills rebuilt into 1-minute open / close / volume must equal the build2 cache bars, for the hours of the day whose folder and next folder were both pulled;
every processed day, both formats, must match 100.0000% on minutes with trades, open and volume (planner ruling 2 of 2026-11-27, the user's choice "Loosen for all days"); the close match is printed per day and does not stop the run, and the log states that synthetic values on days with a close match below 100% carry an unmeasured extra error. The run stops on any failed gate.
OUTPUT  one parquet per day with a mid: coin, minute (epoch minutes, int32), mid (float64), src (uint8: 1 ctxs, 2 G8, 3 synthetic). Minutes with no value are absent.
LOG     step 1 table, receipt, plan; per training month the synthetic minutes and their share of in-scope coin-minutes, and the minutes still empty (fillable but no two-sided fills in 5 min / not fillable).
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import data1_holes as DH  # noqa: E402  (log, sha, T, S2, N, BASE, D0, D1, TEST_START, epoch_min, load_bars, load_tiers, month_axis, counts, table, CTX_RAW, BUCKET_OURS)
import data1_rebuild_test as DC  # noqa: E402  (listing_sizes, reduce_hour, new_stats, receipt_r1, ask_bid_hat, USD_PER_GB, R1_GATE)

log, sha = DH.log, DH.sha
T, S2, N, BASE = DH.T, DH.S2, DH.N, DH.BASE
OUT = os.path.join(DH.MODEL, "logs", "fill1", "mids") + os.sep
A2_LOG = os.path.join(HERE, "data1_holes_a2.log")
LOOK = 5                                  # minutes, Part C's L = 5
TAG = "FILL1"
STEP2 = "--step2" in sys.argv
KEEP = os.path.join(DC.RAW, "node_fills")               # raw node-fills .lz4 files kept here (data, never committed): a later run reads them locally
DROPPED = {"20260708": "dropped from the dataset by the user's ruling \"drop 8 july\" (2026-11-26, via the planner); no ctxs file and no G8 file exist for it; no table file is written"}


def ctx_path(day):
    local = T + f"ctxs_cache/{day}.parquet"
    return local if day >= "20251220" else DH.CTX_RAW + f"{day}.parquet"


def download_ctxs(days):
    import boto3
    s3 = boto3.client("s3", region_name="ap-northeast-1")
    os.makedirs(DH.CTX_RAW, exist_ok=True)
    n_calls = n_have = 0
    for d in days:
        pth = DH.CTX_RAW + f"{d}.parquet"
        if os.path.exists(pth):
            n_have += 1
        else:
            s3.download_file(DH.BUCKET_OURS, f"ctxs/{d}.parquet", pth)
            n_calls += 1
    mb = sum(os.path.getsize(DH.CTX_RAW + f"{d}.parquet") for d in days) / 1e6
    log(f"[{TAG}] ctxs day files 2025-05-25 .. 2025-12-19 from our bucket: {len(days)} files, {mb:,.1f} MB in logs/data1/ctxs/; download_file calls {n_calls} ({n_have} already local)")


def first_rows(c, q):
    """Index of the first row of each (coin, minute) cell, in file order: a cell with several rows keeps the first."""
    _, idx = np.unique(c * N + q, return_index=True)
    return np.sort(idx)


def step1(coins):
    cid = {c: i for i, c in enumerate(coins)}
    nc = len(coins)
    mid = np.full((nc, N), np.nan)
    src = np.zeros((nc, N), np.uint8)
    n_rows = {1: 0, 2: 0}
    n_dup = n_skip = n_files = 0
    d_all = [d.strftime("%Y%m%d") for d in pd.date_range(DH.D0, DH.D1)]
    no_ctx = []
    for d in d_all:
        pth = ctx_path(d)
        if not os.path.exists(pth):
            no_ctx.append(d)
            continue
        n_files += 1
        p = pd.read_parquet(pth, columns=["time", "coin", "mid_px"])
        on = (p["time"].dt.second == 0) & (p["time"].dt.microsecond == 0)
        p = p[on.to_numpy()]
        q = DH.epoch_min(p["time"]) - BASE
        c = p["coin"].astype(str).map(cid)
        m = p["mid_px"].to_numpy(float)
        ok = c.notna().to_numpy() & (q >= 0) & (q < N) & (m > 0)
        c, q, m = c.to_numpy()[ok].astype(np.int64), q[ok], m[ok]
        keep = first_rows(c, q)
        n_dup += len(c) - len(keep)
        c, q, m = c[keep], q[keep], m[keep]
        free = src[c, q] == 0
        n_skip += int((~free).sum())
        c, q, m = c[free], q[free], m[free]
        mid[c, q] = m
        src[c, q] = 1
        n_rows[1] += len(c)
    log(f"[{TAG}] ctxs: {n_files} day files read, no ctxs file for {len(no_ctx)} days ({', '.join(no_ctx)}); cells set (src 1) {n_rows[1]:,}; repeated rows for one cell inside a file {n_dup:,}; rows skipped because the cell was already set {n_skip:,}")
    no_g8 = []
    for d in d_all:
        pth = S2 + f"g8_slim/{d}.parquet"
        if not os.path.exists(pth):
            no_g8.append(d)
            continue
        g = pq.read_table(pth, columns=["coin", "minute", "mid", "crossed"]).to_pandas()
        q = g["minute"].to_numpy().astype(np.int64) - BASE
        c = g["coin"].map(cid)
        m = g["mid"].to_numpy(float)
        ok = c.notna().to_numpy() & (q >= 0) & (q < N) & (m > 0) & (g["crossed"].to_numpy() == 0)
        c, q, m = c.to_numpy()[ok].astype(np.int64), q[ok], m[ok]
        keep = first_rows(c, q)
        c, q, m = c[keep], q[keep], m[keep]
        free = src[c, q] == 0
        c, q, m = c[free], q[free], m[free]
        mid[c, q] = m
        src[c, q] = 2
        n_rows[2] += len(c)
    log(f"[{TAG}] G8 slim: no file for {len(no_g8)} days ({', '.join(no_g8)}); cells filled where no ctxs value existed (src 2) {n_rows[2]:,}")
    return mid, src, no_ctx, no_g8


def write_days(coins, mid, src):
    os.makedirs(OUT, exist_ok=True)
    n_files = n_rows = 0
    cname = np.array(coins, dtype=object)
    for k in range(DH.N_DAYS):
        a, b = k * 1440, (k + 1) * 1440
        c, q = np.nonzero(src[:, a:b])
        day = (DH.D0 + pd.Timedelta(days=k)).strftime("%Y%m%d")
        pth = OUT + f"{day}.parquet"
        if day in DROPPED:
            assert len(c) == 0, f"{day} is dropped by ruling but holds a value"
        if len(c) == 0:
            if os.path.exists(pth):
                os.remove(pth)
            continue
        df = pd.DataFrame({"coin": cname[c], "minute": (BASE + a + q).astype(np.int32), "mid": mid[c, a + q], "src": src[c, a + q]})
        df = df.sort_values(["coin", "minute"], kind="stable").reset_index(drop=True)
        df.to_parquet(pth, index=False)
        n_files += 1
        n_rows += len(df)
    return n_files, n_rows


def a2_receipt(real, scope, trade, mon, nm, labels, tmark, coin_tier):
    mo = [labels.index("2025-10"), labels.index("2025-11")]
    cnt = DH.counts(real, scope, trade, mon, nm)
    mine = []
    for l in DH.table(np.ones(len(coin_tier), bool), "all coins", cnt, labels, tmark, mo, TAG, emit=False) + sum(
            (DH.table(coin_tier == t, f"{t} ({int((coin_tier == t).sum())} coins)", cnt, labels, tmark, mo, TAG, emit=False) for t in DH.TIERS if (coin_tier == t).any()), []):
        if re.match(r"2025-1[01] ", l):
            mine.append(l)
    txt = open(A2_LOG).read().splitlines()
    k = next(i for i, l in enumerate(txt) if "===== A2 (" in l)
    theirs = [l.split("] ", 1)[1] for l in txt[k:] if re.match(r"\[DATA1A2\] 2025-1[01] ", l)]
    same = mine == theirs
    log(f"[{TAG}] RECEIPT vs Part A2 (data1_holes_a2.log, section A2): {len(theirs)} table rows (2025-10 and 2025-11, all coins and each tier); step 1 rows {len(mine)}; identical: {same}")
    if not same:
        for x, y in zip(mine, theirs):
            if x != y:
                log(f"[{TAG}]   step 1: {x}\n[{TAG}]   A2    : {y}")
        raise SystemExit("[STOP] the step 1 table does not equal Part A2's rows")


def plan_step2(src, scope):
    """Missing in-scope coin-minutes before the first test block, the hourly files they need, size and cost."""
    te = DH.TEST_START - BASE
    assert te % 1440 == 0
    miss = scope[:, :te] & (src[:, :te] == 0)
    c, q = np.nonzero(miss)
    m = BASE + q                                         # epoch minute of the stamp
    h0, h1 = (m - LOOK) // 60, (m - 1) // 60
    need = np.unique(np.concatenate([h0, h1, h1 + 1]))   # global folder hours (epoch hours)
    sizes = DC.listing_files()
    files, absent, both = [], [], []
    for gh in need:
        ts = pd.Timestamp(int(gh) * 3600, unit="s", tz="UTC")
        d, h = ts.strftime("%Y%m%d"), ts.hour
        have = tuple(f for f in ("block", "old") if (f, d, h) in sizes)
        if have:
            files.append((int(gh), (have, d, h)))
            both += [(int(gh), d, h)] * (len(have) == 2)
        else:
            absent.append((int(gh), (d, h)))
    mb = sum(sizes[(f, k[1], k[2])] for _, k in files for f in k[0]) / 1e6
    gb = mb / 1e3
    n_old = sum(f == "old" for _, k in files for f in k[0])
    n_blk = sum(f == "block" for _, k in files for f in k[0])
    lo, hi = DC.USD_PER_GB
    n_days = len({int(x) // 1440 for x in q})
    log(f"[{TAG}] STEP 2 PLAN: in-scope coin-minutes missing a real mid before the first test block (2025-05-25 .. 2025-12-20): {len(c):,} on {n_days} days; hourly node-fills files needed (distinct, folder hours "
        f"h0..h1+1 of every stamp): {len(files)} hours = {n_blk + n_old} files (block format {n_blk}, old format {n_old}; {len(both)} hours exist in both and are read together with the (tid, wallet) dedupe), in neither format {len(absent)}; size {mb:,.0f} MB lz4 = {gb:.2f} GB; transfer cost at an assumed {lo:.3f}-{hi:.3f} USD/GB "
        f"(typed in the script, not looked up) = {gb * lo:.2f}-{gb * hi:.2f} USD")
    day_s = (BASE + q) // 1440
    for ed in np.unique(day_s):                          # R1 needs one hour of the day whose folder and next folder are both pulled: a stamp not at 00:00 gives it (h1 = (s - 1 ms) hour is in the day)
        if not (((BASE + q[day_s == ed]) % 1440) != 0).any():
            raise SystemExit(f"[STOP] day {ed}: every missing stamp sits at 00:00, so the R1 receipt would have no hour to check; plan not run")
    return c, q, files, absent


def step2(coins, c_m, q_m, files, absent):
    """Pull the planned files (both source formats) and write the synthetic mids; returns the synthetic cells."""
    if absent:
        raise SystemExit(f"[STOP] {len(absent)} needed hourly files are in neither source format of the saved listing, e.g. {absent[:3]}; plan not run")
    cache, seq_stats = {}, DC.new_stats()
    gh_set = {gh: key for gh, key in files}                # global hour -> (formats, day, hour)
    day_of = (BASE + q_m) // 1440                         # epoch day of each missing stamp
    order = np.argsort(day_of, kind="stable")
    c_m, q_m, day_of = c_m[order], q_m[order], day_of[order]
    syn_c, syn_q, syn_m = [], [], []
    n_pull = n_r1 = 0
    close_by_day = {}
    t0 = time.time()
    for ed in np.unique(day_of):
        sel = day_of == ed
        c_d, q_d = c_m[sel], q_m[sel]
        m = BASE + q_d
        need = np.unique(np.concatenate([(m - LOOK) // 60, (m - 1) // 60, (m - 1) // 60 + 1]))
        for gh in need:
            if int(gh) not in cache:
                fmts, dd, h = gh_set[int(gh)]
                K, _ = DC.reduce_hour(dd, h, 0, 2 ** 62, {}, int(gh) * 10 ** 9, seq_stats, fmts, KEEP)
                cache[int(gh)] = K
                n_pull += 1
        day = (pd.Timestamp(int(ed) * 86400, unit="s", tz="UTC")).strftime("%Y%m%d")
        R = pd.concat([cache[int(gh)] for gh in need], ignore_index=True)
        R["coin"] = R["coin"].astype(str)
        R = R.sort_values(["time", "seq"], kind="stable").reset_index(drop=True)
        # receipt R1 on the hours of this day whose folder and next folder are both in the cache
        hours_ok = {h for h in range(24) if int(ed) * 24 + h in cache and int(ed) * 24 + h + 1 in cache}
        if not hours_ok:
            raise SystemExit(f"[STOP] day {day}: no hour has both its folder and the next folder pulled, so the R1 receipt cannot run")
        Rr = pd.concat([cache[g] for g in range(int(ed) * 24, int(ed) * 24 + 25) if g in cache], ignore_index=True)
        Rr["coin"] = Rr["coin"].astype(str)
        Rr = Rr.sort_values(["time", "seq"], kind="stable").reset_index(drop=True)
        r1 = DC.receipt_r1(day, Rr, coins, hours_ok, TAG, detail=True)
        n_r1 += 1
        worst, gate = min(r1["open"], r1["volume"], r1["share_mine"], r1["share_cache"]), 1.0 - 5e-7   # every day, both formats: minutes with trades, open and volume at 100.0000% (planner ruling 2 of 2026-11-27, user's choice "Loosen for all days")
        close_by_day[day] = r1["close"]
        log(f"[{TAG}] R1 day {day}: close match {r1['close']:.4%} (printed, does not stop the run)" + ("; the close does not reproduce on this day, so synthetic values on it carry an unmeasured extra error" if r1["close"] < gate else ""))
        if not (worst >= gate):                            # also stops on nan
            raise SystemExit(f"[STOP] R1 receipt {day}: worst match of minutes with trades, open and volume {worst:.4%} < {gate:.4%}; the fills reduction does not reproduce the 1-minute cache")
        by = {cn: g for cn, g in R.groupby("coin", sort=False)}
        for ci in np.unique(c_d):
            qs = q_d[c_d == ci]
            ask, bid = DC.ask_bid_hat(by.get(coins[ci]), (BASE + qs) * 60_000, LOOK)
            ok = np.isfinite(ask) & np.isfinite(bid)
            syn_c.append(np.full(int(ok.sum()), ci)); syn_q.append(qs[ok]); syn_m.append(((ask + bid) / 2)[ok])
        # drop folder hours no later day can need (the next day needs from hour 23 of this day)
        for gh in [g for g in cache if g < int(ed) * 24 + 23]:
            del cache[gh]
    if seq_stats["max_late_ms"] > 0:
        raise SystemExit(f"[STOP] a fill sits {seq_stats['max_late_ms']} ms past the end of its folder hour; the hour set h0..h1+1 assumes fills are never in a folder AFTER their own hour; the table is not written")
    below = sorted(d for d, v in close_by_day.items() if v < 1.0 - 5e-7)
    log(f"[{TAG}] R1 receipt lines printed {n_r1} for {len(np.unique(day_of))} processed days; every day passed its gate (minutes with trades, open and volume at 100.0000%; the close is not gated)")
    if below:
        log(f"[{TAG}] close match: min {min(close_by_day.values()):.4%}; days below 100.0000%: {len(below)} of {len(close_by_day)}, first {below[0]}, last {below[-1]} ({', '.join(below)}); the close (last fill of a minute) does not reproduce the build2 cache on these days; synthetic values on them carry an unmeasured extra error; src stays 3, no extra flag")
    else:
        log(f"[{TAG}] close match: every one of the {len(close_by_day)} processed days matched on the close (min {min(close_by_day.values()):.4%})")
    kept = [os.path.join(r, f) for r, _, fs in os.walk(KEEP) for f in fs]
    assert not any(f.endswith(".part") for f in kept), "a half-written raw file is left"
    log(f"[{TAG}] raw node-fills files kept in research/model/logs/data1/node_fills/{{fmt}}/{{day}}/{{hour}}.lz4: {len(kept)} files, {sum(os.path.getsize(f) for f in kept) / 1e9:.2f} GB (data, never committed; written as .part then renamed)")
    log(f"[{TAG}] step 2 pull: {n_pull} hourly files read in {time.time() - t0:,.0f} s; fills read {seq_stats['fills_read']:,}; bad tids (not exactly one taker) {seq_stats['bad_tids']:,}; "
        f"duplicate (tid, wallet) {seq_stats['dup_tid_wallet']}; max early / late offset vs the folder hour {seq_stats['max_early_ms']} / {seq_stats['max_late_ms']} ms")
    return (np.concatenate(syn_c) if syn_c else np.zeros(0, np.int64)), (np.concatenate(syn_q) if syn_q else np.zeros(0, np.int64)), (np.concatenate(syn_m) if syn_m else np.zeros(0))


def main():
    log(f"[{TAG}] script sha256 {sha(__file__)}; mode {'step 1 + step 2 (node-fills pull)' if STEP2 else 'step 1 only (no node-fills request)'}")
    coins, files_, scope, trade = DH.load_bars()
    coin_tier = DH.load_tiers(coins)
    nc = len(coins)
    log(f"[{TAG}] scope: {nc} coins (build2 1-minute cache), window {DH.D0.date()} .. {DH.D1.date()} ({DH.N_DAYS} days); in-scope coin-minutes {int(scope.sum()):,}; first test block start {pd.Timestamp(DH.TEST_START * 60, unit='s', tz='UTC')}")
    download_ctxs([d.strftime("%Y%m%d") for d in pd.date_range("2025-05-25", "2025-12-19")])
    mid, src, no_ctx, no_g8 = step1(coins)
    mon, nm, labels, tmark = DH.month_axis()
    real = src > 0
    cnt = DH.counts(real, scope, trade, mon, nm)
    log(f"[{TAG}] ===== STEP 1: real mids (ctxs first, else good G8), BY MONTH, ALL COINS =====")
    DH.table(np.ones(nc, bool), "all coins", cnt, labels, tmark, None, TAG)
    log(f"[{TAG}] ===== STEP 1: BY LIQUIDITY TIER AND MONTH =====")
    for t in DH.TIERS:
        sel = coin_tier == t
        if sel.any():
            DH.table(sel, f"{t} ({int(sel.sum())} coins)", cnt, labels, tmark, None, TAG)
    nodata = [d for d in no_ctx if d in no_g8]
    for d in nodata:
        k = (pd.Timestamp(d) - DH.D0.tz_localize(None)).days
        sc, rl = scope[:, k * 1440:(k + 1) * 1440], real[:, k * 1440:(k + 1) * 1440]
        assert d in DROPPED, f"{d} has neither a ctxs nor a G8 file and no ruling drops it"
        assert not rl.any()
        log(f"[{TAG}] {d}: {DROPPED[d]}; in-scope coin-minutes {int(sc.sum()):,}, with a real mid {int((sc & rl).sum()):,}; the 2026-07 table rows above still count these minutes as missing")
    a2_receipt(real, scope, trade, mon, nm, labels, tmark, coin_tier)
    c_m, q_m, files, absent = plan_step2(src, scope)
    if not STEP2:
        nf, nr = write_days(coins, mid, src)
        log(f"[{TAG}] real-only day files written: {nf} files, {nr:,} rows, in research/model/logs/fill1/mids/ (data, never committed)")
        log(f"[{TAG}] step 1 only: stopped before any node-fills request")
        assert "vault_loader" not in sys.modules
        log(f"[{TAG}] check: vault_loader not imported; the vault label file was not opened")
        return
    syn_c, syn_q, syn_m = step2(coins, c_m, q_m, files, absent)
    mid[syn_c, syn_q] = syn_m
    src_real = src.copy()
    assert (src[syn_c, syn_q] == 0).all()
    src[syn_c, syn_q] = 3
    te = DH.TEST_START - BASE
    assert not (src[:, te:] == 3).any(), "a synthetic value sits in a test month"
    R12 = DH.counts(src_real > 0, scope, trade, mon, nm)
    R123 = DH.counts(src > 0, scope, trade, mon, nm)
    log(f"[{TAG}] ===== STEP 2: SYNTHETIC MIDS (L = {LOOK} min), TRAINING MONTHS =====")
    log(f"[{TAG}] note: the row marked mixed (2025-12) also holds 12-21..12-31, test days that get no synthetic value by design, so its 'still empty' includes those minutes")
    log(f"[{TAG}] {'month':<8} {'marked':<24} {'in-scope coin-min':>18} {'real (src 1+2)':>15} {'synthetic':>10} {'share':>8} {'still empty':>11} {'fillable':>9} {'not fill.':>9}")
    for i in range(nm):
        if tmark[i] == "test":
            continue
        ins = int(R123[0][:, i].sum() + R123[1][:, i].sum() + R123[2][:, i].sum())
        real_n = int(R12[0][:, i].sum())
        syn_n = int(R123[0][:, i].sum()) - real_n
        mf, mn = int(R123[1][:, i].sum()), int(R123[2][:, i].sum())
        log(f"[{TAG}] {labels[i]:<8} {tmark[i]:<24} {ins:>18,} {real_n:>15,} {syn_n:>10,} {DH.pc(syn_n, ins):>8} {mf + mn:>11,} {mf:>9,} {mn:>9,}")
    log(f"[{TAG}] synthetic cells written (src 3): {len(syn_c):,}; all with t before {pd.Timestamp(DH.TEST_START * 60, unit='s', tz='UTC')}")
    nf, nr = write_days(coins, mid, src)
    log(f"[{TAG}] day files written: {nf} files, {nr:,} rows (src 1 {int((src == 1).sum()):,}, src 2 {int((src == 2).sum()):,}, src 3 {int((src == 3).sum()):,}), in research/model/logs/fill1/mids/ (data, never committed)")
    assert "vault_loader" not in sys.modules
    log(f"[{TAG}] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
