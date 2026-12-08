"""HL-REBUILD1 Part B, deliverable 1: the mid tables for BTC/ETH and the vault days (step B1) and the MID BAR FILES.
Rules: research/model/rebuild1_rules.md (sections 3, 4b A-C, 7 R7; the planner's rulings of 2026-12-07). Runs on the instance (reads and writes S3 under the keys below).

    python -u rebuild1_midbars.py --selftest                 # toy proofs of the stamp rules, local, no S3
    python -u rebuild1_midbars.py --run  > rebuild1_midbars.log   # on the instance

STEP B1 (the FILL1 step 1 rule, no new rule): per UTC day D0 .. 2026-10-13, ctxs/{day}.parquet (columns time, coin, mid_px): rows on the exact minute only,
cell (coin, minute) = the FIRST row, mid_px > 0 -> src 1; then the G8 slim table laptop/research/model/logs/s2/g8_slim/{day}.parquet (coin, minute, mid, crossed;
rows with mid > 0 and crossed == 0 only) fills cells ctxs left empty -> src 2. `minute` = epoch minute of the row stamp (as fill1_build.step1). Coins: BTC and ETH on
every day; the 195 coins of the FILL1 scope on 2026-07-12 .. 2026-10-13 (the FILL1 tables cover them before). 2026-07-08 has no file: no value. STOP and report if ctxs holds
no BTC or ETH row. Output: day tables (coin, minute int32, mid float64, src uint8) in s3://BUCKET/rebuild1/mids_ext/{day}.parquet, beside (not over) the FILL1 tables.

MID BAR FILES. Sources: the FILL1 day tables (195 coins, 2025-05-25 .. 2026-07-11, src 1/2/3) and the B1 tables. "mid" = any value in them, any src (planner ruling).
v1's bar files (build2/d3/asm/futures/{coin}-{1m,30m}.feather) are on a full grid: the mid files keep EXACTLY v1's `date` rows, no row added or removed. Date d is the bar OPEN (label); the mid
STAMPED m is the state at the start of minute m, so the 1-minute bar labelled L closes with the mid stamped L + 1 (build1_bars LABEL_SHIFT = -1: row T is the close of the bar T - 1 min).
  1m:  close = mid[L + 1];  open = mid[L];  high = fmax(mid[L], mid[L + 1]);  low = fmin(mid[L], mid[L + 1])   (NaN only where both are missing)
  30m: close = the last mid at or before the stamp S = T + 30 min, at most FILL_MAX (= s2_target_lib.FILL_MAX) minutes older, backward only; open = mid[T];
       high = max, low = min of the mids stamped T + 1 .. T + 30 (NaN only if none)
  volume, notional, mins_since_trade, gap_in_bar (and any other column found) are copied unchanged. The code raises if a column outside the known ten is found.
PRINTED: the columns found per file and the rule applied; per month and src the 1m coin-minutes with a mid close, without one, and the v1 rows whose close is NaN; table mids outside the v1 grid by month and src;
per month the 30m bars by number of mids stamped T + 1 .. T + 30 (0, 1-14, 15-29, 30); the count of 30m closes taken from a mid older than the stamp S (age 1 .. 5). By-tier coverage as FILL1's table is NOT printed here (it needs
the costs1 tier mapping); the coverage is by month and src for all coins and for BTC/ETH.
R7 (independent anchor, seeded sample of 20,000 (coin, 1m row) and 20,000 (coin, 30m row)): the file's 1m close at date d equals the table mid stamped d + 1 min, read from the day tables with a scalar lookup (not the dense
arrays); the 30m close at date T equals the last table mid at or before T + 30 min within FILL_MAX, scalar; and on the v1 close files for the same coin and rows: close_30m[T] = close_1m[T + 29 min] (NaN equal). Any difference stops the run.
No vault label, outcome or score is read: this script reads prices only. vault_loader is not imported (asserted).
"""
import collections, hashlib, os, subprocess, sys, time
import numpy as np
import pandas as pd

BUCKET = "pair-trading-hl-289869684922"
REGION = "ap-northeast-1"
WORK = os.environ.get("REBUILD1_WORK", "/data/rebuild1")
BAR_SRC = "build2/d3/asm/futures/"                       # v1's bar files (the d3 copy v1 read)
FILL1_KEY = "laptop/research/model/logs/fill1/mids/"     # FILL1 day tables (moved 2026-12-07)
G8_KEY = "laptop/research/model/logs/s2/g8_slim/"
EXT_KEY = "rebuild1/mids_ext/"
MID_BARS_KEY = "rebuild1/mid_bars/"
D0 = pd.Timestamp("2025-05-25", tz="UTC")
D_FILL1_END = pd.Timestamp("2026-07-11", tz="UTC")
D_END = pd.Timestamp("2026-10-13", tz="UTC")
DROPPED_DAYS = {"20260708"}
FACTOR = ["BTC", "ETH"]
KNOWN_COLS = ["date", "open", "high", "low", "close", "volume", "notional", "mins_since_trade", "gap_in_bar"]
PRICE_COLS = ["open", "high", "low", "close"]
BASE = int(D0.value // 60_000_000_000)
NDAY = (D_END - D0).days + 1
N = NDAY * 1440
PAD = 40


def log(s=""):
    print(s, flush=True)


def fill_max():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
    import s2_target_lib as L
    return int(L.FILL_MAX)


def epoch_min(ts):
    return ts.dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[m]").astype(np.int64)


def sh(cmd):
    return subprocess.run(cmd, check=True, capture_output=True)


def s3_get(key, dst):
    if os.path.exists(dst):
        return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    r = subprocess.run(["aws", "s3", "cp", f"s3://{BUCKET}/{key}", dst + ".part", "--region", REGION, "--only-show-errors"], capture_output=True)
    if r.returncode != 0:
        err = r.stderr.decode()
        if "404" in err or "Not Found" in err or "does not exist" in err:
            return False
        raise RuntimeError(f"s3 get failed for {key}: {err[:300]}")
    os.replace(dst + ".part", dst)
    return True


# ---------------- pure functions on dense arrays (mid indexed by stamp minute q = epoch_min - BASE, NaN = none) ----------------
def bars_1m(mid, lab):
    """lab = label minutes q of the 1m bars. close = mid[L+1], open = mid[L], high/low = fmax/fmin of the two."""
    a, b = mid[lab], mid[lab + 1]
    return a, np.fmax(a, b), np.fmin(a, b), b


def bars_30m(mid, lab, fmax):
    """lab = label minutes q of the 30m bars (T). close = last mid at or before S = T + 30, age 0..fmax; open = mid[T]; high/low over stamps T+1..T+30. Returns open, high, low, close, age, n_mids."""
    S = lab + 30
    close = np.full(len(lab), np.nan); age = np.full(len(lab), -1)
    for k in range(fmax + 1):
        v = mid[S - k]; take = np.isnan(close) & np.isfinite(v)
        close[take] = v[take]; age[take] = k
    win = np.stack([mid[lab + j] for j in range(1, 31)], axis=1)
    n = np.isfinite(win).sum(axis=1)
    with np.errstate(all="ignore"):
        hi = np.where(n > 0, np.nanmax(np.where(np.isfinite(win), win, -np.inf), axis=1), np.nan)
        lo = np.where(n > 0, np.nanmin(np.where(np.isfinite(win), win, np.inf), axis=1), np.nan)
    return mid[lab], hi, lo, close, age, n


def selftest():
    fm = fill_max()
    m = np.full(200, np.nan); m[10:60] = np.arange(10, 60) + 100.0     # a mid at stamp q equals 100 + q
    o, h, l, c = bars_1m(m, np.array([10, 58, 59]))
    assert (o == [110, 158, 159]).all() and (c[:2] == [111, 159]).all() and np.isnan(c[2]), "1m close must be the mid stamped L + 1"
    assert (h[:2] == [111, 159]).all() and (l[:2] == [110, 158]).all() and h[2] == 159 and l[2] == 159
    # 30m: bar T=30 has S=60; mids exist up to stamp 59: age 1 (stamp 59), the stamp S itself (60) is missing
    o, h, l, c, age, n = bars_30m(m, np.array([30]), fm)
    assert c[0] == 159 and age[0] == 1 and o[0] == 130 and h[0] == 159 and l[0] == 131 and n[0] == 29, (c, age, o, h, l, n)
    # age fmax allowed, age fmax + 1 missing, a mid stamped after S changes nothing
    m2 = np.full(200, np.nan); m2[60 - fm] = 5.0; m2[61] = 9.0
    assert bars_30m(m2, np.array([30]), fm)[3][0] == 5.0 and bars_30m(m2, np.array([30]), fm)[4][0] == fm
    m3 = np.full(200, np.nan); m3[60 - fm - 1] = 5.0; m3[61] = 9.0
    assert np.isnan(bars_30m(m3, np.array([30]), fm)[3][0]), "age fmax + 1 must be missing; a mid stamped after S must never be read"
    # broken variants must be caught: stamp L instead of L + 1 gives a different close
    assert bars_1m(m, np.array([20]))[3][0] != m[20]
    log("[MIDBARS] selftest passed: 1m close = mid stamped L + 1; 30m close backward within FILL_MAX = %d; stamp T + 30 + 1 never read; high/low windows T+1..T+30" % fm)


def read_day_tables(days, prefix, sub):
    out = {}
    for d in days:
        p = f"{WORK}/{sub}/{d}.parquet"
        if s3_get(f"{prefix}{d}.parquet", p):
            out[d] = pd.read_parquet(p)
    return out


def build_ext(coins195):
    """STEP B1: ctxs then G8 slim, BTC/ETH on every day, the 195 coins on the vault days. Writes day tables locally and to S3."""
    cid_all = {c: i for i, c in enumerate(FACTOR + coins195)}
    got_factor = {c: 0 for c in FACTOR}
    stats = []
    files = {}      # (month, source) -> [read, missing]
    outside = {"ctxs": 0, "g8": 0}
    os.makedirs(f"{WORK}/ext", exist_ok=True)
    for k in range(NDAY):
        day = (D0 + pd.Timedelta(days=k)).strftime("%Y%m%d")
        if day in DROPPED_DAYS:
            continue
        want = set(FACTOR) if (D0 + pd.Timedelta(days=k)) <= D_FILL1_END else set(FACTOR + coins195)
        cid = {c: cid_all[c] for c in want}
        rows = {}
        mo_ = (D0 + pd.Timedelta(days=k)).strftime("%Y-%m")
        have_ctx = s3_get(f"ctxs/{day}.parquet", f"{WORK}/ctxs/{day}.parquet")
        files.setdefault((mo_, "ctxs"), [0, 0])[0 if have_ctx else 1] += 1
        if have_ctx:
            p = pd.read_parquet(f"{WORK}/ctxs/{day}.parquet", columns=["time", "coin", "mid_px"])
            on = ((p["time"].dt.second == 0) & (p["time"].dt.microsecond == 0)).to_numpy()
            p = p[on & p["coin"].astype(str).isin(want).to_numpy() & (p["mid_px"].to_numpy(float) > 0)]
            q = epoch_min(p["time"]) - BASE
            outside["ctxs"] += int((q // 1440 != k).sum())
            df = pd.DataFrame({"coin": p["coin"].astype(str).to_numpy(), "minute": q, "mid": p["mid_px"].to_numpy(float), "src": np.uint8(1)})
            df = df.drop_duplicates(["coin", "minute"], keep="first")
            rows[1] = df
            for c in FACTOR:
                got_factor[c] += int((df.coin == c).sum())
        have_g8 = s3_get(f"{G8_KEY}{day}.parquet", f"{WORK}/g8/{day}.parquet")
        files.setdefault((mo_, "g8_slim"), [0, 0])[0 if have_g8 else 1] += 1
        if have_g8:
            g = pd.read_parquet(f"{WORK}/g8/{day}.parquet", columns=["coin", "minute", "mid", "crossed"])
            g = g[g["coin"].astype(str).isin(want).to_numpy() & (g["mid"].to_numpy(float) > 0) & (g["crossed"].to_numpy() == 0)]
            g = pd.DataFrame({"coin": g["coin"].astype(str).to_numpy(), "minute": g["minute"].to_numpy().astype(np.int64) - BASE, "mid": g["mid"].to_numpy(float), "src": np.uint8(2)})
            outside["g8"] += int((g["minute"].to_numpy() // 1440 != k).sum())
            g = g.drop_duplicates(["coin", "minute"], keep="first")
            rows[2] = g
        if not rows:
            continue
        full = pd.concat([rows[s] for s in sorted(rows)], ignore_index=True).drop_duplicates(["coin", "minute"], keep="first")   # ctxs (src 1) first, G8 only where ctxs has no cell
        full["minute"] = (full["minute"] + BASE).astype(np.int32)
        full = full.sort_values(["coin", "minute"], kind="stable").reset_index(drop=True)
        path = f"{WORK}/ext/{day}.parquet"
        full.to_parquet(path, index=False)
        sh(["aws", "s3", "cp", path, f"s3://{BUCKET}/{EXT_KEY}{day}.parquet", "--region", REGION, "--only-show-errors"])
        stats.append((day, len(full), int((full.src == 1).sum()), int((full.src == 2).sum())))
        if k == 3 and min(got_factor.values()) == 0:
            raise SystemExit(f"STOP: ctxs holds no row for {[c for c, v in got_factor.items() if v == 0]} in the first days; report to the planner")
    if min(got_factor.values()) == 0:
        raise SystemExit(f"STOP: ctxs holds no row for {[c for c, v in got_factor.items() if v == 0]}; report to the planner")
    log("[MIDBARS] B1 files read / missing per month (ctxs day files, G8 slim day files; a day with no table file at all is dropped day 20260708 or an archive hole):")
    log(pd.DataFrame({"read": {k: v[0] for k, v in files.items()}, "missing": {k: v[1] for k, v in files.items()}}).unstack().to_string())
    log(f"[MIDBARS] B1 rows stamped outside their file's UTC day (FILL1 order rule check, expected 0): ctxs {outside['ctxs']:,}, G8 slim {outside['g8']:,}")
    if outside["ctxs"] or outside["g8"]:
        raise SystemExit("STOP: rows stamped outside their file's day exist; ctxs must be applied first across days (FILL1 order); report to the planner")
    log(f"[MIDBARS] B1: {len(stats)} ext day tables written to s3://{BUCKET}/{EXT_KEY} ({sum(s[1] for s in stats):,} rows: src 1 {sum(s[2] for s in stats):,}, src 2 {sum(s[3] for s in stats):,}); ctxs rows used for BTC {got_factor['BTC']:,}, ETH {got_factor['ETH']:,}; days without any file: {NDAY - len(stats)}")


NO_FILL1 = []


def load_mid_arrays(coins):
    """Dense stamp-indexed arrays per coin from the FILL1 tables (src 1/2/3) and the B1 tables. Returns mid, src (uint8) per coin."""
    mid = {c: np.full(N + PAD, np.nan) for c in coins}
    src = {c: np.zeros(N + PAD, np.uint8) for c in coins}
    n_in = {1: 0, 2: 0, 3: 0}
    seen_fill1, nf = set(), {"fill1": [0, 0], "ext": [0, 0]}
    for sub, prefix, last in (("fill1", FILL1_KEY, D_FILL1_END), ("ext", EXT_KEY, D_END)):
        for k in range(NDAY):
            dt = D0 + pd.Timedelta(days=k)
            day = dt.strftime("%Y%m%d")
            if dt > last or day in DROPPED_DAYS:
                continue
            p = f"{WORK}/{sub}/{day}.parquet"
            if not os.path.exists(p) and not s3_get(f"{prefix}{day}.parquet", p):
                nf[sub][1] += 1
                continue
            nf[sub][0] += 1
            t = pd.read_parquet(p)
            if sub == "fill1":
                seen_fill1 |= set(t.coin.unique())
            t = t[t.coin.isin(mid)]
            for c, g in t.groupby("coin", sort=False):
                q = g["minute"].to_numpy().astype(np.int64) - BASE
                free = src[c][q] == 0
                mid[c][q[free]] = g["mid"].to_numpy(float)[free]
                src[c][q[free]] = g["src"].to_numpy()[free]
                for s in (1, 2, 3):
                    n_in[s] += int((g["src"].to_numpy()[free] == s).sum())
    f195 = set(coins) - set(FACTOR)
    assert not (seen_fill1 - f195), f"FILL1 tables hold coins outside the list: {sorted(seen_fill1 - f195)}"
    NO_FILL1[:] = sorted(f195 - seen_fill1)       # first launch 2026-12-07: PONS and USELESS have no FILL1 row (listed after 2026-07-11); build_bars checks that their v1 bars start on or after 2026-07-12
    for c in seen_fill1:
        # launch 4 (2026-12-08): the slice stopped at the START of 2026-07-11 and left that day out; CASHCAT's first FILL1 mid is 2026-07-11 minute 287. Through the END of 07-11 (D_FILL1_END is the last FILL1 day).
        assert (src[c][: int(((D_FILL1_END - D0).days + 1) * 1440)] > 0).any(), f"{c}: no src 1/2/3 mid through 2026-07-11"
    log(f"[MIDBARS] FILL1 tables read {nf['fill1'][0]}, absent {nf['fill1'][1]} days; ext tables read {nf['ext'][0]}, absent {nf['ext'][1]} days; the FILL1 tables hold {len(seen_fill1)} of the {len(f195)} listed coins, none outside the list; coins with no FILL1 row: {NO_FILL1} (their v1 bars must start on or after 2026-07-12: asserted in build_bars)")
    log(f"[MIDBARS] mid arrays: {len(coins)} coins; cells loaded src 1 {n_in[1]:,}, src 2 {n_in[2]:,}, src 3 {n_in[3]:,} (a cell present in both a FILL1 table and an ext table keeps the FILL1 one)")
    return mid, src


def month(q):
    return pd.to_datetime((q + BASE) * 60, unit="s").to_period("M").astype(str)


def build_bars(coins):
    fm = fill_max()
    mid, src = load_mid_arrays(coins)
    import json
    tc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "costs1", "costs_analysis_conservative.json")))["tier_coins"]["test"]
    tier_of = {c: t for t, cs in tc.items() for c in cs}
    tier_cov = {}   # (tier, month) -> [src1, src2, src3, no_mid]
    tot = {k: collections.Counter() for k in ("m1_ok", "m1_nomid", "v1nan", "out")}      # keys (month, src) or month
    dist = collections.Counter(); old = collections.Counter()
    os.makedirs(f"{WORK}/mid_bars", exist_ok=True)
    cols_logged = False
    for c in coins:
        for tf in ("1m", "30m"):
            if not s3_get(f"{BAR_SRC}{c}-{tf}.feather", f"{WORK}/bars_v1/{c}-{tf}.feather"):
                raise SystemExit(f"STOP: v1 bar file {c}-{tf} not found in s3://{BUCKET}/{BAR_SRC}")
        for tf in ("1m", "30m"):
            v = pd.read_feather(f"{WORK}/bars_v1/{c}-{tf}.feather")
            assert list(v.columns) == KNOWN_COLS, f"{c}-{tf}: unexpected columns {list(v.columns)}"
            if not cols_logged:
                log(f"[MIDBARS] {tf} columns found: " + ", ".join(f"{k} ({v[k].dtype})" for k in v.columns) + "; rule: open/high/low/close replaced by mids as above; volume, notional, mins_since_trade, gap_in_bar copied")
                cols_logged = tf == "30m"
            lab = epoch_min(v["date"]) - BASE
            if c in NO_FILL1:
                assert v["date"].min() >= pd.Timestamp("2026-07-12", tz="UTC"), f"{c} has no FILL1 row but its v1 {tf} bars start {v['date'].min()}"
                if tf == "1m":
                    log(f"[MIDBARS] {c}: no FILL1 row; v1 1m bars start {v['date'].min()} (vault period only), mids from the B1 tables")
            assert lab.min() >= 0 and lab.max() + 31 <= N + PAD, f"{c}-{tf}: bar labels outside the window [0, {N}): min {lab.min()}, max {lab.max()}"
            if tf == "1m":
                o, h, l, cl = bars_1m(mid[c], lab)
                age = None
            else:
                o, h, l, cl, age, n = bars_30m(mid[c], lab, fm)
            out = v.copy()
            out["open"], out["high"], out["low"], out["close"] = o, h, l, cl
            out.to_feather(f"{WORK}/mid_bars/{c}-{tf}.feather")
            if tf == "1m":
                st = src[c][lab + 1]
                mo = pd.Series(month(lab + 1))
                ok = np.isfinite(cl)
                tr = tier_of.get(c, "no tier")
                tc_df = pd.DataFrame({"m": mo.to_numpy(), "s": np.where(ok, st, 0)})
                for (mm, ss), nn in tc_df.groupby(["m", "s"]).size().items():
                    tier_cov.setdefault((tr, mm), [0, 0, 0, 0])[int(ss) - 1 if ss > 0 else 3] += int(nn)
                for (mm, ss), nn in pd.DataFrame({"m": mo[ok].to_numpy(), "s": st[ok]}).groupby(["m", "s"]).size().items():
                    tot["m1_ok"][(mm, int(ss))] += int(nn)
                for mm, nn in mo[~ok].value_counts().items():
                    tot["m1_nomid"][mm] += int(nn)
                for mm, nn in mo[v["close"].isna().to_numpy()].value_counts().items():
                    tot["v1nan"][mm] += int(nn)
                # table mids whose stamp falls outside the v1 grid: stamps not in {L, L + 1}
                have = np.isfinite(mid[c])
                inside = np.zeros(N + PAD, bool); inside[lab] = True; inside[lab + 1] = True
                outq = np.flatnonzero(have & ~inside)
                if len(outq):
                    for (mm, ss), nn in pd.DataFrame({"m": np.asarray(month(outq)), "s": src[c][outq]}).groupby(["m", "s"]).size().items():
                        tot["out"][(mm, int(ss))] += int(nn)
            else:
                mo = pd.Series(month(lab))
                b = np.select([n == 0, n < 15, n < 30], ["0", "1-14", "15-29"], "30")
                for (mm, bb), nn in pd.DataFrame({"m": mo.to_numpy(), "b": b}).groupby(["m", "b"]).size().items():
                    dist[(mm, bb)] += int(nn)
                for mm, nn in mo[(age > 0)].value_counts().items():
                    old[mm] += int(nn)
        log(f"[MIDBARS] {c}: mid bar files written")
    log("[MIDBARS] ===== COVERAGE (1m closes on v1's grid), all coins, by month and src of the closing stamp =====")
    months = sorted({m for m, _ in tot["m1_ok"]} | set(tot["m1_nomid"]))
    log(pd.DataFrame({"src1": [tot["m1_ok"][(m, 1)] for m in months], "src2": [tot["m1_ok"][(m, 2)] for m in months], "src3": [tot["m1_ok"][(m, 3)] for m in months],
                      "no_mid": [tot["m1_nomid"][m] for m in months]}, index=months).to_string())
    log("[MIDBARS] ===== COVERAGE BY MONTH AND TIER (1m closes on v1's grid; real = src 1+2, synthetic = src 3; tier = the costs1 test-period mapping, NOT point-in-time; BTC and ETH have no tier) =====")
    for tr in ("most liquid third", "middle third", "least liquid third", "no tier"):
        rows_ = sorted((m, v) for (t, m), v in tier_cov.items() if t == tr)
        n_c = sum(1 for c in coins if tier_of.get(c, "no tier") == tr)
        log(f"[MIDBARS] ----- {tr} ({n_c} coins)  month  grid coin-min  real  synthetic  no mid")
        for m, v in rows_:
            g = sum(v)
            log(f"[MIDBARS] {m}  {g:>12,}  {100*(v[0]+v[1])/g:6.2f}%  {100*v[2]/g:6.2f}%  {100*v[3]/g:6.2f}%")
    log("[MIDBARS] v1 rows whose close is NaN, by month: " + repr(dict(sorted(tot["v1nan"].items()))))
    log("[MIDBARS] table mids outside v1's grid (not written), by month and src: " + (repr(dict(sorted(tot["out"].items()))) if len(tot["out"]) else "none"))
    bm = sorted({m for m, _ in dist})
    log("[MIDBARS] 30m bars by number of mids stamped T+1..T+30, by month:\n" + pd.DataFrame({b: [dist[(m, b)] for m in bm] for b in ("0", "1-14", "15-29", "30")}, index=bm).to_string())
    log("[MIDBARS] 30m closes taken from a mid older than the stamp T + 30 (age 1..5), by month: " + repr(dict(sorted(old.items()))))
    return mid, src


def r7(coins, seed=20261207, n=20000):
    """Independent anchor: the expected values come from scalar lookups in the day tables; the dense arrays of build_bars are not used."""
    fm = fill_max()
    rng = np.random.default_rng(seed)
    per = max(1, n // len(coins))
    samples = []   # (coin, tf, row date, [stamps q to look up, in order], got close)
    for c in coins:
        for tf in ("1m", "30m"):
            f = pd.read_feather(f"{WORK}/mid_bars/{c}-{tf}.feather", columns=["date", "close"])
            lab = epoch_min(f["date"]) - BASE
            for r in rng.integers(0, len(f), size=per):
                q = int(lab[r])
                stamps = [q + 1] if tf == "1m" else [q + 30 - a for a in range(fm + 1)]
                samples.append((c, tf, int(r), stamps, f["close"].iloc[r]))
    need = {}
    for c, tf, r, stamps, got in samples:
        for q in stamps:
            need.setdefault((D0 + pd.Timedelta(minutes=q)).strftime("%Y%m%d"), set()).add((c, q))
    value = {}
    for d, cells in need.items():
        for sub in ("fill1", "ext"):
            p = f"{WORK}/{sub}/{d}.parquet"
            if os.path.exists(p):
                t = pd.read_parquet(p)
                t = t.assign(q=t.minute.to_numpy().astype(np.int64) - BASE).set_index(["coin", "q"])["mid"]
                for cell in cells:
                    if cell not in value and cell in t.index:
                        value[cell] = float(t.loc[cell])
    cnt = {"1m": 0, "30m": 0}
    for c, tf, r, stamps, got in samples:
        exp = np.nan
        for q in stamps:
            exp = value.get((c, q), np.nan)
            if np.isfinite(exp):
                break
        assert (np.isnan(got) and np.isnan(exp)) or got == exp, f"R7 {tf} {c} row {r}: file close {got} vs table {exp}"
        cnt[tf] += 1
    anchor = 0
    for c in rng.choice(coins, size=min(len(coins), 300)):
        a = pd.read_feather(f"{WORK}/bars_v1/{c}-1m.feather", columns=["date", "close"]).set_index("date")["close"]
        b = pd.read_feather(f"{WORK}/bars_v1/{c}-30m.feather", columns=["date", "close"])
        for r in rng.integers(0, len(b), size=20):
            T = b["date"].iloc[r]
            x = a.get(T + pd.Timedelta(minutes=29), np.nan); y = b["close"].iloc[r]
            assert (np.isnan(x) and np.isnan(y)) or x == y, f"v1 anchor {c} {T}: 30m close {y} vs 1m close at T+29 {x}"
            anchor += 1
    log(f"[MIDBARS] R7 passed: 1m closes tested {cnt['1m']:,}, 30m closes tested {cnt['30m']:,} (scalar lookups in the day tables, exact equality incl. NaN); v1 close files close_30m[T] = close_1m[T + 29] tested {anchor:,}")


def main():
    log(f"[MIDBARS] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; work dir {WORK}; mode {sys.argv[1:]}")
    if "--selftest" in sys.argv:
        selftest(); return
    assert "--run" in sys.argv, "usage: --selftest | --run"
    selftest()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    # the 195 coins of the FILL1 scope = the build2 1-minute cache names = the d3 1m files minus the 11 coins without mids (Part A)
    lost = {"AI16Z", "BTC", "ETH", "LAUNCHCOIN", "MKR", "NEIROETH", "OGN", "OMNI", "REQ", "STG", "kDOGS"}
    r = sh(["aws", "s3api", "list-objects-v2", "--bucket", BUCKET, "--prefix", BAR_SRC, "--region", REGION, "--query", "Contents[].Key", "--output", "text"])
    names = sorted({k.split("/")[-1].rsplit("-", 1)[0] for k in r.stdout.decode().split() if k.endswith("-1m.feather")})
    coins195 = [c for c in names if c not in lost]
    log(f"[MIDBARS] v1 d3 1m files {len(names)}; minus the 11 coins without mids (Part A) = {len(coins195)} coins; BTC and ETH added = {len(coins195) + 2} panel columns")
    assert len(coins195) == 195 and all(c in names for c in FACTOR)
    build_ext(coins195)
    coins = coins195 + FACTOR
    build_bars(coins)
    r7(coins)
    sh(["aws", "s3", "sync", f"{WORK}/mid_bars/", f"s3://{BUCKET}/{MID_BARS_KEY}", "--region", REGION, "--only-show-errors"])
    log(f"[MIDBARS] mid bar files uploaded to s3://{BUCKET}/{MID_BARS_KEY} ({len(coins) * 2} files)")
    assert "vault_loader" not in sys.modules
    log("[MIDBARS] check: vault_loader not imported; prices only, no vault label or outcome read")


if __name__ == "__main__":
    main()
