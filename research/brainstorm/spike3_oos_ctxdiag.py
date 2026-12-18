"""SPIKE3-DATA diagnosis (user 2026-12-18: "find the exact cause first"): why ctxs 2026-10-20 rebuilt on AWS differs from the kept file in
3,005 cells (open_interest, day_ntl_vlm; last-digit float differences, east_proof_20261020.log).
    python3 -I research/brainstorm/spike3_oos_ctxdiag.py <raw.csv (decompressed asset_ctxs/20261020)> <old.parquet (ctxs/)> <new.parquet (r2/scratch/ctxs/)>
Parses the raw CSV the way master_ctx_ingest.py does (pd.read_csv defaults) and with each float parser pandas offers (float_precision None,
"high", "legacy", "round_trip"; engine "pyarrow"), and with Python's float() on the raw text (correctly rounded). For each, every float column
is compared exactly with the old and the new file (same row order: the ingest keeps the CSV order). Prints cells off per column per variant,
and the machine (arch, pandas, numpy, pyarrow). Information only: it changes no file.
"""
import io, platform, sys
import numpy as np, pandas as pd, pyarrow

RAW, OLD, NEW = sys.argv[1:4]
raw = open(RAW, "rb").read()
old, new = pd.read_parquet(OLD), pd.read_parquet(NEW)
txt = pd.read_csv(io.BytesIO(raw), dtype=str)
fcols = [c for c in old.columns if old[c].dtype.kind == "f"]
print(f"[DIAG] machine {platform.machine()} {platform.system()}; python {platform.python_version()}; pandas {pd.__version__}; numpy {np.__version__}; "
      f"pyarrow {pyarrow.__version__}; rows raw {len(txt):,} old {len(old):,} new {len(new):,}; float columns {fcols}")
assert len(txt) == len(old) == len(new)
V = {"default (ingest)": dict(), "high": dict(float_precision="high"), "legacy": dict(float_precision="legacy"),
     "round_trip": dict(float_precision="round_trip"), "pyarrow engine": dict(engine="pyarrow")}
P = {k: pd.read_csv(io.BytesIO(raw), **kw) for k, kw in V.items()}
P["python float()"] = pd.DataFrame({c: txt[c].map(lambda s: float(s) if isinstance(s, str) else np.nan) for c in fcols})
for name, df in P.items():
    for ref_name, ref in (("old", old), ("new", new)):
        offs = {}
        for c in fcols:
            x, y = df[c].values.astype(float), ref[c].values.astype(float)
            offs[c] = int((~((x == y) | (np.isnan(x) & np.isnan(y)))).sum())
        print(f"[DIAG] {name:17s} vs {ref_name}: cells off {sum(offs.values()):,}  " + ", ".join(f"{c} {n}" for c, n in offs.items() if n))
d = (old.open_interest.values != new.open_interest.values)
i = np.flatnonzero(d)[:3]
print(f"[DIAG] examples open_interest rows {list(i)}: raw text {list(txt.open_interest.values[i])}; old {[repr(x) for x in old.open_interest.values[i]]}; "
      f"new {[repr(x) for x in new.open_interest.values[i]]}")
