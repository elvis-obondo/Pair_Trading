"""HL-DATA1 PART B: does real data exist for the holes? S3 LISTINGS only (no download of archive data), plus the 3-day ctxs sample read. Brief: docs/prompts/HL_DATA1_HOLES_AND_SYNTHETIC.md (Part B, and the
planner's 2026-11-25 instruction to include the 3-day ctxs sample read here). DIAGNOSTIC: builds nothing, changes no saved file. The vault label file is never opened; vault_loader is never imported.
Any S3 request needs the user's own yes in the builder's chat; this script is not to be run before that yes.

WHAT IT LISTS (requests are counted and printed per bucket)
  1. l2Book archive s3://hyperliquid-archive/market_data/{day}/{hour}/l2Book/{COIN}.lz4 (requester pays, us-east-1), for
     (a) the days with no G8 slim file in 2025-05-25 .. 2026-07-11 (found from the local g8_slim folder, asserted to be the 15 days of the brief): one paginated listing of market_data/{day}/ per day;
     (b) 10 sampled hours in each of 2025-10 and 2025-11: 10 hours evenly spaced in time among the month's hours with a high hole rate (rule below), one listing of market_data/{day}/{hour}/l2Book/ per hour.
  2. node fills s3://hl-mainnet-node-data (requester pays, ap-northeast-1): NOT re-listed. The saved listing research/hyperliquid/logs/build2_listing.txt (taken 2026-10-14, every file of the bucket's
     node_fills/hourly and node_fills_by_block/hourly prefixes) is read locally for the same days and hours; the date of that listing is printed.
  3. ctxs sample: s3://pair-trading-hl-289869684922/ctxs/{day}.parquet (our bucket) for 3 days before 2025-12-20, fixed: 2025-06-15, 2025-09-15, 2025-11-10 (two clean months and one hole month). One listing per day (the key
     and its size), then the 3 files are downloaded to research/model/logs/data1/ (data, never committed) and read: rows, coins, coin-minutes with mid_px > 0 against coins x 1,440, exact-minute rows only.
SAMPLING RULE (hours; local, G8 slim only, because ctxs starts 2025-12-20): for each hour of 2025-10 and 2025-11 on a day that HAS a G8 slim file, missing share = 1 - (G8 good rows in the hour: mid > 0, not crossed,
  coin in the build2 cache, minute inside the coin's first..last bar span) / (in-scope coin-minutes of the hour from the spans). High hole rate = missing share >= 50%. The sample = 10 hours evenly spaced in time (np.linspace over the sorted list) among those hours of the month; fewer if there are fewer. (The first draft took the 10 highest shares: all ties at 100%, which gave 10 consecutive hours of one day.)
MODE    `--local-only` stops before the first S3 request (used to check the local part and print the sampled hours).
PRINTS  per day / hour: which files exist (hours present out of 24, files per hour min / median / max, total size); for the sampled hours the file counts beside the number of coins in scope; the node-fill hours present in
  each format; the ctxs sample result; request counts per bucket and the bytes downloaded.
"""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import size1_dislocation as S1D  # noqa: E402

log, sha = S1D.log, S1D.sha
T = S1D.T
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
RAW = os.path.join(MODEL, "logs", "data1") + os.sep
LISTING = os.path.join(os.path.dirname(MODEL), "hyperliquid", "logs", "build2_listing.txt")
D0, D1 = pd.Timestamp("2025-05-25", tz="UTC"), pd.Timestamp("2026-07-11", tz="UTC")
BASE = int(D0.value // 60_000_000_000)
KNOWN_ABSENT = (["2025-10-%02d" % d for d in range(17, 23)] + ["2025-11-%02d" % d for d in range(18, 26)] + ["2026-07-08"])
CTX_DAYS = ["20250615", "20250915", "20251110"]
BUCKET_L2, BUCKET_OURS = "hyperliquid-archive", "pair-trading-hl-289869684922"
N_REQ = {"l2": 0, "ours": 0}
BYTES = {"ours": 0}


def paged(s3, bucket, prefix, kind, requester):
    keys = []
    kw = {"Bucket": bucket, "Prefix": prefix}
    if requester:
        kw["RequestPayer"] = "requester"
    for pg in s3.get_paginator("list_objects_v2").paginate(**kw):
        N_REQ[kind] += 1
        keys += [(o["Key"], o["Size"]) for o in pg.get("Contents", [])]
    return keys


def summarise(keys, tag):
    """per hour: files; keys are market_data/{day}/{hour}/l2Book/{COIN}.lz4"""
    by = {}
    for k, s in keys:
        p = k.split("/")
        if len(p) >= 5 and p[3] == "l2Book":
            by.setdefault(int(p[2]), []).append(s)
    if not by:
        return f"{tag}: no l2Book files"
    cnt = [len(v) for v in by.values()]
    return (f"{tag}: hours present {len(by)} of 24; files per hour min {min(cnt)} / median {int(np.median(cnt))} / max {max(cnt)}; total {sum(sum(v) for v in by.values()) / 1e6:,.1f} MB; "
            f"hours missing {sorted(set(range(24)) - set(by))}")


def main():
    import boto3
    log(f"[DATA1B] script sha256 {sha(__file__)}")
    # ---- days with no G8 slim file
    have = {f[:8] for f in os.listdir(S2 + "g8_slim") if f.endswith(".parquet")}
    days = [(D0 + pd.Timedelta(days=i)) for i in range((D1 - D0).days + 1)]
    absent = [d.strftime("%Y-%m-%d") for d in days if d.strftime("%Y%m%d") not in have]
    assert absent == KNOWN_ABSENT, f"days with no G8 slim file differ from the brief's 15: {absent}"
    log(f"[DATA1B] days with no G8 slim file in {D0.date()} .. {D1.date()}: {len(absent)} = {', '.join(absent)}")
    # ---- sampled hours (local)
    files = sorted(f for f in os.listdir(T + "build2_1m_cache") if f.endswith("-1m.feather"))
    coins = [f[:-len("-1m.feather")] for f in files]
    cid = {c: i for i, c in enumerate(coins)}
    first = np.zeros(len(coins), np.int64)
    last = np.zeros(len(coins), np.int64)
    for c, f in zip(coins, files):
        d = pd.read_feather(T + "build2_1m_cache/" + f, columns=["date"])
        m = d["date"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[m]").astype(np.int64)
        first[cid[c]], last[cid[c]] = int(m.min()), int(m.max())
    sampled = []
    for ym in ("2025-10", "2025-11"):
        dts = [d for d in days if d.strftime("%Y-%m") == ym and d.strftime("%Y%m%d") in have]
        hs0 = np.array([(int(d.value // 60_000_000_000) + 60 * h) for d in dts for h in range(24)], np.int64)
        real = np.zeros(len(hs0), np.int64)
        idx = {int(v): i for i, v in enumerate(hs0)}
        for d in dts:
            g = pq.read_table(S2 + "g8_slim/" + d.strftime("%Y%m%d") + ".parquet", columns=["coin", "minute", "mid", "crossed"]).to_pandas()
            c_ = g["coin"].map(cid)
            mn = g["minute"].to_numpy().astype(np.int64)
            ok = c_.notna().to_numpy() & (g["mid"].to_numpy(float) > 0) & (g["crossed"].to_numpy() == 0)
            ci = c_.to_numpy()[ok].astype(np.int64)
            mn = mn[ok]
            ok2 = (mn >= first[ci]) & (mn <= last[ci])
            hs = (mn[ok2] // 60) * 60
            for h_, n_ in zip(*np.unique(hs, return_counts=True)):
                real[idx[int(h_)]] += n_
        ins = np.array([int(np.clip(np.minimum(last + 1, h + 60) - np.maximum(first, h), 0, 60).sum()) for h in hs0])
        share = np.where(ins > 0, 1.0 - real / np.maximum(ins, 1), 0.0)
        high = np.flatnonzero(share >= 0.5)                       # high hole rate: at least half of the in-scope coin-minutes have no real G8 mid
        top = high[np.round(np.linspace(0, len(high) - 1, min(10, len(high)))).astype(int)] if len(high) else np.array([], int)   # 10 evenly spaced in time among them
        hdays = sorted({pd.Timestamp(int(hs0[i]) * 60, unit="s", tz="UTC").strftime("%m-%d") for i in high})
        log(f"[DATA1B] {ym}: hours with missing share >= 50% on days that have a G8 file: {len(high)} of {len(hs0)} hours, on days {', '.join(hdays)}")
        for i in sorted(top, key=lambda i: hs0[i]):
            sampled.append((pd.Timestamp(int(hs0[i]) * 60, unit="s", tz="UTC"), float(share[i]), int(ins[i])))
        log(f"[DATA1B] sampled hours {ym} (10 evenly spaced in time among the hours with missing share >= 50%): "
            + "; ".join(f"{pd.Timestamp(int(hs0[i]) * 60, unit='s', tz='UTC').strftime('%m-%d %H')}h {100 * share[i]:.1f}% of {int(ins[i]):,} coin-min" for i in sorted(top, key=lambda i: hs0[i])))
    # ---- node fills, from the saved listing
    nf = {}
    for l in open(LISTING):
        p = l.split()
        if len(p) < 4:
            continue
        k = p[3].split("/")
        fmt = "old" if k[0] == "node_fills" else "block"
        nf.setdefault((fmt, k[2]), {})[int(k[3].split(".")[0])] = int(p[2])
    stamp = open(LISTING).readline().split()[0]
    log(f"[DATA1B] node fills: read from the saved listing {os.path.relpath(LISTING, os.path.dirname(MODEL))} (sha256 {sha(LISTING)}, first line dated {stamp}, last line dated {open(LISTING).read().splitlines()[-1].split()[0]}); no S3 request made for it")

    def nf_line(day):
        out = []
        for fmt, nm in (("block", "node_fills_by_block"), ("old", "node_fills")):
            h = nf.get((fmt, day), {})
            out.append(f"{nm}: {len(h)} of 24 hours" + (f" ({sum(h.values()) / 1e6:,.0f} MB lz4; missing {sorted(set(range(24)) - set(h))})" if h else ""))
        return "; ".join(out)

    if "--local-only" in sys.argv:       # the local part only (days, sampled hours, saved node-fills listing): no S3 request is made
        log("[DATA1B] --local-only: stopped before any S3 request")
        return
    # ---- S3 listings
    s3 = boto3.client("s3", region_name="us-east-1")
    log("[DATA1B] ===== 1. l2Book archive (s3://hyperliquid-archive/market_data/) for the 15 days with no G8 slim file =====")
    for dd in absent:
        day = dd.replace("-", "")
        keys = paged(s3, BUCKET_L2, f"market_data/{day}/", "l2", True)
        log(f"[DATA1B]   {dd}: {summarise(keys, 'l2Book')}; {nf_line(day)}")
    log("[DATA1B] ===== 2. l2Book archive for the 20 sampled hours =====")
    n_coin = len(coins)
    for ts, sh, ins in sampled:
        day, h = ts.strftime("%Y%m%d"), ts.hour
        keys = paged(s3, BUCKET_L2, f"market_data/{day}/{h}/l2Book/", "l2", True)
        hh = nf.get(("block", day), {}).get(h) is not None or nf.get(("old", day), {}).get(h) is not None
        log(f"[DATA1B]   {ts.strftime('%Y-%m-%d %H')}h (missing real mids {100 * sh:.1f}% of {ins:,} in-scope coin-minutes): l2Book files {len(keys)} ({sum(s for _, s in keys) / 1e6:,.1f} MB), coins in scope {int((ins / 60) + 0.5)}; node fills file for the hour: {'yes' if hh else 'NO'}")
    # ---- ctxs sample (our bucket)
    log("[DATA1B] ===== 3. ctxs sample days before 2025-12-20 (our bucket, s3://pair-trading-hl-289869684922/ctxs/) =====")
    os.makedirs(RAW, exist_ok=True)
    s3o = boto3.client("s3", region_name="ap-northeast-1")
    for day in CTX_DAYS:
        keys = paged(s3o, BUCKET_OURS, f"ctxs/{day}", "ours", False)
        if not keys:
            log(f"[DATA1B]   {day}: NOT in the bucket")
            continue
        key, size = keys[0]
        path = RAW + f"ctxs_{day}.parquet"
        s3o.download_file(BUCKET_OURS, key, path)
        N_REQ["ours"] += 1
        BYTES["ours"] += size
        p = pd.read_parquet(path, columns=["time", "coin", "mid_px"])
        on = (p["time"].dt.second == 0) & (p["time"].dt.microsecond == 0)
        good = on & (p["mid_px"] > 0)
        nco = p["coin"].astype(str).nunique()
        log(f"[DATA1B]   {day}: {key} ({size / 1e6:,.1f} MB); rows {len(p):,}; coins {nco}; exact-minute rows with mid_px > 0 {int(good.sum()):,} = {100 * good.sum() / (nco * 1440):.2f}% of coins x 1,440; "
            f"rows with mid_px missing or <= 0 {int((~(p['mid_px'] > 0)).sum()):,}")
    log(f"[DATA1B] ===== REQUESTS =====")
    log(f"[DATA1B] list requests (pages) to hyperliquid-archive {N_REQ['l2']} (requester pays); requests to our bucket {N_REQ['ours']} (3 listings + 3 downloads, {BYTES['ours'] / 1e6:,.1f} MB); no archive file was downloaded")
    assert "vault_loader" not in sys.modules
    log("[DATA1B] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
