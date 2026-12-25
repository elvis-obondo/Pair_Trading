"""SEC1 model confidence vs burst size (user 2026-12-25: "Confidence vs size"). Description only; nothing is fitted or thresholded.

    python -I research/brainstorm/sec1_conf.py run <calls.parquet> <sizes.parquet>
    python -I research/brainstorm/sec1_conf.py selftest

INPUT: calls.parquet (eval run i-045497be34f190aa1: every call, its scorer, target, month, coin, s, y30 and value = the scorer's score;
  for MODEL, value = p, the fold's P(y30 = 1)); sizes.parquet (size run i-011c3747c775d902a: every hit call with burst_bp and
  from_call_bp). Joined on (scorer, target, month, coin, s); receipt: every sizes row joins one hit call and every hit call one row.
BANDS: MODEL calls at 20 and at 50 a day, cut into 5 equal-count bands by p (quintiles of p over that target's calls, all 4 test months
  pooled; the folds' models differ, p is a probability in each). Per band: calls | p low - high | hit share | hits | burst bp median |
  mean | FROM CALL median (an upper bound, not a trade). Also, over the hits only: Spearman rank correlation of p with burst bp.
"""
import sys
import numpy as np
import pandas as pd

KEY = ["scorer", "target", "month", "coin", "s"]
log = lambda m: print(f"[CF1] {m}", flush=True)


def bands(p, k=5):
    """Band 0..k-1 by equal-count cut of p (rank-based, so ties never empty a band)."""
    r = pd.Series(p).rank(method="first").to_numpy()
    return np.minimum(((r - 1) * k // len(p)).astype(int), k - 1)


def spearman(x, y):
    return float(np.corrcoef(pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy())[0, 1])


def main(CP, SP):
    C = pd.read_parquet(CP, columns=KEY + ["y30", "value"])
    S = pd.read_parquet(SP, columns=KEY + ["burst_bp", "from_call_bp"])
    C["coin"], S["coin"] = C.coin.astype(str), S.coin.astype(str)
    if C.duplicated(KEY).any() or S.duplicated(KEY).any():
        log("KEY NOT UNIQUE"); sys.exit(2)
    J = C.merge(S, on=KEY, how="left", validate="one_to_one")
    hit = J.y30.to_numpy() == 1
    ok = (J.burst_bp.notna().to_numpy() == hit).all() and int(hit.sum()) == len(S)
    log(f"RECEIPT calls {len(C):,} | sizes rows {len(S):,} | hit calls {int(hit.sum()):,} | every hit has a size and no miss has one: {ok}")
    if not ok:
        sys.exit(2)
    log("BAND target | band | calls | p low - high | hit share | hits | burst bp median | mean | FROM CALL median (upper bound)")
    for X in (20, 50):
        Q = J[(J.scorer == "MODEL") & (J.target == X)].reset_index(drop=True)
        b = bands(Q.value.to_numpy(float))
        for k in range(5):
            q = Q[b == k]
            h = q[q.y30 == 1]
            med = lambda x: f"{np.median(x):.1f}" if len(x) else "nan"
            log(f"BAND {X} | {k + 1} of 5 | {len(q):,} | {q.value.min():.4f} - {q.value.max():.4f} | {(q.y30 == 1).mean():.4f} | {len(h):,} | "
                f"{med(h.burst_bp)} | {h.burst_bp.mean() if len(h) else np.nan:.1f} | {med(h.from_call_bp)}")
        H_ = Q[Q.y30 == 1]
        log(f"SPEARMAN {X} | hits {len(H_):,} | p vs burst bp {spearman(H_.value, H_.burst_bp):.3f} | p vs FROM CALL bp "
            f"{spearman(H_.value, H_.from_call_bp):.3f}")
    log("DONE")


def selftest():
    b = bands(np.array([5.0, 1, 4, 2, 3, 3, 3, 3, 3, 3]))
    assert sorted(np.bincount(b).tolist()) == [2, 2, 2, 2, 2] and b[1] == 0 and b[0] == 4, b
    assert abs(spearman([1, 2, 3], [10, 20, 30]) - 1) < 1e-12 and abs(spearman([1, 2, 3], [3, 2, 1]) + 1) < 1e-12
    print("[CF1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 4:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
