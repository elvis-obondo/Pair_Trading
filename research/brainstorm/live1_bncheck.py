"""LIVE1 Binance check (user 2026-12-25: "yes, run the Binance check"). Why did the live sample's Binance USD-M aggTrade stream connect but
send 0 messages for the whole hour (logs/live1s/i-00dec5ea3f2f2e2a5)? Diagnosis only; nothing is kept but the log.

    python3 -I live1_bncheck.py run
    python3 -I live1_bncheck.py selftest

VARIANTS (each a fresh websocket, listened to for 30 s; logged: connected or the error, messages, the first 200 characters of the first
  message, the close code and reason if the server closed it):
  V1 combined stream, the live sample's exact form, one liquid symbol  wss://fstream.binance.com/stream?streams=btcusdt@aggTrade
  V2 raw stream                                                         wss://fstream.binance.com/ws/btcusdt@aggTrade
  V3 SUBSCRIBE method on /ws (logs the server's reply to the request)  wss://fstream.binance.com/ws + {"method":"SUBSCRIBE",...}
  V4 trade stream instead of aggTrade                                   wss://fstream.binance.com/ws/btcusdt@trade
  V5 the live sample's 26-symbol combined URL                           wss://fstream.binance.com/stream?streams=<26 x sym@aggTrade>
  V6 /market path                                                       wss://fstream.binance.com/market/stream?streams=btcusdt@aggTrade
  V7 /public path                                                       wss://fstream.binance.com/public/stream?streams=btcusdt@aggTrade
  V8 spot control (a different Binance service)                         wss://stream.binance.com:9443/ws/btcusdt@aggTrade
REST controls (one GET each; logged: HTTP status and the first 200 characters of the body):
  R1 https://fapi.binance.com/fapi/v1/aggTrades?symbol=BTCUSDT&limit=1  (USD-M futures REST; a geo block shows as HTTP 451 or 403)
  R2 https://fapi.binance.com/fapi/v1/time
  R3 https://api.binance.com/api/v3/time                                 (spot REST)
"""
import asyncio, json, sys, time, urllib.request, urllib.error

COINS = ["AERO", "APT", "CAKE", "COMP", "CRV", "ENS", "ETHFI", "FET", "GRASS", "INJ", "LDO", "LIT", "OP", "PENDLE", "PENGU", "PYTH", "SPX",
         "STABLE", "STRK", "TRUMP", "VIRTUAL", "WIF", "WLFI", "ZRO", "kBONK", "kFLOKI"]
F = "wss://fstream.binance.com"
LISTEN = 30
log = lambda m: print(f"[BC1] {m}", flush=True)


def bsym(c):
    return {"kBONK": "1000BONKUSDT", "kFLOKI": "1000FLOKIUSDT"}.get(c, f"{c}USDT")


def variants():
    sub = json.dumps({"method": "SUBSCRIBE", "params": ["btcusdt@aggTrade"], "id": 1})
    return [
        ("V1 combined, 1 symbol", f"{F}/stream?streams=btcusdt@aggTrade", None),
        ("V2 raw /ws", f"{F}/ws/btcusdt@aggTrade", None),
        ("V3 SUBSCRIBE on /ws", f"{F}/ws", sub),
        ("V4 trade stream", f"{F}/ws/btcusdt@trade", None),
        ("V5 live sample 26-symbol URL", f"{F}/stream?streams=" + "/".join(f"{bsym(c).lower()}@aggTrade" for c in COINS), None),
        ("V6 /market path", f"{F}/market/stream?streams=btcusdt@aggTrade", None),
        ("V7 /public path", f"{F}/public/stream?streams=btcusdt@aggTrade", None),
        ("V8 spot control", "wss://stream.binance.com:9443/ws/btcusdt@aggTrade", None),
    ]


async def listen(name, url, send):
    import websockets
    n, first, how = 0, None, "listened 30 s"
    try:
        async with websockets.connect(url, max_size=None, open_timeout=15) as ws:
            if send:
                await ws.send(send)
            t_end = time.time() + LISTEN
            while time.time() < t_end:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=max(0.1, t_end - time.time()))
                except asyncio.TimeoutError:
                    break
                n += 1
                if first is None:
                    first = raw[:200] if isinstance(raw, str) else repr(raw[:200])
            st = "connected"
    except Exception as e:
        st = f"{type(e).__name__}: {str(e)[:200]}"
        how = "closed or failed"
    log(f"WS {name} | {st} | {how} | messages {n:,} | first: {first}")
    return n


def rest(name, url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=15) as r:
            log(f"REST {name} | HTTP {r.status} | {r.read(200).decode('utf-8', 'replace')}")
    except urllib.error.HTTPError as e:
        log(f"REST {name} | HTTP {e.code} | {e.read(200).decode('utf-8', 'replace')}")
    except Exception as e:
        log(f"REST {name} | {type(e).__name__}: {str(e)[:200]}")


async def run():
    log(f"start {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())} UTC")
    rest("R1 futures aggTrades", "https://fapi.binance.com/fapi/v1/aggTrades?symbol=BTCUSDT&limit=1")
    rest("R2 futures time", "https://fapi.binance.com/fapi/v1/time")
    rest("R3 spot time", "https://api.binance.com/api/v3/time")
    for name, url, send in variants():
        await listen(name, url, send)
    log("DONE")


def selftest():
    v = variants()
    assert len(v) == 8 and v[4][1].count("@aggTrade") == 26 and "1000bonkusdt@aggtrade" in v[4][1].lower() and v[2][2].startswith('{"method": "SUBSCRIBE"')
    assert bsym("kFLOKI") == "1000FLOKIUSDT" and bsym("OP") == "OPUSDT"
    print("[BC1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"]:
        asyncio.run(run())
    else:
        sys.exit(__doc__)
