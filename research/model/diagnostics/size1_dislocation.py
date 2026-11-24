"""HL-SIZE1: how big is a dislocation at entry (rules: docs/prompts/HL_SIZE1_DISLOCATION_SIZE.md). TEST MONTHS ONLY. Descriptive: decides nothing, changes no saved file. Local, no AWS.

INPUT   research/model/logs/s2/s2_labels_search.parquet, rows with test == True and status ok. The VAULT label file is never opened; vault_loader is never imported (asserted at the end).
        sigma and beta come from the saved events.parquet through the same loader the label build used (harness.load_search_events, joined on event_id; every test row must match).
        PROFIT1 notional: the four saved test-month trade files of the COSTS1 headline runs (q 1%, no stop; taker and maker, open10 and open20), median of the `notional` column.
MEASURES (per event, mid prices at entry)
        size_sigma   = |z0_mid|                                       (stored z0_mid = P[0] = s x (ln mid_a - beta ln mid_b - alpha - mu) / sigma, sigma units, mid terms; P already carries s)
        prize_bp     = wa x |z0_mid| x sigma x 1e4                    gross P&L if the spread returns to mu, bp of N = 1, before costs
        captured_bp  = gross_bp (stored)
        taker_cost_bp= fee_in_bp + fee_out_bp + (wa x hsa_in + wb x hsb_in) + (wxa x hsa_out + wxb x hsb_out)      (rules s2_target_rules.md section 5)
        maker_cost_bp= (fee_in_bp + fee_out_bp) / 3                    (fee 1.5 bp instead of 4.5 per fill, no half-spread; rules section 6)
        funding_bp   = stored, shown on its own line
        RECEIPT      max |y_taker - (captured_bp - taker_cost_bp + funding_bp)| over all rows; the script STOPS (exit 2) above 1e-3 bp (the label build's float32 read-back tolerance).
SIGMA UNITS (checked in the code, not assumed): diagnostics/s2_target_lib.py scan_paths: P = s x ((ln mid_a - beta ln mid_b - alpha - mu) / sigma), so sigma is in log units of the spread ln a - beta ln b.
        Legs: wa = 1/(1+|beta|), wb = |beta|/(1+|beta|), dir_a = -s, dir_b = s x sign(beta). To first order gross = wa x dir_a x dlnA + wb x dir_b x dlnB = -s x wa x (dlnA - beta dlnB) = -s x wa x dS.
        A return of the spread to mu moves S by -s x |z0| x sigma, so gross = wa x |z0| x sigma. (First order in log returns; prize is a prize, not a forecast.)
DOLLARS prize, captured, taker cost, maker cost x notional / 1e4 (equal-weighted means of the bp table), at $1,000 and at each of the four PROFIT1 test-run median notionals (all four printed; the brief says "the median", the four runs differ).
GROUPS  ALL; |z0_mid| < 2, 2-3, 3-4, 4-5, 5+; liquidity tier (stored `tier`, a grouping label only, not point-in-time).
PER GROUP n; mean / median / p10 / p90 of size_sigma, prize_bp, captured_bp, taker_cost_bp, maker_cost_bp (and funding_bp on its own line); capture ratio = sum captured / sum prize (ratio of sums);
        share of events with prize > taker cost, and prize > maker cost. No bootstrap, no tests, no pass/fail. Per-event equal-weighted.
CAVEATS (printed again at the end) size is at entry, not at its peak after entry; prize assumes a full return to mu under the event's own beta, mu, sigma; mid prices, no depth.
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path.insert(0, MODEL)
import harness as H  # noqa: E402  (load_search_events only; this script never touches the vault loader)

S2 = os.path.join(MODEL, "logs", "s2") + os.sep
T = os.path.join(MODEL, "logs", "profit1") + os.sep
RECEIPT_TOL = 1e-3
N_EXPECT = 3097060   # test-month rows of the label file (as step B)
BUCKETS = [("< 2", 0.0, 2.0), ("2 - 3", 2.0, 3.0), ("3 - 4", 3.0, 4.0), ("4 - 5", 4.0, 5.0), ("5 and above", 5.0, np.inf)]
RUNS = [("taker open10", "trades_q0.01_stopnone_feetaker.parquet"), ("taker open20", "trades_q0.01_stopnone_feetaker_open20.parquet"),
        ("maker open10", "trades_q0.01_stopnone_feemaker.parquet"), ("maker open20", "trades_q0.01_stopnone_feemaker_open20.parquet")]
MEASURES = [("size_sigma", "size (sigma)"), ("prize_bp", "prize bp"), ("captured_bp", "captured bp"), ("taker_cost_bp", "taker cost bp"), ("maker_cost_bp", "maker cost bp")]


def log(m):
    print(m, flush=True)


def sha(path, n=12):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:n]


def self_tests():
    """pure-function proofs with a broken variant each"""
    # capture ratio is a ratio of sums, not a mean of ratios
    cap, pri = np.array([1.0, 9.0]), np.array([1.0, 90.0])
    assert abs(cap.sum() / pri.sum() - 10 / 91) < 1e-12 and abs((cap / pri).mean() - 10 / 91) > 0.3
    # prize formula on a hand case: wa 0.5, |z0| 3, sigma 0.002 -> 0.5 x 3 x 0.002 x 1e4 = 30 bp
    assert abs(0.5 * 3 * 0.002 * 1e4 - 30.0) < 1e-9
    # buckets (on |z|): edges belong to the upper bucket; every value lands in exactly one bucket
    z = np.abs(np.array([-0.5, 0.0, 1.999, 2.0, 2.999, 3.0, 4.0, 4.999, 5.0, 11.0]))
    cnt = np.zeros(len(z), int)
    for _, lo, hi in BUCKETS:
        cnt += ((z >= lo) & (z < hi)).astype(int)
    assert (cnt == 1).all()
    first = [((z >= lo) & (z < hi)).sum() for _, lo, hi in BUCKETS]
    assert first == [3, 2, 1, 2, 2], first  # |-0.5|, 0, 1.999 in the first
    # a taker cost with the half-spread weights dropped must differ from the right one (the receipt can fail)
    wa, wb, wxa, wxb = 0.4, 0.6, 0.42, 0.58
    hs = np.array([2.0, 4.0, 3.0, 5.0])
    good = wa * hs[0] + wb * hs[1] + wxa * hs[2] + wxb * hs[3]
    bad = hs.sum() / 2
    assert abs(good - bad) > 0.05
    log("[SIZE1] self-tests passed: capture ratio is a ratio of sums; prize formula hand case 30 bp; buckets partition (edges to the upper bucket); unweighted half-spreads would differ from the weighted cost")


def stats(x):
    return float(np.mean(x)), float(np.median(x)), float(np.percentile(x, 10)), float(np.percentile(x, 90))


def group_block(name, d):
    n = len(d)
    log(f"[SIZE1] --- {name}: n {n:,}")
    log(f"[SIZE1]   {'measure':<16}{'mean':>12}{'median':>12}{'p10':>12}{'p90':>12}")
    for col, lab in MEASURES:
        m, md, p10, p90 = stats(d[col].to_numpy())
        log(f"[SIZE1]   {lab:<16}{m:>12.3f}{md:>12.3f}{p10:>12.3f}{p90:>12.3f}")
    m, md, p10, p90 = stats(d["funding_bp"].to_numpy())
    log(f"[SIZE1]   {'funding bp (own line)':<16}{m:>12.3f}{md:>12.3f}{p10:>12.3f}{p90:>12.3f}")
    ratio = d["captured_bp"].sum() / d["prize_bp"].sum()
    s_t = float((d["prize_bp"] > d["taker_cost_bp"]).mean())
    s_m = float((d["prize_bp"] > d["maker_cost_bp"]).mean())
    log(f"[SIZE1]   capture ratio (sum captured / sum prize) {ratio:.4f}; share prize > taker cost {100 * s_t:.2f}%; share prize > maker cost {100 * s_m:.2f}%")
    return d[[c for c, _ in MEASURES]].mean().to_dict(), ratio, s_t, s_m


def main():
    log(f"[SIZE1] script sha256 {sha(__file__)}")
    self_tests()
    lab = S2 + "s2_labels_search.parquet"
    log(f"[SIZE1] label file {lab} sha256 {sha(lab)}")
    cols = ["event_id", "side", "t0", "test", "tier", "status", "z0_mid", "wa", "wb", "wxa", "wxb", "gross_bp", "hsa_in", "hsb_in", "hsa_out", "hsb_out",
            "fee_in_bp", "fee_out_bp", "funding_bp", "y_taker"]
    L = pd.read_parquet(lab, columns=cols)
    assert (L["side"] == 0).all(), "the search file holds a vault row"
    L = L[L["test"]].reset_index(drop=True)
    assert len(L) == N_EXPECT, len(L)
    log(f"[SIZE1] test-month rows {len(L):,}; t0 {L['t0'].min()} .. {L['t0'].max()}; status ok (labelled) {int((L['status'] == 0).sum()):,}; other status {int((L['status'] != 0).sum()):,} (not used)")
    L = L[L["status"] == 0].reset_index(drop=True)
    n_ok = len(L)

    # ---- join sigma, beta from events.parquet (same loader as the label build)
    E = H.load_search_events(columns=["sigma", "beta"])[["sigma", "beta"]]
    log(f"[SIZE1] events loaded through harness.load_search_events (events.parquet + labels.parquet usable filter, t0 < SEARCH_END): {len(E):,} search events")
    J = L.merge(E, left_on="event_id", right_index=True, how="left", validate="one_to_one")
    n_match = int(J["sigma"].notna().sum())
    log(f"[SIZE1] JOIN on event_id: {n_ok:,} labelled test rows, {n_match:,} matched to a saved sigma (and beta), {n_ok - n_match:,} unmatched")
    assert n_match == n_ok, "unmatched rows"
    sg, bt = J["sigma"].to_numpy(float), J["beta"].to_numpy(float)
    assert np.isfinite(sg).all() and (sg > 0).all() and np.isfinite(bt).all()
    wa_chk = 1.0 / (1.0 + np.abs(bt))
    d_w = float(np.abs(wa_chk - J["wa"].to_numpy(float)).max())
    log(f"[SIZE1] check: stored wa vs 1/(1+|beta|) from the joined beta, max abs diff {d_w:.2e} (float32 storage); sigma min {sg.min():.3e} median {np.median(sg):.3e} max {sg.max():.3e} (log units of the spread)")
    assert d_w < 1e-5, "joined beta does not reproduce the stored leg weight"
    del E

    # ---- measures
    f64 = lambda c: J[c].to_numpy(np.float64)  # noqa: E731
    wa, wb, wxa, wxb = f64("wa"), f64("wb"), f64("wxa"), f64("wxb")
    z = f64("z0_mid")
    D = pd.DataFrame({"event_id": J["event_id"].to_numpy(), "tier": J["tier"].to_numpy()})
    D["size_sigma"] = np.abs(z)
    D["prize_bp"] = wa * np.abs(z) * sg * 1e4
    D["captured_bp"] = f64("gross_bp")
    hs_in = wa * f64("hsa_in") + wb * f64("hsb_in")
    hs_out = wxa * f64("hsa_out") + wxb * f64("hsb_out")
    D["taker_cost_bp"] = f64("fee_in_bp") + f64("fee_out_bp") + hs_in + hs_out
    D["maker_cost_bp"] = (f64("fee_in_bp") + f64("fee_out_bp")) / 3.0
    D["funding_bp"] = f64("funding_bp")
    rec = np.abs(f64("y_taker") - (D["captured_bp"].to_numpy() - D["taker_cost_bp"].to_numpy() + D["funding_bp"].to_numpy()))
    log(f"[SIZE1] RECEIPT max |y_taker - (captured - taker cost + funding)| over {n_ok:,} rows = {rec.max():.3e} bp (mean {rec.mean():.3e}); tolerance {RECEIPT_TOL:g}")
    if not rec.max() <= RECEIPT_TOL:
        log("[SIZE1] RECEIPT FAILED: stopping, send this log to the planner")
        sys.exit(2)
    n_nonpos = int((z <= 0).sum())
    log(f"[SIZE1] events with stored z0_mid <= 0, stretch gone in mid terms, prize shown by absolute value: {n_nonpos:,} ({100 * n_nonpos / n_ok:.3f}%); the brief's |z0_mid| turns them into positive sizes; in the buckets and ALL they enter by their absolute value")
    log(f"[SIZE1] check: mean of (wxa + wxb) {np.mean(wxa + wxb):.5f}; taker cost parts mean: fees {np.mean(f64('fee_in_bp') + f64('fee_out_bp')):.3f} bp, half-spread in {hs_in.mean():.3f} bp, half-spread out {hs_out.mean():.3f} bp")

    # ---- notional from PROFIT1 test-month trade files
    log("[SIZE1] ===== PROFIT1 test-month median notional (column `notional` = margin x leverage, per trade) =====")
    notionals = {}
    for nm, fn in RUNS:
        p = T + fn
        tr = pd.read_parquet(p, columns=["t0", "notional"])
        notionals[nm] = float(tr["notional"].median())
        log(f"[SIZE1] {nm}: {p} (sha256 {sha(p)}), trades {len(tr):,}, t0 {tr['t0'].min().date()} .. {tr['t0'].max().date()}, median notional ${notionals[nm]:,.2f} (mean ${tr['notional'].mean():,.2f})")

    # ---- readout
    log("[SIZE1] ===== READOUT (test months, status ok, per-event equal-weighted; bp = bp of the trade's money N = 1) =====")
    groups = [("ALL", np.ones(n_ok, bool))]
    for nm, lo, hi in BUCKETS:
        groups.append((f"|z0_mid| {nm}", (D["size_sigma"].to_numpy() >= lo) & (D["size_sigma"].to_numpy() < hi)))
    # buckets are on |z0_mid| as the brief says; a non-positive stored z0_mid enters by its absolute value
    for tier in sorted(D["tier"].unique()):
        groups.append((f"tier: {tier} (grouping label, not point-in-time)", (D["tier"] == tier).to_numpy()))
    # the |z0_mid| buckets must partition the data
    bsum = sum(int(m.sum()) for nm, m in groups[1:6])
    assert bsum == n_ok, (bsum, n_ok)
    log(f"[SIZE1] the 5 |z0_mid| buckets hold {bsum:,} rows = all {n_ok:,}")
    res = {}
    for nm, m in groups:
        res[nm] = group_block(nm, D[m])

    log("[SIZE1] ===== DOLLAR TABLE (means of the bp table x notional / 1e4; per trade) =====")
    log("[SIZE1] NOTE: the notionals are from PROFIT1 q 1% trades (the top-1% picks of each run), not a size for these events; each is named by its run, none is 'the' median.")
    scales = [("$1,000 per trade", 1000.0)] + [(f"PROFIT1 test median, {nm} (${v:,.2f})", v) for nm, v in notionals.items()]
    for sc_name, nv in scales:
        log(f"[SIZE1] --- notional: {sc_name}")
        log(f"[SIZE1]   {'group':<48}{'prize $':>10}{'captured $':>12}{'taker cost $':>14}{'maker cost $':>14}")
        for nm, _ in groups:
            r = res[nm][0]
            log(f"[SIZE1]   {nm[:47]:<48}{r['prize_bp'] * nv / 1e4:>10.4f}{r['captured_bp'] * nv / 1e4:>12.4f}{r['taker_cost_bp'] * nv / 1e4:>14.4f}{r['maker_cost_bp'] * nv / 1e4:>14.4f}")

    # sensitivity line for the |z0_mid| convention on the non-positive rows
    keep = z > 0
    log(f"[SIZE1] SENSITIVITY (ALL, rows with z0_mid > 0 only, {int(keep.sum()):,} rows): mean prize {D.loc[keep, 'prize_bp'].mean():.3f} bp (all rows {D['prize_bp'].mean():.3f}), capture ratio {D.loc[keep, 'captured_bp'].sum() / D.loc[keep, 'prize_bp'].sum():.4f} (all rows {res['ALL'][1]:.4f})")

    log("[SIZE1] CAVEATS: the size is measured at entry, not at its peak after entry (peak size needs the minute-by-minute prices and its own go). The prize assumes a full return to mu under the event's own beta, mu and sigma, to first order in log returns. Mid prices, no depth. Per-event equal-weighted, many events share a coin and a minute: this describes the label, not a portfolio. Descriptive only: no bootstrap, no test, no pass/fail. Vault not opened.")
    assert "vault_loader" not in sys.modules, "the vault loader was imported"
    log("[SIZE1] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
