"""CORNER view 1 (planner brief 2026-12-08, agreed with the user): per pair, training months only, the number of events and the share that reached mu within 10 h.

INPUT   events_summary.parquet of the PAIR unit, search side, version v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), read from a local copy
        passed as argv[1]. The S3 key is printed. Neither the path nor the key may contain "v2_vault" (asserted). The coin-unit file is not read (the view is per pair).
        Columns read: ticker_a, ticker_b, split, label_gap, reach_10h.
ROWS    split == "train". Rows with label_gap == 1 are dropped and counted (their labels are NaN). Events are counted as stored: no episode grouping.
PER PAIR (ticker_a, ticker_b as stored; a swapped pair would be a different row, none are merged)   n_events, n_reach (reach_10h true), share = n_reach / n_events.
RULES   "over X%" means strictly greater than X%. Percentiles: numpy linear interpolation on the shares of pairs with n_events >= 30. Top / bottom 20 by share among pairs with n_events >= 30:
        a display cut only, not a rule; ties broken by larger n_events, then by ticker_a, ticker_b.
OUTPUT  log (this script's stdout, saved as corner1_pairs.log), full per-pair CSV research/model/logs/corner1/pairs_train.csv (data file: not committed).
Every number is printed by this script from the saved input file. vault_loader is not imported (asserted).
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
CSV_OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner1/pairs_train.csv"


def log(s=""):
    print(s, flush=True)


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER1] script {os.path.basename(me)} sha256 {hashlib.sha256(open(me, 'rb').read()).hexdigest()[:12]}")
    log(f"[CORNER1] input {S3_KEY}")
    log(f"[CORNER1] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {hashlib.sha256(open(src, 'rb').read()).hexdigest()[:12]}")
    d = pd.read_parquet(src, columns=["ticker_a", "ticker_b", "split", "label_gap", "reach_10h"])
    log(f"[CORNER1] rows in file {len(d):,}; split counts: " + ", ".join(f"{k} {v:,}" for k, v in d.split.value_counts().sort_index().items()))
    assert set(d.split.unique()) <= {"train", "test"}, "search file holds a split other than train / test"
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap]
    assert set(t.label_gap.unique()) <= {0}, "label_gap holds a value other than 0 / 1"
    assert t.reach_10h.notna().all(), "NaN reach_10h on a non-gap row"
    t = t.assign(r=t.reach_10h.astype(bool))
    n_ev = len(t)
    n_re = int(t.r.sum())
    log("")
    log(f"[CORNER1] train events in file: {n_train:,}")
    log(f"[CORNER1] label_gap == 1 events dropped: {n_gap:,}")
    log(f"[CORNER1] train events used: {n_ev:,}   reached mu within 10 h: {n_re:,}")
    log(f"[CORNER1] overall share (baseline) = {n_re:,} / {n_ev:,} = {n_re / n_ev:.4%}")

    g = t.groupby(["ticker_a", "ticker_b"], sort=True).agg(n_events=("r", "size"), n_reach=("r", "sum")).reset_index()
    g["share"] = g.n_reach / g.n_events
    assert int(g.n_events.sum()) == n_ev and int(g.n_reach.sum()) == n_re
    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    g.sort_values(["ticker_a", "ticker_b"]).to_csv(CSV_OUT, index=False, float_format="%.6f")
    log(f"[CORNER1] per-pair CSV written: {CSV_OUT}  ({len(g):,} rows; data file, not committed)")
    log("")
    log(f"[CORNER1] pairs with at least one used train event: {len(g):,}")
    for k in (10, 30, 100):
        log(f"[CORNER1] pairs with >= {k} events: {int((g.n_events >= k).sum()):,}")
    g30 = g[g.n_events >= 30]
    log("")
    log(f"[CORNER1] pairs with share over X (strictly greater):   all pairs ({len(g):,})  |  pairs with >= 30 events ({len(g30):,})")
    for x in (0.5, 0.6, 0.7):
        log(f"[CORNER1]   share > {int(x * 100)}%: {int((g.share > x).sum()):>7,}  |  {int((g30.share > x).sum()):>7,}")
    s = g30.share.to_numpy()
    p10, p50, p90 = np.percentile(s, [10, 50, 90])
    log("")
    log(f"[CORNER1] share among pairs with >= 30 events: median {p50:.4%}, 10th percentile {p10:.4%}, 90th percentile {p90:.4%}")
    gs = g30.sort_values(["share", "n_events", "ticker_a", "ticker_b"], ascending=[False, False, True, True]).reset_index(drop=True)
    gb = g30.sort_values(["share", "n_events", "ticker_a", "ticker_b"], ascending=[True, False, True, True]).reset_index(drop=True)
    for name, x in (("TOP 20 pairs by share (>= 30 events; display cut only)", gs.head(20)), ("BOTTOM 20 pairs by share (>= 30 events; display cut only)", gb.head(20))):
        log("")
        log(f"[CORNER1] {name}")
        log(f"{'ticker_a':>12} {'ticker_b':>12} {'n_events':>9} {'n_reach':>8} {'share':>8}")
        for r in x.itertuples():
            log(f"{r.ticker_a:>12} {r.ticker_b:>12} {r.n_events:>9,} {r.n_reach:>8,} {r.share:>8.2%}")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER1] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
