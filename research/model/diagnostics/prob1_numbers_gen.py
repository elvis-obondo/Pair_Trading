"""HL-PROB1 full run: prints the NUMBERS.md section [HL-PROB1]. Every figure is copied or computed from the saved logs; nothing is typed here.
Usage: python diagnostics/prob1_numbers_gen.py > section.md      (reads research/model/logs/prob1/full1/)
Inputs: out/prob1_report.log (prob1_report.py), out/prob1_readout_items.log (prob1_readout_items.py), out/prob1_fit.log, out/run_config.json, run_logs/<instance>/prob1-full-run.log, ../spot_prices.txt.
Cost (estimate, not billed): instance hours between the run log's first and last [PROB1-AWS] timestamps x the mean and the maximum of the 7-day spot history of r7i.8xlarge in ap-northeast-1d.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re

H = os.path.dirname(os.path.abspath(__file__))
L = os.path.join(H, "..", "logs", "prob1")
F = os.path.join(L, "full1")
O = os.path.join(F, "out")


def rd(p):
    return open(p).read().splitlines()


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


cfg = json.load(open(os.path.join(O, "run_config.json")))
runlog = rd(glob.glob(os.path.join(F, "run_logs", "*", "prob1-full-run.log"))[0])
fit = rd(os.path.join(O, "prob1_fit.log"))
rep = rd(os.path.join(O, "prob1_report.log"))
rdo = rd(os.path.join(O, "prob1_readout_items.log"))
ts = []
for l in runlog:
    if l.startswith("[PROB1-AWS]"):
        m = re.search(r"(\w{3} \w{3} +\d+ \d\d:\d\d:\d\d UTC \d{4})\s*$", l)
        if m:
            ts.append(dt.datetime.strptime(re.sub(r" +", " ", m.group(1)), "%a %b %d %H:%M:%S UTC %Y"))
hours = (max(ts) - min(ts)).total_seconds() / 3600
prices = [float(l.split()[2]) for l in rd(os.path.join(L, "spot_prices.txt")) if l.split() and l.split()[0] == "r7i.8xlarge" and l.split()[1] == "ap-northeast-1d"]
pm, px = sum(prices) / len(prices), max(prices)
inst = re.search(r"instance id: (\S+)", runlog[0]).group(1)

print("## [HL-PROB1] HL-PROB1 full run: six periods, trees (four settings) and C1 against C2 and |z| >= 5, gate of brief section 9\n")
print(f"Fit stage: research/model/prob1_run.py (commit 5fd2e0f, code hash {cfg['code_hash']}, column-list hash {cfg['cols_hash']}), run on {inst} (r7i.8xlarge spot, ap-northeast-1d). "
      "Report stage: research/model/prob1_report.py (report_stage moved out of prob1_run.py; one change, an exact y check, after the first report run stopped on a float32 tolerance), "
      "research/model/diagnostics/prob1_readout_items.py, research/model/diagnostics/prob1_numbers_gen.py (this section). "
      f"sha256 (first 12): prob1_report.py {sha(os.path.join(H, '..', 'prob1_report.py'))}, prob1_readout_items.py {sha(os.path.join(H, 'prob1_readout_items.py'))}, prob1_numbers_gen.py {sha(os.path.join(H, 'prob1_numbers_gen.py'))}. "
      "Logs: research/model/logs/prob1/full1/ (out/prob1_fit.log, out/prob1_report.log, out/prob1_readout_items.log, out/run_config.json, out/P*_meta.json, run_logs/). The fit files and test predictions are in out/ (npz, not committed).\n")
print("```")
print("[PROB1-GEN] 1. RUN RECEIPTS (verbatim from the run log)")
for l in runlog:
    if l.startswith("[PROB1-AWS]") and ("instance id" in l or "payload sha" in l or "inputs pulled" in l or "checkpoints restored" in l or "start fit" in l or "fit exit" in l or "start report" in l or "report exit" in l):
        print(l)
print(f"[PROB1-GEN] instance hours between the first and last timestamp of the run log: {hours:.2f} h; cost estimate at the 7-day mean spot price {pm:.4f} USD/h: {hours * pm:.2f} USD; at the maximum {px:.4f} USD/h: {hours * px:.2f} USD (not billed figures; no relaunch)")
print("[PROB1-GEN] the first report run failed in 1 s (float32 tolerance in the y check); the report below is from prob1_report.py on the same saved fit files (report start line below)")
print()
print("[PROB1-GEN] 2. PER-PERIOD FIT TIMES AND SETTING CHOICES (verbatim from prob1_fit.log)")
for l in fit:
    if re.search(r"P\d done in|setting choice|C1:|refit", l) and "[PROB1-RUN]" in l:
        print(l)
print()
print("[PROB1-GEN] 3. REPORT (verbatim from prob1_report.log)")
for l in rep:
    print(l)
print()
print("[PROB1-GEN] 4. VALIDATION L2 AT THE BEST TREE COUNT VS AFTER THE LAST TREE, AND THE CONSTANT GUESS (verbatim from prob1_readout_items.log)")
for l in rdo:
    print(l)
print("```")
