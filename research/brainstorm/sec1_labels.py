"""SEC1 step 1: labels, tags and real-time triggers for the seconds-level rebuild (SEC1_DESIGN.md, user decisions 2026-12-22).
No inputs and no model here.

    python -I research/brainstorm/sec1_labels.py run <hl_ticks_day_dir> <bn_parquet_dir> <okx_parquet_dir> <out_dir>
    python -I research/brainstorm/sec1_labels.py selftest

GRID, NORMS, BURSTS: burst1.py's own functions (grid, tick_floor, fwd, norms, bursts, exact), on each venue separately. K = 7.5, H = 60 s
  (user). HL bursts are BURST1's bursts at K = 7.5, H = 60 (receipt: the total must equal BURST1's "COUNT HL | 7.5 | 60 | 158,825").
LABELS (SEC1 section 2), per coin and second s:
  NEXT(s) = the first HL burst start second > s. y_N(s) = 1 if NEXT(s) - s <= N, else 0, for N = 10, 30, 60 (30 is the target).
  BLANK (-1) when any of s + 1 .. s + N + H has no HL price, or any clock hour holding s + 1 .. s + N has no HL norm (price or activity).
  Stored with the label (never inputs): seconds to NEXT, and NEXT's direction, peak multiple (ratio_big) and exact start (ms).
REAL-TIME QUALIFYING (follow1.py's trailing rule, past-only norms; SEC1 KNOWN-BY-s rule): Q_v(s) = 1 when venue v's trailing move over
  s - H .. s and trailing activity over s - H + 1 .. s are both >= K x that venue's hourly norm (r6). A TRIGGER is a qualifying second
  with none in the H seconds before it (follow1.triggers).
TAGS (report and filter only):
  IN-BURST(s) = Q_HL(t) for some t in s - H .. s (HL's real-time rule fired in the last H seconds, or the move is still qualifying).
    Note for the checker: SEC1 wording is "HL's own real-time trigger fired in s - H .. s". A trigger is only the FIRST qualifying second
    of a run, so a run longer than H would drop out of IN-BURST while HL still qualifies. Qualifying seconds are used here; both are
    known at s. (Stored: in_burst_trig = the trigger-only version, for comparison.)
  OUT_BN(s), OUT_OKX(s) = Q_BN / Q_OKX for some t in s - H .. s. OUTSIDE-LEAD(s) = (OUT_BN or OUT_OKX) and not IN-BURST(s).
  CALM(s) = no HL burst with start in [s - 6 h, s - H] (start + H <= s: known by s).
  HINDSIGHT-IN-BURST(s) = an HL burst with start in s - H .. s, or start <= s <= its last qualifying second (report only, never a filter).
TRIGGER TABLES (for step 2 inputs and the baselines): per venue, K = 5, 7.5, 10, H = 60: trigger second, direction, REF second.
OUTPUT (out_dir, uploaded to s3 brainstorm/sec1/out/<instance id>/):
  labels/<coin>/<YYYY-MM>.parquet: s, y10, y30, y60 (int8, -1 blank), next_dt (s, -1 none), next_dir, next_ratio, next_exact_ms,
    in_burst, in_burst_trig, out_bn, out_okx, outside_lead, calm, hind_in_burst (bool; out_okx False where OKX has no data).
  bursts.parquet (HL bursts), triggers.parquet (all venues).
RECEIPTS (log): per coin HL bursts, label rows, blank share, y30 positives and share, IN-BURST, OUTSIDE-LEAD, CALM shares; the total HL
  burst count vs BURST1; a lead check on 200 random seconds per coin: Q and IN-BURST recomputed from the grid cut at s must match.
"""
import os, sys, glob
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1
import follow1 as f1

K, H, NS, KT, CALM_S = 7.5, 60, (10, 30, 60), (5.0, 7.5, 10.0), 6 * 3600
VEN = ("HL", "BN", "OKX")
log = lambda s: print(f"[SL1] {s}", flush=True)


def qualify(P, V, pn, vn, K_, H_, off=0, tr=None):
    """Boolean Q(s): trailing move and activity both >= K x the hour's norm (r6), past-only. off = the grid second of P[0] (for slices);
    tr = precomputed follow1.trailing(P, V, H_)."""
    up, dn, tv = tr if tr is not None else f1.trailing(P, V, H_)
    h = (np.arange(len(P)) + off) // 3600
    mv, ac = np.fmax(up, dn) / pn[h], tv / vn[h]
    mv[np.isnan(up) | np.isnan(dn)] = np.nan
    return (b1.r6v(mv) >= K_) & (b1.r6v(ac) >= K_)


def recent(flag, H_):
    """True at s when flag is True for some t in s - H .. s."""
    c = np.r_[0, np.cumsum(flag.astype(np.int64))]
    i = np.arange(len(flag))
    return (c[i + 1] - c[np.maximum(i - H_, 0)]) > 0


def labels(starts, n, N, Pok, normok, H_):
    """y_N per second (-1 blank) and seconds to the next start (-1 none). starts: sorted burst start seconds."""
    i = np.arange(n)
    j = np.searchsorted(starts, i, "right")                          # first start > s
    nxt = np.where(j < len(starts), starts[np.minimum(j, len(starts) - 1)], -1)
    dt = np.where(nxt >= 0, nxt - i, -1)
    y = ((dt >= 1) & (dt <= N)).astype(np.int8)
    badp = np.r_[0, np.cumsum(~Pok)]                                 # any blank price in s+1 .. s+N+H
    badn = np.r_[0, np.cumsum(~normok)]                              # any second without a norm in s+1 .. s+N
    a, bp, bn_ = i + 1, np.minimum(i + N + H_ + 1, n), np.minimum(i + N + 1, n)
    blank = (badp[bp] - badp[np.minimum(a, n)] > 0) | (badn[bn_] - badn[np.minimum(a, n)] > 0) | (i + N + H_ >= n)
    y[blank] = -1
    return y, dt, j


def calm(starts, n, H_):
    """No burst start in [s - 6 h, s - H]."""
    i = np.arange(n)
    lo, hi = np.searchsorted(starts, i - CALM_S, "left"), np.searchsorted(starts, i - H_, "right")
    return hi - lo == 0


def hind(B, n, H_):
    """Hindsight in-burst: start in s - H .. s, or start <= s <= end."""
    d = np.zeros(n + 1, np.int64)
    for st, en in zip(B.start_s.to_numpy(), B.end_s.to_numpy()):
        a, b = st, min(max(en, st + H_), n - 1)                       # covers s in [start, start + H] and [start, end]
        d[a] += 1; d[b + 1] -= 1
    return np.cumsum(d)[:n] > 0


def selftest():
    n = 200
    starts = np.array([50, 120])
    Pok = np.ones(n, bool); Pok[180] = False
    normok = np.ones(n, bool)
    y, dt, _ = labels(starts, n, 30, Pok, normok, 10)
    assert y[19] == 0 and y[20] == 1 and y[49] == 1 and y[50] == 0 and dt[20] == 30 and dt[49] == 1, (y[19:22], dt[20])
    assert y[89] == 0 and y[90] == 1 and dt[121] == -1, (y[89:91], dt[121])
    assert y[139] == 0 and y[140] == -1 and y[149] == -1, y[138:151]   # 140 + 30 + 10 = 180 is blank
    assert y[159] == -1 and y[170] == -1                              # beyond the end (i + N + H >= n) or 180 inside
    normok2 = normok.copy(); normok2[30] = False
    y2, _, _ = labels(starts, n, 30, Pok, normok2, 10)
    assert y2[0] == -1 and y2[29] == -1 and y2[30] == 1, y2[:32]        # rows whose s+1..s+30 holds 30 are blank
    c = calm(starts, n, 10)
    assert c[59] and not c[60] and not c[199], (c[58:62], c[199])       # start 50 known at 60
    r = recent(np.r_[np.zeros(10, bool), [True], np.zeros(20, bool)], 5)
    assert not r[9] and r[10] and r[15] and not r[16], r
    B = pd.DataFrame({"start_s": [50], "end_s": [70]})
    hb = hind(B, n, 10)
    assert not hb[49] and hb[50] and hb[70] and not hb[71], hb[48:73]
    # qualify: H = 3, one-hour norms; a 1 % jump with volume at second 5
    P = np.array([100.0, 100, 100, 100, 100, 101, 101, 101, 101, 101]); V = np.ones(10)
    q = qualify(P, V, np.array([0.001]), np.array([0.3]), 7.5, 3)
    assert list(np.flatnonzero(q)) == [5, 6, 7], q
    print("[SL1] selftest PASS")


def main(TD, BD, OD, OUT):
    import pyarrow.dataset as pads
    HD = pads.dataset(TD, format="parquet")
    coins = sorted({os.path.basename(p) for p in glob.glob(os.path.join(BD, "*"))})
    if len(coins) != 26:
        log(f"RECEIPT FAIL: {len(coins)} Binance coin folders (want 26)"); sys.exit(2)
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - b1.S0
    log(f"RECEIPT coins 26; grid {n:,} seconds; K {K}, H {H}, N {NS}")
    rng = np.random.default_rng(1)
    allB, allT, tot = [], [], {"bursts": 0, "rows": 0, "pos30": 0}
    log("COIN coin | HL bursts | label rows (y30 not blank) | blank share | y30 positives | y30 share | IN-BURST share | OUTSIDE-LEAD share | "
        "CALM share | lead check mismatches / checked")
    for c in coins:
        Q, hl = {}, {}
        for v in VEN:
            X = b1.load(c, v, BD, OD, HD, pads)
            if X is None:
                continue
            t, px, usd = X
            P, V = b1.grid(t, px, usd, n)
            fl = b1.tick_floor(P, n)
            big, vol, d = b1.fwd(P, V, H)
            pn, vn, _, _ = b1.norms(big, vol, H, n, fl)
            tr = f1.trailing(P, V, H)
            for Kt in KT:
                tau, dr = f1.triggers(*tr, pn, vn, Kt, H)
                if len(tau):
                    allT.append(pd.DataFrame({"venue": v, "coin": c, "K": Kt, "H": H, "tau": tau, "dir": dr, "ref": f1.refs(P, tau, dr, H)}))
            Q[v] = qualify(P, V, pn, vn, K, H, tr=tr)
            del tr
            if v == "HL":
                B = b1.bursts(big, vol, d, pn, vn, K, H)
                ex = b1.exact(t, px, P, B, H) if len(B) else np.array([])
                B = B.assign(coin=c, exact_ms=np.where(np.isnan(ex), (b1.S0 + B.start_s.to_numpy()) * 1000 + 999, ex) if len(B) else [])
                h = np.arange(n) // 3600
                hl = {"B": B, "Pok": np.isfinite(P), "normok": np.isfinite(pn[h]) & np.isfinite(vn[h])}
                # lead check: Q and IN-BURST recomputed from the grid cut at the end of s (a slice ending at s; norms of s's hour are
                # past-only by construction)
                chk = rng.choice(np.arange(2 * H + 2, n), 200, replace=False)
                rq = recent(Q[v], H)
                mism = 0
                for s in chk:
                    a = s - 2 * H - 1
                    qs = qualify(P[a: s + 1], V[a: s + 1], pn, vn, K, H, off=a)
                    mism += int(qs[-1] != Q[v][s]) + int(recent(qs, H)[-1] != rq[s])
                hl["lead"] = (mism, len(chk))
            del big, vol, d, P, V, t, px, usd, X
        B = hl["B"]
        starts = np.sort(B.start_s.to_numpy(np.int64))
        out = {"s": np.arange(n, dtype=np.int32)}
        for N in NS:
            y, dt, j = labels(starts, n, N, hl["Pok"], hl["normok"], H)
            out[f"y{N}"] = y
            if N == 30:
                out["next_dt"] = dt.astype(np.int32)
                Bs = B.sort_values("start_s").reset_index(drop=True)
                jj = np.minimum(j, max(len(Bs) - 1, 0))
                has = j < len(Bs)
                out["next_dir"] = np.where(has, Bs.dir.to_numpy()[jj] if len(Bs) else 0, 0).astype(np.int8)
                out["next_ratio"] = np.where(has, Bs.ratio_big.to_numpy()[jj] if len(Bs) else np.nan, np.nan).astype(np.float32)
                out["next_exact_ms"] = np.where(has, Bs.exact_ms.to_numpy()[jj] if len(Bs) else -1, -1).astype(np.int64)
        ib = recent(Q["HL"], H)
        trig = np.zeros(n, bool)                                     # trigger-only version, from the HL K = 7.5 table
        T75 = [x for x in allT if x.venue.iloc[0] == "HL" and x.coin.iloc[0] == c and x.K.iloc[0] == K]
        if T75:
            trig[T75[0].tau.to_numpy()] = True
        out["in_burst"], out["in_burst_trig"] = ib, recent(trig, H)
        ob = recent(Q["BN"], H) if "BN" in Q else np.zeros(n, bool)
        oo = recent(Q["OKX"], H) if "OKX" in Q else np.zeros(n, bool)
        out["out_bn"], out["out_okx"], out["outside_lead"] = ob, oo, (ob | oo) & ~ib
        out["calm"], out["hind_in_burst"] = calm(starts, n, H), hind(B, n, H)
        L = pd.DataFrame(out)
        ms = pd.date_range(pd.Timestamp(b1.S0, unit="s").to_period("M").to_timestamp(), periods=24, freq="MS")
        edges = np.clip((ms.asi8 // 10**9) - b1.S0, 0, n)
        os.makedirs(os.path.join(OUT, "labels", c), exist_ok=True)
        for k in range(len(ms) - 1):
            a, b = edges[k], edges[k + 1]
            if b > a:
                L.iloc[a:b].to_parquet(os.path.join(OUT, "labels", c, f"{ms[k].strftime('%Y-%m')}.parquet"), index=False)
        ok = L.y30 >= 0
        pos = int((L.y30 == 1).sum())
        tot["bursts"] += len(B); tot["rows"] += int(ok.sum()); tot["pos30"] += pos
        log(f"COIN {c} | {len(B):,} | {int(ok.sum()):,} | {1 - ok.mean():.3f} | {pos:,} | {pos / max(ok.sum(), 1):.5f} | "
            f"{L.in_burst[ok].mean():.4f} | {L.outside_lead[ok].mean():.4f} | {L.calm[ok].mean():.3f} | {hl['lead'][0]} / {hl['lead'][1]}")
        allB.append(B)
        del L, out, Q, hl
    BB = pd.concat(allB, ignore_index=True)
    BB.to_parquet(os.path.join(OUT, "bursts.parquet"), index=False)
    pd.concat(allT, ignore_index=True).to_parquet(os.path.join(OUT, "triggers.parquet"), index=False)
    log(f"RECEIPT HL bursts total {tot['bursts']:,} (BURST1 COUNT HL | 7.5 | 60: 158,825) {'MATCH' if tot['bursts'] == 158_825 else 'MISMATCH'}")
    log(f"TOTAL label rows {tot['rows']:,} | y30 positives {tot['pos30']:,} | share {tot['pos30'] / max(tot['rows'], 1):.5f}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 6:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
