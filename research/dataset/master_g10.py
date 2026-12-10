"""HL-G10: coin traits at t0 on v2 (past data only). One row per event, keyed by event_id, same row order as the set's events.parquet.

    python -u research/dataset/master_g10.py > research/dataset/logs/master_g10.log        (needs the inputs placed as research/model/g10_rules.md section 5 says; AWS run)

Rules and sizing: research/model/g10_rules.md. Definitions are those of research/model/diagnostics/live_source_check.log section 6 (user decision 2026-12-10). t0 = entry_time + 30 min, o = flowfeat.minute_index(t0),
cutoff index j = (o - CUT_PHASE) / 30, trigger bar i = the panel row of the bar labelled entry_time (its close is the mid stamped t0, the same convention as G2). A value may use minutes <= o - 1, cutoffs <= j - 1
(spread), funding rows stamped before t0, and panel bars <= i.

PER LEG (columns a_g10_<x> and b_g10_<x>; leg a = ticker_a):
  rv30_7d         sd (ddof 1) of the leg's 30-minute log returns over the 336 bars ending at bar i; a return needs both of its closes; NaN if fewer than 236 returns (70% of 336) are finite. Panel = the v2 mid panel.
  spread_med_7d   median of G8's spread_bp over the 336 half-hour cutoff rows j-336 .. j-1 (the current row j is NOT used), NaN if fewer than 144 finite (the rule of G8's rel_* columns: master_g8.TRAIL, MIN_TRAIL).
  vol24_usd       taker buy + sell USD over the 1,440 minutes o-1440 .. o-1 (the numerator of G5's volume_ratio_1440, master_g5.cutoff on the same cumulative sums); NaN if the window has a hole minute.
  oi_rank         percentile rank in [0, 1] (pandas rank(pct=True), ties averaged) of oi_obs_usd among the tradeable coins with a finite value at the cutoff. oi_obs_usd = master_g7's definition: the last observed
                  open_interest at or before minute o-1 (at most 120 minutes old) x the 1-minute mid close of minute o-1. Universe = the non-factor panel coins (the coins of universe_panel.tradeable_pairs).
  fund_sd_24h, fund_sd_7d, fund_range_24h   sd (ddof 1) of the hourly funding rates stamped within the last 24 / 168 hours (by time, counted back from the last row stamped before t0, G7's window rule), and max - min over the
                  last 24 hours; NaN if fewer than 75% of the hours are present (18 of 24, 126 of 168), as G7's fund_mean_*.
PER PAIR (columns g10_<x>):
  beta_96, beta_336, beta_672   the entry beta (vol-matched sd(a)/sd(b) signed by the covariance, rolling_spread.rolling_beta_alpha) fitted on the 96 / 336 / 672 bars ending at bar i, inside the event's NaN-free
                  segment (a window that would start before the segment is NaN). beta_96 is the event's own beta (receipt R1: equal to events.beta, and alpha equal to events.alpha, size-scaled 1e-9).
  beta_std, beta_range   sample sd (ddof 1) and max - min of (beta_96, beta_336, beta_672); NaN if any of the three is NaN. beta is in the orientation A over B (not relabelled by role).
Output float32: <set>/pair/g10.parquet (search) and <set>_vault/pair/g10.parquet (vault), 19 columns + event_id. The vault file is built from the vault events and prints only counts and its sha256.

HARD STOPS (exit code 2, nothing written): fewer than 90% of the tradeable coins have a fundinghist file (empty sync); R1 fails on the search events; the funding NaN share of any per-leg funding column exceeds 10% of the
search TEST events (or there is no test event); the beta kernel's event order differs from the events file. Every other assert (sorted event_id, grid and bar conventions, NaN-free segment, no vault_loader) exits 1; no file is written either way.
"""
import glob
import hashlib
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research"))
sys.path.insert(0, os.path.join(ROOT, "research", "dislocation_model"))
sys.path.insert(0, HERE)
import paths
import universe_panel
import rolling_spread as rs
import flowfeat as ff
import master_oi as O
import master_g5 as G5
import master_g8 as G8
import evmarket as em

RV_WIN, RV_MIN = 336, 236
BETA_WINS = (96, 336, 672)
VOL_W = 1440
OBS_LIMIT = 120
FUND_K = {"24h": 24, "7d": 168}
FUND_FRAC = 0.75
LEG_NAMES = ["rv30_7d", "spread_med_7d", "vol24_usd", "oi_rank", "fund_sd_24h", "fund_sd_7d", "fund_range_24h"]
PAIR_NAMES = ["beta_96", "beta_336", "beta_672", "beta_std", "beta_range"]
COLS = [f"{lg}_g10_{x}" for lg in ("a", "b") for x in LEG_NAMES] + [f"g10_{x}" for x in PAIR_NAMES]
EV_COLS = ["event_id", "ticker_a", "ticker_b", "entry_time", "bar_index", "seg_start_bar", "seg_end_bar", "bars_into_segment", "pair_index", "beta", "alpha"]
WORK = os.environ.get("G10_WORK", "/data/g10")


def log(s=""):
    print(f"[G10] {s}", flush=True)


def lead(x, k=1):
    """The deliberately broken control: the value one step in the future (used only by the tests, which must catch it)."""
    return np.concatenate([x[k:], np.full(k, np.nan, dtype=x.dtype)])


# ---------------------------------------------------------------- pure per-coin / per-pair functions (raw arrays in, series out)
def rv30_series(lcol):
    """sd (ddof 1) of the 336 30-minute log returns ending at every bar; a return needs two finite closes; NaN with fewer than 236 returns."""
    r = np.concatenate([[np.nan], np.diff(np.asarray(lcol, float))])
    return pd.Series(r).rolling(RV_WIN, min_periods=RV_MIN).std().to_numpy()


def spread_med_series(sp, shift=1):
    """Median of the previous 336 cutoff rows (G8's rel_* rule, shift=1 excludes the current row); shift=0 is the broken control."""
    x = pd.Series(np.asarray(sp, float))
    if shift:
        x = x.shift(shift)
    return x.rolling(G8.TRAIL, min_periods=G8.MIN_TRAIL).median().to_numpy()


def vol24_series(buy, sell):
    """24 h taker USD ending at every cutoff (index j), G5's own cumulative sums and window function. buy, sell: dense per-minute arrays (NaN = hole)."""
    tn = buy + sell
    cs, _ = G5.ccum(tn)
    _, nc = G5.ccum(buy)
    return G5.cutoff(cs, nc, VOL_W)


def oi_usd_cutoffs(obs, lc):
    """oi_obs_usd at every cutoff j: last observed open interest at or before minute o-1 (at most 120 minutes old) x exp(1-minute log close of minute o-1)."""
    last = np.maximum.accumulate(np.where(np.isfinite(obs), np.arange(len(obs)), -1))
    age = np.where(last >= 0, np.arange(len(obs)) - last, np.nan)
    val = np.where((last >= 0) & (age <= OBS_LIMIT), obs[np.clip(last, 0, None)], np.nan)
    o = ff.CUT_PHASE + 30 * np.arange(ff.NJ)
    m = o - 1
    return val[m] * np.exp(lc[m])


def oi_rank_matrix(U):
    """(NJ, ncoins) percentile ranks across coins at every cutoff (NaN stays NaN)."""
    return pd.DataFrame(U).rank(axis=1, pct=True).to_numpy()


def fund_rows(ft, fr):
    """Per funding row p (rows sorted by minute label ft): fund_sd_24h, fund_sd_7d, fund_range_24h of the window of rows stamped within the last k hours counted back from row p (G7's rule). Returns (3, nrows)."""
    n = len(ft)
    out = np.full((3, n), np.nan)
    fin = np.isfinite(fr)
    for p in range(n):
        for q, (k, kind) in enumerate(((24, "sd"), (168, "sd"), (24, "range"))):
            lo = np.searchsorted(ft, ft[p] - 60 * k, side="right")
            x = fr[lo:p + 1][fin[lo:p + 1]]
            if len(x) >= FUND_FRAC * k:
                out[q, p] = x.std(ddof=1) if kind == "sd" else x.max() - x.min()
    return out


def fund_cutoffs(ft, fr):
    """The three funding columns at every cutoff j: the row used is the last one with minute label <= o-1 (time < t0)."""
    o = ff.CUT_PHASE + 30 * np.arange(ff.NJ)
    out = np.full((3, ff.NJ), np.nan)
    if ft is None or len(ft) == 0:
        return out
    R = fund_rows(ft, fr)
    pos = np.searchsorted(ft, o - 1, side="right") - 1
    ok = pos >= 0
    out[:, ok] = R[:, pos[ok]]
    return out


def betas_one_segment(a, b, ii):
    """beta at windows 96 / 336 / 672 at the in-segment positions ii; NaN before the window is full. a, b = the segment's log closes (NaN-free)."""
    return np.vstack([rs.rolling_beta_alpha(a, b, w)[0][ii] for w in BETA_WINS])


def pair_stats(B):
    """B (3, n) -> beta_std (ddof 1), beta_range, NaN if any of the three is NaN."""
    with np.errstate(invalid="ignore"):
        sd = B.std(axis=0, ddof=1)
        rg = B.max(axis=0) - B.min(axis=0)
    return sd, rg


# ---------------------------------------------------------------- data loading (placement as in the rules file section 5)
def load_panel():
    return universe_panel.drop_forming_bars(universe_panel.load_panel())


def _l2_day(f):
    return G8.cutoff_rows(pd.read_parquet(f, columns=["coin", "minute"] + G8.BASE))


def _flow(c):
    fl = pd.read_parquet(os.path.join(ff.FLOW_DIR, f"{c}.parquet"), columns=["date", "taker_buy_usd", "taker_sell_usd"])
    return ff.dense(fl, "taker_buy_usd"), ff.dense(fl, "taker_sell_usd")


def load_fund(c):
    p = os.path.join(paths.DATASETS, "fundinghist", f"{c}.parquet")
    if not os.path.exists(p):
        return None
    d = pd.read_parquet(p, columns=["time", "fundingRate"])
    ft = O.minutes(d.time)
    o = np.argsort(ft, kind="stable")
    return ft[o], d.fundingRate.to_numpy(float)[o]


def load_raw(panel, coins):
    """The raw inputs of every per-coin series: panel matrix, G8 spread_bp at the cutoff rows, per-minute taker buy / sell USD, observed open interest, 1-minute mid log closes, funding rows."""
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(paths.DATASETS, "l2", "*_l2.parquet")))
    assert len(files) > 0, "the l2 sync copied no file (wrong prefix?)"
    with Pool(int(os.environ.get("NPROC", 8))) as pool:
        parts = pool.map(_l2_day, files, chunksize=4)
    R = {"V": panel.to_numpy(float), "cols": list(panel.columns), "n_l2_files": len(files)}
    R["spread"] = {c: G8.dense_table(parts, c)[:, G8.BIX["spread_bp"]].astype(np.float64) for c in coins}
    del parts
    log(f"l2: {len(files)} day files [{time.time() - t0:.0f}s]")
    with Pool(int(os.environ.get("NPROC", 8))) as pool:
        fl = pool.map(_flow, coins)
    R["buy"], R["sell"] = {c: f[0] for c, f in zip(coins, fl)}, {c: f[1] for c, f in zip(coins, fl)}
    del fl
    log(f"flow [{time.time() - t0:.0f}s]")
    obs = O.load_obs(set(coins))
    R["obs"] = {c: obs.get(c, np.full(ff.N, np.nan)) for c in coins}
    del obs
    R["lc"] = {c: em.load_lc(c) for c in coins}
    log(f"open interest and 1-minute closes [{time.time() - t0:.0f}s]")
    R["fund"] = {c: load_fund(c) for c in coins}
    has = [v is not None for v in R["fund"].values()]
    log(f"funding: {sum(has)} of {len(coins)} coins have a fundinghist file; coins without: {[c for c, v in R['fund'].items() if v is None]}")
    if not np.mean(has) > 0.9:
        stop("most coins have no fundinghist file: the funding input is missing or at the wrong path")
    return R


def series_from_raw(R, coins):
    """The per-coin series the events are gathered from (pure: raw in, series out). oi_rank needs every coin in `coins` (the rank universe)."""
    cols = R["cols"]
    S = {"rv": {c: rv30_series(R["V"][:, cols.index(c)]) for c in coins if c in cols}}
    S["spread_med"] = {c: spread_med_series(R["spread"][c]) for c in coins}
    S["vol24"] = {c: vol24_series(R["buy"][c], R["sell"][c]) for c in coins}
    U = np.column_stack([oi_usd_cutoffs(R["obs"][c], R["lc"][c]) for c in coins])
    Rk = oi_rank_matrix(U)
    S["oi_usd"] = {c: U[:, q] for q, c in enumerate(coins)}
    S["oi_rank"] = {c: Rk[:, q] for q, c in enumerate(coins)}
    S["fund"] = {c: fund_cutoffs(*R["fund"][c]) for c in coins if R["fund"][c] is not None}
    return S


# ---------------------------------------------------------------- the per-pair beta kernel (as master_g2.pair_job)
PANEL_V = None
EVG = {}
IX = {}
PAIRS = None


def pair_job(k):
    ev = EVG[k]
    a_, b_ = PAIRS[k]
    ja, jb = IX[a_], IX[b_]
    res = []
    for (g0, g1), g in ev.groupby(["seg_start_bar", "seg_end_bar"]):
        ii = g.bars_into_segment.to_numpy()
        a, b = PANEL_V[g0:g1, ja], PANEL_V[g0:g1, jb]
        assert np.isfinite(a).all() and np.isfinite(b).all(), "a segment holds a NaN"
        al96 = rs.rolling_beta_alpha(a, b, 96)[1]
        lb = pd.Series(np.abs(b)).rolling(96).max().to_numpy()
        res.append((g.event_id.to_numpy(), betas_one_segment(a, b, ii), al96[ii], lb[ii]))
    return res


def run_betas(E):
    global EVG
    EVG = {k: g for k, g in E.groupby("pair_index")}
    ids, Bs, als, lbs = [], [], [], []
    with Pool(int(os.environ.get("NPROC", 8))) as pool:
        for q, res in enumerate(pool.imap(pair_job, sorted(EVG), chunksize=8)):
            for i_, B_, al_, lb_ in res:
                ids.append(i_); Bs.append(B_); als.append(al_); lbs.append(lb_)
            if (q + 1) % 4000 == 0:
                log(f"  betas: {q + 1} pairs")
    ev = np.concatenate(ids)
    o = np.argsort(ev, kind="stable")
    return ev[o], np.hstack(Bs)[:, o], np.concatenate(als)[o], np.concatenate(lbs)[o]


def gather_leg(F, names, j):
    """F: {coin: array over j}; names: ticker per event; j: index per event -> values (n,); NaN if the coin has no series or j is out of range."""
    out = np.full(len(names), np.nan)
    for c in np.unique(names):
        if c in F:
            m = names == c
            jj = j[m]
            ok = (jj >= 0) & (jj < len(F[c]))
            v = np.full(m.sum(), np.nan)
            v[ok] = F[c][jj[ok]]
            out[m] = v
    return out


def event_index(E):
    """(cutoff index j, trigger bar) per event; asserts the grid and bar conventions."""
    t0 = pd.to_datetime(E.entry_time) + pd.Timedelta(minutes=30)
    o = ff.minute_index(t0)
    assert ((o - ff.CUT_PHASE) % 30 == 0).all(), "t0 is not on the half-hour cutoff grid"
    bar = E.seg_start_bar.to_numpy() + E.bars_into_segment.to_numpy()
    assert (bar == E.bar_index.to_numpy()).all(), "bar_index != seg_start_bar + bars_into_segment"
    return (o - ff.CUT_PHASE) // 30, bar


def build_columns(E, ev_b, B, S):
    """E: events of one set (sorted by event_id); B (3, n) betas in event order; S: the per-coin series. Returns the 19 columns (float32) with event_id."""
    if not (ev_b == E.event_id.to_numpy()).all():
        stop("beta kernel event order differs from the events file")
    j, bar = event_index(E)
    cols = {}
    for lg, nm in (("a", E.ticker_a.to_numpy()), ("b", E.ticker_b.to_numpy())):
        cols[f"{lg}_g10_rv30_7d"] = gather_leg(S["rv"], nm, bar)
        cols[f"{lg}_g10_spread_med_7d"] = gather_leg(S["spread_med"], nm, j)
        cols[f"{lg}_g10_vol24_usd"] = gather_leg(S["vol24"], nm, j)
        cols[f"{lg}_g10_oi_rank"] = gather_leg(S["oi_rank"], nm, j)
        for q, x in enumerate(("fund_sd_24h", "fund_sd_7d", "fund_range_24h")):
            cols[f"{lg}_g10_{x}"] = gather_leg({c: v[q] for c, v in S["fund"].items()}, nm, j)
    for q, w in enumerate(BETA_WINS):
        cols[f"g10_beta_{w}"] = B[q]
    cols["g10_beta_std"], cols["g10_beta_range"] = pair_stats(B)
    G = pd.DataFrame({k: np.asarray(cols[k], float).astype(np.float32) for k in COLS})
    G.insert(0, "event_id", E.event_id.to_numpy())
    return G


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def stop(msg):
    log(f"HARD STOP: {msg}")
    sys.exit(2)


def r1(E, B, al96, lb):
    """Receipt R1: the kernel's float64 beta at window 96 and alpha equal the event's own geometry (size-scaled 1e-9; alpha's bound as the user's 2026-12-08 rule: sum form with L_B)."""
    bev, aev = E.beta.to_numpy(float), E.alpha.to_numpy(float)
    tb = 1e-9 * np.maximum(1.0, np.abs(bev))
    ta = 1e-9 * (np.maximum(1.0, np.abs(aev)) + np.maximum(1.0, np.abs(bev)) * lb)
    nb = int((~(np.abs(B[0] - bev) <= tb)).sum())
    na = int((~(np.abs(al96 - aev) <= ta)).sum())
    log(f"R1 on {len(E):,} search events: beta_96 != events.beta {nb:,}; alpha_96 != events.alpha {na:,}; max |dbeta| {np.nanmax(np.abs(B[0] - bev)):.3g}, max |dalpha| {np.nanmax(np.abs(al96 - aev)):.3g}")
    if nb or na:
        stop("R1: the rebuilt beta / alpha at window 96 differ from the events file (wrong panel or placement)")


def main():
    global PANEL_V, IX, PAIRS
    t0 = time.time()
    out = os.environ.get("G10_OUT", f"{WORK}/out")
    sets = {"v2": f"{WORK}/sets/v2", "v2_vault": f"{WORK}/sets/v2_vault"}
    E = {k: pd.read_parquet(f"{p}/events.parquet", columns=EV_COLS) for k, p in sets.items()}
    for k, e in E.items():
        assert (np.diff(e.event_id.to_numpy()) > 0).all(), f"{k} events are not sorted by event_id"
        log(f"{k}: {len(e):,} events, event_id sha256 {hashlib.sha256(e.event_id.to_numpy().tobytes()).hexdigest()[:12]}")
    split = pd.read_parquet(f"{sets['v2']}/events_summary.parquet", columns=["event_id", "split"])
    assert (split.event_id.to_numpy() == E["v2"].event_id.to_numpy()).all()
    panel = load_panel()
    PANEL_V = panel.to_numpy(float)
    cols = list(panel.columns)
    IX = {c: j for j, c in enumerate(cols)}
    PAIRS = universe_panel.tradeable_pairs(cols)
    coins = sorted({c for p in PAIRS for c in p})
    log(f"panel {PANEL_V.shape[0]:,} bars x {len(cols)} columns; {len(PAIRS):,} pairs; {len(coins)} tradeable coins")
    for k, e in E.items():                                            # every event's coins are in the rank universe
        assert set(e.ticker_a) | set(e.ticker_b) <= set(coins)
    R = load_raw(panel, coins)
    S = series_from_raw(R, coins)
    log(f"per-coin series built [{time.time() - t0:.0f}s]")
    G = {}
    for k in ("v2", "v2_vault"):
        ev_b, B, al, lb = run_betas(E[k])
        if k == "v2":
            r1(E[k], B, al, lb)
        G[k] = build_columns(E[k], ev_b, B, S)
        log(f"{k}: columns built [{time.time() - t0:.0f}s]")
    # funding guard on the search TEST events (the YTAKER2 rule: more than 10% missing stops the run)
    g = G["v2"]
    tm = (split.split.to_numpy() == "test")
    assert tm.sum() > 0, "no search event has split == test: the funding guard would pass on an empty set"
    for c in ("a_g10_fund_sd_24h", "b_g10_fund_sd_24h", "a_g10_fund_sd_7d", "b_g10_fund_sd_7d", "a_g10_fund_range_24h", "b_g10_fund_range_24h"):
        sh = float(g[c].isna().to_numpy()[tm].mean())
        log(f"funding guard: {c} NaN share on {int(tm.sum()):,} search test events = {100 * sh:.3f}% (limit 10%)")
        if sh > 0.10:
            stop(f"{c} is missing on more than 10% of the search test events")
    for k in ("v2", "v2_vault"):
        d = f"{out}/{k}/pair"
        os.makedirs(d, exist_ok=True)
        p = f"{d}/g10.parquet"
        G[k].to_parquet(p, index=False)
        log(f"{k}: wrote {p}: {len(G[k]):,} rows x {len(COLS)} columns + event_id, sha256 {sha(p)}")
    assert "vault_loader" not in sys.modules, "vault_loader was imported"
    log(f"vault_loader was not imported (asserted); the vault file holds only its row count and sha256 in this log")
    log(f"[DONE] [{time.time() - t0:.0f}s]")


if __name__ == "__main__":
    main()
