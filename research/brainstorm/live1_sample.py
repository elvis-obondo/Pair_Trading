"""LIVE1 step 2, part 1: live sample recording (user 2026-12-25: "yes, run the one-hour live sample now"; LIVE1_DESIGN.md section 8).

PURPOSE: record the public live feeds the alarm would use, raw, so that (a) their fields and rates can be read now and (b) the same hour
  can later be compared with the archives the model was trained on (part 2, a separate script and run, once the archives publish it).
  Nothing here is used by the model.

  python3 -I live1_sample.py record <manifest> <out_dir>
  python3 -I live1_sample.py report <out_dir>
  python3 -I live1_sample.py selftest

COINS: the 26 SEC1 coins (sec1f_manifest.txt). Symbols as the training pulls: Binance USD-M futures <COIN>USDT, kBONK / kFLOKI ->
  1000BONKUSDT / 1000FLOKIUSDT (xv1.py); OKX SWAP <COIN>-USDT-SWAP, kBONK / kFLOKI -> BONK / FLOKI (xv2.py); CAKE is not on OKX.
LENGTH: from the start to 60 s past the end of the first whole UTC clock hour after the start (61 to 121 min), so one whole hour lies
  inside the recording for the part 2 compare (the HL node-fills archive is hourly, Binance and OKX daily).
STREAMS (one websocket each, all in one asyncio loop; every message written as "<receive ns>\t<raw text>\n", no parsing on the hot path):
  hl_trades, hl_l2Book  wss://api.hyperliquid.xyz/ws, subscribe {"type": "trades" | "l2Book", "coin": c} per coin; ping every 30 s.
  bn_aggTrade           wss://fstream.binance.com/stream?streams=<sym>@aggTrade/... (the archive the model used is USD-M aggTrades).
  okx_trades            wss://ws.okx.com:8443/ws/v5/public, channel "trades" per instId; text "ping" every 20 s.
  okx_tradesall         wss://ws.okx.com:8443/ws/v5/business, channel "trades-all" per instId; text "ping" every 20 s.
    Both OKX channels are recorded because which one matches the OKX trade archive (one row per trade) is what part 2 settles.
  On a drop: log it, wait 1 s, reconnect, resubscribe; down seconds per stream are logged.
REPORT (from the raw files only):
  - per stream: connections, seconds down, messages, rows (trades in a message), rows per coin, first and last receive time;
  - HL trades: the set of field names, the side values and their counts, the share with 2 users, tid repeats;
  - HL l2Book: levels per side (min / median / max), seconds between messages per coin (median over coins);
  - Binance: the field names; OKX: the field names of each channel, and per coin rows of "trades" vs "trades-all";
  - the whole UTC hours fully inside every stream's up time (the hours part 2 can compare).
OUTPUT: <out_dir>/raw_<stream>.txt (lz4-compressed and uploaded by the wrapper), meta.json.
"""
import asyncio, json, os, sys, time
import numpy as np

HL = "wss://api.hyperliquid.xyz/ws"
BN = "wss://fstream.binance.com/stream?streams="
OKX_PUB, OKX_BUS = "wss://ws.okx.com:8443/ws/v5/public", "wss://ws.okx.com:8443/ws/v5/business"
STREAMS = ("hl_trades", "hl_l2Book", "bn_aggTrade", "okx_trades", "okx_tradesall")
log = lambda m: print(f"[LS1] {m}", flush=True)


def bsym(c):
    return {"kBONK": "1000BONKUSDT", "kFLOKI": "1000FLOKIUSDT"}.get(c, f"{c}USDT")


def osym(c):
    return {"kBONK": "BONK", "kFLOKI": "FLOKI"}.get(c, c) + "-USDT-SWAP"


def okx_coins(coins):
    return [c for c in coins if c != "CAKE"]


async def run_stream(name, url, subs, ping, files, t_end, stat):
    """One websocket: send subs, write every message to its stream file, reconnect on a drop until t_end."""
    import websockets
    t_drop = None
    while time.time() < t_end:
        stat["connections"] += 1
        try:
            async with websockets.connect(url, max_size=None, ping_interval=20 if ping is None else None, open_timeout=20) as ws:
                for s in subs:
                    await ws.send(s)
                if t_drop is not None:
                    stat["down_s"] += time.time() - t_drop
                    t_drop = None
                log(f"{name} connection {stat['connections']} up, {len(subs)} subscription messages {time.strftime('%H:%M:%S', time.gmtime())}")
                last = time.time()
                while time.time() < t_end:
                    if ping is not None and time.time() - last > ping[1]:
                        await ws.send(ping[0])
                        last = time.time()
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=5)
                    except asyncio.TimeoutError:
                        continue
                    ns = time.time_ns()
                    f = files[name] if name != "hl" else files["hl_l2Book" if '"channel":"l2Book"' in raw[:40] else "hl_trades"]
                    f.write(f"{ns}\t{raw}\n")
        except Exception as e:
            if t_drop is None:
                t_drop = time.time()
            log(f"{name} connection {stat['connections']} dropped: {type(e).__name__}: {e} {time.strftime('%H:%M:%S', time.gmtime())}")
            await asyncio.sleep(1)
    if t_drop is not None:
        stat["down_s"] += max(0.0, min(time.time(), t_end) - t_drop)


def end_time(t0):
    """60 s past the end of the first whole UTC hour after t0."""
    return -(-t0 // 3600) * 3600 + 3600 + 60


async def record(coins, out):
    files = {s: open(os.path.join(out, f"raw_{s}.txt"), "w") for s in STREAMS}
    t0 = time.time()
    t_end = end_time(t0)
    seconds = round(t_end - t0)
    log(f"recording to {time.strftime('%H:%M:%S', time.gmtime(t_end))} UTC ({seconds} s)")
    oc = okx_coins(coins)
    plan = {
        "hl": (HL, [json.dumps({"method": "subscribe", "subscription": {"type": t, "coin": c}}) for c in coins for t in ("trades", "l2Book")],
               ('{"method":"ping"}', 30)),
        "bn_aggTrade": (BN + "/".join(f"{bsym(c).lower()}@aggTrade" for c in coins), [], None),
        "okx_trades": (OKX_PUB, [json.dumps({"op": "subscribe", "args": [{"channel": "trades", "instId": osym(c)} for c in oc]})], ("ping", 20)),
        "okx_tradesall": (OKX_BUS, [json.dumps({"op": "subscribe", "args": [{"channel": "trades-all", "instId": osym(c)} for c in oc]})],
                          ("ping", 20)),
    }
    stats = {k: {"connections": 0, "down_s": 0.0} for k in plan}
    await asyncio.gather(*[run_stream(k, u, s, p, files, t_end, stats[k]) for k, (u, s, p) in plan.items()])
    for f in files.values():
        f.close()
    json.dump({"seconds": seconds, "t0": t0, "t_end": t_end, "coins": coins, "okx_coins": oc, "stats": stats},
              open(os.path.join(out, "meta.json"), "w"))
    log("record done: " + " | ".join(f"{k} connections {v['connections']} down {v['down_s']:.1f} s" for k, v in stats.items()))


def rows_of(stream, d):
    """(coin, row) pairs of one parsed message; [] for acks, pongs and errors (counted apart)."""
    if stream == "hl_trades":
        return [(r["coin"], r) for r in d.get("data", [])] if d.get("channel") == "trades" else []
    if stream == "hl_l2Book":
        return [(d["data"]["coin"], d["data"])] if d.get("channel") == "l2Book" else []
    if stream == "bn_aggTrade":
        x = d.get("data")
        return [(x["s"], x)] if isinstance(x, dict) and x.get("e") == "aggTrade" else []
    if stream in ("okx_trades", "okx_tradesall"):
        return [(r["instId"], r) for r in d.get("data", [])] if "data" in d else []
    raise ValueError(stream)


def read(path, stream):
    """Every row of a raw file: list of (recv_ns, coin, row); plus counts of messages and of non-data messages (first 3 kept)."""
    out, n, other = [], 0, []
    with open(path) as f:
        for line in f:
            ns, raw = line.rstrip("\n").split("\t", 1)
            n += 1
            try:
                d = json.loads(raw)
            except ValueError:
                other.append(raw[:120]); continue                  # OKX "pong" is plain text
            r = rows_of(stream, d) if isinstance(d, dict) else []
            if not r:
                other.append(raw[:120])
            out.extend((int(ns), c, x) for c, x in r)
    return out, n, other


def full_hours(t0, t1, downs):
    """Whole UTC hours [h, h + 3600) inside [t0, t1] (only when no stream was down: down time has no position here, so any down -> none)."""
    if any(v > 0 for v in downs):
        return []
    h = int(-(-t0 // 3600)) * 3600
    return [time.strftime("%Y-%m-%d %H:00", time.gmtime(x)) for x in range(h, int(t1) - 3599, 3600)]


def report(out):
    meta = json.load(open(os.path.join(out, "meta.json")))
    st = meta["stats"]
    log(f"RECORDED {meta['seconds']} s from {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(meta['t0']))} UTC; coins {len(meta['coins'])}, "
        f"OKX coins {len(meta['okx_coins'])}")
    log("STREAM stream | connections | down s | messages | rows | non-data messages | coins with rows | first / last receive UTC")
    R = {}
    for s in STREAMS:
        k = "hl" if s.startswith("hl_") else s
        rows, n, other = read(os.path.join(out, f"raw_{s}.txt"), s)
        R[s] = rows
        ts = [r[0] for r in rows]
        fl = " / ".join(time.strftime("%H:%M:%S", time.gmtime(x / 1e9)) for x in (min(ts), max(ts))) if ts else "none"
        log(f"STREAM {s} | {st[k]['connections']} | {st[k]['down_s']:.1f} | {n:,} | {len(rows):,} | {len(other):,} | "
            f"{len({r[1] for r in rows})} | {fl}")
        for o in other[:3]:
            log(f"STREAM {s} non-data sample: {o}")
    # HL trades
    T = [r[2] for r in R["hl_trades"]]
    if T:
        keys = sorted({k for x in T for k in x})
        sides = {}
        for x in T:
            sides[x.get("side")] = sides.get(x.get("side"), 0) + 1
        two = np.mean([isinstance(x.get("users"), list) and len(x["users"]) == 2 for x in T])
        tids = [x.get("tid") for x in T]
        log(f"HL TRADES fields {keys} | side counts {sides} | share with 2 users {two:.4f} | rows {len(tids):,} | distinct tid {len(set(tids)):,}")
    # HL l2Book
    B = R["hl_l2Book"]
    if B:
        nb = np.array([len(x["levels"][0]) for _, _, x in B]); na = np.array([len(x["levels"][1]) for _, _, x in B])
        gaps = []
        for c in sorted({r[1] for r in B}):
            ns = np.array([r[0] for r in B if r[1] == c])
            if len(ns) > 1:
                gaps.append(float(np.median(np.diff(ns)) / 1e9))
        log(f"HL BOOK levels per side: bids min/median/max {nb.min()}/{int(np.median(nb))}/{nb.max()} | asks {na.min()}/{int(np.median(na))}/{na.max()} | "
            f"seconds between messages, median over coins of the per-coin median {np.median(gaps):.3f}")
    # Binance, OKX fields
    for s in ("bn_aggTrade", "okx_trades", "okx_tradesall"):
        if R[s]:
            log(f"FIELDS {s} {sorted({k for _, _, x in R[s] for k in x})}")
    log("COIN coin | HL trades | HL books | BN aggTrades | OKX trades | OKX trades-all")
    for c in meta["coins"]:
        cnt = lambda s, key: sum(1 for r in R[s] if r[1] == key)
        o = osym(c) if c in meta["okx_coins"] else None
        log(f"COIN {c} | {cnt('hl_trades', c):,} | {cnt('hl_l2Book', c):,} | {cnt('bn_aggTrade', bsym(c)):,} | "
            f"{cnt('okx_trades', o) if o else 'not on OKX'} | {cnt('okx_tradesall', o) if o else 'not on OKX'}")
    hrs = full_hours(meta["t0"], meta["t_end"], [v["down_s"] for v in st.values()])
    log(f"FULL HOURS inside every stream's up time (for the part 2 compare): {hrs if hrs else 'none (a stream was down; see STREAM lines)'}")
    log("DONE")


def selftest():
    import tempfile
    assert bsym("kBONK") == "1000BONKUSDT" and bsym("WIF") == "WIFUSDT" and osym("kFLOKI") == "FLOKI-USDT-SWAP" and osym("OP") == "OP-USDT-SWAP"
    assert "CAKE" not in okx_coins(["CAKE", "OP"]) and len(okx_coins(["CAKE", "OP"])) == 1
    d = tempfile.mkdtemp()
    p = os.path.join(d, "raw_hl_trades.txt")
    with open(p, "w") as f:
        f.write('1\t{"channel":"subscriptionResponse","data":{}}\n')
        f.write('2\t{"channel":"trades","data":[{"coin":"OP","side":"B","px":"1","sz":"2","time":5,"tid":7,"users":["a","b"]},'
                '{"coin":"OP","side":"A","px":"1","sz":"1","time":5,"tid":8,"users":["c","d"]}]}\n')
    rows, n, other = read(p, "hl_trades")
    assert n == 2 and len(rows) == 2 and len(other) == 1 and rows[0][1] == "OP" and rows[1][2]["tid"] == 8
    q = os.path.join(d, "raw_okx_trades.txt")
    with open(q, "w") as f:
        f.write('3\tpong\n4\t{"event":"subscribe","arg":{"channel":"trades","instId":"OP-USDT-SWAP"}}\n')
        f.write('5\t{"arg":{"channel":"trades","instId":"OP-USDT-SWAP"},"data":[{"instId":"OP-USDT-SWAP","tradeId":"1","px":"1","sz":"3","side":"buy","ts":"9"}]}\n')
    rows, n, other = read(q, "okx_trades")
    assert n == 3 and len(rows) == 1 and len(other) == 2 and rows[0][1] == "OP-USDT-SWAP"
    assert rows_of("bn_aggTrade", {"stream": "x", "data": {"e": "aggTrade", "s": "OPUSDT", "a": 1}})[0][0] == "OPUSDT"
    assert rows_of("hl_l2Book", {"channel": "l2Book", "data": {"coin": "OP", "levels": [[], []]}})[0][0] == "OP"
    # end time and full hours: start xx:20 -> end (xx+2):01, holding hour (xx+1):00 only; any down -> none
    t0 = 1_766_000_000 // 3600 * 3600 + 1200
    assert end_time(t0) == t0 - 1200 + 7200 + 60 and end_time(t0 - 1200) == t0 - 1200 + 3660
    assert full_hours(t0, end_time(t0), [0, 0]) == [time.strftime("%Y-%m-%d %H:00", time.gmtime(t0 + 2400))]
    assert full_hours(t0, end_time(t0), [0, 3.0]) == [] and full_hours(t0, t0 + 4500, [0]) == []
    print("[LS1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["record"] and len(sys.argv) == 4:
        coins = [ln.split()[1] for ln in open(sys.argv[2]) if ln.startswith("MANIFEST ")]
        assert len(coins) == 26, coins
        asyncio.run(record(sorted(coins), sys.argv[3]))
    elif sys.argv[1:2] == ["report"] and len(sys.argv) == 3:
        report(sys.argv[2])
    else:
        sys.exit(__doc__)
