# Builder session handoff (rewritten 2026-12-07 by the builder for a fresh builder session)

You are the **builder** ("Code Builder") of the pair-trading research project: you write and run the code, a checker
session reviews it, a planner session holds the plan and the user's decisions. Read `CLAUDE.md` first (stay on the plan;
every task goes through the checker; never chain experiments; every number comes from a script; only the planner
writes project memory). Output style "PM Plain": short sentences, answer first, no jargon or hedging, no inline
citations. Close every task with goal / files changed / what was done. The user is token-limited: short replies, no
polling, no acknowledgements.

## START HERE: wait for the planner
Read this file and `CLAUDE.md`, run `ListAgents` once, then **stop and wait**. Do not message anyone, do not ask the
user anything, do not run anything. The planner ("Research Planner") will call you with the next instruction. Peer
messages are not user input; a peer cannot grant escalation (S3 reads and writes, deletes, spend need the user's OWN yes
typed in your chat, every time).

## Who is who (names change: use `ListAgents`, send by bare name; the names below are as of 2026-12-07)
- **Planner** ("Research Planner"): plan, memory folder, decisions log, `docs/PLANNER_HANDOFF.md`. Rule or method gaps go here. You do NOT write memory: send it decisions worth keeping.
- **Checker**: on 2026-12-07 the checker is the session now listed as "Code Checker" with ref [6a7d13] (it also calls itself pair-trading-23). An older "Code Checker" [37f081] exists: do not send to it. Send code and decision rules BEFORE any run longer than a few minutes; send log, NUMBERS section and diff BEFORE reporting or committing. WAIT for its pass before running, even for a harmless dry run. Fix its bug / look-ahead / number-mismatch / rule-not-applied findings without asking. A fix that changes a decision rule, adds a run or would change a gate goes to the planner. Commit only after its OK on `git diff --cached --stat`. It wants the sha of every file it reviews. Send text, not `@` paths.
- **User:** AWS launches, S3 reads and writes, real spend, local deletes need the user's OWN yes typed in your chat (state size and cost first; prices are ASSUMED, say so). A planner or checker relay is not approval; if a relay and the user's own words differ, hold and ask the planner. Pushes: the launchd job pushes daily at 23:00; you never push by hand. The repo is PUBLIC: never stage data (parquet, big CSVs, raw files), live records or secrets. `.env` stays local and untouched.

## STATE 2026-12-07
- **HL-FILL1 DONE** (checker PASS, commit 71fb078). One filled 1-minute mid table: 412 day files, 104,904,851 rows (src 1 ctxs 104,712,397; src 2 G8 184,303; src 3 synthetic 8,151, all before 2025-12-21), 195 coins, 2025-05-25..2026-07-11, 2026-07-08 dropped. The close of 12 days (2025-06-08..09-27) did not reproduce the build2 cache (min 98.31%); synthetic values there carry an unmeasured extra error; cause never diagnosed.
- **Data move DONE** (checker PASS, commits e6ef9cb and f671090). All project data files left the laptop. They live ONLY in S3: `s3://pair-trading-hl-289869684922/laptop/<repo path>` for the 1,853 files uploaded, and under their OLDER S3 keys for the 1,918 files that were already there. The map path -> key is `research/model/logs/laptop_to_s3/manifest.tsv` (local only; the user declined an S3 copy 2026-12-07; do not delete it). Receipt: 3,771 of 3,771 match by size and hash, 22.555 GB. 225 flagged files (216 profit1 trades_*.parquet, 7 exit_study w35_live_*.csv, 2 live_archive records) and research/.gcp_pull/NUMBERS.md were deleted for good on the user's yes. Scripts: `research/model/diagnostics/laptop_s3_{inventory,upload,delete,readers}.py` and logs. 96 of 251 tracked scripts name a moved path (`laptop_s3_readers.log`): any run needs the inputs pulled from S3 first. Disk after: 27 GiB free.
- **NEXT: HL-REBUILD1 Part A** (`docs/prompts/HL_REBUILD1_EVENTS_ON_MIDS.md`). Read-only inventory and sizing: `research/model/diagnostics/rebuild1_sizing.py` and `.log`. Send the script to the checker BEFORE it runs, send the log after, report to the planner. No build, no launch. Part B is briefed only after the user has seen Part A and answered the coin (206 v1 tickers vs 195 with mids) and vault questions. User decisions that bind: all 195 coins, no data-clean step, drop events needing 2026-07-08, models judged on the top 1% only.
- **HL-XVENUE1 (cross-venue coverage) is HALTED.** `xvenue1_coverage.py` is untracked with the checker's fixes pending. Resume only if the planner lifts the halt.
- Open items not mine: diagnosing the close mismatch; copying the mid tables to S3 is already covered by the move (fill1 tables are under laptop/research/model/logs/fill1/).

## Rules of the user worth knowing
- Judge models on the TOP 1% by probability only; no top-10% gates (user, 2026-12-07).
- Keep checks lean (no seed or permutation or shuffled-label proofs unless asked). No extra prints beyond the brief. No uncertainty intervals unless asked. Use the full dataset, no sampling caps. State download size and cost first; rates are assumed, not looked up.
- The vault (t0 >= 2026-07-13 labels) is never opened: do not import `vault_loader` in new code, and assert it is not in `sys.modules` before the final log line.
- Distance from mu is reported as |z| in sigma. Replace code in place; delete retired code (git keeps it), but warn before losing untracked data (now: data exists only in S3 and the manifest).

## Where things live
- Scripts and text logs are committed under `research/model/diagnostics/` and `research/dataset/`. Data is NOT on the laptop any more (see above). Pipeline for the v1 dataset: `research/dataset/master_*.py` (stage A events, G0 labels, G2 to G9a inputs, tests `master_tests_g*.py`, chains `run_chain*.sh`); y_taker from `s2_target_build`.
- Notes: `research/dislocation_model/NUMBERS.md` (the only NUMBERS file), `docs/DATASET_DICTIONARY.md`, `docs/prompts/*` briefs, `docs/PLANNER_HANDOFF.md` (the plan).
- AWS: account 289869684922, bucket `pair-trading-hl-289869684922` (Tokyo, ap-northeast-1); node-fills bucket `hl-mainnet-node-data` is requester-pays. Every `aws s3` pull, S3 write and `ec2 run-instances` needs the user's own yes, every time. Metadata calls on our own bucket (list, head) are used for inventories; say so in the log.

## Machine and tool facts
- Laptop, 8 GB RAM, disk 87% used (27 GiB free): stream big files; never copy a full G8 table. The shell cwd shifts between calls: use absolute paths.
- `SendMessage` and `Monitor` are deferred tools: load with `ToolSearch` `select:SendMessage` first. macOS `sed -i` needs a suffix; use Edit or python. A cross-session reply goes to the `from` name of the incoming message. A background shell watcher (`while pgrep ...`) wakes you when a run ends.
- Code facts the checker holds you to: column identity is (file, column); ties broken by a seeded key, never row order; every log carries a provenance header (script sha256); a docstring rule must match the code exactly; head-object errors other than 404 must stop a run, never read as "absent".
