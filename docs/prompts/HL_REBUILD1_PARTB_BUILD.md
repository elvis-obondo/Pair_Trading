# HL-REBUILD1 Part B: build the event set, labels and inputs on mids (brief, planner 2026-12-07)

Parent: docs/prompts/HL_REBUILD1_EVENTS_ON_MIDS.md (why, bound decisions). Part A: rebuild1_sizing.log, checker
PASS, commit 6b93fd3. Read both first.

## User decisions (2026-12-07)
- Coins: the 195 coins with mids. The 9 traded coins with no mids are DROPPED (AI16Z, LAUNCHCOIN, MKR, NEIROETH,
  OGN, OMNI, REQ, STG, kDOGS; 1.8221% of search pair events). The equal-weight market index (ev_market) is then over
  the coins that remain; print the old and new member counts.
- BTC and ETH: ADD real mids for them (ctxs exact-minute mid_px > 0, else G8, as FILL1 step 1) so G9a's market
  benchmarks (ret_btc/eth, rv_btc/eth) are on mids. They stay out of the pair list, as in v1.
- Vault (2026-07-12 .. 2026-10-13): REBUILT ON MIDS. REAL mids only (ctxs, then G8), as FILL1 gave the test months:
  no synthetic fill, no node-fills listing or pull. Print coverage by month and tier, as FILL1's table.
- Drop events whose entry or exit needs 2026-07-08 (no data that day).
- Everything else as v1: same trigger rule, same labels, same inputs, same tests. Only the price input changes.
- Runs on AWS Tokyo, chained on the instance. All inputs are in S3 (data moved 2026-12-07; manifest
  research/model/logs/laptop_to_s3/manifest.tsv maps paths to keys).

## Planner rulings 2026-12-07 (rebuild1_rules.md section 9)
- G2 sandwich: bar high/low = max/min of the real 1-minute mids inside the bar; NaN only when the bar has no mid
  (no minimum count, as v1 had none for trades). Print mids-per-bar counts (0, 1-14, 15-29, 30).
- Equal-weight market index: membership as v1's evmarket.py; BTC/ETH included on mids only if v1 included them.
- Outputs: s3://pair-trading-hl-289869684922/master/versions/v2/ (search) and .../v2_vault/ (vault). v1 untouched.
- v1 used the d3 flow copy (build2/d3/asm/flow). Machine r6i.4xlarge, 6-8 h, $8-11 (assumed rates).

- y_taker is OUT of this launch (planner ruling 2026-12-07, builder's finding): s2_target_build.py is tied to v1
  (v1 loaders incl. vault_loader, v1 count asserts, tier from v1 profit1 trades, v1 G8/ctxs caches). It gets its
  own brief after v2 passes. The corner work needs only G0's reach-mu label; PROB1 needs y_taker.
- v1-comparison asserts at the end of master_events / master_labels are skipped by an instance-only patch, shown to
  the checker as a diff; no git source is edited. R1 is the proof instead. Prices are swapped by data placement
  (mid bar files where v1's bar files sat); R1 runs in a second tree on v1 close bars.

## Vault discipline (unchanged from v1)
Vault events, labels and inputs are built in the same run, but written to separate vault files that no search
script opens. Nothing about vault outcomes is printed, summarised or read. The vault is scored once, at plan step 5.
The log asserts this as v1 did (vault_loader guard).

## Step B1: mid tables for BTC/ETH and the vault days
- Extend the FILL1 step 1 rule (no new rule) to: BTC and ETH over 2025-05-25 .. 2026-10-13; all 195 coins over
  2026-07-12 .. 2026-10-13. Same output format (coin, minute, mid, src), in S3 beside the FILL1 tables.
- Print the coverage table and the files read. If ctxs has no BTC/ETH rows, STOP and report.

## Step B2: the rebuild
- "Mid" everywhere in this brief = any value in the filled mid table: src 1 ctxs, 2 G8, 3 synthetic (planner ruling
  2026-12-07, from the user's 2026-11-25 "full data both real and synthetic"; synthetic exists in training months
  only, so test and vault are real-only by construction). Applies to the trigger panel, the labels and the inputs.
- Mid bars: the 30-minute bar close = the last mid at or before the bar's close stamp, at most FILL_MAX (5)
  minutes old, backward only (the HL-MIDTRIG1 rule in research/model/mid_trigger_rules.md section 3).
- Trigger: master_events.pair_events (and the coin-unit rule) run UNCHANGED on the mid panel; only the input arrays
  are swapped, as MIDTRIG1 did.
- Labels: G0 (reach mu within 2/5/10 h, minutes to mu, excursions, stop-aware) on 1-minute MIDS; y_taker via the
  s2_target_build rules on the new events.
- Inputs: every group G2..G9 recomputed at the new event times. Which build2 flow copy (d1/d2/d3) v1 read is
  settled first, from the code and v1 logs, and the checker confirms it.
- Saved per event, for the corner work: event id, pair (both coins), entry time, |z| at entry, reached mu within
  10 h (mids), minutes to mu, y_taker, train / test / vault marker.

## Receipts (lean)
- R1 path proof: the swapped-input pipeline run on the CLOSE panel reproduces v1's events exactly for a seeded
  sample of pairs (as MIDTRIG1 R1). This proves only the price input changed.
- Each v1 stage test that still applies runs as written. Part A lists which read closes; the builder states the
  mid version of each one and the checker agrees it before launch.
- Counts printed: events by month, train/test/vault, events dropped for 07-08, events dropped for the 9 coins.

## Flow
1. Builder writes a rules file (as mid_trigger_rules.md) and the code; sizes the steps Part A left open (y_taker,
   flow); states the machine, hours and $ (rates marked assumed).
2. Checker reviews the rules file, code and launch files.
3. The user's own yes in the builder's chat for the launch. Watcher on the instance.
4. Checker reviews the logs and outputs. Commit. Report to the planner. Then STOP: the corner work is done with the
   user, with no brief.
