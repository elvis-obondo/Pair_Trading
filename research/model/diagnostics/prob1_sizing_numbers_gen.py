"""HL-PROB1 sizing: prints the NUMBERS.md section [HL-PROB1-SIZING] and the cost projection. Reads research/model/logs/prob1/: prob1_sizing.json and prob1_sizing.log (written by prob1_sizing.py on the instance), the instance
run log (prob1-run.log), spot_prices.txt (raw output of `aws ec2 describe-spot-price-history`, columns: type, zone, price, time). Nothing is typed here except the projection RULES below, which the section prints.
Usage: python prob1_sizing_numbers_gen.py > section.md

PROJECTION RULES (stated before any result):
  seconds per tree at a period = measured mean seconds per tree x (the period's rows / the measured rows)         (A: histogram cost is linear in rows)
  train fit, period p, setting s, T trees  = T x s_A(s) x n_train(p) / a_rows;  all 4 settings are fitted        (A: the validation evaluation scales with the same rows)
  refit, period p, T_r trees = T_r x s_B(slowest setting) x n_refit(p) / b_rows                            (the chosen setting is not known in advance; the slowest bounds it)
  scenarios (trees per train fit T; refit trees): T = 400 (refit 200), T = 1,000 (refit 800), T = 2,000 = the cap (refit 2,000). Early stopping stops 200 trees after the best iteration, so T = best + 200 (or 2,000).
  Dataset construction per period = the measured build time x rows: the train + validation Datasets (built once, used by all 4 settings) = a_dataset_s x (n_train + n_val) / (a_rows + a_val_rows); the refit Dataset = b_dataset_s x n_refit / b_rows.
  C1 per period = the measured full C1 pass on the refit rows x (n_train(p) + n_refit(p)) / b_rows         (one path to pick the penalty on train rows, one for the refit; upper bound)
  1 machine: all fits in series + one matrix build. 2 machines: the six periods split into two sets with the smallest larger set (all 2^6 splits tried); each machine builds the matrix; wall = the larger machine.
  Cost = machine-hours x spot price; the price is the mean and the maximum of the 7-day price history in spot_prices.txt for the measured instance type IN THE ZONE OF THE LAUNCH SUBNET (subnet-02bca146fcb943179 = ap-northeast-1d). Disk and data-transfer cost are not in it (S3 in the same region).
"""
import hashlib
import itertools
import json
import os

H = os.path.dirname(os.path.abspath(__file__))
import sys
L = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "..", "logs", "prob1")   # an argument is for the laptop dry run only
J = json.load(open(os.path.join(L, "prob1_sizing.json")))
INSTANCE_TYPE = "r7i.8xlarge"
ZONE = "ap-northeast-1d"      # the zone of the launch subnet (aws ec2 describe-subnets: subnet-02bca146fcb943179)
SCEN = [(400, 200), (1000, 800), (2000, 2000)]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def rd(p):
    return open(p).read().splitlines()


prices = [float(l.split()[2]) for l in rd(os.path.join(L, "spot_prices.txt")) if l.split() and l.split()[0] == INSTANCE_TYPE and l.split()[1] == ZONE]
p_mean, p_max = sum(prices) / len(prices), max(prices)
PA = {(r["num_leaves"], r["min_data_in_leaf"]): r for r in J["phase_a"]}
PB = {(r["num_leaves"], r["min_data_in_leaf"]): r for r in J["phase_b"]}
slow = max(PB, key=lambda k: PB[k]["s_per_tree_mean"])
per = J["periods"]
over_s = J["matrix_seconds"]


def period_hours(p, T, Tr):
    fits = sum(T * PA[s]["s_per_tree_mean"] * p["n_train"] / J["a_rows"] for s in PA)
    refit = Tr * PB[slow]["s_per_tree_mean"] * p["n_refit"] / J["b_rows"]
    c1 = J["c1"]["total_s"] * (p["n_train"] + p["n_refit"]) / J["b_rows"] if not J["c1"].get("failed") else float("nan")
    ds = J["a_dataset_s"] * (p["n_train"] + p["n_val"]) / (J["a_rows"] + J["a_val_rows"]) + J["b_dataset_s"] * p["n_refit"] / J["b_rows"]
    return fits / 3600, refit / 3600, c1 / 3600, ds / 3600


print(f"## [HL-PROB1-SIZING] HL-PROB1 sizing on the largest fold (P6), full data, no sampling ({INSTANCE_TYPE}, {J['threads']} threads); no score was read\n")
print("Scripts: research/model/prob1_matrix.py, research/model/diagnostics/prob1_sizing.py, prob1_sizing_numbers_gen.py (this section), launch files research/model/aws_prob1_sizing_userdata.sh and aws_prob1_sizing_launch_cmd.txt. "
      "Logs: research/model/logs/prob1/ (prob1_sizing.log, prob1_sizing.json, prob1-run.log, spot_prices.txt).\n")
print("```")
print("[PROB1-SIZING-GEN] 1. INPUT COUNT AT EACH STEP (verbatim from prob1_sizing.log)")
for l in rd(os.path.join(L, "prob1_sizing.log")):
    if l.startswith("[PROB1-MATRIX]") and "near-copy dropped" not in l:
        print(l)
print(f"[PROB1-SIZING-GEN]   near-copy pairs dropped: {J['n_near_copy_dropped']} (each listed in prob1_sizing.log as 'near-copy dropped X (kept Y, rho)')")
print("\n[PROB1-SIZING-GEN] 2. FOLD ROWS (all six periods; from the JSON)")
for p in per:
    print(f"  {p['name']}: S {p['S']}  train {p['n_train']:,}  validation {p['n_val']:,}  refit {p['n_refit']:,}  test {p['n_test']:,}  gap-excluded {p['n_train_gap'] + p['n_val_gap']:,} "
          f"(train->validation {p['n_train_gap']:,}, validation->test {p['n_val_gap']:,})")
print(f"  measured fold P6: train {J['a_rows']:,} rows, validation {J['a_val_rows']:,}, refit {J['b_rows']:,}; {J['n_features']} features after every drop; matrix {J['matrix_gb']:.1f} GB float32")
print("\n[PROB1-SIZING-GEN] 3. MEMORY (peak resident set of the whole process; the matrix stays resident in every phase)")
pk = {"matrix build": J["matrix_peak_gb"], "phase A Datasets": J["a_dataset_peak_gb"], "phase B Dataset": J["b_dataset_peak_gb"], "C1": J["c1"].get("peak_gb", 0.0)}
for r in J["phase_a"] + J["phase_b"]:
    pk[r["tag"]] = r["peak_gb"]
print(f"  bin_construct_sample_cnt = fit rows: phase A {J['a_bin_sample_cnt']:,}, phase B {J['b_bin_sample_cnt']:,} (planner ruling 2026-12-10)")
for k, v in pk.items():
    print(f"  {k:<40} {v:7.1f} GB")
peak = max(pk.values())
print(f"  PEAK {peak:.1f} GB (the machine needs at least this; a 25% margin is {peak * 1.25:.0f} GB)")
print("\n[PROB1-SIZING-GEN] 4. SECONDS PER TREE (measured)")
for r in J["phase_a"]:
    print(f"  {r['tag']:<36} trees {r['trees']}  median {r['s_per_tree_median']:.2f}  mean {r['s_per_tree_mean']:.2f}  max {r['s_per_tree_max']:.2f} s  leaves per tree {r['leaves_mean']:.1f} (min {r['leaves_min']})  first tree incl. setup {r['first_tree_s']:.1f} s")
for r in J["phase_b"]:
    print(f"  {r['tag']:<36} trees {r['trees']}  median {r['s_per_tree_median']:.2f}  mean {r['s_per_tree_mean']:.2f}  max {r['s_per_tree_max']:.2f} s  leaves per tree {r['leaves_mean']:.1f} (min {r['leaves_min']})")
print(f"  Datasets: phase A {J['a_dataset_s']:.0f} s, phase B {J['b_dataset_s']:.0f} s; matrix build {J['matrix_seconds']:.0f} s")
print(f"  LightGBM threading choice (first line of each setting): {PA[(63, 1000)]['mode_lines'][:1]}")
if J["c1"].get("failed"):
    print(f"  C1 FAILED in the sizing run ({J['c1']['failed']}): the projection has NO C1 cost")
else:
    print(f"  C1 on the refit rows: prep {J['c1']['prep_s']:.0f} s, Gram {J['c1']['gram_s']:.0f} s, {J['c1']['n_penalties']}-penalty path {J['c1']['path_s']:.0f} s, total {J['c1']['total_s']:.0f} s")
print(f"\n[PROB1-SIZING-GEN] 5. PROJECTION (rules in this script's docstring; {INSTANCE_TYPE} spot price in zone {ZONE}, the launch subnet's zone: mean {p_mean:.3f}, max {p_max:.3f} USD/h over {len(prices)} price points)")
print(f"  refit setting used for the bound: {slow} (the slowest measured in phase B)")
for T, Tr in SCEN:
    rows = [period_hours(p, T, Tr) for p in per]
    tot = [r[0] + r[1] + r[3] + (0.0 if r[2] != r[2] else r[2]) for r in rows]   # a failed C1 counts 0 here and is flagged in section 4
    h1 = sum(tot) + over_s / 3600
    best = None
    for mask in itertools.product((0, 1), repeat=len(per)):
        a = sum(t for t, m in zip(tot, mask) if m == 0)
        b = sum(t for t, m in zip(tot, mask) if m == 1)
        if best is None or max(a, b) < best[0]:
            best = (max(a, b), a, b, mask)
    h2_wall = best[0] + over_s / 3600
    h2_mach = best[1] + best[2] + 2 * over_s / 3600
    print(f"  SCENARIO train fit {T:,} trees x 4 settings per period, refit {Tr:,} trees:")
    print("    per period hours (4 train fits | refit | C1 | Dataset builds): " + "; ".join(f"{p['name']} {r[0]:.1f} | {r[1]:.1f} | {r[2]:.2f} | {r[3]:.2f}" for p, r in zip(per, rows)))
    print(f"    1 machine : {h1:7.2f} h wall = {h1 / 24:.2f} days; cost {h1 * p_mean:7.2f} USD at the mean price, {h1 * p_max:7.2f} USD at the max")
    print(f"    2 machines: {h2_wall:7.2f} h wall = {h2_wall / 24:.2f} days; machine-hours {h2_mach:.2f}; cost {h2_mach * p_mean:7.2f} USD at the mean price, {h2_mach * p_max:7.2f} USD at the max (periods {[p['name'] for p, m in zip(per, best[3]) if m == 0]} | {[p['name'] for p, m in zip(per, best[3]) if m == 1]})")
print("\n[PROB1-SIZING-GEN] 6. INSTANCE RUN LOG (verbatim lines of prob1-run.log)")
keys = ["[PROB1-AWS] payload sha256", "[PROB1-AWS] sha256 ", "[PROB1-AWS] python/numpy", "[PROB1-AWS] cpus:", "inputs pulled", "[PROB1-PREFLIGHT]", "[PROB1T] ALL PASS", "[PROB1T] FAIL", "sizing exit", "[PROB1-SIZE] vault_loader", "finalize"]
for l in rd(os.path.join(L, "prob1-run.log")):
    if any(k in l for k in keys):
        print(l)
print("```\n")
print("File sha256 (first 12): " + ", ".join(f"{n} {sha(os.path.join(L, n))}" for n in ("prob1_sizing.json", "prob1_sizing.log", "prob1-run.log", "spot_prices.txt")) + "\n")
