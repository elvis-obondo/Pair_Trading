"""SPIKE2 step A0: per-coin minute tables of order book (build8) and trade-file (build2) columns, from the daily all-coin files. Data only.

    python -I research/brainstorm/spike2_extract.py <coins_file> <out_dir> [first_day last_day]

Design: research/brainstorm/SPIKE2_DESIGN.md (user, 2026-12-14). Coverage: logs/spike1/coverage_book_liq.log (checker GO).
Days: 20250525 .. DATA_END (env, YYYYMMDD; default 20261013) unless given. Reads straight from S3 (pyarrow S3FileSystem, ap-northeast-1):
  build8/full/<day>_l2.parquet: coin, minute (epoch minute), spread_bp, crossed, mid, bid/ask_d10/25/50, imb_10/25/50, slip_buy_1k, slip_sell_1k
  build2/d3/day/<day>.parquet: coin, minute (UTC), taker_buy_usd, taker_sell_usd, n_trades, n_taker_wallets, open_taker_usd, close_taker_usd,
    open_buy_usd, open_sell_usd, close_buy_usd, close_sell_usd, twap_taker_usd, top3_taker_share, liq_forced_long_usd, liq_forced_short_usd,
    backstop_liq_usd, adl_usd
Writes <out_dir>/book_<COIN>.parquet (one row per minute with a book row; minute as UTC timestamp, naive) and
       <out_dir>/trades2_<COIN>.parquet (one row per minute with a trade row), plus <out_dir>/days_book.txt and days_trades.txt (the days whose
       file exists), so a day with no file is told apart from a day with no rows. Missing file = FileNotFoundError / "Path does not exist";
       anything else raises.
Prints per coin: book rows, trade rows, and the duplicate (coin, minute) count of each (expected 0, checker 2026-12-14 coverage review).
"""
import os, sys
import numpy as np, pandas as pd
import pyarrow.parquet as pq
from pyarrow import fs

COINS = [c.strip() for c in open(sys.argv[1]) if c.strip()]
OUT = sys.argv[2]
D0, D1 = (sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else ("20250525", (os.environ.get("DATA_END") or "20261013"))
DAYS = pd.date_range(D0, D1, freq="D").strftime("%Y%m%d").tolist()
S3 = fs.S3FileSystem(region="ap-northeast-1")
BK = "pair-trading-hl-289869684922"
BC = ["coin", "minute", "mid", "crossed", "spread_bp"] + [f"{s}_d{b}" for s in ("bid", "ask") for b in (10, 25, 50)] + \
     ["imb_10", "imb_25", "imb_50", "slip_buy_1k", "slip_sell_1k"]
TC = ["coin", "minute", "taker_buy_usd", "taker_sell_usd", "n_trades", "n_taker_wallets", "open_taker_usd", "close_taker_usd", "open_buy_usd",
      "open_sell_usd", "close_buy_usd", "close_sell_usd", "twap_taker_usd", "top3_taker_share", "liq_forced_long_usd", "liq_forced_short_usd",
      "backstop_liq_usd", "adl_usd"]
print(f"[A0] coins {len(COINS)}; days {DAYS[0]} .. {DAYS[-1]} ({len(DAYS)})", flush=True)


def read(path, cols):
    try:
        return pq.read_table(f"{BK}/{path}", columns=cols, filesystem=S3).to_pandas()
    except (FileNotFoundError, OSError) as e:
        if isinstance(e, FileNotFoundError) or "Path does not exist" in str(e) or "NoSuchKey" in str(e):
            return None
        raise


B, T, db, dt = {c: [] for c in COINS}, {c: [] for c in COINS}, [], []
for i, day in enumerate(DAYS):
    b = read(f"build8/full/{day}_l2.parquet", BC)
    if b is not None:
        db.append(day)
        b["coin"] = b.coin.astype(str)
        b = b[b.coin.isin(COINS)]
        b["minute"] = pd.to_datetime(b.minute, unit="m")
        for c, g in b.groupby("coin"):
            B[c].append(g.drop(columns="coin"))
    t = read(f"build2/d3/day/{day}.parquet", TC)
    if t is not None:
        dt.append(day)
        t["coin"] = t.coin.astype(str)
        t = t[t.coin.isin(COINS)]
        t["minute"] = pd.to_datetime(t.minute).dt.tz_convert(None)
        for c, g in t.groupby("coin"):
            T[c].append(g.drop(columns="coin"))
    if i % 50 == 0:
        print(f"[A0] {day} ({i + 1}/{len(DAYS)})", flush=True)

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "days_book.txt"), "w").write("\n".join(db) + "\n")
open(os.path.join(OUT, "days_trades.txt"), "w").write("\n".join(dt) + "\n")
print(f"[A0] days with a book file {len(db)}, with a trade file {len(dt)}")
for c in COINS:
    bb = pd.concat(B[c], ignore_index=True).sort_values("minute") if B[c] else pd.DataFrame(columns=BC[1:])
    tt = pd.concat(T[c], ignore_index=True).sort_values("minute") if T[c] else pd.DataFrame(columns=TC[1:])
    bb.to_parquet(os.path.join(OUT, f"book_{c}.parquet"), index=False)
    tt.to_parquet(os.path.join(OUT, f"trades2_{c}.parquet"), index=False)
    print(f"[A0] {c:8s} book rows {len(bb):,} dup minutes {int(bb.minute.duplicated().sum())}; trade rows {len(tt):,} dup minutes {int(tt.minute.duplicated().sum())}")
print("[A0] done")
