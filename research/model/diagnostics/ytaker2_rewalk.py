"""HL-YTAKER2 independent re-walk: the check against a bad array. Rebuilds y_taker for 1,000 seeded ok SEARCH events per set with SCALAR lookups straight from the day tables, and compares with the written file.
INDEPENDENT: imports neither s2_target_lib nor ytaker2_build (asserted on sys.modules; the imported top-level modules are printed). No shared code, no matrices, no vectorised window scan: per event, a python loop over the minutes.
Reads: <out>/<set>/ytaker_search.parquet (never a vault file: every path is asserted not to contain 'vault'; the vault file is never opened), <work>/sets/<set>/events.parquet (event_id, entry_time, z, beta, alpha, mu, sigma),
       <work>/fill1_mids, <work>/mids_ext (coin, minute, mid, src), <work>/g8_slim (coin, minute, spread_bp, crossed), <work>/fundinghist/<coin>.parquet (time, fundingRate).
Rules re-stated here from ytaker2_rules.md / s2_target_rules.md sections 2-7 (not imported):
  t0 = entry_time + 30 min. Path index k = the stamp t0 + k minutes. s = +1 if z >= 0 else -1. wa = 1/(1+|beta|), wb = 1 - wa. dir_a = -1 if z >= 0 else +1; dir_b = (+1 if z >= 0 else -1) x (+1 if beta >= 0 else -1).
  PATH mid = mid with src 1, 2 or 3; REAL mid = src 1 or 2. Forward-filled path: the latest path mid at k' <= k with k - k' <= 5. P[k] = s (ln A - beta ln B - alpha - mu) / sigma on the filled path.
  Trigger = first k in 1..600 with P[k] <= 0, else 600. Exit stamp = first k in [trig, trig + 60] where both legs have a REAL mid. Entry price = REAL mids at k = 0.
  gross_bp = 1e4 (wa dir_a ra + wb dir_b rb), r = exit mid / entry mid - 1. wxa = wa (1 + ra), wxb = wb (1 + rb). fee_in = 4.5 (wa + wb), fee_out = 4.5 (wxa + wxb).
  half-spread of a leg-stamp = G8 spread_bp / 2 (stored as float32 in the build's table, so cast to float32 here too): own minute if the row exists, is not crossed and has a finite spread >= 0; else the minute before; else the minute after;
  else the coin's median over the same calendar month of the usable half-spreads (float32 median); else the event is no_spread (not tested here: ok events only). hs_in = wa hsa + wb hsb at k = 0; hs_out = wxa hsa + wxb hsb at k_x.
  funding_bp = 1e4 x sum over legs and hour boundaries H with floor_hour(t0) < H <= floor_hour of the exit stamp (hour of the stamp itself counts: H <= exit stamp) of (- dir x fundingRate(H) x entry leg weight); an hour missing in the coin's file pays 0; a coin with no file pays 0.
  y_taker = gross - fee_in - fee_out - hs_in - hs_out + funding.
Compared: status (ok), trigger_k, exit_k exactly; y_taker to 1e-9 bp. Any miss stops the script with a non-zero exit. Prints counts, the max abs differences and the module list; never prints a y value.
Usage: python ytaker2_rewalk.py [--work DIR] [--out DIR] [--n 1000] > ytaker2_rewalk.log
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

SETS = ["v2", "v2_b7d", "v2_b14d"]
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
ARGS = {a: sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a in ("--work", "--out", "--n")}
WORK = os.path.abspath(ARGS.get("--work", f"{MODEL}/logs/ytaker2/in"))
OUT = os.path.abspath(ARGS.get("--out", f"{MODEL}/logs/ytaker2/out"))
N = int(ARGS.get("--n", 1000))
TOL = 1e-9


def log(m):
    print(m, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


class Day:
    """lazy day tables: for a coin and an epoch minute, the (mid, src) cells and the G8 (spread_bp, crossed) cell. Only the coins asked for are kept."""

    def __init__(self, coins):
        self.coins = set(coins)
        self.files = {}
        for sub in ("fill1_mids", "mids_ext", "g8_slim"):
            self.files[sub] = {f[:8]: f"{WORK}/{sub}/{f}" for f in os.listdir(f"{WORK}/{sub}") if f.endswith(".parquet")}
        self.cache = {}

    @staticmethod
    def dstr(minute):
        return pd.Timestamp(int(minute) * 60, unit="s").strftime("%Y%m%d")

    def table(self, sub, ds):
        k = (sub, ds)
        if k not in self.cache:
            if ds not in self.files[sub]:
                self.cache[k] = {}
            else:
                d = pd.read_parquet(self.files[sub][ds])
                d = d[d["coin"].astype(str).isin(self.coins)]
                if sub == "g8_slim":
                    self.cache[k] = {(c, int(m)): (float(sp), int(cr)) for c, m, sp, cr in zip(d["coin"].astype(str), d["minute"], d["spread_bp"], d["crossed"])}
                else:
                    self.cache[k] = {(c, int(m)): (float(mid), int(sr)) for c, m, mid, sr in zip(d["coin"].astype(str), d["minute"], d["mid"], d["src"])}
            if len(self.cache) > 12:
                self.cache.pop(next(iter(self.cache)))
        return self.cache[k]

    def mid(self, coin, minute):
        ds = self.dstr(minute)
        a = self.table("fill1_mids", ds).get((coin, minute))
        b = self.table("mids_ext", ds).get((coin, minute))
        assert a is None or b is None, f"a (coin, minute) is in both mid tables: {coin} {minute}"
        c = a if a is not None else b
        if c is None or not (c[0] > 0 and math.isfinite(c[0])):
            return None
        return c

    def g8(self, coin, minute):
        return self.table("g8_slim", self.dstr(minute)).get((coin, minute))


def half_spread(D, coin, q, month_cache):
    def usable(m):
        r = D.g8(coin, m)
        if r is None:
            return None
        sp, cr = r
        if cr == 1 or not math.isfinite(sp) or sp < 0:
            return None
        return float(np.float32(sp / 2))
    for m in (q, q - 1, q + 1):
        v = usable(m)
        if v is not None:
            return v, ("own", "shift", "shift")[(q, q - 1, q + 1).index(m)]
    ts = pd.Timestamp(int(q) * 60, unit="s")
    key = (coin, ts.year, ts.month)
    if key not in month_cache:
        first = int(pd.Timestamp(ts.year, ts.month, 1).value // 60_000_000_000)
        nxt = pd.Timestamp(ts.year + (ts.month == 12), ts.month % 12 + 1, 1)
        last = int(nxt.value // 60_000_000_000)
        vals = []
        for dm in range(first // 1440, (last + 1439) // 1440):
            for mm in range(max(first, dm * 1440), min(last, dm * 1440 + 1440)):
                v = usable(mm)
                if v is not None:
                    vals.append(v)
        month_cache[key] = float(np.median(np.array(vals, np.float32))) if vals else None
    v = month_cache[key]
    return (v, "median") if v is not None else (None, "none")


def funding_file(coin, cache):
    if coin not in cache:
        f = f"{WORK}/fundinghist/{coin}.parquet"
        if not os.path.exists(f):
            cache[coin] = None
        else:
            d = pd.read_parquet(f, columns=["time", "fundingRate"])
            d["time"] = pd.to_datetime(d["time"], utc=True).dt.tz_localize(None).dt.floor("h")
            d = d.drop_duplicates("time")
            cache[coin] = {int(t // 3_600_000_000_000): float(r) for t, r in zip(d["time"].to_numpy().astype("datetime64[ns]").astype(np.int64), d["fundingRate"])}
    return cache[coin]


def walk(D, ev, row, fcache, mcache):
    z, beta, alpha, mu, sigma = (float(ev[c]) for c in ("z", "beta", "alpha", "mu", "sigma"))
    q0 = int(pd.Timestamp(ev["entry_time"]).value // 60_000_000_000) + 30
    ca, cb = row["ticker_a"], row["ticker_b"]
    s = 1.0 if z >= 0 else -1.0
    wa = 1.0 / (1.0 + abs(beta))
    wb = 1.0 - wa
    dir_a = -1.0 if z >= 0 else 1.0
    dir_b = (1.0 if z >= 0 else -1.0) * (1.0 if beta >= 0 else -1.0)
    # path and real mids on k = 0 .. 660 (read once, the windows are small)
    pa, pb, ra_, rb_ = {}, {}, {}, {}
    for k in range(0, 661):
        for coin, pd_, rd in ((ca, pa, ra_), (cb, pb, rb_)):
            r = D.mid(coin, q0 + k)
            if r is not None:
                pd_[k] = r[0]
                if r[1] in (1, 2):
                    rd[k] = r[0]
    la = lb = None
    la_k = lb_k = None
    trig = 600
    hit = False
    p_last = None
    for k in range(0, 601):
        if k in pa:
            la, la_k = math.log(pa[k]), k
        if k in pb:
            lb, lb_k = math.log(pb[k]), k
        if k == 0:
            continue
        if la_k is not None and lb_k is not None and k - la_k <= 5 and k - lb_k <= 5:
            P = s * ((la - beta * lb - alpha - mu) / sigma)
            p_last = P
            if P <= 0:
                trig, hit = k, True
                break
        else:
            p_last = None
    kx = None
    for k in range(trig, trig + 61):
        if k in ra_ and k in rb_:
            kx = k
            break
    if 0 not in ra_ or 0 not in rb_ or kx is None:
        return dict(status="not_ok", trigger_k=trig, exit_k=-1, y=np.nan)
    a0, b0, ax, bx = ra_[0], rb_[0], ra_[kx], rb_[kx]
    rra, rrb = ax / a0 - 1.0, bx / b0 - 1.0
    gross = 1e4 * (wa * dir_a * rra + wb * dir_b * rrb)
    wxa, wxb = wa * (1.0 + rra), wb * (1.0 + rrb)
    fee_in, fee_out = 4.5 * (wa + wb), 4.5 * (wxa + wxb)
    hs = []
    for coin, q in ((ca, q0), (cb, q0), (ca, q0 + kx), (cb, q0 + kx)):
        v, mode = half_spread(D, coin, q, mcache)
        if v is None:
            return dict(status="no_spread", trigger_k=trig, exit_k=kx, y=np.nan)
        hs.append(v)
    hs_in, hs_out = wa * hs[0] + wb * hs[1], wxa * hs[2] + wxb * hs[3]
    fund = 0.0
    h1, h2 = q0 // 60 + 1, (q0 + kx) // 60
    for coin, w, d_ in ((ca, wa, dir_a), (cb, wb, dir_b)):
        fr = funding_file(coin, fcache)
        if fr is None:
            continue
        for H in range(h1, h2 + 1):
            if H in fr:
                fund += -d_ * fr[H] * w
    fund *= 1e4
    return dict(status="ok", trigger_k=trig, exit_k=kx, y=gross - fee_in - fee_out - hs_in - hs_out + fund)


def main():
    log(f"[YT2REWALK] script sha256 {sha(__file__)}; work {WORK}; out {OUT}; events per set {N}; tolerance {TOL:g} bp")
    for bad in ("s2_target_lib", "ytaker2_build", "vault_loader", "harness"):
        assert bad not in sys.modules, f"{bad} is imported"
    tops = sorted({m.split(".")[0] for m in sys.modules if not m.startswith("_")} & {"numpy", "pandas", "pyarrow", "math", "hashlib", "os", "sys"})
    log(f"[YT2REWALK] shares no code with the build: s2_target_lib, ytaker2_build, vault_loader, harness not in sys.modules (asserted); data libraries in use: {tops}")
    rng = np.random.default_rng(20261210)
    fcache, tot_bad = {}, 0
    for ds in SETS:
        p = f"{OUT}/{ds}/ytaker_search.parquet"
        assert "vault" not in p and "vault" not in f"{WORK}/sets/{ds}/events.parquet"
        W = pd.read_parquet(p, columns=["event_id", "status", "trigger_k", "exit_k", "y_taker", "split"])
        okm = ((W["status"] == 0) & W["y_taker"].notna()).to_numpy()
        pool = np.flatnonzero(okm)
        pick = np.sort(rng.choice(pool, size=min(N, len(pool)), replace=False))
        P = W.iloc[pick].reset_index(drop=True)
        ev = pd.read_parquet(f"{WORK}/sets/{ds}/events.parquet", columns=["event_id", "ticker_a", "ticker_b", "entry_time", "z", "beta", "alpha", "mu", "sigma"]).set_index("event_id")
        assert ev.index.is_unique
        ev = ev.loc[P["event_id"].to_numpy()]
        coins = set(ev["ticker_a"]) | set(ev["ticker_b"])
        have = [c for c in coins if os.path.exists(f"{WORK}/fundinghist/{c}.parquet")]
        assert len(have) > 0.9 * len(coins), f"{ds}: only {len(have)} of {len(coins)} coins of the sampled events have a fundinghist file: the funding input is missing or at the wrong path"
        log(f"[YT2REWALK] {ds}: {len(have)} of {len(coins)} coins of the sampled events have a fundinghist file")
        D = Day(coins)
        mcache = {}
        # order by t0 so the day cache is reused
        order = np.argsort(pd.to_datetime(ev["entry_time"]).to_numpy())
        diffs, bad = [], 0
        bad_ids = []
        for i in order:
            r = walk(D, ev.iloc[i], dict(ticker_a=ev.iloc[i]["ticker_a"], ticker_b=ev.iloc[i]["ticker_b"]), fcache, mcache)
            w = P.iloc[i]
            good = r["status"] == "ok" and r["trigger_k"] == int(w["trigger_k"]) and r["exit_k"] == int(w["exit_k"]) and abs(r["y"] - float(w["y_taker"])) < TOL
            if r["status"] == "ok":
                diffs.append(abs(r["y"] - float(w["y_taker"])))
            if not good:
                bad += 1
                bad_ids.append(int(w["event_id"]))
        tot_bad += bad
        log(f"[YT2REWALK] {ds}: {len(P):,} ok search events re-walked (train {int((P.split == 'train').sum())}, test {int((P.split == 'test').sum())}); status, trigger_k, exit_k equal and |y_taker difference| < {TOL:g} bp on {len(P) - bad:,}; "
            f"mismatches {bad}; max |difference| {max(diffs):.2e} bp over {len(diffs):,} compared (values not printed)" + (f"; first mismatching event_ids {bad_ids[:10]}" if bad else ""))
    assert tot_bad == 0, f"{tot_bad} events do not reproduce"
    log("[YT2REWALK] PASS: every re-walked event reproduces the written file. The vault file was never opened. DONE")


if __name__ == "__main__":
    main()
