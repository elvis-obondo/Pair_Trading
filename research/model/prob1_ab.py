"""HL-PROB1 follow-up A and B on the existing full run (planner task 2026-12-10, user). No new model choices; prob1_run.py and prob1_eval.py are untouched (code hash stays the one in run_config.json).

  python prob1_ab.py refit   SETS_DIR OUT_DIR AB_DIR     (AWS: needs the matrix)  re-fits on each period's refit rows, saves the trees, and for the periods ruling A changes the default's test predictions
  python prob1_ab.py analyse SETS_DIR OUT_DIR AB_DIR     (laptop: saved files only) prints the logs of parts A, B1, B2, B3, B4, B5 into AB_DIR/logs/

RULING A (planner): a setting replaces the default (63, 10000) only if its average bp per pick is HIGHER than the default's in BOTH validation months, with "no picks" (NaN) counted as 0 bp on BOTH sides. If several qualify, the highest mean of the two monthly
averages wins. Inputs are the monthly averages printed in prob1_fit.log ("setting choice" lines), checked equal to P*_meta.json. For every period the choice is printed beside the as-coded choice. For a period whose choice changes, the new setting is re-fitted on the
period's refit rows (t0 <= S - 10 h) with ITS OWN early-stopped tree count from the run (fits/P<k>_<leaves>_<min_data>.npz 'best'), same Dataset construction, parameters and thread count as prob1_run.fit_trees, and predicts the period's test rows.
DETERMINISM RECEIPT: the as-coded chosen setting is re-fitted the same way in EVERY period; its test predictions must equal the saved P<k>_test.npz pred_trees exactly (np.array_equal). A False receipt is logged, the run continues through all six periods and saves the ruling-A predictions, then exits 1; analyse refuses to print B1 unless all six receipts are True. Those re-fits also give the trees (B1).
Gate under ruling A uses the saved C1 and C2 picks unchanged. As-coded results are re-computed here and asserted equal, line for line, to all five [PROB1-GATE] lines of each label in prob1_report.log (per-period averages, tests 1-3, test 4 vs C1, test 4 vs C2, verdict).

PARTS (analyse): A the choice, the refit receipts and the gate under ruling A (overlap allowed and one position per pair) beside the as-coded gate; B1 the chosen trees (splits, thresholds, leaf values, leaf counts); B2 ties at the 24 h cutoff
(distinct prediction values; events equal to the cutoff; picks that entered only through a tie; the code includes ties: pick = score >= cutoff); B3 the 'prediction > 0' filter (top-1% events it removes; results and gate with it off, PROB1 and C1);
B4 gate tests 3 and 4 with whole calendar weeks (Monday to Sunday, UTC, by the event's t0) as the resampling unit, 10,000 draws, seed 12345, per period (averaged over periods as in the gate) and pooled over the test span (all picks together as one period);
B5 picks, total $ (y / 1e4 x 300) and average bp by week, and the share of total profit from the best 3 weeks. B2, B3 and B5 are also run for the ruling-A version where A changes a period. B1 and B4 are as-coded.
The vault is never read.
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
import prob1_matrix as PM  # noqa: E402
import prob1_run as R  # noqa: E402

DEFAULT = R.DEFAULT
SETTINGS = [tuple(s) for s in R.SETTINGS]
SEED, NREP = R.SEED_BOOT, R.N_REP
DAY = 86400 * 10 ** 9


def nz(x):
    return 0.0 if x != x else float(x)


def choose_a(avgs, default=DEFAULT):
    """ruling A. avgs: {setting: (avg1, avg2)}, NaN = no picks = 0 bp. Returns (chosen, qualifiers)."""
    d1, d2 = nz(avgs[default][0]), nz(avgs[default][1])
    q = [k for k, (a1, a2) in avgs.items() if k != default and nz(a1) > d1 and nz(a2) > d2]
    if not q:
        return default, []
    return max(q, key=lambda k: (nz(avgs[k][0]) + nz(avgs[k][1])) / 2), q


def fit_log_avgs(out):
    """{period: {setting: (avg1, avg2)}} parsed from the 'setting choice' lines of prob1_fit.log, asserted equal to P*_meta.json."""
    res = {}
    for l in open(os.path.join(out, "prob1_fit.log")):
        if "setting choice: monthly average bp per pick " not in l:
            continue
        k = l.split()[1]
        txt = l.split("monthly average bp per pick ", 1)[1].split("; settings beating")[0]
        res[k] = {tuple(s): v for s, v in eval(txt, {"nan": float("nan")}).items()}
    assert sorted(res) == [f"P{i}" for i in range(1, 7)], sorted(res)
    for k in res:
        meta = json.load(open(os.path.join(out, f"{k}_meta.json")))["trees"]["avgs"]
        for s, v in res[k].items():
            m = meta[f"{s[0]}_{s[1]}"]
            assert all((a != a and b != b) or abs(a - b) < 1e-9 for a, b in zip(v, m)), f"{k} {s}: prob1_fit.log and meta differ"
    return res


def plan(out):
    """per period: as-coded chosen, ruling-A chosen, qualifiers, averages."""
    avgs = fit_log_avgs(out)
    rows = {}
    for k, av in avgs.items():
        meta = json.load(open(os.path.join(out, f"{k}_meta.json")))["trees"]
        coded = tuple(meta["chosen"])
        assert E.choose_setting(av, DEFAULT)[0] == coded
        a, q = choose_a(av)
        rows[k] = {"avgs": av, "coded": coded, "a": a, "q": q}
    return rows


# ---------------------------------------------------------------------------------------------------------------------------------------------- refit (AWS)
def refit_stage(sets_dir, out, ab):
    import lightgbm as lgb
    os.makedirs(ab, exist_ok=True)
    logf = open(os.path.join(ab, "prob1_ab_refit.log"), "w", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    nphys = max(1, (os.cpu_count() or 1) // 2)       # the same thread rule as prob1_run.fit_stage
    cfg = json.load(open(os.path.join(out, "run_config.json")))
    assert cfg["code_hash"] == R.code_hash(), "the code on disk is not the code that made the full run"
    log(f"[PROB1-AB] refit start {time.strftime('%FT%TZ', time.gmtime())}; threads {nphys}; lightgbm {lgb.__version__}; code hash {R.code_hash()}")
    pl = plan(out)
    for k, r in pl.items():
        log(f"[PROB1-AB] {k}: as-coded {r['coded']}, ruling A {r['a']}" + ("  CHANGED" if r["a"] != r["coded"] else ""))
    M = PM.assemble(sets_dir, log)
    X, y = M["X"], M["y"]
    names = M["names"]
    assert R.stamp(names) == cfg["cols_hash"], "column list or code differs from run_config.json"
    bad = []
    for p in M["periods"]:
        k = p["name"]
        i_s, i_e = p["test"]
        i_v1 = p["val"][1]
        z = np.load(os.path.join(out, f"{k}_test.npz"))
        assert np.array_equal(z["event_id"], M["event_id"][i_s:i_e]), f"{k}: test rows differ from the full run"
        t = time.time()
        prm = {"max_bin": 255, "feature_pre_filter": False, "bin_construct_sample_cnt": i_v1, "verbose": -1}
        dg = R.degenerate_cols(X, 0, i_v1)
        cols = None if len(dg) == 0 else np.setdiff1d(np.arange(X.shape[1]), dg)
        nm = names if cols is None else [names[j] for j in cols]
        dre = lgb.Dataset(R.view(X, 0, i_v1, cols), y[:i_v1], params=prm, free_raw_data=False).construct()
        todo = [("coded", pl[k]["coded"])] + ([("A", pl[k]["a"])] if pl[k]["a"] != pl[k]["coded"] else [])
        for tag, s in todo:
            best = int(np.load(os.path.join(out, "fits", f"{k}_{s[0]}_{s[1]}.npz"))["best"])
            bst = lgb.train(dict(R.BASE, num_leaves=s[0], min_data_in_leaf=s[1], num_threads=nphys), dre, num_boost_round=best)
            pred = bst.predict(R.view(X, i_s, i_e, cols), num_threads=nphys).astype(np.float32)
            df = bst.trees_to_dataframe()
            df["split_feature"] = df["split_feature"].map(lambda f: nm[int(f.split("_")[1])] if isinstance(f, str) else f)
            df.to_csv(os.path.join(ab, f"trees_{k}_{tag}_{s[0]}_{s[1]}.csv"), index=False)
            if tag == "coded":
                same = bool(np.array_equal(pred, z["pred_trees"]))
                log(f"[PROB1-AB] {k} DETERMINISM: as-coded refit {s} with {best} trees on {i_v1:,} rows; test predictions equal the saved pred_trees exactly: {same}")
                if not same:
                    bad.append(k)      # logged and counted; the run goes on so that the ruling-A predictions are saved either way
            else:
                tmp = os.path.join(ab, f"A_{k}_pred.tmp.npz")
                np.savez(tmp, event_id=M["event_id"][i_s:i_e], pred=pred, setting=np.array(s), best=best, cols_hash=R.stamp(names))
                os.replace(tmp, os.path.join(ab, f"A_{k}_pred.npz"))
                log(f"[PROB1-AB] {k} RULING A: refit {s} with {best} trees on {i_v1:,} rows; test predictions {len(pred):,} saved")
            del bst
        log(f"[PROB1-AB] {k} done in {time.time() - t:.0f} s")
        del dre
    assert "vault_loader" not in sys.modules
    log(f"[PROB1-AB] vault_loader was not imported (asserted); refit done; periods whose as-coded refit did NOT reproduce the saved predictions: {bad}")
    if bad:
        sys.exit(1)


# ---------------------------------------------------------------------------------------------------------------------------------------------- analysis (laptop)
def build_P(sets_dir, out, a_preds=None):
    """same per-period arrays as prob1_report.report_stage. a_preds: {period index: predictions} replaces pred_trees (ruling A)."""
    import pyarrow.parquet as pq
    cfg = json.load(open(os.path.join(out, "run_config.json")))
    assert cfg["code_hash"] == R.code_hash()
    yt = pq.read_table(os.path.join(sets_dir, "ytaker_search.parquet"), columns=["event_id", "exit_k", "wa", "wb", "status", "y_taker"]).to_pandas().set_index("event_id")
    es = pq.read_table(os.path.join(sets_dir, "events_summary.parquet"), columns=["event_id", "ticker_a", "ticker_b"]).to_pandas().set_index("event_id")
    pairs = {}
    P = []
    for k in range(1, 7):
        z = np.load(os.path.join(out, f"P{k}_test.npz"))
        assert str(z["cols_hash"]) == cfg["cols_hash"]
        meta = json.load(open(os.path.join(out, f"P{k}_meta.json")))
        d = yt.loc[z["event_id"]]
        assert (d.status.to_numpy() == 0).all()
        assert np.array_equal(d.y_taker.to_numpy().astype(np.float32), z["y"])
        e = es.loc[z["event_id"]]
        ta, tb = e.ticker_a.to_numpy(), e.ticker_b.to_numpy()
        pt = z["pred_trees"] if not a_preds or (k - 1) not in a_preds else a_preds[k - 1]
        P.append({"t": z["t0_ns"], "y": z["y"].astype(np.float64), "absz": np.abs(z["z"].astype(np.float64)), "pt": pt, "pc": z["pred_c1"], "exit_k": d.exit_k.to_numpy().astype(np.int64),
                  "pair": np.array([pairs.setdefault((a, b), len(pairs)) for a, b in zip(ta, tb)]), "S": R.ns(meta["period"]["S"])})
    return P


def picks(P, which, positive=True):
    out = []
    for p in P:
        s, pos = {"PROB1": (p["pt"], positive), "C1": (p["pc"], positive), "C2": (p["absz"], False)}[which]
        out.append(E.pick_mask(p["t"], s, p["S"], pos)[0])
    return out


def one_pos(P, masks):
    """one position per pair across the six periods in time order (as prob1_report.one_pos)."""
    idx = [(k, i) for k, p in enumerate(P) for i in np.flatnonzero(masks[k])]
    pair = np.array([P[k]["pair"][i] for k, i in idx])
    st = np.array([P[k]["t"][i] // (60 * 10 ** 9) for k, i in idx], np.int64)
    du = np.array([P[k]["exit_k"][i] for k, i in idx], np.int64)
    keep = E.one_per_pair(pair, st, du)
    new = [np.zeros(len(p["y"]), bool) for p in P]
    for (k, i), kp in zip(idx, keep):
        new[k][i] = kp
    return new


def day_of(p, m):
    return (p["t"][m] // DAY).astype(np.int64)


def results(P, M, label, log, one=False):
    """readout of PROB1 / C1 / C2 and the gate (prob1_run.readout and prob1_run.gate, unchanged). M: {'PROB1','C1','C2'} -> masks per period."""
    if one:
        M = {w: one_pos(P, M[w]) for w in M}
    log(f"[PROB1-AB] ===== {label} =====")
    for w in ("PROB1", "C1", "C2"):
        R.readout(w, [(f"P{k + 1}", p["y"][M[w][k]]) for k, p in enumerate(P)], log)
    prob = [(p["y"][M["PROB1"][k]], day_of(p, M["PROB1"][k])) for k, p in enumerate(P)]
    comps = {w: [(p["y"][M[w][k]], day_of(p, M[w][k])) for k, p in enumerate(P)] for w in ("C1", "C2")}
    R.gate(prob, comps, log, label)


def ties(P, which_s, log, tag):
    """B2: per period the distinct prediction values and the events at the cutoff. Pick rule as coded: score >= cutoff and score > 0."""
    for k, p in enumerate(P):
        s = np.asarray(p[which_s], np.float64)
        cut, _n = E.window_cutoffs(p["t"], s, p["S"])
        el = np.isfinite(cut)
        m = el & (s >= cut) & (s > 0)
        eq = el & (s == cut)
        above = m & (s > cut)
        tie = m & (s == cut)
        y = p["y"]
        d = lambda mm: float(y[mm].mean()) if mm.any() else float("nan")
        log(f"[PROB1-AB] {tag} P{k + 1}: distinct prediction values {len(np.unique(p[which_s])):,} of {len(s):,} events; eligible events (cutoff exists) {int(el.sum()):,}; events equal to their cutoff {int(eq.sum()):,}; "
            f"picks {int(m.sum()):,} (score >= cutoff and > 0): strictly above the cutoff {int(above.sum()):,} (mean {d(above):.3f} bp), equal to the cutoff (entered through a tie) {int(tie.sum()):,} (mean {d(tie):.3f} bp); "
            f"share of picks that entered through a tie {tie.sum() / max(m.sum(), 1):.4f}; picks if ties were excluded (score > cutoff): {int(above.sum()):,}")


def filter_off(P, M_on, log, tag):
    """B3: per period the top-1% events (score >= cutoff) the 'prediction > 0' filter removes."""
    for w, key in (("PROB1", "pt"), ("C1", "pc")):
        for k, p in enumerate(P):
            s = np.asarray(p[key], np.float64)
            cut, _n = E.window_cutoffs(p["t"], s, p["S"])
            top = np.isfinite(cut) & (s >= cut)
            rem = top & ~(s > 0)
            log(f"[PROB1-AB] {tag} {w} P{k + 1}: top-1% events (score >= cutoff) {int(top.sum()):,}; removed by 'prediction > 0' {int(rem.sum()):,}; kept {int((top & (s > 0)).sum()):,}; mean bp of the removed {float(p['y'][rem].mean()) if rem.any() else float('nan'):.3f}")


def week_of(p, m):
    d = (p["t"][m] // DAY).astype(np.int64)
    return (d + 3) // 7       # 1970-01-01 was a Thursday: day 4 = Monday starts week 1


def week_label(w):
    return str((pd.Timestamp("1970-01-01") + pd.Timedelta(days=int(w) * 7 - 3)).date())    # the Monday


def weekly_bootstrap(P, M, log):
    """B4: tests 3 and 4 of the gate with whole calendar weeks as the unit. per period = as the gate (average over the six periods); pooled = all picks as one period."""
    prob = [(p["y"][M["PROB1"][k]], week_of(p, M["PROB1"][k])) for k, p in enumerate(P)]
    comps = {w: [(p["y"][M[w][k]], week_of(p, M[w][k])) for k, p in enumerate(P)] for w in ("C1", "C2")}
    pool = lambda lst: [(np.concatenate([a[0] for a in lst]), np.concatenate([a[1] for a in lst]))]
    for scope, pr, cm in (("PER PERIOD (average over the six periods)", prob, comps), ("POOLED (all picks of the test span as one period)", pool(prob), {w: pool(c) for w, c in comps.items()})):
        avg = np.array([y.mean() if len(y) else 0.0 for y, _w in pr])
        a_draws, _ = E.day_bootstrap([{"y_a": y, "day_a": w} for y, w in pr], NREP, SEED)
        log(f"[PROB1-AB] B4 {scope}: PROB1 average {avg.mean():.3f} bp; 3. week-resampled average, 5th percentile {np.percentile(a_draws, 5):.3f} bp > 0: {bool(np.percentile(a_draws, 5) > 0)} ({NREP} draws, seed {SEED}; weeks drawn per period: " +
            ", ".join(str(len(np.unique(w))) for _y, w in pr) + ")")
        for nm, cp in cm.items():
            cavg = np.array([y.mean() if len(y) else 0.0 for y, _w in cp])
            _, dd = E.day_bootstrap([{"y_a": a[0], "day_a": a[1], "y_b": b[0], "day_b": b[1]} for a, b in zip(pr, cp)], NREP, SEED)
            d5 = float(np.percentile(dd, 5))
            log(f"[PROB1-AB] B4 {scope}: 4. vs {nm}: PROB1 {avg.mean():.3f} bp vs {cavg.mean():.3f} bp; paired week-resampled difference 5th percentile {d5:.3f} bp; beats and 5th percentile > 0: {bool(avg.mean() > cavg.mean() and d5 > 0)}")


def by_week(P, mask, log, tag):
    """B5: picks, total $ and average bp per calendar week (Monday-Sunday) over the whole test span; the share of total profit from the best 3 weeks."""
    t = np.concatenate([p["t"][mask[k]] for k, p in enumerate(P)])
    y = np.concatenate([p["y"][mask[k]] for k, p in enumerate(P)])
    wk = ((t // DAY).astype(np.int64) + 3) // 7
    t_all = np.concatenate([p["t"] for p in P])
    w_all = np.arange(((t_all.min() // DAY) + 3) // 7, ((t_all.max() // DAY) + 3) // 7 + 1)
    tot = y.sum() / 1e4 * E.DOLLARS
    rows = []
    for w in w_all:
        mk = wk == w
        n = int(mk.sum())
        rows.append((w, n, float(y[mk].sum() / 1e4 * E.DOLLARS), float(y[mk].mean()) if n else float("nan")))
        log(f"[PROB1-AB] {tag} week {week_label(w)}: picks {n:,}, total ${rows[-1][2]:,.2f}, average {rows[-1][3]:.3f} bp")
    top3 = sorted(rows, key=lambda r: -r[2])[:3]
    log(f"[PROB1-AB] {tag} total: picks {len(y):,}, ${tot:,.2f}, weeks in the test span {len(w_all)}, weeks with picks {sum(1 for r in rows if r[1])}; best 3 weeks " + ", ".join(f"{week_label(r[0])} ${r[2]:,.2f}" for r in top3) +
        f"; share of total profit from the best 3 weeks {sum(r[2] for r in top3) / tot:.3f}")


def print_trees(ab, k, tag, s, log):
    df = pd.read_csv(os.path.join(ab, f"trees_{k}_{tag}_{s[0]}_{s[1]}.csv"))
    log(f"[PROB1-AB] B1 {k} {tag} setting {s}: {int(df.tree_index.nunique())} tree(s), {len(df)} nodes")
    for _, r in df.iterrows():
        if isinstance(r["split_feature"], str):
            log(f"[PROB1-AB] B1 {k} tree {int(r.tree_index)} node {r.node_index} depth {int(r.node_depth)}: split {r.split_feature} {r.decision_type} {r.threshold:.6g} (missing -> {r.missing_direction}), gain {r.split_gain:.6g}, count {int(r['count'])}, left {r.left_child}, right {r.right_child}")
        else:
            log(f"[PROB1-AB] B1 {k} tree {int(r.tree_index)} leaf {r.node_index} depth {int(r.node_depth)}: value {r.value:.6g}, count " + (f"{int(r['count'])}" if r['count'] == r['count'] else "n/a (single-leaf tree: no split was made)"))


def analyse_stage(sets_dir, out, ab):
    os.makedirs(os.path.join(ab, "logs"), exist_ok=True)
    handles = {}

    def mk(part):
        f = open(os.path.join(ab, "logs", f"prob1_ab_{part}.log"), "w", buffering=1)
        handles[part] = f

        def log(m):
            print(m, flush=True)
            f.write(m + "\n")
        return log

    pl = plan(out)
    changed = [k for k, r in pl.items() if r["a"] != r["coded"]]
    # ---- part A: the choice
    la = mk("A")
    la(f"[PROB1-AB] A report start {time.strftime('%FT%TZ', time.gmtime())}; code hash {R.code_hash()}")
    la("[PROB1-AB] A RULING A: a setting replaces the default (63, 10000) only if its average bp per pick is higher than the default's in BOTH validation months, NaN (no picks) = 0 bp on both sides; highest mean of the two months wins")
    for k, r in pl.items():
        la(f"[PROB1-AB] A {k}: monthly averages (NaN = no picks) " + "; ".join(f"{s} {v[0]:.3f}/{v[1]:.3f}" for s, v in r["avgs"].items()) + f"; qualifiers {r['q']}; as-coded choice {r['coded']}; ruling A choice {r['a']}" + ("  <- CHANGED" if k in changed else ""))
    la(f"[PROB1-AB] A periods changed by ruling A: {changed}")
    a_preds = {}
    for k in changed:
        z = np.load(os.path.join(ab, f"A_{k}_pred.npz"))
        full = np.load(os.path.join(out, f"{k}_test.npz"))
        assert np.array_equal(z["event_id"], full["event_id"]) and tuple(z["setting"]) == pl[k]["a"] and str(z["cols_hash"]) == json.load(open(os.path.join(out, "run_config.json")))["cols_hash"]
        a_preds[int(k[1:]) - 1] = z["pred"]
        la(f"[PROB1-AB] A {k}: refit {tuple(int(v) for v in z['setting'])} with {int(z['best'])} trees on the refit rows; {len(z['pred']):,} test predictions loaded")
    for l in open(os.path.join(ab, "prob1_ab_refit.log")):
        if "DETERMINISM" in l or "RULING A:" in l:
            la(l.rstrip())
    P0 = build_P(sets_dir, out)
    P1 = build_P(sets_dir, out, a_preds)
    # as-coded re-computation must equal the report log
    rep = [l for l in open(os.path.join(out, "prob1_report.log")) if l.startswith("[PROB1-GATE] ")]
    M0 = {w: picks(P0, w) for w in ("PROB1", "C1", "C2")}
    M1 = {w: picks(P1, w) for w in ("PROB1", "C1", "C2")}
    class _Cap:
        def __init__(self):
            self.l = []

        def __call__(self, m):
            self.l.append(m)
    for one, key in ((False, "OVERLAP ALLOWED"), (True, "ONE POSITION PER PAIR")):
        cap = _Cap()
        results(P0, M0, key, cap, one)
        mine = [l for l in cap.l if l.startswith(f"[PROB1-GATE] {key} ")]
        ref = [l.rstrip() for l in rep if l.startswith(f"[PROB1-GATE] {key} ")]
        assert len(mine) == len(ref) == 5 and mine == ref, f"as-coded {key} gate lines differ from prob1_report.log:\n" + "\n".join(mine) + "\n--\n" + "\n".join(ref)
    la("[PROB1-AB] A the as-coded gate lines (per-period averages, tests 1 to 4 and the verdict, overlap allowed and one position per pair) were re-computed here and equal prob1_report.log line for line (asserted)")
    for one, key in ((False, "OVERLAP ALLOWED"), (True, "ONE POSITION PER PAIR")):
        results(P0, M0, f"AS-CODED {key}", la, one)
        results(P1, M1, f"RULING A {key}", la, one)
    # ---- B1
    det = [l for l in open(os.path.join(ab, "prob1_ab_refit.log")) if "DETERMINISM" in l]
    assert len(det) == 6 and all(l.rstrip().endswith("True") for l in det), "an as-coded refit did not reproduce the saved predictions: B1 is not printed"
    l1 = mk("B1")
    l1("[PROB1-AB] B1 chosen trees of the as-coded run (re-fit with the saved tree count; predictions equal the saved ones, see the DETERMINISM lines)")
    for k, r in pl.items():
        print_trees(ab, k, "coded", r["coded"], l1)
    for k in changed:
        print_trees(ab, k, "A", pl[k]["a"], l1)
    # ---- B2
    l2 = mk("B2")
    for P, tag in ((P0, "AS-CODED"), (P1, "RULING A")):
        if tag == "RULING A" and not changed:
            continue
        ties(P, "pt", l2, f"B2 {tag} PROB1")
    ties(P0, "pc", l2, "B2 AS-CODED C1")
    # ---- B3
    l3 = mk("B3")
    for P, tag in ((P0, "AS-CODED"), (P1, "RULING A")):
        if tag == "RULING A" and not changed:
            continue
        filter_off(P, None, l3, f"B3 {tag}")
        Mo = {"PROB1": picks(P, "PROB1", False), "C1": picks(P, "C1", False), "C2": picks(P, "C2")}
        results(P, Mo, f"B3 {tag} FILTER OFF (top 1% only), OVERLAP ALLOWED", l3, False)
    # ---- B4
    l4 = mk("B4")
    l4("[PROB1-AB] B4 as-coded picks, overlap allowed; calendar weeks Monday to Sunday (UTC, by t0)")
    assert week_label(((pd.Timestamp("2026-03-16").value // DAY) + 3) // 7) == "2026-03-16" and pd.Timestamp("2026-03-16").dayofweek == 0
    weekly_bootstrap(P0, M0, l4)
    # ---- B5
    l5 = mk("B5")
    by_week(P0, M0["PROB1"], l5, "B5 AS-CODED PROB1")
    if changed:
        by_week(P1, M1["PROB1"], l5, "B5 RULING A PROB1")
    for f in handles.values():
        f.close()
    assert "vault_loader" not in sys.modules
    print("[PROB1-AB] analysis done")


def main():
    a = sys.argv[1:]
    assert len(a) == 4 and a[0] in ("refit", "analyse"), __doc__
    for x in a:
        assert "vault" not in x.lower(), "refusing a vault path"
    (refit_stage if a[0] == "refit" else analyse_stage)(a[1], a[2], a[3])


if __name__ == "__main__":
    main()
