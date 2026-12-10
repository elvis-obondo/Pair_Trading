"""CORNER view A (planner brief 2026-12-09, agreed with the user): which pairs and which coins revert to mu within 10 h most, on v2, v2_b7d and v2_b14d.

INPUT   events_summary.parquet of the PAIR unit, search side, three versions, local copies passed as argv[1], argv[2], argv[3] in the order v2, v2_b7d, v2_b14d:
          s3://pair-trading-hl-289869684922/master/versions/{v2,v2_b7d,v2_b14d}/pair/events_summary.parquet
        The S3 keys and the local paths are printed with size and sha256. "vault" in a path or key stops the run (asserted). The coin-unit file is not read.
        Columns read: ticker_a, ticker_b, split, label_gap, reach_10h.
ROWS    split in {train, test} (a file holding any other split stops the run). label_gap == 1 events are dropped and counted (their labels are NaN). Events are counted as stored: no episode grouping.
        Reached = reach_10h true (the G0 label: the path reaches mu within 10 h on mids).
PAIRS   key = (ticker_a, ticker_b) as stored; a swapped pair would be a different row, none are merged. Per pair: n_events, n_reach, share = n_reach / n_events. NO minimum-event cut: the event count is shown on every row.
COINS   a coin's events = the pair events that contain it (ticker_a or ticker_b; ticker_a != ticker_b is asserted, so once per coin). The coin event total is exactly twice the pair event total (asserted and printed).
TOP 30  per dataset, for pairs and for coins: top 30 by n_reach (ties: more events, then names ascending) and top 30 by share (ties: more events, then names ascending). Display cuts, not rules.
TOTALS  per dataset: rows in file, events used, reached and share, for train, test and train + test, and the label_gap == 1 drops per split.
SIDE BY SIDE  the 30 pairs with the most reached events in v2 (same tie rule), with n_events / n_reach / share in v2, v2_b7d and v2_b14d next to them (NaN where the pair has no events in that dataset); same for coins.
        Also printed: how many of the v2 top-30 pairs are absent in each other dataset, and how many pairs of each other dataset exist only in swapped order in v2 (a check on the key).
OUTPUT  log (this script's stdout, saved as corner_viewA.log); CSVs in research/model/logs/cornerA/ (data files: not committed): <dataset>_pairs.csv, <dataset>_coins.csv (full tables, train + test),
        side_by_side_pairs.csv, side_by_side_coins.csv (the v2 top 30), totals.csv (read back by corner_tally2.py as its row-0 receipt).
Every number is printed by this script from the saved input files. vault_loader is not imported (asserted).
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

BUCKET = "s3://pair-trading-hl-289869684922/master/versions"
DATASETS = ["v2", "v2_b7d", "v2_b14d"]
OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/cornerA"
TOPN = 30


def log(s=""):
    print(s, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def load(ds, path):
    key = f"{BUCKET}/{ds}/pair/events_summary.parquet"
    assert "vault" not in path and "vault" not in key, "vault path"
    log(f"[VIEW A] {ds}: input {key}")
    log(f"[VIEW A] {ds}: local copy {path}  size {os.path.getsize(path):,} bytes  sha256 {sha(path)}")
    d = pd.read_parquet(path, columns=["ticker_a", "ticker_b", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}, f"{ds}: a split other than train / test in the search file"
    assert set(d.label_gap.unique()) <= {0, 1}, f"{ds}: label_gap holds a value other than 0 / 1"
    assert (d.ticker_a != d.ticker_b).all(), f"{ds}: a pair event with the same coin on both sides"
    tot = []
    for sp in ("train", "test"):
        s = d[d.split == sp]
        g = s.label_gap.to_numpy() == 1
        u = s[~g]
        assert u.reach_10h.notna().all(), f"{ds}: NaN reach_10h on a non-gap row"
        tot.append((ds, sp, len(s), int(g.sum()), len(u), int(u.reach_10h.astype(bool).sum())))
    u = d[d.label_gap.to_numpy() == 0]
    u = u.assign(r=u.reach_10h.astype(bool))
    tot.append((ds, "train+test", len(d), int((d.label_gap == 1).sum()), len(u), int(u.r.sum())))
    assert tot[2][2:] == tuple(a + b for a, b in zip(tot[0][2:], tot[1][2:])), f"{ds}: train + test do not add up"
    return u[["ticker_a", "ticker_b", "r"]], tot


def tables(u):
    p = u.groupby(["ticker_a", "ticker_b"], sort=True).agg(n_events=("r", "size"), n_reach=("r", "sum")).reset_index()
    p["share"] = p.n_reach / p.n_events
    cl = pd.DataFrame({"coin": np.concatenate([u.ticker_a.to_numpy(), u.ticker_b.to_numpy()]), "r": np.concatenate([u.r.to_numpy(), u.r.to_numpy()])})
    c = cl.groupby("coin", sort=True).agg(n_events=("r", "size"), n_reach=("r", "sum")).reset_index()
    c["share"] = c.n_reach / c.n_events
    assert int(p.n_events.sum()) == len(u) and int(p.n_reach.sum()) == int(u.r.sum())
    assert int(c.n_events.sum()) == 2 * len(u) and int(c.n_reach.sum()) == 2 * int(u.r.sum())
    return p, c


def rank(t, by, names):
    return t.sort_values([by, "n_events"] + names, ascending=[False, False] + [True] * len(names)).reset_index(drop=True)


def show(t, names, title):
    log("")
    log(f"[VIEW A] {title}")
    log(" ".join(f"{n:>12}" for n in names) + f" {'n_events':>9} {'n_reach':>8} {'share':>8}")
    for r in t.itertuples(index=False):
        log(" ".join(f"{getattr(r, n):>12}" for n in names) + f" {r.n_events:>9,} {r.n_reach:>8,} {r.share:>8.2%}")


def side(base, others, names, title, fn):
    top = rank(base[0], "n_reach", names).head(TOPN)
    m = top[names + ["n_events", "n_reach", "share"]].rename(columns={"n_events": "ev_v2", "n_reach": "re_v2", "share": "sh_v2"})
    for ds, t in others:
        x = t[names + ["n_events", "n_reach", "share"]].rename(columns={"n_events": f"ev_{ds}", "n_reach": f"re_{ds}", "share": f"sh_{ds}"})
        m = m.merge(x, on=names, how="left")
    assert len(m) == len(top) and (m[names].to_numpy() == top[names].to_numpy()).all()
    m.to_csv(fn, index=False, float_format="%.6f")
    log("")
    log(f"[VIEW A] {title}: the 30 with the most reached events in v2, then the same rows in v2_b7d and v2_b14d (NaN = no events there)")
    cols = [f"{p}_{ds}" for ds in DATASETS for p in ("ev", "re", "sh")]
    log(" ".join(f"{n:>12}" for n in names) + " | " + " | ".join(f"{ds:^26}" for ds in DATASETS))
    log(" ".join(f"{'':>12}" for _ in names) + " | " + " | ".join(f"{'events':>9} {'reached':>8} {'share':>7}" for _ in DATASETS))
    for r in m.itertuples(index=False):
        d = r._asdict()
        parts = []
        for ds in DATASETS:
            e, k, s = d[f"ev_{ds}"], d[f"re_{ds}"], d[f"sh_{ds}"]
            parts.append(f"{'NaN':>9} {'NaN':>8} {'NaN':>7}" if pd.isna(e) else f"{int(e):>9,} {int(k):>8,} {s:>7.2%}")
        log(" ".join(f"{d[n]:>12}" for n in names) + " | " + " | ".join(parts))
    return m


def main():
    assert len(sys.argv) == 4, "usage: corner_viewA.py <v2 events_summary> <v2_b7d events_summary> <v2_b14d events_summary>"
    me = os.path.abspath(__file__)
    log(f"[VIEW A] script {os.path.basename(me)} sha256 {sha(me)}")
    data, totals = {}, []
    for ds, p in zip(DATASETS, sys.argv[1:]):
        u, tot = load(ds, os.path.abspath(p))
        data[ds] = (u, *tables(u))
        totals += tot
    os.makedirs(OUT, exist_ok=True)

    log("")
    log("[VIEW A] TOTALS per dataset and split (events used = rows in file minus label_gap == 1 drops)")
    log(f"{'dataset':>8} {'split':>11} | {'rows in file':>12} {'gap drops':>10} {'events used':>12} {'reached':>9} {'share':>8}")
    for ds, sp, nrow, ngap, n, k in totals:
        log(f"{ds:>8} {sp:>11} | {nrow:>12,} {ngap:>10,} {n:>12,} {k:>9,} {k / n:>8.4%}")
    pd.DataFrame(totals, columns=["dataset", "split", "rows_in_file", "gap_drops", "events", "reached"]).to_csv(f"{OUT}/totals.csv", index=False)

    for ds in DATASETS:
        u, p, c = data[ds]
        p.to_csv(f"{OUT}/{ds}_pairs.csv", index=False, float_format="%.6f")
        c.to_csv(f"{OUT}/{ds}_coins.csv", index=False, float_format="%.6f")
        log("")
        log(f"[VIEW A] ===== {ds}: train + test, {len(u):,} events, {int(u.r.sum()):,} reached ({u.r.mean():.4%}) =====")
        log(f"[VIEW A] {ds}: {len(p):,} pairs with at least one event; {len(c):,} coins with at least one event")
        log(f"[VIEW A] {ds}: coin events total {int(c.n_events.sum()):,} = 2 x pair events {len(u):,} (a pair event counts once for each of its two coins; do not add coin rows to pair rows)")
        log(f"[VIEW A] {ds}: full tables written to {OUT}/{ds}_pairs.csv and {ds}_coins.csv (data files, not committed); no minimum-event cut anywhere, counts shown on every row")
        show(rank(p, "n_reach", ["ticker_a", "ticker_b"]).head(TOPN), ["ticker_a", "ticker_b"], f"{ds} PAIRS: top {TOPN} by reached count")
        show(rank(p, "share", ["ticker_a", "ticker_b"]).head(TOPN), ["ticker_a", "ticker_b"], f"{ds} PAIRS: top {TOPN} by share (no minimum events; see the event count)")
        show(rank(c, "n_reach", ["coin"]).head(TOPN), ["coin"], f"{ds} COINS: top {TOPN} by reached count")
        show(rank(c, "share", ["coin"]).head(TOPN), ["coin"], f"{ds} COINS: top {TOPN} by share (no minimum events; see the event count)")

    others_p = [(ds, data[ds][1]) for ds in DATASETS[1:]]
    others_c = [(ds, data[ds][2]) for ds in DATASETS[1:]]
    sp = side((data["v2"][1],), others_p, ["ticker_a", "ticker_b"], "SIDE BY SIDE PAIRS", f"{OUT}/side_by_side_pairs.csv")
    side((data["v2"][2],), others_c, ["coin"], "SIDE BY SIDE COINS", f"{OUT}/side_by_side_coins.csv")

    log("")
    v2k = set(zip(data["v2"][1].ticker_a, data["v2"][1].ticker_b))
    for ds in DATASETS[1:]:
        t = data[ds][1]
        k = set(zip(t.ticker_a, t.ticker_b))
        sw = sum(1 for a, b in k if (a, b) not in v2k and (b, a) in v2k)
        log(f"[VIEW A] key check {ds} vs v2: pairs {len(k):,}; in v2 as stored {len(k & v2k):,}; only in v2 as a swapped pair {sw:,}; not in v2 at all {len(k) - len(k & v2k) - sw:,}; "
            f"v2 top-{TOPN} pairs with no events here {int(sp[f'ev_{ds}'].isna().sum())}")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[VIEW A] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
