"""SPIKE3 whipsaw: after a burst's big move, how often does price swing the other way inside the same 5 minutes. Data only, no model.
    python3 -I research/brainstorm/spike3_whipsaw.py <rows_dir> <labels_dir> <coins_file> <labels26.log>
User answers 2026-12-18: flip inside the burst window; all bursts, split calm vs not; base = the alarm minute's price; bars 3x, 5x, 7.5x;
one count per burst at its first alarm minute; big side first; training data only (the existing files, to 2026-10-13).
Reads, per coin: <rows_dir>/<coin>_spike2.parquet (t_utc, mid; spike2_build.py) and <labels_dir>/<coin>_spike3_labels.parquet (t_utc, y,
price_norm, calm; spike3_labels.py). Both are one row per minute; they are joined on t_utc (must match one to one).
BURST START m: y(m) = 1 and y(m-1) != 1 (the first minute of a run of y = 1, as spike3_labels.py counts bursts).
  UP_k   = (mid[m+k] / mid[m] - 1) / price_norm(m)     DOWN_k = (1 - mid[m+k] / mid[m]) / price_norm(m)      k = 1..5
  BIG SIDE = up when max UP_k >= max DOWN_k, else down (the side that made y = 1: BIG(m) = max |move| and y needs BIG >= 7.5 x norm).
  K1 = the first k where the big side's ratio, rounded to 6 significant digits, is >= 7.5 (the label's own test).
  FLIP at bar X (3, 5, 7.5) = the other side's ratio >= X at some k with K1 < k <= 5 (only reversals after the move: user "big side first").
  Base for both sides is mid[m]: a flip at 3x after an up move means price fell 3 norms BELOW the alarm price, not 3 norms off the peak.
  PRE-MOVE (information only, not a flip): the other side >= X at some k < K1.
SIZE (user 2026-12-18): SPIKE % = the big side's peak move over k = 1..5, from mid[m], in % of mid[m]; PEAK K = the LAST minute at the peak level
  (a flat top counts at its last minute, so give-back 0 <=> peak minute 5).
  GIVE-BACK % = peak move - the big side's move at k = 5 (how much of the spike is lost by the end of the window), in % of mid[m];
  GIVE-BACK SHARE = give-back / peak move. Medians per group and per coin; share of bursts with no give-back (peak at k = 5).
  The other side's test is not rounded (the big side uses the label's 6-digit rounding); a ratio within 1e-6 of a bar may fall either way.
PATH, MARKS, EARLY (user 2026-12-18): MOVE_t = the big side's move from mid[m] at minute t = 1..10, in % of mid[m] (positive = the burst's
  direction): (mid[m+t]/mid[m] - 1) x 100 for up, (1 - mid[m+t]/mid[m]) x 100 for down. PEAK5 = max MOVE_1..5 (the spike).
  PATH: SHARE_t = MOVE_t / PEAK5 for t = 1..5 (median per t); STEP_t = MOVE_t - MOVE_(t-1) (MOVE_0 = 0); BIG STEP = max STEP_1..5 / PEAK5
    (median; share of bursts with BIG STEP >= 50% and >= 80%: one minute delivers half / most of the spike).
  MARKS at t = 3, 6, 10 minutes after the alarm: median MOVE_t (%), median MOVE_t / PEAK5; share with MOVE_t >= PEAK5 (at or above the 5-min
    peak), MOVE_t <= PEAK5 / 2 (gave back half or more), MOVE_t < 0 (back past the alarm price). Bursts with mid[m+t] blank are counted
    and left out of that mark.
  EARLY: bursts whose PEAK K < 5: count, median GIVE-BACK % and median GIVE-BACK SHARE.
PULL (user 2026-12-18, "yes, to minute 10"): over t = 1..10, HIGH_t = max MOVE_1..t (the running high on the burst's side, from mid[m]);
  PULLBACK_t = HIGH_t - MOVE_t; DEEPEST PULLBACK = max_t PULLBACK_t (in % of mid[m]); its SHARE = deepest pullback / the HIGH it fell from
  (1 = back to the alarm price, > 1 = past it). PEAK10 = max MOVE_1..10 and its minute (last minute at that level). Only bursts with every
  mid[m+1..m+10] present (the rest counted). Medians; shares of bursts with SHARE >= 25%, >= 50%, >= 100%. The pullback is measured
  only from minutes where the running high is above the alarm price (a dip before the burst has risen is not a pullback; checker). Every
  burst has such a high by K1 (the big side reaches 7.5 norms by minute 5): asserted.
  A tie (max UP == max DOWN) counts as big side up; ties are counted and printed.
GROUPS: all; calm = 1; calm = 0; calm blank (6 hours not all known); big side up / down; per coin. Each: bursts, K1 spread, flips and rate at
  each bar. Known limit: one price per minute, so a swing inside a minute is not seen; rates are a floor.
RECEIPTS: bursts and calm bursts counted here = spike3_labels.py's counts per coin in labels26.log (17,664 / 4,922 in all) - stops on a mismatch; every burst start
  has K1 defined (stops if not); joined rows = rows file rows = labels file rows per coin.
"""
import os, re, sys
import numpy as np
import pandas as pd

RD, LD, CF, LG = sys.argv[1:5]
ref = {m[0]: (int(m[1].replace(",", "")), int(m[2].replace(",", ""))) for m in
       re.findall(r"^\[SP3\] (\w+): minutes .*?; bursts ([\d,]+); calm bursts ([\d,]+);", open(LG).read(), re.M)}
coins = open(CF).read().split()
BARS = (3.0, 5.0, 7.5)
out = []
for C in coins:
    c = C.lower()
    r = pd.read_parquet(os.path.join(RD, f"{c}_spike2.parquet"), columns=["t_utc", "mid"]).sort_values("t_utc").reset_index(drop=True)
    l = pd.read_parquet(os.path.join(LD, f"{c}_spike3_labels.parquet"), columns=["t_utc", "y", "price_norm", "calm"]).sort_values("t_utc").reset_index(drop=True)
    assert len(r) == len(l) and (r.t_utc.values == l.t_utc.values).all(), f"{C}: rows and labels minutes differ"
    mid, y, pn, calm = r.mid.values, l.y.values.astype(bool), l.price_norm.values, l.calm.values
    n = len(mid)
    prev = np.r_[False, y[:-1]]
    st = np.flatnonzero(y & ~prev)
    fut = np.stack([np.r_[mid[k:], np.full(k, np.nan)] for k in range(1, 6)], axis=1)[st]      # mid[m+1..m+5] for each start
    up = (fut / mid[st, None] - 1) / pn[st, None]
    dn = (1 - fut / mid[st, None]) / pn[st, None]
    assert not np.isnan(up).any(), f"{C}: a burst start lacks a price in m+1..m+5"
    upside = up.max(1) >= dn.max(1)
    big = np.where(upside[:, None], up, dn); oth = np.where(upside[:, None], dn, up)
    hit = np.vectorize(lambda v: float(f"{v:.6g}") >= 7.5)(big)
    assert hit.any(1).all(), f"{C}: a burst start has no big-side minute at 7.5x"
    k1 = hit.argmax(1) + 1                                                                      # 1..5
    kk = np.arange(1, 6)[None, :]
    after, before = kk > k1[:, None], kk < k1[:, None]
    row = {"coin": C, "k1": k1, "up": upside, "calm": calm[st]}
    raw = big * pn[st, None] * 100                                                              # big side's move in % of mid[m]
    row["spike"] = raw.max(1); row["peakk"] = 5 - raw[:, ::-1].argmax(1)                         # the LAST minute at the peak level
    row["gb"] = raw.max(1) - raw[:, 4]; row["gbs"] = row["gb"] / row["spike"]
    f10 = np.stack([np.r_[mid[k:], np.full(k, np.nan)] for k in range(1, 11)], axis=1)[st]                  # mid[m+1..m+10]
    mv = np.where(upside[:, None], f10 / mid[st, None] - 1, 1 - f10 / mid[st, None]) * 100
    p5 = mv[:, :5].max(1)
    for t in range(1, 6):
        row[f"sh{t}"] = mv[:, t - 1] / p5
    stp = np.diff(np.c_[np.zeros(len(st)), mv[:, :5]], axis=1)
    row["bigstep"] = stp.max(1) / p5
    for t in (3, 6, 10):
        row[f"mv{t}"] = mv[:, t - 1]; row[f"mx{t}"] = mv[:, t - 1] / p5
    full = ~np.isnan(mv).any(1)
    hi = np.maximum.accumulate(np.where(np.isnan(mv), -np.inf, mv), axis=1)
    pb = hi - mv
    pbm = np.where((hi > 0) & ~np.isnan(pb), pb, -np.inf)                 # only from a running high above the alarm price (checker)
    j = pbm.argmax(1)
    dp = pb[np.arange(len(st)), j]; hj = hi[np.arange(len(st)), j]
    assert (hj[full] > 0).all(), f"{C}: a full burst has no running high above the alarm price"
    row["full10"] = full
    row["dp"] = np.where(full, dp, np.nan); row["dps"] = np.where(full, dp / np.where(hj > 0, hj, 1), np.nan)
    mvx = np.where(np.isnan(mv), -np.inf, mv)
    row["p10"] = np.where(full, mvx.max(1), np.nan); row["p10k"] = np.where(full, 10 - mvx[:, ::-1].argmax(1), 0)
    for X in BARS:
        row[f"flip{X}"] = ((oth >= X) & after).any(1)
        row[f"pre{X}"] = ((oth >= X) & before).any(1)
    row["tie"] = up.max(1) == dn.max(1)
    out.append(pd.DataFrame(row))
    nc = int((calm[st] == 1).sum())
    assert ref.get(C) == (len(st), nc), f"{C}: bursts {len(st)}, calm {nc} here vs labels log {ref.get(C)}"
    print(f"[WS] {C}: minutes {n:,}; bursts {len(st):,}; calm bursts {nc:,} (= labels26.log)", flush=True)
D = pd.concat(out, ignore_index=True)


def line(name, g):
    k = g.k1.value_counts().reindex(range(1, 6), fill_value=0)
    s = " | ".join(f"{X}x {int(g[f'flip{X}'].sum()):,} ({g[f'flip{X}'].mean():.1%})" for X in BARS) if len(g) else "-"
    p = " | ".join(f"{X}x {int(g[f'pre{X}'].sum()):,}" for X in BARS) if len(g) else "-"
    print(f"[WS] {name}: bursts {len(g):,}; K1 1..5 {'/'.join(str(int(v)) for v in k)}; FLIPS {s}; pre-move (info) {p}")


print(f"[WS] ALL 26 coins: bursts {len(D):,}; ties (max up = max down, counted as up) {int(D.tie.sum()):,}")
line("all", D)
line("calm", D[D.calm == 1]); line("not calm", D[D.calm == 0]); line("calm blank", D[D.calm.isna()])
line("big side up", D[D.up]); line("big side down", D[~D.up])
line("calm, up", D[(D.calm == 1) & D.up]); line("calm, down", D[(D.calm == 1) & ~D.up])
def size(name, g):
    print(f"[WS] SIZE {name}: bursts {len(g):,}; median spike {g.spike.median():.3f}%; median give-back {g.gb.median():.3f}% "
          f"(share of spike {g.gbs.median():.1%}); bursts with no give-back (peak at minute 5) {int((g.gb == 0).sum()):,} ({(g.gb == 0).mean():.1%}); "
          f"peak minute 1..5 {'/'.join(str(int(v)) for v in g.peakk.value_counts().reindex(range(1, 6), fill_value=0))}")


size("all", D); size("calm", D[D.calm == 1]); size("not calm", D[D.calm == 0]); size("big side up", D[D.up]); size("big side down", D[~D.up])
for C in coins:
    size(f"coin {C}", D[D.coin == C])
def path(name, g):
    sh = " ".join(f"{t}:{g[f'sh{t}'].median():.1%}" for t in range(1, 6))
    print(f"[WS] PATH {name}: bursts {len(g):,}; median share of the 5-min peak reached by minute {sh}; median biggest single minute "
          f"{g.bigstep.median():.1%} of the peak; one minute >= 50% of the peak {(g.bigstep >= 0.5).mean():.1%}; >= 80% {(g.bigstep >= 0.8).mean():.1%}")


def marks(name, g):
    parts = []
    for t in (3, 6, 10):
        v, x = g[f"mv{t}"], g[f"mx{t}"]; ok = v.notna(); v, x = v[ok], x[ok]
        parts.append(f"min {t}: n {int(ok.sum()):,} (blank {int((~ok).sum()):,}); median move {v.median():.3f}%; median x peak {x.median():.2f}; "
                     f"at/above peak {(x >= 1).mean():.1%}; gave back half or more {(x <= 0.5).mean():.1%}; past alarm price {(v < 0).mean():.1%}")
    print(f"[WS] MARKS {name}: bursts {len(g):,}; " + " | ".join(parts))


def early(name, g):
    e = g[g.peakk < 5]
    print(f"[WS] EARLY {name}: bursts {len(g):,}; peak before minute 5 {len(e):,} ({len(e) / len(g):.1%}); median give-back {e.gb.median():.3f}%; "
          f"median give-back share of spike {e.gbs.median():.1%}")


def pull(name, g):
    f = g[g.full10]; ok = f
    print(f"[WS] PULL {name}: bursts {len(g):,}; with prices to minute 10 {len(f):,} (left out {len(g) - len(f):,}); median peak to minute 10 "
          f"{f.p10.median():.3f}%; peak minute 1..10 {'/'.join(str(int(v)) for v in f.p10k.value_counts().reindex(range(1, 11), fill_value=0))}; "
          f"median deepest pullback {f.dp.median():.3f}%; median pullback share of the high {ok.dps.median():.1%}; share >= 25% {(ok.dps >= 0.25).mean():.1%}; "
          f">= 50% {(ok.dps >= 0.5).mean():.1%}; >= 100% (back to or past the alarm price) {(ok.dps >= 1).mean():.1%}")


for fn in (path, marks, early, pull):
    fn("all", D); fn("calm", D[D.calm == 1]); fn("not calm", D[D.calm == 0]); fn("big side up", D[D.up]); fn("big side down", D[~D.up])
    for C in coins:
        fn(f"coin {C}", D[D.coin == C])
for C in coins:
    line(f"coin {C}", D[D.coin == C])
