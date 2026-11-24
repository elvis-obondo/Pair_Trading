"""HL-CUT1: writes the NUMBERS.md section text. Every figure is copied or parsed from the log of cut1_cutoff.py; nothing is typed into a template string.
    python -u research/model/diagnostics/cut1_numbers_gen.py > research/model/diagnostics/cut1_numbers_gen.log
Reads: research/model/diagnostics/cut1_cutoff.log. Writes: research/dislocation_model/logs/cut1_numbers_section.md (appending it to NUMBERS.md is a separate, checked step)."""
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOG = os.path.join(HERE, "cut1_cutoff.log")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "cut1_numbers_section.md")

ls = open(LOG).read().splitlines()
assert ls and all(l.startswith(("[CUT1]", "[STEPB]", "[HARNESS]")) for l in ls), "log has a foreign line"
strip = lambda l: re.sub(r"^\[(CUT1|STEPB|HARNESS)\] ?", "", l, count=1)  # noqa: E731


def between(start, end=None):
    i = next(k for k, l in enumerate(ls) if start in l)
    j = next((k for k, l in enumerate(ls) if end and end in l and k > i), len(ls))
    return [strip(l) for l in ls[i:j]]


# ---- the readout table, parsed from the log blocks (a name line, then n / mean / close lines)
rows = []
for i, l in enumerate(ls):
    m = re.match(r"\[CUT1\]   ((?:HEADLINE|SECONDARY|REFERENCE) .*)$", l)
    if not m:
        continue
    n = re.search(r"n traded ([\d,]+) \(([\d.]+)% of the", ls[i + 1])
    s = re.search(r"mean y_taker ([+-][\d.]+) bp \[7-day-block 95% ([+-][\d.]+), ([+-][\d.]+)\] \(day-block ([+-][\d.]+), ([+-][\d.]+)\); folds with mean > 0: (\d) of 7", ls[i + 2])
    c = re.search(r"share that close at mu ([\d.]+)%; median hold (\d+) min", ls[i + 3])
    r = re.search(r"-> (PASS|not pass)", ls[i + 3])
    rows.append((m.group(1), n.group(1), n.group(2), s.groups(), c.groups(), r.group(1) if r else "reference"))
npass = re.search(r"rules passing: (\d+) of 3", next(l for l in ls if "rules passing:" in l)).group(1)
assert len(rows) == 6, len(rows)

out = []
w = out.append
w("## [HL-CUT1] Step C with a cutoff known in advance (trailing 7-day 99th-percentile cutoff) instead of the within-fold top 1% (test months, status ok; DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Scripts: research/model/diagnostics/cut1_cutoff.py; log research/model/diagnostics/cut1_cutoff.log (sha256 of the log: " + hashlib.sha256(open(LOG, "rb").read()).hexdigest()[:12]
  + "); this section: cut1_numbers_gen.py. Brief: docs/prompts/HL_CUT1_FIXED_CUTOFF.md (rulings 1-5). Units: y_taker in bp of the trade's money (N = 1, both legs together). No refit; saved step C predictions only. Vault not opened.")
w("")
w(f"### Headline outcome (parsed from the log): rules passing {npass} of 3")
w("| rule | n traded | % of labelled events | mean y_taker bp [7-day 95%] (day-block 95%) | folds > 0 of 7 | closes at mu % | median hold min | verdict |")
w("|---|---|---|---|---|---|---|---|")
for name, n, pc, s, c, v in rows:
    w(f"| {name.replace(chr(124), chr(92) + chr(124))} | {n} | {pc} | {s[0]} [{s[1]}, {s[2]}] ({s[3]}, {s[4]}) | {s[5]} | {c[0]} | {c[1]} | {v} |")
w("")
w("### Receipts and trailing cutoff by fold (from the log)")
w("```")
out.extend(between("script sha256", "===== READOUT"))
w("```")
w("")
w("### Readout (from the log)")
w("```")
out.extend(between("===== READOUT", "CAVEATS"))
w("```")
w("")
w("### Caveats (from the log)")
w("```")
out.extend(between("CAVEATS"))
w("```")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[CUT1-NUM] read {LOG} ({len(ls)} lines), wrote {OUT} ({len(out)} lines)")
