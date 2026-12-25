# LIVE1 step 4: burst-counting replay (design)

User 2026-12-25: "yes, write the burst-counting design". Question: run the model on the live recordings. How many bursts would it have
caught? Nothing here is built or launched until the user says yes. This file is the design only.

## 1. What it answers

For each recorded day it gives the model's calls, the real HL bursts (BURST1, K = 7.5, H = 60), and how many bursts had a call in the
30 s before they started. These are the test-month figures, now on live data. The headline is 20 calls a day. 5 and 50 are printed beside it.

## 2. The timing problem (needs a user decision)

Every input and the burst rule itself measure a coin against its own past 7 days (burst1.norms: samples in
[hour start - 7 d, hour start - 60 s)). Until a coin-hour has that history, it has no norm, so no inputs, no labels and no bursts.

The recorder (i-05951a1943c68c238) runs from 2026-12-25 04:28 to 2027-01-01 04:28 UTC. Its first full hour is 05:00 on Dec 25.
With full 7-day norms, the first scoreable hour is 2027-01-01 05:00, just after the recorder stops. **This recording alone gives 0
scoreable days.** (Checker confirmed: the first hour with a norm is h = 168 from S0.) USER CHOICE 2026-12-25: **A**.
The options:

- **A (recommended): a second recorder, launched before Jan 1, runs N more days.** It is the same machine and the same code, with a
  1-hour overlap so nothing is missed, at about $3.1 a day. 7 more days is about $22 and gives 7 scored days (Jan 1 to Jan 8). A live
  alarm needs a recorder running anyway, so this is not wasted.
- B: fill the week before Dec 25 from the archives. HL node fills are requester-pays. The Binance and OKX daily archives are free. It
  mixes two data sources in the norms, and the data refresh is on hold, so this is not recommended.
- C: let the norm rule's own "at least half the samples" clause start the norms after 3.5 days. That gives about 3.5 scored days from
  the current recording with no new spend, but the norms of those days rest on 3.5 to 7 days of history, not 7. It is a weaker test.

## 3. Steps (one script, live1_replay.py, plus two small changes)

1. **CONVERT the recordings to the training layouts.** The raw lz4 hour files from s3 brainstorm/live1/rec/<id>/ (read only) go to
   local parquet:
   - HL trades become the spike3 ticks layout, one file per day: coin, time (exchange ms), seq, tid, px, sz, usd, side_buy (side ==
     "B"), on_book = True, dir = "", forced / backstop / adl / twap = False, taker (users[0] if side B else users[1]).
     - Dedupe on (coin, tid). HL sends recent trades again on every subscribe, so each reconnect repeats a few. The same dedupe
       covers the overlap hour between the two recorders (option A); for books, the lowest-exchange-time rule already picks one snapshot.
     - seq = receive order.
     - The node-only fields are set empty; the no-node model never reads them.
   - Binance aggTrade becomes the xv1 layout, bn/<HL coin>/<YYYY-MM>.parquet: time = "T", px = "p", qty = "q", buyer_maker = "m",
     agg_id = "a". Dedupe on agg_id.
   - OKX trades-all becomes the xv2 layout, okx/<HL coin>/<YYYY-MM>.parquet: time = "ts", px, size (contracts), taker_buy (side ==
     "buy"), trade_id. Dedupe on trade_id. trades-all is per fill, which matches the archive's one row per trade_id.
   - HL l2Book becomes the SPIKE2 A0 layout, book_<COIN>.parquet. Per minute, the snapshot with the lowest exchange time in that minute
     (build8_l2's rule), using build8_l2.snap_row unchanged.
2. **LABELS: sec1_labels.py, unchanged except for two small changes.**
   - burst1.S0 (grid start) can be set by env SEC1_S0. The default is unchanged. Here it is the first full recorded hour, so the grid
     is about 14 days, not a year.
   - The receipt "HL bursts total = 158,825" is printed as n/a when SEC1_S0 is set, and burst1's RECEIPT line prints the real S0
     (it now says "from 2025-12-31" in fixed text).
   - Its bursts, triggers and labels (y30, IN-BURST, next_ratio, next_exact_ms) come from the converted ticks by its own code.
3. **INPUTS: sec1_features.py, unchanged.** Its LEAD CHECK runs as in training.
4. **SCORE:**
   - The model is the no-node October fold, s3 brainstorm/sec1/walk/i-013daa4e4bb4625da/fold_2026-10/main.txt (231 inputs, the
     names read from the model).
   - Thresholds come from that fold's stop_2026-09 scores, using sec1_eval.threshold at 5, 20 and 50 a day. Receipt: they must equal
     the logged 0.18725 / 0.160198 / 0.136162 (sec1ne.log) to the printed digits.
   - Rows: y30 >= 0 and not IN-BURST, as in eval.
   - Calls come from sec1_eval.calls, with the 60 s lockout per coin.
5. **COUNT, per scored UTC day and pooled:**
   - calls and calls a day ("20 a day" names the threshold set on September; the real rate on December and January data will
     differ, and this line shows it)
   - hits (y30 = 1) and the hit share; the test months gave 0.1542 at 20 a day (no-node)
   - HL bursts that started that day
   - bursts **caught**: a call with y30 = 1 and NEXT(s) = that burst's start (so caught calls are a subset of hits)
   - catch share = caught / bursts
   - bursts that could not be caught: every second of [start - 30, start - 1] is not eligible (y30 < 0 or IN-BURST), as in eval
   - median warning seconds on hits
   - burst size in bp (sec1_size's BURST MOVE) for caught and missed bursts

   Plus a per-coin table.
6. **LIVE DELAY (report only):** receive time minus exchange time per venue (median, p90, p99). The replay stamps trades by exchange
   time. A real-time alarm sees them only on receipt, so this shows how late it would be.

## 4. Known differences from training (stated in the report, not fixed)

- HL trades come from the websocket, not node fills. The archive compare (step 2 part 2, not yet run) would confirm they are the same
  trades, side and order. Until it runs, the side meaning ("B" = taker buy) and whether off-book liquidations appear are taken from
  the docs.
- Binance aggTrade carries both "q" and "nq". They can differ on some trades, and which one the training archive's quantity matches is
  unchecked. "q" is used until the step 2 part 2 archive compare settles it (added to that compare).
- Book snapshots arrive about every 18 s live, against about 0.55 s in the archive. The minute row is therefore taken 0 to 18 s into
  the minute, not about 0.5 s. The median snap_off_s is printed.
- The model is October's no-node fold. It was trained on data that ended in September, so it is about 3 months older than the live
  data. No retrain.

## 5. Machine and cost (estimate)

- The recorder's first half hour (04:28-05:00, 5 streams) is about 5.3 MB lz4 on the S3 listing. That is about 10 MB an hour, so
  about 1.7 GB lz4 for 7 days and 3.4 GB for 14.
- An m7i.2xlarge (32 GB, about $0.40/h) should take 1 to 2 h: about $0.80, worst case $1.20 at a 3 h hard stop.
- S3 reads are in the same region, so there are no paid transfers.
- Option A's second recorder (about $22 for 7 days): the user chose it 2026-12-25 with the ~$22 stated in the option. The replay run (~$1) still needs its own yes.

## 6. Order of work after a yes

1. The user picks A, B or C.
2. Write live1_replay.py and the two small changes, with selftests run on AWS. Checker review.
3. If A: launch the second recorder before 2027-01-01 03:28 UTC (a 1-hour overlap).
4. After the last scored day closes: one replay run, a NUMBERS section and a report.
