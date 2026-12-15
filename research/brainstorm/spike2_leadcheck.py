"""SPIKE2 receipt 4, the lead check (design section 6.4, checker 2026-12-14): overwrite the RAW minute sources at minutes >= T-1, rebuild
every measure and input from them (spike2_build.py, then spike2_features.py), and require every input of the label rows at or before T to be unchanged.

    python -I research/brainstorm/spike2_leadcheck.py <in_dir> <a0_dir> <spike1_weekly_dir> <base_feat_dir> <coins_file> <work_dir> T1 [T2 ...]
    python -I research/brainstorm/spike2_leadcheck.py ... <work_dir> RANDOM <n> <seed>    (n cut minutes drawn uniformly from 2026-01-01 00:00
                                                                                            .. 2026-10-13 23:55, the scored months)

<in_dir>, <a0_dir>, <spike1_weekly_dir>: the step A inputs (full span) for the coins in <coins_file>. <base_feat_dir>: spike2_features.py output on
the untouched data. For each cut time T (UTC minute), for EVERY coin at once (the market inputs read all coins):
  mids (minute >= T-1 dropped), contexts (time floored to the minute >= T-1 dropped), flow (date >= T-1 dropped), A0 book and trade-file minutes
  >= T-1 dropped (a trade day with no row then reads as 0 trades: an overwrite, not a blank), SPIKE1 wallet bins b with b + 5 > T-1 set blank
  with hole_wallet (bins ending after the alarm).
Then spike2_build.py per coin (its receipts 1-2 may fail on the cut: exit 2 is expected and ignored; the file is still written) and
spike2_features.py on the minutes in [T-30 min, T] with ALL_ROWS=1 (every minute kept: the cut turns W(T-5)..W(T) into holes, so they would
otherwise drop out, and those are the rows most at risk; first run, 2026-12-14, compared none of them). Compared: every input column (blank equal
to blank, else exact float32 equality) on every base label row in the range; a base row missing from the cut run is an error.
THE RECEIPT (checker 2026-12-14): only the row t == T tests the lead rule fully. For a row t < T the minutes t-1 .. T-2 are still present in the
cut run, so a 1-minute leak (reading minute t-1) would pass unchanged there. The receipt therefore counts ONLY rows with t == T (one per coin
per cut, none where T is not a label row in the base). PASS needs 0 cells off on all rows AND at least MIN_T_ROWS (env, default 1000) t == T rows
compared; with fewer it prints SHORT and exits 1. Rows t < T are printed separately as extra coverage (they catch leaks of 2+ minutes).
Prints per T and coin: t == T row compared (0/1) and its cells off; rows t < T compared and their cells off; rows in one run only; first columns off.
Exit 1 if any cell is off or the t == T count is short. PAR (env, default 6): per-coin builds run at once within a cut. Each cut's work dir is deleted after its comparison.
"""
import os, sys, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd

IN, A0, S1, BASE, CF, WK = sys.argv[1:7]
if sys.argv[7] == "RANDOM":
    n_, seed_ = int(sys.argv[8]), int(sys.argv[9])
    lo, hi = pd.Timestamp("2026-01-01 00:00"), pd.Timestamp("2026-10-13 23:55")
    span = int((hi - lo) / pd.Timedelta(minutes=1))
    TS = sorted(lo + pd.Timedelta(minutes=int(k)) for k in np.random.default_rng(seed_).choice(span + 1, n_, replace=False))
else:
    TS = [pd.Timestamp(x) for x in sys.argv[7:]]
MIN_T = int(os.environ.get("MIN_T_ROWS", "1000"))
PAR = int(os.environ.get("PAR", "6"))
print(f"[LC] cut times {len(TS)}: {[str(t) for t in TS]}; receipt needs {MIN_T} rows with t == T", flush=True)
coins = [c for c in open(CF).read().split() if c]
PY = sys.executable
HERE = os.path.dirname(os.path.abspath(__file__))
bad = badT = badE = nT = nE = 0
for T in TS:
    cut = T - pd.Timedelta(minutes=1)
    w = os.path.join(WK, T.strftime("%Y%m%d_%H%M"))
    for sub in ["in", "a0", "s1", "rows", "feat"]:
        os.makedirs(os.path.join(w, sub), exist_ok=True)
    for c in coins:
        m = pd.read_parquet(os.path.join(IN, f"mids_{c}_full.parquet"))
        m[pd.to_datetime(m.minute, unit="m") < cut].to_parquet(os.path.join(w, "in", f"mids_{c}_full.parquet"), index=False)
        for f in (f"ctxs_{c}_search", f"ctxs_{c}_vaultmonths"):
            x = pd.read_parquet(os.path.join(IN, f + ".parquet"))
            x[pd.to_datetime(x["time"]).dt.tz_localize(None).dt.floor("min") < cut].to_parquet(os.path.join(w, "in", f + ".parquet"), index=False)
        x = pd.read_parquet(os.path.join(IN, f"flow_{c}.parquet"))
        x[pd.to_datetime(x["date"]).dt.tz_localize(None) < cut].to_parquet(os.path.join(w, "in", f"flow_{c}.parquet"), index=False)
        for f in (f"book_{c}", f"trades2_{c}"):
            x = pd.read_parquet(os.path.join(A0, f + ".parquet"))
            x[x.minute < cut].to_parquet(os.path.join(w, "a0", f + ".parquet"), index=False)
        s = pd.read_parquet(os.path.join(S1, f"{c.lower()}_spike1_weekly.parquet"))
        late = pd.to_datetime(s.start_utc) + pd.Timedelta(minutes=5) > cut
        for col in ["wallets", "wallets_ratio", "wallets_in_prev", "top3_share", "top10_share", "top10_in_prev", "wallet_buy_usd", "wallet_sell_usd"]:
            s.loc[late, col] = np.nan
        s.loc[late, "hole_wallet"] = True
        s.to_parquet(os.path.join(w, "s1", f"{c.lower()}_spike1_weekly.parquet"), index=False)
    for f in ("days_book.txt", "days_trades.txt"):
        shutil.copy(os.path.join(A0, f), os.path.join(w, "a0", f))
    def build(c):
        return c, subprocess.run([PY, "-I", os.path.join(HERE, "spike2_build.py"), os.path.join(w, "in"), os.path.join(w, "a0"), os.path.join(w, "s1"),
                                  os.path.join(w, "rows")], env={**os.environ, "COIN": c}, capture_output=True, text=True)
    with ThreadPoolExecutor(PAR) as ex:                                       # independent per-coin builds, PAR at a time (same as spike2_run.sh)
        for c, r in ex.map(build, coins):
            assert r.returncode in (0, 2), f"build {c} failed: {r.stderr[-2000:]}"
    r = subprocess.run([PY, "-I", os.path.join(HERE, "spike2_features.py"), os.path.join(w, "rows"), os.path.join(w, "s1"), CF, os.path.join(w, "feat"),
                        str(T - pd.Timedelta(minutes=30)), str(T)], capture_output=True, text=True, env={**os.environ, "ALL_ROWS": "1"})
    assert r.returncode == 0, f"features failed: {r.stderr[-2000:]}"
    for c in coins:
        b = pd.read_parquet(os.path.join(BASE, f"{c.lower()}_spike2_feat.parquet"))
        b = b[(b.t_utc >= T - pd.Timedelta(minutes=30)) & (b.t_utc <= T)].set_index("t_utc")
        x = pd.read_parquet(os.path.join(w, "feat", f"{c.lower()}_spike2_feat.parquet")).set_index("t_utc")
        both = b.index.intersection(x.index)
        assert len(both) == len(b), f"{c}: base label rows missing from the cut run: {len(b) - len(both)}"
        cols = [k for k in b.columns if k not in ("coin", "y", "is_repeat")]
        assert cols == [k for k in x.columns if k not in ("coin", "y", "is_repeat")]
        bv, xv = b.loc[both, cols].to_numpy(np.float32), x.loc[both, cols].to_numpy(np.float32)
        off = ~((bv == xv) | (np.isnan(bv) & np.isnan(xv)))
        isT = np.asarray(both == T)
        kT, kE = int(off[isT].sum()), int(off[~isT].sum())
        nT += int(isT.sum()); nE += int((~isT).sum()); badT += kT; badE += kE; bad += kT + kE
        first = [cols[j] for j in np.where(off.any(axis=0))[0][:8]]
        print(f"[LC] T {T} {c:6s}: t == T row compared {int(isT.sum())}, cells off {kT}; rows t < T compared {int((~isT).sum())}, cells off {kE}; "
              f"in base only {len(b.index.difference(x.index))}, in cut only {len(x.index.difference(b.index))}" + (f"; first off {first}" if kT + kE else ""), flush=True)
    shutil.rmtree(w)                                                          # cut copies are scratch (~5 GB per cut at 26 coins): freed before the next cut
short = nT < MIN_T
print(f"[LC] extra coverage: rows t < T compared {nE}, cells off {badE}")
print(f"[LC] RECEIPT: cut times {len(TS)}; rows with t == T compared {nT} (need {MIN_T}), cells off {badT}; "
      f"{'FAIL' if bad else ('SHORT' if short else 'PASS')}")
sys.exit(0 if (bad == 0 and not short) else 1)
