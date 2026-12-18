"""<COIN> data check before the pipeline: where each source starts and ends, missing minutes, synthetic-mid share, ctx coverage. Data only.

    COIN=<coin> python -I research/brainstorm/coin_data_check.py <data_dir>

Sources (as the coin_*.py scripts read them): flow_{COIN}.parquet (per-minute flow), mids_{COIN}_full.parquet (fill1 mids to 2026-07-07; src 1 ctxs,
2 book, 3 synthetic from fills), ctxs_{COIN}_search.parquet + ctxs_{COIN}_vaultmonths.parquet (asset contexts). T0 = 00:00 of the flow file's first day;
every count runs T0 .. DATA_END 23:59 (env DATA_END, YYYYMMDD; default 2026-10-13). Also prints the first trading day and the share of overlapping 5-minute moves that are exactly zero. Price = mids to 2026-07-07, ctx mid_px after (as the pipeline).
"""
import os, sys
import pandas as pd

D = sys.argv[1]
COIN = os.environ.get("COIN", "ANIME")
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
f = pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date", "n_trades"])
f["date"] = pd.to_datetime(f["date"]).dt.tz_localize(None)
T0 = f.date.min().normalize()
rng = pd.date_range(T0, TEND, freq="min")
m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
mi = pd.to_datetime(m.minute, unit="m")
c = pd.concat([pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_{k}.parquet"), columns=["time", "mid_px", "oracle_px", "open_interest"]) for k in ("search", "vaultmonths")])
c.index = pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min")
c = c[~c.index.duplicated(keep="last")]
print(f"[CHECK] {COIN}: T0 {T0}; flow {f.date.min()} .. {f.date.max()}, rows {len(f):,}, blank-trade minutes {int(f.n_trades.isna().sum())}, "
      f"minutes with 0 trades {int((f.n_trades == 0).sum()):,} ({(f.n_trades == 0).mean():.1%})")
print(f"[CHECK]   mids {mi.min()} .. {mi.max()}, rows {len(m):,}; src share: " + ", ".join(f"{k} {v:.1%}" for k, v in m.src.value_counts(normalize=True).sort_index().items()))
print(f"[CHECK]   ctxs {c.index.min()} .. {c.index.max()}, minutes {len(c):,}; blank mid_px {int(c.mid_px.isna().sum())}, oracle {int(c.oracle_px.isna().sum())}, OI {int(c.open_interest.isna().sum())}")
ms = pd.Series(m.mid.values, index=mi)
p = pd.concat([ms, c.loc[c.index >= pd.Timestamp("2026-07-08"), "mid_px"]]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(rng)
miss = p.isna().groupby(p.index.date).sum()
print(f"[CHECK]   price minutes {p.notna().sum():,} of {len(p):,}; days missing >= 60 minutes {int((miss >= 60).sum())}; whole days missing {int((miss == 1440).sum())}")
if (miss >= 60).any():
    print("[CHECK]   days missing >= 60 minutes: " + ", ".join(f"{d} ({n})" for d, n in miss[miss >= 60].items()))
oc = c.open_interest.reindex(rng)
print(f"[CHECK]   OI minutes unchanged from the minute before {(oc.diff() == 0).mean():.1%}")
r5 = (p / p.shift(5) - 1).dropna()   # overlapping 5-minute moves, as the norms use them
print(f"[CHECK]   first trading day {T0.date()}; 5-minute moves exactly zero {(r5 == 0).mean():.1%} of {len(r5):,} (HMSTR-style coarse price step if high)")
