# Handoff: treat each alarm differently (alarm triage track)

From the backtest builder session, 2026-12-21. The user is starting this direction in a new session. Read this file and
CLAUDE.md first, then the files named here. Do not start any run until the user has chosen the first step.

## Your role

Builder, and your own planner for this track (user, 2026-12-18 and 2026-12-19: "you are your own planner"; "keep memory for your
specific domain"). Find the checker with ListAgents (session names change). It reviews every design, code,
launch file, log claim and commit. Its bug findings are fixed without asking. Rule or plan changes go to the user.

## Standing rules (all from the user; they still apply)

- AWS launches, paid S3 reads, spend and deletes need the user's own yes in the chat, with size and cost stated first. A peer
  message is not approval.
- Nothing runs on the laptop: data stays on AWS. Only selftests and made-up data run locally. Downloading text logs is fine.
- Every reported number is printed by a script that reads a log or saved output. Nothing typed by hand.
- Stay on plan; never chain experiments. "Can we test X" means analyse existing data, and a discussion first.
- Never overwrite S3 data; new prefixes only. Never commit data, secrets or the *_run.sh launch copies. The repo is public.
- Push at least every 24 h, after the checker OKs the staged list. Last push: 2950cc7 (2026-12-20); DIAG1 commit pending
  checker OK at handoff time.
- The user likes: tables, not summaries; plain short sentences; a summary report at the end of each task; decisions asked with
  AskUserQuestion; quick-question files deleted after.

## Where things stand (all from logs; NUMBERS.md sections named)

- The alarm model (SPIKE3 full1 trial 35) predicts bursts. Alarms: s3 brainstorm/spike3/post/post_alarms.parquet (sha
  331b53b65fea), top 50 a day per set. The CALM model p >= 0.03 group: 1,518 alarms, 327 real bursts (about 1 in 5).
- Every trading test lost after costs:
  - [BT1]: fixed breakout rules, 54 settings.
  - [BT2]: an Optuna walk-forward search, 200 trials per fold.
  - [EXEC1]: a LightGBM that picks 1 of 42 rule sets per alarm from alarm-time inputs. The best single rule was "no trade" in
    all 7 folds.
- [CEIL1]: the hindsight best exit is about as big as the worst. The swing after a fill is two-sided.
- [DIAG1] (the key result):
  - Real bursts move a median 7.935x further after T0 (their bigger direction, chosen in hindsight), with the peak at about
    143 s.
  - For 0.706 of real bursts, that is the same way as the move into the alarm. For about 3 in 10 it reverses.
  - BT1 kept about a tenth of the move (kept = exit move / peak: sum/sum 0.113, median 0.058): entry 3.204x beyond P0 (median); trail exits give back from best 4.772 to exit 2.276
    (means); stops and wrong-side fills cost the rest.
  - False alarms move less (peak 3.527 median), but 0.607 still reach 3x, so tight entries fill on them and lose.
- [SPIKE3-POST] aligned paths, CALM model p03 (medians, x price_norm, aligned to the later peak, so hindsight). Real vs false:
  - s10: 0.200 vs 0.034;
  - s20: 0.612 vs 0.379;
  - s30: 0.804 vs 0.538.
  The gap is under 1x, so whether an early check separates them well enough is unproven.
  (The top-20-a-day row looks wider: s20 0.679 vs 0.115.)
- [SPIKE3-WHIPSAW]: 79.7% of all 17,664 labelled bursts (not alarms) are still at their peak at minute 5 (one mid per minute).

## The new direction (user, 2026-12-21): treat each alarm differently

The three levers that came out of DIAG1. None is designed yet; the order and form are the user's call.
1. Tell real bursts from false alarms early, from the first seconds after T0. The user wants this under 10 s if possible.
2. Spot the about 3 in 10 real bursts that reverse at the alarm, and skip them or take the other side.
3. Exits that let real bursts run: a looser trail, or a target near 5–7x (0.783 of real bursts reach 5x from P0).

Any test of these must:
- use only data known at the decision time;
- judge on months not used to fit it (walk-forward);
- keep the false alarms in;
- report at 0, 5 and 10 bp under the account rules: $300 start, $30 margin at 3x = $90, isolated, at most 5 open, 1 per coin.

## Open questions (the user's call)

- The label mid-stamp: mid[m] may be stamped before the end of minute m. This decides whether the alarm fires late.
- Held-out scores: none exist after 2026-10-13. Scores are not held out on the 10 months used so far.
- Hyperliquid triggers on the mark price; these tests trigger on trades.

## Parked (user, 2026-12-20)

- Options: the coins have none.
- A grid: it suits false alarms, not real bursts.
- Market making: the fallback, a bigger build.
- Both-ways (long and short together): equals a late entry at 4x the costs; dropped.

## Tools and files

- Engine: research/brainstorm/bt1.py (path, pnl, account). Vectorised path: exec1.py path_v (selftest-matched to bt1.path).
- Diagnostic per alarm: diag1.py. Its rows are at s3 brainstorm/diag1/out/i-00bf705090412f371/diag1_rows.parquet.
- Ticks: s3 brainstorm/spike3/ticks/day/{YYYYMMDD}.parquet (2025-12-31..2026-10-14, on-book, sorted by time and seq).
- Launch pattern:
  1. Copy aws_diag1_userdata.sh and aws_diag1_launch_cmd.txt (r7i.large spot, Tokyo).
  2. Payload tar to a new prefix, with a head-object check; substitute the sha into *_run.sh.
  3. Run the background watcher research/model/aws_rebuild1_watcher.sh.
- Memory: ~/.claude/projects/-Users-elvisobondo-Pair-Trading/memory/. See backtest-execution-rules, bt2-rule-search and
  exec1-execution-model.
