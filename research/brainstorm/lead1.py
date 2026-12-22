"""LEAD1: does Binance or OKX move before Hyperliquid? Tick-level lead test (user 2026-12-21). Description only, no model.

    python -I research/brainstorm/lead1.py run <hl_ticks_day_dir> <labels_dir> <mid1_rows.parquet> <bn_parquet_dir> <okx_parquet_dir> <out_dir>
    python -I research/brainstorm/lead1.py selftest

EVENTS (user choice: alarms + all big moves):
  ALARM real / ALARM false: the 1,518 CALM model alarms (p >= 0.03) from MID1's mid1_rows (coin, m = alarm minute start ms,
    pn = price_norm, y_clean = honest label); real = y_clean 1 (148), false = y_clean 0. Receipt: 1,518 rows, 148 real.
  BIG: every HL coin-minute m (the label files' minute grid) where, on HL on-book trades, max over k=1..5 of
    |P(m + 60k s) / P(m) - 1| >= 7.5 x price_norm(m) and ratio_trade(m) >= 7.5 (both rounded r6 as spike3_labels.py), with P(t) = last
    on-book trade at or before t. This is the SPIKE3 burst rule measured on trades from the minute start. A coin's hits less than
    30 min after its last kept event are dropped (one event per move).
MEASURE (user choice: several levels): reference time t_ref = m - 120 s; window (t_ref, m + 360 s]. For each venue (HL, BN = Binance,
  OKX) ref = its own last trade at or before t_ref (so price gaps between venues do not matter). Direction d = sign of HL's largest
  |P / ref_HL - 1| over HL trades in [m, m + 300 s]. Crossing time at level L in (1, 2, 4): the first trade in the window with
  d x (px / ref - 1) >= L x pn. Lead (s) = (HL crossing time - venue crossing time) / 1000: positive = the venue crossed first.
  A venue with no trade at or before t_ref, or no file (CAKE on OKX, FET before its OKX listing), is "no data" for that event.
  OKX prices for kBONK / kFLOKI are x 1000 (HL units); BN files are already 1000BONK / 1000FLOKI.
REPORT per group, level and venue: events; events with venue data; both crossed; share venue first by > 1 s, within 1 s, HL first by
  > 1 s (of both crossed); median, p25, p75 lead (s); venue crossed but HL did not; HL crossed but venue did not. Clocks of the venues
  differ by tens of ms, so only leads beyond 1 s are read as real. MONTH and COIN lines at level 2. Saves lead1_rows.parquet.
NOT HELD OUT: nothing is fitted; BIG events and the direction use HL prices after m (description of moves, not a trading rule).
"""
import glob, os, sys
import numpy as np
import pandas as pd

KS, LEVELS, PRE, POST, PEAK, GAP, BAND = 7.5, (1, 2, 4), 120_000, 360_000, 300_000, 1_800_000, 1.0
VENUES = ("BN", "OKX")
log = lambda s: print(f"[LD1] {s}", flush=True)
r6 = lambda v: np.array([float(f"{x:.6g}") if x == x else np.nan for x in v])     # as spike3_labels.py


def price_at(t, px, tau):
    j = np.searchsorted(t, np.asarray(tau), "right")
    return np.where(j > 0, px[np.maximum(j - 1, 0)], np.nan)


def cross_time(t, px, t0, t1, ref, d, thr):
    """First trade time in (t0, t1] with d * (px / ref - 1) >= thr; nan if none."""
    i0, i1 = np.searchsorted(t, t0, "right"), np.searchsorted(t, t1, "right")
    if i1 <= i0:
        return np.nan
    x = d * (px[i0:i1] / ref - 1) >= thr
    k = int(np.argmax(x))
    return float(t[i0 + k]) if x[k] else np.nan


def event_row(V, m, pn):
    """V: {'HL': (t, px), 'BN': ..., 'OKX': ...} (a venue may be None). Crossing times (ms) per venue and level."""
    t_ref, t_end = m - PRE, m + POST
    tH, pH = V["HL"]
    refH = float(price_at(tH, pH, t_ref))
    i0, i1 = np.searchsorted(tH, m, "left"), np.searchsorted(tH, m + PEAK, "right")
    row = {"d": 0, "hl_peak": np.nan}
    if refH != refH or i1 <= i0:
        return row
    dv = pH[i0:i1] / refH - 1
    d = float(np.sign(dv[int(np.argmax(np.abs(dv)))]))
    row.update(d=d, hl_peak=float(np.abs(dv).max() / pn))
    if d == 0:
        return row
    for v in ("HL",) + VENUES:
        X = V.get(v)
        ref = float(price_at(X[0], X[1], t_ref)) if X is not None and len(X[0]) else np.nan
        row[f"has_{v}"] = ref == ref
        for L in LEVELS:
            row[f"t_{v}_{L}"] = cross_time(X[0], X[1], t_ref, t_end, ref, d, L * pn) if ref == ref else np.nan
    return row


def big_events(tH, pH, mins, pn, rt):
    p0 = price_at(tH, pH, mins)
    fut = np.vstack([price_at(tH, pH, mins + 60_000 * k) for k in range(1, 6)])
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = np.abs(fut / p0 - 1).max(axis=0) / pn
    ratio[np.isnan(p0) | np.isnan(fut).any(axis=0)] = np.nan
    hit = (r6(ratio) >= KS) & (r6(rt) >= KS)
    out, last = [], -np.inf
    for i in np.flatnonzero(hit):
        if mins[i] - last >= GAP:
            out.append(i); last = mins[i]
    return np.array(out, dtype=int)


def stats(R, v, L):
    tH, tv = R[f"t_HL_{L}"], R[f"t_{v}_{L}"]
    has = R.get(f"has_{v}", pd.Series(False, index=R.index)).fillna(False).astype(bool)
    both = tH.notna() & tv.notna()
    lead = ((tH - tv) / 1000)[both]
    nb = len(lead)
    f = lambda x: f"{x:.3f}" if nb else "nan"
    q = lambda p: f"{np.percentile(lead, p):.1f}" if nb else "nan"
    return (f"{len(R):,} | {int(has.sum()):,} | {nb:,} | {f((lead > BAND).mean() if nb else 0)} | "
            f"{f((lead.abs() <= BAND).mean() if nb else 0)} | {f((lead < -BAND).mean() if nb else 0)} | {q(50)} | {q(25)} | {q(75)} | "
            f"{int((has & tv.notna() & tH.isna()).sum()):,} | {int((has & tH.notna() & tv.isna()).sum()):,}")


HDR = ("events | with venue data | both crossed | venue first >1s | within 1s | HL first >1s | median lead s | p25 | p75 | "
       "venue only | HL only")


def report(R):
    log(f"LEAD group | level | venue | {HDR}")
    for g in ("ALARM real", "ALARM false", "BIG"):
        G = R[R.group == g]
        for L in LEVELS:
            for v in VENUES:
                log(f"LEAD {g} | {L}x | {v} | {stats(G, v, L)}")
    for key, name in (("month", "MONTH"), ("coin", "COIN")):
        log(f"{name} group | {key} | venue | {HDR}  (level 2x)")
        for g in ("ALARM real", "ALARM false", "BIG"):
            G = R[R.group == g]
            for k, H in G.groupby(key, sort=True):
                for v in VENUES:
                    log(f"{name} {g} | {k} | {v} | {stats(H, v, 2)}")


def selftest():
    m, pn = 10_000_000, 0.00105                                       # crossings fall between 1 s trade steps
    t = np.arange(m - 200_000, m + 400_000, 1000, dtype=np.int64)
    def path(t_move, sgn):
        return 100.0 * (1 + sgn * 0.01 * np.clip((t - t_move) / 10_000, 0, 1))      # 1 % move over 10 s from t_move
    V = {"HL": (t, path(m + 30_000, -1)), "BN": (t, path(m + 25_000, -1) * 1.003), "OKX": (t, path(m + 35_000, -1))}
    r = event_row(V, m, pn)
    assert r["d"] == -1 and r["has_BN"] and r["has_OKX"], r
    for L in LEVELS:
        assert (r[f"t_HL_{L}"] - r[f"t_BN_{L}"]) / 1000 == 5.0 and (r[f"t_HL_{L}"] - r[f"t_OKX_{L}"]) / 1000 == -5.0, (L, r)
    r2 = event_row({"HL": V["HL"], "BN": None, "OKX": (t[t > m], V["OKX"][1][t > m])}, m, pn)
    assert not r2["has_BN"] and not r2["has_OKX"] and np.isnan(r2["t_BN_2"]) and np.isnan(r2["t_OKX_2"]), r2
    tb = np.arange(0, 8 * 3_600_000, 1000, dtype=np.int64)
    pb = np.full(len(tb), 100.0)
    for s in (3_600_000, 3_600_000 + 600_000, 3_600_000 + 2_400_000):              # two hits 10 min apart, a third 40 min after
        pb[tb >= s] *= 1.02
    mins = np.arange(60_000, 7 * 3_600_000, 60_000, dtype=np.int64)
    ev = big_events(tb, pb, mins, np.full(len(mins), 0.001), np.full(len(mins), 10.0))
    assert list(mins[ev]) == [3_600_000 - 5 * 60_000, 3_600_000 + 2_400_000 - 5 * 60_000], mins[ev]   # first minute whose +5 min holds the step
    assert len(big_events(tb, pb, mins, np.full(len(mins), 0.001), np.full(len(mins), 1.0))) == 0
    R = pd.DataFrame([dict(r, group="BIG", month="2026-01", coin="X")])
    assert stats(R, "BN", 2).split(" | ")[3] == "1.000", stats(R, "BN", 2)
    import tempfile, pyarrow as pa, pyarrow.parquet as pq, pyarrow.dataset as pads
    with tempfile.TemporaryDirectory() as td:                    # the HL coin filter on a dictionary-typed column, as in main
        pq.write_table(pa.table({"coin": pa.array(["AERO", "OP", "AERO"]).dictionary_encode(), "time": [1, 2, 3]}),
                       os.path.join(td, "20260101.parquet"))
        got = pads.dataset(td, format="parquet").to_table(columns=["time"], filter=pads.field("coin") == "AERO").to_pandas()
        assert list(got.time) == [1, 3], got
    print("[LD1] selftest PASS")


def find(d, coin, suffix):
    f = [p for p in glob.glob(os.path.join(d, f"*{suffix}")) if os.path.basename(p).lower() == f"{coin.lower()}{suffix}"]
    return f[0] if len(f) == 1 else None


def venue(d, coin, scale=1.0):
    fs = sorted(glob.glob(os.path.join(d, coin, "*.parquet")))
    if not fs:
        return None
    D = pd.concat([pd.read_parquet(f, columns=["time", "px"]) for f in fs], ignore_index=True)   # month files are each sorted
    t = D.time.to_numpy(np.int64)
    assert (np.diff(t) >= 0).all(), f"{d} {coin} not sorted by time"
    return t, D.px.to_numpy(float) * scale


def main(TD, LD, MR, BD, OD, OUT):
    import pyarrow.dataset as pads
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(MR, columns=["coin", "m", "pn", "y_clean"])
    if len(A) != 1518 or int((A.y_clean == 1).sum()) != 148:
        log(f"RECEIPT FAIL: mid1_rows {len(A)} rows, {int((A.y_clean == 1).sum())} honest real (want 1,518 / 148)"); sys.exit(2)
    log("RECEIPT mid1_rows 1,518 alarms, 148 honest real")
    HD = pads.dataset(TD, format="parquet")
    coins = sorted(set(A.coin.astype(str)))                       # the 26 HL names; label files on S3 are lower case (find() ignores case)
    nl = len(glob.glob(f"{LD}/*_spike3_labels.parquet"))
    if len(coins) != 26 or nl != 26:
        log(f"RECEIPT FAIL: {len(coins)} alarm coins, {nl} label files (want 26 / 26)"); sys.exit(2)
    log("RECEIPT 26 coins, 26 label files")
    rows = []
    for c in coins:
        fl = find(LD, c, "_spike3_labels.parquet")
        if fl is None:
            log(f"RECEIPT FAIL: labels file missing for {c}"); sys.exit(2)
        T = HD.to_table(columns=["coin", "time", "seq", "px", "on_book"], filter=pads.field("coin") == c).to_pandas()
        T = T[T.on_book].sort_values(["time", "seq"], kind="stable")
        if len(T) == 0:
            log(f"RECEIPT FAIL: no HL trades for {c}"); sys.exit(2)
        V = {"HL": (T.time.to_numpy(np.int64), T.px.to_numpy(float)), "BN": venue(BD, c),
             "OKX": venue(OD, c, 1000.0 if c.startswith("k") else 1.0)}
        del T
        L = pd.read_parquet(fl, columns=["t_utc", "price_norm", "ratio_trade"])
        mins = L.t_utc.values.astype("datetime64[ms]").astype(np.int64)
        pn = L.price_norm.to_numpy(float)
        ev = big_events(*V["HL"], mins, pn, L.ratio_trade.to_numpy(float))
        E = [("BIG", int(mins[i]), float(pn[i])) for i in ev]
        E += [("ALARM real" if a.y_clean == 1 else "ALARM false", int(a.m), float(a.pn)) for a in A[A.coin.astype(str) == c].itertuples()]
        for g, m, p in E:
            rows.append({"group": g, "coin": c, "m": m, "pn": p} | event_row(V, m, p))
        log(f"COIN DONE {c} | HL trades {len(V['HL'][0]):,} | BN {0 if V['BN'] is None else len(V['BN'][0]):,} | "
            f"OKX {0 if V['OKX'] is None else len(V['OKX'][0]):,} | BIG events {len(ev):,} | alarms {int((A.coin.astype(str) == c).sum())}")
        del V
    R = pd.DataFrame(rows)
    R["month"] = pd.to_datetime(R.m, unit="ms").dt.strftime("%Y-%m")
    log(f"EVENTS BIG {int((R.group == 'BIG').sum()):,} | ALARM real {int((R.group == 'ALARM real').sum())} | "
        f"ALARM false {int((R.group == 'ALARM false').sum())} | direction 0 or no HL ref {int((R.d == 0).sum())}")
    report(R)
    R.to_parquet(os.path.join(OUT, "lead1_rows.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 8:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
