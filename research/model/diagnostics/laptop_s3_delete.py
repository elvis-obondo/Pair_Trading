"""LAPTOP-TO-S3 local delete. Real deletes run ONLY after the user's own second yes in the builder's chat, one switch per group the yes names.

Inputs: research/model/logs/laptop_to_s3/manifest.tsv (from laptop_s3_inventory.py) and the receipt
"3771 of 3771 match" from laptop_s3_upload.py --verify.

  Default (no switch) = DRY RUN: nothing is removed. It is a fast listing from the manifest and the
  local disk (no S3 call, no hashing): per group, the files and bytes that exist locally with the
  manifest size. The S3 re-check of group A runs only when --delete-verified is on. Each group is
  removed only by its own switch, and a switch never removes another group:
    --delete-verified : group A
    --delete-flagged  : group B
    --delete-numbers  : group C
  A. VERIFIED rows (status to_upload or in_s3, 3,771 rows). Immediately before each file is removed,
     the object at the row's own S3 key is read again (head-object) and compared with the local file:
     same size AND same content hash (laptop_s3_upload.check, the rule the receipt used; it also
     compares the local size with the manifest size). Only if it matches is the local file removed.
     A file that does not match, or whose head-object fails, is KEPT and listed. The run goes on.
  B. FLAGGED rows (status flagged_*, 225 files: 216 profit1 trades_*.parquet, 7 exit_study
     w35_live_*.csv, 2 research/live_archive records). No copy exists in S3 or git. Removed without a
     re-check, only when the path is listed in the manifest with that status, is a regular file inside
     the repo and has the manifest size (a file that changed since the inventory is KEPT and listed).
  C. research/.gcp_pull/NUMBERS.md (older copy, untracked, ignored): removed if it exists and is not
     tracked by git.
  Never deleted: tracked files, .env, .venv, the manifest and the other 27 small untracked files, any
  path outside the repo root. Emptied folders are left alone.
Prints per group: files and GB removed (or would remove), files kept, and a TOTAL line that labels
each part removed or would-remove.
"""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import laptop_s3_upload as U

ROOT = U.ROOT


def log(s):
    print(s, flush=True)


def inside(p):
    full = os.path.realpath(f"{ROOT}/{p}")
    return full.startswith(ROOT + "/") and os.path.isfile(full) and not os.path.islink(f"{ROOT}/{p}")


def tracked(p):
    return subprocess.run(["git", "ls-files", "--error-unmatch", p], cwd=ROOT, capture_output=True).returncode == 0


def main():
    args = set(sys.argv[1:])
    ok = {"--delete-verified", "--delete-flagged", "--delete-numbers"}
    if not args <= ok:
        log(f"usage: [{' '.join(sorted(ok))}] (no switch = dry run); got {sorted(args - ok)}"); sys.exit(2)
    dA, dB, dC = "--delete-verified" in args, "--delete-flagged" in args, "--delete-numbers" in args
    import hashlib
    log(f"[DEL] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; switches {sorted(args) or 'none (DRY RUN)'}; "
        f"uses laptop_s3_upload sha256 {hashlib.sha256(open(U.__file__, 'rb').read()).hexdigest()[:12]}")
    rows = U.rows()
    A = [r for r in rows if r[2] in ("to_upload", "in_s3")]
    B = [r for r in rows if r[2].startswith("flagged")]
    log(f"[DEL] group A verified rows {len(A)} ({sum(r[1] for r in A)/1e9:.3f} GB); group B flagged rows {len(B)} ({sum(r[1] for r in B)/1e9:.3f} GB); group C 1 file")
    assert not any(tracked(r[0]) for r in A + B), "a manifest row is tracked by git"
    t0 = time.time()
    # group A: re-check against S3, then remove only with --delete-verified
    rem, kept, absent, remb = 0, [], 0, 0
    todo = [r for r in A if inside(r[0])]
    absent += len(A) - len(todo)

    def one(r):
        if not dA:  # listing only: no S3 call, no hashing
            return r, (None if os.path.getsize(f"{ROOT}/{r[0]}") == r[1] else "local size differs from manifest")
        p, err = U.check(r)
        if err:
            return r, err
        os.remove(f"{ROOT}/{p}")
        return r, None

    with ThreadPoolExecutor(U.WORKERS) as ex:
        for i, (r, err) in enumerate(ex.map(one, todo), 1):
            if err:
                kept.append((r[0], err))
            else:
                rem += 1; remb += r[1]
            if i % 500 == 0:
                log(f"[DEL] A {i} of {len(todo)}, {time.time()-t0:.0f} s")
    log(f"[DEL] A {'removed (each re-checked against S3 first)' if dA else 'would remove (listing only, not re-checked against S3)'} {rem} files {remb/1e9:.3f} GB; kept {len(kept)}; absent locally {absent}")
    for p, e in kept:
        log(f"[DEL] A KEPT {p}: {e}")
    # group B: only with --delete-flagged
    rb, bb, ab, keptB = 0, 0, 0, []
    for p, sz, st, _ in B:
        if not inside(p):
            ab += 1
        elif os.path.getsize(f"{ROOT}/{p}") != sz:
            keptB.append(p)
        else:
            if dB:
                os.remove(f"{ROOT}/{p}")
            rb += 1; bb += sz
    log(f"[DEL] B {'removed' if dB else 'would remove'} {rb} files {bb/1e9:.3f} GB; kept {len(keptB)}; absent {ab}")
    for p in keptB:
        log(f"[DEL] B KEPT {p}: size differs from manifest")
    # group C: only with --delete-numbers
    c = "research/.gcp_pull/NUMBERS.md"
    rc, cb = 0, 0
    if inside(c) and not tracked(c):
        cb = os.path.getsize(f"{ROOT}/{c}")
        if dC:
            os.remove(f"{ROOT}/{c}")
        rc = 1
    log(f"[DEL] C {'removed' if dC else 'would remove'} {rc} file {cb} bytes ({c}); absent or tracked: {1 - rc}")
    w = lambda on: "removed" if on else "would remove"
    log(f"[DEL] TOTAL by part (files, GB): A {w(dA)} {rem} {remb/1e9:.3f}, B {w(dB)} {rb} {bb/1e9:.3f}, C {w(dC)} {rc} {cb/1e9:.6f}; "
        f"kept A {len(kept)} B {len(keptB)}; {time.time()-t0:.0f} s")
    if "vault_loader" in sys.modules:
        log("[DEL] FAIL vault_loader imported"); sys.exit(1)
    log("[DEL] check: vault_loader not imported")


if __name__ == "__main__":
    main()
