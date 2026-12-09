"""CORNER view 6 (planner brief 2026-12-08, agreed with the user): MONTHLY RE-PICK of the best coins, earlier months only. Same input and rows as views 1-5.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy passed as argv[1] (the copy view 1 downloaded;
        no new S3 read). Neither the path nor the key may contain "v2_vault" (asserted). Columns read: ticker_a, ticker_b, entry_time, abs_z, split, label_gap, reach_10h.
ROWS    split == "train"; label_gap == 1 dropped and counted; events counted as stored. t0 = entry_time + 30 min. The first/last t0 midpoint over the used events is asserted to equal 2025-09-10 19:15:00
        (the view 2 value), which confirms the same rows as views 1-5.
MONTHS  calendar months of t0 (UTC). Printed per month: first t0, last t0, events, reached, share (the month baseline over all its events). Scored months = every month from the SECOND on.
COIN EVENTS  a coin's events are every pair event where the coin is ticker_a or ticker_b; each pair event counts once for each of its two coins (as in view 3; a pair never lists the same coin twice, asserted).
NO MINIMUM-EVENT LIMITS anywhere (user rule): every coin with at least one earlier event is ranked, however few events it has; the counts are printed next to every pick.
PICK    for each scored month m: for every coin, earlier events = its coin events whose outcome is KNOWN by the month start: t0 + 10 h (600 min, for EVERY event, not t0 + minutes_to_mu) <= the first instant of
        month m (checker ruling: an event in the last 10 h of the previous month is not resolved at pick time; this is stricter than the brief's "t0 before the start of month m"). Earlier reached, earlier share = reached / events. Rank by earlier
        share DESCENDING; ties -> more earlier events first, then coin name ascending. The picked set = the TOP 10 ranked coins. (A coin with no earlier event has no share and is not ranked.)
SCORE   in month m, events with t0 in month m only, pair events:
        (a)  events with at least one picked coin (ticker_a or ticker_b is picked): events, reached, share
        (b)  (a) restricted to |z| < 2.5 ("small"; |z| = abs_z, strict less-than)
        (c)  events with BOTH coins picked: all |z|, and |z| < 2.5
        next to: the month baseline (all events of month m) and the month small baseline (all events of month m with |z| < 2.5). A share of no events is n/a.
PICKS   per scored month the 10 picked coins: rank, coin, earlier events, earlier share, month-m events (coin events with t0 in m), month-m share.
TOTAL   one pooled block over all scored months (events and reached summed over the months): (a), (b), (c) all and small, and the two baselines pooled (all events of the scored months).
OUTPUT  log (stdout, saved as corner6_repick.log); CSVs research/model/logs/corner6/repick_months.csv (one row per scored month and the pooled total) and repick_picks.csv (the picks); data files, not committed.
        vault_loader is not imported (asserted).
Every number is printed by this script from the input file.
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
CSV_DIR = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner6"
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")
TOP = 10
SMALL = 2.5


def log(s=""):
    print(s, flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def cell(n, k):
    return f"{n:>9,} {k:>8,} " + ("     n/a" if n == 0 else f"{k / n:>7.2%}")


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER6] script {os.path.basename(me)} sha256 {sha(me)}")
    log(f"[CORNER6] input {S3_KEY}")
    log(f"[CORNER6] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {sha(src)}")
    d = pd.read_parquet(src, columns=["ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap].reset_index(drop=True)
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    assert (t.ticker_a != t.ticker_b).all(), "a pair lists the same coin twice"
    z = t.abs_z.to_numpy(float)
    assert np.isfinite(z).all() and (z >= 0).all(), "abs_z not finite or negative"
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    r = t.reach_10h.astype(bool).to_numpy()
    small = z < SMALL
    ym = t0.dt.strftime("%Y-%m").to_numpy()
    months = sorted(set(ym))
    N = len(t)
    log("")
    log(f"[CORNER6] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,} (reached {int(r.sum()):,}, share {r.mean():.4%})")
    log(f"[CORNER6] first t0 {first}, last t0 {last}, midpoint {mid} (equals the view 2 midpoint, asserted)")
    log(f"[CORNER6] coin events: each pair event counts once for each of its two coins. No minimum-event limits. Small = |z| < {SMALL}. Pick = top {TOP} coins by earlier share (ties: more earlier events, then name).")
    log("")
    log("[CORNER6] MONTHS (calendar months of t0, UTC)")
    log(f"{'month':>8} | {'first t0':>19} | {'last t0':>19} | {'events':>9} {'reached':>8} {'share':>7} | {'small events':>12} {'reached':>8} {'share':>7}")
    msel = {}
    tot_n = 0
    for m in months:
        s = ym == m
        msel[m] = s
        tot_n += int(s.sum())
        log(f"{m:>8} | {str(t0[s].min()):>19} | {str(t0[s].max()):>19} | {cell(int(s.sum()), int(r[s].sum()))} | {int((s & small).sum()):>12,} {int(r[s & small].sum()):>8,} " + ("     n/a" if not (s & small).any() else f"{r[s & small].mean():>7.2%}"))
    assert tot_n == N, "months do not cover every event once"
    assert len(months) >= 2

    ca = t.ticker_a.to_numpy()
    cb = t.ticker_b.to_numpy()
    long = pd.DataFrame({"coin": np.concatenate([ca, cb]), "r": np.concatenate([r, r]), "ym": np.concatenate([ym, ym]), "t0": pd.concat([t0, t0], ignore_index=True)})
    assert len(long) == 2 * N

    month_rows, pick_rows = [], []
    pooled = {k: [0, 0] for k in ("base", "a", "c", "sbase", "b", "sc")}
    for m in months[1:]:
        start = pd.Timestamp(m + "-01")  # first instant of month m, naive UTC like t0
        before = ((long.t0 + pd.Timedelta(minutes=600)) <= start).to_numpy()  # outcome known by the month start: t0 + 10 h <= start of m, every event
        e = long[before].groupby("coin").agg(n_e=("r", "size"), k_e=("r", "sum")).reset_index()
        e["s_e"] = e.k_e / e.n_e
        e = e.sort_values(["s_e", "n_e", "coin"], ascending=[False, False, True]).reset_index(drop=True)
        pick = e.head(TOP).copy()
        assert len(pick) == TOP and pick.coin.is_unique
        cm = long[long.ym == m].groupby("coin").agg(n_m=("r", "size"), k_m=("r", "sum"))
        pick = pick.merge(cm, left_on="coin", right_index=True, how="left").fillna({"n_m": 0, "k_m": 0})
        pick["n_m"], pick["k_m"] = pick.n_m.astype(int), pick.k_m.astype(int)
        pk = set(pick.coin)
        ina, inb = np.isin(ca, list(pk)), np.isin(cb, list(pk))
        s = msel[m]
        g = {
            "base": s,
            "a": s & (ina | inb),
            "c": s & ina & inb,
            "sbase": s & small,
            "b": s & small & (ina | inb),
            "sc": s & small & ina & inb,
        }
        assert (g["c"] & ~g["a"]).sum() == 0 and (g["b"] & ~g["a"]).sum() == 0 and (g["sc"] & ~g["c"]).sum() == 0
        res = {k: (int(v.sum()), int(r[v].sum())) for k, v in g.items()}
        for k, (n, kk) in res.items():
            pooled[k][0] += n
            pooled[k][1] += kk
        n_rows_before = int(e.n_e.sum())
        assert n_rows_before == int(before.sum())
        log("")
        log(f"[CORNER6] MONTH {m}: coins ranked from events whose outcome is known by {m}-01, t0 + 10 h <= {m}-01 (coins with an earlier event: {len(e):,}; earlier coin-event rows {n_rows_before:,})")
        log(f"{'':>34} | {'events':>9} {'reached':>8} {'share':>7}")
        for lab, key in (("month baseline (all events)", "base"), ("(a) >= 1 picked coin", "a"), ("(c) both coins picked", "c"),
                         (f"month small baseline (|z| < {SMALL})", "sbase"), ("(b) >= 1 picked coin, small", "b"), ("(c) both coins picked, small", "sc")):
            log(f"{lab:>34} | {cell(*res[key])}")
        log(f"  picks (top {TOP} by earlier share; earlier = coin events with t0 + 10 h <= {m}-01; month = coin events in {m}):")
        log(f"  {'rank':>4} {'coin':>10} | {'earlier events':>14} {'earlier share':>13} | {'month events':>12} {'month share':>11}")
        for i, p in enumerate(pick.itertuples(), 1):
            log(f"  {i:>4} {p.coin:>10} | {p.n_e:>14,} {p.s_e:>13.2%} | {p.n_m:>12,} " + ("         n/a" if p.n_m == 0 else f"{p.k_m / p.n_m:>11.2%}"))
            pick_rows.append({"month": m, "rank": i, "coin": p.coin, "earlier_events": int(p.n_e), "earlier_reached": int(p.k_e), "earlier_share": p.s_e,
                              "month_events": p.n_m, "month_reached": p.k_m, "month_share": (p.k_m / p.n_m) if p.n_m else np.nan})
        row = {"month": m}
        for k, (n, kk) in res.items():
            row.update({f"{k}_events": n, f"{k}_reached": kk, f"{k}_share": (kk / n) if n else np.nan})
        month_rows.append(row)

    log("")
    log(f"[CORNER6] TOTAL over the scored months {months[1]} .. {months[-1]} ({len(months) - 1} months), events and reached pooled")
    log(f"{'':>34} | {'events':>9} {'reached':>8} {'share':>7}")
    row = {"month": "total"}
    for lab, key in (("pooled baseline (all events)", "base"), ("(a) >= 1 picked coin", "a"), ("(c) both coins picked", "c"),
                     (f"pooled small baseline (|z| < {SMALL})", "sbase"), ("(b) >= 1 picked coin, small", "b"), ("(c) both coins picked, small", "sc")):
        n, kk = pooled[key]
        log(f"{lab:>34} | {cell(n, kk)}")
        row.update({f"{key}_events": n, f"{key}_reached": kk, f"{key}_share": (kk / n) if n else np.nan})
    month_rows.append(row)
    assert pooled["base"][0] == N - int(msel[months[0]].sum()), "pooled baseline events differ from the events after the first month"

    os.makedirs(CSV_DIR, exist_ok=True)
    pd.DataFrame(month_rows).to_csv(os.path.join(CSV_DIR, "repick_months.csv"), index=False, float_format="%.6f")
    pd.DataFrame(pick_rows).to_csv(os.path.join(CSV_DIR, "repick_picks.csv"), index=False, float_format="%.6f")
    log("")
    log(f"[CORNER6] CSVs written: {CSV_DIR}/repick_months.csv ({len(month_rows)} rows), {CSV_DIR}/repick_picks.csv ({len(pick_rows)} rows); data files, not committed")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER6] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
