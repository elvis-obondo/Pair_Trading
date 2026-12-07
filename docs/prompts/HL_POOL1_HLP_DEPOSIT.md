# [DROPPED 2026-11-24 by the user, before any code] HL-POOL1: what would a deposit in the exchange's pool (HLP) have earned, and do dislocations help or hurt it?

Owner: planner. Created 2026-11-24. User's go: "yes please" (to briefing the pool estimate). This is a step outside the
edge plan's order, at the user's request; the plan items wait. Local plus public API reads, no AWS, no spend, no trading,
no deposit.

## Why dropped
The builder's API probe found two problems. First, HLP history over the test months exists only at about 2-week resolution
(allTime series, 15 points), so Part B cannot run daily. Second, the build7 VAULTS list holds HLP's 4 liquidator children
but not its 3 market-making children (0x010461c1.., 0x31ca8395.., 0x469f6902..), so Part C cannot see market making.
The user chose to drop the study and go to cross-venue. The probe responses stay in research/model/logs/pool1/ (data,
not committed).

## Questions
A. RETURN: what did a deposit in HLP earn per month, with what worst drawdown and how bumpy?
B. LINK: on days with more and bigger dislocations, does HLP earn more or less?

## Data
- HLP history from the public Hyperliquid info API (vault details for the HLP leader address in research/hyperliquid/
  build7_oi.py VAULTS, the user-confirmed list of 2026-10-24). The builder prints the endpoint, the request, the fields
  returned and the time resolution of each history series. If daily resolution is not available, use the finest
  available and say so. The raw response is saved under research/model/logs/pool1/ (data, never committed).
- The deposit terms the API returns (for example lock-up, leader commission, deposit limits) are printed as returned.
  Nothing is typed from memory. A term the API does not return is printed as "not in the API".
- Our dislocations: TEST-MONTH status-ok rows of research/model/logs/s2/s2_labels_search.parquet, plus the step C top 1%
  as in diagnostics/size1_top1.py. Our event data after 2026-07-12 (the vault) is not opened.

## Part A: return (fixed before any result)
- Daily return = day's pnl / previous day's account value. This removes deposits and withdrawals. The builder states the
  exact formula and checks it against the account-value series on days with no flows, if the API marks them.
- Print, for (1) the test months 2025-12-21 .. 2026-07-11 and (2) the full available history, each as its own line:
  - total return and mean monthly return
  - annualised volatility of daily returns
  - worst drawdown (peak to trough, with dates)
  - the share of losing days and of losing months
  - the 5 worst days, with dates
- $ example: the path of $1,000 deposited at the start of each window, printed from the series.
- The full-history line involves no signal or event data, so it may run past 2026-07-12.

## Part B: link (test months only, fixed before any result)
- Daily dislocation measures, by UTC day of t0:
  - number of events
  - sum and mean of prize_bp (HL-SIZE1 formula)
  - number of events with |z0_mid| >= 5
  - number of step C top 1% events
- For each measure:
  - Spearman correlation with the same-day HLP return and with the next-day return.
  - Mean HLP return by tercile of the measure.
  - The top-minus-bottom tercile difference with a 7-day-block 95% interval (resample days, B = 2,000, seed 20261124).
- Describes, decides nothing. Print the count of measures x lags examined. No correction.

## Part C: does HLP take the other side of our dislocations? (added 2026-11-24, user: "lets run it")
- Data: HLP per-coin-minute positions from build 7 (G7, the VAULTS wallets, positions summed across them). The builder
  states where the full-period files live. If they are only in S3, STOP and ask: an S3 pull needs the user's own yes in
  the builder's chat.
- Events: test months, status ok. Groups: ALL and step C top 1%.
- Per event and leg, position changes in USD at the leg's mid:
  - PRE = HLP position change from t0 - 30 min to t0 (while the gap formed).
  - POST = from t0 to the exit stamp k_x.
  - "HLP absorbed the push" = PRE has the same sign as our trade direction for that leg (HLP traded the way we would,
    against the push).
- Print per group:
  - The share of legs where HLP absorbed the push, and the share where it went with the push. Legs with no change are
    a third class.
  - Mean and median PRE in USD.
  - The share of absorbed legs where POST reduced the position (HLP unwound) versus held or added.
  - All of the above split by exit reason (mu vs timeout).
  - A reference: the same shares on matched random placebo minutes. Same coin, same hour of day, 7 days earlier, with
    no event within +-60 min. This shows HLP's usual behaviour.
- Describes, decides nothing.

## Printed caveats
- A past return is not a forecast. The pool can lose money on large market moves.
- Daily resolution cannot show what the pool did inside a dislocation.
- Daily HLP return covers all coins. A deposit cannot be directed to our trades.

## Outputs
research/model/diagnostics/pool1.py and pool1.log; a NUMBERS.md section "[HL-POOL1]" printed from the log by script.

## Flow
The builder writes the code and sends it with these rules to the checker before any run. Rule questions come to the
planner. The builder runs it, the checker reviews the log and the section, and the builder reports to the planner with
the verdict. Commit after the checker's OK (no data files). Nothing else runs.
