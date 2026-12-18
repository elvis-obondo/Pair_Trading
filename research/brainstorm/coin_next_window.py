"""Size of the move in the 5-minute windows right AFTER the start window (1st, 2nd, and both together), episodes vs every 5-minute window. Data only.

    python -I research/brainstorm/coin_next_window.py <in_dir> <dir_coin1> <COIN1> [<dir_coin2> <COIN2> ...]

Rules (user, 2026-12-11):
  Start window [t, t+5). Windows after it: 1st [t+5, t+10), 2nd [t+10, t+15). A window's move = its last minute's mid / the mid at the minute
    before it - 1 (the same way a window's own move is measured): 1st = mid[t+9] / mid[t+4], 2nd = mid[t+14] / mid[t+9]; also both together
    = mid[t+14] / mid[t+4] (user 2026-12-11). SIZE = |move| x 100, direction ignored. Both mids needed.
  Price as the pipeline: fill1 mids (<in_dir>/mids_{COIN}_full.parquet) to 2026-07-07, asset-context mid_px (ctxs_{COIN}_vaultmonths.parquet) after.
  Episodes = {pfx}_episodes_{overall,weekly}.csv. Every window = every back-to-back 5-minute clock window from T0 + 7 days (T0 = the coin's
    baseline first window minus 7 days, as coin_same_week.py) whose next window ends by 2026-10-13 23:59.
  Printed per coin: count, average, middle, 75th and 90th of the size, for each dataset's episodes and for every window; and the episodes'
    middle divided by every window's middle.
"""
import os, sys
import numpy as np
import pandas as pd

pd.set_option("display.width", 250)
IN, args = sys.argv[1], sys.argv[2:]
TEND = pd.Timestamp("2026-10-13 23:59")
rows = []
WINS = [("1st window after", 4, 9), ("2nd window after", 9, 14), ("1st + 2nd together", 4, 14)]


def summ(coin, label, s, base_mid=None):
    return {"coin": coin, "group": label, "count": len(s), "average_%": s.mean(), "middle_%": s.median(), "75th_%": s.quantile(0.75),
            "90th_%": s.quantile(0.9), "middle_vs_every_window": s.median() / base_mid if base_mid else np.nan}


for d, coin in zip(args[0::2], args[1::2]):
    pfx = coin.lower()
    T0 = pd.read_parquet(os.path.join(d, f"{pfx}_after_start_baseline.parquet")).start_utc.min().normalize() - pd.Timedelta(days=7)
    m = pd.read_parquet(os.path.join(IN, f"mids_{coin}_full.parquet"))
    m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
    c = pd.read_parquet(os.path.join(IN, f"ctxs_{coin}_vaultmonths.parquet"), columns=["time", "mid_px"])
    c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
    p = pd.concat([m, c]).sort_index()
    p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))

    def size(starts, k0, k1):
        a = p.reindex(starts + pd.Timedelta(minutes=k0)).values
        b = p.reindex(starts + pd.Timedelta(minutes=k1)).values
        return pd.Series(np.abs(b / a - 1) * 100, index=starts)

    allw = pd.date_range(T0 + pd.Timedelta(days=7), TEND - pd.Timedelta(minutes=14), freq="5min")
    for wname, k0, k1 in WINS:
        sb = size(allw, k0, k1)
        print(f"[NEXT] {coin} {wname}: every window {len(sb):,}, with both prices {sb.notna().sum():,}")
        sb = sb.dropna()
        bm = sb.median()
        rows.append({"window": wname, **summ(coin, "every 5-minute window", sb, bm)})
        for name in ("overall", "weekly"):
            E = pd.read_csv(os.path.join(d, f"{pfx}_episodes_{name}.csv"), parse_dates=["start_utc"])
            se = size(pd.DatetimeIndex(E.start_utc), k0, k1)
            print(f"[NEXT] {coin} {wname} {name}: episodes {len(se)}, with both prices {se.notna().sum()}")
            rows.append({"window": wname, **summ(coin, f"dataset {name} episodes", se.dropna(), bm)})
print("\n[NEXT] size of the move in the windows after the start window (%; 1st = |mid[t+9]/mid[t+4]-1|, 2nd = |mid[t+14]/mid[t+9]-1|, together = |mid[t+14]/mid[t+4]-1|)")
R = pd.DataFrame(rows)
for wname, _, _ in WINS:
    print(f"\n  {wname}")
    print(R[R.window == wname].drop(columns="window").round(3).to_string(index=False))
