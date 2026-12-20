"""Print NUMBERS.md [SPIKE3-POST] from the SPIKE3-POST run logs (every figure is read from the logs; nothing typed).

    python -I research/brainstorm/spike3_numbers_post.py <post_log> <run_log> <where_log> <where_run_log>
    <coin_log> <coin_run_log> <score_log> <score_run_log> <ticks_log> <ticks_run_log> <talarms_log> <talarms_run_log>
    (research/brainstorm/logs/spike3/post/spike3_post.log, spike3post.log, where/spike3_post_where.log, where/spike3post.log,
     coin/spike3_post_coin.log, coin/spike3post.log, score/spike3_post_score.log, score/spike3post.log,
     ../ticks/spike3_ticks.log, ../ticks/spike3ticks.log, ../ticks/alarms/spike3_ticks_alarms.log, ../ticks/alarms/spike3ticks.log)

<post_log> = spike3_post.py's own log; <run_log> = the machine's wrapper log (sha lines, exit). Brief: docs/prompts/SPIKE3_POST.md.
Shows the calm top-20-a-day view (the search's own score setting) in full and the other settings where the brief asks; every table of the run
is in the log and in s3://pair-trading-hl-289869684922/brainstorm/spike3/post/post_<table>.csv.
"""
import io, sys
import pandas as pd

PL, RL, WL, WRL, CL, CRL, SCL, SCRL, TPL, TPRL, TAL, TARL = sys.argv[1:13]   # + follow-ups (user 2026-12-19): where/, coin/, score/,
#   ticks pull and ticks alarms logs (each: own log, wrapper)
L = open(PL).read().splitlines()
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 40)


def block(prefix):
    """the lines after the [SP3P] line starting with prefix, up to the next [SP3P] line."""
    i = next(k for k, s in enumerate(L) if s.startswith("[SP3P] " + prefix))
    j = next((k for k in range(i + 1, len(L)) if L[k].startswith("[SP3P]")), len(L))
    return L[i], L[i + 1:j]


def table(prefix):
    h, b = block(prefix)
    return h, pd.read_csv(io.StringIO("\n".join(b)), sep=r"\s+")


def line(prefix):
    return next(s for s in L if s.startswith("[SP3P] " + prefix))


out = print
out("## [SPIKE3-POST] what the SPIKE3 winner's alarms look like (full1 trial 35, its 10 scored months)\n")
out("NOT HELD OUT: the winner was chosen on these same 10 months (2026-01 .. 2026-10-13). The new-data backtest (backtest planner) is the first held-out test.")
out("Brief: docs/prompts/SPIKE3_POST.md (+ items 7-9 added by the user 2026-12-19: price path, small-level crossings, warning before the move).")
out("Code: research/brainstorm/spike3_post.py, aws_spike3post_userdata.sh, aws_spike3post_launch_cmd.txt. Logs: research/brainstorm/logs/spike3/post/.")
out("Printed by research/brainstorm/spike3_numbers_post.py from spike3_post.log and spike3post.log. Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike3/post/.")
out("Moves are on minute mid prices (no spread, no fees). x = multiples of the coin's price norm (the label's normal biggest 5-minute move). "
    "aln = move in the direction of the biggest 1..5-minute move (builder's reading of 'whether it holds'; the plain signed move is in the log).\n")
out("```")
out("RUN")
for s in open(RL).read().splitlines():
    if s.startswith("[POST-T] payload sha256") or s.startswith("[POST-T] sha256") or s.startswith("[POST-T] run exit") or s.startswith("[POST-T] instance id"):
        out(s)
for p in ("winner rows", "rows with a blank", "R1 PASS", "R2 PASS", "R0 PASS", "R3 PASS", "alarm table", "done;"):
    out(line(p))

h, T = table("1. POOLED")
out("\n1. " + h.split("1. ", 1)[1]); out(T.to_string(index=False))
h, T = table("1. HIT SHARE AND SCORE BY MONTH")
out("\n1. BY MONTH, N = 20 a day (hit_share / score):")
T = T[T.N == 20]
out(T.pivot_table(index="month", columns=["set", "who"], values=["hit_share", "score"]).round(4).to_string())

h, T = table("2. WARNING")
out("\n2. " + h.split("2. ", 1)[1]); out(T.to_string(index=False))

h, T = table("3. MOVE AFTER")
out("\n3. MOVE AFTER THE ALARM vs ordinary rows (every scored row of the set), N = 20 a day; median [q1, q3]:")
T = T[T.N.isin([0, 20]) & T.figure.isin(["big5_pct", "big5_x", "big15_pct", "big15_x", "big30_pct", "big30_x", "aln5_pct", "aln15_pct", "aln30_pct"])]
T["v"] = T.apply(lambda r: f"{r['median']:.3f} [{r.q1:.3f}, {r.q3:.3f}]", axis=1)
out(T.pivot_table(index="figure", columns=["set", "who"], values="v", aggfunc="first").to_string())

h, T = table("4. PER COIN")
out("\n4. PER COIN, CALM top 20 a day, model (baseline in the log):")
out(T[T.who == "model"].drop(columns="who").to_string(index=False))

out("\n5. FALSE ALARMS (y = 0 among alarms), how close they came (bands of ratio_big and ratio_trade, x normal; '>=7.5' = that test passed):")
for s in L:
    if s.startswith("[SP3P]   ") and "false alarms" in s:
        out(s.replace("[SP3P]   ", ""))
for key in ("CALM model N=20", "CALM baseline N=20"):
    i = next(k for k, s in enumerate(L) if s.startswith("[SP3P]   " + key + ":"))
    out(f"{key}: count, ratio_big band (rows) x ratio_trade band (columns)")
    out("\n".join(L[i + 1:i + 8]))

h, T = table("6. OCTOBER vs")
out("\n6. OCTOBER vs THE OTHER 9 MONTHS, CALM top 20 a day (row counts are label rows; bursts = y = 1 label rows per day with rows):")
c = ["period", "days_with_rows", "days_with_calm_rows", "rows_per_day", "calm_rows_per_day", "calm_bursts_per_day", "all_bursts_per_day", "scored_days",
     "alarms", "hits", "hit_share", "coins_alarmed"]
mo = T[(T.set == "CALM") & (T.who == "model") & (T.N == 20)][c].set_index("period")
bs = T[(T.set == "CALM") & (T.who == "baseline") & (T.N == 20)].set_index("period")[["hits", "hit_share"]].add_prefix("baseline_")
out(mo.join(bs).round(4).to_string())
h, b = block("6. ALARM COUNT BY COIN AND MONTH, CALM top 20 a day, model")
T = pd.read_csv(io.StringIO("\n".join([b[0].replace("month", "coin", 1)] + b[2:])), sep=r"\s+")    # crosstab print: header 'month ...', then 'coin'
out("\n6. ALARM COUNT BY COIN AND MONTH, CALM top 20 a day, model:"); out(T.to_string(index=False))
h, T = table("6. OCTOBER DAY BY DAY")
out("\n6. " + h.split("6. ", 1)[1]); out(T.to_string(index=False))

h, T = table("7. PRICE PATH")
out("\n7. PRICE PATH AFTER THE ALARM, CALM top 20 a day, hits and false alarms apart; median [q1, q3] (alnK_x: x normal at minute K in the direction "
    "of the biggest 1..5 move; up5/dn5: biggest rise/fall in 1..5, %; keep5: share of the biggest 1..5 move still held at minute 5):")
T = T[(T.set == "CALM") & (T.N == 20)]
T["v"] = T.apply(lambda r: f"{r['median']:.3f} [{r.q1:.3f}, {r.q3:.3f}]", axis=1)
fig = ["aln1_x", "aln2_x", "aln3_x", "aln4_x", "aln5_x", "big5_pct", "big5_x", "up5_pct", "dn5_pct", "keep5", "aln15_pct", "aln30_pct"]
out(T[T.figure.isin(fig)].pivot_table(index="figure", columns=["who", "outcome"], values="v", aggfunc="first").reindex(fig).to_string())
out("n: " + ", ".join(f"{w} {o} {int(T[(T.who == w) & (T.outcome == o)].n.max())}" for w in ("model", "baseline") for o in ("hit", "false")))

h, T = table("8. CROSSING")
out("\n8. CROSSING SMALLER LEVELS within minutes 1..5, CALM top 20 a day (share of alarms whose |move| reaches X x normal):")
out(T[(T.set == "CALM") & (T.N == 20)].drop(columns=["set", "N"]).round(4).to_string(index=False))
out("ALL rows, top 20 a day:")
out(T[(T.set == "ALL") & (T.N == 20)].drop(columns=["set", "N"]).round(4).to_string(index=False))

h, T = table("9. WARNING BEFORE")
out("\n9. WARNING BEFORE THE PRICE MOVES, CALM, N = 20 (preK: |move| already made in the K minutes before the alarm; doneK: share of the hit's biggest "
    "1..5 move reached by minute K); median [q1, q3]:")
T = T[(T.set == "CALM") & T.N.isin([0, 20])]
T["v"] = T.apply(lambda r: f"{r['median']:.3f} [{r.q1:.3f}, {r.q3:.3f}]", axis=1)
out(T.pivot_table(index="figure", columns=["who", "outcome"], values="v", aggfunc="first").fillna("-").to_string())

W = open(WL).read().splitlines()
out("\nFOLLOW-UP (user 2026-12-19): where the hit alarms fall inside the burst, and how near the false alarms were to a burst in time.")
out("Code: research/brainstorm/spike3_post_where.py (reads post_alarms.parquet and the labels only). Burst run = consecutive y = 1 minutes; "
    "offset 0 = the run's first minute (the earliest warning the label allows). CALM hits cannot have offset >= 5 (calm excludes y = 1 at m-5 "
    "and earlier), so off5plus = 0 there by construction. A false alarm with a y = 1 minute 1-5 before it (for CALM really 1-4: "
    "calm excludes y = 1 at m-364..m-5, spike3_labels.py, so CALM last_6-30 and last_31-360 are 0 by construction): the 7.5x move measured from "
    "a minute 1-4 before the alarm was at least partly made by the alarm minute (measured from the alarm minute it falls short of 7.5x). "
    "A 5-minute run is five forward windows before one jump, so offset 4 = the last minute before the jump, offset 0 = five minutes ahead of it.")
for s_ in open(WRL).read().splitlines():
    if s_.startswith("[POST-T] payload sha256") or s_.startswith("[POST-T] sha256") or s_.startswith("[POST-T] job where"):
        out(s_)
out("\n".join(x for x in W if x.strip()))
i = next(k for k, x in enumerate(W) if x.startswith("[SP3W] FALSE ALARMS"))
j = next(k for k in range(i + 1, len(W)) if W[k].startswith("[SP3W]"))
F = pd.read_csv(io.StringIO("\n".join(W[i + 1:j])), sep=r"\s+")
F["share_none_360"] = F.next_none_360 / F["false"]; F["share_late_last_1-5"] = F["last_1-5"] / F["false"]
out("FALSE ALARMS, shares computed here from the table above (next_none_360 / false; last_1-5 / false):")
out(F[["set", "who", "N", "false", "share_next_1-5", "share_none_360", "share_late_last_1-5"]].round(4).to_string(index=False))
out("```")

out("\nFOLLOW-UP 2 (user 2026-12-19): per coin, the biggest move EITHER WAY from the alarm price within 5 / 15 / 30 minutes, hits and false alarms apart.")
out("Code: research/brainstorm/spike3_post_coin.py (reads post_alarms.parquet only). big5/15/30_pct = biggest |move| from the alarm price over "
    "minutes 1..5 / 1..15 / 1..30, percent (either direction, not a peak in a chosen direction); big5_x = the 1..5 figure in multiples of the "
    "coin's price norm; keep5 = share of the 1..5 peak still held at minute 5. Means are pulled up by a few large moves: read each beside its "
    "median. Per coin at 20 a day; ALL_N5/20/50 = all coins at 5 / 20 / 50 a day. Mid prices: no spread, no fees. Every table of the log:")
out("```")
for s_ in open(CRL).read().splitlines():
    if s_.startswith("[POST-T] payload sha256") or s_.startswith("[POST-T] sha256") or s_.startswith("[POST-T] job coin"):
        out(s_)
out("\n".join(x for x in open(CL).read().splitlines() if x.strip()))
out("```")

out("\nFOLLOW-UP 3 (user 2026-12-19): the model's score p for hits vs false alarms, score bands, and a live-style cutoff (no daily ranking).")
out("Code: research/brainstorm/spike3_post_score.py (reads the winner parquet and post_alarms.parquet only). p is a ranking score, not a "
    "calibrated probability. LIMIT (checker): each month's p comes from a different walk-forward refit (114..621 trees), so the cutoff taken "
    "from month M-1's scores is applied to another model's scale; a live system scoring with ONE model would not have this source of swing. "
    "The pooled separation (A) and the band edges (B) also mix ten models' scales. Band edges are in-sample (descriptive). The cutoff is set to "
    "K x days of raw rows above it in M-1, before the 5-minute same-coin gap, so alarms per day come out below K (user kept this rule). "
    "Every table of the log:")
out("```")
for s_ in open(SCRL).read().splitlines():
    if s_.startswith("[POST-T] payload sha256") or s_.startswith("[POST-T] sha256") or s_.startswith("[POST-T] job score"):
        out(s_)
out("\n".join(x for x in open(SCL).read().splitlines() if x.strip()))
out("```")

import re
out("\nFOLLOW-UP 4 (user 2026-12-19): trade by trade from the alarm to the peak, every distinct alarm (hits and false alarms).")
out("Step 1, the pull: research/brainstorm/spike3_ticks.py reads every hourly by-block fill file of 2025-12-31 .. 2026-10-14 (requester-pays "
    "node archive) and keeps the one-taker-side trades on the 26 coins; receipt per day: the on-book trades rebuild build2 d3 minute bars exactly. "
    "Output s3://pair-trading-hl-289869684922/brainstorm/spike3/ticks/day/ (no wallets in any log).")
rows = [re.search(r"\[SP3T\] (\d{8}):.*trades ([\d,]+) \(on book ([\d,]+)\).*receipt (PASS|FAIL)", x) for x in open(TPL).read().splitlines()]
rows = [r for r in rows if r]
tr = [int(r.group(2).replace(",", "")) for r in rows]; ob = [int(r.group(3).replace(",", "")) for r in rows]; off = [a - b for a, b in zip(tr, ob)]
out("```")
for s_ in open(TPRL).read().splitlines():
    if s_.startswith("[TICKS-T] payload sha256") or s_.startswith("[TICKS-T] sha256") or s_.startswith("[TICKS-T] days "):
        out(s_)
out(f"days {len(rows)}; distinct days {len({r.group(1) for r in rows})}; receipt PASS {sum(r.group(4) == 'PASS' for r in rows)}; "
    f"trades {sum(tr):,}; on book {sum(ob):,}; off-book trades {sum(off):,} on {sum(o > 0 for o in off)} days (most on one day: {max(off):,})")
out("```")
out("Step 2, the measures: research/brainstorm/spike3_ticks_alarms.py. T0 = the end of the alarm minute; p0 = the last ON-BOOK trade at or "
    "before T0. Moves use trade prices, which bounce between bid and ask, so peak5 here is not the mid-based big5 of the tables above. "
    "dir = the side of the biggest move in 300 s; the path is aligned to it (same convention as aln), so for small false-alarm moves dir is "
    "noise. An order = trades with the same taker and ms time, a proxy for one taker order. p03 = the model's alarms in the saved top-50-a-day "
    "list with score p >= 0.03: one fixed threshold applied across ten monthly refits whose p scales differ, and taken from inside the top-50 "
    "list, so it is not the live cutoff rule; the ALL p03 group is cut short by the list (days with all 50 at p >= 0.03 are counted in the "
    "log for CALM; ALL is cut on many days). No spread or fees. Every table of the log:")
out("```")
for s_ in open(TARL).read().splitlines():
    if s_.startswith("[TICKS-T] payload sha256") or s_.startswith("[TICKS-T] sha256") or s_.startswith("[TICKS-T] job alarms"):
        out(s_)
out("\n".join(x for x in open(TAL).read().splitlines() if x.strip() and not x.startswith("[SP3TA] day ") and not x.startswith("\t")))
out("```")
