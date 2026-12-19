# FILL1: fill engine for the SPIKE3 backtest (design, 2026-12-18)

Purpose (user 2026-12-18): a fill engine that gives the price a real order would get. Trade rules (side, entry, exit) are NOT part of
this; they wait for the model results and the user's post-model analysis. The engine prices one order; the trade rules will call it later.

## 1. The engine

`fill(coin, t_decision, side, usd, delay_s)`:
- **Book used:** the archive l2Book snapshot of the coin with the SMALLEST receive time (outer `time`, when an observer got it) at or
  after target = t_decision + delay_s. Not the exchange time: receive time is when we could have acted.
- **Which files:** the hour folders of the target and of the next hour, plus the previous hour. The folder hour may not be keyed on
  receive time. The minimum is taken over every line of those files, not the first match in file order, because a file can hold
  non-monotone steps (build8 counts them).
- **Stale guard:** if that snapshot is more than 10.0 s after t_decision + delay_s, there is no fill (reason "no book"). In this window
  (2026-10-14 to 2026-12-02) the snapshots come about 5.4 s apart (they came about 0.54 s apart before 2026-03),
  so the guard is 10 s: one normal gap passes, a longer stall does not. Run 1 used 2.0 s, which dropped most moments
  (user chose 10 s, 2026-12-19).
- **Exchange time** is information only. A snapshot can arrive on time and still carry an old exchange time when the collector lags;
  receive minus exchange is printed, not used as a guard.
- **Crossed book** (best bid >= best ask): no fill (reason "crossed").
- **Empty side** (no bids or no asks): no fill (reason "empty side"); the code must handle a side of length 0.
- **Walk:** a buy walks the asks from the best price, a sell walks the bids, until `usd` (price x size) is filled. If the 20 stored levels
  hold less, there is no fill (reason "depth").
- **Output:** average fill price, mid, spread (bp), slippage against mid (bp, the cost side positive), levels used, and the snapshot's
  receive and exchange times.
- **Fee:** taker 0.045% of notional per side (user 2026-12-18). A round trip is 0.09%.

Sizes (user 2026-12-18): $90, $100, $120. Delays: 0.5, 1, 2 and 5 s after the end of the decision minute.

## 2. First test: needs no trade rules

**What gets priced.** A buy and a sell at the same moment. Instant round-trip cost = (buy fill - sell fill) / mid + 0.09%. This is the
cost of getting in and straight out again, before any price move.

**Moments:**
- **BURST:** every burst start (y(m) = 1 and y(m-1) = 0, the same rule as spike3_whipsaw.py) in the r2 label files with t_utc in
  [2026-10-14 00:00, 2026-12-02 23:59]. The decision moment is the end of minute m, so t_decision = m + 60 s.
  Receipt: this count per coin is printed next to (r2 log bursts - training log bursts), which is 850 in all. The two can differ, because
  the last minutes of 2026-10-13 can be label rows in r2 only. Every difference is printed by coin and minute, not asserted equal.
- **ORDINARY:** label minutes in the same window as BURST, eligible when all of these hold:
  - y(m) = 0 and in_burst(m) = 0;
  - no y = 1 among the KNOWN label rows of m+1 .. m+360 (unknown minutes do not count against it);
  - m <= the coin's last label minute - 360 min, so the next 6 hours exist.
  5,000 are drawn uniformly from the pooled eligible rows of all coins (seed 20261218). The count of label rows excluded by each rule
  is printed. The moment is the end of minute m.

**Reported, from a log printed by a script:**
- Per group, per delay and per size. The groups are BURST, ORDINARY, and BURST split into calm = 1, calm = 0 and calm blank; the three
  counts add up to BURST.
  - moments, fills, and no-fills by reason;
  - the median and 90th percentile of the spread, the slippage per side and the instant round-trip cost.
- Per coin: the same at 1 s and $100.
- Book timing: the median and largest gap between snapshots, and the receive minus exchange time (median, 90th percentile). This is a
  check on the delay.

**Receipts:**
- BURST: the count per coin against the label logs, with differences listed as above (not asserted equal).
- Selftest on a made-up book with a known answer: walk, crossed book, depth, stale guard.
- 100 random fills are recomputed by a slow plain loop, with the same answer to 1e-12.

## 3. Data and machine

- **Data:** raw `s3://hyperliquid-archive/market_data/<day>/<H>/l2Book/<COIN>.lz4` (requester pays, region us-east-1), only the coin-hours
  that hold a moment. Label files come from brainstorm/spike3/labels/ (training) and spike3_oos/r2/labels/ (new).
- **Machine:** us-east-2, the same as build8 (the account blocks EC2 in us-east-1). One spot machine, with regular price as the fallback.
- **Output:** brainstorm/fill1/<instance id>/, a new prefix. Nothing existing is touched.
- **Cost:** the WORST case is at most 50 days x 26 coins of l2Book, about 25 GB, plus the cross-region transfer at about $0.01/GB = $0.25,
  plus the machine for at most 2 h at on-demand rates. Under $2 in all. It needs the user's yes first.

## 4. Limits to state in the write-up

- Trades between the snapshot and our order are not seen. This matters most in bursts, where the book moves inside the ~5.4 s between snapshots; the snapshot used
  is always at or after the target and can be up to 10 s later, so the price seen is from after the order time, never before.
- The book is about 0.3 s old on average, plus the delay. The collector is likely close to the exchange, so our own latency will be
  worse: read 0.5 s as the best case.
- Order size is rounded to the coin's size decimals: a few cents of notional, nothing in bp.
- The fee on the sell side is on the sale notional, not the dollar size: under 0.1 bp at these sizes.

## 5. Not in this design

- trade rules, holding time, exits;
- the model and its threshold;
- portfolio and capital rules;
- funding, which is negligible over minutes and needs a holding time first;
- a queue position for resting (maker) orders, since all fills here are taker.
