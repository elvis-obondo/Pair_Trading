"""HL-MAKER1 proofs (maker1_lib.py). Every proof has a deliberately BROKEN variant that must differ (so the proof can fail). Hand-computed cases, no data file is read.
    python -u research/model/diagnostics/maker1_tests.py > research/model/diagnostics/maker1_tests.log
"""
import hashlib
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import maker1_lib as M  # noqa: E402

K = M.K_BARS
NC = len(M.CROSS_OFFS)


def log(m):
    print(m, flush=True)


def base(n=1):
    """leg a bought at entry, leg b sold. mid0 [100, 50], hs0 [10, 20] bp -> limits [99.9, 50.1]. exit placement book [101, 49.5], hs [10, 20] bp; taker book at k_x the same; crossing books all [101, 49.5]/[10, 20] unless changed."""
    P = dict(T0=np.full(n, 1000, np.int64), XM=np.full(n, 1100, np.int64), reason=np.full(n, 2, np.int8),
             dirn=np.tile([1.0, -1.0], (n, 1)), w=np.tile([0.5, 0.5], (n, 1)), mid0=np.tile([100.0, 50.0], (n, 1)),
             lim_e=np.tile([100.0 * (1 - 0.001), 50.0 * (1 + 0.002)], (n, 1)), tick_e=np.full((n, 2), 0.05),
             lim_x=np.tile([101.0 * (1 + 0.001), 49.5 * (1 - 0.002)], (n, 1)), tick_x=np.full((n, 2), 0.05),
             mid_xc=np.tile([101.0, 49.5], (n, 1)), hs_xc=np.tile([10.0, 20.0], (n, 1)),
             HE=np.full((n, 2, K), np.nan), LE=np.full((n, 2, K), np.nan), HX=np.full((n, 2, K), np.nan), LX=np.full((n, 2, K), np.nan),
             MC=np.tile(np.array([101.0, 49.5])[None, :, None], (n, 1, NC)), HC=np.tile(np.array([10.0, 20.0])[None, :, None], (n, 1, NC)),
             CS=np.zeros((2, 50)), hbase=0, ci=np.tile([0, 1], (n, 1)))
    return P


def fill_a(P, j, low=None):
    P["LE"][:, 0, j] = P["lim_e"][:, 0] if low is None else low


def fill_b(P, j, high=None):
    P["HE"][:, 1, j] = P["lim_e"][:, 1] if high is None else high


def main():
    log(f"[MAKER1-TESTS] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; maker1_lib.py {hashlib.sha256(open(os.path.join(HERE, 'maker1_lib.py'), 'rb').read()).hexdigest()[:12]}")
    # ---- 1 lenient vs strict: a bar that only touches the limit fills LENIENT, not STRICT; a bar one tick through fills both
    P = base()
    fill_a(P, 2)
    fill_b(P, 2)
    r_len, r_str = M.run_cell(P, False, 5, 1), M.run_cell(P, True, 5, 1)
    assert r_len["status"][0] == 2 and r_str["status"][0] == 0
    P2 = base()
    fill_a(P2, 2, low=99.9 - 0.06)
    fill_b(P2, 2, high=50.1 + 0.06)
    assert M.run_cell(P2, True, 5, 1)["status"][0] == 2
    broken = M.first_fill(P["HE"][:, 0], P["LE"][:, 0], P["lim_e"][:, 0], np.array([True]), np.array([0.05]), False, 1)   # a strict test that ignores the tick
    assert broken[0] == 2 and M.first_fill(P["HE"][:, 0], P["LE"][:, 0], P["lim_e"][:, 0], np.array([True]), np.array([0.05]), True, 1)[0] == M.NONE
    log("[MAKER1-TESTS] 1 PASS lenient fills on a touch, strict needs one tick through (a strict test that ignores the tick would fill: caught)")
    # ---- 2 headline counts bars from start = 1; the extra line counts from 0
    P = base()
    fill_a(P, 0)
    fill_b(P, 0)
    assert M.run_cell(P, False, 5, 1)["status"][0] == 0 and M.run_cell(P, False, 5, 0)["status"][0] == 2
    log("[MAKER1-TESTS] 2 PASS a fill only in bar t0 is missed in the headline (bars t0+1 ..) and kept in the extra line (bars t0 ..); ignoring the start offset would keep it in both: caught")
    # ---- 3 window length: a fill at bar label t0+3 is outside W=1 (bars t0+1) and inside W=5 and W=15
    P = base()
    fill_a(P, 3)
    fill_b(P, 3)
    assert [int(M.run_cell(P, False, W, 1)["status"][0]) for W in (1, 5, 15)] == [0, 2, 2]
    P = base()
    fill_a(P, 7)
    fill_b(P, 7)
    assert [int(M.run_cell(P, False, W, 1)["status"][0]) for W in (1, 5, 15)] == [0, 0, 2]
    log("[MAKER1-TESTS] 3 PASS the window holds exactly W bars from the start (fill at label +3 is in W=5 and 15, not 1; label +7 only in W=15)")
    # ---- 4 ruling A: a fill whose stamp (end of the bar) is at or after k_x is unfilled
    P = base()
    P["XM"][:] = 1003
    fill_a(P, 2)          # stamp 1000 + 2 + 1 = 1003 = k_x -> unfilled
    fill_b(P, 1)          # stamp 1002 < k_x -> filled
    r = M.run_cell(P, False, 5, 0)
    assert r["status"][0] == 1 and r["entry_filled"][0].tolist() == [False, True]
    P["XM"][:] = 1004                               # broken variant: with k_x one minute later the same fill (stamp 1003) IS before k_x, so both legs fill: the boundary is exactly at k_x
    assert M.run_cell(P, False, 5, 0)["status"][0] == 2
    log("[MAKER1-TESTS] 4 PASS a fill stamped at k_x is unfilled and one stamped before it is filled (a '<=' variant would count the fill at k_x: caught by the status 1 assertion)")
    # ---- 5 hand-computed net, both legs filled, timeout exit as taker at k_x
    P = base()
    fill_a(P, 1)
    fill_b(P, 1)
    r = M.run_cell(P, False, 5, 1)
    gross = 49.95 + 50.1
    fee_in = 1.5 * (0.5 * 99.9 / 100 + 0.5 * 50.1 / 50)
    px_a, px_b = 101 * (1 - 0.001), 49.5 * (1 + 0.002)
    fee_out = 4.5 * (0.5 * px_a / 100 + 0.5 * px_b / 50)
    assert abs(r["gross"][0] - gross) < 1e-9, r["gross"]
    assert abs(r["fee_in"][0] - fee_in) < 1e-9 and abs(r["fee_out"][0] - fee_out) < 1e-9
    assert abs(r["net"][0] - (gross - fee_in - fee_out)) < 1e-9 and abs(r["net"][0] - 94.0470675) < 1e-6
    wrong = gross - 4.5 * 1.0 - 4.5 * 1.0           # all-taker, mid-weighted fees: differs
    assert abs(r["net"][0] - wrong) > 1.0
    log(f"[MAKER1-TESTS] 5 PASS both legs filled, timeout exit: gross {r['gross'][0]:.4f}, fee in {r['fee_in'][0]:.5f}, fee out {r['fee_out'][0]:.5f}, net {r['net'][0]:.7f} equal the hand values (94.0470675); an all-taker mid-weighted fee would differ by more than 1 bp")
    # ---- 6 one leg filled: held, closed as taker at k_x, only that leg counts
    P = base()
    fill_a(P, 1)
    P["reason"][:] = 1                              # even for reason mu the one-leg trade is closed as taker at k_x
    r = M.run_cell(P, False, 5, 1)
    exp = 49.95 - 1.5 * (0.5 * 99.9 / 100) - 4.5 * (0.5 * px_a / 100)
    assert r["status"][0] == 1 and abs(r["net"][0] - exp) < 1e-9 and abs(r["net"][0] - 46.9305225) < 1e-6
    assert r["exit_maker"].sum() == 0 and r["exit_attempt"].sum() == 0
    log("[MAKER1-TESTS] 6 PASS one leg filled: status 1, net 46.9305225 = that leg's gross - maker entry fee - taker exit fee (both legs would give 94.05: caught); no passive exit even for reason mu")
    # ---- 7 reason mu, both legs filled: passive exits, a leg unfilled at the window end crosses at the window-end book
    P = base()
    fill_a(P, 1)
    fill_b(P, 1)
    P["reason"][:] = 1
    P["HX"][:, 0, 3] = P["lim_x"][:, 0]            # leg a sells at the ask, fills in bar label k_x+3 (inside bars k_x+1 .. k_x+5), stamp k_x+4
    j = M.CROSS_OFFS.index(6)                       # W=5, start=1 -> window end k_x + 6
    P["MC"][:, :, j] = [102.0, 49.0]
    P["HC"][:, :, j] = [10.0, 20.0]
    r = M.run_cell(P, False, 5, 1)
    assert r["exit_maker"][0].tolist() == [True, False] and r["exit_attempt"][0].tolist() == [True, True]
    px_a_x = 101.0 * 1.001
    px_b_x = 49.0 * (1 + 0.002)
    exp_fee_out = 1.5 * (0.5 * px_a_x / 100) + 4.5 * (0.5 * px_b_x / 50)
    exp_gross = 1e4 * 0.5 * (px_a_x - 99.9) / 100 + 1e4 * (-1) * 0.5 * (px_b_x - 50.1) / 50
    assert abs(r["fee_out"][0] - exp_fee_out) < 1e-9 and abs(r["gross"][0] - exp_gross) < 1e-9
    r0 = M.run_cell(P, False, 5, 0)                 # extra line: window end k_x + 5, bars k_x .. k_x+4: the fill at label k_x+3 is still inside
    assert r0["exit_maker"][0].tolist() == [True, False]
    P["HX"][:, 0, 3] = np.nan
    P["HX"][:, 0, 0] = P["lim_x"][:, 0]            # a fill only in bar k_x: counted in the extra line, not in the headline
    assert M.run_cell(P, False, 5, 0)["exit_maker"][0, 0] and not M.run_cell(P, False, 5, 1)["exit_maker"][0, 0]
    log("[MAKER1-TESTS] 7 PASS passive exit: leg a fills at the ask (maker fee 1.5), leg b crosses at the window-end book (taker 4.5, price 49 x 1.002); fee and gross equal the hand values; a bar-k_x fill counts only in the extra line")
    # ---- 8 funding boundaries H with floor_hour(fill) < H <= exit
    CS = np.zeros((2, 20))
    rates = 0.0001 * np.arange(19)                   # hour h pays 0.0001 x h
    CS[:, 1:] = np.cumsum(rates)[None, :]
    f = M.funding_leg(CS, 0, np.array([0]), np.array([2 * 60 + 5]), np.array([6 * 60 + 10]), np.array([1.0]), np.array([0.5]))
    exp = 1e4 * (-1.0 * (rates[3] + rates[4] + rates[5] + rates[6]) * 0.5)
    assert abs(f[0] - exp) < 1e-9
    wrong = 1e4 * (-1.0 * (rates[2] + rates[3] + rates[4] + rates[5] + rates[6]) * 0.5)
    assert abs(f[0] - wrong) > 1e-6
    f0 = M.funding_leg(CS, 0, np.array([0]), np.array([2 * 60 + 5]), np.array([2 * 60 + 50]), np.array([1.0]), np.array([0.5]))
    assert f0[0] == 0.0
    fs = M.funding_leg(CS, 0, np.array([0]), np.array([2 * 60 + 5]), np.array([6 * 60 + 10]), np.array([-1.0]), np.array([0.5]))
    assert abs(fs[0] + f[0]) < 1e-9
    log("[MAKER1-TESTS] 8 PASS funding pays hours H = floor_hour(fill)+1 .. exit hour (hours 3..6 for a fill at 02:05 and exit 06:10), 0 inside one hour, and a short leg receives what a long leg pays; including the fill hour would differ: caught")
    # ---- 9 book resolution: placement never uses +1; crossing may; stamp beats -1; -1 beats +1
    nc, nm = 1, 10
    MID = np.full((nc, nm), np.nan)
    HS = np.full((nc, nm), np.nan)
    GOOD = np.zeros((nc, nm), bool)

    def setrow(m, mid):
        MID[0, m] = mid
        HS[0, m] = 5.0
        GOOD[0, m] = True
    setrow(6, 7.0)                                   # only the row at stamp+1 (stamp 5) is good
    ci = np.array([0])
    mid, hs, kind = M.resolve_book(MID, HS, GOOD, ci, np.array([5]), 0, False)
    assert kind[0] == M.KIND_NONE and np.isnan(mid[0])
    mid, hs, kind = M.resolve_book(MID, HS, GOOD, ci, np.array([5]), 0, True)
    assert kind[0] == M.KIND_LATER and mid[0] == 7.0
    setrow(4, 4.0)
    assert M.resolve_book(MID, HS, GOOD, ci, np.array([5]), 0, True)[2][0] == M.KIND_EARLIER      # tie: earlier first
    assert M.resolve_book(MID, HS, GOOD, ci, np.array([5]), 0, False)[0][0] == 4.0
    setrow(5, 5.0)
    assert M.resolve_book(MID, HS, GOOD, ci, np.array([5]), 0, True)[2][0] == M.KIND_STAMP
    log("[MAKER1-TESTS] 9 PASS book rule: at a placement stamp a good row only at +1 is NO row (look-ahead refused); crossing stamps take +1; the stamp beats -1 and -1 beats +1 on a tie; an allow_later placement would have returned the +1 row: caught")
    # ---- 10 a NaN bar never fills; no tick means strict = lenient
    P = base()
    fill_a(P, 1)
    fill_b(P, 1)
    P["LE"][:, 0, 1] = np.nan
    assert M.run_cell(P, False, 5, 1)["status"][0] == 1
    P = base()
    fill_a(P, 2)
    fill_b(P, 2)
    P["tick_e"][:] = np.nan
    assert M.run_cell(P, True, 5, 1)["status"][0] == 2
    log("[MAKER1-TESTS] 10 PASS a missing bar (no trade) never fills; with no tick, strict equals lenient")
    # ---- 11 vectorisation: many identical events give identical results
    P = base(5)
    fill_a(P, 1)
    fill_b(P, 1)
    r = M.run_cell(P, True, 5, 1)
    assert (r["status"] == r["status"][0]).all() and np.allclose(r["net"], r["net"][0])
    log("[MAKER1-TESTS] 11 PASS identical events give identical results in a 5-event batch")
    log("[MAKER1-TESTS] ALL PROOFS PASSED")


if __name__ == "__main__":
    main()
