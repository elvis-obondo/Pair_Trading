"""SPIKE2 step C: Bayesian search of the tree settings over 10 monthly scoring periods, then the final model on all data. Prints the report.

    N_TRIALS=<n> [STATE_S3=<s3 key>] [AWSBIN=<aws>] python -I research/brainstorm/spike2_search.py <features_dir> <coins_file> <out_dir> <tag>

Copied from spike1_m1_search.py (SPIKE1-M1, checker GO); what changed for SPIKE2 (research/brainstorm/SPIKE2_DESIGN.md sections 4-5, 9; user 2026-12-14):
  input = <features_dir>/<coin>_spike2_feat.parquet for the coins in <coins_file> (spike2_features.py), rows t_utc (minute) instead of k_utc;
  inputs = every column except coin, t_utc, y, is_repeat; coin as a category.
  ranges: learning_rate 0.003..0.1, num_leaves 4..256, min_data_in_leaf 20..50,000, scale_pos_weight 0.1..100 (below 1 = heavier false-alarm
  penalty); the rest as SPIKE1-M1. N_TRIALS default 150. Target = mean AP on ALL starts (repeats included), as labelled.
  FRESH (user 2026-12-14, option a): every report figure is also given with the repeat-start rows (y = 1 and is_repeat) dropped from the scored rows.
  The false-alarm groups and the hit lead in minutes are made after the run from <tag>_winner_month_scores.parquet (spike2_post.py), not here.
  The months are minutes t; "k" below reads "t". The rule baseline is flag5 at W(j0) (ratio_move_l0, ratio_total_l0 of spike2_features.py).
PERIODS (user 2026-12-13): score months M = 2026-01 .. 2026-10 (October = 1..13, where the data ends). For month M:
  TRAIN = every label row with k before the month before M; STOP = the month before M (early stopping only); SCORE = month M.
  The scored month never builds the model, and never chooses its tree count. The bins come from TRAIN rows only (STOP and SCORE use them).
MODEL: LightGBM 4.7.0, binary, deterministic with force_col_wise (so a refit repeats a trial), metric average precision on STOP, early stopping after 200 rounds without gain, at most 20,000 rounds.
SEARCH: Optuna 5.1.0 TPE sampler (seed 1 on a fresh study; see PROGRESS), N_TRIALS (env, default 150), no pruning (every trial runs all 10 periods). Searched, with ranges:
  learning_rate 0.01..0.3 (log); num_leaves 8..1024 (log); max_depth 3..20; min_data_in_leaf 20..20,000 (log); feature_fraction 0.1..1.0;
  bagging_fraction 0.3..1.0 (every round); lambda_l1 1e-8..100 (log); lambda_l2 1e-8..100 (log); min_gain_to_split 0..1;
  scale_pos_weight 1..1,000 (log; spike weighting, user 2026-12-13).
  TRIAL SCORE = mean over the 10 months of average precision on SCORE (coin level). The winner = the highest trial score.
  A winner within 2% of either end of a range (in log terms for log ranges) is flagged EDGE; widening is the user's call.
AVERAGE PRECISION = mean, over the period's starts, of the hit rate of the alarms down to and including that start (rows ranked by score, ties in
  file order). Random alarms score the base rate.
REPORT for the winner, per month and averaged (the months that chose it, so not held out; the vault is the held-out test): average precision; worst month; spread (standard deviation over months); hit rate and catch rate at the
  top 0.05%, 0.1%, 0.2%, 0.5% and 1% of the month's rows; the same at market level (one score per window k = 1 - product(1 - p) over the coins
  with a label row at k; hit = any of them starts at k). BASELINES on the same months and rows: base rate; RULE = alarm on rows whose window j0 was
  flag5 (ratio_move_l0 >= 5 and ratio_total_l0 >= 5): its alarm count and hit rate, and the winner's hit rate at the same count; the market rule
  (mkt_flag5 > 0) the same way. The 10 best trials; the 25 inputs with the most gain in the final model.
FINAL MODEL: the winner's settings trained on every label row (k up to 2026-10-13 23:55), no early stopping. Tree count = the October period's
  best tree count x (all rows / that period's TRAIN rows), rounded.
PROGRESS (user 2026-12-13: "save progress for sure"; spot machines can be taken back): the study lives in <out_dir>/<tag>_study.db (Optuna SQLite).
  With STATE_S3 set, it is fetched from there at the start (fresh only if the key is missing: 404; any other failure after 4 tries
  stops the run with exit 3, so a saved study is never overwritten by a fresh one) and copied there after every finished trial. A relaunch continues:
  N_TRIALS is the total of COMPLETE trials wanted; only the missing ones run. A trial cut off by the machine stopping stays unfinished and is
  never counted or chosen. On a relaunch the TPE sampler is seeded 1 + the number of trials already in the study, so it does not replay
  the first run's random draws (seen in the resume test: seed 1 again repeated trial 0's settings); the trials already done still steer it.
  The winner's month scores are made by refitting its settings on the 10 periods after the search (the same code as a trial), so nothing has
  to survive in memory; the refit's mean AP is printed beside the stored one.
Writes <out_dir>/<tag>_trials.csv, <tag>_winner_month_scores.parquet (coin, t_utc, y, is_repeat, p for every scored month), <tag>_final_model.txt.
"""
import json, os, subprocess, sys, time
import numpy as np
import pandas as pd
import lightgbm as lgb
import optuna

FD, CF, OUT, TAG = sys.argv[1:5]
NT = int(os.environ.get("N_TRIALS", "150"))
STATE = os.environ.get("STATE_S3", "")
AWS = os.environ.get("AWSBIN", os.path.expanduser("~/.local/bin/aws"))
os.makedirs(OUT, exist_ok=True)
MONTHS = pd.period_range("2026-01", "2026-10", freq="M")
PCTS = [0.0005, 0.001, 0.002, 0.005, 0.01]
RANGES = {"learning_rate": (0.003, 0.1, True), "num_leaves": (4, 256, True), "max_depth": (3, 20, False), "min_data_in_leaf": (20, 50000, True),
          "feature_fraction": (0.1, 1.0, False), "bagging_fraction": (0.3, 1.0, False), "lambda_l1": (1e-8, 100.0, True),
          "lambda_l2": (1e-8, 100.0, True), "min_gain_to_split": (0.0, 1.0, False), "scale_pos_weight": (0.1, 100.0, True)}
INTS = {"num_leaves", "max_depth", "min_data_in_leaf"}
FIXED = dict(objective="binary", metric="average_precision", bagging_freq=1, seed=1, verbose=-1, num_threads=os.cpu_count(), feature_pre_filter=False,
             deterministic=True, force_col_wise=True)   # repeatable fits: the winner refit must equal its trial (resume test c: auto row/col choice differed)
t0 = time.time()
log = lambda s: print(f"[SP2S] {s}", flush=True)

coins = [c for c in open(CF).read().split() if c]
A = pd.concat([pd.read_parquet(os.path.join(FD, f"{c.lower()}_spike2_feat.parquet")) for c in coins], ignore_index=True)
A["coin"] = pd.Categorical(A.coin, categories=coins)
A = A.rename(columns={"t_utc": "k_utc"})
INP = [c for c in A.columns if c not in ("coin", "k_utc", "y", "is_repeat")]
A["coin_code"] = A.coin.cat.codes.astype(np.float32)
FEAT = ["coin_code"] + [c for c in INP if c != "coin"]
X = A[FEAT].to_numpy(np.float32)
Y = A.y.to_numpy(np.int8)
K = pd.DatetimeIndex(A.k_utc)
KM = K.to_period("M")
META = A[["coin", "k_utc", "y", "is_repeat", "ratio_move_l0", "ratio_total_l0", "mkt_flag5"]].copy()
FRESH = ~(META.is_repeat.values & (Y == 1))                                   # option a: repeat-start rows dropped from the FRESH score
del A
log(f"{TAG}: rows {len(Y):,}; inputs {len(FEAT)} (coin as category); lightgbm {lgb.__version__}; optuna {optuna.__version__}; trials {NT}; {time.time() - t0:.0f} s")

# ---- the 10 periods: datasets built once, reused by every trial
PER = []
for M in MONTHS:
    tr = np.flatnonzero(KM < M - 1); st = np.flatnonzero(KM == M - 1); sc = np.flatnonzero(KM == M)
    assert len(tr) > 0 and len(st) > 0 and len(sc) > 0, f"period {M}: empty set (train {len(tr)}, stop {len(st)}, score {len(sc)}): a coin set whose data starts too late"
    dtr = lgb.Dataset(X[tr], label=Y[tr], feature_name=FEAT, categorical_feature=["coin_code"], params={"feature_pre_filter": False}, free_raw_data=True).construct()   # raw copy freed: only the bins are kept
    dst = lgb.Dataset(X[st], label=Y[st], feature_name=FEAT, categorical_feature=["coin_code"], reference=dtr, free_raw_data=True).construct()
    PER.append({"M": M, "tr": tr, "st": st, "sc": sc, "dtr": dtr, "dst": dst})
    log(f"period {M}: train {len(tr):,} rows / {int(Y[tr].sum()):,} starts (to {K[tr].max()}); stop {M - 1} {len(st):,} / {int(Y[st].sum())}; "
        f"score {len(sc):,} / {int(Y[sc].sum())}; {time.time() - t0:.0f} s")


def ap(y, p):
    o = np.argsort(-p, kind="stable"); yy = y[o]
    n = yy.sum()
    return float((np.cumsum(yy)[yy == 1] / (np.flatnonzero(yy == 1) + 1)).mean()) if n else np.nan


def hits_at(y, p, n):
    o = np.argsort(-p, kind="stable")
    return int(y[o[:n]].sum())


def market(idx, p):
    g = pd.DataFrame({"k": META.k_utc.values[idx], "y": Y[idx], "lq": np.log1p(-np.clip(p, 0, 1 - 1e-12)),
                      "f": META.mkt_flag5.values[idx]}).groupby("k")
    return g.y.max().values, (1 - np.exp(g.lq.sum())).values, (g.f.first() > 0).values


def fit(params, P):
    b = lgb.train({**FIXED, **params}, P["dtr"], num_boost_round=20000, valid_sets=[P["dst"]], callbacks=[lgb.early_stopping(200, verbose=False)])
    p = b.predict(X[P["sc"]], num_iteration=b.best_iteration)
    return b, p


def suggest(tr):
    out = {}
    for k, (lo, hi, lg) in RANGES.items():
        out[k] = tr.suggest_int(k, lo, hi, log=lg) if k in INTS else tr.suggest_float(k, lo, hi, log=lg)
    return out


DB = os.path.join(OUT, f"{TAG}_study.db")


def save_state(study=None, trial=None):
    if not STATE:
        return
    r = subprocess.run([AWS, "s3", "cp", "--only-show-errors", DB, STATE], capture_output=True)
    if r.returncode:
        log(f"WARNING: progress copy to {STATE} failed: {r.stderr.decode()[:200].strip()}")


if STATE:                                      # fresh only when the key is missing (404); any other failure stops the run (checker 2026-12-13)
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
    aps, its = [], []
    for P in PER:
        b, p = fit(params, P)
        aps.append(ap(Y[P["sc"]], p)); its.append(b.best_iteration)
    s = float(np.mean(aps))
    tr.set_user_attr("ap_by_month", aps); tr.set_user_attr("trees_by_month", its)
    log(f"trial {tr.number}: mean AP {s:.5f} (worst month {min(aps):.5f}); trees {its}; {time.time() - t0:.0f} s")
    return s


optuna.logging.set_verbosity(optuna.logging.WARNING)
study = optuna.create_study(study_name=TAG, storage=f"sqlite:///{DB}", load_if_exists=True, direction="maximize")
study.sampler = optuna.samplers.TPESampler(seed=1 + len(study.trials))   # a relaunch must not replay the first run's random draws
done = sum(t.state == optuna.trial.TrialState.COMPLETE for t in study.trials)
log(f"study {TAG}: {done} complete trials already, {len(study.trials) - done} other (unfinished or failed, never counted); running {max(NT - done, 0)} more")
if NT - done > 0:
    study.optimize(objective, n_trials=NT - done, callbacks=[save_state])
save_state()

C = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
T = pd.DataFrame([{"trial": t.number, "mean_ap": t.value, "worst_month_ap": min(t.user_attrs["ap_by_month"]), **t.params,
                   "ap_by_month": json.dumps([round(a, 6) for a in t.user_attrs["ap_by_month"]]), "trees_by_month": json.dumps(t.user_attrs["trees_by_month"])}
                  for t in C])
T.to_csv(os.path.join(OUT, f"{TAG}_trials.csv"), index=False)
W = max(C, key=lambda t: (t.value, -t.number))
best = {"number": W.number, "score": W.value, "params": W.params}
log(f"\n===== SEARCH {TAG}: {len(T)} complete trials. Winner trial {best['number']}, mean AP {best['score']:.5f}")
for k, v in best["params"].items():
    lo, hi, lg = RANGES[k]
    f = (np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)) if lg and lo > 0 else (v - lo) / (hi - lo)
    log(f"  {k} = {v:.6g}  (range {lo:g} .. {hi:g}){'  EDGE' if f < 0.02 or f > 0.98 else ''}")
log("10 best trials:")
print(T.sort_values("mean_ap", ascending=False).head(10)[["trial", "mean_ap", "worst_month_ap"] + list(RANGES)].to_string(index=False), flush=True)

# ---- refit the winner on the 10 periods (same code as a trial) for its month scores
best["aps"], best["its"], best["preds"] = [], [], []
for P in PER:
    b, p = fit(best["params"], P)
    best["aps"].append(ap(Y[P["sc"]], p)); best["its"].append(b.best_iteration); best["preds"].append(p)
log(f"winner refit: mean AP {np.mean(best['aps']):.5f} (stored {best['score']:.5f}); trees {best['its']} (stored {W.user_attrs['trees_by_month']})")

# ---- winner, month by month, with baselines
rows, allp = [], []
for P, a, it, p0 in zip(PER, best["aps"], best["its"], best["preds"]):
  allp.append(pd.DataFrame({"coin": META.coin.values[P["sc"]].astype(str), "t_utc": META.k_utc.values[P["sc"]], "y": Y[P["sc"]],
                            "is_repeat": META.is_repeat.values[P["sc"]], "p": p0}))
  for SET in ("ALL", "FRESH"):
    keep = np.ones(len(P["sc"]), bool) if SET == "ALL" else FRESH[P["sc"]]
    sc = P["sc"][keep]; p = p0[keep]; y = Y[sc]; n = len(sc); S = int(y.sum())
    r = {"set": SET, "month": str(P["M"]), "rows": n, "starts": S, "base_rate": y.mean(), "ap": ap(y, p), "trees": it}
    for q in PCTS:
        na = max(1, int(round(q * n))); h = hits_at(y, p, na)
        r[f"hit_{q:.2%}"], r[f"catch_{q:.2%}"] = h / na, h / S if S else np.nan
    rule = ((META.ratio_move_l0.values[sc] >= 5) & (META.ratio_total_l0.values[sc] >= 5))
    nr = int(rule.sum())
    r["rule_alarms"], r["rule_hit"] = nr, y[rule].mean() if nr else np.nan
    r["model_hit_at_rule_count"] = hits_at(y, p, nr) / nr if nr else np.nan
    my, mp, mr = market(sc, p)
    r["mkt_windows"], r["mkt_starts"], r["mkt_base"], r["mkt_ap"] = len(my), int(my.sum()), my.mean(), ap(my, mp)
    for q in PCTS:
        na = max(1, int(round(q * len(my)))); h = hits_at(my, mp, na)
        r[f"mkt_hit_{q:.2%}"] = h / na
    nmr = int(mr.sum())
    r["mkt_rule_alarms"], r["mkt_rule_hit"] = nmr, my[mr].mean() if nmr else np.nan
    r["mkt_model_hit_at_rule_count"] = hits_at(my, mp, nmr) / nmr if nmr else np.nan
    rows.append(r)
R = pd.DataFrame(rows)
pd.concat(allp).to_parquet(os.path.join(OUT, f"{TAG}_winner_month_scores.parquet"), index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60)
log("NOTE: the winner was chosen on these same 10 months, so these scores are not held out; the vault is the held-out test.")
for SET in ("ALL", "FRESH"):
  RS = R[R.set == SET]
  log(f"WINNER BY MONTH, COIN LEVEL, {SET} starts:")
  print(RS[["month", "rows", "starts", "base_rate", "ap", "trees"] + [c for c in R if c.startswith(("hit_", "catch_"))] + ["rule_alarms", "rule_hit", "model_hit_at_rule_count"]].round(4).to_string(index=False))
  log(f"WINNER BY MONTH, MARKET LEVEL, {SET} starts:")
  print(RS[["month", "mkt_windows", "mkt_starts", "mkt_base", "mkt_ap"] + [c for c in R if c.startswith("mkt_hit_")] + ["mkt_rule_alarms", "mkt_rule_hit", "mkt_model_hit_at_rule_count"]].round(4).to_string(index=False))
  log(f"{SET} coin AP: mean {RS.ap.mean():.5f}, worst {RS.ap.min():.5f} ({RS.month[RS.ap.idxmin()]}), spread (sd) {RS.ap.std():.5f}; mean base rate {RS.base_rate.mean():.5f}")
  log(f"{SET} market AP: mean {RS.mkt_ap.mean():.5f}, worst {RS.mkt_ap.min():.5f}, spread (sd) {RS.mkt_ap.std():.5f}; mean market base rate {RS.mkt_base.mean():.5f}")

# ---- final model on every label row
last = PER[-1]
nt = int(round(best["its"][-1] * len(Y) / len(last["tr"])))
log(f"FINAL: trees = October period's {best['its'][-1]} x all rows {len(Y):,} / its train rows {len(last['tr']):,} = {nt}")
dall = lgb.Dataset(X, label=Y, feature_name=FEAT, categorical_feature=["coin_code"], params={"feature_pre_filter": False})
fb = lgb.train({**FIXED, **best["params"], "metric": "None"}, dall, num_boost_round=max(nt, 1))
fb.save_model(os.path.join(OUT, f"{TAG}_final_model.txt"))
g = pd.Series(fb.feature_importance("gain"), index=fb.feature_name()).sort_values(ascending=False)
log("TOP 25 INPUTS BY GAIN, FINAL MODEL (share of total gain):")
print((g / g.sum()).head(25).round(4).to_string(), flush=True)
log(f"done {TAG}; {time.time() - t0:.0f} s")
