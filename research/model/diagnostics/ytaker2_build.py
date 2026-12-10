"""HL-YTAKER2 label build: y_taker on v2, v2_b7d and v2_b14d, search (train + test) and vault, one process, one set at a time in memory.
RULES: research/model/ytaker2_rules.md (R1-R3 approved by the user 2026-12-09) over research/model/s2_target_rules.md sections 2-7 (unchanged). Library: s2_target_lib.py (scan_paths with a real view, real_view).
INPUTS (local copies pulled by ytaker2_pull.py into <work>): fill1_mids/, mids_ext/ (day tables coin, minute, mid, src), g8_slim/ (half-spread), fundinghist/, sets/{set}/ and sets/{set}_vault/ (events.parquet, events_summary.parquet).
Usage: python ytaker2_build.py [--work DIR] [--out DIR] > ytaker2_build.log          (defaults: research/model/logs/ytaker2/in and .../out)

ORDER (design b, fixed in the code):
  PASS 1, for each set in turn: load events (counts asserted against the finish log), AVAILABILITY STAGE (status, trigger_k, exit_k, gap runs and flags, sources; NO gross, return or y), print the availability tables, keep only the counts and a sha256 fingerprint
          of the stage's arrays. HARD STOPS on the events with split = test of EACH set (gap_flag per leg > 10% of them, exit-cap drops > 1% of them). A stop in ANY set writes no label for ANY set and exits with code 2.
  PASS 2, for each set in turn: reload events, re-run the availability stage, assert its fingerprint equals pass 1's (a difference stops the run), poison receipt, then the y components, the identity receipts and the two files of the set.
This script never prints y_taker, gross_bp or any return, for any side. vault_loader and the v1 harness are not imported (asserted).
MIDS: PATH mid = any src (1, 2, 3), REAL mid = src 1 or 2. The trigger reads the PATH (with the 5-minute forward-fill); entry, exit stamp, exit price, gap runs and flags read REAL mids only. Test-period and vault windows hold no src 3 (asserted and printed).
TIER: COSTS1 tier_coins map ('test' map for search events, 'vault' map for vault events); the event's tier is the less liquid of its two coins; a coin missing from the map gives the event 'none'. Tier only breaks down printed counts.
FILES per set: <out>/<set>/ytaker_search.parquet, <out>/<set>/ytaker_vault.parquet. gross_bp, y_taker, funding_bp float64, every other float column float32.
"""
import hashlib
import json
import os
import resource
import subprocess
import sys
import time
import warnings

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import s2_target_lib as L  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
SETS = ["v2", "v2_b7d", "v2_b14d"]
FINISH = {"v2": f"{MODEL}/logs/rebuild1_v2/work/rebuild1_finish.log", "v2_b7d": f"{MODEL}/logs/betawin1/b7d/work/rebuild1_finish.log", "v2_b14d": f"{MODEL}/logs/betawin1/b14d/work/rebuild1_finish.log"}
TIER_JSON = f"{MODEL}/logs/costs1/costs_analysis_conservative.json"
G8_MANIFEST = f"{MODEL}/logs/s2/g8_slim_manifest.json"
TIERS = ["least liquid third", "middle third", "most liquid third", "none"]
NO_SPREAD = 4
STATUS_NAMES = dict(L.STATUS_NAMES)
STATUS_NAMES[NO_SPREAD] = "no_spread"
D0 = pd.Timestamp("2025-06-01")
N_DAYS = (pd.Timestamp("2026-10-15") - D0).days                    # 501 days: 2025-06-01 .. 2026-10-14
BASE = int(D0.value // 60_000_000_000)
N_MIN = N_DAYS * 1440
N_H = N_MIN // 60
N_MIN_HS = (pd.Timestamp("2026-11-01") - D0).days * 1440          # the half-spread axis runs to the end of the last calendar month, so the coin-month median covers whole calendar months (rules s2 section 5)
CHUNK = 5000
ABSENT = (["2025-10-%02d" % d for d in range(17, 23)] + ["2025-11-%02d" % d for d in range(18, 26)] + ["2026-07-08"] + ["2026-07-%02d" % d for d in range(12, 18)])   # G8 archive: 21 days entirely absent
SPLIT_NAMES = {0: "train", 1: "test", 2: "vault"}
T0 = time.time()
ARGS = {a: sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a in ("--work", "--out")}
WORK = os.path.abspath(ARGS.get("--work", f"{MODEL}/logs/ytaker2/in"))
OUT = os.path.abspath(ARGS.get("--out", f"{MODEL}/logs/ytaker2/out"))


def log(m):
    print(m, flush=True)


def pct(x):
    return f"{100 * x:.1f}%"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def memstat(tag):
    sw = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout.strip()
    vm = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    ps = int(vm.split("page size of")[1].split("bytes")[0])
    pg = {l.split(":")[0].strip(): int(l.split(":")[1].strip().rstrip(".")) for l in vm.splitlines() if ":" in l and l.split(":")[1].strip().rstrip(".").isdigit()}
    free = (pg.get("Pages free", 0) + pg.get("Pages inactive", 0) + pg.get("Pages purgeable", 0) + pg.get("Pages speculative", 0)) * ps / 1e9
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9
    log(f"[YT2BUILD] MEMORY {tag}: swap {sw}; free + inactive + purgeable + speculative {free:.2f} GB; this process's peak RSS so far {rss:.2f} GB; elapsed {time.time() - T0:.0f}s")


# ------------------------------------------------------------------ events (R1) and tiers (R2)
def finish_counts(ds):
    t = [l for l in open(FINISH[ds]) if "pair: train / test / vault =" in l]
    assert len(t) == 1, FINISH[ds]
    return tuple(int(x.replace(",", "")) for x in t[0].split("=")[1].strip().split(" / "))


def read_side(prefix, tag):
    pe, ps_ = f"{WORK}/sets/{prefix}/events.parquet", f"{WORK}/sets/{prefix}/events_summary.parquet"
    ev = pd.read_parquet(pe)
    sm = pd.read_parquet(ps_)
    assert ev.event_id.is_unique and sm.event_id.is_unique, f"{prefix}: event_id not unique"
    assert len(ev) == len(sm) and set(ev.event_id) == set(sm.event_id), f"{prefix}: events and events_summary hold different events"
    m = ev.merge(sm, on="event_id", how="inner", validate="one_to_one", suffixes=("", "_s"))
    assert len(m) == len(ev), f"{prefix}: join is not 1:1"
    assert (m.ticker_a == m.ticker_a_s).all() and (m.ticker_b == m.ticker_b_s).all() and (m.entry_time == m.entry_time_s).all(), f"{prefix}: tickers / entry_time differ across the join"
    assert set(m.label_gap.unique()) <= {0, 1}
    assert (m.ticker_a != m.ticker_b).all()
    m = m.drop(columns=["ticker_a_s", "ticker_b_s", "entry_time_s"])
    log(f"[YT2BUILD] {tag} {prefix}: events {pe} (sha256 {sha(pe)}, {os.path.getsize(pe) / 1e6:.0f} MB) joined 1:1 on event_id to events_summary (sha256 {sha(ps_)}), tickers and entry_time equal on every row: {len(m):,} rows")
    return m


def tier_codes(cid, nc, which):
    cj = json.load(open(TIER_JSON))["tier_coins"][which]
    code = np.full(nc, 3, np.int8)
    for ti, tn in enumerate(TIERS[:3]):
        for c in cj[tn]:
            if c in cid:
                code[cid[c]] = ti
    return code


def load_set(ds, cid, tcodes):
    a, b, c = finish_counts(ds)
    S = read_side(ds, "search")
    V = read_side(f"{ds}_vault", "vault")
    assert set(S.split.unique()) <= {"train", "test"}, f"{ds}: a search split other than train / test: {S.split.unique()}"
    assert set(V.split.unique()) <= {"vault"}, f"{ds}: the vault events_summary holds a split other than 'vault'"
    ntr, nte = int((S.split == "train").sum()), int((S.split == "test").sum())
    assert (ntr, nte, len(V)) == (a, b, c), f"{ds}: counts {ntr:,} / {nte:,} / {len(V):,} differ from the finish log {a:,} / {b:,} / {c:,}"
    log(f"[YT2BUILD] {ds}: COUNTS equal the finish log {os.path.relpath(FINISH[ds], MODEL)} (sha256 {sha(FINISH[ds])}): train {a:,}, test {b:,}, vault {c:,} (asserted)")
    S["side"], V["side"] = 0, 1
    E = pd.concat([S, V], ignore_index=True)
    side = E["side"].to_numpy().astype(np.int8)
    split = np.where(side == 1, 2, (E["split"] == "test").to_numpy().astype(np.int8)).astype(np.int8)
    ia = pd.Categorical(E["ticker_a"], categories=list(cid)).codes.astype(np.int16)
    ib = pd.Categorical(E["ticker_b"], categories=list(cid)).codes.astype(np.int16)
    assert (ia >= 0).all() and (ib >= 0).all(), f"{ds}: an event coin is not in the mid table's coin set"
    ta = np.where(side == 0, tcodes[0][ia], tcodes[1][ia])
    tb = np.where(side == 0, tcodes[0][ib], tcodes[1][ib])
    tier = np.where((ta == 3) | (tb == 3), 3, np.minimum(ta, tb)).astype(np.int8)
    t0 = E["entry_time"] + pd.Timedelta(minutes=30)
    t0m = (t0.to_numpy().astype("datetime64[m]").astype(np.int64) - BASE)
    assert t0m.min() >= 0 and t0m.max() + L.KW + 1 < N_MIN, f"{ds}: an event window leaves the axis"
    mi = ((t0.dt.year - 2025) * 12 + t0.dt.month - 6).to_numpy().astype(np.int8)
    out = pd.DataFrame({"event_id": E["event_id"].to_numpy().astype(np.int64), "build_event_id": E["build_event_id"].to_numpy().astype(np.int64), "side": side, "split": split, "label_gap": E["label_gap"].to_numpy().astype(np.int8),
                        "abs_z": E["abs_z"].to_numpy().astype(np.float32), "t0": t0.to_numpy(), "t0m": t0m, "ia": ia, "ib": ib, "month_i": mi, "tier": tier,
                        "z": E["z"].to_numpy(float), "beta": E["beta"].to_numpy(float), "alpha": E["alpha"].to_numpy(float), "mu": E["mu"].to_numpy(float), "sigma": E["sigma"].to_numpy(float)})
    assert np.isfinite(out[["z", "beta", "alpha", "mu", "sigma"]].to_numpy()).all() and (out["sigma"] > 0).all()
    names_c = list(cid)
    un = {w: [names_c[i] for i in np.unique(np.concatenate([ia[side == w], ib[side == w]])) if tcodes[w][i] == 3] for w in (0, 1)}
    log(f"[YT2BUILD] {ds}: tier: events by tier " + ", ".join(f"{TIERS[k]} {int((tier == k).sum()):,}" for k in range(4)) + f"; coins in the events without a COSTS1 tier: search side {len(un[0])}, vault side {len(un[1])}")
    return out


# ------------------------------------------------------------------ mids and costs tables
def load_matrices(coins):
    cid = {c: i for i, c in enumerate(coins)}
    nc = len(coins)
    ML = np.full((nc, N_MIN), np.nan)                 # log mid, PATH view (any src)
    SRC = np.zeros((nc, N_MIN), np.uint8)             # 0 none, 1 ctxs, 2 G8, 3 synthetic; the REAL view is src 1 or 2
    n_files, n_rows = {}, {}
    for sub in ("fill1_mids", "mids_ext"):
        files = sorted(f for f in os.listdir(f"{WORK}/{sub}") if f.endswith(".parquet"))
        n_files[sub], n_rows[sub] = len(files), 0
        for f in files:
            d = pd.read_parquet(f"{WORK}/{sub}/{f}", columns=["coin", "minute", "mid", "src"])
            ci = d["coin"].astype(str).map(cid)
            q = d["minute"].to_numpy().astype(np.int64) - BASE
            mid = d["mid"].to_numpy(float)
            sr = d["src"].to_numpy()
            ok = ci.notna().to_numpy() & (q >= 0) & (q < N_MIN) & (mid > 0) & np.isfinite(mid)
            ci_, q_ = ci.to_numpy()[ok].astype(np.int64), q[ok]
            assert len(np.unique(ci_ * N_MIN + q_)) == len(ci_), f"{sub}/{f}: duplicate (coin, minute)"
            assert (SRC[ci_, q_] == 0).all(), f"{sub}/{f}: a cell already set by an earlier table"
            assert set(np.unique(sr[ok])) <= {1, 2, 3}, f"{sub}/{f}: src outside 1, 2, 3"
            ML[ci_, q_] = np.log(mid[ok])
            SRC[ci_, q_] = sr[ok]
            n_rows[sub] += len(ci_)
    days = lambda sub: sorted(f[:8] for f in os.listdir(f"{WORK}/{sub}") if f.endswith(".parquet"))
    log(f"[YT2BUILD] mids: FILL1 {n_files['fill1_mids']} day tables ({days('fill1_mids')[0]} .. {days('fill1_mids')[-1]}), {n_rows['fill1_mids']:,} cells on the axis; B1 extension {n_files['mids_ext']} day tables ({days('mids_ext')[0]} .. {days('mids_ext')[-1]}), {n_rows['mids_ext']:,} cells on the axis")
    log(f"[YT2BUILD] mids: cells by src: ctxs {int((SRC == 1).sum()):,}, G8 {int((SRC == 2).sum()):,}, synthetic {int((SRC == 3).sum()):,}; coin-minutes on the axis {ML.size:,}")
    s3 = np.flatnonzero((SRC == 3).any(0))
    log(f"[YT2BUILD] mids: first synthetic minute {pd.Timestamp((BASE + int(s3[0])) * 60, unit='s')}, last synthetic minute {pd.Timestamp((BASE + int(s3[-1])) * 60, unit='s')}")
    HS = np.full((nc, N_MIN_HS), np.nan, np.float32)  # half-spread bp from G8 (NaN: no row, crossed, or no spread); wider than the mid axis, see N_MIN_HS
    CR = np.zeros((nc, N_MIN), bool)
    present = set()
    g8 = sorted(f for f in os.listdir(f"{WORK}/g8_slim") if f.endswith(".parquet"))
    nrow = 0
    for f in g8:
        d = pd.read_parquet(f"{WORK}/g8_slim/{f}", columns=["coin", "minute", "spread_bp", "crossed"])
        present.add(f[:8])
        ci = d["coin"].map(cid)
        q = d["minute"].to_numpy().astype(np.int64) - BASE
        ok = ci.notna().to_numpy() & (q >= 0) & (q < N_MIN_HS)
        ci_, q_, d = ci.to_numpy()[ok].astype(np.int64), q[ok], d[ok]
        sp = d["spread_bp"].to_numpy(float)
        cr = d["crossed"].to_numpy() == 1
        crk = cr & (q_ < N_MIN)
        CR[ci_[crk], q_[crk]] = True
        gs = ~cr & np.isfinite(sp) & (sp >= 0)
        HS[ci_[gs], q_[gs]] = (sp[gs] / 2).astype(np.float32)
        nrow += len(d)
    log(f"[YT2BUILD] G8 slim: {len(g8)} day files, {nrow:,} rows used; first {g8[0][:8]}, last {g8[-1][:8]}; usable half-spreads {int(np.isfinite(HS).sum()):,}, crossed {int(CR.sum()):,}")
    days_ax = [(D0 + pd.Timedelta(days=i)).strftime("%Y%m%d") for i in range(N_DAYS)]
    absent_day = np.array([d not in present for d in days_ax])
    known = {a.replace("-", "") for a in ABSENT}
    assert known <= {d for d, a in zip(days_ax, absent_day) if a}, "a day listed as absent from the G8 archive has a slim file"
    extra = sorted({d for d, a in zip(days_ax, absent_day) if a} - known)
    man = json.load(open(G8_MANIFEST))
    assert extra == [] and man["days"] == len(g8) == 496, f"the G8 slim table is incomplete: {len(g8)} files, manifest {man['days']}, unexpected missing days {extra}"
    log(f"[YT2BUILD] days on the axis with no G8 slim file: {int(absent_day.sum())} (the 21 known absent days; manifest {os.path.relpath(G8_MANIFEST, MODEL)} sha256 {sha(G8_MANIFEST)}, {man['days']} days)")
    n_days_hs = N_MIN_HS // 1440
    mon = D0 + pd.to_timedelta(np.arange(n_days_hs), unit="D")
    mon_idx = ((mon.year - 2025) * 12 + mon.month - 6).to_numpy().astype(np.int16)
    mom_x = np.repeat(mon_idx, 1440)
    mom = mom_x[:N_MIN]
    med = np.full((nc, int(mon_idx.max()) + 1), np.nan)
    for mi in range(med.shape[1]):
        sl = np.flatnonzero(mom_x == mi)
        med[:, mi] = np.nanmedian(HS[:, sl[0]:sl[-1] + 1], axis=1)
        dd = [(D0 + pd.Timedelta(days=int(i))).strftime("%Y%m%d") for i in np.unique(sl // 1440)]
        log(f"[YT2BUILD] coin-month median {month_name(mi)}: calendar days {len(dd)}, G8 slim day files present {sum(d_ in present for d_ in dd)} (the median is over the whole calendar month; the half-spread axis runs to {mon[-1].date()})")
    log(f"[YT2BUILD] coin-month median half-spread table {med.shape}; coin-months with no usable row {int(np.isnan(med).sum())} of {med.size}")
    return cid, ML, SRC, HS, CR, np.repeat(absent_day, 1440), mom, med


def load_funding(coins):
    FR = np.full((len(coins), N_H), np.nan)
    has = np.zeros(len(coins), bool)
    hb = BASE // 60
    for i, c in enumerate(coins):
        f = f"{WORK}/fundinghist/{c}.parquet"
        if not os.path.exists(f):
            continue
        d = pd.read_parquet(f, columns=["time", "fundingRate"])
        d["time"] = pd.to_datetime(d["time"], utc=True).dt.tz_localize(None).dt.floor("h")
        d = d.drop_duplicates("time")
        h = d["time"].to_numpy().astype("datetime64[m]").astype(np.int64) // 60 - hb
        ok = (h >= 0) & (h < N_H)
        FR[i, h[ok]] = d["fundingRate"].to_numpy(float)[ok]
        has[i] = True
    CS = np.zeros((len(coins), N_H + 1))
    CM = np.zeros((len(coins), N_H + 1), np.int32)
    CS[:, 1:] = np.cumsum(np.nan_to_num(FR), axis=1)
    CM[:, 1:] = np.cumsum(np.isnan(FR), axis=1)
    log(f"[YT2BUILD] funding: {int(has.sum())} of {len(coins)} coins have a fundinghist file; coins without: {[c for c, h_ in zip(coins, has) if not h_]}")
    assert has.mean() > 0.9, "most coins have no fundinghist file: the funding input is missing or at the wrong path"
    return CS, CM, has


# ------------------------------------------------------------------ stage 1 (availability; no y)
def geometry(E):
    z, beta = E["z"].to_numpy(float), E["beta"].to_numpy(float)
    s = np.where(z >= 0, 1.0, -1.0)
    dir_a = np.where(z >= 0, -1.0, 1.0)
    dir_b = np.where(z >= 0, 1.0, -1.0) * np.where(beta >= 0, 1.0, -1.0)
    wa = 1.0 / (1.0 + np.abs(beta))
    return s, dir_a, dir_b, wa, 1.0 - wa


def window(ML, SRC, ic, t0m, ix):
    cols = t0m[ix][:, None] + np.arange(L.KW)[None, :]
    A = ML[ic[ix][:, None], cols]
    return A, L.real_view(A, SRC[ic[ix][:, None], cols])


def stage1(E, ML, SRC, quiet=False):
    n = len(E)
    ia, ib, t0m = E["ia"].to_numpy().astype(np.int64), E["ib"].to_numpy().astype(np.int64), E["t0m"].to_numpy()
    s, *_ = geometry(E)
    beta, alpha, mu, sigma = (E[c].to_numpy(float) for c in ("beta", "alpha", "mu", "sigma"))
    R = dict(status=np.zeros(n, np.int8), trigger_k=np.zeros(n, np.int32), exit_k=np.zeros(n, np.int32), exit_reason=np.zeros(n, np.int8),
             max_gap_len_leg=np.zeros(n, np.int32), gap_flag=np.zeros(n, bool), max_gap_len_union=np.zeros(n, np.int32), gap_flag_union=np.zeros(n, bool),
             n_filled=np.zeros(n, np.int32), z0_mid=np.zeros(n), src_in_a=np.zeros(n, np.uint8), src_in_b=np.zeros(n, np.uint8), src_out_a=np.zeros(n, np.uint8), src_out_b=np.zeros(n, np.uint8))
    sp, side = E["split"].to_numpy(), E["side"].to_numpy()
    periods = {"search train": sp == 0, "search test": sp == 1, "vault": side == 1}
    runs = {}
    for pname, pm in periods.items():
        idx = np.flatnonzero(pm)
        rl, ru = np.zeros(len(L.RUN_EDGES), np.int64), np.zeros(len(L.RUN_EDGES), np.int64)
        t = time.time()
        for i0 in range(0, len(idx), CHUNK):
            ix = idx[i0:i0 + CHUNK]
            A, Ar = window(ML, SRC, ia, t0m, ix)
            B, Br = window(ML, SRC, ib, t0m, ix)
            o = L.scan_paths(A, B, s[ix], beta[ix], alpha[ix], mu[ix], sigma[ix], Ar=Ar, Br=Br)
            rl += o.pop("runs_leg")
            ru += o.pop("runs_union")
            for k_, v in o.items():
                R[k_][ix] = v
            R["src_in_a"][ix] = SRC[ia[ix], t0m[ix]]
            R["src_in_b"][ix] = SRC[ib[ix], t0m[ix]]
            okx = o["status"] == L.OK
            if okx.any():
                jx = ix[okx]
                R["src_out_a"][jx] = SRC[ia[jx], t0m[jx] + o["exit_k"][okx]]
                R["src_out_b"][jx] = SRC[ib[jx], t0m[jx] + o["exit_k"][okx]]
            if not quiet and (i0 // CHUNK) % 200 == 0:
                log(f"[YT2BUILD]   stage 1 {pname}: {min(i0 + CHUNK, len(idx)):,} / {len(idx):,} events, {time.time() - t:.0f}s")
        runs[pname] = (rl, ru)
    st = R["status"]
    ent = st != L.NO_ENTRY
    assert np.isin(R["src_in_a"][ent], (1, 2)).all() and np.isin(R["src_in_b"][ent], (1, 2)).all(), "an entry mid is not real (src 1 or 2)"
    okm = st == L.OK
    assert np.isin(R["src_out_a"][okm], (1, 2)).all() and np.isin(R["src_out_b"][okm], (1, 2)).all(), "an exit mid is not real (src 1 or 2)"
    return R, runs


def fingerprint(R):
    h = hashlib.sha256()
    for k in sorted(R):
        h.update(k.encode())
        h.update(np.ascontiguousarray(R[k]).tobytes())
    return h.hexdigest()


def poison_receipt(E, ML, SRC, R, n=20000):
    """every mid stamped after k_trig is overwritten with NaN in BOTH the path arrays (A, B) and the real arrays (Ar, Br), on per-event copies gathered from the matrices (never in the shared matrix)"""
    rng = np.random.default_rng(20261209)
    cand = np.flatnonzero((R["status"] == L.OK) | (R["status"] == L.NO_EXIT_CAP))
    ix = np.sort(rng.choice(cand, size=min(n, len(cand)), replace=False))
    ia, ib, t0m = E["ia"].to_numpy().astype(np.int64), E["ib"].to_numpy().astype(np.int64), E["t0m"].to_numpy()
    same_t = same_r = 0
    for i0 in range(0, len(ix), CHUNK):
        jx = ix[i0:i0 + CHUNK]
        A, Ar = window(ML, SRC, ia, t0m, jx)
        B, Br = window(ML, SRC, ib, t0m, jx)
        s, *_ = geometry(E.iloc[jx])
        g = E.iloc[jx]
        o = L.scan_paths(A, B, s, g["beta"].to_numpy(float), g["alpha"].to_numpy(float), g["mu"].to_numpy(float), g["sigma"].to_numpy(float), kmax_visible=R["trigger_k"][jx], Ar=Ar, Br=Br)
        same_t += int((o["trigger_k"] == R["trigger_k"][jx]).sum())
        same_r += int((o["exit_reason"] == R["exit_reason"][jx]).sum())
        del A, Ar, B, Br, o
    log(f"[YT2BUILD] RECEIPT poison (path and real arrays, per-event copies; mids stamped after k_trig overwritten with NaN): sample {len(ix):,} events (seeded); trigger_k unchanged on {same_t:,}, exit_reason unchanged on {same_r:,}")
    assert same_t == len(ix) and same_r == len(ix), "the trigger depends on mids stamped after it"


# ------------------------------------------------------------------ reports (counts only; no y anywhere)
def month_name(i):
    return f"{2025 + (int(i) + 5) // 12}-{(int(i) + 5) % 12 + 1:02d}"


def groups_of(d):
    sp, side, mo, tier = d["split"], d["side"], d["month_i"], d["tier"]
    P = [("search ALL", side == 0), ("search train", sp == 0), ("search test", sp == 1), ("vault", side == 1)]
    for nm, m in P:
        yield "period", nm, m
    for mi in np.unique(mo):
        for sd, sn in ((0, "search"), (1, "vault")):
            m = (mo == mi) & (side == sd)
            if m.any():
                yield "month", f"{month_name(mi)} {sn}", m
    for tk in range(4):
        for nm, pm in P[1:]:
            m = pm & (tier == tk)
            if m.any():
                yield "tier", f"{nm} | {TIERS[tk]}", m


def line1(d, m):
    n = int(m.sum())
    st = d["status"][m]
    ent, ok = st != L.NO_ENTRY, st == L.OK
    ne, no = max(int(ent.sum()), 1), max(int(ok.sum()), 1)
    sc = " ".join(f"{STATUS_NAMES[k]} {int((st == k).sum()):,}" for k in (L.OK, L.NO_ENTRY, L.NO_EXIT, L.NO_EXIT_CAP))
    sa, sb, oa, ob = d["src_in_a"][m], d["src_in_b"][m], d["src_out_a"][m], d["src_out_b"][m]
    both_ctxs = int(((sa == 1) & (sb == 1) & ent).sum())
    anyg8 = int((((sa == 2) | (sb == 2)) & ent).sum())
    differ = int((((sa != oa) | (sb != ob)) & ok).sum())
    gf, gu, nf, z0, lg = d["gap_flag"][m], d["gap_flag_union"][m], d["n_filled"][m], d["z0_mid"][m], d["label_gap"][m]
    cap = int((st == L.NO_EXIT_CAP).sum())
    return (f"n {n:,}; {sc}; label_gap == 1 {int(lg.sum()):,}; entry src both ctxs {pct(both_ctxs / ne)}, any G8 {pct(anyg8 / ne)} (of {ne:,} with entry mids); entry vs exit source differs {pct(differ / no)} of ok; "
            f"cap drops {cap:,} ({pct(cap / max(n, 1))} of n); gap_flag per-leg {int(gf.sum()):,} ({pct(gf.sum() / max(n, 1))} of n, {pct(gf.sum() / ne)} of with-entry); union {int(gu.sum()):,} ({pct(gu.sum() / max(n, 1))}); "
            f"mean n_filled (ok) {nf[ok].mean() if ok.any() else float('nan'):.2f}; z0_mid <= 0 {pct((z0[ent] <= 0).mean()) if ent.any() else 'n/a'} of with-entry")


def line2(d, m):
    n2m = d["hs_mode_n"][m] >= 0
    n2 = max(int(n2m.sum()), 1)
    hi, hsft = d["hs_imputed"][m][n2m], d["hs_n_shift"][m][n2m]
    return (f"events with a cost stage {int(n2m.sum()):,}; no_spread drops {int((d['status'][m] == NO_SPREAD).sum()):,}; with >= 1 shifted (+-1 min) half-spread {pct((hsft > 0).sum() / n2)}; "
            f"with >= 1 median-imputed {pct((hi > 0).sum() / n2)} (first cause: day file absent {pct((hi == 1).sum() / n2)}, minute absent {pct((hi == 2).sum() / n2)}, crossed {pct((hi == 3).sum() / n2)}); "
            f"funding_missing (a leg without a file) {pct(d['funding_missing'][m][n2m].sum() / n2)}; events with >= 1 missing funding hour {pct((d['funding_hours_missing'][m][n2m] > 0).sum() / n2)}")


def report(d, fn, title, tag):
    log(f"[YT2BUILD] ===== {tag} {title} =====")
    for kind, nm, m in groups_of(d):
        log(f"[YT2BUILD] [{kind}] {nm}: " + fn(d, m))


# ------------------------------------------------------------------ stage 2 (y components; never printed)
def stage2(E, R, ML, SRC, HS, CR, absent_minute, mom, med, CS, CM, has):
    n = len(E)
    ia, ib, t0m = E["ia"].to_numpy().astype(np.int64), E["ib"].to_numpy().astype(np.int64), E["t0m"].to_numpy()
    s, dir_a, dir_b, wa, wb = geometry(E)
    names = ["gross_bp", "wxa", "wxb", "hsa_in", "hsb_in", "hsa_out", "hsb_out", "fee_in_bp", "fee_out_bp", "funding_bp", "y_taker"]
    Y = {k: np.full(n, np.nan) for k in names}
    Y["hs_imputed"] = np.zeros(n, np.int8)
    Y["hs_n_shift"] = np.zeros(n, np.int8)
    Y["hs_mode_n"] = np.full(n, -1, np.int8)
    Y["funding_missing"] = np.zeros(n, bool)
    Y["funding_hours_missing"] = np.zeros(n, np.int32)
    status = R["status"].copy()
    leg_stamps = {k: 0 for k in ("own", "shift", "median", "none")}
    causes = {1: 0, 2: 0, 3: 0}
    okidx = np.flatnonzero(status == L.OK)
    for i0 in range(0, len(okidx), 20000):
        ix = okidx[i0:i0 + 20000]
        q0, qx = t0m[ix], t0m[ix] + R["exit_k"][ix]
        la0, lb0, lax, lbx = ML[ia[ix], q0], ML[ib[ix], q0], ML[ia[ix], qx], ML[ib[ix], qx]
        assert np.isfinite(la0).all() and np.isfinite(lb0).all() and np.isfinite(lax).all() and np.isfinite(lbx).all(), "an entry or exit price is not a mid"
        assert (SRC[ia[ix], q0] != 3).all() and (SRC[ib[ix], q0] != 3).all() and (SRC[ia[ix], qx] != 3).all() and (SRC[ib[ix], qx] != 3).all(), "an entry or exit price is a synthetic mid"
        g, wxa, wxb = L.gross_bp(wa[ix], wb[ix], dir_a[ix], dir_b[ix], la0, lax, lb0, lbx)
        hs, modes = {}, []
        for nm, ci, q in (("hsa_in", ia[ix], q0), ("hsb_in", ib[ix], q0), ("hsa_out", ia[ix], qx), ("hsb_out", ib[ix], qx)):
            v, mode, cause = L.lookup_hs(HS, CR, ci, q, mom, med, absent_minute)
            hs[nm] = v
            modes.append((mode, cause))
        mode_all = np.stack([m for m, _ in modes], 1)
        cause_all = np.stack([c for _, c in modes], 1)
        for k_, code in (("own", 0), ("shift", 1), ("median", 2), ("none", 3)):
            leg_stamps[k_] += int((mode_all == code).sum())
        for c_ in (1, 2, 3):
            causes[c_] += int(((mode_all == 2) & (cause_all == c_)).sum())
        no_sp = (mode_all == 3).any(1)
        first_imp = np.where((mode_all == 2).any(1), cause_all[np.arange(len(ix)), np.argmax(mode_all == 2, axis=1)], 0)
        fee_in = L.FEE_BP * (wa[ix] + wb[ix])
        fee_out = L.FEE_BP * (wxa + wxb)
        hs_in = wa[ix] * hs["hsa_in"] + wb[ix] * hs["hsb_in"]
        hs_out = wxa * hs["hsa_out"] + wxb * hs["hsb_out"]
        f, mh = L.funding_bp(CS, CM, has, ia[ix], ib[ix], q0 // 60 + 1, qx // 60, wa[ix], wb[ix], dir_a[ix], dir_b[ix])
        y = g - fee_in - fee_out - hs_in - hs_out + f
        for k_, v in (("gross_bp", g), ("wxa", wxa), ("wxb", wxb), ("fee_in_bp", fee_in), ("fee_out_bp", fee_out), ("funding_bp", f), *hs.items()):
            Y[k_][ix] = v
        Y["y_taker"][ix] = np.where(no_sp, np.nan, y)
        Y["hs_imputed"][ix] = first_imp
        Y["hs_n_shift"][ix] = (mode_all == 1).sum(1)
        Y["hs_mode_n"][ix] = 0
        Y["funding_missing"][ix] = ~(has[ia[ix]] & has[ib[ix]])
        Y["funding_hours_missing"][ix] = mh
        status[ix[no_sp]] = NO_SPREAD
    log(f"[YT2BUILD] stage 2: half-spread leg-stamps (4 per ok event): own {leg_stamps['own']:,}, shifted +-1 min {leg_stamps['shift']:,}, coin-month median {leg_stamps['median']:,} (cause at own stamp: day file absent {causes[1]:,}, "
        f"minute absent {causes[2]:,}, crossed {causes[3]:,}), none -> no_spread {leg_stamps['none']:,}")
    return Y, status


def identity(o):
    return (o["gross_bp"] - o["fee_in_bp"] - o["fee_out_bp"] - (o["wa"] * o["hsa_in"] + o["wb"] * o["hsb_in"]) - (o["wxa"] * o["hsa_out"] + o["wxb"] * o["hsb_out"]) + o["funding_bp"]).to_numpy()


def main():
    log(f"[YT2BUILD] script sha256 {sha(__file__)}; lib {sha(HERE + '/s2_target_lib.py')}; rules ytaker2_rules.md sha256 {sha(MODEL + '/ytaker2_rules.md')}; work {WORK}; out {OUT}")
    memstat("start")
    coins = sorted({c for ds in SETS for p in (ds, f"{ds}_vault") for c in pd.read_parquet(f"{WORK}/sets/{p}/events.parquet", columns=["ticker_a", "ticker_b"]).stack().unique()})
    cid, ML, SRC, HS, CR, absent_minute, mom, med = load_matrices(coins)
    tcodes = (tier_codes(cid, len(coins), "test"), tier_codes(cid, len(coins), "vault"))
    log(f"[YT2BUILD] coins in the events of the three sets and both sides: {len(coins)}")
    memstat("after the mid, half-spread and median tables")
    # ---- PASS 1: availability stage, tables, hard stops (counts only are kept)
    fp, stop_rows = {}, []
    first_test = {}
    for ds in SETS:
        E = load_set(ds, cid, tcodes)
        R, runs = stage1(E, ML, SRC)
        d = dict(R)
        for c_ in ("split", "side", "month_i", "tier", "label_gap"):
            d[c_] = E[c_].to_numpy()
        report(d, line1, "AVAILABILITY STAGE (path scan only: status, gaps, flags, sources; no gross, return or y)", ds)
        for pname, (rl, ru) in runs.items():
            tl, tu = int(rl.sum()), int(ru.sum())
            log(f"[YT2BUILD] {ds} GAP-RUN LENGTHS {pname}: per-leg runs {tl:,}: " + ", ".join(f"{nm} {pct(int(v) / max(tl, 1))}" for nm, v in zip(L.RUN_NAMES, rl)) + f"; union runs {tu:,}: " + ", ".join(f"{nm} {pct(int(v) / max(tu, 1))}" for nm, v in zip(L.RUN_NAMES, ru)))
        t0m, side, st = E["t0m"].to_numpy(), E["side"].to_numpy(), R["status"]
        for a in ABSENT:
            d0 = int((pd.Timestamp(a).value // 60_000_000_000) - BASE)
            tch = (t0m <= d0 + 1439) & (t0m + L.KW - 1 >= d0)
            log(f"[YT2BUILD] {ds} G8-absent day {a}: events whose window touches it: search {int((tch & (side == 0)).sum()):,} (ok {int((tch & (side == 0) & (st == L.OK)).sum()):,}), vault {int((tch & (side == 1)).sum()):,} (ok {int((tch & (side == 1) & (st == L.OK)).sum()):,})")
        tm = E["split"].to_numpy() == 1
        first_test[ds] = int(t0m[tm].min())
        n_test, n_cap, n_flag = int(tm.sum()), int((tm & (st == L.NO_EXIT_CAP)).sum()), int((tm & R["gap_flag"]).sum())
        ne = int((tm & (st != L.NO_ENTRY)).sum())
        log(f"[YT2BUILD] {ds} HARD STOP CHECK (split = test, {n_test:,} events): cap drops {n_cap:,} = {100 * n_cap / n_test:.3f}% of all (limit 1%; {100 * n_cap / ne:.3f}% of the {ne:,} with entry mids); "
            f"per-leg gap_flag {n_flag:,} = {100 * n_flag / n_test:.3f}% of all (limit 10%; {100 * n_flag / ne:.3f}% of with-entry); union flag (sensitivity) {int((tm & R['gap_flag_union']).sum()):,} = {100 * int((tm & R['gap_flag_union']).sum()) / n_test:.3f}%")
        try:
            L.check_stops(n_test, n_cap, n_flag)
        except L.StopBuild as e:
            stop_rows.append((ds, str(e)))
        fp[ds] = fingerprint(R)
        log(f"[YT2BUILD] {ds}: availability fingerprint (sha256 of every stage-1 array) {fp[ds][:16]}")
        del E, R, d
        memstat(f"end of pass 1, {ds}")
    last3 = int(np.flatnonzero((SRC == 3).any(0))[-1])
    for ds in SETS:
        assert last3 < first_test[ds], f"{ds}: a synthetic mid at or after the first test event's t0 (last src 3 minute index {last3}, first test t0 index {first_test[ds]})"
        log(f"[YT2BUILD] {ds}: no synthetic (src 3) minute at or after the first split = test t0: last src 3 minute {pd.Timestamp((BASE + last3) * 60, unit='s')}, first test t0 {pd.Timestamp((BASE + first_test[ds]) * 60, unit='s')} (asserted; no synthetic mid exists in the test months or the vault)")
    if stop_rows:
        for ds, msg in stop_rows:
            log(f"[YT2BUILD] HARD STOP {ds}: {msg}")
        log("[YT2BUILD] NO LABEL BUILT FOR ANY SET. Numbers go to the planner.")
        sys.exit(2)
    log("[YT2BUILD] both hard stops passed in all three sets; y components are computed from here on (pass 2)")
    CS, CM, has = load_funding(coins)
    os.makedirs(OUT, exist_ok=True)
    # ---- PASS 2: per set, availability again (fingerprint equal), poison receipt, y components, receipts, files
    for ds in SETS:
        E = load_set(ds, cid, tcodes)
        R, _ = stage1(E, ML, SRC, quiet=True)
        assert fingerprint(R) == fp[ds], f"{ds}: the availability stage differs between pass 1 and pass 2"
        log(f"[YT2BUILD] {ds}: pass 2 availability stage reproduces pass 1 exactly (fingerprint {fp[ds][:16]}, asserted)")
        poison_receipt(E, ML, SRC, R)
        Y, status = stage2(E, R, ML, SRC, HS, CR, absent_minute, mom, med, CS, CM, has)
        d = dict(R)
        d["status"] = status
        for c_ in ("split", "side", "month_i", "tier", "label_gap"):
            d[c_] = E[c_].to_numpy()
        for k_ in ("hs_mode_n", "hs_n_shift", "hs_imputed", "funding_missing", "funding_hours_missing"):
            d[k_] = Y[k_]
        report(d, line2, "MISSING-DATA COUNTS of the cost stage (half-spread and funding; counts only, no y)", ds)
        side, sp = E["side"].to_numpy(), E["split"].to_numpy()
        log(f"[YT2BUILD] {ds} FINAL STATUS COUNTS: " + "; ".join(f"{p}: " + ", ".join(f"{STATUS_NAMES[k]} {int(((status == k) & m).sum()):,}" for k in (L.OK, L.NO_ENTRY, L.NO_EXIT, L.NO_EXIT_CAP, NO_SPREAD)) for p, m in (("search train", sp == 0), ("search test", sp == 1), ("vault", side == 1))))
        ns = np.flatnonzero(status == NO_SPREAD)
        if len(ns):
            ia_n, ib_n = E["ia"].to_numpy()[ns].astype(np.int64), E["ib"].to_numpy()[ns].astype(np.int64)
            mi = mom[E["t0m"].to_numpy()[ns]]
            cn = {i: c for c, i in cid.items()}
            cnt = {}
            for ci_ in (ia_n, ib_n):
                bad = np.isnan(med[ci_, mi])
                for c_, m_, sd_, tt_ in zip(ci_[bad], mi[bad], side[ns][bad], sp[ns][bad]):
                    k_ = (int(tt_), cn[int(c_)], int(m_))
                    cnt[k_] = cnt.get(k_, 0) + 1
            for sd_, nm_ in ((0, "search train"), (1, "search test"), (2, "vault")):
                rows = sorted(((c, m, n) for (s_, c, m), n in cnt.items() if s_ == sd_), key=lambda r: (r[1], r[0]))
                log(f"[YT2BUILD] {ds} NO_SPREAD CAUSE {nm_}: {sum(n for _, _, n in rows):,} coin-leg hits in {len(rows)} coin-months (a leg whose coin has no usable G8 half-spread row anywhere in the calendar month of the event): " + "; ".join(f"{c} m{m}: {n}" for c, m, n in rows[:40]))
        out = pd.DataFrame({"event_id": E["event_id"].to_numpy(), "build_event_id": E["build_event_id"].to_numpy(), "side": side, "split": np.array(["train", "test", "vault"])[sp], "label_gap": E["label_gap"].to_numpy(),
                            "abs_z": E["abs_z"].to_numpy(), "t0": E["t0"].to_numpy(), "month": np.array([month_name(i) for i in range(int(E["month_i"].max()) + 1)])[E["month_i"].to_numpy()], "tier": np.array(TIERS)[E["tier"].to_numpy()], "status": status})
        for k_ in ("trigger_k", "exit_k", "exit_reason", "src_in_a", "src_in_b", "src_out_a", "src_out_b", "max_gap_len_leg", "gap_flag", "max_gap_len_union", "gap_flag_union", "n_filled", "z0_mid"):
            out[k_] = R[k_]
        out["wa"], out["wb"] = geometry(E)[3:]
        for k_, v in Y.items():
            out[k_] = v
        yv = out["y_taker"].to_numpy()
        out["y_win"] = np.where((status == L.OK) & np.isfinite(yv), (yv > 0).astype(np.float32), np.nan).astype(np.float32)
        ok_ = (status == L.OK) & ~np.isnan(out["y_taker"].to_numpy())
        y2 = identity(out)
        idn = np.abs(y2[ok_] - out["y_taker"].to_numpy()[ok_])
        log(f"[YT2BUILD] {ds} RECEIPT identity: the stored components reproduce the label on {int(ok_.sum()):,} ok events: max abs diff {np.nanmax(idn):.2e} bp (values are not printed); entry fee = 4.5 bp on all: "
            f"{bool(np.allclose(out['fee_in_bp'].to_numpy()[ok_], 4.5))}; wa + wb = 1 on all: {bool(np.allclose(out['wa'] + out['wb'], 1.0))}; ok events with a NaN label: {int(((status == L.OK) & np.isnan(yv)).sum())}")
        assert np.nanmax(idn) < 1e-9
        os.makedirs(f"{OUT}/{ds}", exist_ok=True)
        for sd, nm in ((0, "ytaker_search.parquet"), (1, "ytaker_vault.parquet")):
            o = out[out["side"] == sd].reset_index(drop=True)
            for c in o.columns:
                if o[c].dtype == np.float64 and c not in ("gross_bp", "y_taker", "funding_bp"):
                    o[c] = o[c].astype(np.float32)
            fn = f"{OUT}/{ds}/{nm}"
            o.to_parquet(fn, index=False)
            log(f"[YT2BUILD] {ds} wrote {os.path.relpath(fn, MODEL)}: {len(o):,} rows, {os.path.getsize(fn) / 1e6:.0f} MB, sha256 {sha(fn)}")
            r = pd.read_parquet(fn)
            rk = (r["status"] == L.OK).to_numpy() & r["y_taker"].notna().to_numpy()
            dd = np.abs(identity(r)[rk] - r["y_taker"].to_numpy()[rk])
            log(f"[YT2BUILD] {ds} RECEIPT identity on the WRITTEN file {nm} (read back, float32 component columns): ok events {int(rk.sum()):,}, max abs diff {np.nanmax(dd) if rk.any() else 0.0:.2e} bp (tolerance 1e-3; values not printed)")
            assert (not rk.any()) or np.nanmax(dd) < 1e-3
            del r, o
        del E, R, Y, d, out
        memstat(f"end of pass 2, {ds}")
    assert "vault_loader" not in sys.modules and "harness" not in sys.modules, "a v1 module was imported"
    log(f"[YT2BUILD] vault_loader and the v1 harness were not imported (asserted). No label value or return was printed by this script. total {time.time() - T0:.0f}s")
    memstat("end")


if __name__ == "__main__":
    main()
