"""SPIKE2 search (full1) NUMBERS.md section, printed from the logs (no number typed).

    python3 -I research/brainstorm/spike2_numbers_search.py > research/brainstorm/logs/spike2/spike2_search_numbers_section.md

Reads logs/spike2/full1_aws/<instance>/ (run log and stage_logs/spike2/search_full1.log of each machine that ran full1: three search machines,
two of them taken back by AWS, the last stopped by the user at 63 complete tries; then the report-only machine, N_TRIALS=1),
logs/spike2/full1_aws/full1_trials.csv (the study's complete trials, from s3 brainstorm/spike2/search_full1/) and logs/spike2/post_full1.log
(spike2_post.py over full1_winner_month_scores.parquet).
"""
import os, re
import pandas as pd

L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "spike2")
F = os.path.join(L, "full1_aws")
SEARCH = ["i-0c7e23bc48a0f8db9", "i-0b05959443fb0cb46", "i-09d34fcd043b460eb"]
REPORT = "i-08c59c5dab8f4cdd9"
rd = lambda *p: open(os.path.join(*p)).read()
TR = re.compile(r"\[SP2S\] trial (\d+): mean AP ([0-9.]+) \(worst month ([0-9.]+)\); trees \[[^\]]*\]; (\d+) s")

print("## [SPIKE2-SEARCH] full1: tree-setting search over 10 monthly periods, winner report, false-alarm groups and hit lead\n")
print("Design: research/brainstorm/SPIKE2_DESIGN.md sections 4-5. Code: spike2_search.py, spike2_search_run.sh, aws_spike2s_userdata.sh; "
      "spike2_post.py. Inputs: the [SPIKE2-B] features. Printed by research/brainstorm/spike2_numbers_search.py.")
print("Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike2/search_full1/ (full1_trials.csv, full1_winner_month_scores.parquet, "
      "full1_final_model.txt, state/full1_study.db).")
print("The plan was 150 tries. The user stopped the search (2026-12-16: \"it looks unlikely that the score will shift\", then \"yes stop it and "
      "run the report\"); the report ran on the complete tries in the saved study (N_TRIALS=1 runs none). The winner was chosen on the same 10 months it is scored on, so these are not held-out scores.")
print("FRESH = the repeat-start rows dropped (user 2026-12-14, option a). In spike2_post.py an alarm before a repeat start counts as early in FRESH too "
      "(the start is real either way; a definition, checker note 2026-12-16).\n")
print("```")
print("TRIES BY MACHINE (search_full1.log of each)")
seen = {}
for i in SEARCH:
    t = TR.findall(rd(F, i, "stage_logs", "spike2", "search_full1.log"))
    for n, a, w, s in t:
        seen[int(n)] = (float(a), i)
    print(f"{i}: {len(t)} tries complete (trials {t[0][0]}..{t[-1][0]})" if t else f"{i}: 0 tries")
T = pd.read_csv(os.path.join(F, "full1_trials.csv"))
off = sum(abs(seen[n][0] - a) > 5e-6 for n, a in zip(T.trial, T.mean_ap) if n in seen)
print(f"full1_trials.csv: {len(T)} complete tries; in the machine logs {sum(n in seen for n in T.trial)}; mean AP off by > 5e-6: {off}")
print("best score so far, at try n: " + ", ".join(f"{n} -> {a:.5f}" for n, a in
      zip(T.sort_values('trial').trial, T.sort_values('trial').mean_ap.cummax()) if n in (0, 9, 19, 29, 39, 49, 59, len(T) - 1)))
print()
rep = rd(F, REPORT, "stage_logs", "spike2", "search_full1.log")
run = rd(F, REPORT, "spike2s-run.log")
print(f"REPORT MACHINE {REPORT}")
for l in run.splitlines():
    if l.startswith("[SP2-AWS] sha256 ") or l.startswith("[SP2-AWS] numpy/") or l.startswith("[SP2-AWS] payload sha256"):
        print(l)
keep = False
for l in rep.splitlines():
    if "UserWarning" in l or "_log_warning" in l or not l.strip():
        continue
    if l.startswith("[SP2S] study full1:") or l.startswith("[SP2S] full1: rows"):
        print(l)
    if "===== SEARCH" in l:
        keep = True
    if l.startswith("\tCommand being timed"):
        keep = False
    if keep:
        print(l)
m = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", rep)
print(f"report peak memory {int(m[-1]) / 1e6:.1f} GB" if m else "report peak memory: not in log")
print()
print("FALSE-ALARM GROUPS AND HIT LEAD (spike2_post.py, logs/spike2/post_full1.log)")
print(rd(L, "post_full1.log").rstrip())
print("```")
