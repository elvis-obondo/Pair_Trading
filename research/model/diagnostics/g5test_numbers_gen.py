"""G5 test on v2 (AWS, instance i-0808366c1e4520e18): prints the NUMBERS.md section [G5 TEST v2] from the saved run logs. Every number is a verbatim log line; nothing is typed here.
Reads research/model/logs/g5test/: g5test-run.log (instance log, pulled from s3://.../g5test/run_logs/<id>/), master_tests_g5.log (the test's own log), test_status.json.
Usage: python g5test_numbers_gen.py > section.md"""
import hashlib
import json
import os

L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "g5test")


def sha(n):
    return hashlib.sha256(open(os.path.join(L, n), "rb").read()).hexdigest()[:12]


def lines(n, keep):
    return [l for l in open(os.path.join(L, n)).read().splitlines() if any(k in l for k in keep)]


st = json.load(open(os.path.join(L, "test_status.json")))["t_g5"]
print("## [G5 TEST v2] t_g5 on the delivered v2 search files, with the fixed poison test (AWS r6i.2xlarge)\n")
print("Scripts: research/dataset/master_tests_g5.py (poison_raw: poison values stay in each column's range; commit ba1b6cb), launch files research/model/aws_g5test_userdata.sh and aws_g5test_launch_cmd.txt, section generator research/model/diagnostics/g5test_numbers_gen.py. "
      "Logs: research/model/logs/g5test/ (instance log, the test's own log, test_status.json). Inputs: master/versions/v2 pair and coin events and G5 tables (search only; the v2_vault prefix was not read) and build2/d3/asm/flow/. "
      "The earlier crash of this test (rebuild1_v2/stage_logs/master_tests_g5.log) was the int64 guard in master_g5.ccum on poison values outside the share's range.\n")
print("```")
print("\n".join(lines("g5test-run.log", ["[G5T-AWS] python/numpy", "[G5T-AWS] payload sha256", "[G5T-AWS] sha256 research/dataset/master_tests_g5.py", "inputs pulled", "[G5T-PREFLIGHT]", "start t_g5", "t_g5 exit", "test status t_g5"])))
print("")
print("\n".join(l for l in open(os.path.join(L, "master_tests_g5.log")).read().splitlines() if l.startswith("[G5 ") or l.startswith("[TESTS")))
print(f"\n[test_status.json] t_g5: {st['status']} (exit {st['exit_code']}) at {st['time']}")
print("```\n")
print("File sha256 (first 12): " + ", ".join(f"{n} {sha(n)}" for n in ("g5test-run.log", "master_tests_g5.log", "test_status.json")) + "\n")
