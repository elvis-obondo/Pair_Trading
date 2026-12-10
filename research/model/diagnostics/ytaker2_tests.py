"""HL-YTAKER2 synthetic proofs for the one library change (scan_paths with a REAL view beside the PATH view) and for real_view. Each proof has a BROKEN variant that must fail. No data file is read.
The v1 proofs of s2_target_tests.py are re-run by the caller as a regression (the default call, Ar = None, must behave as before).
Run: python ytaker2_tests.py > ytaker2_tests.log
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s2_target_lib as L  # noqa: E402

KW = L.KW
ONE = (np.array([1.0]), np.array([1.0]), np.array([0.0]), np.array([0.0]), np.array([1.0]))     # s, beta, alpha, mu, sigma


def log(m):
    print(m, flush=True)


def win(n=1, a=3.0, b=0.0):
    return np.full((n, KW), a), np.full((n, KW), b)


def test_real_view():
    A = np.array([[1.0, 2.0, 3.0, 4.0]])
    src = np.array([[1, 3, 2, 3]], np.uint8)
    r = L.real_view(A, src)
    assert np.isnan(r[0, 1]) and np.isnan(r[0, 3]) and r[0, 0] == 1.0 and r[0, 2] == 3.0
    log("PASS real_view: src 3 cells become NaN, src 1 and 2 keep their value")


def test_synthetic_feeds_only_the_trigger():
    # leg a falls through mu at k = 4 on a SYNTHETIC mid (path only); the real view has no mid at k = 4..5 for leg a; real again from k = 6.
    A, B = win(1, 3.0, 0.0)
    A[0, 4:] = -1.0
    Ar = A.copy()
    Ar[0, 4:6] = np.nan                                 # synthetic minutes: path has them, the real view does not
    Br = B.copy()
    o = L.scan_paths(A, B, *ONE, Ar=Ar, Br=Br)
    assert o["status"][0] == L.OK and o["trigger_k"][0] == 4, o                   # the synthetic mid fires the trigger
    assert o["exit_k"][0] == 6, o                                                 # the exit price waits for the first minute with both REAL mids
    assert o["max_gap_len_leg"][0] == 2, o                                        # the two synthetic minutes are gaps of the real view
    # broken variant: treating the synthetic cells as real (Ar = A) exits at the trigger minute with no gap
    ob = L.scan_paths(A, B, *ONE, Ar=A, Br=B)
    assert ob["exit_k"][0] == 4 and ob["max_gap_len_leg"][0] == 0, ob
    # a synthetic mid at ENTRY is not an entry
    Ar2 = A.copy()
    Ar2[0, 0] = np.nan
    o2 = L.scan_paths(A, B, *ONE, Ar=Ar2, Br=B)
    assert o2["status"][0] == L.NO_ENTRY and not o2["gap_flag"][0], o2
    assert L.scan_paths(A, B, *ONE, Ar=A, Br=B)["status"][0] == L.OK                # broken variant: synthetic entry accepted
    log("PASS synthetic mids: they can fire the trigger (k=4) but the exit stamp is the first minute with both REAL mids (k=6), the two synthetic minutes count as gap minutes, and a synthetic entry minute gives no_entry_mid (broken variant 'treat synthetic as real': exit k=4, no gap, entry accepted)")


def test_default_equals_explicit():
    rng = np.random.default_rng(7)
    n = 3000
    A = rng.normal(2.0, 1.0, (n, KW)).cumsum(1) * 0.01 + 1.0
    B = rng.normal(0.0, 1.0, (n, KW)).cumsum(1) * 0.01
    A[rng.random((n, KW)) < 0.05] = np.nan
    B[rng.random((n, KW)) < 0.05] = np.nan
    args = (np.ones(n), np.ones(n), np.zeros(n), np.zeros(n), np.ones(n) * 0.3)
    o1 = L.scan_paths(A, B, *args)
    o2 = L.scan_paths(A, B, *args, Ar=A.copy(), Br=B.copy())
    for k, v in o1.items():
        assert np.array_equal(v, o2[k], equal_nan=True), k
    log(f"PASS default: scan_paths without the real view equals the call with Ar = A, Br = B on {n:,} random windows with gaps, every output array")


def test_poison_with_synthetic():
    rng = np.random.default_rng(11)
    n = 6000
    A = (rng.normal(0.0, 1.0, (n, KW)).cumsum(1) * 0.02) + 0.8
    B = np.zeros((n, KW))
    synth = rng.random((n, KW)) < 0.10
    gaps = rng.random((n, KW)) < 0.03
    A[gaps] = np.nan
    B[gaps & (rng.random((n, KW)) < 0.5)] = np.nan
    src = np.where(synth, 3, 1).astype(np.uint8)
    Ar, Br = L.real_view(A, src), L.real_view(B, src)
    args = (np.ones(n), np.ones(n), np.zeros(n), np.zeros(n), np.ones(n) * 0.3)
    keep = (A.copy(), B.copy(), Ar.copy(), Br.copy())
    o = L.scan_paths(A, B, *args, Ar=Ar, Br=Br)
    ix = np.flatnonzero((o["status"] == L.OK) | (o["status"] == L.NO_EXIT_CAP))
    p = L.scan_paths(A[ix], B[ix], *(a[ix] for a in args), kmax_visible=o["trigger_k"][ix], Ar=Ar[ix], Br=Br[ix])
    assert (p["trigger_k"] == o["trigger_k"][ix]).all() and (p["exit_reason"] == o["exit_reason"][ix]).all()
    # the copies are per event: the matrix rows A, Ar are untouched by the receipt
    q0 = L.scan_paths(A[ix], B[ix], *(a[ix] for a in args), kmax_visible=o["trigger_k"][ix], Ar=Ar[ix], Br=Br[ix])      # a second receipt call on the same arrays
    assert all(np.array_equal(x, y, equal_nan=True) for x, y in zip((A, B, Ar, Br), keep)), "the receipt call changed its input arrays"
    assert np.isfinite(Ar[ix]).sum() > 0 and (q0["trigger_k"] == p["trigger_k"]).all()
    log(f"PASS poison receipt with synthetic mids: on {len(ix):,} windows (10% synthetic cells, gaps) overwriting every mid after k_trig in the path AND the real arrays leaves trigger_k and exit_reason unchanged (inputs untouched)")
    # teeth: leaving the PATH arrays visible changes nothing here (the trigger reads the path), so overwrite the path only and require the real-view outputs to move
    q = L.scan_paths(A[ix], B[ix], *(a[ix] for a in args), kmax_visible=np.full(len(ix), 3), Ar=Ar[ix], Br=Br[ix])
    assert (q["trigger_k"] != o["trigger_k"][ix]).any(), "teeth: hiding everything after k = 3 must change some trigger"
    log("PASS poison test has teeth: hiding every mid after k = 3 changes the trigger on some windows")


if __name__ == "__main__":
    test_real_view()
    test_synthetic_feeds_only_the_trigger()
    test_default_equals_explicit()
    test_poison_with_synthetic()
    log("[YT2TESTS] all proofs passed")
