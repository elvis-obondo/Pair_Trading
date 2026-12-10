"""CORNER view D (planner brief 2026-12-09, the user's choice; basis ruling 2026-12-09): GROSS PRIZE in bp at entry, on v2, v2_b7d and v2_b14d.

INPUT   argv[1] = folder with <dataset>/events_summary.parquet (view A's local copies), argv[2] = folder with <dataset>/events_cols.parquet (columns event_id, ticker_a, ticker_b, entry_time, z, mu, sigma) and
        <dataset>/events_beta.parquet (columns event_id, beta): columns of s3://pair-trading-hl-289869684922/master/versions/{v2,v2_b7d,v2_b14d}/pair/events.parquet, read column-only from S3 on the user's own
        yes (2026-12-09, beta on a second yes) and written locally; the vault is never read.
        "vault" in a path or key stops the run (asserted). Summary columns read: event_id, ticker_a, ticker_b, entry_time, abs_z, split, label_gap, reach_10h.
PRIZE   MAIN measure = prize bp of the position notional = wa x |z| x sigma x 1e4 with wa = 1/(1+|beta|) and beta the event's stored beta (SIZE1's formula, size1_dislocation.py line 133: bp of N = 1, gross,
        before costs). It is on the same basis as SIZE1's taker cost, so the two may be put side by side.
        SECONDARY (clearly labelled "spread bp") = |z| x sigma x 1e4 = |spread - mu| in log-spread units of ln a - beta ln b, per unit of leg A; it is (1 + |beta|) times the prize. The spread itself is not
        stored in events.parquet, so |spread - mu| is not recomputed separately. Checks (asserted): sigma and beta finite, sigma > 0; |z| of events.parquet equals abs_z of events_summary within rtol 1e-6
        (the largest relative difference is printed), hence the spread bp equals abs_z x sigma x 1e4 on the summary side too. wa is printed (mean, median, min) per dataset.
JOIN    events_summary joined to events_cols and to events_beta on event_id: asserted 1:1 (validate one_to_one) with the same rows (every summary event_id in each file and the reverse), and ticker_a, ticker_b,
        entry_time equal on every row (events_cols); the beta file's event_id set equals the cols file's.
ROWS    split in {train, test} (any other split stops the run); label_gap == 1 dropped and counted; events as stored. Reached = reach_10h true (G0, mids); failed = not reached.
TABLES  1. PRIZE SUMMARY per dataset: events, mean, p10, median, p90, p99 of prize bp (notional basis) for all events, reached events and failed events (numpy linear percentiles); then the same for the
           spread bp (secondary).
        2. BY |z| BAND (view C's fixed bands [0, 2.5) ... [10, inf), lower edge included, by abs_z): per dataset events, median prize bp and mean prize bp, then median and mean spread bp (secondary).
        3. GROSS PRIZE IF REACHED = (sum of prize bp over REACHED events) / (all events), per dataset and per band: the average bp of notional a revert pays per event taken, GROSS, BEFORE COSTS, with failures
           counted as zero; the spread-bp version beside it (secondary).
        4. SCALE LINE: SIZE1's taker cost reference (bp of notional, the same basis as the prize) read from research/model/diagnostics/size1_dislocation.log (the '--- ALL' header line, the column header and the
           'taker cost bp' line, printed verbatim, with the log's sha256).
RECEIPT each dataset's events and reached (all, train, test) equal view A's research/model/logs/cornerA/totals.csv (asserted).
OUTPUT  log (stdout, saved as corner_viewD.log); CSV research/model/logs/cornerD/viewD.csv (data file, not committed).
Every number is printed by this script from the input files. vault_loader is not imported (asserted).
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

BUCKET = "s3://pair-trading-hl-289869684922/master/versions"
DATASETS = ["v2", "v2_b7d", "v2_b14d"]
REPO = "/Users/elvisobondo/Pair_Trading"
VIEWA_TOTALS = f"{REPO}/research/model/logs/cornerA/totals.csv"
SIZE1_LOG = f"{REPO}/research/model/diagnostics/size1_dislocation.log"
OUT = f"{REPO}/research/model/logs/cornerD"
EDGES = [0, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, np.inf]


def log(s=""):
    print(s, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def fe(x):
    return "inf" if np.isinf(x) else f"{x:g}"


def band_name(i):
    return f"[{fe(EDGES[i])}, {fe(EDGES[i + 1])})"


def load(ds, dsum, dcol, ref):
    ps, pc, pb = f"{dsum}/{ds}/events_summary.parquet", f"{dcol}/{ds}/events_cols.parquet", f"{dcol}/{ds}/events_beta.parquet"
    ks, kc = f"{BUCKET}/{ds}/pair/events_summary.parquet", f"{BUCKET}/{ds}/pair/events.parquet"
    for x in (ps, pc, pb, ks, kc):
        assert "vault" not in x, "vault path"
    log(f"[VIEW D] {ds}: summary input {ks}")
    log(f"[VIEW D] {ds}: local copy {ps}  size {os.path.getsize(ps):,} bytes  sha256 {sha(ps)}")
    log(f"[VIEW D] {ds}: gap inputs {kc} (columns event_id, ticker_a, ticker_b, entry_time, z, mu, sigma)")
    log(f"[VIEW D] {ds}: local copy {pc}  size {os.path.getsize(pc):,} bytes  sha256 {sha(pc)}")
    log(f"[VIEW D] {ds}: beta input {kc} (columns event_id, beta)")
    log(f"[VIEW D] {ds}: local copy {pb}  size {os.path.getsize(pb):,} bytes  sha256 {sha(pb)}")
    s = pd.read_parquet(ps, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    c = pd.read_parquet(pc, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "z", "mu", "sigma"])
    assert set(s.split.unique()) <= {"train", "test"} and set(s.label_gap.unique()) <= {0, 1}
    bt = pd.read_parquet(pb, columns=["event_id", "beta"])
    assert s.event_id.is_unique and c.event_id.is_unique and bt.event_id.is_unique, f"{ds}: event_id not unique"
    assert len(bt) == len(c) and set(bt.event_id) == set(c.event_id), f"{ds}: beta file holds different events"
    assert len(s) == len(c) and set(s.event_id) == set(c.event_id), f"{ds}: summary and events.parquet hold different events"
    m = s.merge(c, on="event_id", how="inner", validate="one_to_one", suffixes=("", "_c"))
    assert len(m) == len(s), f"{ds}: join is not 1:1 on every row"
    m = m.merge(bt, on="event_id", how="inner", validate="one_to_one")
    assert len(m) == len(s), f"{ds}: beta join is not 1:1 on every row"
    assert (m.ticker_a == m.ticker_a_c).all() and (m.ticker_b == m.ticker_b_c).all() and (m.entry_time == m.entry_time_c).all(), f"{ds}: tickers / entry_time differ across the join"
    log(f"[VIEW D] {ds}: summary {len(s):,} rows joined to events.parquet {len(c):,} rows on event_id: 1:1, same events, tickers and entry_time equal on every row (asserted)")
    gap = m.label_gap.to_numpy() == 1
    u = m[~gap].reset_index(drop=True)
    assert u.reach_10h.notna().all()
    sg, z, az, be = u.sigma.to_numpy(float), u.z.to_numpy(float), u.abs_z.to_numpy(float), u.beta.to_numpy(float)
    assert np.isfinite(sg).all() and (sg > 0).all() and np.isfinite(z).all() and np.isfinite(az).all() and np.isfinite(be).all(), f"{ds}: sigma / z / abs_z / beta not finite or sigma <= 0"
    rel = np.abs(np.abs(z) - az) / np.maximum(az, 1e-300)
    assert (rel <= 1e-6).all(), f"{ds}: |z| differs from abs_z (max relative difference {rel.max():.3g})"
    gbp = np.abs(z) * sg * 1e4
    gbp_s = az * sg * 1e4
    assert np.allclose(gbp, gbp_s, rtol=1e-6, atol=0)
    wa = 1.0 / (1.0 + np.abs(be))
    prize = wa * gbp
    log(f"[VIEW D] {ds}: sigma and beta finite, sigma > 0; |z| (events.parquet) vs abs_z (summary): largest relative difference {rel.max():.3g}; spread bp = |z| x sigma x 1e4 vs abs_z x sigma x 1e4: largest relative difference {np.max(np.abs(gbp - gbp_s) / gbp_s):.3g} (asserted <= 1e-6)")
    log(f"[VIEW D] {ds}: wa = 1 / (1 + |beta|): mean {wa.mean():.4f}, median {np.median(wa):.4f}, min {wa.min():.4f}; prize bp = wa x spread bp (mean {prize.mean():.2f} vs spread {gbp.mean():.2f})")
    r = u.reach_10h.astype(bool).to_numpy()
    sp = u.split.to_numpy()
    log(f"[VIEW D] {ds}: rows in file {len(s):,}; label_gap == 1 dropped {int(gap.sum()):,}; events used {len(u):,}; reached {int(r.sum()):,} ({r.mean():.4%})")
    for name, mk in (("train+test", np.ones(len(u), bool)), ("train", sp == "train"), ("test", sp == "test")):
        rr = ref[(ref.dataset == ds) & (ref.split == name)].iloc[0]
        assert (int(mk.sum()), int(r[mk].sum())) == (int(rr.events), int(rr.reached)), f"{ds} {name}: differs from view A totals"
    log(f"[VIEW D] {ds}: events and reached for train+test, train and test equal view A's totals (asserted)")
    return az, prize, gbp, r


def main():
    assert len(sys.argv) == 3, "usage: corner_viewD.py <folder with <ds>/events_summary.parquet> <folder with <ds>/events_cols.parquet>"
    me = os.path.abspath(__file__)
    log(f"[VIEW D] script {os.path.basename(me)} sha256 {sha(me)}")
    ref = pd.read_csv(VIEWA_TOTALS)
    log(f"[VIEW D] receipt file {VIEWA_TOTALS} sha256 {sha(VIEWA_TOTALS)}")
    D = {}
    for ds in DATASETS:
        D[ds] = load(ds, os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), ref)
        log("")
    csv = []
    HD = f"{'dataset':>8} {'group':>8} | {'events':>10} {'mean':>9} {'p10':>9} {'median':>9} {'p90':>9} {'p99':>9}"

    def summary(title, k, kind):
        log(title)
        log(HD)
        for ds in DATASETS:
            az, pz, sp_, r = D[ds]
            g = pz if k == "prize" else sp_
            for name, mk in (("all", np.ones(len(g), bool)), ("reached", r), ("failed", ~r)):
                x = g[mk]
                p10, p50, p90, p99 = np.percentile(x, [10, 50, 90, 99])
                log(f"{ds:>8} {name:>8} | {len(x):>10,} {x.mean():>9.2f} {p10:>9.2f} {p50:>9.2f} {p90:>9.2f} {p99:>9.2f}")
                csv.append((ds, kind, name, len(x), int(r[mk].sum()), x.mean(), p10, p50, p90, p99, np.nan))

    summary("[VIEW D] 1. PRIZE SUMMARY in bp of the position notional (MAIN; prize = wa x |z| x sigma x 1e4, wa = 1/(1+|beta|), as SIZE1; gross, before costs); percentiles by numpy linear interpolation", "prize", "summary_prize")
    log("")
    summary("[VIEW D] 1b. SPREAD bp (SECONDARY; |z| x sigma x 1e4 = |spread - mu| in log-spread units of ln a - beta ln b, per unit of leg A, NOT bp of notional; it is (1 + |beta|) x the prize)", "spread", "summary_spread")

    nb = len(EDGES) - 1
    B = {ds: np.digitize(D[ds][0], EDGES[1:-1], right=False) for ds in DATASETS}
    for ds in DATASETS:
        assert int(np.bincount(B[ds], minlength=nb).sum()) == len(D[ds][0])
    log("")
    log("[VIEW D] 2. BY |z| BAND (view C's bands, by abs_z): events, median and mean PRIZE bp of notional (main) | median and mean SPREAD bp (secondary)")
    log(f"{'band':>12} | " + " | ".join(f"{ds:^47}" for ds in DATASETS))
    log(f"{'':>12} | " + " | ".join(f"{'events':>10} {'prize med':>9} {'prize mean':>10} {'sprd med':>8} {'sprd mean':>9}" for _ in DATASETS))
    for i in range(nb):
        parts = []
        for ds in DATASETS:
            az, pz, sp_, r = D[ds]
            mk = B[ds] == i
            if not mk.any():
                parts.append(f"{0:>10,} {'n/a':>9} {'n/a':>10} {'n/a':>8} {'n/a':>9}")
            else:
                parts.append(f"{int(mk.sum()):>10,} {np.median(pz[mk]):>9.2f} {pz[mk].mean():>10.2f} {np.median(sp_[mk]):>8.2f} {sp_[mk].mean():>9.2f}")
                csv.append((ds, "band", band_name(i), int(mk.sum()), int(r[mk].sum()), pz[mk].mean(), np.nan, np.median(pz[mk]), np.nan, np.nan, np.nan))
                csv.append((ds, "band_spread", band_name(i), int(mk.sum()), int(r[mk].sum()), sp_[mk].mean(), np.nan, np.median(sp_[mk]), np.nan, np.nan, np.nan))
        log(f"{band_name(i):>12} | " + " | ".join(parts))

    log("")
    log("[VIEW D] 3. GROSS PRIZE IF REACHED = sum of prize bp over REACHED events / ALL events (bp of notional, GROSS, BEFORE COSTS, failures counted as zero): the average bp of notional a revert pays per event taken; the spread-bp version (secondary) beside it")
    log(f"{'band':>12} | " + " | ".join(f"{ds:^36}" for ds in DATASETS))
    log(f"{'':>12} | " + " | ".join(f"{'events':>10} {'reached':>8} {'prize/ev':>8} {'sprd/ev':>8}" for _ in DATASETS))
    for i in range(nb + 1):
        parts = []
        for ds in DATASETS:
            az, pz, sp_, r = D[ds]
            mk = (B[ds] == i) if i < nb else np.ones(len(r), bool)
            n = int(mk.sum())
            if n == 0:
                parts.append(f"{0:>10,} {0:>8,} {'n/a':>8} {'n/a':>8}")
            else:
                a, b = float(pz[mk & r].sum()) / n, float(sp_[mk & r].sum()) / n
                parts.append(f"{n:>10,} {int((mk & r).sum()):>8,} {a:>8.2f} {b:>8.2f}")
                lab = band_name(i) if i < nb else "all"
                csv.append((ds, "gross_prize_band" if i < nb else "gross_prize_all", lab, n, int((mk & r).sum()), np.nan, np.nan, np.nan, np.nan, np.nan, a))
        log(f"{(band_name(i) if i < nb else 'ALL EVENTS'):>12} | " + " | ".join(parts))

    log("")
    log("[VIEW D] 4. SCALE ONLY: SIZE1's taker cost reference (bp of notional, the same basis as the prize above), read from the log (printed verbatim)")
    L = [x.rstrip("\n") for x in open(SIZE1_LOG)]
    i_all = [i for i, x in enumerate(L) if "--- ALL:" in x]
    assert len(i_all) == 1, "expected one '--- ALL:' line in the SIZE1 log"
    j = i_all[0] + 1
    while j < len(L) and "--- " not in L[j]:
        j += 1
    blk = L[i_all[0]:j]
    hdr = [x for x in blk if "measure" in x and "mean" in x]
    tk = [x for x in blk if "taker cost bp" in x]
    assert len(hdr) == 1 and len(tk) == 1, "SIZE1 block not in the expected layout"
    log(f"  source: {os.path.relpath(SIZE1_LOG, REPO)} (sha256 {sha(SIZE1_LOG)})")
    for x in (L[i_all[0]], hdr[0], tk[0]):
        log(f"  {x}")

    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame(csv, columns=["dataset", "kind", "label", "events", "reached", "mean_bp", "p10_bp", "median_bp", "p90_bp", "p99_bp", "gross_prize_bp_per_event"]).to_csv(f"{OUT}/viewD.csv", index=False, float_format="%.6f")
    log("")
    log(f"[VIEW D] CSV written: {OUT}/viewD.csv (data file, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("[VIEW D] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
