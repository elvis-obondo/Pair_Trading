"""SPIKE2 lead-check receipt across draws (checker 2026-12-14): sums the t == T rows and cells off over the lead-check logs given, after
dropping any cut time that appears in more than one draw (kept once, from the first log). PASS = 0 cells off on every row of every draw
and >= 1000 t == T rows over distinct cut times.
    python -I research/brainstorm/spike2_lc_combine.py <leadcheck log> [<leadcheck log> ...]
"""
import re, sys
seen, nT, offT, nE, offE, dup = set(), 0, 0, 0, 0, 0
for p in sys.argv[1:]:
    for line in open(p):
        m = re.match(r"\[LC\] T (\S+ \S+) (\S+)\s*: t == T row compared (\d+), cells off (\d+); rows t < T compared (\d+), cells off (\d+);", line)
        if not m:
            continue
        T, c = m.group(1), m.group(2)
        a, b, e, f = map(int, m.group(3, 4, 5, 6))
        offT += b; offE += f                                                  # any cell off anywhere fails, duplicates included
        if (T, c) in seen:
            dup += 1; continue
        seen.add((T, c)); nT += a; nE += e
cuts = len({T for T, _ in seen})
print(f"[LCC] logs {len(sys.argv) - 1}; distinct cut times {cuts}; duplicate coin-cuts dropped {dup}")
print(f"[LCC] rows t == T compared {nT} (need 1000), cells off {offT}; extra coverage rows t < T {nE}, cells off {offE}")
print(f"[LCC] RECEIPT: {'FAIL' if offT + offE else ('PASS' if nT >= 1000 else 'SHORT')}")
