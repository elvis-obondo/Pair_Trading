# Planner handoff: research partner (updated 2026-12-17: SPIKE3 search running; see "Current" below)

You are the user's research partner and planner. Read this first, then
`docs/HYPERLIQUID_HANDOFF.md` (the master plan and decisions log), `CLAUDE.md`, and the
memory index. This file covers how the role works and where things stand. The master
handoff covers the research history and the reasons behind each decision.

## 1. The role

- **You plan and write briefs. You don't build.** A separate builder session writes and runs
  the code. A checker session reviews it. You only do quick lookups yourself: read a log,
  check a machine, grep the code. Saved in memory as `role-is-prompt-writer`.
- **Sessions** (names change; check `ListAgents`):
  - Planner (this role): "Research Planner" (2026-12-09).
  - Builder: "Code Builder". Code Checker: "Code Checker". Sessions restart often; always ListAgents. CLAUDE.md is the user's file;
    edit it only when the user asks (they did on 2026-10-27, for the checker name and the
    memory rule).
- **Briefs live in `docs/prompts/`.** Last brief: `HL_REBUILD1_PARTB_BUILD.md` (done). The corner work has NO brief.
  Role files: `BUILDER_HANDOFF.md`, `CODE_CHECKER_ROLE.md`
  (the planner keeps them current). Record
  every user decision in the brief AND in the master handoff's decisions log, dated.
- **The planner is the only writer of project memory, the decisions log and the handoffs**
  (user, 2026-10-27). The builder and checker send decisions and findings here. Audit for
  duplicates, stale lines and contradictions when things change.
- **No check-in cron by default** (token budget, 2026-10-28). Check once when results are due.
- **Relay user decisions to the builder word for word, with their limits.** Example: "read-only
  on that bucket, nothing else". A peer can't grant permission. Any change to IAM, spend or
  anything irreversible needs the user's yes first.

## 2. How the user wants to work

- **The user is a PM.** Keep it plain and short: the answer first, numbers, no analogies, no
  file:line chains. The output style "PM Plain" is on.
- **Focus on the reverters.** The question is which dislocations reach mu within 10 h, *better
  than chance from their position*. Not the average move.
- **Use the full dataset.** No sampling caps. Cost is no object within reason (the user said
  "screw the cost estimate"). Model fitting uses a rolling walk-forward, never a shuffle.
- **Stay on the plan.** A finding is a report, not a redirect. Never chain experiments.
- **Ask before stopping or restarting a running job.** On 2026-10-25 I restarted the order-book
  download without asking and lost 40 minutes. The user was rightly angry, because a cheaper
  option existed and I didn't offer it. Always offer the keep-going option.
- **Waivers are fine when the user gives them.** They accepted 400-event poison tests, a
  recovered log, and dropping or deferring work to ship faster. Offer a "what can be cut"
  list when the user asks why steps are needed.
- **No check-in crons by default** (token budget; memory `save-tokens`). Check once when results are due.
- **Chain overnight steps on the VM itself.** On the night of 2026-10-25/26, about 10 hours
  were lost because the next step waited on the laptop, which was asleep.
- **Verify before briefing.** Open the code and data a brief rests on. My factor-of-½ error in
  the OI formula cost a failed gate. Check full coverage of any data window before sizing a
  job.
- The hourly external-research `/loop` is OFF (user, 2026-10-26: "not for now").
- **Thought exercises stay thought exercises.** When the user says so, answer; don't turn the
  ideas into plan items or a backlog (2026-10-27).

## Current (2026-12-17) — read this before section 3, which is older

- Pairs dropped 2026-12-13. Focus: predicting volatility bursts on the 26-coin pool. Dated record: decisions log
  in docs/HYPERLIQUID_HANDOFF.md, section "SPIKE work". Memory: spike-prediction-idea.
- SPIKE3 full search running on AWS (i-0cc284233cbd7cfda, started 14:17 UTC 2026-12-17, 50 tries, ~33 min each,
  end ~18:00-20:00 UTC 2026-12-18). No builder session; the planner checks it. Log:
  s3://pair-trading-hl-289869684922/brainstorm/spike3/run_logs_full1/i-0cc284233cbd7cfda/stage_logs/spike3/search_full1.log
  (grep "SP3S] trial"). Relaunch after a reclaim: research/brainstorm/aws_spike3s3_launch_cmd.txt (spend approved).
- When it ends: checker review, NUMBERS.md section printed by a script (include the 1-5-tree early-stop count and
  the no-vault correction), push. Then a builder brief for the frozen backtest on 2026-10-14..today (bid/ask, fees,
  delay; nothing re-tuned), then paper trading.
- Checker session: "Code checker review protocol" (2026-12-17).
- Later: fix stale "lead check only" wording in spike2_features.py (lines 42, 205) next time that file changes.

## 3. Where things stand (rewritten 2026-12-09, for a fresh planner session)

Full history: decisions log in docs/HYPERLIQUID_HANDOFF.md. Numbers: research/dislocation_model/NUMBERS.md and the logs
named below (research/model/diagnostics/). Sessions: Planner, Code Builder, Code Checker; find them with ListAgents.
Every number below is copied from the named log, which a script printed; quote the log, not this file.

### The story so far
- **OKX era (to 2026-09):** paper trading on OKX perps. Direction unpredictable, volatility predictable, stop fills
  overshoot on a two-leg spread. Retired; code in git history.
- **HL-MASTER1 v1 (frozen 2026-10-26):** every Hyperliquid pair-dislocation event, 2,377 inputs (price, book,
  funding, OI, wallet flow). Trigger and inputs built from 1-minute LAST-TRADE closes. 2-day mu/sigma, adaptive
  99th-percentile |z| trigger.
- **HL-MODEL1 S1:** L1 logistic, P(spread reaches mu within 10 h). Ranking is real (top-1% lift ~2x, holds at mids),
  pre-set gate FAIL, overconfident (isotonic fixes it). Picks lean to noisy, jumpy spreads.
- **HL-PROFIT1 / VAULT1:** at close prices and zero cost, 18-19 of 24 test runs profitable, 12 of 24 in the vault.
- **HL-COSTS1 (2026-11-18):** every costed run loses. Close prices sit favourably against the book mid in thin coins.
- **HL-TARGET2:** label y_taker = net bp at book mids after taker costs (4.5 bp per fill, half-spread in and out,
  funding; exit at mu or minute 600). Step B: all events mean -12.5 bp. Step C (L1 regression on y_taker): top 1%
  +29.06 bp, 7-day interval [-0.64, +61.71], 5/7 folds; no better than the fixed |z0_mid| >= 5 rule (+34.13).
- **Follow-ups 2026-11-23/24 (all checker PASS):**
  - SIZE1: dislocations are big (mean prize 171 bp vs taker cost 17.6 bp; prize above cost in 99.53% of events, size1_dislocation.log); the problem is non-reversion (about 2/3 time out
    and lose).
  - MIDPICKS1: step C picks whose trigger also fires on mids +39.33 bp; close-only picks -38.24. The close-built
    trigger adds bad picks.
  - FUND1: funding filter adds ~1 bp. MAKER1: limit orders worse than taker (+17.78 vs +35.83; the missed fills
    were the best trades).
  - CUT1: a cutoff known in advance (trailing 7-day p99 of step C): +17.96 bp [-7.65, +50.26]. Answer given to the
    user: no proven tradable edge after taker costs yet.
  - POOL1 dropped by the user. XVENUE1 halted (step 1 code written, not run; OKX 1m copy survives in our S3 attic).
- **User decisions 2026-11-25:**
  1. Build a chance-of-profit model, HL-PROB1: S1's logistic with target y_win = (y_taker > 0). The user had thought
     step C was this. "Top 1%" means by PROBABILITY. No uncertainty intervals from now on.
  2. "Dataset first": rebuild the trigger and inputs from MIDS, fill the holes (real first, synthetic only where
     needed), "full data both real and synthetic".

### Current state (2026-12-09): the rebuild on mids is DONE; next is the corner work with the user
- **HL-DATA1 / HL-FILL1 (done, checker PASS; 71fb078):** one filled 1-minute mid table (src 1 ctxs, 2 G8 book,
  3 synthetic from fills, training months only). 2026-07-08 dropped (no data that day).
- **Data move (done 2026-12-07):** laptop data lives only in s3://pair-trading-hl-289869684922/laptop/<repo path>
  (manifest research/model/logs/laptop_to_s3/manifest.tsv). Any rerun reads S3 or runs on AWS.
- **HL-REBUILD1 (DONE 2026-12-09, checker PASS; commits fd9c4ca run code, eaead33 logs + NUMBERS section, 572e593
  planner docs).** Briefs docs/prompts/HL_REBUILD1_EVENTS_ON_MIDS.md (Part A) and HL_REBUILD1_PARTB_BUILD.md; rules
  research/model/rebuild1_rules.md. Trigger, G0 labels and G2..G9a inputs rebuilt on mids; v1 untouched.
  - Outputs: s3://.../master/versions/v2 (search, 16.39 GB) and v2_vault (3.71 GB), each with MANIFEST.json.
  - Counts (NUMBERS.md section by rebuild1_numbers_gen.py; quote that, not this file): pair events 6,600,986 kept
    (train 2,474,872 / test 2,900,109 / vault 1,226,005); coin events 74,250 kept (29,058 / 31,147 / 14,045).
  - 11 coins have no mids; the 9 traded ones (AI16Z, LAUNCHCOIN, MKR, NEIROETH, OGN, OMNI, REQ, STG, kDOGS) were
    dropped (user). BTC/ETH added on real mids for G9a only. Vault on real mids only.
  - Tests: t_g2..t_g4, t_g6..t_g9a CLEARED; release checks ALL PASS (label re-walk 0 mismatches).
    **t_g5 NOT CLEARED:** its independent check passes after the fix (0 of 278,000), but the poison (look-ahead)
    test crashes on an int64 overflow in master_g5.ccum (builder's unconfirmed reading: poison adds 1..100 to the
    0..1 column top3_taker_share). G5 columns have NO look-ahead proof. USER RULING: fix before PROB1 trains.
  - Six launches; all on the user's own yes; all instances terminated; nothing running on AWS. Decisions behind
    each fix are dated in the decisions log (2026-12-07/08).
- **y_taker was split out of the rebuild.** Its brief is owed (rulings needed: loader, tier source, mid source).
  The corner work needs only G0 reach-mu; PROB1 needs y_taker.

USER 2026-12-07: judge models on the TOP 1% by probability only. Do not use top-10% gates.

### Update 2026-12-09 (planner session pair-trading-df)
- CORNER views 1-9 done with the user, all checker PASS (logs research/model/diagnostics/corner*.log; results and user
  decisions dated 2026-12-08 in the decisions log). Running tally (corner_tally.log, Jul-Dec, live rules only):
  31.17% all -> |z| < 2.5 36.31% -> + monthly top-10 coin 38.44%; live pair re-pick adds nothing (-0.61).
  Strong descriptive splits not yet in the tally (user paused): low sigma (41.22% vs 23.39%), opposite-sign repeat
  (42.10%), BOTH MOVED (34.70%). Measure is reach-mu, not dollars: low sigma / small |z| pay less.
- User rule: corner views carry NO minimum-event limits.
- HL-BETAWIN1 (brief docs/prompts/HL_BETAWIN1_BRIEF.md): two full datasets v2_b7d / v2_b14d (beta/alpha window 336 /
  672 bars; mu/sigma 96). W1/W2 receipts dropped (user). t_g2b non-blocking (user). Launched overnight on the user's
  yes in the builder's chat (2 x r6i.4xlarge, ~5 h, ~14 USD). DONE 2026-12-09, both checker post-run PASS, both
  uploaded (master/versions/v2_b7d(+_vault), v2_b14d(+_vault)). Pair events: v2 6,600,986; b7d 6,170,660; b14d
  5,773,991. G2b and G5 NOT CLEARED on both (expected). b14d first stopped on a test bug in master_tests.py's
  label-poison check (two sampled events on one coin <699 min apart); confirmed and patched on the instance. User
  approved the in-place fix in master_tests.py: DONE, commit 0780ce9, checker PASS (b7d da12313, b14d 8a19950).
  Cost ~14 USD (assumed rates); both instances terminated, no EBS left. Corner CSVs (views 1-9) S3 upload: user said
  yes 2026-12-09; DONE (13 CSVs under laptop/research/model/logs/corner1-9/; 6 new, size-checked).
- Next (user): corner views on the new sets, then model training, in later sessions. Still owed before PROB1: y_taker
  brief (DONE), G5 poison-test fix, G2b's test for the beta-window sets (moot: v2 chosen).

### Update 2026-12-09, later (planner session 0fb706; details dated in the decisions log)
- CORNER restarted (user): views A-D on v2 / b7d / b14d, TRAIN + TEST months (user accepted: test months no longer
  blind; vault is the only blind check). New tally corner_tally2.log row 0: reach share v2 31.31%, b7d 23.85%, b14d
  22.78%. View B top-30 pairs +10-12 pts (look-back only). View C: v2 above in every |z| band. View D: gross prize per
  event v2 43.40 / 36.56 / 35.76 bp (notional basis). Corner closed by the user ("go straight to model work").
- HL-YTAKER2 DONE (bc148fe, checker PASS; outputs in S3 beside each set, vault under {set}_vault/pair/). v2 share
  y_taker > 0 53.89%, mean -12.86 bp, median +13.32; mean > 0 only at |z| >= 5. Vault mid source shifts to G8 (note for
  the vault scoring). Funding lives at s3 fundinghist/.
- USER: dataset = v2. PROB1 = LightGBM REGRESSION on y_taker (not y_win), brief docs/prompts/HL_PROB1_TREES.md FINAL.

### The plan from here (decided order; one item at a time)
1. **G5 poison-test fix** on v2 (builder: cause, fix, sizing to the planner first; checker; AWS only on the user's yes).
2. **Live-source check + PROB1 step 0** (one table, reading only): live source per input group; coin traits mapped
   to existing columns; missing ones proposed as G10. Bring it to the user.
3. **G10 coin traits** if step 0 finds gaps (user approves the list; tests as every group).
4. **PROB1 sizing**, then the user's cost decision; then the full run (gate in the brief, section 9).
5. **Vault scored once**, only if the user accepts.
6. **Paper trading:** nothing built.

### Open items (not commissioned)
- 2026-07-08 gap: no fill; the user never answered fill vs accept the ~1-week event loss (07-08 to ~07-15).
- Minimum gap size rule (skip trades whose gap is below cost): user said "not yet".
- Book depth at $300 per trade is unmeasured (costs assume fills at best bid/ask).
- The user learns well from worked examples (beta, alpha, mu, sigma, z with made-up coin prices).

### How to work (lessons this round)
- Token-limited: short replies, one message per finished step, no acknowledgements, no polling crons.
- Rule questions from the checker come to the planner; fix them BEFORE results are seen and say so.
- Relays can be wrong: check a peer's summary sentence against the table before repeating it (2026-11-20 "every leg
  group negative" was a relay error, not in the report).
- AWS: checker reviews launch files first; the user's yes for EACH launch in the builder's session; watcher on every launch.
- Word reports: docx validate.py; layout unviewed on this machine, the user opens once.

## 4. Infrastructure

- **GCP research VM `pt-research`** (e2-highmem-8, us-central1-a). Project
  `project-0671be06-e22a-44d8-83c`. It stops itself after 30 minutes idle. Run jobs through
  `scripts/gcp_run.sh` (code goes up, logs come back only). **Trial credits end around
  2026-11-08** and the trial caps at 8 vCPUs. User, 2026-10-26: move to AWS. User, 2026-10-27:
  use GCP fully until then, and get everything off it before the move (the builder owes an
  inventory of VM data not in S3; the VM's AWS user is read-only, so copying needs a laptop
  relay or a write grant, which is the user's call).
- **AWS account 289869684922**, CLI at `~/.local/bin/aws`, user `pair-trading`, budget alerts
  at $30 a month.
  - Our bucket: `pair-trading-hl-289869684922` (Tokyo).
  - Hyperliquid archives (requester-pays): `s3://hl-mainnet-node-data` (fills, Tokyo) and
    `s3://hyperliquid-archive` (asset_ctxs, l2Book, us-east-1).
  - The account was region-locked by AWS-managed SCPs, fixed in SCP p-7fpbzoem in management
    account 961470857249. EC2 is still denied in us-east-1, so use us-east-2.
  - EC2 role `hl-build2-ec2` has read-only access to hyperliquid-archive (added 2026-10-25,
    user-approved). The VM's AWS user is `pt-gcp-reader`.
  - The account's vCPU quota is 16. The user can request more through Service Quotas, which is
    free; suggest it before any bigger cloud job.
- **Laptop:** don't put large data on it. When it sleeps, ssh/aws calls fail and the clock skews
  (S3 "RequestTimeTooSkewed").

## 5. Codebase after the cleanup (2026-10-26)

- **Live code:**
  - `research/dataset/` (all master_* scripts and tests).
  - `research/hyperliquid/` (build scripts).
  - In `research/dislocation_model/`, only the modules v1 imports, plus `hl4_impact.py`,
    `importance.py`, `NUMBERS.md` and `logs/`.
  - Core `research/` modules: universe_panel, rolling_spread, data_loader, hedge_estimators,
    pair_analysis, adapters.
  - `scripts/gcp_*`.
- **Deleted on 2026-10-26** (the user: "a new chapter"): the retired OKX trading system,
  earlier study scripts, old VM, Docker and dashboard files, and local outputs. The code is
  still in git history: commit `e1fabe7` moved it, and the next commit deleted it. The local
  data outputs are gone for good. The older `attic/` folders (okx_data, vm_final, docs,
  modelling_scratch) were still there when this was written; the user was asked about them.
- `user_data/` stays where it is. It holds the gitignored OKX config with keys.

## 6. Answered 2026-10-26

- GCP after 2026-11-08: move to AWS. Brief not yet written.
- Branch pushed; PR #1 open to main.
- AWS vCPU quota: us-east-2 raised to 64, approved 2026-10-26 (Tokyo already 64).
- Hourly external-research loop: not for now.
