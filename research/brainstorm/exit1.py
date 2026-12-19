"""EXIT1: exit pricing and holding costs, and their first test (design research/brainstorm/EXIT1_DESIGN.md; user 2026-12-19).

    python3 -I research/brainstorm/exit1.py selftest
    python3 -I research/brainstorm/exit1.py run <r2_labels_dir> <train_labels_dir> <coins26.txt> <train labels26.log> <r2 labels26.log> <out_dir> [PAR]

Extends fill1.py (same directory): the book choice, the 10 s stale guard at entry, the no-fill reasons and the 4.5 bp taker fee.
ENGINE trade(coin, side, t_entry, t_exit, usd), side long / short:
  ENTRY at target t_entry + 1 s: FILL1 choose() (smallest receive time >= target over hour files h-1, h, h+1; "no book" past 10 s), then
    "empty side" (either side empty: no mid), "crossed", "depth" (the side we take holds less than usd). Long buys the asks, short sells
    the bids. Any of these: the trade is SKIPPED (a row with the reason). qty = usd / entry average price.
  EXIT at target t_exit + 1 s, the opposite side for qty coins (walk by quantity): the first snapshot with receive time in
    [target, target + 60 s], in receive-time order, that is not empty-sided, not crossed and deep enough. Lateness = its receive time -
    target. The 10 s guard does not apply to exits. None within 60 s: EXIT STUCK (a row with the reason of the last snapshot tried, or
    "no book" when there was none).
  COSTS (USD, also bp of usd): long entry slip = qty (entry avg - entry mid), exit slip = qty (exit mid - exit avg); short the mirror.
    Fees = 4.5e-4 x (qty x entry avg + qty x exit avg). Trading cost = entry slip + exit slip + fees. Price move (long qty (exit mid -
    entry mid), short the mirror) is stored in the rows and never printed.
  FUNDING: hourly settled rates from the public info API fundingHistory (paged, <= 500 rows a call). Row hour H = time rounded to the
    nearest hour; asserted at most one row per coin-hour and |time - H| < 5 min (largest printed). fundingRate is the hourly rate as paid.
    Hours of a trade: H with entry fill time < H < exit fill time (fill time = receive time of the snapshot used). px_H = mid of the
    first snapshot in [H, H + 10 s], else the last mid before H (over hour files H-1 and H; the fallback count is printed), else blank.
    Long pays qty x px_H x rate_H (funding_usd = -qty px rate), short receives it. Any hour with no rate or no px_H: funding blank (listed).
FIRST TEST: the FILL1 moments (fill1.moments(): 850 BURST, 5,000 ORDINARY, seed 20261218), t_entry = m + 60 s, $100, long and short,
  holds 5 min / 1 h / 6 h / 24 h, t_exit = t_entry + hold. Rows = moments x 2 x 4 (skipped and stuck included), asserted.
REPORT (stdout): per group x side x hold: trades, skipped by reason, exits late (lateness > 10 s) with median / largest lateness, stuck,
  median / p90 of entry slip, exit slip, fees, trading cost (bp of $100), funding bp (median, p10, p90, share paying), hours crossed
  (median). Per coin at 1 h and 24 h long: trades, median trading cost, median funding bp. Funding pull coverage per coin.
RECEIPTS: selftest (walk_qty exact and short; exit retry crossed-then-good; stuck after 60 s; funding hour boundary; sign; missing rate
  -> blank); every exit re-walked by a plain loop (largest relative difference printed, stops above 1e-12); the row count assert.
Writes <out_dir>/exit1_rows.parquet and <out_dir>/funding_hist.parquet.
"""
import json, os, sys, tempfile, time, urllib.request
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill1  # noqa: E402

HOLDS = {"5m": 300, "1h": 3600, "6h": 21600, "24h": 86400}
SIDES = ("long", "short")
USD, DELAY_S, EXIT_MAX_S = 100.0, 1.0, 60.0
FEE = fill1.FEE_BP / 1e4
HNS = 3_600_000_000_000
F0, F1 = pd.Timestamp("2026-10-14 00:00", tz="UTC"), pd.Timestamp("2026-12-04 02:00", tz="UTC")
API = "https://api.hyperliquid.xyz/info"


def arr(side_levels):
    return np.array([float(x["px"]) for x in side_levels]), np.array([float(x["sz"]) for x in side_levels])


def walk_qty(px, sz, qty):
    """Average price for qty coins over levels (best first); None when the levels hold less."""
    if len(px) == 0:
        return None
    cum = np.cumsum(sz)
    if cum[-1] < qty:
        return None
    k = int(np.searchsorted(cum, qty))
    prev = cum[k - 1] if k > 0 else 0.0
    return float(((px[:k] * sz[:k]).sum() + (qty - prev) * px[k]) / qty)


def walk_qty_slow(px, sz, qty):
    left, cost = qty, 0.0
    for p, s in zip(px, sz):
        take = min(left, s)
        cost += take * p
        left -= take
        if left <= 1e-12 * qty:
            return cost / qty
    return None


def book(levels):
    """(reason, bids (px, sz), asks (px, sz), mid, spread_bp); reason None when both sides exist and are not crossed."""
    bids, asks = levels
    if not bids or not asks:
        return "empty side", None, None, np.nan, np.nan
    b, a = arr(bids), arr(asks)
    if not b[0][0] < a[0][0]:
        return "crossed", None, None, np.nan, np.nan
    mid = 0.5 * (b[0][0] + a[0][0])
    return None, b, a, mid, (a[0][0] - b[0][0]) / mid * 1e4


def entry_fill(levels, side, usd):
    """(reason, mid, spread_bp, avg). Long buys the asks for usd, short sells the bids."""
    why, b, a, mid, spr = book(levels)
    if why:
        return why, mid, spr, None
    px, sz = a if side == "long" else b
    avg = fill1.walk(px, sz, usd)
    return ("depth" if avg is None else None), mid, spr, avg


def exit_fill(levels, side, qty):
    """(reason, mid, spread_bp, avg, px, sz). Long sells qty into the bids, short buys qty from the asks."""
    why, b, a, mid, spr = book(levels)
    if why:
        return why, mid, spr, None, None, None
    px, sz = b if side == "long" else a
    avg = walk_qty(px, sz, qty)
    return ("depth" if avg is None else None), mid, spr, avg, px, sz


def exit_pick(recv, get_levels, tgt, side, qty):
    """First passing snapshot with receive time in [tgt, tgt + 60 s], in receive order.
    Returns (index or None, reason, mid, spread_bp, avg, px, sz)."""
    ok = np.flatnonzero((recv >= tgt) & (recv <= tgt + int(EXIT_MAX_S * 1e9)))
    last = "no book"
    for i in ok[np.argsort(recv[ok], kind="stable")]:
        why, mid, spr, avg, px, sz = exit_fill(get_levels(int(i)), side, qty)
        if why is None:
            return int(i), None, mid, spr, avg, px, sz
        last = why
    return None, last, np.nan, np.nan, None, None, None


def funding_hours(e_ns, x_ns):
    """Hour marks H (ns) with e_ns < H < x_ns."""
    h0 = e_ns // HNS + 1
    return [h * HNS for h in range(h0, (x_ns - 1) // HNS + 1) if e_ns < h * HNS < x_ns]


def funding_usd(side, qty, hours, rates, pxs):
    """Signed funding in USD (received positive); NaN when any hour lacks a rate or a price."""
    tot = 0.0
    for H in hours:
        r, p = rates.get(H), pxs.get(H)
        if r is None or p is None or not np.isfinite(p):
            return np.nan
        tot += -qty * p * r
    return tot if side == "long" else -tot


def pull_funding(coins):
    """Settled hourly funding per coin over [F0, F1]. Returns (DataFrame coin, time_ms, hour_ns, rate, premium; largest |time - H| s)."""
    rows = []
    for c in coins:
        start, end = int(F0.value // 1_000_000), int(F1.value // 1_000_000)
        while start < end:
            body = json.dumps({"type": "fundingHistory", "coin": c, "startTime": start, "endTime": end}).encode()
            for k in range(5):
                try:
                    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
                    got = json.loads(urllib.request.urlopen(req, timeout=30).read())
                    break
                except Exception as e:
                    print(f"[EX] funding {c} retry {k + 1}: {type(e).__name__}: {e}", flush=True)
                    time.sleep(2 * (k + 1))
            else:
                raise RuntimeError(f"funding pull failed for {c}")
            if not got:
                break
            rows += [(c, int(g["time"]), float(g["fundingRate"]), float(g["premium"])) for g in got]
            start = int(got[-1]["time"]) + 1
            time.sleep(0.3)
    F = pd.DataFrame(rows, columns=["coin", "time_ms", "rate", "premium"]).drop_duplicates(["coin", "time_ms"])
    F["hour_ns"] = ((F.time_ms * 1_000_000 + HNS // 2) // HNS) * HNS
    off = (F.time_ms * 1_000_000 - F.hour_ns).abs().max() / 1e9 if len(F) else 0.0
    assert not F.duplicated(["coin", "hour_ns"]).any(), "more than one funding row in a coin-hour"
    assert off < 300, f"funding time {off} s from its hour"
    return F, off


def selftest():
    lv = lambda ps: [{"px": str(p), "sz": str(s), "n": 1} for p, s in ps]
    # walk_qty: bids 10 x 5, 9 x 10; sell 8 -> (50 + 27) / 8 = 9.625; 16 is short of depth
    px, sz = np.array([10., 9.]), np.array([5., 10.])
    assert abs(walk_qty(px, sz, 8.0) - 9.625) < 1e-12 and abs(walk_qty_slow(px, sz, 8.0) - 9.625) < 1e-12
    assert walk_qty(px, sz, 16.0) is None and walk_qty_slow(px, sz, 16.0) is None
    assert abs(walk_qty(px, sz, 15.0) - (50 + 90) / 15) < 1e-12
    # exit retry: snapshot 0 crossed, 1 good (bids 10 x 5, 9 x 10), 2 good but later; long sells 8 -> picks 1
    L = [(lv([(10, 1)]), lv([(9, 1)])), (lv([(10, 5), (9, 10)]), lv([(11, 5)])), (lv([(12, 50)]), lv([(13, 5)]))]
    recv = np.array([1_000_000_000, 2_000_000_000, 3_000_000_000], np.int64)
    r = exit_pick(recv, lambda i: L[i], 1_000_000_000, "long", 8.0)
    assert r[0] == 1 and r[1] is None and abs(r[4] - 9.625) < 1e-12 and abs(r[2] - 10.5) < 1e-12, r
    # stuck: the only good snapshot is 61 s after the target
    recv2 = np.array([1_000_000_000, 62_000_000_000], np.int64)
    r = exit_pick(recv2, lambda i: [L[0], L[1]][i], 1_000_000_000, "long", 8.0)
    assert r[0] is None and r[1] == "crossed", r
    assert exit_pick(np.array([], np.int64), lambda i: None, 0, "long", 1.0)[1] == "no book"
    # entry: long buys asks, short sells bids; depth on the taken side only
    assert entry_fill((lv([(9, 1)]), lv([(10, 100)])), "long", 50.0)[0] is None
    assert entry_fill((lv([(9, 1)]), lv([(10, 100)])), "short", 50.0)[0] == "depth"
    # funding hours: strict on both ends
    assert funding_hours(HNS, 3 * HNS) == [2 * HNS]
    assert funding_hours(HNS - 1, 3 * HNS + 1) == [HNS, 2 * HNS, 3 * HNS]
    assert funding_hours(HNS + 5, HNS + 10) == []
    # sign: rate +0.0001, qty 2, px 50 -> long pays 0.01, short receives 0.01; a missing rate -> blank
    R, P = {HNS: 1e-4}, {HNS: 50.0}
    assert abs(funding_usd("long", 2.0, [HNS], R, P) + 0.01) < 1e-15 and abs(funding_usd("short", 2.0, [HNS], R, P) - 0.01) < 1e-15
    assert np.isnan(funding_usd("long", 2.0, [HNS, 2 * HNS], R, {HNS: 50.0, 2 * HNS: 50.0}))
    assert funding_usd("long", 2.0, [], R, P) == 0.0
    print("[EX] selftest PASS: walk_qty, exit retry, stuck, entry side depth, funding hours, sign, missing rate", flush=True)


class Hours:
    """Per-coin cache of hour files (receive ns, lines) h-1 .. h+1 around each target; targets must arrive in time order."""

    def __init__(self, coin):
        import boto3
        self.s3 = boto3.client("s3", region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-2"))
        self.coin, self.tmp, self.cache, self.n, self.missing = coin, tempfile.mkdtemp(), {}, 0, 0

    def window(self, t_ns):
        h = t_ns // HNS
        for hh in (h - 1, h, h + 1):
            if hh not in self.cache:
                rec, lines, gp, _ = fill1.load_file(self.s3, self.coin, hh, self.tmp)
                self.cache[hh] = (rec, lines)
                self.n += 1
                self.missing += gp is None
        for old in [k for k in self.cache if k < h - 1]:
            del self.cache[old]
        hs = (h - 1, h, h + 1)
        rec = np.concatenate([self.cache[k][0] for k in hs])
        lines = [ln for k in hs for ln in self.cache[k][1]]
        return rec, lines


def run_coin(args):
    import orjson
    coin, M, rates = args
    H = Hours(coin)
    lv = lambda lines, i: orjson.loads(lines[i])["raw"]["data"]["levels"]
    M = M.reset_index(drop=True)
    ev = []
    for k, r in M.iterrows():
        te = int(r.t_dec_ns)
        ev.append((te + int(DELAY_S * 1e9), 0, k, None, None, None))
        for hn, hs in HOLDS.items():
            for sd in SIDES:
                ev.append((te + hs * 1_000_000_000 + int(DELAY_S * 1e9), 1, k, hn, sd, None))
    hmin = (int(M.t_dec_ns.min()) // HNS + 1) * HNS
    hmax = ((int(M.t_dec_ns.max()) + 86400 * 1_000_000_000 + int((DELAY_S + EXIT_MAX_S) * 1e9)) // HNS) * HNS
    early = int((EXIT_MAX_S + DELAY_S + 1) * 1e9)       # px_H is processed before any exit whose 60 s retry could reach H
    for Hh in range(hmin, hmax + 1, HNS):
        ev.append((Hh - early, 2, None, None, None, Hh))
    ev.sort(key=lambda e: (e[0], e[1]))
    entry, pxs, fb, rows, slowmax = {}, {}, 0, [], 0.0
    for tgt, kind, k, hn, sd, hmark in ev:
        if kind == 2:                                                   # hour mark: px_H, looked up at H itself
            tgt = hmark
        rec, lines = H.window(tgt)
        if kind == 2:
            ok = np.flatnonzero((rec >= tgt) & (rec <= tgt + int(fill1.STALE_S * 1e9)))
            got = None
            for i in ok[np.argsort(rec[ok], kind="stable")]:
                why, _, _, mid, _ = book(lv(lines, int(i)))
                if why is None:
                    got = mid; break
            if got is None:
                before = np.flatnonzero(rec < tgt)
                for i in before[np.argsort(-rec[before], kind="stable")]:
                    why, _, _, mid, _ = book(lv(lines, int(i)))
                    if why is None:
                        got = mid; fb += 1; break
            if got is not None:
                pxs[tgt] = got
            continue
        r = M.loc[k]
        base = dict(coin=coin, group=r.group, m=r.m, calm=r.calm)
        if kind == 0:                                                   # entry, both sides
            i, why = fill1.choose(rec, tgt)
            if i is None:
                entry[k] = {sd: (why,) for sd in SIDES}
                continue
            levels = lv(lines, i)
            entry[k] = {}
            for s in SIDES:
                w, mid, spr, avg = entry_fill(levels, s, USD)
                entry[k][s] = (w,) if w else (None, int(rec[i]), mid, spr, avg)
            continue
        e = entry[k][sd]
        row = dict(base, side=sd, hold=hn)
        if e[0] is not None:
            rows.append(dict(row, status="skipped", reason=e[0])); continue
        _, e_ns, emid, espr, eavg = e
        qty = USD / eavg
        i, why, xmid, xspr, xavg, px, sz = exit_pick(rec, lambda j: lv(lines, j), tgt, sd, qty)
        if i is None:
            rows.append(dict(row, status="stuck", reason=why, exit_target_ns=tgt)); continue
        slowmax = max(slowmax, abs(walk_qty_slow(px, sz, qty) / xavg - 1))
        x_ns = int(rec[i])
        sg = 1.0 if sd == "long" else -1.0
        hrs = funding_hours(e_ns, x_ns)
        fund = funding_usd(sd, qty, hrs, rates, pxs)
        es, xs = sg * qty * (eavg - emid), sg * qty * (xmid - xavg)
        fees = FEE * (qty * eavg + qty * xavg)
        rows.append(dict(row, status="done", reason="", entry_ns=e_ns, exit_ns=x_ns, exit_target_ns=tgt, lateness_s=(x_ns - tgt) / 1e9,
                         qty=qty, entry_avg=eavg, entry_mid=emid, entry_spread_bp=espr, exit_avg=xavg, exit_mid=xmid,
                         exit_spread_bp=xspr, entry_slip_usd=es, exit_slip_usd=xs, fees_usd=fees, cost_usd=es + xs + fees,
                         move_usd=sg * qty * (xmid - emid), funding_usd=fund, hours=len(hrs),
                         no_rate_hours=sum(h not in rates for h in hrs), no_px_hours=sum(h not in pxs for h in hrs)))
    return coin, rows, H.n, H.missing, fb, slowmax


def q(x, p, f="{:.2f}"):
    x = pd.Series(x).dropna()
    return f.format(x.quantile(p)) if len(x) else "-"


def main():
    if sys.argv[1] == "selftest":
        fill1.selftest(); selftest(); return
    LD, TD, CF, LT, LN, OUT = sys.argv[2:8]
    PAR = int(sys.argv[8]) if len(sys.argv) > 8 else 8
    fill1.selftest(); selftest()
    os.makedirs(OUT, exist_ok=True)
    coins = [c.strip() for c in open(CF) if c.strip()]
    assert len(coins) == 26, len(coins)
    M = fill1.moments(LD, TD, coins, LT, LN)
    print(f"[EX] moments: BURST {int((M.group == 'BURST').sum()):,}; ORDINARY {int((M.group == 'ORDINARY').sum()):,}", flush=True)
    F, off = pull_funding(coins)
    F.to_parquet(os.path.join(OUT, "funding_hist.parquet"), index=False)
    allh = set(range(int(F0.value), int(F1.value) + 1, HNS))
    print(f"[EX] funding pull {F0} .. {F1}: rows {len(F):,}; largest |time - hour| {off:.3f} s; hours in range {len(allh):,}", flush=True)
    for c in coins:
        have = set(F.hour_ns[F.coin == c])
        miss = sorted(allh - have)
        print(f"[EX] FUNDING {c}: hours {len(have & allh):,} of {len(allh):,}; missing {len(miss)} "
              f"{[str(pd.Timestamp(x, tz='UTC')) for x in miss[:10]]}{' ...' if len(miss) > 10 else ''}", flush=True)
    R = {c: dict(zip(F.hour_ns[F.coin == c].astype(np.int64), F.rate[F.coin == c])) for c in coins}
    from multiprocessing import Pool
    t0 = time.time()
    rows, nf, nm, nfb, smax = [], 0, 0, 0, 0.0
    with Pool(PAR) as P:
        for coin, rr, n, miss, fb, sm in P.imap_unordered(run_coin, [(c, M[M.coin == c], R[c]) for c in coins]):
            rows += rr; nf += n; nm += miss; nfb += fb; smax = max(smax, sm)
            print(f"[EX] {coin}: hour files {n} (missing {miss}); px_H fallbacks {fb}; rows {len(rr):,} [{time.time() - t0:.0f}s]", flush=True)
    D = pd.DataFrame(rows)
    assert len(D) == len(M) * len(SIDES) * len(HOLDS), (len(D), len(M))
    assert smax <= 1e-12, f"slow exit walk differs: {smax}"
    D.to_parquet(os.path.join(OUT, "exit1_rows.parquet"), index=False)
    print(f"[EX] rows {len(D):,} = moments {len(M):,} x 2 sides x 4 holds; hour files {nf:,} (missing {nm:,}); px_H fallbacks {nfb:,}; "
          f"slow exit walk largest relative difference {smax:.2e}", flush=True)
    d = D[D.status == "done"]
    nb = d[d.funding_usd.isna()]
    print(f"[EX] funding blank on {len(nb):,} done trades (no rate hours {int(nb.no_rate_hours.sum()):,}, no px hours {int(nb.no_px_hours.sum()):,}); "
          f"examples {[(r.coin, str(r.m), r.hold, r.side) for r in nb.head(10).itertuples()]}", flush=True)
    st = D[D.status == "stuck"]
    print(f"[EX] stuck {len(st):,}: {[(r.coin, str(pd.Timestamp(r.exit_target_ns, tz='UTC')), r.reason) for r in st.head(20).itertuples()]}"
          f"{' ...' if len(st) > 20 else ''}", flush=True)
    bp = lambda x: x / USD * 1e4
    print("[EX] TABLE group | side | hold | trades | skipped no book/empty/crossed/depth | done | late >10 s | lateness med/max s | stuck | "
          "entry slip med/p90 | exit slip med/p90 | fees med | trading cost med/p90 | funding med/p10/p90 | share paying | hours med (bp of $100)")
    for g in ("BURST", "ORDINARY"):
        for sd in SIDES:
            for hn in HOLDS:
                x = D[(D.group == g) & (D.side == sd) & (D.hold == hn)]
                k = x[x.status == "done"]
                sk = x[x.status == "skipped"].reason.value_counts()
                fu = bp(k.funding_usd).dropna()
                print(f"[EX] TABLE {g} | {sd} | {hn} | {len(x):,} | " + "/".join(str(int(sk.get(z, 0))) for z in ("no book", "empty side", "crossed", "depth"))
                      + f" | {len(k):,} | {int((k.lateness_s > fill1.STALE_S).sum()):,} | {q(k.lateness_s, .5)}/{q(k.lateness_s, 1)} | "
                        f"{int((x.status == 'stuck').sum())} | {q(bp(k.entry_slip_usd), .5)}/{q(bp(k.entry_slip_usd), .9)} | "
                        f"{q(bp(k.exit_slip_usd), .5)}/{q(bp(k.exit_slip_usd), .9)} | {q(bp(k.fees_usd), .5)} | "
                        f"{q(bp(k.cost_usd), .5)}/{q(bp(k.cost_usd), .9)} | {q(fu, .5, '{:.3f}')}/{q(fu, .1, '{:.3f}')}/{q(fu, .9, '{:.3f}')} | "
                        f"{(fu < 0).mean() if len(fu) else float('nan'):.2f} | {q(k.hours, .5, '{:.0f}')}", flush=True)
    print("[EX] COIN coin | group | hold | trades done | trading cost med | funding med (long, bp of $100)")
    for c in coins:
        for g in ("BURST", "ORDINARY"):
            for hn in ("1h", "24h"):
                k = D[(D.coin == c) & (D.group == g) & (D.hold == hn) & (D.side == "long") & (D.status == "done")]
                print(f"[EX] COIN {c} | {g} | {hn} | {len(k):,} | {q(bp(k.cost_usd), .5)} | {q(bp(k.funding_usd), .5, '{:.3f}')}", flush=True)
    print("[EX] DONE", flush=True)


if __name__ == "__main__":
    main()
