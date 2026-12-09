# HL-BETAWIN1: two full datasets with a longer hedge-ratio window (brief, planner, 2026-12-08)

## What the user asked for
User 2026-12-08, after the corner views: "make those 2 extra datasets and save them in AWS". The user chose
"Full datasets" (everything v2 has) and accepted a later start for the 14-day set. AWS approved in the planner's
chat; the standing rule still holds: the user's own yes for EACH launch goes in the builder's chat, and the checker
reviews the launch files first. Corner work and model training on these sets are for a later session.

## The one change
v2 (HL-REBUILD1 on mids) uses ONE 96-bar (2-day) window for everything in `research/rolling_spread.py`
`rolling_spread_stats`: `rolling_beta_alpha(a, b, window)` (symmetric beta = sd(a)/sd(b) signed by the covariance;
alpha = mean(a) - beta x mean(b)), then mu and sigma (ddof=1) of the spread over the same window.

The two new sets change ONLY the window of `rolling_beta_alpha` (beta AND alpha):
- **v2_b7d:** beta/alpha window 336 bars (7 days)
- **v2_b14d:** beta/alpha window 672 bars (14 days)

Unchanged: mu and sigma over 96 bars of the resulting spread; z = (spread - mu) / sigma; the trigger (fresh crossing
of the pair's own previous-96-bar 99th percentile of |z|); NaN-free segments; >= 20 bars after the trigger; mids
(FILL1 rule); the label rule (reach mu within 10 h on mids); every input group G2..G9a and its windows; splits;
dropping 2026-07-08 label paths; the 9 dropped coins; BTC/ETH for G9a; vault on real mids only. With a longer beta
window mu is no longer ~0 by construction; that is expected.

## How the change is made
As in REBUILD1: the git source is NOT edited. An instance-only patch per set (like `research/model/rebuild1_instance.patch`)
changes the beta/alpha window, applied with `git apply` on the instance tree and shown to the checker as a diff.
No flag or parameter is added to the live code.

## Start of history (user accepted)
`rolling_spread_stats` needs (beta window - 1) + 96 bars before mu/sigma exist, and the trigger needs another 96 bars
of |z|. With a longer beta window the first possible event in each NaN-free segment comes later than v2's
(i >= 335). Rule: first trigger at the first bar where every quantity of the rule is finite, and never before v2's
i >= 335. VERIFY against master_events.py and the `nan_w == 0` assert before coding; if the assert would fire,
STOP and report. Print per set: the first trigger index per segment rule, and events lost against v2 by month.

## Checks (user 2026-12-08: no new receipt scripts; "its deadass just a line change")
- NO W1 / W2 scripts. The proof of the change is the one-line patch itself: the checker reviews the diff, and the run
  log prints `git diff` of the instance tree at the start so the log shows exactly what ran.
- REBUILD1's existing checks run unchanged (stamp rule R6/R7, label re-walk, vault discipline, counts, release
  checks). t_g5..t_g9a NON-BLOCKING as in the 2026-12-08 resume ruling; t_g5's poison test is expected to fail on the
  known int64 overflow: report it, do not fix it here.

## Out of scope
y_taker (its own brief, still owed). The G5 poison-test fix. Any corner view or training. Any change to v2.

## Outputs
s3://pair-trading-hl-289869684922/master/versions/v2_b7d, v2_b7d_vault, v2_b14d, v2_b14d_vault; same layout and
MANIFEST.json as v2, incl. events_summary.parquet. The upload refuses to write into a prefix that holds an object.
Search code never opens a vault prefix; nothing about vault outcomes is printed.
Logs and a NUMBERS.md section per set, printed by script: events kept by split and month, events vs v2 by month,
the instance diff, test status, sizes.

## Run
Builder sizes the run from REBUILD1's logs (v1 stages 3.03 h on NPROC 6-8) and proposes: instance type, one instance
running both sets in sequence or two in parallel, expected hours and dollars. Checker reviews the patch, user data,
run script and the sizing before the launch. User's yes per launch in the builder's chat. Watcher on every launch;
report at once when an instance stops. All instances terminated at the end.
