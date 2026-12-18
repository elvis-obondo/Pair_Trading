"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values): how far does the price travel AFTER the start window, episodes vs every 5-minute window. Data only.

    COIN=<coin> python -I research/brainstorm/coin_after_start.py <data_dir> <out_dir>

Rules (user, 2026-12-11):
  For a 5-minute window [t, t+5): REF = mid at t+4 (the window's last minute, so the window's own move is left out).
  AFTER = minutes t+5 .. t+359 (the rest of the 6 hours, 355 minutes).
  SIZE = the biggest distance from REF reached in AFTER, up or down, direction ignored:
         max(|highest/REF - 1|, |lowest/REF - 1|) x 100, in %.
  Episodes = every episode in anime_episodes75_{overall,weekly}.csv (the ANIME 03-17 spike included).
  Baseline = every back-to-back 5-minute clock window (counted from 2025-05-25 00:00) starting 2025-06-01 00:00 or later (the first day either
    dataset has rows) whose 6 hours end by DATA_END 23:59 (env DATA_END, YYYYMMDD; default 2026-10-13). Unusual windows and episode starts are included.
  A window is used only if REF and all 355 AFTER minutes have a mid. Mids: fill1 1-minute mids to 2026-07-07, asset-context mid_px after
  (same source as coin_episodes_75.py).
Writes <out_dir>/anime_after_start_{overall,weekly}.csv (one row per episode) and anime_after_start_baseline.parquet.
"""
import os, sys
import numpy as np
import pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
T0 = pd.Timestamp(pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date"]).date.min()).tz_localize(None).normalize()   # where the coin's data starts
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439); FIRST = T0 + pd.Timedelta(days=7)   # the first day either dataset has rows
N_AFTER = 355

m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"))
c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))
print(f"[AFTER] price minutes {p.notna().sum():,} of {len(p):,} have a mid")

# forward max/min over the next 355 minutes starting at each minute (full 355 required)
rev = p[::-1]
fmax = rev.rolling(N_AFTER, min_periods=N_AFTER).max()[::-1].values
fmin = rev.rolling(N_AFTER, min_periods=N_AFTER).min()[::-1].values
pv = p.values


def size_at(i):  # i = index of the window's first minute
    j = i + 5
    if j >= len(pv):
        return np.nan
    ref = pv[i + 4]
    return max(abs(fmax[j] / ref - 1), abs(fmin[j] / ref - 1)) * 100


starts = pd.date_range(FIRST, TEND - pd.Timedelta(minutes=359), freq="5min")
idx = ((starts - T0) // pd.Timedelta(minutes=1)).astype(int)
ref = pv[idx + 4]
base = pd.DataFrame({"start_utc": starts, "size_%": np.maximum(np.abs(fmax[idx + 5] / ref - 1), np.abs(fmin[idx + 5] / ref - 1)) * 100})
nb = len(base)
base = base.dropna()
print(f"[AFTER] baseline windows {nb:,}; dropped for a missing mid {nb - len(base):,}; used {len(base):,} "
      f"({base.start_utc.min()} .. {base.start_utc.max()})")
base.to_parquet(os.path.join(OUT, f"{PFX}_after_start_baseline.parquet"), index=False)

Q = [0.25, 0.5, 0.75, 0.9]


def summ(label, s):
    q = s.quantile(Q)
    return {"group": label, "count": len(s), "average_%": s.mean(), "25th_%": q[0.25], "middle_%": q[0.5], "75th_%": q[0.75], "90th_%": q[0.9]}


rows = [summ("every 5-minute window", base["size_%"])]
for name in ("overall", "weekly"):
    E = pd.read_csv(os.path.join(OUT, f"{PFX}_episodes75_{name}.csv"), parse_dates=["start_utc"])
    E["size_after_%"] = [size_at(int((t - T0) // pd.Timedelta(minutes=1))) for t in E.start_utc]
    miss = int(E["size_after_%"].isna().sum())
    print(f"[AFTER] dataset {name}: episodes {len(E)}; dropped for a missing mid {miss}")
    E[["start_utc", "direction", "move_%", "move_to_peak_%", "size_after_%"]].to_csv(os.path.join(OUT, f"{PFX}_after_start_{name}.csv"), index=False, float_format="%.6g")
    rows.append(summ(f"dataset {name} episodes", E["size_after_%"].dropna()))
print("\n[AFTER] biggest move after the start window, within the rest of the 6 hours (size only, %):")
print(pd.DataFrame(rows).round(2).to_string(index=False))
print(f"[AFTER] wrote anime_after_start_overall.csv, anime_after_start_weekly.csv, anime_after_start_baseline.parquet in {OUT}")
