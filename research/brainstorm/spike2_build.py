"""SPIKE2 step A: one row per coin per minute t, holding the rolling 5-minute window W(t) = minutes [t, t+5) AND the single minute t.
Starts, episodes, repeat tag, state; minute-level book / liquidation / open-close columns and their weekly norms. Data only, no lead applied.

    COIN=<coin> python -I research/brainstorm/spike2_build.py <in_dir> <a0_dir> <spike1_weekly_dir> <out_dir>

Design: research/brainstorm/SPIKE2_DESIGN.md sections 1, 3, 6 (user 2026-12-14; checker GO). Weekly norms only.
<in_dir> as SPIKE1 (brainstorm/coins40/in/): mids_<COIN>_full, ctxs_<COIN>_{search,vaultmonths}, flow_<COIN> parquet.
<a0_dir> from spike2_extract.py: book_<COIN>.parquet, trades2_<COIN>.parquet, days_book.txt, days_trades.txt.
<spike1_weekly_dir>/<coin>_spike1_weekly.parquet: receipts 1-2 only.

WINDOW part, the SPIKE1 rules (spike1_build.py) on every minute t instead of the 5-minute clock:
  T0 = 00:00 of the flow file's first day; TEND = DATA_END 23:59 (env DATA_END, YYYYMMDD; default 2026-10-13); windows t = T0 .. TEND - 4 min; blocks = 7 days from T0; block of W(t) = block of t.
  move = mid[t+4] / mid[t-1] - 1; trading = taker buys, sells, trades, total over minutes t..t+4 (blank flow minutes summed as 0, counted);
  OI change = OI[t+4] / OI[t-1] - 1; gap = oracle gap at t+4. hole_price = move blank; hole_flow = any blank flow minute in t..t+4.
  Norms: the SPIKE1 weekly functions, unchanged (they read minutes, not the window grid): from the block before the window's block.
  UNUSUAL = full, both norms, |move| >= 5 vol norm and total >= 5 total norm. flag5 = ratio_move >= 5 and ratio_total >= 5 (SPIKE1-M1 rule).
  START = unusual and both ratios rounded to 6 significant digits >= 7.5; next start = first such window at or after start + 360 min.
  EPISODE = minutes start .. start + 359. REPEAT = a start at or before the previous start + 360 + 60 min (user 2026-12-14); else fresh.
  STATE (first that applies): start, in_episode, hole, no_norm, unusual, normal.
MINUTE part (minute t itself; a missing source is blank, never 0):
  mid (the SPIKE1 price per minute), flow minute buys / sells / trades / total and flow_blank.
  BOOK (build8): book_ok = a row with mid not blank and crossed == 0; when not ok every book column is blank.
    spread_bp, bid_d10/25/50, ask_d10/25/50, imb_10/25/50, slip_buy_1k, slip_sell_1k.
    Weekly norms (median over the book_ok minutes of the block before the minute's block): spread_bp, bid_d25, ask_d25, slip_buy_1k, slip_sell_1k
    (columns <name>_norm).
  TRADE FILE (build2): on a day whose file exists, a minute with no row = no trade: counts and USD are 0, shares blank. On a day with no file all
    blank. A blank value on a row that exists stays blank (twap_taker_usd is blank before 2025-07-27 08:00, the old format; checker 2026-12-14). Columns liq_long_usd, liq_short_usd, backstop_usd, adl_usd, open_taker_usd, close_taker_usd, close_buy_usd, close_sell_usd,
    twap_taker_usd, top3_taker_share, n_taker_wallets; n_taker_wallets_norm = median over the block before (minutes of days with a file).
RECEIPTS (1 and 2 stop the coin with exit 2):
  1 at clock minutes (minute of T0 + multiples of 5), every window measure, norm, ratio, hole flag and unusual equals the SPIKE1 weekly row
    (relative difference < 1e-9; blank in both counts as equal);
  2 for every SPIKE1 start s, W(s) is strong (unusual, rounded ratios >= 7.5). COUNTS: s has a rolling start at s - k (k = 0..4, by k); s inside a
    rolling episode that started before s - 4; total rolling starts, fresh, repeat;
  3 trade file vs flow file per minute, minutes where both have a row: taker buys / sells / trades off (> 0.01 USD and 1e-6 relative; trades != );
    minutes with a row in one only;
  5 rows by state, holes by kind (price, flow, book not ok, trade day missing), first and last window.
  (Receipt 4, the lead check, belongs to the features step.)
Writes <out_dir>/<coin>_spike2.parquet.
"""
import os, sys
import numpy as np
import pandas as pd

D, A0, S1, OUT = sys.argv[1:5]
COIN = os.environ["COIN"]
assert COIN != "HMSTR"
PFX = COIN.lower()
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
BLK, K, KS, LEN, W5, M1 = pd.Timedelta(days=7), 5.0, 7.5, pd.Timedelta(minutes=360), pd.Timedelta(minutes=5), pd.Timedelta(minutes=1)
REP = pd.Timedelta(minutes=60)
T0 = pd.Timestamp(pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date"]).date.min()).tz_localize(None).normalize()
MIN = pd.date_range(T0, TEND, freq="min")
WIN = MIN[MIN <= TEND - pd.Timedelta(minutes=4)]
blk_of = lambda ts: ((ts - T0) // BLK).astype(int)
print(f"[SP2] coin {COIN}; T0 {T0}; windows {len(WIN):,} ({WIN[0]} .. {WIN[-1]})")

# ---- price, OI, gap, flow per minute (spike1_build.py, unchanged)
m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"))
c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(MIN)
o = pd.concat([pd.read_parquet(os.path.join(D, f), columns=["time", "open_interest", "mid_px", "oracle_px"]) for f in (f"ctxs_{COIN}_search.parquet", f"ctxs_{COIN}_vaultmonths.parquet")])
o.index = pd.to_datetime(o["time"]).dt.tz_localize(None).dt.floor("min")
o = o[~o.index.duplicated(keep="last")].sort_index().reindex(MIN)
oi = o.open_interest
gap = (o.mid_px / o.oracle_px - 1) * 1e4
f = pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date", "taker_buy_usd", "taker_sell_usd", "n_trades"])
f["date"] = pd.to_datetime(f["date"]).dt.tz_localize(None)
FLOW0 = f.date.min()
fraw = f.set_index("date")
f = fraw.reindex(MIN)
f["blank"] = f.n_trades.isna().astype(int)
f.loc[f.index < FLOW0, "blank"] = 1
f["total"] = f.taker_buy_usd + f.taker_sell_usd
TR = ["taker_buy_usd", "taker_sell_usd", "n_trades", "total"]

# ---- norm inputs (spike1_build.py, unchanged; the clock 5-minute sums feed only the 24-hour trading norm)
b5 = f[TR].fillna(0).resample("5min").sum()
b5["blank"] = f.blank.resample("5min").sum()
mv = (p.shift(-5) / p - 1).abs().dropna()
r = b5[TR + ["blank"]].rolling(288).sum()
r.index = r.index - pd.Timedelta(minutes=5 * 287)
r = r.dropna()
r = r[(r.index + pd.Timedelta(hours=24) <= TEND + pd.Timedelta(minutes=1)) & (r.blank == 0)]
oc = (oi.shift(-5) / oi - 1).abs().dropna()
ga = gap.abs().dropna()

# ---- rolling window table, index t = every minute
f0 = f[TR].fillna(0)
roll = f0 + f0.shift(-1) + f0.shift(-2) + f0.shift(-3) + f0.shift(-4)          # minutes t..t+4, added in order (as the clock resample sum)
w = pd.DataFrame(index=WIN)
w[["buys_usd", "sells_usd", "trades", "total_usd"]] = roll.reindex(WIN).values
w["blank"] = f.blank.rolling(5).sum().shift(-4).reindex(WIN).values
w["block"] = blk_of(WIN)
w["move"] = p.reindex(WIN + pd.Timedelta(minutes=4)).values / p.reindex(WIN - M1).values - 1
w["oi_change"] = oi.reindex(WIN + pd.Timedelta(minutes=4)).values / oi.reindex(WIN - M1).values - 1
w["gap_end_bp"] = gap.reindex(WIN + pd.Timedelta(minutes=4)).values
w["hole_price"] = w.move.isna()
w["hole_flow"] = w.blank > 0

ms = mv[blk_of(mv.index) == blk_of(mv.index + W5)]
vb = ms.groupby(blk_of(ms.index)).median()
rs = r[blk_of(r.index) == blk_of(r.index + pd.Timedelta(hours=24) - M1)]
tb = rs.groupby(blk_of(rs.index))[TR].median() / 288
ob = oc[blk_of(oc.index) == blk_of(oc.index + W5)]
ob = ob.groupby(blk_of(ob.index)).median()
gb = ga.groupby(blk_of(ga.index)).median()
prev = w.block - 1
w["vol_norm"], w["oi_norm"], w["gap_norm"] = prev.map(vb), prev.map(ob), prev.map(gb)
for col in TR:
    w["norm_" + col] = prev.map(tb[col])

w["ratio_move"] = w.move.abs() / w.vol_norm
for src, nc, nm in [("buys_usd", "taker_buy_usd", "buys"), ("sells_usd", "taker_sell_usd", "sells"), ("trades", "n_trades", "trades"), ("total_usd", "total", "total")]:
    w[f"ratio_{nm}"] = w[src] / w["norm_" + nc]
w["oi_norm_zero"] = w.oi_norm == 0
w["oi_ratio"] = (w.oi_change.abs() / w.oi_norm).where(w.oi_norm > 0)
w["gap_ratio"] = (w.gap_end_bp.abs() / w.gap_norm).where(w.gap_norm > 0)
full = ~w.hole_price & ~w.hole_flow
has_norm = w.vol_norm.notna() & w.norm_total.notna()
w["unusual"] = full & has_norm & (w.move.abs() >= K * w.vol_norm) & (w.total_usd >= K * w.norm_total)
w["flag5"] = (w.ratio_move >= K) & (w.ratio_total >= K)
r6 = lambda s: pd.Series(np.array([float(f"{v:.6g}") if v == v else np.nan for v in s.values]), index=s.index)
w["strong"] = w.unusual & (r6(w.ratio_move) >= KS) & (r6(w.ratio_total) >= KS)
starts, rep, nxt, last = [], [], pd.Timestamp.min, None
for ts in w.index[w.strong]:
    if ts >= nxt:
        starts.append(ts)
        rep.append(last is not None and ts <= last + LEN + REP)
        last, nxt = ts, ts + LEN
starts = pd.DatetimeIndex(starts)
w["is_start"] = w.index.isin(starts)
w["is_repeat"] = False
w.loc[starts[np.array(rep, bool)], "is_repeat"] = True
ep = pd.Series(pd.NaT, index=w.index, dtype="datetime64[ns]")
for ts in starts:
    ep.loc[ts:ts + LEN - M1] = ts
w["episode_start_utc"] = ep
w["min_in_episode"] = ((pd.Series(w.index, index=w.index) - ep) // M1).where(ep.notna())
w["state"] = np.select([w.is_start, ep.notna(), ~full, ~has_norm, w.unusual], ["start", "in_episode", "hole", "no_norm", "unusual"], "normal")

# ---- minute part
w["mid"] = p.reindex(WIN).values
for a, b in [("f_buys_usd", "taker_buy_usd"), ("f_sells_usd", "taker_sell_usd"), ("f_trades", "n_trades"), ("f_total_usd", "total")]:
    w[a] = f[b].reindex(WIN).values
w["flow_blank"] = f.blank.reindex(WIN).values.astype(bool)
w.loc[w.flow_blank, ["f_buys_usd", "f_sells_usd", "f_trades", "f_total_usd"]] = np.nan
BK = pd.read_parquet(os.path.join(A0, f"book_{COIN}.parquet")).set_index("minute")
BCOL = ["spread_bp", "bid_d10", "bid_d25", "bid_d50", "ask_d10", "ask_d25", "ask_d50", "imb_10", "imb_25", "imb_50", "slip_buy_1k", "slip_sell_1k"]
bk = BK.reindex(WIN)
w["book_ok"] = (bk.mid.notna() & (bk.crossed == 0)).values
for col in BCOL:
    w[col] = bk[col].where(w.book_ok.values).values
okb = w[w.book_ok]
for col in ["spread_bp", "bid_d25", "ask_d25", "slip_buy_1k", "slip_sell_1k"]:
    w[col + "_norm"] = prev.map(okb.groupby("block")[col].median())
TD = set(open(os.path.join(A0, "days_trades.txt")).read().split())
T2 = pd.read_parquet(os.path.join(A0, f"trades2_{COIN}.parquet")).set_index("minute")
tday = pd.Series(WIN.strftime("%Y%m%d"), index=WIN).isin(TD).values
t2 = T2.reindex(WIN)
row_present = WIN.isin(T2.index)
USD = {"liq_forced_long_usd": "liq_long_usd", "liq_forced_short_usd": "liq_short_usd", "backstop_liq_usd": "backstop_usd", "adl_usd": "adl_usd",
       "open_taker_usd": "open_taker_usd", "close_taker_usd": "close_taker_usd", "close_buy_usd": "close_buy_usd", "close_sell_usd": "close_sell_usd",
       "twap_taker_usd": "twap_taker_usd", "n_taker_wallets": "n_taker_wallets"}
for a, b in USD.items():
    w[b] = np.where(tday, np.where(row_present, t2[a].astype(float).values, 0.0), np.nan)   # a row's own blank stays blank (checker 2026-12-14)
w["top3_taker_share"] = np.where(tday, t2.top3_taker_share.astype(float).values, np.nan)
w["trade_day"] = tday
w["n_taker_wallets_norm"] = prev.map(w[w.trade_day].groupby("block").n_taker_wallets.median())

# ---- receipts
bad = False
S = pd.read_parquet(os.path.join(S1, f"{PFX}_spike1_weekly.parquet")).set_index("start_utc")
clock = w.index[((w.index - T0) // M1) % 5 == 0]
X = w.loc[clock]
S = S.reindex(clock)
assert S.coin.notna().all(), "SPIKE1 row missing at a clock minute"
pairs = [("move", "move_frac"), ("buys_usd", "buys_usd"), ("sells_usd", "sells_usd"), ("trades", "trades"), ("total_usd", "total_usd"),
         ("oi_change", "oi_change_frac"), ("gap_end_bp", "gap_end_bp"), ("vol_norm", "vol_norm_frac"), ("oi_norm", "oi_norm_frac"),
         ("gap_norm", "gap_norm_bp"), ("norm_taker_buy_usd", "buys_norm_usd"), ("norm_taker_sell_usd", "sells_norm_usd"), ("norm_n_trades", "trades_norm"),
         ("norm_total", "total_norm_usd"), ("ratio_move", "ratio_move"), ("ratio_buys", "ratio_buys"), ("ratio_sells", "ratio_sells"),
         ("ratio_trades", "ratio_trades"), ("ratio_total", "ratio_total"), ("oi_ratio", "oi_ratio"), ("gap_ratio", "gap_ratio")]
for a, b in pairs:
    x, y = X[a].values.astype(float), S[b].values.astype(float)
    both = ~np.isnan(x) & ~np.isnan(y)
    rel = np.abs(x[both] - y[both]) / np.maximum(np.abs(y[both]), 1e-12)
    off, one = int((rel > 1e-9).sum()), int((np.isnan(x) != np.isnan(y)).sum())
    bad |= off > 0 or one > 0
    if off or one:
        print(f"[SP2] RECEIPT 1 FAIL {a}: off {off}, blank in one only {one}, max rel {rel.max() if len(rel) else 0:.2e}")
for a, b in [("hole_price", "hole_price"), ("hole_flow", "hole_flow"), ("oi_norm_zero", "oi_norm_zero")]:
    off = int((X[a].values.astype(bool) != S[b].values.astype(bool)).sum())
    bad |= off > 0
    if off:
        print(f"[SP2] RECEIPT 1 FAIL {a}: off {off}")
# unusual is not stored in SPIKE1 for in_episode rows; recompute it from the SPIKE1 columns by the same rule
un1 = (~S.hole_price.astype(bool) & ~S.hole_flow.astype(bool) & S.vol_norm_frac.notna() & S.total_norm_usd.notna()
       & (S.move_frac.abs() >= K * S.vol_norm_frac) & (S.total_usd >= K * S.total_norm_usd))
off = int((X.unusual.values != un1.values).sum())
bad |= off > 0
print(f"[SP2] RECEIPT 1 clock minutes {len(clock):,}; {len(pairs)} measures + 3 flags + unusual compared; unusual off {off}; {'FAIL' if bad else 'pass'}")
s1 = S.index[S.is_start.astype(bool)]
weak = int((~w.strong.reindex(s1).values).sum())
bad |= weak > 0
off_k = {k: int(w.is_start.reindex(s1 - k * M1).fillna(False).sum()) for k in range(5)}
inside = 0
for s in s1:
    e = w.episode_start_utc.get(s)
    if pd.notna(e) and e < s - 4 * M1:
        inside += 1
nrep = int(w.is_repeat.sum())
print(f"[SP2] RECEIPT 2 SPIKE1 starts {len(s1)}; W(s) not strong {weak} ({'FAIL' if weak else 'pass'}); rolling start at s-k: "
      + ", ".join(f"k={k} {v}" for k, v in off_k.items()) + f"; s inside a rolling episode started before s-4: {inside}; "
      f"accounted {sum(off_k.values()) + inside} of {len(s1)}")
print(f"[SP2] RECEIPT 2 rolling starts {len(starts):,}: fresh {len(starts) - nrep:,}, repeat {nrep:,}")
fm = fraw.reindex(fraw.index.intersection(T2.index))
fblank = int(fm.n_trades.isna().sum())                                         # flow row blank (a flow hole) where the trade file has the minute
fm = fm[fm.n_trades.notna()]
tm = T2.reindex(fm.index)
offb = int(((fm.taker_buy_usd - tm.taker_buy_usd).abs() > np.maximum(0.01, 1e-6 * fm.taker_buy_usd.abs())).sum())
offs = int(((fm.taker_sell_usd - tm.taker_sell_usd).abs() > np.maximum(0.01, 1e-6 * fm.taker_sell_usd.abs())).sum())
offn = int((fm.n_trades != tm.n_trades).sum())
only_f = len(fraw.index.difference(T2.index)); only_t = len(T2.index.difference(fraw.index))
print(f"[SP2] RECEIPT 3 trade file vs flow, minutes in both {len(fm):,}: buys off {offb:,}, sells off {offs:,}, trades off {offn:,}; "
      f"minutes in flow only {only_f:,}, in trade file only {only_t:,}; flow blank where the trade file has the minute {fblank:,}")
tw = w.twap_taker_usd
print(f"[SP2] RECEIPT 5b twap_taker_usd on trade days: blank before 2025-07-27 08:00 {int(tw[(w.index < '2025-07-27 08:00') & w.trade_day].isna().sum()):,} "
      f"of {int(((w.index < '2025-07-27 08:00') & w.trade_day).sum()):,}; blank from then {int(tw[(w.index >= '2025-07-27 08:00') & w.trade_day].isna().sum()):,} "
      f"of {int(((w.index >= '2025-07-27 08:00') & w.trade_day).sum()):,}")
print(f"[SP2] RECEIPT 5 rows {len(w):,}; first {w.index[0]}, last {w.index[-1]}; by state:")
print(w.state.value_counts().reindex(["start", "in_episode", "unusual", "normal", "no_norm", "hole"]).fillna(0).astype(int).to_string())
print(f"[SP2]   holes: price {int(w.hole_price.sum()):,}, flow {int(w.hole_flow.sum()):,}, book not ok {int((~w.book_ok).sum()):,}, "
      f"trade day missing {int((~w.trade_day).sum()):,}; liquidation minutes {int((w[['liq_long_usd','liq_short_usd','backstop_usd','adl_usd']].fillna(0).sum(axis=1) > 0).sum()):,}")

cols = ["block", "state", "is_start", "is_repeat", "episode_start_utc", "min_in_episode", "unusual", "flag5",
        "move", "ratio_move", "buys_usd", "sells_usd", "trades", "total_usd", "ratio_buys", "ratio_sells", "ratio_trades", "ratio_total",
        "oi_change", "oi_ratio", "oi_norm_zero", "gap_end_bp", "gap_ratio",
        "vol_norm", "norm_taker_buy_usd", "norm_taker_sell_usd", "norm_n_trades", "norm_total", "oi_norm", "gap_norm", "hole_price", "hole_flow",
        "mid", "f_buys_usd", "f_sells_usd", "f_trades", "f_total_usd", "flow_blank", "book_ok"] + BCOL + \
       ["spread_bp_norm", "bid_d25_norm", "ask_d25_norm", "slip_buy_1k_norm", "slip_sell_1k_norm", "trade_day"] + list(USD.values()) + \
       ["top3_taker_share", "n_taker_wallets_norm"]
O = w[cols].rename(columns={"move": "move_frac", "oi_change": "oi_change_frac", "vol_norm": "vol_norm_frac", "oi_norm": "oi_norm_frac",
                            "norm_taker_buy_usd": "buys_norm_usd", "norm_taker_sell_usd": "sells_norm_usd", "norm_n_trades": "trades_norm",
                            "norm_total": "total_norm_usd", "gap_norm": "gap_norm_bp"})
O.insert(0, "t_utc", O.index)
O.insert(0, "coin", COIN)
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, f"{PFX}_spike2.parquet")
O.to_parquet(path, index=False)
print(f"[SP2] wrote {path} ({len(O):,} rows, {len(O.columns)} columns); receipts 1-2 {'FAIL' if bad else 'pass'}")
sys.exit(2 if bad else 0)
