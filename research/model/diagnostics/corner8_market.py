"""CORNER view 8 (planner brief 2026-12-08, user decisions 2026-12-08): MARKET STATE. BTC's move over the 4 hours before entry, and the share that reached mu by how big that move was.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy argv[1] (view 1's copy);
        events.parquet of the same unit (s3://.../v2/pair/events.parquet), local copy argv[2]: the frozen beta of every event, used only to recompute view 7's groups for the CROSS table;
        BTC MIDS = the BTC mids built for the rebuild (step B1: ctxs, src 1; gaps filled from the G8 book, src 2; both real): s3://pair-trading-hl-289869684922/rebuild1/mids_ext/{YYYYMMDD}.parquet (coin, minute = epoch minutes, mid in dollars, src), local directory
        argv[3]; only the coin BTC is read (the file also holds ETH). Days: from the day of the first t0 - 4 h to the day of the last t0; a missing day stops the script;
        COIN MIDS for the CROSS table = the FILL1 day tables of view 7 (s3://.../laptop/research/model/logs/fill1/mids/{YYYYMMDD}.parquet), local directory argv[4] (the copy view 7 downloaded; no new read);
        VIEW 7 CSV research/model/logs/corner7/breakoff_groups.csv (group counts to compare with; its sha256 is printed).
        Neither path nor key may contain "v2_vault" (asserted). events.parquet rows equal the summary's by position, asserted for every row (event_id, tickers, entry_time; |z| on the used events to 1e-9).
ROWS    split == "train"; label_gap == 1 dropped and counted; events as stored. t0 = entry_time + 30 min. Halves as in views 2-7: midpoint over the used events, asserted to equal 2025-09-10 19:15:00;
        half 1: t0 < midpoint, half 2: t0 >= midpoint.
BTC MOVE  m = ln(BTC mid stamped t0) - ln(BTC mid stamped t0 - 240 min) (exact stamps, no fill, as in view 7). An event with either BTC mid missing is counted, printed and NOT grouped (it appears in the baseline and in a
        "no BTC mid" row, so the rows add up). |m| is shown in % (= |m| x 100, a log change; for small moves about the same as a percent change). Events at the same t0 share the same m.
DISTRIBUTION  |m| over the events with both BTC mids: min, 10th, 50th, 90th, 99th percentile (numpy linear interpolation), max, in %.
FIFTHS  cut points c1..c4 = the 20th, 40th, 60th, 80th percentiles of |m| over the events with both BTC mids (all train months; numpy linear interpolation), printed in %. Fifth 1 = |m| < c1, fifth 2 = c1 <= |m| < c2,
        fifth 3 = c2 <= |m| < c3, fifth 4 = c3 <= |m| < c4, fifth 5 (top) = |m| >= c4. Assignment is by VALUE, so the fifths are not exactly equal in size (events at one t0 share one m); the sizes are printed.
        The same cut points are used in the half 1 and half 2 tables. Per fifth: events, reached, share for all |z| and for |z| < 2.5 (strict, abs_z); next to the baseline (all used events) and the no-BTC-mid row.
UP/DOWN  within the top fifth: m > 0 (BTC UP) and m < 0 (BTC DOWN), same columns. (m = 0 cannot be in the top fifth; asserted.)
CROSS   view 7's groups RECOMPUTED with view 7's rule: mids of A and B stamped t0 and t0 - 240 min (the FILL1 day tables, exact stamps), cA = ln A_t0 - ln A_t0-4h, cB = -beta x (ln B_t0 - ln B_t0-4h), fA = |cA| / (|cA| + |cB|),
        ONE COIN MOVED = fA > 2/3 or fA < 1/3, BOTH MOVED otherwise, events with a missing mid or cA = cB = 0 not grouped. ASSERTED equal to view 7's counts (events and reached, all |z| and small, for ONE, BOTH and
        NOT GROUPED, all train months) in the view 7 CSV. Then the table: per fifth of |m| x group (ONE, BOTH): events, reached, share for all |z| and |z| < 2.5. Events with no BTC mid are not in the fifths.
OUTPUT  log (stdout, saved as corner8_market.log); CSV research/model/logs/corner8/market_fifths.csv (all tables; data file, not committed). vault_loader is not imported (asserted).
Every number is printed by this script from the input files.
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S3_SUM = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
S3_EV = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events.parquet"
S3_BTC = "s3://pair-trading-hl-289869684922/rebuild1/mids_ext/{day}.parquet"
S3_MID = "s3://pair-trading-hl-289869684922/laptop/research/model/logs/fill1/mids/{day}.parquet"
V7_CSV = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner7/breakoff_groups.csv"
CSV_OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner8/market_fifths.csv"
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")
SMALL = 2.5
LAG = 240


def log(s=""):
    print(s, flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def stats(r, mask, small):
    return [(int(sel.sum()), int(r[sel].sum())) for sel in (mask, mask & small)]


def line(label, st):
    cells = " | ".join(f"{n:>9,} {k:>8,} " + ("     n/a" if n == 0 else f"{k / n:>7.2%}") for n, k in st)
    return f"{label:>40} | {cells}"


def day_files(d_lo, d_hi, dirp, s3):
    out = []
    for d in pd.date_range(d_lo, d_hi, freq="D"):
        day = d.strftime("%Y%m%d")
        pth = os.path.join(dirp, f"{day}.parquet")
        assert os.path.exists(pth), f"missing mid day file {day}.parquet (S3 key {s3.format(day=day)})"
        out.append(pth)
    return out


def main():
    p_sum, p_ev, d_btc, d_mid = (os.path.abspath(a) for a in sys.argv[1:5])
    for p in (p_sum, p_ev, d_btc, d_mid):
        assert "v2_vault" not in p, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER8] script {os.path.basename(me)} sha256 {sha(me)}")
    log(f"[CORNER8] summary {S3_SUM}  local sha256 {sha(p_sum)}")
    log(f"[CORNER8] geometry {S3_EV}  local size {os.path.getsize(p_ev):,} bytes sha256 {sha(p_ev)}")
    log(f"[CORNER8] BTC mids (rebuild step B1: ctxs, gaps filled from the G8 book (src 2), both real): {S3_BTC.format(day='YYYYMMDD')}, local directory {d_btc}")
    log(f"[CORNER8] coin mids (cross table; the FILL1 tables of view 7): {S3_MID.format(day='YYYYMMDD')}, local directory {d_mid}")
    log(f"[CORNER8] view 7 group counts: {V7_CSV}  sha256 {sha(V7_CSV)}")

    s = pd.read_parquet(p_sum, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    assert (s.event_id.to_numpy() == np.arange(len(s))).all()
    g = pq.read_table(p_ev, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "z", "beta"]).to_pandas()
    assert len(g) == len(s) and (g.event_id.to_numpy() == np.arange(len(g))).all()
    assert (g.ticker_a.to_numpy() == s.ticker_a.to_numpy()).all() and (g.ticker_b.to_numpy() == s.ticker_b.to_numpy()).all(), "events.parquet tickers differ from the summary"
    assert (pd.to_datetime(g.entry_time).to_numpy() == pd.to_datetime(s.entry_time).to_numpy()).all(), "events.parquet entry_time differs from the summary"
    assert set(s.split.unique()) <= {"train", "test"}
    keep = (s.split == "train").to_numpy()
    n_train = int(keep.sum())
    gap = s.label_gap.to_numpy() == 1
    n_gap = int((keep & gap).sum())
    keep &= ~gap
    t = s[keep].reset_index(drop=True)
    ge = g[keep].reset_index(drop=True)
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    assert np.abs(np.abs(ge.z.to_numpy(float)) - t.abs_z.to_numpy(float)).max() < 1e-9, "|z| differs between events.parquet and the summary"
    N = len(t)
    zabs = t.abs_z.to_numpy(float)
    assert np.isfinite(zabs).all() and (zabs >= 0).all()
    small = zabs < SMALL
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    h2 = (t0 >= mid).to_numpy()
    r = t.reach_10h.astype(bool).to_numpy()
    log("")
    log(f"[CORNER8] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,} (reached {int(r.sum()):,}, share {r.mean():.4%})")
    log(f"[CORNER8] first t0 {first}, last t0 {last}, midpoint {mid} (equals the view 2 midpoint, asserted)")

    t0m = t0.to_numpy().astype("datetime64[m]").astype(np.int64)
    assert (t0m % 30 == 0).all()
    t4m = t0m - LAG
    d_lo, d_hi = pd.Timestamp(int(t4m.min()) * 60, unit="s").normalize(), pd.Timestamp(int(t0m.max()) * 60, unit="s").normalize()

    # ---- BTC mids
    fb = []
    n_days = 0
    for pth in day_files(d_lo, d_hi, d_btc, S3_BTC):
        x = pd.read_parquet(pth)
        assert {"coin", "minute", "mid", "src"} <= set(x.columns), f"unexpected columns in {pth}: {list(x.columns)}"
        n_days += 1
        fb.append(x[(x.coin == "BTC") & (x.minute % 30 == 0)][["minute", "mid", "src"]])
    B = pd.concat(fb, ignore_index=True)
    assert B.minute.is_unique and (B.mid > 0).all() and B.mid.notna().all(), "BTC table not unique or not positive"
    Bi = B.set_index("minute")
    log("")
    log(f"[CORNER8] BTC mid day files read: {n_days} ({d_lo:%Y%m%d} .. {d_hi:%Y%m%d}); BTC rows on the 30-minute grid kept {len(B):,}; src of those rows: " + ", ".join(f"src {k}: {int((B.src == k).sum()):,}" for k in (1, 2, 3)))
    b0 = Bi.mid.reindex(t0m).to_numpy(float)
    b4 = Bi.mid.reindex(t4m).to_numpy(float)
    okb = ~(np.isnan(b0) | np.isnan(b4))
    sb0, sb4 = Bi.src.reindex(t0m).to_numpy(float), Bi.src.reindex(t4m).to_numpy(float)
    for nm, sv in (("t0", sb0), ("t0 - 4 h", sb4)):
        log(f"[CORNER8] src of the BTC mid used at {nm} (events with both BTC mids, counted per event): " + ", ".join(f"src {k}: {int((sv[okb] == k).sum()):,}" for k in (1, 2, 3)))
    log(f"[CORNER8] BTC mid missing at t0: {int(np.isnan(b0).sum()):,}; at t0 - 4 h: {int(np.isnan(b4).sum()):,}; either: {int((~okb).sum()):,} of {N:,} events (counted, not grouped)")
    m = np.full(N, np.nan)
    m[okb] = np.log(b0[okb]) - np.log(b4[okb])
    am = np.abs(m)

    # ---- distribution of |m|
    pc = np.percentile(am[okb], [10, 50, 90, 99])
    log("")
    log(f"[CORNER8] |m| over the {int(okb.sum()):,} events with both BTC mids, in % (|m| x 100): min {am[okb].min() * 100:.4f}, 10th percentile {pc[0] * 100:.4f}, median {pc[1] * 100:.4f}, 90th percentile {pc[2] * 100:.4f}, 99th percentile {pc[3] * 100:.4f}, max {am[okb].max() * 100:.4f}")
    log(f"[CORNER8] events at distinct t0 stamps: {len(np.unique(t0m[okb])):,}; BTC up (m > 0): {int((m[okb] > 0).sum()):,}, down (m < 0): {int((m[okb] < 0).sum()):,}, zero: {int((m[okb] == 0).sum()):,}")

    # ---- fifths
    cuts = np.percentile(am[okb], [20, 40, 60, 80])
    fifth = np.full(N, -1)
    fifth[okb] = np.searchsorted(cuts, am[okb], side="right")
    log(f"[CORNER8] FIFTH cut points (|m| in %; 20th, 40th, 60th, 80th percentile): " + ", ".join(f"{c * 100:.4f}" for c in cuts) + "  (the same cut points in the half tables)")
    top = fifth == 4
    assert (am[top] > 0).all(), "m = 0 in the top fifth"
    assert ((fifth >= 0).sum() == okb.sum()) and (fifth[okb] >= 0).all()

    hdr = f"{'':>40} | {'all |z|':^29} | {'|z| < ' + str(SMALL):^29}\n{'':>40} | {'events':>9} {'reached':>8} {'share':>7} | {'events':>9} {'reached':>8} {'share':>7}"
    recs = []

    def rec(period, table, label, st):
        recs.append({"period": period, "table": table, "row": label.strip(), "events_all": st[0][0], "reached_all": st[0][1], "share_all": (st[0][1] / st[0][0]) if st[0][0] else np.nan,
                     "events_small": st[1][0], "reached_small": st[1][1], "share_small": (st[1][1] / st[1][0]) if st[1][0] else np.nan})

    for pname, psel in (("all train months", np.ones(N, bool)), ("half 1", ~h2), ("half 2", h2)):
        log("")
        log(f"[CORNER8] FIFTHS of |m| (BTC move over the 4 h before entry), {pname}")
        log(hdr)
        base = stats(r, psel, small)
        log(line("BASELINE (all used events)", base))
        rec(pname, "fifths", "BASELINE", base)
        tot = [0, 0, 0, 0]
        for i in range(5):
            lab = f"fifth {i + 1}" + (" (lowest |m|)" if i == 0 else " (top |m|)" if i == 4 else "")
            st = stats(r, psel & (fifth == i), small)
            log(line(lab, st))
            rec(pname, "fifths", f"fifth {i + 1}", st)
            tot = [tot[0] + st[0][0], tot[1] + st[0][1], tot[2] + st[1][0], tot[3] + st[1][1]]
        st = stats(r, psel & (fifth < 0), small)
        log(line("no BTC mid (not grouped)", st))
        rec(pname, "fifths", "no BTC mid", st)
        assert tot[0] + st[0][0] == base[0][0] and tot[1] + st[0][1] == base[0][1] and tot[2] + st[1][0] == base[1][0] and tot[3] + st[1][1] == base[1][1], "fifths + no-BTC do not add to the baseline"
        if pname == "all train months":
            log("")
            log("[CORNER8] BTC UP vs DOWN within the top fifth (all train months)")
            log(hdr)
            for lab, sel in (("top fifth, all", top), ("top fifth, BTC UP (m > 0)", top & (m > 0)), ("top fifth, BTC DOWN (m < 0)", top & (m < 0))):
                st = stats(r, sel, small)
                log(line(lab, st))
                rec(pname, "top fifth up/down", lab, st)
            assert (top & (m > 0)).sum() + (top & (m < 0)).sum() == top.sum()

    # ---- view 7's groups, recomputed
    frames = [pd.read_parquet(p, columns=["coin", "minute", "mid", "src"]) for p in day_files(d_lo, d_hi, d_mid, S3_MID)]
    M = pd.concat([x[x.minute % 30 == 0] for x in frames], ignore_index=True)
    assert M.mid.notna().all() and (M.mid > 0).all()
    Mi = M.set_index(["coin", "minute"])
    assert Mi.index.is_unique

    def look(coin, minute):
        return Mi.reindex(pd.MultiIndex.from_arrays([coin, minute])).mid.to_numpy(float)

    ca, cb = t.ticker_a.to_numpy(), t.ticker_b.to_numpy()
    a0, b0c, a4, b4c = look(ca, t0m), look(cb, t0m), look(ca, t4m), look(cb, t4m)
    full = ~(np.isnan(a0) | np.isnan(b0c) | np.isnan(a4) | np.isnan(b4c))
    la0, lb0, la4, lb4 = (np.where(full, np.log(np.where(full, v, 1.0)), np.nan) for v in (a0, b0c, a4, b4c))
    beta = ge.beta.to_numpy(float)
    assert np.isfinite(beta).all()
    cA = la0 - la4
    cB = -beta * (lb0 - lb4)
    den = np.abs(cA) + np.abs(cB)
    grp = full & (den > 0)
    fA = np.full(N, np.nan)
    fA[grp] = np.abs(cA[grp]) / den[grp]
    one = grp & ((fA > 2 / 3) | (fA < 1 / 3))
    both = grp & ~one
    ng = ~grp
    v7 = pd.read_csv(V7_CSV)
    v7 = v7[v7.period == "all train months"].set_index("group")
    log("")
    log("[CORNER8] view 7's groups recomputed here with view 7's rule, compared with the view 7 CSV (all train months; events and reached, all |z| and |z| < 2.5):")
    for nm, key, sel in (("ONE COIN MOVED", "ONE COIN MOVED", one), ("BOTH MOVED", "BOTH MOVED", both), ("NOT GROUPED", "NOT GROUPED (missing mid / undefined)", ng)):
        mine = stats(r, sel, small)
        row = v7.loc[key]
        theirs = [(int(row.events_all), int(row.reached_all)), (int(row.events_small), int(row.reached_small))]
        assert mine == theirs, f"{nm}: recomputed {mine} differs from the view 7 CSV {theirs}"
        log(f"  {nm}: {mine[0][0]:,} / {mine[0][1]:,} (all |z|), {mine[1][0]:,} / {mine[1][1]:,} (|z| < {SMALL}): equal to view 7 (asserted)")

    log("")
    log("[CORNER8] CROSS: fifth of |m| x view 7 group (all train months; events with no BTC mid are not in the fifths; not-grouped events are not in ONE or BOTH)")
    log(hdr)
    for gname, gsel in (("ONE COIN MOVED", one), ("BOTH MOVED", both)):
        for i in range(5):
            lab = f"{gname}, fifth {i + 1}"
            st = stats(r, gsel & (fifth == i), small)
            log(line(lab, st))
            rec("all train months", "cross", lab, st)
        st = stats(r, gsel & (fifth < 0), small)
        log(line(f"{gname}, no BTC mid", st))
        rec("all train months", "cross", f"{gname}, no BTC mid", st)
        tot = stats(r, gsel, small)
        assert sum(x[0] for x in [stats(r, gsel & (fifth == i), small)[0] for i in range(5)]) + st[0][0] == tot[0][0]
        log(line(f"{gname}, all", tot))

    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    pd.DataFrame(recs).to_csv(CSV_OUT, index=False, float_format="%.6f")
    log("")
    log(f"[CORNER8] CSV written: {CSV_OUT}  ({len(recs)} rows; data file, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER8] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
