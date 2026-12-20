"""SPIKE3-POST: describe the alarms of the SPIKE3 search winner (full1, trial 35) on its 10 scored months. Report only.

    FEAT_S3=<bucket/prefix of spike3/feat/> python -I research/brainstorm/spike3_post.py <winner_parquet> <labels_dir> <rows_dir> <coins_file> <search_log> <out_dir>

Brief: docs/prompts/SPIKE3_POST.md (planner 2026-12-19). Design: research/brainstorm/SPIKE3_DESIGN.md sections 2 and 4.
These months chose the winner, so nothing here is held out.
INPUTS: <winner_parquet> = full1_winner_month_scores.parquet (coin, m_utc, y, calm, in_burst, ratio_big, p; spike3_search.py), rows in the
  search's order (minute, then coin in coins-file order; checked, else exit 2). <labels_dir>/<coin>_spike3_labels.parquet (2026-12-16, the
  labels the search used): ratio_trade, price_norm, big. <rows_dir>/<coin>_spike2.parquet: mid (price of minute t), consecutive minutes.
  ratio_total_l0 from FEAT_S3/<coin>_spike3_feat.parquet (m_utc and that column only, read straight from S3) for the baseline.
ALARMS: groups(), calls() and the baseline expression are copied from spike3_search.py unchanged. Per UTC day of each month, walk down the
  ranking (ties in row order), skip a row whose coin has a taken call less than 5 minutes away, take 50; N = 5 and 20 are the first 5 and 20.
  Sets ALL and CALM are reported; NOT_IN_BURST and IN_BURST are rebuilt only for receipt R0.
RECEIPTS (any failure: exit 2):
  R0 the rebuilt SUMMARY (4 sets x model/baseline x N 5/20/50) equals the search log's SUMMARY: calls and hits exactly, score and hit_share
     at 4 decimals.
  R1 the winner parquet's y, calm, in_burst and ratio_big equal the labels on every row (matched on coin and minute; every row a label row).
  R2 BIG recomputed from the rows' mid (max over k = 1..5 of |mid[m+k]/mid[m] - 1|) equals the labels' big on every row (rel. diff <= 1e-12).
  R3 every hit alarm has a warning minute k in 1..5 (the label's own test, rounded to 6 significant digits as spike3_labels.py).
FIGURES (per alarm, and for every scored row as the ordinary comparator):
  big_K = max over k = 1..K of |mid[m+k]/mid[m] - 1|, K = 5, 15, 30, in percent and in multiples of price_norm. Blank minutes inside 6..30
  are skipped (counted in the log); a row with no price in the window is blank.
  sgn_K = mid[m+K]/mid[m] - 1 (signed, percent), K = 5, 15, 30; blank if mid[m+K] is blank.
  aln_K = sgn_K x the sign of the biggest move in 1..5 (builder's reading of "whether it holds": positive = the move kept its direction).
  warn = first k in 1..5 with r6(|mid[m+k]/mid[m] - 1| / price_norm) >= 7.5 (hits only).
REPORT (ALL and CALM, N 5/20/50, model and baseline): 1 hit share and score by month and pooled; 2 warning minutes; 3 moves vs ordinary
  rows (all scored rows for ALL, calm scored rows for CALM); 4 per coin, calm top 20; 5 false alarms by ratio_big x ratio_trade band;
  6 October vs the other 9 months (days, alarms per day, calm bursts per day, hit share, coins) and October day by day.
  Added by the user 2026-12-19 (execution focus: trades inside the alarm's 5 minutes; a false alarm should cost close to nothing):
  7 price path minute by minute (1..5, 15, 30), hits and false alarms apart: move in the direction of the biggest 1..5 move, signed move,
    biggest rise and fall in 1..5, share of the biggest move still held at minute 5;
  8 share of hits and of false alarms whose |move| reaches 1, 2, 3, 5 x price_norm within 1..5, the first minute, and what is held at 5;
  9 the move already made in the 1 and 5 minutes before the alarm (vs ordinary rows), and for hits the share of the biggest 1..5 move
    reached by each minute 1..5. Minute prices only.
WRITES <out_dir>: post_alarms.parquet (one row per alarm: set, who, month, day, rank, coin, m_utc, every figure), post_<table>.csv.
"""
import os, sys, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pyarrow.fs as pafs

WP, LD, RD, CF, SLOG, OUT = sys.argv[1:7]
FEAT = os.environ["FEAT_S3"].rstrip("/")
os.makedirs(OUT, exist_ok=True)
NS = (5, 20, 50)
SEP, X0, KS = 5, 7.5, 7.5
HZ = (5, 15, 30)
XT = (1, 2, 3, 5)                                # smaller move levels (x price_norm) for the crossing and warning tables
t0 = time.time()
log = lambda s: print(f"[SP3P] {s}", flush=True)
r6 = lambda v: np.array([float(f"{x:.6g}") if x == x else np.nan for x in v])     # spike3_labels.py
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 80); pd.set_option("display.max_rows", 500)
fail = []

# ---- winner rows, in the search's order
coins = [c for c in open(CF).read().split() if c]
W = pd.read_parquet(WP)
code = pd.Series(range(len(coins)), index=coins)
COIN = W.coin.map(code).to_numpy(np.int16)
MIN = W.m_utc.values.astype("datetime64[m]").astype(np.int64)
N = len(W)
if W.coin.map(code).isna().any() or not (np.lexsort((COIN, MIN)) == np.arange(N)).all():
    log("RECEIPT FAIL: winner rows are not in (minute, coin) order"); sys.exit(2)
Y = W.y.to_numpy(np.int8); CALM = W.calm.to_numpy(np.float32); INB = W.in_burst.to_numpy(bool); RB = W.ratio_big.to_numpy(np.float64)
P = W.p.to_numpy(np.float64)
DAY = MIN // 1440
KM = pd.DatetimeIndex(MIN.astype("datetime64[m]")).to_period("M")
MONTHS = sorted(KM.unique())
KMS = KM.astype(str).to_numpy()
V = np.where(Y == 1, 1 + np.log(np.where(Y == 1, RB, X0) / X0), 0.0)      # spike3_search.py
log(f"winner rows {N:,}; months {MONTHS[0]}..{MONTHS[-1]} ({len(MONTHS)}); y = 1 {int(Y.sum()):,}; calm {int((CALM == 1).sum()):,}; {time.time() - t0:.0f} s")

# ---- per coin: labels, mid, ratio_total_l0; figures for every row
RT = np.full(N, np.nan, np.float32); RTR = np.full(N, np.nan); PN = np.full(N, np.nan)
BIG = {K: np.full(N, np.nan) for K in HZ}; SGN = {K: np.full(N, np.nan) for K in HZ}; ALN = {K: np.full(N, np.nan) for K in HZ}
MV = np.full((N, 5), np.nan)                     # mid[m+k]/mid[m] - 1, k = 1..5 (signed)
PRE = {k: np.full(N, np.nan) for k in (1, 5)}    # mid[m]/mid[m-k] - 1: the move already made before the alarm
nblank = {15: 0, 30: 0}
s3 = pafs.S3FileSystem(region=os.environ.get("AWS_DEFAULT_REGION", "ap-northeast-1"))
for i, c in enumerate(coins):
    r = np.flatnonzero(COIN == i)
    m = MIN[r]
    R = pd.read_parquet(os.path.join(RD, f"{c.lower()}_spike2.parquet"), columns=["t_utc", "mid"]).sort_values("t_utc").reset_index(drop=True)
    tm = R.t_utc.values.astype("datetime64[m]").astype(np.int64)
    if not (np.diff(tm) == 1).all():
        fail.append(f"{c}: rows minutes not consecutive")
    mid = R.mid.to_numpy(np.float64)
    L = pd.read_parquet(os.path.join(LD, f"{c.lower()}_spike3_labels.parquet"),
                        columns=["t_utc", "label_row", "big", "price_norm", "ratio_big", "ratio_trade", "y", "in_burst", "calm"])
    lm = L.t_utc.values.astype("datetime64[m]").astype(np.int64)
    if len(lm) != len(tm) or not (lm == tm).all():
        fail.append(f"{c}: labels minutes differ from rows minutes")
    ix = m - tm[0]
    if (ix < 0).any() or (ix >= len(tm)).any() or not (tm[np.clip(ix, 0, len(tm) - 1)] == m).all():
        fail.append(f"{c}: winner minutes not in rows"); continue
    Lr = L.iloc[ix]
    # R1
    cl, cw = Lr.calm.values.astype(np.float32), CALM[r]                   # calm is blank where the 6 h history is incomplete (checker)
    bad = (~Lr.label_row.values).sum() + (Lr.y.values.astype(int) != Y[r]).sum() + (~((cl == cw) | (np.isnan(cl) & np.isnan(cw)))).sum() \
        + (Lr.in_burst.values.astype(bool) != INB[r]).sum() + (Lr.ratio_big.values != RB[r]).sum()
    if bad:
        fail.append(f"{c}: R1 {bad} cells differ between winner parquet and labels")
    PN[r] = Lr.price_norm.values; RTR[r] = Lr.ratio_trade.values
    # moves
    n = len(mid)
    fut = np.full((len(r), 30), np.nan)
    for k in range(1, 31):
        ok = ix + k < n
        fut[ok, k - 1] = mid[ix[ok] + k]
    base = mid[ix]
    mv = fut / base[:, None] - 1
    MV[r] = mv[:, :5]
    for k in (1, 5):
        ok = ix - k >= 0
        PRE[k][r[ok]] = base[ok] / mid[ix[ok] - k] - 1
    b5 = np.abs(mv[:, :5]).max(axis=1)
    # R2
    lb = Lr.big.values
    d = np.abs(b5 - lb) > 1e-12 * np.maximum(np.abs(lb), 1e-300)
    if d.sum() or np.isnan(b5).sum():
        fail.append(f"{c}: R2 BIG from mid differs from labels big on {int(d.sum())} rows (blank {int(np.isnan(b5).sum())})")
    for K in HZ:
        w = np.abs(mv[:, :K])
        if K > 5:
            nblank[K] += int(np.isnan(w).any(axis=1).sum())
        allnan = np.isnan(w).all(axis=1)
        BIG[K][r] = np.where(allnan, np.nan, np.nanmax(np.where(allnan[:, None], 0, w), axis=1))
        SGN[K][r] = mv[:, K - 1]
    dirn = np.sign(mv[np.arange(len(r)), np.nanargmax(np.abs(mv[:, :5]), axis=1)])
    for K in HZ:
        ALN[K][r] = dirn * SGN[K][r]
    # baseline input: ratio_total_l0 from the step-2 table (two columns only)
    F = pq.read_table(f"{FEAT}/{c.lower()}_spike3_feat.parquet", columns=["m_utc", "ratio_total_l0"], filesystem=s3).to_pandas()
    fm = pd.Series(F.ratio_total_l0.to_numpy(np.float32), index=F.m_utc.values.astype("datetime64[m]").astype(np.int64))
    if not fm.index.is_unique:
        fail.append(f"{c}: feature minutes not unique")
    miss = int((~pd.Index(m).isin(fm.index)).sum())
    if miss:
        fail.append(f"{c}: {miss} winner rows missing from the feature table"); continue
    RT[r] = fm.reindex(m).to_numpy(np.float32)
    log(f"{c}: rows {len(r):,}; mid {n:,} minutes; {time.time() - t0:.0f} s")
    del R, L, Lr, F, fm, fut, mv
log(f"rows with a blank minute inside 6..15: {nblank[15]:,}; inside 6..30: {nblank[30]:,} (of {N:,}); price_norm blank {int(np.isnan(PN).sum())}")
if fail:
    log(f"RECEIPT FAIL (R1/R2/inputs): {fail}"); sys.exit(2)
log("R1 PASS: winner y, calm, in_burst, ratio_big equal the labels on every row; every row is a label row")
log("R2 PASS: BIG from the rows' mid equals the labels' big on every row (rel. diff <= 1e-12)")


# ---- copied from spike3_search.py (unchanged)
def groups(a, b, mask):
    """rows a..b-1 (a slice) with mask: per UTC day, the positions (relative to a) in row order."""
    r = np.flatnonzero(mask[a:b])
    d = DAY[a + r]
    cut = np.flatnonzero(np.diff(d)) + 1
    return {"a": a, "days": np.split(r, cut)}


def calls(p, G, n, cand=400):
    """per day, the first n separate calls (positions relative to G['a']) walking down p (ties in row order)."""
    a, out = G["a"], []
    for d in G["days"]:
        pd_ = p[d]
        c = d[pd_ >= np.partition(pd_, len(d) - cand)[len(d) - cand]] if len(d) > cand else d
        while True:
            o = c[np.lexsort((c, -p[c]))]
            took, last = [], {}
            for j in o:
                k, t = COIN[a + j], MIN[a + j]
                if any(abs(t - u) < SEP for u in last.get(k, ())):
                    continue
                took.append(j); last.setdefault(k, []).append(t)
                if len(took) == n:
                    break
            if len(took) == n or len(c) == len(d):
                break
            c = d                                   # the candidates ran out before n calls: walk the whole day
        out.append(np.array(took, np.int64))
    return out


base = INB.astype(np.float64) + 0.5 * (1 - 1 / (1 + np.clip(np.nan_to_num(RT, nan=0.0), 0, None)))   # in_burst first, then ratio_total_l0
SETS = {"CALM": CALM == 1, "NOT_IN_BURST": ~INB, "IN_BURST": INB, "ALL": np.ones(N, bool)}

# ---- alarms per month, set, who (50 a day; rank within the day)
rows, AL = [], []
for M in MONTHS:
    idx = np.flatnonzero(KM == M); a, z = int(idx[0]), int(idx[-1]) + 1
    assert len(idx) == z - a
    for SET, msk in SETS.items():
        G = groups(a, z, msk)
        for who, sco in (("model", P[a:z]), ("baseline", base[a:z])):
            cl = calls(sco, G, max(NS))
            for n in NS:
                t = [c[:n] for c in cl if len(c)]
                tk = np.concatenate(t) + a if t else np.array([], np.int64)
                h = tk[Y[tk] == 1]
                rows.append({"set": SET, "who": who, "N": n, "month": str(M), "days": len(t),
                             "score": float(np.mean([V[c + a].mean() for c in t])) if t else np.nan,
                             "calls": len(tk), "hits": len(h), "hit_share": len(h) / len(tk) if len(tk) else np.nan,
                             "median_ratio_hits": float(np.median(RB[h])) if len(h) else np.nan})
            if SET in ("ALL", "CALM"):
                for c in cl:
                    if len(c):
                        AL.append(pd.DataFrame({"set": SET, "who": who, "month": str(M), "row": c + a, "rank": np.arange(1, len(c) + 1)}))
R = pd.DataFrame(rows)
S = R.groupby(["set", "who", "N"]).agg(score=("score", "mean"), calls=("calls", "sum"), hits=("hits", "sum")).reset_index()
S["hit_share"] = S.hits / S.calls

# ---- R0: against the search log's SUMMARY
txt = open(SLOG).read().split("SUMMARY over the 10 months", 1)[1].splitlines()[2:]
ref = []
for ln in txt:
    f = ln.split()
    if len(f) != 10 or f[0] not in SETS:
        break
    ref.append({"set": f[0], "who": f[1], "N": int(f[2]), "score": float(f[3]), "calls": int(f[6]), "hits": int(f[7]), "hit_share": float(f[9])})
ref = pd.DataFrame(ref)
J = S.merge(ref, on=["set", "who", "N"], suffixes=("", "_log"), how="outer", validate="one_to_one")
J["ok"] = (J.calls == J.calls_log) & (J.hits == J.hits_log) & (J.score.round(4) == J.score_log) & (J.hit_share.round(4) == J.hit_share_log)
log(f"R0 rebuilt SUMMARY vs search log ({len(ref)} log rows):")
print(J.round(4).to_string(index=False), flush=True)
if len(ref) != 24 or len(J) != 24 or not J.ok.all():
    log(f"R0 FAIL: {int((~J.ok).sum())} rows differ"); sys.exit(2)
log("R0 PASS: 24/24 rows equal (calls, hits exact; score, hit_share at 4 decimals)")
J.to_csv(os.path.join(OUT, "post_r0.csv"), index=False)

# ---- alarm table
A = pd.concat(AL, ignore_index=True)
rw = A.row.values
A["coin"] = np.array(coins)[COIN[rw]]; A["m_utc"] = MIN[rw].astype("datetime64[m]"); A["day"] = (DAY[rw] * 1440).astype("datetime64[m]")
A["y"] = Y[rw]; A["calm"] = CALM[rw]; A["in_burst"] = INB[rw]; A["ratio_big"] = RB[rw]; A["ratio_trade"] = RTR[rw]; A["price_norm"] = PN[rw]
A["p"] = P[rw]; A["base"] = base[rw]
for K in HZ:
    A[f"big{K}_pct"] = 100 * BIG[K][rw]; A[f"big{K}_x"] = BIG[K][rw] / PN[rw]
    A[f"sgn{K}_pct"] = 100 * SGN[K][rw]; A[f"aln{K}_pct"] = 100 * ALN[K][rw]
mvA = MV[rw]; pnA = PN[rw]
dirA = np.sign(mvA[np.arange(len(A)), np.nanargmax(np.abs(mvA), axis=1)])
for k in range(1, 6):
    A[f"mv{k}_pct"] = 100 * mvA[:, k - 1]                                  # signed
    A[f"aln{k}_x"] = dirA * mvA[:, k - 1] / pnA                            # in the direction of the biggest 1..5 move
    A[f"done{k}"] = np.abs(mvA[:, :k]).max(axis=1) / BIG[5][rw]            # share of the biggest 1..5 move reached by minute k
A["up5_pct"] = 100 * np.clip(mvA.max(axis=1), 0, None); A["dn5_pct"] = 100 * np.clip(mvA.min(axis=1), None, 0)
A["keep5"] = dirA * mvA[:, 4] / BIG[5][rw]                                # share of the biggest move still held at minute 5
for T in XT:
    cr = r6((np.abs(mvA) / pnA[:, None]).ravel()).reshape(-1, 5) >= T
    A[f"cross{T:g}_k"] = np.where(cr.any(axis=1), cr.argmax(axis=1) + 1, 0)   # first minute |move| >= T x norm; 0 = never in 1..5
for k in (1, 5):
    A[f"pre{k}_pct"] = 100 * PRE[k][rw]; A[f"pre{k}_x"] = np.abs(PRE[k][rw]) / pnA
hit = A.y.values == 1
wk = np.full(len(A), np.nan)
hx = np.flatnonzero(hit)
ratio = np.abs(MV[rw[hx]]) / PN[rw[hx]][:, None]
pass_ = np.stack([r6(ratio[:, k]) >= KS for k in range(5)], axis=1)
first = np.where(pass_.any(axis=1), pass_.argmax(axis=1) + 1, 0)
if (first == 0).any():
    log(f"R3 FAIL: {int((first == 0).sum())} hit alarms with no warning minute"); sys.exit(2)
wk[hx] = first
A["warn_k"] = wk
log(f"R3 PASS: all {len(hx):,} hit alarm rows (50 a day, ALL and CALM, model and baseline) have a warning minute in 1..5")
A.drop(columns="row").to_parquet(os.path.join(OUT, "post_alarms.parquet"), index=False)
log(f"alarm table: {len(A):,} rows -> post_alarms.parquet")


def sel(SET, who, n, months=None):
    q = (A.set == SET) & (A.who == who) & (A["rank"] <= n)
    return A[q & A.month.isin(months)] if months is not None else A[q]


def qd(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return {"n": len(x), "q1": np.percentile(x, 25) if len(x) else np.nan, "median": np.median(x) if len(x) else np.nan,
            "q3": np.percentile(x, 75) if len(x) else np.nan}


def show(T, name, title):
    log(title); print(T.round(4).to_string(index=False), flush=True); T.to_csv(os.path.join(OUT, f"post_{name}.csv"), index=False)


log("NOTE: the winner was chosen on these same 10 months, so nothing below is held out. The new-data backtest is the first held-out test.")

# ---- 1. hit share and score by month and pooled (ALL, CALM)
R1 = R[R.set.isin(["ALL", "CALM"])]
show(R1[["set", "who", "N", "month", "days", "calls", "hits", "hit_share", "score"]].sort_values(["set", "who", "N", "month"]), "months",
     "1. HIT SHARE AND SCORE BY MONTH (score = mean over days of mean call value; hit_share = hits / calls):")
show(S[S.set.isin(["ALL", "CALM"])], "pooled", "1. POOLED OVER THE 10 MONTHS (score = mean of month scores; hit_share = all calls pooled):")

# ---- 2. warning minutes (hits only)
T = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in NS:
            w = sel(SET, who, n); w = w.warn_k[w.y == 1].values
            T.append({"set": SET, "who": who, "N": n, "hits": len(w), **{f"k{k}": int((w == k).sum()) for k in range(1, 6)},
                      "q1": np.percentile(w, 25), "median": np.median(w), "q3": np.percentile(w, 75), "share_k1": (w == 1).mean()})
show(pd.DataFrame(T), "warn", "2. WARNING: minutes from the alarm to the first minute k in 1..5 with |move| >= 7.5 x price_norm (hits only):")

# ---- 3. moves after the alarm vs ordinary rows
T = []
FIG = [(f"big{K}_pct", f"big{K}_x") for K in HZ]
for SET in ("ALL", "CALM"):
    msk = SETS[SET]
    ordn = {f"big{K}_pct": 100 * BIG[K][msk] for K in HZ} | {f"big{K}_x": BIG[K][msk] / PN[msk] for K in HZ} \
        | {f"sgn{K}_pct": 100 * SGN[K][msk] for K in HZ} | {f"aln{K}_pct": 100 * ALN[K][msk] for K in HZ}
    cols = [c for pair in FIG for c in pair] + [f"sgn{K}_pct" for K in HZ] + [f"aln{K}_pct" for K in HZ]
    for col in cols:
        T.append({"set": SET, "who": "ordinary", "N": 0, "figure": col, **qd(ordn[col])})
        for who in ("model", "baseline"):
            for n in NS:
                T.append({"set": SET, "who": who, "N": n, "figure": col, **qd(sel(SET, who, n)[col])})
    del ordn
show(pd.DataFrame(T), "moves", "3. MOVE AFTER THE ALARM (big = biggest |move| in 1..K, percent and x price_norm; sgn = signed move at K, percent; "
     "aln = signed move at K x sign of the biggest 1..5 move, percent). ordinary = every scored row of the set:")

# ---- 4. per coin, calm top 20 a day
T = []
for who in ("model", "baseline"):
    w = sel("CALM", who, 20)
    g = w.groupby("coin").agg(alarms=("y", "size"), hits=("y", "sum"), med_big5_pct=("big5_pct", "median"), med_big5_x=("big5_x", "median"),
                              med_big30_pct=("big30_pct", "median")).reset_index()
    g["hit_share"] = g.hits / g.alarms; g.insert(0, "who", who)
    T.append(g.reindex(columns=["who", "coin", "alarms", "hits", "hit_share", "med_big5_pct", "med_big5_x", "med_big30_pct"]))
T = pd.concat(T)
show(T.sort_values(["who", "alarms"], ascending=[False, False]), "percoin", "4. PER COIN, CALM rows, top 20 a day:")

# ---- 5. false alarms by how close they came
BANDS = [-np.inf, 1, 3, 5, 7.5, np.inf]; BL = ["<1", "1-3", "3-5", "5-7.5", ">=7.5"]
T = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in NS:
            w = sel(SET, who, n); w = w[w.y == 0]
            bp = pd.cut(r6(w.ratio_big.values), BANDS, right=False, labels=BL); bt = pd.cut(r6(w.ratio_trade.values), BANDS, right=False, labels=BL)
            ct = pd.crosstab(bp, bt, dropna=False).reindex(index=BL, columns=BL, fill_value=0)
            for pb in BL:
                for tb in BL:
                    T.append({"set": SET, "who": who, "N": n, "price_band": pb, "trade_band": tb, "count": int(ct.loc[pb, tb]),
                              "share": ct.loc[pb, tb] / len(w) if len(w) else np.nan})
            nb = int(pd.isna(bp).sum() + pd.isna(bt).sum())
            if nb:
                log(f"5. {SET} {who} N={n}: {nb} false-alarm ratios blank (not in any band)")
F5 = pd.DataFrame(T)
F5.to_csv(os.path.join(OUT, "post_false.csv"), index=False)
log("5. FALSE ALARMS (y = 0 among alarms): count by ratio_big band (rows) x ratio_trade band (columns); '>=7.5' = that test passed:")
for (SET, who, n), g in F5.groupby(["set", "who", "N"], sort=False):
    ct = g.pivot(index="price_band", columns="trade_band", values="count").reindex(index=BL, columns=BL)
    tot = int(g["count"].sum())
    pp = int(g[(g.price_band == ">=7.5")]["count"].sum()); tp = int(g[(g.trade_band == ">=7.5")]["count"].sum())
    log(f"  {SET} {who} N={n}: false alarms {tot}; price passed/trade failed {pp} ({pp / tot if tot else np.nan:.4f}); "
        f"trade passed/price failed {tp} ({tp / tot if tot else np.nan:.4f}); both below 5 {int(g[g.price_band.isin(BL[:3]) & g.trade_band.isin(BL[:3])]['count'].sum())}")
    print(ct.to_string(), flush=True)

# ---- 6. October vs the other 9 months
OCT = str(MONTHS[-1]); REST = [str(M) for M in MONTHS[:-1]]
T = []
for per, ms in [(m, [m]) for m in [str(M) for M in MONTHS]] + [("REST9", REST), ("OCT", [OCT])]:
    pm = np.isin(KMS, ms)
    ndays = len(np.unique(DAY[pm])); cdays = len(np.unique(DAY[pm & (CALM == 1)]))
    base_row = {"period": per, "days_with_rows": ndays, "days_with_calm_rows": cdays,
                "rows_per_day": pm.sum() / ndays, "calm_rows_per_day": (pm & (CALM == 1)).sum() / ndays,
                "calm_bursts_per_day": (pm & (CALM == 1) & (Y == 1)).sum() / ndays, "all_bursts_per_day": (pm & (Y == 1)).sum() / ndays}
    for SET in ("ALL", "CALM"):
        for who in ("model", "baseline"):
            for n in NS:
                w = sel(SET, who, n, ms)
                sd = w.day.nunique()
                T.append({**base_row, "set": SET, "who": who, "N": n, "scored_days": sd, "alarms": len(w),
                          "alarms_per_scored_day": len(w) / sd if sd else np.nan, "hits": int(w.y.sum()),
                          "hit_share": w.y.mean() if len(w) else np.nan, "coins_alarmed": w.coin.nunique()})
show(pd.DataFrame(T), "october", "6. OCTOBER vs THE OTHER 9 MONTHS (per month, REST9 pooled, OCT); bursts = y = 1 label rows (minutes), per day with rows:")
for who in ("model", "baseline"):
    w = sel("CALM", who, 20)
    ct = pd.crosstab(w.coin, w.month).reindex(index=coins, fill_value=0)
    ct.to_csv(os.path.join(OUT, f"post_coin_month_{who}.csv"))
    log(f"6. ALARM COUNT BY COIN AND MONTH, CALM top 20 a day, {who}:"); print(ct.to_string(), flush=True)
pm = KMS == OCT
dd = pd.DataFrame({"day": (DAY[pm] * 1440).astype("datetime64[m]"), "coin": COIN[pm], "calm": CALM[pm] == 1, "y": Y[pm]})
dd["calm_y"] = dd.calm & (dd.y == 1)
od = dd.groupby("day").agg(rows=("y", "size"), coins=("coin", "nunique"), calm_rows=("calm", "sum"), calm_bursts=("calm_y", "sum"), bursts=("y", "sum"))
for who in ("model", "baseline"):
    w = sel("CALM", who, 20, [OCT]).groupby("day").agg(**{f"{who}_calm20_alarms": ("y", "size"), f"{who}_calm20_hits": ("y", "sum")})
    od = od.join(w, how="left")
od = od.fillna(0).reset_index()
show(od, "october_days", "6. OCTOBER DAY BY DAY (all days with scored rows): rows, coins, calm rows, calm bursts, bursts, calm top-20 alarms and hits:")

# ---- 7. price path minute by minute, hits and false alarms apart
OUTC = (("hit", 1), ("false", 0))
T = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in NS:
            w0 = sel(SET, who, n)
            for oc, yv in OUTC:
                w = w0[w0.y == yv]
                for col in [f"aln{k}_x" for k in range(1, 6)] + [f"mv{k}_pct" for k in range(1, 6)] + ["up5_pct", "dn5_pct", "big5_pct", "big5_x",
                            "aln15_pct", "aln30_pct", "keep5"]:
                    T.append({"set": SET, "who": who, "N": n, "outcome": oc, "figure": col, **qd(w[col])})
show(pd.DataFrame(T), "path", "7. PRICE PATH AFTER THE ALARM, hits and false alarms apart (alnK_x = move at minute K in the direction of the biggest 1..5 "
     "move, x price_norm; mvK_pct = signed move at minute K, percent; up5/dn5 = biggest rise / fall in 1..5, percent; keep5 = share of the "
     "biggest 1..5 move still held at minute 5):")

# ---- 8. how many alarms cross smaller move levels within the 5 minutes
T = []
for SET in ("ALL", "CALM"):
    for who in ("model", "baseline"):
        for n in NS:
            w0 = sel(SET, who, n)
            for oc, yv in OUTC:
                w = w0[w0.y == yv]
                for X in XT:
                    k = w[f"cross{X:g}_k"].values; c = k > 0
                    T.append({"set": SET, "who": who, "N": n, "outcome": oc, "level_x": X, "alarms": len(w), "crossed": int(c.sum()),
                              "share_crossed": c.mean() if len(w) else np.nan, "median_first_k": np.median(k[c]) if c.any() else np.nan,
                              "share_k1_of_crossed": (k[c] == 1).mean() if c.any() else np.nan,
                              "median_keep5_of_crossed": np.median(w.keep5.values[c]) if c.any() else np.nan})
show(pd.DataFrame(T), "cross", "8. CROSSING SMALLER LEVELS within minutes 1..5 (share of alarms whose |move| reaches X x price_norm; first minute; "
     "share of the biggest move still held at minute 5 among those that crossed):")

# ---- 9. warning: the move already made before the alarm, and how fast hits move after it
T = []
for SET in ("ALL", "CALM"):
    msk = SETS[SET]
    for k in (1, 5):
        T.append({"set": SET, "who": "ordinary", "N": 0, "outcome": "all", "figure": f"pre{k}_x", **qd(np.abs(PRE[k][msk]) / PN[msk])})
        T.append({"set": SET, "who": "ordinary", "N": 0, "outcome": "all", "figure": f"pre{k}_pct", **qd(100 * np.abs(PRE[k][msk]))})
    for who in ("model", "baseline"):
        for n in NS:
            w0 = sel(SET, who, n)
            for oc, yv in OUTC:
                w = w0[w0.y == yv]
                for k in (1, 5):
                    T.append({"set": SET, "who": who, "N": n, "outcome": oc, "figure": f"pre{k}_x", **qd(w[f"pre{k}_x"])})
                    T.append({"set": SET, "who": who, "N": n, "outcome": oc, "figure": f"pre{k}_pct", **qd(np.abs(w[f"pre{k}_pct"]))})
                if oc == "hit":
                    for k in range(1, 6):
                        T.append({"set": SET, "who": who, "N": n, "outcome": oc, "figure": f"done{k}", **qd(w[f"done{k}"])})
show(pd.DataFrame(T), "warn_before", "9. WARNING BEFORE THE PRICE MOVES: preK = |mid[m]/mid[m-K] - 1| already made before the alarm (x price_norm and "
     "percent; ordinary = every scored row of the set); doneK = share of the biggest 1..5 move reached by minute K (hits). Minute prices only: "
     "a move inside minute 1 shows as minute 1.")
log(f"done; {time.time() - t0:.0f} s")
