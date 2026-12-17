"""SPIKE3 step 3: Bayesian search of the tree settings over 10 monthly scoring periods, scored by the fixed SPIKE3 score; then the final model.

    N_TRIALS=<n> [STATE_S3=<s3 key>] [AWSBIN=<aws>] python -I research/brainstorm/spike3_search.py <feat_dir> <labels_dir> <coins_file> <out_dir> <tag>

Design: research/brainstorm/SPIKE3_DESIGN.md sections 4 and 6.2 (checker GO; user 2026-12-17). Copied from spike2_search.py (checker GO); what changed:
INPUT: <feat_dir>/<coin>_spike3_feat.parquet (spike3_join.py: coin, m_utc, y, calm, in_burst, then the 673 inputs) and, for the training weight,
  ratio_big from <labels_dir>/<coin>_spike3_labels.parquet (label rows; matched on m_utc; receipt: same rows and same y, else exit 2).
  Inputs = the 673 columns after in_burst, plus coin as a category. Never inputs: y, calm, in_burst, m_utc and the label fields (receipt, exit 2).
  Rows are held in time order (minute, then coin in coins-file order), so each period's TRAIN, STOP and SCORE rows are slices (no copies).
THE SCORE (fixed; nothing the search tunes changes it). For one set of rows (one month):
  - CALM rows only (calm = 1). Each UTC day: rank them by the model's score, highest first (ties in row order).
  - SEPARATE CALLS: walking down the ranking, a row is skipped if its coin already has a taken call less than 5 minutes from it
    (|m - m'| <= 4 minutes); otherwise it is taken. Stop at N = 20 calls (fewer if the day runs out).
  - VALUE of a call = 1 + ln(ratio_big / 7.5) if y = 1 (7.5x -> 1.0, 15x -> 1.69, 30x -> 2.39), 0 if y = 0.
  - Day score = mean value of its calls; month score = mean over the days with at least one call; TRIAL SCORE = mean over the 10 months.
  - The same month score on the STOP month is the early-stopping metric (stop after 200 rounds without gain; LightGBM metric "None").
PERIODS (as SPIKE2): score months M = 2026-01 .. 2026-10 (October = 1..13). TRAIN = rows with m before the month M-1, STOP = month M-1,
  SCORE = month M. BOUNDARY GAP (design section 4): a label at m reads m+1 .. m+5, so the last 5 minutes before each boundary are dropped from
  the earlier set: TRAIN keeps m <= start(M-1) - 6 min, STOP keeps m <= start(M) - 6 min. SCORE keeps every row of month M.
TRAINING WEIGHT (searched): y = 1 rows weigh 1 + s x ln(ratio_big / 7.5), y = 0 rows 1; s in [0, 2] (s = 0: no size weighting). Every label
  row trains (calm or not); only the score is calm-only. Set on the period's binned TRAIN set before each fit (Dataset.set_field "weight").
MODEL: LightGBM, binary, deterministic with force_col_wise (a refit repeats a trial), at most 20,000 rounds.
SEARCH: Optuna TPE (seed 1 on a fresh study; 1 + trials so far on a relaunch), N_TRIALS (env, default 50), no pruning. Ranges as SPIKE2:
  learning_rate 0.003..0.1 (log); num_leaves 4..256 (log); max_depth 3..20; min_data_in_leaf 20..50,000 (log); feature_fraction 0.1..1.0;
  bagging_fraction 0.3..1.0 (every round); lambda_l1, lambda_l2 1e-8..100 (log); min_gain_to_split 0..1; scale_pos_weight 0.1..100 (log);
  NEW size_weight_s 0..2. Winner = the highest trial score (ties: the earlier trial). A winner within 2% of a range end is flagged EDGE.
REPORT for the winner (refit on the 10 periods, same code as a trial), per month and over the months (the months that chose it, so not held
  out): for the row sets CALM (the score), NOT IN BURST (in_burst = 0), IN BURST (in_burst = 1) and ALL, at N = 5, 20 and 50 calls a day:
  the value score, the plain hit share (hits / calls, pooled over the month), the median ratio_big of the hits, and the call count.
  BASELINE beside it, same sets and N: rank by "the 5 minutes just ended were a burst" (in_burst), ties by the trading ratio of the window
  just ended (ratio_total_l0, higher first; a blank counts as 0; this tie-break is the builder's choice, checker-agreed). On CALM rows in_burst is never 1, so there it is the trading ratio alone.
  The 10 best trials; the 25 inputs with the most gain in the final model.
FINAL MODEL: the winner's settings and weight on every label row, no early stopping; trees = the October period's best tree count x
  (all rows / that period's TRAIN rows), rounded.
PROGRESS: the study lives in <out_dir>/<tag>_study.db; with STATE_S3 it is fetched at the start (fresh only on 404; any other failure after
  4 tries exits 3) and copied back after every finished trial. N_TRIALS = the total of COMPLETE trials wanted; a relaunch runs the rest.
Writes <tag>_trials.csv, <tag>_winner_month_scores.parquet (coin, m_utc, y, calm, in_burst, ratio_big, p for every scored month), <tag>_final_model.txt.
"""
import json, os, subprocess, sys, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import lightgbm as lgb
import optuna

FD, LD, CF, OUT, TAG = sys.argv[1:6]
NT = int(os.environ.get("N_TRIALS", "50"))
STATE = os.environ.get("STATE_S3", "")
AWS = os.environ.get("AWSBIN", os.path.expanduser("~/.local/bin/aws"))
os.makedirs(OUT, exist_ok=True)
MONTHS = pd.period_range("2026-01", "2026-10", freq="M")
NS = (5, 20, 50)
NSCORE, GAP, SEP, X0 = 20, 5, 5, 7.5
RANGES = {"learning_rate": (0.003, 0.1, True), "num_leaves": (4, 256, True), "max_depth": (3, 20, False), "min_data_in_leaf": (20, 50000, True),
          "feature_fraction": (0.1, 1.0, False), "bagging_fraction": (0.3, 1.0, False), "lambda_l1": (1e-8, 100.0, True),
          "lambda_l2": (1e-8, 100.0, True), "min_gain_to_split": (0.0, 1.0, False), "scale_pos_weight": (0.1, 100.0, True),
          "size_weight_s": (0.0, 2.0, False)}
INTS = {"num_leaves", "max_depth", "min_data_in_leaf"}
FIXED = dict(objective="binary", metric="None", bagging_freq=1, seed=1, verbose=-1, num_threads=os.cpu_count(), feature_pre_filter=False,
             deterministic=True, force_col_wise=True)
LEAK = {"y", "calm", "in_burst", "m_utc", "t_utc", "is_repeat", "big", "trade5", "ratio_big", "ratio_trade", "label_row", "price_norm", "trade_norm"}
t0 = time.time()
log = lambda s: print(f"[SP3S] {s}", flush=True)

# ---- load: time order (minute, then coin), filled straight into one float32 array
coins = [c for c in open(CF).read().split() if c]
fp = {c: os.path.join(FD, f"{c.lower()}_spike3_feat.parquet") for c in coins}
INP = pq.read_schema(fp[coins[0]]).names[5:]
mins = [pd.read_parquet(fp[c], columns=["m_utc"]).m_utc.values.astype("datetime64[m]").astype(np.int64) for c in coins]
cc = np.concatenate([np.full(len(m), i, np.int16) for i, m in enumerate(mins)])
mm = np.concatenate(mins)
order = np.lexsort((cc, mm))                       # time order; ties (same minute) by coin
pos = np.empty(len(order), np.int64); pos[order] = np.arange(len(order))
N = len(order)
FEAT = ["coin_code"] + INP
X = np.empty((N, len(FEAT)), np.float32)
Y = np.empty(N, np.int8); CALM = np.empty(N, np.float32); INB = np.empty(N, bool); RB = np.empty(N, np.float64); RT = np.empty(N, np.float32)
off, bad = 0, []
for i, c in enumerate(coins):
    F = pd.read_parquet(fp[c])
    if list(F.columns[:5]) != ["coin", "m_utc", "y", "calm", "in_burst"] or list(F.columns[5:]) != INP:
        bad.append(f"{c}: columns differ from {coins[0]}")
    L = pd.read_parquet(os.path.join(LD, f"{c.lower()}_spike3_labels.parquet"), columns=["t_utc", "label_row", "y", "ratio_big"])
    L = L[L.label_row]
    J = F[["m_utc", "y"]].merge(L.rename(columns={"t_utc": "m_utc", "y": "y_lab"}), on="m_utc", how="left", validate="one_to_one")
    if len(L) != len(F) or J.y_lab.isna().any() or (J.y_lab.astype(int) != J.y.astype(int)).any():
        bad.append(f"{c}: label rows {len(L):,} vs feature rows {len(F):,}, unmatched {int(J.y_lab.isna().sum())}, y differs {int((J.y_lab.fillna(-1).astype(int) != J.y.astype(int)).sum())}")
    p = pos[off:off + len(F)]
    X[p, 0] = i
    X[p, 1:] = F[INP].to_numpy(np.float32)
    Y[p] = F.y.to_numpy(np.int8); CALM[p] = F.calm.to_numpy(np.float32); INB[p] = F.in_burst.to_numpy(bool)
    RB[p] = J.ratio_big.to_numpy(np.float64); RT[p] = F.ratio_total_l0.to_numpy(np.float32)
    off += len(F)
    del F, L, J
COIN = X[:, 0].astype(np.int16); MIN = mm[order]
leak = sorted(LEAK & set(INP))
if bad or leak:
    log(f"RECEIPT FAIL: {bad}; label fields among inputs {leak}"); sys.exit(2)
assert (np.diff(MIN) >= 0).all() and (COIN == cc[order]).all()
V = np.where(Y == 1, 1 + np.log(np.where(Y == 1, RB, X0) / X0), 0.0)      # y = 0 rows (ratio may be 0) never enter the log
assert (RB[Y == 1] >= X0).all(), "a y = 1 row with ratio_big below 7.5"
DAY = MIN // 1440
KM = pd.DatetimeIndex(MIN.astype("datetime64[m]")).to_period("M")
log(f"{TAG}: rows {N:,}; y = 1 {int(Y.sum()):,}; calm rows {int((CALM == 1).sum()):,} (y = 1 {int(Y[CALM == 1].sum()):,}); inputs {len(FEAT)} "
    f"(coin as category); label rows matched on {len(coins)}/{len(coins)} coins; label fields among inputs 0; lightgbm {lgb.__version__}; optuna {optuna.__version__}; "
    f"trials {NT}; {time.time() - t0:.0f} s")


def start(M):
    return int(np.datetime64(M.start_time, "m").astype(np.int64))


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


def month_score(p, G, n):
    a = G["a"]
    s = [V[a + t].mean() for t in calls(p, G, n) if len(t)]
    return float(np.mean(s)) if s else np.nan


PER = []
for M in MONTHS:
    s1, s0, s2 = start(M - 1), start(M), start(M + 1)
    tr = (0, int(np.searchsorted(MIN, s1 - GAP)))                       # m <= start(M-1) - 6 min
    st = (int(np.searchsorted(MIN, s1)), int(np.searchsorted(MIN, s0 - GAP)))
    sc = (int(np.searchsorted(MIN, s0)), int(np.searchsorted(MIN, s2)))
    assert all(b > a for a, b in (tr, st, sc)), f"period {M}: empty set {tr} {st} {sc}"
    assert MIN[tr[1] - 1] <= s1 - GAP - 1 and MIN[st[1] - 1] <= s0 - GAP - 1 and MIN[st[0]] >= s1 and MIN[sc[0]] >= s0 and MIN[sc[1] - 1] < s2
    dtr = lgb.Dataset(X[tr[0]:tr[1]], label=Y[tr[0]:tr[1]], feature_name=FEAT, categorical_feature=["coin_code"],
                      params={"feature_pre_filter": False}, free_raw_data=True).construct()
    dst = lgb.Dataset(X[st[0]:st[1]], label=Y[st[0]:st[1]], feature_name=FEAT, categorical_feature=["coin_code"], reference=dtr, free_raw_data=True).construct()
    P = {"M": M, "tr": tr, "st": st, "sc": sc, "dtr": dtr, "dst": dst, "Gst": groups(*st, CALM == 1), "Gsc": groups(*sc, CALM == 1)}
    PER.append(P)
    log(f"period {M}: train {tr[1]:,} rows / {int(Y[:tr[1]].sum()):,} y = 1 (to {MIN[tr[1] - 1].astype('datetime64[m]')}); "
        f"stop {M - 1} {st[1] - st[0]:,} / {int(Y[st[0]:st[1]].sum())} (to {MIN[st[1] - 1].astype('datetime64[m]')}; calm days {len(P['Gst']['days'])}); "
        f"score {sc[1] - sc[0]:,} / {int(Y[sc[0]:sc[1]].sum())} (calm {sum(len(d) for d in P['Gsc']['days']):,} / "
        f"{int(Y[sc[0]:sc[1]][CALM[sc[0]:sc[1]] == 1].sum())}; days {len(P['Gsc']['days'])}); {time.time() - t0:.0f} s")


def fit(params, P):
    q = dict(params); s = q.pop("size_weight_s")
    a, b = P["tr"]
    w = np.where(Y[a:b] == 1, 1 + s * np.log(np.where(Y[a:b] == 1, RB[a:b], X0) / X0), 1.0).astype(np.float32)
    P["dtr"].set_field("weight", w)     # set_field, not set_weight: set_weight drops an all-ones array (s = 0) and keeps the last trial's weights (checker)
    feval = lambda preds, ds: ("calls20", month_score(preds, P["Gst"], NSCORE), True)
    bst = lgb.train({**FIXED, **q}, P["dtr"], num_boost_round=20000, valid_sets=[P["dst"]], feval=feval,
                    callbacks=[lgb.early_stopping(200, verbose=False)])
    p = bst.predict(X[P["sc"][0]:P["sc"][1]], num_iteration=bst.best_iteration)
    return bst, p


def suggest(tr):
    return {k: tr.suggest_int(k, lo, hi, log=lg) if k in INTS else tr.suggest_float(k, lo, hi, log=lg) for k, (lo, hi, lg) in RANGES.items()}


DB = os.path.join(OUT, f"{TAG}_study.db")


def save_state(study=None, trial=None):
    if not STATE:
        return
    r = subprocess.run([AWS, "s3", "cp", "--only-show-errors", DB, STATE], capture_output=True)
    if r.returncode:
        log(f"WARNING: progress copy to {STATE} failed: {r.stderr.decode()[:200].strip()}")


if STATE:
    for k in range(4):
        r = subprocess.run([AWS, "s3", "cp", "--only-show-errors", STATE, DB], capture_output=True)
        err = r.stderr.decode()
        if r.returncode == 0:
            log(f"progress: fetched {STATE}"); break
        if "(404)" in err:
            log(f"progress: none in S3 yet ({STATE} does not exist), starting fresh"); break
        log(f"progress: fetch try {k + 1} failed: {err[:300].strip()}")
        time.sleep(15 * (k + 1))
    else:
        log("progress: could not read the saved state from S3 after 4 tries; stopping so it is not overwritten"); sys.exit(3)


def objective(tr):
    params = suggest(tr)
    sc, its = [], []
    for P in PER:
        b, p = fit(params, P)
        sc.append(month_score(p, P["Gsc"], NSCORE)); its.append(b.best_iteration)
    s = float(np.mean(sc))
    tr.set_user_attr("score_by_month", sc); tr.set_user_attr("trees_by_month", its)
    log(f"trial {tr.number}: score {s:.5f} (worst month {min(sc):.5f}); s {params['size_weight_s']:.3f}; trees {its}; {time.time() - t0:.0f} s")
    return s


optuna.logging.set_verbosity(optuna.logging.WARNING)
study = optuna.create_study(study_name=TAG, storage=f"sqlite:///{DB}", load_if_exists=True, direction="maximize")
study.sampler = optuna.samplers.TPESampler(seed=1 + len(study.trials))
done = sum(t.state == optuna.trial.TrialState.COMPLETE for t in study.trials)
log(f"study {TAG}: {done} complete trials already, {len(study.trials) - done} other (unfinished or failed, never counted); running {max(NT - done, 0)} more")
if NT - done > 0:
    study.optimize(objective, n_trials=NT - done, callbacks=[save_state])
save_state()

C = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
T = pd.DataFrame([{"trial": t.number, "score": t.value, "worst_month": min(t.user_attrs["score_by_month"]), **t.params,
                   "score_by_month": json.dumps([round(a, 6) for a in t.user_attrs["score_by_month"]]),
                   "trees_by_month": json.dumps(t.user_attrs["trees_by_month"])} for t in C])
T.to_csv(os.path.join(OUT, f"{TAG}_trials.csv"), index=False)
W = max(C, key=lambda t: (t.value, -t.number))
log(f"\n===== SEARCH {TAG}: {len(T)} complete trials. Winner trial {W.number}, score {W.value:.5f}")
for k, v in W.params.items():
    lo, hi, lg = RANGES[k]
    f = (np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)) if lg and lo > 0 else (v - lo) / (hi - lo)
    log(f"  {k} = {v:.6g}  (range {lo:g} .. {hi:g}){'  EDGE' if f < 0.02 or f > 0.98 else ''}")
log("10 best trials:")
print(T.sort_values("score", ascending=False).head(10)[["trial", "score", "worst_month"] + list(RANGES)].to_string(index=False), flush=True)

# ---- refit the winner on the 10 periods; report with the baseline
base = INB.astype(np.float64) + 0.5 * (1 - 1 / (1 + np.clip(np.nan_to_num(RT, nan=0.0), 0, None)))   # in_burst first, then ratio_total_l0
SETS = {"CALM": CALM == 1, "NOT_IN_BURST": ~INB, "IN_BURST": INB, "ALL": np.ones(N, bool)}
rows, allp, wsc, wit = [], [], [], []
for P in PER:
    b, p = fit(W.params, P)
    wsc.append(month_score(p, P["Gsc"], NSCORE)); wit.append(b.best_iteration)
    a, z = P["sc"]
    allp.append(pd.DataFrame({"coin": np.array(coins)[COIN[a:z]], "m_utc": MIN[a:z].astype("datetime64[m]").astype("datetime64[ns]"), "y": Y[a:z],
                              "calm": CALM[a:z], "in_burst": INB[a:z], "ratio_big": RB[a:z], "p": p}))
    for SET, msk in SETS.items():
        G = groups(a, z, msk)
        for who, sco in (("model", p), ("baseline", base[a:z])):
            cl = calls(sco, G, max(NS))
            for n in NS:
                t = [c[:n] for c in cl if len(c)]
                tk = np.concatenate(t) + a if t else np.array([], np.int64)
                h = tk[Y[tk] == 1]
                rows.append({"set": SET, "who": who, "N": n, "month": str(P["M"]), "days": len(t),
                             "score": float(np.mean([V[c + a].mean() for c in t])) if t else np.nan,
                             "calls": len(tk), "hits": len(h), "hit_share": len(h) / len(tk) if len(tk) else np.nan,
                             "median_ratio_hits": float(np.median(RB[h])) if len(h) else np.nan})
log(f"winner refit: score {np.mean(wsc):.5f} (stored {W.value:.5f}); trees {wit} (stored {W.user_attrs['trees_by_month']})")
R = pd.DataFrame(rows)
pd.concat(allp).to_parquet(os.path.join(OUT, f"{TAG}_winner_month_scores.parquet"), index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60)
log("NOTE: the winner was chosen on these same 10 months, so these scores are not held out; the vault is the held-out test.")
for SET in SETS:
    log(f"WINNER AND BASELINE BY MONTH, {SET} rows (score = mean value per call; hit_share pooled over the month's calls):")
    print(R[R.set == SET].pivot_table(index="month", columns=["who", "N"], values=["score", "hit_share", "median_ratio_hits"]).round(4).to_string(), flush=True)
S = R.groupby(["set", "who", "N"]).agg(score=("score", "mean"), worst=("score", "min"), sd=("score", "std"), calls=("calls", "sum"), hits=("hits", "sum"),
                                       median_ratio_hits=("median_ratio_hits", "mean")).reset_index()
S["hit_share"] = S.hits / S.calls
log("SUMMARY over the 10 months (score: mean of month scores; hit_share: all calls pooled; median_ratio_hits: mean of month medians):")
print(S.round(4).to_string(index=False), flush=True)

# ---- final model on every label row
last = PER[-1]
nt = int(round(wit[-1] * N / last["tr"][1]))
log(f"FINAL: trees = October period's {wit[-1]} x all rows {N:,} / its train rows {last['tr'][1]:,} = {nt}")
q = dict(W.params); s = q.pop("size_weight_s")
dall = lgb.Dataset(X, label=Y, weight=np.where(Y == 1, 1 + s * np.log(np.where(Y == 1, RB, X0) / X0), 1.0).astype(np.float32),
                   feature_name=FEAT, categorical_feature=["coin_code"], params={"feature_pre_filter": False})
fb = lgb.train({**FIXED, **q}, dall, num_boost_round=max(nt, 1))
fb.save_model(os.path.join(OUT, f"{TAG}_final_model.txt"))
g = pd.Series(fb.feature_importance("gain"), index=fb.feature_name()).sort_values(ascending=False)
log("TOP 25 INPUTS BY GAIN, FINAL MODEL (share of total gain):")
print((g / g.sum()).head(25).round(4).to_string(), flush=True)
log(f"done {TAG}; {time.time() - t0:.0f} s")
