"""HL-G10: prints the NUMBERS.md section [HL-G10] from the saved logs. Every number is a verbatim log line (or a table the tests printed); nothing is typed here.
Reads research/model/logs/g10/: g10-run.log (instance log, from s3://.../g10/run_logs/<id>/), master_g10.log, master_tests_g10.log, test_status.json, role_relabel_test.log; and diagnostics/g10_sizing.log.
Usage: python g10_numbers_gen.py > section.md"""
import hashlib
import json
import os

H = os.path.dirname(os.path.abspath(__file__))
L = os.path.join(H, "..", "logs", "g10")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def rd(p):
    return open(p).read().splitlines()


def pick(p, keys=None, starts=None):
    return [l for l in rd(p) if (keys and any(k in l for k in keys)) or (starts and l.startswith(starts))]


st = json.load(open(os.path.join(L, "test_status.json")))["t_g10"]
print("## [HL-G10] coin traits on v2 (AWS r6i.2xlarge), search file tested, vault file built and not read\n")
print("Scripts: research/dataset/master_g10.py (rules: research/model/g10_rules.md), research/dataset/master_tests_g10.py, research/model/role_relabel.py (+ diagnostics/role_relabel_test.py), launch files research/model/aws_g10_userdata.sh and aws_g10_launch_cmd.txt, sizing research/model/diagnostics/g10_sizing.py. "
      "Logs: research/model/logs/g10/. The role relabel is a function for the PROB1 matrix, not a stored column.\n")
print("```")
print("\n".join(pick(os.path.join(H, "g10_sizing.log"), starts="[G10SIZE]")))
print("")
print("\n".join(pick(os.path.join(L, "g10-run.log"), keys=["[G10-AWS] python/numpy", "[G10-AWS] payload sha256", "[G10-AWS] sha256 ", "inputs pulled", "[G10-PREFLIGHT]", "build exit", "tests exit", "test status", "uploaded"])))
print("")
print("\n".join(pick(os.path.join(L, "master_g10.log"), starts="[G10]")))
print("")
print("\n".join(l for l in rd(os.path.join(L, "master_tests_g10.log")) if l.startswith("[G10T]") or l.startswith(("20", "a_g10", "b_g10", "g10_", "overall", "month")) or "g10_" in l))
print("")
print("\n".join(rd(os.path.join(L, "role_relabel_test.log"))))
print(f"\n[test_status.json] t_g10: {st['status']} (exit {st['exit_code']}) at {st['time']}")
print("```\n")
print("File sha256 (first 12): " + ", ".join(f"{n} {sha(os.path.join(L, n))}" for n in ("g10-run.log", "master_g10.log", "master_tests_g10.log", "test_status.json", "role_relabel_test.log")) + "\n")
