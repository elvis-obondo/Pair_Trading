"""SPIKE3-POST follow-up 2 (user 2026-12-19): per coin, how far the price goes from the alarm to its peak, hits and false alarms apart.

    python -I research/brainstorm/spike3_post_coin.py <post_alarms.parquet> <out_dir>

Reads only the SPIKE3-POST alarm table (spike3_post.py, e02103d). Report only. Mid prices: no spread, no fees.
FIGURES per alarm (already in the table): big5/15/30_pct = biggest |move| from the alarm price over minutes 1..5 / 1..15 / 1..30, percent;
  big5_x = the 1..5 figure in multiples of the coin's price norm; keep5 = share of the 1..5 peak still held at minute 5.
TABLE per set (ALL, CALM) x who (model, baseline) x N (20 in full per coin; 5 and 50 only as an all-coins row) x outcome (hit, false):
  per coin and for all coins: alarms, then median, mean, q1, q3 of big5_pct, big15_pct, big30_pct, big5_x, and median keep5.
RECEIPT (exit 2): the all-coins hit and false counts at CALM model N = 20 equal SPIKE3-POST's (500 and 5,060), read from the table itself.
Writes <out_dir>/coin_moves.csv.
"""
import os, sys
import numpy as np
import pandas as pd

AP, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
log = lambda s: print(f"[SP3C] {s}", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_rows", 2000); pd.set_option("display.max_columns", 40)
A = pd.read_parquet(AP)
FIG = ["big5_pct", "big15_pct", "big30_pct", "big5_x"]


def stats(w):
    r = {"alarms": len(w)}
    for f in FIG:
        x = w[f].dropna().to_numpy(float)
        r |= {f"{f}_n": len(x), f"{f}_median": np.median(x) if len(x) else np.nan, f"{f}_mean": x.mean() if len(x) else np.nan,
              f"{f}_q1": np.percentile(x, 25) if len(x) else np.nan, f"{f}_q3": np.percentile(x, 75) if len(x) else np.nan}
    r["keep5_median"] = w.keep5.median()
    return r


rows = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in (5, 20, 50):
            w0 = A[(A.set == SET) & (A.who == who) & (A["rank"] <= n)]
            for oc, yv in (("hit", 1), ("false", 0)):
                w = w0[w0.y == yv]
                rows.append({"set": SET, "who": who, "N": n, "outcome": oc, "coin": "ALL_COINS", **stats(w)})
                if n == 20:
                    for c, g in w.groupby("coin"):
                        rows.append({"set": SET, "who": who, "N": n, "outcome": oc, "coin": c, **stats(g)})
T = pd.DataFrame(rows)
chk = T[(T.set == "CALM") & (T.who == "model") & (T.N == 20) & (T.coin == "ALL_COINS")].set_index("outcome").alarms
if chk.get("hit") != 500 or chk.get("false") != 5060:
    log(f"RECEIPT FAIL: CALM model N=20 hit/false {dict(chk)} vs 500/5060"); sys.exit(2)
log("RECEIPT PASS: CALM model N = 20 hits 500, false alarms 5,060 (as SPIKE3-POST)")
T.to_csv(os.path.join(OUT, "coin_moves.csv"), index=False)
show = ["coin", "alarms", "big5_pct_median", "big5_pct_mean", "big5_pct_q1", "big5_pct_q3", "big15_pct_median", "big15_pct_mean",
        "big30_pct_median", "big30_pct_mean", "big5_x_median", "big5_x_mean", "keep5_median"]
for SET in ("CALM", "ALL"):
    for who in ("model", "baseline"):
        for oc in ("hit", "false"):
            w = T[(T.set == SET) & (T.who == who) & (T.outcome == oc)]
            log(f"{SET} {who} {oc}: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; "
                f"x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:")
            per = w[(w.N == 20) & (w.coin != "ALL_COINS")].sort_values("alarms", ascending=False)
            tot = w[w.coin == "ALL_COINS"].assign(coin=lambda d: "ALL_N" + d.N.astype(str))
            print(pd.concat([per, tot])[show].round(4).to_string(index=False), flush=True)
log("done")
