"""HL-SIZE1 TOP-1% SPLIT (user's request 2026-11-23: "split HL-SIZE1 by the model's top 1% picks"; user's choice: both models side by side).
Same measures as size1_dislocation.py (prize, captured, taker cost, maker cost, funding, capture ratio, shares), on two top-1% groups, with ALL events as the reference. Descriptive: decides nothing, no saved file changed. Local, no AWS.

GROUPS (each reproduces the saved ranking exactly; a receipt checks n and mean y_taker against the saved logs)
  S1 top 1%      p_10h from fold{1..7}_test_predictions.csv, ranked within each fold over ALL test events with a p, ties by the seeded key (SB.rank_within_fold, one rng seed 20261120,
                 events in event_id order, folds 1..7), top = first ceil(0.01 x n_fold); labelled (status ok) events of the top set. Same code path as s2_target_stepb.py. Receipt: n 30,652 and mean y_taker -19.975 (s2_target_stepb.log).
  STEP C top 1%  pred from logs/s2c/fold{1..7}_test_predictions.csv, ranked within each fold over the LABELLED events, same tie rule, as s2c_readout.py. Receipt: n and mean y_taker equal s2c_readout.log's top 1% line.
  ALL            every labelled test event; receipt: mean prize equals size1_dislocation.log.
MEASURES identical to size1_dislocation.py (see its docstring: prize = wa x |z0_mid| x sigma x 1e4; captured = gross_bp; taker cost = fees + weighted half-spreads; maker cost = fees / 3; receipt max |y - (captured - taker + funding)| stops at 1e-3 bp).
EXTRA   (per group) exit reason shares and mean captured by reason (rules: exit_reason 1 = trigger on the mid spread at mu, 2 = minute 600 timeout); |z0_mid| mix; overlap of the two top-1% groups; dollars at $1,000 and at the four PROFIT1 run medians.
CAVEATS the size is measured at entry; the prize assumes a full return to mu; mid prices, no depth; per-event equal-weighted, many events share a coin and a minute; no bootstrap, no tests, no pass/fail; the vault is not opened.
"""
import hashlib
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import s2_target_stepb as SB  # noqa: E402  (load, rank_within_fold, SEED; importing opens no data file)
import size1_dislocation as S1D  # noqa: E402  (group_block, stats, constants; main() is guarded)
import harness as H  # noqa: E402

log, sha = S1D.log, S1D.sha
S2C = os.path.join(MODEL, "logs", "s2c") + os.sep
FOLDS = range(1, 8)
REASON = {1: "exit at mu (trigger on the mid spread)", 2: "timeout at minute 600"}


def parse(path, pat):
    m = [re.search(pat, l) for l in open(path).read().splitlines()]
    m = [x for x in m if x]
    assert len(m) >= 1, (path, pat)
    return m[0]


def self_tests():
    # the top-k cut keeps ceil(k x n) and the highest values; ties follow the seeded key, not row order
    p = np.arange(100, dtype=float)
    r = SB.rank_within_fold(p, np.random.default_rng(1))
    assert (r < np.ceil(0.01 * 100)).sum() == 1 and int(np.argmin(r)) == 99
    n = 250
    assert (SB.rank_within_fold(np.arange(n, dtype=float), np.random.default_rng(1)) < np.ceil(0.01 * n)).sum() == 3
    # broken variant: floor would give 2 on n = 250, so the test above can fail
    assert int(np.floor(0.01 * n)) == 2 and int(np.ceil(0.01 * n)) == 3
    log("[SIZE1TOP] self-tests passed: top-1% keeps ceil(0.01 n) with the highest value first (a floor variant would keep one fewer on n = 250)")


def main():
    log(f"[SIZE1TOP] script sha256 {sha(__file__)}; size1_dislocation.py sha256 {sha(os.path.join(HERE, 'size1_dislocation.py'))}")
    self_tests()
    L, has_p = SB.load()                                    # all 3,097,060 test rows, S1 p_10h merged, fold set (prints [STEPB] lines)
    # ---- S1 rank: within fold over ALL test events with a p (step B), then restrict to labelled
    rng = np.random.default_rng(SB.SEED)
    rank_s1 = np.full(len(L), -1, np.int64)
    nf_s1 = np.zeros(len(L), np.int64)
    for k in FOLDS:
        ix = np.flatnonzero(((L["fold"] == k) & has_p).to_numpy())
        ix = ix[np.argsort(L["event_id"].to_numpy()[ix], kind="stable")]
        rank_s1[ix] = SB.rank_within_fold(L["p_10h"].to_numpy()[ix], rng)
        nf_s1[ix] = len(ix)
    top_s1_all = (rank_s1 >= 0) & (rank_s1 < np.ceil(0.01 * np.maximum(nf_s1, 1)))
    lab = (L["status"] == 0).to_numpy()
    L["top_s1"] = top_s1_all
    L = L[lab].reset_index(drop=True)
    n_ok = len(L)
    # ---- step C rank: within fold over the LABELLED events, as s2c_readout.py
    P = pd.concat([pd.read_csv(S2C + f"fold{k}_test_predictions.csv", usecols=["event_id", "pred"]) for k in FOLDS], ignore_index=True)
    assert P["event_id"].is_unique and P["pred"].notna().all()
    L = L.merge(P, on="event_id", how="left", validate="one_to_one")
    assert L["pred"].notna().all() and len(P) == n_ok, "labelled test events and step C predictions differ"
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
    log(f"[SIZE1TOP] labelled test events {n_ok:,}; S1 top 1% {int(L['top_s1'].sum()):,}; step C top 1% {int(L['top_c'].sum()):,}; in both {int((L['top_s1'] & L['top_c']).sum()):,}")

    # ---- RECEIPTS against the saved logs
    sb_log = os.path.join(HERE, "s2_target_stepb.log")
    m = parse(sb_log, r"S1 top 1%: n ([\d,]+); share y>0 [\d.]+%; mean (-?[\d.]+) bp")
    n_ref, y_ref = int(m.group(1).replace(",", "")), float(m.group(2))
    y = L["y_taker"].to_numpy(np.float64)
    n_got, y_got = int(L["top_s1"].sum()), float(y[L["top_s1"].to_numpy()].mean())
    log(f"[SIZE1TOP] RECEIPT S1 top 1%: n {n_got:,} (s2_target_stepb.log {n_ref:,}); mean y_taker {y_got:.3f} bp (log {y_ref:.3f})")
    assert n_got == n_ref and abs(y_got - y_ref) < 5e-4 + 1e-3, "S1 top 1% does not reproduce step B"
    cr = os.path.join(HERE, "s2c_readout.log")
    m = parse(cr, r"top 1% by the step C prediction.*?n ([\d,]+).*?mean ([+-]?[\d.]+) bp")
    n_ref, y_ref = int(m.group(1).replace(",", "")), float(m.group(2))
    n_got, y_got = int(L["top_c"].sum()), float(y[L["top_c"].to_numpy()].mean())
    log(f"[SIZE1TOP] RECEIPT step C top 1%: n {n_got:,} (s2c_readout.log {n_ref:,}); mean y_taker {y_got:.3f} bp (log {y_ref:.3f})")
    assert n_got == n_ref and abs(y_got - y_ref) < 5e-3, "step C top 1% does not reproduce the step C readout"

    # ---- sigma, beta (same loader as size1_dislocation.py) and measures (same formulas)
    E = H.load_search_events(columns=["sigma", "beta"])[["sigma", "beta"]]
    J = L.merge(E, left_on="event_id", right_index=True, how="left", validate="one_to_one")
    assert J["sigma"].notna().all(), "unmatched rows"
    sg, bt = J["sigma"].to_numpy(float), J["beta"].to_numpy(float)
    assert np.isfinite(sg).all() and (sg > 0).all()
    assert float(np.abs(1.0 / (1.0 + np.abs(bt)) - J["wa"].to_numpy(float)).max()) < 1e-5
    log(f"[SIZE1TOP] JOIN on event_id: {n_ok:,} labelled test rows, all matched to a saved sigma and beta")
    f64 = lambda c: J[c].to_numpy(np.float64)  # noqa: E731
    wa, wb, wxa, wxb, z = f64("wa"), f64("wb"), f64("wxa"), f64("wxb"), f64("z0_mid")
    D = pd.DataFrame({"tier": J["tier"].to_numpy(), "exit_reason": J["exit_reason"].to_numpy()})
    D["size_sigma"] = np.abs(z)
    D["prize_bp"] = wa * np.abs(z) * sg * 1e4
    D["captured_bp"] = f64("gross_bp")
    D["taker_cost_bp"] = f64("fee_in_bp") + f64("fee_out_bp") + wa * f64("hsa_in") + wb * f64("hsb_in") + wxa * f64("hsa_out") + wxb * f64("hsb_out")
    D["maker_cost_bp"] = (f64("fee_in_bp") + f64("fee_out_bp")) / 3.0
    D["funding_bp"] = f64("funding_bp")
    D["y_taker"] = f64("y_taker")
    rec = np.abs(D["y_taker"].to_numpy() - (D["captured_bp"].to_numpy() - D["taker_cost_bp"].to_numpy() + D["funding_bp"].to_numpy()))
    log(f"[SIZE1TOP] RECEIPT max |y_taker - (captured - taker cost + funding)| over {n_ok:,} rows = {rec.max():.3e} bp; tolerance {S1D.RECEIPT_TOL:g}")
    if not rec.max() <= S1D.RECEIPT_TOL:
        log("[SIZE1TOP] RECEIPT FAILED: stopping, send this log to the planner")
        sys.exit(2)
    ref = parse(os.path.join(HERE, "size1_dislocation.log"), r"prize bp\s+([\d.]+)\s+([\d.]+)")
    log(f"[SIZE1TOP] RECEIPT ALL mean prize {D['prize_bp'].mean():.3f} bp (size1_dislocation.log {float(ref.group(1)):.3f})")
    assert abs(D["prize_bp"].mean() - float(ref.group(1))) < 5e-4
    del E, J

    # ---- notionals (as size1_dislocation.py)
    notionals = {}
    for nm, fn in S1D.RUNS:
        p = S1D.T + fn
        notionals[nm] = float(pd.read_parquet(p, columns=["notional"])["notional"].median())
        log(f"[SIZE1TOP] PROFIT1 q 1% run {nm}: {p} (sha256 {sha(p)}), median notional ${notionals[nm]:,.2f}")

    groups = [("ALL labelled test events (reference)", np.ones(n_ok, bool)), ("S1 top 1% (p_10h, reach-mu model)", L["top_s1"].to_numpy()),
              ("STEP C top 1% (y_taker refit)", L["top_c"].to_numpy())]
    res = {}
    log("[SIZE1TOP] ===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted) =====")
    for nm, mk in groups:
        d = D[mk]
        res[nm] = S1D.group_block(nm, d)
        log(f"[SIZE1TOP]   y_taker mean {d['y_taker'].mean():.3f} bp (= captured - taker cost + funding, as printed above)")
        for code, lab_ in REASON.items():
            r = d["exit_reason"].to_numpy() == code
            if r.any():
                log(f"[SIZE1TOP]   exit reason {code} ({lab_}): {int(r.sum()):,} events ({100 * r.mean():.2f}%); mean prize {d.loc[r, 'prize_bp'].mean():.3f}, mean captured {d.loc[r, 'captured_bp'].mean():.3f}, mean taker cost {d.loc[r, 'taker_cost_bp'].mean():.3f}, mean funding {d.loc[r, 'funding_bp'].mean():.3f} bp")
        other = ~np.isin(d["exit_reason"].to_numpy(), list(REASON))
        assert not other.any(), "an ok event with an exit reason outside 1 and 2"
        mix = " | ".join(f"{b[0]}: {100 * ((d['size_sigma'] >= b[1]) & (d['size_sigma'] < b[2])).mean():.1f}%" for b in S1D.BUCKETS)
        log(f"[SIZE1TOP]   |z0_mid| mix of the group: {mix}")
        tiers = " | ".join(f"{t}: {100 * (d['tier'] == t).mean():.1f}%" for t in sorted(D["tier"].unique()))
        log(f"[SIZE1TOP]   tier mix of the group: {tiers}")

    log("[SIZE1TOP] ===== DOLLAR TABLE (means x notional / 1e4; per trade) =====")
    log("[SIZE1TOP] NOTE: the PROFIT1 notionals come from q 1% trades of each run, named by run; $1,000 is the headline scale.")
    for sc, nv in [("$1,000 per trade", 1000.0)] + [(f"PROFIT1 q 1% {nm} median (${v:,.2f})", v) for nm, v in notionals.items()]:
        log(f"[SIZE1TOP] --- notional: {sc}")
        log(f"[SIZE1TOP]   {'group':<40}{'prize $':>10}{'captured $':>12}{'taker cost $':>14}{'maker cost $':>14}")
        for nm, _ in groups:
            r = res[nm][0]
            log(f"[SIZE1TOP]   {nm[:39]:<40}{r['prize_bp'] * nv / 1e4:>10.4f}{r['captured_bp'] * nv / 1e4:>12.4f}{r['taker_cost_bp'] * nv / 1e4:>14.4f}{r['maker_cost_bp'] * nv / 1e4:>14.4f}")
    log("[SIZE1TOP] CAVEATS: size measured at entry, not at its peak. The prize assumes a full return to mu under the event's own beta, mu, sigma. Mid prices, no depth. Per-event equal-weighted; many events share a coin and a minute. Descriptive: no bootstrap, no test, no pass/fail. The step C top 1% is the saved refit's out-of-fold ranking (capped fits in folds 1, 2, 3, 4, 7 per the planner's banner). Vault not opened.")
    assert "vault_loader" not in sys.modules
    log("[SIZE1TOP] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
