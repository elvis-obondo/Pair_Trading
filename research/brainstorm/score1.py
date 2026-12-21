"""SCORE1: does the alarm model's score rise steadily before a burst? One line graph per month (user 2026-12-21). Description only.

    python -I research/brainstorm/score1.py run <full1_winner_month_scores.parquet> <out_dir>
    python -I research/brainstorm/score1.py selftest

SCORES: full1_winner_month_scores.parquet (coin, m_utc, y, calm, p): the SPIKE3 winner's score p for every scored coin-minute
  (not held out: the winner was chosen on these months; each month is a different refit, so months are drawn apart).
BURSTS: calm burst starts = minute s with y(s) = 1, y(s - 1) != 1 (s - 1 not y = 1 or not scored), calm(s) == 1 (SPIKE3 rule).
TRACE: for each start, p at s + k for k = -60 .. +10 on the same coin (nan where that minute is not scored).
  Minute 0's score already includes the burst's first move (MID1: the label price sits at the minute start); the honest part is k <= -1.
PER MONTH (month of s): n starts; per k: n with a score, median, q1, q3. Usual level = median p over all scored minutes of that month.
PLOT: <out_dir>/score1_monthly.png, 10 panels (2026-01 .. 2026-10), median line, q1-q3 band, usual level dashed, k = -1 marked.
"""
import os, sys
import numpy as np
import pandas as pd

K = np.arange(-60, 11)
log = lambda s: print(f"[SC1] {s}", flush=True)


def starts_and_traces(m, y, calm, p):
    """One coin, rows sorted by minute m (int minutes). Returns (start minutes, traces [n, len(K)])."""
    idx = pd.Series(np.arange(len(m)), index=m)
    prev = idx.reindex(m - 1).to_numpy()
    prev_y = np.where(np.isnan(prev), 0, y[np.nan_to_num(prev, nan=0).astype(int)])
    st = np.flatnonzero((y == 1) & (prev_y != 1) & (calm == 1))
    tr = np.full((len(st), len(K)), np.nan)
    for i, j in enumerate(st):
        pos = idx.reindex(m[j] + K).to_numpy()
        ok = ~np.isnan(pos)
        tr[i, ok] = p[pos[ok].astype(int)]
    return m[st], tr


def summarise(tr):
    n = (~np.isnan(tr)).sum(axis=0)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med, q1, q3 = (np.nanpercentile(tr, q, axis=0) for q in (50, 25, 75))
    return n, med, q1, q3


def plot(res, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 5, figsize=(22, 8), sharex=True)
    for a, (M, r) in zip(ax.flat, res.items()):
        a.fill_between(K, r["q1"], r["q3"], alpha=0.25, label="middle half of bursts")
        a.plot(K, r["med"], lw=1.6, label="median score")
        a.axhline(r["usual"], ls="--", c="grey", lw=1, label="usual score (month median)")
        a.axvline(-1, c="red", lw=0.8, ls=":", label="last honest minute (-1)")
        a.set_title(f"{M}  (n {r['n']} calm bursts)")
        a.set_xlabel("minutes from burst start")
    ax[0, 0].set_ylabel("model score p"); ax[1, 0].set_ylabel("model score p")
    ax[0, 0].legend(fontsize=7, loc="upper left")
    fig.suptitle("SPIKE3 alarm model score before calm burst starts, by month (not held out; each month a different refit)")
    fig.tight_layout()
    fig.savefig(out, dpi=110)


def selftest():
    m = np.arange(100, 200)
    y = np.zeros(100, np.int8); y[[50, 51, 80]] = 1                 # starts at minutes 150 and 180
    calm = np.ones(100); calm[80] = 0                                # 180 is not calm -> left out
    p = np.linspace(0, 0.99, 100)
    s, tr = starts_and_traces(m, y, calm, p)
    assert list(s) == [150], s
    assert tr[0, 60] == p[50] and tr[0, 59] == p[49] and tr[0, 10] == p[0] and np.isnan(tr[0, :10]).all() and tr[0, 70] == p[60], tr[0]
    # a gap: minute 149 not scored -> 150 counts as a start; k = -1 is nan
    keep = m != 149
    s, tr = starts_and_traces(m[keep], y[keep], calm[keep], p[keep])
    assert list(s) == [150] and np.isnan(tr[0, 59]), tr[0, 55:62]
    # start at the very first row; trace before is nan
    y2 = np.zeros(100, np.int8); y2[0] = 1
    s, tr = starts_and_traces(m, y2, np.ones(100), p)
    assert list(s) == [100] and np.isnan(tr[0, :60]).all() and tr[0, 60] == p[0]
    n, med, q1, q3 = summarise(np.array([[1.0, np.nan], [3.0, np.nan], [2.0, 5.0]]))
    assert list(n) == [3, 1] and med[0] == 2.0 and med[1] == 5.0 and q1[0] == 1.5 and q3[0] == 2.5
    res = {f"2026-{i:02d}": {"n": 1, "med": np.full(len(K), 0.1), "q1": np.full(len(K), 0.05), "q3": np.full(len(K), 0.2), "usual": 0.01}
           for i in range(1, 11)}
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        plot(res, os.path.join(d, "t.png"))
        assert os.path.getsize(os.path.join(d, "t.png")) > 10_000
    print("[SC1] selftest PASS")


def main(SP, OUT):
    os.makedirs(OUT, exist_ok=True)
    W = pd.read_parquet(SP, columns=["coin", "m_utc", "y", "calm", "p"])
    W["m"] = W.m_utc.values.astype("datetime64[m]").astype(np.int64)
    W["month"] = W.m_utc.dt.strftime("%Y-%m")
    if W.duplicated(["coin", "m"]).any():
        log("RECEIPT FAIL: duplicate coin-minute"); sys.exit(2)
    log(f"scored rows {len(W):,}; coins {W.coin.nunique()}; {W.m_utc.min()} .. {W.m_utc.max()}; y = 1 rows {int(W.y.sum()):,}")
    usual = W.groupby("month").p.median()
    S, T = [], []
    for c, g in W.groupby(W.coin.astype(str), sort=True):
        g = g.sort_values("m")
        s, tr = starts_and_traces(g.m.to_numpy(), g.y.to_numpy(np.int8), g.calm.to_numpy(np.float64), g.p.to_numpy(np.float64))
        S.append(pd.DataFrame({"coin": c, "s": s})); T.append(tr)
    S = pd.concat(S, ignore_index=True); T = np.vstack(T)
    S["month"] = pd.to_datetime(S.s, unit="m").dt.strftime("%Y-%m")
    log(f"calm burst starts {len(S):,}")
    log("TRACE month | k (minutes from start) | n with score | median p | q1 | q3 | usual p (month median)")
    res = {}
    for M in sorted(S.month.unique()):
        tr = T[(S.month == M).to_numpy()]
        n, med, q1, q3 = summarise(tr)
        res[M] = {"n": len(tr), "med": med, "q1": q1, "q3": q3, "usual": float(usual[M])}
        log(f"MONTH {M} | calm burst starts {len(tr):,} | usual p {usual[M]:.5f}")
        for i, k in enumerate(K):
            log(f"TRACE {M} | {k} | {n[i]:,} | {med[i]:.5f} | {q1[i]:.5f} | {q3[i]:.5f} | {usual[M]:.5f}")
    plot(res, os.path.join(OUT, "score1_monthly.png"))
    S.to_parquet(os.path.join(OUT, "score1_starts.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 4:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
