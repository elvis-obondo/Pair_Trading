"""SPIKE3 step 2: the model table = every SPIKE3 label row (coin c, decision minute m) with the inputs that end at the end of minute m.

    python -I research/brainstorm/spike3_join.py <feat_all_dir> <labels_dir> <coins_file> <out_dir>

Design: research/brainstorm/SPIKE3_DESIGN.md section 3 (checker GO 2026-12-17; user "yes run step 2", 2026-12-17).
<feat_all_dir>/<coin>_spike2_feat.parquet: spike2_features.py run with ALL_ROWS=1 (every minute t of the grid, whatever its SPIKE2 state; the
  code is unchanged, checker GO). Its row t holds inputs that end at the end of minute t-2: window measures W(j) with j <= t-6 (minutes up to
  t-2), minute measures at minutes <= t-2, the wallet bin ending at or before t-1 (checker 2026-12-17: the timing of row t = m+2 is exactly
  "inputs up to the end of minute m", including the market snapshot and the norms carried with each measured row).
<labels_dir>/<coin>_spike3_labels.parquet: spike3_labels.py (step 1, checker GO; strict CALM, user 2026-12-17).
JOIN: decision minute m = t - 2 minutes. The SPIKE2 columns y and is_repeat (the old target) are dropped; they are never inputs.
  Kept rows = SPIKE3 label rows (label_row True). Columns: coin, m_utc, y (the burst label), calm (1 / 0 / blank), in_burst, then every input.
RECEIPTS (per coin; a failure stops with exit 2): every SPIKE3 label row finds its feature row (t = m + 2 is on the grid); no input column is named y, is_repeat, big, trade5, ratio_big or ratio_trade (no label field leaks in as an input).
Writes <out_dir>/<coin>_spike3_feat.parquet.
"""
import os, sys
import numpy as np
import pandas as pd

FA, LD, CF, OUT = sys.argv[1:5]
coins = [c.strip() for c in open(CF) if c.strip()]
os.makedirs(OUT, exist_ok=True)
LEAK = {"y", "is_repeat", "big", "trade5", "ratio_big", "ratio_trade", "label_row", "price_norm", "trade_norm"}
tr = ty = 0
for c in coins:
    F = pd.read_parquet(os.path.join(FA, f"{c.lower()}_spike2_feat.parquet"))
    F = F.drop(columns=["y", "is_repeat"])
    F.insert(1, "m_utc", F.t_utc - pd.Timedelta(minutes=2))
    F = F.drop(columns=["t_utc"])
    L = pd.read_parquet(os.path.join(LD, f"{c.lower()}_spike3_labels.parquet"), columns=["t_utc", "label_row", "y", "calm", "in_burst"])
    L = L[L.label_row].drop(columns=["label_row"]).rename(columns={"t_utc": "m_utc"})
    X = L.merge(F, on="m_utc", how="left", indicator=True)
    miss = int((X._merge != "both").sum())
    X = X.drop(columns=["_merge"])
    X.insert(0, "coin", X.pop("coin").fillna(c))
    bad = sorted(LEAK & set(X.columns[5:]))
    print(f"[SP3J] {c}: label rows {len(L):,}; joined {len(X) - miss:,}; missing feature row {miss}; y=1 {int(X.y.sum()):,}; "
          f"inputs {X.shape[1] - 5}; label fields among inputs {bad}", flush=True)
    if miss or bad:
        print(f"[SP3J] {c} RECEIPT FAIL"); sys.exit(2)
    X["y"] = X.y.astype(np.int8)
    X.to_parquet(os.path.join(OUT, f"{c.lower()}_spike3_feat.parquet"), index=False)
    tr += len(X); ty += int(X.y.sum())
    del F, L, X
print(f"[SP3J] ALL {len(coins)} coins: rows {tr:,}; y=1 {ty:,} ({ty / tr:.4%})")
