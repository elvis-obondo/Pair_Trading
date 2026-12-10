"""HL-PROB1 follow-up A and B: prints the NUMBERS.md section [HL-PROB1-AB]. Every figure is copied from the saved logs; nothing is typed here.
Usage: python diagnostics/prob1_ab_numbers_gen.py [AB_DIR] > section.md      (default AB_DIR = research/model/logs/prob1/ab; an argument is for the laptop dry run only)
Inputs in AB_DIR: logs/prob1_ab_A.log, prob1_ab_B1.log ... prob1_ab_B5.log (prob1_ab.py analyse), prob1_ab_refit.log (prob1_ab.py refit, on the instance), run_logs/*/prob1-ab-run.log (the instance's run log), ../spot_prices.txt.
Cost (estimate, not billed): instance hours between the first and last [PROB1-AWS] timestamp of the run log x the mean and the maximum 7-day spot price of r7i.8xlarge in ap-northeast-1d.
"""
import datetime as dt
import glob
import hashlib
import os
import re
import sys

H = os.path.dirname(os.path.abspath(__file__))
AB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "..", "logs", "prob1", "ab")


def rd(p):
    return open(p).read().splitlines()


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


runlog_p = glob.glob(os.path.join(AB, "run_logs", "*", "prob1-ab-run.log"))
runlog = rd(runlog_p[0]) if runlog_p else []
ts = []
for l in runlog:
    if l.startswith("[PROB1-AWS]"):
        m = re.search(r"(\w{3} \w{3} +\d+ \d\d:\d\d:\d\d UTC \d{4})\s*$", l)
        if m:
            ts.append(dt.datetime.strptime(re.sub(r" +", " ", m.group(1)), "%a %b %d %H:%M:%S UTC %Y"))
spot = os.path.join(AB, "..", "spot_prices.txt")
print("## [HL-PROB1-AB] HL-PROB1 follow-up A (ruling on the setting choice) and B (diagnostics on the existing run), on the full run of commit 5fd2e0f\n")
print("Scripts: research/model/prob1_ab.py (refit and analyse stages), research/model/diagnostics/prob1_ab_numbers_gen.py (this section); launch files research/model/aws_prob1_ab_userdata.sh and aws_prob1_ab_launch_cmd.txt. "
      f"sha256 (first 12): prob1_ab.py {sha(os.path.join(H, '..', 'prob1_ab.py'))}, prob1_ab_numbers_gen.py {sha(os.path.join(H, 'prob1_ab_numbers_gen.py'))}. "
      "Logs: research/model/logs/prob1/ab/ (logs/prob1_ab_A.log, prob1_ab_B1.log ... prob1_ab_B5.log, prob1_ab_refit.log, trees_*.csv, run_logs/). prob1_run.py and prob1_eval.py are untouched (code hash 2c36ce92c06e591a).\n")
print("```")
print("[PROB1-AB-GEN] 1. RUN RECEIPTS (verbatim from the instance run log)")
for l in runlog:
    if l.startswith("[PROB1-AWS]") and any(k in l for k in ("instance id", "payload sha", "inputs pulled", "full run results pulled", "start refit", "refit exit")):
        print(l)
if ts and os.path.exists(spot):
    hours = (max(ts) - min(ts)).total_seconds() / 3600
    prices = [float(l.split()[2]) for l in rd(spot) if l.split() and l.split()[0] == "r7i.8xlarge" and l.split()[1] == "ap-northeast-1d"]
    pm, px = sum(prices) / len(prices), max(prices)
    print(f"[PROB1-AB-GEN] instance hours between the first and last timestamp of the run log: {hours:.2f} h; cost estimate at the 7-day mean spot price {pm:.4f} USD/h: {hours * pm:.2f} USD; at the maximum {px:.4f} USD/h: {hours * px:.2f} USD (not billed figures)")
print()
for part, title in (("A", "A. RULING A: THE SETTING CHOICE, THE REFIT RECEIPTS AND THE GATE BESIDE THE AS-CODED GATE"), ("B1", "B1. THE CHOSEN TREES"), ("B2", "B2. TIES AT THE 24 H CUTOFF"),
                    ("B3", "B3. THE 'PREDICTION > 0' FILTER"), ("B4", "B4. GATE TESTS 3 AND 4 WITH WHOLE CALENDAR WEEKS"), ("B5", "B5. PICKS AND PROFIT BY WEEK")):
    print(f"[PROB1-AB-GEN] {title} (verbatim from logs/prob1_ab_{part}.log)")
    for l in rd(os.path.join(AB, "logs", f"prob1_ab_{part}.log")):
        print(l)
    print()
print("```")
