"""SPIKE2 full-search projection from the 3-try timing run on AWS (logs/spike2/b_aws/stage_logs/spike2/search_timing3.log) and spot quotes
(logs/spike2/spot_r7i8xl_1c.txt: aws ec2 describe-spot-price-history, r7i.8xlarge, ap-northeast-1c, 2026-12-08 on).
Trial lines print seconds since the search started (t0), so trial time = difference of successive stamps (trial 0 from its own stamp minus
the setup lines: the last "period 2026-10" stamp). Projection = setup + n x trial time + final model, at the mean and at the slowest timed trial.
    python -I research/brainstorm/spike2_timing.py <search log> <spot quotes file>
"""
import re, sys
L = open(sys.argv[1]).read().splitlines()
setup = max(int(m.group(1)) for l in L if (m := re.match(r"\[SP2S\] period 2026-10: .*; (\d+) s$", l)))
st = [int(m.group(1)) for l in L if (m := re.match(r"\[SP2S\] trial \d+: .*; (\d+) s$", l))]
done = int(next(m.group(1) for l in L if (m := re.match(r"\[SP2S\] done \S+; (\d+) s$", l))))
tr = [st[0] - setup] + [b - a for a, b in zip(st, st[1:])]
fin = done - st[-1]
q = [float(l.split()[1]) for l in open(sys.argv[2]) if l.strip()]
lo, hi = min(q), max(q)
mean = sum(tr) / len(tr)
print(f"[SP2TIME] setup (load + 10 period datasets) {setup} s; trials {tr} s (mean {mean:.0f}); final model + report {fin} s")
print(f"[SP2TIME] spot r7i.8xlarge 1c USD/h: {lo:.4f} .. {hi:.4f} ({len(q)} quotes)")
for n in (50, 100, 150):
    for nm, t in (("mean trial", mean), ("slowest trial", max(tr))):
        h = (setup + n * t + fin) / 3600
        print(f"[SP2TIME] {n} trials, one machine, at the {nm}: {h:.1f} h ({h * lo:.0f} - {h * hi:.0f} USD)")
