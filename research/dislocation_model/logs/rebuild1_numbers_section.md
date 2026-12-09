## [HL-REBUILD1 Part B] Events, labels and G2..G9a inputs rebuilt on real mids (v2 search, v2_vault; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/rebuild1_run.sh (the chain), rebuild1_midbars.py, rebuild1_prep.py, rebuild1_r1.py, rebuild1_finish.py, rebuild1_instance.patch, aws_rebuild1_resume_userdata.sh; rules research/model/rebuild1_rules.md. Logs (S3 copies, saved in research/model/logs/rebuild1_v2/): resumed run log sha256 4611c947f100, finish log sha256 f66d454e9aae, launch 6's run log sha256 d22715ca16aa. This section: rebuild1_numbers_gen.py.

### The run (parsed from the logs)
```
launch 6: [RB1-RUN] 2026-12-08T19:12:56Z done R1: [R1] RECEIPT R1 passed: pair_events on the close bars reproduces all 52,335 v1 events of 150 seeded pairs exactly (same pair and entry time; z, threshold, beta, mu, sigma, r2 within 1e-9 x max(1, |v1|
launch 6: [RB1-RUN] 2026-12-08T19:16:59Z done s_events: Freq: M
launch 6: [RB1-RUN] 2026-12-08T21:10:59Z done s_g8:    a_book_reach_bid_bp: NaN 5.5%  median +38.95  by month NaN%: 25-05 0 25-06 1 25-07 0 25-08 0 25-09 0 25-10 22 25-11 34 25-12 0 26-01 3 26-02 2 26-03 3 26-04 4 26-05 3 26-06 3 26-07 13 26-08 0 26-09
launch 6: [RB1-RUN] 2026-12-08T21:56:48Z FAILED t_g5 (exit 1); last lines of research/dataset/logs/master_tests_g5.log:
resume: [RB1-RESUME] start Tue Dec  8 22:25:21 UTC 2026
resume: [RB1-RESUME] replaced research/dataset/master_tests_g5.py: sha256 561844284c4b1e1f129652757ce091be2a88fedeb0bcfc374d775f9d742ad6bf
resume: [RB1-RESUME] replaced research/model/rebuild1_run.sh: sha256 a98dc00e4f49c15368884fe0cffcdc5e72a9f0221407131a0a4907ab354d4504
resume: [RB1-RESUME] replaced research/model/diagnostics/rebuild1_finish.py: sha256 d23ffb5ee40ca472bd9bbbea039a6e5baef5cbaca66501e555fa9a32dfa50095
resume: [RB1-RUN] 2026-12-08T22:31:11Z TEST FAILED t_g5 (exit 1): group NOT CLEARED, the run continues; last lines of research/dataset/logs/master_tests_g5.log:
resume: [RB1-RUN] test status t_g5: NOT CLEARED (exit 1)
resume: [RB1-RUN] 2026-12-08T23:10:22Z done t_g6: [TESTS G6] ALL PASS [2350s]
resume: [RB1-RUN] test status t_g6: CLEARED (exit 0)
resume: [RB1-RUN] 2026-12-08T23:35:06Z done t_g7: [TESTS G7] ALL PASS [1483s]
resume: [RB1-RUN] test status t_g7: CLEARED (exit 0)
resume: [RB1-RUN] 2026-12-09T00:06:47Z done t_g8: [TESTS G8] ALL PASS [1899s]
resume: [RB1-RUN] test status t_g8: CLEARED (exit 0)
resume: [RB1-RUN] 2026-12-09T00:09:37Z done t_g9a: [TESTS G9a] ALL PASS [170s]
resume: [RB1-RUN] test status t_g9a: CLEARED (exit 0)
resume: [RB1-RUN] 2026-12-09T00:12:43Z done r_release: [RELEASE CHECKS] ALL PASS [185s]
resume: [RB1-RUN] 2026-12-09T00:22:14Z done finish: [FINISH] done  [570s]
resume: [RB1-RUN] 2026-12-09T00:22:14Z ALL DONE
resume: [RB1-RESUME] rebuild1_run.sh exit 0  Wed Dec  9 00:22:14 UTC 2026
resume: [RB1-RESUME] finalize: exit_code=0 Wed Dec  9 00:22:14 UTC 2026
```

### Input-group tests (TEST_STATUS.json; a failing test is logged and does not stop the run)
| group | status | exit code | last log line |
|---|---|---|---|
| t_g5 | NOT CLEARED | 1 | AssertionError: cumulative sum overflows int64 at this scale |
| t_g6 | CLEARED | 0 | [TESTS G6] ALL PASS [2350s] |
| t_g7 | CLEARED | 0 | [TESTS G7] ALL PASS [1483s] |
| t_g8 | CLEARED | 0 | [TESTS G8] ALL PASS [1899s] |
| t_g9a | CLEARED | 0 | [TESTS G9a] ALL PASS [170s] |

t_g5 detail (master_tests_g5.log, this run):
```
[G5 INVARIANTS] PASS (shares in [0,1], imb in [-1,1], net weights in [0,1], the twelve 5-minute bins add up to the 60-minute window)
[G5 SWAP] PASS on the building blocks (d held fixed): net(x_A, x_B, wA) = net(x_B, x_A, 1 - wA) and equals the stored net columns on 100,000 events; the leg block is a function of (coin, cutoff, push sign) only
[G5 INDEP] 2000 legs: 278,000 comparisons; mismatches 0; worst error / tolerance 0.001 [111s]
[G5 INDEP] PASS
AssertionError: cumulative sum overflows int64 at this scale
AssertionError: cumulative sum overflows int64 at this scale
```
Other tests (last line of each stage log): g2: [TESTS] ALL PASS  [117s]; g2b: [TESTS G2b] ALL PASS [103s]; g3: [TESTS G3] ALL PASS; g4: [TESTS G4] ALL PASS [432s]; g6: [TESTS G6] ALL PASS [2350s]; g7: [TESTS G7] ALL PASS [1483s]; g8: [TESTS G8] ALL PASS [1899s]; g9a: [TESTS G9a] ALL PASS [170s]

### Receipts
```
[R1] max scaled difference |new - v1| / cutoff base by column (alpha base = max(1, |alpha_v1|) + max(1, |beta_v1|) x L_B; the others max(1, |v1|)): z 3.52e-11, threshold 2.96e-11, beta 5.46e-11, alpha 2.58e-11, mu 3.98e-13, sigma 5.37e-13, r2 2.34e-10
[R1] RECEIPT R1 passed: pair_events on the close bars reproduces all 52,335 v1 events of 150 seeded pairs exactly (same pair and entry time; z, threshold, beta, mu, sigma, r2 within 1e-9 x max(1, |v1|); alpha within 1e-9 x (max(1, |alpha_v1|) + max(1, |beta_v1|) x L_B))  [14s]
[FINISH] bar directory unchanged since rebuild1_prep.py: 394 files, sha256 of every file equal
[MIDBARS] FILL1 tables read 412, absent 0 days; ext tables read 506, absent 0 days; the FILL1 tables hold 193 of the 195 listed coins, none outside the list; coins with no FILL1 row: ['PONS', 'USELESS'] (their v1 bars must start on or after 2026-07-12: asserted in build_bars)
[MIDBARS] mid arrays: 197 coins; cells loaded src 1 125,021,622, src 2 5,033,923, src 3 8,151 (a cell present in both a FILL1 table and an ext table keeps the FILL1 one)
[MIDBARS] R7 passed: 1m closes tested 19,897, 30m closes tested 19,897 (scalar lookups in the day tables, exact equality incl. NaN); v1 close files close_30m[T] = close_1m[T + 29] tested 3,940
[INV pair] 6,601,176 events: event_id unique and identical in 15 group files; all entry times on the 30-minute UTC grid
[INV pair] labels monotone in horizon (reach and depth, 2h <= 5h <= 10h); chance in [0,1]; fees >= 0
[INV pair] r2 in [0,1] (events and g2)
[INV pair] G6 push_total and nw nested over 30 <= 60 <= 360 <= 1440; G5 open/close shares in [0,1] with open + close <= 1
[INV pair] OI never negative (observed and reconstructed); |funding| <= 0.04 per hour, the exchange cap (max seen 0.01832; 94 rows above 0.01 per hour, real spikes on new listings)
[INV coin] 74,298 events: event_id unique and identical in 12 group files; all entry times on the 30-minute UTC grid
[INV coin] labels monotone in horizon (reach and depth, 2h <= 5h <= 10h); chance in [0,1]; fees >= 0
[INV coin] r2 in [0,1] (events and g2)
[INV coin] G6 push_total and nw nested over 30 <= 60 <= 360 <= 1440; G5 open/close shares in [0,1] with open + close <= 1
[INV coin] OI never negative (observed and reconstructed); |funding| <= 0.04 per hour, the exchange cap (max seen 0.01051; 1 rows above 0.01 per hour, real spikes on new listings)
[REWALK pair] 2,000 events x 8 label columns = 16,000 comparisons; mismatches 0
[REWALK pair] PASS
[REWALK coin] the coin unit's labels use the index-of-all-coins benchmark leg built in master_coin.py; they were reproduced against build 4's 74,607 events there (master_coin.log), not re-walked from a feather file here
[RELEASE CHECKS] ALL PASS [185s]
[REPRODUCE build 4] finite-path events 71,501: reach differs on 0; first minute at mu differs on 0; max |depth diff| 0.00e+00; master finite but build 4 not: 0
```

### Counts, the 2026-07-08 drop and the split (finish log, copied)
```
[FINISH] ===== PAIR UNIT: 6,601,176 events built; entry 2025-06-01 14:30:00 .. 2026-10-13 13:00:00 =====
[FINISH] pair: events dropped because the entry or exit needs 2026-07-08: 190 (rule: the mids stamped T+30 .. T+630 min meet that day); kept 6,600,986
[FINISH] pair: events by month and split (counts only):
s          test   train   vault   total
m                                      
2025-06       0  335622       0  335622
2025-07       0  281643       0  281643
2025-08       0  342959       0  342959
2025-09       0  380572       0  380572
2025-10       0  417789       0  417789
2025-11       0  435902       0  435902
2025-12  168176  280385       0  448561
2026-01  477631       0       0  477631
2026-02  438075       0       0  438075
2026-03  493171       0       0  493171
2026-04  473514       0       0  473514
2026-05  419990       0       0  419990
2026-06  342271       0       0  342271
2026-07   87281       0  220881  308162
2026-08       0       0  422108  422108
2026-09       0       0  410775  410775
2026-10       0       0  172241  172241
[FINISH] pair: train / test / vault = 2,474,872 / 2,900,109 / 1,226,005
[FINISH] pair: label_gap events in the search period (availability, not an outcome): 171,419 of 5,374,981
[FINISH] pair: search events by month that touch a synthetic mid (src 3) at entry or at exit, and whose 30m close used a mid older than the stamp T + 30 (age 1 to 5):
         entry_on_synthetic_mid  exit_on_synthetic_mid  30m_close_from_older_mid
month                                                                           
2025-06                       0                      0                        89
2025-07                     144                      1                       144
2025-08                       0                      0                         0
2025-09                       0                      3                         0
2025-10                       0                      0                         0
2025-11                       0                      1                         0
2025-12                       0                      1                         0
2026-01                       0                      0                         0
2026-02                       0                      0                         0
2026-03                       0                      0                         0
2026-04                       0                      0                         0
2026-05                       0                      0                         0
2026-06                       0                      0                         0
2026-07                       0                      0                         0
[FINISH] R6 (pair): search events with a finite 1-minute path: 5,203,562; 30m close from the mid stamped exactly T+30 on 5,203,562; with an older mid 0 (must be 0: a missing T+30 mid makes the path NaN); stage log max |P[0] - z| = 0.000e+00 (< 1e-9 asserted by the stage)
[FINISH] pair: 16 group files + events_summary written for search and vault (rows by position; event_id renumbered 0..N-1 per file, build_event_id in events_summary; files holding an event_id column: 16 of 16; no other event-id column exists, asserted)  [477s]
[FINISH] ===== COIN UNIT: 74,298 events built; entry 2025-05-31 14:30:00 .. 2026-10-13 21:30:00 =====
[FINISH] coin: events dropped because the entry or exit needs 2026-07-08: 48 (rule: the mids stamped T+30 .. T+630 min meet that day); kept 74,250
[FINISH] coin: events by month and split (counts only):
s        test  train  vault  total
m                                 
2025-05     0     31      0     31
2025-06     0   4116      0   4116
2025-07     0   3822      0   3822
2025-08     0   4295      0   4295
2025-09     0   4496      0   4496
2025-10     0   4593      0   4593
2025-11     0   4707      0   4707
2025-12  1810   2998      0   4808
2026-01  5096      0      0   5096
2026-02  4570      0      0   4570
2026-03  5126      0      0   5126
2026-04  4851      0      0   4851
2026-05  4649      0      0   4649
2026-06  4036      0      0   4036
2026-07  1009      0   2810   3819
2026-08     0      0   4721   4721
2026-09     0      0   4556   4556
2026-10     0      0   1958   1958
[FINISH] coin: train / test / vault = 29,058 / 31,147 / 14,045
[FINISH] coin: label_gap events in the search period (availability, not an outcome): 2,039 of 60,205
[FINISH] coin: search events by month that touch a synthetic mid (src 3) at entry or at exit, and whose 30m close used a mid older than the stamp T + 30 (age 1 to 5):  [coin unit: leg A only; leg B is the benchmark]
         entry_on_synthetic_mid  exit_on_synthetic_mid  30m_close_from_older_mid
month                                                                           
2025-05                       0                      0                         0
2025-06                       0                      0                         1
2025-07                       3                      1                         3
2025-08                       0                      0                         0
2025-09                       0                      0                         0
2025-10                       0                      0                         0
2025-11                       0                      1                         0
2025-12                       0                      0                         0
2026-01                       0                      0                         0
2026-02                       0                      0                         0
2026-03                       0                      0                         0
2026-04                       0                      0                         0
2026-05                       0                      0                         0
2026-06                       0                      0                         0
2026-07                       0                      0                         0
[FINISH] R6 (coin): search events with a finite 1-minute path: 58,166; 30m close from the mid stamped exactly T+30 on 58,166; with an older mid 0 (must be 0: a missing T+30 mid makes the path NaN); stage log max |P[0] - z| = 4.010e-13 (< 1e-9 asserted by the stage)
[FINISH] coin: 13 group files + events_summary written for search and vault (rows by position; event_id renumbered 0..N-1 per file, build_event_id in events_summary; files holding an event_id column: 13 of 13; no other event-id column exists, asserted)  [482s]
[FINISH] v1 search-period pair events that involved the 9 dropped coins (Part A log): 98,512 of 5,406,502 = 1.8221%; they cannot appear in v2 (the coins are not in the panel)
[FINISH] v1 search-period coin events that involved the 9 dropped coins (Part A log): 635 of 60,029 = 1.0578%; they cannot appear in v2 (the coins are not in the panel)
[FINISH] input-group test t_g5: NOT CLEARED (exit 1)
[FINISH] input-group test t_g6: CLEARED (exit 0)
[FINISH] input-group test t_g7: CLEARED (exit 0)
[FINISH] input-group test t_g8: CLEARED (exit 0)
[FINISH] input-group test t_g9a: CLEARED (exit 0)
[FINISH] uploaded 32 files + MANIFEST.json to s3://pair-trading-hl-289869684922/master/versions/v2/ (16.39 GB)
[FINISH] uploaded 32 files + MANIFEST.json to s3://pair-trading-hl-289869684922/master/versions/v2_vault/ (3.71 GB)
[FINISH] check: vault_loader not imported; vault files written by position, no vault outcome read or printed
[FINISH] done  [570s]
```
Note on the two 'v1 search-period ... involved the 9 dropped coins' lines above: they are Part A's counts (rebuild1_sizing.log) over the 11 lost coins, ['AI16Z', 'BTC', 'ETH', 'LAUNCHCOIN', 'MKR', 'NEIROETH', 'OGN', 'OMNI', 'REQ', 'STG', 'kDOGS'] (the 9 with no mids, plus BTC and ETH, which are factors, not pair members); the finish.py label said '9' (fixed in the source for later runs, the number is unchanged).

### What was uploaded (MANIFEST.json of each prefix)
| prefix | files | GB | built | input_group_tests |
|---|---|---|---|---|
| master/versions/v2 | 32 | 16.39 | 2026-12-09T00:20:47Z | t_g5 NOT CLEARED, t_g6 CLEARED, t_g7 CLEARED, t_g8 CLEARED, t_g9a CLEARED |
| master/versions/v2_vault | 32 | 3.71 | 2026-12-09T00:21:56Z | t_g5 NOT CLEARED, t_g6 CLEARED, t_g7 CLEARED, t_g8 CLEARED, t_g9a CLEARED |

Vault: written by position, never read for a value; no vault outcome was printed (finish log last check line above).
