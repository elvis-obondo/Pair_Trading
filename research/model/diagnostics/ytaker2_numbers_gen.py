"""HL-YTAKER2: prints the NUMBERS.md section [HL-YTAKER2] from the saved logs. Every number in the section is a verbatim line of a log; nothing is typed here.
Reads (research/model/logs/ytaker2/): ytaker2_pull.log, ytaker2_build.log, ytaker2_tests.log, s2_target_tests_regression.log, ytaker2_rewalk.log, ytaker2_readout.log.
Usage: python ytaker2_numbers_gen.py > ytaker2_numbers_section.md      (the section is then appended to research/dislocation_model/NUMBERS.md)
Selected build-log lines: headers, mids and G8 tables, counts vs the finish logs, tier counts, availability stage lines by period, gap-run lengths, hard-stop checks, fingerprints, receipts, files written, final status counts, cost-stage counts, no_spread causes, memory.
The by-month and by-tier lines of the build log and the per-day G8-absent lines stay in the log file only."""
import hashlib
import os
import re

L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "ytaker2")
KEEP = ("script sha256", "MEMORY", "mids:", "G8 slim:", "days on the axis", "funding:", "COUNTS equal", "tier:", "[period]", "GAP-RUN", "HARD STOP", "fingerprint", "pass 2 availability",
        "RECEIPT", "wrote ", "FINAL STATUS COUNTS", "stage 2:", "no synthetic", "NO_SPREAD CAUSE", "coin-month median half-spread table", "vault_loader")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def lines(name, keep=None):
    t = open(os.path.join(L, name)).read().splitlines()
    return [l for l in t if keep is None or any(k in l for k in keep)]


def block(title, ls):
    print(f"**{title}**\n\n```")
    print("\n".join(ls))
    print("```\n")


print("## [HL-YTAKER2] y_taker money label on v2, v2_b7d and v2_b14d (search train + test, and vault labels written unread)\n")
print("Scripts: research/model/diagnostics/ytaker2_pull.py, ytaker2_build.py, ytaker2_tests.py (with s2_target_tests.py as the v1 regression), ytaker2_rewalk.py, ytaker2_readout.py, and this section's generator ytaker2_numbers_gen.py. Library: s2_target_lib.py (real-mid view). Rules: research/model/ytaker2_rules.md over s2_target_rules.md sections 2-7. Logs: research/model/logs/ytaker2/*.log (text, committed; the pulled inputs and the output parquets are not committed). The build, re-walk and readout logs carry the script sha256 in their first lines (the build log also the lib, rules and every input sha256); the s2 regression log has its own script line; the tests log and the pull log carry none (the pull log is from the first pull version), so the committed ytaker2_tests.py sha256 is printed on the closing line.\n")
print("Every line below is copied verbatim from those logs by the generator; the vault files were written by the build and never read or summarised (the readout and the re-walk read the search files only). The log also holds the by-month and by-tier counts and the per-day G8-absent lines.\n")
print("Funding note: an earlier build run of this task took its funding files from an empty S3 prefix and priced funding at 0 on every event. That run, its logs and its outputs were discarded and are not used anywhere. The run below is the corrected one (funding files: see the 'funding:' line).\n")
print("The pull log below was written by the FIRST version of ytaker2_pull.py (committed here in its corrected form): its funding line shows the empty S3 prefix (0 files). The funding files were then fetched once by hand with `aws s3 sync s3://pair-trading-hl-289869684922/fundinghist/ <work>/fundinghist` (read only, same data as the pull's funding step) and are receipted by the folder listing at the end of this block. Everything else in the pull log is unchanged by the fix.\n")
fd = os.path.join(L, "in", "fundinghist")
fs = sorted(f for f in os.listdir(fd) if f.endswith(".parquet"))
h = hashlib.sha256()
for f in fs:
    h.update(f.encode())
    h.update(open(os.path.join(fd, f), "rb").read())
block("1. Input pull", lines("ytaker2_pull.log")[:6] + [f"[FUNDING INPUT, local folder research/model/logs/ytaker2/in/fundinghist] {len(fs)} coin parquet files + {len([f for f in os.listdir(fd) if not f.endswith('.parquet')])} other file(s), {sum(os.path.getsize(os.path.join(fd, f)) for f in os.listdir(fd)) / 1e6:.1f} MB; sha256 of the sorted names and bytes of the coin files {h.hexdigest()[:12]}"])
block("2. Build (two passes, design b)", lines("ytaker2_build.log", KEEP))
block("3. Tests (synthetic proofs; v1 regression)", [l for l in lines("ytaker2_tests.log") + lines("s2_target_tests_regression.log") if l.startswith(("PASS", "[YT2TESTS]", "[S2TESTS]"))])
block("4. Independent re-walk", lines("ytaker2_rewalk.log"))
block("5. Readout (search files only)", lines("ytaker2_readout.log"))
print("Committed ytaker2_tests.py sha256 (first 12): " + sha(os.path.join(L, "..", "..", "diagnostics", "ytaker2_tests.py")) + " (the tests log was produced by this file; it was not edited after that run)\n")
print("File sha256 (first 12): " + ", ".join(f"{n} {sha(os.path.join(L, n))}" for n in ("ytaker2_pull.log", "ytaker2_build.log", "ytaker2_tests.log", "s2_target_tests_regression.log", "ytaker2_rewalk.log", "ytaker2_readout.log")) + "\n")
