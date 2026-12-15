# SPIKE2: rolling 5-minute windows, 1-minute warning, order book and liquidations

Status: design for review (checker, then the user's yes on the open questions). Nothing built.
Decisions it rests on (user, 2026-12-14; see SPIKE1_DATASET_DESIGN.md, "SPIKE2 decisions"):
- Rolling 5-minute windows that step every minute replace the clock windows. The 7.5x / 5x / 6 h rules stay the same.
- One version only: inputs end 1 minute before the window opens.
- Add order-book (build8/full) and liquidation / ADL / open-close (build2/d3/day) inputs. The coverage check passed: logs/spike1/coverage_book_liq.log, checker GO.
- Repeat starts are kept and tagged: a start within 60 minutes of the previous episode's end. They are scored two ways.
- Wallet inputs stay on their 5-minute bins.
- Weekly normals only (the normal SPIKE1-M1 used).

What it rests on: the SPIKE1 weekly build (spike1_build.py, receipts passed, checker GO), the coverage check, and what SPIKE1-M1 full1 showed.
- full1 was stopped at 245 / ~240 tries. Its score had been flat since try ~120.
- Its best tries were small trees, slow learning near the range floor, and spike weight 1–2.
- The timing1 false-alarm and hit-lead checks (checker GO) showed about half of the strict false alarms were 5–30 min early or near misses.
- Two thirds of hits were flagged only at the start window.

## 1. Windows, starts, episodes (step A, per coin)

Window W(t) = minutes [t, t+5), for EVERY minute t from T0 (not only the 5-minute clock).
- move(t) = mid[t+4] / mid[t-1] - 1.
- Trading = taker buys, sells, trades and total over minutes t..t+4. The SPIKE1 rules for price per minute, blank flow minutes and holes apply unchanged.
- OI change = OI[t+4] / OI[t-1] - 1.
- Gap = the oracle gap at minute t+4.

Norms are unchanged from SPIKE1 weekly. They do not depend on the window grid:
- vol = middle |5-minute move| over every start minute of the block before;
- trading = middle 24 h total / 288;
- OI = middle |5-minute OI change|;
- gap = middle |gap|;
- wallets = middle wallet count of the clock windows of the block before.

UNUSUAL, START and EPISODE use the SPIKE1 rules, applied to rolling windows:
- START = the first window with both ratios >= 7.5 (6-significant-digit rounding kept for consistency). The next start is the first such window at or after start + 360 minutes.
- EPISODE = the 360 minutes from the start.
- STATE (first that applies): start, in_episode, hole, no_norm, unusual, normal.

REPEAT tag (new): a start whose minute is within 60 minutes after the previous episode's end (previous start + 360 min) is a repeat. Otherwise it is fresh. The first start of a coin is fresh.

Output per coin: one row per minute-window, about 5 x the SPIKE1 rows, about 18 M rows for all coins.

## 2. Lead (the only timing rule)

Label window t. The alarm is made at the moment minute t-1 opens, which is the end of minute t-2. That is one minute before the window opens.

ONE RULE, with two kinds of input (checker 2026-12-14). Every input in section 3 is listed under one of the two.
- **WINDOW measures** are anything computed on a rolling window W(m). W(m) spans minutes m..m+4 and uses mid[m+4]. These use windows m <= j0 = t - 6 only.
  - W(j0) = minutes t-6..t-2 is the latest window wholly known.
  - W(t-5)..W(t-1) contain minutes >= t-1 and are never read. For example, W(t-3)'s move uses mid[t+1].
- **MINUTE measures** are anything computed on one minute m. These use minutes m <= t - 2 only.
- **Order book:** build8 keeps one snapshot per minute, at whatever exchange time it falls inside the minute. The snapshot of minute t-1 is usually after the alarm, so it is NOT used. This is required, not a convenience. Minutes <= t-2 only.
- **Wallet bins:** the latest 5-minute clock bin that ends at or before t - 1.

Label rows are windows t with state(t) in {start, unusual, normal}. y = is_start(t).
- A window inside an episode is not a label row, as in SPIKE1-M1.
- Under that rule, at a 1-minute lead, windows s+1..s+5 after a start s are in_episode before the start is knowable, because W(s) completes at s+5. So 5 rows per start are left out instead of 1. This is the decided rule, and the user is told.

## 3. Inputs of a label row (coin c, window t)

Per-window measures, at rolling windows, as SPIKE1-M1 (blank where the source is blank, never 0):
- ratio_move, smove;
- ratio_buys, ratio_sells, ratio_trades, ratio_total, buy_share;
- oi_ratio, soi, gap_ratio, sgap;
- flag5, state code.

Wallets (5-minute bins, unchanged): wallets_ratio, repeat, top3_share, top10_share, top10_in_prev, from the latest bin per section 2.

NEW per-minute measures (MINUTE measures, minute m <= t-2), each blank on a missing source:
- Book (build8), as ratios to the coin's own weekly norm. The norm is the middle value over the 7-day block BEFORE the window's block, using minutes with a book. That is the same block rule as the SPIKE1 weekly norms, so no norm reads the current block.
  - spread_bp / norm;
  - depth bid and ask at 10 / 25 / 50 bp / norm;
  - imb_10, imb_25, imb_50 (raw, -1..1);
  - slip_buy_1k, slip_sell_1k / norm.
  - Plus the book change: depth at 25 bp now vs 5 and 15 minutes earlier (pulled liquidity).
- Liquidations (build2):
  - liq_long_usd = liq_forced_long_usd;
  - liq_short_usd = liq_forced_short_usd;
  - backstop_usd, adl_usd;
  - each also as a share of that minute's total trading.
- Open / close (build2):
  - close_share = close_taker_usd / (open_taker_usd + close_taker_usd);
  - close_buy and close_sell share;
  - twap_share;
  - top3_taker_share;
  - n_taker_wallets / norm (a per-minute wallet count, a finer view than the 5-minute bins).
- Per-minute price and trading: |1-minute move| / (vol norm / sqrt 5); 1-minute total / (trading norm / 5).

History:
- LAST 10 MINUTES: every per-minute measure at minutes t-2 .. t-11 (names _m0 .. _m9).
- LAST HOUR (WINDOW): the per-window measures at W(j0), W(j0-5), ..., W(j0-55) (12 non-overlapping windows, names _l0 .. _l11), plus state code.
- SPANS 6 h / 24 h / 7 d:
  - WINDOW spans, over windows m in (j0 - span, j0]:
    - max and mean of ratio_move, ratio_total, oi_ratio, gap_ratio;
    - count of flag5 windows;
    - count of starts. A start at window m is knowable at m+5, and m <= j0 keeps it before the alarm.
    - wallets_ratio, over the wallet bins ending <= t-1.
  - MINUTE spans, over minutes (t-2 - span, t-2]: max and mean of the spread ratio; liquidation USD sum.
- TIMING (WINDOW):
  - minutes from the coin's last start at a window <= j0 to t;
  - minutes from its last flag5 window <= j0 to t;
  - whether that start's episode has ended by j0, and minutes since it ended;
  - hour and day of week of t (the clock, not data).
- COIN: coin name; norms at j0; raw total_usd and wallets at j0.
- MARKET (option C, as SPIKE1-M1; window measures at W(j0), minute measures over minutes t-6..t-2):
  - per coin: move, total, state, liquidation USD in the last 5 minutes;
  - across coins: coins live, flag5 count, starts, in_episode, max / median ratios, flag5 count over the last 60 minutes, total liquidation USD in the last 5 minutes;
  - this coin's ranks.

Estimated size: about 500 inputs (to be printed by the build), about 15 M label rows, about 30 GB float32. That is about 7x the input cells of SPIKE1-M1, so expect try time and memory to grow about as much; the timing run measures it.

## 4. Model and search (as SPIKE1-M1 unless stated)

- LightGBM, binary, 10 monthly periods 2026-01..10. Train on months before M-1, stop on M-1, score M.
- Optuna TPE, objective = mean AP over the 10 months. SQLite study saved to S3 after every try. deterministic, force_col_wise.
- Search ranges, informed by full1:
  - learning_rate 0.003-0.1 (log; full1 sat near its 0.01 floor);
  - num_leaves 4-256 (log);
  - min_data_in_leaf 20-50,000 (log);
  - scale_pos_weight 0.1-100 (log; adds weights below 1 = a heavier false-alarm penalty);
  - other ranges as full1.
- Tries: 150 (full1 stopped improving at ~120). A try is expected to take ~5-7x the full1 time, to be measured by a timing run first.
- Machine: r7i.8xlarge (256 GB) spot in the zone with the best spot placement score (spot placement scores 2026-12-14, 1-10: ap-northeast-1c / apne1-az1 3, 1a / az4 2, 1d / az2 1; full1 ran in 1d, where all 4 reclaims happened; so 1c, subnet-0e680073c0ec73356), relaunch on reclaim as before. On-demand only on the user's yes.

## 5. Report

Coin level and market level, per month, as SPIKE1-M1. Each figure is given twice: ALL starts and FRESH starts. FRESH is defined by the user's answer to open question 0.
- Hit and catch at the top 0.05 / 0.1 / 0.2 / 0.5 / 1% per month.
- The false-alarm groups (early 1-30 min, near miss, wrong coin, other) and the hit lead in minutes, by the spike1_false_alarms.py / spike1_hit_lead.py rules on 1-minute steps.
- The SPIKE1-M1 timing1 lag-1 numbers as the baseline line (not a like-for-like comparison: different windows and starts; stated as such).

## 6. Receipts (printed by the build; 1 and 2 stop the coin on failure)

1. At clock minutes (t on the 5-minute clock from T0), every rolling-window measure, norm and ratio equals the SPIKE1 weekly row (rel diff < 1e-9).
2. STOP rule: for every SPIKE1 start s, the rolling W(s) itself, which covers the same minutes as the clock window, has both rounded ratios >= 7.5. This follows from receipt 1, so a failure is a bug.
   Counts only, not a stop. A rolling chain can legitimately start earlier (checker 2026-12-14): for example, a burst in minutes s-7..s-3 split across two clock windows. Printed:
   - the first rolling crossing in [s-4, s], by offset;
   - crossings earlier than s-4;
   - s falling inside a rolling episode.
3. Flow minutes: build2 taker_buy_usd / taker_sell_usd / n_trades equal the flow file (off counts). This tells us whether build2 is flow's source.
4. Lead check (smoke): for 1,000 random label rows:
   - overwrite the RAW minute sources at minutes >= t-1: mids, context OI / gap / oracle, flow, book, liquidation and open/close minutes, and wallet fills of bins ending after t-1;
   - rebuild every measure and input from them;
   - require every input of the row to be unchanged.

   Overwriting finished columns would not catch a window that reaches past t-2.
5. Rows by state, starts fresh / repeat, book and liquidation holes by kind, first and last window.

## 7. Steps, each checker-reviewed before running

1. Step A on 3 coins, locally. Receipts 1-5.
2. Step A on 26 coins, AWS.
3. Features (step B) on AWS. Print the input count, rows and starts by month, fresh vs repeat.
4. Timing run: 3 tries. Projection of time and cost to the user.
5. Full search on the user's yes. Report. Checker. NUMBERS.md section.

## 8. Open questions for the user

0. FRESH score (checker 2026-12-14). Each option gives a different number:
   - (a) drop repeat-start rows from the label rows;
   - (b) keep them as y = 0;
   - (c) also drop the non-start rows in the 60-minute repeat zone.

1. Search target: mean AP on ALL starts (repeats included) or FRESH starts only? Recommendation: ALL as the target, as labelled. FRESH is reported beside it.
2. The search-range changes and 150 tries (section 4).
3. Last 10 minutes at 1-minute detail, last hour at 5-minute detail (section 3). More 1-minute history means more inputs.

## 9. User answers (2026-12-14: "go with your recommendations")
- 0: FRESH score = (a). Repeat-start rows are dropped from the label rows of the FRESH score.
- 1: The search target is mean AP on ALL starts. FRESH is reported beside it.
- 2: The section 4 ranges and 150 tries.
- 3: The last 10 minutes at 1-minute detail; the last hour at 5-minute detail.
