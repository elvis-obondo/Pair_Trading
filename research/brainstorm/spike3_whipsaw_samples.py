"""SPIKE3 whipsaw sample charts: the price path around 100 random bursts. Data only, no model.
    python3 -I research/brainstorm/spike3_whipsaw_samples.py <rows_dir> <labels_dir> <coins_file> <labels26.log> <out_dir>
User 2026-12-18: "show me the price paths in charts of 100 random samples ... the samples to cover at least one coin once". Training files only
(to 2026-10-13), the same inputs and BURST START rule as spike3_whipsaw.py (y(m) = 1 and y(m-1) != 1; per-coin burst counts must equal
labels26.log).
SAMPLE (seed 20261218): one burst drawn at random from each of the 26 coins, then 74 more drawn at random, without replacement, from all the
  remaining bursts (so coins appear in proportion to their burst counts). 100 bursts, sorted by coin then time.
CHART per burst: x = minutes from the alarm minute m, -5 .. +15; y = (mid[m+x] / mid[m] - 1) x 100 (% from the alarm price, real direction;
  a blank minute is a gap). Shaded: the burst window m+1 .. m+5. Dashed: +-7.5 x the price norm (the label's bar), in %. Title: coin, alarm
  time (UTC), calm / not calm / calm blank, big side (up / down), spike = the big side's peak move over m+1 .. m+5 in %.
OUT: <out_dir>/whipsaw_samples_1..4.png (25 charts each, 5 x 5), <out_dir>/whipsaw_samples.csv (one row per chart: n, coin, t_utc, calm, side,
  spike_pct, norm_pct, file, panel). Prints the per-coin sample counts and the 100 rows.
"""
import os, re, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RD, LD, CF, LG, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
coins = open(CF).read().split()
ref = {m[0]: int(m[1].replace(",", "")) for m in re.findall(r"^\[SP3\] (\w+): minutes .*?; bursts ([\d,]+);", open(LG).read(), re.M)}
B, P = [], {}
for C in coins:
    c = C.lower()
    r = pd.read_parquet(os.path.join(RD, f"{c}_spike2.parquet"), columns=["t_utc", "mid"]).sort_values("t_utc").reset_index(drop=True)
    l = pd.read_parquet(os.path.join(LD, f"{c}_spike3_labels.parquet"), columns=["t_utc", "y", "price_norm", "calm"]).sort_values("t_utc").reset_index(drop=True)
    assert len(r) == len(l) and (r.t_utc.values == l.t_utc.values).all(), f"{C}: rows and labels minutes differ"
    y = l.y.values.astype(bool)
    st = np.flatnonzero(y & ~np.r_[False, y[:-1]])
    assert ref.get(C) == len(st), f"{C}: bursts {len(st)} vs labels log {ref.get(C)}"
    P[C] = (r.t_utc.values, r.mid.values, l.price_norm.values, l.calm.values)
    B += [(C, int(m)) for m in st]
B = pd.DataFrame(B, columns=["coin", "m"])
rng = np.random.default_rng(20261218)
pick = [int(rng.choice(np.flatnonzero(B.coin.values == C))) for C in coins]          # one burst per coin
left = np.setdiff1d(np.arange(len(B)), pick)
pick += [int(i) for i in rng.choice(left, 74, replace=False)]                      # 74 more from the rest
S = B.iloc[pick].sort_values(["coin", "m"]).reset_index(drop=True)
assert len(S) == 100 and S.coin.nunique() == 26 and not S.duplicated().any()
rows = []
X = np.arange(-5, 16)
for i, (C, m) in enumerate(S.itertuples(index=False)):
    t, mid, pn, calm = P[C]
    idx = m + X
    ok = (idx >= 0) & (idx < len(mid))
    path = np.full(len(X), np.nan); path[ok] = (mid[idx[ok]] / mid[m] - 1) * 100
    w = path[6:11]                                                       # m+1 .. m+5
    up = np.nanmax(w) >= -np.nanmin(w)
    spike = np.nanmax(w) if up else -np.nanmin(w)
    cl = "calm" if calm[m] == 1 else ("not calm" if calm[m] == 0 else "calm blank")
    rows.append(dict(n=i + 1, coin=C, t_utc=pd.Timestamp(t[m]).strftime("%Y-%m-%d %H:%M"), calm=cl, side="up" if up else "down",
                     spike_pct=round(float(spike), 3), norm_pct=round(float(pn[m] * 100), 4), file=f"whipsaw_samples_{i // 25 + 1}.png",
                     panel=i % 25 + 1, path=path))
for k in range(4):
    fig, axs = plt.subplots(5, 5, figsize=(20, 16))
    for a, rw in zip(axs.flat, rows[k * 25:(k + 1) * 25]):
        a.axvspan(0.5, 5.5, color="0.9")
        a.axhline(0, color="0.6", lw=0.8)
        for s in (1, -1):
            a.axhline(s * 7.5 * rw["norm_pct"], color="0.5", lw=0.8, ls="--")
        a.plot(X, rw["path"], marker=".", lw=1.2, color="C0" if rw["side"] == "up" else "C3")
        a.set_title(f"{rw['n']}. {rw['coin']} {rw['t_utc']}\n{rw['calm']}, {rw['side']}, spike {rw['spike_pct']:.2f}%", fontsize=9)
        a.set_xticks([-5, 0, 5, 10, 15]); a.tick_params(labelsize=8)
    fig.supxlabel("minutes from the alarm minute (shaded: burst window, minutes 1-5)")
    fig.supylabel("% from the alarm price (dashed: +-7.5 x the coin's normal move)")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"whipsaw_samples_{k + 1}.png"), dpi=110)
    plt.close(fig)
T = pd.DataFrame(rows).drop(columns="path")
T.to_csv(os.path.join(OUT, "whipsaw_samples.csv"), index=False)
print(f"[WSS] bursts in all {len(B):,}; sampled 100; coins {S.coin.nunique()}; per coin " + ", ".join(f"{c} {n}" for c, n in S.coin.value_counts().items()))
print(T.to_string(index=False))
