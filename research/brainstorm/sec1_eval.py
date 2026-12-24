"""SEC1 step 4: thresholds, calls, the score, the baselines, MOVE LEFT and the usefulness gate (SEC1_DESIGN.md section 5; choices 8, 9).
Nothing is fitted here: the models were fitted by sec1_train.py walk; this reads their saved scores and HL ticks.

    python -I research/brainstorm/sec1_eval.py run <walk_dir> <hl_ticks_day_dir> <out_dir>
    python -I research/brainstorm/sec1_eval.py selftest

INPUT: <walk_dir>/fold_<M>/stop_<S>.parquet and test_<M>.parquet, M = 2026-07, 08, 09, 10, S = M - 1 (sec1_train.py walk output: every
  eligible row, i.e. y30 >= 0 and not IN-BURST, with the fold's main score p, base_ol, the labels and tags; test files also hold pdir).
  <hl_ticks_day_dir> = brainstorm/spike3/ticks/day/ (every day, so the HL norms are exactly burst1.py's on the full grid, as the labels).
SCORERS (each a score per eligible row, thresholded the same way on the same rows):
  MODEL = p (the fold's main model, P(y30 = 1)).
  OUTSIDE-LEAD = base_ol (sec1_train.base_ol: the larger of BN_mv60 and OKX_mv60, each counted only where that venue's r6(ac60) >= 7.5).
    Blank rows are never called. CAKE has no OKX inputs, so its base_ol is Binance only.
  HL10 = HL on-book USD traded in seconds s - 9 .. s divided by (VN x 10 / 60), VN = burst1's HL activity norm at H = 60 for s's clock
    hour (burst1.norms on burst1.grid / fwd / tick_floor of the full HL grid; past-only by construction). Blank where VN is blank.
CALLS: rows with score >= T, taken in time order per coin, at most one call per coin per H = 60 s (the next call is at least 60 s after
  the coin's last call). Rows below T never block a call.
THRESHOLD T (per fold, scorer and target X = 5, 20, 50 calls a day): on stop month S, every eligible row INCLUDING the gap rows (the
  last 90 s before M; the gap only weighted early stopping). T = the lowest value among S's scores whose calls number at most
  X x days(S), found by bisection over S's sorted distinct scores (counting stops as soon as the count passes the cap). The count can
  rise slightly when T rises (a removed call can free a later one), so bisection returns a value whose count is <= the cap and whose
  next lower distinct value's count is > the cap. If no value meets the cap, T = +inf (no calls; logged). T is applied unchanged to M.
DAYS (for checker ruling): days(month) = (min(start of the next month, end of the HL grid) - start of the month) / 86,400, as a decimal.
  The HL grid ends at the last HL tick second (the labels' own grid), so full months count their calendar days and the partial
  October counts only the days the data covers. Calls per day = calls / days(month).
CALL SCORE: 1 + ln(next_ratio / 7.5) if y30 = 1 (an HL burst starts within 30 s; next_ratio is that burst's peak multiple), else 0.
  Month score = mean per call over the month's calls; a month with no calls scores 0 (it made no correct call; logged). RESULT = mean of
  the 4 test months' scores. The actual calls per day in each test month are printed beside it.
REPORTED BESIDE IT (not scored), on the SAME calls (agreed reading: no extra models are fitted for the 10 s / 60 s labels):
  hit share (y30 = 1); warning seconds = (next_exact_ms - end of the call second, ms 999) / 1000 on hits; y10 and y60 hit shares
  (share of calls with y = 1; calls whose y10 / y60 is blank are counted apart). Every figure pooled over the 4 test months and split by
  OUTSIDE-LEAD (yes / no), CALM (yes / no) and coin; the calls are made once (by T) and then split, T is never re-set per split.
MOVE LEFT (MODEL calls only; the baselines have no side): side = up if pdir >= 0.5, else down. Entry = the first HL on-book trade at or
  after the end of the call second + 2 s; exit = the first HL trade at or after entry + 60 s; no fill when either is more than 60 s
  late (follow1.trades, unchanged). GROSS bp = side x (exit / entry - 1) x 10,000; NET = GROSS - 5, 10, 20 bp. Means are per filled call.
GATE (fixed before any result; choice 9), at X = 20:
  (a) the MODEL's RESULT is greater than the OUTSIDE-LEAD baseline's and greater than the HL10 baseline's;
  (b) MOVE LEFT on MODEL calls with OUTSIDE-LEAD = no: net mean at 10 bp, pooled over every filled call of the 4 test months, > 0;
  (c) that net mean is > 0 in at least 2 of the 4 test months (a month with no filled call is not > 0).
  VERDICT PASS only if (a), (b) and (c) all hold.
RECEIPTS (log): per file rows, coins, s range, gap rows; HL ticks per coin and HL10 blank share; a lead check of HL10 on 200 random test
  rows rebuilt from raw ticks cut at the end of s; per fold / scorer / target: T, bisection steps, stop calls per day.
OUTPUT: <out_dir>/calls.parquet (every call of every scorer, target and test month, with its labels, tags, side and MOVE LEFT gross).
"""
import os, sys, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1
import follow1 as f1
from sec1_train import month_start, peak_gb

K, H, W = 7.5, 60, 10
TARGETS, COSTS, DELAY, HOLD, GATE_X, GATE_COST = (5, 20, 50), (5, 10, 20), 2, 60, 20, 10
TESTS = ["2026-07", "2026-08", "2026-09", "2026-10"]
SCORERS = (("MODEL", "p"), ("OUTSIDE-LEAD", "base_ol"), ("HL10", "hl10"))
COLS = ["coin", "s", "p", "base_ol", "y10", "y30", "y60", "next_ratio", "next_exact_ms", "outside_lead", "calm"]
log = lambda m: print(f"[SE1] {m}", flush=True)


def shift(m, k):
    return (pd.Period(m, "M") + k).strftime("%Y-%m")


def days(m, grid_end):
    """Days the data covers in month m (decimal): min(next month start, grid end) - month start, in days."""
    return (min(month_start(shift(m, 1)), grid_end) - month_start(m)) / 86_400


def hl10(V, vn):
    """HL10 at the end of every grid second: sum V(s - 9 .. s) / (vn[hour of s] x 10 / 60); blank before second 9 or without a norm."""
    c = np.r_[0.0, np.cumsum(V)]
    out = np.full(len(V), np.nan, np.float32)
    i = np.arange(W - 1, len(V))
    out[i] = (c[i + 1] - c[i + 1 - W]) / (vn[i // 3600] * W / H)
    return out


def calls(s, sc, bounds, T, cap=None):
    """Calls among rows sorted by (coin, s); bounds = coin slice edges. Returns (count, row indices). With cap, counting stops once the
    count passes cap and the indices are None."""
    out, tot = [], 0
    for a, b in zip(bounds[:-1], bounds[1:]):
        m = np.flatnonzero(sc[a:b] >= T)
        if not len(m):
            continue
        cs = s[a:b][m]
        i = 0
        while i < len(m):
            tot += 1
            if cap is not None:
                if tot > cap:
                    return tot, None
            else:
                out.append(a + m[i])
            i = int(np.searchsorted(cs, cs[i] + H, "left"))
    return tot, (None if cap is not None else np.array(out, np.int64))


def threshold(s, sc, bounds, cap):
    """Lowest T (bisection over sorted distinct scores) whose call count is <= cap. Returns (T, steps)."""
    v = np.unique(sc[np.isfinite(sc)])
    cnt = lambda T: calls(s, sc, bounds, T, cap)[0]
    if not len(v) or cnt(v[-1]) > cap:
        return np.inf, 1
    if cnt(v[0]) <= cap:
        return float(v[0]), 2
    lo, hi, k = 0, len(v) - 1, 2
    while hi - lo > 1:
        mid = (lo + hi) // 2
        k += 1
        if cnt(v[mid]) <= cap:
            hi = mid
        else:
            lo = mid
    return float(v[hi]), k


def call_score(y30, ratio):
    return np.where(y30 == 1, 1 + np.log(np.where(y30 == 1, ratio, K) / K), 0.0)


def read(path, extra, coins=None):
    """One walk file, sorted by (coin, s). Returns the frame, coin slice edges and the coin list."""
    D = pd.read_parquet(path, columns=COLS + extra)
    cats = list(D.coin.cat.categories)
    if coins is not None and cats != coins:
        log(f"COINS DIFFER in {path}"); sys.exit(2)
    ci = D.coin.cat.codes.to_numpy()
    o = np.lexsort((D.s.to_numpy(), ci))
    D = D.iloc[o].reset_index(drop=True)
    bounds = np.searchsorted(ci[o], np.arange(len(cats) + 1), "left")
    return D, bounds, cats


def metrics(C):
    """Figures on a set of calls: calls | score mean | hit share | warning s median | mean | y10 share | y60 share | y10 / y60 blank."""
    if not len(C):
        return "0 | nan | nan | nan | nan | nan | nan | 0 / 0"
    hit = C.y30.to_numpy() == 1
    w = (C.next_exact_ms.to_numpy()[hit] - ((b1.S0 + C.s.to_numpy(np.int64)[hit]) * 1000 + 999)) / 1000
    y10, y60 = C.y10.to_numpy(), C.y60.to_numpy()
    sh = lambda y: f"{(y[y >= 0] == 1).mean():.4f}" if (y >= 0).any() else "nan"
    return (f"{len(C):,} | {C.cscore.mean():.4f} | {hit.mean():.4f} | {np.median(w) if len(w) else np.nan:.1f} | "
            f"{w.mean() if len(w) else np.nan:.1f} | {sh(y10)} | {sh(y60)} | {int((y10 < 0).sum())} / {int((y60 < 0).sum())}")


def moves(g, month=None):
    """MOVE LEFT figures: filled | gross mean | gross median | share gross > 0 | net mean at 5 | 10 | 20 bp [| months net > 0 at 10]."""
    ok = np.isfinite(g)
    x = g[ok]
    head = f"{len(x):,} | " + (f"{x.mean():.2f} | {np.median(x):.2f} | {(x > 0).mean():.3f} | " + " | ".join(f"{x.mean() - c:.2f}" for c in COSTS)
                               if len(x) else "nan | nan | nan | " + " | ".join("nan" for _ in COSTS))
    if month is None:
        return head
    mm = pd.Series(x - GATE_COST).groupby(month[ok]).mean()
    return head + f" | {int((mm > 0).sum())} / {len(TESTS)}"


def gate(res, C):
    """(a), (b), (c) and the verdict from the results at GATE_X and the MODEL calls' MOVE LEFT gross. Returns lines and the verdict."""
    rm, ro, rh = res[("MODEL", GATE_X)], res[("OUTSIDE-LEAD", GATE_X)], res[("HL10", GATE_X)]
    a = bool(rm > ro and rm > rh)
    G = C[(C.scorer == "MODEL") & (C.target == GATE_X) & ~C.outside_lead.to_numpy(bool)]
    g = G.gross.to_numpy(float)
    ok = np.isfinite(g)
    pooled = (g[ok] - GATE_COST).mean() if ok.any() else np.nan
    b = bool(np.isfinite(pooled) and pooled > 0)
    mm = pd.Series(g[ok] - GATE_COST).groupby(G.month.to_numpy()[ok]).mean().reindex(TESTS)
    npos = int((mm > 0).sum())
    c = npos >= 2
    v = a and b and c
    L = [f"GATE (a) MODEL result {rm:.4f} vs OUTSIDE-LEAD {ro:.4f} and HL10 {rh:.4f} (at {GATE_X} a day) | {'PASS' if a else 'FAIL'}",
         f"GATE (b) MOVE LEFT, MODEL calls not OUTSIDE-LEAD, pooled net mean at {GATE_COST} bp {pooled:.2f} over {int(ok.sum()):,} filled | "
         f"{'PASS' if b else 'FAIL'}",
         "GATE (c) months with that net mean > 0: " + " ".join(f"{m} {x:.2f}" for m, x in mm.items()) + f" | {npos} / 4 | "
         f"{'PASS' if c else 'FAIL'}",
         f"VERDICT {'PASS' if v else 'FAIL'}"]
    return L, v


def main(WD, TD, OUT):
    import pyarrow.dataset as pads
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    coins = list(pd.read_parquet(os.path.join(WD, f"fold_{TESTS[0]}", f"test_{TESTS[0]}.parquet"), columns=["coin"]).coin.cat.categories)
    if len(coins) != 26:
        log(f"RECEIPT FAIL: {len(coins)} coins (want 26)"); sys.exit(2)
    import pyarrow.parquet as pq                                                     # schema check of all 8 files before any work
    for M in TESTS:
        for f, ex in ((f"stop_{shift(M, -1)}.parquet", "gap"), (f"test_{M}.parquet", "pdir")):
            have = set(pq.read_schema(os.path.join(WD, f"fold_{M}", f)).names)
            miss = [c for c in COLS + [ex] if c not in have]
            if miss:
                log(f"SCHEMA FAIL fold_{M}/{f} missing {miss}"); sys.exit(2)
    log("SCHEMA 8 walk files hold every column read")
    HD = pads.dataset(TD, format="parquet")
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - b1.S0
    log(f"RECEIPT coins 26; HL grid {n:,} seconds to {pd.to_datetime(tmax, unit='ms')}; days " +
        " ".join(f"{m} {days(m, n):.4f}" for m in [shift(TESTS[0], -1)] + TESTS))
    # HL ticks, HL10 per grid second, VN per hour (kept for the lead check)
    TK, G10, VN = {}, {}, {}
    for c in coins:
        t, px, usd = b1.load(c, "HL", None, None, HD, pads)
        P, V = b1.grid(t, px, usd, n)
        fl = b1.tick_floor(P, n)
        big, vol, _ = b1.fwd(P, V, H)
        _, vn, _, _ = b1.norms(big, vol, H, n, fl)
        del big, vol, P
        G10[c], VN[c], TK[c] = hl10(V, vn), vn, (t, px, usd)
        del V
        log(f"TICKS {c} | HL on-book trades {len(t):,} | HL10 blank share {np.isnan(G10[c]).mean():.4f} | peak {peak_gb():.1f} GB")
    C, res, rows = [], {}, {}
    for M in TESTS:
        S = shift(M, -1)
        F = os.path.join(WD, f"fold_{M}")
        Ds, bs, _ = read(os.path.join(F, f"stop_{S}.parquet"), ["gap"], coins)
        Dm, bm, _ = read(os.path.join(F, f"test_{M}.parquet"), ["pdir"], coins)
        for D, bd, m, nm in ((Ds, bs, S, "stop"), (Dm, bm, M, "test")):
            sv = D.s.to_numpy(np.int64)
            ok = (sv >= month_start(m)).all() and (sv < month_start(shift(m, 1))).all()
            log(f"FILE fold {M} {nm} {m} | rows {len(D):,} | s in month {ok} | " + (f"gap rows {int(D.gap.sum()):,}" if nm == "stop" else
                f"pdir blank {int(D.pdir.isna().sum()):,}") + f" | base_ol not blank {int(D.base_ol.notna().sum()):,} | "
                f"max s {int(sv.max()):,} (grid end {n:,}; month end {month_start(shift(m, 1)):,})")
            if not ok:
                log("FILE ROWS OUTSIDE THEIR MONTH"); sys.exit(2)
            D["hl10"] = np.concatenate([G10[c][sv[bd[j]:bd[j + 1]]] for j, c in enumerate(coins)])
        if M == TESTS[0]:                                                            # HL10 lead check: raw ticks cut at the end of s
            rng = np.random.default_rng(7)
            mx = 0.0
            for i in rng.choice(len(Dm), 200, replace=False):
                c, s = Dm.coin.iloc[i], int(Dm.s.iloc[i])
                t, _, usd = TK[c]
                lo, hi = np.searchsorted(t, (b1.S0 + s - W + 1) * 1000, "left"), np.searchsorted(t, (b1.S0 + s) * 1000 + 999, "right")
                x = usd[lo:hi].sum() / (VN[c][s // 3600] * W / H)
                y = float(Dm.hl10.iloc[i])
                if np.isfinite(x) != np.isfinite(y):
                    mx = np.inf
                elif np.isfinite(x):
                    mx = max(mx, abs(x - y) / max(abs(x), 1e-12))
            log(f"LEAD CHECK HL10 200 random {M} rows rebuilt from ticks cut at the end of s | max rel diff {mx:.3g} | "
                f"{'PASS' if mx < 1e-5 else 'FAIL'}")
            if not mx < 1e-5:
                sys.exit(2)
        dS, dM = days(S, n), days(M, n)
        sS, sM = Ds.s.to_numpy(np.int64), Dm.s.to_numpy(np.int64)
        for name, col in SCORERS:
            vS, vM = Ds[col].to_numpy(np.float64), Dm[col].to_numpy(np.float64)
            for X in TARGETS:
                T, k = threshold(sS, vS, bs, X * dS)
                ns, _ = calls(sS, vS, bs, T)
                nm_, idx = calls(sM, vM, bm, T)
                log(f"THRESH {name} | {X} a day | fold {M} | stop {S} T {T:.6g} | bisection steps {k} | stop calls {ns:,} ({ns / dS:.2f} a day) | "
                    f"test calls {nm_:,} ({nm_ / dM:.2f} a day)")
                Q = Dm.iloc[idx][["coin", "s", "y10", "y30", "y60", "next_ratio", "next_exact_ms", "outside_lead", "calm", "pdir"]].copy()
                Q["value"] = Dm[col].to_numpy()[idx]
                Q["scorer"], Q["target"], Q["month"], Q["T"] = name, X, M, T
                C.append(Q)
        rows[M] = dM
        del Ds, Dm
    C = pd.concat(C, ignore_index=True)
    C["coin"] = C.coin.astype(str)
    C["cscore"] = call_score(C.y30.to_numpy(), C.next_ratio.to_numpy(float))
    if not np.isfinite(C.next_ratio.to_numpy(float)[C.y30.to_numpy() == 1]).all():
        log("NEXT_RATIO BLANK ON A HIT"); sys.exit(2)
    # MOVE LEFT for MODEL calls
    C["side"] = np.where(C.pdir.to_numpy() >= 0.5, 1, -1)
    C["gross"] = np.nan
    mod = (C.scorer == "MODEL").to_numpy()
    for c in coins:
        m = mod & (C.coin == c).to_numpy()
        if m.any():
            t, px, _ = TK[c]
            Td = (b1.S0 + C.s.to_numpy(np.int64)[m]) * 1000 + 999
            C.loc[m, "gross"] = f1.trades(t, px, Td, Td, C.side.to_numpy(float)[m], DELAY, HOLD)[0]
    C.to_parquet(os.path.join(OUT, "calls.parquet"), index=False)
    log(f"SAVED calls.parquet rows {len(C):,}")
    # results
    log("MONTH scorer | a day | month | days | calls | calls a day | month score | hit share | warning s median | mean | y10 share | "
        "y60 share | y10 / y60 blank")
    for name, _ in SCORERS:
        for X in TARGETS:
            ms = []
            for M in TESTS:
                Q = C[(C.scorer == name) & (C.target == X) & (C.month == M)]
                ms.append(Q.cscore.mean() if len(Q) else 0.0)
                log(f"MONTH {name} | {X} | {M} | {rows[M]:.4f} | " + metrics(Q).replace(" | ", f" | {len(Q) / rows[M]:.2f} | ", 1)
                    + (" | NO CALLS: month score 0" if not len(Q) else ""))
            res[(name, X)] = float(np.mean(ms))
            log(f"RESULT {name} | {X} a day | result (mean of 4 month scores) {res[(name, X)]:.4f} | months " + " ".join(f"{x:.4f}" for x in ms)
                + " | calls a day " + " ".join(f"{len(C[(C.scorer == name) & (C.target == X) & (C.month == M)]) / rows[M]:.2f}" for M in TESTS))
    log("SPLIT scorer | a day | split | calls | score mean per call | hit share | warning s median | mean | y10 share | y60 share | "
        "y10 / y60 blank  (pooled over the 4 test months)")
    for name, _ in SCORERS:
        for X in TARGETS:
            Q = C[(C.scorer == name) & (C.target == X)]
            ol, cm = Q.outside_lead.to_numpy(bool), Q.calm.to_numpy(bool)
            for lab, m in (("ALL", np.ones(len(Q), bool)), ("OUTSIDE-LEAD yes", ol), ("OUTSIDE-LEAD no", ~ol), ("CALM yes", cm),
                           ("CALM no", ~cm)):
                log(f"SPLIT {name} | {X} | {lab} | " + metrics(Q[m]))
    log("COIN scorer | a day | coin | calls | score mean per call | hit share | warning s median | mean | y10 share | y60 share | "
        "y10 / y60 blank  (pooled; CAKE has no OKX inputs, so its OUTSIDE-LEAD score is Binance only)")
    for name, _ in SCORERS:
        for X in TARGETS:
            for c in coins:
                log(f"COIN {name} | {X} | {c} | " + metrics(C[(C.scorer == name) & (C.target == X) & (C.coin == c)]))
    log("MOVE a day | split | month | filled | gross mean bp | gross median bp | share gross > 0 | net mean at 5 | 10 | 20 bp "
        "[| months net > 0 at 10 bp]  (MODEL calls, side = up if pdir >= 0.5, entry first HL trade >= call + 2 s, hold 60 s)")
    for X in TARGETS:
        Q = C[(C.scorer == "MODEL") & (C.target == X)]
        ol, cm = Q.outside_lead.to_numpy(bool), Q.calm.to_numpy(bool)
        for lab, m in (("ALL", np.ones(len(Q), bool)), ("OUTSIDE-LEAD yes", ol), ("OUTSIDE-LEAD no", ~ol), ("CALM yes", cm), ("CALM no", ~cm),
                       ("OUTSIDE-LEAD no, CALM yes", ~ol & cm)):
            g, mo = Q.gross.to_numpy(float)[m], Q.month.to_numpy()[m]
            log(f"MOVE {X} | {lab} | pooled | " + moves(g, mo))
            for M in TESTS:
                log(f"MOVE {X} | {lab} | {M} | " + moves(g[mo == M]))
        for c in coins:
            log(f"MOVE {X} | coin {c} | pooled | " + moves(Q.gross.to_numpy(float)[(Q.coin == c).to_numpy()]))
    L, v = gate(res, C)
    for ln in L:
        log(ln)
    log("GATE calls a day per test month (at 20): " + " ; ".join(
        f"{name} " + " ".join(f"{len(C[(C.scorer == name) & (C.target == GATE_X) & (C.month == M)]) / rows[M]:.2f}" for M in TESTS)
        for name, _ in SCORERS))
    log(f"EVAL total {time.time() - t0:.0f} s | peak {peak_gb():.1f} GB")
    log("DONE")


def selftest():
    # calls: one coin, lockout from the last call (next call at least 60 s later); rows below T never block
    s = np.array([0, 30, 59, 60, 100, 130], np.int64)
    sc = np.ones(6)
    n_, idx = calls(s, sc, np.array([0, 6]), 0.5)
    assert n_ == 3 and list(idx) == [0, 3, 5], idx
    sc2 = np.array([0.1, 1, 1, 1, 1, 1])                                   # row 0 below T: first call at 30, then 100 (>= 90)
    assert list(calls(s, sc2, np.array([0, 6]), 0.5)[1]) == [1, 4]
    assert calls(s, sc, np.array([0, 6]), 0.5, cap=2) == (3, None) and calls(s, sc, np.array([0, 6]), 0.5, cap=3) == (3, None)
    # two coins are independent; nan never called
    s3 = np.array([0, 10, 0, 10], np.int64); sc3 = np.array([1, 1, np.nan, 1])
    assert list(calls(s3, sc3, np.array([0, 2, 4]), 0.5)[1]) == [0, 3]
    # threshold: 10 rows 100 s apart (no lockout), scores 0..9; cap 3 -> T = 7 (rows 7, 8, 9)
    s4 = np.arange(10, dtype=np.int64) * 100; sc4 = np.arange(10.0)
    T, _ = threshold(s4, sc4, np.array([0, 10]), 3)
    assert T == 7, T
    assert threshold(s4, sc4, np.array([0, 10]), 100)[0] == 0 and threshold(s4, sc4, np.array([0, 10]), 0.5)[0] == np.inf
    T5, _ = threshold(s4, sc4, np.array([0, 10]), 3.5)                     # cap is X x days, a decimal
    assert T5 == 7
    # days: full month = calendar days; partial month = covered days
    assert days("2026-06", 10 ** 9) == 30 and days("2026-02", 10 ** 9) == 28
    assert abs(days("2026-10", month_start("2026-10") + 13 * 86_400 + 43_200) - 13.5) < 1e-12
    # hl10: V = 1 a second, vn = 6 (60 s norm) -> 10 / (6 x 10 / 60) = 10
    V = np.ones(7200); vn = np.array([6.0, np.nan])
    h = hl10(V, vn)
    assert np.isnan(h[8]) and h[9] == 10 and h[3599] == 10 and np.isnan(h[3600]), h[[8, 9, 3599, 3600]]
    # call score
    assert np.allclose(call_score(np.array([1, 0, 1, -1]), np.array([7.5, 20.0, 7.5 * np.e, np.nan])), [1, 0, 2, 0])
    # metrics and moves
    Cm = pd.DataFrame({"y30": [1, 0], "y10": [1, -1], "y60": [1, 1], "s": np.array([0, 100], np.int32), "next_exact_ms": [(b1.S0 + 5) * 1000 + 999, -1],
                       "cscore": [1.5, 0.0]})
    assert metrics(Cm) == "2 | 0.7500 | 0.5000 | 5.0 | 5.0 | 1.0000 | 1.0000 | 1 / 0", metrics(Cm)
    assert moves(np.array([20.0, -10.0, np.nan]), np.array(["2026-07", "2026-08", "2026-07"])) == \
        "2 | 5.00 | 5.00 | 0.500 | 0.00 | -5.00 | -15.00 | 1 / 4"
    # gate: (a) needs both baselines beaten; (b) pooled; (c) 2 of 4 months
    res = {("MODEL", 20): 0.5, ("OUTSIDE-LEAD", 20): 0.4, ("HL10", 20): 0.3}
    G = pd.DataFrame({"scorer": "MODEL", "target": 20, "outside_lead": [False, False, False, True, False],
                      "gross": [30.0, 5.0, 30.0, -500.0, 1.0], "month": ["2026-07", "2026-08", "2026-09", "2026-09", "2026-10"]})
    L, v = gate(res, G)
    assert v and "6.50 over 4" in L[1] and "| 2 / 4 |" in L[2], L
    L, v = gate({**res, ("HL10", 20): 0.6}, G)
    assert not v and L[0].endswith("FAIL")
    G2 = G.assign(gross=[30.0, 5.0, 5.0, 0.0, 5.0])                       # pooled 1.25 > 0 but only July > 0
    L, v = gate(res, G2)
    assert not v and L[1].endswith("PASS") and L[2].endswith("FAIL"), L
    # trades (follow1, unchanged): entry first print >= call end + 2 s, exit first print >= entry + 60 s
    t = np.array([0, 2500, 3000, 62_000, 64_000], np.int64); px = np.array([100.0, 100, 101, 102, 103])
    g = f1.trades(t, px, np.array([999]), np.array([999]), np.array([-1.0]), DELAY, HOLD)[0]
    assert abs(g[0] - (-1) * (103 / 101 - 1) * 1e4) < 1e-9, g                # entry 3,000 (101), exit >= 63,000 -> 64,000 (103)
    print("[SE1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 5:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
