"""SPIKE1 step 2: one row per 5-minute clock window for one coin, every window, with its own measures, norms, state tag and start label. Data only.

    COIN=<coin> NORM=weekly|overall python -I research/brainstorm/spike1_build.py <in_dir> <wallet_dir> <episodes_csv> <out_dir>

Design: research/brainstorm/SPIKE1_DATASET_DESIGN.md (user, 2026-12-12/13). Build NORM=weekly first; NORM=overall is a separate, later run.
Inputs (<in_dir>, as in brainstorm/coins40/in/): mids_<COIN>_full.parquet, ctxs_<COIN>_{search,vaultmonths}.parquet, flow_<COIN>.parquet;
  <wallet_dir>/wallets_<COIN>.parquet and wallet_days.txt from spike1_wallet_bins.py; <episodes_csv> = coins26/out/<coin>_episodes_<NORM>.csv (receipt only).
Every rule below is the rule of coin_unusual_windows.py / coin_episodes_75.py, copied, now kept for every window instead of the unusual ones:
  T0 = 00:00 of the first day of the flow file; TEND = DATA_END 23:59 (env DATA_END, YYYYMMDD; default 2026-10-13); blocks = 7 days counted from T0.
  Price per minute: fill1 mids, then asset-context mid_px (context wins on a shared minute). Windows [t, t+5), t on the 5-minute clock from T0.
  move = mid[t+4] / mid[t-1] - 1. Trading = taker buys, sells, trades, total over minutes t..t+4 (blank flow minutes summed as 0 and counted).
  OI change = OI[t+4] / OI[t-1] - 1. Oracle gap = (mid_px / oracle_px - 1) x 10,000 at minute t+4 (asset contexts).
  NORMS, weekly: from the 7-day block before the window's block (block 0 has none).  overall: running, from all data before the window's day
    00:00, days from T0 + 7 on. Volatility = middle |5-minute move| (every start minute); trading = middle 24-hour total / 288 (stretches every
    5 min, none touching a blank flow minute); OI = middle |5-minute OI change|; gap = middle |gap| over minutes.
  NEW (user 2026-12-13): wallets_norm = middle wallet count over the coin's windows, by the same rule (weekly: windows of the block before;
    overall: windows before the day), counting only windows with full wallet data. Per coin, never pooled. wallets_ratio = wallets / wallets_norm.
  UNUSUAL = full price and flow, both norms present, |move| >= 5 x vol norm AND total >= 5 x total norm.
  START = an unusual window with ratio_move >= 7.5 AND ratio_total >= 7.5; the next start is the first such window at or after start + 6 h.
    The 7.5 test is applied to the ratios rounded to 6 significant digits, because coin_episodes_75.py reads them from a CSV written with
    float_format %.6g; this keeps the starts identical to the episode files.
  EPISODE = the start window and the 71 windows after it (6 h).
  STATE (first that applies): start, in_episode, hole (price or flow incomplete), no_norm (vol or total norm blank), unusual, normal.
  Wallet columns from the wallet bin opening at t (and at t-5 for *_in_prev). A covered day's bin with no rows = 0 wallets.
    hole_wallet = the bin carries the wallet file's hole flag, or its day is not covered (then wallet columns are blank), or hole_flow.
    wallets_in_prev / top10_in_prev are blank when the bin 5 minutes earlier is on an uncovered day (checker 2026-12-13).
LEAD is not applied here. Each row holds its own window only; the analysis reads window k-2 and earlier for the label of window k.
RECEIPTS (printed; the coin stops with exit 2 on the first two):
  1 starts = the episode file's start_utc, exactly;
  2 at the starts, move_ratio, total_ratio, oi_ratio, gap_ratio match the episode file (relative difference < 1e-4; CSV keeps 6 digits);
  3 wallet buy/sell sums = flow taker buys/sells, on covered bins with no hole of either kind (count of bins off by > 0.01 USD and 1e-6);
  4 wallets in the bin before each start = the episode file's wallets_before; top3 share too (counts of mismatches, covered days only);
  5 rows by state; holes by kind; first and last window.
Writes <out_dir>/<coin>_spike1_<NORM>.parquet.
"""
import os, sys
import numpy as np
import pandas as pd

D, WD, EPF, OUT = sys.argv[1:5]
COIN, NORM = os.environ["COIN"], os.environ.get("NORM", "weekly")
assert NORM in ("weekly", "overall")
assert COIN != "HMSTR", "HMSTR uses non-zero norms (user 2026-12-11); not in the 26 and not handled here"
PFX = COIN.lower()
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
BLK, K, KS, LEN, W5 = pd.Timedelta(days=7), 5.0, 7.5, pd.Timedelta(hours=6), pd.Timedelta(minutes=5)
T0 = pd.Timestamp(pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date"]).date.min()).tz_localize(None).normalize()
MIN = pd.date_range(T0, TEND, freq="min")
blk_of = lambda ts: ((ts - T0) // BLK).astype(int)
WARM = T0 + pd.Timedelta(days=7)
DAYS = pd.date_range(WARM, TEND.normalize(), freq="D")
print(f"[SP1] coin {COIN}; norm {NORM}; T0 {T0}; TEND {TEND}")

# ---- price per minute (coin_unusual_windows.py)
m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"))
c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(MIN)

# ---- OI and oracle gap per minute (coin_episodes_75.py)
o = pd.concat([pd.read_parquet(os.path.join(D, f), columns=["time", "open_interest", "mid_px", "oracle_px"]) for f in (f"ctxs_{COIN}_search.parquet", f"ctxs_{COIN}_vaultmonths.parquet")])
o.index = pd.to_datetime(o["time"]).dt.tz_localize(None).dt.floor("min")
o = o[~o.index.duplicated(keep="last")].sort_index().reindex(MIN)
oi = o.open_interest
gap = (o.mid_px / o.oracle_px - 1) * 1e4

# ---- flow per minute and per window
f = pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date", "taker_buy_usd", "taker_sell_usd", "n_trades"])
f["date"] = pd.to_datetime(f["date"]).dt.tz_localize(None)
FLOW0 = f.date.min()
f = f.set_index("date").reindex(MIN)
f["blank"] = f.n_trades.isna().astype(int)
f.loc[f.index < FLOW0, "blank"] = 1
f["total"] = f.taker_buy_usd + f.taker_sell_usd
TR = ["taker_buy_usd", "taker_sell_usd", "n_trades", "total"]
b5 = f[TR].fillna(0).resample("5min").sum()
b5["blank"] = f.blank.resample("5min").sum()

# ---- norm inputs
mv = (p.shift(-5) / p - 1).abs().dropna()                                     # 5-minute moves, every start minute
r = b5[TR + ["blank"]].rolling(288).sum()                                     # 24-hour stretches every 5 min
r.index = r.index - pd.Timedelta(minutes=5 * 287)
r = r.dropna()
r = r[(r.index + pd.Timedelta(hours=24) <= TEND + pd.Timedelta(minutes=1)) & (r.blank == 0)]
oc = (oi.shift(-5) / oi - 1).abs().dropna()
ga = gap.abs().dropna()

# ---- window table
w = b5.rename(columns={"taker_buy_usd": "buys_usd", "taker_sell_usd": "sells_usd", "n_trades": "trades", "total": "total_usd"})
t = w.index
w["block"] = blk_of(t)
w["move"] = p.reindex(t + pd.Timedelta(minutes=4)).values / p.reindex(t - pd.Timedelta(minutes=1)).values - 1
w["oi_change"] = oi.reindex(t + pd.Timedelta(minutes=4)).values / oi.reindex(t - pd.Timedelta(minutes=1)).values - 1
w["gap_end_bp"] = gap.reindex(t + pd.Timedelta(minutes=4)).values
w["hole_price"] = w.move.isna()
w["hole_flow"] = w.blank > 0

# ---- wallets per window
wd = set(open(os.path.join(WD, "wallet_days.txt")).read().split())
wl = pd.read_parquet(os.path.join(WD, f"wallets_{COIN}.parquet"))
wl["bin"] = pd.to_datetime(wl["bin"])
wl = wl.set_index("bin")
absent = ~t.isin(wl.index)                                                    # bins with no row in the wallet file
wl = wl.reindex(t)
covered = pd.Series(t.strftime("%Y%m%d"), index=t).isin(wd).values
for col in ["wallets", "buy_usd", "sell_usd", "wallets_in_prev", "top10_in_prev"]:
    wl.loc[covered & absent, col] = 0                                         # covered day, no rows = no active wallet (blanks set by step 1 are kept)
prev_cov = np.r_[False, covered[:-1]]                                         # the bin at t-5 is on a covered day (t is a regular 5-minute grid)
wl.loc[~prev_cov, ["wallets_in_prev", "top10_in_prev"]] = np.nan              # first covered day's 00:00, after a day gap: no earlier bin
wl["hole"] = wl.hole.astype("boolean").fillna(False).astype(bool) | ~covered
wl.loc[~covered, ["wallets", "buy_usd", "sell_usd", "wallets_in_prev", "top10_in_prev", "top3_share", "top10_share"]] = np.nan
for col in ["wallets", "buy_usd", "sell_usd", "top3_share", "top10_share", "wallets_in_prev", "top10_in_prev"]:
    w[col if col not in ("buy_usd", "sell_usd") else "wallet_" + col] = wl[col].values
w["hole_wallet"] = wl.hole.values | w.hole_flow.values                        # a blank flow minute = fills missing, so wallet data is not full either
wn = w.loc[~w.hole_wallet, "wallets"]                                         # windows with full wallet data, for the wallet norm


# ---- norms per window
def weekly():
    ms = mv[blk_of(mv.index) == blk_of(mv.index + W5)]                        # moves inside one block
    vb = ms.groupby(blk_of(ms.index)).median()
    rs = r[blk_of(r.index) == blk_of(r.index + pd.Timedelta(hours=24) - pd.Timedelta(minutes=1))]
    tb = rs.groupby(blk_of(rs.index))[TR].median() / 288
    ob = oc[blk_of(oc.index) == blk_of(oc.index + W5)]
    ob = ob.groupby(blk_of(ob.index)).median()
    gb = ga.groupby(blk_of(ga.index)).median()
    wb = wn.groupby(blk_of(wn.index)).median()
    prev = w.block - 1
    out = {"vol_norm": prev.map(vb), "oi_norm": prev.map(ob), "gap_norm": prev.map(gb), "wallets_norm": prev.map(wb)}
    for col in TR:
        out["norm_" + col] = prev.map(tb[col])
    return pd.DataFrame(out, index=w.index)


def overall():
    v_end, v = (mv.index + W5).values, mv.values
    r_end = (r.index + pd.Timedelta(hours=24)).values
    o_end, ov = (oc.index + W5).values, oc.values
    g_t, gv = ga.index.values, ga.values
    w_end, wv = (wn.index + W5).values, wn.values                              # a window is before the day when its last minute is
    rows = []
    for d in DAYS:
        dv = d.to_datetime64()
        rr = r.loc[r_end <= dv, TR]
        rows.append({"day": d, "vol_norm": np.median(v[v_end < dv]) if (v_end < dv).any() else np.nan,   # moves ending before 00:00
                     "oi_norm": np.median(ov[o_end < dv]) if (o_end < dv).any() else np.nan,
                     "gap_norm": np.median(gv[g_t < dv]) if (g_t < dv).any() else np.nan,
                     "wallets_norm": np.median(wv[w_end <= dv]) if (w_end <= dv).any() else np.nan,
                     **{"norm_" + k: x for k, x in (rr.median() / 288).items()}})
    run = pd.DataFrame(rows).set_index("day")
    return run.reindex(w.index.normalize()).set_index(w.index)


N = weekly() if NORM == "weekly" else overall()
w = w.join(N)

# ---- ratios, unusual, starts
w["ratio_move"] = w.move.abs() / w.vol_norm
for col, nm in [("taker_buy_usd", "buys"), ("taker_sell_usd", "sells"), ("n_trades", "trades"), ("total", "total")]:
    src = {"taker_buy_usd": "buys_usd", "taker_sell_usd": "sells_usd", "n_trades": "trades", "total": "total_usd"}[col]
    w[f"ratio_{nm}"] = w[src] / w["norm_" + col]
w["oi_norm_zero"] = w.oi_norm == 0
w["oi_ratio"] = (w.oi_change.abs() / w.oi_norm).where(w.oi_norm > 0)
w["gap_ratio"] = (w.gap_end_bp.abs() / w.gap_norm).where(w.gap_norm > 0)
w["wallets_ratio"] = (w.wallets / w.wallets_norm).where(w.wallets_norm > 0)
full = ~w.hole_price & ~w.hole_flow
has_norm = w.vol_norm.notna() & w.norm_total.notna()
w["unusual"] = full & has_norm & (w.move.abs() >= K * w.vol_norm) & (w.total_usd >= K * w.norm_total)
r6 = lambda s: s.map(lambda v: float(f"{v:.6g}") if pd.notna(v) else np.nan)
strong = w.unusual & (r6(w.ratio_move) >= KS) & (r6(w.ratio_total) >= KS)
starts, nxt = [], pd.Timestamp.min
for ts in w.index[strong]:
    if ts >= nxt:
        starts.append(ts)
        nxt = ts + LEN
starts = pd.DatetimeIndex(starts)
w["is_start"] = w.index.isin(starts)
ep = pd.Series(pd.NaT, index=w.index, dtype="datetime64[ns]")
for ts in starts:
    ep.loc[ts:ts + LEN - W5] = ts
w["episode_start_utc"] = ep
w["window_in_episode"] = ((pd.Series(w.index, index=w.index) - ep) // W5 + 1).where(ep.notna())
w["state"] = np.select([w.is_start, ep.notna(), ~full, ~has_norm, w.unusual], ["start", "in_episode", "hole", "no_norm", "unusual"], "normal")

# ---- receipts
E = pd.read_csv(EPF, parse_dates=["start_utc"])
fs = pd.DatetimeIndex(E.start_utc).sort_values()
miss, extra = fs.difference(starts), starts.difference(fs)
print(f"[SP1] RECEIPT 1 starts: built {len(starts):,}, episode file {len(fs):,}; in file not built {len(miss)}, built not in file {len(extra)}")
for x in list(miss[:10]) + list(extra[:10]):
    print(f"[SP1]   differs: {x}  ({'file only' if x in miss else 'built only'})")
bad = len(miss) + len(extra) > 0
S = w.loc[w.index.intersection(fs)]
Ei = E.set_index("start_utc").loc[S.index]
for mine, theirs in [("ratio_move", "move_ratio"), ("ratio_total", "total_ratio"), ("oi_ratio", "oi_ratio"), ("gap_ratio", "gap_ratio")]:
    a, b = S[mine].values, Ei[theirs].values
    both = ~np.isnan(a) & ~np.isnan(b)
    rel = np.abs(a[both] - b[both]) / np.maximum(np.abs(b[both]), 1e-12)
    blank_diff = int((np.isnan(a) != np.isnan(b)).sum())
    off = int((rel > 1e-4).sum())
    print(f"[SP1] RECEIPT 2 {mine}: compared {int(both.sum())}, off by > 1e-4 relative {off}, blank in one only {blank_diff}, max rel diff {rel.max() if len(rel) else 0:.2e}")
    bad |= off > 0 or blank_diff > 0
ok = ~w.hole_wallet & ~w.hole_flow
for mine, theirs in [("wallet_buy_usd", "buys_usd"), ("wallet_sell_usd", "sells_usd")]:
    d = (w.loc[ok, mine] - w.loc[ok, theirs]).abs()
    off = int((d > np.maximum(0.01, 1e-6 * w.loc[ok, theirs].abs())).sum())
    print(f"[SP1] RECEIPT 3 {mine} vs flow {theirs}: bins compared {int(ok.sum()):,}, off {off:,}, max abs diff {d.max():.4f} USD")
bef = w.reindex(S.index - W5)
cov = ~bef.hole_wallet.fillna(True).astype(bool).values & ~(Ei.hole_before.astype(str).str.lower() == "true").values
wb_off = int((bef.wallets.values[cov] != Ei.wallets_before.values[cov]).sum())
t3a, t3b = bef.top3_share.values[cov], Ei.top3_share_before.values[cov]
t3_off = int(((np.abs(t3a - t3b) > 1e-4) | (np.isnan(t3a) != np.isnan(t3b))).sum())
print(f"[SP1] RECEIPT 4 bin before each start (covered, no hole): compared {int(cov.sum())}; wallets_before off {wb_off}; top3_share_before off {t3_off}")
print(f"[SP1] RECEIPT 5 rows {len(w):,}, first window {w.index[0]}, last {w.index[-1]}; by state:")
print(w.state.value_counts().reindex(["start", "in_episode", "unusual", "normal", "no_norm", "hole"]).fillna(0).astype(int).to_string())
print(f"[SP1]   holes: price {int(w.hole_price.sum()):,}, flow {int(w.hole_flow.sum()):,}, wallet {int(w.hole_wallet.sum()):,} "
      f"(day not covered {int((~covered).sum()):,}); oi_norm zero {int(w.oi_norm_zero.sum()):,}")

cols = ["block", "state", "is_start", "episode_start_utc", "window_in_episode",
        "move", "ratio_move", "buys_usd", "sells_usd", "trades", "total_usd", "ratio_buys", "ratio_sells", "ratio_trades", "ratio_total",
        "oi_change", "oi_ratio", "oi_norm_zero", "gap_end_bp", "gap_ratio",
        "wallets", "wallets_ratio", "wallets_in_prev", "wallet_buy_usd", "wallet_sell_usd", "top3_share", "top10_share", "top10_in_prev",
        "vol_norm", "norm_taker_buy_usd", "norm_taker_sell_usd", "norm_n_trades", "norm_total", "oi_norm", "gap_norm", "wallets_norm",
        "hole_price", "hole_flow", "hole_wallet"]
X = w[cols].rename(columns={"move": "move_frac", "oi_change": "oi_change_frac", "vol_norm": "vol_norm_frac", "oi_norm": "oi_norm_frac",
                            "norm_taker_buy_usd": "buys_norm_usd", "norm_taker_sell_usd": "sells_norm_usd", "norm_n_trades": "trades_norm",
                            "norm_total": "total_norm_usd", "gap_norm": "gap_norm_bp"})
X.insert(0, "start_utc", X.index)
X.insert(0, "coin", COIN)
path = os.path.join(OUT, f"{PFX}_spike1_{NORM}.parquet")
X.to_parquet(path, index=False)
print(f"[SP1] wrote {path} ({len(X):,} rows, {len(X.columns)} columns); receipts 1-2 {'FAIL' if bad else 'pass'}")
sys.exit(2 if bad else 0)
