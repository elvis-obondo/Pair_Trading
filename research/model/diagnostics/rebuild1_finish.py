"""HL-REBUILD1 Part B, last step on the instance: counts, the 2026-07-08 drop, the search / vault split, the saved per-event table, the upload. Rules: research/model/rebuild1_rules.md sections 3, 6, 7.

    python -u research/model/diagnostics/rebuild1_finish.py > $REBUILD1_WORK/rebuild1_finish.log

INPUT: the group files of research/datasets/master/work/{pair,coin}/*.parquet (+ pair/events_y.npz), all event-aligned (every file has the length of events.parquet, asserted), as the v1 stages wrote them;
the mid arrays (rebuild1_midbars.load_mid_arrays, any src) for the synthetic / fill counts.
DROP (user, 2026-12-07): an event whose entry or exit needs a minute of 2026-07-08 (no data that day). Its 1-minute label path covers the mids stamped T + 30 .. T + 630 min (bar label T, entry close at T + 30);
the rule is the closed interval [T + 30 min, T + 630 min] meets the day 2026-07-08. Events whose 336-bar history or 20 forward bars meet the day are already absent (no finite segment). Dropped events are removed
from EVERY group file by position. event_id is then RENUMBERED within each written file: search 0..N-1, vault 0..M-1, the same mapping for every group file of a unit (the v1 harness asserts event_id == row
position in every group file it opens). The build-time id is kept as build_event_id in events_summary. The only column of a group file that holds an event id is event_id: any other column with "event" in its name stops the run. G3's history columns counted them as earlier events by time (their labels are label_gap = 1, so they never
entered an outcome column).
SPLIT: t0 = entry_time + 30 min. train: t0 < 2025-12-21; test: 2025-12-21 <= t0 < 2026-07-12; vault: t0 >= 2026-07-12 (the gap day 2026-07-12 is written with the vault, as the v1 harness never uses it in search).
Search rows -> master/versions/v2/{unit}/, vault rows -> master/versions/v2_vault/{unit}/. The vault files are written by position and never read for a value: nothing about vault outcomes is printed;
only event counts by month and the split are. vault_loader is not imported (asserted).
SAVED PER EVENT (events_summary.parquet beside the group files): event_id (the new one), build_event_id, ticker_a, ticker_b, entry_time, abs_z, split, label_gap, reach_10h, minutes_to_mu. (y_taker is not part of this build: planner ruling 2026-12-07.)
UPLOAD: refuses to write if the target prefix already holds any object; v1 is never touched. MANIFEST.json (sha256 and bytes of each file, shas of the code files and of the stage logs) is written with each prefix.
"""
import glob, hashlib, json, os, re, subprocess, sys, time
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, os.path.join(ROOT, "research"), os.path.join(ROOT, "research", "dislocation_model"), os.path.join(ROOT, "research", "model")]
import rebuild1_midbars as MB  # noqa: E402  (load_mid_arrays, fill_max, BASE, N, PAD, epoch_min)

W = os.environ.get("REBUILD1_WORK", "/data/rebuild1")
WORK = os.path.join(ROOT, "research", "datasets", "master", "work")
OUT = os.path.join(W, "out")
BUCKET, REGION = MB.BUCKET, MB.REGION
PFX = {"search": "master/versions/v2", "vault": "master/versions/v2_vault"}
BARS = os.path.join(ROOT, "user_data", "data", "hyperliquid", "futures")
T_TEST = pd.Timestamp("2025-12-21")          # first test block (harness.TEST_BLOCK_STARTS[1]); before it: training months, where synthetic mids exist
T_VAULT = pd.Timestamp("2026-07-12")         # harness.GAP_DAY = SEARCH_END: t0 on or after it is not search
DAY_LOST = pd.Timestamp("2026-07-08")
BAD_LO, BAD_HI = 30, 630                     # minutes after the bar label T: first and last mid stamp the label path needs


def log(m=""):
    print(m, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def sh(cmd, check=True):
    return subprocess.run(cmd, check=check, capture_output=True, text=True)


def emin(ts):
    """epoch minute of a tz-naive (UTC) timestamp Series, as the events' entry_time"""
    return pd.to_datetime(ts).to_numpy().astype("datetime64[m]").astype(np.int64)


def classify(entry):
    t0 = entry + pd.Timedelta(minutes=30)
    return np.where(t0 < T_TEST, "train", np.where(t0 < T_VAULT, "test", "vault"))


def needs_lost_day(entry):
    lo = entry + pd.Timedelta(minutes=BAD_LO)
    hi = entry + pd.Timedelta(minutes=BAD_HI)
    return ((hi >= DAY_LOST) & (lo < DAY_LOST + pd.Timedelta(days=1))).to_numpy()


def month_table(entry, split, keep):
    d = pd.DataFrame({"m": entry.dt.to_period("M").astype(str).to_numpy(), "s": split, "k": keep})
    return pd.crosstab(d.m[d.k], d.s[d.k]).assign(total=lambda x: x.sum(1))


def mid_touch(E, units_legs, mid, src, fm, minutes_to_mu=None):
    """per event: entry mid src and fill age of each leg (30m close = the last mid at or before S = T + 30 within fm), and src at the exit stamp S + m. Returns dict of arrays (n,)."""
    S = emin(E["entry_time"]) - MB.BASE + 30
    n = len(E)
    age_any = np.zeros(n, bool)
    syn_entry = np.zeros(n, bool)
    syn_exit = np.zeros(n, bool)
    for leg in units_legs:
        tk = E[leg].to_numpy()
        for c in np.unique(tk):
            m = np.flatnonzero(tk == c)
            if c not in mid:
                continue
            a = np.full(len(m), -1)
            for k in range(fm + 1):
                hit = (a < 0) & np.isfinite(mid[c][S[m] - k])
                a[hit] = k
            age_any[m] |= a != 0
            used = np.where(a >= 0, S[m] - np.maximum(a, 0), S[m])
            syn_entry[m] |= (src[c][used] == 3) & (a >= 0)
            if minutes_to_mu is not None:
                x = np.where(np.isfinite(minutes_to_mu[m]), minutes_to_mu[m], 600).astype(np.int64)
                syn_exit[m] |= src[c][S[m] + x] == 3
    return {"age_any": age_any, "syn_entry": syn_entry, "syn_exit": syn_exit}


def selftest():
    """toy proofs of the three pure rules, no S3, no data"""
    day = pd.Timestamp("2026-07-08")
    e = pd.Series(pd.to_datetime([day - pd.Timedelta(minutes=631), day - pd.Timedelta(minutes=630), day - pd.Timedelta(minutes=30), day + pd.Timedelta(hours=23, minutes=29), day + pd.Timedelta(hours=23, minutes=30)]))
    got = needs_lost_day(e).tolist()
    assert got == [False, True, True, True, False], got       # T + 630 min >= 07-08 00:00 and T + 30 min < 07-09 00:00
    t = pd.Series(pd.to_datetime(["2025-12-20 23:29", "2025-12-20 23:30", "2026-07-11 23:29", "2026-07-11 23:30"]))
    assert classify(t).tolist() == ["train", "test", "test", "vault"]    # t0 = T + 30 min
    fm = 5
    N0 = MB.N + MB.PAD
    mid = {"X": np.full(N0, np.nan), "Y": np.full(N0, np.nan)}
    src = {"X": np.zeros(N0, np.uint8), "Y": np.zeros(N0, np.uint8)}
    T = pd.Timestamp("2025-06-01 00:00")
    S = int(T.value // 60_000_000_000) - MB.BASE + 30
    mid["X"][S] = 1.0; src["X"][S] = 3                   # X: exact stamp, synthetic
    mid["Y"][S - 2] = 1.0; src["Y"][S - 2] = 1           # Y: the last mid is 2 minutes old, real
    mid["X"][S + 7] = 1.0; src["X"][S + 7] = 3           # exit stamp for m = 7
    E = pd.DataFrame({"entry_time": [T], "ticker_a": ["X"], "ticker_b": ["Y"]})
    r = mid_touch(E, ["ticker_a", "ticker_b"], mid, src, fm, np.array([7.0]))
    assert r["age_any"].tolist() == [True] and r["syn_entry"].tolist() == [True] and r["syn_exit"].tolist() == [True], r
    r = mid_touch(E, ["ticker_b"], mid, src, fm, np.array([np.nan]))
    assert r["age_any"].tolist() == [True] and r["syn_entry"].tolist() == [False] and r["syn_exit"].tolist() == [False], r   # Y real; no hit -> exit minute 600, no mid there
    log("[FINISH] selftest passed: 2026-07-08 drop interval, split boundaries, synthetic / fill touch counts")


def main():
    t0 = time.time()
    if "--selftest" in sys.argv:
        selftest(); return
    selftest()
    log(f"[FINISH] script sha256 {sha(__file__)[:12]}; work {W}")
    # 1. nothing wrote a bar file
    before = json.load(open(os.path.join(W, "bars_sha.json")))
    now = {os.path.basename(f): sha(f) for f in sorted(glob.glob(BARS + "/*.feather"))}
    assert now == before, "a bar file changed during the chain"
    log(f"[FINISH] bar directory unchanged since rebuild1_prep.py: {len(now)} files, sha256 of every file equal")
    coins197 = sorted({f[:-len("-1m.feather")] for f in now if f.endswith("-1m.feather")})
    mid, src = MB.load_mid_arrays(coins197)
    fm = MB.fill_max()
    side = {}
    summ = {}
    for unit in ("pair", "coin"):
        d = os.path.join(WORK, unit)
        E = pd.read_parquet(os.path.join(d, "events.parquet"))
        Lb = pd.read_parquet(os.path.join(d, "labels.parquet"), columns=["event_id", "label_gap", "reach_10h", "minutes_to_mu"])
        assert (Lb.event_id.to_numpy() == E.event_id.to_numpy()).all() and len(Lb) == len(E)
        n = len(E)
        entry = pd.to_datetime(E["entry_time"])
        split = classify(entry)
        lost = needs_lost_day(entry)
        keep = ~lost
        log(f"[FINISH] ===== {unit.upper()} UNIT: {n:,} events built; entry {entry.min()} .. {entry.max()} =====")
        log(f"[FINISH] {unit}: events dropped because the entry or exit needs 2026-07-08: {int(lost.sum()):,} (rule: the mids stamped T+30 .. T+630 min meet that day); kept {int(keep.sum()):,}")
        log(f"[FINISH] {unit}: events by month and split (counts only):\n" + month_table(entry, split, keep).to_string())
        log(f"[FINISH] {unit}: train / test / vault = " + " / ".join(f"{int(((split == s) & keep).sum()):,}" for s in ("train", "test", "vault")))
        sr = (split != "vault") & keep
        gap = Lb.label_gap.to_numpy() == 1
        log(f"[FINISH] {unit}: label_gap events in the search period (availability, not an outcome): {int((gap & sr).sum()):,} of {int(sr.sum()):,}")
        # synthetic / fill counts, search period only (the vault is real mids only by construction; its exit minutes are outcomes and are not read here)
        legs = ["ticker_a", "ticker_b"] if unit == "pair" else ["ticker_a"]
        Es = E[sr].reset_index(drop=True)
        mt = mid_touch(Es, legs, mid, src, fm, Lb.minutes_to_mu.to_numpy()[sr])
        mo = Es["entry_time"].dt.to_period("M").astype(str).to_numpy()
        tb = pd.DataFrame({"month": mo, "entry_on_synthetic_mid": mt["syn_entry"], "exit_on_synthetic_mid": mt["syn_exit"], "30m_close_from_older_mid": mt["age_any"]}).groupby("month").sum()
        log(f"[FINISH] {unit}: search events by month that touch a synthetic mid (src 3) at entry or at exit, and whose 30m close used a mid older than the stamp T + 30 (age 1 to {fm}):" + ("  [coin unit: leg A only; leg B is the benchmark]" if unit == "coin" else ""))
        log(tb.to_string())
        # R6
        okp = sr & ~gap
        legs_all = mid_touch(E[okp].reset_index(drop=True), legs, mid, src, fm)
        n_tested = int((~legs_all["age_any"]).sum())
        n_age_ok = int(legs_all["age_any"].sum())
        lg = open(os.path.join(ROOT, "research", "dataset", "logs", "master_labels.log" if unit == "pair" else "master_coin.log")).read()
        mm = re.search(r"max \|P\[:,0\] - z\| ([0-9.eE+-]+)" if unit == "pair" else r"max \|1-minute path at t = 0 - z\| ([0-9.eE+-]+)", lg)
        assert mm, "the P[0] check line was not found in the label log"
        p0 = float(mm.group(1))
        log(f"[FINISH] R6 ({unit}): search events with a finite 1-minute path: {int(okp.sum()):,}; 30m close from the mid stamped exactly T+30 on {n_tested:,}; with an older mid {n_age_ok:,} (must be 0: a missing T+30 mid makes the path NaN); stage log max |P[0] - z| = {p0:.3e} (< 1e-9 asserted by the stage)")
        assert n_age_ok == 0 and p0 < 1e-9
        # per-unit files
        files = sorted(glob.glob(os.path.join(d, "*.parquet")))
        summ[unit] = (E, Lb, split, keep)
        for side_name, msk in (("search", (split != "vault") & keep), ("vault", (split == "vault") & keep)):
            od = os.path.join(OUT, side_name, unit)
            os.makedirs(od, exist_ok=True)
            summ_df = pd.DataFrame({"event_id": np.arange(int(msk.sum()), dtype=np.int64), "build_event_id": E.event_id.to_numpy()[msk], "ticker_a": E.ticker_a.to_numpy()[msk], "ticker_b": E.ticker_b.to_numpy()[msk],
                                    "entry_time": entry.to_numpy()[msk], "abs_z": np.abs(E.z.to_numpy(float))[msk], "split": split[msk],
                                    "label_gap": Lb.label_gap.to_numpy()[msk], "reach_10h": Lb.reach_10h.to_numpy()[msk], "minutes_to_mu": Lb.minutes_to_mu.to_numpy()[msk]})
            summ_df.to_parquet(os.path.join(od, "events_summary.parquet"), index=False)
        for f in files:
            t = pq.read_table(f)
            assert t.num_rows == n, f"{os.path.basename(f)}: {t.num_rows} rows, events.parquet has {n}"
            evc = [c for c in t.column_names if "event" in c.lower()]
            assert evc in ([], ["event_id"]), f"{os.path.basename(f)}: unexpected event-id columns {evc}; they would need the same renumbering"
            if evc:
                assert (t.column("event_id").to_numpy() == E.event_id.to_numpy()).all(), f"{os.path.basename(f)}: event_id differs from events.parquet"
            for side_name, msk in (("search", (split != "vault") & keep), ("vault", (split == "vault") & keep)):
                sub = t.take(pa.array(np.flatnonzero(msk)))
                if evc:
                    i = sub.column_names.index("event_id")
                    sub = sub.set_column(i, t.schema.field("event_id"), pa.array(np.arange(sub.num_rows), type=t.schema.field("event_id").type))
                pq.write_table(sub, os.path.join(OUT, side_name, unit, os.path.basename(f)), compression="zstd")
            del t
        if unit == "pair":
            y = np.load(os.path.join(d, "events_y.npz"))["y"]
            assert len(y) == n
            for side_name, msk in (("search", (split != "vault") & keep), ("vault", (split == "vault") & keep)):
                np.savez_compressed(os.path.join(OUT, side_name, unit, "events_y.npz"), y=y[msk])
        log(f"[FINISH] {unit}: {len(files)} group files + events_summary written for search and vault (rows by position; event_id renumbered 0..N-1 per file, build_event_id in events_summary; files holding an event_id column: {sum(1 for f in files if 'event_id' in pq.read_schema(f).names)} of {len(files)}; no other event-id column exists, asserted)  [{time.time() - t0:.0f}s]")
    # v1 comparison counts (from the Part A log, read by script)
    sz = open(os.path.join(HERE, "rebuild1_sizing.log")).read()
    for pat, nm in ((r"pair events touching a lost coin: ([0-9,]+) of ([0-9,]+) = ([0-9.]+)%", "pair"), (r"coin events on a lost coin: ([0-9,]+) of ([0-9,]+) = ([0-9.]+)%", "coin")):
        m = re.search(pat, sz)
        log(f"[FINISH] v1 search-period {nm} events that involved the 11 lost coins (the 9 with no mids, plus BTC and ETH; Part A log): {m.group(1)} of {m.group(2)} = {m.group(3)}%; they cannot appear in v2 (the coins are not in the panel)")
    for unit in ("pair", "coin"):
        E, _, split, keep = summ[unit]
        assert not (set(E.ticker_a) | set(E.ticker_b)) & {"AI16Z", "LAUNCHCOIN", "MKR", "NEIROETH", "OGN", "OMNI", "REQ", "STG", "kDOGS"}
        if unit == "pair":
            assert not (set(E.ticker_a) | set(E.ticker_b)) & {"BTC", "ETH"}, "BTC or ETH formed a pair"
    # gates before any write (user rulings 2026-12-08): (1) vault discipline: vault_loader was never imported; (2) the input-group tests t_g5 .. t_g9a have all run and each has a status line (CLEARED or NOT CLEARED);
    # a NOT CLEARED group does not stop the upload, but is written beside both output prefixes as TEST_STATUS.json
    assert "vault_loader" not in sys.modules, "vault_loader was imported: nothing is uploaded"
    stp = os.path.join(W, "test_status.json")
    assert os.path.exists(stp), "test_status.json is missing: nothing is uploaded"
    tst = json.load(open(stp))
    assert set(tst) == {"t_g5", "t_g6", "t_g7", "t_g8", "t_g9a"} and all(v["status"] in ("CLEARED", "NOT CLEARED") for v in tst.values()), f"test_status.json does not list the five groups: {sorted(tst)}"
    for k in sorted(tst):
        log(f"[FINISH] input-group test {k}: {tst[k]['status']} (exit {tst[k]['exit_code']})")
    for side_name in PFX:
        os.makedirs(os.path.join(OUT, side_name), exist_ok=True)
        json.dump(tst, open(os.path.join(OUT, side_name, "TEST_STATUS.json"), "w"), indent=1)
    # manifests and upload
    code = sorted(glob.glob(os.path.join(ROOT, "research", "dataset", "master_*.py")) + glob.glob(os.path.join(ROOT, "research", "dislocation_model", "*.py"))
                  + glob.glob(os.path.join(HERE, "rebuild1_*.py")) + [os.path.join(ROOT, "research", "model", "rebuild1_instance.patch"), os.path.join(ROOT, "research", "model", "rebuild1_run.sh"), os.path.join(ROOT, "research", "model", "rebuild1_rules.md")])
    logs = sorted(glob.glob(os.path.join(ROOT, "research", "dataset", "logs", "master_*.log")) + glob.glob(os.path.join(W, "*.log")))
    for side_name, pfx in PFX.items():
        ls = sh(["aws", "s3api", "list-objects-v2", "--bucket", BUCKET, "--prefix", pfx + "/", "--max-items", "1", "--region", REGION, "--query", "Contents[0].Key", "--output", "text"])
        assert ls.stdout.strip() in ("None", ""), f"s3://{BUCKET}/{pfx}/ already holds objects ({ls.stdout.strip()}): refusing to write"
        man = {"version": "v2" if side_name == "search" else "v2_vault", "built": time.strftime("%FT%TZ", time.gmtime()), "files": {}, "code": {os.path.relpath(c, ROOT): sha(c) for c in code},
               "logs": {os.path.basename(c): sha(c) for c in logs}, "bars_sha256_of_all_files": hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
               "input_group_tests": {k: {"status": v["status"], "exit_code": v["exit_code"]} for k, v in sorted(tst.items())}}
        for unit in ("pair", "coin"):
            for f in sorted(glob.glob(os.path.join(OUT, side_name, unit, "*"))):
                man["files"][f"{unit}/{os.path.basename(f)}"] = {"sha256": sha(f), "bytes": os.path.getsize(f)}
        json.dump(man, open(os.path.join(OUT, side_name, "MANIFEST.json"), "w"), indent=1)
        sh(["aws", "s3", "cp", os.path.join(OUT, side_name) + "/", f"s3://{BUCKET}/{pfx}/", "--recursive", "--region", REGION, "--only-show-errors"])
        log(f"[FINISH] uploaded {len(man['files'])} files + MANIFEST.json to s3://{BUCKET}/{pfx}/ ({sum(v['bytes'] for v in man['files'].values()) / 1e9:.2f} GB)")
    sh(["aws", "s3", "cp", os.path.join(ROOT, "research", "dataset", "logs") + "/", f"s3://{BUCKET}/rebuild1/logs/dataset/", "--recursive", "--exclude", "*", "--include", "master_*.log", "--region", REGION, "--only-show-errors"])
    sh(["aws", "s3", "cp", W + "/", f"s3://{BUCKET}/rebuild1/logs/work/", "--recursive", "--exclude", "*", "--include", "*.log", "--include", "*.json", "--region", REGION, "--only-show-errors"])
    assert "vault_loader" not in sys.modules      # the gate above ran before any write; checked again here at the end
    log("[FINISH] check: vault_loader not imported; vault files written by position, no vault outcome read or printed")
    log(f"[FINISH] done  [{time.time() - t0:.0f}s]")


if __name__ == "__main__":
    main()
