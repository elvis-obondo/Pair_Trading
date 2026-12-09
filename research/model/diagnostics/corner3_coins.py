"""CORNER view 3 (planner brief 2026-12-08, agreed with the user): per COIN, with the two-halves test. Same input, rows and date midpoint as views 1 and 2.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy passed as argv[1] (the copy view 1 downloaded; no new
        S3 read). Neither the path nor the key may contain "v2_vault" (asserted). Columns read: ticker_a, ticker_b, entry_time, split, label_gap, reach_10h.
ROWS    split == "train"; label_gap == 1 dropped and counted; events counted as stored. t0 = entry_time + 30 min. Halves as in view 2: midpoint = first t0 + (last t0 - first t0) / 2 over the USED train events;
        half 1: t0 < midpoint, half 2: t0 >= midpoint. The midpoint is asserted to equal 2025-09-10 19:15:00 (the view 2 value).
COIN EVENTS RULE  a coin's events are every pair event where the coin is ticker_a or ticker_b. Each pair event therefore counts ONCE FOR EACH OF ITS TWO COINS (a pair event appears in two coins' counts; a pair
        never lists the same coin twice, asserted). Per coin: n_events, n_reach, share = n_reach / n_events, over all train months and in each half.
BASELINES  the pair-event baseline per half (as in view 2), not a coin-event baseline.
COMPARISON SET  coins with n_events >= 300 in BOTH halves. Coins left out are listed with their counts.
TABLES  full per-coin table of the comparison set sorted by half-1 share, HIGHEST first (ties: larger half-1 n_events, then ticker); then the left-out coins sorted by all-months n_events (larger first, then ticker).
        Columns: n_events / n_reach / share for half 1, half 2 and all train months.
FIFTHS  comparison set sorted by half-1 share ASCENDING (ties: larger half-1 n_events first, then ticker), cut by numpy.array_split into 5 (sizes differ by at most 1, larger first). Per fifth: coins, pooled half-1
        share (sum reach / sum events), pooled half-2 share, and the half-2 pair-event baseline. A last row pools the whole comparison set.
THRESHOLDS  comparison-set coins with half-1 share strictly greater than 35% (and separately 40%): count, pooled half-1 share, pooled half-2 share, and how many are strictly greater than the same line in half 2.
SPEARMAN  rank correlation of half-1 and half-2 share on the comparison set (Pearson correlation of average ranks).
OUTPUT  log (stdout, saved as corner3_coins.log); CSV research/model/logs/corner3/coins_halves.csv (all coins; data file, not committed). vault_loader is not imported (asserted).
Every number is printed by this script from the input file.
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
CSV_OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner3/coins_halves.csv"
MIN_N = 300
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")


def log(s=""):
    print(s, flush=True)


def row(r):
    def f(n, k, s):
        return f"{n:>7,} {k:>6,} " + ("    n/a" if np.isnan(s) else f"{s:>6.2%}")
    return f"{r.coin:>10} | {f(r.n1, r.k1, r.s1)} | {f(r.n2, r.k2, r.s2)} | {f(r.n, r.k, r.s)}"


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER3] script {os.path.basename(me)} sha256 {hashlib.sha256(open(me, 'rb').read()).hexdigest()[:12]}")
    log(f"[CORNER3] input {S3_KEY}")
    log(f"[CORNER3] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {hashlib.sha256(open(src, 'rb').read()).hexdigest()[:12]}")
    d = pd.read_parquet(src, columns=["ticker_a", "ticker_b", "entry_time", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap]
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    assert (t.ticker_a != t.ticker_b).all(), "a pair lists the same coin twice"
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    t = t.assign(r=t.reach_10h.astype(bool), h2=(t0 >= mid).to_numpy())
    log("")
    log("[CORNER3] RULE: a coin's events are every pair event where the coin is ticker_a or ticker_b; each pair event counts ONCE FOR EACH OF ITS TWO COINS.")
    log(f"[CORNER3] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used pair events {len(t):,} (= {2 * len(t):,} coin-event rows)")
    log(f"[CORNER3] first t0 {first}, last t0 {last}, midpoint {mid} (equals the view 2 midpoint, asserted)")
    base = {}
    for h, name in ((False, "half 1"), (True, "half 2")):
        x = t[t.h2 == h]
        base[h] = x.r.mean()
        log(f"[CORNER3] {name}: pair events {len(x):,}, reached mu {int(x.r.sum()):,}, pair-event baseline share {x.r.mean():.4%}")

    long = pd.concat([t[["ticker_a", "r", "h2"]].rename(columns={"ticker_a": "coin"}), t[["ticker_b", "r", "h2"]].rename(columns={"ticker_b": "coin"})], ignore_index=True)
    assert len(long) == 2 * len(t)
    a = long.groupby("coin").agg(n=("r", "size"), k=("r", "sum"))
    p1 = long[~long.h2].groupby("coin").agg(n1=("r", "size"), k1=("r", "sum"))
    p2 = long[long.h2].groupby("coin").agg(n2=("r", "size"), k2=("r", "sum"))
    g = a.join(p1, how="left").join(p2, how="left").fillna(0).astype({"n1": int, "k1": int, "n2": int, "k2": int}).reset_index()
    for s, n, k in (("s", "n", "k"), ("s1", "n1", "k1"), ("s2", "n2", "k2")):
        g[s] = np.where(g[n] > 0, g[k] / g[n].where(g[n] > 0, 1), np.nan)
    assert int(g.n.sum()) == 2 * len(t) and int(g.k.sum()) == 2 * int(t.r.sum()) and (g.n == g.n1 + g.n2).all() and (g.k == g.k1 + g.k2).all()
    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    g.rename(columns={"n": "n_events", "k": "n_reach", "s": "share", "n1": "n_events_h1", "k1": "n_reach_h1", "s1": "share_h1", "n2": "n_events_h2", "k2": "n_reach_h2", "s2": "share_h2"}).to_csv(CSV_OUT, index=False, float_format="%.6f")
    log(f"[CORNER3] per-coin CSV written: {CSV_OUT}  ({len(g):,} rows; data file, not committed)")

    both = (g.n1 >= MIN_N) & (g.n2 >= MIN_N)
    c, left = g[both].copy(), g[~both].copy()
    log("")
    log(f"[CORNER3] coins with at least one used train event: {len(g):,}")
    log(f"[CORNER3] comparison set (>= {MIN_N} events in BOTH halves): {len(c):,} coins; left out: {len(left):,} coins")

    hdr = f"{'coin':>10} | {'half 1: n':>7} {'reach':>6} {'share':>6} | {'half 2: n':>7} {'reach':>6} {'share':>6} | {'all months: n':>7} {'reach':>6} {'share':>6}"
    c = c.sort_values(["s1", "n1", "coin"], ascending=[False, False, True]).reset_index(drop=True)
    log("")
    log(f"[CORNER3] FULL PER-COIN TABLE, comparison set, sorted by half-1 share (highest first); {len(c):,} coins")
    log(hdr)
    for r in c.itertuples():
        log(row(r))
    left = left.sort_values(["n", "coin"], ascending=[False, True])
    log("")
    log(f"[CORNER3] LEFT-OUT COINS (fewer than {MIN_N} events in at least one half), sorted by all-months events; {len(left):,} coins")
    log(hdr)
    for r in left.itertuples():
        log(row(r))

    c = c.sort_values(["s1", "n1", "coin"], ascending=[True, False, True]).reset_index(drop=True)
    log("")
    log(f"[CORNER3] FIFTHS of the comparison set by half-1 share (lowest fifth first); half-2 pair-event baseline = {base[True]:.4%}")
    log(f"{'fifth':>6} {'coins':>6} {'half-1 share':>13} {'half-2 share':>13} {'half-2 baseline':>16}")
    for i, idx in enumerate(np.array_split(np.arange(len(c)), 5), 1):
        f = c.iloc[idx]
        log(f"{i:>6} {len(f):>6,} {f.k1.sum() / f.n1.sum():>13.2%} {f.k2.sum() / f.n2.sum():>13.2%} {base[True]:>16.2%}")
    log(f"{'all':>6} {len(c):>6,} {c.k1.sum() / c.n1.sum():>13.2%} {c.k2.sum() / c.n2.sum():>13.2%} {base[True]:>16.2%}   (whole comparison set pooled)")

    for thr in (0.35, 0.40):
        f = c[c.s1 > thr]
        log("")
        log(f"[CORNER3] comparison-set coins with half-1 share > {int(round(thr * 100))}%: {len(f):,}")
        if len(f):
            log(f"[CORNER3]   pooled half-1 share {f.k1.sum() / f.n1.sum():.2%} ({int(f.k1.sum()):,} / {int(f.n1.sum()):,}); pooled half-2 share {f.k2.sum() / f.n2.sum():.2%} ({int(f.k2.sum()):,} / {int(f.n2.sum()):,})")
            log(f"[CORNER3]   still > {int(round(thr * 100))}% in half 2: {int((f.s2 > thr).sum()):,} of {len(f):,}")
    r1, r2 = c.s1.rank(method="average").to_numpy(), c.s2.rank(method="average").to_numpy()
    log("")
    log(f"[CORNER3] Spearman rank correlation, half-1 vs half-2 share, comparison set ({len(c):,} coins): {np.corrcoef(r1, r2)[0, 1]:.4f}")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER3] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
