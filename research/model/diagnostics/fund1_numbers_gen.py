"""HL-FUND1: writes the NUMBERS.md section text. Every figure is copied from the log of fund1_filter.py; nothing is typed into a template string.
    python -u research/model/diagnostics/fund1_numbers_gen.py > research/model/diagnostics/fund1_numbers_gen.log
Reads: research/model/diagnostics/fund1_filter.log. Writes: research/dislocation_model/logs/fund1_numbers_section.md (appending it to NUMBERS.md is a separate, checked step)."""
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOG = os.path.join(HERE, "fund1_filter.log")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "fund1_numbers_section.md")

ls = open(LOG).read().splitlines()
assert ls and all(l.startswith(("[FUND1]", "[STEPB]", "[HARNESS]")) for l in ls), "log has a foreign line"
strip = lambda l: re.sub(r"^\[(FUND1|STEPB|HARNESS)\] ?", "", l, count=1)  # noqa: E731


def between(start, end=None):
    i = next(k for k, l in enumerate(ls) if start in l)
    j = next((k for k, l in enumerate(ls) if end and end in l and k > i), len(ls))
    return [strip(l) for l in ls[i:j]]


out = []
w = out.append
w("## [HL-FUND1] Does funding at entry predict funding paid, and does skipping adverse funding help? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Scripts: research/model/diagnostics/fund1_filter.py; log research/model/diagnostics/fund1_filter.log (sha256 of the log: " + hashlib.sha256(open(LOG, "rb").read()).hexdigest()[:12]
  + "); this section: fund1_numbers_gen.py. Brief: docs/prompts/HL_FUND1_FUNDING_FILTER.md. The entry estimate uses only fundingHistory prints whose RAW stamp is at or before t0. Vault not opened.")
w("")
w("### Receipts and entry estimate (from the log)")
w("```")
out.extend(between("script sha256", "===== PREDICTION"))
w("```")
w("")
w("### Prediction (bp of the trade's money)")
w("```")
out.extend(between("===== PREDICTION", "===== FILTER"))
w("```")
w("")
w("### Filter (skip if f_hat_10h < threshold)")
w("```")
out.extend(between("===== FILTER", "CAVEATS"))
w("```")
w("")
w("### Caveats (from the log)")
w("```")
out.extend(between("CAVEATS"))
w("```")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[FUND1-NUM] read {LOG} ({len(ls)} lines), wrote {OUT} ({len(out)} lines)")
