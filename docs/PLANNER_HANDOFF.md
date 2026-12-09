# Planner handoff: research partner (updated 2026-12-07, dataset rebuild on mids)

You are the user's research partner and planner. Read this first, then
`docs/HYPERLIQUID_HANDOFF.md` (the master plan and decisions log), `CLAUDE.md`, and the
memory index. This file covers how the role works and where things stand. The master
handoff covers the research history and the reasons behind each decision.

## 1. The role

- **You plan and write briefs. You don't build.** A separate builder session writes and runs
  the code. A checker session reviews it. You only do quick lookups yourself: read a log,
  check a machine, grep the code. Saved in memory as `role-is-prompt-writer`.
- **Sessions** (names change; check `ListAgents`):
  - Planner (this role): "Research Partner" (pair-trading-58; earlier pair-trading-f6).
  - Builder: "Code Builder" (cleared and restarted 2026-10-27; earlier pair-trading-ea / 5c).
  - Code Checker: "Code Checker" (cleared and restarted 2026-10-27; earlier pair-trading-49 / 78). CLAUDE.md is the user's file;
    edit it only when the user asks (they did on 2026-10-27, for the checker name and the
    memory rule).
- **Briefs live in `docs/prompts/`.** The parent brief is `HL_MODEL1_REVERTER_MODEL.md`; the active
  step is `HL_MODEL1_B5_SPEED_MEMORY.md`. Role files: `BUILDER_HANDOFF.md`, `CODE_CHECKER_ROLE.md`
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

## 3. Where things stand (rewritten 2026-12-07, for a fresh planner session)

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

### Current work: the dataset rebuild
- **HL-DATA1 (done, checker PASS; commits e61e238, c078366, 5af57e8):** holes were whole days: 2025-10 21.30%,
  2025-11 35.10%, 2026-07 9.11% (data1_holes.log). Our bucket's older ctxs files fill Oct/Nov to 99.99% real
  (data1_holes_a2.log). Synthetic mid from trades at a 5-minute look-back: 85.28% coverage, median error 4.86 bp,
  p90 18.54 (data1_rebuild_test.log).
- **HL-FILL1 DONE 2026-12-07, checker PASS no findings, commit 71fb078 (local; launchd pushes 23:00).** Laptop run,
  111 files 2.30 GB. Table: 412 day files, 104,904,851 rows (src 1 104,712,397; src 2 184,303; src 3 8,151, all before
  2025-12-21) in research/model/logs/fill1/mids/ (NOT in S3; copying is a separate user yes; the rebuild on AWS needs
  it). Close below 100% on 12 of 46 days (2025-06-08..09-27, min 98.3143%); synthetic on them carries unmeasured
  error. Training-month cells still empty are mostly not fillable (no two-sided fills in 5 min). Raw .lz4 kept in
  research/model/logs/data1/node_fills/. History below.
- **HL-FILL1 history (brief docs/prompts/HL_FILL1_REAL_AND_SYNTHETIC_MIDS.md, with rulings 1-2):**
  - Step 1 done, checker PASS: real mid on 99.73% of in-scope coin-minutes; 412 day tables in
    research/model/logs/fill1/mids/ (data, never committed). 2026-07-08 dropped (user: "drop 8 july").
  - Step 2 (synthetic mids, training months only: 23,045 coin-minutes on 46 days) stopped twice on its receipt:
    the close (last fill of a minute) matched the build2 cache at 98.31-99.62% on 06-08, 07-19, 07-27 and 08-02;
    trades, opens and volume matched 100%. Cause not diagnosed. User chose "Loosen for all days": trades, open and
    volume gated at 100%, close printed only. Raw fills kept locally this time.
  - STALLED 2026-11-27 to 2026-12-07: fill1_build.py was changed for ruling 2 at 15:54 that day and never run.
    2026-12-07: the checker's 2026-11-27 pass is confirmed at shas fill1_build.py 5f4d9fe565c1, data1_rebuild_test.py
    ab0325fa0cc1, data1_holes.py 5476ec812b05 (BUILDER_HANDOFF; planner re-checked the shas; both checker sessions
    agreed). Checker session from 2026-12-07: "Code Checker [6a7d13]" (formerly pair-trading-23). Next: the user's own
    yes in the builder chat (111 files, ~2.30 GB, ~$0.21-0.26; 10 GiB free), run, checker on the log, commit.
  - Uncommitted (builder's, needs checker OK on the staged list): fill1_build.py and .log, the data1_holes.py and
    data1_rebuild_test.py diffs (nan-fix and refactor).
- **Weak spots that remain after FILL1:** minutes filled from ctxs have no top-of-book spread (half-spread falls back
  to the label rule: G8 own minute, else +-1 min, else coin-month median); ~0.07% of minutes have no trade and no
  real mid and stay empty; synthetic minutes on the four close-mismatch days carry an unmeasured extra error.

USER 2026-12-07: judge models on the TOP 1% by probability only; the S1 top-10% gate "was a test only the planner agreed on". Do not use top-10% gates.

### The plan from here (decided order; one item at a time)
1. Finish HL-FILL1 step 2 (on the laptop, user 2026-12-07). Then STOP and report to the user.
   (USER 2026-12-07: no separate data-clean step; no analysis until the rebuild. Laptop disk 10 GiB free before
   FILL1; the rebuild goes to AWS.)
2. REBUILD: brief docs/prompts/HL_REBUILD1_EVENTS_ON_MIDS.md, Part A (inventory and sizing) written 2026-12-07,
   queued after the data move. PART A DONE 2026-12-07, checker PASS (rebuild1_sizing.log): 11 coins with no mids
   (AI16Z, BTC, ETH, LAUNCHCOIN, MKR, NEIROETH, OGN, OMNI, REQ, STG, kDOGS); the 9 traded ones touch 98,512 of
   5,406,502 search pair events (1.8221%) and 635 of 60,029 coin events; BTC/ETH are in no event but G9a reads them
   as benchmarks. Vault sources in our bucket: ctxs and l2 to 2026-10-23, wallets and OI to 2026-10-13; node-fills
   hours need a requester-pays listing (a yes). Largest table ~7.5 GB in memory; recorded v1 time >= 3.03 h (floor);
   flow inputs unsized. User 2026-12-07: drop the 9, add BTC/ETH real mids, vault on mids (real only). PART B brief
   docs/prompts/HL_REBUILD1_PARTB_BUILD.md written and sent; builder on its Flow step 1. y_taker split OUT to its
   own brief (planner owes it; not written) after v2 passes; corner work needs only G0 reach-mu.
   LAUNCHED 2026-12-07 22:37 UTC on the user's yes: i-0a5bfd4d5ed7f7876 r6i.4xlarge Tokyo, commit abc4ec2, 6-8 h,
   $8-11 assumed, hard stop 14 h; stops (not terminates), volume ~$1/day until terminated with the user's yes.
   Outputs master/versions/v2 and v2_vault. 07-08: built with no fill (user told; no answer to fill vs accept yet).
   Launches 1-3 all died on start-up (each on the user's yes): 1 Python 3.10 vs numpy pin; 2 l2 file-count check;
   3 PONS/USELESS have no FILL1 rows (vault-only coins). About $3 total (assumed). Fix 41f5930, checker PASS.
   Launch 4: i-0f298dc661daca8ca, 2026-12-08 03:08 UTC, user's yes; launch-3 instance terminated. No full toy run
   (v1 stages need full inputs); only syntax, patch-apply and selftest checks. Later-stage stops still possible.
   Launch 4 STOPPED 03:34 UTC (~$0.6): mids_ext written (506 days), then load_mid_arrays failed on CASHCAT (first
   mid on 07-11; the check cut off the start of 07-11). Planner asked: check all 197 coins locally in one pass, and
   resume the stopped instance rather than relaunch. Fix 726bd7f (8-coin local run, checker PASS). User chose the
   all-197-coin local run (4.3 GB read to the laptop, ~$0.4). Resume rejected: boot script runs once, no login/SSM;
   saves only the ~4-min pull. 197-coin local run checker PASS (XPL first 2 minutes NaN, harmless).
   LAUNCH 5: i-0fa9df43665feebc4, 2026-12-08 17:02 UTC, user's yes, payload from 726bd7f; launch-4 instance
   terminated; 8.9 GB local test data deleted. Stages after midbars untested on real data.
   Launch 5 STOPPED 17:36 UTC at R1 (alpha 1.41e-9 > flat 1e-9; float noise). User 2026-12-08: size-scaled
   tolerance on every column; alpha bound from its source (commits bc16317, 7e0e7a4, checker PASS).
   LAUNCH 6: i-0aab2114688967c06, 2026-12-08 18:42 UTC, user's yes; launch-5 instance terminated. LAUNCH 6 STOPPED 21:59 UTC at t_g5 (test_indep: 1 of 278,000 comparisons, NEAR leg a row 39961 mins_since_forced_spike, ref NaN vs stored 1090); all build stages + t_g2..t_g4 passed; t_g6..t_g9a, release, finish not run; instance stopped, not deleted. Checker: bug in v1 test master_tests_g5.py (unguarded raw[o-10080:o] empty for legs <7 days after grid start), not master_g5. USER RULINGS 2026-12-08: resume launch-6 instance from t_g5 (package commit fd9c4ca, payload 087cb170652a, checker PASS; RESUME STARTED 22:25 UTC on user yes; ALL DONE 00:22 UTC 2026-12-09, stopped 00:24; t_g5 NOT CLEARED (poison-test int64 overflow, INDEP 0 mismatches), t_g6..t_g9a CLEARED, release ALL PASS, finish uploaded v2 + v2_vault; CHECKER PASS on run + receipts (2 small NUMBERS-section fixes with builder); G5 has no look-ahead proof until poison test fixed (user ruling: fix before PROB1); instance stopped, terminate needs user yes); fix in git (clip slice start at 0), if builder confirms entry < 2025-06-01 14:32 UTC. Part B (the build) briefed after the user answers the coin (206 v1 tickers vs 195
   with mids) and vault (mid table ends 2026-07-11) questions. Old note: trigger, labels (y_taker) and the 2,377 inputs from the filled mid table. Drop events
   whose entry or exit needs 2026-07-08. Biggest step; likely AWS; the builder sizes it first. Surface the weak spots
   above to the user before briefing.
2b. CORNER (user 2026-12-07): NO BRIEF. Worked out together with the user, back and forth on the rebuilt data
   ("a collaborative process of using our data and inspecting it"). Do not pre-write it. Scope: on the rebuilt events, find the pairs (then periods) that revert
   and win after taker costs; output is a filter (trade-these-pairs list); "find everything then start cutting
   down"; trade size $300 for the whole trade. PROB1 then trains on the corner. Held-out rule (user 2026-12-07):
   rolling monthly re-pick from earlier months only, vault untouched. Good pair = reaches mu within 10 h.
   The rebuild must save per-event pair id, entry time and reached-mu flag so this can run straight after.
1c. DATA MOVE DONE 2026-12-07, checker PASS: 3,771 files (22.555 GB) live ONLY in
   s3://pair-trading-hl-289869684922/laptop/<repo path>, verified by size and content hash; laptop copies deleted;
   the 225 flagged files (2 real live trade records among them) and the old .gcp_pull/NUMBERS.md deleted for good
   (user's yes). Laptop 27 GiB free. 96 of 251 tracked scripts name a moved path (more build paths in code), so any
   rerun reads from S3 or runs on AWS.
3. HL-PROB1 TRAIN ONLY (brief written; it points at step C's saved rows and must be re-pointed to the rebuilt
   events before it runs).
4. PROB1 tests (brief not written): a cutoff on probability that can be computed live (user's last choice: trailing
   1-day window), after taker costs, test months only.
5. Vault scored once.
6. Paper trading: nothing is built. Needs a live mid/book feed, a live version of every input the model keeps, the
   model, and a paper ledger. Which inputs can be computed live has not been checked.

### Open items from the 2026-12-07 catch-up (not commissioned)
- Per-pair gap table: gap in percent (size-free) and dollars at the user's trade size. Offered; the user has not said
  go and has not given a trade size. Ask the trade size first; it also decides whether book depth must be measured
  before paper trading (costs assume fills at the best bid/ask).
- Minimum gap size rule (skip trades whose gap is below their cost): the user said "not yet". Real sigma, test months
  (size1_dislocation.log): min 0.07%, median 1.22%, max 38% (log units of the spread); mean |z0| 2.538.
- The user was walked through the trade mechanics with an example (beta, alpha, mu, sigma, z, leg split
  wa = 1/(1+|beta|)). They asked plain questions; keep explaining with worked examples.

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
