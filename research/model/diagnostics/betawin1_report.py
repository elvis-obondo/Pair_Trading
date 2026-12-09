"""HL-BETAWIN1 report stage (runs on the instance after the release checks, before rebuild1_finish.py). Counts only, no outcomes. Brief: docs/prompts/HL_BETAWIN1_BRIEF.md.

    BETAWIN_SET=b7d|b14d python -u research/model/diagnostics/betawin1_report.py > $REBUILD1_WORK/betawin1_report.log

Prints, for the set being built:
 1. what changed: BETAWIN_BARS from research/rolling_spread.py (the instance patch), and what r2 now means (r2 stays on 96 bars; it measures how well the long-window beta fits the last 2 days).
 2. the first bar at which each quantity exists, computed by running rolling_spread's own functions on a test series (beta window 96 for v2 and the set's window), and the first possible trigger.
 3. events kept by split and month for this set, next to v2's (v2's counts are parsed from v2's own finish log, pulled to $REBUILD1_WORK/v2_finish.log; no vault prefix is opened), and the difference.
 4. NaN counts of beta_stab (events table) and of the 7-day G2 columns (crossings_7d) by split, per unit.
No decision rule here: nothing is gated on these numbers.
"""
import os, re, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(ROOT, "research"), os.path.join(ROOT, "research", "dislocation_model"), HERE]
SET = os.environ["BETAWIN_SET"]
W = os.environ.get("REBUILD1_WORK", "/data/rebuild1")
WORK = os.path.join(ROOT, "research", "datasets", "master", "work")
EXPECT = {"b7d": 336, "b14d": 672}


def log(m=""):
    print(m, flush=True)


def parse_v2(text, unit):
    """v2's 'events by month and split (counts only)' table for `unit` -> DataFrame indexed by month with columns test, train, vault, total"""
    lines = text.splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith(f"[FINISH] {unit}: events by month and split"))
    hdr = lines[i + 1].split()
    assert hdr == ["s", "test", "train", "vault", "total"] or hdr == ["test", "train", "vault", "total"], hdr
    cols = hdr[-4:]
    rows = {}
    for l in lines[i + 2:]:
        p = l.split()
        if len(p) == 5 and re.fullmatch(r"\d{4}-\d{2}", p[0]):
            rows[p[0]] = [int(x) for x in p[1:]]
        elif rows:
            break
    return pd.DataFrame.from_dict(rows, orient="index", columns=cols)


def main():
    t0 = time.time()
    import rolling_spread as RS
    import rebuild1_finish as RF
    assert hasattr(RS, "BETAWIN_BARS"), "the instance patch is not applied: rolling_spread has no BETAWIN_BARS"
    bw = RS.BETAWIN_BARS
    assert bw == EXPECT[SET], (SET, bw)
    log(f"[BW1] set {SET}: beta/alpha window BETAWIN_BARS = {bw} bars ({bw / 48:g} days); mu and sigma window stays 96 bars; trigger rule, segments, labels unchanged")
    log("[BW1] r2 (events table column r2, G2 r2_2d): still 96 bars, but now measures how well the LONG-window beta fits the last 2 days of prices (in v2 the beta was fitted on those same 96 bars)")
    # first bar at which each quantity exists, from rolling_spread's own functions on a test series
    rng = np.random.default_rng(0)
    n = 1500
    a = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.003, n))))
    b = pd.Series(50 * np.exp(np.cumsum(rng.normal(0, 0.003, n))))
    log("[BW1] first bar index (inside a NaN-free segment, 0 = first bar) at which the quantity is finite, found by running rolling_spread_stats on a test series:")
    first = {}
    for tag, win in (("v2 (beta 96)", None), (f"{SET} (beta {bw})", bw)):
        if win is None:
            RS.BETAWIN_BARS = 96
        else:
            RS.BETAWIN_BARS = bw
        r = RS.rolling_spread_stats(a, b, 0.5)
        fb = int(np.flatnonzero(np.isfinite(np.asarray(r.beta)))[0])
        fz = int(np.flatnonzero(np.isfinite(np.asarray(r.z)))[0])
        first[tag] = (fb, fz)
        log(f"[BW1]   {tag}: first finite beta {fb}, first finite z {fz}, so the first possible trigger (z finite + 96 bars of |z| history for the 99th-percentile threshold + 1 bar to cross) is index {fz + 97}; "
            f"events also need index >= {335} (master_events floor, unchanged) -> first trigger index {max(335, fz + 97)}")
    RS.BETAWIN_BARS = bw
    # events by month and split, this set versus v2
    v2log = open(os.path.join(W, "v2_finish.log")).read()
    for unit in ("pair", "coin"):
        E = pd.read_parquet(os.path.join(WORK, unit, "events.parquet"))
        entry = pd.to_datetime(E["entry_time"])
        split = RF.classify(entry)
        keep = ~RF.needs_lost_day(entry)
        new = RF.month_table(entry, split, keep)
        old = parse_v2(v2log, unit)
        months = sorted(set(new.index) | set(old.index))
        new, old = new.reindex(months).fillna(0).astype(int), old.reindex(months).fillna(0).astype(int)
        log(f"[BW1] {unit}: events kept (after the 2026-07-08 drop) by month; {SET} versus v2 (v2 from its finish log, counts only); lost = v2 - {SET}")
        tb = pd.DataFrame({"v2_total": old.total, f"{SET}_total": new.total, "lost": old.total - new.total, "v2_train": old.train, f"{SET}_train": new.train, "v2_test": old.test, f"{SET}_test": new.test,
                           "v2_vault": old.vault, f"{SET}_vault": new.vault})
        tb.loc["ALL"] = tb.sum()
        log(tb.to_string())
        log(f"[BW1] {unit}: events kept {int(new.total.sum()):,} (v2 {int(old.total.sum()):,}); train / test / vault = {int(new.train.sum()):,} / {int(new.test.sum()):,} / {int(new.vault.sum()):,} "
            f"(v2 {int(old.train.sum()):,} / {int(old.test.sum()):,} / {int(old.vault.sum()):,})")
        # NaN counts (counts only)
        cols = [c for c in ("beta_stab", "r2", "beta", "mu", "sigma") if c in E.columns]
        gp = os.path.join(WORK, unit, "g2.parquet")
        if os.path.exists(gp):
            G = pd.read_parquet(gp)
            assert len(G) == len(E)
            g7 = [c for c in G.columns if c.endswith("_7d")] + [c for c in ("beta_stab",) if c in G.columns]
        else:
            G, g7 = None, []
            log(f"[BW1] {unit}: {gp} not found; G2 NaN counts skipped")
        rows = {}
        for s in ("train", "test", "vault"):
            m = (split == s) & keep
            r_ = {"events": int(m.sum())}
            for c in cols:
                r_[f"events.{c} NaN"] = int(E.loc[m, c].isna().sum())
            for c in g7:
                if c not in cols:
                    r_[f"g2.{c} NaN"] = int(G.loc[m, c].isna().sum())
            rows[s] = r_
        log(f"[BW1] {unit}: NaN counts by split (the 'young' trigger cases: beta_stab needs {bw} finite betas, the 7-day columns need a trigger older than 336 bars; no code change, NaN stays NaN):")
        log(pd.DataFrame(rows).to_string())
    assert "vault_loader" not in sys.modules
    log(f"[BW1] done  [{time.time() - t0:.0f}s]")


if __name__ == "__main__":
    main()
