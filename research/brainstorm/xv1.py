"""XV1: cross-venue trade data pull, groundwork for the lead test (user 2026-12-21). Data only, no analysis.

    python -I research/brainstorm/xv1.py run <hl_ticks_day_dir> <work_dir> <s3_prefix>
    python -I research/brainstorm/xv1.py selftest

WHY: every test so far used Hyperliquid only, and its alarm score reacts in the minute a move starts (SCORE1-3). If Binance or OKX
  moves first, that is a new early-warning input. This run only fetches and checks the data; the lead test is a later, separate run.
BINANCE (public archive data.binance.vision, no API, no login): USD-M futures monthly aggTrades for the 26 HL coins
  (HL kBONK / kFLOKI = Binance 1000BONKUSDT / 1000FLOKIUSDT), months 2025-12 .. 2026-10 (the HL tick span 2025-12-31 .. 2026-10-14).
  Each zip is checked against its published .CHECKSUM (sha256); a mismatch or a missing file is logged and the file is skipped.
  CSV columns agg_trade_id, price, quantity, first_trade_id, last_trade_id, transact_time (ms), is_buyer_maker.
  Writes <s3_prefix>/binance/zip/<SYM>/<file>.zip (raw, as published) and <s3_prefix>/binance/parquet/<COIN>/<YYYY-MM>.parquet
  (time ms int64, px float64, qty float64, buyer_maker bool, agg_id int64), sorted by (time, agg_id).
  TIME UNIT: a file whose first time is > 1e14 is read as microseconds and floored to ms ("(us->ms)" in its status). A file whose first
  or last time falls outside [month start - 1 day, month end + 1 day] is logged and skipped (its raw zip is already in S3; no parquet).
  A network error is retried once.
SAME-TOKEN CHECK: per coin and month, minute-close price on Binance (last trade in the minute) vs the HL tick file's last on-book trade
  in the same minute; gap = |bn / hl - 1| in bp over minutes with both. PASS when the median gap < 50 bp, else FLAG (likely a different
  token or a different unit; not used later unless the user decides).
OKX (archive layout unknown): probe only. Tries the public endpoint /api/v5/public/market-data-history (module 1 = trades, SWAP,
  daily) for one coin and one day, and logs the HTTP status and the first 300 characters. If it returns a file URL, downloads that one
  file to <s3_prefix>/okx/probe/ and logs its first 5 lines. No other OKX download in this run.
LOG: per coin and month: status (ok / missing / checksum mismatch), zip MB, rows, first and last time, gap median and p90, PASS/FLAG;
  totals of MB and rows; the OKX probe result.
"""
import hashlib, io, json, os, subprocess, sys, urllib.request, zipfile
import numpy as np
import pandas as pd

COINS = ("AERO APT CAKE COMP CRV ENS ETHFI FET GRASS INJ LDO LIT OP PENDLE PENGU PYTH SPX STABLE STRK TRUMP VIRTUAL WIF WLFI ZRO "
         "kBONK kFLOKI").split()
MONTHS = [f"2025-12"] + [f"2026-{m:02d}" for m in range(1, 11)]
BASE = "https://data.binance.vision/data/futures/um/monthly/aggTrades"
GAP_BP = 50.0
COLS = ["agg_id", "px", "qty", "first_id", "last_id", "time", "buyer_maker"]
log = lambda s: print(f"[XV1] {s}", flush=True)


def bsym(c):
    return ("1000" + c[1:] if c.startswith("k") else c) + "USDT"


def fetch(url, timeout=120):
    st, b = fetch1(url, timeout)
    return fetch1(url, timeout) if st == -1 else (st, b)              # one retry on a network error


def fetch1(url, timeout):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:                                          # network error
        return -1, str(e).encode()


def parse_zip(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        name = z.namelist()[0]
        with z.open(name) as f:
            head = f.readline().decode()
        hdr = 0 if head[:1].isdigit() else 1                        # some archive months have a header row, some not
        with z.open(name) as f:
            D = pd.read_csv(f, header=None, skiprows=hdr, names=COLS,
                            dtype={"agg_id": "int64", "px": "float64", "qty": "float64", "first_id": "int64", "last_id": "int64",
                                   "time": "int64", "buyer_maker": "bool"},
                            true_values=["true", "True", "TRUE"], false_values=["false", "False", "FALSE"])
    return D.sort_values(["time", "agg_id"], kind="stable")[["time", "px", "qty", "buyer_maker", "agg_id"]].reset_index(drop=True)


def to_ms(D, M):
    """Binance moved some archive data to microseconds in 2025: a first time > 1e14 is read as us and floored to ms.
    Returns (D, note, ok): ok is False unless first and last time fall in [month start - 1 day, month end + 1 day] in ms."""
    note = ""
    if D.time.iloc[0] > 1e14:
        D = D.assign(time=D.time // 1000); note = " (us->ms)"
    lo = pd.Timestamp(M + "-01").value // 10**6 - 86_400_000
    hi = (pd.Timestamp(M + "-01") + pd.offsets.MonthBegin(1)).value // 10**6 + 86_400_000
    return D, note, bool(lo <= D.time.iloc[0] and D.time.iloc[-1] <= hi)


def minute_close(t, px):
    m = t // 60_000
    last = np.r_[m[1:] != m[:-1], True]
    return pd.Series(px[last], index=m[last])


def gap_bp(bn, hl):
    j = bn.index.intersection(hl.index)
    if len(j) == 0:
        return np.nan, np.nan, 0
    g = np.abs(bn.loc[j].to_numpy() / hl.loc[j].to_numpy() - 1) * 1e4
    return float(np.median(g)), float(np.percentile(g, 90)), len(j)


def hl_minutes_all(TD):
    """HL last on-book trade per minute, every coin, from all tick day files in TD (each file read once). {coin: Series}."""
    parts = {}
    for f in sorted(os.listdir(TD)):
        T = pd.read_parquet(os.path.join(TD, f), columns=["coin", "time", "seq", "px", "on_book"])
        T = T[T.on_book]
        for c, g in T.groupby(T.coin.astype(str), sort=False):
            g = g.sort_values(["time", "seq"], kind="stable")
            parts.setdefault(c, []).append(minute_close(g.time.to_numpy(np.int64), g.px.to_numpy(float)))
    out = {}
    for c, L in parts.items():
        S = pd.concat(L)
        out[c] = S[~S.index.duplicated(keep="last")].sort_index()    # a minute split across two day files keeps its later close
    return out


def s3put(local, key):
    r = subprocess.run(["/opt/awsv/bin/aws", "s3", "cp", "--only-show-errors", local, key], capture_output=True, text=True)
    return r.returncode == 0


def okx_probe(work, prefix):
    t0 = int(pd.Timestamp("2026-03-02").value // 10**6)
    url = ("https://www.okx.com/api/v5/public/market-data-history?module=1&instType=SWAP&instFamilyList=BTC-USDT"
           f"&dateAggrType=daily&begin={t0}&end={t0 + 86_400_000}")
    st, b = fetch(url, 60)
    txt = b[:300].decode(errors="replace").replace("\n", " ")
    log(f"OKX probe | {url} | status {st} | {txt}")
    try:
        J = json.loads(b)
        urls = [d2["url"] for d in J.get("data", []) for g in d.get("details", []) for d2 in g.get("groupDetails", []) if "url" in d2]
    except Exception:
        urls = []
    if not urls:
        log("OKX probe | no file URL found in the response"); return
    st2, z = fetch(urls[0], 300)
    log(f"OKX probe file | {urls[0]} | status {st2} | {len(z):,} bytes")
    if st2 == 200 and z:
        p = os.path.join(work, "okx_probe.zip"); open(p, "wb").write(z)
        s3put(p, f"{prefix}/okx/probe/{os.path.basename(urls[0].split('?')[0])}")
        try:
            with zipfile.ZipFile(io.BytesIO(z)) as zf, zf.open(zf.namelist()[0]) as f:
                for _ in range(5):
                    log(f"OKX probe line | {f.readline().decode(errors='replace').strip()}")
        except Exception as e:
            log(f"OKX probe | not a readable zip: {e}")


def selftest():
    assert bsym("kBONK") == "1000BONKUSDT" and bsym("WIF") == "WIFUSDT"
    for hdr in (True, False):
        rows = "3,1.5,2,10,11,120500,false\n1,1.0,1,1,2,60100,true\n2,1.2,1,3,4,60900,False\n"
        csv = ("agg_trade_id,price,quantity,first_trade_id,last_trade_id,transact_time,is_buyer_maker\n" if hdr else "") + rows
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("X-aggTrades-2026-01.csv", csv)
        D = parse_zip(b.getvalue())
        assert list(D.time) == [60100, 60900, 120500] and list(D.buyer_maker) == [True, False, False] and D.px.iloc[1] == 1.2, D
    jan = int(pd.Timestamp("2026-01-15").value // 10**6)
    Dm, nt, ok = to_ms(pd.DataFrame({"time": [jan, jan + 5]}), "2026-01")
    assert nt == "" and ok and list(Dm.time) == [jan, jan + 5]
    Du, nt, ok = to_ms(pd.DataFrame({"time": [jan * 1000 + 999, (jan + 5) * 1000]}), "2026-01")
    assert nt == " (us->ms)" and ok and list(Du.time) == [jan, jan + 5], Du
    assert not to_ms(pd.DataFrame({"time": [jan, jan]}), "2026-03")[2]
    mc = minute_close(np.array([60100, 60900, 120500]), np.array([1.0, 1.2, 1.5]))
    assert mc.to_dict() == {1: 1.2, 2: 1.5}, mc
    m, p90, n = gap_bp(pd.Series([100.0, 101.0], index=[1, 2]), pd.Series([100.0, 100.0, 9.0], index=[1, 2, 3]))
    assert n == 2 and abs(m - 50.0) < 1e-9, (m, n)
    assert np.isnan(gap_bp(pd.Series([1.0], index=[5]), pd.Series([1.0], index=[6]))[0])
    print("[XV1] selftest PASS")


def main(TD, WORK, PREFIX):
    os.makedirs(WORK, exist_ok=True)
    HL = hl_minutes_all(TD)
    log(f"HL minute closes built for {len(HL)} coins")
    log(f"coins {len(COINS)}; months {MONTHS[0]} .. {MONTHS[-1]}; HL tick days in {TD}: {len(os.listdir(TD))}; gap rule median < {GAP_BP} bp")
    log("FILE coin | symbol | month | status | zip MB | rows | first time | last time | minutes compared | gap median bp | gap p90 bp | check")
    tot_mb, tot_rows, flags = 0.0, 0, []
    for c in COINS:
        s = bsym(c)
        for M in MONTHS:
            fn = f"{s}-aggTrades-{M}.zip"
            st, z = fetch(f"{BASE}/{s}/{fn}", 600)
            if st != 200:
                log(f"FILE {c} | {s} | {M} | missing (HTTP {st}) | 0 | 0 | - | - | 0 | nan | nan | -"); continue
            st2, cs = fetch(f"{BASE}/{s}/{fn}.CHECKSUM", 60)
            want = cs.decode().split()[0] if st2 == 200 and cs else ""
            got = hashlib.sha256(z).hexdigest()
            if want != got:
                log(f"FILE {c} | {s} | {M} | checksum mismatch or missing (HTTP {st2}) | {len(z)/1e6:.1f} | 0 | - | - | 0 | nan | nan | -")
                continue
            zp = os.path.join(WORK, fn); open(zp, "wb").write(z)
            ok1 = s3put(zp, f"{PREFIX}/binance/zip/{s}/{fn}")
            D = parse_zip(z); del z
            if len(D) == 0:
                log(f"FILE {c} | {s} | {M} | empty (0 rows) | {os.path.getsize(zp)/1e6:.1f} | 0 | - | - | 0 | nan | nan | -")
                os.remove(zp); continue
            D, note, ok = to_ms(D, M)
            if not ok:
                log(f"FILE {c} | {s} | {M} | time outside the month{note} (first {D.time.iloc[0]}, last {D.time.iloc[-1]}) | "
                    f"{os.path.getsize(zp)/1e6:.1f} | {len(D):,} | - | - | 0 | nan | nan | -")
                os.remove(zp); continue
            pp = os.path.join(WORK, f"{c}_{M}.parquet"); D.to_parquet(pp, index=False)
            ok2 = s3put(pp, f"{PREFIX}/binance/parquet/{c}/{M}.parquet")
            bn = minute_close(D.time.to_numpy(np.int64), D.px.to_numpy(float))
            gm, g90, n = gap_bp(bn, HL.get(c, pd.Series(dtype=float)))
            chk = "PASS" if gm == gm and gm < GAP_BP else "FLAG"
            if chk == "FLAG":
                flags.append(f"{c} {M}")
            mb = os.path.getsize(zp) / 1e6
            tot_mb += mb; tot_rows += len(D)
            log(f"FILE {c} | {s} | {M} | ok{note}{'' if ok1 and ok2 else ' (S3 upload FAILED)'} | {mb:.1f} | {len(D):,} | "
                f"{pd.to_datetime(D.time.iloc[0], unit='ms')} | {pd.to_datetime(D.time.iloc[-1], unit='ms')} | {n:,} | {gm:.1f} | {g90:.1f} | {chk}")
            os.remove(zp); os.remove(pp); del D
    log(f"TOTAL Binance zips {tot_mb / 1e3:.2f} GB; rows {tot_rows:,}; FLAG coin-months {len(flags)}: {flags}")
    okx_probe(WORK, PREFIX)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 5:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
