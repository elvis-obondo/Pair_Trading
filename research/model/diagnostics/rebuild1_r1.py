"""HL-REBUILD1 Part B, receipt R1 (path proof). Runs in a SECOND tree whose bar directory holds v1's last-trade CLOSE bars (the d3 30-minute files of the 197 panel coins).

    cd /root/pt_r1 && python -u research/model/diagnostics/rebuild1_r1.py > $REBUILD1_WORK/rebuild1_r1.log

master_events.pair_events (the v1 trigger, unchanged, imported as a module exactly as the stage runs it) is run on the close panel of this tree for a seeded sample of 150 pairs of the 197-column pair list. The
events must equal v1's saved events of those pairs (s3://.../master/versions/v1/pair/events.parquet, pulled to $REBUILD1_WORK/v1_events.parquet): the same set of (pair, entry_time), and ticker, z, threshold, beta,
alpha, mu, sigma, r2 each within 1e-9 x max(1, |v1 value|), except alpha: within 1e-9 x (max(1, |alpha_v1|) + max(1, |beta_v1|) x L_B), L_B = the largest |log close| of coin B over the 96 bars ending at the entry bar (size-scaled; ruled by the user 2026-12-08). A pair list whose pair is not in v1's list, or a v1 pair of the sample with a different event set, fails. This proves only that the price input is what changed: the same
code on the same close bars gives v1's events, with a 197-coin panel instead of v1's 206. Printed: the bar directory seen, the sample size, the events compared, the max differences.
No vault label or outcome is read (only event geometry columns of the v1 events file); vault_loader is not imported (asserted).
"""
import glob, hashlib, os, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(ROOT, "research"), os.path.join(ROOT, "research", "dislocation_model"), os.path.join(ROOT, "research", "dataset")]
W = os.environ.get("REBUILD1_WORK", "/data/rebuild1")
SEED, NS = 20261207, 150
COLS = ["z", "threshold", "beta", "alpha", "mu", "sigma", "r2"]


def log(m):
    print(m, flush=True)


def main():
    t0 = time.time()
    log(f"[R1] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; tree {ROOT}")
    import master_events as M
    from adapters.hyperliquid_futures import HL_FUTURES_DIR
    nb = len(glob.glob(str(HL_FUTURES_DIR) + "/*-30m.feather"))
    log(f"[R1] bar dir seen {HL_FUTURES_DIR}: {nb} 30m files (v1 close bars); panel {M.n} bars x {len(M.cols)} columns; {len(M.pairs):,} pairs")
    assert nb == len(M.cols) == 197 and ROOT != "/root/Pair_Trading", "R1 must run in the second tree"
    M.load_mst()
    rng = np.random.default_rng(SEED)
    samp = np.sort(rng.choice(len(M.pairs), size=NS, replace=False))
    rows = []
    for k in samp:
        _, r, nw = M.pair_events(int(k))
        assert nw == 0
        for x in r or []:
            rows.append((M.pairs[k][0], M.pairs[k][1], M.idx[x[1]], x[2], x[3], x[4], x[5], x[6], x[7], x[8], int(x[1])))
    N = pd.DataFrame(rows, columns=["ticker_a", "ticker_b", "entry_time"] + COLS + ["bar_index"])
    V = pd.read_parquet(os.path.join(W, "v1_events.parquet"), columns=["ticker_a", "ticker_b", "entry_time"] + COLS)
    day = V["entry_time"].dt.floor("D")
    gap = day[(day >= "2026-07-08") & (day < "2026-07-19")].value_counts().reindex(pd.date_range("2026-07-08", "2026-07-18"), fill_value=0)
    log("[R1] v1 pair events by entry day, 2026-07-08 .. 2026-07-18 (entry_time only, no label read; scale of the 07-08 hole):\n" + "\n".join(f"  {d.date()} {int(c):,}" for d, c in gap.items()))
    pr = {(a, b) for a, b in (M.pairs[k] for k in samp)}
    V = V[[(a, b) in pr for a, b in zip(V.ticker_a, V.ticker_b)]]
    log(f"[R1] sample {len(samp)} pairs (seed {SEED}); events here {len(N):,}; v1 events of the same pairs {len(V):,}")
    m = N.merge(V, on=["ticker_a", "ticker_b", "entry_time"], how="outer", suffixes=("", "_v1"), indicator=True)
    only = m[m._merge != "both"]
    assert len(only) == 0, f"{len(only)} events differ in the (pair, entry_time) set: {only.head().to_string()}"
    # Rule (user, 2026-12-08; first ruling after launch 5 failed the old absolute 1e-9 on alpha at 1.41e-9, then "option 2, alpha cutoff based on its source"):
    #   z, threshold, beta, mu, sigma, r2:  |new - v1| <= 1e-9 * max(1, |v1|)
    #   alpha:  |new - v1| <= 1e-9 * (max(1, |alpha_v1|) + max(1, |beta_v1|) * L_B), L_B = the largest |log close| of coin B over the event's fit window (the 96 bars i-95..i ending at the entry bar,
    #   alpha's own rolling window), M.V = the panel arrays that feed rolling_spread (already log prices; no extra log). Sum form per the checker's refinement, accepted by the planner 2026-12-08.
    #   Basis: alpha = mean(log A) - beta * mean(log B), so beta's float error reaches alpha times log B.
    bi = m["bar_index"].to_numpy(int)
    LB = np.array([float(np.abs(M.V[g - M.THR_BARS + 1:g + 1, M.ix[b]]).max()) for g, b in zip(bi, m["ticker_b"])])
    assert np.isfinite(LB).all() and (bi >= M.THR_BARS - 1).all()
    diff = {c: np.abs(m[c].to_numpy(float) - m[c + "_v1"].to_numpy(float)) for c in COLS}
    den = {c: np.maximum(1.0, np.abs(m[c + "_v1"].to_numpy(float))) for c in COLS}
    den["alpha"] = np.maximum(1.0, np.abs(m["alpha_v1"].to_numpy(float))) + np.maximum(1.0, np.abs(m["beta_v1"].to_numpy(float))) * LB
    scaled = {c: diff[c] / den[c] for c in COLS}
    worst = {c: float(diff[c].max()) for c in COLS}
    worst_s = {c: float(scaled[c].max()) for c in COLS}
    log("[R1] max abs difference by column: " + ", ".join(f"{c} {v:.2e}" for c, v in worst.items()))
    log("[R1] max scaled difference |new - v1| / cutoff base by column (alpha base = max(1, |alpha_v1|) + max(1, |beta_v1|) x L_B; the others max(1, |v1|)): " + ", ".join(f"{c} {v:.2e}" for c, v in worst_s.items()))
    ka = int(np.argmax(scaled["alpha"]))
    log(f"[R1] alpha row with the largest scaled difference: {m['ticker_a'].iloc[ka]}/{m['ticker_b'].iloc[ka]} entry {m['entry_time'].iloc[ka]}: alpha_v1 {m['alpha_v1'].iloc[ka]:.6f}, beta_v1 {m['beta_v1'].iloc[ka]:.6f}, L_B {LB[ka]:.6f}, "
        f"base {den['alpha'][ka]:.6f}, abs difference {diff['alpha'][ka]:.3e}, scaled {scaled['alpha'][ka]:.3e}")
    assert all(v <= 1e-9 for v in worst_s.values()), f"R1 scaled difference above 1e-9: {worst_s}"
    log(f"[R1] RECEIPT R1 passed: pair_events on the close bars reproduces all {len(m):,} v1 events of {len(samp)} seeded pairs exactly (same pair and entry time; z, threshold, beta, mu, sigma, r2 within 1e-9 x max(1, |v1|); alpha within 1e-9 x (max(1, |alpha_v1|) + max(1, |beta_v1|) x L_B))  [{time.time() - t0:.0f}s]")
    assert "vault_loader" not in sys.modules


if __name__ == "__main__":
    main()
