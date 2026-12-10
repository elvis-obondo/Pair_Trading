# HL-PROB1: tree model on y_taker (brief for the Code Builder)

Planner, 2026-12-09. Status: FINAL (revision 2), approved by the user 2026-12-09 with changes A-G; open points settled ("yes 5 of 6,
63 leaves"). Not to be built until HL-YTAKER2 is done, G5 is fixed,
the live-source check is back and the coin-trait inputs (section 2, D5) exist. Replaces
HL_PROB1_CHANCE_OF_PROFIT.md. Decisions behind it: decisions log, 2026-12-09.

## 1. Goal
Predict each event's y_taker (net bp after taker costs; HL-YTAKER2). Trade the top 1% by predicted y_taker, only
when the prediction is > 0, $300 per trade, positions may overlap. Find out whether those picks make money after
costs period by period, and whether trees beat a straight-line model and a plain |z| ranking at the same trade count.

## 2. Data
- D1 Dataset: v2 (user confirmed 2026-12-09 after the HL-YTAKER2 readout).
- D2 Rows: pair events with y_taker status ok, train + test months (2025-06 .. 2026-07-07). No pre-filter on |z|,
  coin or pair. The vault is not touched until section 10.
- D3 Target: y_taker in bp, as built. No clipping, no transform.
- D4 Inputs: groups G2..G9a of the set, minus (a) any column the live-source check marks "no live source", (b) G5
  unless t_g5 is CLEARED. No scaling or clipping; NaN uses LightGBM's own missing handling. Columns degenerate on the
  fit rows are dropped (harness rule).
  STEP 0 RESULT (user approved 2026-12-10; live_source_check.py / .log): of 1,124 pair columns, 678 LIVE are kept;
  the 393 NODE columns (G5 234, G6 144, G7 9, G9a 6) and the 53 CHANGED columns (G7 50, G8 2, G4 1) are DROPPED.
  t_g5 is CLEARED on v2, so G5's LIVE columns stay. Inputs = the 678 LIVE columns + G10, before the near-copy rule.
- D5 NO coin names as inputs. Instead, COIN TRAITS at entry, from past data only, per leg and labelled by ROLE (long
  leg / short leg, from the trade's direction at entry, not coin A / coin B):
  - recent volatility (7 days of 30-minute returns);
  - usual bid-ask spread and order-book depth near the best prices;
  - 24-hour traded volume;
  - open interest, and its rank among coins trading at that moment;
  - days since Hyperliquid listing;
  - funding level and recent funding swings.
  Pair level: recent correlation of the two coins, their volatility ratio, and the spread of beta across the 2-, 7-
  and 14-day windows (computed from prices at entry, not by joining the three datasets).
  STEP 0 (before any build): map each trait to existing G2..G9a columns and list only the missing ones. The missing
  ones are built as one new group (G10, coin traits) with the same rules as the others: past data only, a poison
  (look-ahead) test, an independent recomputation, and a live source. Existing columns are re-labelled by role, not
  duplicated.
  STEP 0 RESULT (user approved 2026-12-10): 6 traits covered, 4 partly, 2 missing. G10 = per leg g10_rv30_7d,
  g10_spread_med_7d, g10_vol24_usd, g10_oi_rank, g10_fund_sd_24h, g10_fund_sd_7d, g10_fund_range_24h; per pair
  g10_beta_96, g10_beta_336, g10_beta_672, g10_beta_std, g10_beta_range (definitions: live_source_check.log section
  6). Role relabel a_/b_ -> long/short per row in the model matrix (log section 7); d_* columns flip sign on a swap.
- D6 Near-copies: of any two inputs with |Spearman| > 0.98, keep one (the one listed first in the dictionary). The
  list is decided ONCE on the first fold's training months (2025-06 .. 2025-09) and fixed for all folds. Logged.

## 3. Walk-forward (expanding)
- PERIODS (test events only): P1 = test start (mid-Dec 2025) .. 2026-01-31; P2 Feb; P3 Mar; P4 Apr; P5 May;
  P6 = 2026-06-01 .. 2026-07-07. Six periods.
- For each period P starting at date S:
  - VALIDATION = events with t0 in [S - 2 months, S).
  - TRAIN = events with t0 before S - 2 months.
  - Example, P3 (March): train Jun-Dec 2025, validate Jan-Feb 2026, refit on Jun 2025-Feb 2026, predict March.
- GAP at every boundary: an event is excluded if its 10-hour outcome window (t0 .. t0 + 10 h) crosses a boundary:
  train -> validation, validation -> test, and refit window end -> test. Counts logged.
- Bin edges and degenerate drops come from the fit rows only, per fold. The near-copy list is fixed (D6).

## 4. Model: LightGBM
- objective = regression (L2).
- Fixed: learning_rate 0.05, max_bin 255, feature_fraction 0.3 (inputs per tree, not events), lambda_l2 1.0, no row
  bagging, no GOSS (full data, user rule).
- Grid: num_leaves {63, 255} x min_data_in_leaf {1,000, 10,000}: 4 fits per period, each up to 2,000 trees.
- TREE COUNT: early stopping on L2 loss over ALL validation events (stop when it has not improved for 200 trees).
- SETTING: chosen by top-1% profit on validation (the section 5 pick rule applied inside each validation month).
  DEFAULT = num_leaves 63, min_data_in_leaf 10,000. Another setting replaces the default only if it beats
  it on top-1% profit in BOTH validation months.
- REFIT on train + validation with the chosen setting and its early-stopped tree count; predict the period.
- Determinism: deterministic=True, one logged seed and thread count. A rerun reproduces every number.

## 5. Picks
- Live cutoff (Rule A): for an event at t0, the 99th percentile of predictions over the events of the previous 24 h
  (same fold's model). Picked if prediction >= cutoff AND prediction > 0.
- Overlap allowed, $300 per pick.

## 6. Comparisons (same periods, same 24-hour top-1% cutoff, so the same trade count)
- C1 Straight line: L1-penalised linear regression on y_taker, same rows, inputs, folds and validation rule (penalty
  chosen by top-1% profit on validation). Picks also need prediction > 0.
- C2 |z| ranking: top 1% by |z| at entry over the previous 24 h (no model).
- Reference lines only (not in the gate): every event with |z| >= 5; all events.

## 7. Readout (test periods only, every number script-printed)
Per period and pooled, for PROB1, C1, C2 and the two reference lines: picks, mean y_taker, median, share > 0, total $
at $300 per pick.
- Outlier check: PROB1's top-1% result again with the best 1% and worst 1% of its picked trades removed.
- Prediction check: predicted vs actual average bp of PROB1's picks, period by period.
- Drivers: LightGBM gain importance, top 20 per fold. Overlap of PROB1's picks with C1's and C2's.

## 8. Concentration (evaluation only; training unchanged)
Simulate open positions minute by minute from PROB1's picks (each leg's signed dollar value, entry to exit). Report:
- peak net dollar exposure in any single coin, and when it occurred;
- how often (share of minutes, and number of episodes) any coin's net exposure exceeded $1,000;
- share of total profit from the top 5 coins;
- the full results (sections 7 and 9) rerun with at most ONE open position per pair: a new pick on a pair that
  already has an open position is skipped.

## 9. Gate (fixed before any result)
Metric = average bp per trade within each period, then the simple average over the periods.
1. The average over the periods is > 0 bp.
2. At least 5 of the 6 periods are > 0 bp.
3. Day resampling: group PROB1's picks by entry day. Within each period, resample its days with replacement and
   recompute the period's average; average over the periods. 10,000 repeats, one logged seed. The 5th percentile
   must be > 0 bp.
4. For EACH of C1 and C2: PROB1's metric beats it, AND the 5th percentile of the day-resampled difference (PROB1
   minus comparison, the SAME resampled days for both in each repeat) is > 0 bp.
PASS only if 1-4 all hold. The test months were looked at in the corner work (reach-mu), so they are not fully blind.

## 10. Vault
Only if the user accepts the result: the final model (refit on all train + test) scores the vault once, same pick
rule. Nothing is tuned after.

## 11. Quality guards on cost (user 2026-12-09)
No event sampling. max_bin stays 255 unless sizing shows the run cannot fit; a cheaper setting is adopted only if it
scores the same on one validation month. Tree count is set by early stopping, never capped to save money.

## 12. Order, sizing, review
0. Coin traits: step 0 mapping (D5), then the G10 build and its tests if anything is missing (its own sizing and
   checker review; AWS only on the user's yes).
1. Sizing on the largest fold at full data (memory, s/tree, projected hours and spot cost, 1 and 2 machines). The
   user decides on the cost. AWS: checker reviews launch files; the user's yes in the builder's chat; watcher;
   checkpoints every 100 trees, resume on spot reclaim, self-terminate.
2. Full run. Checker before and after. NUMBERS.md "[HL-PROB1]".
