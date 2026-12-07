"""HL-REBUILD1 Part B, instance prep (runs after the mid bar files are placed, before any v1 stage). Rules: research/model/rebuild1_rules.md sections 2, 4b A.

    python -u research/model/diagnostics/rebuild1_prep.py

1. The bar directory user_data/data/hyperliquid/futures holds exactly the mid bar files: {coin}-1m and {coin}-30m for the 197 panel coins (195 + BTC + ETH); sha256 of every file written to
   $REBUILD1_WORK/bars_sha.json (rebuild1_finish.py asserts they are unchanged at the end: nothing in the chain wrote a bar file).
2. The flow directory research/hyperliquid/flow holds the d3 flow tables of exactly those 197 coins (v1 read 206: evmarket.py:50 and master_g9a.py:45 take every flow file; the 9 coins without mids are
   left out so they never load). Printed: old member count (flow files in the d3 copy), new member count.
3. The pair list on the 197 columns equals v1's pair list on the 206 columns minus every pair that touches one of the 9 dropped coins (asserted, order included); pair counts printed.
No S3 access, no vault read.
"""
import glob, hashlib, json, os, shutil, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [os.path.join(ROOT, "research"), os.path.join(ROOT, "research", "dislocation_model")]
W = os.environ.get("REBUILD1_WORK", "/data/rebuild1")
BARS = os.path.join(ROOT, "user_data", "data", "hyperliquid", "futures")
FLOW = os.path.join(ROOT, "research", "hyperliquid", "flow")
FLOW_ALL = os.path.join(W, "flow_all")
DROPPED = {"AI16Z", "LAUNCHCOIN", "MKR", "NEIROETH", "OGN", "OMNI", "REQ", "STG", "kDOGS"}      # the 9 traded coins with no mids (user decision 2026-12-07)


def log(m):
    print(m, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def main():
    t0 = time.time()
    log(f"[PREP] script sha256 {sha(__file__)[:12]}")
    files = sorted(glob.glob(BARS + "/*.feather"))
    coins1 = sorted(os.path.basename(f)[:-len("-1m.feather")] for f in files if f.endswith("-1m.feather"))
    coins30 = sorted(os.path.basename(f)[:-len("-30m.feather")] for f in files if f.endswith("-30m.feather"))
    assert coins1 == coins30 and len(coins1) == 197 and len(files) == 394, (len(files), len(coins1), len(coins30))
    assert "BTC" in coins1 and "ETH" in coins1 and not (DROPPED & set(coins1))
    flow206 = sorted(f[:-8] for f in os.listdir(FLOW_ALL) if f.endswith(".parquet"))
    log(f"[PREP] d3 flow files {len(flow206)}; bar coins {len(coins1)}; flow coins without a mid bar file (the dropped set): {sorted(set(flow206) - set(coins1))}")
    assert set(flow206) - set(coins1) == DROPPED and set(coins1) <= set(flow206)
    os.makedirs(FLOW, exist_ok=True)
    for f in os.listdir(FLOW):
        os.remove(os.path.join(FLOW, f))
    for c in coins1:
        shutil.copy2(os.path.join(FLOW_ALL, f"{c}.parquet"), os.path.join(FLOW, f"{c}.parquet"))
    assert sorted(f[:-8] for f in os.listdir(FLOW)) == coins1
    log(f"[PREP] equal-weight market index members (every flow file, evmarket.py:50): old {len(flow206)}, new {len(coins1)} (BTC and ETH included in both)")
    json.dump(flow206, open(os.path.join(W, "coins206.json"), "w"))
    # pair list
    import universe_panel as UP
    p206, p197 = UP.tradeable_pairs(flow206), UP.tradeable_pairs(coins1)
    exp = [p for p in p206 if p[0] not in DROPPED and p[1] not in DROPPED]
    log(f"[PREP] pairs: v1 list on 206 columns {len(p206):,}; pairs touching a dropped coin {len(p206) - len(exp):,}; list on 197 columns {len(p197):,}")
    assert exp == p197, "the new pair list is not v1's list minus the pairs that touch a dropped coin"
    log("[PREP] asserted: the new pair list equals v1's list minus every pair that touches one of the 9 dropped coins (order included)")
    sh = {os.path.basename(f): sha(f) for f in files}
    json.dump(sh, open(os.path.join(W, "bars_sha.json"), "w"))
    log(f"[PREP] bar directory {BARS}: {len(files)} files, sha256 of each written to {W}/bars_sha.json (combined {hashlib.sha256(json.dumps(sh, sort_keys=True).encode()).hexdigest()[:12]})  [{time.time() - t0:.0f}s]")
    assert "vault_loader" not in sys.modules


if __name__ == "__main__":
    main()
