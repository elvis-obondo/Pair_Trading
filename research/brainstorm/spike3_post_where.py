"""SPIKE3-POST follow-up (user 2026-12-19): where the hit alarms fall inside their burst, and how near the false alarms were to a burst in time.

    python -I research/brainstorm/spike3_post_where.py <post_alarms.parquet> <labels_dir> <coins_file> <out_dir>

Reads only the SPIKE3-POST alarm table (spike3_post.py, e02103d) and the labels the search used (spike3/labels/, 2026-12-16). Report only.
BURST RUN: on a coin's minute grid, a run of consecutive minutes with y = 1 (a non-label minute is y = 0, as in the search). For a minute m
  with y = 1: run_start = the run's first minute, offset = m - run_start (0 = the alarm is at the first labelled minute of the burst, the
  earliest warning the label allows), run_len = the run's length in minutes.
HITS: offset (0, 1, 2, 3, 4, >= 5), run_len, and offset + warn_k (minutes from the run's first minute to the minute the 7.5x price level
  is first met, from the alarm table) per set / who / N.
FALSE ALARMS (y = 0 at m): d = minutes to the coin's next y = 1 minute after m. y = 1 at m + d means its own next 5 minutes are a burst,
  so the alarm was d minutes too early (d in 1-5, 6-15, 16-30, 31-60, 61-360; none within 360) and minutes since its last y = 1 minute before m (1-5, 6-30,
  31-360, none within 360). Counts and shares.
CALM hits cannot have offset >= 5 (calm excludes y = 1 at m-5 and earlier), so off5plus is 0 there by construction.
RECEIPT (exit 2): every alarm's y equals the labels' y at its minute; every hit alarm has offset >= 0 inside a run.
Writes <out_dir>/where_hits.csv, where_false.csv.
"""
import os, sys
import numpy as np
import pandas as pd

AP, LD, CF, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
log = lambda s: print(f"[SP3W] {s}", flush=True)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
NS = (5, 20, 50)
coins = [c for c in open(CF).read().split() if c]
A = pd.read_parquet(AP)
A["mi"] = A.m_utc.values.astype("datetime64[m]").astype(np.int64)
for c in ("offset", "run_len", "next_y", "last_y"):
    A[c] = np.nan
bad = 0
for c in coins:
    L = pd.read_parquet(os.path.join(LD, f"{c.lower()}_spike3_labels.parquet"), columns=["t_utc", "label_row", "y"])
    tm = L.t_utc.values.astype("datetime64[m]").astype(np.int64)
    assert (np.diff(tm) == 1).all(), f"{c}: label minutes not consecutive"
    y = (L.label_row.values & L.y.values.astype(bool)).astype(np.int8)
    n = len(y)
    idx = np.arange(n)
    rs = np.maximum.accumulate(np.where((y == 1) & (np.r_[0, y[:-1]] == 0), idx, -1))       # latest run start at or before i
    re = np.minimum.accumulate(np.where((y == 1) & (np.r_[y[1:], 0] == 0), idx, n)[::-1])[::-1]   # earliest run end at or after i
    nxt = np.minimum.accumulate(np.where(y == 1, idx, n)[::-1])[::-1]                          # next y = 1 at or after i
    lst = np.maximum.accumulate(np.where(y == 1, idx, -1))                                      # last y = 1 at or before i
    sel = np.flatnonzero(A.coin.values == c)
    if not len(sel):
        continue
    ix = A.mi.values[sel] - tm[0]
    assert ((ix >= 0) & (ix < n)).all(), f"{c}: alarm minutes outside the labels"
    ya = A.y.values[sel].astype(np.int8)
    bad += int((y[ix] != ya).sum())
    h = ya == 1
    A.loc[A.index[sel[h]], "offset"] = ix[h] - rs[ix[h]]
    A.loc[A.index[sel[h]], "run_len"] = re[ix[h]] - rs[ix[h]] + 1
    f = ~h
    j = np.minimum(ix[f] + 1, n - 1); has = (ix[f] + 1 < n) & (nxt[j] < n)          # no later y = 1 -> blank, not minutes to file end (checker)
    nx = np.where(has, nxt[j] - ix[f], np.inf)
    ls = np.where(lst[ix[f]] >= 0, ix[f] - lst[ix[f]], np.inf)                        # y = 0 at m, so lst[m] < m; none -> blank
    A.loc[A.index[sel[f]], "next_y"] = np.where(nx <= 360, nx, np.nan)
    A.loc[A.index[sel[f]], "last_y"] = np.where(ls <= 360, ls, np.nan)
hit = A.y == 1
if bad or (A.offset[hit] < 0).any() or A.offset[hit].isna().any():
    log(f"RECEIPT FAIL: y differs on {bad} alarms; hit offsets blank {int(A.offset[hit].isna().sum())}, negative {int((A.offset[hit] < 0).sum())}"); sys.exit(2)
log(f"RECEIPT PASS: {len(A):,} alarms; y equals the labels on every alarm; all {int(hit.sum()):,} hit alarms sit inside a burst run")

T = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in NS:
            w = A[(A.set == SET) & (A.who == who) & (A["rank"] <= n) & hit]
            o = w.offset.values
            T.append({"set": SET, "who": who, "N": n, "hits": len(w), **{f"off{k}": int((o == k).sum()) for k in range(5)},
                      "off5plus": int((o >= 5).sum()), "share_off0": (o == 0).mean(), "median_offset": np.median(o),
                      "median_run_len": np.median(w.run_len), "median_start_to_7.5x": np.median(o + w.warn_k.values)})
T = pd.DataFrame(T)
log("HIT ALARMS: where they fall inside the burst run (offset = minutes after the run's first labelled minute; 0 = the earliest warning the "
    "label allows; start_to_7.5x = offset + warning minute = minutes from the run's first minute to the 7.5x price level):")
print(T.round(4).to_string(index=False), flush=True)
T.to_csv(os.path.join(OUT, "where_hits.csv"), index=False)

NB = [0, 5, 15, 30, 60, 360]; NL = ["1-5", "6-15", "16-30", "31-60", "61-360"]
LB = [0, 5, 30, 360]; LL = ["1-5", "6-30", "31-360"]
T = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in NS:
            w = A[(A.set == SET) & (A.who == who) & (A["rank"] <= n) & ~hit]
            nb = pd.cut(w.next_y, NB, labels=NL).value_counts().reindex(NL).fillna(0).astype(int)
            lb = pd.cut(w.last_y, LB, labels=LL).value_counts().reindex(LL).fillna(0).astype(int)
            r = {"set": SET, "who": who, "N": n, "false": len(w)}
            r |= {f"next_{k}": int(v) for k, v in nb.items()} | {"next_none_360": int(w.next_y.isna().sum())}
            r |= {f"last_{k}": int(v) for k, v in lb.items()} | {"last_none_360": int(w.last_y.isna().sum())}
            r["share_next_1-5"] = nb["1-5"] / len(w); r["share_next_le30"] = nb[["1-5", "6-15", "16-30"]].sum() / len(w)
            r["share_last_1-5"] = lb["1-5"] / len(w)
            T.append(r)
T = pd.DataFrame(T)
log("FALSE ALARMS: minutes to the coin's next burst minute (y = 1) after the alarm, and since its last one before it (360-minute look):")
print(T.round(4).to_string(index=False), flush=True)
T.to_csv(os.path.join(OUT, "where_false.csv"), index=False)
log("done")
