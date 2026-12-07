"""HL-DATA1 PART A: the hole map of real mids, local, no spend, no download. Brief: docs/prompts/HL_DATA1_HOLES_AND_SYNTHETIC.md (Part A only). DIAGNOSTIC: builds nothing, changes no saved file.
The vault label file is never opened; vault_loader is never imported. No uncertainty intervals (user, 2026-11-25).

UNIT      one coin-minute = one coin at one UTC minute stamp t. Window: 2025-05-25 00:00 .. 2026-07-11 23:59 UTC (413 days).
IN SCOPE  a coin-minute is in scope if the coin has a 1-minute bar at or after its first bar and at or before its last bar in the build2 1-minute cache (the cache is a dense minute series from the coin's first
          trade; before that the coin did not exist for us, after its last bar it is gone). Coins = the files of logs/profit1/build2_1m_cache (195).
REAL MID  the coin-minute stamp t has a real mid if the ctxs cache has a row with mid_px > 0 stamped exactly t (exact-minute rows only; local from 2025-12-20) OR the G8 slim table has a row for (coin, t) with
          mid > 0 and crossed == 0 (the brief's "good" row). No +-1 minute neighbour is used here.
MISSING   in scope and no real mid. FILLABLE: the cache bar labelled t has volume > 0 (the coin traded in minute t .. t+1; the cache's zero-volume rows are forward-filled bars). NOT FILLABLE: volume == 0.
OUTPUT    (1) by calendar month, all coins; (2) by liquidity tier and month (the COSTS1 test-period tier mapping, logs/costs1/costs_analysis_conservative.json "tier_coins"/"test"; a grouping label, not point-in-time;
          coins it does not tier are "no tier"); (3) the 20 coins with the most missing minutes; (4) the share of saved SEARCH events whose label failed for lack of a mid (status no_entry_mid / no_exit_mid), by month.
          Months are marked train, test, or mixed (test blocks start 2025-12-21). All shares are of in-scope coin-minutes (events: of that month's events).
SAMPLE    the 3 sample ctxs days before 2025-12-20: the local ctxs cache starts 2025-12-20, so no earlier day is local; the check is reported as not possible without an S3 read (needs the user's yes).

PART A2   `--a2` (brief: Part A2, user's yes 2026-11-25 via the planner; the download is covered by the user's own HL-DATA1 yes in the builder's chat, 2026-11-26). Only 2025-10 and 2025-11 are tabulated. The
          real-mid rule gains one source: the ctxs day files of our bucket 2025-10-01 .. 2025-11-30 (s3://pair-trading-hl-289869684922/ctxs/{YYYYMMDD}.parquet, downloaded once to
          research/model/logs/data1/ctxs/, data, never committed) with the same exact-minute, mid_px > 0 rule. Output: the by-month table and the by-tier tables for those two months, each printed twice,
          "A (G8 only: no ctxs before 2025-12-20 is local)" and "A2 (G8 or the downloaded ctxs)", same columns (real / missing / fillable / not fillable). Nothing else is printed; the file is
          re-downloaded only if it is not already there; the S3 calls are counted and printed. The ctxs files are the minute-stamped context rows of the day (as the local ctxs cache; same reader).
"""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import size1_dislocation as S1D  # noqa: E402  (log, sha, T = logs/profit1/)
import harness as H  # noqa: E402

log, sha = S1D.log, S1D.sha
T = S1D.T
A2 = "--a2" in sys.argv
BUCKET_OURS = "pair-trading-hl-289869684922"
CTX_RAW = os.path.join(MODEL, "logs", "data1", "ctxs") + os.sep
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
C1 = os.path.join(MODEL, "logs", "costs1") + os.sep
D0 = pd.Timestamp("2025-05-25", tz="UTC")
D1 = pd.Timestamp("2026-07-11", tz="UTC")
N_DAYS = (D1 - D0).days + 1
N = N_DAYS * 1440
BASE = int(D0.value // 60_000_000_000)
TEST_START = int(H.TEST_BLOCK_STARTS[1].value // 60_000_000_000)
STATUS = {1: "no_entry_mid", 2: "no_exit_mid"}


def epoch_min(ts):
    return (ts.dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[m]").astype(np.int64))


pc = lambda x, d: f"{100 * x / d:6.2f}%" if d else "   n/a "  # noqa: E731
HDR = f"{'month':<8} {'marked':<24} {'in-scope coin-min':>18} {'real mid':>8} {'missing':>8} {'fillable':>8} {'not fill.':>9}"
TIERS = ["most liquid third", "middle third", "least liquid third", "no tier"]


def load_bars():
    """coins, files, scope [coin, N] (in scope: the coin's first..last bar in the build2 1-minute cache) and trade [coin, N] (bar volume > 0), over the window."""
    files = sorted(f for f in os.listdir(T + "build2_1m_cache") if f.endswith("-1m.feather"))
    coins = [f[:-len("-1m.feather")] for f in files]
    nc = len(coins)
    scope = np.zeros((nc, N), bool)
    trade = np.zeros((nc, N), bool)
    for i, f in enumerate(files):
        d = pd.read_feather(T + "build2_1m_cache/" + f, columns=["date", "volume"])
        m = epoch_min(d["date"])
        lo_c, hi_c = int(m.min()), int(m.max())
        a, b = max(lo_c, BASE) - BASE, min(hi_c, BASE + N - 1) - BASE
        if b >= a:
            scope[i, a:b + 1] = True
        q = m - BASE
        ok = (q >= 0) & (q < N) & (d["volume"].to_numpy(float) > 0)
        trade[i, q[ok]] = True
    return coins, files, scope, trade


def load_tiers(coins):
    import json
    tc = json.load(open(C1 + "costs_analysis_conservative.json"))["tier_coins"]["test"]
    tier_of = {c: t for t, cs in tc.items() for c in cs}
    return np.array([tier_of.get(c, "no tier") for c in coins])


def month_axis():
    mins = pd.to_datetime((BASE + np.arange(N)) * 60, unit="s")
    mon = ((mins.year - D0.year) * 12 + mins.month - D0.month).to_numpy()
    nm = int(mon.max()) + 1
    labels = [(D0 + pd.DateOffset(months=i)).strftime("%Y-%m") for i in range(nm)]
    tmark = []
    for i in range(nm):
        sel = np.flatnonzero(mon == i)
        share = float(((BASE + sel) >= TEST_START).mean())
        tmark.append("train" if share == 0 else ("test" if share == 1 else f"mixed (test from {H.TEST_BLOCK_STARTS[1].strftime('%m-%d')})"))
    return mon, nm, labels, tmark


def counts(rl, scope, trade, mon, nm):
    """per coin x month counts of in-scope coin-minutes: with a real mid (rl), missing and fillable (traded), missing and not fillable."""
    nc = scope.shape[0]
    R_ = np.zeros((nc, nm), np.int64)
    MF_ = np.zeros((nc, nm), np.int64)
    MN_ = np.zeros((nc, nm), np.int64)
    for i in range(nc):
        s = scope[i]
        R_[i] = np.bincount(mon[s & rl[i]], minlength=nm)
        MF_[i] = np.bincount(mon[s & ~rl[i] & trade[i]], minlength=nm)
        MN_[i] = np.bincount(mon[s & ~rl[i] & ~trade[i]], minlength=nm)
    return R_, MF_, MN_


def table(sel, title, cnt, labels, tmark, months=None, tag="DATA1A", emit=True):
    """Part A's table rows for the coins in sel; returns the printed lines (without the tag)."""
    R_, MF_, MN_ = cnt
    out = [f"----- {title}  (shares of in-scope coin-minutes; missing = fillable + not fillable)", HDR]
    for i in (range(len(labels)) if months is None else months):
        r, mf, mn = int(R_[sel, i].sum()), int(MF_[sel, i].sum()), int(MN_[sel, i].sum())
        d = r + mf + mn
        out.append(f"{labels[i]:<8} {tmark[i]:<24} {d:>18,} {pc(r, d):>8} {pc(mf + mn, d):>8} {pc(mf, d):>8} {pc(mn, d):>9}")
    if months is None:
        r, mf, mn = int(R_[sel].sum()), int(MF_[sel].sum()), int(MN_[sel].sum())
        d = r + mf + mn
        out.append(f"{'all':<8} {'':<24} {d:>18,} {pc(r, d):>8} {pc(mf + mn, d):>8} {pc(mf, d):>8} {pc(mn, d):>9}")
    if emit:
        for l in out:
            log(f"[{tag}] {l}")
    return out


def main():
    log(f"[DATA1A] script sha256 {sha(__file__)}")
    coins, files, scope, trade = load_bars()
    cid = {c: i for i, c in enumerate(coins)}
    nc = len(coins)
    tiers = TIERS
    coin_tier = load_tiers(coins)
    # ---- real mids: ctxs (exact minute, mid_px > 0) and G8 (mid > 0, not crossed)
    real = np.zeros((nc, N), bool)
    n_ctx = n_g8 = 0
    cdir = T + "ctxs_cache"
    cdays = sorted(f for f in os.listdir(cdir) if f.endswith(".parquet"))

    def add_ctxs(path, into):
        p = pd.read_parquet(path, columns=["time", "coin", "mid_px"])
        on = (p["time"].dt.second == 0) & (p["time"].dt.microsecond == 0)
        p = p[on.to_numpy()]
        q = epoch_min(p["time"]) - BASE
        c_ = p["coin"].astype(str).map(cid)
        ok = c_.notna().to_numpy() & (q >= 0) & (q < N) & (p["mid_px"].to_numpy(float) > 0)
        into[c_.to_numpy()[ok].astype(np.int64), q[ok]] = True
        return int(ok.sum())

    for f in cdays:
        if f[:8] > D1.strftime("%Y%m%d"):
            continue
        n_ctx += add_ctxs(cdir + "/" + f, real)
    g8dir = S2 + "g8_slim/"
    g8 = sorted(f for f in os.listdir(g8dir) if f.endswith(".parquet") and D0.strftime("%Y%m%d") <= f[:8] <= D1.strftime("%Y%m%d"))
    for f in g8:
        d = pq.read_table(g8dir + f, columns=["coin", "minute", "mid", "crossed"]).to_pandas()
        q = d["minute"].to_numpy().astype(np.int64) - BASE
        c_ = d["coin"].map(cid)
        ok = c_.notna().to_numpy() & (q >= 0) & (q < N) & (d["mid"].to_numpy(float) > 0) & (d["crossed"].to_numpy() == 0)
        real[c_.to_numpy()[ok].astype(np.int64), q[ok]] = True
        n_g8 += int(ok.sum())
    log(f"[DATA1A] scope: {nc} coins (build2 1-minute cache), window {D0.date()} .. {D1.date()} ({N_DAYS} days, {N:,} minutes per coin); in-scope coin-minutes {int(scope.sum()):,}; "
        f"ctxs day files used {sum(1 for f in cdays if f[:8] <= D1.strftime('%Y%m%d'))} (first {cdays[0][:8]}), good ctxs rows {n_ctx:,}; G8 slim day files used {len(g8)}, good G8 rows {n_g8:,}; coins without a tier {int((coin_tier == 'no tier').sum())}")
    log("[DATA1A] rule note: a real mid here is a G8 row with mid > 0 and NOT crossed (the brief); the label build (s2_target_build.load_matrices) counted any G8 mid > 0, crossed rows included, so this map can show more missing minutes than the label build saw.")
    # ---- counts by coin x month
    mon, nm, labels, tmark = month_axis()
    R, MF, MN = counts(real, scope, trade, mon, nm)

    def tab(sel, title, cnt=None, months=None, tag="DATA1A"):
        return table(sel, title, cnt if cnt is not None else (R, MF, MN), labels, tmark, months, tag)

    if A2:
        # ---- PART A2: download the 2025-10-01 .. 2025-11-30 ctxs day files from OUR bucket, add them as a real-mid source, tabulate 2025-10 and 2025-11 beside the G8-only rows
        import boto3
        s3 = boto3.client("s3", region_name="ap-northeast-1")
        os.makedirs(CTX_RAW, exist_ok=True)
        days = [d.strftime("%Y%m%d") for d in pd.date_range("2025-10-01", "2025-11-30")]
        n_calls = n_bytes = n_have = 0
        real2 = real.copy()
        n_a2 = 0
        for d in days:
            pth = CTX_RAW + f"{d}.parquet"
            if os.path.exists(pth):
                n_have += 1
            else:
                s3.download_file(BUCKET_OURS, f"ctxs/{d}.parquet", pth)
                n_calls += 1
            n_bytes += os.path.getsize(pth)
            n_a2 += add_ctxs(pth, real2)
        log(f"[DATA1A2] ctxs day files 2025-10-01 .. 2025-11-30: {len(days)} files, {n_bytes / 1e6:,.1f} MB; download_file calls to our bucket {n_calls} ({n_have} already local); good exact-minute rows with mid_px > 0 in them {n_a2:,}")
        R2, MF2, MN2 = counts(real2, scope, trade, mon, nm)
        mo = [labels.index("2025-10"), labels.index("2025-11")]
        for name, cnt in (("A  (G8 only: no ctxs before 2025-12-20 is local)", (R, MF, MN)), ("A2 (G8 or the downloaded ctxs)", (R2, MF2, MN2))):
            log(f"[DATA1A2] ===== {name}: BY MONTH, ALL COINS =====")
            tab(np.ones(nc, bool), "all coins", cnt, mo, "DATA1A2")
            log(f"[DATA1A2] ===== {name}: BY LIQUIDITY TIER AND MONTH =====")
            for t in tiers:
                sel = coin_tier == t
                if sel.any():
                    tab(sel, f"{t} ({int(sel.sum())} coins)", cnt, mo, "DATA1A2")
        assert "vault_loader" not in sys.modules
        log("[DATA1A2] check: vault_loader not imported; the vault label file was not opened")
        return

    log("[DATA1A] ===== 1. BY MONTH, ALL COINS =====")
    tab(np.ones(nc, bool), "all coins")
    log("[DATA1A] ===== 2. BY LIQUIDITY TIER AND MONTH =====")
    for t in tiers:
        sel = coin_tier == t
        if sel.any():
            tab(sel, f"{t} ({int(sel.sum())} coins)")
    log("[DATA1A] ===== 3. THE 20 COINS WITH THE MOST MISSING MINUTES (whole window) =====")
    miss = (MF + MN).sum(1)
    tot = (R + MF + MN).sum(1)
    log(f"[DATA1A] {'coin':<10} {'tier':<18} {'missing':>10} {'of in-scope':>11} {'fillable share of missing':>26}")
    for i in np.argsort(-miss, kind="stable")[:20]:
        log(f"[DATA1A] {coins[i]:<10} {coin_tier[i]:<18} {int(miss[i]):>10,} {pc(miss[i], tot[i]):>11} {pc(MF[i].sum(), miss[i]):>26}")
    # ---- events
    L = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=["month", "status", "side"])
    assert (L["side"] == 0).all(), "the search file holds a vault row"
    log("[DATA1A] ===== 4. SAVED SEARCH EVENTS WHOSE LABEL FAILED FOR LACK OF A MID (status no_entry_mid / no_exit_mid), BY MONTH =====")
    log(f"[DATA1A] {'month':<8} {'marked':<24} {'events':>10} {'no_entry_mid':>13} {'no_exit_mid':>12} {'either':>8}")
    for mo, g in L.groupby("month"):
        i = labels.index(mo) if mo in labels else None
        mk = tmark[i] if i is not None else "outside the map window"
        n = len(g)
        e1, e2 = int((g["status"] == 1).sum()), int((g["status"] == 2).sum())
        log(f"[DATA1A] {mo:<8} {mk:<24} {n:>10,} {e1:>7,} {pc(e1, n):>6} {e2:>6,} {pc(e2, n):>5} {pc(e1 + e2, n):>8}")
    n = len(L)
    e1, e2 = int((L["status"] == 1).sum()), int((L["status"] == 2).sum())
    log(f"[DATA1A] {'all':<8} {'':<24} {n:>10,} {e1:>7,} {pc(e1, n):>6} {e2:>6,} {pc(e2, n):>5} {pc(e1 + e2, n):>8}")
    log(f"[DATA1A] ===== 5. SAMPLE ctxs DAYS BEFORE 2025-12-20 =====")
    log(f"[DATA1A] the local ctxs cache holds {len(cdays)} day files, the first {cdays[0][:8]}: no day before 2025-12-20 is local, so the 3-day sample check CANNOT run without reading S3 (needs the user's own yes in the builder's chat).")
    assert "vault_loader" not in sys.modules
    log("[DATA1A] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
