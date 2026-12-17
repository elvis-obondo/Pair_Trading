"""SPIKE3 step 1: the burst label for every coin and minute, its price norm, and the IN-BURST and CALM tags. Data only, no inputs.

    python3 -I research/brainstorm/spike3_labels.py <rows_dir> <coins_file> <out_dir>

Design: research/brainstorm/SPIKE3_DESIGN.md (checker GO 2026-12-17; user answers 2026-12-17). Reads the SPIKE2 step A rows
(<rows_dir>/<coin>_spike2.parquet, spike2_build.py, checker GO): one row per minute t with mid (the price of minute t), f_total_usd and
flow_blank (taker buys + sells of minute t; blank minutes are blank), block (7-day blocks from the coin's T0) and total_norm_usd (the SPIKE1
weekly trading norm of the block before: middle 24-hour total / 288, from 24-hour sums wholly inside that block).

PRICE mid[m]: the step A price of minute m. Sources (spike1_build.py / HL-FILL1): fill1 mids to 2026-07-07 (ctxs mid_px of that minute, else
a G8 book snapshot inside the minute, else a synthetic mid from fills in [m - 5 min, m)), and asset-context mid_px floored to the minute from
2026-07-08. Every source is stamped inside minute m or before it, so mid[m] is known at the end of minute m. (The lead check of step 2
re-tests this on raw data.)

DECISION MOMENT: the end of minute m. LABEL ROW: mid[m .. m+5] all present, no blank flow minute in m+1 .. m+5, and both norms present.
  BIG(m)   = max over k = 1..5 of |mid[m+k] / mid[m] - 1|             (the biggest move in the next 5 minutes; reads m .. m+5 only)
  TRADE(m) = f_total_usd summed over minutes m+1 .. m+5                 (reads m+1 .. m+5 only)
  PRICE NORM of block b = the middle BIG(j) over minutes j of block b-1 whose window lies wholly inside b-1: j + 5 <= its last minute,
    so j <= B - 6 for a block [B0, B) (checker 2026-12-17). Only j with BIG defined (mid[j .. j+5] present).
  TRADING NORM = total_norm_usd x 5 / 5 = total_norm_usd (it is already a 5-minute share: middle 24-hour total / 288).
  Row m uses the norms of block(m) (both from block(m) - 1).
  y(m) = 1 when BIG(m) >= 7.5 x price norm AND TRADE(m) >= 7.5 x trading norm (ratios rounded to 6 significant digits before the test,
    as the SPIKE1/2 start rule). No minimum dollar volume (user 2026-12-17).
TAGS (report only, user yes 2026-12-17):
  IN-BURST(m) = y(m - 5) = 1: the 5 minutes just ended (m-4 .. m, measured from mid[m-5]) were a burst by the same rule.
  CALM(m) = no y(j) = 1 for j in m-364 .. m-5: no burst window (j+1 .. j+5) ended in the 6 hours before the end of minute m. A new definition
    built on this label (checker 2026-12-17); 6 h matches the old 360-minute episode length. STRICT (user 2026-12-17: "use the strict calm
    rule"): CALM is 1 or 0 only when every j in m-364 .. m-5 is a label row (all 6 hours known); otherwise blank. Blank before 360 minutes.
  A BURST = a run of consecutive minutes with y = 1 (for counting only). A CALM BURST = a run whose first minute is CALM.
RECEIPTS (printed; R1 and R2 stop the coin with exit 2):
  R1 the largest j used for each block's price norm is B - 6 (or earlier, when B-6 has no BIG); no j of block b-1 reads a minute of block b.
  R2 BIG, TRADE and y on 2,000 random label rows per coin, recomputed by a plain loop over mid[m .. m+5] and flow minutes m+1 .. m+5, equal the
     vectorised values (BIG and TRADE relative difference < 1e-12, y equal); and the vectorised BIG(m), recomputed on prices with every mid
     before m and after m+5 set blank, is unchanged (the vectorised label reads only m .. m+5; checker 2026-12-17).
  R3 counts per coin: minutes, label rows, y = 1 rows and share, bursts, calm bursts, in-burst rows, calm rows; price norm per block (median of
     blocks); SPIKE2 starts s with a y = 1 row at some m in s-5 .. s-1 (overlap with the old starts; information only).
Writes <out_dir>/<coin>_spike3_labels.parquet: coin, t_utc (= m), block, label_row, big, trade5, price_norm, trade_norm, ratio_big,
  ratio_trade, y, in_burst, calm.
"""
import os, sys
import numpy as np
import pandas as pd

RD, CF, OUT = sys.argv[1:4]
coins = [c.strip() for c in open(CF) if c.strip()]
KS = 7.5
r6 = lambda v: np.array([float(f"{x:.6g}") if x == x else np.nan for x in v])
os.makedirs(OUT, exist_ok=True)
tot = []


def big_of(mid):
    """BIG(m): biggest |move| from mid[m] over m+1..m+5; blank if any of mid[m..m+5] is blank or past the end."""
    n = len(mid)
    fut = np.full((n, 5), np.nan)
    for k in range(1, 6):
        fut[: n - k, k - 1] = mid[k:]
    b = np.abs(fut / mid[:, None] - 1).max(axis=1)
    b[np.isnan(mid) | np.isnan(fut).any(axis=1)] = np.nan
    return b


for COIN in coins:
    d = pd.read_parquet(os.path.join(RD, f"{COIN.lower()}_spike2.parquet"),
                        columns=["t_utc", "block", "mid", "f_total_usd", "flow_blank", "total_norm_usd", "state", "is_start"])
    d = d.sort_values("t_utc").reset_index(drop=True)
    assert (d.t_utc.diff().dropna() == pd.Timedelta(minutes=1)).all(), f"{COIN}: minutes not consecutive"
    n = len(d)
    mid = d.mid.values
    fl = np.where(d.flow_blank.values, np.nan, d.f_total_usd.values)
    blk = d.block.values

    big = big_of(mid)
    # TRADE(m): flow over m+1..m+5; blank if any minute is blank or past the end
    ft = np.full((n, 5), np.nan)
    for k in range(1, 6):
        ft[: n - k, k - 1] = fl[k:]
    trade = ft.sum(axis=1)                      # nan if any is nan
    # price norm: middle BIG(j) over j of block b-1 with j+5 in block b-1 (j <= B-6)
    jb = np.full(n, -1)
    jb[: n - 5] = blk[5:]
    inside = (jb == blk) & ~np.isnan(big)
    pn_blk = pd.Series(big[inside]).groupby(blk[inside]).median()
    lastj = pd.Series(np.flatnonzero(inside)).groupby(blk[inside]).max()
    # R1
    bstart = pd.Series(np.arange(n)).groupby(blk).min()
    r1 = []
    for b, j in lastj.items():
        if b + 1 in bstart.index:
            B = bstart[b + 1]
            r1.append(B - j)
            if j + 5 > B - 1:
                print(f"[SP3] {COIN} R1 FAIL: block {b} uses j = {j}, B = {B}"); sys.exit(2)
    pnorm = pd.Series(blk - 1).map(pn_blk).values
    tnorm = d.total_norm_usd.values
    rb, rt = big / pnorm, trade / tnorm
    lab = ~np.isnan(big) & ~np.isnan(trade) & ~np.isnan(pnorm) & ~np.isnan(tnorm) & (tnorm > 0) & (pnorm > 0)
    y = lab & (r6(rb) >= KS) & (r6(rt) >= KS)

    # R2: plain-loop recompute on 2,000 random label rows
    rng = np.random.default_rng(1)
    li = np.flatnonzero(lab)
    off = 0
    for m in rng.choice(li, min(2000, len(li)), replace=False):
        b2 = max(abs(mid[m + k] / mid[m] - 1) for k in range(1, 6))
        t2 = sum(fl[m + k] for k in range(1, 6))
        y2 = (float(f"{b2 / pnorm[m]:.6g}") >= KS) and (float(f"{t2 / tnorm[m]:.6g}") >= KS)
        off += (abs(b2 - big[m]) > 1e-12 * max(b2, 1e-300)) or (abs(t2 - trade[m]) > 1e-12 * max(t2, 1e-300)) or (y2 != y[m])
        mm = mid.copy(); mm[:m] = np.nan; mm[m + 6:] = np.nan
        off += not (big_of(mm[max(0, m - 1): m + 12])[1 if m > 0 else 0] == big[m])   # the VECTORISED BIG on the blanked prices
    if off:
        print(f"[SP3] {COIN} R2 FAIL: {off} values off"); sys.exit(2)

    yi = y.astype(np.int8)
    in_burst = np.zeros(n, bool); in_burst[5:] = y[:-5]
    # CALM: no y in m-364..m-5 (window sum of y over 360 rows ending at m-5); needs 360 rows of history
    cs = np.concatenate([[0], np.cumsum(yi)])
    calm = np.full(n, np.nan)
    idx = np.arange(n)
    ok = idx - 364 >= 0
    calm[ok] = ((cs[idx[ok] - 4] - cs[idx[ok] - 364]) == 0).astype(float)
    cl = np.concatenate([[0], np.cumsum(lab.astype(np.int64))])
    full6 = np.zeros(n, bool)
    full6[ok] = (cl[idx[ok] - 4] - cl[idx[ok] - 364]) == 360           # every j in m-364..m-5 is a label row
    calm[~full6] = np.nan
    # bursts = runs of y
    st = y & ~np.concatenate([[False], y[:-1]])
    nb, ncb = int(st.sum()), int((st & (calm == 1)).sum())
    s2 = np.flatnonzero(d.is_start.values.astype(bool))
    ov = sum(y[max(0, s - 5): s].any() for s in s2)
    print(f"[SP3] {COIN}: minutes {n:,}; label rows {int(lab.sum()):,}; y=1 {int(y.sum()):,} ({y.sum() / max(lab.sum(), 1):.4%}); bursts {nb:,}; "
          f"calm bursts {ncb:,}; in-burst rows {int(in_burst.sum()):,}; calm label rows {int(((calm == 1) & lab).sum()):,}; "
          f"price norm median over blocks {np.nanmedian(pn_blk.values):.5f}; R1 B-j min {min(r1) if r1 else 'n/a'} (blocks {len(r1)}); R2 2,000 rows 0 off; "
          f"SPIKE2 starts {len(s2):,}, with y=1 in s-5..s-1: {ov:,}", flush=True)
    tot.append((COIN, n, int(lab.sum()), int(y.sum()), nb, ncb))
    pd.DataFrame({"coin": COIN, "t_utc": d.t_utc.values, "block": blk, "label_row": lab, "big": big, "trade5": trade, "price_norm": pnorm,
                  "trade_norm": tnorm, "ratio_big": rb, "ratio_trade": rt, "y": y, "in_burst": in_burst, "calm": calm}
                 ).to_parquet(os.path.join(OUT, f"{COIN.lower()}_spike3_labels.parquet"), index=False)

T = pd.DataFrame(tot, columns=["coin", "minutes", "label_rows", "y1", "bursts", "calm_bursts"])
print(f"\n[SP3] ALL {len(T)} coins: minutes {T.minutes.sum():,}; label rows {T.label_rows.sum():,}; y=1 {T.y1.sum():,} "
      f"({T.y1.sum() / T.label_rows.sum():.4%}); bursts {T.bursts.sum():,}; calm bursts {T.calm_bursts.sum():,}")
