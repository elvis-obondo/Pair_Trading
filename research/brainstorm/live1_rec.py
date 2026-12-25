"""LIVE1 step 3: the 7-day recorder (user 2026-12-25: "yes, build the 7-day recorder"; LIVE1_DESIGN.md sections 2 and 8). Records the
public live feeds the alarm will use, raw, as the 7-day warm-up and as the data for the step 4 replay check. Nothing here is a model input yet.

    python3 -I live1_rec.py record <manifest> <rec_dir> <t_end_unix>
    python3 -I live1_rec.py selftest

STREAMS (one websocket each, one asyncio loop; every message written raw as "<receive ns>\t<raw text>\n"):
  hl_trades, hl_l2Book  wss://api.hyperliquid.xyz/ws, {"type": "trades" | "l2Book", "coin": c} per coin; app ping every 30 s.
  bn_aggTrade           wss://fstream.binance.com/market/stream?streams=<sym>@aggTrade/... (the /market path: the root path sends
                        nothing for aggTrade, logs/live1b/i-0df46312b4376ee66); library ping 20 s.
  okx_trades            wss://ws.okx.com:443/ws/v5/public, channel "trades"; text ping every 20 s (port 443: OKX notice in the sample).
  okx_tradesall         wss://ws.okx.com:443/ws/v5/business, channel "trades-all"; text ping every 20 s. Both OKX channels are kept until
                        the step 2 archive compare says which one matches the archive.
  Symbols and coins as live1_sample.py (bsym, osym, okx_coins; CAKE not on OKX).
FILES: <rec_dir>/<stream>/<YYYYMMDD>_<HH>.txt by the UTC hour of the receive time; a stream's file is closed when its first message of
  the next hour arrives (the wrapper compresses and uploads closed hours, and everything left at the end).
RECONNECT: on any error or close: log it, wait 1 s (doubling to at most 30 s while it keeps failing), reconnect, resubscribe. A stream
  that is connected but has had no DATA message (not an ack, pong or event) for SILENT_WARN = 300 s logs a WARN line once per silence;
  after SILENT_RECONNECT = 600 s it is closed and reconnected (logged).
HOURLY LOG (on the first message after each UTC hour, per stream): STAT <stream> | hour | data messages | other messages | connections
  so far | seconds down in the hour (kept per stream; a drop on "hl" counts for both HL streams; a drop that spans an hour boundary is
  all charged to the earlier hour, the one the stream was writing when it dropped). Every write is flushed at once, so a file's mtime
  is its last write. Wallet addresses (HL users) are only in the raw files, never in the log.
END: at t_end_unix every file is closed and the process exits 0 (the wrapper restarts it on any earlier exit until t_end).
"""
import asyncio, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live1_sample import bsym, osym, okx_coins

HL = "wss://api.hyperliquid.xyz/ws"
BN = "wss://fstream.binance.com/market/stream?streams="
OKX_PUB, OKX_BUS = "wss://ws.okx.com:443/ws/v5/public", "wss://ws.okx.com:443/ws/v5/business"
STREAMS = ("hl_trades", "hl_l2Book", "bn_aggTrade", "okx_trades", "okx_tradesall")
SILENT_WARN, SILENT_RECONNECT = 300, 600
log = lambda m: print(f"[LR1] {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())} {m}", flush=True)


def hour_key(ns):
    return time.strftime("%Y%m%d_%H", time.gmtime(ns / 1e9))


def route(conn, raw):
    """Stream name of one message on a connection ("hl" splits into trades / l2Book)."""
    if conn != "hl":
        return conn
    return "hl_l2Book" if '"channel":"l2Book"' in raw[:40] else "hl_trades"


def is_data(stream, raw):
    """A data message (trades, books), not an ack, pong, notice or error."""
    if stream.startswith("hl_"):
        return raw.startswith('{"channel":"trades"') or raw.startswith('{"channel":"l2Book"')
    if stream == "bn_aggTrade":
        return '"e":"aggTrade"' in raw[:80]
    return raw.startswith('{"arg"') and '"data"' in raw


class Sink:
    """Hourly files per stream, plus the per-hour counts for the STAT line."""
    def __init__(self, root):
        self.root, self.f, self.key, self.cnt = root, {}, {}, {}
        self.down = {s: 0.0 for s in STREAMS}
        for s in STREAMS:
            os.makedirs(os.path.join(root, s), exist_ok=True)

    def add_down(self, conn, secs):
        """Downtime of a connection counts for every stream it carries ("hl": both HL streams)."""
        for s in (("hl_trades", "hl_l2Book") if conn == "hl" else (conn,)):
            self.down[s] += secs

    def write(self, stream, ns, raw, data, stats):
        k = hour_key(ns)
        if self.key.get(stream) != k:
            if stream in self.f:
                self.f[stream].close()
                c = self.cnt[stream]
                log(f"STAT {stream} | {self.key[stream]} | data {c[0]:,} | other {c[1]:,} | connections so far {stats['connections']} | "
                    f"down s in hour {self.down[stream]:.1f}")
                self.down[stream] = 0.0
            self.f[stream] = open(os.path.join(self.root, stream, f"{k}.txt"), "a")
            self.key[stream], self.cnt[stream] = k, [0, 0]
        self.f[stream].write(f"{ns}\t{raw}\n")
        self.f[stream].flush()  # mtime = last write, so the uploader's 120 s idle rule never takes a file with an unflushed tail
        self.cnt[stream][0 if data else 1] += 1

    def close(self):
        for f in self.f.values():
            f.close()


async def run_conn(conn, url, subs, ping, sink, t_end, st):
    import websockets
    wait, t_drop = 1.0, None
    while time.time() < t_end:
        st["connections"] += 1
        try:
            async with websockets.connect(url, max_size=None, ping_interval=20 if ping is None else None, open_timeout=20) as ws:
                for s in subs:
                    await ws.send(s)
                if t_drop is not None:
                    sink.add_down(conn, time.time() - t_drop)
                    t_drop = None
                log(f"{conn} connection {st['connections']} up")
                wait, last_ping, last_data, warned = 1.0, time.time(), time.time(), False
                while time.time() < t_end:
                    now = time.time()
                    if ping is not None and now - last_ping > ping[1]:
                        await ws.send(ping[0])
                        last_ping = now
                    if now - last_data > SILENT_WARN and not warned:
                        log(f"WARN {conn} connected but no data message for {now - last_data:.0f} s")
                        warned = True
                    if now - last_data > SILENT_RECONNECT:
                        log(f"WARN {conn} silent {now - last_data:.0f} s: reconnecting")
                        break
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=5)
                    except asyncio.TimeoutError:
                        continue
                    ns = time.time_ns()
                    s = route(conn, raw)
                    d = is_data(s, raw)
                    if d:
                        last_data, warned = time.time(), False
                    sink.write(s, ns, raw, d, st)
        except Exception as e:
            log(f"{conn} connection {st['connections']} dropped: {type(e).__name__}: {str(e)[:160]}")
        if time.time() < t_end:
            t_drop = t_drop or time.time()
            await asyncio.sleep(wait)
            wait = min(wait * 2, 30.0)


def plan(coins):
    oc = okx_coins(coins)
    return {
        "hl": (HL, [json.dumps({"method": "subscribe", "subscription": {"type": t, "coin": c}}) for c in coins for t in ("trades", "l2Book")],
               ('{"method":"ping"}', 30)),
        "bn_aggTrade": (BN + "/".join(f"{bsym(c).lower()}@aggTrade" for c in coins), [], None),
        "okx_trades": (OKX_PUB, [json.dumps({"op": "subscribe", "args": [{"channel": "trades", "instId": osym(c)} for c in oc]})], ("ping", 20)),
        "okx_tradesall": (OKX_BUS, [json.dumps({"op": "subscribe", "args": [{"channel": "trades-all", "instId": osym(c)} for c in oc]})],
                          ("ping", 20)),
    }


async def record(coins, root, t_end):
    sink = Sink(root)
    P = plan(coins)
    st = {k: {"connections": 0} for k in P}
    log(f"record start | coins {len(coins)} | OKX coins {len(okx_coins(coins))} | until {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t_end))} UTC")
    try:
        await asyncio.gather(*[run_conn(k, u, s, p, sink, t_end, st[k]) for k, (u, s, p) in P.items()])
    finally:
        sink.close()
    log("record end | " + " | ".join(f"{k} connections {v['connections']}" for k, v in st.items()))


def selftest():
    import tempfile
    assert hour_key(1_766_000_000 * 10**9) == time.strftime("%Y%m%d_%H", time.gmtime(1_766_000_000))
    assert route("hl", '{"channel":"l2Book","data":{}}') == "hl_l2Book" and route("hl", '{"channel":"pong"}') == "hl_trades"
    assert route("okx_trades", "pong") == "okx_trades"
    assert is_data("hl_trades", '{"channel":"trades","data":[]}') and not is_data("hl_trades", '{"channel":"pong"}')
    assert not is_data("hl_trades", '{"channel":"subscriptionResponse","data":{}}')
    assert is_data("bn_aggTrade", '{"stream":"opusdt@aggTrade","data":{"e":"aggTrade","s":"OPUSDT"}}')
    assert is_data("okx_tradesall", '{"arg":{"channel":"trades-all"},"data":[{}]}') and not is_data("okx_trades", "pong")
    assert not is_data("okx_trades", '{"event":"subscribe","arg":{}}')
    P = plan(["CAKE", "OP", "kBONK"])
    assert P["bn_aggTrade"][0].startswith("wss://fstream.binance.com/market/stream?streams=") and "1000bonkusdt@aggTrade" in P["bn_aggTrade"][0]
    assert ":443/" in P["okx_trades"][0] and ":443/" in P["okx_tradesall"][0] and "CAKE" not in P["okx_trades"][1][0]
    assert len(P["hl"][1]) == 6
    # sink: hour rotation closes the old file and logs one STAT line with its counts
    d = tempfile.mkdtemp()
    s = Sink(d)
    st = {"connections": 1}
    h0 = 1_766_000_000 // 3600 * 3600
    s.add_down("hl", 2.0)
    assert s.down["hl_trades"] == 2.0 and s.down["hl_l2Book"] == 2.0 and s.down["bn_aggTrade"] == 0.0
    s.write("hl_trades", h0 * 10**9 + 1, '{"channel":"trades"}', True, st)
    s.write("hl_l2Book", h0 * 10**9 + 1, '{"channel":"l2Book"}', True, st)
    s.write("hl_trades", h0 * 10**9 + 2, '{"channel":"pong"}', False, st)
    f0 = os.path.join(d, "hl_trades", hour_key(h0 * 10**9) + ".txt")
    assert len(open(f0).readlines()) == 2  # flushed on each write, readable while still open
    s.write("hl_trades", (h0 + 3600) * 10**9, '{"channel":"trades"}', True, st)
    # hl_trades rotated: its own down reset; hl_l2Book keeps the same 2.0 for its own STAT line
    assert s.down["hl_trades"] == 0.0 and s.down["hl_l2Book"] == 2.0
    s.close()
    f1 = os.path.join(d, "hl_trades", hour_key((h0 + 3600) * 10**9) + ".txt")
    assert len(open(f0).readlines()) == 2 and len(open(f1).readlines()) == 1
    print("[LR1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["record"] and len(sys.argv) == 5:
        coins = sorted(ln.split()[1] for ln in open(sys.argv[2]) if ln.startswith("MANIFEST "))
        assert len(coins) == 26, coins
        asyncio.run(record(coins, sys.argv[3], float(sys.argv[4])))
    else:
        sys.exit(__doc__)
