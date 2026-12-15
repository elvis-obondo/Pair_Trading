"""SPIKE1: coverage of the order book (build8) and liquidation (build2 day files) data for the 26 coins (user, 2026-12-14: "check coverage first").
Data check only; decides nothing.

Usage: python -I research/brainstorm/spike1_coverage.py <coins26.txt> <out_dir>
Reads, with column projection, straight from S3 (pyarrow S3FileSystem, ap-northeast-1 credentials of the aws CLI):
  s3://pair-trading-hl-289869684922/build8/full/<day>_l2.parquet   columns coin, minute (epoch minute), mid, crossed
  s3://pair-trading-hl-289869684922/build2/d3/day/<day>.parquet    columns coin, minute, liq_forced_long_usd, liq_forced_short_usd, backstop_liq_usd, adl_usd
Days = 20250525 .. 20261013 (the SPIKE1 span), 507 days.
Per coin and day:
  book_rows   = minutes with an order-book row;  book_ok = of those, mid not NaN and crossed == 0
  trade_file  = the build2 day file exists; trade_rows = minutes with a row for the coin (a minute with no trade has no row, so this is NOT coverage);
  liq_min     = minutes with any of the 4 liquidation/ADL columns > 0; liq_usd = their sum.
A coin's days start at its first day with a trade row (listing), so days before listing are not counted as missing.
Prints per coin: days, book days missing (no book row all day), share of minutes with book_ok, days with book_ok < 95% of 1,440, trade days missing,
  liquidation minutes and USD; and the dates with no book file at all. Writes <out_dir>/spike1_coverage_by_coin_day.parquet.
"""
import os, sys
import numpy as np, pandas as pd
import pyarrow.parquet as pq
from pyarrow import fs

COINS = [c.strip() for c in open(sys.argv[1]) if c.strip()]
OUT = sys.argv[2]
assert len(COINS) == 26, len(COINS)
S3 = fs.S3FileSystem(region="ap-northeast-1")
BK = "pair-trading-hl-289869684922"
DAYS = pd.date_range("2025-05-25", "2026-10-13", freq="D").strftime("%Y%m%d").tolist()
assert len(DAYS) == 507
LIQ = ["liq_forced_long_usd", "liq_forced_short_usd", "backstop_liq_usd", "adl_usd"]


def read(path, cols):
    try:
        return pq.read_table(f"{BK}/{path}", columns=cols, filesystem=S3).to_pandas()
    except (FileNotFoundError, OSError) as e:
        if "Path does not exist" in str(e) or isinstance(e, FileNotFoundError) or "NoSuchKey" in str(e):
            return None
        raise


rows, nobook, notrade = [], [], []
for i, day in enumerate(DAYS):
    b = read(f"build8/full/{day}_l2.parquet", ["coin", "minute", "mid", "crossed"])
    t = read(f"build2/d3/day/{day}.parquet", ["coin", "minute"] + LIQ)
    if b is None:
        nobook.append(day)
    if t is None:
        notrade.append(day)
    if b is not None:
        b["coin"] = b.coin.astype(str); b = b[b.coin.isin(COINS)]
        b["ok"] = b.mid.notna() & (b.crossed == 0)
        bg = b.groupby("coin").agg(book_rows=("minute", "nunique"), book_ok=("ok", "sum"))
    if t is not None:
        t["coin"] = t.coin.astype(str); t = t[t.coin.isin(COINS)]
        t["liq"] = t[LIQ].fillna(0).sum(axis=1)
        tg = t.groupby("coin").agg(trade_rows=("minute", "nunique"), liq_min=("liq", lambda x: int((x > 0).sum())), liq_usd=("liq", "sum"))
    for c in COINS:
        rows.append(dict(coin=c, day=day, book_file=b is not None, trade_file=t is not None,
                         book_rows=int(bg.book_rows.get(c, 0)) if b is not None else 0, book_ok=int(bg.book_ok.get(c, 0)) if b is not None else 0,
                         trade_rows=int(tg.trade_rows.get(c, 0)) if t is not None else 0, liq_min=int(tg.liq_min.get(c, 0)) if t is not None else 0,
                         liq_usd=float(tg.liq_usd.get(c, 0.0)) if t is not None else 0.0))
    if i % 50 == 0:
        print(f"[COV] {day} done ({i + 1}/507)", flush=True)

R = pd.DataFrame(rows)
os.makedirs(OUT, exist_ok=True)
R.to_parquet(os.path.join(OUT, "spike1_coverage_by_coin_day.parquet"), index=False)
print(f"\n[COV] days with no order-book file: {len(nobook)}: {' '.join(nobook)}")
print(f"[COV] days with no trade file: {len(notrade)}: {' '.join(notrade)}")
print(f"\n[COV] per coin, from its first day with a trade row to 20261013:")
print(f"{'coin':8s} {'first':9s} {'days':>5s} {'no_book_day':>11s} {'book_ok_min%':>12s} {'days<95%':>8s} {'no_trade_file':>13s} {'liq_min':>8s} {'liq_usd_M':>10s}")
for c in COINS:
    r = R[R.coin == c]
    first = r[r.trade_rows > 0].day.min()
    r = r[r.day >= first]
    n = len(r)
    print(f"{c:8s} {first:9s} {n:5d} {int((r.book_rows == 0).sum()):11d} {r.book_ok.sum() / (n * 1440):12.1%} {int((r.book_ok < 0.95 * 1440).sum()):8d} "
          f"{int((~r.trade_file).sum()):13d} {int(r.liq_min.sum()):8,} {r.liq_usd.sum() / 1e6:10.1f}")
