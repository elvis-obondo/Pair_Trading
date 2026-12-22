"""XV2: OKX trade data pull, the OKX half of the cross-venue groundwork (user 2026-12-21: "pull OKX"). Data only, no analysis.

    python -I research/brainstorm/xv2.py run <hl_ticks_day_dir> <work_dir> <s3_prefix> [COIN,COIN,...]
  (optional coin list: run 2 was ended by a spot reclaim during kBONK; the top-up run XV2B passes kBONK,kFLOKI and a new prefix)
    python -I research/brainstorm/xv2.py selftest

SOURCE (public, no login, no key): instrument list GET https://www.okx.com/api/v5/public/instruments?instType=SWAP; file list
  GET /api/v5/public/market-data-history?module=1&instType=SWAP&instFamilyList=<FAM>&dateAggrType=daily&begin=<ms>&end=<ms>
  (the XV1 probe used a 1-day range; XV2 run 1 got HTTP 400 on every month-long range, so the run tries 31, 7 then 1 day on the
  first coin, logs each answer, and uses the first range size accepted; 20 failed calls in a row stop the run before any download (a call whose range ends before the coin's OKX
  listTime is logged but not counted);
  error bodies are logged; the XV1 probe showed it returns data[].details[].groupDetails[] with filename, sizeMB, url, dateTs);
  daily zips from static.okx.com/cdn/okex/traderecords/trades/daily/<YYYYMMDD>/<FAM>-SWAP-trades-<YYYY-MM-DD>.zip.
  CSV columns instrument_name, trade_id, side, price, size, created_time (ms), source.
COINS: the 26 HL coins; OKX family = <COIN>-USDT, with kBONK -> BONK-USDT and kFLOKI -> FLOKI-USDT (HL price = 1000 x OKX price).
  A coin with no live <FAM>-SWAP in the instrument list is logged "not listed" and skipped. Each listed coin's ctVal and ctValCcy are
  logged (size is in contracts; coin quantity = size x ctVal).
DAYS: OKX daily files are UTC+8 days: a file's dateTs is its UTC start (16:00 UTC the day before its name) and it covers
  [dateTs, dateTs + 24 h). Month M takes the files with M start - 1 day <= dateTs < next M start, then keeps only rows with
  M start <= time < next M start, so each month parquet is exact UTC [M start, next M start). The file that straddles a month
  boundary is fetched for both months (its raw zip is uploaded twice to the same key). Months 2025-12 .. 2026-10, as in XV1.
PASS 1 (sizing): every coin-month listing is fetched first; per coin, days listed and MB listed; the total GB is logged before any download.
  (Sizes count each boundary file in both months, so the listed total runs about one day per month high.)
PASS 2 (download): per coin-month, every listed day zip is fetched (one retry on a network error); a day that fails, does not open
  as a zip, or has 0 rows is logged and left out. Raw zips go to <s3_prefix>/okx/zip/<FAM>/<file>.zip; the month's rows go to
  <s3_prefix>/okx/parquet/<COIN>/<YYYY-MM>.parquet (time ms int64, px float64, size float64 contracts, taker_buy bool,
  trade_id int64, source int64), sorted by (time, trade_id). The time unit is checked as in XV1 (xv1.to_ms: > 1e14 read as us).
SAME-TOKEN CHECK (as in XV1): per coin and month, median |scale x OKX minute close / HL last on-book trade in that minute - 1| in bp;
  PASS < 50 bp, else FLAG (listed, not dropped).
LOG: INST lines; SIZE lines; FILE lines per coin-month (days ok / failed, MB, rows, first / last time, minutes compared, gap median and
  p90, check); TOTAL line (GB, rows, FLAG list).
"""
import io, json, os, sys, time, urllib.error, urllib.request, zipfile
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xv1 import COINS, MONTHS, GAP_BP, fetch, to_ms, minute_close, gap_bp, hl_minutes_all, s3put   # noqa: E402

API = "https://www.okx.com/api/v5"
log = lambda s: print(f"[XV2] {s}", flush=True)


def fam(c):
    return (c[1:] if c.startswith("k") else c) + "-USDT"


def scale(c):
    return 1000.0 if c.startswith("k") else 1.0


def month_ms(M):
    a = pd.Timestamp(M + "-01")
    return a.value // 10**6, (a + pd.offsets.MonthBegin(1)).value // 10**6


def list_files(js):
    """[(dateTs ms, filename, sizeMB, url)] from a market-data-history response body."""
    J = json.loads(js)
    out = []
    for d in J.get("data", []):
        for g in d.get("details", []):
            for x in g.get("groupDetails", []):
                if "url" in x:
                    out.append((int(x["dateTs"]), x["filename"], float(x.get("sizeMB", "nan")), x["url"]))
    return sorted(set(out))


def parse_day(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z, z.open(z.namelist()[0]) as f:
        D = pd.read_csv(f, header=0, usecols=["trade_id", "side", "price", "size", "created_time", "source"],
                        dtype={"trade_id": "int64", "side": "str", "price": "float64", "size": "float64", "created_time": "int64",
                               "source": "int64"})
    return pd.DataFrame({"time": D.created_time.to_numpy(), "px": D.price.to_numpy(), "size": D["size"].to_numpy(),
                         "taker_buy": (D.side.str.lower() == "buy").to_numpy(), "trade_id": D.trade_id.to_numpy(),
                         "source": D.source.to_numpy()})


CHUNKS = (31, 7, 1)


def fetch_body(url, timeout=60):
    """Like xv1.fetch but keeps the error body (OKX explains a 400 in it); one retry on a network error."""
    for _ in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except Exception as e:
            st, b = -1, str(e).encode()
    return st, b


def list_call(url):
    st, b = fetch_body(url, 60)
    if st == 429:                                                 # rate limit: one retry after 2 s
        time.sleep(2); st, b = fetch_body(url, 60)
    return st, b


def month_trim(D, M):
    """Rows of D inside exact UTC month M, in ms (D already in ms)."""
    a, z = month_ms(M)
    return D[(D.time >= a) & (D.time < z)].reset_index(drop=True)


def selftest():
    assert fam("kBONK") == "BONK-USDT" and fam("WIF") == "WIF-USDT" and scale("kFLOKI") == 1000.0 and scale("OP") == 1.0
    a, b = month_ms("2026-02")
    assert b - a == 28 * 86_400_000
    js = json.dumps({"code": "0", "data": [{"details": [{"groupDetails": [
        {"dateTs": "200", "filename": "B.zip", "sizeMB": "2.5", "url": "u2"},
        {"dateTs": "100", "filename": "A.zip", "sizeMB": "1.0", "url": "u1"}, {"dateTs": "300", "filename": "C.zip"}]}]}]})
    assert list_files(js) == [(100, "A.zip", 1.0, "u1"), (200, "B.zip", 2.5, "u2")], list_files(js)
    csv = ("instrument_name,trade_id,side,price,size,created_time,source\n"
           "X-USDT-SWAP,2,sell,1.5,3,60900,0\nX-USDT-SWAP,1,buy,1.0,2,60100,1\n")
    bz = io.BytesIO()
    with zipfile.ZipFile(bz, "w") as z:
        z.writestr("X-USDT-SWAP-trades-2026-01-01.csv", csv)
    D = parse_day(bz.getvalue())
    assert list(D.trade_id) == [2, 1] and list(D.taker_buy) == [False, True] and D["size"].iloc[1] == 2.0 and list(D.source) == [0, 1]
    a, z = month_ms("2026-03")
    T = month_trim(pd.DataFrame({"time": [a - 1, a, z - 1, z]}), "2026-03")
    assert list(T.time) == [a, z - 1], T
    print("[XV2] selftest PASS")


def main(TD, WORK, PREFIX, ONLY=None):
    os.makedirs(WORK, exist_ok=True)
    coins = COINS if ONLY is None else [c for c in COINS if c in ONLY.split(",")]
    if ONLY is not None and len(coins) != len(ONLY.split(",")):
        log(f"unknown coin in {ONLY}"); sys.exit(2)
    log(f"coins this run: {coins}")
    st, b = fetch(f"{API}/public/instruments?instType=SWAP", 60)
    if st != 200:
        log(f"instrument list failed (HTTP {st}): {b[:200]}"); sys.exit(2)
    inst = {x["instId"]: x for x in json.loads(b)["data"]}
    live, listed = [], {}
    for c in coins:
        i = inst.get(fam(c) + "-SWAP")
        if i is None:
            log(f"INST {c} | {fam(c)}-SWAP | not listed"); continue
        log(f"INST {c} | {i['instId']} | state {i.get('state')} | ctVal {i.get('ctVal')} {i.get('ctValCcy')} | listTime "
            f"{pd.to_datetime(int(i.get('listTime') or 0), unit='ms')} | price scale to HL {scale(c):g}")
        live.append(c); listed[c] = int(i.get("listTime") or 0)
    DAY = 86_400_000
    S, E = month_ms(MONTHS[0])[0] - DAY, month_ms(MONTHS[-1])[1]
    url = lambda c, b0, b1: (f"{API}/public/market-data-history?module=1&instType=SWAP&instFamilyList={fam(c)}"
                             f"&dateAggrType=daily&begin={b0}&end={b1}")
    chunk = None
    for k in CHUNKS:                                              # XV2 run 1: a month-long range got HTTP 400 on every call
        st, js = list_call(url(live[0], S, S + k * DAY))
        log(f"CHUNK try {k} days | {live[0]} | HTTP {st} | {js[:200]!r}")
        if st == 200 and json.loads(js).get("code") == "0":
            chunk = k; break
        time.sleep(1)
    if chunk is None:
        log("CHUNK no range size accepted; stopping before any download"); sys.exit(2)
    log(f"CHUNK using {chunk}-day listing calls")
    files, fails = {}, 0
    for c in live:
        got = set()
        for d in range(S, E, chunk * DAY):
            st, js = list_call(url(c, d, min(d + chunk * DAY, E)))
            try:
                ok = st == 200 and json.loads(js).get("code") == "0"
                L = list_files(js) if ok else []
            except Exception:
                ok, L = False, []
            got.update(L)
            pre = min(d + chunk * DAY, E) <= listed[c]            # chunk ends before the coin's OKX listing: not counted
            fails = 0 if ok else (fails if pre else fails + 1)
            if not ok:
                log(f"LIST {c} | {pd.to_datetime(d, unit='ms').date()}{' (before listing)' if pre else ''} | HTTP {st} | {js[:200]!r}")
            if fails >= 20:
                log("LIST 20 failed calls in a row; stopping before any download"); sys.exit(2)
            time.sleep(0.25)
        for M in MONTHS:
            a, z = month_ms(M)
            files[(c, M)] = sorted(x for x in got if a - DAY <= x[0] < z)
        n = sum(len(files[(c, M)]) for M in MONTHS)
        mb = sum(x[2] for M in MONTHS for x in files[(c, M)])
        log(f"SIZE {c} | days listed {n} | MB listed {mb:.1f}")
    log(f"SIZE TOTAL | coins {len(live)} | days listed {sum(len(v) for v in files.values())} | "
        f"GB listed {sum(x[2] for v in files.values() for x in v) / 1e3:.2f}")
    HL = hl_minutes_all(TD)
    log(f"HL minute closes built for {len(HL)} coins; HL tick days {len(os.listdir(TD))}; gap rule median < {GAP_BP} bp")
    log("FILE coin | month | days ok | days failed | zip MB | rows | first time | last time | minutes compared | gap median bp | "
        "gap p90 bp | check")
    tot_mb, tot_rows, flags = 0.0, 0, []
    for c in live:
        for M in MONTHS:
            parts, bad, mb, upf = [], [], 0.0, 0
            for ts, fn, _, url in files[(c, M)]:
                st, zb = fetch(url, 300)
                try:
                    D = parse_day(zb) if st == 200 else None
                except Exception as e:
                    D = None; st = f"{st} unreadable {type(e).__name__}"
                if D is None or len(D) == 0:
                    bad.append(f"{fn}:{st}"); continue
                zp = os.path.join(WORK, fn); open(zp, "wb").write(zb)
                upf += not s3put(zp, f"{PREFIX}/okx/zip/{fam(c)}/{fn}")
                mb += len(zb) / 1e6; os.remove(zp); parts.append(D)
            if not parts:
                log(f"FILE {c} | {M} | 0 | {len(bad)} {bad[:3]} | 0 | 0 | - | - | 0 | nan | nan | -"); continue
            D = pd.concat(parts, ignore_index=True).sort_values(["time", "trade_id"], kind="stable").reset_index(drop=True)
            D, note, ok = to_ms(D, M)
            D = month_trim(D, M)
            a, z = month_ms(M)
            ok = ok and len(D) > 0 and a <= D.time.iloc[0] and D.time.iloc[-1] < z
            if not ok:
                log(f"FILE {c} | {M} | time outside the month{note} (first {D.time.iloc[0] if len(D) else '-'}, last {D.time.iloc[-1] if len(D) else '-'}) | {len(bad)} | "
                    f"{mb:.1f} | {len(D):,} | - | - | 0 | nan | nan | -"); continue
            pp = os.path.join(WORK, f"{c}_{M}.parquet"); D.to_parquet(pp, index=False)
            upf += not s3put(pp, f"{PREFIX}/okx/parquet/{c}/{M}.parquet"); os.remove(pp)
            bn = minute_close(D.time.to_numpy(np.int64), D.px.to_numpy(float) * scale(c))
            gm, g90, n = gap_bp(bn, HL.get(c, pd.Series(dtype=float)))
            chk = "PASS" if gm == gm and gm < GAP_BP else "FLAG"
            if chk == "FLAG":
                flags.append(f"{c} {M}")
            tot_mb += mb; tot_rows += len(D)
            log(f"FILE {c} | {M} | {len(parts)}{note}{'' if not upf else f' ({upf} S3 uploads FAILED)'} | {len(bad)} {bad[:3]} | "
                f"{mb:.1f} | {len(D):,} | {pd.to_datetime(D.time.iloc[0], unit='ms')} | {pd.to_datetime(D.time.iloc[-1], unit='ms')} | "
                f"{n:,} | {gm:.1f} | {g90:.1f} | {chk}")
            del D, parts
    log(f"TOTAL OKX zips {tot_mb / 1e3:.2f} GB; rows {tot_rows:,}; FLAG coin-months {len(flags)}: {flags}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) in (5, 6):
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
