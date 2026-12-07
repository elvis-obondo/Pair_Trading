"""HL-REBUILD1 Part A: inventory and sizing (read-only; nothing is built, nothing is launched).
Brief: docs/prompts/HL_REBUILD1_EVENTS_ON_MIDS.md.   python -u research/model/diagnostics/rebuild1_sizing.py > research/model/diagnostics/rebuild1_sizing.log

All project data is in S3 only (s3://pair-trading-hl-289869684922). This script touches S3 in three ways, all reads on our own bucket:
  (1) list-objects-v2 on the bucket (metadata: key, size, last-modified);
  (2) master/versions/v1/MANIFEST.json (about 36 KiB) is read in full;
  (3) column reads (pyarrow range reads, not whole files) of master/versions/v1/pair/events.parquet (columns ticker_a, ticker_b,
      entry_time) and master/versions/v1/coin/events.parquet (columns ticker_a, entry_time).
Nothing from any vault label, outcome or score is read: no labels.parquet, no y column. Event ROWS are counted by entry_time only.

Sections and their rules (fixed here):
 1 PIPELINE MAP. A typed stage table (stage, script, runner, tests: the builder's reading of research/dataset/run_chain*.sh and the
   stage docstrings). For every script the file is scanned as text: it exists, its line count, and the tokens it contains from TOKENS.
   "reads closes directly" = the script text contains any of CLOSE_TOKENS; "reads the event set" = it contains events.parquet or
   labels.parquet. Text matching only: a script that builds a path another way is missed (a limit, stated).
 2 COINS. Panel tickers = the 30-minute bar files user_data/data/hyperliquid/futures/<T>-30m.feather in the move manifest (the v1 panel's
   source; the 1-minute closes of the same coins are the build2 cache). Mid-table coins = research/model/logs/profit1/build2_1m_cache/<T>-1m.feather in the move manifest (the FILL1 scope).
   Lost = panel minus mid coins. For each lost coin and for the totals: v1 pair events and coin events with that ticker as leg or coin
   (entry_time before 2026-07-12 00:00 UTC, the search period), and the same for all v1 events; the number of pairs touched.
 3 VAULT. Mid table ends 2026-07-11 (FILL1 scope). Per source prefix in our bucket, the day files for 2026-07-12 and later, from the
   listing only (day-level presence; minute holes need the files). Sources and sizes are listed; the node-fills hours for those days are
   NOT listed here (that bucket is requester-pays: a separate listing, a separate yes).
 4 SIZING per stage. Rows, columns and size of each v1 group file from MANIFEST.json. Memory upper bound = rows x columns x 8 bytes
   (assumed rule: every cell a float64). v1 stage time = the last "[<n>s]" tag in the stage's v1 log, summed over the stage's logs
   (tag present or "not recorded"). S3 input bytes per stage = sum of the listed objects under the stage's input prefixes (the stage's input tags are typed; the bytes are computed: 30m bars and the 1-minute cache from the move manifest, ctxs/ fundinghist/ and the FILL1 mids from the bucket listing, wallet5/oi/l2 from MANIFEST.json["inputs"]; the flow tables are not sized, the log lists the build2/ sub-prefixes instead). Cost rates are ASSUMED and typed here, not looked up: S3 GET 0.0004 USD per 1,000 requests; transfer from S3 to an
   EC2 instance in the same region 0 USD; instance rates below.
 5 RECEIPTS AND TESTS per stage: the v1 test scripts and logs, and whether each reads closes directly (the same text scan), so
   whether it needs a change on mids.
Also printed: the run commands in order that could be chained on one instance.
"""
import collections, hashlib, io, json, os, re, subprocess, sys
import pandas as pd
import pyarrow.fs as pafs
import pyarrow.parquet as pq

ROOT = "/Users/elvisobondo/Pair_Trading"
BUCKET = "pair-trading-hl-289869684922"
REGION = "ap-northeast-1"
MAN = f"{ROOT}/research/model/logs/laptop_to_s3/manifest.tsv"
GAP_DAY = pd.Timestamp("2026-07-12", tz="UTC")
_h = re.search(r'^GAP_DAY\s*=\s*pd\.Timestamp\("([^"]+)"\)', open(f"{ROOT}/research/model/harness.py").read(), re.M)
assert _h and pd.Timestamp(_h.group(1)) == GAP_DAY, "GAP_DAY differs from harness.py"
MID_END = pd.Timestamp("2026-07-11", tz="UTC")
GET_RATE = 0.0004 / 1000          # assumed USD per GET
INSTANCES = [("r6i.4xlarge (16 vCPU, 128 GiB)", 1.34), ("r6i.8xlarge (32 vCPU, 256 GiB)", 2.68)]   # assumed USD per hour, Tokyo on-demand, not looked up
CLOSE_TOKENS = ["-1m.feather", "1m.feather", "bar_file(", "1m close", "closes", "ev_market", "S1m", "lc["]
EVENT_TOKENS = ["events.parquet", "labels.parquet"]
TOKENS = CLOSE_TOKENS + EVENT_TOKENS + ["wallet", "asset_ctxs", "ctxs", "fundinghist", "funding", "build8", "l2", "flowfeat", "build7"]
D = "research/dataset"
# stage, script, runner, tests (typed from run_chain*.sh and the docstrings), input tags (typed: which inputs the stage reads; sizes are computed, see INPUT_SIZE)
STAGES = [
    ("A events (trigger)", [f"{D}/master_events.py"], "run_chain_events (master_chain_events.log)", [f"{D}/master_tests.py"], ["bars30"]),
    ("G0 labels", [f"{D}/master_labels.py"], "master_chain_labels", [], ["bars30","cache1m"]),
    ("G2 hedge quality", [f"{D}/master_g2.py", f"{D}/master_g2b.py"], "master_chain_all*", [f"{D}/master_tests.py", f"{D}/master_tests_g2b.py"], ["bars30","cache1m"]),
    ("G3 history", [f"{D}/master_g3.py"], "run_chain14.sh", [f"{D}/master_tests_g3.py"], []),
    ("G4 coin and time", [f"{D}/master_g4.py"], "master_chain_g4", [f"{D}/master_tests_g4.py"], ["flow","cache1m","ctxs"]),
    ("G5 flow", [f"{D}/master_g5.py", f"{D}/master_g5_run.py"], "run_chain5/6/8.sh", [f"{D}/master_tests_g5.py"], ["flow","wallet5/*","cache1m"]),
    ("G6 wallets", [f"{D}/master_g6.py", f"{D}/master_g6_run.py"], "run_chain10/11/12.sh", [f"{D}/master_tests_g6.py"], ["wallet5/*"]),
    ("G7 derivatives", [f"{D}/master_g7.py", f"{D}/master_oi.py"], "run_chain5.sh", [f"{D}/master_tests_g7.py"], ["oi/*","fundinghist","ctxs"]),
    ("G8 order book", [f"{D}/master_g8.py", f"{D}/master_g8_run.py"], "run_chain18.sh", [f"{D}/master_tests_g8.py"], ["l2/*"]),
    ("G9a market regime", [f"{D}/master_g9a.py"], "run_chain5.sh", [f"{D}/master_tests_g9a.py"], ["cache1m","flow"]),
    ("release checks and freeze", [f"{D}/master_release_checks.py", f"{D}/master_manifest.py"], "run_chain18.sh", [], []),
    ("y_taker target", ["research/model/diagnostics/s2_target_build.py", "research/model/diagnostics/s2_target_lib.py"], "python s2_target_build.py", ["research/model/diagnostics/s2_target_tests.py"], ["fill1","ctxs","fundinghist"]),
]
V1_LOGS = {"A events (trigger)": ["master_events"], "G0 labels": ["master_labels"], "G2 hedge quality": ["master_g2", "master_g2b"], "G3 history": ["master_g3"],
           "G4 coin and time": ["master_g4"], "G5 flow": ["master_g5"], "G6 wallets": ["master_g6"], "G7 derivatives": ["master_g7", "master_oi_level"],
           "G8 order book": ["master_g8"], "G9a market regime": ["master_g9a"], "release checks and freeze": ["master_release_checks"], "y_taker target": []}
GROUP_FILES = {"A events (trigger)": ["events", "events_y"], "G0 labels": ["labels"], "G2 hedge quality": ["g2", "g2b"], "G3 history": ["g3"], "G4 coin and time": ["g4"],
               "G5 flow": ["g5_a", "g5_b", "g5_net", "g5_shape"], "G6 wallets": ["g6_a", "g6_b", "g6_net"], "G7 derivatives": ["g7"], "G8 order book": ["g8"], "G9a market regime": ["g9a"]}


def log(s=""):
    print(s, flush=True)


def scan(rel):
    p = f"{ROOT}/{rel}"
    if not os.path.isfile(p):
        return None
    t = open(p, errors="ignore").read()
    return len(t.splitlines()), {k: t.count(k) for k in TOKENS if k in t}


def list_bucket():
    r = subprocess.run(["aws", "s3api", "list-objects-v2", "--bucket", BUCKET, "--region", REGION, "--output", "json"], capture_output=True, check=True)
    return [(o["Key"], o["Size"], o["LastModified"]) for o in json.loads(r.stdout).get("Contents", [])]


def main():
    log(f"[RB1] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; read-only; S3 reads: bucket listing, MANIFEST.json, column reads of v1 events (pair: ticker_a ticker_b entry_time; coin: ticker_a entry_time)")
    objs = list_bucket()
    log(f"[RB1] bucket listing {len(objs)} objects, {sum(o[1] for o in objs)/1e9:.3f} GB")
    s3 = pafs.S3FileSystem(region=REGION)

    # ---- 1 pipeline map
    log("[RB1] ===== 1 PIPELINE MAP (v1 stages; text scan of each script) =====")
    log(f"[RB1] close tokens: {CLOSE_TOKENS}; event-set tokens: {EVENT_TOKENS}; all matched tokens are printed with counts")
    for st, scripts, runner, tests, _ in STAGES:
        direct = events = False
        for sc in scripts:
            r = scan(sc)
            if r is None:
                log(f"[RB1] {st}: {sc} NOT FOUND"); continue
            n, tk = r
            d = any(k in tk for k in CLOSE_TOKENS); e = any(k in tk for k in EVENT_TOKENS)
            direct |= d; events |= e
            log(f"[RB1] {st}: {sc} ({n} lines); closes directly {'yes' if d else 'no'}; reads event set {'yes' if e else 'no'}; tokens {tk}")
        log(f"[RB1]   runner: {runner}; recompute on mids: yes (event times change); reads closes: direct {'yes' if direct else 'no'}, through the event set {'yes' if events else 'no'}")

    # ---- 2 coins
    log("[RB1] ===== 2 COINS =====")
    man = pd.read_csv(MAN, sep="\t")
    panel = sorted(re.match(r".*/([^/]+)-30m\.feather$", p).group(1) for p in man.path if p.startswith("user_data/data/hyperliquid/futures/") and p.endswith("-30m.feather"))
    mids = sorted(re.match(r".*/([^/]+)-1m\.feather$", p).group(1) for p in man.path if p.startswith("research/model/logs/profit1/build2_1m_cache/") and p.endswith("-1m.feather"))
    lost = sorted(set(panel) - set(mids)); extra = sorted(set(mids) - set(panel))
    log(f"[RB1] panel tickers (30m bar files) {len(panel)}; mid-table coins (build2 1m cache) {len(mids)}; lost {len(lost)}: {lost}; in mids but not in panel files {len(extra)}: {extra}")
    pe = pq.read_table(f"{BUCKET}/master/versions/v1/pair/events.parquet", columns=["ticker_a", "ticker_b", "entry_time"], filesystem=s3).to_pandas()
    ce = pq.read_table(f"{BUCKET}/master/versions/v1/coin/events.parquet", columns=["ticker_a", "entry_time"], filesystem=s3).to_pandas()
    for nm, e in (("pair", pe), ("coin", ce)):
        e["entry_time"] = pd.to_datetime(e["entry_time"], utc=True)
    nv = int((pe.entry_time >= GAP_DAY).sum()); ncv = int((ce.entry_time >= GAP_DAY).sum())
    log(f"[RB1] v1 events (all rows): pair {len(pe):,}, coin {len(ce):,}; rows at or after 2026-07-12 (gap day and vault, counted by entry_time only, nothing else read): pair {nv:,}, coin {ncv:,}")
    pe = pe[pe.entry_time < GAP_DAY]; ce = ce[ce.entry_time < GAP_DAY]
    log(f"[RB1] search period (entry_time before 2026-07-12): pair events {len(pe):,}, coin events {len(ce):,}; pair tickers {len(set(pe.ticker_a) | set(pe.ticker_b))}, coin-unit tickers {ce.ticker_a.nunique()}")
    ls = set(lost)
    pt = pe[pe.ticker_a.isin(ls) | pe.ticker_b.isin(ls)]; ct = ce[ce.ticker_a.isin(ls)]
    pairs_all = pe[["ticker_a", "ticker_b"]].drop_duplicates(); pairs_t = pt[["ticker_a", "ticker_b"]].drop_duplicates()
    log(f"[RB1] pair events touching a lost coin: {len(pt):,} of {len(pe):,} = {len(pt)/max(len(pe),1):.4%}; pairs touched {len(pairs_t):,} of {len(pairs_all):,}")
    log(f"[RB1] coin events on a lost coin: {len(ct):,} of {len(ce):,} = {len(ct)/max(len(ce),1):.4%}")
    for c in lost:
        a = int(((pe.ticker_a == c) | (pe.ticker_b == c)).sum()); b = int((ce.ticker_a == c).sum())
        log(f"[RB1]   {c}: pair events {a:,}, coin events {b:,}")
    log("[RB1] note: the coin unit also uses the equal-weight index of all live coins (ev_market); dropping coins changes the index (not measured here)")

    # ---- 3 vault
    log("[RB1] ===== 3 VAULT: what a mid table for days after 2026-07-11 would need (listing only) =====")
    day = re.compile(r"(20\d{6})")
    src = collections.OrderedDict([("ctxs/", "ctxs/"), ("build8/ daily l2 tables", "build8/"), ("build5/full2 wallet tables", "build5/full2/"), ("build7 oi", "build7/"),
                                   ("profit1_cleaned_vault price (1m closes, vault days)", "profit1_cleaned_vault/price/"), ("fundinghist/", "fundinghist/")])
    for nm, pre in src.items():
        sel = [(k, s) for k, s, _ in objs if k.startswith(pre)]
        days = collections.defaultdict(int)
        for k, s in sel:
            m = day.search(k.split("/")[-1])
            if m:
                days[m.group(1)] += s
        late = {d: b for d, b in days.items() if d >= "20260712"}
        if days:
            log(f"[RB1] {nm}: {len(sel)} objects, {sum(s for _, s in sel)/1e9:.3f} GB; day-stamped files {len(days)}, first {min(days)} last {max(days)}; "
                f"days from 20260712: {len(late)} ({sum(late.values())/1e9:.3f} GB)")
        else:
            log(f"[RB1] {nm}: {len(sel)} objects, {sum(s for _, s in sel)/1e9:.3f} GB; per-coin files, dates not in the key names: coverage after 2026-07-11 unknown from the listing")
    log("[RB1] a vault mid table needs the same three sources as FILL1: ctxs day files (real mid), G8/l2 rows (real mid), node-fills hours for the synthetic fill; the hole map, the node-fills hour list "
        "and their cost need a listing of hl-mainnet-node-data (requester-pays) and a read of the ctxs files: not done here")

    # ---- 4 sizing
    log("[RB1] ===== 4 SIZING PER STAGE =====")
    mf = json.loads(s3.open_input_stream(f"{BUCKET}/master/versions/v1/MANIFEST.json").readall())
    files = mf["files"]
    tot_s = 0.0
    mi = mf.get("inputs", {})
    pre = lambda *ps: [(k, sz) for k, sz, _ in objs for q in ps if k.startswith(q)]
    mt = lambda *ps: [(r.path, r["size"]) for _, r in man.iterrows() for q in ps if r.path.startswith(q)]
    INPUT_SIZE = {   # tag -> (objects, bytes), all computed from the listing, the move manifest or MANIFEST.json["inputs"]
        "bars30": (lambda x: (len(x), sum(b for _, b in x)))(mt("user_data/data/hyperliquid/futures/")),
        "cache1m": (lambda x: (len(x), sum(b for _, b in x)))(mt("research/model/logs/profit1/build2_1m_cache/")),
        "ctxs": (lambda x: (len(x), sum(b for _, b in x)))(pre("ctxs/")),
        "fundinghist": (lambda x: (len(x), sum(b for _, b in x)))(pre("fundinghist/")),
        "fill1": (lambda x: (len(x), sum(b for _, b in x)))(pre("laptop/research/model/logs/fill1/")),
        "wallet5/*": (mi.get("wallet5/*", {}).get("files"), mi.get("wallet5/*", {}).get("bytes")),
        "oi/*": (mi.get("oi/*", {}).get("files"), mi.get("oi/*", {}).get("bytes")),
        "l2/*": (mi.get("l2/*", {}).get("files"), mi.get("l2/*", {}).get("bytes")),
        "flow": (None, None),
    }
    log("[RB1] v1 MANIFEST.json inputs recorded for: " + ", ".join(f"{k} {v['files']} files {v['bytes']/1e9:.3f} GB" for k, v in mi.items()) + "")
    b2 = collections.defaultdict(lambda: [0, 0])
    for k, sz, _ in objs:
        if k.startswith("build2/"):
            q = "/".join(k.split("/")[:3]); b2[q][0] += 1; b2[q][1] += sz
    log("[RB1] build2/ sub-prefixes (the flow tables live in one of these; which one the v1 flow reader used is NOT resolved by this script): " + "; ".join(f"{q} {n} objects {b/1e9:.1f} GB" for q, (n, b) in sorted(b2.items())))
    for st, scripts, runner, tests, ins in STAGES:
        rows = []
        for g in GROUP_FILES.get(st, []):
            for u in ("pair", "coin"):
                e = files.get(f"{u}/{g}.parquet") or files.get(f"{u}/{g}.npz")
                if e:
                    rows.append((u, g, e.get("rows"), e.get("columns"), e["size"]))
        sec = 0.0; found = False
        for lg in V1_LOGS.get(st, []):
            p = f"{ROOT}/research/dataset/logs/{lg}.log"
            if os.path.isfile(p):
                tags = re.findall(r"\[(\d+)s\]", open(p, errors="ignore").read())
                if tags:
                    sec += int(tags[-1]); found = True
        known = [(t, INPUT_SIZE[t]) for t in ins if INPUT_SIZE[t][1] is not None]
        pre_n = sum(n for _, (n, b) in known); pre_b = sum(b for _, (n, b) in known)
        unres = [t for t in ins if INPUT_SIZE[t][1] is None]
        log(f"[RB1] {st}: v1 output files " + "; ".join(f"{u}/{g} rows {r:,} cols {c} {sz/1e9:.2f} GB mem<= {r*c*8/1e9:.1f} GB" if r else f"{u}/{g} {sz/1e9:.2f} GB" for u, g, r, c, sz in rows))
        log(f"[RB1]   v1 time (last [Ns] tag in the stage log(s)): {f'{sec:.0f} s' if found else 'not recorded in the v1 logs'}; inputs {ins}: sized {pre_n} objects, {pre_b/1e9:.3f} GB ({', '.join(f'{t} {b/1e9:.3f} GB' for t, (n, b) in known)}); not sized here: {unres or 'none'}; GET cost of the sized part at assumed rate {pre_n*GET_RATE:.4f} USD")
        tot_s += sec
    big = max(((r * c * 8, u, g) for st in GROUP_FILES for g in GROUP_FILES[st] for u in ("pair",) for e in [files.get(f"{u}/{g}.parquet")] if e for r, c in [(e.get("rows") or 0, e.get("columns") or 0)]), default=(0, "", ""))
    log(f"[RB1] largest pair-unit group file in memory (rows x cols x 8 B, assumed): {big[1]}/{big[2]} {big[0]/1e9:.1f} GB; recorded v1 stage time summed {tot_s:.0f} s = {tot_s/3600:.2f} h (stages with no tag count 0, so this is a floor)")
    for nm, rate in INSTANCES:
        log(f"[RB1]   assumed instance {nm} at {rate} USD/h: {tot_s/3600*rate:.2f} USD for the recorded time (floor); S3 transfer to an instance in the same region assumed 0 USD")
    npr = collections.defaultdict(list)
    for f in sorted(os.listdir(f"{ROOT}/research/dataset")):
        if f.startswith("run_chain") and f.endswith(".sh"):
            for v in re.findall(r"NPROC=(\d+)", open(f"{ROOT}/research/dataset/{f}").read()):
                npr[int(v)].append(f)
    log("[RB1] NPROC values in research/dataset/run_chain*.sh (read from the files): " + "; ".join(f"NPROC={v} in {len(set(fs))} files ({', '.join(sorted(set(fs)))})" for v, fs in sorted(npr.items())))
    c5 = re.findall(r"master_[a-z0-9_]+\.py", open(f"{ROOT}/research/dataset/run_chain5.sh").read())
    log("[RB1] run_chain5.sh runs these scripts in order in one shell script (read from the file): " + ", ".join(c5) + "; the same chaining works on one instance")

    # ---- 5 receipts and tests
    log("[RB1] ===== 5 RECEIPTS AND TESTS PER STAGE =====")
    for st, scripts, runner, tests, _ in STAGES:
        for t in tests:
            r = scan(t)
            if r is None:
                log(f"[RB1] {st}: {t} NOT FOUND"); continue
            n, tk = r
            log(f"[RB1] {st}: {t} ({n} lines); reads closes directly {'yes' if any(k in tk for k in CLOSE_TOKENS) else 'no'}; reads event set {'yes' if any(k in tk for k in EVENT_TOKENS) else 'no'}; tokens {tk}")
    logs = sorted(f for f in os.listdir(f"{ROOT}/research/dataset/logs") if f.startswith("master_tests_") or f in ("master_release_checks.log", "master_known.log"))
    log(f"[RB1] v1 test and receipt logs on disk: {len(logs)}: {logs}")
    assert "vault_loader" not in sys.modules
    log("[RB1] check: vault_loader not imported; no vault label or outcome was read")


if __name__ == "__main__":
    main()
