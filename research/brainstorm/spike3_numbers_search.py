"""SPIKE3 search (full1) NUMBERS.md section, printed from the logs (no number typed).

    python3 -I research/brainstorm/spike3_numbers_search.py > research/brainstorm/logs/spike3/spike3_search_numbers_section.md

Reads logs/spike3/full1_aws/<instance>/ (run log and stage_logs/spike3/search_full1.log of each machine that ran full1: four machines,
three taken back by AWS (spot), the last one finished the 50 tries, the report and the final model) and logs/spike3/full1_aws/full1_trials.csv
(the study's complete trials, a LOCAL copy of s3 brainstorm/spike3/search_full1/full1_trials.csv: not committed, CSV outputs stay out of the
public repo), and logs/spike3/leadcheck_all26_i-0da01aad9cf5985df.log (the most complete SPIKE3 lead-check run, s3 brainstorm/spike3/run_logs_s2/)
with MIN_T_ROWS read from spike2_leadcheck.py.
"""
import json, os, re
import pandas as pd

L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "spike3")
F = os.path.join(L, "full1_aws")
MACH = ["i-0cc284233cbd7cfda", "i-016f5ce71df556ef6", "i-021a073eef91da267", "i-0c1ea932869a1946c"]
LAST = MACH[-1]
rd = lambda *p: open(os.path.join(*p)).read()
TR = re.compile(r"\[SP3S\] trial (\d+): score ([0-9.]+) \(worst month ([0-9.]+)\); s ([0-9.]+); trees \[([^\]]*)\]; (\d+) s")

print("## [SPIKE3-SEARCH] full1: tree-setting search over 10 monthly periods, winner report, final model\n")
print("Design: research/brainstorm/SPIKE3_DESIGN.md. Code: spike3_search.py, spike3_search_run.sh, aws_spike3s3_userdata.sh. "
      "Inputs: the SPIKE3 step-2 join (brainstorm/spike3/feat/) and labels (brainstorm/spike3/labels/). "
      "Printed by research/brainstorm/spike3_numbers_search.py.")
print("Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike3/search_full1/ (full1_trials.csv, full1_winner_month_scores.parquet, "
      "full1_final_model.txt, state/full1_study.db).")
print("Each score month M is predicted by a model trained on months before M-1 and stopped early on M-1 (walk-forward). The winner was "
      "chosen on the same 10 months it is scored on, so the winner's scores are not held out. CORRECTION (planner 2026-12-17): SPIKE3 has "
      "NO vault; the log's line \"the vault is the held-out test\" is inherited wording and wrong. The new-data backtest "
      "(2026-10-14 onward) is the first held-out test.")
LC = rd(L, "leadcheck_all26_i-0da01aad9cf5985df.log")
lt = re.findall(r"^\[LC\] T (\S+ \S+) .*?t == T row compared (\d+), cells off (\d+); rows t < T compared (\d+), cells off (\d+)", LC, re.M)
mint = re.search(r'MIN_T_ROWS", "(\d+)"', rd(os.path.dirname(os.path.abspath(__file__)), "spike2_leadcheck.py")).group(1)
print(f"The future-peek (lead) check was STOPPED by the user on 2026-12-17, not passed. Most complete run (leadcheck_all26_i-0da01aad9cf5985df.log): "
      f"{sum(int(x[1]) for x in lt):,} t == T rows checked over {len(set(x[0] for x in lt))} cut times, cells off {sum(int(x[2]) + int(x[4]) for x in lt)} "
      f"(t == T and t < T rows); pass mark MIN_T_ROWS = {int(mint):,} (spike2_leadcheck.py).\n")
print("```")
print("TRIES BY MACHINE (search_full1.log of each)")
seen = {}
for i in MACH:
    t = TR.findall(rd(F, i, "stage_logs", "spike3", "search_full1.log"))
    for n, a, w, s, tr, sec in t:
        seen[int(n)] = float(a)
    print(f"{i}: {len(t)} tries complete (trials {t[0][0]}..{t[-1][0]})" if t else f"{i}: 0 tries complete")
T = pd.read_csv(os.path.join(F, "full1_trials.csv")).sort_values("trial")
off = sum(abs(seen[n] - a) > 5e-6 for n, a in zip(T.trial, T.score) if n in seen)
print(f"full1_trials.csv: {len(T)} complete tries; in the machine logs {sum(n in seen for n in T.trial)}; score off by > 5e-6: {off}")
print("best score so far, at try n: " + ", ".join(f"{n} -> {a:.5f}" for n, a in zip(T.trial, T.score.cummax())
                                                  if n in (0, 9, 19, 29, 39, 49) or n == T.trial.max()))
trees = T.trees_by_month.map(json.loads)
low = trees.map(lambda v: sum(x <= 5 for x in v))
print(f"EARLY-STOP ISSUE: tries with at least one month stopped at <= 5 trees: {(low > 0).sum()} of {len(T)}; "
      f"months stopped at <= 5 trees: {low.sum()} of {10 * len(T)}")
w = T.loc[T.score.idxmax()]
wt = json.loads(w.trees_by_month)
print(f"winner trial {int(w.trial)}: trees by month min {min(wt)}, max {max(wt)}; months at <= 5 trees {sum(x <= 5 for x in wt)}")
print()
rep = rd(F, LAST, "stage_logs", "spike3", "search_full1.log")
run = rd(F, LAST, "spike3s3-run.log")
print(f"LAST MACHINE {LAST} (finished the tries, the report and the final model)")
for l in run.splitlines():
    if l.startswith("[SP3-AWS] sha256 ") or l.startswith("[SP3-AWS] numpy/") or l.startswith("[SP3-AWS] payload sha256") \
            or l.startswith("[SP3F] search exit") or l.startswith("[SP3-AWS] finalize"):
        print(l)
keep = False
for l in rep.splitlines():
    if "UserWarning" in l or "_log_warning" in l or not l.strip():
        continue
    if l.startswith("[SP3S] study full1:") or l.startswith("[SP3S] full1: rows"):
        print(l)
    if "===== SEARCH" in l:
        keep = True
    if l.startswith("\tCommand being timed"):
        keep = False
    if keep:
        print(l)
m = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", rep)
e = re.findall(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): (\S+)", rep)
print(f"last machine peak memory {int(m[-1]) / 1e6:.1f} GB; wall time {e[-1]}" if m and e else "peak memory / wall time: not in log")
print("```")
