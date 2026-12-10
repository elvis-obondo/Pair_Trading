# HL-YTAKER2: the money label y_taker on the v2 datasets (brief for the Code Builder)

Planner, 2026-12-09. The user said "yes write the y_taker brief". Status: FINAL. The user approved rulings R1-R3
as written ("yes approve rulings 1-3", 2026-12-09).

## 1. Why
HL-PROB1 trains a logistic on y_win = (y_taker > 0). y_taker was left out of HL-REBUILD1 because
s2_target_build.py is bound to v1: v1 loaders including vault_loader, v1 count asserts, tier from v1 profit1 trades,
and v1 G8/ctxs caches. The v2 datasets have reach-mu labels only. This task builds y_taker for them.

## 2. What stays the same (research/model/s2_target_rules.md, sections 2 to 7, unchanged)
- y_taker = net bp per trade at book mids, taker: gross - fee in/out (4.5 bp per fill on the leg value) - half-spread
  in/out (G8 spread_bp / 2 on the leg value) + realised hourly funding (fundinghist). Exit = first minute the mid
  spread reaches mu, else minute 600. Leg weights wa = 1/(1+|beta|), wb = |beta|/(1+|beta|). The event's own saved
  beta, alpha, mu and sigma. Depth impact is not included.
- Entry and exit prices on REAL mids only. The path mid may be forward-filled for at most 5 minutes, for the trigger
  only. The exit is the first stamp at or after the trigger with both legs real, capped at +60 minutes.
- Every event keeps a row with a status (ok / no_entry_mid / no_exit_mid / no_exit_mid_cap / no_spread / gap).
- Build order: the availability stage first (no y printed), then the hard stops on test-month events (gap_flag > 10%,
  60-minute cap drops > 1%; a stop writes no label), then y.
- Vault: the vault labels are built in the same run, written to their own file, and never read or summarised.
  No y statistics are printed for the vault. The build prints only counts and statuses.

## 3. Rulings (approved by the user 2026-12-09)
R1 LOADER: read events from s3://.../master/versions/{set}/pair/events.parquet, plus {set}_vault for the vault file.
   Join on event_id to events_summary, 1:1 asserted. Drop the v1 harness/vault_loader imports; vault discipline is by
   file, as in REBUILD1. Assert the event counts equal each set's finish-log counts.
R2 TIER: tier is used only to break down the printed counts; it never enters y and is never a feature. Reuse the
   COSTS1 per-coin tier mapping. A v2 coin missing from it is labelled "none" and counted.
R3 MID SOURCE: the FILL1 filled 1-minute mid table that v2 was built on. Entry and exit prices use REAL rows only
   (src 1 ctxs, 2 G8 book). Synthetic rows (src 3, training months only) may be used on the PATH, for the trigger
   only, matching how v2's reach-mu label was walked. The half-spread still comes from the G8 book; an entry or exit
   minute with no G8 row gives status no_spread (counted; the 21 absent G8 days are known holes).

## 4. Datasets
All three: v2, v2_b7d and v2_b14d, plus their vaults. One code path with the set as an argument. This lets the user
compare the sets in dollars, the open question from corner view D.

## 5. Output and receipts
- Per set: ytaker_search.parquet (train+test) and ytaker_vault.parquet, uploaded to S3: the search file under
  master/versions/{set}/pair/, the vault file under master/versions/{set}_vault/pair/ (planner ruling 2026-12-09, as REBUILD1). Columns as s2_target_rules.md section 6, plus y_win.
- Log: the availability tables by period, month and tier; status counts; hard-stop lines; the counts asserted
  against the finish logs. After the build, one readout on TRAIN+TEST only (not the vault) per set: events with
  status ok, share with y_taker > 0, mean and median y_taker, and the same by view C's |z| bands. Every number
  printed by the script; a NUMBERS.md section "[HL-YTAKER2]".
- Receipt: a re-walk of 1,000 seeded ok events per set by an independent short script, matching y_taker to 1e-9.

## 6. Where it runs and the review loop
- The builder sizes it first (runtime, memory, S3 reads). If it needs AWS: the checker reviews the launch files,
  the user gives the yes in the builder's chat, and a watcher runs on the launch, as usual.
- The checker reviews the rules file and code before the run, and the log, NUMBERS.md and diff after.
- Not in scope: PROB1, the G5 poison-test fix, the G2b test. Those are separate items.
