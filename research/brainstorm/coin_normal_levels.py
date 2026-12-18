"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values) normal volatility and normal trading pace: one number for the whole period, then one per 7-day block. Data only.

    COIN=<coin> python -I research/brainstorm/coin_normal_levels.py <data_dir> <out_dir>

PERIOD 2025-05-25 .. DATA_END (env, YYYYMMDD; default 2026-10-13; includes the vault months, user 2026-12-10). 7-day blocks counted from 2025-05-25 00:00 UTC.
PRICE: <data_dir>/mids_ANIME_full.parquet (fill1 1-minute mids, 2025-05-25 .. 2026-07-07; src 1 ctxs, 2 book, 3 synthetic from fills) and
  <data_dir>/ctxs_ANIME_vaultmonths.parquet (asset-context mid_px, 2026-07-08 .. DATA_END). One mid per minute.
  VOLATILITY = the middle (median) size of a 5-minute move of ANIME alone: |mid[t+5] / mid[t] - 1|, every start minute t with both mids present
  (overlapping). Per block: windows whose start and end both fall inside the block.
TRADING: <data_dir>/flow_ANIME.parquet (per-minute taker buy / sell USD, trades). PACE = the middle 24-hour total over every 24-hour stretch
  (stretches start every 5 minutes), divided by 288 = per 5 minutes. A stretch that contains a minute with blank flow (source archive hole) is
  left out. Per block: stretches that start and end inside the block (a block shorter than 24 h of flow has none).
Writes <out_dir>/anime_normal_levels_weekly.csv.
HMSTR (user 2026-12-11, option 3): its 5-minute price moves and OI changes are mostly zero (coarse price step), so its norms are the middle of the
  non-zero changes only (|change| > 1e-9). Every other coin: the middle of all changes, as written above.
"""
import os, sys
import numpy as np
import pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
NONZERO = COIN in {"HMSTR"}   # user 2026-12-11, option 3: for HMSTR the price-move and OI-change norms are the middle of the NON-ZERO moves only
EPS = 1e-9                     # a 5-minute change smaller than this counts as zero (float noise)
T0 = pd.Timestamp(pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date"]).date.min()).tz_localize(None).normalize()   # where the coin's data starts
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
BLK = pd.Timedelta(days=7)

m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.DataFrame({"mid": m.mid.values, "src": m.src.values}, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"))
c = pd.DataFrame({"mid": c.mid_px.values, "src": 9}, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))
print(f"[NORMAL] price minutes in grid {len(p)}; with a mid {p.mid.notna().sum()}; by source {p.src.value_counts().sort_index().to_dict()} (1 ctxs, 2 book, 3 synthetic, 9 ctxs mid_px vault months)")
print(f"[NORMAL] first / last minute with a mid: {p.mid.first_valid_index()} / {p.mid.last_valid_index()}")

mv = (p.mid.shift(-5) / p.mid - 1).abs() * 100
blk_s = ((p.index - T0) // BLK).astype(int)
blk_e = ((p.index + pd.Timedelta(minutes=5) - T0) // BLK).astype(int)
V = pd.DataFrame({"mv": mv.values, "b": blk_s, "same": blk_s == blk_e}, index=p.index).dropna(subset=["mv"])
if NONZERO:
    print(f"[NORMAL] {COIN}: volatility from non-zero 5-minute moves only: {int((V.mv > EPS * 100).sum()):,} of {len(V):,}")
    V = V[V.mv > EPS * 100]
print(f"\n[NORMAL] VOLATILITY whole period: middle 5-minute move {V.mv.median():.4f}%  (windows {len(V):,})")

f = pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date", "taker_buy_usd", "taker_sell_usd", "n_trades"])
f["date"] = pd.to_datetime(f["date"]).dt.tz_localize(None)
f = f.set_index("date").reindex(pd.date_range(f.date.min(), TEND, freq="min"))
f["blank"] = f.n_trades.isna().astype(int)
print(f"[NORMAL] flow minutes {len(f):,} from {f.index[0]}; blank minutes {int(f.blank.sum())}")
b5 = f.resample("5min").sum(min_count=1)
b5["blank"] = f.blank.resample("5min").sum()
r = b5[["taker_buy_usd", "taker_sell_usd", "n_trades", "blank"]].fillna(0).rolling(288).sum()
r.index = r.index - pd.Timedelta(minutes=5 * 287)                      # label each 24 h stretch by its START
r = r.dropna()
r = r[(r.index + pd.Timedelta(hours=24) <= TEND + pd.Timedelta(minutes=1)) & (r.blank == 0)]
r["b"] = ((r.index - T0) // BLK).astype(int)
r["same"] = r.b == ((r.index + pd.Timedelta(hours=24) - pd.Timedelta(minutes=1) - T0) // BLK).astype(int)
pace = r[["taker_buy_usd", "taker_sell_usd", "n_trades"]].median() / 288
print(f"[NORMAL] TRADING whole period (24-hour stretches {len(r):,}): pace per 5 min = buys ${pace.taker_buy_usd:,.2f}, sells ${pace.taker_sell_usd:,.2f}, trades {pace.n_trades:,.3f}")

rows = []
for k in range(int(V.b.max()) + 1):
    s = T0 + k * BLK
    v = V[(V.b == k) & V.same]
    t = r[(r.b == k) & r.same]
    pb = p.loc[s:s + BLK - pd.Timedelta(minutes=1)]
    rows.append({"block": k + 1, "start": s.date(), "end": (s + BLK - pd.Timedelta(days=1)).date(), "price_minutes": int(pb.mid.notna().sum()),
                 "synthetic_share": float((pb.src == 3).mean()), "vol_windows": len(v), "mid_5min_move_%": v.mv.median() if len(v) else np.nan,
                 "stretches_24h": len(t), "buy_per_5min": t.taker_buy_usd.median() / 288 if len(t) else np.nan,
                 "sell_per_5min": t.taker_sell_usd.median() / 288 if len(t) else np.nan, "trades_per_5min": t.n_trades.median() / 288 if len(t) else np.nan})
W = pd.DataFrame(rows)
W.to_csv(os.path.join(OUT, f"{PFX}_normal_levels_weekly.csv"), index=False, float_format="%.6g")
print("\n[NORMAL] PER 7-DAY BLOCK (vol = middle 5-minute move of ANIME alone, %; pace = middle 24-hour total / 288)")
print(W.round({"synthetic_share": 3, "mid_5min_move_%": 4, "buy_per_5min": 2, "sell_per_5min": 2, "trades_per_5min": 3}).to_string(index=False))
print(f"[NORMAL] wrote {os.path.join(OUT, f'{PFX}_normal_levels_weekly.csv')}")
