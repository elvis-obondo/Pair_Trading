"""SPIKE2-B NUMBERS.md section, printed from the logs (no number typed). Planner ruling 2026-12-15: dataset counts + lead-check receipt now;
the search gets its own section with its report.

    python3 -I research/brainstorm/spike2_numbers_gen.py > research/brainstorm/logs/spike2/spike2b_numbers_section.md

Reads logs/spike2/a_full_receipts.log (spike2_receipts.py over the step A build logs, instance i-014d4b914e1112d60),
logs/spike2/b_aws/spike2b-run.log and stage_logs/spike2_b_run.log (step B, instance i-048357b9c34feaeee), stage_logs/spike2/features26.log,
stage_logs/spike2/leadcheck26.log and leadcheck26_topup.log, and logs/spike2/leadcheck26_combined.log (spike2_lc_combine.py over the two).
"""
import os, re
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "spike2")
B = os.path.join(L, "b_aws")
rd = lambda *p: open(os.path.join(*p)).read()
run, brun = rd(B, "spike2b-run.log"), rd(B, "stage_logs", "spike2_b_run.log")
feat = rd(B, "stage_logs", "spike2", "features26.log")
print("## [SPIKE2-B] Rolling-window dataset, 26 coins: one row per coin and minute t (window W(t) = minutes t..t+4), inputs at a 1-minute lead, lead-check receipt\n")
print("Design: research/brainstorm/SPIKE2_DESIGN.md. Code: spike2_extract.py, spike2_build.py, spike2_run.sh (step A, payload sha "
      "0f23171096c6fbf2173db28e57708dd40093df2b29bae44ada68d872e6912c63); spike2_features.py, spike2_leadcheck.py, spike2_b_run.sh "
      f"(step B, payload sha {re.search(r'payload sha256 (\w+)', run).group(1)}).")
print("Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike2/{a0,rows,feat,logs}/. Printed by research/brainstorm/spike2_numbers_gen.py.")
print("Step A receipt columns (spike2_receipts.py): r1 = rolling sums equal the clock windows at every clock minute; s1_starts / weak = SPIKE1 starts "
      "and those whose W(s) is not strong; k0..k4 = rolling start at s-k; inside = SPIKE1 start inside an earlier rolling episode; roll / fresh / "
      "repeat = rolling starts; r3 = trade file vs flow (minutes compared, off); flow_blank = flow-blank minutes not compared.\n")
print("```")
print("STEP A (instance i-014d4b914e1112d60)")
print(rd(L, "a_full_receipts.log").rstrip())
print()
print("STEP B (instance i-048357b9c34feaeee)")
for l in run.splitlines():
    if l.startswith("[SP2-AWS] sha256 ") or l.startswith("[SP2-AWS] numpy/"):
        print(l)
for l in brun.splitlines():
    if l.startswith("[SP2B] inputs:") or l.startswith("[SP2B] features exit") or l.startswith("[SP2B] done"):
        print(l)
print("\n".join(l for l in feat.splitlines() if l.startswith("[SP2F]")))
m = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", feat)
print(f"features peak memory {int(m[-1]) / 1e6:.1f} GB" if m else "features peak memory: not in log")
print()
print("LEAD CHECK (receipt counts only rows with t == T; checker 2026-12-14)")
for f in ("leadcheck26.log", "leadcheck26_topup.log"):
    s = rd(B, "stage_logs", "spike2", f)
    print(f"{f}: " + next(l for l in s.splitlines() if l.startswith("[LC] cut times") and "receipt needs" in l))
    print(f"{f}: " + next(l for l in s.splitlines() if l.startswith("[LC] extra coverage")))
    print(f"{f}: " + next(l for l in s.splitlines() if l.startswith("[LC] RECEIPT")))
print(rd(L, "leadcheck26_combined.log").rstrip())
print("```")
