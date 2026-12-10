"""HL-PROB1 readout items asked for by the planner (2026-12-10), from saved data only. No model is run, no rule is changed.

  python diagnostics/prob1_readout_items.py YTAKER_SEARCH_PARQUET FITS_DIR

For each period and each of the four settings, from the saved fit files OUT/fits/P<k>_<leaves>_<min_data>.npz:
  trees_run, best iteration, l2_best (validation L2 at the best iteration), l2_last (validation L2 after the last tree run) and l2_last / l2_best - 1.
Beside each l2_best: the constant-guess L2 of the period's validation rows = the variance (ddof 0) of the validation y_taker, i.e. the L2 of always guessing the validation mean,
and l2_best / constant - 1 (negative = the trees beat the constant). The validation rows are rebuilt with the matrix's own row rule (status ok, t0 >= ROW_START, stable sort by t0, y cast to float32,
prob1_matrix.periods / fold_ranges) and their count is asserted equal to the length of the saved val_pred. Nothing is typed by hand.
"""
import os
import sys

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import prob1_matrix as PM  # noqa: E402


def main():
    yt_path, fits = sys.argv[1], sys.argv[2]
    assert "vault" not in (yt_path + fits).lower(), "refusing a vault path"
    yt = pq.read_table(yt_path, columns=["split", "t0", "status", "y_taker"])
    status = yt.column("status").to_numpy()
    assert status.dtype == np.int8
    t0 = yt.column("t0").to_numpy().astype("datetime64[ns]")
    split = np.array(yt.column("split").to_pylist())
    y = yt.column("y_taker").cast(pa.float64()).to_numpy()
    ok = status == PM.STATUS_OK
    sel = np.flatnonzero(ok & (t0 >= np.datetime64(PM.ROW_START)))
    order = sel[np.argsort(t0[sel], kind="stable")]
    t0s, ys = t0[order], y[order].astype(np.float32).astype(np.float64)
    first_test = t0s[split[order] == "test"].min()
    print(f"[PROB1-READOUT] model rows {len(order):,}; first test t0 {first_test}")
    print("[PROB1-READOUT] period setting(leaves,min_data) trees_run best_iter l2_best l2_last l2_last/l2_best-1 constant_L2(validation variance) l2_best/constant-1")
    for p in PM.periods(t0s, first_test):
        k = p["name"]
        a, b = p["val"]
        yv = ys[a:b]
        const = float(np.var(yv))
        for nl in (63, 255):
            for md in (1000, 10000):
                z = np.load(os.path.join(fits, f"{k}_{nl}_{md}.npz"))
                assert len(z["val_pred"]) == len(yv), f"{k}: saved val_pred has {len(z['val_pred'])} rows, rebuilt validation has {len(yv)}"
                lb, ll = float(z["l2_best"]), float(z["l2_last"])
                print(f"[PROB1-READOUT] {k} ({nl},{md}) {int(z['trees_run'])} {int(z['best'])} {lb:.2f} {ll:.2f} {ll / lb - 1:+.4f} {const:.2f} {lb / const - 1:+.4f}")
    print("[PROB1-READOUT] done")


if __name__ == "__main__":
    main()
