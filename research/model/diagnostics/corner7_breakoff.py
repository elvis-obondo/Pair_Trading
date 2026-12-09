"""CORNER view 7 (planner brief 2026-12-08, agreed with the user): WHICH COIN BROKE OFF. For every event, how much of the spread's move over the 4 hours before entry came from coin A and how much from coin B.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy argv[1] (the copy view 1 downloaded);
        events.parquet of the same unit (s3://.../v2/pair/events.parquet), local copy argv[2] (the copy the FTT-MAVIA example downloaded): the FROZEN beta (and alpha, mu, sigma, z for a check) of every event;
        MIDS = the FILL1 1-minute mid day tables (coin, minute = epoch minutes, mid in dollars, src 1 ctxs / 2 G8 / 3 synthetic), s3://pair-trading-hl-289869684922/laptop/research/model/logs/fill1/mids/{YYYYMMDD}.parquet,
        local directory argv[3] (every day from the day of the first t0 - 4 h to the day of the last t0; a missing day stops the script). Any src counts (rebuild1_rules.md section 3: mids of src 1, 2 and 3 all count).
        Neither path nor key may contain "v2_vault" (asserted).
        Rows of events.parquet equal the summary's by position: asserted for every row (event_id == position, ticker_a, ticker_b, entry_time equal; |z| equal to 1e-9 on the used events).
ROWS    split == "train"; label_gap == 1 dropped and counted; events as stored. t0 = entry_time + 30 min. Halves as in views 2-6: midpoint = first t0 + (last t0 - first t0) / 2 over the used events, asserted to equal
        2025-09-10 19:15:00; half 1: t0 < midpoint, half 2: t0 >= midpoint.
MIDS    the mid STAMPED at minute S (the same stamp rule as the FTT-MAVIA example; rebuild1_rules.md section 3). Used: the mids of A and B stamped t0 and stamped t0 - 240 min. Exact stamps, no fill (the example's rule: a
        missing stamp is missing). t0 and t0 - 240 min are both on the 30-minute grid. An event with ANY of the four mids missing is counted, printed and NOT grouped: counted separately for a missing mid at t0
        (either coin), at t0 - 4 h (either coin), both, and in total. A mid must be > 0.
MOVES   with the event's frozen beta (events.parquet): cA = ln(A_t0) - ln(A_t0-4h); cB = -beta x (ln(B_t0) - ln(B_t0-4h)); fA = |cA| / (|cA| + |cB|). If |cA| + |cB| = 0 the share is undefined: counted, printed, not grouped.
GROUPS  ONE COIN MOVED = fA > 2/3 or fA < 1/3 (fA exactly 1/3 or 2/3 is BOTH); BOTH MOVED = otherwise. Within ONE COIN MOVED the mover is A if fA > 2/3 and B if fA < 1/3; the mover's OWN MOVE is UP if its own log price
        change over the 4 h is > 0 (ln mid_t0 - ln mid_t0-4h of that coin, not the signed contribution) and DOWN if < 0 (it cannot be 0 for a mover).
TABLES  for all train months, half 1 and half 2: rows = BASELINE (all used events), ONE COIN MOVED, of which mover UP, of which mover DOWN, BOTH MOVED, NOT GROUPED (missing mid or undefined share); columns = events,
        reached, share for all |z| and for |z| < 2.5 (strict, abs_z). ONE = UP + DOWN, and the groups plus the not-grouped rows equal the baseline (asserted). A share of no events is n/a.
CHECK   for the events with all four mids: z recomputed from the t0 mids, (ln A - beta ln B - alpha - mu) / sigma, against the stored z: count within 1e-9 and the largest difference (printed; no event is dropped for it).
        Counts of the src of the mids used (1 / 2 / 3) at t0 and at t0 - 4 h are printed.
OUTPUT  log (stdout, saved as corner7_breakoff.log); CSV research/model/logs/corner7/breakoff_groups.csv (the three tables; data file, not committed). vault_loader is not imported (asserted).
Every number is printed by this script from the input files.
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S3_SUM = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
S3_EV = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events.parquet"
S3_MID = "s3://pair-trading-hl-289869684922/laptop/research/model/logs/fill1/mids/{day}.parquet"
CSV_OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner7/breakoff_groups.csv"
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")
SMALL = 2.5
LAG = 240


def log(s=""):
    print(s, flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def stats(r, mask, small):
    out = []
    for sel in (mask, mask & small):
        n = int(sel.sum())
        k = int(r[sel].sum())
        out.append((n, k))
    return out


def line(label, st):
    cells = " | ".join(f"{n:>9,} {k:>8,} " + ("     n/a" if n == 0 else f"{k / n:>7.2%}") for n, k in st)
    return f"{label:>34} | {cells}"


def main():
    p_sum, p_ev, d_mid = (os.path.abspath(a) for a in sys.argv[1:4])
    for p in (p_sum, p_ev, d_mid):
        assert "v2_vault" not in p, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER7] script {os.path.basename(me)} sha256 {sha(me)}")
    log(f"[CORNER7] summary {S3_SUM}  local sha256 {sha(p_sum)}")
    log(f"[CORNER7] geometry {S3_EV}  local size {os.path.getsize(p_ev):,} bytes sha256 {sha(p_ev)}")
    log(f"[CORNER7] mids: FILL1 1-minute mid day tables {S3_MID.format(day='YYYYMMDD')}, local directory {d_mid}")

    s = pd.read_parquet(p_sum, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    assert (s.event_id.to_numpy() == np.arange(len(s))).all()
    g = pq.read_table(p_ev, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "z", "beta", "alpha", "mu", "sigma"]).to_pandas()
    assert len(g) == len(s) and (g.event_id.to_numpy() == np.arange(len(g))).all()
    assert (g.ticker_a.to_numpy() == s.ticker_a.to_numpy()).all() and (g.ticker_b.to_numpy() == s.ticker_b.to_numpy()).all(), "events.parquet tickers differ from the summary"
    assert (pd.to_datetime(g.entry_time).to_numpy() == pd.to_datetime(s.entry_time).to_numpy()).all(), "events.parquet entry_time differs from the summary"

    assert set(s.split.unique()) <= {"train", "test"}
    keep = (s.split == "train").to_numpy()
    n_train = int(keep.sum())
    gap = s.label_gap.to_numpy() == 1
    n_gap = int((keep & gap).sum())
    keep &= ~gap
    t = s[keep].reset_index(drop=True)
    ge = g[keep].reset_index(drop=True)
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    assert np.abs(np.abs(ge.z.to_numpy(float)) - t.abs_z.to_numpy(float)).max() < 1e-9, "|z| differs between events.parquet and the summary"
    N = len(t)
    zabs = t.abs_z.to_numpy(float)
    assert np.isfinite(zabs).all() and (zabs >= 0).all()
    small = zabs < SMALL
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    h2 = (t0 >= mid).to_numpy()
    r = t.reach_10h.astype(bool).to_numpy()
    log("")
    log(f"[CORNER7] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,} (reached {int(r.sum()):,}, share {r.mean():.4%})")
    log(f"[CORNER7] first t0 {first}, last t0 {last}, midpoint {mid} (equals the view 2 midpoint, asserted)")

    t0m = t0.to_numpy().astype("datetime64[m]").astype(np.int64)
    assert (t0m % 30 == 0).all()
    t4m = t0m - LAG
    d_lo, d_hi = pd.Timestamp(int(t4m.min()) * 60, unit="s").normalize(), pd.Timestamp(int(t0m.max()) * 60, unit="s").normalize()
    days = [d.strftime("%Y%m%d") for d in pd.date_range(d_lo, d_hi, freq="D")]
    frames = []
    for day in days:
        pth = os.path.join(d_mid, f"{day}.parquet")
        assert os.path.exists(pth), f"missing mid day file {day}.parquet (S3 key {S3_MID.format(day=day)})"
        x = pd.read_parquet(pth, columns=["coin", "minute", "mid", "src"])
        frames.append(x[(x.minute % 30 == 0)])
    M = pd.concat(frames, ignore_index=True)
    log(f"[CORNER7] mid day files read: {len(days)} ({days[0]} .. {days[-1]}); rows on the 30-minute grid kept {len(M):,}")
    assert M.mid.notna().all() and (M.mid > 0).all()
    Mi = M.set_index(["coin", "minute"])
    assert Mi.index.is_unique, "duplicate (coin, minute) in the mid tables"

    def look(coin, minute):
        idx = pd.MultiIndex.from_arrays([coin, minute])
        j = Mi.reindex(idx)
        return j.mid.to_numpy(float), j.src.to_numpy(float)

    ca, cb = t.ticker_a.to_numpy(), t.ticker_b.to_numpy()
    a0, sa0 = look(ca, t0m)
    b0, sb0 = look(cb, t0m)
    a4, sa4 = look(ca, t4m)
    b4, sb4 = look(cb, t4m)
    miss0 = np.isnan(a0) | np.isnan(b0)
    miss4 = np.isnan(a4) | np.isnan(b4)
    full = ~(miss0 | miss4)
    log("")
    log("[CORNER7] MISSING MIDS (exact stamps; an event with any of the four mids missing is not grouped)")
    log(f"  missing at t0 (either coin): {int(miss0.sum()):,}; missing at t0 - 4 h (either coin): {int(miss4.sum()):,}; both: {int((miss0 & miss4).sum()):,}; any of the four: {int((~full).sum()):,} of {N:,}")
    for nm, sa, sb, ok in (("t0", sa0, sb0, ~miss0), ("t0 - 4 h", sa4, sb4, ~miss4)):
        log(f"  src of the mids used at {nm} (events with both mids present, counted per mid): " + ", ".join(f"src {k}: {int((sa[ok] == k).sum() + (sb[ok] == k).sum()):,}" for k in (1, 2, 3)))

    la0, lb0, la4, lb4 = (np.where(full, np.log(np.where(full, v, 1.0)), np.nan) for v in (a0, b0, a4, b4))
    beta = ge.beta.to_numpy(float)
    assert np.isfinite(beta).all()
    zc = (la0 - beta * lb0 - ge.alpha.to_numpy(float) - ge.mu.to_numpy(float)) / ge.sigma.to_numpy(float)
    dz = np.abs(zc[full] - ge.z.to_numpy(float)[full])
    log(f"  check, z recomputed from the t0 mids against the stored z, events with all four mids ({int(full.sum()):,}): within 1e-9: {int((dz < 1e-9).sum()):,}; larger: {int((dz >= 1e-9).sum()):,}; largest difference {dz.max():.3e}")

    cA = la0 - la4
    cB = -beta * (lb0 - lb4)
    den = np.abs(cA) + np.abs(cB)
    undef = full & (den == 0)
    grp = full & ~undef
    fA = np.full(N, np.nan)
    fA[grp] = np.abs(cA[grp]) / den[grp]
    one = grp & ((fA > 2 / 3) | (fA < 1 / 3))
    both = grp & ~one
    moverA = one & (fA > 2 / 3)
    own = np.where(moverA, la0 - la4, lb0 - lb4)
    up = one & (own > 0)
    dn = one & (own < 0)
    assert (one == (up | dn)).all() and not (up & dn).any(), "a mover with zero own move"
    ng = ~grp
    assert (one.sum() + both.sum() + ng.sum()) == N and not (one & both).any() and not (ng & (one | both)).any()
    log(f"  fA undefined (|cA| + |cB| = 0, all four mids present): {int(undef.sum()):,}; NOT GROUPED in total (missing mid or undefined): {int(ng.sum()):,}")
    log(f"  grouped events {int(grp.sum()):,}: ONE COIN MOVED {int(one.sum()):,} (mover A {int(moverA.sum()):,}, mover B {int((one & ~moverA).sum()):,}); BOTH MOVED {int(both.sum()):,}")
    log(f"  fA over the grouped events: min {np.nanmin(fA):.4f}, median {np.nanmedian(fA):.4f}, max {np.nanmax(fA):.4f}")

    hdr = f"{'':>34} | {'all |z|':^29} | {'|z| < ' + str(SMALL):^29}\n{'':>34} | {'events':>9} {'reached':>8} {'share':>7} | {'events':>9} {'reached':>8} {'share':>7}"
    recs = []
    for pname, psel in (("all train months", np.ones(N, bool)), ("half 1", ~h2), ("half 2", h2)):
        log("")
        log(f"[CORNER7] {pname}")
        log(hdr)
        tab = [("BASELINE (all used events)", psel), ("ONE COIN MOVED", psel & one), ("  mover's own move UP", psel & up), ("  mover's own move DOWN", psel & dn),
               ("BOTH MOVED", psel & both), ("NOT GROUPED (missing mid / undefined)", psel & ng)]
        res = {}
        for lab, sel in tab:
            st = stats(r, sel, small)
            res[lab] = st
            log(line(lab, st))
            recs.append({"period": pname, "group": lab.strip(), "events_all": st[0][0], "reached_all": st[0][1], "share_all": (st[0][1] / st[0][0]) if st[0][0] else np.nan,
                         "events_small": st[1][0], "reached_small": st[1][1], "share_small": (st[1][1] / st[1][0]) if st[1][0] else np.nan})
        for j in (0, 1):
            b = res["BASELINE (all used events)"][j]
            parts = [res[k][j] for k in ("ONE COIN MOVED", "BOTH MOVED", "NOT GROUPED (missing mid / undefined)")]
            assert (sum(p[0] for p in parts), sum(p[1] for p in parts)) == b, "groups do not add to the baseline"
            o, u, dd = res["ONE COIN MOVED"][j], res["  mover's own move UP"][j], res["  mover's own move DOWN"][j]
            assert (u[0] + dd[0], u[1] + dd[1]) == o, "UP + DOWN differ from ONE COIN MOVED"
    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    pd.DataFrame(recs).to_csv(CSV_OUT, index=False, float_format="%.6f")
    log("")
    log(f"[CORNER7] CSV written: {CSV_OUT}  ({len(recs)} rows; data file, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER7] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
