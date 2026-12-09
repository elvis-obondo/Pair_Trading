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

- User decisions 2026-10-26: (1) MOVE `pt-research` to AWS before the GCP trial ends
  ~2026-11-08 (not upgrade GCP). Includes the OI collector and live paper book. Deactivate
  the AWS key of IAM user `pt-gcp-reader` once pt-research is gone. Brief to follow; do not
  disturb Part Z on GCP. (2) Push feat/hyperliquid-build2 and open a PR to main: DONE, PR #1.
  (3) Raise AWS vCPU quota: us-east-2 16 -> 64 APPROVED 2026-10-26 (Tokyo already 64).
  (4) Hourly external-research loop: NOT for now (overrides the working rule below).

- AWS budget: pair-trading-monthly, $30/month, emails at 50/80/100% actual and
  100% forecast to elvisodangaobondo@gmail.com (warns, does not stop spend).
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
