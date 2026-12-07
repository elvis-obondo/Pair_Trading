"""HL-REBUILD1: one line per stage start: the bar directory a v1 process sees (adapters.hyperliquid_futures.HL_FUTURES_DIR), its file count, and the sha256 of its sorted names and sizes."""
import glob, hashlib, os
from adapters.hyperliquid_futures import HL_FUTURES_DIR as H

fs = sorted(glob.glob(str(H) + "/*.feather"))
h = hashlib.sha256("".join(f"{os.path.basename(f)}:{os.path.getsize(f)};" for f in fs).encode()).hexdigest()[:12]
print(f"[RB1-SEEN] pid {os.getpid()} bar dir {H}: {len(fs)} files, names+sizes sha256 {h}", flush=True)
