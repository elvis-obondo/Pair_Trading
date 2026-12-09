"""CORNER view 5 (planner brief 2026-12-08, agreed with the user): |z| at entry for events that REACHED mu vs events that FAILED, in the best pairs and the best coins. All train months, no halves.
USER RULE 2026-12-08: no minimum-event limits anywhere in corner views. Counts are shown, nothing is cut.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy passed as argv[1] (the copy view 1 downloaded;
        no new S3 read). Neither the path nor the key may contain "v2_vault" (asserted). Columns read: ticker_a, ticker_b, abs_z, split, label_gap, reach_10h.
ROWS    split == "train"; label_gap == 1 dropped and counted; events counted as stored. reached = reach_10h true; failed = reach_10h false.
SIZE    |z| = abs_z (|z| at entry, sigma). BANDS [0, 2.5), [2.5, 3), [3, 4), [4, 5), [5, inf); lower edge in, upper edge out (asserted to cover every event once).
SETS    computed from the events, nothing typed as data:
        PAIRS  every pair (ticker_a, ticker_b as stored) with all-train-months share (reached / events) strictly greater than 50%, no event minimum. Asserted: 96 pairs (the view 1 count).
        COINS  every coin with all-train-months share strictly greater than 35%, no event minimum. A coin's events are every pair event where it is ticker_a or ticker_b, each pair event once per coin (as view 3).
               Asserted: 11 coins, and the set equals the planner's expected list (YZY, CC, BLAST, MEGA, FTT, COMP, MAVIA, USTC, SKY, OM, UMA).
PER PAIR / PER COIN  sorted by share, highest first (ties: larger events, then name). Columns: events, reached, share; for REACHED events: median |z| and count per band; for FAILED events: median |z| and count per band.
        Empty cells: counts 0, median n/a, share n/a.
POOLED PAIRS  every event whose pair is in the pair set. Per band: events, reached, share, and the share of ALL used train events in that band (the view 4 population). Also the median |z| of reached and of failed
        events, with the same two medians over all used events as a reference (added; the brief asked for the band shares only).
POOLED COINS  every pair event in which EITHER coin is in the coin set, counted ONCE (a pair event with both coins in the set is not counted twice). The same columns as POOLED PAIRS.
OUTPUT  log (stdout, saved as corner5_zsplit.log); CSVs research/model/logs/corner5/{per_pair,per_coin,pooled}.csv (data files, not committed). vault_loader is not imported (asserted).
Every number is printed by this script from the input file.
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner5"
EDGES = [0, 2.5, 3, 4, 5, np.inf]
BANDS = ["[0,2.5)", "[2.5,3)", "[3,4)", "[4,5)", "[5,inf)"]
EXPECT_COINS = {"YZY", "CC", "BLAST", "MEGA", "FTT", "COMP", "MAVIA", "USTC", "SKY", "OM", "UMA"}


def log(s=""):
    print(s, flush=True)


def summarize(z, r, band):
    """events, reached, share, then (median, [count per band]) for reached and for failed."""
    n, k = len(z), int(r.sum())
    out = {"n": n, "k": k, "s": (k / n) if n else np.nan}
    for nm, m in (("R", r), ("F", ~r)):
        zz = z[m]
        out[nm + "_med"] = float(np.median(zz)) if len(zz) else np.nan
        out[nm + "_cnt"] = [int(((band == b) & m).sum()) for b in range(len(BANDS))]
    return out


def med(x):
    return "   n/a" if np.isnan(x) else f"{x:>6.3f}"


def shr(x):
    return "   n/a" if np.isnan(x) else f"{x:>6.2%}"


def row_line(label, o, w):
    rc = " ".join(f"{c:>6,}" for c in o["R_cnt"])
    fc = " ".join(f"{c:>6,}" for c in o["F_cnt"])
    return f"{label:>{w}} | {o['n']:>6,} {o['k']:>6,} {shr(o['s'])} | {med(o['R_med'])} : {rc} | {med(o['F_med'])} : {fc}"


def table(title, labels, objs, w):
    log("")
    log(title)
    log(f"{'':>{w}} | {'':>6} {'':>6} {'':>6} | REACHED: median |z| : count per band {' ' * 29}| FAILED: median |z| : count per band")
    log(f"{'':>{w}} | {'events':>6} {'reached':>6} {'share':>6} | {'':>6}   " + " ".join(f"{b:>6}" for b in BANDS) + f" | {'':>6}   " + " ".join(f"{b:>6}" for b in BANDS))
    for lab, o in zip(labels, objs):
        log(row_line(lab, o, w))


def pooled(title, z, r, band, zall, rall, ball):
    log("")
    log(title)
    log(f"{'band':>10} | {'events':>9} {'reached':>8} {'share':>7} | {'all-events share':>16} ({'all-events n':>12})")
    recs = []
    for b, nm in enumerate(BANDS):
        m = band == b
        ma = ball == b
        n, k = int(m.sum()), int(r[m].sum())
        s = k / n if n else np.nan
        sa = rall[ma].mean() if ma.any() else np.nan
        log(f"{nm:>10} | {n:>9,} {k:>8,} {shr(s):>7} | {shr(sa):>16} ({int(ma.sum()):>12,})")
        recs.append({"band": nm, "events": n, "reached": k, "share": s, "all_events_share": sa, "all_events_n": int(ma.sum())})
    n, k = len(z), int(r.sum())
    log(f"{'all bands':>10} | {n:>9,} {k:>8,} {shr(k / n):>7} | {shr(rall.mean()):>16} ({len(rall):>12,})")
    mr, mf = np.median(z[r]), np.median(z[~r])
    mra, mfa = np.median(zall[rall]), np.median(zall[~rall])
    log(f"[CORNER5]   median |z|: reached {mr:.4f}, failed {mf:.4f}   (all used events: reached {mra:.4f}, failed {mfa:.4f})")
    recs.append({"band": "all", "events": n, "reached": k, "share": k / n, "all_events_share": rall.mean(), "all_events_n": len(rall), "median_z_reached": mr, "median_z_failed": mf,
                 "all_median_z_reached": mra, "all_median_z_failed": mfa})
    return recs


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER5] script {os.path.basename(me)} sha256 {hashlib.sha256(open(me, 'rb').read()).hexdigest()[:12]}")
    log(f"[CORNER5] input {S3_KEY}")
    log(f"[CORNER5] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {hashlib.sha256(open(src, 'rb').read()).hexdigest()[:12]}")
    d = pd.read_parquet(src, columns=["ticker_a", "ticker_b", "abs_z", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap].reset_index(drop=True)
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    assert (t.ticker_a != t.ticker_b).all()
    z = t.abs_z.to_numpy(float)
    assert np.isfinite(z).all() and (z >= 0).all()
    r = t.reach_10h.astype(bool).to_numpy()
    band = np.searchsorted(np.array(EDGES[1:-1]), z, side="right")
    assert ((band >= 0) & (band < len(BANDS))).all() and all(((z >= lo) & (z < hi))[band == b].all() for b, (lo, hi) in enumerate(zip(EDGES[:-1], EDGES[1:])))
    N = len(t)
    log("")
    log("[CORNER5] no minimum-event limits anywhere (user rule 2026-12-08); counts shown, nothing cut. All train months, no halves. Size column: abs_z = |z| at entry.")
    log(f"[CORNER5] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,}; reached {int(r.sum()):,}; baseline share {r.mean():.4%}")
    log("[CORNER5] band edges of |z|: " + ", ".join(BANDS))

    # ---- sets
    key = t.ticker_a.to_numpy() + "|" + t.ticker_b.to_numpy()
    pk = pd.DataFrame({"key": key, "r": r}).groupby("key").agg(n=("r", "size"), k=("r", "sum"))
    pk["s"] = pk.k / pk.n
    psel = pk[pk.s > 0.5]
    log(f"[CORNER5] pairs in the data: {len(pk):,}; pairs with all-months share > 50% (no event minimum): {len(psel):,}")
    assert len(psel) == 96, f"expected 96 pairs (view 1), found {len(psel)}"
    long = pd.concat([pd.DataFrame({"coin": t.ticker_a, "i": np.arange(N)}), pd.DataFrame({"coin": t.ticker_b, "i": np.arange(N)})], ignore_index=True)
    long["r"] = r[long.i.to_numpy()]
    ck = long.groupby("coin").agg(n=("r", "size"), k=("r", "sum"))
    ck["s"] = ck.k / ck.n
    csel = ck[ck.s > 0.35]
    log(f"[CORNER5] coins in the data: {len(ck):,}; coins with all-months share > 35% (no event minimum; coin events = pair events containing the coin, each once per coin): {len(csel):,}: " + ", ".join(csel.sort_values("s", ascending=False).index))
    assert len(csel) == 11 and set(csel.index) == EXPECT_COINS, "coin set differs from the expected 11"

    os.makedirs(OUT, exist_ok=True)
    # ---- per pair
    pl = psel.reset_index().sort_values(["s", "n", "key"], ascending=[False, False, True])
    labs, objs, recs = [], [], []
    for kk in pl.key:
        m = key == kk
        o = summarize(z[m], r[m], band[m])
        labs.append(kk.replace("|", "-"))
        objs.append(o)
        recs.append(flat(kk.replace("|", "-"), o))
    table(f"[CORNER5] PER PAIR: all {len(pl)} pairs with all-months share > 50%, sorted by share (highest first)", labs, objs, 17)
    pd.DataFrame(recs).to_csv(f"{OUT}/per_pair.csv", index=False, float_format="%.6f")

    # ---- per coin
    cl = csel.reset_index().sort_values(["s", "n", "coin"], ascending=[False, False, True])
    labs, objs, recs = [], [], []
    for cn in cl.coin:
        m = (t.ticker_a.to_numpy() == cn) | (t.ticker_b.to_numpy() == cn)
        o = summarize(z[m], r[m], band[m])
        labs.append(cn)
        objs.append(o)
        recs.append(flat(cn, o))
    table(f"[CORNER5] PER COIN: all {len(cl)} coins with all-months share > 35%, sorted by share (highest first); a pair event counts once for each of its two coins", labs, objs, 17)
    pd.DataFrame(recs).to_csv(f"{OUT}/per_coin.csv", index=False, float_format="%.6f")

    # ---- pooled
    mp = pd.Series(key).isin(psel.index).to_numpy()
    rp = pooled(f"[CORNER5] POOLED, the {len(psel)} pairs together ({int(mp.sum()):,} pair events)", z[mp], r[mp], band[mp], z, r, band)
    mc = t.ticker_a.isin(csel.index).to_numpy() | t.ticker_b.isin(csel.index).to_numpy()
    both = t.ticker_a.isin(csel.index).to_numpy() & t.ticker_b.isin(csel.index).to_numpy()
    log(f"\n[CORNER5] POOLED COINS rule: a pair event is counted ONCE if either coin is in the set of {len(csel)} coins ({int(mc.sum()):,} pair events; {int(both.sum()):,} of them have both coins in the set)")
    rc = pooled(f"[CORNER5] POOLED, the {len(csel)} coins together", z[mc], r[mc], band[mc], z, r, band)
    pd.DataFrame([dict(r_, set="pairs") for r_ in rp] + [dict(r_, set="coins") for r_ in rc]).to_csv(f"{OUT}/pooled.csv", index=False, float_format="%.6f")
    log(f"[CORNER5] CSVs written under {OUT}/ (per_pair.csv, per_coin.csv, pooled.csv; data files, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER5] vault_loader not imported (asserted). DONE")


def flat(label, o):
    rec = {"name": label, "events": o["n"], "reached": o["k"], "share": o["s"], "reached_median_z": o["R_med"], "failed_median_z": o["F_med"]}
    for b, nm in enumerate(BANDS):
        rec[f"reached_{nm}"] = o["R_cnt"][b]
        rec[f"failed_{nm}"] = o["F_cnt"][b]
    return rec


if __name__ == "__main__":
    main()
