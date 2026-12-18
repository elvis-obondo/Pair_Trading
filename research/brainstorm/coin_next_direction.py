"""Direction of the windows right after the start window: same way as the start window, or the other way? Data only.

    python -I research/brainstorm/coin_next_direction.py <in_dir> <dir_coin1> <COIN1> [<dir_coin2> <COIN2> ...]

Rules (user, 2026-12-11):
  Start window [t, t+5); its direction = sign of mid[t+4] / mid[t-1] - 1 (episodes: the file's direction column).
  After it (as coin_next_window.py): 1st = mid[t+9] / mid[t+4] - 1, 2nd = mid[t+14] / mid[t+9] - 1, together = mid[t+14] / mid[t+4] - 1.
  SAME = the move after has the start window's sign; OTHER = opposite sign; FLAT = exactly unchanged (|move| < 1e-12). Share same = same / (same + other).
  Reference: every 5-minute window with a non-zero move of its own, same rule (does the next window usually follow a normal window's direction?).
  Price as the pipeline (fill1 mids to 2026-07-07, asset-context mid_px after).
"""
import os, sys
import numpy as np
import pandas as pd

pd.set_option("display.width", 250)
IN, args = sys.argv[1], sys.argv[2:]
TEND = pd.Timestamp("2026-10-13 23:59")
WINS = [("1st window after", 4, 9), ("2nd window after", 9, 14), ("1st + 2nd together", 4, 14)]
rows = []
for d, coin in zip(args[0::2], args[1::2]):
    pfx = coin.lower()
    T0 = pd.read_parquet(os.path.join(d, f"{pfx}_after_start_baseline.parquet")).start_utc.min().normalize() - pd.Timedelta(days=7)
    m = pd.read_parquet(os.path.join(IN, f"mids_{coin}_full.parquet"))
    m = pd.Series(m.mid.values, index=pd.to_datetime(m.minute, unit="m"))
    c = pd.read_parquet(os.path.join(IN, f"ctxs_{coin}_vaultmonths.parquet"), columns=["time", "mid_px"])
    c = pd.Series(c.mid_px.values, index=pd.to_datetime(c["time"]).dt.tz_localize(None).dt.floor("min"))
    p = pd.concat([m, c]).sort_index()
    p = p[~p.index.duplicated(keep="last")].reindex(pd.date_range(T0, TEND, freq="min"))
    mv = lambda st, k0, k1: p.reindex(st + pd.Timedelta(minutes=k1)).values / p.reindex(st + pd.Timedelta(minutes=k0)).values - 1

    allw = pd.date_range(T0 + pd.Timedelta(days=7), TEND - pd.Timedelta(minutes=14), freq="5min")
    own = mv(allw, -1, 4)
    groups = [("every window (non-zero own move)", allw, np.sign(own), np.abs(own) >= 1e-12)]
    for name in ("overall", "weekly"):
        E = pd.read_csv(os.path.join(d, f"{pfx}_episodes_{name}.csv"), parse_dates=["start_utc"])
        st = pd.DatetimeIndex(E.start_utc)
        groups.append((f"dataset {name} episodes", st, np.where(E.direction == "up", 1.0, -1.0), np.ones(len(st), bool)))
    for gname, st, sgn, keep in groups:
        for wname, k0, k1 in WINS:
            x = mv(st, k0, k1)
            ok = keep & ~np.isnan(x) & ~np.isnan(sgn)
            x, s = x[ok], sgn[ok]
            flat = np.abs(x) < 1e-12
            same = (~flat) & (np.sign(x) == s)
            other = (~flat) & (np.sign(x) == -s)
            rows.append({"coin": coin, "group": gname, "window": wname, "n": int(ok.sum()), "same": int(same.sum()), "other": int(other.sum()),
                         "flat": int(flat.sum()), "share_same_%": 100 * same.sum() / max(1, same.sum() + other.sum())})
R = pd.DataFrame(rows)
print("[NEXTDIR] does the price keep the start window's direction in the windows after it? share same = same / (same + other)")
for wname, _, _ in WINS:
    print(f"\n  {wname}")
    print(R[R.window == wname].drop(columns="window").round(1).to_string(index=False))
