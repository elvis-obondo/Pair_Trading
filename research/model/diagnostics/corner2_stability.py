"""CORNER view 2 (planner brief 2026-12-08, agreed with the user): does a good pair stay good? Train events split into two halves by date; per pair and half the share that reached mu within 10 h.

INPUT   Same file and rows as view 1: events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy passed as argv[1]
        (the copy view 1 downloaded; no new S3 read). Neither the path nor the key may contain "v2_vault" (asserted). Columns read: ticker_a, ticker_b, entry_time, split, label_gap, reach_10h.
ROWS    split == "train"; label_gap == 1 dropped and counted; events counted as stored (no episode grouping). t0 = entry_time + 30 min (the close of the trigger bar; the same t0 the split uses).
HALVES  first t0 and last t0 of the USED train events (after the gap drop); midpoint = first + (last - first) / 2. Half 1: t0 < midpoint. Half 2: t0 >= midpoint.
PER PAIR AND HALF (ticker_a, ticker_b as stored)  n_events, n_reach, share = n_reach / n_events.
COMPARISON SET  pairs with n_events >= 30 in BOTH halves. Also printed: pairs with >= 30 events in exactly one half.
FIFTHS  comparison set sorted by first-half share ascending (ties: larger first-half n_events first, then ticker_a, ticker_b), cut into 5 groups by numpy.array_split (sizes differ by at most 1; the larger groups come first).
        Per fifth: pairs, pooled first-half share (sum reach / sum events), pooled second-half share, and the second-half baseline (all train events of half 2, all pairs) next to it.
        A last row gives the whole comparison set pooled, as a second reference.
THRESHOLD GROUPS  comparison-set pairs with first-half share strictly greater than 50% (and, separately, 40%): count, pooled first-half share, pooled second-half share,
        and how many of them are strictly greater than the same threshold in half 2.
SPEARMAN  rank correlation of first-half share and second-half share on the comparison set (average ranks for ties; Pearson correlation of the ranks).
TOP 20  comparison set, highest first-half share (ties: larger first-half n_events, then tickers), with both halves' n_events, n_reach, share.
OUTPUT  log (stdout, saved as corner2_stability.log); per-pair CSV research/model/logs/corner2/pairs_halves.csv (data file, not committed).
Every number is printed by this script from the input file. vault_loader is not imported (asserted).
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
CSV_OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner2/pairs_halves.csv"
MIN_N = 30


def log(s=""):
    print(s, flush=True)


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER2] script {os.path.basename(me)} sha256 {hashlib.sha256(open(me, 'rb').read()).hexdigest()[:12]}")
    log(f"[CORNER2] input {S3_KEY}")
    log(f"[CORNER2] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {hashlib.sha256(open(src, 'rb').read()).hexdigest()[:12]}")
    d = pd.read_parquet(src, columns=["ticker_a", "ticker_b", "entry_time", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap]
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    h2 = (t0 >= mid).to_numpy()
    t = t.assign(r=t.reach_10h.astype(bool), h2=h2)
    log("")
    log(f"[CORNER2] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {len(t):,}")
    log(f"[CORNER2] first t0 {first}, last t0 {last}, midpoint {mid}  (half 1: t0 < midpoint; half 2: t0 >= midpoint)")
    base = {}
    for h, name in ((False, "half 1"), (True, "half 2")):
        x = t[t.h2 == h]
        base[h] = x.r.mean()
        log(f"[CORNER2] {name}: events {len(x):,}, reached mu {int(x.r.sum()):,}, baseline share {x.r.mean():.4%}")
    assert (~t.h2).sum() + t.h2.sum() == len(t)

    def per_half(h):
        x = t[t.h2 == h].groupby(["ticker_a", "ticker_b"], sort=True).agg(n=("r", "size"), k=("r", "sum"))
        return x

    p1, p2 = per_half(False), per_half(True)
    g = p1.join(p2, how="outer", lsuffix="1", rsuffix="2").fillna(0).astype({"n1": int, "k1": int, "n2": int, "k2": int}).reset_index()
    g["s1"] = np.where(g.n1 > 0, g.k1 / g.n1.where(g.n1 > 0, 1), np.nan)
    g["s2"] = np.where(g.n2 > 0, g.k2 / g.n2.where(g.n2 > 0, 1), np.nan)
    assert int(g.n1.sum() + g.n2.sum()) == len(t) and int(g.k1.sum() + g.k2.sum()) == int(t.r.sum())
    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    g.rename(columns={"n1": "n_events_h1", "k1": "n_reach_h1", "s1": "share_h1", "n2": "n_events_h2", "k2": "n_reach_h2", "s2": "share_h2"}).to_csv(CSV_OUT, index=False, float_format="%.6f")
    log(f"[CORNER2] per-pair CSV written: {CSV_OUT}  ({len(g):,} rows; data file, not committed)")

    both = (g.n1 >= MIN_N) & (g.n2 >= MIN_N)
    one = ((g.n1 >= MIN_N) ^ (g.n2 >= MIN_N))
    c = g[both].copy()
    log("")
    log(f"[CORNER2] pairs with at least one used train event: {len(g):,}")
    log(f"[CORNER2] pairs with >= {MIN_N} events in BOTH halves (comparison set): {int(both.sum()):,}")
    log(f"[CORNER2] pairs with >= {MIN_N} events in exactly ONE half: {int(one.sum()):,}  (half 1 only {int(((g.n1 >= MIN_N) & (g.n2 < MIN_N)).sum()):,}, half 2 only {int(((g.n2 >= MIN_N) & (g.n1 < MIN_N)).sum()):,})")

    c = c.sort_values(["s1", "n1", "ticker_a", "ticker_b"], ascending=[True, False, True, True]).reset_index(drop=True)
    log("")
    log(f"[CORNER2] FIFTHS of the comparison set by first-half share (lowest fifth first); second-half baseline (all pairs, all half-2 events) = {base[True]:.4%}")
    log(f"{'fifth':>6} {'pairs':>6} {'first-half share':>17} {'second-half share':>18} {'half-2 baseline':>16}")
    for i, idx in enumerate(np.array_split(np.arange(len(c)), 5), 1):
        f = c.iloc[idx]
        log(f"{i:>6} {len(f):>6,} {f.k1.sum() / f.n1.sum():>17.2%} {f.k2.sum() / f.n2.sum():>18.2%} {base[True]:>16.2%}")
    log(f"{'all':>6} {len(c):>6,} {c.k1.sum() / c.n1.sum():>17.2%} {c.k2.sum() / c.n2.sum():>18.2%} {base[True]:>16.2%}   (whole comparison set pooled)")

    for thr in (0.5, 0.4):
        f = c[c.s1 > thr]
        log("")
        log(f"[CORNER2] comparison-set pairs with first-half share > {int(thr * 100)}%: {len(f):,}")
        if len(f):
            log(f"[CORNER2]   pooled first-half share {f.k1.sum() / f.n1.sum():.2%} ({int(f.k1.sum()):,} / {int(f.n1.sum()):,}); pooled second-half share {f.k2.sum() / f.n2.sum():.2%} ({int(f.k2.sum()):,} / {int(f.n2.sum()):,})")
            log(f"[CORNER2]   still > {int(thr * 100)}% in the second half: {int((f.s2 > thr).sum()):,} of {len(f):,}")

    r1, r2 = c.s1.rank(method="average").to_numpy(), c.s2.rank(method="average").to_numpy()
    log("")
    log(f"[CORNER2] Spearman rank correlation, first-half vs second-half share, comparison set ({len(c):,} pairs): {np.corrcoef(r1, r2)[0, 1]:.4f}")

    top = c.sort_values(["s1", "n1", "ticker_a", "ticker_b"], ascending=[False, False, True, True]).head(20)
    log("")
    log("[CORNER2] TOP 20 comparison-set pairs by first-half share")
    log(f"{'ticker_a':>10} {'ticker_b':>10} | {'n1':>5} {'reach1':>6} {'share1':>7} | {'n2':>5} {'reach2':>6} {'share2':>7}")
    for r in top.itertuples():
        log(f"{r.ticker_a:>10} {r.ticker_b:>10} | {r.n1:>5,} {r.k1:>6,} {r.s1:>7.2%} | {r.n2:>5,} {r.k2:>6,} {r.s2:>7.2%}")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER2] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
