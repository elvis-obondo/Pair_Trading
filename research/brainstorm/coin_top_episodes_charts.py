"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values) 7.5x / 6-hour episodes: charts of the 5 biggest rises and the 5 biggest falls (move from start to peak) per dataset. Data only.

    COIN=<coin> python -I research/brainstorm/coin_top_episodes_charts.py <data_dir> <out_dir>

Reads <out_dir>/anime_episodes75_{overall,weekly}.csv and anime_unusual_{overall,weekly}.csv; price files as in coin_episodes_75.py.
Episodes starting 2026-03-16 23:00 .. 2026-03-17 06:00 (the ANIME spike) left out (user 2026-12-10).
Panels as in coin_episodes_75.py: 1 h before start to start + 6 h; dark orange = >= 7.5x window, light = >= 5x; green = start; red = peak.
Writes <out_dir>/anime_top75_{overall,weekly}_{up,down}.png and prints the episodes shown.
"""
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D, OUT = sys.argv[1], sys.argv[2]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
T0 = pd.Timestamp(pd.read_parquet(os.path.join(D, f"flow_{COIN}.parquet"), columns=["date"]).date.min()).tz_localize(None).normalize()   # where the coin's data starts
pd.set_option("display.width", 250)
TEND = pd.Timestamp((os.environ.get("DATA_END") or "20261013")) + pd.Timedelta(minutes=1439)   # DATA_END (env, YYYYMMDD) 23:59; default 2026-10-13
KS, LEN, W5 = 7.5, pd.Timedelta(hours=6), pd.Timedelta(minutes=5)
SKIP = (pd.Timestamp("2026-03-16 23:00"), pd.Timestamp("2026-03-17 06:00")) if COIN == "ANIME" else (pd.Timestamp.max, pd.Timestamp.max)   # the ANIME spike
m = pd.read_parquet(os.path.join(D, f"mids_{COIN}_full.parquet"))
m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
c = pd.read_parquet(os.path.join(D, f"ctxs_{COIN}_vaultmonths.parquet"), columns=["time", "mid_px"])
c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
p = pd.concat([m, c]).sort_index()
p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))

for name in ("overall", "weekly"):
    E = pd.read_csv(os.path.join(OUT, f"{PFX}_episodes75_{name}.csv"), parse_dates=["start_utc", "peak_utc"])
    E = E[~E.start_utc.between(*SKIP)]
    W = pd.read_csv(os.path.join(OUT, f"{PFX}_unusual_{name}.csv"), parse_dates=["start_utc"])
    W["strong"] = (W.ratio_move >= KS) & (W.ratio_total >= KS)
    for d, top in (("up", E[E.direction == "up"].nlargest(5, "move_to_peak_%")), ("down", E[E.direction == "down"].nsmallest(5, "move_to_peak_%"))):
        print(f"\n[TOP75] {name} {d}: 5 biggest moves to peak")
        print(top[["start_utc", "direction", "move_to_peak_%", "peak_utc", "windows_to_peak", "windows_75x_in_6h", "windows_5x_in_6h", "price_minutes_of_360"]].round(2).to_string(index=False))
        fig, ax = plt.subplots(5, 1, figsize=(12, 16))
        for i, (_, e) in enumerate(top.iterrows()):
            ts = e.start_utc
            a, b = ts - pd.Timedelta(hours=1), ts + LEN
            y = (p.loc[a:b] / e.start_price - 1) * 100
            A = ax[i]
            for _, w in W[(W.start_utc >= a) & (W.start_utc < b)].iterrows():
                A.axvspan(w.start_utc, w.start_utc + W5, color="darkorange" if w.strong else "orange", alpha=0.6 if w.strong else 0.25, lw=0)
            A.plot(y.index, y.values, lw=0.8, color="black")
            A.axvline(ts, color="green", ls="--", lw=0.8)
            A.axhline(e["move_to_peak_%"], color="grey", ls=":", lw=0.8)
            A.plot([e.peak_utc], [e["move_to_peak_%"]], "o", color="red", ms=4)
            A.axhline(0, color="grey", lw=0.4)
            A.set_ylabel("% from start")
            A.set_title(f"#{i + 1}: start {ts:%Y-%m-%d %H:%M} {d}; peak {e['move_to_peak_%']:+.2f}% after {e.windows_to_peak} windows; "
                        f"{e.windows_75x_in_6h} windows >=7.5x, {e.windows_5x_in_6h} >=5x in the 6 h", fontsize=9)
        fig.suptitle(f"{COIN}, dataset {name}: 5 biggest {'rises' if d == 'up' else 'falls'} (7.5x start, 6-hour episode; ANIME 03-17 spike left out). "
                     f"Dark orange = >=7.5x window, light = >=5x, green = start, red = peak", fontsize=9)
        fig.tight_layout()
        fn = os.path.join(OUT, f"{PFX}_top75_{name}_{d}.png")
        fig.savefig(fn, dpi=100)
        print(f"[TOP75] wrote {fn}")
