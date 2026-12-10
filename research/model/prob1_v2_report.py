"""HL-PROB1 v2 report: the readout (brief section 11) and the gate (section 10) on the walk-forward test predictions OUT/P<k>_test.npz written by prob1_v2.py.

  python prob1_v2_report.py SETS_DIR OUT_DIR

Picks (brief section 2, NO regime rule, NO "prediction > 0" filter; prob1_v2_eval.top1_picks): the top 1% of the trailing 24 h by (score, |z|), cutoff pair at position ceil(0.99 (n - 1)), first 24 h of each test period skipped, no pick when the window holds < 100 events.
PROB1 = the trees' score, C1 = the Lasso's score, C3 = C2 = |z| (the same rule). Reference lines: |z| >= 5 and all events of the period (no cutoff). Per-period averages count 0 bp for a period with no picks.
GATE (section 10, fixed before any results), for overlap allowed and for one position per pair (picks taken in time order across the six periods; a pick is skipped while an earlier kept pick on the same pair is open, t0 .. t0 + exit_k):
  1. the average over the 6 periods of the average bp per pick > 0;  2. at least 5 of 6 periods > 0;
  3. pooled weekly resampling: all picks of the test span as one set, whole Monday-Sunday UTC weeks (by the event's t0) drawn with replacement, 10,000 draws, seed 12345: 5th percentile of the pooled average bp > 0;
  4. PROB1 beats C1 and C3 on the 6-period average AND for each the 5th percentile of the pooled weekly-resampled difference (same drawn weeks, from the union of the weeks of both) > 0.
READOUT: per-period and pooled picks / mean / median / share > 0 / total $ (300 per pick); outlier trim (best and worst 1% of a period's picks removed); predicted vs actual on the picks; overlap with C1 and C3; peak coin exposure (each leg held at its ENTRY dollar value
300 x weight x direction from t0 to t0 + exit_k, no mark to market), minutes above $1,000, top-5 coin share of profit; picks, total $ and average bp per calendar week and the share of total profit from the best 3 weeks; distinct prediction values per period and events tied at the cutoff.
The vault is never read (the script asserts that vault_loader was not imported).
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
import prob1_v2_eval as V  # noqa: E402
import role_relabel as RR  # noqa: E402

SEED, N_REP = 12345, 10000
MIN_NS = 60 * 10 ** 9
DAY = V.DAY


def week_of(t):
    return ((np.asarray(t, np.int64) // DAY) + 3) // 7


def week_label(w):
    return str((pd.Timestamp("1970-01-01") + pd.Timedelta(days=int(w) * 7 - 3)).date())


def gate(prob, comps, log, label):
    """prob: per period (y, week) of the PROB1 picks; comps {name: same}. Tests 1-4 of section 10."""
    avg = np.array([y.mean() if len(y) else 0.0 for y, _w in prob])
    log(f"[V2-GATE] {label} per-period average bp (0 when no picks): " + ", ".join(f"P{i + 1} {v:.3f}" for i, v in enumerate(avg)))
    pool = lambda lst: [(np.concatenate([a[0] for a in lst]), np.concatenate([a[1] for a in lst]))]
    pp = pool(prob)
    c1 = bool(avg.mean() > 0)
    c2 = int((avg > 0).sum()) >= 5
    a_draws, _ = E.day_bootstrap([{"y_a": y, "day_a": w} for y, w in pp], N_REP, SEED)
    p5 = float(np.percentile(a_draws, 5))
    c3 = p5 > 0
    log(f"[V2-GATE] {label} 1. average over periods {avg.mean():.3f} bp > 0: {c1}; 2. periods > 0: {int((avg > 0).sum())} of {len(avg)} (need 5): {c2}; 3. pooled week-resampled average {pp[0][0].mean() if len(pp[0][0]) else float('nan'):.3f} bp, "
        f"5th percentile {p5:.3f} bp > 0: {c3} ({N_REP} draws, seed {SEED}, {len(np.unique(pp[0][1]))} weeks with PROB1 picks)")
    c4 = True
    for nm, cp in comps.items():
        cavg = np.array([y.mean() if len(y) else 0.0 for y, _w in cp])
        cpool = pool(cp)
        _, dd = E.day_bootstrap([{"y_a": a[0], "day_a": a[1], "y_b": b[0], "day_b": b[1]} for a, b in zip(pp, cpool)], N_REP, SEED)
        d5 = float(np.percentile(dd, 5))
        ok = bool(avg.mean() > cavg.mean() and d5 > 0)
        c4 &= ok
        log(f"[V2-GATE] {label} 4. vs {nm}: PROB1 {avg.mean():.3f} bp vs {cavg.mean():.3f} bp over the 6 periods; pooled week-resampled difference 5th percentile {d5:.3f} bp; beats and 5th percentile > 0: {ok}")
    verdict = bool(c1 and c2 and c3 and c4)
    log(f"[V2-GATE] {label} VERDICT: {'PASS' if verdict else 'FAIL'} (1: {c1}, 2: {c2}, 3: {c3}, 4: {c4})")
    return verdict


def readout(tag, per, log):
    allv = []
    for nm, yv in per:
        s = E.summ(yv)
        allv.append(yv)
        log(f"[V2-RESULT] {tag} {nm}: picks {s['n']:,}, mean {s['mean']:.3f} bp, median {s['median']:.3f}, share > 0 {s['share_pos']:.3f}, total ${s['total_usd']:,.2f}")
    s = E.summ(np.concatenate(allv) if allv else np.array([]))
    log(f"[V2-RESULT] {tag} POOLED: picks {s['n']:,}, mean {s['mean']:.3f} bp, median {s['median']:.3f}, share > 0 {s['share_pos']:.3f}, total ${s['total_usd']:,.2f}")


def load_P(sets_dir, out, log):
    import pyarrow.parquet as pq
    cfg = json.load(open(os.path.join(out, "run_config.json")))
    yt = pq.read_table(os.path.join(sets_dir, "ytaker_search.parquet"), columns=["event_id", "exit_k", "wa", "wb", "status", "y_taker"]).to_pandas().set_index("event_id")
    es = pq.read_table(os.path.join(sets_dir, "events_summary.parquet"), columns=["event_id", "ticker_a", "ticker_b"]).to_pandas().set_index("event_id")
    coins = {c: i for i, c in enumerate(sorted(set(es.ticker_a) | set(es.ticker_b)))}
    pairs = {}
    P, meta = [], []
    for k in range(1, 7):
        f = os.path.join(out, f"P{k}_test.npz")
        assert os.path.exists(f), f"{f} is missing"
        z = np.load(f)
        assert str(z["stamp"]) == cfg["stamp"], f"P{k} was made by other code or another column list than run_config.json"
        m = json.load(open(os.path.join(out, f"P{k}_meta.json")))
        meta.append(m)
        d = yt.loc[z["event_id"]]
        assert (d.status.to_numpy() == 0).all()
        assert np.array_equal(d.y_taker.to_numpy().astype(np.float32), z["y"]), "y_taker (cast to float32 as the matrix does) differs from the saved y"
        e = es.loc[z["event_id"]]
        ta, tb = e.ticker_a.to_numpy(), e.ticker_b.to_numpy()
        dir_a, dir_b = RR.directions(z["z"].astype(np.float64), z["beta"].astype(np.float64))
        P.append({"t": z["t0_ns"], "y": z["y"].astype(np.float64), "absz": np.abs(z["z"].astype(np.float64)), "pt": z["pred_trees"].astype(np.float64), "pc": z["pred_c1"].astype(np.float64), "exit_k": d.exit_k.to_numpy().astype(np.int64),
                  "wa": d.wa.to_numpy().astype(np.float64), "wb": d.wb.to_numpy().astype(np.float64), "ca": np.array([coins[c] for c in ta]), "cb": np.array([coins[c] for c in tb]),
                  "pair": np.array([pairs.setdefault((a, b), len(pairs)) for a, b in zip(ta, tb)]), "dir_a": dir_a, "dir_b": dir_b, "S": int(pd.Timestamp(m["period"]["S"]).value)})
    log("[V2-RESULT] test rows per period: " + ", ".join(f"P{k + 1} {len(p['y']):,}" for k, p in enumerate(P)))
    return P, meta, coins


def one_pos(P, masks):
    idx = [(k, i) for k, p in enumerate(P) for i in np.flatnonzero(masks[k])]
    pair = np.array([P[k]["pair"][i] for k, i in idx])
    st = np.array([P[k]["t"][i] // MIN_NS for k, i in idx], np.int64)
    du = np.array([P[k]["exit_k"][i] for k, i in idx], np.int64)
    keep = E.one_per_pair(pair, st, du)
    new = [np.zeros(len(p["y"]), bool) for p in P]
    for (k, i), kp in zip(idx, keep):
        new[k][i] = kp
    return new


def by_week(P, mask, log, tag):
    t = np.concatenate([p["t"][mask[k]] for k, p in enumerate(P)])
    y = np.concatenate([p["y"][mask[k]] for k, p in enumerate(P)])
    wk = week_of(t)
    t_all = np.concatenate([p["t"] for p in P])
    w_all = np.arange(week_of(t_all.min()), week_of(t_all.max()) + 1)
    tot = y.sum() / 1e4 * E.DOLLARS
    rows = []
    for w in w_all:
        mk = wk == w
        n = int(mk.sum())
        rows.append((w, n, float(y[mk].sum() / 1e4 * E.DOLLARS), float(y[mk].mean()) if n else float("nan")))
        log(f"[V2-RESULT] {tag} week {week_label(w)}: picks {n:,}, total ${rows[-1][2]:,.2f}, average {rows[-1][3]:.3f} bp")
    top3 = sorted(rows, key=lambda r: -r[2])[:3]
    log(f"[V2-RESULT] {tag} weeks in the test span {len(w_all)}, weeks with picks {sum(1 for r in rows if r[1])}; total picks {len(y):,}, ${tot:,.2f}; best 3 weeks " + ", ".join(f"{week_label(r[0])} ${r[2]:,.2f}" for r in top3)
        + f"; share of total profit from the best 3 weeks {sum(r[2] for r in top3) / tot if tot != 0 else float('nan'):.3f}")


def report_stage(sets_dir, out):
    logf = open(os.path.join(out, "prob1_v2_report.log"), "w", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    log(f"[V2-RESULT] report start {time.strftime('%FT%TZ', time.gmtime())}")
    P, meta, coins = load_P(sets_dir, out, log)
    inv = {i: c for c, i in coins.items()}
    M, INFO = {}, {}
    for w, key in (("PROB1", "pt"), ("C1", "pc"), ("C3", "absz")):
        res = [V.top1_picks(p["t"], p[key], p["absz"], p["S"]) for p in P]
        M[w] = [m for m, _i in res]
        INFO[w] = [i for _m, i in res]
        for k, (m, i) in enumerate(res):
            log(f"[V2-RESULT] pick counts {w} P{k + 1}: events {i['events']:,}, skipped in the first 24 h {i['first_day_skipped']:,}, events whose window held < 100 events {i['window_lt_min']:,}, picks {i['picks']:,}; "
                f"distinct score values {i['distinct_scores']:,}; events with the cutoff score {i['equal_cutoff_score']:,}; events equal to the cutoff pair (score and |z|) {i['equal_cutoff_pair']:,}")
    for k, m in enumerate(meta):
        log(f"[V2-RESULT] P{k + 1} frozen target {m['target']}, setting {m['setting']}, tree count {m['trees']} (validation score {m['val_score']:.5f}, SE {m['val_se']:.5f}); C1 target {m['c1_target']}, alpha {m['c1']['chosen_alpha']:.4g} (index {m['c1']['chosen_index']}), non-zero weights {m['c1']['nnz_refit']}")
        log(f"[V2-RESULT] P{k + 1} top-20 gain importance: " + "; ".join(f"{a} {b:.4g}" for a, b in m["importance_top20"]))
    verdicts = {}

    def full(masks, label):
        log(f"[V2-RESULT] ===== {label} =====")
        for w in ("PROB1", "C1", "C3"):
            readout(w + (" (= C2)" if w == "C3" else ""), [(f"P{k + 1}", p["y"][masks[w][k]]) for k, p in enumerate(P)], log)
        if label.startswith("OVERLAP"):
            for nm, arr in (("|z| >= 5", [p["y"][p["absz"] >= 5] for p in P]), ("all events", [p["y"] for p in P])):
                readout(f"REF {nm}", [(f"P{k + 1}", a) for k, a in enumerate(arr)], log)
        tr = []
        for k, p in enumerate(P):
            ys = np.sort(p["y"][masks["PROB1"][k]])
            c = int(np.ceil(0.01 * len(ys)))
            tr.append((f"P{k + 1}", ys[c:len(ys) - c] if len(ys) > 2 * c else np.array([])))
        readout("PROB1 trimmed (best 1% and worst 1% of picks removed)", tr, log)
        for k, p in enumerate(P):
            m = masks["PROB1"][k]
            log(f"[V2-RESULT] {label} prediction check P{k + 1}: PROB1 picks predicted mean {p['pt'][m].mean() if m.any() else float('nan'):.3f} bp, actual mean {p['y'][m].mean() if m.any() else float('nan'):.3f} bp")
            a, b, c = (set(np.flatnonzero(masks[w][k])) for w in ("PROB1", "C1", "C3"))
            log(f"[V2-RESULT] {label} overlap P{k + 1}: PROB1 picks {len(a):,}; also C1 picks {len(a & b):,}; also C3 picks {len(a & c):,}")
        wk = lambda p, m: week_of(p["t"][m])
        prob = [(p["y"][masks["PROB1"][k]], wk(p, masks["PROB1"][k])) for k, p in enumerate(P)]
        comps = {w: [(p["y"][masks[w][k]], wk(p, masks[w][k])) for k, p in enumerate(P)] for w in ("C1", "C3")}
        verdicts[label] = gate(prob, comps, log, label)
        by_week(P, masks["PROB1"], log, f"{label} PROB1")

    full(M, "OVERLAP ALLOWED")
    sel = [(k, np.flatnonzero(M["PROB1"][k])) for k in range(6)]
    cat = lambda key: np.concatenate([P[k][key][i] for k, i in sel])
    r = E.concentration(cat("ca"), cat("cb"), 300.0 * cat("wa") * cat("dir_a"), 300.0 * cat("wb") * cat("dir_b"), cat("t") // MIN_NS, cat("exit_k"), len(coins))
    log(f"[V2-RESULT] CONCENTRATION (PROB1 picks, overlap allowed; each leg held at its ENTRY dollar value 300 x weight x direction from t0 to t0 + exit_k, NO mark to market): peak net exposure in one coin ${r['peak_usd']:,.0f} "
        f"({inv[r['peak_coin']]}) at {pd.Timestamp(r['peak_minute'] * 60, unit='s')}; minutes with any coin above $1,000: {r['minutes_over']:,} of {r['minutes']:,} ({r['share_over']:.4f}); episodes {r['episodes']:,}; coins ever above $1,000: {r['coins_over_ever']}")
    prof = cat("y") / 1e4 * 300.0
    cp = np.zeros(len(coins))
    np.add.at(cp, cat("ca"), prof * cat("wa"))
    np.add.at(cp, cat("cb"), prof * cat("wb"))
    top = np.argsort(-cp)[:5]
    log(f"[V2-RESULT] CONCENTRATION profit by coin (each pick's profit split by its entry weights): total ${prof.sum():,.2f}; top 5 coins " + ", ".join(f"{inv[j]} ${cp[j]:,.2f}" for j in top)
        + f"; share of total from the top 5: {cp[top].sum() / prof.sum() if prof.sum() != 0 else float('nan'):.3f}")
    full({w: one_pos(P, M[w]) for w in M}, "ONE POSITION PER PAIR")
    log(f"[V2-RESULT] GATE SUMMARY: overlap allowed {'PASS' if verdicts['OVERLAP ALLOWED'] else 'FAIL'}; one position per pair {'PASS' if verdicts['ONE POSITION PER PAIR'] else 'FAIL'}")
    assert "vault_loader" not in sys.modules
    log("[V2-RESULT] vault_loader was not imported (asserted); report done")


def main():
    a = sys.argv[1:]
    assert len(a) == 2, __doc__
    for x in a:
        assert "vault" not in x.lower(), "refusing a vault path"
    report_stage(a[0], a[1])


if __name__ == "__main__":
    main()
