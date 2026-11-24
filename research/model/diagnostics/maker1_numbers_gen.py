"""HL-MAKER1: writes the NUMBERS.md section text. Every figure is copied from the log of maker1_run.py; nothing is typed into a template string.
    python -u research/model/diagnostics/maker1_numbers_gen.py > research/model/diagnostics/maker1_numbers_gen.log
Reads: research/model/diagnostics/maker1_run.log. Writes: research/dislocation_model/logs/maker1_numbers_section.md (appending it to NUMBERS.md is a separate, checked step)."""
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOG = os.path.join(HERE, "maker1_run.log")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "maker1_numbers_section.md")

ls = open(LOG).read().splitlines()
assert ls and all(l.startswith(("[MAKER1]", "[STEPB]", "[HARNESS]")) for l in ls), "log has a foreign line"
strip = lambda l: re.sub(r"^\[(MAKER1|STEPB|HARNESS)\] ?", "", l, count=1)  # noqa: E731


def between(start, end=None):
    i = next(k for k, l in enumerate(ls) if start in l)
    j = next((k for k, l in enumerate(ls) if end and end in l and k > i), len(ls))
    return [strip(l) for l in ls[i:j]]


out = []
w = out.append
w("## [HL-MAKER1] Do limit orders on the step C top picks fill, at what net, and are filled trades worse than missed ones? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Scripts: research/model/diagnostics/maker1_lib.py, maker1_tests.py (log maker1_tests.log), maker1_run.py; log research/model/diagnostics/maker1_run.log (sha256 of the log: " + hashlib.sha256(open(LOG, "rb").read()).hexdigest()[:12]
  + "); this section: maker1_numbers_gen.py. Brief: docs/prompts/HL_MAKER1_LIMIT_ORDERS.md (rulings 1-10, A-K). Units: bp of the trade's money (N = 1, both legs together). Vault not opened.")
w("")
# ---- headline summary, parsed from the log (nothing typed)
MEAN = re.compile(r"mean net per ATTEMPTED trade ([+-][\d.]+) bp \[7-day-block 95% ([+-][\d.]+), ([+-][\d.]+)\].*folds with mean > 0: (\d) of 7")
grp, cell, hl, xt, base, rd = None, None, {}, {}, {}, {}
for l in ls:
    m = re.search(r"############ (.+?): attempted \(retained\) ([\d,]+) of ([\d,]+)", l)
    if m:
        grp = m.group(1)
        hl[grp], xt[grp], base[grp], rd[grp] = None, None, None, None
        continue
    if grp is None:
        continue
    m = re.search(r"SAME retained set: baseline taker y_taker mean ([+-][\d.]+) bp \[7-day ([+-][\d.]+), ([+-][\d.]+)\]", l)
    if m:
        base[grp] = m.groups()
    if "--- rule STRICT, W = 5 (HEADLINE)" in l and "EXTRA" not in l:
        cell = "hl"
    elif "--- EXTRA LINE" in l:
        cell = "xt"
    elif "--- rule" in l:
        cell = None
    m = MEAN.search(l)
    if m and cell == "hl":
        hl[grp] = m.groups()
    if m and cell == "xt":
        xt[grp] = m.groups()
    if "HEADLINE READOUT" in l:
        rd[grp] = l.split("HEADLINE READOUT: ", 1)[1]
cnt = next(l for l in ls if "headline cells passing:" in l)
n_pass = re.search(r"headline cells passing: (\d+) of 3", cnt).group(1)
brief = os.path.join(os.path.dirname(os.path.dirname(MODEL)), "docs", "prompts", "HL_MAKER1_LIMIT_ORDERS.md")
brief_sha = hashlib.sha256(open(brief, "rb").read()).hexdigest()[:12]
log_brief = re.search(r"brief sha ([0-9a-f]{12})", next(l for l in ls if "SHORTFALL" in l)).group(1)
w("### Headline outcome (printed from the log)")
w(f"HEADLINE cells passing: {n_pass} of 3. The headline is STRICT, W = 5, bars counted from t0+1 / k_x+1 (ruling D). The t0 line (bars counted from t0 / k_x) is a labelled SENSITIVITY line, shown beside the headline, not the answer. Mean net per ATTEMPTED trade, bp of the trade's money, N = 1; missed trades count 0.")
w("")
w("| group | headline mean net bp [7-day 95%] (folds > 0 of 7) | sensitivity t0 line mean net bp [7-day 95%] (folds > 0 of 7) | baseline taker y_taker, same retained set [7-day 95%] | headline readout |")
w("|---|---|---|---|---|")
for g in hl:
    h, x, b = hl[g], xt[g], base[g]
    w(f"| {g.replace(chr(124), chr(92) + chr(124))} | {h[0]} [{h[1]}, {h[2]}] ({h[3]}) | {x[0]} [{x[1]}, {x[2]}] ({x[3]}) | {b[0]} [{b[1]}, {b[2]}] | {rd[g]} |")
w("")
import time
tm = lambda f: time.strftime("%H:%M", time.localtime(os.path.getmtime(f)))  # noqa: E731  (local clock, from the file's modification time)
w(f"Label note: the run script cites brief sha {log_brief} for ruling L; the brief file is now sha {brief_sha} (file modified {tm(brief)} local time; the run log was last written {tm(LOG)}). The planner agreed no rerun is needed. Retained-set shortfalls (ruling L, user's yes) are in the retained-set block below.")
w("")
w("### Receipts, data read and book resolution (from the log)")
w("```")
out.extend(between("script sha256", "===== RETAINED SET"))
w("```")
w("")
w("### Retained set (events whose every needed stamp resolves)")
w("```")
out.extend(between("===== RETAINED SET", "RECEIPT funding"))
w("```")
w("")
w("### Receipts, readout per group and cell")
w("```")
out.extend(between("RECEIPT funding", "COUNTS:"))
w("```")
w("")
w("### Counts and caveats (from the log)")
w("```")
out.extend(between("COUNTS:"))
w("```")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[MAKER1-NUM] read {LOG} ({len(ls)} lines), wrote {OUT} ({len(out)} lines)")
