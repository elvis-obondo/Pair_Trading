# Handoff: from the reverter search to Hyperliquid flow data (2026-10-13)

Read this first in the new session. Every number below is measured and recorded
in `research/dislocation_model/NUMBERS.md` (sections named in brackets).

## The question we are on

At the moment a spread dislocates (|z| crosses 3 on the frozen 2-day geometry),
or up to 60 minutes after, can we tell which ones will reach mu within 10 hours,
**better than chance from their position**? No stop, no profitability yet; that
is a later stage, by the user's choice.

"Chance" = the same spread's 1-minute steps with random signs (sign-flip null).
Every "win" so far has been matched by chance.

## What is closed (do not re-run)

- **Envelope (MAE/MFE quantiles):** Linear QR is ~2% better than climatology.
  Volatility is the only predictable thing. Predicted MAE is too weak to size
  stops. [PLAIN-MISS]
- **Meta-label skip rules:** v1 void (two-sided target), v2 a clean no on live
  fills, 0 of 20 cells, 200 seeds. [META-LABEL]
- **Why-it-moved features** (lone mover, common move, lag, volume spike, vadj
  residual, lagger spread): MFE gain only in HO2, not adopted. [WHY-IT-MOVED,
  WHY-CHECKS]
- **Reach-mu at detection** (all features, logistic and trees depth 1-unlimited,
  DART): nothing beats volatility-only. Catch 80% of reverters = flag ~65%,
  hit 30%. Combinations add nothing. [REACH-MU, REACH-MU-V2]
- **Perp vs index basis:** no separation (AUC 0.49-0.51). [REACH-MU-V2]
- **Delayed decision at 30/60 min:** gain is entirely "distance to mu now".
  Path shape, refreshed features, changes since detection add nothing. Spreads
  behave memoryless. [DELAYED, DELAYED-V2]
- **Within the still-far group (>=2.5 sigma at 60 min):** top slices at or
  below chance. Reverters cannot be picked before they come back.
- **Within the top 1%:** first-hour features do not separate the 75% that
  finish from the 25% that don't (AUC 0.556, p=0.14).

- **HL-COSTS1 execution costs (2026-11-18, commits 0d2fb83..9a36aa1, checker PASS):** the S1
  edge does not survive realistic costs, verdict (c). All eight costed nets negative (vault maker
  -$703/-$1,645, taker -$874/-$1,569); calibrated curve same letter; 6 of 78 tier/size/leverage
  cells positive (all vault maker, none chosen). Cause: last-close prices sit favourably vs book
  mid in thin coins. No-bounce: mid/close gross 53.8% vault (PARTLY), ~20% test; ranking holds
  in mid terms (lift ~2.1x). One leg: no single-leg fix; per-leg fees + half-spread are mixed (vault open10
  taker larger leg +$133.52, smaller -$421.68; excludes fill model, depth, funding). Test open20 maker reference -$20,069 (headline -$23,792 hit by the beyond-book curve
  artefact). BTC from 30-minute feather (no 1-minute BTC in cache). Open, user's call: full raw
  pull (planner: no), entry-delay run (needs engine change + Tokyo G8 pull + skip rule).
  Report ~/Downloads/HL-COSTS1_costs_report.docx.

## What is true and useful

- Top 1% at 60 min: model says ~70%, ~71-81% revert, median 1.07 sigma left,
  median 59 min to mu. Calibrated, but hit rate = chance from that position.
  Top 5%: 66% revert, 1.54 sigma left. Prob >75%: 90% (n=29), 0.85 sigma left.
- Fees (verified on the live paper ledger, 969 trades): 0.099% of the position
  per round trip, all taker; ~0.20 sigma typical, ~0.25 sigma for the top 1%.
  Maker would be ~0.10 sigma. Legs are sized 1 : |beta|.
- Live stop fills: median 1.035x (the stop monitor works). Live take-profit rate
  20%.
- With a random walk, any exit rule has expected value ~0 before fees. A high
  hit rate means larger losses. **The payoff of the top-5%/top-1% groups (what
  the failures cost) has never been measured.** That is the decisive open step
  for the delayed-entry idea.

## Open, not yet run

- **HL-TARGET2 label build (2026-11-20, user decisions):** money label y (net bp, taker, mid exit) built for all events.
  Checker PASS on code and rules (build 37d51eb86821, rules 0612678b8ad9). User: vault y built now in its own file (not at
  end of step C); never printed or read until vault scoring. Trial on a few days first, then the full run. Column-only G8 S3
  read (~1.5 GB) approved by the user in the builder session. Unlabelled events kept with status; the user has a plan for them.
  Stored tier column is not point-in-time: never a feature. Step B DONE 2026-11-20, checker PASS (s2_target_stepb.log): taker 0/18 pass, ALL -12.5 bp; maker scenario 2/18 (|z0_mid| 4-5, 5+). Step C DONE 2026-11-21, checker PASS (s2c_readout.log): refit on y_taker, taker 0/3 pass (top 1% +29.06 bp, 7-day [-0.64,+61.71], 5/7 folds); no better than |z0_mid|>=5; refit capped in 5/7 folds (banner ruling). Maker scenario passes top 1%/5%. Next: user's call (planner recommends HL-MAKER1).

1. Payoff measurement for top-5% and top-1% at 60 min: wins, losses, fees,
   under a fixed exit rule (top 5% first).
2. 10 Oct 2025 cascade check: rule "BTC down >5% in 30 min", episodes detected
   in the next 3h vs the rest, beyond chance. Tests "forced flow reverts" on
   existing data. BTC low was 21:19 UTC, -12.1% in 30 min.
3. Sector (CoinGecko labels and return clustering) and coin track-record
   (past-only, ordered target statistics, smoothed) probes.
4. Chop-vs-drift: sign-flip null on 5m/30m steps, to test whether "below
   chance" is real or 1-minute bid-ask bounce.
5. Adaptive trigger -- ADOPTED 2026-10-15 (user), replaces |z|>=3, no 3.0 baseline run:
   fire when |z_i| crosses the 99th percentile of |z| over the previous 96 bars
   (i-96..i-1), fresh crossing, no absolute floor; meta records threshold,
   r2, beta_stab, mins_since_trade per leg. No pair filter (record only).
   Original note:
   replace the fixed |z| >= 3 with "unusual for this pair over its own 2-day
   window" (e.g. its own |z| percentile, or z-jump vs its usual step size;
   exact measure fixed before testing). Why: 3.0 came from a 2026-09 profit
   sweep on the old 7-day OLS geometry (3.0 vs 3.5 equal total edge, 3.0 on
   twice the trades; walk-forward preferred 3.5 at the grid edge, never
   extended), never re-checked on the symmetric 2-day geometry or for the
   reach-mu question.

## The new direction: flow data

Price and volume reduce to volatility plus position. The missing information is
**forced vs deliberate**. Sources:

- **Open interest:** `scripts/collect_oi.py` on the VM, every 5 min, since
  ~2026-10-07 (OKX). Pull with `scripts/check_vm.sh oi`. HL OI history DOES
  exist: hyperliquid-archive/asset_ctxs/{YYYYMMDD}.csv.lz4, 2023-05-20..today
  (1,242 daily files, ~1-3 MB each), one row per coin per minute (1,440/day;
  217 coins on 2025-10-10): time, coin, funding, open_interest, prev_day_px,
  day_ntl_vlm, premium, oracle_px, mark_px, mid_px, impact_bid_px,
  impact_ask_px. Verified 2026-10-14. Gives 1m mid/mark/oracle closes and OI
  for ~3.4 years at ~4 GB total -- no fills or AWS machine needed for
  close-price bars (no OHLC or per-minute volume; those need fills).
- **HL order book history:** hyperliquid-archive/market_data/{YYYYMMDD}/{H}/
  l2Book/{COIN}.lz4, 2023-04-15..today (1,255 days). 20 levels per side,
  snapshot every ~0.5 s (6,551 in SOL 2025-10-10 21h); ~113 MB lz4 per hour
  for 217 coins (~2.7 GB/day, ~3.4 TB total): stream event windows only.
  Verified 2026-10-14. Makes H6 testable on history, not only live.
- **Hyperliquid:** 121 of our 214 coins listed (median $1.8M/day volume; 52
  coins under $1M). All trades, book, liquidations, OI public.
  - Archive (requester-pays S3): `hl-mainnet-node-data` (node_trades,
    node_fills, node_fills_by_block) and `hyperliquid-archive` (market_data L2
    snapshots, asset_ctxs). Regions (checked 2026-10-14): hl-mainnet-node-data
    = ap-northeast-1 (Tokyo), hyperliquid-archive = us-east-1. Fills start
    2025-05-25 (arXiv 2608.03616); format changes to node_fills_by_block on
    2025-07-27 (Dwellir), so the converter reads two formats. Liquidation
    object rides BOTH legs of a trade: dedupe on the liquidated-user leg.
    Liquidation flag in the older format still unverified.
  - Fill record, seen on live API samples 2026-10-14 (node_fills = "API fills
    format" per the node README): coin, px, sz (strings), side B/A, time (ms),
    startPosition, dir (Open Long / Close Long / Open Short / Close Short /
    Long > Short / Short > Long; spot fills Buy/Sell; in the archive also
    "Liquidated Cross|Isolated Long|Short", "Auto-Deleveraging", "Net Child
    Vaults" -- seen in the 2025-10-10 21h file, absent from live API samples),
    closedPnl, hash, oid,
    crossed (true = taker), fee, feeToken, tid, cloid, twapId (labels TWAP
    flow), builderFee optional. Liquidation = optional object {liquidatedUser,
    markPx, method}; it appears on the counterparty's fill too, so a forced fill
    is one where liquidatedUser == the fill's own wallet. One trade = two fills
    (one per side) sharing tid. HIP-3 markets carry a "dex:" prefix (xyz:, io:,
    para:, mkts:); exclude by prefix. Spot fills are "@N"; exclude.
  - ARCHIVE VERIFIED 2026-10-14 (one hour of each format opened):
    node_trades 2025-03-22..2025-06-21 (66 days, gaps; not needed);
    node_fills 2025-05-25..2025-07-27 (64 days): one [wallet, fill] per line,
    ~0.3 GB/day lz4, liquidation object present, no twapId;
    node_fills_by_block 2025-07-27..today (445 days, contiguous): one block
    per line {local_time, block_time, block_number, events:[[wallet, fill]]},
    ~1.0-1.5 GB/day lz4 (crash hour 21h on 2025-10-10 alone = 359 MB lz4,
    2.0 GB raw, 4.93M fills). Folder date/hour = UTC hour of fill time.
    Liquidation object on exactly half the flagged fills is the wallet's own
    (old 440/880, crash hour 285,920/571,840): dedupe rule confirmed.
    Total archive ~550 GB lz4. Access needed the SCP edit below.
    Corrections from the build-2 pilot (2026-10-14): folder hour follows the
    node's clock, not fill time -- a by-block hour file can hold fills from
    the previous second (bucket by fill `time`, read hour H+1 for spillover).
    The 2025-07-27 format overlap is hour 8 only (old 0-8, by-block 8-23).
    Empty blocks are recorded, so block_number gaps are real data gaps. A
    fourth name type '#NNNN' (outcome/prediction markets, by-block format) is
    excluded with spot '@N' (and 'PURR/USDC', spot pair 0) and HIP-3 'dex:'.
    Rule: drop names starting '@' or '#', or containing ':' or '/'. Window starts 2025-05-25 14:00
    UTC (first archive file). VM deleted 2026-10-14; its tree is in attic/vm_final.
  - Baselight has shut down (checked 2026-10-14). SQD has fills only from
    2025-10-02; 0xArchive sells liquidations only. AWS is the route (user).
- **On-chain (Dune, free):** ~160 coins on EVM/Solana. Exchange deposits
  (intent to sell), DEX swap imbalance (real flow with history), unlocks.

Date range (user, 2026-10-14): ALL Hyperliquid builds cover 2025-01-01 to today
only. Market data, bars and order-book windows start 2025-01-01; trades start
2025-05-25 (archive start). Older archive history is not used.

Storage decision (user, revised 2026-10-14, option B): NO lossless copy. Raw
stays in Hyperliquid's buckets and is streamed when needed. Convert inside AWS
in ap-northeast-1 (in-region transfer free); our bucket (Tokyo) holds only
the per-minute outputs (bars + flow table, a few GB, < $1/month). Laptop holds
the same per-minute outputs: bars in user_data/data/hyperliquid/futures/
(same filenames as okx/futures), flow table in research/hyperliquid/flow/.
New fields later = a fresh streaming pass over the raw archive (accepted risk:
HL could change or remove it). Monthly job to stay current; free live
collector (trades with wallets, book, asset ctxs) on the VM from now.

BUILD 3 RESULT (2026-10-15, [HL-FLOW1]): reference reach 0.329 vs sign-flip chance 0.446, no
beyond-chance edge; 27 flow features (30/60 min before the trigger, pair-level 60k sample)
add nothing, 0 of 210 cells. User then asked for a full-data coin-level event study over
event time (24 h before to 10 h after) with matched controls: BUILD 4, prompt
docs/prompts/HL_BUILD4_COIN_LEVEL_EVENT_STUDY.md, results to [HL-EVENT1].

CHANCE-BAR CAUTION (research check 2026-10-15): HL bars are built from TRADE prices, so
both legs carry bid-ask bounce (Roll 1984: negative lag-1 autocorrelation under a pure
random walk). Sign-flipping 1m steps destroys that, inflating the chance bar; build 3's
0.329 vs 0.446 gap (12 pts, vs 7 on OKX) may be largely bounce. Before trusting any
beyond-chance verdict: (a) lag-1 autocorrelation of 1m spread changes; (b) chance bar on
mid prices (l2Book snapshot mids in event windows; asset_ctxs mid_px where present) or on
5m/30m steps. Applies to build 4. Decision for the user.

BUILD 4b QUEUED behind build 6 (user, 2026-10-15): rolling rerun of build 4's coin-level tests, docs/prompts/HL_BUILD4B_ROLLING_RERUN.md, results to [HL-EVENT2].
ROLLING TEST APPLIES TO EVERYTHING THAT FITS A MODEL (user, 2026-10-15): also build 5's tests; queue a rolling rerun of build 4's coin-level tests after build 6 (74,607 events, cheap); later models (impact, hazard, sequence) start rolling. Descriptive event-vs-control comparisons fit nothing, so no split; add a month-by-month stability view.
ROLLING TEST (user, 2026-10-15): passes 2-3 of build 6 and later model work are scored by an
expanding walk-forward (first test block ~2025-11-21, 30-day blocks, 1-day embargo, settings
chosen per fold on that fold's validation, finding = pooled interval excludes zero AND same sign in
>= 2/3 of folds); the single 2026-05-25 cut stays only for pass 1.

HL-MODEL1 RULES (user, 2026-10-27; brief docs/prompts/HL_MODEL1_REVERTER_MODEL.md, Part A fixed):
goal = pick reverters better than chance at the trigger, profit out of scope until answered; pair unit;
hazard framing (20 half-hour steps, decision at the trigger only); candidates logistic, boosted trees,
random survival forest, sequence net later (needs a raw-minute extract); NO volatility-only baseline;
vault = last 3 months (t0 >= 2026-07-13), gap day 2026-07-12, 8 search folds from 2025-11-21;
pass = top-10% LIFT (gap to chance minus the block's average gap; version B) >= 5 points, 98.75%
day-clustered interval above 0, positive in >= 6 of 8 folds; drift columns kept and watched; coin
identity kept as an input; deadline 2026-11-15. Part Z results (pre-checker): hedge quality and
volatility structure only, best adjusted AUC 0.567, flow/wallet/OI/book columns near 0.5 singly.
HL-MODEL1 S1-D (2026-10-29, d179a79, checker PASS, descriptive): lift 0.084 at the top 1%, 0.070 at 2%, 0.053 at 5%, 8/8 folds at each. Broad: 11,878 pairs, 192 coins, 233 days; the 10 busiest days hold 15%. Top 1%: reach 69% vs 32%, median 110 vs 250 min, bigger margin past the trigger, cleaner fit, higher vol_48 (87% are top-decile vol_48; the remaining 13% show similar lift, wide CI). Post-hoc; the verdict stays FAIL.
HL-MODEL1 S1 RESULT (2026-10-29, commit 333640c, checker PASS): logistic FAIL. Pooled lift 0.0394 < 0.05; 98.75% CI (0.0316, 0.0475) wholly above 0; 8/8 folds positive. Top-10% reach 58.5% vs chance 66.8%; all events 32.8% vs 45.1%. M2 lift 0.084 at the top 1%, 0.026 at the top 20%. vol_48 (unexplained drift) in every fold's top 20; the drift share rises in folds 5-7. Vault untouched. Next (trees) is the user's call.
HL-MODEL1 (user, 2026-10-30): "lets move to the boosted trees". The offered S1 follow-up checks are skipped. Brief docs/prompts/HL_MODEL1_S2_TREES.md drafted; rulings T1-T9 await the user's approval; AWS launches need the user's yes in the builder session.
HL-MODEL1 S2 (user, 2026-10-30): "yes i approve" -- rulings T1-T9 approved. S1 follow-up checks run alongside the tree run, on saved S1 predictions, as the user picks them. A detailed report after S2, with a top-1% deep dive (S1-D items on tree predictions, plus distance to mu and overlap with S1's top 1%).
S2 Step 1 (2026-10-30): killed, exit 137, at 14:26 UTC after the train (96.4 GB rss) and val Datasets were built, before any tree was timed; the cause goes to the builder. Unnoticed until 18:29. User ruling: every AWS launch gets a background shell watcher that wakes the builder when the instance stops, and the builder reports success or failure at once.
S2 Step 1 retry (user, 2026-10-30: "okay lets go"): suspected cause is force_row_wise (a row-major uint32 MultiValBin, about 287 GB; planner and checker agree independently). Plan: local row- vs col-wise test, switch to force_col_wise, plus a memory sampler, checker PASS, then relaunch on the SAME r7i.16xlarge (no upsize to 768 GiB). The launch yes is still typed in the builder session.
S2 Step 1 DONE (2026-10-30, checker PASS, NUMBERS [HL-MODEL1-S2]): col-wise fits (VmHWM 119.84 GB train+val; predict-in-one-piece peak 275 GB, to be chunked); 11.17 s/tree; worst case 307.8 machine-h, 153.9 h on 2 machines, about $923 Tokyo; the 24 h gate is tripped. Planner recommendation: lr 0.1 + 1,000 max trees + incremental checkpoint predict, 4 machines (about $410 worst case). User 2026-10-31: S2 PARKED until new AWS credits arrive; no option picked. Meanwhile, S1-F (brief docs/prompts/HL_MODEL1_S1_FOLLOWUPS.md): fixed cut-off test + why folds 5-7 are weaker.
S1-F RESULT (2026-11-04, commits 20ffd51 + 41a5f2f, checker PASS, NUMBERS [HL-MODEL1-S1-F]): F1, folds 1-7 pooled: top 1% Rule A 0.0782 / Rule B 0.0767 vs in-block 0.0830; top 10% 0.0385 / 0.0370 vs 0.0404; intervals overlap, no fold with 0 picks. A live cut-off keeps most of the edge. F2: weakest fold is 7 (0.0292 at 10%, 0.0598 at 1%), not a steady decline. threshold is the top column in folds 1-7; vol_48's share rises 0.07 -> 0.39 (fold 6); the other 94 drift columns' share shrinks. Median shift of top-20 columns shows no larger move in folds 5-7 (vol_48 shift 0.005-0.050); spread, tails and the column-label link are not tested. Cause of the late weakness not found. Gate unchanged (FAIL).
S1-G (user, 2026-11-06): focus on the live top 1% (Rule A). Rule A picks per active day by fold: 321, 269, 53, 130, 239, 75, 132 (mean of folds 174, median 132; 35,629 picks over 203 days, about 176 a day). Brief docs/prompts/HL_MODEL1_S1_TOP1_DEEP.md: trade count and overlap, same-chance comparison, exact linear contributions (with a reproduction proof), fixed slices, anatomy of the misses (depth_10h, mae_sigma: path measures, not profit), calibration at the top. No credits; the user is exploring a compute cluster for S2.
S1-G RESULT (2026-11-07, checker PASS at round 3, NUMBERS [HL-MODEL1-S1-G]): live top-1% picks/day median 110 (max 1,058), 0.5% 50, 0.1% 8. Lift 0.078 / 0.090 / 0.109. Same-chance picks reach 15-20 points more. vol_48, threshold and sandwich drive the picks. Overconfident in every fold (p 0.80-0.89 vs reach 0.64-0.70). Misses' mae_sigma median 4.86 vs 1.97 (in own sigma). G8: picks are most common at the smallest |z| (26%); their p_10h is flat at about 0.83 across |z| bins while actual reach falls 0.74 -> 0.52, so the model ignores distance where reversion depends on it. INCIDENT: round-2 G8 pick counts were typed by the builder, not read from data; the checker caught it. Proposed rule (every NUMBERS figure printed by a script from a log or JSON) put to the user.
RULE (user, 2026-11-07): every number in NUMBERS.md or a report is printed by a script from a log or output file, never typed. Added to CLAUDE.md. VM check (builder): nothing from S1/S1-F/S1-G exists only on the VM; the VM is left running, and stopping it is the user's call.
S1-G Word report delivered (2026-11-07, ~/Downloads/HL-MODEL1_top_picks_deep_dive.docx, checker PASS after 2 blocking fixes: vol_48 is the spread's own recent movement in sigma, not market activity; section 11 softened to 'consistent with model form plus selection; missing inputs not ruled out'). S1-H (user, 2026-11-07, "yes"): recalibration, brief docs/prompts/HL_MODEL1_S1_RECALIBRATION.md. Platt + isotonic per horizon, fitted on earlier test months (expanding), picks unchanged (raw Rule A), no |z| version yet.
S1-H: clean run; the checker held the write-up for hand-typed figures (the second breach). Headline: isotonic top-1% at 10 h 67.9% predicted vs 67.7% actual. DECISIONS (user, 2026-11-07): profit work starts on the logistic model's live picks (Rule A, isotonic-corrected), lifting the profit-waits rule for that scope, in new sessions; whole-repo cleanup first (inventory, user approval, then delete).
S1-H RESULT (2026-11-07, 3826fb3, checker PASS round 2; NUMBERS written by the generator research/model/s1h_numbers_gen.py): top-1% at 10 h: raw 82.9%, isotonic 67.9%, Platt 78.0%, actual 67.7%. The raw q=1% cut-off 0.73-0.84 is 0.62-0.67 isotonic. 0 horizon-order breaks. Ranking unchanged. Isotonic is the correction for profit work.
CLEANUP (user, 2026-11-08): approved group A (tracked/rebuildable), the small untracked logs, ALL OKX data (attic/okx_data, attic/vm_final; lost for good, accepted), and the whole freqtrade/OKX trading mechanism (user_data/, trading code, configs, Docker, dashboards, workflows). Held: the build5/build7 pilot data, exit_study and live_archive, pending the S3 check. Spec: REPO_CLEANUP.md Step 2 approval.
CLEANUP DONE (2026-11-08, 3fe05f5, checker PASS): deleted attic/ (OKX data and the vm_final archive included), the freqtrade scaffold and configs, wake_streamlit.py, the scanner logs and the project __pycache__. KEPT user_data/data and normalized (live HL data), all HL paths, exit_study, live_archive and the pilots. master_manifest_v1.log is now in git. Open: 5 loose trading-era files under research/ (open_positions.json, paper_trades_archive_*.csv, param_walkforward_folds.csv, portfolio_backtest_trades.csv, retired_nautilus_paper/), for the user's call.
2026-11-08: the 5 loose trading-era files were deleted (untracked; user yes). Profit brief HL_PROFIT1_LIVE_PICKS.md written, for new sessions.
HL-MODEL1 S1 (user, 2026-10-28): "yes newton on 2 machines": proximal Newton solver, 2 x r7i.16xlarge spot in Tokyo (~$25-60 est.). The user wants to discuss the report metrics before the run.
HL-MODEL1 S1 AWS probe (2026-10-28): try 1 died in 59 s (no CLI installed, output hidden; ~$0.03); try 2 set up fine, then went silent at the cache build and shut down with no log (~$1). Try 3: logs stream to s3 tmp/probe/logs/ (planner lifted read-only for that prefix only). A third failure is a STOP to the user.
HL-MODEL1 S1 (user, 2026-10-28): AWS timing probe APPROVED ("yes"): 1 x r7i.16xlarge spot in Tokyo, ~1 h, under $10, self-terminate at 90 min, read-only S3, no IAM changes. The full AWS run needs a separate yes.
HL-MODEL1 S1 SIZING (2026-10-28): exact L-BFGS-B, threaded (bit-identical), ~26 s/eval on fold 7, ~1 h+ per fit, ~150 h for the full run. Proximal Newton: one Gram build = 23 min, 182-498 h. Both far over the 24 h gate. STOP for the user: AWS machine (spend) or grid; planner recommends AWS.
HL-MODEL1 S1 (planner, under the overnight delegation, 2026-10-28): the sizing probe ran at ~68 s/iteration on fold 7 because hazard_nll_grad upcasts X to float64 (99% of the cost). The float32 hot-loop path hazard_nll_grad_fast is APPROVED, on the checker's condition: fits reach the same optimum under the EXACT objective within 1e-4 relative at the middle and lowest penalties, with KKT on the exact function and a failing variant. The exact function stays for lambda_max and KKT. POST-HOC GATE (set after a local dry run showed w differing by 7.7e-3 at the middle penalty with the objective equal to 4e-6): the exact objective agrees within 1e-4 relative; KKT_fast <= max(10 x KKT_exact, 1e-4 x n_rows); max |p_10h diff| <= 1e-3 and top-10% overlap >= 99%; the coefficient difference is reported, not gated.
  RESULT: the fast path FAILED the gate (p_10h max diff 2.8e-3 at the middle penalty; 4.1e-2 and overlap 0.976 at the lowest). REJECTED and deleted. Replacement: the exact float64 arithmetic made faster (no float64 copy of X, all 8 threads), proved pointwise within 1e-10 relative.
HL-MODEL1 (user, 2026-10-28 ~03:20 UTC, going to sleep): "I trust you to make the right calls that need me when I'm away". Planner takes in-plan calls overnight; spend, vault, deletions and Part A changes still wait for the user.
HL-MODEL1 B5 (user, 2026-10-28): logistic core PROOF 2 (coefficients) failed at 1e-4 because the solver stopped early (PROOF 1, objective/gradient, passed). Option (a) approved ("yeah"): same tolerance, both fits driven to the true optimum; a second fail is a STOP.
HL-MODEL1 S1 (user, 2026-10-27): logistic scoring brief docs/prompts/HL_MODEL1_S1_LOGISTIC.md APPROVED ("yes i approve") with planner rulings R1-R7 (refit on train+val; select on validation lift; 2 l1_ratios x 8 penalties; clip 0.1/99.9%, standardise, NaN->0 + missing flags; coins one-hot with unseen level; permutation importance on validation) and metrics M1-M6. Starts automatically when B5 closes; >24 h projection stops for the user.
HL-MODEL1 B5 (user, 2026-10-27): input list 1,093 -> 1,091 APPROVED ("yes drop the duplicates"); amends B5's "no change to the input list".
HL-MODEL1 B5 (planner ruling, 2026-10-27): a_/b_coin_code == fixed_code(ticker_a/b) on all 6,697,756 rows (builder). After the ticker fix, B1's duplicate rule applies as written: ticker_a/b (events) kept, a_/b_coin_code OUT -> 1,091 IN. Separate input-list commit AFTER the bitwise before/after on 1,093; cache built on 1,091. Disk resize done 2026-10-27 (74 GB free).
HL-MODEL1 B5 (user, 2026-10-27): pt-research disk 100 -> 160 GB pd-balanced approved ("yes lets grow it if we will still be using credits"; ~$6/mo from trial credits) for the 29 GB cached IN-matrix (only 15 GB was free). Nothing deleted.
HL-MODEL1 B5 (user, 2026-10-27): Step 2 GO as briefed ("okay yeah do it"), Arrow-memory item dropped (pool <= 0.55 GB in Step 1). B4's 52.9 GB stays unexplained, not chased.
HL-MODEL1 B5 (user, 2026-10-27): one extra Step 1 run approved ("yes run it") to measure startup peak RSS (load_search_events + build_folds); load_features shown NOT to cause B4's 52.9 GB.
HL-MODEL1 (user, 2026-10-27): committing B1 (2c7372d) approved after the fact ("yeah sure"); closes the open question.
HL-MODEL1 (user, 2026-10-27): RSF verdict PARKED (one 64-core case unresolved, 15.0 h floor with predict unmeasured); re-measure after B5 with predict timed. B5 brief: docs/prompts/HL_MODEL1_B5_SPEED_MEMORY.md. B4 closed at 955469b.
HL-MODEL1 (user, 2026-10-27): B4 closes early (RSF verdict + handoff only); sessions reset; then B5 speed/memory optimisation with identical outputs; sizing redone on the optimised code.
HL-MODEL1 (user, 2026-10-27): NO permutation/seed checks on results, and the B3 shuffled-label proof removed too; logistic + proofs on the GCP VM while it lasts; boosted trees on AWS spot Tokyo; get everything off GCP before the move.
HL-MODEL1 A6 amended again (user, 2026-10-27): near_seam and a_/b_oi_rec_in_gap OUT (archive-gap flags).
HL-MODEL1 A6 amended (user, 2026-10-27): archive-age stamps (oi_obs_age, oi_rec_age, fund_age_h, ctx_age_min, a_/b_/d_) are OUT, like snapshot_age_s.
G10 OKX CROSS-VENUE REMOVED from version 1 (user, 2026-10-25).
User decisions 2026-10-25/26: G8 runs on EC2 us-east-2 with a read-only inline policy on hl-build2-ec2;
book_reach_bp added; slippage at $1k only (no position will exceed $1k); G6 poison at 400 events accepted;
the two coin-unit edge cases (m = 0 bridging gap flag, 38 listings joining the benchmark one bar late) are
LEFT as they are in v1 and documented. Lesson: overnight, the next step should chain on the VM itself, not
wait on the laptop (about 10 h were lost on 2026-10-26).
PARKED UNTIL VERSION 1 IS RELEASED (user, 2026-10-25: nothing else until v1 is in): (1) the symmetric-trigger second event table; (2) a price-flow sanity check (1-minute, signed taker dollars scaled by normal volume, per liquidity tier, linear and square-root) -- build 4's '<1% explained' is most likely a method artefact, not a finding.
ORIENTATION FINDING (2026-10-24, found by the G2 swap test): the pair trigger depends on which coin is leg A (rolling spread uses each bar's own beta). User: keep the current set as version 1; add symmetric-z columns (G2b) on every event; the symmetric-trigger second event table is PARKED until the dataset is complete.
WALLETS BACK IN VERSION 1 (user, 2026-10-24, last word): build 7 restores group G6 (wallets) reusing build 5's tables, plus vault inventory; build 5's tests stay cancelled; trimming comes after the dataset exists, by feature importance computed on validation inside rolling folds only. The four backstop wallets are Hyperliquid's own HLP Liquidator vaults (leader 0xdfc24b07...).
SUPERSEDED: ALL BUILD 5 WORK CANCELLED (user, 2026-10-24, later same day): no wallet columns in the dataset (G6 removed). Existing
build 5 outputs (S3 build5/full2 ~10 GB, datasets/hl5_features.npz) are kept untouched, unused; delete only if the user says.
HL-WALLET1 results are provisional (final review never done). Backstop absorber wallets list is not needed.
PLAN CANCELLED (user, 2026-10-24): all planned builds are cancelled except the dataset work --
build 6 (model passes), build 4b (rolling rerun), and build 5's TEST part are cancelled/parked; build 5's
wallet TABLES stay as dataset group G6. Only build 7 (master dataset) proceeds; models resume after it.
Model plan notes, the rolling-test design and the full-dataset rule stay as the rules for later.
DATASET FIRST (user, 2026-10-24): build the complete master dataset BEFORE more modelling.
BUILD 7: docs/prompts/HL_BUILD7_MASTER_DATASET.md, results to [HL-MASTER1]: hedge quality (r2,
beta, neutrality, stability, mean-crossings, half-life), pair/coin reversion history (as-of),
identity/context, flow (builds 3-4 + minute shape), wallets (build 5), derivatives state (funding/
premium filled from the fundingHistory API, OI reconstructed from fills and validated), order book
(L2, 96% of hours), market regime, stop-aware payoff labels, and a reachers-vs-non-reachers
side-by-side. Builds 6 (model passes) and 4b run ON this table afterwards. Hedge quality was never
a HL model input -- it was recorded in the event table only (a planner omission, found 2026-10-24).
Measured 2026-10-24: L2 book 489/517 days complete, 21 missing, 7 partial; asset_ctxs ~97% complete,
28% missing Sep 2026, 64% Oct; fundingHistory API recovers funding and premium (hourly), not OI.
EC2 is denied in us-east-1 (SCP): run L2 processing in us-east-2.
STANDING RULE (user, 2026-10-15): always use the full dataset -- no sampling caps on events,
chunk or stream if it does not fit, subsample only for a labelled smoke test. BUILD 6 (full
pair population, ~8M triggers, wide net: horizons 2/5/10 h, windows 30m-24h, six groups):
docs/prompts/HL_BUILD6_FULL_POPULATION.md, results to [HL-FULL1]. Pending user decisions:
KEPT reading in [HL-EVENT1] (planner recommends: ALL = help, KEPT = logistic-only, not a pass);
the leaf-size grid at N ~ 8M (closed decision 2026-10-13; build 6 reports both grids).

ORDER SUPERSEDED 2026-10-27 (user): HL-MODEL1 (logistic, trees, survival forest in a hazard framing) comes first; the items below wait for its go/stop decision.
MODEL PLAN -- KEEP AT THE FOREFRONT (user, 2026-10-15; scope after build 4 Part A results):
the models are not the bottleneck (trees found nothing beyond volatility on OKX and in
build 3), so match the model to the question, in this order: (1) GBDT / L1 logistic with
the permutation-null harness stays the scoring layer; (2) NEXT NEW MODEL: price-impact /
propagator model fitted on ALL coin-minutes (~130M), splitting transient (reverts) from
permanent impact; gives per-trigger "transient share of the dislocation" -- an upgrade of
build 4's B1 impact step; (3) time-to-mu hazard model (discrete-time, censored at 10 h,
time-varying flow after the trigger) = the H5 / delayed question; (4) sequence models on
raw minute flow (pre-train on all coin-minutes, fine-tune on events) -- NOT gated on (2)
or (3) (user, 2026-10-15); guard against overfitting with the permutation null and
day-clustered intervals; (5) Hawkes
process for liquidation cascades (H1/H9). Not worth more: trees on more hand-made
features, more SDE/OU work (closed on OKX).

BUILD 5 QUEUED (user 2026-10-15) behind build 4 Part A: wallet table (T1 wallet-coin-5min,
T2 wallet-day, T3 backstop candidates), exact concentration and wallet skill; prompt
docs/prompts/HL_BUILD5_WALLET_TABLE.md; results to [HL-WALLET1]. Replaces the H3 proxies.

BUILD 1 STOPPED at the missing-data gate (asset_ctxs gaps from May 2026: 64% of
October, all of 2026-07-08). User 2026-10-14: no synthetic or OKX fill; ALL bars
rebuilt from the trade archive, one source, window 2025-05-25..today (Jan-May 2025
given up); flow table in the same pass; GCP VM deleted; laptop update-data job
unloaded. Prompt: docs/prompts/HL_BUILD2_TRADES_TO_BARS_AND_FLOW.md.

OKX DROPPED (user, 2026-10-14, supersedes the comparison plan below): Hyperliquid is
the only venue. No OKX comparison, no H7. OKX paper book on the VM stopped; OKX
files moved to attic/. Build 1 prompt: docs/prompts/HL_BUILD1_BARS_AND_DISLOCATIONS.md.

Venue decision, updated by the user 2026-10-14: switching to Hyperliquid data is
now the FIRST order of business, maths unchanged. Build bars and the minute flow
table for EVERY HL crypto perp (234 listed today, delisted coins included to
avoid survivorship; HIP-3 non-crypto markets excluded; BTC/ETH factor-only as
now), then subset on volume/history/listing dates only, never on results. Order:
(1) raw lossless copy + 1m/30m bars, (2) re-run the dislocation set at |z|>=3
and compare with OKX on the 121 shared coins, (3) OKX-fitted models run
untouched on HL, then refit on HL with held-out splits redrawn by date, (4) flow
features for H1/H2. Run tests on a sample by default; full set only to confirm.
Every AWS machine has auto-shutdown; raw data is read once, tests read the
minute table. Original plan text, still valid as the test design: build a
parallel Hyperliquid episode set (same 3σ rule on HL prices rebuilt from fills)
and test H1/H2 both as HL flow -> HL
spreads and HL flow -> OKX spreads. Works on HL only: move research AND trading
to HL together (after the eligibility check). Works on both: trade OKX, use HL
as the information source. Neither: stop. Rule: research venue = trading venue.
Switching costs: lose 93 coins (incl. CAP, DATA, BLEND, BILL, PROS) but gain
~57 HL-only coins; unknown archive history. NOT a code rewrite: the maths reads
per-coin feathers (`COIN_USDT_USDT-{1m,30m}-futures.feather`); the exchange is
named only in `adapters/okx_futures.py` and `RAW_BAR_DIR` in envelope.py. Work =
(1) a converter from archived fills to 1m/30m bars in the same format (HL's
candle API keeps only ~5,000 bars), (2) a name map (kPEPE etc.), (3) re-run the
pipeline. Index/mark/funding come from asset_ctxs instead of OKX's 1h files. Liquidity, measured
2026-10-13 (one snapshot, 116 shared coins): OKX volume ~4.8x HL (median $7.7M
vs $1.9M/day), but book depth within 0.5% of mid only ~1.6x (median $106k vs
$49k, 20 coins; HL truncated at 20 levels) and quoted spreads similar (2.9bp vs
2.5bp). Both books are far deeper than a $300 position; "thinner books" is not
a real blocker at our size.

## Hypotheses (fix measures and direction before any test)

- H1 liquidation-driven dislocations revert
- H2 opening-flow moves persist, closing-flow moves revert
- H3 concentrated (1-3 wallets) moves revert, broad moves persist
- H4 moves pushed by historically weak wallets revert (past-only track record)
- H5 flow that dries up or flips after detection means reversion
- H6 thin, fast-refilling books revert
- H7 OKX-only dislocations (absent on Hyperliquid prices) revert
- H8 crowded positioning (funding, OI build-up) squeezes; direction uncertain
- H9 market-wide liquidation waves mark reversion season
- H10 dislocations heading into dense liquidation-price clusters overshoot then
  revert (exact only on live data; history approximate)

Data shape: raw fills kept lossless (Parquet). Working view = per-coin
per-minute table (aggressive buy/sell $, liquidation $ long/short, opening vs
closing $, top-3 wallet share, distinct wallets, trades), normalised to each
coin's own 7-day median. Episode flow features (liquidations, opening flow,
OI change) are SURPRISES: actual minus a trailing same-hour forecast for that
coin (Bessembinder & Seguin 1993: unexpected volume drives volatility; high OI
dampens it). Include the OI level as a depth control so OI features don't
restate volatility. Second-level detail only in event windows (+/-10 min
around detection) for H5/H10 and cascades. Per-episode features built from the
minute table; same models, target, chance bar and scoring as REACH-MU/DELAYED.

Side mission (parallel, after H1/H2): wallet classification. Deliverable: a
dated table (wallet, as-of date, type, past-only skill score). Types expected:
market makers, HFT/arb, directional whales, retail, vaults (HLP address known).
Traps: past-only labels, one entity many wallets, behaviour drift, survivorship.
Feeds H3, H4 and sharper H1/H2. Label the HLP and "Liquidator" vault
addresses first: they absorb HL liquidations by design (returns tracked on
tradingstrategy.ai), so their fills are the cleanest record of forced flow, a
direct measure of the H1 edge, and our competition for it. Prior work: Bitcoin trader typology (Cardiff;
<1% of users = >95% of volume; K-means found 5 types) and GMM wallet
archetypes on behaviour features. Start with the top few hundred wallets by
volume; lump the tail as small/retail.

H1 hazard (JELLY, 2025-03-26): liquidations can be MANUFACTURED (coordinated
self-liquidation into HLP on a thin coin; price +400%, no reversion), and HL
validators froze, delisted and reset the price by decree. So: test H1 split by
coin liquidity; flag admin events (freezes, oracle resets, forced closes at
decreed prices) in the converter and keep them out of the target; keep
delisted coins in (survivorship). Sources: theblock.co/post/348314,
info.arkm.com/research/jellyjelly-exploit-on-hyperliquid,
research.4pillars.io/en/research/exploring-hyperliquid-hlp-residual-attack-vectors.

ADL is a separate forced category with the OPPOSITE sign (2025-10-10: $2.1B of
profitable positions force-closed in 12 min; arXiv 2512.01112). In a crash,
liquidations force selling, ADL forces buying. Flow table keeps them apart
("Liquidated ..." vs "Auto-Deleveraging" dir); net forced flow = liquidations
minus ADL in the move's direction. Flag ADL windows; report H1 with and without
them.

Priority: H1, H2 first; then H3, H5; H4 needs careful past-only wallet scoring.
All tests: beyond chance from position, both held-out halves, false-discovery
control across hypotheses.

## Decisions waiting on the user

- User decisions 2026-12-07: (1) Judge models on the TOP 1% by probability only; no top-10% gates. (2) HL-FILL1
  step 2 runs on the LAPTOP, not AWS ("okay lets go laptop"); the user's own yes still goes in the builder chat.
  (3) After FILL1, STOP and report: "I'd like to inspect the dataset and clean it more before we train it". The
  rebuild brief waits until the user has inspected and cleaned the dataset.
  SUPERSEDED same day: "there's no analysis until the rebuild, so no data clean lets use everything after the
  rebuild then start finding our corner to train the model on". (4) CORNER search, after the rebuild and before
  PROB1 training: start with specific PAIRS, then the rest; "find everything then start cutting down"; use a FILTER
  (trade-these-pairs list), not a model input; assume trade size $300. Asked whether a corner picked on training
  months is judged once on test months and dropped if it fails: "Not at all". Open: how to keep a clean held-out
  check (planner proposed rolling re-pick plus an untouched vault, 2026-12-07; awaiting the user).
  ANSWERED same day: (5) rolling re-pick is fine (each month's pair list chosen from earlier months only; vault
  untouched to the end). (6) $300 is the WHOLE trade (both legs). (7) a "good" pair = reaches mu within 10 h ("easier
  to implement"); no cost term in the pick (SIZE1: prize above taker cost in 99.53% of events). (8) Move the
  project's data off the laptop into our S3 bucket; the laptop need not keep it. Inventory checker PASS: 1,853 files
  5.780 GB to upload, 1,918 files 16.774 GB already in the bucket (hash match). (9) Flagged files (216 simulated
  profit1 trades_*.parquet, 8 exit_study/w35_live_*.csv, 2 live records in research/live_archive): DELETE, not
  upload ("I dont think we need these in the future, why not delete them"); deleted under the second yes. (10)
  Commit the 12 profit1 diagnostics files (6 scripts + 6 logs): yes. research/.gcp_pull/NUMBERS.md (older, shorter
  copy of research/dislocation_model/NUMBERS.md): DELETE, not committed (user). .env stays local.
  (11) The rebuild keeps ALL 195 coins; no thin-coin cut up front. Known weak spots accepted ("use everything").
  (12) After REBUILD1 Part A (rebuild1_sizing.log, checker PASS): DROP the 9 traded coins with no mids (AI16Z,
  LAUNCHCOIN, MKR, NEIROETH, OGN, OMNI, REQ, STG, kDOGS; 1.82% of search pair events): yes. ADD BTC and ETH real mids
  from ctxs for the G9a market benchmarks: yes. REBUILD THE VAULT ON MIDS: yes. The user also said yes to a
  requester-pays node-fills listing for vault synthetic fill, but under the FILL1 rule held-out months get real mids
  only (no synthetic), so the vault is real-only and no listing is needed (planner, told to the user 2026-12-07).
- User decision 2026-12-08: REBUILD1 receipt R1 tolerance is size-scaled on every geometry column,
  |new − v1| ≤ 1e-9 × max(1, |v1|) ("yes go with the size-scaled cutoff for every value"). Launch 5 stopped at R1:
  event sets identical (52,335 on 150 pairs); alpha off by 1.41e-9 absolute, which is beta's float noise times log price.
  Refined same day (user: "option 2, alpha cutoff based on its source"): alpha's bound = 1e-9 × max(1, |alpha_v1|,
  max(1, |beta_v1|) × L_B), L_B = max |log close| of coin B over the fit window; other 6 columns unchanged.
  Checker refinement (accepted by planner): sum not max, 1e-9 × (max(1,|alpha_v1|) + max(1,|beta_v1|) × L_B), with
  L_B over alpha's own 96-bar window (i−95..i) from M.V.
- User decision 2026-12-08: launch 6 stopped at t_g5 (1 of 278,000 test_indep comparisons; NEAR leg a row 39961,
  mins_since_forced_spike: reference NaN, stored 1090). Checker: bug in v1's test master_tests_g5.py, whose
  raw[o−10080:o] is empty for legs less than 7 days after the flow grid start; master_g5's partial window is correct.
  User chose "Fix it in git": clip the slice start at 0 in master_tests_g5.py, committed with checker PASS. Applies only
  if the builder confirms the leg's entry is before 2025-06-01 14:32 UTC. No change to master_g5 outputs.
  Revised same day: entry time unreadable (only on the stopped instance). The builder's NEAR check (6,000 cutoffs, 156
  mismatches, all o < 10080) accepted as proof; user chose "Yes, fix both lines" (o-10080 and o-1440 clipped at 0).
  Checker correction (planner accepted, within the ruling): line 157 (o-1440) gets a NaN guard for o < 1440 to match
  master_g5's ok mask, not a clip (a clip raises IndexError and shifts values); line 164 clipped at max(0, o-10080).
  User decision 2026-12-08 ("lets go with resuming"): relaunch by RESUMING launch 6's stopped instance from t_g5
  (~45 min, ~$1 assumed; untested run-on-boot user data), not a fresh full rerun. Fallback to a fresh launch needs a new yes.
  User decision 2026-12-08 (chose "Run, don't block"): on the resume, t_g5..t_g9a run but a failure only marks that
  input group NOT CLEARED (status file uploaded with outputs); release + finish still run and upload. Vault discipline
  check still blocks. Corner work starts on events + labels; failed input groups are fixed before PROB1 trains.
  Blocking list (checker, planner adopted): only t_g5..t_g9a non-blocking; r_release (whole script, incl. event_id
  alignment, label re-walk, G5-G7 physical ranges) and finish (receipts, counts, splits, vault asserts) BLOCK. Status file
  lines written only after a test runs; finish refuses to upload v2 unless all five groups are listed.
- User decision 2026-12-08 (corner, view 1): per pair, training months only, event count and share reaching mu within
  10 h on mids; count events AS THEY ARE (no episode grouping). "Just focus on run 1, inspect the results then decide
  further": the other candidate views (pair stability across halves, per coin, by |z|, fit quality, market state,
  first vs repeat, time to mu, hour/weekday) are NOT commissioned. Script corner1_pairs.py; checker reviews.
  Result (corner1_pairs.log, checker PASS): baseline 761,255 / 2,420,421 = 31.45%; pairs with >= 30 events: median
  31.28%, 10th-90th 24.26-38.75%, 65 > 50%, 5 > 60%, 0 > 70%; high shares sit on small pairs (CC, MEGA, YZY recur).
- User decision 2026-12-08: time-to-mu view offered, declined for now. Next: CORNER view 2 (pair stability), training
  events split in two halves by date; fifths by first-half share, second-half share per fifth; script corner2_stability.py.
  Result (corner2_stability.log, checker PASS): midpoint 2025-09-10; fifths by half-1 share 21.92..41.49% become
  30.76..32.16% in half 2 (baseline 31.36%); 83 pairs > 50% in half 1 pool to 33.65% in half 2, 2 of 83 stay > 50%;
  Spearman 0.0765. A pair's past reach-mu share barely predicts its future share. Next step is the user's call.
- User decision 2026-12-08: CORNER view 3, per COIN with the same two halves (coin events = pair events containing the
  coin; comparison set >= 300 events per half; full per-coin table). Script corner3_coins.py. User wants per-item
  tables, not only summaries.
  Result (corner3_coins.log, checker PASS): 184 coins, 166 compared, 18 left out (17 listed after the midpoint, LINEA
  261 in half 1). Fifths 28.50..34.53% in half 1 -> 30.63..32.85% in half 2 (baseline 31.36%); 7 coins > 35% pool to
  34.96% in half 2, 3 of 7 stay; FTT 40.76% -> 32.47%; Spearman 0.2652. Weak carry-over per coin, about 1.5 points.
  Builder flag (not commissioned): LINEA half 1 261 events at 80.46% reach, half 2 28.12% (first days after listing?).
- User decision 2026-12-08: CORNER view 4, reach-mu share by |z| at entry: fixed bands, cumulative |z| >= X, top 1%
  by |z|, each for all training months and both halves. Script corner4_size.py.
  Result (corner4_size.log, checker PASS): share falls with size: |z| < 2.5 36.69%, 2.5-3 27.69%, >= 3 23.86%, >= 5
  23.31%. Top 1% by |z| (cutoff 5.5246): 23.88% (half 1 16.08%, half 2 27.33%). Large-|z| bands disagree across
  halves (8-10: 3.91% vs 36.97%). |z| capped near 9.7 by construction (entry bar inside the 96-bar fit; checker).
- User rule 2026-12-08: corner work puts NO minimum-event limits on anything ("its not backed by anything"). The
  >= 30 (views 1-2) and >= 300 (view 3) cuts were the planner's own, not the user's; show counts instead of cutting.
- User decision 2026-12-08: CORNER view 5 = |z| at entry of REACHED vs FAILED events in the 96 pairs > 50% and the 11
  coins > 35% (no coin is > 50%; best YZY 40.7%), all training months, bands + medians, per item and pooled. Script
  corner5_zsplit.py. The monthly coin re-pick was proposed, not commissioned.
  Result (corner5_zsplit.log, checker PASS): reached events are smaller than failed (median |z| pairs 2.30 vs 2.59,
  coins 2.32 vs 2.55; all events 2.31 vs 2.53). Pooled 96 pairs (4,505 events): 60.90% under 2.5 down to 25.51% at
  5+; pooled 11 coins (239,640 events): 41.96% under 2.5 down to 26.02% at 5+ (all events 36.69% .. 23.31%). Sets are
  picked on their own outcomes (in-sample).
- 2026-12-08: CORNER example FTT-MAVIA event 2674176 (corner_example_ftt_mavia.log, checker PASS): |z| 2.0007, short
  $199.12 FTT / long $100.88 MAVIA, reached mu at minute 594, gross +$4.35, +$4.09 after 4.5 bp fees (no half-spread,
  no funding). Gap opened by FTT +1.86% over 4 h, MAVIA -0.08%.
- User decision 2026-12-08: CORNER view 6 = monthly re-pick, top 10 coins by reach share over all earlier train
  months (no minimum), scored in the month: events with a picked coin, |z| < 2.5 subset, both-coins-picked, vs
  month baselines. Script corner6_repick.py. Queued next: a 'which coin broke off' view (spec to agree with user).
  User asked about separate datasets per beta window: answered as possible (events + labels only); not commissioned.
  Checker look-ahead fix (accepted): rank on events with t0 + 10 h <= month start. Result (corner6_repick.log, PASS):
  Jul-Dec pooled, baseline 31.17%: (a) picked coin 32.80%; (b) picked + |z| < 2.5 38.44% vs small baseline 36.31%;
  (c) both picked 34.04% (6,371), small 38.61% (3,315). (a) above its month baseline 5 of 6 (Jul 28.23 vs 30.29).
  Planner told the user: beta window idea narrowed to at most 2 new datasets (beta 7 d, 14 d; mu/sigma 2 d); not commissioned.
- User decisions 2026-12-08: CORNER view 7 'which coin broke off' (4 h look-back, frozen beta, one coin if > 2/3 of
  the move, else both; corner7_breakoff.py). RUNNING TALLY of increments, stacked, script-printed (corner_tally.py),
  rerun after each view; a new row only with the user's yes.
  Tally (corner_tally.log, PASS): 31.17% -> |z|<2.5 36.31% -> + top-10 coin 38.44% (+7.27). User 2026-12-08: add
  views 1/3/5 only in live form; 3 and 5 = rows 1-2 already; row 3 = monthly top-1% PAIR re-pick (commissioned).
  View 7 result (corner7_breakoff.log, PASS): ONE COIN MOVED 30.01% (1,677,083) vs BOTH MOVED 34.70% (743,033),
  small |z| 35.59% vs 38.75% (baseline 36.69%); same in both halves; mover up vs down no difference. Row for it
  in the tally awaits the user's yes.
  Tally row 3 (live top-1% pair re-pick, PASS): 37.83% on 5,890 (-0.61 vs row 2); side line on small |z| +0.51.
- User decisions 2026-12-08: do NOT add 'both moved' to the tally. Next views in order: market state (view 8, BTC
  4 h move, fifths, x view 7 groups), pair fit quality, first vs repeats. Remaining later: time to mu, hour/weekday,
  coin age; beta-window datasets not commissioned.
  User: bundle fit quality + repeats into one script (corner9_fit_repeats.py). Results (checker PASS, both):
  view 8 (corner8_market.log): BTC 4 h |m| fifths 32.04..29.69%; drop only in top fifth (|m| >= 1.15%), and only in
  ONE COIN MOVED (25.75%); BOTH MOVED flat ~34.6-35.0%. View 9 (corner9_fit_repeats.log): sigma fifths 41.22% (low)
  .. 23.39% (high), same in both halves; r2 fifths 27.73 .. 36.71%; |beta| 29.61 .. 33.29%; FIRST 32.48%, same-sign
  REPEAT 28.61%, opposite-sign REPEAT 42.10% (134,986); tally row 2 FIRST 70,572 events at 38.86%. Fifths cut on all
  train months (description, not live).
- User decisions 2026-12-08: corner work paused here ("we are at a better place now"); sigma/repeat tally rows not
  added. NEW TASK HL-BETAWIN1 (brief docs/prompts/HL_BETAWIN1_BRIEF.md): two FULL datasets (user chose full, not
  events+labels) v2_b7d and v2_b14d = beta/alpha window 336 / 672 bars, mu/sigma 96, all else as REBUILD1; later start
  for 14 d accepted. AWS approved by the user; each launch still needs the user's own yes in the builder's chat.
  Later sessions: corner views on the new sets, then model training.
  Planner rulings 2026-12-08 (builder's 5 method gaps): r2 stays 96; coin unit follows the new window; G2 beta features
  follow the frozen beta, r2_2d and G2b stay 96; early beta_stab/young NaN accepted, counted; v2 mid bars pulled from
  S3 with sha256 asserted = v2 bars_sha.json, B1 and R1 skipped (W1 replaces R1). First trigger verified: index 527
  (b7d) / 863 (b14d) vs v2 335. Sizing: 2 x r6i.4xlarge parallel, ~5.1 h, ~14 USD (rate assumed), hard stop 9 h.
  User 2026-12-08: DROP receipts W1/W2 ("a recipe for bugs ... its deadass just a line change"). Proof = the one-line
  instance diff, reviewed by the checker and printed by git diff at the start of the run log; REBUILD1's existing checks
  unchanged.
- User decision 2026-12-09: HL-BETAWIN1 t_g2b (compares G2b's 96-bar beta with the event's stored beta; fails by
  construction with a 336/672 event beta) is made NON-BLOCKING, not patched (user chose b over the checker's (a) patch).
  G2b will show NOT CLEARED on these sets. User gave the launch yes in the builder's chat for both runs, one relaunch
  per set after a checker-passed fix, and terminate after the post-run PASS.
- 2026-12-09 HL-BETAWIN1 b14d stopped 16:23 UTC at t_g2 (blocking): the label part of test_poison failed
  ("t = 0 unchanged: False"). Probable cause, a test bug: the test poisons 699 min after each of 100 seeded events in
  one shared copy per coin, so a second sampled event on the same coin within 699 min has its t = 0 minute overwritten.
  v2 and b7d drew no such pair (b7d t_g2 PASS 16:29). User typed "relaunch" in the builder's chat 2026-12-09. b14d
  resumed 18:14 UTC (commit 6d82869): diagnostic first; patch (protect other sampled events' t = 0 minutes) and t_g2
  onward only if it prints HYPOTHESIS CONFIRMED, else stop. User 2026-12-09: YES, fix the same flaw in master_tests.py
  in place after both runs are done (code change only, no reruns; checker reviews). Diagnostic 18:17 UTC: HYPOTHESIS CONFIRMED (one victim, event 1792898,
  inside event 1775061's poison span, coin BRETT, 60 min apart; changed set = victim set exactly). Patch applied; b14d
  running t_g2 onward. Log: betawin1/run_logs/b14d_i-07ea32c4737d5f7c5/work/betawin1_poison_collision.log.
- 2026-12-09 HL-BETAWIN1 b7d DONE, checker post-run PASS. Uploaded master/versions/v2_b7d and v2_b7d_vault. Pair
  events 6,170,660 vs v2 6,600,986 (-6.5%); train 2,318,093 vs 2,474,872; coin events 70,735 vs 74,250; loss mostly
  2025-06 and 2026-06/07 (per checker; NUMBERS.md section reproduces from its script). t_g2/t_g3/t_g4/release PASS;
  t_g2b NOT CLEARED (expected, non-blocking); t_g5 NOT CLEARED (known poison overflow, fix owed before PROB1).
- 2026-12-09 HL-BETAWIN1 b14d DONE, checker post-run PASS. Uploaded master/versions/v2_b14d and v2_b14d_vault. With
  the test-only poison patch t_g2 PASS (98/98 changed after t = 0, t = 0 unchanged). Pair events 5,773,991 vs v2
  6,600,986 (-12.5%); train 2,146,625; coin events 66,729 (per checker). t_g2b and t_g5 NOT CLEARED (expected); rest
  PASS/CLEARED. HL-BETAWIN1 complete: both sets in S3.
- 2026-12-09 HL-BETAWIN1 closed (builder): commits da12313 (b7d), 8a19950 (b14d), 0780ce9 (master_tests.py poison fix
  in place, checker PASS, patch file deleted, no reruns). S3: v2_b7d 15.41 GB + vault 3.36 GB; v2_b14d 14.57 GB +
  vault 3.00 GB. Both instances terminated, no EBS left in Tokyo. Cost ~14 USD (assumed rates; 4.91 + 5.22 h compute).
  Planner: betawin1_poison_collision.py is dead now (fix in place) -> delete (git keeps it).
- User decisions 2026-12-09 (planner 0fb706): corner work RESTARTS with a new tally (corner_tally.log kept as record).
  View A on v2, v2_b7d, v2_b14d: per pair and per coin, events / reached mu in 10 h / share, ranked by reached count and
  by share, no minimum cuts. Months = TRAIN + TEST (user: "lets use the training and testing"); vault never read. New
  tally row 0 = all train+test events per dataset. Planner flagged: the test months are then no longer blind for PROB1's
  tests. User confirmed 2026-12-09: "yes use train and test" (vault is the only blind check left).
  View A result (corner_viewA.log, corner_tally2.log; checker PASS post-run): tally2 row 0 reached share train+test
  v2 31.31%, b7d 23.85%, b14d 22.78% (train and test alike in each). v2 top-30 pairs by reached count ~38-46%; the same
  pairs fall in b7d/b14d (e.g. HMSTR-UMA 44.50 / 38.05 / 30.99%). Coins all ~32-35% in v2 except FTT 38.07%. Top by
  share = tiny pairs (CHIP, YZY, CC). Why longer beta reverts less: not investigated (user's call).
- User decision 2026-12-09: CORNER view B = each dataset's own top 30 pairs by reached count (view A), share and events
  per month Jun 2025 .. Jul 2026 vs month baseline, months above baseline, train vs test share. Descriptive (picked on
  all months). Other options offered, not commissioned: same pairs across sets, reached vs failed, time to mu.
  View B result (corner_viewB.log, checker PASS): top-30 pooled train / test share v2 42.22 / 41.72% (baseline 31.45 /
  31.19), b7d 35.75 / 34.55% (24.06 / 23.67), b14d 33.01 / 35.38% (22.83 / 22.74); most v2 pairs above the month baseline
  in 10-12 of 14 months. Look-back only. Planner proposed next: pick top 30 on train months, score on test; user declined.
- User decision 2026-12-09: CORNER view C = reach share by |z| band (view 4 edges) on v2 / b7d / b14d side by side,
  train+test, cumulative, top 1% by |z|. User also asked what profit-size comparison needs (answered: gap in bp from
  events.parquet as a quick gross view; real profit needs y_taker on all three sets).
  View C result (corner_viewC.log, checker PASS): v2 above b7d/b14d in EVERY |z| band (e.g. [0,2.5) 36.79 / 29.73 /
  29.11%); band mix nearly equal (|z| < 2.5 = 52.13 / 49.48 / 48.66% of events). v2's lead is not from smaller gaps.
  Share falls with |z|; top 1% by |z| below baseline in all three (21.76 / 15.01 / 11.31%).
- User decision 2026-12-09: CORNER view D = gross gap size in bp (|spread - mu| at entry) on all three sets, from
  pair/events.parquet (user: "yes pull the files and measure gap size"); by |z| band, reached vs failed, gross prize per
  event taken (failures = 0, no costs). Builder confirms the schema before pulling.
  Checker finding (planner ruled fix (a)): prize on SIZE1's notional basis, wa x |z| x sigma x 1e4. View D result
  (corner_viewD.log, PASS after a rerun): gross prize per event taken (failures 0, no costs) v2 43.40 / b7d 36.56 /
  b14d 35.76 bp vs SIZE1 taker cost mean 17.626 bp. First run's b7d spread-bp lines did not reproduce; cause not found
  (suspected swap pressure); committed log reproduces. Checker suggests a second-run rule when memory is tight: user's call.
- 2026-12-09: user chose to go to model work after view D. y_taker brief written: docs/prompts/HL_YTAKER2_BRIEF.md
  (FINAL; user approved R1 loader, R2 tier, R3 mid source: "yes approve rulings 1-3"). All three sets.
- User decision 2026-12-09: "i want to use a tree type model for our next training session" -> PROB1 becomes a TREE
  model on y_win (was S1 logistic). User: no budget cap, size first and the user decides on the cost; a logistic
  baseline on the same y_win and data is trained too (comparison at the top 1%). History: S2 trees parked
  2026-10-31 on cost (v1: 119.84 GB train+val, 11.17 s/tree, worst case ~$923 on 2 x r7i.16xlarge; ~$410 option).
- User decisions 2026-12-09 (PROB1 design): dataset = whichever y_taker favours; events = all with y_taker status ok,
  no pre-filter (trees learn the cuts); walk-forward expanding window, monthly refit, 10 h gap, early stopping on the
  last train month; LightGBM, small fixed setup; top 1% by probability, live trailing-day cutoff; positions may OVERLAP,
  $300 each; pass/fail set before results (top 1% mean y_taker > 0, most months, beats logistic baseline and |z|>=5);
  calibration not needed for ranking; size first, vault once. User: "fix" G5 (poison-test fix, queued after YTAKER2).
  User expects every input to be live-computable: live check of inputs owed (not yet scoped). Target: user said
  "I want y_taker" while keeping top 1% by probability: clarification asked. ANSWER (user 2026-12-09): (b) the tree
  REGRESSES y_taker; picks = top 1% by predicted y_taker (replaces "top 1% by probability" for PROB1); baseline = a
  linear regression on y_taker, same data. G5 fix: yes. Live-source check of every input group: yes, before training.
  Cost levers OK (fewer/duplicate inputs, early stopping, smaller trees, data reused across refits, spot); no GOSS.
  User: "make sure we arent optimising so much on cost that we lose on quality".
- 2026-12-09 HL-YTAKER2 first build INVALID (builder's bug): pull used a hand-derived funding path
  (laptop/research/model/logs/profit1/fundinghist_cache/) that is EMPTY in S3; the sync did not fail, so funding_bp = 0
  on every event. The right key is s3://.../fundinghist/<coin>.parquet (235 files, 58 MB). Fix: pull fails on an empty
  sync; build and re-walk fail if > 10% of event coins have no funding file. Checker PASS on the fix; re-run on laptop.
- 2026-12-09: PROB1 brief drafted, docs/prompts/HL_PROB1_TREES.md (DRAFT; open O1 loss L2 vs Huber, O2 trade only
  predictions > 0). Replaces HL_PROB1_CHANCE_OF_PROFIT.md once approved.
- User 2026-12-09: PROB1 brief APPROVED WITH CHANGES -> revision 2 of HL_PROB1_TREES.md: L2 + outlier check; > 0
  only + predicted vs actual; comparison adds |z| top-1% ranking (gate vs line AND |z|); coin names DROPPED for coin
  traits by role (step 0 mapping, new G10 if missing); 2-month validation, trees by L2 early stop, setting by top-1%
  profit with default min leaf 10,000; gap at every boundary; near-copy list fixed on Jun-Sep 2025 (> 0.98);
  concentration report + one-position-per-pair rerun; gate with day resampling (10,000 repeats, 5th pct > 0).
  The resampling REVERSES the 2025-11-25 "no uncertainty intervals" rule for PROB1's gate (user's own spec).
  User settled: 6 periods, gate 2 = at least 5 of 6; default num_leaves 63. Brief FINAL.
- 2026-12-09 HL-YTAKER2 rerun DONE, checker post-run PASS (one NUMBERS text fix pending; readout recomputed and
  matched). ytaker2_readout.log, train+test ok events: v2 mean -12.86 bp, median +13.32, share > 0 53.89%; b7d
  -13.62 / +7.96 / 52.45%; b14d -13.97 / +7.19 / 52.21%. Mean turns positive only at |z| >= 5 (v2 [5,6) +23.90,
  [8,10) +267.12). Checker notes: test no_spread 1.2% in a few coin-months (AZTEC, CHIP, ...); vault entries on G8
  mids 21.9% (66.5% in 2026-10) vs 0% in search; single-event funding up to ~615-700 bp.
- User 2026-12-09: "yes i confirm v2" -> PROB1 dataset = v2. G5 fix, live-source check and G10 work on v2 only.
- 2026-12-09 G5 poison-test fix (checker PASS pre-run): cause confirmed, poison put 1..100 into top3_taker_share
  (0..1), overflowing master_g5.ccum's int64 micro-USD sum on big coins. Fix in master_tests_g5.py only (poison_raw:
  shares stay in [0,1], counts integer, USD as before). User: "yes run it on AWS" (one small instance; launch yes in
  the builder's chat).
  RESULT (checker PASS): t_g5 on v2 CLEARED: poison 0 changes over 1,300 legs x 139 columns; independent recompute 0
  of 278k mismatches; pre-flight matched the v2 MANIFEST. G5 has its look-ahead proof on v2. Instance
  i-0808366c1e4520e18 STOPPED, not terminated (terminate needs the user's yes).
  2026-12-10: user typed "yes terminate it" in the builder's chat. Instance i-0808366c1e4520e18 (g5test,
  r6i.2xlarge, Tokyo) TERMINATED; its 100 GB disk vol-095a11e9ba32bc386 is gone (AWS: does not exist). The g5test
  logs and NUMBERS.md section were already committed in 92af2eb.
- User 2026-12-10: "yes approve all three" (step 0, live_source_check.log, commit 9dae4b5): (1) DROP the 393 NODE
  columns from PROB1 (no self-run node); (2) DROP the 53 CHANGED columns; (3) BUILD G10 as proposed (per leg rv30_7d,
  spread_med_7d, vol24_usd, oi_rank, fund_sd_24h / fund_sd_7d / fund_range_24h; per pair beta_96/336/672 + std +
  range) and apply the per-row long/short role relabel. PROB1 inputs = 678 LIVE columns + G10, then near-copy rule.
  Brief HL_PROB1_TREES.md D4/D5 updated. Next: G10 build on v2 (search + vault files, vault unread), its sizing,
  poison test, independent recompute; then PROB1 sizing.
- Planner rulings 2026-12-10 (HL-G10 pre-run review, checker FIX FIRST): (1) beta < 0 rows (both legs trade the
  same direction): keep A, B in slots 1, 2 and add roles_same_dir = 1; accepted. (2) Every leg column among the 678
  LIVE is relabelled by role whatever its naming form (prefix a_/b_ or suffix _a/_b, incl. mins_since_trade_*,
  contrib_*). A one-sided column such as w_a becomes the long leg's value, derived from the other leg's value only if
  the dictionary defines that leg as its exact complement; otherwise it is dropped. The builder lists every leg column
  by form in the log.
- Planner ruling 2026-12-10 (HL-G10, builder's open point): the 13 pair columns that depend on which coin is A
  (abs_beta, beta, beta_chg_24h, beta_chg_7d, beta_stab, sign_beta, vol_ratio_2d, vol_ratio_7d, g10_beta_96/336/672,
  g10_beta_std, g10_beta_range) are put in ROLE order (slot 1 over slot 2), as D5 requires; A = alphabetical first
  would otherwise leak coin order. Rule as for w_a: re-expressed only where the definition gives the swapped value
  EXACTLY (e.g. the vol-matched beta and the vol ratio become their reciprocals; the beta std / range are recomputed
  from the swapped betas); any column that cannot be derived exactly is dropped. On roles_same_dir rows nothing moves.
- Planner ruling 2026-12-10, REPLACES the one above (checker: the drop rule would also remove z and every
  spread-based column). Two classes, decided by each column's definition (builder lists all, citing the code line):
  (1) COIN-BASED: built from per-coin quantities (a_/b_, d_, suffix _a/_b, w_a, and ratios / log-ratios /
  differences of two coin quantities: vol_ratio_2d/7d, liq_logratio_7d/30d, coin_reach_shrunk_diff, ...) -> role
  order, exact swap only (reciprocal, -x, 1 - x), else dropped. (2) SPREAD-BASED: anything built from the traded
  spread ln A - beta ln B (beta, abs_beta, sign_beta, alpha, mu, sigma, threshold, z and every z / spread-shape
  column, beta_chg_*, beta_stab, g10_beta_96/336/672/std/range) -> KEPT in stored A/B order. Reason: they describe
  the trade itself, which is defined with A first; the live system defines it the same way, so there is no live
  mismatch; removing the A-order fully would need role-neutral events (a new event set; not in the plan).
- 2026-12-10 HL-G10 RESULT (checker PASS): t_g10 CLEARED on v2 (poison controls all caught; 19/19 independent
  recomputes match; funding complete on test events). Files: v2/pair/g10.parquet 5,374,981 rows (sha 1c12dd9fa855);
  v2_vault/pair/g10.parquet 1,226,005 rows (89d8a58a9178), unread. Coverage holes (report only): spread_med_7d NaN
  17.6% / 27.3% in 2025-10 / 11 (L2 gaps); vol24_usd NaN 3.7-15.0% in 2025-06..09, then 0; beta_672 / std / range NaN
  5.28% overall (23.0% 2025-06, 15.7% 2025-08, 29.5% 2026-06 segment break). Relabel PASS: vol_ratio_2d/7d
  reciprocal, liq_logratio_7d/30d and coin_reach_shrunk_diff negated, 37 spread-based kept A/B, 179 symmetric.
  Instance i-056f43836e7ad3f86 STOPPED (terminate needs the user's yes). Next: PROB1 sizing (brief section 12.1).
- Planner rulings 2026-12-10 (HL-PROB1 sizing review, checker FIX FIRST): (a) bin edges from ALL fit rows
  (bin_construct_sample_cnt = fit row count), per "no sampling"; sizing times it; if it cannot fit, report, do not
  fall back silently. (b) D6 Spearman = each column ranked once over its own finite rows, then Pearson on the rows
  where both are finite (the builder's reading); defined so in the log. (c) Refit rows = all events with
  t0 <= S - 10 h; the train/validation gap events are KEPT in the refit (that gap only guards the validation score).
  Also: G10 relabel bug found by the builder (mins_since_trade in both prefix and suffix form, one pair overwrote the
  other); fixed by keeping both (second named _sfx); D6 decides.
- 2026-12-10 HL-PROB1 SIZING (checker PASS, projection recomputed from the JSON): 5,340,559 rows; inputs 695 ->
  696 after relabel -> 545 after near-copy (151 dropped) -> 540 after degenerate. Memory: matrix build 86.4 GB, C1
  float64 copy 107.1 GB, trees < 50 GB. Full-run projection on one r7i.8xlarge spot (zone 1d, mean 0.775 USD/h):
  400/200 trees 1.78 h 1.38 USD; 1,000/800 2.61 h 2.02 USD; cap 2,000/2,000 4.06 h 3.15 USD. First test t0
  2025-12-21. First launch failed on an int8 status bug (fixed e02bf28, pennies). Open for the full run: fix
  LightGBM threading mode; checkpoints / resume; C1 solver and penalty grid not in the brief (planner ruling owed).
  Waiting on the user's cost decision.
- Planner ruling 2026-12-10, C1 (L1 linear baseline; brief left it open): Lasso by coordinate descent on a path of
  10 penalties, log-spaced from the smallest penalty that zeroes every coefficient down to 1/1000 of it. NaN ->
  median of the fit rows; then standardise with the fit rows' mean / sd (same values applied to validation, refit and
  test from their own fit rows); no missing-indicator columns. Per period, the penalty is the one with the best
  validation top-1% profit = simple average over the two validation months of each month's average bp per pick
  (Rule A 24 h 99th-percentile cutoff on that model's own predictions, and prediction > 0). Ties, or no penalty
  positive: the largest penalty. No default penalty. Then refit on the refit rows. Logged per period.
  Builder's role_relabel _sfx fix is commit e0acbb8 (G10 relabel receipt changed, no G10 data changed).
- Planner rulings 2026-12-10, PROB1 full-run details (builder's five open points; brief sections 4, 5, 8, 9):
  (1) Cutoff window = events with t0' in [t0 - 24 h, t0), strictly before, so all events at one t0 share a cutoff;
  np.percentile linear; same for C2 on |z|; fewer than 100 events in the window -> no pick (log how often). (2) No
  picks in the first 24 h of each test period and each validation month (option b: those cutoffs would use in-sample
  predictions); same days skipped for PROB1, C1, C2. (3) Tree-setting choice uses average bp per pick per validation
  month (same measure as C1); "wins both months" = larger average in each. (4) Concentration: each leg held at its
  ENTRY dollar value ($300 x w x dir) from t0 to t0 + exit_k, no mark to market; one-position-per-pair variant skips a
  pick while that pair is open. (5) Day resampling: entry day = UTC date of t0; draw days with replacement, same
  count; period value = mean y over the picks of the drawn days; no picks -> not > 0; for the paired difference the
  same drawn days are used for both models.
- User 2026-12-10: "yes approve up to $3.15" -> PROB1 full-run budget up to ~3.15 USD (~4 h, one r7i.8xlarge spot).
  The launch itself still needs the checker's PASS on the full-run code and the user's own yes in the builder's chat.
- Planner rulings 2026-12-10 (PROB1 full-run pre-launch review): (1) checkpoint each finished fit instead of every
  100 trees (mid-fit resume breaks determinism); accepted, replaces brief 12.1's wording; checkpoints tied to the
  code version. (2) Several settings beat the default in both months -> the largest mean of the two monthly
  averages. (3) C1 tie -> the largest penalty among the tied best scores. (4) Top-5 coin profit share: each pick's
  profit split between its coins by entry weights wa = 1/(1+|beta|), wb = |beta|/(1+|beta|).
- 2026-12-10 PROB1 full run LAUNCHED (instance i-005bad5128da3e6e3, 16:39Z; user's yes in the builder's chat).
  Builder's in-run REPORT (not a redirect; run continues, rules unchanged): early stopping picks 1-9 trees in every
  fold so far (P1-P4); validation L2 of the 4 settings within 0.1% of each other; min_data 10,000 settings give no
  picks in P1-P3; few distinct predictions make the 99th-pct cutoff tie and pick counts swing. Planner: no change to
  loss or rules mid-run; the gate decides. After the run, as part of the readout (saved data only, no new fits):
  l2_best vs l2_last per fit and the constant-guess L2 (validation y variance).
- 2026-12-10 HL-PROB1 FULL RUN RESULT (checker: numbers match the logs, recomputed picks and means exactly; NUMBERS.md
  [HL-PROB1] in research/dislocation_model/NUMBERS.md). Gate AS CODED: PASS, overlap allowed and one-per-pair.
  Overlap allowed: per-period avg bp P1 86.0, P2 139.4, P3 -7.4, P4 162.4, P5 393.5, P6 45.2; average 136.53; 5 of 6
  > 0; day-resampled 5th pct 67.4; vs C1 55.9 (paired 5th pct 16.7), vs C2 42.2 (22.5). Picks 4,035 (P5 143, P2 247).
  Trees: 1-3 per refit; setting (63, 1000) chosen in every period; validation L2 within 0.15% of the constant guess.
  Picks' predicted mean 5-14 bp vs actual -7 to +394 bp. Concentration: peak $23,580 net in one coin (ANIME,
  2026-03-17); some coin > $1,000 in 16.2% of minutes; top-5 coins 37.1% of profit. Cost ~1.02 USD.
  OPEN RULE QUESTION (checker; user's call, could change the verdict): the default (63, 10000) made no validation
  picks in P1, P2, P3, P6; the code scored "no picks" as -inf, so any setting with picks "beat" it, even a losing
  month (P1 month 2 -497.6 bp; P2 month 1 -17.1 bp). Under "no picks = 0" (the gate's own convention) P1 and P2 keep
  the default; their test results under that reading were not computed. Vault NOT opened until this is settled.
- User 2026-12-10: new section C for the next run (PROB1 v2): wide Optuna search on Jun..Dec 20 2025 only (search:
  train Jun-Aug, validate Sep-Oct; confirm: retrain Jun-Oct, score Nov 1-Dec 20), then a frozen walk-forward P1-P6,
  then the vault once. Regime rule on rank90_idx_abs_ret_7d fixed before the search (chosen with C3 = |z| top 1% +
  regime); 5 targets a-e x 60 trials; score = daily rank correlation with y_taker (weekly resampled SE); one-SE
  most-cautious selection; confirmation and structure check before P1-P6; gate on weekly resampling; no
  "prediction > 0" filter. Sections A, B, D and the a-e definitions were not given to this planner; asked the user.
  The full run's open rule question is answered by the user's section A below.
- User 2026-12-10, sections A, B, D (with C above). A: a setting replaces the default only if better in BOTH
  validation months with "no trades" = 0 bp; several qualify -> highest two-month average; checker redoes the choice
  for all six periods and reports the gate under it beside the as-coded PASS. B (report-only, existing run): print
  each period's tree; tie handling at the cutoff; what "prediction > 0" removed and results without it; gate
  resampling with whole weeks instead of days; picks and profit by week. D: A and B first; then the revised C brief
  with details and sizing; nothing in C runs until the user approves; vault closed until a model passes C and the
  gate. Planner reading of A from the fit log: only P1 and P2 change (to the default 63/10000); their refits and
  test predictions do not exist, so A needs two small refits (AWS, the user's yes).
  Checker's independent redo of A (from the 24 saved fit files): agrees, only P1 and P2 change, to the default
  63/10000 with 1 tree; P3-P6 keep 63/1000. Gate under A not computable until the P1/P2 refits run.
- 2026-12-10 HL-PROB1 A/B RESULT (commit fab784e; checker PASS, A, B3 and B5 recomputed independently; NUMBERS.md
  [HL-PROB1-AB]). A: P1/P2 default refits predict < 0 on every test event -> 0 picks; gate under ruling A FAIL
  (overlap: avg 98.951, 3 of 6 > 0, vs C1 5th pct -17.311, vs C2 -12.495; one-per-pair avg 94.505, FAIL). As coded
  stays PASS. B1: 1 tree of 63 leaves (P3: 3 trees); P1 root split rank90_idx_abs_ret_7d <= 0.999849. B2: 31-51
  distinct predictions per period (883 in P3); ties included; 14 picks entered only through a tie (P1). B3: the
  top-1% set is 13,621-81,029 events per period (tied mass); "prediction > 0" leaves 143-1,596; filter off: avg
  -8.435, 2 of 6, FAIL (ruling A filter off -5.426, FAIL). B4: week resampling per period passes 3 and 4 (75.089;
  vs C1 11.014; vs C2 28.470); pooled fails (-15.015; vs C1 -73.115; vs C2 -47.030). B5: $8,706.59 over 27 of 30
  weeks; best 3 weeks 62.2% of profit (ruling A 112.7%); worst week 2026-03-16 -$4,472.07 (451 picks, -330.5 bp).
  AWS i-00d9a141ec1c9ae2c 0.25 h, ~0.20 USD. Next per D: the planner writes the C brief.
- 2026-12-10 planner: C brief drafted, docs/prompts/HL_PROB1_V2_SEARCH.md (DRAFT). Planner proposals awaiting the
  user: regime rule form / grid / 10% floor / both-months check; target a-e exact definitions; pruning; score every
  10 trees; structure check (>= 50 trees; score >= 0.02 and >= 2 SE); confirm-window tree count from Oct 18-31.
- User 2026-12-10: "yes approve the brief, start sizing" -> HL_PROB1_V2_SEARCH.md FINAL with all PROPOSED items.
  Next: sizing (section 12.2; AWS on the user's yes in the builder's chat), then the user's cost decision.
- Planner ruling 2026-12-10 (checker's question): a validation day with constant model scores counts as 0 in the
  daily Spearman average and is not dropped (dropping would reward models that go flat on hard days). Brief section 5.
- 2026-12-10 v2 sizing run 1 FINDING (builder; checker agrees on past-only): rank90_idx_abs_ret_7d (master_g9a.py:
  share of the previous 4,320 half-hour samples below the current value) is NaN by month of t0: 2025-06..08 100%,
  2025-09 85.4%, 2025-10..12 0%, 2026-01 70.7%, 2026-02..07 100%. So the brief's section 3 regime rule cannot be
  chosen on Jun-Aug and would allow no picks in P2-P6; in the full run the top split on this column acted as a
  missing / era indicator from 2026-02 on. Cause being read from code (builder). Brief section 3 is on hold for the
  user's decision. Sizing run 1 ~12 min ~0.15 USD; memory sampler bug, rerun approved by the user. Rows: search
  train 952,873, validation 794,479; confirm fit 1,562,715, validation 187,163, refit 1,753,617, test 716,660.
  CAUSE (builder, from code and master_g9a.log; nothing run): master_g9a.py cutoff() (lines 71-76) needs EVERY minute
  of the 10,080-minute window finite; idx_r = S1m/n1m needs n1m >= 30 coins with a finite 1-minute return
  (evmarket.py), so one thin minute blanks 7 days. ret_idx_7d itself is NaN 65.8-100% of rows in 2026-01..07 vs 0% in
  2025-09..12; rank90 (need 3,000 of 4,320) then stays NaN. Not a reset or cap: rank90_idx_rv_24h (gap-tolerant input)
  is 0% NaN from 2025-09. Same strict path: rank90_idx_abs_ret_7d_seg (pattern unknown, not in the log); ret_idx_1h/6h/
  24h (shorter windows, less affected). Not affected: rank90_idx_rv_24h(_seg), rank90_mkt_liq_24h, liq_rank_*,
  g10_oi_rank. Checker: the full run's top split acted mostly as a before/after mid-Jan 2026 marker.
  Planner first suggested the FILL1 synthetic/real split as the cause; WRONG (builder, code read): G9a reads the
  REBUILD1 mid bars (rebuild1_run.sh 73-76 copies mid_bars into HL_FUTURES_DIR), but ret_idx_7d is 0% NaN through
  2025-12 although test-month windows are real-only from 2025-12-21. rebuild1_midbars.log coverage: no-mid coin-minutes
  100-170 a month in 2025-09..12, 1,319 in 2026-01, 570-6,241 in 2026-02..06, 254,147 in 2026-07; synthetic (src 3)
  only 441-930 a month. Likely driver: a few whole-market minutes a month with no mids (< 30 of 197 coins), each
  blanking 7 days under the strict window; v1 carried the last trade forward, mids do not. Not yet counted directly.
- User 2026-12-10: "okay lets not do a full rebuild. I just want to get a trained model" (after asking to extend the
  synthetic fill to test months, withdrawn once told the split is not the cause). Planner: brief section 3 -> NO
  regime rule; drop ret_idx_7d, ret_idx_7d_seg, rank90_idx_abs_ret_7d, rank90_idx_abs_ret_7d_seg from v2 inputs;
  C3 = C2. Sizing rerun prints the blank share by month for all inputs as a receipt; era-dependent ones go to the
  user, not dropped silently.
- 2026-12-10 v2 SIZING RERUN done (builder; NOT yet checker-reviewed: no checker session running; staged, not
  committed; NUMBERS.md [HL-PROB1-V2-SIZING]). Trial tree 0.08-0.11 s; search 300 trials, 50% pruned: 400 trees 4.2 h
  3.2 USD, 1,000 trees 7.0 h 5.4 USD, 3,000 trees 16.5 h 12.8 USD; confirm + walk-forward at 1,000 trees ~2.1 h 1.6
  USD; whole pipeline at 1,000 trees 9.1 h ~7 USD (6.1 h wall on two). r7i.8xlarge enough (C1 107.1 GB peak).
  Inputs 537 after the drops. Blank-share flags (max-min >= 0.50, report only): rank90_idx_rv_24h(_seg) blank
  2025-06..08, 0% from 2025-09; six warm-up inputs blank only in 2025-06; 151 on a 0.10-0.50 watch list (book depth,
  blank 0.33-0.50 in 2025-10/11). Table research/model/logs/prob1/v2sizing/nan_share_by_month.csv.
- User 2026-12-10: "yes approve up to $20" -> v2 pipeline budget up to 20 USD (search, confirm, walk-forward), once
  a checker session has passed the sizing. Flagged inputs kept (planner: rank90_idx_rv_24h(_seg), June warm-up six,
  book-depth watch list). Launch still needs the checker's GO on the code and the user's yes in the builder's chat.
- 2026-12-10 checker GO on the v2 sizing (projection and flags recomputed: T1000 pipeline 9.07 h 7.04 USD). Planner
  ruling, replacing "keep" for two inputs: DROP rank90_idx_rv_24h and rank90_idx_rv_24h_seg (in the search they are
  ~blank on train rows and filled on validation: a date marker). Inputs 537 -> 535. Six June warm-up inputs kept.
- Planner rulings 2026-12-10 on the v2 pipeline (sizing committed ce633e8): (1) cutoff position k = ceil(0.99 x
  (n-1)) in ascending (score, |z|) order: accepted. (2) PRUNED trials are EXCLUDED from the best trial and the one-SE
  candidates (incomplete fits); listed in the report. (3) same TPE seed 12345 for all targets: accepted. (4) resume
  after a reclaim not bit-identical: accepted; the log marks the resume point. (5) section 8 checked before the
  confirm: accepted. (6) hard stop 16 h: accepted; any relaunch must keep total spend within 20 USD, else back to
  the planner and the user.

### SPIKE work (pairs dropped 2026-12-13; numbers in NUMBERS.md [SPIKE1], [SPIKE2-B], [SPIKE2-SEARCH])
- User 2026-12-13: pairs dropped; the focus is predicting volatility bursts on the 26-coin pool. SPIKE1 done
  (AP 0.0378, user stop ~245 tries). SPIKE2 design research/brainstorm/SPIKE2_DESIGN.md (rolling 1-min windows).
- User 2026-12-16: SPIKE2 150-try search STOPPED at 63 tries ("unlikely the score would shift"). Winner trial 27,
  mean AP 0.01183, FRESH AP 0.00323; trees 78-399 per month, final model 265. spike2_post.py: top 0.1% of alarms
  3.47% real (274 of 7,906; post_full1.log); most hits were repeat spikes on a coin that had just spiked. Commit
  98e8cca, checker GO.
- SPIKE3 design (research/brainstorm/SPIKE3_DESIGN.md, checker GO, user's answers recorded): question "is a burst
  coming in the next 5 minutes?". Decide at end of minute m; y = 1 if over m+1..m+5 the biggest price move >= 7.5x
  the coin's normal biggest 5-min move AND trading >= 7.5x the normal 5-min total; normals from the previous 7-day
  block, windows wholly inside it. Tags: IN-BURST = y at m-5; CALM (strict) = no burst in the previous 6 h, all 6 h
  known. Score (fixed, also drives early stopping): each UTC day, top 20 separate calls (one per coin per 5 min) on
  CALM rows; hit worth 1 + ln(size/7.5), miss 0; mean per day -> month -> 10 test months 2026-01..2026-10. Training
  weight 1 + s*ln(size/7.5), s searched 0..2; every label row trains. Search: 50 tries, Optuna TPE, study saved each try.
- SPIKE3 score scale (calm rows, 2026): random picks 0.0015 (0.11% of calm minutes are followed by a burst); a calm hit
  is worth 1.35 on average (median size 9.7x). Score ~ hit share x 1.35: 0.07 = 1 in 20, 0.13 = 1 in 10, 0.27 = 1 in 5.
  Guide given to the user: below 0.05 no trading edge expected; 0.10+ worth a backtest; the user calls 0.3 great.
- SPIKE3 data note: the biggest bursts are the 2025-10-10 market-wide crash; the price check showed real moves; rows kept.
- SPIKE3 step 1 labels (spike3_labels.py, logs/spike3/labels26.log): 16,994,756 rows, y = 1 55,263 (0.3252%).
  Step 2 join (spike3_join.py): 0 missing rows, 673 inputs, no label column among inputs; S3 brainstorm/spike3/feat/, feat_all/.
- User 2026-12-17: SKIPPED the rest of the lead (future-peek) check and the timing run ("Lets just do the model
  training..."). The lead check was cut short twice by spot reclaims; the most complete run checked 936 rows, 0 cells
  off, against a 1,000-row pass mark. Record: STOPPED at the user's call, NOT passed.
- 2026-12-17 SPIKE3 full search LAUNCHED (spike3_search.py sha 7d1837ae, checker GO; APT smoke test passed,
  logs/spike3/smoke_search.log). i-0cc284233cbd7cfda r7i.8xlarge spot ap-northeast-1d, 14:17 UTC, TAG full1, N 50,
  hard stop 50 h; spend approved by the user. Relaunch after a reclaim: research/brainstorm/aws_spike3s3_launch_cmd.txt
  (resumes from the saved study); if 1d has no capacity use subnet 1a subnet-04bbacebfadbac99c.
- Known issue, user's call: early stopping on the lumpy top-20 score sometimes stops a month at 1-5 trees (tries 1, 2,
  3, 5). Report the count over 50 tries. Options: a minimum number of rounds, or a smoother stopping measure.
- CORRECTION 2026-12-17: SPIKE3 has NO held-out (vault) months; every month to 2026-10-13 is used for training or
  scoring. The search report's "vault is the held-out test" line is inherited wording and wrong; say so in the write-up.
- User 2026-12-17: after the search, the FROZEN final model is backtested on new data 2026-10-14 to today (pulled and
  built with the same SPIKE3 code, nothing re-tuned), at bid/ask prices with fees and a delay (not mids); then paper trading.
- User 2026-12-18: data before the backtest. Brief docs/prompts/SPIKE3_DATA_PULL.md (new builder session; builder note
  docs/prompts/SPIKE3_DATA_NOTE.md): rebuild SPIKE3 inputs + labels 2026-10-07..END with the same code, only the end date a setting.
  hyperliquid-archive asset_ctxs and l2Book have no uploads since 2026-12-03 (20261202 file partial), so END = 2026-12-01 for now.
  Planner ruling 2026-12-18 (prefixes, option A): new day files go under the existing day prefixes as NEW keys, with a guard
  that stops on any existing key (never overwrite); existing post-10-13 day files (ctxs/, build8 to 20261023) are reused;
  per-coin outputs go to brainstorm/spike3_oos/. Proof the code is unchanged: the overlap match on 2026-10-07..10-13, cell for cell.
- User 2026-12-18: the data pull + backtest track has its OWN planner; the search planner does not rule on it. The two
  rulings above (prefix option A; the one-day build2/build5 equality check) stand only as record, for that planner or the user to confirm.
- 2026-12-19 SPIKE3 full search DONE: 50 tries, exit 0 at 18:35 UTC (4 machines; 3 spot reclaims). Winner trial 35, score 0.12511;
  numbers in NUMBERS.md [SPIKE3-SEARCH] (spike3_numbers_search.py). Final model s3 brainstorm/spike3/search_full1/full1_final_model.txt.
- Open question for live use (told to the user 2026-12-17): most inputs rebuild live from public feeds (asset context,
  trades with wallets, L2 book). The trade-detail group (liquidations, ADL, backstop, open/close, TWAP, top-3 taker
  share; historical source build2/d3 full fills) is not in the public trades feed; likely needs our own read-only node.
  Check Hyperliquid's docs before building. Judge from the final model's top-25 inputs (APT smoke: 6 h liquidations ranked 2nd).
- User 2026-12-17: personal emails removed from ALL git history (file text -> "[email removed]"). Then, user's choice: commit
  author/committer = the user's Gmail on every commit, and all "Co-Authored-By: Claude" lines stripped from messages.
  main, feat/hyperliquid-build2, feat/nautilus-backtest-fix force-pushed twice; every commit hash changed (old hashes
  quoted in docs are stale; find commits by message). Repo user.email set to the Gmail.
  GitHub's merged PR #1 ref still points at the old history; only GitHub Support can purge it.

- User decisions 2026-10-26: (1) MOVE `pt-research` to AWS before the GCP trial ends
  ~2026-11-08 (not upgrade GCP). Includes the OI collector and live paper book. Deactivate
  the AWS key of IAM user `pt-gcp-reader` once pt-research is gone. Brief to follow; do not
  disturb Part Z on GCP. (2) Push feat/hyperliquid-build2 and open a PR to main: DONE, PR #1.
  (3) Raise AWS vCPU quota: us-east-2 16 -> 64 APPROVED 2026-10-26 (Tokyo already 64).
  (4) Hourly external-research loop: NOT for now (overrides the working rule below).

- AWS budget: pair-trading-monthly, $30/month, emails at 50/80/100% actual and
  100% forecast to [email removed] (warns, does not stop spend).
- AWS: DONE 2026-10-14. Account 289869684922 on the Paid plan (free credits
  carry over), spend limit with all three early cost controls on. CLI user
  `pair-trading` (access key in ~/.aws), default region ap-northeast-1. CLI is
  AWS's official installer in ~/aws-cli (Homebrew's build crashes on XML).
  Signed up via the "new AWS experience": region-locked to us-east-2 by
  AWS-managed SCPs. Fixed by activating advanced features (irreversible;
  removes the spend limit -- replace with an AWS Budget) and editing SCP
  p-7fpbzoem in the management account 961470857249: ap-northeast-1 added to
  RegionFloor. Statement UsEast1Partitional still denies S3 reads in us-east-1
  (blocks hyperliquid-archive: asset_ctxs, L2) until s3 reads are added to it.
- GCP VM trial ends ~2026-11-08: upgrade (~$25/mo) or move. The OI collector
  and live paper book stop if it lapses.
- Eligibility: Binance and Bybit blocked the user's location; Hyperliquid's
  front end also restricts some countries. Check before trading anywhere new.

## Working rules carried forward

- The user is a PM: plain, short, numbers first, no analogies.
- Test all models and all horizons. "Clears" = 95% interval excludes zero.
- Verify every assumption against code and data before writing a builder
  prompt.
- External research loop: OFF since 2026-10-26 (user: "not for now"). The old
  wording, kept for if it is restarted:
  `/loop 1h research check: search external literature and existing techniques
  relevant to the current open question(s) in the Pair_Trading research (right
  now: forced-vs-deliberate flow as the source of reversion edge -- Hyperliquid
  fills/liquidations/wallets, open interest, on-chain flows; hypotheses H1-H10
  in docs/HYPERLIQUID_HANDOFF.md; and whatever else is actively open). Report
  concrete, sourced findings that could change or improve the current plan; if
  nothing changes a definition or decision, say so in one line.`
- Never use held-out data to choose anything. Never use `pair_triggers_true` or
  the chance bar as features.
