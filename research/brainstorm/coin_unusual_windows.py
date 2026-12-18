"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values): two datasets of unusual 5-minute windows (unusual price move AND unusual trading). Data only.

    COIN=<coin> python -I research/brainstorm/coin_unusual_windows.py <data_dir> <out_dir>

Rules (user, 2026-12-10):
  PERIOD 2025-05-25 .. DATA_END (env, YYYYMMDD; default 2026-10-13), vault months included. Prices / flow as in coin_normal_levels.py (fill1 mids, then asset-context mid_px).
  WINDOWS back to back on the clock: [t, t+5), t = 00:00, 00:05, ... UTC.
    move = mid[t+4] / mid[t-1] - 1 (the minute before the window to the window's last minute); both mids needed.
    trading = taker buys, taker sells, trades summed over minutes t .. t+4; a window with a blank flow minute is left out.
  NORMS
    volatility norm = middle |5-minute move| over every start minute (overlapping), as in coin_normal_levels.py.
    trading norms per 5 min = middle 24-hour total / 288 (24-hour stretches start every 5 min; stretches touching a blank flow minute left out),
      for buys, sells, trades and TOTAL = buys + sells.
    DATASET 1 (overall, RUNNING; user 2026-12-10, no look-ahead): each window on day D uses norms from ALL data before D 00:00 (updated once a day):
      volatility from 5-minute moves whose end minute is before D 00:00; trading from 24-hour stretches that end at or before D 00:00.
      Warm-up: days before 2025-06-01 (fewer than 7 days of history) have no dataset 1 rows.  DATASET 2 (weekly): each window uses the norms of the 7-day block BEFORE its own
      (user 2026-12-10; blocks counted from 2025-05-25 00:00; window's block = block of t; block norms from windows / stretches inside that block;
      block 1 has no block before it, so it has no dataset 2 rows).
  UNUSUAL = |move| >= 5 x volatility norm AND total >= 5 x total norm. Direction = up if move > 0 else down.
  NO EPISODES (user 2026-12-10): one row per unusual window only; episodes are worked out later.
Writes <out_dir>/anime_unusual_overall.csv and <out_dir>/anime_unusual_weekly.csv (one row per unusual window).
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
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
BLK, K = pd.Timedelta(days=7), 5.0

# ---- price, one mid per minute
m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"))
c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))
blk_of = lambda ts: ((ts - T0) // BLK).astype(int)

# ---- volatility norms (overlapping, every start minute)
mv1 = (p.shift(-5) / p - 1).abs()
same = blk_of(p.index) == blk_of(p.index + pd.Timedelta(minutes=5))
V = pd.DataFrame({"mv": mv1.values, "b": blk_of(p.index), "same": same}, index=p.index).dropna(subset=["mv"])
if NONZERO:
    print(f"[UNUSUAL] {COIN}: volatility norms from non-zero 5-minute moves only: {int((V.mv > EPS).sum()):,} of {len(V):,}")
    V = V[V.mv > EPS]
vol_blk = V[V.same].groupby("b").mv.median()

# ---- flow and trading norms
f = pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date", "taker_buy_usd", "taker_sell_usd", "n_trades"])
f["date"] = pd.to_datetime(f["date"]).dt.tz_localize(None)
FLOW0 = f.date.min()
f = f.set_index("date").reindex(pd.date_range(T0, TEND, freq="min"))
f["blank"] = f.n_trades.isna().astype(int)
f.loc[f.index < FLOW0, "blank"] = 1          # before the flow file starts
f["total"] = f.taker_buy_usd + f.taker_sell_usd
b5 = f[["taker_buy_usd", "taker_sell_usd", "n_trades", "total"]].fillna(0).resample("5min").sum()
b5["blank"] = f.blank.resample("5min").sum()
r = b5.rolling(288).sum()
r.index = r.index - pd.Timedelta(minutes=5 * 287)
r = r.dropna()
r = r[(r.index + pd.Timedelta(hours=24) <= TEND + pd.Timedelta(minutes=1)) & (r.blank == 0)]
r["b"] = blk_of(r.index)
r["same"] = r.b == blk_of(r.index + pd.Timedelta(hours=24) - pd.Timedelta(minutes=1))
TR = ["taker_buy_usd", "taker_sell_usd", "n_trades", "total"]
tr_blk = r[r.same].groupby("b")[TR].median() / 288

# ---- running overall norms, once a day, from all data before the day's 00:00
WARM = T0 + pd.Timedelta(days=7)
days = pd.date_range(WARM, TEND.normalize(), freq="D")
v_end = (V.index + pd.Timedelta(minutes=5)).values                    # minute of the later mid
v_mv = V.mv.values
r_end = (r.index + pd.Timedelta(hours=24)).values                     # stretch covers [start, start + 24 h)
run = []
for d in days:
    dv = d.to_datetime64()
    vv = v_mv[v_end < dv]
    rr = r.loc[r_end <= dv, TR]
    run.append({"day": d, "vol": np.median(vv), "n_vol": len(vv), **(rr.median() / 288).to_dict(), "n_str": len(rr)})
run = pd.DataFrame(run).set_index("day")
print("[UNUSUAL] RUNNING overall norms (from all data before the day), selected days:")
print(f"[UNUSUAL] coin {COIN}; data start (T0) {T0}; flow starts {FLOW0}; dataset 1 warm-up ends {WARM}")
sel = [d for d in [WARM, pd.Timestamp("2025-09-01"), pd.Timestamp("2026-01-01"), pd.Timestamp("2026-03-17"), pd.Timestamp("2026-07-08"), days[-1]] if d in run.index]
print((run.loc[sel].assign(vol=lambda z: z.vol * 100).rename(columns={"vol": "vol_%"})).round({"vol_%": 4, "taker_buy_usd": 2, "taker_sell_usd": 2, "n_trades": 3, "total": 2}).to_string())

# ---- back-to-back windows
w = b5.copy()
w["move"] = p.reindex(w.index + pd.Timedelta(minutes=4)).values / p.reindex(w.index - pd.Timedelta(minutes=1)).values - 1
w["b"] = blk_of(w.index)
w = w[(w.blank == 0) & w.move.notna()]
print(f"[UNUSUAL] back-to-back windows with price and complete flow: {len(w):,} (of {len(b5):,} on the clock)")



def build(name, vol_norm, tr_norm):
    x = w.copy()
    x["vol_norm"] = vol_norm(x)
    for col in TR:
        x[f"norm_{col}"] = tr_norm(x, col)
    x = x[x.vol_norm.notna() & x.norm_total.notna()]
    x = x[(x.move.abs() >= K * x.vol_norm) & (x.total >= K * x.norm_total)].copy()
    x["start_utc"] = x.index
    x["end_utc"] = x.index + pd.Timedelta(minutes=4)
    x["date"] = x.index.date
    x["direction"] = np.where(x.move > 0, "up", "down")
    x["move_%"] = x.move * 100
    x["ratio_move"] = x.move.abs() / x.vol_norm
    for col, nm in [("taker_buy_usd", "buys"), ("taker_sell_usd", "sells"), ("n_trades", "trades"), ("total", "total")]:
        x[f"ratio_{nm}"] = x[col] / x[f"norm_{col}"]
    cols = ["date", "start_utc", "end_utc", "b", "direction", "move_%", "taker_buy_usd", "taker_sell_usd", "n_trades", "total",
            "ratio_move", "ratio_buys", "ratio_sells", "ratio_trades", "ratio_total", "vol_norm", "norm_taker_buy_usd", "norm_taker_sell_usd", "norm_n_trades", "norm_total"]
    x = x[cols].rename(columns={"b": "block", "taker_buy_usd": "buys_usd", "taker_sell_usd": "sells_usd", "n_trades": "trades", "total": "total_usd"})
    x["block"] += 1
    x["vol_norm"] *= 100
    x = x.rename(columns={"vol_norm": "vol_norm_%", "norm_taker_buy_usd": "buys_norm_usd", "norm_taker_sell_usd": "sells_norm_usd", "norm_n_trades": "trades_norm", "norm_total": "total_norm_usd"})
    path = os.path.join(OUT, f"{PFX}_unusual_{name}.csv")
    x.to_csv(path, index=False, float_format="%.6g")
    print(f"\n[UNUSUAL] ===== DATASET {name.upper()}: unusual windows {len(x):,} (up {(x.direction == 'up').sum():,}, down {(x.direction == 'down').sum():,})")
    j = x.iloc[:0] if COIN != "ANIME" else x[(x.start_utc >= pd.Timestamp("2026-03-16 23:00")) & (x.start_utc < pd.Timestamp("2026-03-17 06:00"))]
    if COIN == "ANIME": print(f"[UNUSUAL] CHECK, ANIME spike rows 2026-03-16 23:00 .. 03-17 05:59: {len(j)} windows")
    if len(j):
        print(j[["start_utc", "direction", "move_%", "ratio_move", "ratio_total"]].head(15).round(2).to_string(index=False))
    print(f"[UNUSUAL] wrote {path}")


build("overall", lambda x: x.index.normalize().map(run.vol).values, lambda x, col: x.index.normalize().map(run[col]).values)   # running, from the past only
build("weekly", lambda x: (x.b - 1).map(vol_blk).values, lambda x, col: (x.b - 1).map(tr_blk[col]).values)   # norms of the block before
