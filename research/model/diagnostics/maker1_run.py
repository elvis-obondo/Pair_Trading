"""HL-MAKER1 run: limit-order fills on the step C top picks, TEST MONTHS ONLY. Rules: docs/prompts/HL_MAKER1_LIMIT_ORDERS.md (rulings 1-10 and A-K; the brief governs). Local, no AWS, no refit,
descriptive: decides nothing. The vault label file is never opened; vault_loader is never imported.

GROUPS (test months, status ok; as size1_top1.py / s2c_readout.py; receipts below)
  step C top 1% (HEADLINE, n 30,434), step C top 5% (n 152,154), |z0_mid| >= 5 (n 41,118, the fixed rule step C did not beat, comparator). The groups overlap.
DATA     G8 slim book table logs/s2/g8_slim (coin, minute, mid, spread_bp, crossed); 1-minute trade bars logs/profit1/build2_1m_cache/{coin}-1m.feather (open/high/low/close, local, 3.8 GB in all);
         fundinghist logs/profit1/fundinghist_cache. Bars and book rows are read only up to the last minute a test event needs (k_x + 17); the last stamp read is printed. No bar or day from 2026-07-13 on.
BOOK     rulings J and K: at the PLACEMENT stamps (t0, k_x) the row at the stamp else stamp-1 (never +1); at the CROSSING stamps (k_x, k_x+1, +2, +5, +6, +15, +16) the stamp, else -1, else +1 (earlier on a tie).
         One retained event set for all cells and groups: every needed stamp must resolve for both legs. The 90% rule (ruling J) stopped the first run (top 1% 89.98%, |z0_mid| >= 5 89.77%); ruling L (brief sha 62341f06e313) clears those two shortfalls for this run and adds a print of the excluded events' y_taker beside the retained baseline.
CELLS    HEADLINE STRICT, W = 5, bars counted from t0+1 / k_x+1; sensitivity {LENIENT, STRICT} x W {1, 5, 15} (6 cells); ONE extra labelled line (headline cell) counts bars from t0 / k_x.
READOUT  per group and cell: attempted trades (retained set), fill rates (legs; trades both / one / none; exit maker vs crossed), mean net per ATTEMPTED trade (missed = 0) with 7-day-block and day-block
         95% intervals (step B resamples, seed 20261120, B 2,000) and folds > 0 of 7, mean per FILLED trade, median / p10 / p90, cost parts; headline cell: net by entry status, adverse selection
         (filled vs missed on y_taker, reach-mu share, label gross at mid), the baseline taker y_taker and the maker scenario on the SAME retained set. A group passes if, in the headline cell, the
         7-day interval is wholly above 0, n >= 1,000 attempted and >= 5 of 7 folds have a mean > 0. 3 groups x 6 cells = 18 cells examined; no correction; one passing cell is not a finding.
CAVEATS  no queue position is observed, so LENIENT / STRICT is a range, not a point; per-event equal-weighted, not a portfolio; folds = TEST_BLOCK_STARTS; the step C picks come from the capped refit folds;
         the tick is the COSTS1 K6 estimate (smallest positive step of consecutive 1-minute closes in the coin-month); the last month's tick uses closes only up to the cut.
"""
import hashlib
import math
import os
import re
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import s2_target_stepb as SB  # noqa: E402  (load, rank_within_fold, block_bootstrap, interval, constants)
import size1_dislocation as S1D  # noqa: E402  (log, sha, T = the profit1 folder)
import maker1_lib as M  # noqa: E402
import harness as H  # noqa: E402

log, sha = S1D.log, S1D.sha
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
S2C = os.path.join(MODEL, "logs", "s2c") + os.sep
BARS = S1D.T + "build2_1m_cache" + os.sep
FUND = S1D.T + "fundinghist_cache" + os.sep
FOLDS = range(1, 8)
BLOCK, B, SEED = SB.BLOCK, SB.B, SB.SEED
CELLS = [(False, 1), (False, 5), (False, 15), (True, 1), (True, 5), (True, 15)]
HEADLINE = (True, 5)
EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
STATUS_NAME = {2: "both legs filled", 1: "one leg filled", 0: "none filled (missed)"}
CAUSE = {1: "day file absent", 2: "minute absent", 3: "crossed / no mid / bad spread"}


def parse(path, pat):
    m = [re.search(pat, l) for l in open(path).read().splitlines()]
    m = [x for x in m if x]
    assert m, (path, pat)
    return m[0]


def cname(c):
    return "rule " + ("STRICT" if c[0] else "LENIENT") + f", W = {c[1]}" + (" (HEADLINE)" if c == HEADLINE else "")


def main():
    log(f"[MAKER1] script sha256 {sha(__file__)}; maker1_lib.py {sha(os.path.join(HERE, 'maker1_lib.py'))}; size1_dislocation.py {sha(os.path.join(HERE, 'size1_dislocation.py'))}")
    L, has_p = SB.load()
    L = L[(L["status"] == 0).to_numpy()].reset_index(drop=True)
    n_ok = len(L)
    # ---- groups
    P_ = pd.concat([pd.read_csv(S2C + f"fold{k}_test_predictions.csv", usecols=["event_id", "pred"]) for k in FOLDS], ignore_index=True)
    assert P_["event_id"].is_unique and P_["pred"].notna().all()
    L = L.merge(P_, on="event_id", how="left", validate="one_to_one")
    assert L["pred"].notna().all() and len(P_) == n_ok
    rng = np.random.default_rng(SB.SEED)
    rank_c = np.full(n_ok, -1, np.int64)
    nf_c = np.zeros(n_ok, np.int64)
    for k in FOLDS:
        ix = np.flatnonzero((L["fold"] == k).to_numpy())
        ix = ix[np.argsort(L["event_id"].to_numpy()[ix], kind="stable")]
        rank_c[ix] = SB.rank_within_fold(L["pred"].to_numpy()[ix], rng)
        nf_c[ix] = len(ix)
    assert (rank_c >= 0).all()
    L["g1"] = rank_c < np.ceil(0.01 * nf_c)
    L["g5"] = rank_c < np.ceil(0.05 * nf_c)
    L["gz"] = np.abs(L["z0_mid"].to_numpy(np.float64)) >= 5.0         # |z0_mid| as size1_dislocation.py (a non-positive stored z0_mid enters by its absolute value)
    y = L["y_taker"].to_numpy(np.float64)
    for key, pat in (("g1", r"top 1% by the step C prediction: n ([\d,]+); mean ([+-]?[\d.]+) bp"), ("g5", r"top 5% by the step C prediction: n ([\d,]+); mean ([+-]?[\d.]+) bp")):
        m = parse(os.path.join(HERE, "s2c_readout.log"), pat)
        assert int(L[key].sum()) == int(m.group(1).replace(",", "")) and abs(y[L[key].to_numpy()].mean() - float(m.group(2))) < 6e-3, key
    m = parse(os.path.join(HERE, "size1_dislocation.log"), r"\|z0_mid\| 5 and above: n ([\d,]+)")
    assert int(L["gz"].sum()) == int(m.group(1).replace(",", ""))
    log(f"[MAKER1] RECEIPT groups (equal to s2c_readout.log and size1_dislocation.log): step C top 1% n {int(L['g1'].sum()):,} (mean y_taker {y[L['g1'].to_numpy()].mean():+.3f}); top 5% n {int(L['g5'].sum()):,} ({y[L['g5'].to_numpy()].mean():+.3f}); "
        f"|z0_mid| >= 5 n {int(L['gz'].sum()):,} ({y[L['gz'].to_numpy()].mean():+.3f}); overlaps: top1 and top5 {int((L['g1'] & L['g5']).sum()):,}, top5 and z>=5 {int((L['g5'] & L['gz']).sum()):,}, top1 and z>=5 {int((L['g1'] & L['gz']).sum()):,}")
    E = H.load_search_events(columns=["z", "beta", "ticker_a", "ticker_b"])[["z", "beta", "ticker_a", "ticker_b"]]
    L = L.merge(E, left_on="event_id", right_index=True, how="left", validate="one_to_one")
    del E
    ex = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=["event_id", "exit_k", "hs_imputed", "hs_n_shift", "funding_missing", "funding_hours_missing"])
    L = L.merge(ex, on="event_id", how="left", validate="one_to_one")
    del ex
    assert L["z"].notna().all() and (L["exit_k"] > 0).all()
    U = (L["g1"] | L["g5"] | L["gz"]).to_numpy()
    D = L[U].reset_index(drop=True)
    del L
    n = len(D)
    log(f"[MAKER1] union of the three groups: {n:,} events")
    z, beta = D["z"].to_numpy(float), D["beta"].to_numpy(float)
    dir_a = np.where(z >= 0, -1.0, 1.0)
    dir_b = np.where(z >= 0, 1.0, -1.0) * np.where(beta >= 0, 1.0, -1.0)
    dirn = np.stack([dir_a, dir_b], 1)
    wa = 1.0 / (1.0 + np.abs(beta))
    w = np.stack([wa, 1.0 - wa], 1)
    assert float(np.abs(wa - D["wa"].to_numpy(float)).max()) < 1e-5
    T0 = ((D["t0"] - EPOCH).dt.total_seconds() // 60).to_numpy().astype(np.int64)
    XM = T0 + D["exit_k"].to_numpy().astype(np.int64)
    reason = D["exit_reason"].to_numpy().astype(np.int8)
    assert set(np.unique(reason)) <= {1, 2}
    coins = sorted(set(D["ticker_a"]) | set(D["ticker_b"]))
    cid = {c: i for i, c in enumerate(coins)}
    ci = np.stack([D["ticker_a"].map(cid).to_numpy().astype(np.int64), D["ticker_b"].map(cid).to_numpy().astype(np.int64)], 1)
    nc = len(coins)
    base = int(T0.min()) - 2
    end = int(XM.max()) + 17 + 1
    nm = end - base + 1
    cut = int(((pd.Timestamp("2026-07-13", tz="UTC") - EPOCH).total_seconds()) // 60)
    assert end < cut, "the axis reaches the vault days"
    log(f"[MAKER1] coins {nc}; axis epoch minutes {base} .. {end} = {pd.Timestamp(base * 60, unit='s', tz='UTC')} .. {pd.Timestamp(end * 60, unit='s', tz='UTC')} ({nm:,} minutes); no stamp from 2026-07-13 on is read")

    # ---- G8 book
    MID = np.full((nc, nm), np.nan)
    HS = np.full((nc, nm), np.nan, np.float32)
    GOOD = np.zeros((nc, nm), bool)
    ROW = np.zeros((nc, nm), bool)
    day0, day1 = base // 1440, end // 1440
    present = set()
    nrow = 0
    last_day = None
    for dd in range(day0, day1 + 1):
        f = S2 + "g8_slim/" + pd.Timestamp(dd * 86400, unit="s", tz="UTC").strftime("%Y%m%d") + ".parquet"
        if not os.path.exists(f):
            continue
        present.add(dd)
        last_day = f[-16:-8]
        d = pq.read_table(f).to_pandas()
        c_ = d["coin"].map(cid)
        q = d["minute"].to_numpy().astype(np.int64) - base
        ok = c_.notna().to_numpy() & (q >= 0) & (q < nm)
        c_, q, d = c_.to_numpy()[ok].astype(np.int64), q[ok], d[ok]
        mid = d["mid"].to_numpy(float)
        sp = d["spread_bp"].to_numpy(float)
        cr = d["crossed"].to_numpy() == 1
        ROW[c_, q] = True
        good = (mid > 0) & ~cr & np.isfinite(sp) & (sp >= 0)
        MID[c_[good], q[good]] = mid[good]
        HS[c_[good], q[good]] = (sp[good] / 2).astype(np.float32)
        GOOD[c_[good], q[good]] = True
        nrow += int(ok.sum())
    absent_days = [pd.Timestamp(dd * 86400, unit="s", tz="UTC").strftime("%Y%m%d") for dd in range(day0, day1 + 1) if dd not in present]
    log(f"[MAKER1] G8 slim: {len(present)} day files read ({nrow:,} rows used), last day file read {last_day}; days on the axis with no slim file: {absent_days}; good rows {int(GOOD.sum()):,} of {int(ROW.sum()):,}")
    assert last_day is not None and int(last_day) <= 20260712

    # ---- 1-minute bars and the K6 tick
    HI = np.full((nc, nm), np.nan)
    LO = np.full((nc, nm), np.nan)
    mon_of = pd.to_datetime((base + np.arange(nm)) * 60, unit="s")
    months = sorted(set((mon_of.year * 100 + mon_of.month).tolist()))
    TK = np.full((nc, len(months)), np.nan)
    last_bar = 0
    nobars = []
    for i, c in enumerate(coins):
        f = BARS + f"{c}-1m.feather"
        if not os.path.exists(f):
            nobars.append(c)
            continue
        df = pd.read_feather(f, columns=["date", "high", "low", "close"])
        mabs = pd.to_datetime(df["date"], utc=True).dt.tz_localize(None).to_numpy().astype("datetime64[m]").astype(np.int64)
        keep = mabs <= end
        df, mabs = df[keep], mabs[keep]
        if len(df) == 0:
            continue
        last_bar = max(last_bar, int(mabs.max()))
        lo_m = int(mabs.min())
        nn = int(mabs.max()) - lo_m + 1
        cl = np.full(nn, np.nan)
        cl[mabs - lo_m] = df["close"].to_numpy(float)
        dif = np.abs(np.diff(cl))
        okd = np.isfinite(dif) & (dif > 0)
        dm = pd.to_datetime((lo_m + np.arange(1, nn))[okd] * 60, unit="s")
        g = pd.Series(dif[okd]).groupby(np.asarray(dm.year * 100 + dm.month)).min()
        for mk, v in g.items():
            if mk in months:
                TK[i, months.index(mk)] = v
        q = mabs - base
        inn = (q >= 0) & (q < nm)
        HI[i, q[inn]] = df["high"].to_numpy(float)[inn]
        LO[i, q[inn]] = df["low"].to_numpy(float)[inn]
        del df, cl, dif
    assert last_bar < cut
    log(f"[MAKER1] 1-minute bars: coins without a bar file {nobars}; last bar stamp read {pd.Timestamp(last_bar * 60, unit='s', tz='UTC')} (no bar from 2026-07-13 on); tick (K6 estimate) present for {int(np.isfinite(TK).sum())} of {TK.size} coin-months; bars with a high and low on the axis {int(np.isfinite(HI).sum()):,}")

    # ---- funding (label rule: hour slot = floor to the hour, first duplicate kept; missing hours pay 0; no file pays 0)
    hbase = base // 60 - 1
    nh = end // 60 + 2 - hbase
    FR = np.zeros((nc, nh))
    nofund = []
    for i, c in enumerate(coins):
        f = FUND + f"{c}.parquet"
        if not os.path.exists(f):
            nofund.append(c)
            continue
        d = pd.read_parquet(f, columns=["time", "fundingRate"])
        d["time"] = pd.to_datetime(d["time"], utc=True).dt.floor("h")
        d = d.drop_duplicates("time")
        h = ((d["time"] - EPOCH).dt.total_seconds().to_numpy() // 3600).astype(np.int64) - hbase
        okh = (h >= 0) & (h < nh)
        FR[i, h[okh]] = np.nan_to_num(d["fundingRate"].to_numpy(float)[okh])
    CS = np.zeros((nc, nh + 1))
    CS[:, 1:] = np.cumsum(FR, axis=1)
    log(f"[MAKER1] funding: coins without a fundinghist file {nofund} (pay 0); hour axis {nh:,} hours")

    # ---- needed stamps and the retained set
    needs = [("place t0 (stamp / -1)", T0, False), ("place k_x (stamp / -1)", XM, False), ("cross k_x (+-1)", XM, True)] + [(f"cross k_x+{o} (+-1)", XM + o, True) for o in M.CROSS_OFFS]
    res = {}
    for nm_, st, later in needs:
        mids, hss, kinds = [], [], []
        for k in (0, 1):
            a, b_, c_ = M.resolve_book(MID, HS, GOOD, ci[:, k], st, base, later)
            mids.append(a)
            hss.append(b_)
            kinds.append(c_)
        res[nm_] = (np.stack(mids, 1), np.stack(hss, 1), np.stack(kinds, 1))
    ok_all = np.ones(n, bool)
    first_fail = np.full(n, -1, np.int64)
    cause_of = np.zeros(n, np.int64)
    present_days = np.array(sorted(present), np.int64)
    for ni, (nm_, st, later) in enumerate(needs):
        kinds = res[nm_][2]
        fail = (kinds == M.KIND_NONE).any(1)
        new = fail & ok_all
        # cause at this stamp for the failing leg (first failing leg)
        legk = np.where(kinds[:, 0] == M.KIND_NONE, 0, 1)
        cc = np.zeros(n, np.int64)
        for k in (0, 1):
            sel = new & (legk == k)
            if not sel.any():
                continue
            offs = (0, -1, 1) if later else (0, -1)
            day_ok = np.zeros(sel.sum(), bool)
            row_ok = np.zeros(sel.sum(), bool)
            for off in offs:
                mm = st[sel] + off
                day_ok |= np.isin(mm // 1440, present_days)
                inr = (mm - base >= 0) & (mm - base < nm)
                row_ok |= inr & ROW[ci[sel, k], np.where(inr, mm - base, 0)]
            cc[sel] = np.where(~day_ok, 1, np.where(~row_ok, 2, 3))
        cause_of[new] = cc[new]
        first_fail[new] = ni
        ok_all &= ~fail
    log("[MAKER1] ===== BOOK RESOLUTION: counts by stamp type, over legs of the union set (stamp / earlier (-1) / later (+1) / none) =====")
    for nm_, st, later in needs:
        kinds = res[nm_][2].ravel()
        log(f"[MAKER1]   {nm_:<26} stamp {int((kinds == 0).sum()):>9,}  earlier {int((kinds == 1).sum()):>8,}  later {int((kinds == 2).sum()):>8,}  none {int((kinds == -1).sum()):>7,}" + ("  (later not allowed at a placement stamp)" if not later else ""))
    gm = {"step C top 1%": D["g1"].to_numpy(), "step C top 5%": D["g5"].to_numpy(), "|z0_mid| >= 5": D["gz"].to_numpy()}
    log("[MAKER1] ===== RETAINED SET (no_cross_mid excluded; ONE set for all cells and groups) =====")
    short = []
    for g, mk in gm.items():
        r = int((mk & ok_all).sum())
        log(f"[MAKER1]   {g}: group {int(mk.sum()):,}; retained {r:,} ({100 * r / mk.sum():.2f}%); excluded {int((mk & ~ok_all).sum()):,}")
        yk, ye = D["y_taker"].to_numpy(np.float64)[mk & ok_all], D["y_taker"].to_numpy(np.float64)[mk & ~ok_all]
        log(f"[MAKER1]       SELECTION (ruling L): baseline taker y_taker, retained n {len(yk):,} mean {yk.mean():+.2f} bp; EXCLUDED n {len(ye):,} mean {ye.mean():+.2f} bp; group {int(mk.sum()):,} mean {D['y_taker'].to_numpy(np.float64)[mk].mean():+.2f} bp. The fill result is read only against the retained baseline.")
        for ni, (nm_, _, _) in enumerate(needs):
            parts = [f"{CAUSE[c]} {int((mk & (first_fail == ni) & (cause_of == c)).sum()):,}" for c in (1, 2, 3)]
            if int((mk & (first_fail == ni)).sum()):
                log(f"[MAKER1]       first failing stamp {nm_}: {int((mk & (first_fail == ni)).sum()):,} events ({'; '.join(parts)})")
        if r < 0.90 * mk.sum():
            log(f"[MAKER1]       SHORTFALL: retained {100 * r / mk.sum():.2f}% is below the 90% rule; CLEARED for this run by planner ruling L (brief sha 62341f06e313), no change to the stamps or the rule; the shortfall is part of the readout.")
            short.append(g)
    assert set(short) <= {"step C top 1%", "|z0_mid| >= 5"}, short   # ruling L clears only the two shortfalls it saw (89.98% and 89.77%)
    keep = ok_all
    nk = int(keep.sum())
    sub = lambda a: a[keep]  # noqa: E731
    T0, XM, reason, dirn, w, ci = sub(T0), sub(XM), sub(reason), sub(dirn), sub(w), sub(ci)
    D = D[keep].reset_index(drop=True)
    res = {k: tuple(sub(x) for x in v) for k, v in res.items()}
    mid0, hs0, _ = res["place t0 (stamp / -1)"]
    midp, hsp, _ = res["place k_x (stamp / -1)"]
    mid_xc, hs_xc, _ = res["cross k_x (+-1)"]
    MC = np.stack([res[f"cross k_x+{o} (+-1)"][0] for o in M.CROSS_OFFS], 2)
    HC = np.stack([res[f"cross k_x+{o} (+-1)"][1] for o in M.CROSS_OFFS], 2)
    # bar windows
    ar = np.arange(M.K_BARS)
    HE = np.stack([HI[ci[:, k][:, None], np.clip(T0[:, None] + ar - base, 0, nm - 1)] for k in (0, 1)], 1)
    LE = np.stack([LO[ci[:, k][:, None], np.clip(T0[:, None] + ar - base, 0, nm - 1)] for k in (0, 1)], 1)
    HX = np.stack([HI[ci[:, k][:, None], np.clip(XM[:, None] + ar - base, 0, nm - 1)] for k in (0, 1)], 1)
    LX = np.stack([LO[ci[:, k][:, None], np.clip(XM[:, None] + ar - base, 0, nm - 1)] for k in (0, 1)], 1)
    mi0 = np.searchsorted(months, (pd.to_datetime(T0 * 60, unit="s").year * 100 + pd.to_datetime(T0 * 60, unit="s").month).to_numpy())
    mix = np.searchsorted(months, (pd.to_datetime(XM * 60, unit="s").year * 100 + pd.to_datetime(XM * 60, unit="s").month).to_numpy())
    tick_e = np.stack([TK[ci[:, k], mi0] for k in (0, 1)], 1)
    tick_x = np.stack([TK[ci[:, k], mix] for k in (0, 1)], 1)
    log(f"[MAKER1] legs with no tick (strict = lenient): entry {int(np.isnan(tick_e).sum()):,} of {tick_e.size:,}, exit {int(np.isnan(tick_x).sum()):,} of {tick_x.size:,}; legs with a bar missing in the first entry bars t0+1..t0+5: "
        f"{int(np.isnan(HE[:, :, 1:6]).any(2).sum()):,} of {HE.shape[0] * 2:,}")
    Pm = dict(T0=T0, XM=XM, reason=reason, dirn=dirn, w=w, mid0=mid0, lim_e=mid0 * (1.0 - dirn * hs0 / 1e4), tick_e=tick_e, lim_x=midp * (1.0 + dirn * hsp / 1e4), tick_x=tick_x,
              mid_xc=mid_xc, hs_xc=hs_xc, HE=HE, LE=LE, HX=HX, LX=LX, MC=MC, HC=HC, CS=CS, hbase=hbase, ci=ci)
    del HI, LO, MID, HS, GOOD, ROW   # arrays are not needed after the windows are cut
    # R1 RECEIPT half-spread: where the label priced every leg-stamp of the event from the stamp row itself (hs_imputed == 0 and hs_n_shift == 0) and my book kind is "stamp",
    # the half-spread I read from the G8 slim table must equal the label's stored one (hsa_in / hsb_in at t0, hsa_out / hsb_out at k_x), tolerance 1e-3 bp (float32). A one-minute
    # offset or a swapped leg order in the table would fail this. The run stops (exit 2) before any result on a failure.
    clean = ((D["hs_imputed"] == 0) & (D["hs_n_shift"] == 0)).to_numpy()
    lab_in = D[["hsa_in", "hsb_in"]].to_numpy(np.float64)
    lab_out = D[["hsa_out", "hsb_out"]].to_numpy(np.float64)
    kind0 = res["place t0 (stamp / -1)"][2]
    kindx = res["cross k_x (+-1)"][2]
    for nm_, mine, labv, kd in (("entry t0", hs0, lab_in, kind0), ("exit k_x", hs_xc, lab_out, kindx)):
        cmp_ = clean[:, None] & (kd == M.KIND_STAMP)
        d_ = np.abs(mine[cmp_] - labv[cmp_])
        nonstamp = int((clean[:, None] & (kd != M.KIND_STAMP)).sum())
        log(f"[MAKER1] RECEIPT half-spread {nm_}: legs compared {int(cmp_.sum()):,} (label clean, my row = the stamp row); max |diff| {d_.max():.5f} bp; share within 1e-3 bp {100 * (d_ <= 1e-3).mean():.3f}%; "
            f"label-clean legs where my row is NOT the stamp row (my good-row test stricter than the label's): {nonstamp:,}")
        if (d_ > 1e-3).any():
            log("[MAKER1] STOP: the G8 half-spread read here differs from the label's stored half-spread; the book indexing is wrong. No result was computed.")
            sys.exit(2)
    # R2 RECEIPT funding: the lib's per-leg funding from t0 to k_x (value = w, the label's N = 1 convention) against the label's stored funding_bp on every retained event, tolerance 1e-3 bp.
    # A difference is allowed ONLY on events the label itself flags (funding_missing != 0 or funding_hours_missing != 0); those are listed. Any other difference stops the run before any result.
    fl = sum(M.funding_leg(CS, hbase, ci[:, k], T0, XM, dirn[:, k], w[:, k]) for k in (0, 1))
    dfd = np.abs(fl - D["funding_bp"].to_numpy(np.float64))
    flagged = ((D["funding_missing"] != 0) | (D["funding_hours_missing"] != 0)).to_numpy()
    bad = dfd > 1e-3
    log(f"[MAKER1] RECEIPT funding: lib funding (fill t0, exit k_x) vs the label's funding_bp on {nk:,} retained events: within 1e-3 bp {int((~bad).sum()):,} ({100 * (~bad).mean():.3f}%); max |diff| {dfd.max():.4f} bp; "
        f"differing events {int(bad.sum()):,}, of which flagged by the label (funding_missing / funding_hours_missing != 0) {int((bad & flagged).sum()):,} and NOT flagged {int((bad & ~flagged).sum()):,}; "
        f"label-flagged events in the retained set {int(flagged.sum()):,}; coins with no fundinghist file {nofund}")
    if (bad & ~flagged).any():
        log("[MAKER1] STOP: the funding convention differs from the label's on events the label does not flag. No result was computed.")
        sys.exit(2)
    ex_cnt = {g: (int(((D['exit_reason'] == 1).to_numpy() & mk0[keep]).sum()), int(((D['exit_reason'] == 2).to_numpy() & mk0[keep]).sum())) for g, mk0 in gm.items()}
    for g, (n1, n2) in ex_cnt.items():
        log(f"[MAKER1] exit reasons in the retained set, {g}: reason mu {n1:,}; timeout {n2:,}")
    log(f"[MAKER1] legs with no bar in the first exit bars k_x+1..k_x+5: {int(np.isnan(HX[:, :, 1:6]).any(2).sum()):,} of {HX.shape[0] * 2:,}; in k_x+1..k_x+15: {int(np.isnan(HX[:, :, 1:16]).any(2).sum()):,}")
    log(f"[MAKER1] legs with no bar in the first entry bars t0+1..t0+15: {int(np.isnan(HE[:, :, 1:16]).any(2).sum()):,} of {HE.shape[0] * 2:,}")

    # ---- bootstrap setup (step B resamples)
    day = (D["t0"].dt.floor("D") - H.TEST_BLOCK_STARTS[1]).dt.days.to_numpy()
    nd = int(day.max()) + 1
    nbk = math.ceil(nd / BLOCK)
    mb = parse(os.path.join(HERE, "s2c_readout.log"), r"bootstrap: (\d+) UTC days from [\d-]+, (\d+) blocks of")
    assert nd == int(mb.group(1)) and nbk == int(mb.group(2)), (nd, nbk)
    brng = np.random.default_rng(SEED)
    idx_day = brng.integers(0, nd, (B, nd))
    idx_blk = brng.integers(0, nbk, (B, nbk))
    fold = D["fold"].to_numpy()
    log(f"[MAKER1] RECEIPT resamples: {nd} days and {nbk} blocks equal the s2c_readout.log bootstrap line; B {B}, seed {SEED}")

    def stat(v, mk):
        """mean, 7-day-block interval, day-block interval, folds with mean > 0 of the values v over the events in mk (v defined on all retained events)"""
        yy = v[mk]
        S_b = np.bincount(day[mk] // BLOCK, weights=yy, minlength=nbk)
        N_b = np.bincount(day[mk] // BLOCK, minlength=nbk).astype(float)
        S_d = np.bincount(day[mk], weights=yy, minlength=nd)
        N_d = np.bincount(day[mk], minlength=nd).astype(float)
        lo7, hi7 = SB.interval(SB.block_bootstrap(S_b, N_b, idx_blk))
        lod, hid = SB.interval(SB.block_bootstrap(S_d, N_d, idx_day))
        fm = [float(v[mk & (fold == k)].mean()) if (mk & (fold == k)).any() else float("nan") for k in FOLDS]
        return float(yy.mean()), lo7, hi7, lod, hid, sum(1 for x in fm if x > 0), fm

    # ---- run the cells
    results = {}
    for c in CELLS:
        results[c] = M.run_cell(Pm, c[0], c[1], 1)
    extra = M.run_cell(Pm, HEADLINE[0], HEADLINE[1], 0)
    y_t = D["y_taker"].to_numpy(np.float64)
    gross_lab = D["gross_bp"].to_numpy(np.float64)
    maker_scn = gross_lab - (D["fee_in_bp"].to_numpy(np.float64) + D["fee_out_bp"].to_numpy(np.float64)) / 3.0 + D["funding_bp"].to_numpy(np.float64)
    reach = (D["exit_reason"].to_numpy() == 1).astype(float)
    log("[MAKER1] ===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted; attempted = retained events; missed trades count 0) =====")
    n_pass = 0
    pos_cells = {}
    for g, mk0 in gm.items():
        mk = mk0[keep]
        na = int(mk.sum())
        log(f"[MAKER1] ############ {g}: attempted (retained) {na:,} of {int(mk0.sum()):,}")
        m_t, lo_t, hi_t, *_ = stat(y_t, mk)
        m_m, lo_m, hi_m, *_ = stat(maker_scn, mk)
        log(f"[MAKER1]   SAME retained set: baseline taker y_taker mean {m_t:+.2f} bp [7-day {lo_t:+.2f}, {hi_t:+.2f}]; label maker scenario (fee 1.5, no spread, every order fills at the mid) {m_m:+.2f} bp [{lo_m:+.2f}, {hi_m:+.2f}]")
        pos_cells[g] = 0
        for c in CELLS + [("extra",)]:
            r = extra if c == ("extra",) else results[c]
            title = "EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), " + cname(HEADLINE) if c == ("extra",) else cname(c)
            net = r["net"]
            st = r["status"]
            m, lo7, hi7, lod, hid, pos, fm = stat(net, mk)
            legs_f = r["entry_filled"][mk].mean()
            both, one, none = [float((st[mk] == s).mean()) for s in (2, 1, 0)]
            att = r["exit_attempt"][mk]
            mkr = r["exit_maker"][mk]
            ex_s = f"exit legs (reason mu, both entry legs filled; n {int(att.sum()):,}): maker-filled {100 * mkr.sum() / max(att.sum(), 1):.1f}%, crossed {100 * (att.sum() - mkr.sum()) / max(att.sum(), 1):.1f}%"
            fmean = float(net[mk & (st >= 1)].mean()) if (mk & (st >= 1)).any() else float("nan")
            bmean = float(net[mk & (st == 2)].mean()) if (mk & (st == 2)).any() else float("nan")
            q = np.percentile(net[mk], [10, 50, 90])
            log(f"[MAKER1]   --- {title}")
            log(f"[MAKER1]     fill rates: entry legs filled {100 * legs_f:.1f}%; trades both {100 * both:.1f}% / one {100 * one:.1f}% / none {100 * none:.1f}%; {ex_s}")
            log(f"[MAKER1]     mean net per ATTEMPTED trade {m:+.2f} bp [7-day-block 95% {lo7:+.2f}, {hi7:+.2f}] (day-block {lod:+.2f}, {hid:+.2f}); folds with mean > 0: {pos} of 7 (folds 1..7: {', '.join('n/a' if v != v else f'{v:+.1f}' for v in fm)}); "
                f"per FILLED trade (>= 1 leg) {fmean:+.2f}; per both-filled trade {bmean:+.2f}; median / p10 / p90 {q[1]:+.2f} / {q[0]:+.2f} / {q[2]:+.2f}")
            log(f"[MAKER1]     cost parts per attempted trade (bp): gross {r['gross'][mk].mean():+.2f}; maker/taker fee in {r['fee_in'][mk].mean():.2f}; fee out {r['fee_out'][mk].mean():.2f}; funding {r['fund'][mk].mean():+.2f}; "
                f"half-spread paid at taker exits (inside gross) {r['hs_cross'][mk].mean():.2f}")
            if c != ("extra",):
                if m > 0:
                    pos_cells[g] += 1
                if c == HEADLINE:
                    ok = lo7 > 0 and na >= 1000 and pos >= 5
                    n_pass += int(ok)
                    log(f"[MAKER1]     HEADLINE READOUT: interval wholly above 0: {lo7 > 0}; n >= 1,000 attempted: {na >= 1000}; folds > 0 >= 5 of 7: {pos >= 5} -> {'PASS' if ok else 'not pass'}")
                    log(f"[MAKER1]     net by entry status (headline cell):")
                    for s in (2, 1, 0):
                        sm = mk & (st == s)
                        if sm.any():
                            log(f"[MAKER1]       {STATUS_NAME[s]}: n {int(sm.sum()):,} ({100 * sm.sum() / na:.1f}%); mean net {net[sm].mean():+.2f} bp; mean gross {r['gross'][sm].mean():+.2f}; fee in {r['fee_in'][sm].mean():.2f}; fee out {r['fee_out'][sm].mean():.2f}; funding {r['fund'][sm].mean():+.2f}")
                    log(f"[MAKER1]     ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):")
                    for s in (2, 1, 0):
                        sm = mk & (st == s)
                        if sm.sum() < 2:
                            continue
                        a, b_ = stat(y_t, sm), stat(reach, sm)
                        d_ = stat(gross_lab, sm)
                        log(f"[MAKER1]       {STATUS_NAME[s]}: n {int(sm.sum()):,}; y_taker {a[0]:+.2f} [{a[1]:+.2f}, {a[2]:+.2f}]; reach-mu share {100 * b_[0]:.1f}% [{100 * b_[1]:.1f}, {100 * b_[2]:.1f}]; label gross at mid {d_[0]:+.2f} [{d_[1]:+.2f}, {d_[2]:+.2f}]")
        log(f"[MAKER1]   cells of the 6 with mean net per attempted trade > 0: {pos_cells[g]} of 6")
    log(f"[MAKER1] COUNTS: 3 groups x 6 cells = 18 cells examined (the groups overlap: the top 1% is inside the top 5%); headline cells passing: {n_pass} of 3; no multiple-testing correction; one passing cell is not a finding. "
        "A group passes only if the 7-day interval is wholly above 0, n >= 1,000 attempted and >= 5 of 7 folds have a mean > 0.")
    log("[MAKER1] CAVEATS: no queue position is observed, so LENIENT / STRICT is a range, not a point. Per-event equal-weighted, not a portfolio return. Folds = TEST_BLOCK_STARTS. The step C picks come from the capped refit folds (1, 2, 3, 4, 7). "
        "The tick is the COSTS1 K6 estimate and the last month's tick uses closes only up to the cut; K6 also uses closes AFTER the order inside the same calendar month, so the tick is not strictly point-in-time (planner ruled K6, ruling C). The fill price is the limit (no price improvement). Prices are G8 book mids and half-spreads; no depth. Vault not opened.")
    assert "vault_loader" not in sys.modules
    log("[MAKER1] check: vault_loader not imported; the vault label file was not opened; last bar and last G8 day read are printed above")


if __name__ == "__main__":
    main()
