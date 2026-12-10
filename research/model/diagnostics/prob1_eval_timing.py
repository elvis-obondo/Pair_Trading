"""Times the PROB1 scoring / readout code (prob1_eval.py) at the real scale on synthetic scores: events on a 30-minute grid, about 29,000 events a day (the v2 rate: 5.34 M model rows over 402 days = 13,300 a day on average, 29,000 on the busy days;
this uses 29,000 so the time is an upper bound). Reads no data. Usage: python prob1_eval_timing.py > ../logs/prob1/prob1_eval_timing.log"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import prob1_eval as E  # noqa: E402

rng = np.random.default_rng(0)
PER_DAY, HALF = 29000, 30 * 60 * 10 ** 9


def seg(days):
    n = PER_DAY * days
    t = np.sort(rng.integers(0, days * 48, n)) * HALF
    return t.astype(np.int64), rng.normal(size=n), rng.normal(0, 30, n)


print(f"[PROB1-TIMING] events per day {PER_DAY:,} (upper bound), numpy {np.__version__}")
t, s, y = seg(31)
t_ = time.time()
m, info = E.pick_mask(t, s, 0)
dt = time.time() - t_
print(f"[PROB1-TIMING] pick_mask on one 31-day segment of {len(t):,} events: {dt:.1f} s, picks {int(m.sum()):,}")
t, s, y = seg(61)
t_ = time.time()
E.month_avgs(t, s, y, 0, 30 * 48 * HALF)
dm = time.time() - t_
print(f"[PROB1-TIMING] month_avgs on a 61-day validation window of {len(t):,} events (two segments): {dm:.1f} s")
print(f"[PROB1-TIMING] validation scorings per run: 6 periods x (4 settings + 10 penalties) = {6 * 14}; time at this rate {6 * 14 * dm / 60:.1f} min")
# picks and one-position and concentration at the expected number of picks (1% of about 3 M test events = 30,000)
npk = 30000
pair = rng.integers(0, 4000, npk)
st = np.sort(rng.integers(0, 200 * 1440, npk))
du = rng.integers(5, 600, npk)
t_ = time.time()
E.one_per_pair(pair, st, du)
print(f"[PROB1-TIMING] one_per_pair on {npk:,} picks: {time.time() - t_:.2f} s")
t_ = time.time()
r = E.concentration(rng.integers(0, 197, npk), rng.integers(0, 197, npk), rng.normal(0, 150, npk), rng.normal(0, 150, npk), st, du, 197)
print(f"[PROB1-TIMING] concentration on {npk:,} picks, 197 coins, {r['minutes']:,} minutes: {time.time() - t_:.2f} s")
periods = [{"y_a": rng.normal(5, 30, 5000), "day_a": rng.integers(0, 30, 5000), "y_b": rng.normal(0, 30, 5000), "day_b": rng.integers(0, 30, 5000)} for _ in range(6)]
t_ = time.time()
E.day_bootstrap(periods, 10000, 12345)
db = time.time() - t_
print(f"[PROB1-TIMING] day_bootstrap, 6 periods x 10,000 repeats with a comparison: {db:.1f} s (the gate calls it 3 times per verdict, 2 verdicts)")
tot = 6 * 14 * dm + 6 * 3 * dt + 6 * db
print(f"[PROB1-TIMING] ESTIMATED scoring/readout time for the whole run: {tot / 60:.1f} min on this machine (single thread)")
