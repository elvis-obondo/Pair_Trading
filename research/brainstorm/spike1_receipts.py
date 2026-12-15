"""SPIKE1: one table of every coin's receipts, read from the build logs. Data only.

    python3 -I research/brainstorm/spike1_receipts.py <coin_logs_dir> <NORM>

Reads <coin>_<NORM>.log (spike1_build.py) and wallet_bins.log (spike1_wallet_bins.py). Prints per coin: starts built / in file, receipt 2 rows off,
receipt 3 bins off, receipt 4 off, rows and rows by state; then the 26-coin totals and the wallet step's last line.
"""
import os, re, sys
L, NORM = sys.argv[1], sys.argv[2]
coins = sorted({f.rsplit("_", 1)[0] for f in os.listdir(L) if f.endswith(f"_{NORM}.log")})
states = ["start", "in_episode", "unusual", "normal", "no_norm", "hole"]
rows, tot = [], {k: 0 for k in ["built", "file", "r2_off", "r3_off", "r4_off", "rows"] + states}
for c in coins:
    s = open(os.path.join(L, f"{c}_{NORM}.log")).read()
    b, fl = (int(x.replace(",", "")) for x in re.search(r"built ([\d,]+), episode file ([\d,]+)", s).groups())
    r2 = sum(int(x) + int(y) for x, y in re.findall(r"off by > 1e-4 relative (\d+), blank in one only (\d+)", s))
    r3 = sum(int(x.replace(",", "")) for x in re.findall(r"RECEIPT 3 .*?, off ([\d,]+),", s))
    m4 = re.search(r"wallets_before off (\d+); top3_share_before off (\d+)", s); r4 = int(m4.group(1)) + int(m4.group(2))
    n = int(re.search(r"RECEIPT 5 rows ([\d,]+)", s).group(1).replace(",", ""))
    st = {k: int(v) for k, v in re.findall(r"^(start|in_episode|unusual|normal|no_norm|hole)\s+(\d+)$", s, re.M)}
    r = {"coin": c, "built": b, "file": fl, "r2_off": r2, "r3_off": r3, "r4_off": r4, "rows": n, **{k: st.get(k, 0) for k in states}}
    rows.append(r)
    for k in tot: tot[k] += r[k]
hdr = list(rows[0].keys())
print(" ".join(f"{h:>10}" for h in hdr))
for r in rows: print(" ".join(f"{r[h]:>10}" for h in hdr))
print(" ".join(f"{'TOTAL':>10}" if h == "coin" else f"{tot[h]:>10}" for h in hdr))
wb = os.path.join(L, "wallet_bins.log")
if os.path.exists(wb): print("wallet step:", open(wb).read().strip().splitlines()[-1])
