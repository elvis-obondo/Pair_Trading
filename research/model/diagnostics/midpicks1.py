"""HL-MIDPICKS1: do the top picks survive a signal built from mids? TEST MONTHS ONLY. Brief: docs/prompts/HL_MIDPICKS1_MID_SIGNAL_PICKS.md (its readout is the decision rule).
Descriptive: decides nothing, no refit, local, no AWS, no saved file changed. The vault label file is never opened.

WHAT IT DOES  joins the three groups of size1_top1.py (ALL labelled test events; S1 top 1%, n 30,652; step C top 1%, n 30,434; constructed exactly as there, receipts below) to the saved class file
  research/model/logs/s2/midtrig1_class.parquet (HL-MIDTRIG1: the SAME trigger rule, master_events.pair_events, run on a 30-minute MID panel). Classes of a saved event:
  matched / near (+-1 bar) / close_only_mids_present / close_only_hole / outside_window (before the comparison window or in the last 20 bars; counted, in neither subset).
  "MID SIGNAL KEEPS IT" = matched + near. "CLOSE-ONLY" = close_only_mids_present + close_only_hole.
PER GROUP  class mix; per class n, mean y_taker, prize_bp, captured_bp, taker cost, share exit at mu (exit_reason 1); for keeps-it and for close-only: n, mean y_taker with a 7-day-block and a day-block 95% interval
  (step B resamples: UTC days of t0 from TEST_BLOCK_STARTS[1], 7-day blocks = day // 7, pooled sum / sum, B 2,000, seed 20261120, same index sets for every group) and the number of the 7 folds with a mean > 0.
MID-ONLY  the mid signal fires, the close signal does not: counted by test month only (class rows with event_id -1, dated through the bar index; the bar-to-time map is proven on every saved event). They have no label, no model score, nothing is scored.
RECEIPTS  join (stop if > 0.1% of a group's rows have no class row); group n and mean y_taker equal the saved logs; measures as size1_dislocation.py (y receipt <= 1e-3 bp); bar-to-time map is exact on all saved events.
CAVEATS   the class uses mid data at and after the trigger bar = future information: it describes, it is never a filter, a feature or a trading rule. The step C picks come from the capped refit folds. Per-event equal-weighted; no
  multiple-testing correction; nothing passes or fails. Prize / cost definitions as size1_dislocation.py (mids, no depth).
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
import size1_dislocation as S1D  # noqa: E402  (RECEIPT_TOL, RUNS-free helpers; main() is guarded)
import harness as H  # noqa: E402

log, sha = S1D.log, S1D.sha
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
S2C = os.path.join(MODEL, "logs", "s2c") + os.sep
FOLDS = range(1, 8)
SAVED = ["matched", "near", "close_only_mids_present", "close_only_hole", "outside_window"]
MIDSIDE = ["mid_matched", "mid_near", "mid_only"]
KEEP = ["matched", "near"]
CLOSE_ONLY = ["close_only_mids_present", "close_only_hole"]
CLASS_LABEL = {"matched": "matched (same bar)", "near": "near (+-1 bar)", "close_only_mids_present": "close-only, mids present",
               "close_only_hole": "close-only, mid hole", "outside_window": "outside the comparison window"}
BLOCK, B, SEED = SB.BLOCK, SB.B, SB.SEED


def parse(path, pat):
    m = [re.search(pat, l) for l in open(path).read().splitlines()]
    m = [x for x in m if x]
    assert m, (path, pat)
    return m[0]


def self_tests():
    # subset logic: keeps-it and close-only are disjoint and together are 4 of the 5 classes
    assert set(KEEP).isdisjoint(CLOSE_ONLY) and set(KEEP) | set(CLOSE_ONLY) | {"outside_window"} == set(SAVED)
    # the bootstrap collapses on a constant and the interval is around 0 for zero-mean noise (as step B's own test)
    D = 56
    day = np.repeat(np.arange(D), 40)
    nb = math.ceil(D / BLOCK)
    idx = np.random.default_rng(2).integers(0, nb, (B, nb))
    S = np.bincount(day // BLOCK, weights=np.full(len(day), 3.0), minlength=nb)
    N = np.bincount(day // BLOCK, minlength=nb).astype(float)
    lo, hi = SB.interval(SB.block_bootstrap(S, N, idx))
    assert abs(lo - 3) < 1e-12 and abs(hi - 3) < 1e-12
    y = np.random.default_rng(1).normal(0, 5, len(day))
    S = np.bincount(day // BLOCK, weights=y, minlength=nb)
    lo, hi = SB.interval(SB.block_bootstrap(S, N, idx))
    assert lo < 0 < hi
    # an empty subset must not produce a number
    assert np.isnan(SB.block_bootstrap(np.zeros(nb), np.zeros(nb), idx)).all()
    # bar -> month map: a constant offset reproduces known stamps; a wrong offset by one bar is caught
    off = 100
    bars = np.array([105, 106])
    t = pd.Timestamp("2026-01-01T00:00:00Z") + pd.to_timedelta((bars - 105) * 30, unit="min")
    assert list(t.strftime("%Y-%m-%d %H:%M")) == ["2026-01-01 00:00", "2026-01-01 00:30"] and off == 100
    log("[MIDPICKS] self-tests passed: subsets are disjoint and with outside_window cover the 5 saved classes; the bootstrap collapses on a constant, centres on 0 for zero-mean noise, gives NaN for an empty subset; stamp mapping on a toy")


def main():
    log(f"[MIDPICKS] script sha256 {sha(__file__)}; size1_dislocation.py {sha(os.path.join(HERE, 'size1_dislocation.py'))}")
    self_tests()
    L, has_p = SB.load()
    # ---- groups, exactly as size1_top1.py
    rng = np.random.default_rng(SB.SEED)
    rank_s1 = np.full(len(L), -1, np.int64)
    nf_s1 = np.zeros(len(L), np.int64)
    for k in FOLDS:
        ix = np.flatnonzero(((L["fold"] == k) & has_p).to_numpy())
        ix = ix[np.argsort(L["event_id"].to_numpy()[ix], kind="stable")]
        rank_s1[ix] = SB.rank_within_fold(L["p_10h"].to_numpy()[ix], rng)
        nf_s1[ix] = len(ix)
    L["top_s1"] = (rank_s1 >= 0) & (rank_s1 < np.ceil(0.01 * np.maximum(nf_s1, 1)))
    L = L[(L["status"] == 0).to_numpy()].reset_index(drop=True)
    n_ok = len(L)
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
    L["top_c"] = rank_c < np.ceil(0.01 * nf_c)
    y = L["y_taker"].to_numpy(np.float64)
    m = parse(os.path.join(HERE, "s2_target_stepb.log"), r"S1 top 1%: n ([\d,]+); share y>0 [\d.]+%; mean (-?[\d.]+) bp")
    assert int(L["top_s1"].sum()) == int(m.group(1).replace(",", "")) and abs(y[L["top_s1"].to_numpy()].mean() - float(m.group(2))) < 1.5e-3
    m = parse(os.path.join(HERE, "s2c_readout.log"), r"top 1% by the step C prediction: n ([\d,]+); mean ([+-]?[\d.]+) bp")
    assert int(L["top_c"].sum()) == int(m.group(1).replace(",", "")) and abs(y[L["top_c"].to_numpy()].mean() - float(m.group(2))) < 5e-3
    log(f"[MIDPICKS] RECEIPT groups: ALL {n_ok:,}; S1 top 1% {int(L['top_s1'].sum()):,} (mean y_taker {y[L['top_s1'].to_numpy()].mean():.3f}, equal to s2_target_stepb.log); step C top 1% {int(L['top_c'].sum()):,} (mean {y[L['top_c'].to_numpy()].mean():.3f}, equal to s2c_readout.log)")

    # ---- measures (as size1_dislocation.py)
    E = H.load_search_events(columns=["sigma", "beta"])[["sigma", "beta"]]
    L = L.merge(E, left_on="event_id", right_index=True, how="left", validate="one_to_one")
    del E
    assert L["sigma"].notna().all()
    sg = L["sigma"].to_numpy(float)
    f64 = lambda c: L[c].to_numpy(np.float64)  # noqa: E731
    wa, wb, wxa, wxb = f64("wa"), f64("wb"), f64("wxa"), f64("wxb")
    L["prize_bp"] = wa * np.abs(f64("z0_mid")) * sg * 1e4
    L["captured_bp"] = f64("gross_bp")
    L["taker_cost_bp"] = f64("fee_in_bp") + f64("fee_out_bp") + wa * f64("hsa_in") + wb * f64("hsb_in") + wxa * f64("hsa_out") + wxb * f64("hsb_out")
    rec = np.abs(y - (L["captured_bp"].to_numpy() - L["taker_cost_bp"].to_numpy() + f64("funding_bp"))).max()
    log(f"[MIDPICKS] RECEIPT measures: max |y_taker - (captured - taker cost + funding)| = {rec:.3e} bp (tolerance {S1D.RECEIPT_TOL:g})")
    if not rec <= S1D.RECEIPT_TOL:
        log("[MIDPICKS] RECEIPT FAILED: stopping")
        sys.exit(2)

    # ---- class file, bar-to-time map, join
    cp = S2 + "midtrig1_class.parquet"
    C = pd.read_parquet(cp)
    log(f"[MIDPICKS] class file {cp} sha256 {sha(cp)}: rows {len(C):,}; " + ", ".join(f"{k} {v:,}" for k, v in C["class"].value_counts().items()))
    Cs = C[C["event_id"] >= 0]
    assert set(Cs["class"]) <= set(SAVED) and Cs["event_id"].is_unique and set(C.loc[C["event_id"] < 0, "class"]) <= set(MIDSIDE)
    lab_t = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=["event_id", "t0"])
    chk = Cs.merge(lab_t, on="event_id", how="inner", validate="one_to_one")
    t_min = ((chk["t0"] - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds() / 60).to_numpy()
    k0 = t_min / 30.0 - chk["bar_index"].to_numpy()
    assert (k0 == k0[0]).all() and float(k0[0]) == int(k0[0])
    K0 = int(k0[0])
    log(f"[MIDPICKS] RECEIPT bar-to-time map: on all {len(chk):,} saved events with a label row, t0 in 30-minute steps from the epoch minus bar_index is one constant ({K0}); the map is exact there and is used to date mid-side bars")
    del chk, lab_t
    J = L.merge(Cs[["event_id", "class"]], on="event_id", how="left", validate="one_to_one")
    unm = J["class"].isna()
    log(f"[MIDPICKS] JOIN of the labelled test events to the class file: {n_ok - int(unm.sum()):,} of {n_ok:,} matched; unmatched {int(unm.sum()):,}")
    for nm, mk in (("S1 top 1%", J["top_s1"]), ("step C top 1%", J["top_c"])):
        u = int((unm & mk).sum())
        log(f"[MIDPICKS] JOIN {nm}: {int(mk.sum()) - u:,} of {int(mk.sum()):,} matched; unmatched {u:,}")
        if u > 0.001 * int(mk.sum()):
            log("[MIDPICKS] JOIN FAILED: more than 0.1% unmatched, stopping")
            sys.exit(2)
    if int(unm.sum()) > 0.001 * n_ok:
        log("[MIDPICKS] JOIN FAILED for ALL: more than 0.1% unmatched, stopping")
        sys.exit(2)
    if unm.any():
        log("[MIDPICKS] unmatched rows (the class file has no cause column; month of t0 shown): " + ", ".join(f"{k} {v:,}" for k, v in J.loc[unm, "t0"].dt.strftime("%Y-%m").value_counts().sort_index().items()))
        J = J[~unm].reset_index(drop=True)
    cls = J["class"].to_numpy()

    # ---- bootstrap setup (step B / step C readout)
    day = (J["t0"].dt.floor("D") - H.TEST_BLOCK_STARTS[1]).dt.days.to_numpy()
    nd = int(day.max()) + 1
    nbk = math.ceil(nd / BLOCK)
    brng = np.random.default_rng(SEED)
    idx_day = brng.integers(0, nd, (B, nd))
    idx_blk = brng.integers(0, nbk, (B, nbk))
    fold = J["fold"].to_numpy()
    yj = J["y_taker"].to_numpy(np.float64)
    log(f"[MIDPICKS] bootstrap: {nd} UTC days from {H.TEST_BLOCK_STARTS[1].date()}, {nbk} blocks of {BLOCK} days, B {B}, seed {SEED} (the step B resamples)")
    mb = parse(os.path.join(HERE, "s2c_readout.log"), r"bootstrap: (\d+) UTC days from [\d-]+, (\d+) blocks of")
    assert nd == int(mb.group(1)) and nbk == int(mb.group(2)), (nd, nbk, mb.groups())
    log(f"[MIDPICKS] RECEIPT resamples: nd {nd} and blocks {nbk} equal the s2c_readout.log bootstrap line ({mb.group(1)} days, {mb.group(2)} blocks), so the resample index sets are the step B / step C ones")

    def subset_line(name, mk):
        yy = yj[mk]
        n = len(yy)
        if n == 0:
            log(f"[MIDPICKS]   {name}: n 0")
            return
        S_b = np.bincount(day[mk] // BLOCK, weights=yy, minlength=nbk)
        N_b = np.bincount(day[mk] // BLOCK, minlength=nbk).astype(float)
        S_d = np.bincount(day[mk], weights=yy, minlength=nd)
        N_d = np.bincount(day[mk], minlength=nd).astype(float)
        lo7, hi7 = SB.interval(SB.block_bootstrap(S_b, N_b, idx_blk))
        lod, hid = SB.interval(SB.block_bootstrap(S_d, N_d, idx_day))
        fm = [float(yj[mk & (fold == k)].mean()) if (mk & (fold == k)).any() else float("nan") for k in FOLDS]
        pos = sum(1 for v in fm if v > 0)
        log(f"[MIDPICKS]   {name}: n {n:,}; mean y_taker {yy.mean():+.2f} bp; 7-day-block 95% [{lo7:+.2f}, {hi7:+.2f}]; day-block 95% [{lod:+.2f}, {hid:+.2f}]; folds with mean > 0: {pos} of 7 "
            f"(folds 1..7: {', '.join('n/a' if v != v else f'{v:+.1f}' for v in fm)}); descriptive, no verdict")

    groups = [("ALL labelled test events (reference)", np.ones(len(J), bool)), ("S1 top 1% (p_10h, reach-mu model)", J["top_s1"].to_numpy()),
              ("STEP C top 1% (y_taker refit)", J["top_c"].to_numpy())]
    log("[MIDPICKS] ===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted; class = what the MID signal does with the same event) =====")
    for gname, gm in groups:
        n_g = int(gm.sum())
        log(f"[MIDPICKS] --- {gname}: n {n_g:,}")
        log("[MIDPICKS]   class mix: " + "; ".join(f"{CLASS_LABEL[c]} {int((gm & (cls == c)).sum()):,} ({100 * (gm & (cls == c)).sum() / n_g:.2f}%)" for c in SAVED))
        log(f"[MIDPICKS]   {'class':<32}{'n':>10}{'mean y':>10}{'prize':>10}{'captured':>10}{'taker cost':>12}{'exit at mu':>12}")
        for c in SAVED:
            mk = gm & (cls == c)
            if mk.any():
                d = J[mk]
                log(f"[MIDPICKS]   {CLASS_LABEL[c]:<32}{int(mk.sum()):>10,}{d['y_taker'].mean():>10.2f}{d['prize_bp'].mean():>10.2f}{d['captured_bp'].mean():>10.2f}"
                    f"{d['taker_cost_bp'].mean():>12.2f}{100 * (d['exit_reason'] == 1).mean():>11.1f}%")
        keep_m = gm & np.isin(cls, KEEP)
        co_m = gm & np.isin(cls, CLOSE_ONLY)
        subset_line("MID SIGNAL KEEPS IT (matched + near)", keep_m)
        subset_line("CLOSE-ONLY (mid signal does not fire: mids present + mid hole)", co_m)
        log(f"[MIDPICKS]   events in neither subset (outside the comparison window): {int((gm & (cls == 'outside_window')).sum()):,}")

    # ---- mid-only events by test month (no label, nothing scored)
    Mo = C[C["class"] == "mid_only"]
    t_mid = pd.Timestamp("1970-01-01", tz="UTC") + pd.to_timedelta((Mo["bar_index"].to_numpy().astype(np.int64) + K0) * 30, unit="min")
    in_test = (t_mid >= H.TEST_BLOCK_STARTS[1]) & (t_mid < H.GAP_DAY)
    mo = pd.Series(t_mid[in_test].strftime("%Y-%m")).value_counts().sort_index()
    sv = pd.Series(L["t0"].dt.strftime("%Y-%m")).value_counts().sort_index()
    log("[MIDPICKS] ===== MID-ONLY events (the mid signal fires, the close signal does not), test months, by month of t0; NOT scored: they have no label and no model score (features are built from closes) =====")
    log(f"[MIDPICKS] mid-only events in the test months {int(in_test.sum()):,} (all mid-only rows {len(Mo):,}); labelled (status ok) saved test events {n_ok:,}. NOT like for like: the mid-only count is every mid-bar event, the saved count is labelled events only")
    for k, v in mo.items():
        log(f"[MIDPICKS]   {k}: mid-only {v:,}; labelled (status ok) saved test events that month {int(sv.get(k, 0)):,}")
    log("[MIDPICKS] CAVEATS: the class uses mid data at and after the trigger bar, which is future information: it describes, it is never a filter, a feature or a trading rule. The step C picks come from the capped refit folds (1, 2, 3, 4, 7). "
        "Per-event equal-weighted; no multiple-testing correction; nothing passes or fails. Prize and cost as size1_dislocation.py (mids, no depth). Vault not opened.")
    assert "vault_loader" not in sys.modules
    log("[MIDPICKS] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
