"""HL-PROB1 v2 sizing: prints the NUMBERS.md section [HL-PROB1-V2-SIZING]: the blank share by month of every input, the timings, the projection and the memory. Every figure is read from a log or a JSON; the only typed things are the projection RULES below.
Usage: python diagnostics/prob1_v2_sizing_numbers_gen.py [V2_DIR] > section.md     (default V2_DIR = research/model/logs/prob1/v2sizing; an argument is for the laptop dry run only)
Inputs: V2_DIR/prob1_v2_sizing.json and .log (prob1_v2_sizing.py, on the instance), V2_DIR/run_logs/*/prob1-v2sizing-run.log; the full run's logs/prob1/full1/out/prob1_fit.log (per-period refit and C1 seconds) and run log;
logs/prob1/prob1_sizing.json (the full run's sizing: memory of the largest fold, C1 memory); logs/prob1/spot_prices.txt; V2_DIR/nan_share_by_month.csv.

PROJECTION RULES (stated before any result; the brief's numbers: 5 targets x 60 trials, 10 startup trials, no pruning before 200 trees, early stopping patience 200, score every 10 trees):
  s_tree(target) = the mean over the five timed settings of the measured mean seconds per tree (the TPE draws settings log-uniformly across the ranges; the five timed settings span them); the fastest and the slowest setting give the range.
  trial, T trees, not pruned = build + T x s_tree + (T / 10) x s_score + s_se         trial pruned at 200 trees = build + 200 x s_tree + 20 x s_score + s_se      (the brief reports the standard error for every trial, pruned or not)
  build = the mean over the three max_bin values of the measured train + validation Dataset seconds (CONSERVATIVE: a Dataset per trial). REUSE variant: the three Datasets built once per target (labels set with set_label / set_group), build = 0 per trial.
  per target: 10 startup trials never pruned; of the other 50, a share p is pruned at 200 trees (p = 0, 25, 50, 75 %). T (mean trees run by an unpruned trial) = 400, 1,000, 3,000 (400 = best 200 + patience 200; 3,000 = the cap).
  per machine: setup (instance start to the first python line of the full run, measured there) + the matrix build + the target set-up + the work of its targets. 2 machines: the five targets split into two sets so that the larger set is smallest (all 2^5 splits tried); never split within a target.
  cost = machine-hours x the 7-day spot price of r7i.8xlarge in ap-northeast-1d (mean and maximum of spot_prices.txt). Not in it: disk, data transfer (S3 in the same region).
  CONFIRM (brief section 7), for the chosen setting and for the default, each: a fit on the confirm fit rows with early stopping on the validation rows (T trees, evaluated every 10) + the refit at (T - 200) trees on the refit rows (T = 400 -> 200, 1,000 -> 800, 3,000 -> 3,000 as the cap);
    seconds per tree scale with the rows (s_tree x rows / the search train rows; histogram cost linear in rows); Dataset seconds scale with the rows; C1 once (the full run's measured C1 seconds summed over the six periods, divided by the six refit-row totals, times the confirm refit rows); C3 and the scoring are negligible.
  WALK-FORWARD (brief section 9): per period: one early-stopped fit (T trees, evaluated every 10, validation rows) on the period's train rows + the refit at the scenario's refit trees on the period's refit rows + the two Dataset builds + C1 with the FULL RUN's measured C1 seconds for that period
    (the new C1 penalty rule adds ten score evaluations per period: counted). s_tree uses the mean of the target means (the chosen target is not known: the range is the fastest and the slowest of all 25 timed fits).
"""
import glob
import itertools
import json
import math
import os
import re
import sys

H = os.path.dirname(os.path.abspath(__file__))
V2 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "..", "logs", "prob1", "v2sizing")
L = os.path.join(H, "..", "logs", "prob1")
FULL = os.path.join(L, "full1")
J = json.load(open(os.path.join(V2, "prob1_v2_sizing.json")))
JF = json.load(open(os.path.join(L, "prob1_sizing.json")))
T_SCEN = [(400, 200), (1000, 800), (3000, 3000)]
SHARES = [0.0, 0.25, 0.5, 0.75]
TARGETS = ["a", "b", "c", "d", "e"]
NAMES = {"a": "a clipped y", "b": "b sigma-scaled", "c": "c lambdarank", "d": "d within-bar rank", "e": "e y > 0 (log-loss)"}


def rd(p):
    return open(p).read().splitlines()


prices = [float(l.split()[2]) for l in rd(os.path.join(L, "spot_prices.txt")) if l.split() and l.split()[0] == "r7i.8xlarge" and l.split()[1] == "ap-northeast-1d"]
p_mean, p_max = sum(prices) / len(prices), max(prices)
fit = rd(os.path.join(FULL, "out", "prob1_fit.log"))
c1_s = {int(m.group(1)): float(m.group(2)) for l in fit for m in [re.search(r"\] P(\d) C1: .*; (\d+) s$", l)] if m}
runlog = rd(glob.glob(os.path.join(FULL, "run_logs", "*", "prob1-full-run.log"))[0])
import datetime as dt
def ts_of(l):
    m = re.search(r"(\w{3} \w{3} +\d+ \d\d:\d\d:\d\d UTC \d{4})\s*$", l)
    return dt.datetime.strptime(re.sub(r" +", " ", m.group(1)), "%a %b %d %H:%M:%S UTC %Y")
t_start = ts_of([l for l in runlog if "instance id" in l][0])
t_fit = ts_of([l for l in runlog if "start fit" in l][0])
SETUP_S = (t_fit - t_start).total_seconds()
W = J["windows"]
fits = J["fits"]
n_tr, n_va = W["search_train"], W["search_val"]
s_eval, s_se = J["score_eval_median_s"], J["se_s"]
mean_tree = {t: sum(f["s_per_tree_mean"] for f in fits if f["target"] == t) / len([f for f in fits if f["target"] == t]) for t in TARGETS}
lo_tree = {t: min(f["s_per_tree_mean"] for f in fits if f["target"] == t) for t in TARGETS}
hi_tree = {t: max(f["s_per_tree_mean"] for f in fits if f["target"] == t) for t in TARGETS}
all_mean = sum(mean_tree.values()) / len(TARGETS)
all_lo, all_hi = min(f["s_per_tree_mean"] for f in fits), max(f["s_per_tree_mean"] for f in fits)
build = sum(v["train_s"] + v["val_s"] for v in J["dataset_build"].values()) / len(J["dataset_build"])
build_per_row = build / (n_tr + n_va)
setup_t = sum(J["target_setup_s"].values())
base = SETUP_S + J["matrix_seconds"] + sum(v["train_s"] + v["val_s"] for v in J["dataset_build"].values()) + setup_t   # one machine's fixed part (the three Datasets are built once for the timing; the search builds its own)


def trial_s(t, T, build_s):
    return build_s + T * mean_tree[t] + math.ceil(T / 10) * s_eval + s_se


def pruned_s(t, build_s):
    return build_s + 200 * mean_tree[t] + 20 * s_eval + s_se


def target_s(t, T, p, build_s):
    return 10 * trial_s(t, T, build_s) + 50 * (p * pruned_s(t, build_s) + (1 - p) * trial_s(t, T, build_s))


def machines(vals):
    """vals: {target: seconds}; returns (one machine seconds, two machines wall seconds, the split)."""
    one = sum(vals.values())
    best = None
    for r in range(1, len(TARGETS)):
        for sub in itertools.combinations(TARGETS, r):
            a = sum(vals[t] for t in sub)
            b = one - a
            if best is None or max(a, b) < best[0]:
                best = (max(a, b), sub)
    return one, best[0], best[1]


def cost(h):
    return h * p_mean, h * p_max


def confirm_s(T, Tr, st):
    """the confirm stage on one machine: two tree fits (chosen and default) + refits + C1, with the mean seconds per tree st."""
    rows_fit, rows_val, rows_refit = W["confirm_fit"], W["confirm_val"], W["confirm_refit"]
    fit_s = (T * st + math.ceil(T / 10) * s_eval * rows_val / n_va) * rows_fit / n_tr + build_per_row * (rows_fit + rows_val)
    refit_s = Tr * st * rows_refit / n_tr + build_per_row * rows_refit
    c1 = sum(c1_s.values()) / sum(f["n_refit"] for f in W["folds"]) * rows_refit
    return 2 * (fit_s + refit_s) + c1


def wf_s(T, Tr, st):
    tot = 0.0
    for f in W["folds"]:
        k = int(f["name"][1:])
        fit_s = (T * st + math.ceil(T / 10) * s_eval * f["n_val"] / n_va) * f["n_train"] / n_tr + build_per_row * (f["n_train"] + f["n_val"])
        refit_s = Tr * st * f["n_refit"] / n_tr + build_per_row * f["n_refit"]
        tot += fit_s + refit_s + c1_s[k] + 10 * s_eval * f["n_val"] / n_va
    return tot


print("## [HL-PROB1-V2-SIZING] HL-PROB1 v2 sizing: blank share by month of every input, time per trial, projection of the search, confirm and walk-forward, memory; no score was read, no rule chosen, no search run\n")
print("Scripts: research/model/diagnostics/prob1_v2_sizing.py (the instance run), prob1_v2_sizing_numbers_gen.py (this section); launch files research/model/aws_prob1_v2_sizing_userdata.sh and aws_prob1_v2_sizing_launch_cmd.txt. "
      "Logs: research/model/logs/prob1/v2sizing/ (prob1_v2_sizing.log, prob1_v2_sizing.json, run_logs/). Full-run logs used: logs/prob1/full1/out/prob1_fit.log, run_logs, logs/prob1/prob1_sizing.json, logs/prob1/spot_prices.txt.\n")
print("```")
print("[V2-GEN] 1. BLANK (NaN) SHARE BY MONTH, EVERY INPUT (receipt only: the brief has no regime rule; nothing is chosen from this)")
for l in rd(os.path.join(V2, "prob1_v2_sizing.log")):
    if "] 2. " in l:
        print(l)
nz = [l.rstrip("\n").split(",") for l in rd(os.path.join(V2, "nan_share_by_month.csv"))]
mons, rows_m = nz[0][1:], [int(v) for v in nz[1][1:]]
tab = {r[0]: [float(v) for v in r[1:]] for r in nz[2:]}
print("[V2-GEN] rows per month: " + "; ".join(f"{m} {n:,}" for m, n in zip(mons, rows_m)))
print(f"[V2-GEN] full table (every input x month, share of rows blank): research/model/logs/prob1/v2sizing/nan_share_by_month.csv ({len(tab)} inputs)")
print(f"[V2-GEN] inputs with no blank in any month: {sum(1 for v in tab.values() if max(v) == 0)} of {len(tab)}; inputs with a blank share > 0 in some month: {sum(1 for v in tab.values() if max(v) > 0)}")
print("[V2-GEN] FLAG RULE (report only, stated here before the numbers; the builder drops nothing): an input is flagged when max over months of its blank share minus min over months >= 0.50 ('jumps between eras'); a second list gives >= 0.10 and < 0.50.")
for lab, lo_, hi_ in (("FLAGGED >= 0.50", 0.50, 9.0), ("watch 0.10 .. 0.50", 0.10, 0.50)):
    fl = sorted(((max(v) - min(v), k) for k, v in tab.items() if lo_ <= max(v) - min(v) < hi_), reverse=True)
    print(f"[V2-GEN] {lab}: {len(fl)} inputs")
    for d, k in fl[:60]:
        v = tab[k]
        print(f"[V2-GEN]   {k}: jump {d:.3f}; share by month " + " ".join(f"{m}:{x:.2f}" for m, x in zip(mons, v)))
    if len(fl) > 60:
        print(f"[V2-GEN]   ... {len(fl) - 60} more in the csv")
print()
print("[V2-GEN] 2. ROW COUNTS OF THE WINDOWS (verbatim)")
for l in rd(os.path.join(V2, "prob1_v2_sizing.log")):
    if "] 3. " in l or "] 1. MATRIX" in l or "] 4. " in l:
        print(l)
print()
print("[V2-GEN] 3. TIME PER TREE (mean after the warm-up, validation Dataset attached; five settings spanning the ranges) AND THE SCORE")
for l in rd(os.path.join(V2, "prob1_v2_sizing.log")):
    if "] 5. DATASETS" in l or "] 6. TIMING" in l or "] 7. SECTION 5" in l:
        print(l)
print()
print("[V2-GEN] per target: mean over the five settings / fastest / slowest, seconds per tree: " + "; ".join(f"{NAMES[t]} {mean_tree[t]:.3f} / {lo_tree[t]:.3f} / {hi_tree[t]:.3f}" for t in TARGETS))
print(f"[V2-GEN] Dataset build per trial (mean of the three max_bin values, train + validation): {build:.1f} s; score evaluation {s_eval:.2f} s; weekly standard error {s_se:.3f} s; target set-up total {setup_t:.2f} s; machine setup before the first python line (measured in the full run) {SETUP_S:.0f} s; matrix build {J['matrix_seconds']:.0f} s")
print()
print(f"[V2-GEN] 4. PROJECTION OF THE SEARCH: 300 trials = 5 targets x 60, 10 startup trials per target never pruned; spot r7i.8xlarge ap-northeast-1d mean {p_mean:.4f} / maximum {p_max:.4f} USD/h")
for variant, b in (("a Dataset BUILT FOR EVERY TRIAL (conservative)", build), ("Datasets REUSED across trials (set_label / set_group)", 0.0)):
    print(f"[V2-GEN] --- {variant}")
    for T, _Tr in T_SCEN:
        for p in SHARES:
            vals = {t: target_s(t, T, p, b) for t in TARGETS}
            one, two, split = machines(vals)
            h1 = (base + one) / 3600
            h2 = (base + two) / 3600
            print(f"[V2-GEN] mean trees per unpruned trial {T:,}, pruned share {p:.0%}: 1 machine {h1:.2f} h, {cost(h1)[0]:.2f} - {cost(h1)[1]:.2f} USD; 2 machines (split {'/'.join(split)} | rest) wall {h2:.2f} h, total machine-hours {2 * base / 3600 + one / 3600:.2f}, "
                  f"{cost(2 * base / 3600 + one / 3600)[0]:.2f} - {cost(2 * base / 3600 + one / 3600)[1]:.2f} USD")
    print("[V2-GEN] no pruning at 3,000 trees per trial for every trial, per target hours: " + ", ".join(f"{t} {(60 * trial_s(t, 3000, b)) / 3600:.2f}" for t in TARGETS))
print()
print("[V2-GEN] 5. CONFIRM (two tree fits with early stopping, two refits, C1) AND WALK-FORWARD (six periods, tree-count fit + refit, C1 from the full run's measured seconds), one machine")
print("[V2-GEN] full run's measured C1 seconds per period: " + ", ".join(f"P{k} {v:.0f}" for k, v in sorted(c1_s.items())) + f"; sum {sum(c1_s.values()):.0f} s")
for T, Tr in T_SCEN:
    for lab, st in (("mean s/tree", all_mean), ("fastest timed fit", all_lo), ("slowest timed fit", all_hi)):
        c, w = confirm_s(T, Tr, st), wf_s(T, Tr, st)
        print(f"[V2-GEN] T {T:,} (refit {Tr:,} trees), {lab} {st:.3f} s/tree: confirm {c / 3600:.2f} h, walk-forward {w / 3600:.2f} h, together {(c + w) / 3600:.2f} h = {cost((c + w) / 3600)[0]:.2f} - {cost((c + w) / 3600)[1]:.2f} USD (before the machine setup and matrix build, {(SETUP_S + J['matrix_seconds']) / 3600:.2f} h)")
print()
print("[V2-GEN] 6. WHOLE PIPELINE (search + confirm + walk-forward), search with pruned share 50% and a Dataset built per trial; T the same for the three stages; 1 machine and 2 machines (the second machine takes half the search; confirm and walk-forward on one machine)")
for T, Tr in T_SCEN:
    vals = {t: target_s(t, T, 0.5, build) for t in TARGETS}
    one, two, split = machines(vals)
    cw = confirm_s(T, Tr, all_mean) + wf_s(T, Tr, all_mean)
    h1 = (base + one + cw) / 3600
    h2 = (base + two + cw) / 3600
    mh2 = (2 * base + one + cw) / 3600
    print(f"[V2-GEN] T {T:,}: 1 machine {h1:.2f} h, {cost(h1)[0]:.2f} - {cost(h1)[1]:.2f} USD; 2 machines wall {h2:.2f} h, machine-hours {mh2:.2f}, {cost(mh2)[0]:.2f} - {cost(mh2)[1]:.2f} USD")
print()
print("[V2-GEN] 7. MEMORY (GB, peak resident)")
print(f"[V2-GEN] matrix build peak {J['matrix_peak_gb']:.1f}; matrix {J['matrix_gb']:.1f}; search-window Datasets: " + "; ".join(f"max_bin {k} peak {v['peak_gb']:.1f}" for k, v in J["dataset_build"].items()) + f"; the largest peak of the 25 timing fits {max(f['peak_gb'] for f in fits):.1f}; the peak of the last timing fit {J['peak_gb_end']:.1f} (each phase's peak counter is reset before it and read after it)")
print(f"[V2-GEN] largest walk-forward fold (P6, from the FULL RUN's sizing, same code and rows): train + validation Datasets peak {JF['a_dataset_peak_gb']:.1f}; refit Dataset peak {JF['b_dataset_peak_gb']:.1f}; C1 peak {JF['c1']['peak_gb']:.1f}; matrix build peak {JF['matrix_peak_gb']:.1f}")
print("```")
