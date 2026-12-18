"""SPIKE3-DATA proof-day compare (docs/prompts/SPIKE3_DATA_NOTE.md section 6): a rebuilt file against the kept file, cell for cell.

    python -I research/brainstorm/spike3_oos_compare.py <label> <new_file> <old_file>

Files: parquet (compared as tables) or .npz (every array compared). Rule: the same column names in the same order and the same row count; both
tables are put in one canonical order (every column as text, sorted by all columns), then every cell is compared: equal, or blank in both
(blank = blank). Numbers are compared exactly: the same code on the same input must give the same bits. Categorical columns are compared as
their text; date columns in nanoseconds, UTC (the stored unit depends on the pandas version). Prints cells compared, cells off, and per column the count off (first 3 examples). Exit 0 when 0 off, 2 otherwise.
TOL_COLS (env, comma list; default empty = every cell exact) and TOL (env, relative bound; default 0): in a TOL_COLS float64 column a cell may
also differ by |new - old| <= TOL x |old| (both non-blank). User 2026-12-18 (option A2, after the 1-ulp gate found 615 cells of 2+ ulp in the same
cells): the 2026-10-20 ctxs proof only, TOL_COLS = open_interest,day_ntl_vlm, TOL = 1e-14, because pandas' default CSV float parser rounds
some 17-digit texts differently on Linux (AWS) than on macOS (the October pull; spike3_oos_ctxdiag.py). Every other column, mid_px included,
stays exact. Cells within the bound are counted and printed with the largest relative gap and the largest gap in ulp; they are not off.
"""
import os, sys
import numpy as np
import pandas as pd

LAB, NEW, OLD = sys.argv[1:4]
TC = [c for c in (os.environ.get("TOL_COLS") or "").split(",") if c]
TOL = float(os.environ.get("TOL") or 0)


def fail(msg):
    print(f"[CMP] {LAB}: FAIL {msg}"); sys.exit(2)


if NEW.endswith(".npz"):
    a, b = np.load(NEW, allow_pickle=False), np.load(OLD, allow_pickle=False)
    if sorted(a.files) != sorted(b.files): fail(f"arrays differ: {sorted(a.files)} vs {sorted(b.files)}")
    n = off = 0
    for k in a.files:
        x, y = a[k], b[k]
        if x.shape != y.shape or x.dtype != y.dtype: fail(f"array {k}: {x.shape} {x.dtype} vs {y.shape} {y.dtype}")
        eq = (x == y) | (pd.isna(x) & pd.isna(y)) if x.dtype.kind in "fc" else (x == y)
        n += x.size; off += int((~eq).sum())
    print(f"[CMP] {LAB}: npz arrays {len(a.files)}; cells compared {n:,}; cells off {off:,}")
    sys.exit(0 if off == 0 else 2)

A, B = pd.read_parquet(NEW), pd.read_parquet(OLD)
if list(A.columns) != list(B.columns): fail(f"columns differ: {list(A.columns)} vs {list(B.columns)}")
if len(A) != len(B): fail(f"rows {len(A):,} vs {len(B):,}")
for D in (A, B):
    for c in D.columns:
        if isinstance(D[c].dtype, pd.CategoricalDtype) or D[c].dtype == object: D[c] = D[c].astype(str)
        elif pd.api.types.is_datetime64_any_dtype(D[c]):                       # time unit (ns / us) depends on the pandas version, not the code
            D[c] = D[c].dt.tz_convert("UTC").dt.tz_localize(None).astype("datetime64[ns]") if D[c].dt.tz is not None else D[c].astype("datetime64[ns]")


def canon(D):
    k = pd.DataFrame({c: D[c].astype(str) for c in D.columns})
    return D.iloc[np.lexsort([k[c].values for c in reversed(D.columns)])].reset_index(drop=True)


A, B = canon(A), canon(B)
n = off = 0
for c in A.columns:
    x, y = A[c], B[c]
    if x.dtype != y.dtype: fail(f"column {c}: dtype {x.dtype} vs {y.dtype}")
    eq = (x.values == y.values) | (x.isna().values & y.isna().values)
    if c in TC:
        if x.dtype != np.float64: fail(f"TOL column {c} is {x.dtype}, not float64")
        both = ~eq & ~x.isna().values & ~y.isna().values
        rel = np.where(both, np.abs(x.values - y.values) / np.maximum(np.abs(y.values), 1e-300), 0.0)
        u = both & (rel <= TOL)
        ug = np.abs(x.values.view(np.int64) - y.values.view(np.int64))[u]
        print(f"[CMP] {LAB}: column {c}: {int(u.sum()):,} cells within relative {TOL:g} (allowed: TOL_COLS); largest relative gap "
              f"{(rel[u].max() if u.any() else 0):.3g}; largest gap {(int(ug.max()) if u.any() else 0)} ulp")
        eq = eq | u
    k = int((~eq).sum()); n += len(x); off += k
    if k:
        i = np.flatnonzero(~eq)[:3]
        print(f"[CMP] {LAB}: column {c}: {k:,} off; e.g. rows {i.tolist()}: new {x.values[i].tolist()} old {y.values[i].tolist()}")
print(f"[CMP] {LAB}: rows {len(A):,}; columns {A.shape[1]}; cells compared {n:,}; cells off {off:,}" + (f" (relative {TOL:g} allowed in {','.join(TC)})" if TC else ""))
sys.exit(0 if off == 0 else 2)
