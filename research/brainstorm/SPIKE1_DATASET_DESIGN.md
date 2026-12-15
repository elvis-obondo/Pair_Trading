# SPIKE1 dataset design: every window, weekly normal (draft for the user's review)

Status: design only. Nothing is built. AWS spend needs the user's yes.

## Goal

Answer one question: is there a sign, 5 minutes before an episode starts, that ordinary times don't show?
This dataset holds every 5-minute window of the 26 coins, with its trading story and a tag for what it is.
Spike yes/no first. Size comes later.

## Decisions so far (user, 2026-12-12 and 12-13)

- Pooled over the 26 coins in coins26.txt.
- Inputs: every pre-start measure in the episode files.
- Lead: visible 5 minutes before the window opens. 3 minutes was raised. On the clock, 5 fits every input (see Lead).
- Windows: the existing 5-minute clock grid (00:00, 00:05, ...). Episode definitions stay as they are.
- Normal: weekly first (the 7-day block before). Build it, have it checked, then build overall the same way.
- Windows inside a 6 h episode stay in the dataset, tagged, and are left out of the normal-vs-spike comparison.
- Windows with holes stay in the dataset, tagged "hole" (user, 2026-12-13).
- Runs on AWS. Output stored in S3.

## One row per (coin, window)

Window = [t, t+5) on the clock. Every window from the coin's first day to 2026-10-13 23:55, including windows with holes (flagged).
Each row holds that window's **own** measures. Lags are applied in the analysis, not baked in (see Lead).

| Group | Columns | Rule (same code as today's scripts) |
|---|---|---|
| Identity | coin, start_utc, block | block = 7-day block counted from the coin's T0 (as in coin_unusual_windows.py) |
| Price | move_%, ratio_move | move = mid[t+4]/mid[t-1] - 1; ratio = abs(move) / vol norm |
| Trading | buys_usd, sells_usd, trades, total_usd, and their ratios to norm | sums over minutes t..t+4 |
| Open interest | oi_change_%, oi_ratio, oi_norm_zero | OI[t+4]/OI[t-1] - 1, as in coin_episodes_75.py |
| Oracle gap | gap_end_bp, gap_ratio | gap at minute t+4; ratio = abs(gap) / gap norm |
| Wallets | wallets, wallets_in_prev, buy_usd, sell_usd, top3_share, top10_share, top10_in_prev, wallets_ratio | from build5/full2 wallet bins (the bin opening at t); "prev" = the bin opening at t-5 |
| Norms | vol_norm_%, buys/sells/trades/total norms, oi_norm_%, gap_norm_bp, wallets_norm | weekly: from the block before (block 1 has none, so it has no labels) |
| Holes | hole_price, hole_flow, hole_wallet | never filled with zero |
| State | state, episode_start_utc, window_in_episode | see below |
| Label | is_start | 1 if this window is a weekly episode start |

**State tag** (one per row):
- start: the episode's first window (7.5x on move and trading);
- in_episode: the other 71 windows of the 6 h;
- unusual: outside an episode, at least 5x on both;
- normal: everything else with full data;
- no_norm: block 1, or a norm is blank;
- hole: price or flow incomplete (detection skips these today).

**New, not in the episode files:** wallets_ratio and wallets_norm. Each coin's wallet count is compared with that same coin's middle count per window in its previous block.
The norm is per coin, never pooled. The ratio puts every coin on the same scale (2 = twice that coin's usual), so the coins can share one table. Everything else is computed the same way as now.

## Lead

On the clock, "visible 5 minutes before window k opens" means data up to the end of window k-2.
The analysis reads features from windows k-2, k-3, ... for the label of window k.
- Lead 5 min: windows k-2 and earlier. Every input fits, wallets included.
- Lead 3 min: would end mid-window. Price, trading, OI and gap could do it from the minute data. Wallet bins can't: they're 5-minute bins. Not in this build unless the user asks.
- Window k-1 (about 0 to 1 minute of lead) can be shown beside k-2 for reference. It's too late to trade on.

## Receipts the build prints

- Per coin: weekly starts in the new file versus out/<coin>_episodes_weekly.csv. They must match exactly. Any difference stops the build.
- Per coin: rows by state, holes by type, first and last window.
- The 26-coin totals come from that log, not from typing.

## Where it runs and lands

- Inputs: s3://pair-trading-hl-289869684922/brainstorm/coins40/in/ (mids, flow, contexts) and build5/full2/<day>_wallet_bin.parquet (all days, all coins).
- The wallet files are the heavy part: one file per day, every coin. They are streamed one day at a time, and only the 26 coins are kept.
- Output: s3://.../brainstorm/spike1/weekly/<coin>.parquet plus logs/. Same AWS launch pattern as aws_coins40_userdata_run.sh (spot, hard stop, self-terminate).
- Size and cost are measured by a short timing step first, then put to the user before the full run.

## Order

1. User approves this design (or changes it).
2. Write the build script. Code and rules go to the Code Checker.
3. Timing step on one coin. Cost goes to the user for a yes.
4. Full weekly build on AWS. Log and receipts go to the checker, then to the user.
5. Overall build: the same script with the overall normal. Checked separately.
6. Only then: the before-start versus normal comparison. How it's done is agreed with the user first.

## Open questions for the user

- wallets_ratio (per-coin wallet count versus that coin's weekly normal): OK?
- Lead 3 minutes: drop it for now?

## Model decisions so far (user, 2026-12-13; discussion only, nothing built)

- Target: the start window itself (is_start at window k). Inputs end with window k-2 (5-minute lead).
- History: up to a week back from window k-2. The last hour is used raw; longer spans are summarized (open: exact summaries).
- Coin: its name goes in as an input. Traits are already in the norm columns.
- Score: hit rate = alarms followed by a real start / all alarms. It is reported with the alarm count and the catch rate (open: at what alarm counts).
- The trade on an alarm is not part of this step (user: "this is just to see how high we can get the hit rate").

## SPIKE1-M1: first model (draft plan for the user's yes; user 2026-12-13: skip the before-vs-normal comparison, go to the model)

- Data: weekly dataset first, then the same on overall.
- Label rows: window k with state start, unusual or normal. Rows that can't be labeled (in_episode, hole, no_norm) are left out as labels but still feed history.
- Inputs (all from window k-2 and earlier, per coin):
  - last hour raw: windows k-2 .. k-13, each with the ratios (move, buys, sells, trades, total, OI, gap, wallets), top3/top10 share, wallets_in_prev, top10_in_prev, move sign;
  - spans of 6 h, 24 h and 7 days back from k-2: the max and mean of each ratio, and the count of unusual (5x) windows;
  - time since the last episode ended; minutes since the last start;
  - hour of day, day of week;
  - the norm columns (the coin's traits) and the coin name as a category.
- Periods (user, 2026-12-13): 10 scoring months, 2026-01 .. 2026-10 (October to the 13th). For month M: train on everything before month M-1,
  early-stop on month M-1, score month M. Training is cumulative from the start of the data. July-October are used; the vault (later data) is
  separate and not available yet.
- Search (user, 2026-12-13): Bayesian (Optuna TPE) over every tree setting, including spike weighting (scale_pos_weight 1..1,000). The target is
  the mean average precision over the 10 months. No pruning. A winner at the edge of a range is flagged for the user.
- Final model: the winner's settings trained on all data to 2026-10-13. Tree count from the October period, scaled by rows.
- Report: per month and averaged: average precision, worst month, spread; hit and catch rate at the top 0.05/0.1/0.2/0.5/1% of rows; the same
  at market level; rule and base-rate baselines on the same rows; top inputs by gain.
- Code: spike1_m1_features.py (inputs), spike1_m1_search.py (search and report), spike1_m1_run.sh + aws_spike1_m1_userdata.sh (AWS).
- Runs on AWS. Code to the checker before the run.
- Added (user, 2026-12-13): two versions on the same rows, one with inputs up to window k-1 (0 lead: the call is made as window k opens) and one up to k-2 (5-minute lead).
- Added (user, 2026-12-13): other-coins inputs, built at the same window across the 26 coins: how many are unusual, how many are in an episode, the max and middle move and trading ratios.
- Added: buy share = buys / (buys + sells) per window, beside the separate buy and sell ratios.
- Structure (user, 2026-12-13, option C): one row per coin and window. It carries the coin's own inputs plus a snapshot of every coin in the universe at
  the same input window (per coin: move ratio, trading ratio, wallet ratio, state; columns named by coin), the market totals, and this coin's rank in the market.
- Two questions, one model (user, 2026-12-13): "which coin(s)" = the per-coin score. "A spike somewhere in the market" = the window's market score,
  1 - product(1 - p_coin) over the coins. Hit rate is reported for both: per coin (the alarm is right if that coin starts in window k) and market
  (the alarm is right if any coin starts in window k).

## SPIKE2 decisions (user, 2026-12-14; design not yet written)
- full1 search stopped by the user at lag1 245 / lag2 ~240 tries (saved in s3 brainstorm/spike1_m1/full1/state/); no final report was run. Reason: the score stopped improving.
- Next build: rolling 5-minute windows that step every minute (window [t, t+5) for every minute t), replacing the clock windows. Starts and episodes are re-found on them with the same 7.5x / 5x / 6 h rules.
- One version only: inputs end 1 minute before the window opens (replaces the k-1 / k-2 pair).
- Wallet inputs stay on their 5-minute bins (most recent complete bin).
- Add order book (build8/full) and liquidation / ADL / open-close (build2/d3/day) inputs, subject to the coverage check (spike1_coverage.py).
- Repeat starts: keep them, and tag any start within 1 hour of the previous episode's end as a repeat. Score two ways: all starts, and fresh starts only.
