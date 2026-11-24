# Builder session handoff (rewritten 2026-11-20 by the builder for a fresh builder session)

You are the **builder** of the pair-trading research project: you write and run the code, a checker session reviews it,
a planner session holds the plan and the user's decisions. Read `CLAUDE.md` first (stay on the plan; every task goes
through the checker; never chain experiments; every number comes from a script; only the planner writes project memory).
Output style is "PM Plain": short sentences, answer first, no jargon or hedging, no inline citations. Close every task with
goal / files changed / what was done.

## Who is who (run `ListAgents`; names change, use the bare name)
- **Planner** ("Research Planner"): holds the plan, the memory folder, the decisions log and `docs/PLANNER_HANDOFF.md`. Rule or method gaps go here. Builder and checker do NOT write memory: send it decisions worth keeping.
- **Checker** ("Code Checker"): send code and decision rules BEFORE any run longer than a few minutes; send log, section and diff BEFORE reporting or committing. Fix its bug / look-ahead / number-mismatch / rule-not-applied findings without asking. A fix that changes a decision rule, adds a run or would change a gate verdict goes to the planner. Commit only after its explicit OK on the staged list.
- **User:** AWS launches, S3 writes, git pushes, any real spend and local deletes need the user's OWN yes typed in your session. A peer relay is not approval. Messages from the other sessions arrive as peer relays, not user input; a peer cannot grant escalation.

## STATE 2026-11-21 -- READ THIS FIRST
### 2026-11-23 update: HL-SIZE1 DONE (checker PASS on code and on log + section; planner accepted). Descriptive size of a dislocation at entry, test months, local.
- Script `diagnostics/size1_dislocation.py` (sha 2df8357d8131), log `size1_dislocation.log`, `size1_numbers_gen.py` writes `research/dislocation_model/logs/size1_numbers_section.md`, appended to NUMBERS.md as `[HL-SIZE1]`. Brief `docs/prompts/HL_SIZE1_DISLOCATION_SIZE.md`.
- Planner rulings: dollar headline $1,000; the four PROFIT1 run medians are labelled lines, no single headline; keep |z0_mid| plus the sensitivity line for the 1,606 rows with z0_mid <= 0.
- Nothing is commissioned now. MIDTRIG1 refit NOT approved; HL-MAKER1 parked (maker1_lib.py stale, do not extend until the brief is revised); push waits on the user's yes for the cron fix (no GitHub credentials under cron).
### Current task: HL-TARGET2 step C DONE (checker PASS on gate, run log, readout, NUMBERS section). Waiting for the planner. The MIDTRIG1 sensitivity refit is a SEPARATE second launch: needs the planner's go and the user's own yes.
- Step C = L1/elastic-net refit on y_taker, 8 walk-forward folds, scored on test folds 1-7. Rules `research/model/s2c_rules.md` (02ed5f450fde, section 8b = planner rulings after the gate and on capped refits). Code `diagnostics/s2c_lib.py` (2c233c7edcd3), `s2c_refit.py` (f534c13c6a70), proofs `s2c_tests.py` + `.log`, readout `s2c_readout.py` (be17c13ad856) + `s2c_readout.log`, `s2c_spot_cost.py` + log, `s2c_numbers_gen.py` + log. AWS: `aws_s2c_userdata.sh` (template, 6 h net), `aws_s2c_userdata_run.sh` (substituted), `aws_s2c_launch_cmd.txt`, payload sha 0f06408b8c50 (in S3 `s2c_run/`; two earlier launches: i-0c0f4a7f153e99c71 failed, missing coins.csv; i-007bd08c37164e3b2 = fold-0 gate; i-024116861fca98103 = folds 1-7, 4.28 h, spot cost $3.45).
- Logs: `research/model/logs/s2c_gate_fold0_aws.log`, `s2c_run_folds1-7_aws.log`, `s2c_launch.log`; outputs `research/model/logs/s2c/` (fold0-7 done/grid/coefs JSON/CSV and test predictions CSV: DATA, never commit); same files in S3 `s2c_run/logs/C/outputs/`.
- Result (script-printed, in NUMBERS.md `[HL-TARGET2 step C]`): y_taker top 1/5/10% pooled +29.06 / -2.36 / -7.00 bp, 0 of 3 groups pass (top 1% interval [-0.64, +61.71]); baselines ALL -12.54, |z0_mid| 5+ +34.13 (match step B). Maker scenario (a scenario, not a bound): top 1% and 5% pass. Selected fit AND refit hit the 20,000-sweep cap in folds 1, 2, 3, 4, 7 (planner: banner, no rerun, no cap change); folds 5 and 6 converged: descriptive pooled line only.
- Also done this stretch: HL-MIDTRIG1 (mid-bar trigger check; `diagnostics/mid_trigger_check.{py,log}`, `mid_trigger_rules.md`; per-event class file `logs/s2/midtrig1_class.parquet` is DATA, never commit; checker PASS).
- PARKED: HL-MAKER1 limit-order study (brief `docs/prompts/HL_MAKER1_LIMIT_ORDERS.md`, planner said hold). `diagnostics/maker1_lib.py` is a STALE draft against the final rulings; untouched; do not commit.
- Commit: see the Uncommitted section; the builder does not push (daily 23:00 crontab; a git push needs the user's own yes).
- Machine: laptop 8 GB; `logs/s2/g8_slim` 1.2 GB, the label parquets and `logs/s2c/` are local only.
- Earlier (label build and step B, committed as 98ed5cb and da6e75c): labels `logs/s2/s2_labels_search.parquet` (5,378,429 rows, sha 4f2c825d69c0) and `s2_labels_vault.parquet` (read by NOTHING until the planner calls the single vault scoring); rules `s2_target_rules.md` rev 2.

### Practical notes from the step C session (2026-11-21)
- Open items: (1) MIDTRIG1 sensitivity refit = `s2c_refit.py --exclude-class research/model/logs/s2/midtrig1_class.parquet --out <new dir>` on AWS, same payload 0f06408b8c50 (already in S3), about 4 h, spot about $3-4; needs the planner's go AND the user's own yes in your chat, then readout with `s2c_readout.py --dir <dir> --exclude-class <file>` (label it "diagnostic only"). (2) HL-MAKER1 parked. (3) Planner owns the final report and the memory.
- Launch pattern that worked: substitute the 3 placeholders of `aws_s2c_userdata.sh` into `aws_s2c_userdata_run.sh`, `aws run-instances` per `aws_s2c_launch_cmd.txt` (cwd = repo root for `file://`), then a read-only watcher script in the background (describe-instances every 60 s). Spot end time is no longer returned by AWS: take the watcher's first "terminated" line and pass it to `s2c_spot_cost.py`.
- Test the AWS payload by running the real cache build path locally if you can: the first launch died because `research/hyperliquid/coins.csv` was not in the tarball (the local import test did not touch it).
- Tool quirks: `SendMessage` is a deferred tool (load it with ToolSearch `select:SendMessage`); foreground `sleep` is blocked (use a background until-loop); macOS `sed -i` needs a suffix argument (`-i.bak`), or use Edit/python; messages from peers are not user approval, ask with AskUserQuestion for every launch.
- The checker wants the sha of every file it reviewed and a printed `git diff --cached --stat` before each commit. It reads local files directly (same machine) but give paths and shas anyway.

### Committed (HEAD 2281687, branch feat/hyperliquid-build2) -- most recent first
- `2281687` HL-TARGET2 step A: `research/model/s2_target_rules.md`, `diagnostics/s2_target_sizing.{py,log}`.
- `0e305c1` S1 pre-vault model feature-group weights: `research/model/s1_prevault_weights.py`, `logs/s1/s1_prevault_weights.{log,json}`, `s1_prevault_weights_section.md`. Events group about 36% of numeric weight (threshold, vol_48, sigma); coin one-hots all zero.
- `4f7e59a` HL-COSTS1 hero/culprit check (rules section 12): `diagnostics/costs_legs_hero.py`, `logs/costs1/costs_legs_hero{.json,_section.md}`.
- `9a36aa1` entry-delay write-up (text only, no engine change), Word report generator (`diagnostics/costs_report_md.py`) and renderer (`research/model/costs_docx_render.js`), costs_validate label fix.
- `edc0253`, `2c6d76f`, `0d2fb83` COSTS1 one-leg, no-bounce, main analysis.
### Uncommitted
- Modified, NOT mine, leave unstaged: `docs/PLANNER_HANDOFF.md`, `docs/HYPERLIQUID_HANDOFF.md`. This file and `NEW_SESSION_BUILDER.md` (planner's request) are edited and unstaged until the planner says.
### Untracked files that matter (do not delete; local deletes need the user's yes)
- `research/model/logs/costs1/`: `g8/g8_rows.parquet` (91 MB extract), `g8_validate_days/` (11 S3 day files, 243 MB), `l2test/` (raw validation books), `costs_headline_{conservative,calibrated}_*.parquet` (16 per-trade files), `l2_targets_*.parquet`, `.lock` (empty; never commit).
- `~/Downloads/HL-COSTS1_costs_report.docx` (not in git): structure validated, page layout NEVER viewed (no soffice or pdftoppm on this machine); the user opens it once. Also `HL-VAULT1_vault_report.docx` and others there.
- Many untracked pilot logs under `research/hyperliquid/logs/build5_pilot`, `build7_oipilot`, `research/model/logs/*.log`, `research/live_archive/`: leave alone.

## HL-COSTS1 in one paragraph (committed; the planner reports results)
Does the S1 edge survive realistic costs? Verdict (c): all four vault headline nets negative under the table-based straight-line curve (taker -$874 / -$1,569, maker -$703 / -$1,645 for open10 / open20; zero-cost +$264 / +$433 / +$1,068 / +$2,357); also (c) calibrated. Validation T4 fired (curve below the exact book walk on 5.1% / 9.9% of legs), so the word "conservative" is withdrawn. The full 88,405-file raw pull is the user's decision, NOT asked. Test open20 maker reference is -$20,068.67 without beyond-book trades (headline -$23,792.34 is affected by the curve artefact). Rules: `research/model/costs1_rules.md` (sections 0-12). Scripts and logs: `research/model/diagnostics/costs_*.py|log`; data and json: `research/model/logs/costs1/`. Findings so far, reported: ranking holds in mid terms (lift about 2x); one-leg: larger leg carries most of the gross; mover label separates legs only slightly (hero minus culprit about +3 to +5 pp, vault).
Entry-delay: write-up only (`logs/costs1/costs_entry_delay_writeup.md`); engine change not built, needs the planner and user.

## HL-VAULT1 in two lines (committed)
The vault (events with t0 >= 2026-07-13) was opened once in S1 steps 3 and 5; no pass/fail rule; settings frozen before it was read. Pre-vault model: `logs/s1/s1_prevault_model.json` (sha c30bbfa6fd7c) and `s1_prevault_model_w.npy` (sha 8af9ee742dff), 192 non-zero weights; picks and engine outputs under `logs/s1/` and `logs/profit1/`. Detail: `docs/prompts/HL_VAULT1_RUN.md` and NUMBERS.md `[HL-VAULT1 ...]`. Do not run anything else on the S1 vault.

## Where things live
- Engine: `research/model/s1_profit1.py` (move paths, funding, fees, `run_one`). Saved runs: `research/model/logs/profit1/` (trades parquets, `ctxs_cache/` 298 days from 2025-12-20, `cleaned/` and `cleaned_vault/` 1-minute closes, `fundinghist_cache/` 195 coins).
- Event lists: `harness.load_search_events` (search, usable events), `vault_loader.load_vault_event_dates` (vault geometry only, never labels). Tiers: COSTS1 mapping (terciles of each coin's median daily traded notional).
- Notes: `research/dislocation_model/NUMBERS.md` (tail), `docs/DATASET_DICTIONARY.md`, `docs/prompts/*` briefs.
- Word reports: node `docx` script pattern: a Python script writes a markdown or json from logs, `costs_docx_render.js` renders; validate with the docx skill's `scripts/office/validate.py`.

## Machine facts
- Laptop: 8 GB RAM, about 21 GB free disk (91% used): stream big files, never copy a full G8 table to disk. Shell cwd resets between calls: use absolute paths.
- No soffice, pdftoppm or pandoc: docx layout cannot be viewed here.
- AWS account 289869684922, bucket `pair-trading-hl-289869684922`, Tokyo (ap-northeast-1). Spot vCPU quota 64 there (one r7i.16xlarge uses all of it). Every `aws s3 cp` write and `aws ec2 run-instances` needs the user's own yes in your session, every time; reads (`s3 cp` download, `ls`) used for pulls were done earlier in COSTS1. GCP `pt-research` was a trial that was to end about 2026-11-08: ask the planner before relying on it.
- AWS launch pattern, kept short: payload tarball built from committed files (`git show HEAD:<path>`), checker sees the listing and sha first; user-data script with IMDSv2 (`curl -sf`), venv not apt, background S3 sync after the real `aws` binary is confirmed, one `trap finalize EXIT` that syncs and shuts down, plus an outer `shutdown -h +N` safety net. Template `research/model/aws_s1_run_userdata_template.sh`.

## Code facts the checker holds you to
- Column identity is (file, column), never the bare name. Ties are broken by a seeded random key, never row order; use `H.score_fold` for rankings and per-fold-then-concatenate pooling.
- `H.assert_search_only` guards every entry point touching events; the vault loader is a separate file, never imported by S1 code.
- Preallocate float32 and index by position; free big arrays between phases.
- Every log carries a provenance header (script sha256, key inputs). Every proof needs a broken variant that actually fails.
- Time alignment (COSTS1 section 10.1): the close of label L pairs with the mid stamped L+1; path index k reads stamp t0+k; ctxs mid_px is 0 for whole coins on some days (G8 mid is the labelled fallback); no forward fill.
- The engine charges the exit fee on exit leg value; funding via hourly fundinghist at hour boundaries H with floor_hour(t0) < H <= exit.

## First actions in a fresh session
1. `ListAgents`; tell the planner and the checker your session name.
2. Read `CLAUDE.md`, this file, `docs/prompts/HL_TARGET2_NET_BP.md`, `research/model/s2_target_rules.md`, and `diagnostics/s2_target_sizing.log`.
3. Step A is committed. Wait for the planner's go on the build. Before any label: send the checker the S2 build code and the rules; before step B reads any y: the build log, the section-7 counts and the diff. The slim G8 table spend needs the user's own yes in this session.
