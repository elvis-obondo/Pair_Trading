"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values) episodes, version 7.5x start + fixed 6-hour episode: episodes, 5 samples per dataset, and their charts. Data only.

    COIN=<coin> python -I research/brainstorm/coin_episodes_75.py <data_dir> <out_dir>

Rules (user, 2026-12-10):
  START = a 5-minute window with ratio_move >= 7.5 AND ratio_total >= 7.5 (same norms as coin_unusual_windows.py: dataset 1 running overall,
    dataset 2 previous week). No overlaps: after a start, the next start is the first such window starting at or after start + 6 h.
  EPISODE = [start, start + 6 h) = 72 windows. DIRECTION = the start window's direction. P0 = mid at the minute before the start window.
  PEAK = highest mid (up) / lowest mid (down) within the 6 hours, first minute if tied. WINDOWS TO PEAK counted from the start window (= 1).
SAMPLES per dataset (numpy default_rng seed 20261210), episodes starting 2026-03-16 23:00 .. 2026-03-17 06:00 left out (the ANIME spike):
  1 up, peak in window 1   2 down, low in window 1   3 up, peak at window >= 12   4 down, low at window >= 12   5 peak at windows 2..11.
OPEN INTEREST at the start window (user 2026-12-10): oi_change = OI[last minute of the window] / OI[minute before the window] - 1 (asset contexts,
  open_interest as stored). Norm = the middle |5-minute OI change| (every start minute, overlapping), by the dataset's own rule: dataset 1 running,
  from all 5-minute changes ending before the day's 00:00 (from 2025-06-01); dataset 2 from the 7-day block before. oi_ratio = |oi_change| / norm
  (blank, and flagged, if the norm is 0). oi_dir = up (positions opened) / down (closed) / flat.
ORACLE GAP (user 2026-12-11): gap_bp = (mid_px / oracle_px - 1) x 10,000 per minute, both from the asset contexts. gap_before_bp = the minute before the
  start window; gap_end_bp = the window's last minute. Norm = the middle |gap| over minutes, by the dataset's rule (dataset 1 running: all minutes before
  the day's 00:00, from 2025-06-01; dataset 2: the 7-day block before). gap_ratio = |gap_end_bp| / norm.
CHARTS: 1 h before the start to the end of the 6 hours; dark orange = windows at >= 7.5x on both, light orange = other unusual (>= 5x) windows;
  green = start; red dot = peak; grey dotted = peak level. One PNG per dataset.
Writes <out_dir>/anime_episodes75_{overall,weekly}.csv, anime_samples75.csv, anime_samples75_{overall,weekly}.png.
HMSTR (user 2026-12-11, option 3): its 5-minute price moves and OI changes are mostly zero (coarse price step), so its norms are the middle of the
  non-zero changes only (|change| > 1e-9). Every other coin: the middle of all changes, as written above.
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D, OUT = sys.argv[1], sys.argv[2]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
NONZERO = COIN in {"HMSTR"}   # user 2026-12-11, option 3: for HMSTR the price-move and OI-change norms are the middle of the NON-ZERO moves only
EPS = 1e-9                     # a 5-minute change smaller than this counts as zero (float noise)
T0 = pd.Timestamp(pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date"]).date.min()).tz_localize(None).normalize()   # where the coin's data starts
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
KS, LEN, W5 = 7.5, pd.Timedelta(hours=6), pd.Timedelta(minutes=5)
SKIP = (pd.Timestamp("2026-03-16 23:00"), pd.Timestamp("2026-03-17 06:00")) if COIN == "ANIME" else (pd.Timestamp.max, pd.Timestamp.max)   # the ANIME spike

m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"))
c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
print(f"[EP75] coin {COIN}; data start (T0) {T0}")
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))

# ---- open interest per minute and its 5-minute-change norms
o = pd.concat([pd.read_parquet(os.path.join(D, f), columns=["time", "open_interest", "mid_px", "oracle_px"]) for f in (f"ctxs_{COIN}_search.parquet", f"ctxs_{COIN}_vaultmonths.parquet")])
o.index = pd.to_datetime(o["time"]).dt.tz_localize(None).dt.floor("min")
o = o[~o.index.duplicated(keep="last")].sort_index().reindex(pd.date_range(T0, TEND, freq="min"))
oi = o.open_interest
orc = o.oracle_px
gap = (o.mid_px / o.oracle_px - 1) * 1e4
ga = gap.abs().dropna()
gap_run = {d: np.median(ga.values[ga.index.values < d.to_datetime64()]) for d in pd.date_range(T0 + pd.Timedelta(days=7), TEND.normalize(), freq="D")}
gap_blk = ga.groupby(((ga.index - T0) // pd.Timedelta(days=7)).astype(int)).median()
print(f"[EP75] oracle gap minutes {len(ga):,}; middle |gap| whole period {ga.median():.2f} bp (shown for scale only; norms are running / previous block)")
print(f"[EP75] OI minutes with a value {oi.notna().sum():,} of {len(oi):,}; minutes unchanged from the minute before {(oi.diff() == 0).mean():.4f}")
oc = (oi.shift(-5) / oi - 1).abs().dropna()
if NONZERO:
    print(f"[EP75] {COIN}: OI norms from non-zero 5-minute OI changes only: {int((oc > EPS).sum()):,} of {len(oc):,}")
    oc = oc[oc > EPS]
oc_end = (oc.index + pd.Timedelta(minutes=5)).values
oi_run = {d: np.median(oc.values[oc_end < d.to_datetime64()]) for d in pd.date_range(T0 + pd.Timedelta(days=7), TEND.normalize(), freq="D")}
BLK = pd.Timedelta(days=7)
ob = pd.DataFrame({"v": oc.values, "b": ((oc.index - T0) // BLK).astype(int), "e": ((oc.index + pd.Timedelta(minutes=5) - T0) // BLK).astype(int)})
oi_blk = ob[ob.b == ob.e].groupby("b").v.median()
print(f"[EP75] OI norms: running norm 0 on {sum(v == 0 for v in oi_run.values())} of {len(oi_run)} days; block norm 0 in {int((oi_blk == 0).sum())} of {len(oi_blk)} blocks")


def oi_cols(ts, name):
    a, b = oi.get(ts - pd.Timedelta(minutes=1)), oi.get(ts + pd.Timedelta(minutes=4))
    ch = b / a - 1 if pd.notna(a) and pd.notna(b) else np.nan
    nm = oi_run.get(ts.normalize(), np.nan) if name == "overall" else oi_blk.get(int((ts - T0) // BLK) - 1, np.nan)
    return {"oi_change_%": ch * 100, "oi_norm_%": nm * 100, "oi_ratio": abs(ch) / nm if nm and nm > 0 else np.nan, "oi_norm_zero": bool(nm == 0),
            "oi_dir": "flat" if ch == 0 else ("up" if ch > 0 else ("down" if ch < 0 else "blank"))}


def gap_cols(ts, name):
    g0, g1 = gap.get(ts - pd.Timedelta(minutes=1)), gap.get(ts + pd.Timedelta(minutes=4))
    nm = gap_run.get(ts.normalize(), np.nan) if name == "overall" else gap_blk.get(int((ts - T0) // BLK) - 1, np.nan)
    return {"gap_before_bp": g0, "gap_end_bp": g1, "gap_norm_bp": nm, "gap_ratio": abs(g1) / nm if nm and nm > 0 else np.nan}


groups = [("1 up, peak in window 1", lambda e: (e.direction == "up") & (e.windows_to_peak == 1)),
          ("2 down, low in window 1", lambda e: (e.direction == "down") & (e.windows_to_peak == 1)),
          ("3 up, peak at window >= 12", lambda e: (e.direction == "up") & (e.windows_to_peak >= 12)),
          ("4 down, low at window >= 12", lambda e: (e.direction == "down") & (e.windows_to_peak >= 12)),
          ("5 peak at windows 2-11", lambda e: e.windows_to_peak.between(2, 11))]
samples = []
for name in ("overall", "weekly"):
    W = pd.read_csv(os.path.join(OUT, f"{PFX}_unusual_{name}.csv"), parse_dates=["start_utc"]).sort_values("start_utc").reset_index(drop=True)
    W["strong"] = (W.ratio_move >= KS) & (W.ratio_total >= KS)
    rows, nxt = [], pd.Timestamp.min
    for _, s in W[W.strong].iterrows():
        ts = s.start_utc
        if ts < nxt:
            continue
        nxt = ts + LEN
        up = s.direction == "up"
        p0 = p.get(ts - pd.Timedelta(minutes=1))
        seg = p.loc[ts:ts + LEN - pd.Timedelta(minutes=1)].dropna()
        tp = seg.idxmax() if up else seg.idxmin()
        inside = W[(W.start_utc >= ts) & (W.start_utc < ts + LEN)]
        rows.append({"start_utc": ts, "date": ts.date(), "direction": s.direction, "start_price": p0, "peak_utc": tp, "peak_price": seg[tp],
                     "windows_to_peak": int((tp - ts) // W5) + 1, "move_to_peak_%": (seg[tp] / p0 - 1) * 100,
                     "windows_75x_in_6h": int(inside.strong.sum()), "windows_5x_in_6h": len(inside), "price_minutes_of_360": len(seg),
                     "move_%": s["move_%"], "vol_norm_%": s["vol_norm_%"], "move_ratio": s.ratio_move,
                     "buys_usd": s.buys_usd, "buys_norm_usd": s.buys_norm_usd, "buys_ratio": s.ratio_buys,
                     "sells_usd": s.sells_usd, "sells_norm_usd": s.sells_norm_usd, "sells_ratio": s.ratio_sells,
                     "trades": s.trades, "trades_norm": s.trades_norm, "trades_ratio": s.ratio_trades, "total_ratio": s.ratio_total, **oi_cols(ts, name), **gap_cols(ts, name)})
    E = pd.DataFrame(rows)
    E.to_csv(os.path.join(OUT, f"{PFX}_episodes75_{name}.csv"), index=False, float_format="%.6g")
    print(f"\n[EP75] ===== DATASET {name.upper()}: windows at >= 7.5x on both {int(W.strong.sum()):,} -> episodes {len(E):,} (6-hour, no overlap)")
    summ = [{"group": g, "episodes": len(x), "windows_to_peak_avg": x.windows_to_peak.mean(), "windows_to_peak_middle": x.windows_to_peak.median(),
             "peak_in_window_1": int((x.windows_to_peak == 1).sum()), "move_to_peak_avg_%": x["move_to_peak_%"].mean(), "move_to_peak_middle_%": x["move_to_peak_%"].median()}
            for g, x in (("up", E[E.direction == "up"]), ("down", E[E.direction == "down"]))]
    print(pd.DataFrame(summ).round(2).to_string(index=False))

    rng = np.random.default_rng(20261210)
    Ek = E[~E.start_utc.between(*SKIP)]
    print(f"[EP75] samples drawn from {len(Ek)} episodes (left out {len(E) - len(Ek)} starting {SKIP[0]} .. {SKIP[1]})")
    fig, ax = plt.subplots(2 * len(groups), 1, figsize=(12, 5.0 * len(groups)), gridspec_kw={"height_ratios": [3, 1] * len(groups)})
    for i, (g, f) in enumerate(groups):
        pool = Ek[f(Ek)]
        if len(pool) == 0:
            print(f"[EP75] {g}: pool 0, no sample"); A, G = ax[2 * i], ax[2 * i + 1]; A.set_title(f"{name} sample {g}: none", fontsize=9); continue
        e = pool.iloc[rng.integers(len(pool))]
        samples.append({"dataset": name, "group": g, "pool_size": len(pool), **e.to_dict()})
        print(f"[EP75] {g} (pool {len(pool)}): start {e.start_utc} {e.direction}")
        print(f"[EP75]   volatility: move {e['move_%']:+.3f}% vs norm {e['vol_norm_%']:.4f}% = {e.move_ratio:.1f}x")
        print(f"[EP75]   trading: buys ${e.buys_usd:,.2f} vs ${e.buys_norm_usd:,.2f} = {e.buys_ratio:.1f}x; sells ${e.sells_usd:,.2f} vs ${e.sells_norm_usd:,.2f} = {e.sells_ratio:.1f}x; "
              f"trades {e.trades:,.0f} vs {e.trades_norm:.2f} = {e.trades_ratio:.1f}x; buys+sells {e.total_ratio:.1f}x")
        print(f"[EP75]   open interest: change {e['oi_change_%']:+.3f}% ({e.oi_dir}) vs norm {e['oi_norm_%']:.4f}% = {e.oi_ratio:.1f}x" + ("  [NORM IS 0]" if e.oi_norm_zero else ""))
        print(f"[EP75]   oracle gap: {e.gap_before_bp:+.1f} bp before -> {e.gap_end_bp:+.1f} bp at the window's end vs norm {e.gap_norm_bp:.1f} bp = {e.gap_ratio:.1f}x")
        print(f"[EP75]   episode: peak {e.peak_utc} after {e.windows_to_peak} windows, move to peak {e['move_to_peak_%']:+.2f}%; "
              f"in the 6 h: {e.windows_75x_in_6h} windows at >= 7.5x, {e.windows_5x_in_6h} at >= 5x; price minutes {e.price_minutes_of_360}/360")
        ts = e.start_utc
        a, b = ts - pd.Timedelta(hours=1), ts + LEN
        y = (p.loc[a:b] / e.start_price - 1) * 100
        A, G = ax[2 * i], ax[2 * i + 1]
        for _, w in W[(W.start_utc >= a) & (W.start_utc < b)].iterrows():
            A.axvspan(w.start_utc, w.start_utc + W5, color="darkorange" if w.strong else "orange", alpha=0.6 if w.strong else 0.25, lw=0)
        A.plot(y.index, y.values, lw=0.8, color="black", label="Hyperliquid mid")
        A.plot(y.index, (orc.loc[a:b] / e.start_price - 1).values * 100, lw=0.8, color="tab:blue", alpha=0.8, label="oracle")
        A.legend(loc="upper left", fontsize=7)
        gg = gap.loc[a:b]
        G.plot(gg.index, gg.values, lw=0.7, color="black")
        G.axhline(0, color="grey", lw=0.4)
        G.axvline(ts, color="green", ls="--", lw=0.8)
        G.set_ylabel("gap bp", fontsize=8)
        G.set_xlim(A.get_xlim())
        A.axvline(ts, color="green", ls="--", lw=0.8)
        A.axhline(e["move_to_peak_%"], color="grey", ls=":", lw=0.8)
        A.plot([e.peak_utc], [e["move_to_peak_%"]], "o", color="red", ms=4)
        A.axhline(0, color="grey", lw=0.4)
        A.set_ylabel("% from start")
        A.set_title(f"{name} sample {g}: start {ts:%Y-%m-%d %H:%M} {e.direction}; peak {e['move_to_peak_%']:+.2f}% after {e.windows_to_peak} windows; "
                    f"{e.windows_75x_in_6h} windows >=7.5x, {e.windows_5x_in_6h} >=5x in the 6 h", fontsize=9)
    fig.suptitle(f"{COIN} sample episodes (7.5x start, 6-hour episode), dataset {name}: 1 h before start to start + 6 h "
                 f"(dark orange = >=7.5x window, light = >=5x, green = start, red = peak; blue = oracle; small panel = mid vs oracle gap, bp)", fontsize=9)
    fig.tight_layout()
    fn = os.path.join(OUT, f"{PFX}_samples75_{name}.png")
    fig.savefig(fn, dpi=100)
    print(f"[EP75] wrote {os.path.join(OUT, f'{PFX}_episodes75_{name}.csv')} and {fn}")
pd.DataFrame(samples).to_csv(os.path.join(OUT, f"{PFX}_samples75.csv"), index=False, float_format="%.6g")
print(f"[EP75] wrote {os.path.join(OUT, f'{PFX}_samples75.csv')}")
