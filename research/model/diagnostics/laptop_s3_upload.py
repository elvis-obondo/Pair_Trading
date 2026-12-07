"""LAPTOP-TO-S3 upload and verify. Reads the manifest written by laptop_s3_inventory.py.

  --upload : copies every manifest row with status "to_upload" to s3://BUCKET/laptop/<repo path>
             with `aws s3 cp` (CLI default multipart: 8 MiB parts). Rows with status flagged_* are
             never uploaded. If ANY target key already exists in the bucket, nothing is uploaded and
             the run stops (exit 1). A head-object error other than 404 also stops the run with the
             error text (an unknown state is never read as "key absent"). Because of this, a rerun
             after a partial failure stops at the clash check; failures are reported, not retried.
  --verify : for every manifest row with status "to_upload" or "in_s3" (not flagged_*), reads the
             object at its S3 key (head-object: size and ETag) and compares with the local file:
             same size AND same content hash (MD5 for single-part ETags; multipart ETag recomputed at
             the part size implied by the part count, 8/16/32/64/128 MiB). Prints "N of N match" and
             lists every mismatch. A missing local file, a missing object, a size difference or a hash
             difference is a mismatch. Nothing is deleted or changed by either mode.
Decision rule: the receipt passes only if N of N match.
"""
import hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = "/Users/elvisobondo/Pair_Trading"
BUCKET = "pair-trading-hl-289869684922"
REGION = "ap-northeast-1"
MAN = f"{ROOT}/research/model/logs/laptop_to_s3/manifest.tsv"
MIB = 1 << 20
WORKERS = 4


def log(s):
    print(s, flush=True)


def rows():
    out = []
    with open(MAN) as f:
        next(f)
        for ln in f:
            p, sz, st, key = ln.rstrip("\n").split("\t")
            out.append((p, int(sz), st, key))
    return out


def head(key):
    r = subprocess.run(["aws", "s3api", "head-object", "--bucket", BUCKET, "--key", key, "--region", REGION, "--output", "json"],
                       capture_output=True)
    if r.returncode != 0:
        err = r.stderr.decode()
        if "404" in err or "Not Found" in err:
            return None
        raise RuntimeError(f"head-object failed for {key}: {err.strip()[:300]}")
    d = json.loads(r.stdout)
    return d["ContentLength"], d["ETag"].strip('"')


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


def check(row):
    p, sz, st, key = row
    full = f"{ROOT}/{p}"
    if not os.path.isfile(full):
        return p, "local file missing"
    if os.path.getsize(full) != sz:
        return p, "local size differs from manifest"
    try:
        h = head(key)
    except RuntimeError as e:
        return p, f"head failed: {e}"
    if h is None:
        return p, f"no object at {key}"
    osz, etag = h
    if osz != sz:
        return p, f"size differs: local {sz} object {osz}"
    if "-" not in etag:
        return (p, None) if md5_file(full) == etag else (p, "md5 differs")
    n = int(etag.split("-")[1])
    for part in (8, 16, 32, 64, 128):
        if -(-sz // (part * MIB)) == n and mp_etag(full, part * MIB) == etag:
            return p, None
    return p, "multipart etag differs"


def upload(row):
    p, sz, st, key = row
    r = subprocess.run(["aws", "s3", "cp", f"{ROOT}/{p}", f"s3://{BUCKET}/{key}", "--region", REGION, "--only-show-errors"],
                       capture_output=True)
    return p, (None if r.returncode == 0 else r.stderr.decode()[:300])


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    sha = hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:12]
    log(f"[UP] script sha256 {sha}; mode {mode}; bucket s3://{BUCKET}; manifest {MAN}")
    allrows = rows()
    if mode == "--upload":
        todo = [r for r in allrows if r[2] == "to_upload"]
        log(f"[UP] to upload: {len(todo)} files, {sum(r[1] for r in todo)/1e9:.3f} GB; flagged rows skipped: {sum(1 for r in allrows if r[2].startswith('flagged'))}")
        assert all(r[3] == f"laptop/{r[0]}" for r in todo)
        # stop if any target key already exists with another ETag (no overwrite)
        clash = [r[0] for r in todo if head(r[3]) is not None]
        if clash:
            log(f"[UP] STOP: {len(clash)} target keys already exist (first: {clash[0]}); nothing uploaded")
            sys.exit(1)
        t0, done, bad = time.time(), 0, []
        with ThreadPoolExecutor(WORKERS) as ex:
            for p, err in ex.map(upload, todo):
                done += 1
                if err:
                    bad.append((p, err))
                if done % 100 == 0:
                    log(f"[UP] {done} of {len(todo)} uploaded, {time.time()-t0:.0f} s, failures {len(bad)}")
        log(f"[UP] upload finished: {done - len(bad)} ok, {len(bad)} failed, {time.time()-t0:.0f} s")
        for p, e in bad:
            log(f"[UP] FAILED {p}: {e}")
    elif mode == "--verify":
        chk = [r for r in allrows if r[2] in ("to_upload", "in_s3")]
        t0 = time.time()
        res = []
        with ThreadPoolExecutor(WORKERS) as ex:
            for i, x in enumerate(ex.map(check, chk), 1):
                res.append(x)
                if i % 500 == 0:
                    log(f"[UP] verified {i} of {len(chk)}, {time.time()-t0:.0f} s")
        bad = [x for x in res if x[1]]
        log(f"[UP] RECEIPT: {len(res) - len(bad)} of {len(res)} match (size and content hash); "
            f"to_upload rows {sum(1 for r in chk if r[2]=='to_upload')}, in_s3 rows {sum(1 for r in chk if r[2]=='in_s3')}; "
            f"bytes {sum(r[1] for r in chk)/1e9:.3f} GB; {time.time()-t0:.0f} s")
        for p, e in bad:
            log(f"[UP] MISMATCH {p}: {e}")
    else:
        log("usage: --upload | --verify")
        sys.exit(2)


if __name__ == "__main__":
    main()
