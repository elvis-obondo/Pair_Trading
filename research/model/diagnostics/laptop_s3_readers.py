"""List the tracked scripts (.py, .sh) that mention a data path now moved off the laptop to
s3://pair-trading-hl-289869684922 (laptop/<repo path>; a few files are under their older S3 keys,
see research/model/logs/laptop_to_s3/manifest.tsv, column s3_key). Read-only. Matches are plain text
matches of the path prefixes below; a script may build a path in another way and be missed."""
import hashlib, subprocess, collections
ROOT = "/Users/elvisobondo/Pair_Trading"
PREFIXES = ["research/model/logs/profit1", "research/model/logs/data1", "research/model/logs/s2c", "research/model/logs/s2",
            "research/model/logs/fill1", "research/model/logs/costs1", "research/model/logs/s1", "research/model/logs/build2_1m_cache",
            "research/datasets", "research/hyperliquid/logs", "user_data/data", "research/exit_study"]
print(f"[READERS] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}")
files = [p for p in subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True).stdout.decode().split("\0")
         if p.endswith((".py", ".sh"))]
hits = collections.defaultdict(list)
for p in files:
    try:
        t = open(f"{ROOT}/{p}", errors="ignore").read()
    except OSError:
        continue
    for pre in PREFIXES:
        if pre in t:
            hits[pre].append(p)
for pre in PREFIXES:
    print(f"[READERS] {pre}: {len(hits[pre])} scripts")
    for p in sorted(hits[pre]):
        print(f"[READERS]    {p}")
print(f"[READERS] distinct scripts {len({p for v in hits.values() for p in v})} of {len(files)} tracked .py/.sh")
