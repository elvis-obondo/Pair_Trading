"""HL-SIZE1: writes the NUMBERS.md section text. Every figure is copied from the log of size1_dislocation.py; nothing is typed into a template string.
    python -u research/model/diagnostics/size1_numbers_gen.py > research/model/diagnostics/size1_numbers_gen.log
Reads: research/model/diagnostics/size1_dislocation.log.
Writes: research/dislocation_model/logs/size1_numbers_section.md (appending it to NUMBERS.md is a separate, checked step)."""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOG = os.path.join(HERE, "size1_dislocation.log")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "size1_numbers_section.md")

ls = open(LOG).read().splitlines()
assert ls and all(l.startswith(("[SIZE1]", "[HARNESS]")) for l in ls), "log has a foreign line"
strip = lambda l: l.replace("[SIZE1] ", "", 1)  # noqa: E731


def between(start, end=None):
    i = next(k for k, l in enumerate(ls) if start in l)
    j = next((k for k, l in enumerate(ls) if end and end in l and k > i), len(ls))
    return [strip(l) for l in ls[i:j]]


out = []
w = out.append
w("## [HL-SIZE1] How big is a dislocation at entry (test months, status ok; DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Script: research/model/diagnostics/size1_dislocation.py; log: research/model/diagnostics/size1_dislocation.log (sha256 of the log: "
  + hashlib.sha256(open(LOG, "rb").read()).hexdigest()[:12] + "); this section: size1_numbers_gen.py. Brief: docs/prompts/HL_SIZE1_DISLOCATION_SIZE.md. Vault not opened.")
w("")
w("### Inputs, join and receipt (from the log)")
w("```")
out.extend(between("script sha256", "===== READOUT"))
w("```")
w("")
w("### Readout (bp of the trade's money, N = 1)")
w("```")
out.extend(between("===== READOUT", "===== DOLLAR TABLE"))
w("```")
w("")
w("### Dollar table")
w("```")
out.extend(between("===== DOLLAR TABLE", "SENSITIVITY"))
w("```")
w("")
w("### Sensitivity and caveats (from the log)")
w("```")
out.extend(between("SENSITIVITY"))
w("```")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[SIZE1-NUM] read {LOG} ({len(ls)} lines), wrote {OUT} ({len(out)} lines)")
