"""CORNER view B (planner brief 2026-12-09, user's choice): the top reverting pairs of view A, month by month, on v2, v2_b7d and v2_b14d.

INPUT   the same three local copies of the pair-unit events_summary.parquet as view A (no new S3 read), argv[1..3] in the order v2, v2_b7d, v2_b14d:
          s3://pair-trading-hl-289869684922/master/versions/{v2,v2_b7d,v2_b14d}/pair/events_summary.parquet
        "vault" in a path or key stops the run (asserted). Columns read: ticker_a, ticker_b, entry_time, split, label_gap, reach_10h.
ROWS    split in {train, test} (any other split stops the run); label_gap == 1 dropped and counted; events as stored. Reached = reach_10h true (G0, mids).
MONTH   calendar month (UTC) of t0 = entry_time + 30 min, as in the earlier corner tally. December 2025 is one column across train and test. "Train months" / "test months" below mean the events whose
        stored split is train / test (the split cuts inside December, so December holds both).
PAIRS   per dataset ITS OWN top 30 pairs by reached count, over all train + test events: key (ticker_a, ticker_b) as stored; ties: more events, then ticker_a, ticker_b ascending (view A's rule).
        Asserted equal to the same ranking recomputed from view A's CSV research/model/logs/cornerA/<dataset>_pairs.csv, and each pair's n_events / n_reach equal to that CSV.
        THE 30 WERE PICKED ON ALL MONTHS TOGETHER, so this view is DESCRIPTIVE (look-back), not a live rule. This sentence is printed in the log.
TABLES  per dataset (no minimum-event cut anywhere; counts are shown):
        1. MONTHS: per month, all events, reached, baseline share, and the train / test event counts.
        2. SHARE table: top-30 pair rows x month columns, share = reached / events in that pair-month, NaN where the pair has no events that month; final row = the month's baseline share (all events of the dataset).
        3. EVENTS table: the matching pair-month event counts (0 where none); final row = the month's all-event count.
        4. PER PAIR: months with events; months with share strictly above that month's baseline (among its months with events); best and worst month share (ties: more events in the month, then the
           earlier month), each printed with the month and its event count; train share and test share (pooled over the pair's events with that split) with the event counts.
        5. POOLED LINE: the 30 pairs' pooled events, reached and share in train months and in test months, next to the dataset's baseline share in train months and in test months (all events with that split).
OUTPUT  log (stdout, saved as corner_viewB.log); CSVs in research/model/logs/cornerB/ (data, not committed): <dataset>_share.csv, <dataset>_events.csv, <dataset>_pairstats.csv, <dataset>_months.csv, pooled.csv.
Every number is printed by this script from the saved input files. vault_loader is not imported (asserted).
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

BUCKET = "s3://pair-trading-hl-289869684922/master/versions"
DATASETS = ["v2", "v2_b7d", "v2_b14d"]
REPO = "/Users/elvisobondo/Pair_Trading"
VIEWA = f"{REPO}/research/model/logs/cornerA"
OUT = f"{REPO}/research/model/logs/cornerB"
TOPN = 30


def log(s=""):
    print(s, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def rank(t):
    return t.sort_values(["n_reach", "n_events", "ticker_a", "ticker_b"], ascending=[False, False, True, True]).reset_index(drop=True)


def pct(x):
    return "  NaN" if pd.isna(x) else f"{x * 100:5.1f}"


def run(ds, path):
    key = f"{BUCKET}/{ds}/pair/events_summary.parquet"
    assert "vault" not in path and "vault" not in key, "vault path"
    log("")
    log(f"[VIEW B] ===================== {ds} =====================")
    log(f"[VIEW B] {ds}: input {key}")
    log(f"[VIEW B] {ds}: local copy {path}  size {os.path.getsize(path):,} bytes  sha256 {sha(path)}")
    d = pd.read_parquet(path, columns=["ticker_a", "ticker_b", "entry_time", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}, f"{ds}: a split other than train / test"
    assert set(d.label_gap.unique()) <= {0, 1}
    n_file = len(d)
    gap = d.label_gap.to_numpy() == 1
    u = d[~gap].reset_index(drop=True)
    assert u.reach_10h.notna().all()
    assert (u.ticker_a != u.ticker_b).all()
    u = u.assign(r=u.reach_10h.astype(bool), month=(u.entry_time + pd.Timedelta(minutes=30)).dt.strftime("%Y-%m"))
    months = sorted(u.month.unique())
    log(f"[VIEW B] {ds}: rows in file {n_file:,}; label_gap == 1 dropped {int(gap.sum()):,}; events used {len(u):,}; reached {int(u.r.sum()):,} ({u.r.mean():.4%})")
    log(f"[VIEW B] {ds}: months of t0 (UTC): {months[0]} .. {months[-1]} ({len(months)} months): {', '.join(months)}")

    p = u.groupby(["ticker_a", "ticker_b"], sort=True).agg(n_events=("r", "size"), n_reach=("r", "sum")).reset_index()
    top = rank(p).head(TOPN)
    ref = pd.read_csv(f"{VIEWA}/{ds}_pairs.csv")
    ref_top = rank(ref).head(TOPN)
    assert (top[["ticker_a", "ticker_b", "n_events", "n_reach"]].to_numpy() == ref_top[["ticker_a", "ticker_b", "n_events", "n_reach"]].to_numpy()).all(), f"{ds}: top 30 differs from view A"
    log(f"[VIEW B] {ds}: the top {TOPN} pairs by reached count (view A's list and tie order) equal the same ranking from {VIEWA}/{ds}_pairs.csv (sha256 {sha(f'{VIEWA}/{ds}_pairs.csv')}), events and reached included (asserted)")
    log("[VIEW B] NOTE: the 30 pairs were picked on all months together (train + test), so this view is DESCRIPTIVE (look-back), not a live rule.")
    names = [f"{a}-{b}" for a, b in zip(top.ticker_a, top.ticker_b)]
    pair_idx = pd.MultiIndex.from_frame(top[["ticker_a", "ticker_b"]])
    sel = pd.MultiIndex.from_frame(u[["ticker_a", "ticker_b"]]).isin(pair_idx)
    t = u[sel].assign(pair=lambda x: x.ticker_a + "-" + x.ticker_b)

    # months table
    mt = u.groupby("month").agg(events=("r", "size"), reached=("r", "sum")).reindex(months)
    mt["share"] = mt.reached / mt.events
    mt["train_events"] = u[u.split == "train"].groupby("month").size().reindex(months).fillna(0).astype(int)
    mt["test_events"] = u[u.split == "test"].groupby("month").size().reindex(months).fillna(0).astype(int)
    assert (mt.train_events + mt.test_events == mt.events).all() and int(mt.events.sum()) == len(u)
    mt.to_csv(f"{OUT}/{ds}_months.csv", float_format="%.6f")
    log("")
    log(f"[VIEW B] {ds} 1. MONTHS (all events of the dataset; baseline share = reached / events)")
    log(f"{'month':>8} | {'events':>9} {'reached':>9} {'baseline':>9} | {'train events':>12} {'test events':>12}")
    for m, r in mt.iterrows():
        log(f"{m:>8} | {int(r.events):>9,} {int(r.reached):>9,} {r.share:>9.2%} | {int(r.train_events):>12,} {int(r.test_events):>12,}")

    # pair x month
    E = t.groupby(["pair", "month"]).size().unstack("month").reindex(index=names, columns=months)
    R = t[t.r].groupby(["pair", "month"]).size().unstack("month").reindex(index=names, columns=months).fillna(0).where(E.notna())
    assert int(E.fillna(0).to_numpy().sum()) == int(top.n_events.sum()), f"{ds}: pair-month events do not add up to the pair totals"
    assert int(R.fillna(0).to_numpy().sum()) == int(top.n_reach.sum()), f"{ds}: pair-month reached do not add up to the pair totals"
    S = R / E
    base = mt.share.to_numpy()
    S.to_csv(f"{OUT}/{ds}_share.csv", float_format="%.6f")
    E0 = E.fillna(0).astype(int)
    E0.to_csv(f"{OUT}/{ds}_events.csv")
    short = [m[2:] for m in months]
    log("")
    log(f"[VIEW B] {ds} 2. SHARE table, percent reached within 10 h; rows = the 30 pairs (view A order), columns = months (yy-mm); NaN = no events that pair-month; last row = the month's baseline over all events")
    log(f"{'pair':>20} | " + " ".join(f"{m:>5}" for m in short))
    for nm in names:
        log(f"{nm:>20} | " + " ".join(pct(S.loc[nm, m]) for m in months))
    log(f"{'BASELINE (all events)':>20} | " + " ".join(pct(x) for x in base))
    log("")
    log(f"[VIEW B] {ds} 3. EVENTS table: events per pair-month (0 = none); last row = the month's all-event count")
    log(f"{'pair':>20} | " + " ".join(f"{m:>5}" for m in short) + " |  total")
    for nm in names:
        log(f"{nm:>20} | " + " ".join(f"{int(E0.loc[nm, m]):>5,}" for m in months) + f" | {int(E0.loc[nm].sum()):>6,}")
    log(f"{'ALL EVENTS (thousands)':>20} | " + " ".join(f"{x / 1000:>5.0f}" for x in mt.events) + f" | {int(mt.events.sum()):>6,}")

    # per pair stats
    rows = []
    tr = t[t.split == "train"].groupby("pair").agg(n=("r", "size"), k=("r", "sum")).reindex(names).fillna(0)
    te = t[t.split == "test"].groupby("pair").agg(n=("r", "size"), k=("r", "sum")).reindex(names).fillna(0)
    for nm in names:
        s = S.loc[nm]
        has = E.loc[nm].notna().to_numpy()
        above = int((s.to_numpy()[has] > base[has]).sum())
        cand = [(m, float(s[m]), int(E.loc[nm, m])) for m in months if has[months.index(m)]]
        best = sorted(cand, key=lambda x: (-x[1], -x[2], x[0]))[0]
        worst = sorted(cand, key=lambda x: (x[1], -x[2], x[0]))[0]
        rows.append(dict(pair=nm, n_events=int(E0.loc[nm].sum()), n_reach=int(R.loc[nm].fillna(0).sum()), months_with_events=int(has.sum()), months_above_baseline=above,
                         best_month=best[0], best_share=best[1], best_events=best[2], worst_month=worst[0], worst_share=worst[1], worst_events=worst[2],
                         train_events=int(tr.loc[nm, "n"]), train_reach=int(tr.loc[nm, "k"]), test_events=int(te.loc[nm, "n"]), test_reach=int(te.loc[nm, "k"])))
    ps = pd.DataFrame(rows)
    ps["train_share"] = ps.train_reach / ps.train_events.replace(0, np.nan)
    ps["test_share"] = ps.test_reach / ps.test_events.replace(0, np.nan)
    assert (ps.train_events + ps.test_events == ps.n_events).all()
    ps.to_csv(f"{OUT}/{ds}_pairstats.csv", index=False, float_format="%.6f")
    log("")
    log(f"[VIEW B] {ds} 4. PER PAIR (months above = months with share strictly above that month's baseline; best / worst month show the month and its event count; train / test = events with that stored split)")
    log(f"{'pair':>20} | {'events':>6} {'reach':>5} | {'months':>6} {'above':>5} | {'best month':>22} | {'worst month':>22} | {'train: events share':>20} | {'test: events share':>19}")
    for r in ps.itertuples():
        b = f"{r.best_month} {r.best_share:>7.2%} (n {r.best_events})"
        w = f"{r.worst_month} {r.worst_share:>7.2%} (n {r.worst_events})"
        trs = "NaN" if np.isnan(r.train_share) else f"{r.train_share:.2%}"
        tes = "NaN" if np.isnan(r.test_share) else f"{r.test_share:.2%}"
        log(f"{r.pair:>20} | {r.n_events:>6,} {r.n_reach:>5,} | {r.months_with_events:>6} {r.months_above_baseline:>5} | {b:>22} | {w:>22} | {r.train_events:>8,} {trs:>11} | {r.test_events:>8,} {tes:>10}")

    # pooled line
    out = []
    ua = u.groupby("split").agg(n=("r", "size"), k=("r", "sum"))
    for sp in ("train", "test"):
        n, k = int(ps[f"{sp}_events"].sum()), int(ps[f"{sp}_reach"].sum())
        bn, bk = int(ua.loc[sp, "n"]), int(ua.loc[sp, "k"])
        out.append((ds, sp, n, k, bn, bk))
    log("")
    log(f"[VIEW B] {ds} 5. POOLED: the 30 pairs' events in train months vs test months, against the dataset baseline (all events with that split)")
    for _, sp, n, k, bn, bk in out:
        log(f"[VIEW B] {ds} {sp:>5}: 30 pairs {n:>8,} events, {k:>7,} reached, share {k / n:.2%}   |   baseline {bn:>9,} events, {bk:>9,} reached, share {bk / bn:.2%}   |   difference {(k / n - bk / bn) * 100:+.2f} points")
    return out


def main():
    assert len(sys.argv) == 4, "usage: corner_viewB.py <v2 events_summary> <v2_b7d events_summary> <v2_b14d events_summary>"
    me = os.path.abspath(__file__)
    log(f"[VIEW B] script {os.path.basename(me)} sha256 {sha(me)}")
    os.makedirs(OUT, exist_ok=True)
    pooled = []
    for ds, p in zip(DATASETS, sys.argv[1:]):
        pooled += run(ds, os.path.abspath(p))
    pd.DataFrame(pooled, columns=["dataset", "split", "top30_events", "top30_reached", "baseline_events", "baseline_reached"]).to_csv(f"{OUT}/pooled.csv", index=False)
    log("")
    log(f"[VIEW B] CSVs written to {OUT}/ (data files, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("[VIEW B] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
