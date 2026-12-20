"""SPIKE3-POST follow-up 3 (user 2026-12-19): the model's score for hits vs false alarms, and a score cutoff a live system could run.

    python -I research/brainstorm/spike3_post_score.py <winner_month_scores.parquet> <post_alarms.parquet> <coins_file> <out_dir>

Reads only full1_winner_month_scores.parquet (coin, m_utc, y, calm, in_burst, ratio_big, p for every scored row; spike3_search.py) and the
SPIKE3-POST alarm table. Report only. These months chose the winner: nothing here is held out. p is the walk-forward model's output for
its own month (each month a different refit), so its scale can move from month to month; p is NOT a calibrated probability (the search
set scale_pos_weight 0.168 and a size weight).
A. ALARM SCORES: p of hits vs false alarms per set (ALL, CALM) x who = model x N (5, 20, 50): n, q10, q25, median, q75, q90; and the
   separation = the share of (hit, false alarm) pairs where the hit has the higher p (0.5 = no separation; ties count half).
B. SCORE BANDS over every scored row (ALL rows; CALM rows): bands by the p quantiles of that set's rows over the 10 months (0-90%, 90-99%,
   99-99.9%, 99.9-99.99%, top 0.01%; in-sample band edges, descriptive): rows, rows per day, y = 1 rows, the burst share (y = 1 / rows),
   p range. Also per month for the top two bands (p >= the 99.9% edge).
C. LIVE-STYLE CUTOFF (walk-forward; no month uses its own scores to set its cutoff): for months 2026-02 .. 2026-10 (January has no
   earlier scored month here) and K = 5, 20, 50: cutoff(M) = the (K x days of M-1)-th highest p among month M-1's eligible rows (CALM:
   calm = 1 rows; ALL: every row). In month M, rows are walked in time order (minute, then coin); an eligible row with p >= cutoff(M) is an
   alarm unless the same coin had an alarm less than 5 minutes before (|m - m'| <= 4, the search's separation, applied forward in time as a
   live system would). Per month: cutoff, alarms, alarms per day (mean; min and max over the month's days with rows; days with none), hits,
   hit share, the value score (mean over days with alarms of the mean call value 1 + ln(ratio_big / 7.5) for hits, 0 otherwise, as the
   search) and, beside it, the same month's top-K-a-day hit share and score rebuilt here with the search's calls() (receipt: CALM K = 20
   equals SPIKE3-POST: 5,560 calls and 500 hits over the 10 months; else exit 2).
Writes <out_dir>/score_alarms.csv, score_bands.csv, score_bands_month.csv, score_cutoff.csv.
"""
import os, sys
import numpy as np
import pandas as pd

WP, AP, CF, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
log = lambda s: print(f"[SP3SC] {s}", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_rows", 1000); pd.set_option("display.max_columns", 40)
NS, SEP, X0 = (5, 20, 50), 5, 7.5
coins = [c for c in open(CF).read().split() if c]
W = pd.read_parquet(WP)
COIN = W.coin.map(pd.Series(range(len(coins)), index=coins)).to_numpy(np.int16)
MIN = W.m_utc.values.astype("datetime64[m]").astype(np.int64)
assert (np.lexsort((COIN, MIN)) == np.arange(len(W))).all(), "winner rows not in (minute, coin) order"
Y = W.y.to_numpy(np.int8); CALM = W.calm.to_numpy(np.float32) == 1; RB = W.ratio_big.to_numpy(float); P = W.p.to_numpy(float)
DAY = MIN // 1440
KM = pd.DatetimeIndex(MIN.astype("datetime64[m]")).to_period("M").astype(str).to_numpy()
MONTHS = sorted(set(KM))
V = np.where(Y == 1, 1 + np.log(np.where(Y == 1, RB, X0) / X0), 0.0)
log(f"rows {len(W):,}; months {MONTHS[0]}..{MONTHS[-1]}; NOTE: not held out; p is a ranking score, not a calibrated probability")

# ---- A. alarm scores
A = pd.read_parquet(AP)
T = []
for SET in ("CALM", "ALL"):
    for n in NS:
        w = A[(A.set == SET) & (A.who == "model") & (A["rank"] <= n)]
        h, f = np.sort(w.p[w.y == 1].to_numpy()), np.sort(w.p[w.y == 0].to_numpy())
        lo = np.searchsorted(f, h, "left"); hi = np.searchsorted(f, h, "right")
        sepr = (lo.sum() + 0.5 * (hi - lo).sum()) / (len(h) * len(f)) if len(h) and len(f) else np.nan
        for oc, x in (("hit", h), ("false", f)):
            T.append({"set": SET, "N": n, "outcome": oc, "n": len(x), **{f"q{q}": np.percentile(x, q) for q in (10, 25, 50, 75, 90)},
                      "separation_hit_gt_false": sepr})
T = pd.DataFrame(T); T.to_csv(os.path.join(OUT, "score_alarms.csv"), index=False)
log("A. MODEL SCORE p OF HITS vs FALSE ALARMS (separation = share of hit/false pairs where the hit scores higher; 0.5 = none):")
print(T.to_string(index=False), flush=True)

# ---- B. score bands
QS = [0, 0.90, 0.99, 0.999, 0.9999, 1.0]; BL = ["0-90%", "90-99%", "99-99.9%", "99.9-99.99%", "top 0.01%"]
B, BM = [], []
for SET, msk in (("ALL", np.ones(len(W), bool)), ("CALM", CALM)):
    p, y, d, km = P[msk], Y[msk], DAY[msk], KM[msk]
    edges = np.quantile(p, QS); edges[0], edges[-1] = -np.inf, np.inf
    band = np.clip(np.searchsorted(edges, p, "right") - 1, 0, 4)
    nd = len(np.unique(d))
    for b in range(5):
        m_ = band == b
        B.append({"set": SET, "band": BL[b], "p_from": np.quantile(p, QS[b]), "p_to": np.quantile(p, QS[b + 1]), "rows": int(m_.sum()),
                  "rows_per_day": m_.sum() / nd, "bursts": int(y[m_].sum()), "burst_share": y[m_].mean() if m_.any() else np.nan})
    for M in MONTHS:
        mm = km == M
        for b in (3, 4):
            m_ = mm & (band == b)
            BM.append({"set": SET, "month": M, "band": BL[b], "rows": int(m_.sum()), "bursts": int(y[m_].sum()),
                       "burst_share": y[m_].mean() if m_.any() else np.nan})
B, BM = pd.DataFrame(B), pd.DataFrame(BM)
B.to_csv(os.path.join(OUT, "score_bands.csv"), index=False); BM.to_csv(os.path.join(OUT, "score_bands_month.csv"), index=False)
log("B. SCORE BANDS over every scored row (band edges = quantiles of the set's p over the 10 months; burst_share = y = 1 / rows):")
print(B.to_string(index=False), flush=True)
log("B. TOP TWO BANDS BY MONTH (the same edges):")
print(BM.pivot_table(index="month", columns=["set", "band"], values=["rows", "burst_share"]).round(4).to_string(), flush=True)


# ---- C. walk-forward cutoff vs top-K a day
def groups(a, b, mask):                     # copied from spike3_search.py
    r = np.flatnonzero(mask[a:b]); d = DAY[a + r]
    return {"a": a, "days": np.split(r, np.flatnonzero(np.diff(d)) + 1)}


def calls(p, G, n, cand=400):               # copied from spike3_search.py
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
            c = d
        out.append(np.array(took, np.int64))
    return out


sl = {M: (int(np.flatnonzero(KM == M)[0]), int(np.flatnonzero(KM == M)[-1]) + 1) for M in MONTHS}
C, tot = [], {}
for SET, el in (("CALM", CALM), ("ALL", np.ones(len(W), bool))):
    for K in NS:
        for i, M in enumerate(MONTHS):
            a, z = sl[M]
            cl = [c for c in calls(P[a:z], groups(a, z, el), K) if len(c)]
            tk = np.concatenate(cl) + a
            tot[(SET, K)] = tot.get((SET, K), np.zeros(2, int)) + [len(tk), int(Y[tk].sum())]
            row = {"set": SET, "K": K, "month": M, "topK_calls": len(tk), "topK_hits": int(Y[tk].sum()), "topK_hit_share": Y[tk].mean(),
                   "topK_score": float(np.mean([V[c + a].mean() for c in cl]))}
            if i == 0:
                C.append(row); continue
            pa, pz = sl[MONTHS[i - 1]]
            pp = P[pa:pz][el[pa:pz]]
            ndp = len(np.unique(DAY[pa:pz]))
            kk = min(K * ndp, len(pp))
            cut = np.sort(pp)[::-1][kk - 1]
            cand = np.flatnonzero(el[a:z] & (P[a:z] >= cut)) + a
            last, took = {}, []
            for j in cand:                                   # time order (rows are minute, then coin)
                k, t = COIN[j], MIN[j]
                if k in last and t - last[k] < SEP:
                    continue
                took.append(j); last[k] = t
            took = np.array(took, np.int64)
            days_m = np.unique(DAY[a:z])
            per = pd.Series(DAY[took]).value_counts().reindex(days_m, fill_value=0) if len(took) else pd.Series(0, index=days_m)
            dv = [V[took[DAY[took] == dd]].mean() for dd in np.unique(DAY[took])] if len(took) else []
            row |= {"cutoff": cut, "alarms": len(took), "alarms_per_day": per.mean(), "min_day": int(per.min()), "max_day": int(per.max()),
                    "days_none": int((per == 0).sum()), "hits": int(Y[took].sum()) if len(took) else 0,
                    "hit_share": Y[took].mean() if len(took) else np.nan, "score": float(np.mean(dv)) if dv else np.nan}
            C.append(row)
C = pd.DataFrame(C)
if tuple(tot[("CALM", 20)]) != (5560, 500):
    log(f"RECEIPT FAIL: CALM top-20 rebuilt {tuple(tot[('CALM', 20)])} vs SPIKE3-POST (5560, 500)"); sys.exit(2)
log("RECEIPT PASS: CALM top 20 a day rebuilt = 5,560 calls, 500 hits (SPIKE3-POST)")
C.to_csv(os.path.join(OUT, "score_cutoff.csv"), index=False)
log("C. LIVE-STYLE CUTOFF (set from the previous month's scores; alarms walked forward in time with the 5-minute same-coin gap) vs TOP K A DAY:")
print(C.round(4).to_string(index=False), flush=True)
S = C.dropna(subset=["cutoff"]).groupby(["set", "K"]).agg(months=("month", "size"), alarms=("alarms", "sum"), hits=("hits", "sum"),
                                                          topK_calls=("topK_calls", "sum"), topK_hits=("topK_hits", "sum"),
                                                          mean_alarms_per_day=("alarms_per_day", "mean"), score=("score", "mean"),
                                                          topK_score=("topK_score", "mean")).reset_index()
S["hit_share"] = S.hits / S.alarms; S["topK_hit_share"] = S.topK_hits / S.topK_calls
log("C. POOLED OVER 2026-02 .. 2026-10 (hit shares pooled over calls; scores = mean of month scores):")
print(S.round(4).to_string(index=False), flush=True)
log("done")
