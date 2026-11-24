"""HL-MIDPICKS1: writes the NUMBERS.md section text. Every figure is copied from the log of midpicks1.py; nothing is typed into a template string.
    python -u research/model/diagnostics/midpicks1_numbers_gen.py > research/model/diagnostics/midpicks1_numbers_gen.log
Reads: research/model/diagnostics/midpicks1.log. Writes: research/dislocation_model/logs/midpicks1_numbers_section.md (appending it to NUMBERS.md is a separate, checked step)."""
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOG = os.path.join(HERE, "midpicks1.log")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "midpicks1_numbers_section.md")

ls = open(LOG).read().splitlines()
assert ls and all(l.startswith(("[MIDPICKS]", "[STEPB]", "[HARNESS]")) for l in ls), "log has a foreign line"
strip = lambda l: re.sub(r"^\[(MIDPICKS|STEPB|HARNESS)\] ?", "", l, count=1)  # noqa: E731


def between(start, end=None):
    i = next(k for k, l in enumerate(ls) if start in l)
    j = next((k for k, l in enumerate(ls) if end and end in l and k > i), len(ls))
    return [strip(l) for l in ls[i:j]]


out = []
w = out.append
w("## [HL-MIDPICKS1] Do the top picks survive a signal built from mids? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Scripts: research/model/diagnostics/midpicks1.py; log research/model/diagnostics/midpicks1.log (sha256 of the log: " + hashlib.sha256(open(LOG, "rb").read()).hexdigest()[:12]
  + "); this section: midpicks1_numbers_gen.py. Brief: docs/prompts/HL_MIDPICKS1_MID_SIGNAL_PICKS.md. The class file is HL-MIDTRIG1's (the same trigger rule on a 30-minute mid panel); it uses mid data at and after the trigger bar, so it describes and never filters. Vault not opened.")
w("")
w("### Receipts (from the log)")
w("```")
out.extend(between("script sha256", "===== READOUT"))
w("```")
w("")
w("### Readout (bp of the trade's money, N = 1)")
w("```")
out.extend(between("===== READOUT", "===== MID-ONLY"))
w("```")
w("")
w("### Mid-only events and caveats (from the log)")
w("```")
out.extend(between("===== MID-ONLY"))
w("```")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[MIDPICKS-NUM] read {LOG} ({len(ls)} lines), wrote {OUT} ({len(out)} lines)")
