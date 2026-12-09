"""CORNER RUNNING TALLY (planner brief 2026-12-08, user: "keep a running tally of all the increments"). Rerun after each view; the log replaces the previous one.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy passed as argv[1] (no new S3 read). Neither the path
        nor the key may contain "v2_vault" (asserted). Columns read: ticker_a, ticker_b, entry_time, abs_z, split, label_gap, reach_10h.
ROWS    split == "train"; label_gap == 1 dropped and counted; events as stored; t0 = entry_time + 30 min. The first/last t0 midpoint over the used events is asserted to equal 2025-09-10 19:15:00 (views 2-6 rows).
MONTHS  the SCORED months of view 6: calendar months of t0 (UTC) from the second month on (Jul-Dec 2025; December to 12-20). Printed with first/last t0 and events.
TOP 10  view 6's rule, unchanged: for each scored month m, a coin's earlier events are its coin events (pair events containing the coin, once per coin) with t0 + 10 h (600 min, every event) <= the first instant of
        month m; earlier share = reached / events; rank by earlier share DESC, ties -> more earlier events, then coin name; the top 10 coins are that month's picks (no minimum-event limit). An event "has a picked
        coin" when ticker_a or ticker_b is in its month's picks.
PAIRS   (planner update 2026-12-08: view 1 applied live) the same rule on PAIRS, pair = (ticker_a, ticker_b) as stored, as in views 1 and 2. For each scored month m: a pair's earlier events = its pair events with
        t0 + 10 h (600 min, every event) <= the first instant of month m; earlier share = reached / events; NO minimum-event limit; rank by earlier share DESC, ties -> more earlier events, then ticker_a, then
        ticker_b ascending; P = number of pairs with at least one earlier event; k = ceil(0.01 x P); the month's top pairs = the first k ranked pairs. P and k are printed per month.
TABLE   STACKED over the scored months pooled (events and reached summed), each row measured INSIDE the rows above it:
        row 0 all events of the scored months;  row 1 = row 0 restricted to |z| < 2.5 (strict);  row 2 = row 1 restricted to events with at least one coin in that month's top 10;
        row 3 = row 2 restricted to events whose pair is in that month's top 1% of pairs.
        SIDE LINE (not a row of the stack): row 1 restricted to events whose pair is in that month's top 1% of pairs, WITHOUT the coin pick (the pair cut on its own, inside row 1 only).
        Columns: events, reached, share, points added vs the row above (share - share of the row above, in percentage points), points vs row 0. n/a where there is no row above. The side line's "row above" is row 1.
        Per month, for row 3 and the side line: events, reached, share (and the month's row 1 / row 2 events for scale).
NOTES   printed in the log, no new rows: the live version of view 3 (coins) is the view 6 rule = row 2; the live version of view 5 (small |z| in the best coins) is rows 1 + 2.
RECEIPT the pooled counts of row 0, row 1 and row 2 must equal view 6's TOTAL line (baseline, small baseline, (b) >= 1 picked coin small), read from research/model/logs/corner6/repick_months.csv (the 'total' row)
        (asserted); the picks per month are recomputed here, not read.
CUTS    "cuts tested that add little out of sample": a list of entries, each with the source log and the lines read from it by this script (nothing typed). Entry 1: PAIRS (view 2), from
        research/model/diagnostics/corner2_stability.log, printed verbatim: the half-1 vs half-2 Spearman line; the FIFTHS heading line (it carries the half-2 baseline), the table header and the TOP-fifth row
        (fifth 5: first-half share, second-half share, half-2 baseline); and the "half 2: events ... baseline share" line. A new entry is added only on the planner's instruction after a view.
Every number is printed by this script from the input files. vault_loader is not imported (asserted).
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
REPO = "/Users/elvisobondo/Pair_Trading"
VIEW6_CSV = f"{REPO}/research/model/logs/corner6/repick_months.csv"
CUT_LOG_PAIRS = ("PAIRS (view 2)", f"{REPO}/research/model/diagnostics/corner2_stability.log")
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")
TOP = 10
SMALL = 2.5


def log(s=""):
    print(s, flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[TALLY] script {os.path.basename(me)} sha256 {sha(me)}")
    log(f"[TALLY] input {S3_KEY}")
    log(f"[TALLY] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {sha(src)}")
    d = pd.read_parquet(src, columns=["ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap].reset_index(drop=True)
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    assert (t.ticker_a != t.ticker_b).all()
    z = t.abs_z.to_numpy(float)
    assert np.isfinite(z).all() and (z >= 0).all()
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    r = t.reach_10h.astype(bool).to_numpy()
    small = z < SMALL
    ym = t0.dt.strftime("%Y-%m").to_numpy()
    months = sorted(set(ym))
    N = len(t)
    ca, cb = t.ticker_a.to_numpy(), t.ticker_b.to_numpy()
    log("")
    log(f"[TALLY] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,} (reached {int(r.sum()):,}, share {r.mean():.4%}); midpoint {mid} (= view 2, asserted)")
    log(f"[TALLY] scored months (view 6): {', '.join(months[1:])}; first scored t0 {t0[ym == months[1]].min()}, last t0 {last}")

    long = pd.DataFrame({"coin": np.concatenate([ca, cb]), "r": np.concatenate([r, r]), "t0": pd.concat([t0, t0], ignore_index=True)})
    scored = np.zeros(N, bool)
    picked = np.zeros(N, bool)
    pairsel = np.zeros(N, bool)
    pkey = pd.Series(ca).str.cat(pd.Series(cb), sep="|").to_numpy()
    plong = pd.DataFrame({"a": ca, "b": cb, "r": r, "t0": t0})
    month_pair = []
    for m in months[1:]:
        start = pd.Timestamp(m + "-01")
        before = ((long.t0 + pd.Timedelta(minutes=600)) <= start).to_numpy()
        e = long[before].groupby("coin").agg(n_e=("r", "size"), k_e=("r", "sum")).reset_index()
        e["s_e"] = e.k_e / e.n_e
        e = e.sort_values(["s_e", "n_e", "coin"], ascending=[False, False, True]).reset_index(drop=True)
        pk = list(e.head(TOP).coin)
        assert len(pk) == TOP and len(set(pk)) == TOP
        s = ym == m
        scored |= s
        picked |= s & (np.isin(ca, pk) | np.isin(cb, pk))
        log(f"[TALLY] picks {m}: {', '.join(pk)}")
        pb = ((plong.t0 + pd.Timedelta(minutes=600)) <= start).to_numpy()
        pe = plong[pb].groupby(["a", "b"]).agg(n_e=("r", "size"), k_e=("r", "sum")).reset_index()
        pe["s_e"] = pe.k_e / pe.n_e
        pe = pe.sort_values(["s_e", "n_e", "a", "b"], ascending=[False, False, True, True]).reset_index(drop=True)
        kk = int(math.ceil(0.01 * len(pe)))
        tp = pe.head(kk)
        assert len(tp) == kk and kk >= 1
        pairsel |= s & np.isin(pkey, (tp.a + "|" + tp.b).to_numpy())
        month_pair.append((m, len(pe), kk, int(tp.n_e.iloc[0]), float(tp.s_e.iloc[0]), int(tp.n_e.iloc[-1]), float(tp.s_e.iloc[-1])))
        log(f"[TALLY] pairs {m}: pairs with an earlier event P = {len(pe):,}; top 1% k = ceil(0.01 x P) = {kk:,}; first pair {tp.a.iloc[0]}-{tp.b.iloc[0]} ({int(tp.n_e.iloc[0]):,} earlier events, share {tp.s_e.iloc[0]:.2%}); last pair {tp.a.iloc[-1]}-{tp.b.iloc[-1]} ({int(tp.n_e.iloc[-1]):,} earlier events, share {tp.s_e.iloc[-1]:.2%})")
    rows = [("0  all events", scored), (f"1  + |z| < {SMALL}", scored & small), ("2  + >= 1 coin in that month's top 10", scored & small & picked),
            ("3  + pair in that month's top 1% of pairs", scored & small & picked & pairsel)]
    side = ("side: row 1 + pair in top 1% (no coin pick)", scored & small & pairsel)
    assert (rows[3][1] & ~rows[2][1]).sum() == 0 and (rows[2][1] & ~rows[1][1]).sum() == 0 and (rows[1][1] & ~rows[0][1]).sum() == 0 and (side[1] & ~rows[1][1]).sum() == 0
    log("")
    log(f"[TALLY] STACKED TABLE over the scored months {months[1]} .. {months[-1]}, each row inside the rows above it; points = percentage points of share")
    log(f"{'row':>40} | {'events':>9} {'reached':>8} {'share':>7} | {'vs row above':>12} {'vs row 0':>9}")
    out = []
    prev = base = None
    for lab, sel in rows:
        n, k = int(sel.sum()), int(r[sel].sum())
        assert n > 0, f"row '{lab}' has no events"
        sh = k / n
        base = sh if base is None else base
        add = "         n/a" if prev is None else f"{(sh - prev) * 100:>+12.2f}"
        v0 = "      n/a" if prev is None else f"{(sh - base) * 100:>+9.2f}"
        log(f"{lab:>40} | {n:>9,} {k:>8,} {sh:>7.2%} | {add} {v0}")
        out.append((lab, n, k, sh))
        prev = sh
    n, k = int(side[1].sum()), int(r[side[1]].sum())
    assert n > 0
    sh = k / n
    log(f"{side[0]:>40} | {n:>9,} {k:>8,} {sh:>7.2%} | {(sh - out[1][3]) * 100:>+12.2f} {(sh - out[0][3]) * 100:>+9.2f}   (vs row 1 / vs row 0)")
    log("")
    log("[TALLY] PER MONTH: row 3 (inside row 2) and the side line (inside row 1); events, reached, share")
    log(f"{'month':>8} | {'row 1 events':>12} {'row 2 events':>12} | {'row 3: events':>13} {'reached':>8} {'share':>7} | {'side: events':>12} {'reached':>8} {'share':>7}")

    def cellm(sel):
        n, k = int(sel.sum()), int(r[sel].sum())
        return n, k, ("     n/a" if n == 0 else f"{k / n:>7.2%}")

    for m in months[1:]:
        sm = ym == m
        c3, cs = cellm(sm & rows[3][1]), cellm(sm & side[1])
        log(f"{m:>8} | {int((sm & rows[1][1]).sum()):>12,} {int((sm & rows[2][1]).sum()):>12,} | {c3[0]:>13,} {c3[1]:>8,} {c3[2]} | {cs[0]:>12,} {cs[1]:>8,} {cs[2]}")
    log("")
    log("[TALLY] NOTES (no new rows): the live version of view 3 (coins) is the view 6 rule = row 2. The live version of view 5 (small |z| in the best coins) is rows 1 + 2.")
    v = pd.read_csv(VIEW6_CSV)
    tr = v[v.month == "total"].iloc[0]
    assert (out[0][1], out[0][2]) == (int(tr.base_events), int(tr.base_reached)), "row 0 differs from view 6 total baseline"
    assert (out[1][1], out[1][2]) == (int(tr.sbase_events), int(tr.sbase_reached)), "row 1 differs from view 6 total small baseline"
    assert (out[2][1], out[2][2]) == (int(tr.b_events), int(tr.b_reached)), "row 2 differs from view 6 total (b)"
    log(f"[TALLY] receipt: rows 0, 1, 2 equal the 'total' row of {VIEW6_CSV} (sha256 {sha(VIEW6_CSV)}) (baseline, small baseline, (b) >= 1 picked coin small): events and reached (asserted)")

    log("")
    log("[TALLY] CUTS TESTED THAT ADD LITTLE OUT OF SAMPLE (source log, lines read from it)")
    name, path = CUT_LOG_PAIRS
    L = [x.rstrip("\n") for x in open(path)]

    def one(key):
        hit = [i for i, x in enumerate(L) if key in x]
        assert len(hit) == 1, f"{path}: expected one line with '{key}', found {len(hit)}"
        return hit[0]

    i_sp, i_fi, i_h2 = one("Spearman rank correlation"), one("FIFTHS of the comparison set"), one("half 2: events")
    top = [x for x in L[i_fi + 2:i_fi + 7] if x.split()[0] == "5"]
    assert len(top) == 1 and L[i_fi + 1].split()[0] == "fifth", "fifths table not in the expected layout"
    log(f"  {name}: {os.path.relpath(path, REPO)} (sha256 {sha(path)})")
    for x in (L[i_sp], L[i_h2], L[i_fi], L[i_fi + 1], top[0]):
        log(f"    {x}")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[TALLY] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
