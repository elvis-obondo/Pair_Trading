"""SPIKE2 step A: one table of the per-coin receipts, parsed from the build logs. Usage: python -I spike2_receipts.py <log_dir>"""
import re, sys, glob, os
rows = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], "build_*.log"))):
    t = open(f).read(); c = os.path.basename(f)[6:-4]
    g = lambda p: re.search(p, t)
    r2 = g(r"SPIKE1 starts (\d+); W\(s\) not strong (\d+).*?k=0 (\d+), k=1 (\d+), k=2 (\d+), k=3 (\d+), k=4 (\d+); s inside a rolling episode started before s-4: (\d+); accounted (\d+) of (\d+)")
    rs = g(r"rolling starts ([\d,]+): fresh ([\d,]+), repeat ([\d,]+)")
    r3 = g(r"minutes in both ([\d,]+): buys off ([\d,]+), sells off ([\d,]+), trades off ([\d,]+); minutes in flow only ([\d,]+), in trade file only ([\d,]+); flow blank where the trade file has the minute ([\d,]+)")
    r1 = g(r"RECEIPT 1 clock minutes ([\d,]+);.*?unusual off (\d+); (\w+)")
    rows.append((c, r1.group(3), *r2.groups(), *rs.groups(), *r3.groups()))
h = "coin r1 s1_starts weak k0 k1 k2 k3 k4 inside acc tot roll fresh repeat r3_both buy_off sell_off trd_off flow_only t2_only flow_blank".split()
print(" ".join(f"{x:>8s}" for x in h))
for r in rows: print(" ".join(f"{str(x):>8s}" for x in r))
num = lambda i: sum(int(str(r[i]).replace(",", "")) for r in rows)
print(f"TOTAL SPIKE1 starts {num(2):,}; not strong {num(3)}; at s-k k=0..4: {num(4):,} {num(5):,} {num(6):,} {num(7):,} {num(8):,}; inside earlier {num(9):,}; accounted {num(10):,}")
print(f"TOTAL rolling starts {num(12):,}: fresh {num(13):,}, repeat {num(14):,}")
print(f"TOTAL R3 minutes in both {num(15):,}; buys off {num(16)}, sells off {num(17)}, trades off {num(18)}; trade file only {num(20)}; flow blank where trade file has the minute {num(21)}")
print(f"R1 pass {sum(r[1] == 'pass' for r in rows)} of {len(rows)}")
