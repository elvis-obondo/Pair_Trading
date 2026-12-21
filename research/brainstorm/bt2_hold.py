"""BT2 test-trade holding time (user 2026-12-20: "how long does each trade stay open?").

    python -I research/brainstorm/bt2_hold.py <bt2_test_trades.parquet>

Reads the BT2 test trades (s3 brainstorm/bt2/out/i-096fbf3a2424a494b/). Hold = (xt - tf) / 1000 seconds: from the entry fill to the exit
(for give-up and time exits, xt is the rule's own time). Prints hold seconds (min, q1, median, q3, max, mean) for all trades, per exit
type, for trades won and lost at 5 bp slip (won = pnl_5 > 0), and per test month. Receipt: 132 trades (bt2.log FOLD TEST sum).
"""
import sys
import numpy as np
import pandas as pd

K = pd.read_parquet(sys.argv[1])
K["hold"] = (K.xt - K.tf) / 1000
print(f"[BH] trades {len(K):,}; negative holds {int((K.hold < 0).sum())}")
print("[BH] TABLE group | trades | min s | q1 s | median s | q3 s | max s | mean s")
g = lambda name, h: print(f"[BH] TABLE {name} | {len(h)} | {h.min():.1f} | {np.percentile(h, 25):.1f} | {np.median(h):.1f} | "
                          f"{np.percentile(h, 75):.1f} | {h.max():.1f} | {h.mean():.1f}")
g("all", K.hold)
for ty, k in K.groupby("type"):
    g(f"exit {ty}", k.hold)
g("won at 5 bp", K.hold[K.pnl_5 > 0])
g("lost at 5 bp", K.hold[K.pnl_5 <= 0])
for fo, k in K.groupby("fold"):
    g(f"month {fo}", k.hold)
print("[BH] DONE")
