"""SPIKE3-DATA receipts (docs/prompts/SPIKE3_DATA_PULL.md "Receipts"; note sections 3, 5, 6, 8). Reads saved files only; prints every figure.

    python -I research/brainstorm/spike3_oos_receipts.py <work_dir> <END YYYYMMDD>

<work_dir> as spike3_oos_tokyo.sh leaves it: feat/ (new model table), old/feat/ (training model table, brainstorm/spike3/feat/), a0/ and
old/days_{book,trades}.txt, in/ (coin pipeline inputs), s1/ (spike1 weekly), rows/ (spike2 rows), labels/, old/sp1logs/ (training spike1 logs),
and the new spike1 logs research/brainstorm/logs/spike3_data/tokyo_sp1_<coin>_weekly.log.
R1 OVERLAP MATCH: per coin, every training row with m_utc in 2026-10-07 00:00 .. 2026-10-13 23:59 is looked up in the new table by m_utc; every
   column (y, calm, in_burst and every input) compared, equal or blank in both. Prints rows and cells compared, cells off (per column, first
   examples), training rows missing from the new table, and new rows in the span (expected: only m > 2026-10-13 23:54, whose label reads
   2026-10-14). Also: the new table's columns = the training table's, same names, same order. FAIL when any cell is off, any row is missing,
   a new row falls before 23:55, or the columns differ.
R2 T0 per coin, old = new (from the "[SP1] coin C; norm weekly; T0 ..." line of each log). FAIL on any difference.
R3 days with a file: new days_book.txt / days_trades.txt hold every old listed day plus every day 2026-10-14 .. END (book: build8/full;
   trades: build2/d3/day). FAIL on any missing day.
R4 asset_ctxs minutes with data per coin per day, 2026-10-07 .. END (distinct minutes of in/ctxs_<C>_vaultmonths.parquet): per day the min,
   median and max over the 26 coins (a short END day shows here; its minutes are blank, never 0).
R5 COVERAGE per coin, 2026-10-14 .. END: minutes; with price (rows mid present), flow (flow_blank False), book (book_ok); 5-minute bins with
   full wallet data (spike1 hole_wallet False); label rows, y = 1, calm rows (labels). Same per month for all coins.
R6 BLANK SHARE by input group per month, 2026-09 (training table) beside 2026-10, 2026-11, 2026-12 (new table). Groups by name: market
   (mk_ / mkt_), minute (_m0.._m9 and book change _c5/_c15), window (_l0.._l11), span (_6h / _24h / _7d), other (timing, coin, norms).
R7 FINAL DATASET: rows, columns, inputs (columns after coin, m_utc, y, calm, in_burst), first and last m_utc.
R8 (information only) stage-2 missing minutes before and from 2026-10-14.
Exit 1 when R1, R2, R3 or the R7 column check fails.
"""
import glob, os, re, sys
import numpy as np
import pandas as pd

W, END = sys.argv[1], sys.argv[2]
L = "research/brainstorm/logs/spike3_data"
coins = open(f"{W}/coins26.txt").read().split()
S0, S1 = pd.Timestamp("2026-10-07 00:00"), pd.Timestamp("2026-10-13 23:59")
NEW0, ENDT = pd.Timestamp("2026-10-14"), pd.Timestamp(END) + pd.Timedelta(minutes=1439)
META = ["coin", "m_utc", "y", "calm", "in_burst"]
bad = []

print(f"[RC] work {W}; END {END}; coins {len(coins)}")
# ---- R1 + R7
cols0 = None; tr = tc = toff = tmiss = tnew = tearly = 0; first, last, rows_all = [], [], 0
for c in coins:
    N = pd.read_parquet(f"{W}/feat/{c.lower()}_spike3_feat.parquet")
    O = pd.read_parquet(f"{W}/old/feat/{c.lower()}_spike3_feat.parquet")
    if list(N.columns) != list(O.columns): bad.append(f"R1 {c} columns differ"); print(f"[RC] R1 {c}: COLUMNS DIFFER")
    cols0 = cols0 or list(O.columns)
    rows_all += len(N); first.append(N.m_utc.min()); last.append(N.m_utc.max())
    o = O[(O.m_utc >= S0) & (O.m_utc <= S1)].set_index("m_utc")
    n = N[(N.m_utc >= S0) & (N.m_utc <= S1)].set_index("m_utc")
    miss = o.index.difference(n.index); extra = n.index.difference(o.index)
    early = extra[extra <= pd.Timestamp("2026-10-13 23:54")]
    k = o.index.intersection(n.index); a, b = n.loc[k, o.columns], o.loc[k]
    off = 0
    for col in o.columns:
        x, y = a[col], b[col]
        if x.dtype == object or y.dtype == object: eq = (x.astype(str).values == y.astype(str).values)
        else: eq = (x.values == y.values) | (pd.isna(x).values & pd.isna(y).values)
        kk = int((~eq).sum()); off += kk
        if kk: print(f"[RC] R1 {c} column {col}: {kk} off; e.g. {list(k[~eq][:3])}")
    tr += len(k); tc += len(k) * len(o.columns); toff += off; tmiss += len(miss); tnew += len(extra); tearly += len(early)
    print(f"[RC] R1 {c}: training rows {len(o):,}; compared {len(k):,}; cells off {off}; missing in new {len(miss)}; new rows in span {len(extra)} "
          f"(before 23:55: {len(early)})")
print(f"[RC] R1 OVERLAP MATCH 2026-10-07..2026-10-13: rows compared {tr:,}; cells compared {tc:,}; cells off {toff}; training rows missing {tmiss}; "
      f"new rows in span {tnew} (before 23:55: {tearly})")
if toff or tmiss or tearly: bad.append("R1")

# ---- R2
t0 = lambda f: re.search(r"T0 (\S+ \S+);", open(f).read()).group(1)
d = [(c, t0(f"{W}/old/sp1logs/{c.lower()}_weekly.log"), t0(f"{L}/tokyo_sp1_{c.lower()}_weekly.log")) for c in coins]
nd = sum(a != b for _, a, b in d)
for c, a, b in d:
    if a != b: print(f"[RC] R2 {c}: T0 old {a} new {b}")
print(f"[RC] R2 T0 per coin old = new: {len(d) - nd} of {len(d)} equal")
if nd: bad.append("R2")

# ---- R3
newd = set(pd.date_range(NEW0, pd.Timestamp(END)).strftime("%Y%m%d"))
for k in ("book", "trades"):
    old = set(open(f"{W}/old/days_{k}.txt").read().split()); new = set(open(f"{W}/a0/days_{k}.txt").read().split())
    miss = sorted((old | newd) - new)
    print(f"[RC] R3 days_{k}: old {len(old)}; new {len(new)}; new days expected {len(newd)}; missing {len(miss)} {miss[:10]}")
    if miss: bad.append(f"R3 {k}")

# ---- R4
per = {}
for c in coins:
    t = pd.to_datetime(pd.read_parquet(f"{W}/in/ctxs_{c}_vaultmonths.parquet", columns=["time"])["time"])
    t = (t.dt.tz_convert(None) if t.dt.tz is not None else t).dt.floor("min")
    t = t[(t >= S0) & (t <= ENDT)].drop_duplicates()
    per[c] = t.dt.strftime("%Y%m%d").value_counts()
M = pd.DataFrame(per).reindex(pd.date_range(S0, pd.Timestamp(END)).strftime("%Y%m%d")).fillna(0).astype(int)
print("[RC] R4 asset_ctxs minutes with data per coin per day (of 1,440): day | min | median | max over coins")
for day, r in M.iterrows(): print(f"[RC] R4 {day} | {r.min():5d} | {int(r.median()):5d} | {r.max():5d}")

# ---- R5
print("[RC] R5 coverage 2026-10-14..END per coin: minutes | price | flow | book | wallet bins full / bins | label rows | y=1 | calm rows")
tot = []
for c in coins:
    R = pd.read_parquet(f"{W}/rows/{c.lower()}_spike2.parquet", columns=["t_utc", "mid", "flow_blank", "book_ok"])
    R = R[(R.t_utc >= NEW0) & (R.t_utc <= ENDT)]
    S = pd.read_parquet(f"{W}/s1/{c.lower()}_spike1_weekly.parquet", columns=["start_utc", "hole_wallet"])
    S = S[(S.start_utc >= NEW0) & (S.start_utc <= ENDT)]
    B = pd.read_parquet(f"{W}/labels/{c.lower()}_spike3_labels.parquet", columns=["t_utc", "label_row", "y", "calm"])
    B = B[(B.t_utc >= NEW0) & (B.t_utc <= ENDT) & B.label_row]
    v = dict(coin=c, minutes=len(R), price=int(R.mid.notna().sum()), flow=int((~R.flow_blank.astype(bool)).sum()), book=int(R.book_ok.fillna(False).astype(bool).sum()),
             wal_full=int((~S.hole_wallet.astype(bool)).sum()), bins=len(S), label_rows=len(B), y1=int(B.y.sum()), calm=int((B.calm == 1).sum()))
    tot.append(v)
    print(f"[RC] R5 {c} | {v['minutes']:,} | {v['price']:,} | {v['flow']:,} | {v['book']:,} | {v['wal_full']:,} / {v['bins']:,} | {v['label_rows']:,} | {v['y1']:,} | {v['calm']:,}")
T = pd.DataFrame(tot).drop(columns="coin").sum()
print(f"[RC] R5 ALL | " + " | ".join(f"{k} {int(x):,}" for k, x in T.items()))

# ---- R6
def group(n):
    if n.startswith(("mk_", "mkt_")): return "market"
    if re.search(r"_m\d$|_c(5|15)$", n): return "minute"
    if re.search(r"_l\d+$", n): return "window"
    if re.search(r"_(6h|24h|7d)", n): return "span"
    return "other"
inputs = [x for x in cols0 if x not in META]
G = pd.Series({x: group(x) for x in inputs})
print(f"[RC] R6 input groups: " + ", ".join(f"{g} {n}" for g, n in G.value_counts().items()))
acc = {}
for src, months in (("old", ["2026-09"]), ("new", ["2026-10", "2026-11", "2026-12"])):
    for c in coins:
        X = pd.read_parquet(f"{W}/{'old/' if src == 'old' else ''}feat/{c.lower()}_spike3_feat.parquet")
        X = X[X.m_utc.dt.strftime("%Y-%m").isin(months)]
        if src == "new": X = X[X.m_utc >= NEW0]
        for mo, g in X.groupby(X.m_utc.dt.strftime("%Y-%m")):
            bl = g[inputs].isna().sum()
            for gr in G.unique():
                k = (mo, gr); cc = G.index[G == gr]
                acc[k] = acc.get(k, np.zeros(2)) + np.array([bl[cc].sum(), len(g) * len(cc)])
print("[RC] R6 blank share by input group (2026-09 training; 2026-10 from 10-14 on, 11, 12 new): group | " + " | ".join(sorted({m for m, _ in acc})))
for gr in sorted(G.unique()):
    print(f"[RC] R6 {gr} | " + " | ".join(f"{acc[(m, gr)][0] / acc[(m, gr)][1]:.4f}" if (m, gr) in acc else "-" for m in sorted({m for m, _ in acc})))

# ---- R8 (info): stage 2 missing minutes, before and after 2026-10-14 (the training build had 114)
mm = pd.read_parquet(os.path.join(W, "asm", "missing_minutes.parquet"))["minute"]
nn = int((pd.to_datetime(mm, utc=True) >= pd.Timestamp("2026-10-14", tz="UTC")).sum())   # the file's minutes are UTC-aware
print(f"[RC] R8 stage-2 missing minutes: {len(mm)} in all; {len(mm) - nn} before 2026-10-14; {nn} from 2026-10-14 on")
# ---- R7
print(f"[RC] R7 FINAL: rows {rows_all:,}; columns {len(cols0)}; inputs {len(inputs)}; names and order equal to training: "
      f"{'yes' if not any(b.startswith('R1') and 'columns' in b for b in bad) else 'NO'}; first m {min(first)}; last m {max(last)}")
print(f"[RC] RESULT {'PASS' if not bad else 'FAIL ' + str(bad)}")
sys.exit(0 if not bad else 1)
