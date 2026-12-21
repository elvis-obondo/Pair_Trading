"""SCORE3: every crossing of p >= 0.08, its 60 minutes before and after, overlaid per month (user 2026-12-21). Scores only.

    python -I research/brainstorm/score3.py run <full1_winner_month_scores.parquet> <out_dir> [kmin kmax]
    python -I research/brainstorm/score3.py selftest

SCORES: full1_winner_month_scores.parquet (coin, m_utc, p), every scored coin-minute, 2026-01-01 .. 2026-10-13 (not held out;
  each month a different refit).
EVENT (user choice): the first minute of each run with p >= 0.08 on a coin: p(e) >= 0.08 and (e - 1 not scored or p(e - 1) < 0.08).
WINDOW: p at e + k, k = kmin .. kmax (default -60 .. +60; user 2026-12-21 also -2 .. +10), same coin (nan where not scored). Month = month of e (UTC).
PLOT: <out_dir>/score3_monthly.png (default window) or score3_monthly_<kmin>_<kmax>.png, 10 panels: every event's line faint, the median bold, n events in the title, linear y 0 .. 1.
LOG: events per month and per coin; per month and k: n with a score, median, q1, q3.
"""
import os, sys
import numpy as np
import pandas as pd

CUT, K = 0.08, np.arange(-60, 61)
log = lambda s: print(f"[SC3] {s}", flush=True)


def events_and_windows(m, p):
    """One coin, rows sorted by int minute m. Returns (event minutes, windows [n, len(K)])."""
    idx = pd.Series(np.arange(len(m)), index=m)
    prev = idx.reindex(m - 1).to_numpy()
    prev_p = np.where(np.isnan(prev), -1.0, p[np.nan_to_num(prev, nan=0).astype(int)])
    ev = np.flatnonzero((p >= CUT) & (prev_p < CUT))
    w = np.full((len(ev), len(K)), np.nan)
    for i, j in enumerate(ev):
        pos = idx.reindex(m[j] + K).to_numpy()
        ok = ~np.isnan(pos)
        w[i, ok] = p[pos[ok].astype(int)]
    return m[ev], w


def summarise(w):
    import warnings
    n = (~np.isnan(w)).sum(axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med, q1, q3 = (np.nanpercentile(w, q, axis=0) for q in (50, 25, 75))
    return n, med, q1, q3


def plot(res, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 5, figsize=(24, 9), sharex=True, squeeze=False)
    for a, (M, (w, med)) in zip(ax.flat, res.items()):
        if len(w):
            a.plot(K, w.T, lw=0.3, alpha=max(0.02, min(0.3, 30 / len(w))), c="tab:blue")
            a.plot(K, med, lw=2.2, c="black", label="median")
        a.axvline(0, c="red", lw=0.8, ls=":")
        a.axhline(CUT, c="grey", lw=0.8, ls="--")
        a.set_ylim(0, 1)
        a.set_title(f"{M}  (n {len(w):,} crossings)")
        a.set_xlabel("minutes from first crossing of 0.08")
        a.set_xticks(K if len(K) <= 20 else a.get_xticks())
    for a in list(ax.flat)[len(res):]:
        a.axis("off")
    ax[0, 0].set_ylabel("model score p"); ax[1, 0].set_ylabel("model score p")
    ax[0, 0].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"SPIKE3 alarm model score, {-K[0]} min before and {K[-1]} min after each first crossing of 0.08, all coins, by month "
                 "(faint = each event, black = median; not held out)", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out, dpi=90)
    plt.close(fig)


def selftest():
    m = np.arange(1000, 1200)
    p = np.zeros(200); p[[100, 101, 102]] = 0.1; p[105] = 0.09; p[150] = 0.5
    e, w = events_and_windows(m, p)
    assert list(e) == [1100, 1105, 1150], e                                   # 1101, 1102 continue a run; 1105 is a new run
    assert w[0, 60] == 0.1 and w[0, 59] == 0.0 and w[0, 0] == p[40] and w[0, 120] == p[160], w[0]
    keep = m != 1149                                                          # 1149 not scored -> 1150 still an event
    e, w = events_and_windows(m[keep], p[keep])
    assert 1150 in e and np.isnan(w[list(e).index(1150), 59])
    p2 = np.zeros(200); p2[0] = 0.08                                          # exactly 0.08 at the first row counts
    e, w = events_and_windows(m, p2)
    assert list(e) == [1000] and np.isnan(w[0, :60]).all()
    n, med, q1, q3 = summarise(np.array([[1.0, np.nan], [3.0, 2.0]]))
    assert list(n) == [2, 1] and med[0] == 2.0 and med[1] == 2.0
    import tempfile
    res = {f"2026-{i:02d}": (np.random.default_rng(i).random((5, len(K))), np.full(len(K), 0.2)) for i in range(1, 11)}
    with tempfile.TemporaryDirectory() as d:
        plot(res, os.path.join(d, "t.png"))
        assert os.path.getsize(os.path.join(d, "t.png")) > 20_000
    print("[SC3] selftest PASS")


def main(SP, OUT, kmin=-60, kmax=60):
    global K
    K = np.arange(int(kmin), int(kmax) + 1)
    tag = "" if (int(kmin), int(kmax)) == (-60, 60) else f"_{int(kmin)}_{int(kmax)}"
    os.makedirs(OUT, exist_ok=True)
    W = pd.read_parquet(SP, columns=["coin", "m_utc", "p"])
    W["m"] = W.m_utc.values.astype("datetime64[m]").astype(np.int64)
    W["coin"] = W.coin.astype(str)
    if W.duplicated(["coin", "m"]).any():
        log("RECEIPT FAIL: duplicate coin-minute"); sys.exit(2)
    log(f"window k = {K[0]} .. {K[-1]}")
    log(f"scored rows {len(W):,}; coins {W.coin.nunique()}; {W.m_utc.min()} .. {W.m_utc.max()}; minutes with p >= {CUT}: "
        f"{int((W.p >= CUT).sum()):,}")
    E, Wn = [], []
    for c, g in W.groupby("coin", sort=True):
        g = g.sort_values("m")
        e, w = events_and_windows(g.m.to_numpy(), g.p.to_numpy(float))
        E.append(pd.DataFrame({"coin": c, "e": e})); Wn.append(w)
    E = pd.concat(E, ignore_index=True); Wn = np.vstack(Wn)
    E["month"] = pd.to_datetime(E.e, unit="m").dt.strftime("%Y-%m")
    log(f"events (first crossings of {CUT}) {len(E):,}")
    log("COIN coin | events")
    for c, n in E.coin.value_counts().sort_index().items():
        log(f"COIN {c} | {n:,}")
    log("TRACE month | k (minutes from crossing) | n with score | median p | q1 | q3")
    res = {}
    for M in sorted(W.m_utc.dt.strftime("%Y-%m").unique()):
        sel = (E.month == M).to_numpy()
        w = Wn[sel]
        n, med, q1, q3 = summarise(w) if len(w) else (np.zeros(len(K), int), *(np.full(len(K), np.nan),) * 3)
        res[M] = (w, med)
        log(f"MONTH {M} | events {len(w):,}")
        for i, k in enumerate(K):
            log(f"TRACE {M} | {k} | {n[i]:,} | {med[i]:.5f} | {q1[i]:.5f} | {q3[i]:.5f}")
    plot(res, os.path.join(OUT, f"score3_monthly{tag}.png"))
    E.to_parquet(os.path.join(OUT, f"score3_events{tag}.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) in (4, 6):
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
