"""DIAG2: DIAG1's direction and size measures, re-split by the honest label from MID1 (user 2026-12-21). Description only.

    python -I research/brainstorm/diag2.py run <diag1_rows.parquet> <mid1_rows.parquet>
    python -I research/brainstorm/diag2.py selftest

INPUTS (saved outputs, no ticks): diag1_rows (per CALM p >= 0.03 alarm: coin, T0, y, side, peak300, tpk, pre120, prem, status,
  fside, f, tf, type, x, xt; diag1.py) and mid1_rows (coin, m, y, y_clean, y_start; mid1.py). Join on coin and T0 = m + 60 s.
RECEIPT (else exit 2): 1,518 rows each, all joined, y equal; y-split reproduces DIAG1 (hit peak300 median 7.935, DIR pre120 same
  0.706); BT1 3/3/b account rerun gives 627 trades, 0 bp total -8.24 (diag1.log).
GROUPS: stored y (as DIAG1); honest y_clean (MID1 CLEAN: base P(T0), futures P(T0 + 60k), same 7.5 rule; real = moved after T0);
  and the 2 x 2 cells (stored real & honest real = "after", stored real & honest false = "early", stored false & honest real).
MEASURES per group (DIAG1 definitions; big side chosen in hindsight over (T0, T0 + 300 s]): peak300, tpk, pre120, prem (n, median,
  q1, q3, mean); DIR share pre120 > 0 / prem > 0 (move into the alarm same way as the big side after T0); REACH share peak300 >= 3,
  5, 7.5 x; BT1 3/3/b trades taken: n, mean P&L at 0 and 5 bp, total at 5 bp, share right side.
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt1 import pnl, account   # noqa: E402
from diag1 import q            # noqa: E402

log = lambda s: print(f"[DG2] {s}", flush=True)


def join(D, M):
    M = M.assign(T0=M.m + 60_000)
    J = D.merge(M[["coin", "T0", "y", "y_clean", "y_start"]].rename(columns={"y": "y_mid1"}), on=["coin", "T0"], how="left",
                validate="one_to_one")
    return J


def trades(R):
    fl = (R.status == "fill").to_numpy()
    al = [dict(coin=c, place=T0 + 1_000, cancel=(T0 + 1_000 if s == "no p0" else T0 + 121_000), fill_t=(int(tf) if f_ else None),
               exit_t=(int(xt) if f_ else None)) for c, T0, s, tf, xt, f_ in zip(R.coin, R.T0, R.status, R.tf, R.xt, fl)]
    taken, _ = account(al)
    K = R.loc[taken].copy()
    K["pnl0"] = [pnl(r.fside, r.f, r.type, r.x, 0) for r in K.itertuples()]
    K["pnl5"] = [pnl(r.fside, r.f, r.type, r.x, 5) for r in K.itertuples()]
    K["right"] = K.fside == K.side
    return K


def report(J, K):
    cells = {"stored real": J.y == 1, "stored false": J.y == 0, "honest real": J.y_clean == 1, "honest false": J.y_clean == 0,
             "after (stored real, honest real)": (J.y == 1) & (J.y_clean == 1),
             "early (stored real, honest false)": (J.y == 1) & (J.y_clean == 0),
             "late (stored false, honest real)": (J.y == 0) & (J.y_clean == 1),
             "none (stored false, honest false)": (J.y == 0) & (J.y_clean == 0)}
    log("SPLIT group | measure (x, or s for tpk) | n | median | q1 | q3 | mean")
    for g, mk in cells.items():
        G = J[mk.to_numpy()]
        for c in ("peak300", "tpk", "pre120", "prem"):
            log(f"SPLIT {g} | {c} | {q(G[c])}")
    log("DIR group | n | pre120 same | pre120 opposite | prem same | prem opposite")
    for g, mk in cells.items():
        G = J[mk.to_numpy()]
        n = len(G)
        f = lambda v: f"{v:.3f}" if n else "nan"
        log(f"DIR {g} | {n:,} | {f((G.pre120 > 0).mean())} | {f((G.pre120 < 0).mean())} | {f((G.prem > 0).mean())} | {f((G.prem < 0).mean())}")
    log("REACH group | n | peak300 >= 3 x | >= 5 x | >= 7.5 x")
    for g, mk in cells.items():
        G = J[mk.to_numpy()]
        n = len(G)
        log(f"REACH {g} | {n:,} | " + " | ".join(f"{(G.peak300 >= t).mean():.3f}" if n else "nan" for t in (3, 5, 7.5)))
    log("TRADES group | trades | mean P&L 0 bp | mean P&L 5 bp | total P&L 5 bp | share right side")
    for g, mk in cells.items():
        T = K[mk.loc[K.index].to_numpy()]
        n = len(T)
        log(f"TRADES {g} | {n:,} | " + (f"{T.pnl0.mean():.3f} | {T.pnl5.mean():.3f} | {T.pnl5.sum():.2f} | {T.right.mean():.3f}"
                                         if n else "nan | nan | 0.00 | nan"))


def selftest():
    D = pd.DataFrame({"coin": ["A", "A", "B"], "T0": [120_000, 240_000, 120_000], "y": [1, 0, 1]})
    M = pd.DataFrame({"coin": ["A", "A", "B"], "m": [60_000, 180_000, 60_000], "y": [1, 0, 1], "y_clean": [0, 1, 1], "y_start": [1, 0, 1]})
    J = join(D, M)
    assert list(J.y_clean) == [0, 1, 1] and (J.y == J.y_mid1).all() and J.y_clean.notna().all(), J
    M2 = M.copy(); M2.loc[2, "m"] = 0
    assert join(D, M2).y_clean.isna().sum() == 1
    J = pd.DataFrame({"coin": list("ABCD"), "T0": [1, 2, 3, 4], "y": [1, 1, 0, 0], "y_clean": [1, 0, 1, 0],
                      "peak300": [8.0, 4.0, 6.0, 2.0], "tpk": [10.0, 20, 30, 40], "pre120": [1.0, -1, 1, -1], "prem": [1.0, 1, -1, -1],
                      "side": [1.0, 1, -1, -1]})
    K = pd.DataFrame({"pnl0": [0.5, -0.2], "pnl5": [0.4, -0.3], "fside": [1.0, -1.0], "side": [1.0, 1.0]}, index=[0, 1])
    K["right"] = K.fside == K.side
    report(J, K)
    print("[DG2] selftest PASS")


def main(DP, MP):
    D, M = pd.read_parquet(DP), pd.read_parquet(MP)
    if len(D) != 1518 or len(M) != 1518:
        log(f"RECEIPT FAIL: rows diag1 {len(D)}, mid1 {len(M)} (need 1,518 each)"); sys.exit(2)
    J = join(D, M)
    if J.y_clean.isna().any() or not J.y_clean.isin([0, 1]).all() or (J.y != J.y_mid1).any():
        log("RECEIPT FAIL: join incomplete, y_clean not 0/1 (MID1 blank), or y differs"); sys.exit(2)
    h = J[J.y == 1]
    med, same = float(np.median(h.peak300)), float((h.pre120 > 0).mean())
    log(f"RECEIPT joined 1,518; stored real {int(J.y.sum())}, honest real {int(J.y_clean.sum())}; DIAG1 check: hit peak300 median "
        f"{med:.3f} (diag1.log 7.935), DIR pre120 same {same:.3f} (0.706)")
    if round(med, 3) != 7.935 or round(same, 3) != 0.706:
        log("RECEIPT FAIL: y-split does not reproduce DIAG1"); sys.exit(2)
    K = trades(J)
    log(f"RECEIPT BT1 rerun 3/3/b: trades {len(K)}, 0 bp total {K.pnl0.sum():.2f} (diag1.log: 627, -8.24)")
    if len(K) != 627 or round(K.pnl0.sum(), 2) != -8.24:
        log("RECEIPT FAIL: BT1 rerun does not match"); sys.exit(2)
    report(J, K)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 4:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
