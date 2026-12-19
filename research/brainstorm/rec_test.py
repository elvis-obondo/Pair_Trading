"""REC-TEST: one-hour test recording of the Hyperliquid live feed for the 26 coins (user 2026-12-19: "run the one hour test recording").

PURPOSE: measure how much data a recorder would store, to size its cost. Nothing here is used by the model.

  python3 -I rec_test.py record <coins26.txt> <out_dir> [seconds=3600]
  python3 -I rec_test.py report <out_dir>
  python3 -I rec_test.py selftest

RECORD: one websocket to wss://api.hyperliquid.xyz/ws. Per coin, subscribe to l2Book, trades and activeAssetCtx (78 subscriptions).
  Every message is written as "<receive ns>\t<raw text>\n" to <out_dir>/raw_<channel>.txt, with no parsing on the hot path.
  A ping goes out every 30 s (the server drops idle sockets after 60 s). On a drop: log it, wait 1 s, reconnect, resubscribe.
  Seconds down run from a drop to the next successful connect (or to the end); every reconnect is logged.

REPORT (logs/rec_test/rec_test.log), all from the raw files:
  - per channel: messages, raw bytes, lz4 bytes (lz4 default, as the archive uses), zstd -3 bytes;
  - l2Book per coin: messages, median/p90/max seconds between messages, and the share of messages whose book "time" equals the last
    one (repeats);
  - a "1 per second" l2Book sample: per coin, the first message at or after each whole receive second; its lz4 bytes;
  - scale-ups: bytes x (86400 / recorded seconds) per day and x 30 per month, for all messages and for the 1-per-second sample;
    storage at 0.025 USD per GB-month (S3 Standard, Tokyo), after 12 months of adding.
  RULES: the hour counts only seconds the socket was up (the reconnect gaps are subtracted and printed). Coins with no l2Book
  message at all are listed. Nothing is asserted about the expected rate: it is the thing being measured.
"""
import asyncio, json, os, subprocess, sys, time
import numpy as np

URL = "wss://api.hyperliquid.xyz/ws"
CHANNELS = ("l2Book", "trades", "activeAssetCtx")
PRICE_GB_MONTH = 0.025


def chan_of(raw):
    i = raw.find('"channel":"')
    if i < 0:
        return None
    j = raw.find('"', i + 11)
    return raw[i + 11:j]


async def record(coins, out, seconds):
    import websockets
    files = {c: open(os.path.join(out, f"raw_{c}.txt"), "w") for c in CHANNELS}
    other = open(os.path.join(out, "raw_other.txt"), "w")
    t_end = time.time() + seconds
    down = 0.0
    n_conn = 0
    t_drop = None                     # time of the last drop; down time runs from it to the next "up"
    while time.time() < t_end:
        n_conn += 1
        try:
            async with websockets.connect(URL, max_size=None, ping_interval=None, open_timeout=20) as ws:
                for c in coins:
                    for ch in CHANNELS:
                        await ws.send(json.dumps({"method": "subscribe", "subscription": {"type": ch, "coin": c}}))
                if t_drop is not None:
                    down += time.time() - t_drop
                    t_drop = None
                print(f"[RT] connection {n_conn} up, {len(coins) * len(CHANNELS)} subscriptions sent {time.strftime('%H:%M:%S', time.gmtime())}", flush=True)
                last_ping = time.time()
                while time.time() < t_end:
                    if time.time() - last_ping > 30:
                        await ws.send('{"method":"ping"}')
                        last_ping = time.time()
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=5)
                    except asyncio.TimeoutError:
                        continue
                    ns = time.time_ns()
                    ch = chan_of(raw)
                    (files.get(ch) or other).write(f"{ns}\t{raw}\n")
        except Exception as e:
            if t_drop is None:
                t_drop = time.time()
            print(f"[RT] connection {n_conn} dropped: {type(e).__name__}: {e} {time.strftime('%H:%M:%S', time.gmtime())}", flush=True)
            await asyncio.sleep(1)
    if t_drop is not None:
        down += max(0.0, min(time.time(), t_end) - t_drop)
    for f in list(files.values()) + [other]:
        f.close()
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump({"seconds": seconds, "down_s": down, "connections": n_conn, "coins": coins}, f)
    print(f"[RT] done: connections {n_conn}, seconds down {down:.1f}", flush=True)


def csize(path, cmd):
    r = subprocess.run(cmd + [path], capture_output=True, check=True)
    return len(r.stdout)


def book_rows(path):
    """(coin, recv_ns, book_time_ms) for every l2Book message."""
    out = []
    with open(path) as f:
        for line in f:
            ns, raw = line.split("\t", 1)
            d = json.loads(raw)["data"]
            out.append((d["coin"], int(ns), int(d["time"])))
    return out


def one_per_second(path, dst):
    seen = set()
    kept = 0
    with open(path) as f, open(dst, "w") as g:
        for line in f:
            ns, raw = line.split("\t", 1)
            coin = raw[raw.find('"coin":"') + 8:].split('"', 1)[0]
            key = (coin, int(ns) // 1_000_000_000)
            if key not in seen:
                seen.add(key)
                g.write(line)
                kept += 1
    return kept


def report(out):
    meta = json.load(open(os.path.join(out, "meta.json")))
    up = meta["seconds"] - meta["down_s"]
    k_day = 86400 / up
    print(f"[RT] recorded {meta['seconds']} s, down {meta['down_s']:.1f} s, up {up:.1f} s; connections {meta['connections']}; coins {len(meta['coins'])}")
    tot = {"raw": 0, "lz4": 0, "zst": 0}
    for ch in CHANNELS:
        p = os.path.join(out, f"raw_{ch}.txt")
        n = sum(1 for _ in open(p))
        b, l, z = os.path.getsize(p), csize(p, ["lz4", "-c"]), csize(p, ["zstd", "-3", "-c"])
        for k, v in zip(("raw", "lz4", "zst"), (b, l, z)):
            tot[k] += v
        print(f"[RT] CHANNEL {ch} | messages {n:,} | raw {b/1e6:.1f} MB | lz4 {l/1e6:.1f} MB | zstd-3 {z/1e6:.1f} MB")
    print(f"[RT] CHANNEL all | raw {tot['raw']/1e6:.1f} MB | lz4 {tot['lz4']/1e6:.1f} MB | zstd-3 {tot['zst']/1e6:.1f} MB")
    rows = book_rows(os.path.join(out, "raw_l2Book.txt"))
    missing = sorted(set(meta["coins"]) - {r[0] for r in rows})
    print(f"[RT] coins with no l2Book message: {missing}")
    print("[RT] BOOK coin | messages | per s | gap med/p90/max s | repeats of the last book time")
    meds = []
    for c in meta["coins"]:
        r = [(ns, bt) for cc, ns, bt in rows if cc == c]
        if len(r) < 2:
            continue
        ns = np.array([x[0] for x in r]); bt = np.array([x[1] for x in r])
        g = np.diff(ns) / 1e9
        meds.append(float(np.median(g)))
        print(f"[RT] BOOK {c} | {len(r):,} | {len(r)/up:.2f} | {np.median(g):.3f}/{np.percentile(g, 90):.3f}/{g.max():.1f} | {(np.diff(bt) == 0).mean():.3f}")
    print(f"[RT] BOOK median over coins of the median gap: {np.median(meds):.3f} s")
    sp = os.path.join(out, "l2Book_1ps.txt")
    kept = one_per_second(os.path.join(out, "raw_l2Book.txt"), sp)
    l1 = csize(sp, ["lz4", "-c"])
    print(f"[RT] 1-per-second l2Book sample: messages {kept:,}, lz4 {l1/1e6:.1f} MB")
    other_ch = tot["lz4"] - csize(os.path.join(out, "raw_l2Book.txt"), ["lz4", "-c"])
    for name, b in (("everything, lz4", tot["lz4"]), ("everything, zstd-3", tot["zst"]), ("1-per-second book + trades + ctx, lz4", l1 + other_ch)):
        day = b * k_day / 1e9; mo = day * 30
        print(f"[RT] SCALE {name} | {day:.2f} GB/day | {mo:.0f} GB/month | stored after 12 months {mo*12:.0f} GB = {mo*12*PRICE_GB_MONTH:.2f} USD/month | year-1 storage {sum(mo*i*PRICE_GB_MONTH for i in range(1, 13)):.0f} USD")


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    p = os.path.join(d, "raw_l2Book.txt")
    with open(p, "w") as f:
        for ns, coin, bt in [(1_000_000_000, "A", 1), (1_400_000_000, "A", 2), (2_100_000_000, "A", 2), (1_500_000_000, "B", 5)]:
            f.write(f'{ns}\t{{"channel":"l2Book","data":{{"coin":"{coin}","time":{bt},"levels":[[],[]]}}}}\n')
    assert chan_of('{"channel":"trades","data":[]}') == "trades" and chan_of('{"x":1}') is None
    assert [r[0] for r in book_rows(p)] == ["A", "A", "A", "B"]
    assert one_per_second(p, os.path.join(d, "s.txt")) == 3       # A@1 s, A@2 s, B@1 s
    print("[RT] selftest PASS: channel, book rows, 1-per-second sample", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    elif sys.argv[1] == "record":
        coins = [c.strip() for c in open(sys.argv[2]) if c.strip()]
        assert len(coins) == 26, len(coins)
        os.makedirs(sys.argv[3], exist_ok=True)
        asyncio.run(record(coins, sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3600))
    else:
        report(sys.argv[2])
