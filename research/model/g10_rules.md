# HL-G10: rules and sizing (builder, 2026-12-10; for the checker, written before any run)

Task: planner message 2026-12-10 (user approved step 0 on 2026-12-10). Definitions: diagnostics/live_source_check.log section 6; role relabel: section 7. Code: research/dataset/master_g10.py (build), master_tests_g10.py (tests),
research/model/role_relabel.py (+ diagnostics/role_relabel_test.py). Launch files: aws_g10_userdata.sh, aws_g10_launch_cmd.txt. Sizing numbers: diagnostics/g10_sizing.log (script g10_sizing.py).

## 1. What is built
One row per event of v2 (search 5,374,981 events; vault 1,226,005), keyed by event_id, in the events file's row order. 19 float32 columns: per leg (a_ and b_) g10_rv30_7d, g10_spread_med_7d, g10_vol24_usd, g10_oi_rank,
g10_fund_sd_24h, g10_fund_sd_7d, g10_fund_range_24h; per pair g10_beta_96, g10_beta_336, g10_beta_672, g10_beta_std, g10_beta_range. Outputs: master/versions/v2/pair/g10.parquet and master/versions/v2_vault/pair/g10.parquet.
Exact definitions and NaN rules are in the master_g10.py docstring (the single source; not repeated here).

## 2. Choices made where the brief is silent (each is a ruling request if the planner disagrees)
1. Every reader and rule is the existing group's own: spread = G8's cutoff rows and its rel_* median rule (336 rows before the current one, 144 finite); volume = G5's cumulative sums and window function; OI = G7's last observation (limit 120 min) x
   the 1-minute mid close of minute o-1; funding = G7's row rule (rows stamped before t0, window counted back from the last row, 75% of hours); betas = rolling_spread.rolling_beta_alpha inside the event's segment.
2. oi_rank universe = the 195 tradeable coins (the coins of universe_panel.tradeable_pairs); BTC and ETH are factor-only and not ranked. Ties average (pandas pct rank).
3. rv30 uses the coin's full panel column, not the pair segment: a window may reach before the segment start, missing returns count as missing, and 236 of 336 are needed.
4. beta_std / beta_range are NaN if ANY of the three betas is NaN, so they are NaN for every event with fewer than 671 bars of history inside its segment (about the first 14 days of each pair segment); the coverage table shows the size.
   The betas are in the orientation A over B (the stored order); the role relabel does not touch pair columns (it flips only d_* columns). No d_g10_* columns are stored (the brief lists none).
5. spread_bp is used as G8 stores it (crossed rows included); the planner's "usual spread" is then the median of the stored values.
6. ROLE RELABEL GAP: for beta < 0 both legs have the SAME direction (s2_target_rules.md line 9), so there is no long / short split. role_relabel.py keeps A, B as slots 1, 2 on those rows and adds roles_same_dir = 1. Needs the planner's ruling.

## 3. Hard stops (exit code 2, nothing written)
Fewer than 90% of the 195 coins have a fundinghist file (empty sync) [exit 2]; fewer than 394 / 206 / 235 files in the bar / flow / funding folders; any sha256 of a pulled v2 file differs from the v2 MANIFEST;
R1 fails on the search events (the rebuilt float64 beta at window 96 and alpha equal events.beta and events.alpha, size-scaled 1e-9, alpha's bound in the user's 2026-12-08 sum form with L_B; this proves the panel is v2's);
any of the six per-leg funding columns is NaN on more than 10% of the search TEST events (the YTAKER2 missing-data rule); event_id order differs from the events file; bar_index != seg_start_bar + bars_into_segment.

## 4. Vault discipline
The vault events are read for geometry only (event_id, tickers, entry_time, segment columns, beta, alpha). The build prints for the vault file the row count and its sha256, nothing else; R1, the funding guard, every test, the coverage table
and the receipts use the search events only. No vault group file (g7, g8, labels) is pulled. The per-coin series run over the whole input grid (to 2026-10-13) because the build needs the vault months; the log prints no statistic of them.

## 5. Inputs and placement on the instance (S3, same region; sizes: g10_sizing.log)
rebuild1/mid_bars/ -> user_data/data/hyperliquid/futures (v2 panel and 1-minute mid closes, placed by data as REBUILD1 did); ctxs/ -> research/datasets/ctxs (open_interest); build8/full/*_l2.parquet -> research/datasets/l2;
build2/d3/asm/flow/ -> research/hyperliquid/flow; fundinghist/ (the funding rows; NOT the laptop cache) -> research/datasets/fundinghist; master/versions/v2/pair/{events,events_summary,g7,g8}.parquet and v2_vault/pair/events.parquet -> /data/g10/sets/.

## 6. Tests on the search file (master_tests_g10.py; all pass or exit 1)
1. POISON, in master_tests_g5.py's style, poison inside each column's range: 12 anchor events x {rv30, spread median, vol24, funding, OI usd + rank over all coins} and 40 pairs x betas; the production series are rebuilt on the poisoned copy and
   must be identical at every index up to the anchor; a deliberately broken control (the series read one step ahead) must change, or the check fails.
2. INDEPENDENT recomputation by plain slices (np.std, np.median, np.cov, a back-scan for the open interest, a boolean mask for the funding window, explicit rank counting) on 2,000 events (oi_rank 400), float32 tolerance 2e-6.
3. RECEIPTS on 20,000 events: spread at the cutoff equals G8's stored a_/b_spread_bp exactly; oi_usd equals G7's stored a_/b_oi_obs_usd (relative 1e-6).
4. INVARIANTS (ranges, beta_96 equals events.beta, event_id equals the events file) and 5. COVERAGE: NaN share of every column by t0 month.
Local smoke test of the pure functions against the independent references on synthetic arrays: scratchpad only, not a receipt. role_relabel_test.py: four hand-picked rows (z >= 0 / < 0 x beta >= 0 / < 0) plus the z = 0 tie; passes.

## 7. Machine, time, cost (rates ASSUMED, typed, not looked up)
AWS only: the inputs are 35.91 GiB (g10_sizing.log), not on the laptop. r6i.2xlarge (8 vCPU, 64 GiB), 120 GB gp3, Tokyo on-demand about 0.67 USD/h. Memory: raw arrays 4.24 GiB, series 0.28 GiB, event frames and output columns about 2 GiB (g10_sizing.log): a 64 GiB machine is ample.
Time (not measured; from the v1 stage times of the same readers, rebuild1_sizing.log section 4): pulls 10 to 15 min; setup 10 min; build: asset_ctxs open-interest load (G7's reader, G7 stage 1,775 s) about 20 to 30 min, l2 and flow about 10 min, funding rows
about 2 min, betas (G2 kernel 319 s, three windows) about 10 min; tests repeat the input load (about 40 min) plus the poison and independent parts (about 10 to 20 min). Total about 1.5 to 2 h = about 1 to 1.5 USD; the instance hard stop is 4 h.
Launch needs the user's yes in the builder's chat (S3 pull of 35.91 GiB, S3 writes, spend); a watcher shell wakes the builder when the instance stops; nothing launches before the checker passes this file, the code and the launch files.
