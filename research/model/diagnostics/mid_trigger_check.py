"""HL-MIDTRIG1: would the event trigger fire on the same events on MID bars instead of last-trade closes? Print-only. Rules: research/model/mid_trigger_rules.md governs.

    python -u research/model/diagnostics/mid_trigger_check.py > research/model/diagnostics/mid_trigger_check.log

The trigger is master_events.pair_events, imported and called UNCHANGED; only its module-level input arrays (V, ok, first, last, MST) are replaced by the mid bars.
No label value is read except `status` and `z0_mid` of the SEARCH label file for the R2 identity receipt. Nothing is written but the log.
"""
import sys
import types

# ---- vault guard, BEFORE any project import (the checker's condition): every read function of vault_loader raises
def _vault_read(*a, **k):
    raise RuntimeError("vault_loader read function called in HL-MIDTRIG1 (the vault is never read here)")


VSTUB = types.ModuleType("vault_loader")
VSTUB.load_vault_event_dates = _vault_read
VSTUB.load_vault_events = _vault_read
sys.modules["vault_loader"] = VSTUB

import os  # noqa: E402

for _k, _v in (("VECLIB_MAXIMUM_THREADS", "1"), ("OPENBLAS_NUM_THREADS", "1"), ("OMP_NUM_THREADS", "1"), ("OBJC_DISABLE_INITIALIZE_FORK_SAFETY", "YES")):
    os.environ[_k] = _v                                                  # fork + multithreaded BLAS can hang on macOS; set before numpy is imported

import hashlib  # noqa: E402
import json  # noqa: E402
import multiprocessing as mp  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
RESEARCH = os.path.dirname(MODEL)
sys.path[:0] = [MODEL, HERE, os.path.join(RESEARCH, "dataset")]
import harness as H  # noqa: E402
import costs_nobounce as NB  # noqa: E402  (build_tiers, epoch_min, SFX)
import s2_target_lib as L  # noqa: E402  (FILL_MAX = the label build's 5-minute limit)
import master_events as M  # noqa: E402  (the trigger; imports load the full close panel, cut below before any use)

T = os.path.join(MODEL, "logs", "profit1") + os.sep
C1 = os.path.join(MODEL, "logs", "costs1") + os.sep
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
EVENTS = os.path.join(M.OUTDIR, "events.parquet")
SH = 65536                       # key = pair_index * SH + bar_index (bars < 30,000)
SEED = 20261120
TIERS = ["least liquid third", "middle third", "most liquid third", "no tier"]
BACK, FWD = M.SEG_MIN - M.HORIZONS - 1, M.HORIZONS      # read from master_events (its log: shortest usable segment 356 bars -> BACK 335, FWD 20)
LAST_DAY = "20260711"            # last day file that may be read (the cut is 2026-07-12 00:00 UTC)
T0 = time.time()


def log(m):
    print(m, flush=True)


def pct(n, d):
    return f"{100 * n / d:.2f}%" if d else "n/a"


# ------------------------------------------------------------------ pure pieces (tested in selftest)
def stamp_to_bar(stamp_min, p0):
    """bar T closes at T + 30 min; the mid of bar T is the mid stamped T + 30 min; p0 = epoch minute of the first bar label; stamps not on the half hour give -1"""
    s = np.asarray(stamp_min, np.int64)
    b = (s - 30 - p0) // 30
    return np.where((s % 30 == 0), b, -1)


def classify(sk, mk, tol=1):
    """sk, mk: sorted unique int64 keys (pair*SH + bar). Returns cs, cm in {0 matched, 1 near, 2 only} aligned to sk and mk.
    NEAR: not matched, and a NOT-matched event of the other set at +-tol bars of the same pair."""
    ms, mm = np.isin(sk, mk), np.isin(mk, sk)
    rs, rm = sk[~ms], mk[~mm]
    ns = np.zeros(len(sk), bool)
    nm = np.zeros(len(mk), bool)
    for d in range(1, tol + 1):
        ns[~ms] |= np.isin(rs - d, rm) | np.isin(rs + d, rm)
        nm[~mm] |= np.isin(rm - d, rs) | np.isin(rm + d, rs)
    cs = np.where(ms, 0, np.where(ns, 1, 2)).astype(np.int8)
    cm = np.where(mm, 0, np.where(nm, 1, 2)).astype(np.int8)
    return cs, cm


def hole_in_window(cmiss, ja, jb, bar, back, fwd):
    """cmiss: (nbar + 1, ncoin) cumulative count of missing mids (row 0 = zeros). True if either leg has a missing mid in bars [bar - back, bar + fwd].
    back, fwd are read from master_events (BACK = SEG_MIN - HORIZONS - 1, FWD = HORIZONS): a trigger needs a NaN-free segment that reaches back FIT_BARS - 1 bars (the 336-bar fit window) and forward HORIZONS bars."""
    lo, hi = bar - back, bar + fwd + 1
    return ((cmiss[hi, ja] - cmiss[lo, ja]) > 0) | ((cmiss[hi, jb] - cmiss[lo, jb]) > 0)


def selftest():
    # classify: saved {10,20,30,40}, mid {10,21,35,50}; a saved bar 24300 of pair 0 must not be near a mid bar 0 of pair 1
    sk = np.array([10, 20, 30, 40, 24300], np.int64)
    mk = np.array([10, 21, 35, 50, SH + 0], np.int64)
    cs, cm = classify(sk, mk, 1)
    assert cs.tolist() == [0, 1, 2, 2, 2] and cm.tolist() == [0, 1, 2, 2, 2], (cs, cm)
    cs2, _ = classify(sk, np.array([10, 21, 32, 50, SH], np.int64), 2)            # broken variant (tol 2) must differ from tol 1 on bar 30
    cs1, _ = classify(sk, np.array([10, 21, 32, 50, SH], np.int64), 1)
    assert cs1.tolist() != cs2.tolist() and cs1[2] == 2 and cs2[2] == 1
    # stamp -> bar: with p0 = 0 label, the stamp 30 is the close of bar 0, 60 of bar 1, off-half-hour stamps are dropped
    assert stamp_to_bar([30, 60, 90, 45], 0).tolist() == [0, 1, 2, -1]
    broken = (np.array([30, 60]) - 0) // 30                                       # broken variant (no -30) puts the close of bar 0 on bar 1
    assert broken.tolist() == [1, 2] and stamp_to_bar([30, 60], 0).tolist() != broken.tolist()
    # hole window (BACK, FWD read from the module): a missing mid at bar + FWD and bar - BACK is inside, at bar + FWD + 1 and bar - BACK - 1 is outside; a shorter window must disagree at the edges
    back, fwd = M.SEG_MIN - M.HORIZONS - 1, M.HORIZONS
    nb, bar = 2000, 1000
    for off, want in ((fwd, True), (fwd + 1, False), (-back, True), (-back - 1, False)):
        miss = np.zeros((nb, 2), bool)
        miss[bar + off, 0] = True
        cmiss = np.vstack([np.zeros((1, 2), np.int32), np.cumsum(miss, 0).astype(np.int32)])
        got = bool(hole_in_window(cmiss, np.array([0]), np.array([1]), np.array([bar]), back, fwd)[0])
        assert got == want, (off, got, want)
        gotb = bool(hole_in_window(cmiss, np.array([0]), np.array([1]), np.array([bar]), back - 1, fwd)[0])      # broken: a one-bar-shorter back window must disagree at the back edge
        if off in (-back,):
            assert gotb != want
        gotf = bool(hole_in_window(cmiss, np.array([0]), np.array([1]), np.array([bar]), back, fwd - 1)[0])    # broken: a shorter forward window must disagree at the forward edge
        if off == fwd:
            assert gotf != want
    # bar_fill: one coin, minutes 0..40. A real mid at minute 25: stamp 30 uses it at age 5, stamp 31 (age 6) does not; a fresher real mid at 28 wins (age 2); a FUTURE mid at 33 is never used for stamp 30
    ML = np.full((1, 41), np.nan)
    SM = np.zeros((1, 41), np.uint8)
    ML[0, 25] = 1.0
    m1, a1, _ = bar_fill(ML, SM, np.array([30, 31]), 5)
    assert m1[0, 0] == 1.0 and a1[0, 0] == 5 and np.isnan(m1[1, 0]), (m1, a1)
    assert np.isfinite(bar_fill(ML, SM, np.array([31]), 6)[0][0, 0])                  # broken variant (limit 6) differs at stamp 31
    ML[0, 28] = 2.0
    m2, a2, _ = bar_fill(ML, SM, np.array([30]), 5)
    assert m2[0, 0] == 2.0 and a2[0, 0] == 2
    MF = np.full((1, 41), np.nan)
    MF[0, 33] = 9.0
    assert np.isnan(bar_fill(MF, SM, np.array([30]), 5)[0][0, 0])                     # a future mid is not used (a forward-looking variant would give 9.0)
    assert np.isfinite(bar_fill(MF, SM, np.array([30]), 5, direction=+1)[0][0, 0])    # broken variant: forward fill reads the future mid and is caught
    MP = np.full((1, 41), np.nan)
    MP[0, 25] = 1.0
    base = bar_fill(MP, SM, np.array([30]), 5)[0][0, 0]
    MP[0, 31] = 7.0                                                                    # poison: a real mid planted at S + 1 must not change the bar at S
    assert bar_fill(MP, SM, np.array([30]), 5)[0][0, 0] == base == 1.0
    assert bar_fill(MP, SM, np.array([30]), 5, direction=+1)[0][0, 0] != base          # and the forward variant is changed by it
    log("[MIDTRIG] RECEIPT R3 synthetic: matcher (+ broken tol 2 differs), stamp-to-bar (+ broken no -30 differs), 5-minute backward fill (age 5 used, age 6 not, freshest wins, future never; broken limit 6 differs), hole window edges at the module's BACK / FWD (+ broken shorter back and shorter forward windows differ): all pass")


# ------------------------------------------------------------------ the mid bars
def bar_fill(ML, SRCM, qb, lim, direction=-1):
    """ML[coin, minute] merged real log mids (NaN = none), qb[bar] = minute index of the bar's close stamp. Bar mid = the last real mid at or before the stamp, at most `lim` minutes old, BACKWARD only.
    Returns MID[bar, coin], AGE[bar, coin] (minutes, 255 if none), SRC[bar, coin]."""
    nb, nc = len(qb), ML.shape[0]
    MID = np.full((nb, nc), np.nan)
    AGE = np.full((nb, nc), 255, np.uint8)
    SRC = np.zeros((nb, nc), np.uint8)
    for a in range(lim, -1, -1):                       # oldest first, so the freshest real mid is written last and wins
        qa = qb + direction * a                        # direction +1 is the deliberately broken forward-fill variant, used only by the selftest
        v = (qa >= 0) & (qa < ML.shape[1])
        cand = ML[:, qa[v]].T
        fin = np.isfinite(cand)
        MID[v] = np.where(fin, cand, MID[v])
        AGE[v] = np.where(fin, a, AGE[v]).astype(np.uint8)
        SRC[v] = np.where(fin, SRCM[:, qa[v]].T, SRC[v])
    return MID, AGE, SRC


def load_mid(cols, p0, nbar_cut, cut_min):
    """MID[bar, coin] = log of the last real mid at or before the bar close stamp (T + 30 min), at most L.FILL_MAX minutes old, backward only.
    Real mid per minute: ctxs mid_px primary (off-minute rows dropped), G8 slim mid fallback; same merge as s2_target_build.load_matrices; day files <= LAST_DAY only, stamps < the cut.
    Returns MID, AGE, SRC (per bar), last file day read, max stamp used, G8 days missing inside the range."""
    cid = {c: i for i, c in enumerate(cols)}
    nc = len(cols)
    d0 = int((pd.Timestamp("2025-06-01") - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1))
    nmin = cut_min - d0
    ML = np.full((nc, nmin), np.nan)
    SRCM = np.zeros((nc, nmin), np.uint8)
    maxst = -1
    g8 = sorted(f for f in os.listdir(S2 + "g8_slim") if f.endswith(".parquet") and "20250601" <= f[:8] <= LAST_DAY)
    last_day = max(f[:8] for f in g8)
    for f in g8:
        d = pq.read_table(S2 + "g8_slim/" + f, columns=["coin", "minute", "mid"]).to_pandas()
        st = d["minute"].to_numpy().astype(np.int64)
        ci = d["coin"].map(cid)
        mv = d["mid"].to_numpy(float)
        ok = ci.notna().to_numpy() & (st >= d0) & (st < cut_min) & (mv > 0)
        c_, q_ = ci.to_numpy()[ok].astype(np.int64), st[ok] - d0
        ML[c_, q_] = np.log(mv[ok])
        SRCM[c_, q_] = 2
        if ok.any():
            maxst = max(maxst, int(st[ok].max()))
    cdays = sorted(f for f in os.listdir(T + "ctxs_cache") if f.endswith(".parquet") and "20250601" <= f[:8] <= LAST_DAY)
    last_day = max(last_day, max(f[:8] for f in cdays))
    for f in cdays:
        p = pd.read_parquet(T + "ctxs_cache/" + f, columns=["time", "coin", "mid_px"])
        off = (p["time"].dt.second != 0) | (p["time"].dt.microsecond != 0)
        p = p[~off]
        st = NB.epoch_min(p["time"])
        ci = p["coin"].astype(str).map(cid)
        mv = p["mid_px"].to_numpy(float)
        ok = ci.notna().to_numpy() & (st >= d0) & (st < cut_min) & (mv > 0)
        c_, q_ = ci.to_numpy()[ok].astype(np.int64), st[ok] - d0
        ML[c_, q_] = np.log(mv[ok])
        SRCM[c_, q_] = 1
        if ok.any():
            maxst = max(maxst, int(st[ok].max()))
    stamp_b = p0 + 30 * (np.arange(nbar_cut) + 1)                           # bar T closes at T + 30 min; stamp_to_bar is its inverse
    assert (stamp_to_bar(stamp_b, p0) == np.arange(nbar_cut)).all() and stamp_b.max() < cut_min
    MID, AGE, SRC = bar_fill(ML, SRCM, stamp_b - d0, L.FILL_MAX)
    present = {f[:8] for f in g8}
    rng = pd.date_range("2025-06-01", pd.Timestamp(LAST_DAY), freq="D").strftime("%Y%m%d")
    miss_g8 = [d for d in rng if d not in present]
    return MID, AGE, SRC, last_day, maxst, miss_g8, ML, SRCM, d0, stamp_b


# ------------------------------------------------------------------ the trigger, called unchanged on a replaced input
def set_input(Vn):
    M.V = Vn
    M.ok = np.isfinite(Vn)
    M.first = np.array([M.ok[:, j].argmax() for j in range(Vn.shape[1])])
    M.last = np.array([len(Vn) - 1 - M.ok[::-1, j].argmax() for j in range(Vn.shape[1])])
    M.MST = {c: np.full(len(Vn), np.nan) for c in M.cols}


def work(k):
    _, rows, nw = M.pair_events(k)
    if not rows:
        return k, None, nw
    return k, np.array([(r[1], r[2]) for r in rows], np.float64), nw


def run_all(pool_n):
    ctx = mp.get_context("fork")
    out, nan_w = {}, 0
    with ctx.Pool(pool_n) as pool:
        for q, (k, a, nw) in enumerate(pool.imap(work, range(len(M.pairs)), chunksize=8)):
            nan_w += nw
            if a is not None:
                out[k] = a
            if (q + 1) % 4000 == 0:
                log(f"[MIDTRIG]   {q + 1} pairs, {sum(len(v) for v in out.values()):,} triggers [{time.time() - T0:.0f}s]")
    assert nan_w == 0, f"{nan_w} candidate windows non-finite inside finite segments"
    ks = np.concatenate([np.full(len(v), k, np.int64) for k, v in out.items()])
    bars = np.concatenate([v[:, 0] for v in out.values()]).astype(np.int64)
    zs = np.concatenate([v[:, 1] for v in out.values()])
    key = ks * SH + bars
    o = np.argsort(key, kind="stable")
    return key[o], zs[o]


def main():
    t_start = time.time()
    selftest()
    idx = M.idx.tz_localize(None) if M.idx.tz is not None else M.idx
    cols, pairs = M.cols, M.pairs
    gap = pd.Timestamp(H.GAP_DAY).tz_convert("UTC").tz_localize(None)
    nbar_cut = int((idx + pd.Timedelta(minutes=30) < gap).sum())
    assert (idx[:nbar_cut] + pd.Timedelta(minutes=30) < gap).all() and (idx[nbar_cut:] + pd.Timedelta(minutes=30) >= gap).all()
    p0 = int((idx[0] - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1))
    cut_min = int((gap - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1))
    Vc = np.array(M.V[:nbar_cut], copy=True)
    idx = idx.copy()
    M.V = M.ok = M.panel = M.idx = None                                  # the import loaded the vault-period close panel into memory; it is discarded here, unused
    log("[MIDTRIG] NOTE: vault-period close panel loaded by the import and discarded unused (the panel runs to 2026-10-13; dropped right after the cut). No vault label or day file is read; events.parquet rows with bar >= cut are filtered at read (parquet may load those row groups before the filter).")
    log(f"[MIDTRIG] close panel {Vc.shape[0]:,} bars x {Vc.shape[1]} tickers after the cut (bars with close at or after {gap} dropped); first bar {idx[0]}, last bar {idx[nbar_cut - 1]}; {len(pairs):,} pairs")
    t0bar = idx[:nbar_cut] + pd.Timedelta(minutes=30)
    month_bar = np.asarray(t0bar.strftime("%Y-%m"))
    tb1 = pd.Timestamp(H.TEST_BLOCK_STARTS[1]).tz_convert("UTC").tz_localize(None)
    test_bar = np.asarray((t0bar >= tb1) & (t0bar < gap))
    log(f"[MIDTRIG] from master_events: SEG_MIN {M.SEG_MIN}, HORIZONS {M.HORIZONS} -> BACK {BACK}, FWD {FWD}; label-build fill limit L.FILL_MAX {L.FILL_MAX} minutes")
    log(f"[MIDTRIG] test months = t0 in [{tb1}, {gap}) (harness TEST_BLOCK_STARTS[1] .. GAP_DAY); search = t0 before {gap}")

    # ---- saved events (filtered at read)
    sv = pq.read_table(EVENTS, columns=["event_id", "pair_index", "bar_index", "z"], filters=[("bar_index", "<", nbar_cut)]).to_pandas()
    assert sv["bar_index"].max() < nbar_cut
    sv["key"] = sv["pair_index"].astype(np.int64) * SH + sv["bar_index"].astype(np.int64)
    sv = sv.sort_values("key").reset_index(drop=True)
    assert sv["key"].is_unique
    log(f"[MIDTRIG] saved events with bar < {nbar_cut}: {len(sv):,} (events.parquet, bar_index filter at read)")

    # ---- R1: trigger reproduces the saved events on the CLOSE panel (same cut), seeded sample of pairs
    set_input(Vc)
    rng = np.random.default_rng(SEED)
    samp = np.sort(rng.choice(len(pairs), 150, replace=False))
    n_ev = 0
    for k in samp:
        _, a, nw = work(int(k))
        assert nw == 0
        sk = sv[sv["pair_index"] == k]
        sk = sk[sk["bar_index"] <= nbar_cut - 21]
        if a is None:
            assert len(sk) == 0, f"pair {k}: saved events but the rerun found none"
            continue
        b = a[:, 0].astype(np.int64)
        keep = b <= nbar_cut - 21
        b, z = b[keep], a[keep, 1]
        assert len(b) == len(sk) and (np.sort(b) == sk["bar_index"].to_numpy()).all(), f"pair {k}: rerun bars differ from the saved events"
        assert np.abs(z[np.argsort(b)] - sk["z"].to_numpy()).max() < 1e-9
        n_ev += len(sk)
    log(f"[MIDTRIG] RECEIPT R1 reproduction: pair_events on the CLOSE panel (cut) for {len(samp)} seeded pairs reproduces all {n_ev:,} saved events with bar <= {nbar_cut - 21} exactly (same bars, z to 1e-9)")

    # ---- mid bars
    log(f"[MIDTRIG] loading mid bars (last real mid at or before the close stamp, at most {L.FILL_MAX} minutes old, backward only; ctxs primary, G8 slim fallback), day files <= {LAST_DAY} ...")
    MID, AGE, SRC, last_day, maxst, miss_g8, ML, SRCM, d0, stamp_b = load_mid(cols, p0, nbar_cut, cut_min)
    assert MID.shape[0] == nbar_cut and maxst < cut_min
    fin_m, fin_c = np.isfinite(MID), np.isfinite(Vc)
    anym = np.flatnonzero(fin_m.any(1))
    b_first = int(anym[0])
    log(f"[MIDTRIG] mid bars: {int(fin_m.sum()):,} finite (ctxs {int((SRC == 1).sum()):,}, G8 only {int((SRC == 2).sum()):,}); first bar with any mid {idx[b_first]} (bar {b_first}); last day file read {last_day}, max stamp used {maxst} < cut {cut_min}")
    nomid = [cols[j] for j in range(len(cols)) if not fin_m[:, j].any()]
    log(f"[MIDTRIG] tickers with no mid at all: {len(nomid)} {nomid[:20]}")
    log(f"[MIDTRIG] days in {'2025-06-01'}..{LAST_DAY} with no G8 slim file: {len(miss_g8)}: {', '.join(miss_g8)}")

    # ---- R3b on the real minute table: independent scalar recompute of filled cells, and a truncation poison
    rr = np.random.default_rng(SEED + 2)
    fb, fc = np.nonzero(np.isfinite(MID) & (AGE > 0))
    pick = rr.choice(len(fb), min(20000, len(fb)), replace=False)                  # all filled cells if there are fewer than 20,000
    bad = 0
    for i in pick:
        b_, c_ = fb[i], fc[i]
        q_ = stamp_b[b_] - d0
        want = next((a for a in range(L.FILL_MAX + 1) if q_ - a >= 0 and np.isfinite(ML[c_, q_ - a])), None)
        bad += int(want is None or want != AGE[b_, c_] or ML[c_, q_ - want] != MID[b_, c_])
    nf = int((np.isfinite(MID) & (AGE > 0)).sum())
    log(f"[MIDTRIG] RECEIPT R3b filled cells: {nf:,} bar-closes filled (age 1..{L.FILL_MAX}); independent scalar recompute from the minute table on {len(pick):,} seeded filled cells: {bad} differ from the loader")
    assert bad == 0
    nb_chk = rr.choice(nbar_cut, 400, replace=False)
    for b_ in nb_chk:
        q_ = int(stamp_b[b_] - d0)
        m_, a_, _ = bar_fill(ML[:, :q_ + 1], SRCM[:, :q_ + 1], np.array([q_]), L.FILL_MAX)      # every minute after the stamp removed
        assert np.array_equal(m_[0], MID[b_], equal_nan=True) and np.array_equal(a_[0], AGE[b_])
    log(f"[MIDTRIG] RECEIPT R3c poison: on 400 seeded bars with EVERY minute after the close stamp removed from the minute table, the bar mids and ages are identical to the loader's ({len(nb_chk)} bars x {len(cols)} tickers)")

    # ---- R2: the bar mid at t0 is the label build's entry mid
    lab = pq.read_table(S2 + "s2_labels_search.parquet", columns=["event_id", "status", "z0_mid", "test"]).to_pandas()
    lab = lab[lab["status"] == 0]
    for sname, sm in (("test months", lab["test"].to_numpy()), ("other search months", ~lab["test"].to_numpy())):
        pick = np.sort(np.random.default_rng(SEED + 1).choice(lab["event_id"].to_numpy()[sm], 10000, replace=False))
        ev2 = pq.read_table(EVENTS, columns=["event_id", "pair_index", "bar_index", "z", "beta", "alpha", "mu", "sigma"], filters=[("event_id", "in", pick.tolist())]).to_pandas()
        ev2 = ev2.merge(lab[["event_id", "z0_mid"]], on="event_id", validate="one_to_one")
        assert len(ev2) == 10000 and (ev2["bar_index"] < nbar_cut).all()
        ia = np.array([M.ix[pairs[k][0]] for k in ev2["pair_index"]])
        ib = np.array([M.ix[pairs[k][1]] for k in ev2["pair_index"]])
        bb = ev2["bar_index"].to_numpy()
        zm = (MID[bb, ia] - ev2["beta"].to_numpy() * MID[bb, ib] - ev2["alpha"].to_numpy() - ev2["mu"].to_numpy()) / ev2["sigma"].to_numpy()
        s_ = np.where(ev2["z"].to_numpy() >= 0, 1.0, -1.0)
        exact = (AGE[bb, ia] == 0) & (AGE[bb, ib] == 0)
        a32 = (s_ * zm).astype(np.float32)[exact]                             # the label column z0_mid is stored as float32: compare after rounding mine to float32
        b32 = ev2["z0_mid"].to_numpy(np.float32)[exact]
        d_ = np.abs(a32.astype(np.float64) - b32.astype(np.float64))
        ulp = np.spacing(np.abs(b32)).astype(np.float64)
        n_eq = int((a32 == b32).sum())
        nnan = int(np.isnan(d_).sum())
        src_g8 = float((SRC[bb, ia] == 2).mean())
        log(f"[MIDTRIG] RECEIPT R2 mid identity, {sname}: {len(ev2):,} seeded status-ok events, of which the bar-close mid of both legs is exact (age 0): {int(exact.sum()):,}; s*z at the bar mid vs label z0_mid on those: (label column is float32; mine rounded to float32) exactly equal on {n_eq:,}; max abs diff {np.nanmax(d_):.2e} = {np.nanmax(d_ / ulp):.2f} float32 steps; NaN (no bar mid) {nnan}; leg a mid from G8 fallback on {100 * src_g8:.1f}% of them")
        assert nnan == 0 and (d_ <= ulp).all() and exact.sum() > 9000, f"the bar mid at t0 is not the label build's entry mid ({sname})"
        del ev2
    del lab

    ja_p = np.array([M.ix[a] for a, _ in pairs])
    jb_p = np.array([M.ix[b] for _, b in pairs])
    # ---- where the mids are missing
    log("[MIDTRIG] ===== where mid bars are missing (bars from the first mid bar to the cut) =====")
    sl = slice(b_first, nbar_cut)
    mo_ = month_bar[sl]
    cell_c = fin_c[sl].sum(1)
    cell_lost = (fin_c[sl] & ~fin_m[sl]).sum(1)
    pa = np.zeros(nbar_cut - b_first, np.int64)
    pl = np.zeros(nbar_cut - b_first, np.int64)
    for i0 in range(0, len(pairs), 1000):
        a_, b_ = ja_p[i0:i0 + 1000], jb_p[i0:i0 + 1000]
        bc = fin_c[sl][:, a_] & fin_c[sl][:, b_]
        bm = fin_m[sl][:, a_] & fin_m[sl][:, b_]
        pa += bc.sum(1)
        pl += (bc & ~bm).sum(1)
    for mo in sorted(set(mo_)):
        m = mo_ == mo
        log(f"[MIDTRIG] {mo}: coin-bar cells with a close {int(cell_c[m].sum()):,}, no mid {int(cell_lost[m].sum()):,} ({pct(int(cell_lost[m].sum()), int(cell_c[m].sum()))}); pair-bars with both closes {int(pa[m].sum()):,}, lost for lack of a mid {int(pl[m].sum()):,} ({pct(int(pl[m].sum()), int(pa[m].sum()))})")
    fm = fin_m[sl]
    fl = fm & (AGE[sl] > 0)
    for nm_, mm_ in (("test months", test_bar[sl]), ("other search months", ~test_bar[sl])):
        log(f"[MIDTRIG] bar-closes with a mid, {nm_}: {int(fm[mm_].sum()):,}; filled from an earlier minute (age 1..{L.FILL_MAX}) {int(fl[mm_].sum()):,} ({pct(int(fl[mm_].sum()), int(fm[mm_].sum()))}); real at the stamp {int((fm[mm_] & ~fl[mm_]).sum()):,}")
    sc_ = SRC[sl]
    for mo in sorted(set(mo_)):
        m = mo_ == mo
        nm_c = int((fm[m] & (sc_[m] == 1)).sum())
        nm_g = int((fm[m] & (sc_[m] == 2)).sum())
        fl_c = int((fl[m] & (sc_[m] == 1)).sum())
        fl_g = int((fl[m] & (sc_[m] == 2)).sum())
        nlost = int((fin_c[sl][m] & ~fm[m]).sum())
        log(f"[MIDTRIG] {mo}: bar-closes with a mid {int(fm[m].sum()):,}, filled (age 1..{L.FILL_MAX}) {int(fl[m].sum()):,} ({pct(int(fl[m].sum()), int(fm[m].sum()))}); still missing where a close exists {nlost:,} ({pct(nlost, int(fin_c[sl][m].sum()))}); by source: ctxs {nm_c:,} (filled {fl_c:,}, {pct(fl_c, nm_c)}), G8 {nm_g:,} (filled {fl_g:,}, {pct(fl_g, nm_g)})")
    log(f"[MIDTRIG] ALL: pair-bars with both closes {int(pa.sum()):,}, lost for lack of a mid {int(pl.sum()):,} ({pct(int(pl.sum()), int(pa.sum()))})")

    del ML, SRCM                                                         # the minute table is no longer needed (frees about 1 GB before the pool forks)
    # ---- the mid run
    set_input(MID)
    log(f"[MIDTRIG] running pair_events UNCHANGED on the mid bars over {len(pairs):,} pairs ({int(os.environ.get('NPROC', 6))} processes) ...")
    mk, mz = run_all(int(os.environ.get("NPROC", 6)))
    assert (mk % SH).max() < nbar_cut - 20
    log(f"[MIDTRIG] mid-bar triggers: {len(mk):,} [{time.time() - t_start:.0f}s]")

    # ---- window
    lo_b, hi_b = b_first + BACK, nbar_cut - 21
    first_mid_trig = int((mk % SH).min())
    assert first_mid_trig >= lo_b, f"a mid-bar trigger at bar {first_mid_trig} is earlier than b_first + BACK = {lo_b}"
    log(f"[MIDTRIG] first mid-bar trigger bar {first_mid_trig} (t0 {t0bar[first_mid_trig]}); b_first + BACK = {lo_b}")
    sb = sv["bar_index"].to_numpy()
    in_s = (sb >= lo_b) & (sb <= hi_b)
    log(f"[MIDTRIG] comparison window: bars {lo_b} .. {hi_b} (t0 {t0bar[lo_b]} .. {t0bar[hi_b]}); saved events before it (the segment cannot be long enough) {int((sb < lo_b).sum()):,}, after it (last 20 bars) {int((sb > hi_b).sum()):,}, inside {int(in_s.sum()):,}")
    sk, sz = sv["key"].to_numpy()[in_s], sv["z"].to_numpy()[in_s]
    mb = mk % SH
    in_m = (mb >= lo_b) & (mb <= hi_b)
    mk, mz = mk[in_m], mz[in_m]
    log(f"[MIDTRIG] mid-bar triggers inside the window {len(mk):,}; saved events inside the window {len(sk):,}")
    cs, cm = classify(sk, mk, 1)

    # ---- tiers (labelled NOT point-in-time)
    cj = json.load(open(C1 + "costs_analysis_conservative.json"))
    runs = [pd.read_parquet(f"{T}trades_q0.01_stopnone_fee{fee}{NB.SFX[('test', mo)]}.parquet", columns=["t0", "exit_time"]) for mo in (10, 20) for fee in ("maker", "taker")]
    rng_ = (min(int(NB.epoch_min(r["t0"]).min()) for r in runs), max(int(NB.epoch_min(r["exit_time"]).max()) for r in runs))
    tier_of = NB.build_tiers("test", list(cols), cj["tier_coins"]["test"], rng_)
    o3 = {n: i for i, n in enumerate(TIERS[:3])}
    ptier = np.full(len(pairs), 3, np.int8)
    for k, (a, b) in enumerate(pairs):
        ta, tb = tier_of.get(a), tier_of.get(b)
        if isinstance(ta, str) and isinstance(tb, str):
            ptier[k] = min(o3[ta], o3[tb])
    log(f"[MIDTRIG] pair tiers (less liquid leg; test-period mapping, NOT point-in-time): " + ", ".join(f"{TIERS[i]} {int((ptier == i).sum()):,}" for i in range(4)))

    # ---- hole split of the close-only events
    cmiss = np.vstack([np.zeros((1, len(cols)), np.int32), np.cumsum(~fin_m, axis=0).astype(np.int32)])
    s_pair, s_bar = sk // SH, sk % SH
    m_pair, m_bar = mk // SH, mk % SH
    hole = hole_in_window(cmiss, ja_p[s_pair], jb_p[s_pair], s_bar, BACK, FWD)
    s_month, s_test, s_tier = month_bar[s_bar], test_bar[s_bar], ptier[s_pair]
    m_month, m_test, m_tier = month_bar[m_bar], test_bar[m_bar], ptier[m_pair]

    def line(name, ms, mm):
        n, nm_ = int(ms.sum()), int(mm.sum())
        a0, a1, a2 = (int((ms & (cs == c)).sum()) for c in (0, 1, 2))
        h = int((ms & (cs == 2) & hole).sum())
        b0, b1, b2 = (int((mm & (cm == c)).sum()) for c in (0, 1, 2))
        log(f"[MIDTRIG] {name}: SAVED {n:,}: matched {a0:,} ({pct(a0, n)}), near +-1 {a1:,} ({pct(a1, n)}), close-only {a2:,} ({pct(a2, n)}; of which mid hole in the window {h:,} ({pct(h, n)}), mids present {a2 - h:,} ({pct(a2 - h, n)})) | "
            f"MID {nm_:,}: matched {b0:,} ({pct(b0, nm_)}), near +-1 {b1:,} ({pct(b1, nm_)}), mid-only {b2:,} ({pct(b2, nm_)})")

    allS, allM = np.ones(len(sk), bool), np.ones(len(mk), bool)
    log("[MIDTRIG] ===== overall =====")
    line("ALL search", allS, allM)
    log("[MIDTRIG] ===== test months vs other months =====")
    line("test months", s_test, m_test)
    line("other months", ~s_test, ~m_test)
    log("[MIDTRIG] ===== by month =====")
    for mo in sorted(set(s_month) | set(m_month)):
        line(mo + (" (test)" if test_bar[month_bar == mo].all() else (" (part test)" if test_bar[month_bar == mo].any() else "")), s_month == mo, m_month == mo)
    log("[MIDTRIG] ===== by liquidity tier (NOT point-in-time) =====")
    for i in range(4):
        line(f"{TIERS[i]} | all", s_tier == i, m_tier == i)
        line(f"{TIERS[i]} | test months", (s_tier == i) & s_test, (m_tier == i) & m_test)
        line(f"{TIERS[i]} | other months", (s_tier == i) & ~s_test, (m_tier == i) & ~m_test)

    # ---- ratio of |z| at the trigger bar for matched events
    q = [0, 1, 5, 25, 50, 75, 95, 99, 100]
    mi = np.searchsorted(mk, sk[cs == 0])
    assert (mk[mi] == sk[cs == 0]).all()
    zc, zmm = sz[cs == 0], mz[mi]
    ratio = np.abs(zmm) / np.abs(zc)
    ts = s_test[cs == 0]
    log("[MIDTRIG] ===== |z_mid| / |z_close| at the trigger bar, matched events =====")
    for nm, m in (("all matched", np.ones(len(ratio), bool)), ("test months", ts), ("other months", ~ts)):
        r = ratio[m]
        log(f"[MIDTRIG] {nm}: n {len(r):,}; quantiles {q}: {np.round(np.percentile(r, q), 4).tolist()}; within +-5% of 1: {pct(int((np.abs(r - 1) <= 0.05).sum()), len(r))}; within +-10%: {pct(int((np.abs(r - 1) <= 0.10).sum()), len(r))}; same sign {pct(int((np.sign(zc[m]) == np.sign(zmm[m])).sum()), len(r))}")

    # ---- per-event class file (planner, 2026-11-20): one row per saved search event (class of the saved event) and per mid-bar-only event
    ev_in = sv["event_id"].to_numpy()[in_s]
    assert len(ev_in) == len(sk)
    cls_s = np.where(cs == 0, "matched", np.where(cs == 1, "near", np.where(hole, "close_only_hole", "close_only_mids_present")))
    outside = sv.loc[~in_s, ["event_id", "pair_index", "bar_index"]]
    CL = pd.concat([
        pd.DataFrame({"event_id": ev_in.astype(np.int64), "pair_index": (sk // SH).astype(np.int32), "bar_index": (sk % SH).astype(np.int32), "class": cls_s}),
        pd.DataFrame({"event_id": outside["event_id"].to_numpy(np.int64), "pair_index": outside["pair_index"].to_numpy(np.int32), "bar_index": outside["bar_index"].to_numpy(np.int32), "class": "outside_window"}),
        pd.DataFrame({"event_id": np.full(len(mk), -1, np.int64), "pair_index": (mk // SH).astype(np.int32), "bar_index": (mk % SH).astype(np.int32), "class": np.where(cm == 2, "mid_only", np.where(cm == 1, "mid_near", "mid_matched"))}),
    ], ignore_index=True)
    sv_rows = CL[CL["event_id"] >= 0]
    assert sv_rows["event_id"].is_unique and len(sv_rows) == len(sv) and set(sv_rows["event_id"]) == set(sv["event_id"])
    cnt = CL["class"].value_counts()
    assert int(cnt["matched"]) == int((cs == 0).sum()) and int(cnt["near"]) == int((cs == 1).sum()) and int(cnt["close_only_mids_present"] + cnt["close_only_hole"]) == int((cs == 2).sum()) and int(cnt["mid_only"]) == int((cm == 2).sum())
    out_path = S2 + "midtrig1_class.parquet"
    CL.to_parquet(out_path, index=False)
    log(f"[MIDTRIG] CLASS FILE {out_path} (sha256 {hashlib.sha256(open(out_path, 'rb').read()).hexdigest()[:12]}): {len(CL):,} rows, every saved event with bar < the cut exactly once (event_id unique, set equal to the saved events); counts " + ", ".join(f"{k} {int(v):,}" for k, v in cnt.items()) + "; mid-bar events have event_id -1")
    # ---- R4 vault guard
    assert sys.modules["vault_loader"] is VSTUB
    assert max(int(sk.max() % SH), int(mk.max() % SH)) < nbar_cut and last_day <= LAST_DAY and maxst < cut_min
    log(f"[MIDTRIG] RECEIPT R4 vault guard: sys.modules['vault_loader'] is the stub (never called); last day file read {last_day} <= {LAST_DAY}; max stamp used {maxst} < cut {cut_min}; max bar used {max(int(sk.max() % SH), int(mk.max() % SH))} < {nbar_cut}; the vault label file was not opened; events.parquet rows with bar >= cut were filtered at read (parquet may load those row groups before the filter); vault-period close panel loaded by the import and discarded unused")
    log("[MIDTRIG] CAVEATS: a bar mid is one snapshot at the close minute and a close is the last trade of the half hour (different prices by construction); a bar mid is the last real mid at or before the close stamp (at most 5 minutes old, backward only); older than that it is missing and breaks the NaN-free segment; tiers are test-period labels, not point-in-time; mid-only events carry no label or outcome here; near is counted from each side separately (no one-to-one assignment).")
    log(f"[MIDTRIG] done in {time.time() - t_start:.0f}s. No label value, return or y was printed; nothing but this log and the per-event class file (midtrig1_class.parquet, no label value in it) was written.")


if __name__ == "__main__":
    main()
