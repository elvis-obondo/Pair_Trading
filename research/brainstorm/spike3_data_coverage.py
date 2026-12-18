"""SPIKE3-DATA step 1-2 (docs/prompts/SPIKE3_DATA_PULL.md): per-source day coverage, the end day END and the GB to read, from the listings
of spike3_data_listing.sh. Reads listings only.

    python3 -I research/brainstorm/spike3_data_coverage.py <listing_dir> <coins26_file> <coins_csv> [first_day]

DAY PRESENT, per raw source (first_day default 20261007, to the last listed day):
  asset_ctxs : asset_ctxs/<day>.csv.lz4 listed. File size is printed but NOT a test: day files range 1-11 MB in ordinary weeks (snapshot
               counts vary; known holes), so a size rule marks normal days partial (first listing 2026-12-18). Snapshot completeness is
               measured from the rows after the pull: the wrapper prints ctx minutes with data per coin per day (checker 2026-12-18).
               A short day (e.g. the END day 20261202, 3.3 MB, the last file) gives blank minutes under the existing rule, never 0.
  l2Book     : every one of the 26 coins has a file in each of the 24 hours (coin-hours 624 of 624). Partial days are printed with their count.
  node fills : all 24 hourly files node_fills_by_block/hourly/<day>/<H>.lz4 listed.
END = the latest day on which all three sources are present. Days before END where a source is absent or partial are listed (they become
  blank minutes, never 0).
OURS: whether ctxs/<day>.parquet, build8/full/<day>_l2.parquet, build2/d3/day/<day>.parquet, build5/full2/<day>_wallet_bin.parquet exist.
SIZE (bytes from the listings): GB to read for the NEW days only (ctxs: days after our ctxs/ last day; l2Book and fills: days after 20261013
  for fills, after our build8/full last day for l2Book) .. END:
  asset_ctxs whole day files; l2Book only the coins of coins.csv (build8_l2.py reads those; same code); node fills whole hourly files.
  Downstream (full-history rerun from each coin's T0): sizes of our existing prefixes the instance reads.
"""
import gzip, os, sys, collections
import pandas as pd

LD, C26, CCSV = sys.argv[1:4]
D0 = sys.argv[4] if len(sys.argv) > 4 else "20261007"
coins26 = [c.strip() for c in open(C26) if c.strip()]
ccsv = pd.read_csv(CCSV)
ccol = "coin" if "coin" in ccsv.columns else ccsv.columns[0]
coins_all = set(ccsv[ccol].astype(str))


def rows(name):
    p = os.path.join(LD, name)
    with (gzip.open(p, "rt") if p.endswith(".gz") else open(p)) as f:
        for l in f:
            q = l.split()
            if len(q) >= 4 and q[2].isdigit():
                yield int(q[2]), q[3]


ctx = {k.split("/")[-1][:8]: s for s, k in rows("arch_asset_ctxs.txt") if k.endswith(".csv.lz4")}
fills = collections.defaultdict(lambda: [0, 0])                                   # day -> [hours, bytes]
for s, k in rows("arch_node_fills.txt"):
    d = k.split("/")[2]; fills[d][0] += 1; fills[d][1] += s
l2h26, l2b_all, l2b26 = collections.defaultdict(set), collections.defaultdict(int), collections.defaultdict(int)
for s, k in rows("arch_l2book.txt.gz"):                                            # market_data/<day>/<H>/l2Book/<COIN>.lz4
    q = k.split("/"); d, h, c = q[1], int(q[2]), q[4].split(".")[0]
    if c in coins_all: l2b_all[d] += s
    if c in coins26: l2h26[d].add((c, h)); l2b26[d] += s
ours = {}
for n, suf in (("ctxs", ".parquet"), ("build8_full", "_l2.parquet"), ("build2_d3", None), ("build5_full2", "_wallet_bin.parquet")):
    got = set()
    for s, k in rows(f"ours_{n}.txt.gz"):
        b = k.split("/")[-1]
        if n == "build2_d3":
            if "/d3/day/" in k and b.endswith(".parquet") and b[:8].isdigit() and len(b) == 16: got.add(b[:8])
        elif b.endswith(suf) and b[:8].isdigit() and len(b) == 8 + len(suf): got.add(b[:8])
    ours[n] = got
    assert got or n != 'ctxs' and n != 'build8_full', f'ours_{n}: no day files in the listing'

last = max(set(ctx) | set(fills) | set(l2h26))
days = pd.date_range(D0, last).strftime("%Y%m%d").tolist()
ok = lambda d: (d in ctx, len(l2h26.get(d, ())) == 26 * 24, fills.get(d, [0])[0] == 24)
print(f"[COV] listing dir {LD}; days {days[0]} .. {days[-1]}; coins26 {len(coins26)}; coins.csv {len(coins_all)}")
print(f"[COV] {'day':8} | ctx arch MB | l2 26-coin hrs /624 | l2 GB (coins.csv) | fills hrs /24 | fills GB | ours: ctxs b8 d3 b5")
for d in days:
    cm = f"{ctx[d]/1e6:11.1f}" if d in ctx else f"{'absent':>11}"
    yn = " ".join("y" if d in ours[n] else "-" for n in ("ctxs", "build8_full", "build2_d3", "build5_full2"))
    print(f"[COV] {d} | {cm} | {len(l2h26.get(d, ())):18d} | {l2b_all.get(d, 0)/1e9:17.2f} | {fills.get(d, [0, 0])[0]:13d} | "
          f"{fills.get(d, [0, 0])[1]/1e9:8.2f} | {yn}")
full = [d for d in days if all(ok(d))]
END = full[-1] if full else None
print(f"[COV] last day per source: asset_ctxs {max(ctx)}; l2Book (any 26-coin file) {max(l2h26)}; node fills (any hour) {max(fills)}")
print(f"[COV] END (latest day all three present in full) = {END}")
if END:
    gaps = [(d, ok(d)) for d in days if d <= END and not all(ok(d))]
    print(f"[COV] days <= END with a source absent or partial: {len(gaps)}")
    for d, o in gaps:
        print(f"[COV]   {d}: asset_ctxs {'ok' if o[0] else 'ABSENT'}; l2Book 26-coin hours {len(l2h26.get(d, ()))}/624; fills hours {fills.get(d, [0])[0]}/24")
    rng = lambda a: [d for d in days if a < d <= END]
    nc, nb, nf = rng(max(ours["ctxs"])), rng(max(ours["build8_full"])), rng("20261013")
    gc_, gb, gf = sum(ctx.get(d, 0) for d in nc) / 1e9, sum(l2b_all.get(d, 0) for d in nb) / 1e9, sum(fills.get(d, [0, 0])[1] for d in nf) / 1e9
    print(f"[SIZE] new days to pull .. END {END}:")
    print(f"[SIZE]   asset_ctxs {nc[0] if nc else '-'} .. {END}: {len(nc)} days, {gc_:.2f} GB")
    print(f"[SIZE]   l2Book (coins.csv) {nb[0] if nb else '-'} .. {END}: {len(nb)} days, {gb:.2f} GB (26 coins only: {sum(l2b26.get(d, 0) for d in nb)/1e9:.2f} GB)")
    print(f"[SIZE]   node fills {nf[0] if nf else '-'} .. {END}: {len(nf)} days, {gf:.2f} GB (read twice: build2 stage 1 and build5)")
for n in ("ctxs", "build8_full", "build2_d2", "build2_d3", "build5_full2", "brainstorm_coins40_in"):
    tot = sum(s for s, _ in rows(f"ours_{n}.txt.gz"))
    print(f"[SIZE] ours {n}: {sum(1 for _ in rows(f'ours_{n}.txt.gz')):,} objects, {tot/1e9:.2f} GB")
