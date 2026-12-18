"""SPIKE2 step B: model inputs for every label row, from the SPIKE2 per-coin minute files. Data only, no model.

    python -I research/brainstorm/spike2_features.py <spike2_rows_dir> <spike1_weekly_dir> <coins_file> <out_dir> [from_utc to_utc]

Design: research/brainstorm/SPIKE2_DESIGN.md sections 2-3 and 9 (user 2026-12-14; checker GO).
Reads <spike2_rows_dir>/<coin>_spike2.parquet (step A: one row per minute t = window W(t) and minute t) and the wallet columns of
<spike1_weekly_dir>/<coin>_spike1_weekly.parquet (5-minute clock bins). Every coin goes on one global minute grid
G = 2025-05-25 00:00 .. DATA_END 23:55 (env DATA_END, YYYYMMDD; default 2026-10-13); a coin is blank before its first minute.
LABEL ROW = coin c, window t, state(c, t) in {start, unusual, normal}. y = is_start(c, t). is_repeat kept (not an input) for the FRESH score.
LEAD (section 2): the alarm is at the moment minute t-1 opens. WINDOW measures (on W(m), minutes m..m+4) use m <= j0 = t-6 only; MINUTE measures
  use minutes m <= t-2 only; wallet bins: the latest clock bin ending at or before t-1, i.e. the bin opening at floor5(t-6).
  In code: a window series is read with shift(6 + ...), a minute series with shift(2 + ...), a wallet series (bin value on each of its 5 minutes)
  with shift(6 + ...). Nothing reads a shift below 2 (minute) or 6 (window, wallet).
WINDOW measures (blank where the source is blank, never 0): ratio_move; smove = move_frac / vol_norm_frac; ratio_buys, ratio_sells,
  ratio_trades, ratio_total, buy_share (blank on hole_flow; ratio_move, smove blank on hole_price); oi_ratio; soi; gap_ratio; sgap;
  state code (normal 0, unusual 1, start 2, in_episode 3; blank for hole / no_norm); flag5 (0 where blank).
WALLET measures (bins, blank on hole_wallet): wallets_ratio, repeat = wallets_in_prev / wallets, top3_share, top10_share, top10_in_prev.
MINUTE measures (minute m; blank where the source is blank):
  mv1 = |mid[m] / mid[m-1] - 1| / (vol_norm / sqrt 5); tot1 = flow total / (total norm / 5); bshare1 = flow buys / flow total;
  book: spread = spread_bp / spread_bp_norm; bid10, bid25, bid50 = bid_d10/25/50 / bid_d25_norm; ask10, ask25, ask50 likewise with ask_d25_norm;
    imb10, imb25, imb50 raw; slipb, slips = slip_buy_1k / its norm, slip_sell_1k / its norm;
  liquidations: liql, liqs, liqb, adl = liq_long_usd, liq_short_usd, backstop_usd, adl_usd (USD) and liql_sh, liqs_sh, liqb_sh, adl_sh = each /
    flow total (blank when the total is 0 or blank);
  open/close: close_sh = close / (open + close); closeb_sh, closes_sh = close_buy, close_sell / close; twap_sh = twap / flow total;
    top3t = top3_taker_share; ntw = n_taker_wallets / its norm.
INPUTS of a label row (c, t):
  LAST 10 MINUTES: every minute measure at m = t-2 .. t-11 (names <measure>_m0 .. _m9); book change at m = t-2: bid25 and ask25 over their
    value 5 and 15 minutes earlier (bid25_c5, bid25_c15, ask25_c5, ask25_c15).
  LAST HOUR: every window and wallet measure and the state code at W(j0), W(j0-5), ..., W(j0-55) (names _l0 .. _l11).
  SPANS 6 h / 24 h / 7 d (360 / 1,440 / 10,080 minutes): WINDOW spans over windows m in (j0 - span, j0]: max and mean of ratio_move,
    ratio_total, oi_ratio, gap_ratio; count of flag5 windows; count of starts; wallets_ratio max / mean over the same minutes (bins ending <= t-1).
    MINUTE spans over minutes (t-2 - span, t-2]: max and mean of spread; sum of liql + liqs + liqb + adl.
  TIMING: since_start = t - the coin's last start at a window <= j0; since_flag5 likewise; ep_ended = 1 when that start + 360 <= j0, and
    since_end = t - (start + 360) (blank when not ended); hour, dow of t.
  COIN: coin name; vol_norm_frac, total_norm_usd, trades_norm, oi_norm_frac, gap_norm_bp at W(j0); wallets_norm at the bin; raw total_usd at
    W(j0) (blank on hole_flow) and wallets at the bin (blank on hole_wallet).
  MARKET (option C): per coin C: mk_<C>_move, mk_<C>_total, mk_<C>_state at W(j0); mk_<C>_liq = liquidation USD over minutes t-6..t-2.
    Across coins: mkt_live, mkt_flag5, mkt_starts, mkt_in_episode at W(j0); max and median of ratio_move and ratio_total at W(j0);
    mkt_flag5_1h = flag5 windows summed over windows (j0-60, j0]; mkt_liq = all coins' liquidation USD over minutes t-6..t-2;
    this coin's rank (1 = highest) of ratio_total and ratio_move at W(j0).
Optional [from_utc to_utc]: keep only label rows with t in that range (used by the lead check; every input is still built on the full grid).
  ALL_ROWS=1 (lead check only): keep every minute in the range, label row or not (a cut makes the last windows holes; their inputs are still compared).
Writes <out_dir>/<coin>_spike2_feat.parquet per coin (coin, t_utc, y, is_repeat, inputs float32). Prints inputs, rows and starts (fresh /
  repeat) by month.
"""
import os, sys, time
import numpy as np
import pandas as pd

RD, S1, CF, OUT = sys.argv[1:5]
RANGE = (pd.Timestamp(sys.argv[5]), pd.Timestamp(sys.argv[6])) if len(sys.argv) > 6 else None
coins = [c for c in open(CF).read().split() if c]
G = pd.date_range("2025-05-25 00:00", pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1435), freq="min")   # to DATA_END 23:55
SPANS = {"6h": 360, "24h": 1440, "7d": 10080}
ST = {"normal": 0, "unusual": 1, "start": 2, "in_episode": 3}
WL, ML, WAL = 6, 2, 6                                                         # window, minute, wallet base shifts (section 2)
t0 = time.time()
os.makedirs(OUT, exist_ok=True)
print(f"[SP2F] coins {len(coins)}; grid {len(G):,} minutes {G[0]} .. {G[-1]}; range {RANGE}")


def div(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(b > 0, a / b, np.nan)


def load(c):
    d = pd.read_parquet(os.path.join(RD, f"{c.lower()}_spike2.parquet"))
    d = d.set_index(pd.to_datetime(d.t_utc)).drop(columns=["t_utc"])
    assert d.index.is_unique and d.index.isin(G).all(), c
    d = d.reindex(G)
    hp, hf = d.hole_price.fillna(True).astype(bool).values, d.hole_flow.fillna(True).astype(bool).values
    W = pd.DataFrame(index=G)
    W["ratio_move"] = np.where(hp, np.nan, d.ratio_move)
    W["smove"] = np.where(hp, np.nan, d.move_frac.values / d.vol_norm_frac.values)
    for col in ["ratio_buys", "ratio_sells", "ratio_trades", "ratio_total"]:
        W[col] = np.where(hf, np.nan, d[col])
    W["buy_share"] = np.where(hf, np.nan, div(d.buys_usd, d.total_usd))
    W["oi_ratio"] = d.oi_ratio.values
    W["soi"] = np.where(d.oi_norm_frac > 0, d.oi_change_frac / d.oi_norm_frac, np.nan)
    W["gap_ratio"] = d.gap_ratio.values
    W["sgap"] = np.where(d.gap_norm_bp > 0, d.gap_end_bp / d.gap_norm_bp, np.nan)
    W["state"] = d.state.map(ST).values
    W["flag5"] = ((W.ratio_move >= 5) & (W.ratio_total >= 5)).astype(float).values
    W["is_start"] = d.is_start.fillna(False).astype(bool).astype(float).values
    # wallets: SPIKE1 clock bins, each bin's value on its 5 minutes
    s = pd.read_parquet(os.path.join(S1, f"{c.lower()}_spike1_weekly.parquet"),
                        columns=["start_utc", "wallets", "wallets_ratio", "wallets_in_prev", "top3_share", "top10_share", "top10_in_prev",
                                 "wallets_norm", "hole_wallet"]).set_index("start_utc")
    s.index = pd.to_datetime(s.index)
    hw = s.hole_wallet.fillna(True).astype(bool)
    wb = pd.DataFrame(index=s.index)
    wb["wallets_ratio"] = s.wallets_ratio.mask(hw)
    wb["repeat"] = pd.Series(div(s.wallets_in_prev, s.wallets), index=s.index).mask(hw)
    for col in ["top3_share", "top10_share", "top10_in_prev"]:
        wb[col] = s[col].mask(hw)
    wb["wallets_raw"] = s.wallets.mask(hw)
    wb["wallets_norm"] = s.wallets_norm
    WB = wb.reindex(G, method="ffill")                                         # minute m carries the bin opening at floor5(m)
    WB[G < s.index.min()] = np.nan
    M = pd.DataFrame(index=G)
    vn, tn = d.vol_norm_frac.values, d.total_norm_usd.values
    mid = d.mid.values
    M["mv1"] = div(np.abs(mid / np.r_[np.nan, mid[:-1]] - 1), vn / np.sqrt(5))
    M["tot1"] = div(d.f_total_usd, tn / 5)
    M["bshare1"] = div(d.f_buys_usd, d.f_total_usd)
    M["spread"] = div(d.spread_bp, d.spread_bp_norm)
    for b in (10, 25, 50):
        M[f"bid{b}"] = div(d[f"bid_d{b}"], d.bid_d25_norm)
        M[f"ask{b}"] = div(d[f"ask_d{b}"], d.ask_d25_norm)
        M[f"imb{b}"] = d[f"imb_{b}"].values
    M["slipb"], M["slips"] = div(d.slip_buy_1k, d.slip_buy_1k_norm), div(d.slip_sell_1k, d.slip_sell_1k_norm)
    for a, b in [("liql", "liq_long_usd"), ("liqs", "liq_short_usd"), ("liqb", "backstop_usd"), ("adl", "adl_usd")]:
        M[a] = d[b].values
        M[a + "_sh"] = div(d[b], d.f_total_usd)
    M["close_sh"] = div(d.close_taker_usd, d.open_taker_usd + d.close_taker_usd)
    M["closeb_sh"], M["closes_sh"] = div(d.close_buy_usd, d.close_taker_usd), div(d.close_sell_usd, d.close_taker_usd)
    M["twap_sh"] = div(d.twap_taker_usd, d.f_total_usd)
    M["top3t"] = d.top3_taker_share.values
    M["ntw"] = div(d.n_taker_wallets, d.n_taker_wallets_norm)
    M["liq_all"] = d[["liq_long_usd", "liq_short_usd", "backstop_usd", "adl_usd"]].sum(axis=1, min_count=1).values
    return d, W, WB, M


WMEAS = ["ratio_move", "smove", "ratio_buys", "ratio_sells", "ratio_trades", "ratio_total", "buy_share", "oi_ratio", "soi", "gap_ratio", "sgap", "state"]
BMEAS = ["wallets_ratio", "repeat", "top3_share", "top10_share", "top10_in_prev"]
MMEAS = ["mv1", "tot1", "bshare1", "spread", "bid10", "bid25", "bid50", "ask10", "ask25", "ask50", "imb10", "imb25", "imb50", "slipb", "slips",
         "liql", "liqs", "liqb", "adl", "liql_sh", "liqs_sh", "liqb_sh", "adl_sh", "close_sh", "closeb_sh", "closes_sh", "twap_sh", "top3t", "ntw"]

DD, WW, BB, MM = {}, {}, {}, {}
for c in coins:
    DD[c], WW[c], BB[c], MM[c] = load(c)
print(f"[SP2F] loaded {len(coins)} coins; {time.time() - t0:.0f} s", flush=True)

# ---- market (window measures at W(j0) = shift 6; liquidation over minutes t-6..t-2 = 5-minute sum ending at m = t-2, shift 2)
mk = {}
for c in coins:
    mk[f"mk_{c}_move"], mk[f"mk_{c}_total"], mk[f"mk_{c}_state"] = WW[c].ratio_move.shift(WL), WW[c].ratio_total.shift(WL), WW[c].state.shift(WL)
    mk[f"mk_{c}_liq"] = MM[c].liq_all.rolling(5, min_periods=1).sum().shift(ML)
MK = pd.DataFrame(mk, index=G)
mv = pd.DataFrame({c: WW[c].ratio_move for c in coins}); tt = pd.DataFrame({c: WW[c].ratio_total for c in coins})
stt = pd.DataFrame({c: WW[c].state for c in coins}); f5 = pd.DataFrame({c: WW[c].flag5 for c in coins})
lq = pd.DataFrame({c: MM[c].liq_all for c in coins})
MK["mkt_live"] = stt.notna().sum(axis=1).shift(WL)
MK["mkt_flag5"] = f5.sum(axis=1).shift(WL)
MK["mkt_starts"] = (stt == 2).sum(axis=1).shift(WL)
MK["mkt_in_episode"] = (stt == 3).sum(axis=1).shift(WL)
for nm, x in [("move", mv), ("total", tt)]:
    MK[f"mkt_max_{nm}"], MK[f"mkt_med_{nm}"] = x.max(axis=1).shift(WL), x.median(axis=1).shift(WL)
MK["mkt_flag5_1h"] = f5.sum(axis=1).rolling(60, min_periods=1).sum().shift(WL)
MK["mkt_liq"] = lq.sum(axis=1, min_count=1).rolling(5, min_periods=1).sum().shift(ML)
RK_T = tt.rank(axis=1, ascending=False, method="min").shift(WL)
RK_M = mv.rank(axis=1, ascending=False, method="min").shift(WL)
MK = MK.astype(np.float32)
print(f"[SP2F] market inputs {MK.shape[1]}; {time.time() - t0:.0f} s", flush=True)

idx = np.arange(len(G))
nin, tot_rows, tot_y = None, 0, 0
bymonth = {}
for c in coins:
    d, W, WB, M = DD[c], WW[c], BB[c], MM[c]
    X = {}
    for i in range(10):
        s = M[MMEAS].shift(ML + i)
        for col in MMEAS:
            X[f"{col}_m{i}"] = s[col].values
    for col in ["bid25", "ask25"]:
        now = M[col].shift(ML)
        X[f"{col}_c5"], X[f"{col}_c15"] = div(now, M[col].shift(ML + 5)), div(now, M[col].shift(ML + 15))
    for i in range(12):
        s = W[WMEAS].shift(WL + 5 * i)
        for col in WMEAS:
            X[f"{col}_l{i}"] = s[col].values
        s = WB[BMEAS].shift(WAL + 5 * i)
        for col in BMEAS:
            X[f"{col}_l{i}"] = s[col].values
    for sn, n in SPANS.items():
        for col in ["ratio_move", "ratio_total", "oi_ratio", "gap_ratio"]:
            r = W[col].rolling(n, min_periods=1)
            X[f"{col}_max_{sn}"], X[f"{col}_mean_{sn}"] = r.max().shift(WL).values, r.mean().shift(WL).values
        X[f"flag5_n_{sn}"] = W.flag5.rolling(n, min_periods=1).sum().shift(WL).values
        X[f"starts_n_{sn}"] = W.is_start.rolling(n, min_periods=1).sum().shift(WL).values
        r = WB.wallets_ratio.rolling(n, min_periods=1)
        X[f"wallets_ratio_max_{sn}"], X[f"wallets_ratio_mean_{sn}"] = r.max().shift(WAL).values, r.mean().shift(WAL).values
        r = M.spread.rolling(n, min_periods=1)
        X[f"spread_max_{sn}"], X[f"spread_mean_{sn}"] = r.max().shift(ML).values, r.mean().shift(ML).values
        X[f"liq_sum_{sn}"] = M.liq_all.rolling(n, min_periods=1).sum().shift(ML).values
    last_s = pd.Series(np.where(W.is_start.values > 0, idx, np.nan)).ffill().shift(WL).values      # last start at a window <= j0
    last_f = pd.Series(np.where(W.flag5.values > 0, idx, np.nan)).ffill().shift(WL).values
    X["since_start"], X["since_flag5"] = idx - last_s, idx - last_f
    ended = (idx - WL) >= last_s + 360
    X["ep_ended"] = np.where(np.isnan(last_s), np.nan, ended.astype(float))
    X["since_end"] = np.where(ended, idx - (last_s + 360), np.nan)
    X["hour"], X["dow"] = G.hour.values, G.dayofweek.values
    for col in ["vol_norm_frac", "total_norm_usd", "trades_norm", "oi_norm_frac", "gap_norm_bp"]:
        X[col] = d[col].shift(WL).values
    X["wallets_norm"] = WB.wallets_norm.shift(WAL).values
    X["total_usd_w0"] = d.total_usd.mask(d.hole_flow.fillna(True).astype(bool)).shift(WL).values
    X["wallets_b0"] = WB.wallets_raw.shift(WAL).values
    X["rank_total"], X["rank_move"] = RK_T[c].values, RK_M[c].values
    F = pd.DataFrame(X, index=G).astype(np.float32)
    F = pd.concat([F, MK], axis=1)
    keep = d.state.isin(["start", "unusual", "normal"]).values
    if os.environ.get("ALL_ROWS") == "1":                                     # lead check only: every minute in RANGE, whatever its state
        keep = np.ones(len(G), bool)
    if RANGE is not None:
        keep &= (G >= RANGE[0]) & (G <= RANGE[1])
    F = F[keep]
    F.insert(0, "is_repeat", d.is_repeat.fillna(False).astype(bool).values[keep])
    F.insert(0, "y", d.is_start.fillna(False).astype(bool).values[keep].astype(np.int8))
    F.insert(0, "t_utc", G[keep])
    F.insert(0, "coin", c)
    F.reset_index(drop=True).to_parquet(os.path.join(OUT, f"{c.lower()}_spike2_feat.parquet"), index=False)
    nin = F.shape[1] - 4
    tot_rows += len(F); tot_y += int(F.y.sum())
    for s_, x in F.groupby(F.t_utc.dt.to_period("M")):
        b = bymonth.setdefault(str(s_), [0, 0, 0])
        b[0] += len(x); b[1] += int(x.y.sum()); b[2] += int((x.y == 1).values[x.is_repeat.values].sum())
    print(f"[SP2F] {c}: label rows {len(F):,}, starts {int(F.y.sum())} (repeat {int(F.is_repeat.sum())}); {time.time() - t0:.0f} s", flush=True)
    del F, X
print(f"[SP2F] rows {tot_rows:,}; starts {tot_y:,}; inputs {nin}; by month of t (rows, starts, of which repeat):")
for k in sorted(bymonth):
    print(f"[SP2F]   {k}: {bymonth[k][0]:,} rows, {bymonth[k][1]:,} starts, {bymonth[k][2]:,} repeat")
print(f"[SP2F] done; {time.time() - t0:.0f} s")
