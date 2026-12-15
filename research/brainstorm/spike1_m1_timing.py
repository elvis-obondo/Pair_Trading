"""SPIKE1-M1 timing run -> projected time and cost of the full search, printed from the logs. Data only.

    python3 -I research/brainstorm/spike1_m1_timing.py <timing_log_dir> <spot_price_file> <trials> [<trials> ...]

Reads <dir>/spike1m1-run.log and <dir>/stage_logs/timing1/{features,search}_weekly_lag{1,2}.log, and the spot price file (aws ec2
describe-spot-price-history output: zone, USD/h, time). Per lag: setup = the time stamp of the last "period" line (datasets built);
per-trial seconds = the gaps between the trial lines' time stamps; final = "done" time minus the last trial's. Projection for N trials per lag:
features + setup + N x (mean, and the slowest timed trial) + final, two lags one after the other, plus the machine setup (instance start to run start).
Cost = hours x the lowest and highest price in the file. Three timed trials are a small sample; trial time depends on the settings tried.
"""
import re, sys, os
import pandas as pd
D, PF, NS = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
run = open(os.path.join(D, "spike1m1-run.log")).read()
t_boot = pd.Timestamp(re.search(r"instance id: \S+\s+(.*)", run).group(1).strip())
t_run = pd.Timestamp(re.search(r"start run \S+ lags .* trials \d+ (.*)", run).group(1).strip())
boot = (t_run - t_boot).total_seconds()
pr = pd.read_csv(PF, sep="\t", header=None, names=["zone", "usd", "time"])
lo, hi = pr.usd.min(), pr.usd.max()
print(f"[M1TIME] machine setup (instance start -> run start) {boot:.0f} s; spot r7i.8xlarge USD/h in file: {lo:.4f} .. {hi:.4f} ({len(pr)} quotes)")
tot = {"mean": 0.0, "slow": 0.0}; per = {}
for g in (1, 2):
    S = os.path.join(D, "stage_logs", "timing1")
    ft = float(re.search(r"wrote .*; (\d+) s", open(os.path.join(S, f"features_weekly_lag{g}.log")).read()).group(1))
    s = open(os.path.join(S, f"search_weekly_lag{g}.log")).read()
    setup = float(re.findall(r"\[M1S\] period .*; (\d+) s", s)[-1])
    tt = [float(x) for x in re.findall(r"\[M1S\] trial \d+: .*; (\d+) s", s)]
    done = float(re.search(r"\[M1S\] done .*; (\d+) s", s).group(1))
    gaps = [tt[0] - setup] + [b - a for a, b in zip(tt, tt[1:])]
    fin = done - tt[-1]
    per[g] = (ft, setup, gaps, fin)
    print(f"[M1TIME] lag {g}: features {ft:.0f} s; datasets {setup:.0f} s; trials {[round(x) for x in gaps]} s (mean {sum(gaps) / len(gaps):.0f}); final model {fin:.0f} s")
for n in NS:
    h = {}
    for k, f in (("mean", lambda gp: sum(gp) / len(gp)), ("slow", max)):
        sec = boot + sum(ft + setup + n * f(gaps) + fin for ft, setup, gaps, fin in per.values())
        h[k] = sec / 3600
    print(f"[M1TIME] {n} trials per lag, both lags on one machine: {h['mean']:.1f} h at the mean trial ({h['mean'] * lo:.0f} - {h['mean'] * hi:.0f} USD), "
          f"{h['slow']:.1f} h if every trial is as slow as the slowest timed one ({h['slow'] * lo:.0f} - {h['slow'] * hi:.0f} USD)")
