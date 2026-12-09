"""CORNER view 9 (planner brief 2026-12-08, user decision: views "pair fit quality" and "first vs repeats" bundled in ONE script). Same rows as views 1-8. No minimum-event limits. Vault never opened.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy argv[1]; events.parquet of the same unit
        (s3://.../v2/pair/events.parquet), local copy argv[2] (no new S3 read): r2, sigma, beta (values FROZEN AT ENTRY, from the 96-bar fit) and the signed z. Rows of events.parquet equal the summary's by position,
        asserted for every row (event_id, tickers, entry_time; |z| on the used events to 1e-9). Neither path nor key may contain "v2_vault" (asserted).
        View 6's CSV research/model/logs/corner6/repick_months.csv (total row) is read as a receipt for the tally rows 1 and 2 (its sha256 is printed).
ROWS    split == "train"; label_gap == 1 dropped and counted; events as stored. t0 = entry_time + 30 min. Halves as in views 2-8: midpoint over the used events, asserted to equal 2025-09-10 19:15:00; half 1: t0 < midpoint,
        half 2: t0 >= midpoint. Columns of the tables: events, reached, share for all |z| and for |z| < 2.5 (strict, abs_z), next to the baseline (all used events).
PART A  PAIR FIT QUALITY. Three variables, each at entry from the 96-bar fit: r2; sigma in % (= sigma x 100, the sd of the spread, a log change); |beta| (absolute value of the hedge ratio). Per variable: FIFTHS of the used events:
        cut points = the 20th, 40th, 60th, 80th percentiles of the variable over the used events (all train months; numpy linear interpolation), printed (r2 as is, sigma in %, |beta| as is). Fifth 1 = value < c1,
        fifth 2 = c1 <= value < c2, ..., fifth 5 = value >= c4. Assigned by VALUE, so sizes can differ; they are printed. An event with a NaN value would be listed in a "missing" row and not in any fifth.
        The SAME cut points are used for the half tables. THE FIFTHS ARE CUT ON ALL TRAIN MONTHS: THEY ARE A DESCRIPTION OF THE DATA, NOT A LIVE RULE (a live rule would cut on earlier months only).
PART B  FIRST vs REPEATS, at pair level. Pair = (ticker_a, ticker_b) as stored (views 1-2); events are the used events only, ordered by t0 within the pair (no pair has two events at one t0, asserted).
        An event is a REPEAT if the same pair had an earlier event with t0_prev > t0 - 10 h (600 min), that is, the immediately previous event of the pair is less than 600 min earlier (strict; exactly 600 min = FIRST);
        otherwise FIRST. (The latest earlier event is the one that decides: if any earlier event is within 10 h, the latest is.) REPEATS are split by the sign of z compared with THAT PREVIOUS event of the pair:
        SAME SIGN (z >= 0 for both, or z < 0 for both) and OPPOSITE SIGN. Signed z from events.parquet.
        CHAIN = events of a pair each within 10 h of the previous one (the same gap rule). RANK within a chain: 1st (= FIRST), 2nd, 3rd-5th, 6th and later. Events before the first used event (pairs' earlier history before 2025-06-01)
        are not visible: an event whose earlier history is outside the used rows counts as FIRST.
        Tables: FIRST, REPEAT, REPEAT same sign, REPEAT opposite sign; then rank 1st, 2nd, 3rd-5th, 6th+ (groups add to the baseline, asserted); all train months, half 1, half 2.
        FIRST INSIDE THE TALLY ROWS: the tally's row 1 (events of the scored months Jul-Dec 2025 with |z| < 2.5) and row 2 (row 1 with at least one coin in that month's top 10; view 6 rule with the t0 + 10 h look-ahead cut,
        re-implemented here, no minimum), asserted equal to view 6's total row (sbase and b: events and reached). For each of the two rows: events, reached, share of the row, of which FIRST and of which REPEAT.
OUTPUT  log (stdout, saved as corner9_fit_repeats.log); CSVs research/model/logs/corner9/fit_fifths.csv and repeats.csv (data files, not committed). vault_loader is not imported (asserted).
Every number is printed by this script from the input files.
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S3_SUM = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
S3_EV = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events.parquet"
V6_CSV = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner6/repick_months.csv"
CSV_DIR = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner9"
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")
SMALL = 2.5
WINDOW = 600
TOP = 10


def log(s=""):
    print(s, flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def stats(r, mask, small):
    return [(int(sel.sum()), int(r[sel].sum())) for sel in (mask, mask & small)]


def line(label, st):
    cells = " | ".join(f"{n:>9,} {k:>8,} " + ("     n/a" if n == 0 else f"{k / n:>7.2%}") for n, k in st)
    return f"{label:>40} | {cells}"


def main():
    p_sum, p_ev = (os.path.abspath(a) for a in sys.argv[1:3])
    for p in (p_sum, p_ev):
        assert "v2_vault" not in p, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER9] script {os.path.basename(me)} sha256 {sha(me)}")
    log(f"[CORNER9] summary {S3_SUM}  local sha256 {sha(p_sum)}")
    log(f"[CORNER9] geometry {S3_EV}  local size {os.path.getsize(p_ev):,} bytes sha256 {sha(p_ev)}")
    log(f"[CORNER9] view 6 CSV (receipt for the tally rows): {V6_CSV}  sha256 {sha(V6_CSV)}")

    s = pd.read_parquet(p_sum, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    assert (s.event_id.to_numpy() == np.arange(len(s))).all()
    g = pq.read_table(p_ev, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "z", "r2", "sigma", "beta"]).to_pandas()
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
    assert (t.ticker_a != t.ticker_b).all()
    zs = ge.z.to_numpy(float)
    assert np.abs(np.abs(zs) - t.abs_z.to_numpy(float)).max() < 1e-9, "|z| differs between events.parquet and the summary"
    N = len(t)
    zabs = t.abs_z.to_numpy(float)
    assert np.isfinite(zabs).all() and (zabs >= 0).all() and np.isfinite(zs).all()
    small = zabs < SMALL
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    h2 = (t0 >= mid).to_numpy()
    r = t.reach_10h.astype(bool).to_numpy()
    ym = t0.dt.strftime("%Y-%m").to_numpy()
    months = sorted(set(ym))
    log("")
    log(f"[CORNER9] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,} (reached {int(r.sum()):,}, share {r.mean():.4%})")
    log(f"[CORNER9] first t0 {first}, last t0 {last}, midpoint {mid} (equals the view 2 midpoint, asserted)")

    hdr = f"{'':>40} | {'all |z|':^29} | {'|z| < ' + str(SMALL):^29}\n{'':>40} | {'events':>9} {'reached':>8} {'share':>7} | {'events':>9} {'reached':>8} {'share':>7}"
    recs_a, recs_b = [], []

    def rec(lst, period, table, label, st):
        lst.append({"period": period, "table": table, "row": label.strip(), "events_all": st[0][0], "reached_all": st[0][1], "share_all": (st[0][1] / st[0][0]) if st[0][0] else np.nan,
                    "events_small": st[1][0], "reached_small": st[1][1], "share_small": (st[1][1] / st[1][0]) if st[1][0] else np.nan})

    # ---------------- PART A
    log("")
    log("[CORNER9] PART A: PAIR FIT QUALITY. Values frozen at entry (96-bar fit). Fifths are cut on ALL TRAIN MONTHS: a description of the data, NOT a live rule (a live rule would cut on earlier months only).")
    variables = [("r2", ge.r2.to_numpy(float), 1.0, "r2 of the fit"), ("sigma", ge.sigma.to_numpy(float), 100.0, "sigma in % (sd of the spread, x100)"), ("|beta|", np.abs(ge.beta.to_numpy(float)), 1.0, "|beta| (absolute hedge ratio)")]
    for vname, vals, mult, vdesc in variables:
        ok = np.isfinite(vals)
        cuts = np.percentile(vals[ok], [20, 40, 60, 80])
        fifth = np.full(N, -1)
        fifth[ok] = np.searchsorted(cuts, vals[ok], side="right")
        log("")
        log(f"[CORNER9] {vdesc}: events with a value {int(ok.sum()):,} of {N:,} (missing {int((~ok).sum()):,}); min {vals[ok].min() * mult:.6g}, median {np.median(vals[ok]) * mult:.6g}, max {vals[ok].max() * mult:.6g}")
        log(f"[CORNER9] {vname} FIFTH cut points (20th, 40th, 60th, 80th percentile): " + ", ".join(f"{c * mult:.6g}" for c in cuts) + "  (the same cut points in the half tables)")
        for pname, psel in (("all train months", np.ones(N, bool)), ("half 1", ~h2), ("half 2", h2)):
            log("")
            log(f"[CORNER9] FIFTHS of {vname}, {pname}")
            log(hdr)
            base = stats(r, psel, small)
            log(line("BASELINE (all used events)", base))
            rec(recs_a, pname, f"{vname} fifths", "BASELINE", base)
            tot = [0, 0, 0, 0]
            for i in range(5):
                lab = f"fifth {i + 1}" + (" (lowest)" if i == 0 else " (highest)" if i == 4 else "")
                st = stats(r, psel & (fifth == i), small)
                log(line(lab, st))
                rec(recs_a, pname, f"{vname} fifths", f"fifth {i + 1}", st)
                tot = [tot[0] + st[0][0], tot[1] + st[0][1], tot[2] + st[1][0], tot[3] + st[1][1]]
            st = stats(r, psel & (fifth < 0), small)
            if st[0][0]:
                log(line("missing value", st))
                rec(recs_a, pname, f"{vname} fifths", "missing value", st)
            assert [tot[0] + st[0][0], tot[1] + st[0][1], tot[2] + st[1][0], tot[3] + st[1][1]] == [base[0][0], base[0][1], base[1][0], base[1][1]], "fifths do not add to the baseline"

    # ---------------- PART B
    ca, cb = t.ticker_a.to_numpy(), t.ticker_b.to_numpy()
    t0m = t0.to_numpy().astype("datetime64[m]").astype(np.int64)
    code = pd.factorize(pd.Series(ca).str.cat(pd.Series(cb), sep="|"))[0]
    order = np.lexsort((t0m, code))
    cs, ts, zs_sorted = code[order], t0m[order], zs[order]
    same_pair = cs[1:] == cs[:-1]
    dt = ts[1:] - ts[:-1]
    assert (dt[same_pair] > 0).all(), "a pair has two events at one t0 (or the order is wrong)"
    rep_s = np.zeros(N, bool)
    rep_s[1:] = same_pair & (dt < WINDOW)
    same_sign_s = np.zeros(N, bool)
    same_sign_s[1:] = rep_s[1:] & ((zs_sorted[1:] >= 0) == (zs_sorted[:-1] >= 0))
    chain = np.cumsum(~rep_s)
    rank_s = pd.Series(np.zeros(N)).groupby(chain).cumcount().to_numpy() + 1
    rep, same_sign, rank = np.zeros(N, bool), np.zeros(N, bool), np.zeros(N, int)
    rep[order], same_sign[order], rank[order] = rep_s, same_sign_s, rank_s
    opp_sign = rep & ~same_sign
    first_ev = ~rep
    assert (rank[first_ev] == 1).all() and (rank[rep] >= 2).all()
    log("")
    log("[CORNER9] PART B: FIRST vs REPEATS at pair level. REPEAT = the same pair had an earlier event less than 600 min (10 h) before t0 (strict); SAME / OPPOSITE sign of z vs the immediately previous event of the pair.")
    log(f"[CORNER9] pairs with at least one used event: {len(np.unique(code)):,}; chains = FIRST events: {int(first_ev.sum()):,}; REPEAT events: {int(rep.sum()):,}; longest chain: {int(rank.max()):,} events")
    groups = [("FIRST", first_ev), ("REPEAT", rep), ("  REPEAT same sign as the previous", rep & same_sign), ("  REPEAT opposite sign", opp_sign)]
    ranks = [("rank 1st (= FIRST)", rank == 1), ("rank 2nd", rank == 2), ("rank 3rd-5th", (rank >= 3) & (rank <= 5)), ("rank 6th and later", rank >= 6)]
    assert (first_ev | rep).all() and not (first_ev & rep).any() and not ((rep & same_sign) & opp_sign).any()
    assert ((rep & same_sign).sum() + opp_sign.sum()) == rep.sum() and sum(int(x.sum()) for _, x in ranks) == N
    for pname, psel in (("all train months", np.ones(N, bool)), ("half 1", ~h2), ("half 2", h2)):
        log("")
        log(f"[CORNER9] FIRST vs REPEATS, {pname}")
        log(hdr)
        base = stats(r, psel, small)
        log(line("BASELINE (all used events)", base))
        rec(recs_b, pname, "first vs repeats", "BASELINE", base)
        for lab, sel in groups:
            st = stats(r, psel & sel, small)
            log(line(lab, st))
            rec(recs_b, pname, "first vs repeats", lab, st)
        fr = [stats(r, psel & first_ev, small), stats(r, psel & rep, small)]
        assert [fr[0][0][0] + fr[1][0][0], fr[0][0][1] + fr[1][0][1], fr[0][1][0] + fr[1][1][0], fr[0][1][1] + fr[1][1][1]] == [base[0][0], base[0][1], base[1][0], base[1][1]], "FIRST + REPEAT do not add to the baseline"
        log("")
        log(f"[CORNER9] RANK within a chain, {pname}")
        log(hdr)
        log(line("BASELINE (all used events)", base))
        tot = [0, 0, 0, 0]
        for lab, sel in ranks:
            st = stats(r, psel & sel, small)
            log(line(lab, st))
            rec(recs_b, pname, "rank in chain", lab, st)
            tot = [tot[0] + st[0][0], tot[1] + st[0][1], tot[2] + st[1][0], tot[3] + st[1][1]]
        assert tot == [base[0][0], base[0][1], base[1][0], base[1][1]], "ranks do not add to the baseline"

    # ---- FIRST inside the tally rows
    long = pd.DataFrame({"coin": np.concatenate([ca, cb]), "r": np.concatenate([r, r]), "t0": pd.concat([t0, t0], ignore_index=True)})
    scored = np.zeros(N, bool)
    picked = np.zeros(N, bool)
    for m in months[1:]:
        start = pd.Timestamp(m + "-01")
        before = ((long.t0 + pd.Timedelta(minutes=600)) <= start).to_numpy()
        e = long[before].groupby("coin").agg(n_e=("r", "size"), k_e=("r", "sum")).reset_index()
        e["s_e"] = e.k_e / e.n_e
        e = e.sort_values(["s_e", "n_e", "coin"], ascending=[False, False, True]).reset_index(drop=True)
        pk = list(e.head(TOP).coin)
        assert len(pk) == TOP and len(set(pk)) == TOP
        sm = ym == m
        scored |= sm
        picked |= sm & (np.isin(ca, pk) | np.isin(cb, pk))
    row1, row2 = scored & small, scored & small & picked
    v6 = pd.read_csv(V6_CSV)
    tr = v6[v6.month == "total"].iloc[0]
    assert (int(row1.sum()), int(r[row1].sum())) == (int(tr.sbase_events), int(tr.sbase_reached)), "tally row 1 differs from view 6 total small baseline"
    assert (int(row2.sum()), int(r[row2].sum())) == (int(tr.b_events), int(tr.b_reached)), "tally row 2 differs from view 6 total (b)"
    log("")
    log(f"[CORNER9] FIRST EVENTS INSIDE THE TALLY ROWS (scored months {months[1]} .. {months[-1]}); rows 1 and 2 equal view 6's total row (asserted). FIRST = a separate trade; REPEAT = an event while an earlier one of the pair is within 10 h.")
    log(f"{'':>40} | {'events':>9} {'reached':>8} {'share':>7}")
    for rname, rsel in (("tally row 1: + |z| < 2.5", row1), ("tally row 2: + >= 1 coin in the top 10", row2)):
        for lab, sel in (("all events of the row", rsel), ("  of which FIRST", rsel & first_ev), ("  of which REPEAT", rsel & rep)):
            n, k = int(sel.sum()), int(r[sel].sum())
            log(f"{(rname + ' | ' + lab.strip()):>40} | {n:>9,} {k:>8,} " + ("     n/a" if n == 0 else f"{k / n:>7.2%}"))
            recs_b.append({"period": "scored months", "table": "tally rows", "row": f"{rname} | {lab.strip()}", "events_all": n, "reached_all": k, "share_all": (k / n) if n else np.nan,
                           "events_small": np.nan, "reached_small": np.nan, "share_small": np.nan})
        assert int((rsel & first_ev).sum()) + int((rsel & rep).sum()) == int(rsel.sum())

    os.makedirs(CSV_DIR, exist_ok=True)
    pd.DataFrame(recs_a).to_csv(os.path.join(CSV_DIR, "fit_fifths.csv"), index=False, float_format="%.6f")
    pd.DataFrame(recs_b).to_csv(os.path.join(CSV_DIR, "repeats.csv"), index=False, float_format="%.6f")
    log("")
    log(f"[CORNER9] CSVs written: {CSV_DIR}/fit_fifths.csv ({len(recs_a)} rows), {CSV_DIR}/repeats.csv ({len(recs_b)} rows); data files, not committed")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER9] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
