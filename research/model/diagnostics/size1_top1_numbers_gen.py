"""HL-SIZE1 top-1% split: writes the NUMBERS.md section text. Every figure is copied from the log of size1_top1.py; nothing is typed into a template string.
    python -u research/model/diagnostics/size1_top1_numbers_gen.py > research/model/diagnostics/size1_top1_numbers_gen.log
Reads: research/model/diagnostics/size1_top1.log. Writes: research/dislocation_model/logs/size1_top1_numbers_section.md (appending it to NUMBERS.md is a separate, checked step)."""
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOG = os.path.join(HERE, "size1_top1.log")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "size1_top1_numbers_section.md")

ls = open(LOG).read().splitlines()
assert ls and all(l.startswith(("[SIZE1TOP]", "[SIZE1]", "[STEPB]", "[HARNESS]")) for l in ls), "log has a foreign line"
strip = lambda l: re.sub(r"^\[(SIZE1TOP|SIZE1|STEPB|HARNESS)\] ?", "", l, count=1)  # noqa: E731


def between(start, end=None):
    i = next(k for k, l in enumerate(ls) if start in l)
    j = next((k for k, l in enumerate(ls) if end and end in l and k > i), len(ls))
    return [strip(l) for l in ls[i:j]]


out = []
w = out.append
w("## [HL-SIZE1 top 1%] The HL-SIZE1 measures on the model's top 1% picks (S1 reach-mu model and the step C refit), test months, status ok (DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Scripts: research/model/diagnostics/size1_top1.py (uses size1_dislocation.py for the measures); log research/model/diagnostics/size1_top1.log (sha256 of the log: "
  + hashlib.sha256(open(LOG, "rb").read()).hexdigest()[:12] + "); this section: size1_top1_numbers_gen.py. Requested by the user 2026-11-23 (both models side by side). Vault not opened.")
w("")
w("### Receipts (from the log)")
w("```")
out.extend(l for l in between("script sha256", "===== READOUT") if not l.startswith("PROFIT1") or True)
w("```")
w("")
w("### Readout (bp of the trade's money, N = 1)")
w("```")
out.extend(between("===== READOUT", "===== DOLLAR TABLE"))
w("```")
w("")
w("### Dollar table")
w("```")
out.extend(between("===== DOLLAR TABLE", "CAVEATS"))
w("```")
w("")
w("### Caveats (from the log)")
w("```")
out.extend(between("CAVEATS"))
w("```")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[SIZE1TOP-NUM] read {LOG} ({len(ls)} lines), wrote {OUT} ({len(out)} lines)")
