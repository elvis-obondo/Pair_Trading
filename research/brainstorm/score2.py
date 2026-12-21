"""SCORE2: every score over time, one image per month, one small panel per coin (user 2026-12-21). Scores only, no markers.

    python -I research/brainstorm/score2.py run <full1_winner_month_scores.parquet> <out_dir>
    python -I research/brainstorm/score2.py selftest

SCORES: full1_winner_month_scores.parquet (coin, m_utc, p): the SPIKE3 winner's score p for every scored coin-minute (not held out;
  each month is a different refit). Each panel: that coin's p minute by minute over the month, on a full minute grid (unscored
  minutes are gaps). Each panel has its own y axis (linear). Month and coin from m_utc in UTC.
LOG per month and coin: scored minutes, median p, 99th percentile p, max p.
WRITES <out_dir>/score2_<YYYY-MM>.png (10 images).
"""
import os, sys
import numpy as np
import pandas as pd

log = lambda s: print(f"[SC2] {s}", flush=True)


def grid(m, p, m0, m1):
    """Place p at minutes m on the grid m0 .. m1 - 1 (int minutes); nan elsewhere."""
    g = np.full(m1 - m0, np.nan)
    ok = (m >= m0) & (m < m1)
    g[m[ok] - m0] = p[ok]
    return g


def plot_month(M, panels, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    n = len(panels)
    cols = 4
    rows = int(np.ceil(n / cols))
    fig, ax = plt.subplots(rows, cols, figsize=(24, 2.6 * rows), squeeze=False)
    for a, (c, (t, g)) in zip(ax.flat, panels.items()):
        a.plot(t, g, lw=0.4)
        a.set_title(c, fontsize=9, loc="left")
        a.tick_params(labelsize=7)
        loc = mdates.AutoDateLocator()
        a.xaxis.set_major_locator(loc); a.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    for a in list(ax.flat)[n:]:
        a.axis("off")
    fig.suptitle(f"SPIKE3 alarm model score, every minute, {M} (one panel per coin; own y axis each; not held out)")
    fig.tight_layout()
    fig.savefig(out, dpi=90)
    plt.close(fig)


def selftest():
    g = grid(np.array([10, 12, 15]), np.array([0.1, 0.2, 0.3]), 10, 14)
    assert len(g) == 4 and g[0] == 0.1 and np.isnan(g[1]) and g[2] == 0.2 and np.isnan(g[3]), g
    import tempfile
    t = pd.date_range("2026-01-01", periods=100, freq="min")
    panels = {f"C{i}": (t, np.random.default_rng(i).random(100)) for i in range(26)}
    with tempfile.TemporaryDirectory() as d:
        plot_month("2026-01", panels, os.path.join(d, "t.png"))
        assert os.path.getsize(os.path.join(d, "t.png")) > 20_000
    print("[SC2] selftest PASS")


def main(SP, OUT):
    os.makedirs(OUT, exist_ok=True)
    W = pd.read_parquet(SP, columns=["coin", "m_utc", "p"])
    W["m"] = W.m_utc.values.astype("datetime64[m]").astype(np.int64)
    if W.duplicated(["coin", "m"]).any():
        log("RECEIPT FAIL: duplicate coin-minute"); sys.exit(2)
    W["month"] = pd.to_datetime(W.m, unit="m").dt.strftime("%Y-%m")
    W["coin"] = W.coin.astype(str)
    log(f"scored rows {len(W):,}; coins {W.coin.nunique()}; {W.m_utc.min()} .. {W.m_utc.max()}")
    log("STAT month | coin | scored minutes | median p | p99 | max p")
    for M, G in W.groupby("month", sort=True):
        m0 = int(pd.Timestamp(M + "-01").value // 60_000_000_000)
        m1 = int((pd.Timestamp(M + "-01") + pd.offsets.MonthBegin(1)).value // 60_000_000_000)
        t = pd.to_datetime(np.arange(m0, m1), unit="m")
        panels = {}
        for c, g in G.groupby("coin", sort=True):
            p = g.p.to_numpy(float)
            panels[c] = (t, grid(g.m.to_numpy(), p, m0, m1))
            log(f"STAT {M} | {c} | {len(p):,} | {np.median(p):.5f} | {np.percentile(p, 99):.5f} | {p.max():.5f}")
        plot_month(M, panels, os.path.join(OUT, f"score2_{M}.png"))
        log(f"IMAGE {M} | coins {len(panels)} | rows {len(G):,}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 4:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
