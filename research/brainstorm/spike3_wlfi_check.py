"""WLFI check (user 2026-12-18: "why does WLFI have so many bursts"). Reads the r2 SPIKE3 label files only; no new data.

    python3 -I research/brainstorm/spike3_wlfi_check.py <r2_labels_dir> <coins26.txt>

The label (spike3_labels.py): y(m) = 1 when ratio_big = BIG(m) / price_norm >= 7.5 AND ratio_trade = TRADE(m) / trade_norm >= 7.5, both norms set
per 7-day block from the block before. So many bursts come from LOW NORMS (a quiet week before) or HIGH ACTIVITY (bigger moves, more
trading), or both. This prints, per 7-day block of WLFI from 2026-08-01 on:
  block start | label rows | y=1 rows | bursts | price_norm | median BIG of the block | BIG / norm | trade_norm | median TRADE of the block
  | TRADE / norm | bursts of the other 25 coins in the same dates (median per coin)
"BIG / norm" and "TRADE / norm" = the block's typical move and trading against the bar it is judged by: near 1 is an ordinary week; a high
value means the week runs hot against the week before. BIG and TRADE medians are over label rows. Bursts: y(m) & ~y(m-1) (previous row),
counted in the block of their first minute. Then, for WLFI in 2026-10-14..2026-12-02: bursts per day (min / median / max, days with 0), and
the median ratio_big and ratio_trade at the burst starts. Information only: no thresholds, nothing decided here.
"""
import os, sys
import numpy as np
import pandas as pd

LD, CF = sys.argv[1], sys.argv[2]
coins = [c.strip() for c in open(CF) if c.strip()]
assert "WLFI" in coins and len(coins) == 26
S0 = pd.Timestamp("2026-08-01", tz="UTC")
W0, W1 = pd.Timestamp("2026-10-14", tz="UTC"), pd.Timestamp("2026-12-02 23:59", tz="UTC")


def load(c):
    L = pd.read_parquet(os.path.join(LD, f"{c.lower()}_spike3_labels.parquet"),
                        columns=["t_utc", "block", "label_row", "big", "trade5", "price_norm", "trade_norm", "ratio_big", "ratio_trade", "y"])
    L = L.sort_values("t_utc").reset_index(drop=True)
    L["t_utc"] = pd.to_datetime(L.t_utc, utc=True)
    y = L.y.values.astype(bool)
    L["start"] = y & ~np.r_[False, y[:-1]]
    return L


W = load("WLFI")
others = {c: load(c) for c in coins if c != "WLFI"}
blocks = W[W.t_utc >= S0].groupby("block")
print("[WL] WLFI per 7-day block from 2026-08-01 (norms from the block before; medians over label rows)")
print("[WL] block start | label rows | y=1 rows | bursts | price_norm | median BIG | BIG/norm | trade_norm | median TRADE | TRADE/norm | other 25 coins: median bursts")
for b, g in blocks:
    lab = g[g.label_row.astype(bool)]
    t0, t1 = g.t_utc.min(), g.t_utc.max()
    ob = [int(((o.t_utc >= t0) & (o.t_utc <= t1) & o.start).sum()) for o in others.values()]
    pn, tn = lab.price_norm.median(), lab.trade_norm.median()
    mb, mt = lab.big.median(), lab.trade5.median()
    print(f"[WL] {t0:%Y-%m-%d} | {len(lab):,} | {int(lab.y.sum()):,} | {int(g.start.sum()):,} | {pn:.5f} | {mb:.5f} | {mb / pn:.2f} | "
          f"{tn:,.0f} | {mt:,.0f} | {mt / tn:.2f} | {np.median(ob):g}", flush=True)
w = W[(W.t_utc >= W0) & (W.t_utc <= W1)]
d = w.groupby(w.t_utc.dt.floor("D")).start.sum().reindex(pd.date_range(W0, W1.floor("D"), freq="D", tz="UTC"), fill_value=0)
s = w[w.start]
print(f"[WL] WLFI 2026-10-14..2026-12-02: bursts {int(w.start.sum()):,}; per day min {int(d.min())} / median {d.median():g} / max {int(d.max())} "
      f"(on {d.idxmax():%Y-%m-%d}); days with 0: {int((d == 0).sum())} of {len(d)}; at burst starts median ratio_big {s.ratio_big.median():.1f}, "
      f"median ratio_trade {s.ratio_trade.median():.1f}", flush=True)
print("[WL] WLFI bursts per day: " + ", ".join(f"{k:%m-%d} {int(v)}" for k, v in d.items()), flush=True)
print("[WL] DONE", flush=True)
