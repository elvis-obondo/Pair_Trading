"""SPIKE1-M1 step 1: model inputs for every label row, from the 26 SPIKE1 coin files. Data only, no model.

    LAG=1|2 python -I research/brainstorm/spike1_m1_features.py <spike1_dir> <coins_file> <NORM> <out_path>

Design: research/brainstorm/SPIKE1_DATASET_DESIGN.md, sections "Model decisions" and "SPIKE1-M1" (user, 2026-12-13).
Reads <spike1_dir>/<coin>_spike1_<NORM>.parquet for the coins in <coins_file>. Every coin goes on one global 5-minute grid
(2025-05-25 00:00 .. 2026-10-13 23:55); a coin is blank before its first window.
LABEL ROW = coin c, window k, with state of (c, k) in {start, unusual, normal}. y = is_start of (c, k).
INPUT WINDOW j0 = k - LAG (LAG 1: the call is made as window k opens; LAG 2: 5 minutes before). Every input uses windows j0 and earlier only.
PER-WINDOW MEASURES (for each coin and window; blank where the data is missing, never 0):
  price (blank on hole_price): ratio_move; smove = move_frac / vol_norm_frac (signed).
  trading (blank on hole_flow, because blank flow minutes are summed as 0 in SPIKE1): ratio_buys, ratio_sells, ratio_trades, ratio_total,
    buy_share = buys_usd / total_usd.
  OI and gap (blank where the source is blank): oi_ratio; soi = oi_change_frac / oi_norm_frac (signed); gap_ratio; sgap = gap_end_bp / gap_norm_bp.
  wallets (blank on hole_wallet): wallets_ratio, repeat = wallets_in_prev / wallets, top3_share, top10_share, top10_in_prev.
  flag5 = ratio_move >= 5 and ratio_total >= 5 (the side-file rule; computed in episodes too; 0 where blank).
  state code: normal 0, unusual 1, start 2, in_episode 3; blank for hole and no_norm.
INPUTS of a label row (c, k):
  LAST HOUR: the 16 measures above at windows j0, j0-1, ..., j0-11 (names <measure>_l0 .. _l11), plus state code at j0 .. j0-11.
  SPANS ending at j0, of 72 / 288 / 2016 windows (6 h, 24 h, 7 days): max and mean of ratio_move, ratio_total, wallets_ratio, oi_ratio, gap_ratio;
    count of flag5 windows; count of starts. Blank windows are skipped; a span shorter than its length at the data start uses what there is.
  TIMING: windows since the coin's last start (at or before j0) and since its last flag5 window; hour and day of week of window k (the clock,
    not data).
  COIN TRAITS at j0: vol_norm_frac, total_norm_usd, trades_norm, oi_norm_frac, gap_norm_bp, wallets_norm; raw total_usd and wallets at j0; coin name.
  MARKET at j0 (user, 2026-12-13, option C): for every coin C of the 26, mk_<C>_move, mk_<C>_total, mk_<C>_wal (ratio_move, ratio_total,
    wallets_ratio) and mk_<C>_state; totals across coins: coins live, flag5 count, starts, in_episode, max and median of the three ratios,
    flag5 count over the last 12 windows; this coin's rank (1 = highest) of ratio_total and ratio_move among the coins at j0.
No split here: the periods are set in spike1_m1_search.py.
Writes <out_path> (one row per label row: coin, k_utc, y, inputs; inputs float32, coin as category). Prints rows, starts and inputs.
"""
import os, sys, time
import numpy as np
import pandas as pd

SD, CF, NORM, OUTP = sys.argv[1:5]
LAG = int(os.environ["LAG"]); assert LAG in (1, 2)
coins = [c for c in open(CF).read().split() if c]
G = pd.date_range("2025-05-25 00:00", "2026-10-13 23:55", freq="5min")
SPANS = {"6h": 72, "24h": 288, "7d": 2016}
ST = {"normal": 0, "unusual": 1, "start": 2, "in_episode": 3}
t0 = time.time()
print(f"[M1F] lag {LAG}; norm {NORM}; coins {len(coins)}; grid {len(G):,} windows {G[0]} .. {G[-1]}")


def measures(d):
    """Per-window measures on the global grid for one coin (DataFrame indexed by G)."""
    hp, hf, hw = d.hole_price.fillna(True).astype(bool), d.hole_flow.fillna(True).astype(bool), d.hole_wallet.fillna(True).astype(bool)
    m = pd.DataFrame(index=G)
    m["ratio_move"] = d.ratio_move.mask(hp)
    m["smove"] = (d.move_frac / d.vol_norm_frac).mask(hp)
    for c in ["ratio_buys", "ratio_sells", "ratio_trades", "ratio_total"]:
        m[c] = d[c].mask(hf)
    m["buy_share"] = (d.buys_usd / d.total_usd).where(d.total_usd > 0).mask(hf)
    m["oi_ratio"] = d.oi_ratio
    m["soi"] = (d.oi_change_frac / d.oi_norm_frac).where(d.oi_norm_frac > 0)
    m["gap_ratio"] = d.gap_ratio
    m["sgap"] = (d.gap_end_bp / d.gap_norm_bp).where(d.gap_norm_bp > 0)
    m["wallets_ratio"] = d.wallets_ratio.mask(hw)
    m["repeat"] = (d.wallets_in_prev / d.wallets).where(d.wallets > 0).mask(hw)
    for c in ["top3_share", "top10_share", "top10_in_prev"]:
        m[c] = d[c].mask(hw)
    return m


MEAS = ["ratio_move", "smove", "ratio_buys", "ratio_sells", "ratio_trades", "ratio_total", "buy_share", "oi_ratio", "soi", "gap_ratio", "sgap",
        "wallets_ratio", "repeat", "top3_share", "top10_share", "top10_in_prev"]
SPAN_M = ["ratio_move", "ratio_total", "wallets_ratio", "oi_ratio", "gap_ratio"]

# ---- load every coin onto the grid
D, M = {}, {}
for c in coins:
    d = pd.read_parquet(os.path.join(SD, f"{c.lower()}_spike1_{NORM}.parquet"))
    d = d.set_index(pd.to_datetime(d.start_utc)).drop(columns=["start_utc"])
    assert d.index.is_unique and d.index.isin(G).all(), c
    d = d.reindex(G)
    D[c] = d
    m = measures(d)
    m["flag5"] = ((m.ratio_move >= 5) & (m.ratio_total >= 5)).astype(np.float32)
    m["state"] = d.state.map(ST)
    m["is_start"] = d.is_start.fillna(False).astype(bool).astype(np.float32)
    M[c] = m
print(f"[M1F] loaded {len(coins)} coins; {time.time() - t0:.0f} s")

# ---- market at each window (before the lag), shifted by LAG below
mk = {}
for c in coins:
    mk[f"mk_{c}_move"], mk[f"mk_{c}_total"], mk[f"mk_{c}_wal"], mk[f"mk_{c}_state"] = M[c].ratio_move, M[c].ratio_total, M[c].wallets_ratio, M[c].state
MK = pd.DataFrame(mk, index=G)
mv = pd.DataFrame({c: M[c].ratio_move for c in coins}); tt = pd.DataFrame({c: M[c].ratio_total for c in coins})
wa = pd.DataFrame({c: M[c].wallets_ratio for c in coins}); stt = pd.DataFrame({c: M[c].state for c in coins})
f5 = pd.DataFrame({c: M[c].flag5 for c in coins})
MK["mkt_live"] = stt.notna().sum(axis=1)
MK["mkt_flag5"] = f5.sum(axis=1)
MK["mkt_starts"] = (stt == 2).sum(axis=1)
MK["mkt_in_episode"] = (stt == 3).sum(axis=1)
for nm, x in [("move", mv), ("total", tt), ("wal", wa)]:
    MK[f"mkt_max_{nm}"], MK[f"mkt_med_{nm}"] = x.max(axis=1), x.median(axis=1)
MK["mkt_flag5_1h"] = MK.mkt_flag5.rolling(12, min_periods=1).sum()
RK_T = tt.rank(axis=1, ascending=False, method="min")
RK_M = mv.rank(axis=1, ascending=False, method="min")
MK = MK.shift(LAG)                                                            # market at j0 = k - LAG
RK_T, RK_M = RK_T.shift(LAG), RK_M.shift(LAG)
print(f"[M1F] market inputs {MK.shape[1]}; {time.time() - t0:.0f} s")

# ---- per coin inputs
idx = np.arange(len(G))
parts = []
for c in coins:
    m, d = M[c], D[c]
    X = {}
    for i in range(12):                                                       # last hour, windows j0 .. j0-11
        s = m[MEAS + ["state"]].shift(LAG + i)
        for col in MEAS + ["state"]:
            X[f"{col}_l{i}"] = s[col].values
    for sn, n in SPANS.items():                                               # spans ending at j0
        for col in SPAN_M:
            r = m[col].rolling(n, min_periods=1)
            X[f"{col}_max_{sn}"] = r.max().shift(LAG).values
            X[f"{col}_mean_{sn}"] = r.mean().shift(LAG).values
        X[f"flag5_n_{sn}"] = m.flag5.rolling(n, min_periods=1).sum().shift(LAG).values
        X[f"starts_n_{sn}"] = m.is_start.rolling(n, min_periods=1).sum().shift(LAG).values
    last_s = pd.Series(np.where(m.is_start.values > 0, idx, np.nan)).ffill().values
    last_f = pd.Series(np.where(m.flag5.values > 0, idx, np.nan)).ffill().values
    X["since_start"] = pd.Series(idx - last_s).shift(LAG).values
    X["since_flag5"] = pd.Series(idx - last_f).shift(LAG).values
    X["hour"], X["dow"] = G.hour.values, G.dayofweek.values
    for col in ["vol_norm_frac", "total_norm_usd", "trades_norm", "oi_norm_frac", "gap_norm_bp", "wallets_norm"]:
        X[col] = d[col].shift(LAG).values
    X["total_usd_l0"] = d.total_usd.mask(d.hole_flow.fillna(True).astype(bool)).shift(LAG).values
    X["wallets_l0"] = d.wallets.mask(d.hole_wallet.fillna(True).astype(bool)).shift(LAG).values
    X["rank_total"], X["rank_move"] = RK_T[c].values, RK_M[c].values
    F = pd.DataFrame(X, index=G).astype(np.float32)
    F = pd.concat([F, MK.astype(np.float32)], axis=1)
    keep = d.state.isin(["start", "unusual", "normal"]).values
    F = F[keep]
    F.insert(0, "y", d.is_start.values[keep].astype(np.int8))
    F.insert(0, "k_utc", G[keep])
    F.insert(0, "coin", c)
    parts.append(F.reset_index(drop=True))
    print(f"[M1F] {c}: label rows {keep.sum():,}, starts {int(F.y.sum())}; {time.time() - t0:.0f} s", flush=True)
A = pd.concat(parts, ignore_index=True)
A["coin"] = pd.Categorical(A.coin, categories=coins)
del parts
nin = A.shape[1] - 3
print(f"[M1F] rows {len(A):,}; inputs {nin}; by month of k (rows, starts):")
for s, x in A.groupby(A.k_utc.dt.to_period("M")):
    print(f"[M1F]   {s}: {len(x):,} rows, {int(x.y.sum()):,} starts")
A.to_parquet(OUTP, index=False)
print(f"[M1F] wrote {OUTP}; {time.time() - t0:.0f} s")
