"""HL-YTAKER2 sizing (print only; no S3 access, no data file read). Brief: docs/prompts/HL_YTAKER2_BRIEF.md; rules: research/model/ytaker2_rules.md.

Reads only local text records and prints what the build needs: event counts per set, input sizes, memory and runtime estimates, disk. Every figure is read or computed from the files named in the log lines.
  - event counts per set: the 'pair: train / test / vault' line of each set's rebuild1_finish.log (logs/rebuild1_v2/work, logs/betawin1/b7d/work, logs/betawin1/b14d/work)
  - the old (v1) build's run time and event count: diagnostics/s2_target_build.log ('total ...s', the 'wrote' lines)
  - input sizes: research/model/logs/laptop_to_s3/manifest.tsv (size in bytes of the objects already in S3): FILL1 mids, G8 slim, fundinghist_cache; G8 slim manifest json; rows of the B1 extension from logs/rebuild1_v2/work/rebuild1_midbars.log
  - events pulls: the local-copy sizes printed by corner_viewD.log (events_cols = event_id, tickers, entry_time, z, mu, sigma; events_beta = event_id, beta; events_summary of view A) for the three sets; the 9 needed columns are
    ESTIMATED as events_cols + beta + one more beta-sized column (alpha); the vault side as the search side x (vault events / search events) from the finish logs
  - memory: arithmetic on the dense per-coin-minute matrices of the build (axis days x coins x bytes per cell); the coin count is the number of fundinghist files in the manifest (195)
  - DESIGN (checker finding 1, option b): the availability stage + hard stops run once per set keeping only counts; stage 3 re-runs the availability stage per set (asserted to give the same counts) and then computes y. One set is in memory
    at a time. Run time = 2 x the old stage-1 time per event; memory = one set.
ESTIMATES are labelled ESTIMATE. The extension tables' size (rebuild1/mids_ext/) is not in the local manifest: it is ESTIMATED from the G8 slim bytes per row.
"""
import json
import os
import re
import shutil

import pandas as pd

REPO = "/Users/elvisobondo/Pair_Trading"
M = f"{REPO}/research/model"
SETS = {"v2": f"{M}/logs/rebuild1_v2/work/rebuild1_finish.log", "v2_b7d": f"{M}/logs/betawin1/b7d/work/rebuild1_finish.log", "v2_b14d": f"{M}/logs/betawin1/b14d/work/rebuild1_finish.log"}
D0, D1 = pd.Timestamp("2025-06-01"), pd.Timestamp("2026-10-15")


def log(s=""):
    print(f"[YT2-SIZING] {s}", flush=True)


def num(s):
    return int(s.replace(",", ""))


def main():
    ev = {}
    for k, p in SETS.items():
        t = [l for l in open(p) if "pair: train / test / vault =" in l]
        assert len(t) == 1, p
        a, b, c = (num(x) for x in re.search(r"= ([\d,]+) / ([\d,]+) / ([\d,]+)", t[0]).groups())
        ev[k] = (a, b, c)
        log(f"{k}: finish log {os.path.relpath(p, REPO)}: train {a:,}, test {b:,}, vault {c:,}; search (train + test) {a + b:,}; all {a + b + c:,}")
    tot = sum(sum(v) for v in ev.values())
    log(f"events over the three sets (search + vault): {tot:,}")

    old = open(f"{M}/diagnostics/s2_target_build.log").read()
    t_old = re.search(r"total (\d+)s", old)
    w = re.findall(r"wrote logs/s2/(\S+): ([\d,]+) rows, (\d+) MB", old)
    n_old = sum(num(x[1]) for x in w)
    log(f"old v1 build (s2_target_build.log): {n_old:,} events (search + vault), total {int(t_old.group(1))} s ({int(t_old.group(1)) / n_old * 1e6:.1f} s per million events, loading included); output {', '.join(f'{x[0]} {x[2]} MB' for x in w)}")
    per_m = int(t_old.group(1)) / n_old * 1e6
    # old stage-1 speed: per period, the last progress line 'stage 1 <period>: done / total events, Ns'
    s1 = {}
    for m_ in re.finditer(r"stage 1 (search test months|search other months|vault): ([\d,]+) / ([\d,]+) events, (\d+)s", old):
        s1[m_.group(1)] = (num(m_.group(2)), num(m_.group(3)), int(m_.group(4)))
    assert set(s1) == {"search test months", "search other months", "vault"}
    t_s1 = sum(tt / d * n for d, n, tt in s1.values())
    ev_s1 = sum(n for d, n, tt in s1.values())
    r_s1 = t_s1 / ev_s1 * 1e6
    log(f"old build stage 1 (availability), from the last progress line of each period: {ev_s1:,} events in about {t_s1:.0f} s = {r_s1:.1f} s per million; the rest of the old run (loading, stage 2, receipts, writing) {int(t_old.group(1)) - t_s1:.0f} s")
    one_pass = tot * r_s1 / 1e6
    log(f"ESTIMATE run time, DESIGN (b): stage 1 twice (counts and stops, then per set with y) = 2 x {tot:,} x {r_s1:.1f} s per million = {2 * one_pass / 60:.0f} min, plus the old run's non-stage-1 time per set ({int(t_old.group(1)) - t_s1:.0f} s x 3 sets = {3 * (int(t_old.group(1)) - t_s1) / 60:.0f} min, an upper bound: the matrices load once) = about {(2 * one_pass + 3 * (int(t_old.group(1)) - t_s1)) / 60:.0f} min at most; with one stage 1 only it would be {(one_pass + 3 * (int(t_old.group(1)) - t_s1)) / 60:.0f} min")

    man = pd.read_csv(f"{M}/logs/laptop_to_s3/manifest.tsv", sep="\t")
    for nm, key in (("FILL1 day tables", "research/model/logs/fill1/mids/"), ("G8 slim day files", "research/model/logs/s2/g8_slim/"), ("fundinghist files", "research/model/logs/profit1/fundinghist_cache/")):
        s = man[man.path.str.startswith(key)]
        log(f"input {nm}: {len(s)} objects, {s['size'].sum() / 1e9:.2f} GB (manifest; S3 keys from the manifest's own column: {s.iloc[0, -1]} ...)")
    gm = json.load(open(f"{M}/logs/s2/g8_slim_manifest.json"))
    mb = open(f"{M}/logs/rebuild1_v2/work/rebuild1_midbars.log").read()
    ext = re.search(r"B1: (\d+) ext day tables written to \S+ \(([\d,]+) rows", mb)
    bpr = int(gm["bytes"]) / int(gm["rows"])
    log(f"input B1 extension tables (rebuild1/mids_ext/): {ext.group(1)} day tables, {num(ext.group(2)):,} rows (rebuild1_midbars.log); ESTIMATE {num(ext.group(2)) * bpr / 1e9:.2f} GB at the G8 slim's {bpr:.1f} bytes per row ({gm['rows']:,} rows, {gm['bytes'] / 1e9:.2f} GB)")
    nf = len(man[man.path.str.startswith("research/model/logs/profit1/fundinghist_cache/")])
    vd = open(f"{M}/diagnostics/corner_viewD.log").read()
    def vsize(ds, kind):
        m_ = re.search(rf"\[VIEW D\] {ds}: local copy \S+/{kind}\.parquet\s+size ([\d,]+) bytes", vd)
        return num(m_.group(1))
    ev_in = {}
    for k in SETS:
        c_, b_, su_ = vsize(k, "events_cols"), vsize(k, "events_beta"), vsize(k, "events_summary")
        a_, b2_, v_ = ev[k]
        search9 = c_ + 2 * b_                      # events_cols + beta + alpha (alpha ESTIMATED as beta-sized)
        vault9 = search9 * v_ / (a_ + b2_)
        ev_in[k] = (search9, vault9, su_)
        log(f"{k}: pulled sizes (corner_viewD.log): events_cols {c_ / 1e6:.0f} MB, events_beta {b_ / 1e6:.0f} MB, events_summary {su_ / 1e6:.0f} MB; ESTIMATE the 9 columns of the search events file {search9 / 1e6:.0f} MB (cols + beta + alpha as beta-sized), vault side x {v_ / (a_ + b2_):.3f} = {vault9 / 1e6:.0f} MB, summaries (search file as a whole; the vault summary scaled the same way) {su_ / 1e6:.0f} MB + {su_ * v_ / (a_ + b2_) / 1e6:.0f} MB")
    ev_total = sum(a + b + c + c * ev[k][2] / (ev[k][0] + ev[k][1]) for k, (a, b, c) in ev_in.items())

    days = (D1 - D0).days
    cells = nf * days * 1440
    gb = lambda b: b / 1e9
    log(f"axis {days} days {D0.date()} .. {(D1 - pd.Timedelta(days=1)).date()} x {nf} coins = {cells:,} coin-minutes")
    log(f"matrices: log mid float64 {gb(cells * 8):.2f} GB; src uint8 {gb(cells):.2f} GB; half-spread float32 {gb(cells * 4):.2f} GB; crossed bool {gb(cells):.2f} GB; sum {gb(cells * 14):.2f} GB (the real-only view is src != 3 on the same arrays, no second copy)")
    chunk = 5000 * 661 * 8
    log(f"working set per chunk of 5,000 events: one (5,000 x 661) float64 array {chunk / 1e6:.0f} MB; about 15 live arrays = {15 * chunk / 1e9:.2f} GB")
    big = max(sum(v) for v in ev.values())
    s_fill = man[man.path.str.startswith("research/model/logs/fill1/mids/")]["size"].sum()
    s_g8 = man[man.path.str.startswith("research/model/logs/s2/g8_slim/")]["size"].sum()
    s_fd = man[man.path.str.startswith("research/model/logs/profit1/fundinghist_cache/")]["size"].sum()
    s_ext = num(ext.group(2)) * bpr
    log(f"INPUT TOTAL to pull from S3 (ESTIMATE where marked): FILL1 {s_fill / 1e9:.2f} + extension {s_ext / 1e9:.2f} (est.) + G8 slim {s_g8 / 1e9:.2f} + funding {s_fd / 1e9:.2f} + events and summaries of the three sets {ev_total / 1e9:.2f} (est.) = {(s_fill + s_ext + s_g8 + s_fd + ev_total) / 1e9:.2f} GB")
    bpe = sum(int(x[2]) for x in w) * 1e6 / n_old
    log(f"events frame of the largest set ({big:,} rows x about 14 columns x 8 bytes) {big * 14 * 8 / 1e9:.2f} GB; outputs: ESTIMATE {bpe:.1f} bytes per event (the old files: {sum(int(x[2]) for x in w)} MB for {n_old:,} events; the new files carry 4 more columns) x {tot:,} events = {tot * bpe / 1e9:.2f} GB for the six files; largest set {big * bpe / 1e6:.0f} MB")
    peak = gb(cells * 14) + 15 * chunk / 1e9 + big * 14 * 8 / 1e9 + big * bpe / 1e9
    log(f"ESTIMATE peak memory, DESIGN (b) (one set at a time): matrices {gb(cells * 14):.2f} GB + chunk arrays {15 * chunk / 1e9:.2f} GB + events frame {big * 14 * 8 / 1e9:.2f} GB + labels in memory {big * bpe / 1e9:.2f} GB = {peak:.1f} GB")
    comp = 25   # bytes per event of compact availability state: status 1, trigger_k 2, exit_k 2, reason 1, two gap lengths 2 x 2, two flags 2, n_filled 2, z0 float32 4, four src bytes 4 (= 22), rounded up
    log(f"for comparison, DESIGN (a) (compact availability state of all three sets kept, {comp} bytes per event, events frame re-read per set): + {tot * comp / 1e9:.2f} GB = {peak + tot * comp / 1e9:.1f} GB; with full per-set frames kept it would be + {tot * 14 * 8 / 1e9:.2f} GB for the frames alone")
    du = shutil.disk_usage(REPO)
    log(f"laptop disk: free {du.free / 1e9:.1f} GB of {du.total / 1e9:.1f} GB")
    log("DONE (no S3 access, no data file read)")


if __name__ == "__main__":
    main()
