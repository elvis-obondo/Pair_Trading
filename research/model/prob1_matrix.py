"""HL-PROB1 model matrix and fold rows (brief docs/prompts/HL_PROB1_TREES.md sections 2, 3). Used by the sizing run and, unchanged, by the full run.

WHAT IT BUILDS (every step logs its input count through the `log` callable):
  1. Rows: v2 search events (split train + test) with y_taker status "ok" and t0 on or after 2025-06-01, sorted by t0 (stable). Every later row range is a CONTIGUOUS slice of this order.
  2. Columns: the (file, column) rows that diagnostics/live_source_check.py rule() marks LIVE in docs/release_v1/partz_v1_pair.csv (678 rows = 676 distinct names: beta and beta_stab sit in both events and g2 and are
     read ONCE, from events, with the g2 copy asserted equal), plus the 19 G10 columns = 695 inputs. The 53 CHANGED and 393 NODE columns are never read.
  3. Role relabel: role_relabel.relabel_roles (planner's two-class ruling), z and beta passed in float64 from events.
  4. Near-copy rule (D6): of any two inputs with |Spearman| > 0.98 keep the one listed first. Decided ONCE on the rows with t0 in 2025-06 .. 2025-09 and fixed for all folds. Greedy in dictionary order: a column is dropped if
     some column KEPT before it has |rho| > 0.98 with it, so no kept pair exceeds 0.98. Spearman is pairwise-complete in this sense: each column is ranked over its own finite rows (average ties), and Pearson is taken on the
     ranks over the rows where BOTH are finite (a masked matrix product). Columns constant on those rows are not compared (they are caught by the degenerate rule).
     "Dictionary order" = the row order of partz_v1_pair.csv; a relabelled column takes the position of the first of its source columns; G10 columns follow; roles_same_dir is last.
  5. Degenerate rule (harness.drop_degenerate_for_fold, B1): a column with no finite value or one distinct finite value on the FIT rows is dropped. Per fold in the full run. The sizing matrix drops the columns degenerate
     on the largest fit (the refit rows of P6); the per-fold counts are logged.
  The matrix is float32, C-order, so every fold's rows are a copy-free slice X[a:b]. LightGBM handles NaN itself (no scaling, no clipping, no imputation).

FOLDS (section 3): validation = t0 in [S - 2 months, S); train = t0 < S - 2 months; an event is excluded when its 10-hour window (t0 .. t0 + 10 h) crosses a boundary, i.e. kept only if t0 + 10 h <= boundary:
  train -> validation boundary Vs = S - 2 months; validation -> test boundary S; refit window end -> test boundary S.
  Refit rows = ALL events with t0 <= S - 10 h, i.e. the contiguous slice [0, i_val_end); the train-to-validation gap events STAY IN (planner ruling 2026-12-10).
  P1's S = the first split = test t0; P2 .. P6 start on 2026-02-01 .. 2026-06-01; P6 ends at the last event.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "diagnostics"))
import live_source_check as L  # noqa: E402
import role_relabel as RR  # noqa: E402

STATUS_OK = 0        # ytaker_search.status is int8: diagnostics/s2_target_lib.py lines 18-20: OK, NO_ENTRY, NO_EXIT, NO_EXIT_CAP = 0, 1, 2, 3; diagnostics/ytaker2_build.py line 39: NO_SPREAD = 4
STATUS_NAMES = {0: "ok", 1: "no_entry_mid", 2: "no_exit_mid", 3: "no_exit_mid_cap", 4: "no_spread"}
ROW_START = pd.Timestamp("2025-06-01")
NEARCOPY_START, NEARCOPY_END = pd.Timestamp("2025-06-01"), pd.Timestamp("2025-10-01")   # first fold's training months 2025-06 .. 2025-09
NEARCOPY_THR = 0.98
GAP = pd.Timedelta(hours=10)
VAL_MONTHS = 2
PERIOD_STARTS = [None, "2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"]   # P1 start = first test t0
FILES = ("events", "g2", "g2b", "g3", "g4", "g5_a", "g5_b", "g5_net", "g5_shape", "g6_a", "g6_b", "g6_net", "g7", "g8", "g9a")   # file stems that hold LIVE columns


def live_columns():
    """[(file stem, column)] for every LIVE row in dictionary order, plus the dictionary index of each distinct name (first occurrence)."""
    d = pd.read_csv(L.CSV, usecols=["column", "file"])
    rows = [(f.replace(".parquet", ""), c) for f, c in zip(d.file, d.column) if L.rule(f, c)[0] == L.LIVE]
    return rows


def dictionary_index(live_rows, g10_cols):
    idx = {}
    for i, (_f, c) in enumerate(live_rows):
        idx.setdefault(c, i)
    for j, c in enumerate(g10_cols):
        idx[c] = 10 ** 6 + j
    return idx


def dict_key(c, idx):
    if c in ("roles_same_dir",):
        return 2 * 10 ** 6
    if c.startswith(("slot1_", "slot2_")):
        x = c[6:]
        if x.endswith("_sfx"):            # suffix-form pair of a stem that also exists in prefix form (role_relabel.py)
            cands = [n for n in (x[:-4] + "_a", x[:-4] + "_b") if n in idx]
        else:
            cands = [n for n in ("a_" + x, "b_" + x, x + "_a", x + "_b") + (("w_a",) if x == "w" else ()) if n in idx]
        assert cands, f"no source column for {c}"
        return min(idx[n] for n in cands)
    return idx[c]


def fold_ranges(t0, S, gap=GAP, val_months=VAL_MONTHS, test_end=None):
    """t0: sorted datetime64[ns] array of the model rows. Returns the row ranges and the gap counts for the period starting at S (Timestamp)."""
    t0 = np.asarray(t0, dtype="datetime64[ns]")
    Vs = S - pd.DateOffset(months=val_months)
    g = np.timedelta64(int(gap.value), "ns")
    ss = lambda ts, side: int(np.searchsorted(t0, pd.Timestamp(ts).to_datetime64().astype("datetime64[ns]"), side=side))   # to_datetime64 keeps nanoseconds
    i_tr = ss(Vs - gap, "right")                    # train kept: t0 <= Vs - 10 h
    i_vs = ss(Vs, "left")                           # first validation row: t0 >= Vs
    i_v1 = ss(S - gap, "right")                     # validation kept: t0 <= S - 10 h
    i_s = ss(S, "left")                             # first test row
    i_e = len(t0) if test_end is None else ss(test_end, "left")
    return {"S": S, "Vs": Vs, "train": (0, i_tr), "val": (i_vs, i_v1), "test": (i_s, i_e), "refit": (0, i_v1),
            "n_train": i_tr, "n_train_gap": i_vs - i_tr, "n_val": i_v1 - i_vs, "n_val_gap": i_s - i_v1, "n_refit": i_v1, "n_test": i_e - i_s}


def periods(t0, first_test_t0):
    starts = [pd.Timestamp(first_test_t0) if s is None else pd.Timestamp(s) for s in PERIOD_STARTS]
    out = []
    for k, S in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else None
        out.append(dict(fold_ranges(t0, S, test_end=end), name=f"P{k + 1}"))
    return out


def degenerate_1d(v):
    """True for a column with no finite value or one distinct finite value (harness.drop_degenerate_for_fold: notna count 0 or nunique <= 1; inf counts as a value)."""
    v = v[~np.isnan(v)]
    return v.size == 0 or bool(v.min() == v.max())


def degenerate_mask(X):
    return np.array([degenerate_1d(X[:, j]) for j in range(X.shape[1])], bool)


def spearman_masked(A):
    """k x k matrix of Spearman on pairwise-complete rows (ranks over each column's own finite rows). NaN where a column is constant or a pair has < 3 joint rows. A: n x k with NaN."""
    from scipy.stats import rankdata
    n, k = A.shape
    R = np.zeros((n, k))
    M = np.zeros((n, k))
    for j in range(k):
        m = ~np.isnan(A[:, j])
        if m.any():
            R[m, j] = rankdata(A[m, j]) / m.sum()
            M[m, j] = 1.0
    N = M.T @ M
    Sx = R.T @ M
    Sxy = R.T @ R
    R *= R
    Sxx = R.T @ M
    del R, M
    with np.errstate(divide="ignore", invalid="ignore"):
        mx, my = Sx / N, Sx.T / N
        cov = Sxy / N - mx * my
        vx = Sxx / N - mx * mx
        vy = Sxx.T / N - my * my
        C = cov / np.sqrt(vx * vy)
    C[N < 3] = np.nan
    return C


def greedy_keep(C, thr=NEARCOPY_THR, skip=None):
    """Columns in order; a column is dropped if a column kept before it has |rho| > thr. skip: columns left out of the comparison (constant). Returns (kept bool array, list of (dropped, kept_by, rho))."""
    k = C.shape[0]
    keep = np.ones(k, bool)
    kept = []
    log = []
    for j in range(k):
        if skip is not None and skip[j]:
            kept.append(j)
            continue
        hit = [i for i in kept if not (skip is not None and skip[i]) and abs(C[i, j]) > thr]
        if hit:
            keep[j] = False
            log.append((j, hit[0], float(C[hit[0], j])))
        else:
            kept.append(j)
    return keep, log


def build_matrix(sets_dir, log, ytaker_path=None):
    """Returns dict: X (float32, n x k), y (float32), t0 (datetime64 sorted), names, n_ok, plus step counts. sets_dir holds the v2 pair parquet files."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    P = lambda n: os.path.join(sets_dir, n + ".parquet")
    # ---- rows
    yt = pq.read_table(ytaker_path or P("ytaker_search"), columns=["event_id", "split", "t0", "status", "y_taker"])
    ev = yt.column("event_id").to_numpy()
    status = yt.column("status").to_numpy()
    assert status.dtype == np.int8, f"status is {status.dtype}, expected the int8 codes of s2_target_lib"
    t0 = yt.column("t0").to_numpy().astype("datetime64[ns]")
    split = np.array(yt.column("split").to_pylist())
    y = yt.column("y_taker").cast(pa.float64()).to_numpy()
    n_all = len(ev)
    ok = status == STATUS_OK
    log(f"[PROB1-MATRIX] step 1 rows: ytaker_search {n_all:,} events (split train {int((split == 'train').sum()):,}, test {int((split == 'test').sum()):,}); status ok {int(ok.sum()):,}; statuses { {STATUS_NAMES.get(int(k), int(k)): int(v) for k, v in zip(*np.unique(status, return_counts=True))} }")
    assert set(np.unique(split)) <= {"train", "test"}, f"unexpected split values {np.unique(split)}"
    late = t0 >= np.datetime64(ROW_START)
    log(f"[PROB1-MATRIX] step 1 rows: status ok and t0 >= {ROW_START.date()}: {int((ok & late).sum()):,} (ok rows before {ROW_START.date()} dropped: {int((ok & ~late).sum()):,})")
    sel = np.flatnonzero(ok & late)
    order = sel[np.argsort(t0[sel], kind="stable")]
    assert np.isfinite(y[order]).all(), "an ok row has a non-finite y_taker"
    t0s, ys, evs = t0[order], y[order].astype(np.float32), ev[order]
    first_test_t0 = t0s[split[order] == "test"].min()
    log(f"[PROB1-MATRIX] step 1 rows: model rows {len(order):,} (train {int((split[order] == 'train').sum()):,}, test {int((split[order] == 'test').sum()):,}); t0 {pd.Timestamp(t0s[0])} .. {pd.Timestamp(t0s[-1])}; first test t0 {pd.Timestamp(first_test_t0)}")
    # ---- keys: every file must carry the same event_id column in the same order as ytaker_search; events.parquet has no event_id, so it is matched through events_summary
    esum = pq.read_table(P("events_summary"), columns=["event_id", "ticker_a", "ticker_b", "abs_z"])
    assert np.array_equal(esum.column("event_id").to_numpy(), ev), "events_summary event_id order differs from ytaker_search"
    # ---- columns
    live = live_columns()
    g10_cols = [c for c in pq.ParquetFile(P("g10")).schema_arrow.names if c != "event_id"]
    log(f"[PROB1-MATRIX] step 2 columns: LIVE (file, column) rows {len(live)}; distinct names {len({c for _f, c in live})}; G10 columns {len(g10_cols)}")
    want = {}
    for f, c in live:
        if c in ("beta", "beta_stab") and f == "g2":
            continue                      # read once, from events; the g2 copy is asserted equal below
        want.setdefault(f, []).append(c)
    want["g10"] = g10_cols
    n_in = sum(len(v) for v in want.values())
    log(f"[PROB1-MATRIX] step 2 columns: inputs before relabel and near-copy rule {n_in} (= {len({c for _f, c in live})} + {len(g10_cols)})")
    cols = {}
    z = beta = None
    for f, names in want.items():
        if f == "events":
            assert "z" in names and "beta" in names, "z and beta must be LIVE inputs (the role relabel needs them)"
        t = pq.read_table(P(f), columns=names + (["event_id"] if f != "events" else ["ticker_a", "ticker_b"]))
        if f == "events":
            assert t.column("ticker_a").to_pylist() == esum.column("ticker_a").to_pylist() and t.column("ticker_b").to_pylist() == esum.column("ticker_b").to_pylist(), "events tickers differ from events_summary"
            zf = t.column("z").to_numpy()
            assert np.allclose(np.abs(zf), esum.column("abs_z").to_numpy(), rtol=1e-4, atol=1e-6), "events |z| differs from events_summary abs_z"
        else:
            assert np.array_equal(t.column("event_id").to_numpy(), ev), f"{f}: event_id order differs from ytaker_search"
        t = t.take(pa.array(order))
        if f == "events":
            z = t.column("z").to_numpy().astype(np.float64)
            beta = t.column("beta").to_numpy().astype(np.float64)
        for c in names:
            cols[c] = t.column(c).cast(pa.float32()).to_numpy().astype(np.float32, copy=False)
        del t
        log(f"[PROB1-MATRIX] read {f}: {len(names)} columns")
    g2 = pq.read_table(P("g2"), columns=["beta", "beta_stab"]).take(pa.array(order))
    for c in ("beta", "beta_stab"):
        assert np.allclose(g2.column(c).to_numpy(), cols[c], rtol=1e-5, atol=1e-6, equal_nan=True), f"events and g2 disagree on {c}"
    del g2
    df = pd.DataFrame(cols)
    del cols
    assert not any(df[c].dtype.kind not in "f" for c in df.columns)
    # ---- relabel
    idx = dictionary_index(live, g10_cols)
    rel = RR.relabel_roles(df, z=z, beta=beta)
    del df
    names = sorted(rel.columns, key=lambda c: (dict_key(c, idx), c))
    rel = rel[names]
    log(f"[PROB1-MATRIX] step 3 role relabel: {n_in} inputs -> {rel.shape[1]} columns (roles_same_dir added; leg pairs merged; share of rows with both legs in the same direction {float(rel['roles_same_dir'].mean()):.4f})")
    return {"rel": rel, "y": ys, "t0": t0s, "event_id": evs, "split": split[order], "first_test_t0": first_test_t0, "n_in": n_in, "n_after_relabel": rel.shape[1], "n_ok": len(order)}


def near_copy_drop(rel, t0, log):
    a = int(np.searchsorted(t0, np.datetime64(NEARCOPY_START), "left"))
    b = int(np.searchsorted(t0, np.datetime64(NEARCOPY_END), "left"))
    A = rel.iloc[a:b].to_numpy(dtype=np.float32)
    const = degenerate_mask(A)
    C = spearman_masked(A)
    log("[PROB1-MATRIX] D6 Spearman definition: each column is ranked ONCE over its own finite rows (average ties); Pearson is then taken on those ranks over the rows where BOTH columns are finite (planner ruling 2026-12-10)")
    keep, hits = greedy_keep(C, NEARCOPY_THR, skip=const)
    names = list(rel.columns)
    log(f"[PROB1-MATRIX] step 4 near-copy rule on rows t0 {NEARCOPY_START.date()} .. {(NEARCOPY_END - pd.Timedelta(days=1)).date()} ({b - a:,} rows): constant columns skipped {int(const.sum())}; pairs with |rho| > {NEARCOPY_THR}: dropped {len(hits)} of {len(names)} -> {int(keep.sum())} kept")
    for j, i, r in hits:
        log(f"[PROB1-MATRIX]   near-copy dropped {names[j]} (kept {names[i]}, rho {r:+.4f})")
    return keep, [(names[j], names[i], r) for j, i, r in hits], b - a


def assemble(sets_dir, log):
    """Everything the full run needs, in the order the sizing run measured: matrix (step 1-3), near-copy list (step 4), columns degenerate on the LARGEST fit's rows dropped (step 5; a column degenerate there is degenerate on every
    smaller fit, and LightGBM / the standardised linear model ignore a column that is constant on a fold's fit rows, so the per-fold rule of the brief is met), the six periods' row ranges, and X (float32, C-order)."""
    import gc
    M = build_matrix(sets_dir, log)
    rel, y, t0 = M.pop("rel"), M["y"], M["t0"]
    keep_nc, hits, _n = near_copy_drop(rel, t0, log)
    names_nc = [c for c, k in zip(rel.columns, keep_nc) if k]
    pr = periods(t0, M["first_test_t0"])
    big = max(pr, key=lambda p: p["n_refit"])
    assert big["name"] == "P6", f"largest fold is {big['name']}"
    i_v1 = big["val"][1]
    deg = np.array([degenerate_1d(rel[c].to_numpy()[:i_v1]) for c in names_nc])
    names = [c for c, d in zip(names_nc, deg) if not d]
    log(f"[PROB1-MATRIX] step 5 degenerate rule on the largest fit's rows (P6 refit, {i_v1:,} rows): {int(deg.sum())} dropped"
        + (f" ({[c for c, d in zip(names_nc, deg) if d]})" if deg.any() else ""))
    log(f"[PROB1-MATRIX] INPUT COUNT: {M['n_in']} before relabel -> {M['n_after_relabel']} after relabel -> {len(names_nc)} after the near-copy rule -> {len(names)} after the degenerate rule")
    X = np.empty((len(y), len(names)), np.float32)
    for j, c in enumerate(names):
        X[:, j] = rel[c].to_numpy()
    del rel
    gc.collect()
    M.update({"X": X, "names": names, "periods": pr, "near_copy_pairs": hits, "n_features": len(names)})
    return M
