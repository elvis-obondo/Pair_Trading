"""Print NUMBERS.md section [SPIKE3-DATA] from the rebuild's text logs. Every number below is read from a log; nothing is typed.

  python3 -I research/brainstorm/spike3_data_numbers.py <payload sha> <tokyo instance id>
Reads research/brainstorm/logs/spike3_data/tokyo_receipts.log (spike3_oos_receipts.py, final run) and budget_ledger_actuals.log
(the cost ledger; its last [COST] line and the [LEDGER] line of each machine in the last [LEDGER FILE] block).
Asserts the line counts it expects (26 R1 coin lines, 26 R5 coin lines, 5 R6 groups, one R7, R8, RESULT) so a missing line stops it.
"""
import re, sys, statistics as st

SHA, IID = sys.argv[1], sys.argv[2]
L = "research/brainstorm/logs/spike3_data/"
R = [l.rstrip("\n") for l in open(L + "tokyo_receipts.log") if l.startswith("[RC]")]
C = [l.rstrip("\n") for l in open(L + "budget_ledger_actuals.log")]
g = lambda p: [l for l in R if l.startswith("[RC] " + p)]
one = lambda p: (lambda x: (x[0] if len(x) == 1 else sys.exit(f"want 1 line {p}, got {len(x)}")))(g(p))
num = lambda s: int(s.replace(",", ""))

r1 = [l for l in g("R1 ") if "OVERLAP" not in l and "column" not in l]
assert len(r1) == 26, len(r1)
r1v = [re.search(r"R1 (\S+): training rows ([\d,]+); compared ([\d,]+); cells off (\d+); missing in new (\d+); new rows in span (\d+) \(before 23:55: (\d+)\)", l).groups() for l in r1]
r5 = [l for l in g("R5 ") if not l.startswith("[RC] R5 coverage") and not l.startswith("[RC] R5 ALL")]
assert len(r5) == 26, len(r5)
r4 = [l for l in g("R4 2") ]
r4v = [tuple(x.strip() for x in l[len("[RC] R4 "):].split("|")) for l in r4]
r6 = [l for l in g("R6 ") if "input groups" not in l and "blank share" not in l]
assert len(r6) == 5, len(r6)

print("## [SPIKE3-DATA] Rebuild of every SPIKE3 input and label, 26 coins, to END = 2026-12-02 (run r2)\n")
print(f"Source: `{L}tokyo_receipts.log` (spike3_oos_receipts.py, payload sha {SHA[:8]}, AWS {IID}) and `{L}budget_ledger_actuals.log`. "
      "Printed by research/brainstorm/spike3_data_numbers.py.\n")
print("Rules (docs/prompts/SPIKE3_DATA_PULL.md): same code as training; only the end date is a setting. Overlap match: every training row with m in "
      "2026-10-07..2026-10-13, every cell, blank = blank, must be equal in the new table. asset_ctxs proof (user ruling 2026-12-18): "
      "open_interest and day_ntl_vlm within 1e-14 relative, every other column exact. Cause: pandas' default float parser reads some 17-digit raw "
      "texts one or two last digits differently on macOS arm64 (the October pull of the training days) than on Linux (this rebuild). "
      "Consequence: new days are parsed on Linux, training days on macOS.\n")

tr = sum(num(x[1]) for x in r1v)
print(f"{one('R1 OVERLAP')[5:]}")
same = len({x[1] for x in r1v}) == 1
print(f"\nPer coin: {sum(1 for x in r1v if x[3] == '0' and x[4] == '0' and x[5] == '0')} of 26 coins with 0 cells off, 0 missing, 0 new rows; "
      f"training rows per coin {'all equal at ' + r1v[0][1] if same else 'differ: ' + ', '.join(x[0] + ' ' + x[1] for x in r1v)} (sum {tr:,}).")
eq = all(a[1] == a[2] == a[3] for a in r4v)
print(f"Why every coin has the same row count: label rows need a price at m..m+5, and from 2026-07-08 the price is the asset-context mid. "
      f"asset_ctxs misses whole snapshots for all coins at once: in R4 the minutes with data are {'equal across the 26 coins on every one' if eq else 'NOT equal across coins on some'} "
      f"of the {len(r4v)} days, so every coin has its price at the same minutes.\n")
print(one("R2 ")[5:]); [print(l[5:]) for l in g("R3 ")]
d = [num(a[1]) for a in r4v]
print(f"\nR4 asset_ctxs minutes with data per day (of 1,440), {r4v[0][0]}..{r4v[-1][0]}: {len(d)} days; full days {sum(x == 1440 for x in d)}; "
      f"median {st.median(d):g}; least {min(d)}; most {max(d)}. Overlap days 2026-10-07..13: {', '.join(a[1] for a in r4v if a[0] <= '20261013')}.\n")
print("R5 coverage 2026-10-14..END per coin:\n")
print("| coin | minutes | price | flow | book | wallet bins full / bins | label rows | y=1 | calm rows |\n|---|---|---|---|---|---|---|---|---|")
for l in r5: print("| " + " | ".join(x.strip() for x in l[len("[RC] R5 "):].split("|")) + " |")
print(f"\n{one('R5 ALL')[5:]}\n")
print("R6 blank share by input group (" + one("R6 input groups")[len("[RC] R6 "):] + "):\n")
print("| group | 2026-09 (training) | 2026-10 (from 10-14) | 2026-11 | 2026-12 |\n|---|---|---|---|---|")
for l in r6: print("| " + " | ".join(x.strip() for x in l[len("[RC] R6 "):].split("|")) + " |")
print(f"\n{one('R8 ')[5:]} (information only)\n\n{one('R7 FINAL')[5:]}\n\n**{one('RESULT')[5:]}**\n")

cost = [l for l in C if l.startswith("[COST]")]; assert cost, "no [COST] line"
k = max(i for i, l in enumerate(C) if l.startswith("[COST]"))
blk = []; i = k - 1
while i >= 0 and C[i].startswith("[LEDGER FILE]"): blk.insert(0, C[i]); i -= 1
assert blk, "no [LEDGER FILE] block before [COST]"
print("Cost (upper bound at the spot price ceilings; two start times, i-05339d0fe6146dabb and i-0336a0b3ad55d157a, from the run log's first line, as AWS no longer lists them; ledger lines are the last block in the log):\n")
print("| part | machine | $ |\n|---|---|---|")
for l in blk: p, iid, c = l.split()[2:5]; print(f"| {p} | {iid} | {c} |")
print(f"\n{cost[-1][len('[COST] '):]}. The two short ctxs diagnostic machines (ctxdiag, aarch64 and x86_64) are not in this ledger.")
