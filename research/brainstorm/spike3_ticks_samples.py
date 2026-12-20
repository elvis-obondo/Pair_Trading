"""SPIKE3-TICKS sample charts (user 2026-12-19): 100 alarms under the score >= 0.03 rule, trade by trade, from the alarm to a couple of
minutes after the 5-minute window. Report only (pictures plus one table).

    python -I research/brainstorm/spike3_ticks_samples.py <post_alarms.parquet> <ticks_day_dir> <out_dir>

POOL: CALM rows, model alarms in the saved top-50-a-day list (post_alarms.parquet, e02103d) with score p >= 0.03, one per distinct
  (coin, alarm minute): the same p03 group as spike3_ticks_alarms.py (1,518 alarms, 327 hits). SAMPLE: 100 drawn at random
  (numpy default_rng(20261219), without replacement), so hits and false alarms come in their natural mix; then sorted by time.
CHART per alarm: every ON-BOOK trade of the coin from T0 - 60 s (the alarm minute, shaded grey) to T0 + 420 s, as the move from p0 in
  percent (p0 = the last on-book trade at or before T0, as in spike3_ticks_alarms.py; T0 = the end of the alarm minute). Lines: T0 (the
  alarm), T0 + 300 s (the end of the label's 5-minute window), and +- 3 x and +- 7.5 x price_norm (dashed; 7.5 x is the label's level,
  measured there from mid[m], here from the trade p0). Title: coin, alarm minute (UTC), HIT or FALSE, score p.
  10 pages of 10 charts (2 x 5), each with its own y scale.
TABLE (log + csv): the 100 samples: coin, minute, y, p, trades in the window, and the biggest move either way in (T0, T0 + 300 s] from p0
  (percent and x price_norm).
RECEIPT (exit 2): the pool has 1,518 alarms and 327 hits (as spike3_ticks_alarms.py's log); every sample has a p0.
WRITES <out_dir>: samples_page01.png .. samples_page10.png, samples.csv.
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AP, TD, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
log = lambda s: print(f"[SP3TS] {s}", flush=True)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
A = pd.read_parquet(AP)
A = A[(A.set == "CALM") & (A.who == "model") & (A["rank"] <= 50) & (A.p >= 0.03)].copy()
A["T0"] = A.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
A = A.drop_duplicates(["coin", "T0"]).reset_index(drop=True)
log(f"pool: CALM model alarms in the top-50 list with p >= 0.03: {len(A)}, hits {int(A.y.sum())}")
if (len(A), int(A.y.sum())) != (1518, 327):
    log("RECEIPT FAIL: pool is not 1,518 / 327"); sys.exit(2)
S = A.iloc[np.random.default_rng(20261219).choice(len(A), 100, replace=False)].sort_values("T0").reset_index(drop=True)
log(f"sample: 100 alarms, hits {int(S.y.sum())}, false {int((S.y == 0).sum())}")

cache = {}


def trades(d, c):
    if d not in cache:
        f = os.path.join(TD, f"{d}.parquet")
        T = pd.read_parquet(f, columns=["coin", "time", "px", "on_book"]) if os.path.exists(f) else pd.DataFrame(columns=["coin", "time", "px", "on_book"])
        cache[d] = T[T.on_book.astype(bool)]
    T = cache[d]
    return T[T.coin.astype(str) == c]


rows, data = [], []
for _, a in S.iterrows():
    c, T0, pn = str(a.coin), int(a.T0), float(a.price_norm)
    d0 = pd.Timestamp(T0 - 60_000, unit="ms")
    ds = [(d0.normalize() + pd.Timedelta(days=k)).strftime("%Y%m%d") for k in (-1, 0, 1)]
    for k in [k for k in cache if k not in ds]:
        del cache[k]
    G = pd.concat([trades(d, c) for d in ds])
    t = G.time.to_numpy(np.int64); px = G.px.to_numpy(float)
    j0 = np.searchsorted(t, T0, "right")
    if j0 == 0:
        log(f"RECEIPT FAIL: no p0 for {c} {d0}"); sys.exit(2)
    p0 = px[j0 - 1]
    w = (t > T0 - 60_000) & (t <= T0 + 420_000)
    ts = (t[w] - T0) / 1000; r = (px[w] / p0 - 1) * 100
    i5 = (ts > 0) & (ts <= 300)
    big = float(np.abs(r[i5]).max()) if i5.any() else 0.0
    rows.append({"coin": c, "minute_utc": d0.strftime("%Y-%m-%d %H:%M"), "y": int(a.y), "p": round(float(a.p), 4), "trades": int(w.sum()),
                 "big5_pct": round(big, 3), "big5_x": round(big / (pn * 100), 2)})
    data.append((ts, r, pn * 100))
R = pd.DataFrame(rows)
R.to_csv(os.path.join(OUT, "samples.csv"), index=False)
log("THE 100 SAMPLES (big5 = biggest move either way from the alarm trade price p0 in the 5 minutes after the alarm):")
print(R.to_string(), flush=True)
log(f"hits: median big5_x {R[R.y == 1].big5_x.median():.2f}; false: median big5_x {R[R.y == 0].big5_x.median():.2f}")

for pg in range(10):
    fig, axs = plt.subplots(2, 5, figsize=(24, 8.5))
    for k, ax in enumerate(axs.flat):
        i = pg * 10 + k
        ts, r, pnp = data[i]; row = rows[i]
        ax.axvspan(-60, 0, color="0.92")
        ax.step(ts, r, where="post", color="tab:red" if row["y"] else "tab:blue", lw=0.9)
        ax.plot(ts, r, ".", ms=1.5, color="k", alpha=0.4)
        for lv, ls in ((3, ":"), (7.5, "--")):
            for sg in (1, -1):
                ax.axhline(sg * lv * pnp, color="0.5", ls=ls, lw=0.7)
        ax.axhline(0, color="k", lw=0.5); ax.axvline(0, color="k", lw=0.8); ax.axvline(300, color="k", lw=0.8, ls="--")
        ax.set_xlim(-60, 420)
        ax.set_title(f"{row['coin']} {row['minute_utc']}  {'HIT' if row['y'] else 'FALSE'}  p={row['p']:.3f}", fontsize=9,
                     color="tab:red" if row["y"] else "tab:blue")
        ax.tick_params(labelsize=7)
        if k >= 5:
            ax.set_xlabel("seconds from the alarm (grey = the alarm minute; dashed = end of 5 min)", fontsize=7)
        if k % 5 == 0:
            ax.set_ylabel("% from the alarm trade price\n(dotted 3x, dashed 7.5x price norm)", fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"samples_page{pg + 1:02d}.png"), dpi=90); plt.close(fig)
log("done; 10 pages written")
