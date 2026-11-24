"""HL-FUND1: does funding at entry predict funding paid, and does skipping adverse funding help? TEST MONTHS ONLY. Brief: docs/prompts/HL_FUND1_FUNDING_FILTER.md (its readout is the decision rule).
Descriptive: decides nothing, no refit, local, no AWS, no saved file changed. The vault label file is never opened.

ENTRY ESTIMATE (no look-ahead)  per leg, r_leg = the realised hourly rate of the last fundingHistory print whose RAW stamp is <= t0 (same fundinghist cache and the same hour slot as the label build: time floored to the hour,
  duplicates dropped keeping the first row). The raw stamps are NOT on the hour (checker: median 0.04 s after the hour, up to 888 s), so the usable test is on the RAW stamp, never on the floored hour: a print stamped
  after t0 is never read, and for t0 on the hour the current hour's print (stamped hour + a fraction of a second or more) is unusable, so that leg falls back to the previous hour's print. A print is also unusable if
  t0 - raw stamp > 7200 s (2 h). Missing = no usable print (counted by cause: a coin with no fundinghist file, whose leg the label pays 0 funding; no usable print within 2 h); missing events are in neither the kept nor the skipped set.
  The REALISED funding (receipt, hours paid) keeps the label's floor-to-the-hour rule, which is the correct rule for payment. Pair estimate per hour (bp of N = 1, positive = the pair receives):
      f_hat_bp_per_h = 1e4 x sum over legs of ( - dir_leg x r_leg x w_leg ),  dir_a = -1 if z >= 0 else +1, dir_b = (+1 if z >= 0 else -1) x sign(beta), w = wa / wb   (the label build's sign: s2_target_lib.funding_bp)
  f_hat_10h = 10 x f_hat_bp_per_h, the estimate at the maximum hold (minute 600).
RECEIPT   on 10,000 seeded events the stored funding_bp is recomputed by a scalar loop from the RAW per-coin fundinghist files (label rule: boundaries H with floor_hour(t0) < H <= exit stamp, missing hours pay 0, a coin with no file
  pays 0) and must match the stored value to the float32 tolerance (1e-3 bp). This confirms the sign, the hour indexing and the loader.
PREDICTION  per group, Pearson and Spearman correlation of f_hat_bp_per_h with realised funding_bp, and with realised funding_bp / hours held (hours held = number of boundaries paid, known only after the trade: descriptive;
  events with 0 hours are left out of the per-hour line and counted); then n, mean realised funding_bp and mean y_taker by DECILE of f_hat_bp_per_h (decile 1 = most adverse; ties by a seeded random key).
FILTER    skip an event if f_hat_10h < threshold. HEADLINE -10 bp; sensitivity 0, -5, -20. Groups: ALL (reference) and the step C top 1% (built as size1_top1.py; n 30,434 receipt). Per group and threshold:
  kept n and share of the group, kept mean y_taker with a 7-day-block and a day-block 95% interval (step B resamples: days of t0 from TEST_BLOCK_STARTS[1], 7-day blocks = day // 7, pooled sum / sum, B 2,000, seed 20261120),
  folds with mean > 0 of 7, skipped n and mean y_taker, and the change of the kept mean against the unfiltered group mean (all events of the group, missing included) and against the group's events that have an estimate.
  4 thresholds x 2 groups = 8 cells examined; no correction; one good threshold is not a finding. Anything kept forward is scored on the vault only at the end of the plan.
CAVEATS   the step C picks come from the capped refit folds; per-event equal-weighted; hours held are known only after the trade; for t0 on the hour the current hour's print is stamped after t0 and is not used (previous hour's print instead).
"""
import hashlib
import math
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import s2_target_stepb as SB  # noqa: E402  (load, rank_within_fold, block_bootstrap, interval, constants; importing opens no data file)
import size1_dislocation as S1D  # noqa: E402  (log, sha, T = the profit1 folder)
import harness as H  # noqa: E402

log, sha = S1D.log, S1D.sha
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
S2C = os.path.join(MODEL, "logs", "s2c") + os.sep
FUND = S1D.T + "fundinghist_cache" + os.sep
FOLDS = range(1, 8)
BLOCK, B, SEED = SB.BLOCK, SB.B, SB.SEED
THRESHOLDS = [-10.0, 0.0, -5.0, -20.0]        # headline first
MAX_AGE_S = 7200
HOLD_H = 10
N_RECEIPT = 10000


# ------------------------------------------------------------------ pure functions (self-tested)
def entry_estimate(FR, RT, ci, t0s, hbase):
    """FR[c, j] = hourly rate of the print in hour slot hbase + j (NaN = none); RT[c, j] = that print's RAW stamp in epoch seconds. A print is usable at t0 (epoch seconds) only if its RAW stamp
    is <= t0 and t0 - stamp <= MAX_AGE_S. Takes the latest usable slot (slots floor-hour, floor-1, floor-2). Returns (rate, slots back used; -1 where none)."""
    hq = t0s // 3600
    out = np.full(len(ci), np.nan)
    used = np.full(len(ci), -1, np.int64)
    for j in range(0, MAX_AGE_S // 3600 + 1):
        r = FR[ci, hq - j - hbase]
        st = RT[ci, hq - j - hbase]
        usable = np.isfinite(r) & np.isfinite(st) & (st <= t0s) & ((t0s - st) <= MAX_AGE_S)
        take = np.isnan(out) & usable
        out[take] = r[take]
        used[take] = j
    return out, used


def pair_rate_bp(ra, rb, dir_a, dir_b, wa, wb):
    return 1e4 * (-dir_a * ra * wa - dir_b * rb * wb)


def self_tests():
    hb = 100
    nan = np.nan
    FR = np.full((1, 12), nan)
    RT = np.full((1, 12), nan)

    def put(h, off_s, rate):
        FR[0, h - hb] = rate
        RT[0, h - hb] = h * 3600 + off_s
    ci = np.array([0])
    # t0 on the hour 105:00: the hour-105 print is stamped 0.04 s AFTER t0 -> unusable; the hour-104 print (60 min old) is used
    put(105, 0.04, 0.0001)
    put(104, 0.04, 0.0002)
    r, u = entry_estimate(FR, RT, ci, np.array([105 * 3600]), hb)
    assert r[0] == 0.0002 and u[0] == 1, (r, u)
    # broken variant (the floored-hour rule) would take the hour-105 print: caught
    assert FR[0, 105 - hb] != r[0]
    # t0 at 105:30: the hour-105 print stamped 888 s late is still before t0 -> usable
    FR[:] = nan
    RT[:] = nan
    put(105, 888.0, 0.0001)
    put(104, 0.04, 0.0002)
    r, u = entry_estimate(FR, RT, ci, np.array([105 * 3600 + 1800]), hb)
    assert r[0] == 0.0001 and u[0] == 0
    # the same print is unusable at 105:00 (stamped 888 s after t0) and the previous print is used
    r, u = entry_estimate(FR, RT, ci, np.array([105 * 3600]), hb)
    assert r[0] == 0.0002 and u[0] == 1
    # a print stamped after t0 is never used, even if it is the nearest
    FR[:] = nan
    RT[:] = nan
    put(106, 0.04, 0.0003)
    r, u = entry_estimate(FR, RT, ci, np.array([105 * 3600 + 1800]), hb)
    assert np.isnan(r[0]) and u[0] == -1
    # the 2 h limit on RAW stamps: a print stamped 7200 s before t0 is usable, 7200.04 s is not
    FR[:] = nan
    RT[:] = nan
    put(103, 0.0, 0.0005)
    assert entry_estimate(FR, RT, ci, np.array([105 * 3600]), hb)[0][0] == 0.0005
    FR[:] = nan
    RT[:] = nan
    put(103, -0.04 + 0.04, 0.0005)
    RT[0, 103 - hb] = 103 * 3600 - 0.04          # stamped 0.04 s before the hour slot -> 7200.04 s old at 105:00
    assert np.isnan(entry_estimate(FR, RT, ci, np.array([105 * 3600]), hb)[0][0])
    # sign: a long leg (dir +1) pays a positive rate, a short leg receives it
    assert abs(pair_rate_bp(0.0001, 0.0001, 1.0, 1.0, 0.5, 0.5) + 1.0) < 1e-9
    assert abs(pair_rate_bp(0.0001, 0.0001, -1.0, 1.0, 0.5, 0.5)) < 1e-9
    assert abs(pair_rate_bp(0.0001, 0.0001, -1.0, -1.0, 0.5, 0.5) - 1.0) < 1e-9
    # filter is strict: f_hat_10h exactly at the threshold is kept
    f = np.array([-10.5, -10.0, -9.5])
    assert list(f < -10.0) == [True, False, False]
    log("[FUND1] self-tests passed (raw-stamp rule): at t0 on the hour a print stamped 0.04 s later is unusable and the previous hour's print is used (a floored-hour variant would take it); a print stamped 888 s after the hour is usable at hour:30 and unusable at the hour; "
        "a print after t0 is never used; the 2 h limit holds on raw stamps (7200 s usable, 7200.04 s not); sign: a long leg pays a positive rate, a short leg receives it; the filter is strict (< threshold)")


def parse(path, pat):
    m = [re.search(pat, l) for l in open(path).read().splitlines()]
    m = [x for x in m if x]
    assert m, (path, pat)
    return m[0]


def load_fr(coins, hbase, nh):
    """rate and RAW stamp (epoch seconds) per coin and hour slot; slot rule as the label build (floor to the hour, drop duplicates keeping the first row). Also counts prints whose raw offset after the hour exceeds 60 s."""
    FR = np.full((len(coins), nh), np.nan)
    RT = np.full((len(coins), nh), np.nan)
    has = np.zeros(len(coins), bool)
    n_prints = n_late = 0
    max_off = 0.0
    for i, c in enumerate(coins):
        f = FUND + f"{c}.parquet"
        if not os.path.exists(f):
            continue
        d = pd.read_parquet(f, columns=["time", "fundingRate"])
        d["time"] = pd.to_datetime(d["time"], utc=True)
        d["slot"] = d["time"].dt.floor("h")
        d = d.drop_duplicates("slot")
        h = (d["slot"] - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().to_numpy() // 3600 - hbase
        raw = (d["time"] - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().to_numpy()
        ok = (h >= 0) & (h < nh)
        hi = h[ok].astype(np.int64)
        FR[i, hi] = d["fundingRate"].to_numpy(float)[ok]
        RT[i, hi] = raw[ok]
        off = raw[ok] - (hi + hbase) * 3600
        n_prints += int(ok.sum())
        n_late += int((off > 60).sum())
        max_off = max(max_off, float(off.max()) if ok.any() else 0.0)
        has[i] = True
    return FR, RT, has, n_prints, n_late, max_off


def main():
    log(f"[FUND1] script sha256 {sha(__file__)}; size1_dislocation.py {sha(os.path.join(HERE, 'size1_dislocation.py'))}")
    self_tests()
    L, has_p = SB.load()
    L = L[(L["status"] == 0).to_numpy()].reset_index(drop=True)
    n_ok = len(L)
    # ---- step C top 1% (as size1_top1.py / midpicks1.py)
    P = pd.concat([pd.read_csv(S2C + f"fold{k}_test_predictions.csv", usecols=["event_id", "pred"]) for k in FOLDS], ignore_index=True)
    assert P["event_id"].is_unique and P["pred"].notna().all()
    L = L.merge(P, on="event_id", how="left", validate="one_to_one")
    assert L["pred"].notna().all() and len(P) == n_ok
    rng = np.random.default_rng(SB.SEED)
    rank_c = np.full(n_ok, -1, np.int64)
    nf_c = np.zeros(n_ok, np.int64)
    for k in FOLDS:
        ix = np.flatnonzero((L["fold"] == k).to_numpy())
        ix = ix[np.argsort(L["event_id"].to_numpy()[ix], kind="stable")]
        rank_c[ix] = SB.rank_within_fold(L["pred"].to_numpy()[ix], rng)
        nf_c[ix] = len(ix)
    assert (rank_c >= 0).all()
    L["top_c"] = rank_c < np.ceil(0.01 * nf_c)
    y = L["y_taker"].to_numpy(np.float64)
    m = parse(os.path.join(HERE, "s2c_readout.log"), r"top 1% by the step C prediction: n ([\d,]+); mean ([+-]?[\d.]+) bp")
    assert int(L["top_c"].sum()) == int(m.group(1).replace(",", "")) and abs(y[L["top_c"].to_numpy()].mean() - float(m.group(2))) < 5e-3
    log(f"[FUND1] RECEIPT groups: ALL labelled test events {n_ok:,}; step C top 1% {int(L['top_c'].sum()):,} with mean y_taker {y[L['top_c'].to_numpy()].mean():.3f} (equal to s2c_readout.log)")

    # ---- geometry from the saved events, exit stamp from the label file
    E = H.load_search_events(columns=["z", "beta", "ticker_a", "ticker_b"])[["z", "beta", "ticker_a", "ticker_b"]]
    L = L.merge(E, left_on="event_id", right_index=True, how="left", validate="one_to_one")
    del E
    assert L["z"].notna().all() and L["beta"].notna().all()
    ex = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=["event_id", "exit_k"])
    L = L.merge(ex, on="event_id", how="left", validate="one_to_one")
    del ex
    assert (L["exit_k"] > 0).all(), "a labelled event without an exit stamp"
    z, beta = L["z"].to_numpy(float), L["beta"].to_numpy(float)
    dir_a = np.where(z >= 0, -1.0, 1.0)
    dir_b = np.where(z >= 0, 1.0, -1.0) * np.where(beta >= 0, 1.0, -1.0)
    wa = 1.0 / (1.0 + np.abs(beta))
    wb = 1.0 - wa
    assert float(np.abs(wa - L["wa"].to_numpy(float)).max()) < 1e-5
    t0m = ((L["t0"] - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds() // 60).to_numpy().astype(np.int64)
    exm = t0m + L["exit_k"].to_numpy().astype(np.int64)
    coins = sorted(set(L["ticker_a"]) | set(L["ticker_b"]))
    cid = {c: i for i, c in enumerate(coins)}
    ia, ib = L["ticker_a"].map(cid).to_numpy().astype(np.int64), L["ticker_b"].map(cid).to_numpy().astype(np.int64)
    hbase = int(t0m.min() // 60) - 6
    nh = int(exm.max() // 60) - hbase + 2
    FR, RT, has, n_prints, n_late, max_off = load_fr(coins, hbase, nh)
    nofile = [c for c, h_ in zip(coins, has) if not h_]
    log(f"[FUND1] fundinghist: {int(has.sum())} of {len(coins)} coins of the test events have a file; without a file: {nofile}; hour axis {nh:,} hours from epoch hour {hbase}")
    log(f"[FUND1] raw print stamps in the files used (hour axis range): {n_prints:,} prints; offset after their hour slot: {n_late:,} prints above 60 s ({100 * n_late / max(n_prints, 1):.3f}%), maximum {max_off:.1f} s; none is stamped before its slot (true by construction: the slot is the floor of the stamp). "
        f"A coin with no file: the label pays 0 funding for that leg; here the estimate is missing.")

    # ---- RECEIPT: scalar recompute of the stored funding_bp from the RAW files, label rule
    rs = np.random.default_rng(SEED).choice(n_ok, N_RECEIPT, replace=False)
    raw = {}

    def rate_series(c):
        if c not in raw:
            f = FUND + f"{c}.parquet"
            if not os.path.exists(f):
                raw[c] = None
            else:
                d = pd.read_parquet(f, columns=["time", "fundingRate"])
                d["time"] = pd.to_datetime(d["time"], utc=True).dt.floor("h")
                raw[c] = d.drop_duplicates("time").set_index("time")["fundingRate"]
        return raw[c]
    worst = 0.0
    for i in rs:
        tot = 0.0
        for coin, d_, w_ in ((L["ticker_a"].iat[i], dir_a[i], wa[i]), (L["ticker_b"].iat[i], dir_b[i], wb[i])):
            s = rate_series(coin)
            if s is None:
                continue
            h1, h2 = t0m[i] // 60 + 1, exm[i] // 60
            for hh in range(h1, h2 + 1):
                ts = pd.Timestamp(hh * 3600, unit="s", tz="UTC")
                if ts in s.index:
                    tot += -d_ * float(s.loc[ts]) * w_
        worst = max(worst, abs(1e4 * tot - float(L["funding_bp"].iat[i])))
    log(f"[FUND1] RECEIPT funding: scalar recompute from the raw fundinghist files on {N_RECEIPT:,} seeded events; max |recomputed - stored funding_bp| = {worst:.3e} bp (tolerance 1e-3)")
    assert worst <= 1e-3, "the funding rule is not reproduced"
    del raw

    # ---- entry estimate
    t0s = t0m * 60
    ra, ua = entry_estimate(FR, RT, ia, t0s, hbase)
    rb, ub = entry_estimate(FR, RT, ib, t0s, hbase)
    on_hour = (t0m % 60) == 0
    prev = on_hour & ((ua >= 1) | (ub >= 1))
    log(f"[FUND1] t0 on the hour: {int(on_hour.sum()):,} of {n_ok:,} events ({100 * on_hour.mean():.1f}%); of these {int(prev.sum()):,} used the previous hour's print for at least one leg (the current hour's print is stamped after t0); "
        f"t0 at :30 events whose estimate used the current-hour print on both legs: {int((~on_hour & (ua == 0) & (ub == 0)).sum()):,} of {int((~on_hour).sum()):,}")
    miss_nofile = ~has[ia] | ~has[ib]
    miss_gap = ~miss_nofile & (np.isnan(ra) | np.isnan(rb))
    est_ok = ~miss_nofile & ~miss_gap
    fh = np.full(n_ok, np.nan)
    fh[est_ok] = pair_rate_bp(ra[est_ok], rb[est_ok], dir_a[est_ok], dir_b[est_ok], wa[est_ok], wb[est_ok])
    f10 = fh * HOLD_H
    log(f"[FUND1] entry estimate: events {n_ok:,}; estimate available {int(est_ok.sum()):,} ({100 * est_ok.mean():.2f}%); missing: coin with no file {int(miss_nofile.sum()):,}, no print within 2 h {int(miss_gap.sum()):,}")
    for gname, gm in (("ALL", np.ones(n_ok, bool)), ("step C top 1%", L["top_c"].to_numpy())):
        log(f"[FUND1]   {gname}: n {int(gm.sum()):,}; estimate available {int((est_ok & gm).sum()):,}; missing no file {int((miss_nofile & gm).sum()):,}; missing no print {int((miss_gap & gm).sum()):,}")
    fund = L["funding_bp"].to_numpy(np.float64)
    hours = np.maximum(exm // 60 - (t0m // 60 + 1) + 1, 0)
    log(f"[FUND1] f_hat_bp_per_h over events with an estimate: mean {np.nanmean(fh):.4f}, median {np.nanmedian(fh):.4f}, p1 {np.nanpercentile(fh, 1):.3f}, p99 {np.nanpercentile(fh, 99):.3f} bp/h; realised funding_bp mean {fund[est_ok].mean():.3f}; hours held mean {hours[est_ok].mean():.2f}")

    # ---- bootstrap setup
    day = (L["t0"].dt.floor("D") - H.TEST_BLOCK_STARTS[1]).dt.days.to_numpy()
    nd = int(day.max()) + 1
    nbk = math.ceil(nd / BLOCK)
    mb = parse(os.path.join(HERE, "s2c_readout.log"), r"bootstrap: (\d+) UTC days from [\d-]+, (\d+) blocks of")
    assert nd == int(mb.group(1)) and nbk == int(mb.group(2)), (nd, nbk, mb.groups())
    brng = np.random.default_rng(SEED)
    idx_day = brng.integers(0, nd, (B, nd))
    idx_blk = brng.integers(0, nbk, (B, nbk))
    fold = L["fold"].to_numpy()
    log(f"[FUND1] RECEIPT resamples: {nd} days and {nbk} blocks equal the s2c_readout.log bootstrap line; B {B}, seed {SEED}")

    def interval_line(name, mk):
        yy = y[mk]
        n = len(yy)
        if n == 0:
            return f"{name}: n 0"
        S_b = np.bincount(day[mk] // BLOCK, weights=yy, minlength=nbk)
        N_b = np.bincount(day[mk] // BLOCK, minlength=nbk).astype(float)
        S_d = np.bincount(day[mk], weights=yy, minlength=nd)
        N_d = np.bincount(day[mk], minlength=nd).astype(float)
        lo7, hi7 = SB.interval(SB.block_bootstrap(S_b, N_b, idx_blk))
        lod, hid = SB.interval(SB.block_bootstrap(S_d, N_d, idx_day))
        fm = [float(y[mk & (fold == k)].mean()) if (mk & (fold == k)).any() else float("nan") for k in FOLDS]
        pos = sum(1 for v in fm if v > 0)
        return (f"{name}: n {n:,}; mean y_taker {yy.mean():+.2f} bp; 7-day-block 95% [{lo7:+.2f}, {hi7:+.2f}]; day-block 95% [{lod:+.2f}, {hid:+.2f}]; folds with mean > 0: {pos} of 7 "
                f"(folds 1..7: {', '.join('n/a' if v != v else f'{v:+.1f}' for v in fm)})")

    groups = [("ALL labelled test events (reference)", np.ones(n_ok, bool)), ("STEP C top 1% (y_taker refit)", L["top_c"].to_numpy())]
    log("[FUND1] ===== PREDICTION: does the entry estimate predict the funding paid? (bp of the trade's money) =====")
    tie = np.random.default_rng(SEED).random(n_ok)
    for gname, gm in groups:
        mk = gm & est_ok
        a, b_ = fh[mk], fund[mk]
        pr = float(np.corrcoef(a, b_)[0, 1])
        sp = float(pd.Series(a).corr(pd.Series(b_), method="spearman"))
        hp = mk & (hours > 0)
        pr_h = float(np.corrcoef(fh[hp], fund[hp] / hours[hp])[0, 1])
        sp_h = float(pd.Series(fh[hp]).corr(pd.Series(fund[hp] / hours[hp]), method="spearman"))
        log(f"[FUND1] --- {gname}: events with an estimate {int(mk.sum()):,}")
        log(f"[FUND1]   f_hat_bp_per_h vs realised funding_bp: Pearson {pr:+.4f}, Spearman {sp:+.4f}; vs realised funding_bp per hour held (events with >= 1 hour, n {int(hp.sum()):,}; {int((mk & (hours == 0)).sum()):,} events paid 0 hours and are left out): Pearson {pr_h:+.4f}, Spearman {sp_h:+.4f}")
        ix = np.flatnonzero(mk)
        order = ix[np.lexsort((tie[ix], fh[ix]))]
        dec = np.empty(len(ix), np.int64)
        dec[:] = np.arange(len(ix)) * 10 // len(ix) + 1
        log(f"[FUND1]   {'decile':>7}{'n':>10}{'mean f_hat bp/h':>17}{'mean realised funding bp':>26}{'mean y_taker bp':>17}")
        for d in range(1, 11):
            sel = order[dec == d]
            log(f"[FUND1]   {d:>7}{len(sel):>10,}{fh[sel].mean():>17.4f}{fund[sel].mean():>26.3f}{y[sel].mean():>17.3f}")
    log("[FUND1]   decile 1 = most adverse estimate (lowest f_hat); ties broken by a seeded random key")

    log(f"[FUND1] ===== FILTER: skip an event if f_hat_10h < threshold (HEADLINE {THRESHOLDS[0]:g} bp; sensitivity {', '.join(f'{t:g}' for t in THRESHOLDS[1:])}); {len(THRESHOLDS)} thresholds x {len(groups)} groups = {len(THRESHOLDS) * len(groups)} cells examined; no correction =====")
    for gname, gm in groups:
        base = interval_line("unfiltered group", gm)
        base_est = interval_line("unfiltered, events with an estimate only", gm & est_ok)
        log(f"[FUND1] --- {gname}")
        log(f"[FUND1]   {base}")
        log(f"[FUND1]   {base_est}")
        m_all, m_est = float(y[gm].mean()), float(y[gm & est_ok].mean())
        for thr in THRESHOLDS:
            skip = gm & est_ok & (f10 < thr)
            keep = gm & est_ok & ~skip
            tag = " (HEADLINE)" if thr == THRESHOLDS[0] else ""
            log(f"[FUND1]   threshold {thr:g} bp{tag}: kept {int(keep.sum()):,} = {100 * keep.sum() / gm.sum():.1f}% of the group; skipped {int(skip.sum()):,}; no estimate (in neither) {int((gm & ~est_ok).sum()):,}")
            log(f"[FUND1]     {interval_line('kept', keep)}")
            if skip.any():
                log(f"[FUND1]     skipped: n {int(skip.sum()):,}; mean y_taker {y[skip].mean():+.2f} bp; mean realised funding {fund[skip].mean():+.2f} bp; mean f_hat_10h {f10[skip].mean():+.2f} bp")
            else:
                log("[FUND1]     skipped: n 0")
            if keep.any():
                log(f"[FUND1]     change of the kept mean: {y[keep].mean() - m_all:+.2f} bp against the unfiltered group ({m_all:+.2f}), {y[keep].mean() - m_est:+.2f} bp against the group's events with an estimate ({m_est:+.2f}); kept mean realised funding {fund[keep].mean():+.2f} bp")
    log("[FUND1] CAVEATS: the step C picks come from the capped refit folds (1, 2, 3, 4, 7). Per-event equal-weighted. Hours held are known only after the trade, so the per-hour comparison is descriptive. The entry estimate uses only prints whose RAW stamp is at or before t0 (on the hour the current hour's print is stamped after t0 and is not used). 8 cells examined, no correction, nothing passes or fails; one good threshold is not a finding; anything kept forward is scored on the vault only at the end of the plan. Vault not opened.")
    assert "vault_loader" not in sys.modules
    log("[FUND1] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
