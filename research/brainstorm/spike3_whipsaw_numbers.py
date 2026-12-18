"""Print the NUMBERS.md section [SPIKE3-WHIPSAW] from research/brainstorm/logs/spike3/whipsaw_training.log (spike3_whipsaw.py output).
    python3 -I research/brainstorm/spike3_whipsaw_numbers.py <payload sha> <instance id>   (the section is last in NUMBERS.md; it is replaced by a command: head up to the line before it, then this output)
Every number is read from the log; nothing is typed.
"""
import re, sys

LOG = "research/brainstorm/logs/spike3/whipsaw_training.log"
t = open(LOG).read()
pat = re.compile(r"^\[WS\] (.+?): bursts ([\d,]+); K1 1\.\.5 ([\d/]+); FLIPS 3\.0x ([\d,]+) \(([\d.]+%)\) \| 5\.0x ([\d,]+) \(([\d.]+%)\) \| "
                 r"7\.5x ([\d,]+) \(([\d.]+%)\); pre-move \(info\) 3\.0x ([\d,]+) \| 5\.0x ([\d,]+) \| 7\.5x ([\d,]+)$", re.M)
rows = pat.findall(t)
tie = re.search(r"^\[WS\] ALL 26 coins: bursts ([\d,]+); ties \(max up = max down, counted as up\) ([\d,]+)$", t, re.M)
assert tie and len(rows) == 8 + 26, f"group lines found {len(rows)} (want 34)"
print("\n## [SPIKE3-WHIPSAW] Flip inside the burst window, training files (to 2026-10-13), 26 coins, one count per burst\n")
print(f"Source: `{LOG}` (research/brainstorm/spike3_whipsaw.py, payload sha {sys.argv[1][:8]}, AWS {sys.argv[2]}, checker GO). "
      f"Printed by research/brainstorm/spike3_whipsaw_numbers.py.\n")
print("Rule: burst start m (first minute of a run of y = 1). Big side = the side with the larger max move over m+1..m+5, from mid[m], "
      "in price norms; K1 = first minute it is >= 7.5x. Flip at X = the other side >= X (from mid[m]) at a minute after K1. "
      "Pre-move = the other side >= X before K1 (information only). One price per minute: rates are a floor.\n")
print(f"Bursts {tie.group(1)}; ties {tie.group(2)}. Per-coin bursts and calm bursts equal labels26.log (receipt in the script).\n")
print("| group | bursts | K1 = 1/2/3/4/5 | flip 3x | flip 5x | flip 7.5x | pre-move 3x / 5x / 7.5x |")
print("|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} ({r[4]}) | {r[5]} ({r[6]}) | {r[7]} ({r[8]}) | {r[9]} / {r[10]} / {r[11]} |")
sz = re.findall(r"^\[WS\] SIZE (.+?): bursts ([\d,]+); median spike ([\d.]+%); median give-back ([\d.]+%) \(share of spike ([\d.]+%)\); "
                r"bursts with no give-back \(peak at minute 5\) ([\d,]+) \(([\d.]+%)\); peak minute 1\.\.5 ([\d/]+)$", t, re.M)
assert len(sz) == 5 + 26, f"size lines found {len(sz)} (want 31)"
if True:
    print("\nSize (user 2026-12-18): spike = the big side's peak move over minutes 1..5 from the alarm price, in %; give-back = peak minus the "
          "move at minute 5, in % of the alarm price, and as a share of the spike. Medians.\n")
    print("| group | bursts | median spike | median give-back | give-back share of spike | no give-back (peak at minute 5) | peak minute 1/2/3/4/5 |")
    print("|---|---|---|---|---|---|---|")
    for r in sz:
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} ({r[6]}) | {r[7]} |")
pa = re.findall(r"^\[WS\] PATH (.+?): bursts ([\d,]+); median share of the 5-min peak reached by minute 1:([\d.]+%) 2:([\d.]+%) 3:([\d.]+%) "
                r"4:([\d.]+%) 5:([\d.]+%); median biggest single minute ([\d.]+%) of the peak; one minute >= 50% of the peak ([\d.]+%); >= 80% ([\d.]+%)$", t, re.M)
mk = re.findall(r"^\[WS\] MARKS (.+?): bursts ([\d,]+); (.+)$", t, re.M)
ea = re.findall(r"^\[WS\] EARLY (.+?): bursts ([\d,]+); peak before minute 5 ([\d,]+) \(([\d.]+%)\); median give-back ([-\d.]+%); "
                r"median give-back share of spike ([-\d.]+%)$", t, re.M)
assert len(pa) == len(mk) == len(ea) == 5 + 26, f"path/marks/early lines found {len(pa)}/{len(mk)}/{len(ea)} (want 31 each)"
mre = re.compile(r"min (\d+): n ([\d,]+) \(blank ([\d,]+)\); median move ([-\d.]+%); median x peak ([-\d.]+); at/above peak ([\d.]+%); "
                 r"gave back half or more ([\d.]+%); past alarm price ([\d.]+%)")
print("\nPath inside the 5 minutes (user 2026-12-18): median share of the 5-minute peak reached by each minute, from the alarm price; biggest "
      "single-minute step as a share of the peak.\n")
print("| group | bursts | min 1 | min 2 | min 3 | min 4 | min 5 | biggest minute | one minute >= 50% | >= 80% |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in pa:
    print("| " + " | ".join(r) + " |")
print("\nMoves at 3, 6 and 10 minutes after the alarm (user 2026-12-18), from the alarm price on the burst's side; x peak = the move over the "
      "5-minute peak. Bursts with a blank price at that minute are left out (count shown).\n")
print("| group | minute | bursts used (blank) | median move | median x peak | at/above peak | at or below half the peak | past alarm price |")
print("|---|---|---|---|---|---|---|---|")
for name, nb, rest in mk:
    ms = mre.findall(rest)
    assert len(ms) == 3, f"marks line for {name} has {len(ms)} parts"
    for m in ms:
        print(f"| {name} | {m[0]} | {m[1]} ({m[2]}) | {m[3]} | {m[4]} | {m[5]} | {m[6]} | {m[7]} |")
print("\nNote: a mark at minute 6 or 10 can fall inside the next burst on the same coin; the moves are described as they are, not separated.")
print("\nGive-back by minute 5 for bursts that peak before minute 5 (user 2026-12-18).\n")
print("| group | bursts | peak before minute 5 | median give-back | median give-back share of spike |")
print("|---|---|---|---|---|")
for r in ea:
    print(f"| {r[0]} | {r[1]} | {r[2]} ({r[3]}) | {r[4]} | {r[5]} |")
pl = re.findall(r"^\[WS\] PULL (.+?): bursts ([\d,]+); with prices to minute 10 ([\d,]+) \(left out ([\d,]+)\); median peak to minute 10 ([-\d.]+%); "
                r"peak minute 1\.\.10 ([\d/]+); median deepest pullback ([-\d.]+%); median pullback share of the high ([-\d.]+%); share >= 25% ([\d.]+%); "
                r">= 50% ([\d.]+%); >= 100% \(back to or past the alarm price\) ([\d.]+%)$", t, re.M)
assert len(pl) == 5 + 26, f"pull lines found {len(pl)} (want 31)"
print("\nPullback to minute 10 (user 2026-12-18): running high on the burst's side from the alarm price, minute by minute; deepest pullback = the "
      "largest drop from the running high, in % of the alarm price; share = that drop over the high it fell from (100% = back to the alarm price). "
      "Only bursts with prices at every minute 1..10.\n")
print("| group | bursts used (left out) | median peak to min 10 | peak minute 1..10 | median deepest pullback | median share of high | share >= 25% | >= 50% | >= 100% |")
print("|---|---|---|---|---|---|---|---|---|")
for r in pl:
    print(f"| {r[0]} | {r[2]} ({r[3]}) | {r[4]} | {r[5]} | {r[6]} | {r[7]} | {r[8]} | {r[9]} | {r[10]} |")
