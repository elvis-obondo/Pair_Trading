"""LAPTOP-TO-S3 inventory (read-only). Nothing is uploaded, changed or deleted.

Task (planner, 2026-12-07): move every project data file off the laptop into
s3://pair-trading-hl-289869684922 under laptop/<repo path>. This script is step 1: the inventory.

Rules it applies (all fixed here, nothing tuned):
  * Candidate files = every file git does not track (untracked and ignored), found with
    `git ls-files --others` with and without --exclude-standard, minus .venv, .git, node_modules,
    __pycache__, .DS_Store and this task's own output folder.
  * DATA = a file with a data extension (parquet feather lz4 csv npz npy pkl pickle h5 hdf5 gz zip
    sqlite db json jsonl tsv) OR any file of 1 MiB or more. Everything else untracked is "other
    untracked small" (scripts, logs, notes): counted and listed by extension, never uploaded here.
  * FLAG (kept out of the upload set until the planner and user say so): a path or file name that
    contains env, secret, credential, token, apikey, api_key, password, wallet_key, private, id_rsa,
    live, trade, order, fill_record, position, config.json or sqlite/db files. Flagged files are
    listed with size; they are NOT in the 'to upload' total.
  * Target key = laptop/<path relative to the repo root>.
  * "Already in S3" = an object in the bucket with the same size AND the same content hash as the
    local file. The bucket is listed in full (key, size, ETag), under any key. A candidate is only
    hashed locally when some bucket object has the same size. Hash = MD5 for single-part ETags; for
    multipart ETags (ETag contains '-') the multipart ETag is recomputed with the part size implied by
    the ETag part count and the object size, tried at 8, 16, 32, 64, 128 MiB. A size match with no
    hash match is NOT counted as present.
  * Assumed storage rate: 0.025 USD per GB-month (S3 Standard, Tokyo; assumed, not looked up).
    GB = 10**9 bytes.
Only S3 call made: list-objects-v2 on the bucket (metadata). No object is read or written.
"""
import hashlib, json, os, subprocess, sys, collections

ROOT = "/Users/elvisobondo/Pair_Trading"
BUCKET = "pair-trading-hl-289869684922"
REGION = "ap-northeast-1"
RATE = 0.025
OUT_DIR = f"{ROOT}/research/model/logs/laptop_to_s3"
DATA_EXT = {"parquet", "feather", "lz4", "csv", "npz", "npy", "pkl", "pickle", "h5", "hdf5", "gz", "zip",
            "sqlite", "db", "json", "jsonl", "tsv"}
SKIP_PARTS = {".venv", ".git", "node_modules", "__pycache__"}
FLAG_WORDS = ["env", "secret", "credential", "token", "apikey", "api_key", "password", "wallet_key",
              "private", "id_rsa", "live", "trade", "order", "fill_record", "position", "config.json"]
MIB = 1 << 20


def log(s=""):
    print(s, flush=True)


def git_others():
    out = set()
    for extra in ([], ["--exclude-standard"]):
        r = subprocess.run(["git", "ls-files", "-z", "--others"] + extra, cwd=ROOT, capture_output=True, check=True)
        out |= {p for p in r.stdout.decode().split("\0") if p}
    # ignored files are in the first call (no --exclude-standard lists everything untracked, ignored included)
    return sorted(out)


def keep(p):
    parts = p.split("/")
    if any(x in SKIP_PARTS for x in parts):
        return False
    if parts[-1] == ".DS_Store":
        return False
    if p.startswith("research/model/logs/laptop_to_s3/"):
        return False
    return True


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(8 * MIB), b""):
            h.update(b)
    return h.hexdigest()


def mp_etag(path, part):
    digs, n = [], 0
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(part), b""):
            digs.append(hashlib.md5(b).digest()); n += 1
    return hashlib.md5(b"".join(digs)).hexdigest() + f"-{n}"


def list_bucket():
    objs, token = [], None
    while True:
        cmd = ["aws", "s3api", "list-objects-v2", "--bucket", BUCKET, "--region", REGION, "--output", "json"]
        if token:
            cmd += ["--starting-token", token]
        r = subprocess.run(cmd, capture_output=True, check=True)
        d = json.loads(r.stdout or "{}")
        for o in d.get("Contents", []) or []:
            objs.append((o["Key"], o["Size"], o["ETag"].strip('"')))
        token = d.get("NextToken")
        if not token:
            break
    return objs


def main():
    sha = hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:12]
    log(f"[INV] script sha256 {sha}; repo {ROOT}; bucket s3://{BUCKET} ({REGION}); only S3 call: list-objects-v2; read-only")
    cands = [p for p in git_others() if keep(p) and os.path.isfile(f"{ROOT}/{p}") and not os.path.islink(f"{ROOT}/{p}")]
    data, small = [], []
    for p in cands:
        sz = os.path.getsize(f"{ROOT}/{p}")
        ext = p.rsplit(".", 1)[-1].lower() if "." in p.split("/")[-1] else ""
        (data if (ext in DATA_EXT or sz >= MIB) else small).append((p, sz))
    log(f"[INV] untracked files after skips: {len(cands)}; DATA {len(data)}; other untracked small {len(small)}")
    ext_small = collections.Counter(p.rsplit(".", 1)[-1] if "." in p.split("/")[-1] else "(none)" for p, _ in small)
    log(f"[INV] other untracked small by extension: {dict(sorted(ext_small.items()))}; total {sum(s for _, s in small)/1e6:.2f} MB; not uploaded here")

    def flagged(p):
        low = p.lower()
        w = [x for x in FLAG_WORDS if x in low]
        if low.rsplit(".", 1)[-1] in ("sqlite", "db"):
            w.append("sqlite/db")
        return w

    flags = [(p, sz, flagged(p)) for p, sz in data if flagged(p)]
    flagset = {p for p, _, _ in flags}
    log(f"[INV] FLAGGED paths (name or folder contains a flag word): {len(flags)} files, {sum(s for _, s, _ in flags)/1e9:.3f} GB")
    byfolder = collections.defaultdict(lambda: [0, 0, set()])
    for p, sz, w in flags:
        k = "/".join(p.split("/")[:4])
        byfolder[k][0] += 1; byfolder[k][1] += sz; byfolder[k][2].update(w)
    for k, (n, s, w) in sorted(byfolder.items(), key=lambda x: -x[1][1]):
        log(f"[INV]   flagged {k}: {n} files, {s/1e6:.1f} MB, words {sorted(w)}")

    objs = list_bucket()
    log(f"[INV] bucket listing: {len(objs)} objects, {sum(s for _, s, _ in objs)/1e9:.3f} GB")
    by_size = collections.defaultdict(list)
    for k, s, e in objs:
        by_size[s].append((k, e))
    keys = {k for k, _, _ in objs}

    rows = []
    for p, sz in data:
        status, where = "to_upload", f"laptop/{p}"
        cand = by_size.get(sz, [])
        if cand:
            full = f"{ROOT}/{p}"
            md5 = None
            mp = {}
            for k, e in cand:
                if "-" not in e:
                    if md5 is None:
                        md5 = md5_file(full)
                    ok = md5 == e
                else:
                    n = int(e.split("-")[1])
                    ok = False
                    for part in (8, 16, 32, 64, 128):
                        if -(-sz // (part * MIB)) == n:
                            if part not in mp:
                                mp[part] = mp_etag(full, part * MIB)
                            if mp[part] == e:
                                ok = True; break
                if ok:
                    status, where = "in_s3", k
                    break
        if p in flagset:
            status = "flagged_" + status
        rows.append((p, sz, status, where))

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(f"{OUT_DIR}/manifest.tsv", "w") as f:
        f.write("path\tsize\tstatus\ts3_key\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    log(f"[INV] manifest: research/model/logs/laptop_to_s3/manifest.tsv ({len(rows)} rows; data, never committed)")

    log("[INV] ===== TOTALS =====")
    for st in ("in_s3", "to_upload", "flagged_in_s3", "flagged_to_upload"):
        sel = [r for r in rows if r[2] == st]
        log(f"[INV] {st:18s} files {len(sel):7d}   {sum(r[1] for r in sel)/1e9:9.3f} GB")
    log(f"[INV] DATA total        files {len(rows):7d}   {sum(r[1] for r in rows)/1e9:9.3f} GB")
    up = sum(r[1] for r in rows if r[2] == "to_upload") / 1e9
    log(f"[INV] to upload {up:.3f} GB; assumed storage {RATE} USD/GB-month (typed, not looked up) = {up*RATE:.2f} USD/month; "
        f"whole bucket after upload {(sum(s for _, s, _ in objs)/1e9 + up):.3f} GB = {(sum(s for _, s, _ in objs)/1e9 + up)*RATE:.2f} USD/month")
    log("[INV] ===== BY TOP FOLDER (depth 4) =====")
    agg = collections.defaultdict(lambda: collections.Counter())
    for p, sz, st, _ in rows:
        k = "/".join(p.split("/")[:4])
        agg[k][st + "_n"] += 1; agg[k][st + "_b"] += sz
    for k, c in sorted(agg.items(), key=lambda x: -sum(v for kk, v in x[1].items() if kk.endswith("_b"))):
        tot = sum(v for kk, v in c.items() if kk.endswith("_b")) / 1e9
        if tot < 0.01:
            continue
        log(f"[INV]   {k:60s} {tot:8.3f} GB  " + "  ".join(f"{kk[:-2]}={c[kk]}" for kk in sorted(c) if kk.endswith("_n")))
    ext_to = collections.Counter()
    for p, sz, st, _ in rows:
        if st == "to_upload":
            ext_to[p.rsplit(".", 1)[-1].lower() if "." in p.split("/")[-1] else "(none)"] += sz
    log("[INV] to_upload bytes by extension: " + ", ".join(f"{e} {b/1e9:.3f} GB" for e, b in ext_to.most_common()))
    log("[INV] check: nothing was uploaded, deleted or modified; vault_loader not imported" if "vault_loader" not in sys.modules else "[INV] FAIL vault_loader imported")


if __name__ == "__main__":
    main()
