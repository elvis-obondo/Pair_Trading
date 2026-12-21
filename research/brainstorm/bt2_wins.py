"""BT2 test-trade wins at each slip (user 2026-12-20: "lets find the figures at a slippage of 5bp"; then "what is the average and median
loss/profit").

    python -I research/brainstorm/bt2_wins.py <bt2_test_trades.parquet>

Reads the BT2 test trades (s3 brainstorm/bt2/out/i-096fbf3a2424a494b/). A trade wins when pnl_S > 0. At slip S = 0, 5, 10 bp it prints:
  TABLE, per test month and for the 6 test months with trades together (October has none): trades, won, win rate, average and median
    win $, average and median loss $, average and median of all trades $, total $;
  EXIT, per exit type (stop, trail, giveup, time, target, double) over all test trades: trades, won, average and median $, total $.
Each month's total and the 10 bp win rate are to be compared with the FOLD TEST lines in bt2.log when reporting.
"""
import sys
import numpy as np
import pandas as pd

K = pd.read_parquet(sys.argv[1])
print(f"[BW] trades {len(K):,}; folds {sorted(K.fold.unique())}")
f = lambda x, g: f"{g(x):.3f}" if len(x) else "nan"
print("[BW] TABLE slip bp | test month | trades | won | win rate | avg win $ | median win $ | avg loss $ | median loss $ | avg all $ | "
      "median all $ | total $")
for S in (0, 5, 10):
    c = f"pnl_{S}"
    for name, k in list(K.groupby("fold")) + [("6 months with trades", K)]:
        w, l_ = k[c][k[c] > 0], k[c][k[c] <= 0]
        print(f"[BW] TABLE {S} | {name} | {len(k)} | {len(w)} | {len(w) / len(k):.3f} | {f(w, np.mean)} | {f(w, np.median)} | "
              f"{f(l_, np.mean)} | {f(l_, np.median)} | {f(k[c], np.mean)} | {f(k[c], np.median)} | {k[c].sum():.2f}")
print("[BW] EXIT slip bp | exit type | trades | won | avg $ | median $ | total $")
for S in (0, 5, 10):
    c = f"pnl_{S}"
    for ty, k in K.groupby("type"):
        print(f"[BW] EXIT {S} | {ty} | {len(k)} | {int((k[c] > 0).sum())} | {f(k[c], np.mean)} | {f(k[c], np.median)} | {k[c].sum():.2f}")
print("[BW] DONE")
