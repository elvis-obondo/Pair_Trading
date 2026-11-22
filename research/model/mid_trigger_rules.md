# HL-MIDTRIG1: would the event trigger fire on the same events if it were computed on MID bars instead of last-trade closes?

Print-only, local, no AWS, no label, no model. Planner's task of 2026-11-20 (user: "cheap local run"). Rules file written BEFORE the script runs; the checker reviews it with the script.

## 1. Question and what is NOT done
- One question: on the search period, how many of the saved trigger events does the SAME trigger rule also find when its input bars are mids?
- Nothing else runs. No label, no y, no model, no rebuild. A rebuild on mids needs the user's go.
- No vault label or vault day file is read, and no vault event is used; events.parquet rows with bar >= the cut are filtered at read (parquet may load those row groups before the filter); the gap day (2026-07-12) is not read. The search period is t0 < 2026-07-12 00:00 UTC (harness SEARCH_END).

## 2. The trigger rule is imported, not copied
- `research/dataset/master_events.py`: `pair_events(k)` is called UNCHANGED (96-bar symmetric geometry, 336-bar fit, adaptive 99th-percentile threshold on the pair's own previous 96 bars, fresh crossing, NaN-free segments, i >= 335, at least 20 bars after the trigger inside the segment, the saved pair list `pairs`).
- Only the module-level input arrays it reads are replaced: `V` (log price panel), `ok`, `first`, `last` (derived from V exactly as the module derives them) and `MST` (not used by the rule; filled with NaN). No other line of it is touched.
- Vault-period close panel loaded by the import and discarded unused: importing the module loads the FULL close panel (module level, to 2026-10-13). Everything from the cut bar onward is dropped at once (`M.V = M.ok = M.panel = M.idx = None` after slicing), before any use.
- `BACK = M.SEG_MIN - M.HORIZONS - 1` and `FWD = M.HORIZONS` are READ from the module, not typed. The module's own log says "shortest usable segment 356 bars", so BACK = 335 and FWD = 20 (SEG_MIN = max(FIT_BARS - 1, MINB - 1 + THR_BARS) + HORIZONS + 1 = 356). BACK is FIT_BARS - 1 (the 336-bar fit window; a trigger needs c >= 335 inside its own segment and 20 bars after it). The log prints the values. The assert in section 4 (no mid trigger earlier than b_first + BACK) checks them empirically.

## 3. The mid bars
- Panel: the 30-minute bar labels of `universe_panel` (24,305 bars, 206 tickers, naive UTC). Bar T closes at T + 30 min = the event's t0.
- Mid bar for coin c at label T = the log of the LAST REAL MID at or before the stamp S = T + 30 min, at most `L.FILL_MAX` (= 5, `s2_target_lib.FILL_MAX`, the label build's limit; one constant, not typed) minutes old: minute m <= S with S - m in 0..5, freshest wins, BACKWARD only (planner ruling 2026-11-20). Older than 5 minutes or none = missing (NaN). No mid stamped after S is ever read.
- Source of the real mid per minute, as `s2_target_build.load_matrices`: ctxs cache `mid_px` primary (off-minute rows dropped), G8 slim table `mid` as fallback where ctxs has none (G8 rows with mid > 0, crossed rows included, as the build). Days 2025-06-01 .. 2026-07-11 only, stamps before the cut only. The loader is rewritten here (not imported) because the build's loader reads the whole axis, vault days included; the merge rules are the same and receipt R2 proves it.
- The share of bar-closes filled from an earlier minute (age 1..5) and the share still missing are printed per month and per source (ctxs / G8), BEFORE the mid run starts.
- Cut: only bars with T + 30 min < 2026-07-12 00:00 UTC are used (`nbar_cut` bars). The same cut is applied to the close panel in the receipt.
- The 2025-05-25 .. 2025-05-31 bars have no mid (the build's axis starts 2025-06-01). The first mid trigger is possible 335 bars after the first bar with mids.

## 4. The comparison
- Saved events = rows of `research/datasets/master/work/pair/events.parquet` with bar_index < nbar_cut (filtered at read; columns pair_index, bar_index, z, entry_time, ticker_a, ticker_b). This is every trigger of the full population (includes label_gap rows the harness drops; the harness search set is a subset).
- Comparison window = bars from `b_first + BACK` to `nbar_cut - 21` (both inclusive), where `b_first` is the first bar index where any mid exists and BACK is section 2's. Saved events before the window cannot have a long enough mid segment; saved events after it fall inside the final 20 bars, where the cut removes the "20 bars after the trigger" room. Their counts are printed and they are left out of every share.
- Assert: no mid-bar trigger has a bar below `b_first + BACK`; the first mid trigger bar that does exist is printed.
- Key = (pair_index, bar_index). The mid run's events are the rows `pair_events` returns for the mid panel.
- Classes, per group:
  - saved events: MATCHED (same pair, same bar); NEAR (not matched; a mid event of the same pair, not matched, exists at the bar +-1); CLOSE-ONLY (neither). CLOSE-ONLY is split by whether bars [i - BACK, i + FWD] of both legs have all mids present AFTER the fill ("mids present: the trigger differs") or any is still missing ("mid hole in the window"); a bar is a hole only when the fill failed.
  - mid events: MATCHED; NEAR (a not-matched saved event of the same pair at +-1); MID-ONLY (neither).
  - NEAR is counted from each side separately; no one-to-one assignment is made.
- Shares: of saved events (matched, near, close-only) and of mid events (matched, near, mid-only).
- Groups: all; by month of t0; by liquidity tier (the costs1 tier mapping for the test period, `costs_nobounce.build_tiers`, pair tier = the less liquid leg; labelled NOT point-in-time; coins with no tier = "no tier"); test months (harness TEST_BLOCK_STARTS[1] <= t0 < GAP_DAY) vs other search months.
- Matched events: distribution of |z_mid| / |z_close| at the trigger bar (quantiles 0/1/5/25/50/75/95/99/100, and the share within +-5% and +-10% of 1), overall and for test vs other months.
- Missing mids: per month, the share of bar-closes filled (age 1..5), by source, and the (coin, bar) cells with a finite close but still no mid; the pair-bars (both legs have a close) that lose the pair because one leg has no mid, per month; the coins with no mid at all; the days with no G8 slim file inside the range (the known 21 absent days, those before the cut).

## 5. Print-only discipline
- Every number is printed by this script from the files it reads. Nothing is written except the log and, since the planner's request of 2026-11-20, the per-event class file `research/model/logs/s2/midtrig1_class.parquet` (columns event_id, pair_index, bar_index, class; classes matched / near / close_only_mids_present / close_only_hole / outside_window for every saved search event with bar < the cut, and mid_matched / mid_near / mid_only with event_id -1 for the mid-bar events; data file, not committed). No y, no gross, no return, no label column except `z0_mid` and `status` read ONLY for the receipt in section 6 (see there).
- No test of significance is run. The answer is counts and shares.

## 6. Receipts (all in the log, all asserted)
- R1 reproduction: with the CLOSE panel cut at `nbar_cut`, `pair_events` on a seeded sample of 150 pairs gives exactly the saved events of those pairs for bars <= nbar_cut - 21 (same bars, z equal to 1e-9). This proves the import path and that the cut changes nothing outside the last 20 bars.
- R2 mid identity: for TWO seeded strata of 10,000 label-status-ok events each (test months; other search months, which include the G8-only era 2025-06 .. 2025-12-19), s * z at the bar mid equals the label file's `z0_mid` (max abs difference reported per stratum, asserted: the label column is stored as float32, so my value is rounded to float32 and must be within one float32 step of it). Compared only on rows where the bar-close mid of both legs is exact (age 0); the count left is printed per stratum (the label's entry mid is the exact stamped mid). Only `event_id`, `status`, `z0_mid`, `test` are read from `s2_labels_search.parquet` (the vault file is never opened).
- R3b filled cells: an independent scalar recompute from the minute table of 20,000 seeded filled cells (age 1..5) must equal the loader's value and age exactly.
- R3c poison on the real table: on 400 seeded bars with every minute after the close stamp removed from the minute table, the bar mids and ages equal the loader's.
- R3 synthetic: the matcher (matched / near / only), the stamp-to-bar mapping, the hole window edges (at the module's BACK / FWD) and the backward fill (age 5 filled, age 6 missing, freshest wins, a real mid planted at S + 1 changes nothing) each have a toy proof AND a deliberately broken variant (tol 2; no -30; shorter windows; limit 6; forward fill) that must be caught.
- R4 vault guard (the log says: vault-period close panel loaded by the import and discarded unused): `vault_loader` is replaced by a stub (its read functions raise) BEFORE any project import; at the end the log asserts `sys.modules["vault_loader"]` is the stub, the last day file read is <= 20260711, and no bar index >= nbar_cut was used.
- R5 bounds: the mid array has exactly `nbar_cut` rows, the largest stamp used is below the cut minute, and every event key used has a bar below `nbar_cut`; asserted.

## 7. Caveats printed with the result
- A bar mid is one snapshot at the close minute; a last-trade close is the last trade of the half hour. They are different prices by construction; the question is only whether the trigger set changes.
- A bar mid older than 5 minutes is missing and breaks the NaN-free segment (the trigger rule, unchanged). Some close-only events may be this, not a price difference. The hole split in section 4 separates them.
- Tiers come from the test period; they are labelled, not point-in-time.
- Mid-only events have no label and no outcome here.
