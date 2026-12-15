"""SPIKE1 NUMBERS.md section, printed from the logs (no number typed). Data only.

    python3 -I research/brainstorm/spike1_numbers_gen.py > research/brainstorm/logs/spike1/spike1_numbers_section.md

Reads research/brainstorm/logs/spike1/receipts_{weekly,overall}.log (spike1_receipts.py over the 26 coin build logs) and the two instance run logs
logs/spike1/aws/spike1-run.log (weekly, i-0e5b93664175dd2e7) and logs/spike1/aws_overall/spike1-run.log (overall, i-0cae70a3fa9fa70a8).
"""
import os, re
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "spike1")
runs = {"weekly": ("aws/spike1-run.log", "i-0e5b93664175dd2e7"), "overall": ("aws_overall/spike1-run.log", "i-0cae70a3fa9fa70a8")}
print("## [SPIKE1] Every-window dataset, 26 coins, weekly and overall normals: one row per coin and 5-minute clock window, own measures, norms, state tag, start label\n")
print("Design: research/brainstorm/SPIKE1_DATASET_DESIGN.md. Code: spike1_wallet_bins.py, spike1_build.py, spike1_run.sh (payload sha 249b0bfd7fc9a3e7c739dfe03eaf2b645a9ef2513d234cc0ad59ca0ae2937c35).")
print("Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike1/{weekly,overall}/<coin>_spike1_<norm>.parquet; wallet_bins/; logs/. Printed by research/brainstorm/spike1_numbers_gen.py.")
print("Receipt columns: built / file = starts built and in coins26/out/<coin>_episodes_<norm>.csv; r2_off = ratio rows off at the starts; r3_off = wallet-vs-flow bins off; r4_off = wallets_before / top3_share_before off.\n")
print("```")
for norm, (rl, iid) in runs.items():
    s = open(os.path.join(L, rl)).read()
    ex = re.search(r"\[SP1-AWS\] run exit (\d+) (.*?)(?:; run log:|$)", s, re.M)
    fail = re.search(r"any coin failed: (\d+)", s).group(1)
    print(f"[SP1-GEN] {norm.upper()}: instance {iid}; run exit {ex.group(1)} at {ex.group(2).strip()}; any coin failed {fail}")
    rec = open(os.path.join(L, f"receipts_{norm}.log")).read().rstrip().splitlines()
    reuse = re.search(r"\[SP1RUN\] (wallet bins already in S3.*)", s)
    if reuse:                                   # this run did not run the wallet step: drop the receipts' wallet line (it is another run's log)
        rec = [x for x in rec if not x.startswith("wallet step:")] + [f"wallet step not run here: {reuse.group(1)} (written by the weekly run, i-0e5b93664175dd2e7)"]
    print("\n".join(rec))
    print()
print("```")
