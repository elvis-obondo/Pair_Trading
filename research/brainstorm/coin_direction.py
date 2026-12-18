"""Direction check from the merged episode files: did the biggest move after the start window CONTINUE the start direction or REVERSE it,
and does a feature with a side split that? Data only.

    python -I research/brainstorm/coin_direction.py <dir_coin1> <COIN1> [<dir_coin2> <COIN2> ...]

Rules (user, 2026-12-11):
  P_END = price at the start window's last minute = start_price x (1 + move_%/100). SIZE = size_after_% (biggest distance up or down from P_END
    in the rest of the 6 hours). PEAK = the episode's peak (highest mid for an up start, lowest for a down start, over the whole 6 hours).
  STEP 1, per episode:
    peak after the start window (peak_utc >= start + 5 min): the furthest move in the start direction after the window is exactly
      CONT = |peak / P_END - 1| x 100. CONTINUED if CONT >= SIZE x (1 - 1e-4) (csv rounding), else REVERSED.
    peak inside the start window: the furthest move in the start direction after the window is at most |peak / P_END - 1| x 100 = BOUND.
      REVERSED if SIZE > BOUND x (1 + 1e-4) + 1e-9; otherwise CAN'T TELL.
    Share continued = continued / (continued + reversed); ~50% if the start direction says nothing.
  STEP 2, the same share inside groups (episodes with step 1 known):
    net buys before = buy_before_usd - sell_before_usd (wallet file, 5 minutes before): AGREES with the start direction if its sign matches
      (up start and > 0, down start and < 0); DISAGREES if opposite; ZERO if 0.
    net buys at start = buys_usd - sells_usd (flow, start window): same grouping.
    OI = oi_change_% over the start window: ROSE (> 0) / FELL (< 0) / FLAT.
    oracle gap at the window's end (gap_end_bp = HL mid / oracle - 1): AGREES if Hyperliquid is behind the oracle in the start direction
      (up start and gap < 0, down start and gap > 0); DISAGREES if ahead; ZERO if 0.
Prints only.
"""
import os, sys
import numpy as np
import pandas as pd

pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
args = sys.argv[1:]
s1, s2 = [], []


def side(x, sgn):
    v = np.sign(x) * sgn
    return np.where(x.isna(), "blank", np.where(v > 0, "agrees", np.where(v < 0, "disagrees", "zero")))


for d, coin in zip(args[0::2], args[1::2]):
    pfx = coin.lower()
    for name in ("overall", "weekly"):
        E = pd.read_csv(os.path.join(d, f"{pfx}_episodes_{name}.csv"), parse_dates=["start_utc", "peak_utc"])
        E = E[E["size_after_%"].notna()].copy()
        p_end = E.start_price * (1 + E["move_%"] / 100)
        dist = (E.peak_price / p_end - 1).abs() * 100
        after = E.peak_utc >= E.start_utc + pd.Timedelta(minutes=5)
        size = E["size_after_%"]
        res = np.where(after, np.where(dist >= size * (1 - 1e-4), "continued", "reversed"),
                       np.where(size > dist * (1 + 1e-4) + 1e-9, "reversed", "cant_tell"))
        E["res"] = res
        n_c, n_r, n_u = (E.res == "continued").sum(), (E.res == "reversed").sum(), (E.res == "cant_tell").sum()
        s1.append({"coin": coin, "dataset": name, "episodes": len(E), "continued": int(n_c), "reversed": int(n_r), "cant_tell": int(n_u),
                   "share_continued_%": 100 * n_c / (n_c + n_r) if n_c + n_r else np.nan,
                   "share_continued_up_%": 100 * ((E.res == "continued") & (E.direction == "up")).sum() / max(1, ((E.res != "cant_tell") & (E.direction == "up")).sum()),
                   "share_continued_down_%": 100 * ((E.res == "continued") & (E.direction == "down")).sum() / max(1, ((E.res != "cant_tell") & (E.direction == "down")).sum())})
        K = E[E.res != "cant_tell"].copy()
        sgn = np.where(K.direction == "up", 1, -1)
        feats = {"net buys before": side(K.buy_before_usd - K.sell_before_usd, sgn),
                 "net buys at start": side(K.buys_usd - K.sells_usd, sgn),
                 "OI over the window": np.where(K["oi_change_%"].isna(), "blank", np.where(K["oi_change_%"] > 0, "rose", np.where(K["oi_change_%"] < 0, "fell", "flat"))),
                 "oracle gap (HL behind oracle)": side(-K.gap_end_bp, sgn)}
        for fname, g in feats.items():
            for grp in pd.unique(g):
                m = g == grp
                s2.append({"coin": coin, "dataset": name, "feature": fname, "group": grp, "n": int(m.sum()),
                           "share_continued_%": 100 * (K.res[m] == "continued").mean()})
print("[DIRECTION] STEP 1: biggest move after the start window, continued vs reversed the start direction")
print(pd.DataFrame(s1).round(1).to_string(index=False))
print("\n[DIRECTION] STEP 2: share continued, by feature group (episodes with step 1 known)")
T = pd.DataFrame(s2)
order = {"agrees": 0, "disagrees": 1, "rose": 0, "fell": 1, "zero": 2, "flat": 2, "blank": 3}
T["o"] = T.group.map(order)
T = T.sort_values(["feature", "coin", "dataset", "o"]).drop(columns="o")
print(T.round(1).to_string(index=False))
