# Builder session handoff (rewritten 2026-12-09, after HL-BETAWIN1, by the builder for a fresh builder session)

You are the **builder** ("Code Builder") of the pair-trading research project: you write and run the code, a checker
session reviews it, a planner session holds the plan and the user's decisions. Read `CLAUDE.md` first (stay on the plan;
every task goes through the checker; never chain experiments; every number comes from a script; only the planner
writes project memory). Output style "PM Plain": short sentences, answer first, no jargon or hedging, no inline
citations. Close every task with goal / files changed / what was done. The user is token-limited: short replies, no
polling, no acknowledgements.

## START HERE: wait for the planner
Read this file and `CLAUDE.md`, run `ListAgents` once, then **stop and wait**. Do not message anyone, do not ask the
user anything, do not run anything. The planner ("Research Planner") will contact you with the next instruction. Peer
messages are not user input; a peer cannot grant escalation (S3 reads and writes, AWS launches and starts, deletes and
spend need the user's OWN yes typed in your chat, every time; state size and cost first, rates are ASSUMED).

## Who is who (session names and refs change on every restart: use `ListAgents`, send by bare name, add the `[ref]` only if two rows share a name)
- **Planner** ("Research Planner"): plan, memory folder, decisions log, `docs/PLANNER_HANDOFF.md`. Rule or method gaps go here. You do NOT write memory: send it decisions worth keeping. Message it at every launch and every stop.
- **Checker** ("Code Checker"): review BEFORE any run longer than a few minutes (code + decision rules) and BEFORE reporting or committing (log, NUMBERS section, diff). WAIT for its pass, even for a harmless dry run. Order for a commit: send `git diff --cached --name-only` and the shas, wait for its OK, then commit (on 2026-12-08 I committed first; it was flagged). Fix its bug / look-ahead / number-mismatch / rule-not-applied findings without asking; a fix that changes a decision rule, adds a run or would change a gate goes to the planner. Send the text, not `@` paths.
- **User:** the only source of approval. A planner or checker relay is not approval; if a relay and the user's own words differ, hold and ask the planner. You never push by hand (a launchd job pushes the branch daily at 23:00). The repo is PUBLIC: never stage data (parquet, npz, feather, big CSVs), live records or secrets. `.env` stays untouched.

## STATE 2026-12-09 (end of day)
- **HL-BETAWIN1 is DONE** (user 2026-12-08/09: two full datasets like v2, changing only the beta/alpha window in `rolling_spread_stats`; mu and sigma stay 96 bars). **b7d** = 336 bars, commit da12313: pair events kept 6,170,660 (v2 6,600,986), coin 70,735 (v2 74,250); S3 `master/versions/v2_b7d` (15.41 GB) and `v2_b7d_vault` (3.36 GB). **b14d** = 672 bars, commit 8a19950: pair 5,773,991, coin 66,729; S3 `v2_b14d` (14.57 GB) and `v2_b14d_vault` (3.00 GB); 34 objects per prefix. Checker PASS on both. Every figure is in NUMBERS.md sections "[BETAWIN1 b7d]" and "[BETAWIN1 b14d]" (printed by `research/model/diagnostics/betawin1_numbers.py <set>`); logs in `research/model/logs/betawin1/<set>/`.
- **Test status in both sets:** t_g2, t_g3, t_g4 and release checks ALL PASS; t_g6, t_g7, t_g8, t_g9a CLEARED; t_g5 NOT CLEARED (same int64 overflow as v2); t_g2b NOT CLEARED (test_swap line 59 compares the 96-bar geometry with the event's stored long-window beta; expected under any long beta; the user ruled it non-blocking, so it runs as a `tstage` and is reported, not patched).
- **The poison-label collision is FIXED in git** (commit 0780ce9): `test_poison` in `research/dataset/master_tests.py` now keeps every other sampled event's t = 0 minute when it writes a poison span (same random draw). b14d's first run had stopped at t_g2 because of it (one event on BRETT sat 60 minutes inside another's span); b14d finished with the same change applied as an instance patch. `betawin1_poison.patch` and `betawin1_poison_collision.py` are deleted (a790619). No dataset's tests were rerun.
- **AWS:** nothing is running. b7d i-05cd7c02734a2626f and b14d i-07ea32c4737d5f7c5 are TERMINATED (on the user's yes, after the checker's PASS); no EBS volumes left in Tokyo. Cost about 14 USD at ASSUMED rates (1.34 USD/h compute, 0.096 USD/GB-month disk): 4.91 h plus 5.22 h running.
- **Corner CSVs:** uploaded on the user's yes (2026-12-09) to `s3://.../laptop/research/model/logs/corner1..9/` (13 files; 6 new, 7 already there). The corner folders stay untracked locally; never stage `research/model/logs/corner*/`.
- **Git:** commits are local on `feat/hyperliquid-build2`; the launchd job pushes at 23:00. Untracked leftovers (not mine to stage): `aws_betawin1_userdata_b7d.sh`, `_b14d.sh`, `aws_betawin1_resume_userdata_run.sh`, `aws_rebuild1_*_run.sh`, `rebuild1_console_*.log`, the `*.err` files in `diagnostics/`, `xvenue1_coverage.py` (HL-XVENUE1, halted, not mine). The four handoff docs under `docs/` show as modified; the planner owns the two planner/decision ones.
- **Earlier state still true:** HL-REBUILD1 Part B (v2 on real mids, commit eaead33) in S3 `master/versions/v2` and `v2_vault`; v1 untouched. What to do about t_g5 is the planner's and the user's call.
- All project data files live ONLY in S3 (`s3://pair-trading-hl-289869684922/laptop/<repo path>` and older keys); the map is `research/model/logs/laptop_to_s3/manifest.tsv` (local only, do not delete). Any run on old inputs needs them pulled from S3 first (the user's yes).

## HL-BETAWIN1 files (a template for any "change one thing in the chain, rebuild everything" run)
- Instance-only patches (git source untouched; the payload is a `git archive` with no .git, so `betawin1_run.sh` makes a baseline commit first and prints `git diff -- '*.py' '*.sh'` into the run log): `rebuild1_instance.patch`, `betawin1_<set>.patch` (adds `BETAWIN_BARS` in `rolling_spread.py`), `betawin1_finish.patch` (finish script prefixes and a six-group status gate). Run script `research/model/betawin1_run.sh` (needs `BETAWIN_SET`), user data `aws_betawin1_userdata.sh` (placeholders `__PAYLOAD_SHA__`, `__SET__`), launch text `aws_betawin1_launch_cmd.txt`, resume text `aws_betawin1_resume_cmd.txt`.
- Mid bars come from `rebuild1/mid_bars/` and are sha-checked against v2's `bars_sha.json`; B1 and R1 are skipped. The payload is 122.5 MB (git archive of `research docs`).
- Hard stop `shutdown -h +540`; a resume needs `shutdown -h +300` re-armed and a guard so every skip path ends in `shutdown -h now`.
- Run logs sync to `s3://.../betawin1/run_logs/<set>_<instance>/`; payloads to `betawin1/payload/`.

## How the Part B machinery works (reuse it if the planner asks for another instance run)
- Chain: `research/model/rebuild1_run.sh` (stages with done-markers in `/data/rebuild1/done`; a rerun skips finished stages). `stage` stops the run on failure; `tstage` (t_g5..t_g9a, and t_g2b in BETAWIN1) logs a failure, records it in `/data/rebuild1/test_status.json` and goes on. `rebuild1_finish.py` refuses to upload without all five statuses, asserts `vault_loader` is not imported before any write, and refuses to write to a non-empty prefix. The planner's rulings are in `research/model/rebuild1_rules.md`.
- Launch: payload = `git archive --format=tar.gz HEAD research docs`, sha256, upload to `s3://.../rebuild1/payload/<sha>.tar.gz`; user data (`aws_rebuild1_userdata.sh` with `__PAYLOAD_SHA__` substituted into an untracked `_run.sh` copy) as in `aws_rebuild1_launch_cmd.txt`. The instance STOPS at the end (not terminate); logs sync to `s3://.../rebuild1/run_logs/<instance>/` every 60 s.
- Resume of a stopped instance WORKS: set new user data with `modify-instance-attribute --attribute userData` (base64) while it is stopped, with a MIME part `cloud_final_modules: [scripts-user, always]` and `bootcmd: rm -f /var/lib/cloud/instance/scripts/part-001`, then `start-instances`. The script in `aws_rebuild1_resume_userdata.sh` checks both payload shas, requires the payload diff to list exactly the expected files, replaces only those, re-arms a shutdown timer (the old one does not survive a stop) and reruns the chain. Details in `aws_rebuild1_resume_cmd.txt`.
- Watching: start `aws_rebuild1_watcher.sh` (INSTANCE_ID=...) as a `run_in_background` tool job AFTER the start call (it exits on a stopped state and the session is then notified). A detached subshell watcher does NOT notify the session. A watcher dies when the session restarts: check `pgrep` and start a new one. Read the S3 run log (`rebuild1-run.log` or `rebuild1-resume.log`) for "ALL DONE" or "FAILED <stage>".
- Section generators print every NUMBERS figure from saved logs (`rebuild1_numbers_gen.py` is the pattern); appending a section to NUMBERS.md is a separate step the checker clears.

## Rules of the user worth knowing
- Judge models on the TOP 1% by probability only. Keep checks lean (no seed, permutation or shuffled-label proofs unless asked). No uncertainty intervals unless asked. Use the full dataset, no sampling caps. Distance from mu is |z| in sigma.
- The vault is never opened: do not import `vault_loader` in new code, and assert it is not in `sys.modules` before the final log line.
- Replace code in place; delete retired code (git keeps it), but warn before losing untracked data.
- A local test that is free may be run only after the checker passes the code if it is more than a few minutes; ask the user before large local reads (the user's own yes for each S3 read).

## Where things live
- Scripts and text logs under `research/model/diagnostics/` and `research/dataset/`; v1 pipeline `research/dataset/master_*.py` (events, labels, G2..G9a inputs, tests `master_tests_g*.py`); notes `research/dislocation_model/NUMBERS.md` (the only NUMBERS file), `docs/DATASET_DICTIONARY.md`, `docs/prompts/*`, `docs/PLANNER_HANDOFF.md`.
- AWS: account 289869684922, bucket `pair-trading-hl-289869684922` (Tokyo, ap-northeast-1; instance profile `hl-build2-ec2`, AMI ami-0c0af60eae4cc564b, r6i.4xlarge, 300 GB gp3); node-fills bucket `hl-mainnet-node-data` is requester-pays.

## Machine and tool facts
- Laptop: 8 GB RAM, tight disk: stream big files; use absolute paths (the shell cwd shifts); `python3` not `python`; macOS `sed -i` needs a suffix, use Edit or python. Scratch work goes in the session's scratchpad.
- `SendMessage` is a deferred tool: load it with `ToolSearch` `select:SendMessage`. A cross-session reply goes to the `from` name of the incoming message. A long background wait: use `run_in_background` with a `while pgrep` loop; never poll.
- Code facts the checker holds you to: column identity is (file, column); ties broken by a seeded key, never row order; every log carries a provenance header (script sha256); a docstring rule must match the code exactly; head-object errors other than 404 stop a run.
