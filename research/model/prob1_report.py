"""HL-PROB1 report stage (moved out of prob1_run.py, checker ruling 2026-12-10).

  python prob1_report.py SETS_DIR OUT_DIR

The fit stage (prob1_run.py, commit 5fd2e0f, code hash 2c36ce92c06e591a) is not touched. The old report_stage in prob1_run.py stopped on its y check: the saved y is float32 (prob1_matrix casts y to float32 before the fit),
and float32 spacing near |y| = 9,928 bp is 0.001, larger than the 1e-4 tolerance. This file holds the same report_stage with ONE change: the y check is exact, np.array_equal on y_taker cast to float32 (the matrix's own cast).
Everything else is moved unchanged. The code-hash assert is kept as written, so the report refuses results made by other fit code. The report uses z["y"] (float32 as float64) for every result, the same y the fits were chosen on.
Rules, picks, gate and outputs are as in the docstring of prob1_run.py. The vault is never read (the script asserts that vault_loader was not imported).
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prob1_eval as E  # noqa: E402
import role_relabel as RR  # noqa: E402
from prob1_run import code_hash, gate, ns, readout  # noqa: E402


def report_stage(sets_dir, out):
    import pyarrow.parquet as pq
    logf = open(os.path.join(out, "prob1_report.log"), "w", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    log(f"[PROB1-RESULT] report start {time.strftime('%FT%TZ', time.gmtime())}")
    cfg = json.load(open(os.path.join(out, "run_config.json")))
    Z = []
    for k in range(1, 7):
        f = os.path.join(out, f"P{k}_test.npz")
        assert os.path.exists(f), f"{f} is missing: run the fit stage for P{k}"
        z = np.load(f)
        assert str(z["cols_hash"]) == cfg["cols_hash"], f"P{k} was made by other code or another column list than run_config.json"
        assert cfg["code_hash"] == code_hash(), "the code now on disk is not the code that made these results"
        Z.append(z)
    meta = [json.load(open(os.path.join(out, f"P{k}_meta.json"))) for k in range(1, 7)]
    # per-event details by event_id from the SEARCH files
    yt = pq.read_table(os.path.join(sets_dir, "ytaker_search.parquet"), columns=["event_id", "exit_k", "wa", "wb", "status", "y_taker"]).to_pandas()
    es = pq.read_table(os.path.join(sets_dir, "events_summary.parquet"), columns=["event_id", "ticker_a", "ticker_b"]).to_pandas()
    yt = yt.set_index("event_id")
    es = es.set_index("event_id")
    coins = {c: i for i, c in enumerate(sorted(set(es.ticker_a) | set(es.ticker_b)))}
    pairs = {}
    P = []
    for k, z in enumerate(Z):
        eid = z["event_id"]
        d = yt.loc[eid]
        assert (d.status.to_numpy() == 0).all()
        assert np.array_equal(d.y_taker.to_numpy().astype(np.float32), z["y"]), "y_taker (cast to float32 as the matrix does) differs from the saved y"
        e = es.loc[eid]
        ta, tb = e.ticker_a.to_numpy(), e.ticker_b.to_numpy()
        dir_a, dir_b = RR.directions(z["z"].astype(np.float64), z["beta"].astype(np.float64))
        P.append({"t": z["t0_ns"], "y": z["y"].astype(np.float64), "absz": np.abs(z["z"].astype(np.float64)), "pt": z["pred_trees"], "pc": z["pred_c1"], "exit_k": d.exit_k.to_numpy().astype(np.int64),
                  "wa": d.wa.to_numpy().astype(np.float64), "wb": d.wb.to_numpy().astype(np.float64), "ca": np.array([coins[c] for c in ta]), "cb": np.array([coins[c] for c in tb]),
                  "pair": np.array([pairs.setdefault((a, b), len(pairs)) for a, b in zip(ta, tb)]), "dir_a": dir_a, "dir_b": dir_b, "S": ns(meta[k]["period"]["S"])})
    log(f"[PROB1-RESULT] test rows per period: " + ", ".join(f"P{k + 1} {len(p['y']):,}" for k, p in enumerate(P)))

    def picks_for(p, which):
        if which == "PROB1":
            m, info = E.pick_mask(p["t"], p["pt"], p["S"], True)
        elif which == "C1":
            m, info = E.pick_mask(p["t"], p["pc"], p["S"], True)
        else:
            m, info = E.pick_mask(p["t"], p["absz"], p["S"], False)
        return m, info
    M = {w: [picks_for(p, w) for p in P] for w in ("PROB1", "C1", "C2")}
    for w in M:
        for k, (m, info) in enumerate(M[w]):
            log(f"[PROB1-RESULT] pick counts {w} P{k + 1}: events {info['events']:,}, skipped in the first 24 h {info['first_day_skipped']:,}, events whose window held < 100 events {info['window_lt_100']:,}, picks {info['picks']:,}")
    day = lambda p, m: (p["t"][m] // (86400 * 10 ** 9)).astype(np.int64)

    def one_pos(which, masks):
        """apply one position per pair across the six periods in time order; returns new masks."""
        idx = [(k, i) for k, p in enumerate(P) for i in np.flatnonzero(masks[k])]
        pair = np.array([P[k]["pair"][i] for k, i in idx])
        st = np.array([P[k]["t"][i] // (60 * 10 ** 9) for k, i in idx], np.int64)
        du = np.array([P[k]["exit_k"][i] for k, i in idx], np.int64)
        keep = E.one_per_pair(pair, st, du)
        new = [np.zeros(len(p["y"]), bool) for p in P]
        for (k, i), kp in zip(idx, keep):
            new[k][i] = kp
        return new

    def full_results(masks_by, label):
        log(f"[PROB1-RESULT] ===== {label} =====")
        per = {}
        for w in ("PROB1", "C1", "C2"):
            per[w] = [(f"P{k + 1}", p["y"][masks_by[w][k]]) for k, p in enumerate(P)]
            readout(w, per[w], log)
        if label.startswith("OVERLAP"):
            refs = {"|z| >= 5": [p["y"][p["absz"] >= 5] for p in P], "all events": [p["y"] for p in P]}
            for nm, arr in refs.items():
                readout(f"REF {nm}", [(f"P{k + 1}", a) for k, a in enumerate(arr)], log)
        # outlier check
        trimmed = []
        for k, (nm, yv) in enumerate(per["PROB1"]):
            ys = np.sort(yv)
            c = int(np.ceil(0.01 * len(ys)))
            tr = ys[c:len(ys) - c] if len(ys) > 2 * c else np.array([])
            trimmed.append((nm, tr))
        readout("PROB1 trimmed (best 1% and worst 1% of picks removed)", trimmed, log)
        for k, p in enumerate(P):
            m = masks_by["PROB1"][k]
            log(f"[PROB1-RESULT] {label} prediction check P{k + 1}: PROB1 picks predicted mean {p['pt'][m].astype(np.float64).mean() if m.any() else float('nan'):.3f} bp, actual mean {p['y'][m].mean() if m.any() else float('nan'):.3f} bp")
        for k, p in enumerate(P):
            a, b, c = (set(np.flatnonzero(masks_by[w][k])) for w in ("PROB1", "C1", "C2"))
            log(f"[PROB1-RESULT] {label} overlap P{k + 1}: PROB1 picks {len(a):,}; also C1 picks {len(a & b):,}; also C2 picks {len(a & c):,}")
        prob = [(p["y"][masks_by["PROB1"][k]], day(p, masks_by["PROB1"][k])) for k, p in enumerate(P)]
        comps = {w: [(p["y"][masks_by[w][k]], day(p, masks_by[w][k])) for k, p in enumerate(P)] for w in ("C1", "C2")}
        gate(prob, comps, log, label)

    base = {w: [m for m, _i in M[w]] for w in M}
    full_results(base, "OVERLAP ALLOWED")
    # drivers
    for k, m in enumerate(meta):
        log(f"[PROB1-RESULT] P{k + 1} chosen setting {m['trees']['chosen']} ({m['trees']['best_iter']} trees); settings beating the default in both months: {m['trees']['beat_default']}; C1 alpha {m['c1']['chosen_alpha']:.4g} (index {m['c1']['chosen_index']}), non-zero weights {m['c1']['nnz_refit']}")
        log(f"[PROB1-RESULT] P{k + 1} top-20 gain importance: " + "; ".join(f"{a} {b:.4g}" for a, b in m["trees"]["importance_top20"]))
    # concentration (PROB1 picks, overlap allowed)
    sel = [(k, np.flatnonzero(base["PROB1"][k])) for k in range(6)]
    cat = lambda key: np.concatenate([P[k][key][i] for k, i in sel])
    start = cat("t") // (60 * 10 ** 9)
    dur = cat("exit_k")
    va, vb = 300.0 * cat("wa") * cat("dir_a"), 300.0 * cat("wb") * cat("dir_b")
    ca, cb = cat("ca"), cat("cb")
    r = E.concentration(ca, cb, va, vb, start, dur, len(coins))
    inv = {i: c for c, i in coins.items()}
    log(f"[PROB1-RESULT] CONCENTRATION (PROB1 picks, overlap allowed; each leg held at its ENTRY dollar value 300 x weight x direction from t0 to t0 + exit_k, NO mark to market): peak net exposure in one coin ${r['peak_usd']:,.0f} "
        f"({inv[r['peak_coin']]}) at {pd.Timestamp(r['peak_minute'] * 60, unit='s')}; minutes with any coin above $1,000: {r['minutes_over']:,} of {r['minutes']:,} ({r['share_over']:.4f}); episodes {r['episodes']:,}; coins ever above $1,000: {r['coins_over_ever']}")
    prof = cat("y") / 1e4 * 300.0
    wa_, wb_ = cat("wa"), cat("wb")
    cp = np.zeros(len(coins))
    np.add.at(cp, ca, prof * wa_)
    np.add.at(cp, cb, prof * wb_)
    top = np.argsort(-cp)[:5]
    log(f"[PROB1-RESULT] CONCENTRATION profit by coin (each pick's profit split by its entry weights): total ${prof.sum():,.2f}; top 5 coins " + ", ".join(f"{inv[j]} ${cp[j]:,.2f}" for j in top)
        + f"; share of total from the top 5: {cp[top].sum() / prof.sum() if prof.sum() != 0 else float('nan'):.3f}")
    # one position per pair rerun of sections 7 and 9
    one = {w: one_pos(w, base[w]) for w in base}
    full_results(one, "ONE POSITION PER PAIR")
    assert "vault_loader" not in sys.modules
    log("[PROB1-RESULT] vault_loader was not imported (asserted); report done")


def main():
    a = sys.argv[1:]
    assert len(a) == 2, __doc__
    for x in a:
        assert "vault" not in x.lower(), "refusing a vault path"
    report_stage(a[0], a[1])


if __name__ == "__main__":
    main()
