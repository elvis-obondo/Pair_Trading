> **Results before 2026-10-14 are OKX.** OKX data (bars and the datasets built from them) is in attic/okx_data/ and attic/okx_datasets/. From [HL-BUILD1] on, the venue is Hyperliquid.

# Every number produced this session

M = measured from data.  A = assumed / typed by me as an input.
"terminal only" = the script's output was piped through `tail` and never saved;
the number cannot be re-read from disk without re-running.

## Provenance of the inputs

| number | M/A | where |
|---|---|---|
| The 9 fit parameter vectors in `centre.py`/`r2.py` `FITS` | **A** | hand-copied from `exp.log` to 4 dp, NOT refitted. Transcription unverified. |
| 4 synthetic truths in `oracle.py` | **A** | typed by me |
| 3 synthetic truths in `recover.py` | **A** | typed by me |
| `9.75%` (R2 the gate needs at 10h) | **M** | derived algebraically (CRPS proportional to residual sd), checked on a grid in `ceiling2.py`. Correct. |
| `ENTRY_WINDOW_DAYS=2` -> 96 bars; fit window 336 bars | **M** | `research/rolling_spread.py` |

## Dataset — `mkdisloc.log` (saved)

| number | M/A |
|---|---|
| panel 36,172 bars x 212 tickers, 2024-09-11 -> 2026-10-04, 753 days | M |
| 212 of 212 tickers have a contiguous finite region; 0 interior holes | M |
| 22,366 pairs | M |
| 3.45M fresh \|z\|>=3 crossings, ~154 per pair (projected from 300 sampled pairs) | M |
| 60,000 dislocations, 3,000 pairs, 20 each, 746 days, 2024-09-18 -> 2026-10-04 | M |
| alignment invariant: max\|W[:,-1] - z_entry\| = 0.000e+00; same for Y[:,0] | M |
| split at 2026-02-23 (70% of DAYS): 21,523 / 38,477 — **SUPERSEDED, do not use** | M |

## CRPS decomposition — `centre.log` (saved, PARTLY WRONG)

Climatology there is built once at 10h and reused for the 0.5/1/2h rows, so
**every 0.5h, 1h and 2h figure in that file is not horizon-matched and is wrong.**
The 10h rows are correct.

| number | M/A |
|---|---|
| climatology CRPS 2.531 sigma @10h, 2,538 set | M |
| best model 2.517 sigma = 99.4% | M |
| `mix_cm` (model spread, stays-put centre) 100.2–102.7%, 28 of 28 cells | M |
| best-possible width centred on stays-put: 2.526 @10h vs climatology 2.526 | M |
| centre MAE @10h: stays-put 3.4167, best fit 3.3894 | M |

## Centre R2 — `r2.py` (**terminal only, not saved**)

| number | M/A |
|---|---|
| fits' centre R2 @10h: 0.42%–0.93%, best = E0 unfitted | M, terminal only |
| regression beta of predicted change on actual: 0.40–0.44 | M, terminal only |

## Real-data ceiling — `bound.log` (saved) + `bound2.py` (**terminal only**)

| number | M/A |
|---|---|
| split 2026-07-18 (70% of DISLOCATIONS): 41,936 / 18,064, 667/79 days | M |
| climatology CRPS, horizon-matched: 0.571 / 0.754 / 0.998 / 1.923 sigma | M |
| level shift: mean 10h change fit −0.0164, held-out −0.3354 | M |
| 18 features, raw held-out R2: best single +0.144% (z_entry), all 18 −0.259% | M, terminal only |
| day-clustered [−1.045%, +0.098%] | M, terminal only |

## Reversion description — `drift.py` (**terminal only**)

| number | M/A |
|---|---|
| mean 10h change in entry direction −0.1124 sigma, CI [−0.1972, −0.0248] | M, terminal only |
| median −0.403; 56.2% revert; reverters mean −2.362, rest +2.776 | M, terminal only |
| 1 of 26 months has a CI excluding zero | M, terminal only |

## WITHDRAWN

| number | why |
|---|---|
| `oracle.py` 94.0% / 50.1% / 87.5% / 96.5%, centre R2 7.68%/71.3%/20.5%/3.05% | **CIRCULAR** — generates from the model, scores the model. Also terminal only. Cannot support any claim about real spreads. |
| `bridge.log` 6.68% and 0.03% | sign-folding bug on one side of the comparison |
| `ceiling.log` entire R2->CRPS table | mapped R2 to (1−sqrt(R2)) instead of sqrt(1−R2); made the gate look ~30x easier. File deleted. |
| "the gate cannot be reached" | asserted from a linear feature test; not established |

## Synthetic recovery — `recover.log` (saved)

| number | M/A |
|---|---|
| 3 truths x 3 reps, all 7 params; 6 of 7 miss on all three truths | M |
| `k_revert` = 0.0000 in all 9 fits (truths 0.085 / 0.150 / 0.020) | M |
| `qL` = 0.0000 in 7 of 9 | M |
| qL+qX recovered: 0.925/0.969/0.952 vs 0.963; 0.770/0.771/0.758 vs 0.800; 0.694/0.700/0.693 vs 0.700 | M |
| truth-1 nll across reps 509.1978 / 509.4228 / 508.9925 on swapped vectors | M |

---

# Feature layer, 2026-10-09

M = measured from data.  A = assumed / typed by me as an input.

Saved logs: `research/dislocation_model/logs/envfeat.log` and
`logs/validate_envfeat.log`. Nothing here is terminal-only.

## What the layer is

The 41 external + 21 window features are RETIRED, with `external.py` and
`wave_full.py` in `attic/research/` and their datasets deleted. They were built
against a 212-ticker / 36,172-bar panel; the panel loads 214 tickers now.

**Record a FETCH DATE for the panel, not a bar count.** It rolls forward: 36,172
bars when the dataset was built, 36,215 on 2026-10-09, 36,415 on 2026-10-10. A
bar count in this file dates instantly; the date is what lets the next person
tell drift from a bug.

`envfeat.npz` replaces them: 60,000 x 5 float32, joined onto the EXISTING
`disloc_meta.parquet` by position. **No target, no model, no score.**

## Provenance of the inputs

| number | M/A | where |
|---|---|---|
| the 60,000 rows and their geometry | **M** | unchanged `disloc.npz` / `disloc_meta.parquet`, built 2026-10-04 |
| 48 bars for `vol_48` | **A** | chosen: recency beat precision in 2a-ii (48 bars 27.44% vs 335 bars 21.65%) |
| 96 bars for `vratio` and `sandwich` | **A** | chosen: `rolling_spread.ENTRY_WINDOW_DAYS=2` = 96 bars, the ENTRY geometry window |
| 16 / 32 bars for `vol_slope` | **A** | typed by me; not swept |
| 48 hours for `off_mark` | **A** | chosen to equal 96 x 30min of wall-clock time |
| absolute rather than squared steps | **A** | chosen: at nu 2.709 the fourth moment barely exists; \|d\| lag-1 ACF 0.283 vs d^2's 0.109 |
| hedge weights 1 and \|beta\|, over (1+\|beta\|) | **A** | the project's own cost convention, `frac*(1+\|beta\|)` |
| `IID_VRATIO_DIVISOR[96] = 3.396899` | **M** | 200,000 simulated gaussian walks, seed 20261009, median of step_sd/level_sd = 0.294386 |

## The join, and why it is positional

| number | M/A |
|---|---|
| `panel.index[bar_index] == entry_time` on 60,000 of 60,000 rows | M |
| panel 36,415 x 214 as FETCHED 2026-10-10; the dataset came from 36,172 x 212 | M |
| the extra bars are all at the END, so every index still resolves | M |
| 212 of 212 meta tickers still present in the panel | M |
| ticker_a / ticker_b / entry_time match meta element-wise, 0 mismatches each | M |

`mkdisloc.py` permutes a seeded draw over `tradeable_pairs`, so rebuilding
`disloc.npz` on today's panel would return a different 60,000 and nothing would
be comparable. The join key is now stored IN `envfeat.npz` so the positional join
is checkable rather than assumed.

## Percentiles — `logs/envfeat.log` (saved)

All 60,000 rows finite on all five columns: 0 NaN, 0 inf. Nothing was
`nan_to_num`'d; the old pipeline did and it concealed broken columns.

| column | M/A | p1 | p5 | p25 | p50 | p75 | p95 | p99 | mean | sd |
|---|---|---|---|---|---|---|---|---|---|---|
| `vol_48` sigma | M | 0.191 | 0.238 | 0.326 | **0.407** | 0.504 | 0.684 | 0.846 | 0.427 | 0.139 |
| `vratio` iid=1 | M | 0.833 | 1.037 | 1.396 | **1.680** | 1.994 | 2.490 | 2.870 | 1.712 | 0.445 |
| `vol_slope` | M | 0.542 | 0.703 | 1.012 | **1.322** | 1.766 | 2.975 | 4.959 | 1.527 | 0.916 |
| `sandwich` sigma | M | 0.261 | 0.339 | 0.492 | **0.643** | 0.851 | 1.328 | 1.860 | 0.713 | 0.327 |
| `off_mark` sigma | M | 0.0016 | 0.0034 | 0.0080 | **0.0134** | 0.0216 | 0.0414 | 0.0624 | 0.0167 | 0.0128 |

**All five columns are now in sigma units.** The unscaled `off_mark` (log units,
median 0.00024) is SUPERSEDED, 2026-10-10, and is not kept: 46.4% of its variance
was between-pair against 5.5-21.4% for the other four, and because the split is
temporal — every pair in both blocks — a tree could route on it to recover pair
identity, which scores in held out and does not survive new pairs. Dividing by
`meta.sigma` halved that share to 23.6%. See the next section.

## Between-pair variance share — eta-squared on the pair grouping

The number that justified scaling `off_mark`. 3,000 distinct pairs, 60,000 rows.

| column | M/A | between-pair, UNSCALED off_mark | between-pair, CURRENT |
|---|---|---|---|
| `vol_48` | M | 5.9% | 5.9% |
| `vratio` | M | 6.3% | 6.3% |
| `vol_slope` | M | 5.5% | 5.5% |
| `sandwich` | M | 21.4% | 21.4% |
| `off_mark` | M | **46.4%** | **23.6%** |

Only `off_mark` changed; the other four are untouched and are repeated so the
comparison is readable in one place.

**Why it matters, and it is about the SPLIT, not the feature.** `harness.CUT` is
temporal, so all 3,000 pairs sit in both the fit and the held-out block. A column
that is mostly between-pair is partly a pair label, and a tree can route on it to
recover pair identity. That would score on the held-out block and would not
survive a pair the model has never seen. 23.6% is in line with `sandwich`'s
21.4%; both legitimately carry cross-sectional information about how cohesive a
pair's legs are. This is reported, not gated — a feature should carry some
cross-sectional variation, the point is to know how much.

Done BEFORE any target exists, deliberately. After a score is on the table,
changing a feature is choosing one on results.

## Two things the population says on its own

NEITHER IS A PREDICTION. Nothing has been scored.

| number | M/A |
|---|---|
| `vratio` median 1.680 — the typical entry window is 68% choppier than iid | M |
| only 4.3% of rows sit below the iid level (p5 = 1.037) | M |
| `vol_slope` median 1.322 — volatility was still ARRIVING at entry, not receding | M |

The `vratio` result is a long path for little net displacement. Microstructure
noise or bid-ask bounce is the ordinary cause and would inflate step sd without
moving the level, which also makes it the reading to rule out first. It is
consistent with the step/level ratio work and with the unmeasured bid-ask being
the thing that can still invert the strategy's sign.

## The sandwich bound, and the beta sign

| number | M/A |
|---|---|
| beta is NEGATIVE on 15,713 of 60,000 rows (26.2%) | M |
| bound violations, sign-corrected: 0 of 60,000 x 96 bars | M |
| mean \|close-to-close\| move 0.408 sigma — the LOWER bound on within-bar travel | M |
| mean sandwich gap 0.713 sigma — the UPPER bound minus the close | M |

The brief's formula `high_a - beta*low_b` is the beta>0 case. At beta<0 the
maximum of `a - beta*b` is attained at `high_b`, not `low_b`, so the literal
form is the wrong bound on 26% of rows — and the brief's own per-bar assertion is
what catches it. Implemented sign-corrected; 0 violations.

## No lookahead — `logs/validate_envfeat.log` (saved)

| number | M/A |
|---|---|
| rows where max panel index touched exceeds the entry index: 0 | M |
| rows where it EQUALS the entry index: 60,000 of 60,000 | M |
| max entry index 36,151; 263 later bars exist and are UNUSED (panel fetched 2026-10-10) | M |
| 18,208 of 36,415 grid slots are hourly mark labels (panel fetched 2026-10-10) | M |

`off_mark` reads 1h mark labelled <= T-60 and the 30m close one index later, so
its own maximum index is i-1 — strictly before the entry bar. A 1h bar labelled T
spans T to T+60 and closes in the future relative to the entry bar's T+30
observation, which is the trap; the last fully-closed 1h bar at entry is the one
labelled T-60.

## Sign-folding

| number | M/A |
|---|---|
| max \|flipped - original\| = 0.000e+00 on all five columns | M |

Tested by rebuilding the whole matrix with the spread negated everywhere — the
window, the within-bar bounds (whose hi and lo swap under negation) and the close
— which also flips every row's entry sign. Folding is then (-s)(-X) = sX, so the
output must be bit-identical, and it is. Run through the same code path, not a
re-derivation that could share a mistake.

## CORRECTED IN FLIGHT

| number | why |
|---|---|
| `vratio` divisor `sqrt((n^2-1)/(6n))` = 3.999783 at n=96 | **WRONG FOR THIS USE, caught before shipping.** It normalises the ratio of EXPECTATIONS; the feature is the EXPECTATION OF A RATIO. A random walk's level sd is dominated by its own realised path, so E[1/level_sd] >> 1/E[level_sd]: the analytic divisor left the iid ratio centred on 1.186 (median), 17.7% too high. The shipped 3.396899 is simulated. The simulation check in the validator is what caught it — the derivation looked right and the resulting percentiles looked plausible. |
| first `vratio` percentiles (median 1.978) | computed with the analytic divisor above; superseded by the table in this section |

## RETIRED WITH THE OLD LAYER

| number | why |
|---|---|
| `WINDOW / regression / 10h = -0.0104, CI [-0.0288, -0.0022]` | The validator's published-cell assertion ran through `harness.window_features`, which is gone. Keeping a dead function alive to satisfy a test is not a trade this project makes. The cell's finding stands in `docs/STATE.md` section 3; only the assertion is retired. |

---

# Scorer anchor and lookahead audit, 2026-10-10

M = measured from data.  A = assumed / typed by me as an input.

Saved logs: `logs/envfeat.log`, `logs/validate_envfeat.log` (46 PASS, 0 FAIL).

## THE SCORER IS PINNED TO A NUMBER

Before this, `harness.py`'s scorer had **no numeric test at all.** The published
cell assertion (`WINDOW / regression / 10h = -0.0104`) was retired on 2026-10-09
with `window_features` and nothing replaced it. `fit_predict`,
`permutation_null`, `score_set` and `passes`-with-a-null were never called by the
validator, and `ci()` was tested only for raising on bad shapes, never for the
value it returns. A change to the val-selection line in `fit_predict` would have
left the validator printing ALL PASS while silently voiding comparability with
every number in this file.

| number | M/A | value |
|---|---|---|
| synthetic held-out R2 | **M** | 0.5335209428 |
| its day-clustered 95% CI | **M** | [0.5184061154, 0.5511822286] |
| boosting iterations chosen on val | **M** | 107 of 200 |
| identical across two consecutive runs | **M** | yes, to 10dp |
| **sklearn** | — | **1.9.1** (numpy 2.4.6, scipy 1.17.1) |

**THIS IS A UNIT TEST, NOT A RESEARCH CELL.** Do not read 0.5335 as a finding or
quote it as a result. The target is a fixed linear function of three `windows`
columns plus seeded gaussian noise:

    C = windows[:, [0, -48, -1]].astype(float64)
    y = 1.0*C[:,2] - 0.5*C[:,1] + 0.25*C[:,0] + 4.0 * default_rng(20261009).standard_normal(60000)

It carries NO information about the real outcome — `Y` is never touched — so
scoring it on the held-out block measures arithmetic, not data. The held-out set
is not being looked at in the sense the split exists to prevent.

| choice | M/A | why |
|---|---|---|
| `windows` and nothing else | **A** | `windows` is permanent. The old anchor died because it ran through `window_features` / `extfeat.npz`, which were not. Do not restore either to recover a different anchor. |
| noise scale 4.0, giving R2 ~0.53 | **A** | strong on purpose, so the assertion fails loudly on a scorer change instead of drowning in noise |
| 107 iterations, interior to 200 | **M** | the val-selection line is genuinely exercised; a boundary value would not test it |

**A LIBRARY UPGRADE WILL MOVE THIS NUMBER.** Pinned under sklearn 1.9.1. If the
anchor fails after an upgrade, that is the reason — re-pin it and record the new
version here. It is not evidence of a bug.

**Still unpinned**, and stated so nobody assumes otherwise: `permutation_null`,
`score_set` and `passes`-with-a-null have no numeric test. The brief asked for one
anchor and it covers `fit_predict` + `ci`, which are the two functions that carry
every published number.

## Lookahead: per-feature-family maxima

The aggregate check `max index touched == entry index, 60,000 of 60,000` was
**true by construction** and has been replaced. `touch` was set to the entry
index unconditionally before features 4 and 5 ran, so the aggregate hit it the
moment features 1-3 were computed — and then read as proof that `off_mark`
reaches the entry bar. It does not.

| family | M/A | max index touched, relative to entry |
|---|---|---|
| features 1-3 (`windows`) | M | `i+0` on 60,000 rows |
| `sandwich` (30m high/low) | M | `i+0` on 60,000 rows |
| `off_mark` (1h mark + 30m close) | M | `i-1` on 31,494 rows, `i-2` on 28,506 rows, `i+0` on **0** |

The aggregate "never exceeds the entry index" check is unchanged — it is the live
one and it still reports 0 rows over.

**The two `off_mark` cases, which the docstring previously got wrong.** Mark
labels are hourly, the entry grid is half-hourly:

    T on the hour   T-60 IS a mark label. Last mark read is T-60; paired 30m
                    close at i-1.
    T on the :30    T-60 is also :30 and is NOT a mark label, so the code steps
                    back one more slot to T-90. Last mark read is T-90; paired
                    30m close at i-2.

The docstring claimed `<= T-60` in both cases. The code reads `<= T-90` for a
`:30` entry, which is CONSERVATIVE, not leaky — it gives up an hour of history.
Corrected in the docstring and left alone in the code: widening it to recover the
hour would change the feature, and that is not on this plan.

---

# Envelope description, run 1 (30-minute closes), 2026-10-10

M = measured from data.  A = assumed / typed by me as an input.

Every row below is RUN 1 / 30m. The 1-MINUTE RERUN is deferred and blocked on data;
see the last section. Saved logs: `logs/envelope_30m.log` (the run),
`logs/envelope_1m_DEFERRED.log` (the block).

**No gate, no permutation null, no direction claim, no strategy.** The
calibration rule below is an ADMISSIBILITY rule deciding which models get their
sharpness compared. Nothing here is promoted to a finding.

## THE HEADLINE

| number | M/A |
|---|---|
| cells scored: 2 populations x 2 directions x 4 models x 5 horizons | **80** |
| cells passing calibration | **0 of 80** |
| cells passing, climatology included | **0** |

**The description is not trustworthy on this held-out block, and the reason is
the period rather than the features.** Climatology fails too, and climatology is
exact in-sample by construction, so the whole table inherits one regime shift.

## Provenance of the inputs

| number | M/A | where |
|---|---|---|
| target: running MAE/MFE, sign-folded, UNCLAMPED | **A** | clamping puts 54.6% of MAE mass at exactly 0 at k=1, making q5/q25/q50 calibration vacuous |
| quantiles 0.05/0.25/0.50/0.75/0.95 | **A** | typed |
| horizons k = 1, 2, 4, 10, 20 bars | **A** | 0.5h/1h/2h/5h/10h, as briefed |
| TRENDING cutoff `vratio <= 1.47220` | **M** | bottom tercile of vratio on the FIT BLOCK only, applied as a fixed number to both blocks |
| `KNN_K = 200` | **A** | typed, NOT tuned -- val is reserved for GBDT's iteration count and never scored, so there was nowhere legitimate to tune it |
| `SLICE_TOL = 2.0` | **A** | declared threshold: inconsistent slices allowed up to 2x the 5% expected by chance |
| QTREE hyperparameters | — | `harness.TREE` unchanged, only `loss="quantile"` swapped in |
| split | — | `harness.Split` unchanged, built per population |
| runtime | M | 721s; Linear QR is ~93% of fit time at ~11s per LP |

## Populations

| number | M/A |
|---|---|
| ALL: 60,000 episodes, 18,064 held out, train 22,683 / val 19,253 | M |
| TRENDING: 18,669 episodes, 4,690 held out, train 7,612 / val 6,367 | M |

Climatology is computed per population, so TRENDING is scored against its own
unconditional envelope and not the full population's.

## BASELINE TRANSFER -- the drift that explains the whole table

Climatology is the TRAIN block's empirical quantile, so in-sample coverage is
exactly 0.050 / 0.250 / 0.500 / 0.750 / 0.950 by construction. Held out:

| direction | horizon | M/A | q5 | q25 | q50 | q75 | q95 |
|---|---|---|---|---|---|---|---|
| MAE | 0.5h | M | 0.046 | 0.262 | **0.520** | 0.764 | 0.952 |
| MAE | 1h | M | 0.042 | 0.254 | **0.525** | 0.763 | 0.957 |
| MAE | 2h | M | 0.044 | 0.262 | **0.525** | 0.767 | 0.957 |
| MAE | 5h | M | 0.046 | 0.270 | **0.531** | 0.770 | 0.960 |
| MAE | 10h | M | 0.046 | 0.278 | **0.532** | 0.773 | 0.957 |
| MFE | 0.5h | M | 0.048 | 0.236 | **0.480** | 0.738 | 0.954 |
| MFE | 1h | M | 0.049 | 0.231 | **0.475** | 0.736 | 0.955 |
| MFE | 2h | M | 0.046 | 0.226 | **0.465** | 0.728 | 0.951 |
| MFE | 5h | M | 0.040 | 0.210 | **0.447** | 0.714 | 0.945 |
| MFE | 10h | M | 0.041 | 0.209 | **0.453** | 0.718 | 0.943 |

MAE OVER-covers and MFE UNDER-covers: in the held-out period adverse excursions
ran smaller and favourable ones larger than in the train period. The gap widens
monotonically with horizon. Consistent with the already-recorded finding that the
held-out block is a favourable window (`the-edge-is-real-and-the-fee-eats-it`,
held-out slice +0.335 against the full history's +0.112).

## PREDICTION SPREAD -- the features do vary the prediction

IQR of the predicted MEDIAN quantile across held-out episodes, in sigma.
**REPORTED UNGATED**, deliberately: with nothing admissible the gated table is
empty and the primary question goes unanswered. Spread is a property of the
model's OUTPUT, never a claim that the output is right.

| population / direction | model | M/A | 0.5h | 1h | 2h | 5h | 10h |
|---|---|---|---|---|---|---|---|
| ALL / MAE | Climatology | M | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| ALL / MAE | Linear QR | M | 0.0687 | 0.0407 | 0.1148 | 0.3033 | 0.4658 |
| ALL / MAE | QTREE | M | 0.0246 | **0.0003** | 0.0457 | 0.2035 | 0.3929 |
| ALL / MAE | kNN | M | 0.1049 | 0.1204 | 0.1787 | 0.3574 | 0.5267 |
| ALL / MFE | Linear QR | M | 0.0687 | 0.1489 | 0.2208 | 0.3836 | **0.5370** |
| ALL / MFE | QTREE | M | 0.0158 | 0.1029 | 0.1784 | 0.3111 | 0.4537 |
| ALL / MFE | kNN | M | 0.1049 | 0.1484 | 0.2102 | 0.3589 | 0.4974 |
| TRENDING / MAE | Linear QR | M | 0.0188 | 0.0439 | 0.1131 | 0.2290 | 0.3795 |
| TRENDING / MAE | QTREE | M | 0.0027 | 0.0038 | 0.0407 | 0.1850 | 0.2544 |
| TRENDING / MAE | kNN | M | 0.0713 | 0.0711 | 0.1134 | 0.2593 | 0.3812 |
| TRENDING / MFE | Linear QR | M | 0.0188 | 0.0700 | 0.1250 | 0.2380 | 0.3329 |
| TRENDING / MFE | QTREE | M | 0.0027 | 0.0399 | 0.0666 | 0.1870 | 0.2355 |
| TRENDING / MFE | kNN | M | 0.0713 | 0.1148 | 0.1503 | 0.2493 | 0.2983 |

Climatology is 0.0000 everywhere by construction. At 10h the conditional models
move the predicted envelope by up to 0.537 sigma IQR against a median MFE of
1.621 sigma -- roughly a third of the level. **They are not reproducing
climatology with extra steps.** Whether the variation is CORRECT is exactly what
this block cannot establish.

One oddity, recorded and not chased: QTREE at ALL/MAE/1h has IQR **0.0003** --
it collapses to a near-constant at that single cell while Linear QR and kNN both
move.

## SHARPNESS -- empty, and that is the result

| number | M/A |
|---|---|
| cells with a reportable pinball ratio | **0 of 80** |

Pinball is only comparable among calibrated models, and none are. Every ratio
would have carried a day-clustered 95% interval; none was computed because no
cell qualified. The interval machinery is verified: climatology against itself
returns exactly 100.00% with a degenerate interval, and a perturbed band returns
100.01% [99.94, 100.07].

## STRUCTURAL CONSTRAINTS -- enforced, not gated

Share of (episode, horizon, quantile) predictions that enforcement MOVED:

| population / direction | model | M/A | quantile enforce | horizon enforce |
|---|---|---|---|---|
| ALL / MAE | Climatology | M | 0.000% | 0.000% |
| ALL / MAE | Linear QR | M | 0.000% | 0.002% |
| ALL / MAE | QTREE | M | 0.000% | **0.624%** |
| ALL / MAE | kNN | M | 0.000% | 0.000% |
| ALL / MFE | QTREE | M | 0.000% | **0.372%** |
| TRENDING / MAE | QTREE | M | 0.000% | **0.664%** |
| TRENDING / MFE | QTREE | M | 0.000% | **0.443%** |

Quantile crossing is 0.000% for every model in the final predictions.
Climatology and kNN are 0.000% on both axes and that is structural, not luck:
`np.quantile` is non-decreasing in q, and the quantile of a running maximum is
non-decreasing in k. Independent per-horizon fits have no such guarantee, which
is why QTREE moves.

## CORRECTED IN FLIGHT -- a rule that could not admit a conditional model

| number | why |
|---|---|
| the previous run's "2 of 80 pass, no conditional model admissible" | **WITHDRAWN.** The admissibility rule keyed structural violations by (population, direction, model) with NO horizon, counted them across all five horizons at once, and required exactly zero for every individual cell. One violation anywhere disqualified all five horizons of that model. Each horizon is an INDEPENDENT fit, so nothing forces the 10h fit above the 5h fit on a given episode and cross-horizon violations are normal behaviour. Climatology cannot violate either constraint, so the rule failed every conditional model BY CONSTRUCTION. It would have retired the feature set on an artifact. Measured on val: QTREE/MAE 7,060 monotonicity violations of 385,060 (1.833%) and 8 crossings (0.002%). |
| climatology fitted on `ctx["fit"]` (train+val, 41,936 rows) | **CORRECTED to train only, 22,683 rows.** It was the denominator of every sharpness ratio while seeing 84% more data than the models it was benchmarked against. Climatology has no iteration count to choose, so it had no legitimate use for val. |
| the baseline-transfer diagnostic on the fit block after that change | **CORRECTED.** It disagreed with the model it explains -- 0.265 against 0.262 at ALL/MAE/0.5h. Both now read train. |
| the sharpness ratio as a bare float | **CORRECTED.** Every coverage number carried a day-clustered interval while the one number that gets quoted carried none. Now bootstrapped over `sp.boot` from the stored predictions, no refit. |
| the 1-minute target's monotonicity guard | **CORRECTED.** It compared with `< -1e-12`, which is False for NaN, so an all-NaN window (nanmax of all-NaN is NaN) passed silently into every model. Finiteness is now asserted FIRST, and empty windows are refused at source. |
| the cell count | **ADDED.** 80 cells, and the chance arithmetic: 5 interval checks at 95% means a perfectly calibrated cell clears the aggregate screen only 77.4% of the time, so ~18 of 80 fail on chance alone. **This screen errs toward FALSE FAILURE**, not false discovery. |

## Two asymmetries that remain, both conservative, both now stated in the output

| number | M/A |
|---|---|
| counted slices: climatology 10, conditional models 60 | M |
| realized-magnitude decile slices failing, every model | M, 46-50 of 50 |

A constant predictor has no predicted-magnitude spread, so that slice family is
skipped for climatology -- legitimate, but it means climatology faces an easier
screen. Printed per cell as `const pred: no predicted-decile slice`.

Realized-magnitude slicing is **computed and never counted**. Conditioning
coverage on the realized target is mechanically monotone: on climatology,
MAE/10h/q50 it is exactly `[1, 1, 1, 1, 1, 0.316, 0, 0, 0, 0]`. A perfectly
calibrated model fails it, so counting it would be a criterion rigged to fail.
The predicted-magnitude decile is the direct equivalent of the slicing that
caught the earlier CRPS failure, and that one IS counted.

## This run uses 30-MINUTE CLOSES

The true envelope is strictly worse: the worst point inside a bar is never
observed. Earlier work puts the understatement at roughly 0.3 sigma, one-sided,
scaling with volatility. **Climatology is biased the same way**, so the
comparative numbers should be largely unaffected. That is an ASSUMPTION (A),
stated and not corrected for. The 1-MINUTE RERUN is what tests it.

## 1-MINUTE RERUN -- DEFERRED as of 2026-10-10, blocked on data

| number | M/A |
|---|---|
| instruments with some 1-minute history | M, 212 of 212 |
| instruments reaching back to the episode start 2024-09-18 | **M, 1 of 212** |
| earliest 1-minute start across instruments | M, 2024-04-21 |

The path is written and aborts with that coverage report rather than running on
partial data. Nothing is forward-filled or interpolated. It also carries the
three additions the 1-MINUTE RERUN requires: the assertion that the 1-minute path reproduces
the 30-minute closes exactly at the 30-minute marks, the bar-label offset (a 30m
bar labelled T closes at the 1m bar labelled **T+29**), and per-episode
missing-minute counts.

## Known duplication, not fixed in this pass

The GBDT val-selection loop now lives in `envelope.py` rather than `harness.py`.
That is how four copies of the harness started last time. Folding it in properly
means giving it a numeric anchor in `validate_dislocation_harness.py` the way
`fit_predict` has, which is its own piece of work. Do it before a second script
needs it.

---

# HALVES ANALYSIS — held-out split and isotonic transfer, 2026-10-11

M = measured from data.  A = assumed / typed by me as an input.

Run tag: **HALVES / 30m**. Saved log `logs/envelope_run2_30m.log` (1,021 lines, 757s).
Every row is tagged by population and held-out half.

**NO REFIT.** Every prediction is run 1's, cached at
`research/datasets/envelope_preds_30m.npz` (19.2MB, post-enforcement). The fits
are deterministic — seeded split, `random_state=0` trees, an LP solver, exact
kNN — verified by reproducing run 1's logged QTREE spread at ALL/MAE k=1
(0.0246) and k=2 (0.0003) to 4dp before trusting the cache.

**THE DISCIPLINE BEND, RECORDED.** The held-out block had its one scoring touch
in run 1. This is the SECOND touch, taken deliberately to test whether the run-1
miscalibration is a stable offset or a moving target. The isotonic map is fitted
on Held Out 1 and tested only on Held Out 2, so the transfer claim is not scored
on its own fitting set. A third touch needs a better reason than this one.

## The halves

| number | M/A |
|---|---|
| HO1: 2026-07-18 -> 2026-08-25, 39 days, 8,200 rows | M |
| HO2: 2026-08-26 -> 2026-10-04, 40 days, 9,864 rows | M |
| boundary `2026-08-26`, matches the brief exactly | A |

## HEADLINE 1 — the drift is CONCENTRATED IN HO2, unanimously

| number | M/A |
|---|---|
| mean calibration gap, HO1 | **M, 1.06pp** |
| mean calibration gap, HO2 | **M, 3.05pp** |
| cells where HO2 is worse than HO1 | **M, 80 of 80** |

Not one cell of eighty has its worse half in HO1. The run-1 drift was not steady
across the window; it is almost entirely the back half. Mean gap by horizon:

| horizon | M/A | HO1 | HO2 | HO2 recalibrated |
|---|---|---|---|---|
| 0.5h | M | 0.86 | 1.35 | 0.77 |
| 1h | M | 1.00 | 2.09 | 1.40 |
| 2h | M | 0.98 | 3.26 | 2.52 |
| 5h | M | 1.19 | 4.22 | 3.31 |
| 10h | M | 1.29 | 4.33 | 3.20 |

HO1's gap barely moves with horizon (0.86 -> 1.29). HO2's more than triples
(1.35 -> 4.33). Worst single cell: TRENDING/MFE/kNN/5h at 5.45pp on HO2 against
1.19pp on HO1.

## HEADLINE 2 — THE SKILL IS SMALL, POSITIVE AND REPLICATED

This is what run 1's pass/fail headline hid completely.

| number | M/A |
|---|---|
| conditional cells with POSITIVE skill on BOTH halves | **M, 58 of 60** |
| conditional cells with negative HO2 skill | M, 2 of 60 |

Best cell, ALL / MFE / Linear QR / 10h:

| half | M/A | pinball skill vs climatology |
|---|---|---|
| HO1 | **M** | **+4.13% [+3.04, +5.13]** |
| HO2 | **M** | **+3.33% [+2.44, +4.41]** |

Both intervals exclude zero and the two halves agree. Plainly: sizing a decision
off this instead of doing nothing helps by about 3-4%, and that held up on two
independent 40-day blocks. QTREE (+3.79 / +3.18) and kNN (+3.45 / +2.84) land in
the same place at the same cell, so it is not one model's artifact.

**MFE is more describable than MAE.** At ALL / Linear QR / 10h, MFE skill is
+4.13 / +3.33 against MAE's +1.62 / +2.06. The favourable-excursion envelope
carries more signal than the adverse one.

The only two negative cells, both TRENDING/MAE/Linear QR, and both tiny:

| cell | M/A | HO1 skill | HO2 skill |
|---|---|---|---|
| TRENDING MAE Linear QR 1h | M | +0.95 | **-0.04** |
| TRENDING MAE Linear QR 5h | M | +1.35 | **-0.07** |

## HEADLINE 3 — the miscalibration has a STABLE SIGN and a DRIFTING SIZE

Coverage direction is consistent across halves, which is why a correction has
anything to grip. ALL / Linear QR / 10h, actual coverage against nominal
5/25/50/75/95:

| cell | half | M/A | q5 | q25 | q50 | q75 | q95 |
|---|---|---|---|---|---|---|---|
| MAE | HO1 | M | 4.1 | 26.7 | 52.5 | 76.4 | 95.5 |
| MAE | HO2 | M | 5.4 | 30.8 | 57.9 | 80.8 | 96.6 |
| MFE | HO1 | M | 3.6 | 22.2 | 46.0 | 73.2 | 94.2 |
| MFE | HO2 | M | 3.2 | 18.7 | 43.0 | 71.7 | 94.6 |

MAE OVER-covers in both halves and more so in HO2. MFE UNDER-covers in both and
more so in HO2. The sign never flips; only the magnitude grows.

## Isotonic transfer — a consistent direction, NOT a demonstrated effect

| number | M/A |
|---|---|
| cells where recalibration improved HO2's point-estimate gap | M, 76 of 80 |
| share of the HO2-over-HO1 excess removed, on the means | M, **41%** |
| cells where the before/after intervals are **indistinguishable** | **M, 80 of 80** |
| cells labelled CLOSED | **M, 0** |
| cells labelled not closed | **M, 0** |

**READ THIS CAREFULLY AND DO NOT OVERSTATE IT.** The point estimates improve
almost everywhere and remove about 41% of the excess. But every one of the
eighty before/after comparisons has overlapping day-clustered intervals, so at
this sample size **no cell can be declared either closed or not closed.** The
correct statement is: a consistent direction of improvement with no demonstrated
effect. Anything stronger than that is not supported by these intervals.

Four cells got worse under recalibration, all Climatology, all small: ALL/MAE 2h
(2.17 -> 2.47), ALL/MAE 10h (3.19 -> 3.28), TRENDING/MAE 5h (3.83 -> 4.07),
TRENDING/MFE 2h (3.38 -> 3.40). A zero-capacity baseline has no per-episode
structure for a per-episode map to exploit.

Best single transfer: ALL/MFE/Linear QR/10h, 3.77pp -> 1.89pp.

## Pass/fail — DEMOTED, and it still says nothing

| number | M/A |
|---|---|
| cells passing the run-1 screen on the full held-out block | M, **0 of 80** |

Identical to run 1. The screen is 5 interval checks at 95%, so a perfectly
calibrated cell clears it only 77.4% of the time and ~18 of 80 fail on chance
alone. A binary verdict on that cannot separate a 1.06pp gap from a 5.45pp one,
which is the whole reason the gap and the skill tables now lead and this sits in
an appendix.

## What the HALVES ANALYSIS changes about the first run's conclusion

| claim | status |
|---|---|
| "0 of 80 cells pass calibration" | still true, and still uninformative |
| "the description is not trustworthy on this block" | **TOO BLUNT.** It is well calibrated on HO1 (1.06pp mean gap) and poorly on HO2 (3.05pp). The block is not uniform. |
| "the cause is the period, not the features" | **SUPPORTED AND SHARPENED.** Climatology (zero capacity) and QTREE (most flexible) miss by similar amounts in the same direction, and the damage is 80/80 in the back half. |
| "the features describe something, correctness unestablished" | **UPGRADED.** 58 of 60 conditional cells show positive skill on BOTH halves; the best is +3 to +4% with intervals excluding zero in each half separately. |

## An arithmetic error I made reading this table, recorded so it is not repeated

My first aggregation of the summary table split on whitespace and treated the
model name as one field. `Linear QR` is TWO fields where `Climatology`, `QTREE`
and `kNN` are one, so every Linear QR row was shifted by one column and the
aggregates were wrong — they read HO1 1.63 / HO2 2.58 / ratio 1.59x and reported
0 negative-skill cells. Corrected by indexing from the END of the row
(`$(NF-4)` through `$NF`): HO1 1.06 / HO2 3.05, and 2 negative cells. The
published numbers above are the corrected ones.

---

# Drift recurrence track, 2026-10-11 — `logs/drift_recur_30m.log` (saved)

Climatology only, three historical cuts, ALL population. Asks whether the
near/far calibration drift found at the 2026-07-18 cut recurs elsewhere in
history. **This track never reads the block the halves analysis scored** — every
test window ends before 2026-07-18, asserted three ways below.

NAMING. "Run 2" MEANT two different things earlier in this file: the deferred
1-minute rerun (line ~515) and the held-out-halves analysis (line ~540). This
track calls them the **1-MINUTE RERUN** and the **HALVES ANALYSIS** and numbers
nothing. The sections above were renamed to match on 2026-10-11.

## Design — derived, not chosen

| number | M/A |
|---|---|
| earliest admissible cut `2025-05-27` = episode day #251 | M, exactly 250 episode days precede it |
| latest admissible cut `2026-04-29` = 80 episode days before `2026-07-18` | M |
| window 337 days, spacing 150 days -> **3 cuts**: `2025-05-27`, `2025-10-24`, `2026-03-23` | M |
| a 4th cut at 150 needs 3 gaps = 450 days against 337; would land `2026-08-20`, 113 days past the latest admissible cut | M |
| 4 cuts DO fit at 112-day spacing; 113 misses by 2 days. Neither is "roughly 150 apart" | M |
| MIN_TRAIN_DAYS 250, HALF_DAYS 40, MIN_HALF_ROWS 1,000 | **A**, typed from the brief |

| cut | train days | train rows | near rows | far rows | q05 SE near/far |
|---|---|---|---|---|---|
| 2025-05-27 | 250 | 5,391 | 1,138 | 1,569 | 0.65 / 0.55 pp |
| 2025-10-24 | 400 | 11,238 | 2,906 | 3,260 | 0.40 / 0.38 pp |
| 2026-03-23 | 550 | 24,382 | 4,610 | 6,342 | 0.32 / 0.27 pp |

## The three audits

| number | M/A |
|---|---|
| rows scored with `day >= 2026-07-18` | **M, 0** (must be 0) |
| rows shared between any two cuts' test windows | **M, 0** |
| train rows whose 10.5h outcome window crosses the cut | M, 5 / 18 / 29 = **0.09%–0.16%** |

The crossing count is why no embargo is applied. The reason is the *magnitude*,
not the model class: an unconditional quantile is still a sample estimate, and
contamination pulls it toward near-half conditions — which would *inflate*
far-minus-near, the direction of the hypothesis. At 0.1% it cannot move a
quantile. For a conditional model the same shortcut would not be safe.

## Precision — no cut can resolve the effect

| cut | median far−near CI width | status |
|---|---|---|
| 2025-05-27 | M, 3.24 pp | UNDERPOWERED |
| 2025-10-24 | M, 3.32 pp | UNDERPOWERED |
| 2026-03-23 | M, 2.54 pp | UNDERPOWERED |

The effect being chased is **1.99pp** (halves analysis, 3.05 − 1.06, quoted from
line ~571, not recomputed). Every cut's interval is wider than the whole effect,
so **0 of 3 cuts are decisive** and none votes on the majority. The screen and
its threshold were written before the run.

## The gap table — mean |actual − nominal| over the 5 levels, pp

All M. Day-clustered 95% intervals. `sign[n/5]` = how many of the five levels
miss that way. OVER = envelope too wide.

| cut | dir | h | near | [CI] | far | [CI] | far−near | [CI] | near sign | far sign |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-05-27 | MAE | 0.5h | 1.72 | [0.91,3.09] | 1.43 | [0.68,3.17] | −0.28 | [−1.86,+1.38] | UNDER[2/5] | OVER[5/5] |
| 2025-05-27 | MAE | 1h | 1.61 | [0.87,3.24] | 1.07 | [0.58,2.58] | −0.54 | [−2.30,+1.05] | UNDER[2/5] | OVER[2/5] |
| 2025-05-27 | MAE | 2h | 1.75 | [0.88,3.33] | 0.89 | [0.52,2.59] | −0.86 | [−2.21,+0.80] | UNDER[2/5] | OVER[3/5] |
| 2025-05-27 | MAE | 5h | 1.09 | [0.60,2.55] | 1.17 | [0.47,3.01] | +0.08 | [−1.37,+1.76] | UNDER[3/5] | UNDER[2/5] |
| 2025-05-27 | MAE | 10h | 0.88 | [0.61,2.66] | 0.76 | [0.51,2.84] | −0.12 | [−1.54,+1.83] | UNDER[3/5] | UNDER[1/5] |
| 2025-05-27 | MFE | 0.5h | 1.72 | [0.91,3.09] | 1.43 | [0.68,3.17] | −0.28 | [−1.86,+1.38] | OVER[3/5] | UNDER[0/5] |
| 2025-05-27 | MFE | 1h | 2.18 | [1.12,3.46] | 1.46 | [0.82,3.32] | −0.72 | [−2.31,+1.11] | OVER[3/5] | UNDER[0/5] |
| 2025-05-27 | MFE | 2h | 2.25 | [1.58,3.58] | 1.06 | [0.65,2.89] | −1.18 | [−2.47,+0.77] | OVER[3/5] | UNDER[0/5] |
| 2025-05-27 | MFE | 5h | 1.25 | [0.87,3.00] | 0.76 | [0.38,2.77] | −0.49 | [−1.95,+1.24] | OVER[3/5] | UNDER[0/5] |
| 2025-05-27 | MFE | 10h | 1.04 | [0.72,2.75] | 1.26 | [0.59,3.11] | +0.22 | [−1.40,+1.73] | OVER[2/5] | UNDER[2/5] |
| 2025-10-24 | MAE | 0.5h | 2.11 | [0.90,4.00] | 1.19 | [0.79,2.45] | −0.92 | [−2.53,+0.79] | UNDER[1/5] | OVER[3/5] |
| 2025-10-24 | MAE | 1h | 1.58 | [0.83,3.15] | 0.67 | [0.53,1.89] | −0.90 | [−2.20,+0.49] | UNDER[1/5] | OVER[2/5] |
| 2025-10-24 | MAE | 2h | 1.30 | [0.64,2.79] | 0.83 | [0.45,1.92] | −0.46 | [−1.95,+0.81] | UNDER[1/5] | UNDER[2/5] |
| 2025-10-24 | MAE | 5h | 1.23 | [0.55,2.78] | 0.33 | [0.27,2.01] | −0.90 | [−2.09,+0.73] | UNDER[1/5] | OVER[5/5] |
| 2025-10-24 | MAE | 10h | 0.86 | [0.57,2.48] | 1.36 | [0.45,3.03] | +0.49 | [−1.31,+1.99] | OVER[2/5] | OVER[5/5] |
| 2025-10-24 | MFE | 0.5h | 2.11 | [0.90,4.00] | 1.19 | [0.79,2.45] | −0.92 | [−2.53,+0.79] | OVER[4/5] | UNDER[2/5] |
| 2025-10-24 | MFE | 1h | 1.79 | [0.75,4.01] | 0.99 | [0.50,2.26] | −0.80 | [−2.77,+0.94] | OVER[4/5] | UNDER[2/5] |
| 2025-10-24 | MFE | 2h | 1.33 | [0.85,3.26] | 1.25 | [0.56,2.65] | −0.08 | [−2.04,+1.57] | OVER[3/5] | UNDER[1/5] |
| 2025-10-24 | MFE | 5h | 1.37 | [0.75,2.91] | 2.47 | [0.66,4.71] | +1.11 | [−1.20,+3.28] | OVER[3/5] | UNDER[0/5] |
| 2025-10-24 | MFE | 10h | 0.99 | [0.65,2.91] | 2.18 | [0.56,4.62] | +1.19 | [−1.42,+3.42] | UNDER[2/5] | UNDER[0/5] |
| 2026-03-23 | MAE | 0.5h | 1.30 | [0.79,2.14] | 1.54 | [1.11,2.33] | +0.24 | [−0.67,+1.19] | UNDER[2/5] | UNDER[1/5] |
| 2026-03-23 | MAE | 1h | 1.05 | [0.47,2.07] | 1.53 | [1.06,2.21] | +0.48 | [−0.70,+1.40] | UNDER[1/5] | UNDER[2/5] |
| 2026-03-23 | MAE | 2h | 0.91 | [0.41,2.40] | 1.42 | [0.93,2.06] | +0.52 | [−1.08,+1.46] | UNDER[1/5] | UNDER[2/5] |
| 2026-03-23 | MAE | 5h | 0.88 | [0.32,2.78] | 0.98 | [0.62,1.76] | +0.10 | [−1.78,+1.09] | UNDER[0/5] | OVER[3/5] |
| 2026-03-23 | MAE | 10h | 0.79 | [0.35,2.70] | 0.59 | [0.41,2.09] | −0.19 | [−1.80,+1.19] | UNDER[1/5] | UNDER[3/5] |
| 2026-03-23 | MFE | 0.5h | 1.30 | [0.79,2.14] | 1.54 | [1.11,2.33] | +0.24 | [−0.67,+1.19] | OVER[3/5] | OVER[4/5] |
| 2026-03-23 | MFE | 1h | 1.34 | [0.53,2.47] | 0.97 | [0.56,1.94] | −0.37 | [−1.71,+0.84] | OVER[4/5] | OVER[4/5] |
| 2026-03-23 | MFE | 2h | 1.16 | [0.53,2.57] | 0.80 | [0.63,1.66] | −0.35 | [−1.64,+0.83] | OVER[4/5] | OVER[2/5] |
| 2026-03-23 | MFE | 5h | 1.06 | [0.42,2.75] | 0.94 | [0.41,2.15] | −0.12 | [−1.94,+1.39] | OVER[4/5] | UNDER[1/5] |
| 2026-03-23 | MFE | 10h | 1.13 | [0.46,2.90] | 0.89 | [0.37,2.34] | −0.24 | [−2.18,+1.41] | OVER[3/5] | UNDER[1/5] |

### The 0.5h rows are 3 cells, not 6 — and that is arithmetic, not a bug

At k=1 the running maxima collapse: `MAE(1) = −MFE(1)` exactly. Climatology's
quantiles of `−X` are the negated, reversed quantiles of `X`, and the quantile
set {5,25,50,75,95} is symmetric, so **|actual − nominal| averaged over the five
levels is invariant under negation.** Hence 1.72/1.72, 2.11/2.11, 1.30/1.30 in
the near column and the same in the far. Verified on synthetic normals: gap
identical to 4 dp, signed bias exactly negated (+0.5000 / −0.5000 pp).

So the effective cell count is **27, not 30**, and the signed-bias columns at
0.5h are mechanically opposite rather than independently measured.

## The tallies

| criterion | M/A | all 30 cells | decisive cells |
|---|---|---|---|
| ORDERS — far gap > near gap | M | **10 of 30, 33.3%** | none exist |
| ORDERS* — far−near interval excludes zero | M | **0 of 30, 0.0%** | none exist |
| SIGN SAME — near and far agree | M | 12 of 30, 40.0% | none exist |
| AS BEFORE — MAE over / MFE under | M | **2 of 30, 6.7%** | none exist |
| GROWS — 10h gap > 0.5h gap | M | **2 of 12, 16.7%** | — |

| cut | ORDERS | SIGN SAME | AS BEFORE | vote |
|---|---|---|---|---|
| 2025-05-27 | M, 2/10 | 2/10 | 0/10 | abstains (underpowered) |
| 2025-10-24 | M, 3/10 | 3/10 | 2/10 | abstains (underpowered) |
| 2026-03-23 | M, 5/10 | 7/10 | 0/10 | abstains (underpowered) |

| number | M/A |
|---|---|
| MAE modal far-half sign across the 3 cuts | M, **both over and under — FLIPS** |
| MFE modal far-half sign across the 3 cuts | M, **both over and under — FLIPS** |

## VERDICT — the rule is ambiguous here and the ambiguity is not resolved

The script printed **UNDERPOWERED — NO VERDICT**, because 0 of 3 cuts are
decisive and its branches test that first.

**The rule as written in prose reaches a different label.** Its
CALENDAR-SPECIFIC condition is "ORDERS <= 50% of decisive cells **OR** the
MAE/MFE sign pattern flips between cuts". The sign-flip clause does not depend
on decisiveness, and it fired for both directions. In the prose ordering
CALENDAR-SPECIFIC is listed before UNDERPOWERED; in the code UNDERPOWERED is
tested first. **Both readings are from the same pre-committed rule and it does
not say which wins. This is a defect in the rule, recorded rather than resolved,
and nothing was edited after the numbers were seen.**

| reading | label | basis |
|---|---|---|
| code branch order | UNDERPOWERED — NO VERDICT | 0 of 3 cuts can resolve a 1.99pp effect |
| prose clause order | CALENDAR-SPECIFIC | the sign pattern flips between cuts, which no amount of power changes |

**The practical conclusion is the same under both: the adaptive correction is not
justified by this table.** What differs is whether recurrence was tested and
rejected, or never tested at all.

### What the point estimates say, stated separately from the verdict

Three things run *opposite* to the halves analysis, and none of them is a
null result:

- **ORDERS is 33.3%, not 50%.** In 20 of 30 cells the far half is *better*
  calibrated than the near half. The 2026-07-18 finding was the reverse.
- **AS BEFORE is 2 of 30.** The specific pattern — MAE over-covers, MFE
  under-covers — is essentially absent. At 2025-05-27 it is exactly inverted:
  MAE near under-covers at all five horizons, MFE near over-covers at all five.
- **GROWS is 2 of 12.** The gap mostly *shrinks* with horizon here (ratios
  0.38x–0.88x in ten of twelve), against 1.5x–3.2x in the halves analysis.

Read with care. Every interval is wide, ORDERS* is 0 of 30, the 27 effective
cells are not independent, and a tally of point estimates is not a test. This is
evidence against recurrence, not proof of absence.

## What this does to the halves analysis's conclusion

| claim | status |
|---|---|
| "the drift is concentrated in the back half, 80 of 80 cells" | still true **of that block**. Not reproduced at three earlier cuts. |
| "the sign never flips; only the magnitude grows" | **not reproduced.** Both directions' signs flip across these cuts. |
| "an adaptive correction is worth building" | **not supported.** No cut can resolve the effect, and the point estimates point the other way. |
| isotonic recalibration — "a consistent direction, no demonstrated effect" | untouched; this track fits nothing. |

---

# 1-MINUTE RERUN — matched 30m vs 1m, 2026-10-11 — `logs/envelope_match1m.log` (saved)

Run tag: **MATCH1M**. `envelope.py --stage match1m`, 1,259s, 333-line log.
Matched design: both target sources on the IDENTICAL rows, same split, same four
models, same day resamples. Only the target's bar resolution differs.

**The headline is the `1m − 30m` difference column, not the levels.** The two gap
columns and both skill columns are a THIRD look at rows already scored twice, so
they are confirmatory. The difference is a within-row paired contrast — identical
rows, split and resamples, only the target changing — so whatever the reuse did
to the levels it did to both sides of the subtraction equally.

## Population — rule B, and why

| rule | M/A | episodes | fit | held out | pairs | span |
|---|---|---|---|---|---|---|
| A neither leg at the backfill wall | M | 9,240 | 4,977 | 4,263 | 462 | 2025-07-11 → 2026-10-04 |
| **B each leg's 1m history spans the window — USED** | M | **53,757** | 35,693 | **18,064** | 3,000 | 2025-06-26 → 2026-10-04 |
| C both legs' 1m reaches their own listing date | M | 5,240 | 2,588 | 2,652 | 262 | 2025-09-05 → 2026-10-04 |

| number | M/A |
|---|---|
| instruments with a 1-minute file | M, 212 of 212 |
| instruments whose 1m begins at the backfill wall 2025-06-26/27 | M, **131**; 81 reach further back |
| split actually used | M, train 22,645 / val 13,048 / **held out 18,064**, 79 held-out days |

Rule A was the brief's. It was rejected on measurement: 46% of it is held out
against 30% of the full set, and its 462 pairs are selected by which instruments
were backfilled first. Rule B's exclusion is purely temporal, keeps all 3,000
pairs, and its held-out arm is **exactly the 18,064 rows the first run scored**.

**B is a SPAN test, not a presence test**, so its interior gaps were measured
before it was adopted, not inferred from the mask:

| number | M/A |
|---|---|
| missing minutes across rule B | M, **192 of 32,307,957 = 0.0006%** |
| episodes with no missing minute | M, 53,750 of 53,757 |
| episodes affected / deepest gap | M, **7** / 41 minutes, none above 60 |

## The 30-minute arm reproduces run 1 — the sanity check, and it passes

| cell | 30m arm here | the HALVES ANALYSIS |
|---|---|---|
| MFE / Linear QR / 10h skill | M, **+3.77%** [+3.03, +4.44] | HO1 +4.13%, HO2 +3.33% (pooled ≈ 3.7%) |

Fitted on 22,645 train rows against run 1's 22,683, scored on the identical
18,064. A 30-minute level far from run 1's would have meant this stage was
broken; it lands between the two halves where it should.

## Structural correctness — enforced

| number | M/A |
|---|---|
| quantile crossings, all 16 (source, direction, model) blocks | M, **0.000%** |
| horizon enforcement, QTREE | M, 0.158% – 0.679% |
| horizon enforcement, Linear QR | M, 0.000% – 0.002% |
| horizon enforcement, Climatology and kNN | M, 0.000% (cannot violate) |

## The two 1-minute correctness checks — and the tolerance that was wrong

| number | M/A |
|---|---|
| max \|1m path − 30m close\| at the 21 marks | M, **3.314e-06** over 1,128,893 comparisons |
| as a fraction of its allowed budget (8 float32 ulps) | M, **0.062** — must be < 1 |
| 1-minute ≥ 30-minute violations | M, **0** |
| deepest shortfall / its budget fraction | M, −9.374e-07 / **0.062** |

**BOTH CHECKS ABORTED FIRST TIME AND BOTH MISDIAGNOSED THE CAUSE.** Two separate
precision errors, recorded because the abort messages sent the reader hunting a
bar-label bug that did not exist:

1. **The minute grid was float32.** The spread divides by `meta.sigma`, min
   1.79e-03, so float32's ~1e-7 relative error lands at ~3e-4. Reproduction read
   1.451e-04 against a 1e-6 threshold; dominance found 2,789 violations as deep
   as −5.7e-05. Fixed by building the grid in float64 — 985MB for 212
   instruments. Loosening the tolerances instead would have turned the dominance
   check from an exact structural guarantee into a precision floor.
2. **`disloc.npz` stores `outcomes` as float32, and |Y| reaches 96.1**, where
   float32 spacing is 7.6e-06. So the 30-minute reference carries ~1e-05 of its
   own error and the float64 1-minute path is MORE precise than the thing it is
   checked against. A fixed 1e-6 threshold was unreachable by construction. Both
   tolerances are now per-element, in float32 ulps at the compared magnitude.
3. **A third error introduced by fixing the second.** Scaling the dominance
   tolerance by the TARGET's magnitude gives a denormal when the target is near
   zero; the reported ratio came out 1.1e+30. The target is a max of differences
   of `Y`, so its error is set by max\|Y\| over the window, not by the size of
   the difference. Fixed, plus a 1e-9 absolute floor under every ulp budget.

## The understatement — twice what this project assumed

| direction | h | M/A | mean add | mean 30m | larger by |
|---|---|---|---|---|---|
| MAE | 10h | M | **+0.681 σ** | 2.119 | **32.1%** |
| MFE | 10h | M | **+0.457 σ** | 2.053 | **22.3%** |

The figure carried in `envelope.py` for months was "roughly 0.3 sigma,
one-sided". It is 0.46 to 0.68 sigma at 10 hours. **Ignore the 0.5h row of that
table**: at k=1 the 30-minute target is a SINGLE observation against the minute
target's thirty, so that comparison is structurally extreme rather than
informative. The same caveat applies to the eight 0.5h gap cells below.

## THE RESULT — the fix helps MFE and hurts MAE, and the split is perfect

| number | M/A |
|---|---|
| cells where the 1-minute gap is smaller (point estimate) | M, 20 of 40 |
| cells where the paired interval excludes zero on the better side | M, **16 of 40** |

**The 20 of 40 is not a null and reading it as one would be wrong.** It is the
20 MFE cells. The split by direction is exact:

| direction | cells | gap direction | intervals excluding zero |
|---|---|---|---|
| **MAE** | 20 | **GROWS — all 20** | **20 of 20** |
| **MFE** | 20 | **SHRINKS — all 20** | 16 of 20 |

The four MFE cells whose intervals include zero are three of the four 0.5h cells
plus MFE/1h/Climatology (−0.40 [−0.76, +0.03]). Excluding the structurally
extreme 0.5h rows: MAE 16 of 16 grow, MFE 15 of 16 shrink.

### Paired gap difference, 1m − 30m, in pp — selected

| dir | h | model | 30m gap | 1m gap | 1m − 30m | [95% CI] |
|---|---|---|---|---|---|---|
| MAE | 1h | kNN | 1.70 | 2.78 | **+1.07** | [+0.52, +1.64] |
| MAE | 2h | kNN | 2.15 | 3.15 | +1.00 | [+0.54, +1.44] |
| MAE | 10h | Linear QR | 2.98 | 3.59 | +0.61 | [+0.23, +0.89] |
| MFE | 1h | kNN | 1.71 | 0.97 | **−0.73** | [−1.05, −0.44] |
| MFE | 2h | Linear QR | 2.10 | 1.42 | −0.69 | [−0.94, −0.42] |
| MFE | 5h | Linear QR | 2.89 | 2.34 | −0.55 | [−0.81, −0.30] |
| MFE | 10h | Linear QR | 2.79 | 2.41 | −0.38 | [−0.57, −0.21] |

### One mechanism, opposite consequences — coverage at 10h

| dir | model | src | q5 | q25 | q50 | q75 | q95 |
|---|---|---|---|---|---|---|---|
| MAE | Climatology | 30m | 4.5 | 28.1 | 53.8 | 78.0 | 95.9 |
| MAE | Climatology | 1m | 5.8 | 29.0 | 54.4 | 78.5 | 96.2 |
| MFE | Climatology | 30m | 4.1 | 20.9 | 45.3 | 72.0 | 94.4 |
| MFE | Climatology | 1m | 4.2 | 21.3 | 45.8 | 72.5 | 94.5 |

**The 1-minute target moves held-out coverage UP in both directions.** MAE was
already OVER-covering, so moving up takes it further from nominal. MFE was
UNDER-covering, so moving up takes it toward nominal. That is the sign pattern
the HALVES ANALYSIS established — MAE over, MFE under, sign stable — and it is
what makes a single uniform correction help one direction and hurt the other.
The shift is larger for MAE (~+1.0 to +1.3pp at q5) than MFE (~+0.1 to +0.5pp),
tracking the larger understatement on that side (+0.681 σ against +0.457 σ).

## Skill — better on the 1-minute target everywhere, and much better for MFE

LEVELS, confirmatory only. Both columns carry intervals; the columns are NOT
differenced because they score different targets against different climatologies.

| dir | h | model | 30m skill | 1m skill |
|---|---|---|---|---|
| MFE | 1h | QTREE | +2.05% [+1.57,+2.59] | **+4.88% [+3.96,+5.76]** |
| MFE | 2h | Linear QR | +2.92% [+2.29,+3.51] | **+5.23% [+4.32,+6.27]** |
| MFE | 10h | Linear QR | +3.77% [+3.03,+4.44] | +4.94% [+4.15,+5.72] |
| MAE | 10h | Linear QR | +2.02% [+1.44,+2.76] | +2.66% [+2.02,+3.48] |

| number | M/A |
|---|---|
| conditional cells where 1m skill exceeds 30m skill (point estimate) | M, **30 of 30** |
| MFE cells where the two intervals are DISJOINT | M, 12 of 15 (the 3 overlapping are all 10h) |
| MAE cells where the two intervals are disjoint | M, **0 of 15** |

**DO NOT QUOTE A RATIO HERE.** No paired contrast between the skill columns was
computed, so "+4.88 against +2.05" is not a measured difference — two
non-overlapping intervals on two different targets do not license a paired claim.
The defensible statement: on the 1-minute target the features describe the MFE
envelope better than they describe the 30-minute-close envelope, by an amount
this run indicates strongly and did not measure.

## What this changes

| claim | status |
|---|---|
| "the understatement is roughly 0.3 sigma" | **WRONG. 0.46–0.68 σ at 10h.** Docstring corrected. |
| "climatology is biased the same way, so comparative skill should be largely unaffected" | **NOT NEUTRAL.** Climatology's own gap moves +0.51pp (MAE 10h) and −0.28pp (MFE 10h) with intervals excluding zero. The bias is shared in direction, not in effect. |
| "MFE is more describable than MAE" (HALVES ANALYSIS, +4.13 vs +1.62) | **STRENGTHENED.** On the 1-minute target MFE skill is +4.2 to +5.2% at every horizon against MAE's +1.1 to +2.7%. |
| the 1-minute rerun is DEFERRED and blocked | **CLOSED** for 53,757 of 60,000 episodes. The remaining 6,243 are pre-wall and permanently unmeasurable. |

## What it does NOT settle

The fit block loses its first nine months to the backfill wall, so nothing here
describes the envelope over the whole history. The 6,243 excluded episodes cannot
be recovered — the exchange does not serve those minutes. And every level in this
run is a third look at twice-scored rows; only the paired difference columns are
new measurement.

---

# GEV parametric envelope — BUILT AND DROPPED, 2026-10-11

Tag: **GEV**. No log: the family was withdrawn before any run, on a structural
finding, not on a score.

The extreme-value argument for Fréchet (ξ > 0) is about the **upper** tail and it
is sound. The failure is the **lower** tail. Fréchet's support has a floor at
μ − σ/ξ that every training row must clear, and MAE/MFE are deliberately
**unclamped** — clamping put ~45% of the k=1 mass at exactly 0 — so their lower
tails hold the large moves in the other direction.

| train-only lower tail, σ | M/A | min | p0.1 | p1 | median |
|---|---|---|---|---|---|
| 30m MFE 0.5h | M | **−61.30** | −18.88 | −4.29 | +0.07 |
| 30m MFE 10h | M | −17.93 | −7.15 | −2.45 | +1.55 |
| 30m MAE 0.5h | M | −32.97 | −6.66 | −2.91 | −0.07 |
| 1m MFE 0.5h | M | −21.05 | −2.59 | −0.45 | +0.47 |
| 1m MAE 10h | M | −5.44 | −1.29 | −0.33 | +1.81 |

One row at −61σ drags the floor down to it, and with log-σ linear in the
features that widens the envelope for every episode. A reviewer fitted on train
and scored on **val** — the iteration-count block, otherwise never scored — and
found 30m MFE 0.5h putting 0.3% of val below q5 and 99.6% below q75, with the
shape fallback firing in 4 of 8 cells. Those val figures are the reviewer's,
recorded here as a diagnostic, not as a result of this project's scoring.

The synthetic recovery test (μ/σ/ξ 1.30/0.80/0.37 → 1.288/0.789/0.3707) passed
and **could not have caught this**: its draws had no lower outliers.

**DECIDED 2026-10-11: DROPPED.** The code was removed from `envelope.py`; this
section is the record. Three reasons:

- Its only argument was extreme-value theory, which licenses Fréchet for a
  **clamped** running maximum. Clamping was rejected for a measured reason (54.6%
  of MAE mass at zero, vacuous low quantiles). Without the theory, an
  unbounded-tail family is just another parametric curve, and QTREE and kNN
  already fit the shape without assuming one.
- A sixth learner adds ten cells per source and more comparisons without a new
  question, and the measured limit here is that dispersion cannot move the score;
  only the centre does.
- The phase asks whether five features describe how far the spread travels. A
  better tail family does not move that question.

If tail modelling ever becomes the question, the clean version is a
peaks-over-threshold fit on the **upper** tail only, where the argument actually
applies. That is a separate plan item, not a replacement here.

# Cache and refit corrections, 2026-10-11

| number | M/A |
|---|---|
| CQR refit vs cache, OLD one-pass comparison, worst per QTREE group | M, 5.88 / 1.98 / **14.49** / 3.08 σ — all four groups disagree |
| same, NEW two-pass comparison | M, **0.000e+00** in all four |
| Climatology and kNN refit vs cache, two-pass | M, 0.000e+00 in all eight groups |
| `envelope_preds_match1m.npz` | M, 80 keys, no fingerprint → LEGACY; verifiable, worst disagreement 0.0 |

The old CQR check applied only the quantile pass while the cache had been
written after both; it would have aborted on every run and advised deleting a
correct cache. The disagreement was not rounding — up to 14.5σ, where horizon
enforcement lifted a QTREE prediction whose shorter-horizon fit exceeded its
longer one.

# Dependence — the 30m/0.5h identity, 2026-10-11

| number | M/A |
|---|---|
| max\|MAE + MFE\| at 30m, k=1, all rows | M, **0.00e+00** — MAE is exactly −MFE |
| same at 30m, k ≥ 2 | M, 39.1 – 92.9 |
| same at 1m, every horizon | M, 272.6 — no identity |

That cell would have printed CLEARS BAR on arithmetic alone. It is now detected
from the data and excluded from the decision.

---

# CQR on QTREE — calibrated on val, tested on HO1 and HO2, 2026-10-11

Tag: **CQR**. `envelope.py --stage cqr`, log `logs/envelope_cqr.log` (246 lines).
Population: the 53,757-episode 1-minute-measurable set, both target sources.
HO1 8,200 rows / 39 days, HO2 9,864 / 40, boundary 2026-08-26. Calibration block:
val, 13,048 rows, 2026-05-01 → 2026-07-17.

| number | M/A |
|---|---|
| QTREE refit vs cached held-out predictions, after two-pass enforcement | M, **0.000e+00** in all 20 cells |
| conformal widths, outer pair (5,95) | M, −0.086 to +0.0001 σ — almost all NEGATIVE: QTREE's raw intervals were slightly too wide on val and CQR tightens them |
| conformal widths, inner pair (25,75) | M, −0.036 to +0.0024 σ |
| median shift, MAE | M, **−0.013 to −0.156** σ, every cell negative |
| median shift, MFE | M, **+0.002 to +0.102** σ, every cell positive |
| q-axis reorder after CQR | M, 0.000–0.001% |
| h-axis reorder after CQR | M, 0.130–0.435% |

The median shifts carry the known sign pattern: MAE over-covers, so its median moves down; MFE under-covers, so its median moves up.

**RETRACTED: "this correction is mostly a location shift, not a change of width."** It does not follow from the code. `apply_cqr` moves **only q50** by the median shift; the other four levels move only by their pair's width. And the widths are not small next to the shifts — 30m MFE 5h: w(5,95) −0.086 against a shift of +0.071; 30m MAE 1h: −0.065 against −0.015. Every outer width is negative, so CQR **tightened every interval**. Which of the two carries the gap reduction is settled by the per-level breakdown below, not asserted.

## The guaranteed quantity — interval coverage — CANNOT ADJUDICATE

| number | M/A |
|---|---|
| raw (5,95) interval coverage, nominal 90% | M, HO1 89.5–91.9%, HO2 88.9–91.3% |
| raw (25,75) interval coverage, nominal 50% | M, HO1 49.3–51.2%, HO2 48.4–52.7% |
| cells with CQR coverage ≥ nominal | M, HO1 21 of 40, HO2 18 of 40 |

**The 21-vs-18 count is not evidence of anything, and the log line claiming it "IS the exchangeability failure" was wrong when I wrote it.** Raw interval coverage already sits within ~1pp of nominal. CQR moves it by tenths of a point. The table has **no intervals**. A strict ≥ count on numbers that close is near a coin flip.

The reason: the miscalibration this project measures is a **level shift** that pushes both ends of an interval the same way. Interval coverage barely registers that, and it is exactly what a symmetric two-sided correction is built to fix. The one block that matches the stated hypothesis cleanly: 1m MAE, outer pair. CQR is ≥ 90% on HO1 at all five horizons and 88.1–89.0% on HO2 at all five. Without intervals, that's a pattern, not a result.

## The 5-level gap — paired, and it runs AGAINST the stated hypothesis

| number | M/A |
|---|---|
| HO1: gap smaller after CQR, point estimate | M, 20 of 20 |
| HO1: paired interval excludes zero | M, **3 of 20** |
| HO2: gap smaller after CQR, point estimate | M, 18 of 20 |
| HO2: paired interval excludes zero | M, **13 of 20** |

| cell | M/A | raw | CQR | CQR − raw [95% CI] |
|---|---|---|---|---|
| 1m MAE 10h HO2 | M | 4.73 | 4.13 | −0.61 [−0.70, −0.52] |
| 1m MFE 10h HO2 | M | 3.12 | 2.56 | −0.56 [−0.65, −0.45] |
| 30m MFE 5h HO2 | M | 3.98 | 3.51 | −0.47 [−0.54, −0.38] |
| 1m MAE 1h HO1 | M | 1.98 | 1.49 | −0.49 [−0.56, −0.23] |

**Stated in advance:** the correction holds on HO1, which abuts val, and decays on HO2. **Measured:** the improvement is demonstrated on HO2 in 13 of 20 cells and on HO1 in only 3. Point-estimate sizes are similar in both halves, about −0.1 to −0.7pp. The hypothesis was wrong in the form it was written.

**UNVERIFIED, and withdrawn as an explanation:** "a val-fitted location shift helps most where the drift is largest". It rested on the retracted location-shift claim above. The per-level breakdown replaces it.

HO1 is already near-calibrated (raw gaps 0.35–2.0pp), and its intervals are wide and lopsided, e.g. −0.29 [−0.44, +0.40]. Near zero, |actual − nominal| folds over in the bootstrap, so the paired difference loses resolution. HO1 is therefore read on **signed** deviation, which does not fold — see the breakdown below.

## Against the isotonic result

| | isotonic (HALVES ANALYSIS) | CQR on QTREE |
|---|---|---|
| point estimates improved | 76 of 80 | 38 of 40 |
| improvement demonstrated (interval excludes zero) | **0 of 80** | **16 of 40** |

**What is demonstrated, worded to what was tested:** a correction fitted on val shrinks the 5-level calibration gap, in 16 of 40 cells by paired intervals excluding zero, against roughly 1 per half (2.5%) expected by chance. **CQR's guarantee itself is untested** — the interval-coverage table above cannot adjudicate. Isotonic never cleared even the gap test. Two caveats against reading that too broadly:

- The two use different populations (match1m against the full 30m set) and different model scope (QTREE only against all four models).
- The levels here are a later look at rows already scored. The CQR − raw differences are within-row contrasts, and those are the new measurement.

# MAE/MFE dependence — measured, 2026-10-11

Tag: **DEPENDENCE**. `dependence.py`, log `logs/dependence.log` (99 lines, 51s).
Model QTREE. PITs from the match1m cache, nothing refitted. QTREE's cached predictions were confirmed exact by CQR's refit check, 0.000 in all 20 cells.

| src | h | M/A | raw Spearman | conditional (PIT) Spearman [95% CI] |
|---|---|---|---|---|
| 30m | 0.5h | M | −1.0000 | −1.0000 — **IDENTITY, excluded** |
| 30m | 1h | M | −0.854 | **−0.860** [−0.868, −0.848] |
| 30m | 2h | M | −0.770 | −0.789 [−0.799, −0.776] |
| 30m | 5h | M | −0.677 | −0.716 [−0.729, −0.698] |
| 30m | 10h | M | −0.626 | −0.680 [−0.693, −0.665] |
| 1m | 0.5h | M | −0.591 | −0.661 [−0.677, −0.644] |
| 1m | 1h | M | −0.570 | −0.646 [−0.662, −0.625] |
| 1m | 2h | M | −0.552 | −0.635 [−0.652, −0.611] |
| 1m | 5h | M | −0.526 | −0.612 [−0.632, −0.584] |
| 1m | 10h | M | −0.513 | −0.607 [−0.624, −0.587] |

| number | M/A |
|---|---|
| non-identity cells clearing both bars (interval excludes zero AND \|ρ\| > 0.125) | M, **9 of 9** |
| HO1 vs HO2 | M, same sign and size in every cell, e.g. 1m 10h −0.619 / −0.594 |
| PIT boundary mass (exact 0 or 1) | M, 8.6–10.2% per series |

**The pre-committed rule says build.** Three readings matter before anyone does:

- **Conditioning made it stronger, in every cell.** This is what the raw-vs-PIT columns exist to show. Volatility, the positive mechanism, is what the features describe, so conditioning on them removes it. That leaves the shared-endpoint trade-off, the negative mechanism, more exposed.
- **It is strongest where a path has the fewest steps:** 30m/1h (k=2) at −0.86, decaying with horizon and with resolution. A large share is **path geometry** — a path cannot run far both ways and still end far one way — rather than market behaviour.
- **Geometry is not an artifact.** Unlike the k=1 identity, it is a real constraint on every path, and it is exactly what setting a stop and a target together has to respect. It does mean a copula would mostly be learning that geometry.

**DECIDED 2026-10-11: no copula in this phase.** The correlation and the geometry reading are this phase's finding. Nothing in the phase uses a joint distribution; most of what a copula would learn is path geometry statable in one sentence; and it serves the stop-and-target question, which lives in the strategy phase. The build belongs to that plan item.

# Cache stamp — REFUSED on an unreproduced kNN mismatch, 2026-10-11

| number | M/A |
|---|---|
| `--stage match1m` legacy verification, worst \|refit − cache\| | M, **8.388** (refused) |
| a diagnostic run right after, same code path | M, kNN 7.1–8.8 in all four groups; Climatology and QTREE 0.000 |
| four later reruns, including a verbatim rerun of that diagnostic | M, **0.000** everywhere |
| six fresh processes, hashes of rows / features / kNN neighbour sets | M, identical in all six; 0 rows off the cache |
| inputs between failing and passing runs | M, unchanged: datasets predate the cache, no 1m file modified after 12:55, no concurrent process |

Cause **not found**. Only kNN was affected, and the two failing runs disagree with each other in magnitude. The cache was **not** stamped. A check that fails intermittently on identical inputs is not cleared by rerunning it until it passes.

---

# CQR per-level breakdown, and the cache stamp, 2026-10-11

Tags: **CQR**, **CACHE**. Logs `logs/envelope_cqr.log`, `logs/envelope_match1m_stamp.log`.

## The cache is stamped

| number | M/A |
|---|---|
| legacy verification, worst \|refit − cache\|, all 12 groups / 60 cells | M, **0.000e+00** |
| evidence hashes before vs after the refit | M, identical — rows d44f98ff9b33, Ztr 5537bd6787e8, Zte c4fb641ffc3f, knn_sorted eb5efce82982, knn_raw 70450c9ef957, train 06f694eba6e7 |
| state changed during verification | M, nothing |
| fingerprint written | M, `9e332d92a2945b03…`; CQR confirmed the match on its own load |

The hashes match the six-process determinism test exactly. Stamping on a pass is sound, because the earlier failure mode could only produce false refusals: a 0.000 match across 60 cells cannot happen if the inputs differ. The two refusals earlier the same day remain unexplained. Any recurrence will now print which cell disagreed and whether process state moved.

## Where the gap reduction comes from — the median, entirely

Each level's change is |cov_CQR − q| − |cov_raw − q|, summed over the 20 cells of a half:

| half | level | M/A | mean change, pp | improves | worsens | share of the total reduction |
|---|---|---|---|---|---|---|
| HO1 | q5 | M | −0.136 | 4 | 0 | 8.2% |
| HO1 | q25 | M | +0.262 | 3 | 5 | −15.8% |
| HO1 | **q50** | M | **−1.649** | 4 | 0 | **99.9%** |
| HO1 | q75 | M | −0.071 | 6 | 1 | 4.3% |
| HO1 | q95 | M | −0.057 | 2 | 0 | 3.4% |
| HO2 | q5 | M | +0.134 | 4 | 5 | −9.7% |
| HO2 | q25 | M | +0.311 | 8 | **12** | −22.6% |
| HO2 | **q50** | M | **−1.793** | **16** | 0 | **130.2%** |
| HO2 | q75 | M | −0.042 | 9 | 7 | 3.1% |
| HO2 | q95 | M | +0.013 | 2 | 1 | −0.9% |

**The whole gap reduction is the median shift.** On HO1, q50 carries 99.9% of it and the four pair levels net to 0.1%. On HO2, q50 carries 130% and the widths net to **−30%**: on balance the tightening moved levels *away* from nominal, mostly at q25 (12 cells worse against 8 better).

The retracted claim, "mostly a location shift, not a change of width", **turns out true in effect**. It was unsupported when it was written and is measured now. That order matters, and it is recorded as such.

The consequence is sharper than the claim. **The conformal part of CQR — the guaranteed two-sided widths — contributes nothing net, and hurts on HO2.** All of the benefit comes from the one-sided median recentring, which was the building session's own add-on and is not part of CQR's guarantee.

## HO1 read on signed deviation — the fold-over was hiding it

The change in signed coverage, CQR − raw, does not fold at zero. Counts of cells whose interval excludes zero, by direction:

| half | level | M/A | toward nominal | away from nominal |
|---|---|---|---|---|
| HO1 | q5 | M | 17 | 2 |
| HO1 | q25 | M | 9 | 10 |
| HO1 | **q50** | M | **20** | **0** |
| HO1 | q75 | M | 10 | 7 |
| HO1 | q95 | M | 11 | 3 |
| HO2 | q5 | M | 11 | 8 |
| HO2 | q25 | M | 8 | 12 |
| HO2 | **q50** | M | **20** | **0** |
| HO2 | q75 | M | 11 | 7 |
| HO2 | q95 | M | 9 | 5 |

**The val-fitted median shift moves q50 toward nominal in 20 of 20 cells on BOTH halves.** HO1's 3-of-20 on the absolute gap was fold-over resolution, not a weaker effect. The advance hypothesis — holds on HO1, decays on HO2 — is wrong in both directions: the median correction holds on both.

## What this changes

| claim | status |
|---|---|
| "CQR demonstrated" | **Reworded and narrowed.** A val-fitted **median recentring** shrinks the gap, 20 of 20 cells toward nominal on each half. CQR's conformal widths do not help, and the guarantee is untested. |
| "the correction decays on HO2" (stated in advance) | **Wrong.** The median correction transfers to both halves. |
| "the HO2 gain is drift continuing in the val direction" | **Withdrawn**, as recorded above. The breakdown shows the gain is the q50 shift on both halves; the drift explanation was never tested. |
| what a recalibration should be | **A location correction, not a width correction.** That matches the sign pattern measured since the HALVES ANALYSIS: MAE over, MFE under, both ends moving together. |

---

# CQR as a registry model — trained, 2026-10-11

Tag: **CQR-MODEL**. `envelope.py --stage match1m`, log `logs/envelope_match1m_cqr.log`.
Registry entry "CQR": QTREE fitted on train, conformal widths and median shift
calibrated on val, applied to held out. The other 80 cells were loaded from the
stamped cache (fingerprint 9e332d92a2945b03 matched); only the 20 CQR cells were
fitted, in 74s. The cache now holds 100 cells.

| number | M/A |
|---|---|
| quantile crossings after CQR | M, 0.000% in all four groups |
| horizon enforcement moved | M, 0.153–0.632% |

**Levels are confirmatory** — a later look at already-scored rows.

| model | dir | M/A | mean 30m gap, pp | mean 1m gap, pp |
|---|---|---|---|---|
| **CQR** | MFE | M | **1.72** | **1.28** — lowest of any model |
| Climatology | MFE | M | 1.96 | 1.57 |
| QTREE | MFE | M | 2.12 | 1.60 |
| Linear QR | MFE | M | 2.23 | 1.60 |
| kNN | MFE | M | 2.19 | 1.60 |
| Climatology | MAE | M | **1.79** | **2.36** — lowest |
| **CQR** | MAE | M | 1.82 | 2.56 — lowest conditional model |
| QTREE | MAE | M | 2.04 | 2.86 |
| kNN | MAE | M | 2.17 | 3.07 |
| Linear QR | MAE | M | 2.35 | 3.10 |

| skill vs climatology | M/A | QTREE | CQR |
|---|---|---|---|
| 30m MFE 10h | M | +3.44% [+2.72, +4.08] | +3.60% [+2.90, +4.21] |
| 1m MFE 1h | M | +4.88% [+3.96, +5.76] | +4.92% [+3.98, +5.83] |
| 1m MAE 10h | M | +2.30% [+1.75, +2.96] | +2.51% [+1.93, +3.21] |

CQR's skill point estimate is above QTREE's in **all 20 cells**, by 0.03–0.21 points. The intervals overlap heavily and no paired contrast was computed, so this is a consistent direction, not a measured difference. CQR is **not** the top-skill model: Linear QR remains higher where it led (30m MFE 10h +3.77%).

**Reading:** per the CQR breakdown, this row is effectively QTREE recentred on val. It gives the best-calibrated conditional envelope on both directions, at roughly QTREE's skill. The 1m − 30m direction split holds for it as for every other model: MAE gap grows, MFE gap shrinks.

# Gaussian copula on QTREE marginals — trained, 2026-10-11

Tag: **COPULA**. `copula.py`, log `logs/copula.log` (128 lines, 107s), params in
`envelope_preds_copula.npz` (fingerprinted). Built on the user's decision,
**overriding the earlier deferral to the strategy phase.** It is a separate
deliverable, not a scoreboard row: it cannot change any marginal number.

| number | M/A |
|---|---|
| QTREE refit vs cached held-out marginals | M, 0.000e+00 over 20 cells |
| copula fit block | val, 13,048 rows |
| identity cell 30m/0.5h | skipped; its joint law is the countermonotone bound |

| src | h | M/A | val ρ_s | Gaussian ρ | held-out ρ_s (not used in fit) |
|---|---|---|---|---|---|
| 30m | 1h | M | −0.857 | **−0.867** | −0.860 |
| 30m | 10h | M | −0.704 | −0.720 | −0.680 |
| 1m | 0.5h | M | −0.663 | −0.680 | −0.661 |
| 1m | 10h | M | −0.638 | −0.656 | −0.607 |

The val estimate holds on held-out within 0.03 everywhere. The dependence does not drift the way the marginals do.

## Joint calibration — the copula against independence

Over the 5 × 5 grid of events {MAE ≤ Q_MAE(a), MFE ≤ Q_MFE(b)}, the gap is the mean |actual − predicted| in pp. The comparison is paired on identical rows and day resamples.

| src | h | M/A | indep gap | copula gap | copula − indep [95% CI] | dependence only |
|---|---|---|---|---|---|---|
| 30m | 1h | M | 5.54 | **0.93** | −4.62 [−4.75, −4.37] | 0.26 |
| 30m | 10h | M | 4.80 | 1.48 | −3.32 [−3.72, −2.91] | 0.51 |
| 1m | 0.5h | M | 3.69 | 1.31 | −2.38 [−2.87, −1.83] | 0.42 |
| 1m | 10h | M | 4.21 | 1.65 | −2.56 [−2.98, −2.05] | 0.59 |

| number | M/A |
|---|---|
| cells where the copula beats independence, interval excluding zero | M, **9 of 9** on ALL, 9 of 9 on HO1, 9 of 9 on HO2 |
| cells where it is worse | M, 0 |

"Dependence only" plugs the actual held-out marginal frequencies into the copula. It is a diagnostic, not a forecast. At 0.26–0.62pp it shows the **dependence structure is accurate**. Most of the copula's remaining gap is marginal miscalibration. That is why the copula gap rises from HO1 (0.74–1.29) to HO2 (1.14–2.29) while "dependence only" stays flat: the marginals drift, the dependence does not.

## Both large — where the Gaussian runs out

P(MAE above its q75 AND MFE above its q75), held out:

| src | h | M/A | actual | copula | independence |
|---|---|---|---|---|---|
| 30m | 1h | M | 0.45% | 0.03% | 6.25% |
| 30m | 10h | M | 1.18% | 0.45% | 6.25% |
| 1m | 0.5h | M | 1.17% | 0.64% | 6.25% |
| 1m | 10h | M | 1.46% | 0.78% | 6.25% |

At q95/q95: actual 0.00–0.06%, copula 0.00%, independence 0.25%.

**Independence overstates the both-large event 4–14×. The Gaussian copula understates it about 2× at 1m and up to 15× at 30m 1h.** That is the missing tail dependence the docstring warned about, and it is not the tie bias. Ties pull ρ toward zero, which would *raise* the copula's both-large mass, so a de-biased Gaussian would understate this corner even more. The shortfall is the Gaussian's shape. A copula with tail dependence (Student-t) is the natural next candidate. That is a separate decision and **was not built**.

**For a stop-and-target rule:** treating MAE and MFE as independent is badly wrong — it expects a path to run far both ways 6% of the time, against ~1% actual. The Gaussian copula gets the bulk of the joint law right and is conservative in the opposite direction at the corner that matters.

---

# Feature importance — which of the five carries the skill, 2026-10-11

Tag: **IMPORTANCE**. `importance.py`, log `logs/importance.log` (186s).
1-minute target, ALL, the matched 53,757-episode set and its usual split. Two
cells: MFE 10h (confirmed skill) and MAE 10h (suggestive). The held-out rows have
been scored before; this is attribution, not a new skill claim.

| check | M/A |
|---|---|
| QTREE refit, all 5 horizons, vs cache after two-pass enforcement | M, **0.000e+00** in both cells |
| Linear QR refit at 10h, share of predictions matching the cache | M, 99.9945% (MFE), 99.9978% (MAE); the rest are horizon-enforcement lifts a single-horizon refit cannot reproduce |
| skill reproduced | M, QTREE +4.56% / +2.34% (cache +4.56 / +2.30); Linear QR +4.94% / +2.66%, matching the published figures |

| train correlation | M/A | vol_48 | vratio | vol_slope | sandwich | off_mark |
|---|---|---|---|---|---|---|
| sandwich | M | +0.467 | +0.334 | −0.063 | 1 | **+0.564** |
| off_mark | M | +0.151 | +0.188 | −0.058 | +0.564 | 1 |

## The table

Coefficients are in target-sigma per train-SD of the feature. Importance is in **skill points**: 100 × (pinball rise from shuffling) / climatology pinball, 20 shuffles, day-clustered 95% interval.

**1m / MFE / 10h** — QTREE skill +4.56%

| feature | M/A | LinQR q50 | LinQR q95 − q5 | QTREE permutation importance |
|---|---|---|---|---|
| vol_48 | M | +0.378 | **+1.559** | **+5.06** [+4.41, +5.63] |
| vratio | M | +0.042 | +0.153 | +0.16 [+0.02, +0.30] |
| vol_slope | M | +0.276 | +0.909 | +1.10 [+0.72, +1.52] |
| sandwich | M | +0.134 | +0.305 | +0.88 [+0.66, +1.08] |
| off_mark | M | +0.044 | +0.018 | +0.05 [+0.02, +0.10] |
| **VOL TRIO, jointly** | M | | | **+6.18** [+5.45, +6.87] |
| **MICRO PAIR, jointly** | M | | | **+0.99** [+0.75, +1.21] |
| all five, jointly | M | | | +8.39 [+7.60, +9.21] |

**1m / MAE / 10h** — QTREE skill +2.34%

| feature | M/A | LinQR q50 | LinQR q95 − q5 | QTREE permutation importance |
|---|---|---|---|---|
| vol_48 | M | +0.445 | **+1.633** | **+3.53** [+3.03, +4.05] |
| vratio | M | +0.046 | +0.183 | +0.12 [+0.04, +0.23] |
| vol_slope | M | +0.108 | **+1.796** | +0.55 [+0.17, +0.89] |
| sandwich | M | −0.043 | +0.595 | +0.31 [+0.15, +0.49] |
| off_mark | M | +0.037 | +0.106 | +0.04 [**−0.04**, +0.11] |
| **VOL TRIO, jointly** | M | | | **+3.93** [+3.41, +4.55] |
| **MICRO PAIR, jointly** | M | | | **+0.41** [+0.23, +0.59] |
| all five, jointly | M | | | +5.02 [+4.46, +5.69] |

Cross-check, Linear QR permutation importance: trio +7.80 / pair +0.31 on MFE, and +5.11 / +0.18 on MAE. Same ordering, with the pair smaller still.

**Importances exceed the skill itself, and that is expected, not an error.** A model whose inputs are shuffled does worse than climatology, because its predictions still move — they just move on noise. Shuffling all five costs 8.39 points against a skill of 4.56. Read the importances against each other, not against the skill figure.

## What it says

- **The skill is the volatility trio: 6× the microstructure pair on MFE, 10× on MAE.** Within the trio it is overwhelmingly **vol_48**, at 5.06 of 6.18 points on MFE. vol_48 is also the largest envelope-widening coefficient in both cells, +1.56σ and +1.63σ per SD between q5 and q95. **vol_slope** is second, and on MAE it widens the upper tail as much as vol_48 does (q95 coefficient +1.70). **vratio carries almost nothing**: +0.16 and +0.12 points.
- **The microstructure pair is small but real, and it is entirely sandwich.** The pair's interval is clear of zero in both cells, at about 1 point on MFE. Sandwich is 0.88 of that; **off_mark is 0.05 on MFE, and its interval includes zero on MAE.** off_mark's coefficients are near zero at every quantile.
- **The one microstructure feature that works is itself a range measure.** Sandwich is the bound on within-bar travel from the 30m high and low. It is volatility read from inside the bar, and it correlates +0.467 with vol_48. The genuinely microstructure feature — off_mark, mark price against the traded close — carries nothing.

## The decision this was meant to inform

**Basis is a lower priority than assumed.** It is a mark/index-versus-traded-price quantity, so its nearest relative here is off_mark, which contributes nothing measurable. Its sibling sandwich does work, but by measuring range, not microstructure. The skill comes from how volatile the spread has been and is becoming. This is a reading, not a gate: no threshold for "comparable" was fixed in advance.

---

# vol_48 sharpened to 1-minute resolution — MARGINAL, not propagated, 2026-10-11

Tag: **VOL48-1M**, compared against the **QTREE / vol_48** numbers in IMPORTANCE and
MATCH1M. `vol1m.py`, log `logs/vol1m.log` (99s), feature in
`research/datasets/vol48_1m.npz`.

`vol_48_1m` is the same quantity as `vol_48`: the same frozen entry-geometry spread, the same entry sigma, the same 24 hours ending at the entry bar's close (minute entry+29), absolute changes. It differs only in resolution: 1,440 one-minute steps instead of 48 thirty-minute steps. Nothing else changed.

## Correctness

| check | M/A |
|---|---|
| max minute offset read, relative to entry_time | M, **+29** — the entry bar's own close, nothing later |
| 1m path vs the stored 30m window at the 49 marks | M, max error 4.71e-07 = **0.062** of the float32 budget |
| vol_48 recomputed from the new path's marks vs envfeat | M, max diff **8.75e-08** |
| episodes with all 1,440 valid one-minute changes | M, 53,719 of 53,757 |
| episodes below 720 valid changes / fewest valid | M, 7 / 59 — kept, nothing forward-filled |
| missing minutes per episode | M, mean 0.26, max 1,381 |

## The premise holds: the 1-minute estimate is far less noisy

| estimator | M/A | split-half r | reliability (Spearman-Brown) | noise share |
|---|---|---|---|---|
| vol_48, 48 steps | M | 0.714 | 0.833 | **16.7%** |
| vol_48_1m, 1,440 steps | M | 0.986 | 0.993 | **0.7%** |

| number | M/A |
|---|---|
| Spearman(vol_48, vol_48_1m) | M, 0.872 |
| median vol_48_1m / vol_48 | M, 0.1869, against 0.1826 for a random walk |

The ratio sits only 2% above the random-walk value, so **bid-ask bounce is a small part of the 1-minute measure**. That caveat turned out not to matter.

**On the "83% noise" figure carried in this project:** as an estimator of trailing 24-hour volatility, `vol_48` is only 16.7% noise by split-half. So the 83% cannot be estimator noise in this sense. It most likely describes how much of the feature is unrelated to *future* travel, and better resolution cannot reduce that part. The two numbers measure different things. The 83% figure is not re-derived here.

## The comparison — QTREE, paired on identical rows

| cell | measure | M/A | old (vol_48) | new (vol_48_1m) | new − old [95% CI] | |
|---|---|---|---|---|---|---|
| 1m MFE 10h | skill % | M | +4.56 | +4.25 | **−0.311** [−0.531, −0.080] | WORSE |
| 1m MFE 10h | gap pp | M | 2.45 | 3.04 | **+0.583** [+0.416, +0.707] | WORSE |
| 1m MAE 10h | skill % | M | +2.30 | +2.77 | **+0.472** [+0.195, +0.733] | BETTER |
| 1m MAE 10h | gap pp | M | 3.23 | 2.86 | **−0.372** [−0.510, −0.229] | BETTER |

The old levels match the published QTREE figures exactly: skill +4.56 and +2.30, gap 2.45 and 3.23.

## Importance — the sharper feature carries MORE of the load, in both cells

| feature | M/A | MFE old | MFE new | MAE old | MAE new |
|---|---|---|---|---|---|
| vol_48 → vol_48_1m | M | +5.06 | **+6.03** | +3.51 | **+4.94** |
| vratio | M | +0.16 | +0.43 | +0.13 | +0.20 |
| vol_slope | M | +1.10 | +1.20 | +0.56 | +0.57 |
| sandwich | M | +0.88 | **+0.63** | +0.32 | **+0.15** |
| off_mark | M | +0.05 | −0.03 | +0.03 | +0.02 |

The model leans harder on the sharper feature, and sandwich gives up weight. That fits sandwich being partly a volatility proxy, which becomes redundant once the volatility estimate is cleaner. It is a reading, not tested.

## Decision — MARGINAL, by the rule fixed before the run

Two of four paired measures are significantly better and two significantly worse. The rule required nothing to get worse, so the verdict is **MARGINAL**. Per the brief: stated plainly, **not propagated**, not chased further in this pass.

The split is clean. **The 1-minute estimate helps MAE on both skill and calibration, and hurts MFE on both.** Why the noisier 30-minute estimate serves MFE better was not investigated. One untested possibility: MFE is movement toward mu, so the 30-minute step size may carry reversion structure that a 1-minute average dilutes. A precision gain from 16.7% noise to 0.7% did not translate into uniform skill.

---

# VOL48-1M follow-up — MAE at the other four horizons: ADOPT for MAE, 2026-10-11

Tag: **VOL48-1M-MAE**, against the **VOL48-1M** entry above. `vol1m.py --stage
mae_horizons`, log `logs/vol1m_mae_horizons.log` (37s). Scoring only: the feature
was reloaded from `vol48_1m.npz` (sha256 b3cbe66a18c5, rows identical to the
population), not rebuilt.

| check | M/A |
|---|---|
| cache fingerprint (old = published QTREE) | M, matches 9e332d92a2945b03 |
| 10h re-scored as a reproduction check | M, skill **+2.77%**, gap **2.86pp** — identical to VOL48-1M |

**Rule, fixed before the run.** Per horizon: LOSS if either paired measure is significantly worse; WIN if one is significantly better and neither is worse; TIE otherwise. Adopt for MAE if WIN or TIE at three or more of the four. A 2–2 split would not adopt; that case was specified in advance because the brief's wording left it open.

| h | measure | M/A | old vol_48 | new vol_48_1m | new − old [95% CI] | horizon |
|---|---|---|---|---|---|---|
| 0.5h | skill % | M | +1.79 | +1.93 | +0.139 [−0.011, +0.288] | WIN |
| 0.5h | gap pp | M | 2.29 | 1.99 | **−0.300** [−0.381, −0.179] | |
| 1h | skill % | M | +1.50 | +1.70 | +0.196 [−0.016, +0.413] | WIN |
| 1h | gap pp | M | 2.63 | 2.23 | **−0.397** [−0.495, −0.287] | |
| 2h | skill % | M | +1.53 | +1.88 | **+0.350** [+0.148, +0.534] | WIN |
| 2h | gap pp | M | 2.95 | 2.52 | **−0.431** [−0.520, −0.353] | |
| 5h | skill % | M | +1.88 | +2.31 | **+0.437** [+0.226, +0.645] | WIN |
| 5h | gap pp | M | 3.22 | 2.84 | **−0.380** [−0.492, −0.259] | |
| 10h (ref) | skill % | M | +2.30 | +2.77 | +0.472 [+0.195, +0.733] | WIN |
| 10h (ref) | gap pp | M | 3.23 | 2.86 | −0.372 [−0.510, −0.229] | |

**Verdict: ADOPT vol_48_1m for MAE. WIN at 4 of 4 remaining horizons, no losses.**

- **Calibration improves at every horizon**, by 0.30–0.43pp, every interval clear of zero.
- **Skill improves significantly from 2h out**, and the gain grows with horizon: +0.14 at 0.5h, rising to +0.47 at 10h. At 0.5h and 1h the skill intervals only just touch zero (lower bounds −0.011 and −0.016).
- The 10h result was not a fluke. It is the end of a consistent pattern.

**The feature set is now split by direction:** vol_48_1m for MAE, vol_48 for MFE. Propagating that into the full registry is a **separate build, not done here**. Every MAE model's inputs change, so it needs its own feature matrix and a new cache; the current fingerprint covers the old features, and the loader would correctly refuse to reuse it.

---

# MAE registry rebuilt on vol_48_1m — the win generalises to every model, 2026-10-11

Tag: **VOL48-1M-REGISTRY**, against **VOL48-1M-MAE**. `vol1m.py --stage
mae_registry`, log `logs/vol1m_mae_registry.log` (338s). 1-minute target, ALL, the
matched 53,757-episode set, the usual split.

**This section is the MAE side only.** The new MAE predictions live in their own cache, `envelope_preds_match1m_mae_vol1m.npz`, fingerprint over the vol_48_1m features and 1m MAE targets: 25 cells, all five models × five horizons. **The MFE side is unchanged.** Every MFE prediction is still the published one in `envelope_preds_match1m.npz`, on vol_48. That cache was read, never written.

| check | M/A |
|---|---|
| Climatology, new vs old (uses no features) | M, **0.000e+00**; same denominator for old and new skill |
| CQR, new vs old, max \|diff\| per horizon | M, 7.48 / 9.80 / 9.80 / 7.35 / 8.96: **refitted on the new QTREE, not reused** |
| QTREE 10h vs VOL48-1M-MAE | M, +2.77% / 2.86pp: reproduced |
| horizon enforcement moved | M, QTREE 0.754%, CQR 0.961%, Linear QR 0.002% |

**Verdict rule, fixed before the run.** A measure is *confirmed* if its interval clears zero in the new feature's favour, *directional* if the point estimate favours it but the interval touches zero.

- REVERSES: any measure significantly worse at any horizon.
- HOLDS: no reversal, and the gap is confirmed at three or more of five horizons.
- WEAKER: gap confirmed at one or two, or only skill confirmed.
- ABSENT: nothing confirmed.

| model | M/A | verdict | gap confirmed | skill confirmed | skill directional | worse |
|---|---|---|---|---|---|---|
| Linear QR | M | **HOLDS** | 5 / 5 | **5 / 5** | 0 | 0 |
| kNN | M | **HOLDS** | 5 / 5 | 4 / 5 | 1 (0.5h) | 0 |
| QTREE | M | **HOLDS** | 5 / 5 | 3 / 5 | 2 (0.5h, 1h) | 0 |
| CQR | M | **HOLDS** | 5 / 5 | 3 / 5 | 2 (0.5h, 1h) | 0 |
| Climatology | M | n/a: uses no features | — | — | — | — |

## Per model — new − old, paired, day-clustered 95% interval

| model | h | M/A | skill old → new | skill Δ [CI] | gap old → new | gap Δ [CI] |
|---|---|---|---|---|---|---|
| Linear QR | 0.5h | M | +2.18 → +2.39 | **+0.21** [+0.06, +0.34] | 2.43 → 2.16 | **−0.27** [−0.40, −0.08] |
| Linear QR | 1h | M | +1.90 → +2.25 | **+0.35** [+0.15, +0.53] | 2.89 → 2.45 | **−0.44** [−0.58, −0.29] |
| Linear QR | 2h | M | +1.86 → +2.32 | **+0.45** [+0.26, +0.64] | 3.14 → 2.76 | **−0.38** [−0.50, −0.27] |
| Linear QR | 5h | M | +2.24 → +2.74 | **+0.50** [+0.27, +0.71] | 3.47 → 3.04 | **−0.42** [−0.58, −0.26] |
| Linear QR | 10h | M | +2.66 → **+3.21** | **+0.55** [+0.18, +0.89] | 3.59 → 3.03 | **−0.57** [−0.74, −0.38] |
| kNN | 0.5h | M | +1.54 → +1.67 | +0.13 [−0.06, +0.31] dir | 2.38 → 2.21 | **−0.17** [−0.25, −0.01] |
| kNN | 1h | M | +1.12 → +1.48 | **+0.36** [+0.10, +0.59] | 2.78 → 2.42 | **−0.36** [−0.51, −0.22] |
| kNN | 2h | M | +1.21 → +1.65 | **+0.44** [+0.19, +0.72] | 3.15 → 2.86 | **−0.29** [−0.44, −0.14] |
| kNN | 5h | M | +1.66 → +2.04 | **+0.38** [+0.12, +0.61] | 3.47 → 3.08 | **−0.39** [−0.51, −0.25] |
| kNN | 10h | M | +2.07 → +2.48 | **+0.41** [+0.14, +0.68] | 3.57 → 3.20 | **−0.36** [−0.48, −0.22] |
| QTREE | 0.5h | M | +1.79 → +1.93 | +0.14 [−0.01, +0.29] dir | 2.29 → 1.99 | **−0.30** [−0.38, −0.18] |
| QTREE | 1h | M | +1.50 → +1.70 | +0.20 [−0.02, +0.41] dir | 2.63 → 2.23 | **−0.40** [−0.50, −0.29] |
| QTREE | 2h | M | +1.53 → +1.88 | **+0.35** [+0.15, +0.53] | 2.95 → 2.52 | **−0.43** [−0.52, −0.35] |
| QTREE | 5h | M | +1.88 → +2.31 | **+0.44** [+0.23, +0.65] | 3.22 → 2.84 | **−0.38** [−0.49, −0.26] |
| QTREE | 10h | M | +2.30 → +2.77 | **+0.47** [+0.20, +0.73] | 3.23 → 2.86 | **−0.37** [−0.51, −0.23] |
| CQR | 0.5h | M | +1.85 → +1.96 | +0.11 [−0.05, +0.26] dir | 2.25 → 1.99 | **−0.26** [−0.36, −0.01] |
| CQR | 1h | M | +1.62 → +1.78 | +0.17 [−0.05, +0.39] dir | 2.34 → 2.02 | **−0.32** [−0.43, −0.20] |
| CQR | 2h | M | +1.68 → +1.98 | **+0.30** [+0.10, +0.48] | 2.74 → 2.41 | **−0.33** [−0.44, −0.24] |
| CQR | 5h | M | +2.07 → +2.46 | **+0.38** [+0.18, +0.59] | 2.81 → 2.55 | **−0.26** [−0.39, −0.11] |
| CQR | 10h | M | +2.51 → +2.92 | **+0.41** [+0.15, +0.66] | 2.64 → 2.38 | **−0.26** [−0.38, −0.05] |

## What is confirmed, and what is only directional

- **Calibration: confirmed for every model at every horizon (20 of 20).** Improvements range from 0.17 to 0.57pp. Two lower bounds sit close to zero: kNN 0.5h (−0.01) and CQR 0.5h (−0.005).
- **Skill: confirmed in 15 of 20, directional in the other 5, worse in none.** All five directional cells are at 0.5h, or at 1h for QTREE and CQR. Linear QR alone is confirmed at all five horizons.
- **The gain grows with horizon in every model**, as it did for QTREE.
- **Linear QR benefits most.** At 10h, MAE skill goes from +2.66% to +3.21%, now the highest MAE skill of any model, and the gap closes by 0.57pp. A sharper volatility estimate matters most to the model that uses it linearly.
- Level, confirmatory only: CQR's mean MAE gap is now 2.27pp, below Climatology's 2.36pp. **A conditional model now beats Climatology on MAE calibration**, which no model did on vol_48.

The registry is now split by direction: **MAE on vol_48_1m (the new cache), MFE on vol_48 (the match1m cache).**

---

# Plain accuracy — average miss of the median guess, 10h, 2026-10-11

Tag: **PLAIN-MISS**. A communication aid, not a new finding: the mean absolute error of each model's q50 prediction is exactly **twice** its q50 pinball loss, checked per model to 1e-12. Cached predictions only: MAE from the vol_48_1m cache (fingerprint 5bd8d15af8c8), MFE from the vol_48 cache (9e332d92a294). 1-minute target, ALL, 18,064 held-out rows. Computed inline; no script kept.

| direction | model | M/A | average miss, σ | vs climatology |
|---|---|---|---|---|
| MAE | Climatology | M | 1.949 | — |
| MAE | **CQR** | M | **1.903** | −2.3% |
| MAE | Linear QR | M | 1.908 | −2.1% |
| MAE | QTREE | M | 1.913 | −1.9% |
| MAE | kNN | M | 1.919 | −1.5% |
| MFE | Climatology | M | 1.638 | — |
| MFE | **Linear QR** | M | **1.580** | −3.5% |
| MFE | CQR | M | 1.581 | −3.5% |
| MFE | QTREE | M | 1.587 | −3.1% |
| MFE | kNN | M | 1.591 | −2.9% |

| number | M/A |
|---|---|
| MAE: CQR − Linear QR | M, 0.0047σ [−0.0031, +0.0125]: **not distinguishable** |
| MFE: Linear QR − CQR | M, 0.0003σ [−0.0044, +0.0056]: **not distinguishable** |
| MAE: best model vs climatology | M, 0.046σ better [+0.033, +0.058] |
| MFE: best model vs climatology | M, 0.058σ better [+0.044, +0.070] |
| typical 10h move | M, MAE mean 2.56σ (median 1.58); MFE mean 2.64σ (median 2.04) |

---

# vol_slope sharpened to 1-minute resolution — MARGINAL, stopped, 2026-10-11

Tag: **VOL-SLOPE-1M**, against **IMPORTANCE**, where vol_slope carried +1.10 skill points on MFE 10h and +0.55 on MAE 10h. `vol1m.py --stage slope_cells`, log `logs/vol1m_slope_cells.log` (65s). Feature saved to `research/datasets/vol_slope_1m.npz`.

`vol_slope_1m` uses the same statistic as `vol_slope`: the population sd of step changes over the last 8 hours divided by the same over the 16 hours before, with the denominator clipped at 1e-12. It covers the same two calendar windows. The only change is resolution: 480 and 960 one-minute steps instead of 16 and 32 thirty-minute steps.

**The baseline is the current registry, per direction.** MAE runs on vol_48_1m, cache `match1m_mae_vol1m`, fingerprint 5bd8d15af8c8. MFE runs on vol_48, cache `match1m`, fingerprint 9e332d92a294. Both matched.

## Correctness

| check | M/A |
|---|---|
| max minute offset read | M, +29: the entry bar's own close |
| 1m path vs stored 30m window at 49 marks | M, 4.71e-07 = 0.062 of the float32 budget |
| OLD vol_slope recomputed from the new path's marks | M, max diff **2.34e-06** |
| regression: shared path code vs saved vol_48_1m | M, **0.000e+00**: the refactor changed nothing |
| episodes with both windows complete | M, 53,719 of 53,757; 14 below half in either |
| episodes that cannot form the ratio | M, **6, all in TRAIN**, all on 2025-06-26/27 |

**The six.** Their 16-hour window falls before the 1-minute data begins: the backfill wall. For exactly these, vol_slope_1m is set to the 30-minute vol_slope. That uses the same quantity at the old resolution; it is not a forward-filled price. Each is flagged per row (`fallback_30m`). This touches 6 of 22,645 training rows and no scored row. The guard aborts if a substitution ever reaches val or held out.

## The premise holds, strongly

| estimator | M/A | split-half r | reliability | noise share |
|---|---|---|---|---|
| vol_slope, 16/32 steps | M | 0.250 | 0.400 | **60.0%** |
| vol_slope_1m, 480/960 steps | M | 0.825 | 0.904 | **9.6%** |

Correlations are computed on log-ratios, because a ratio of sds is right-skewed.

| number | M/A |
|---|---|
| Spearman(vol_slope, vol_slope_1m) | M, **0.718** (vol_48 vs vol_48_1m was 0.872) |
| median, old vs new | M, 1.327 vs 1.174 |

vol_slope was the noisiest feature in the set: a ratio of two sds from 16 and 32 points. The 1-minute version cuts its noise sixfold.

## The test — QTREE, 10h, paired on identical rows

| cell | measure | M/A | old vol_slope | new vol_slope_1m | new − old [95% CI] | cell |
|---|---|---|---|---|---|---|
| MFE 10h | skill % | M | +4.56 | +4.44 | −0.121 [−0.495, +0.177] | HOLDS |
| MFE 10h | gap pp | M | 2.45 | 2.50 | +0.041 [−0.118, +0.164] | |
| MAE 10h | skill % | M | +2.77 | +2.59 | −0.182 [−0.485, +0.108] | HOLDS |
| MAE 10h | gap pp | M | 2.86 | 2.97 | +0.113 [−0.002, +0.244] | |

**Verdict, by the rule fixed before the run: MARGINAL.** Neither cell improves. Every point estimate leans slightly the wrong way: both skills down, both gaps up. The MAE gap's interval is the closest to a loss, reaching −0.002 on the low side. Stopped as the rule requires; not propagated, not chased across horizons.

**Reading, not tested:** a sixfold noise reduction in a feature worth about 1 skill point produced nothing. One likely reason is the lower agreement between the two versions (Spearman 0.72, against 0.87 for vol_48). At 1-minute resolution, the 8h/16h sd ratio is dominated by short-horizon activity, so it measures something materially different from the 30-minute ratio rather than a sharper copy of it. Unlike vol_48, resolution here changes what is measured, not only how precisely.

---

# Hour-of-day and hedge quality — two new features, both MARGINAL, 2026-10-11

`newfeat.py`, log `logs/newfeat.log` (145s). Features saved to `research/datasets/newfeat.npz`. The two candidates were tested **separately**, each added on top of the current registry baseline per direction: MAE on vol_48_1m (cache `match1m_mae_vol1m`, fingerprint 5bd8d15af8c8), MFE on vol_48 (cache `match1m`, fingerprint 9e332d92a294). Both fingerprints matched. QTREE only, 1-minute target, ALL, the 53,757-episode set, the usual split, 10h.

**Rule, fixed before the run.** Per cell: IMPROVES if skill or gap is significantly better and neither is significantly worse; LOSES if either is significantly worse; HOLDS otherwise. PROPAGATE if neither cell loses and at least one improves. SPLIT if one improves and the other loses. MARGINAL if no cell improves. **Gap filled:** the brief's "both improve or hold → propagate" and "neither improves → marginal" overlap when both cells only hold. That case was set as MARGINAL in advance.

## Build checks (both candidates)

| check | M/A |
|---|---|
| entry minutes present | M, :00 and :30 only; 48 distinct fractional hours |
| max \|sin²+cos²−1\| | M, 2.2e-16 |
| episodes per UTC hour | M, min 1,611, max 3,421 |
| timestamps are UTC | M, data_loader parses with utc=True, then drops the zone |
| r2 / \|beta\| NaN or non-finite in the population | M, **0 / 0** |
| r2 range, median | M, 0.0000 to 0.9973, median 0.274 |
| \|beta\| range, median | M, 0.023 to 106.6, median 1.256 |
| Spearman(r2, \|beta\|) | M, −0.107 |
| 300 random episodes: beta, alpha, mu, sigma, r2 recomputed from the panel at the entry bar | M, max relative diff **0** for all five: r2 is the same frozen 96-bar entry geometry |
| baseline QTREE levels | M, +4.56 / 2.45 (MFE), +2.77 / 2.86 (MAE): match the registry |

Hour is the fractional hour of `entry_time`, the entry bar's open label: hour + minute/60. An integer hour would fold each :30 onto the :00 before it. The timestamp is known before the bar closes, so there is no look-ahead.

# HOUR-OF-DAY

Tag: **HOUR-OF-DAY**, against the current registry baseline.

| cell | measure | M/A | baseline | + hour | new − old [95% CI] | cell |
|---|---|---|---|---|---|---|
| MFE 10h | skill % | M | +4.56 | +4.34 | **−0.218** [−0.383, −0.046] | LOSES |
| MFE 10h | gap pp | M | 2.45 | 2.48 | +0.029 [−0.065, +0.105] | |
| MAE 10h | skill % | M | +2.77 | +2.67 | −0.104 [−0.338, +0.144] | HOLDS |
| MAE 10h | gap pp | M | 2.86 | 2.83 | −0.029 [−0.145, +0.074] | |

**Verdict: MARGINAL.** No cell improves. MFE skill is significantly worse. Stopped; not propagated. Importance was not run, because the brief asks for it only on a pass.

## Wider screen — 1h, 5h, 10h: MARGINAL, confirmed

`newfeat.py --stage horizons`, log `logs/newfeat_horizons.log` (106s). Reused `newfeat.npz`; the stored columns equal a fresh read of meta exactly. One QTREE fit per direction, scored at three horizons. **10h is a reproduction:** it gives the deltas above to the third decimal. 1h and 5h are the new paired measurements. Screen size: 12 cells (2 candidates × 2 directions × 3 horizons), stated before the run.

**Rule, fixed before the run,** per direction: RULED OUT if any horizon LOSES. CLEARS if none loses and 2 or more of 3 IMPROVE. NOT CLEAR otherwise. A candidate is MARGINAL (confirmed) if neither direction clears.

| cell | measure | M/A | baseline | + hour | new − old [95% CI] | horizon |
|---|---|---|---|---|---|---|
| MFE 1h | skill % | M | +4.88 | +5.00 | +0.119 [−0.201, +0.415] | HOLDS |
| MFE 1h | gap pp | M | 1.10 | 1.13 | +0.023 [−0.128, +0.115] | |
| MFE 5h | skill % | M | +4.50 | +4.53 | +0.031 [−0.127, +0.190] | HOLDS |
| MFE 5h | gap pp | M | 2.37 | 2.39 | +0.018 [−0.063, +0.103] | |
| MFE 10h | both | M | — | — | reproduces −0.218 / +0.029 | LOSES |
| MAE 1h | skill % | M | +1.70 | +1.50 | −0.197 [−0.595, +0.141] | HOLDS |
| MAE 1h | gap pp | M | 2.23 | 2.29 | +0.053 [−0.032, +0.148] | |
| MAE 5h | skill % | M | +2.31 | +2.37 | +0.056 [−0.241, +0.332] | IMPROVES |
| MAE 5h | gap pp | M | 2.84 | 2.69 | **−0.153** [−0.259, −0.052] | |
| MAE 10h | both | M | — | — | reproduces −0.104 / −0.029 | HOLDS |

**Verdict: MFE RULED OUT** (loses at 10h). **MAE NOT CLEAR** (improves at 5h only, by calibration alone). **Hour-of-day is MARGINAL, confirmed.**

# HEDGE-QUALITY

Tag: **HEDGE-QUALITY**, against the current registry baseline.

| cell | measure | M/A | baseline | + r2, \|beta\| | new − old [95% CI] | cell |
|---|---|---|---|---|---|---|
| MFE 10h | skill % | M | +4.56 | +4.59 | +0.034 [−0.076, +0.131] | HOLDS |
| MFE 10h | gap pp | M | 2.45 | 2.48 | +0.021 [−0.036, +0.065] | |
| MAE 10h | skill % | M | +2.77 | +2.61 | **−0.163** [−0.299, −0.013] | LOSES |
| MAE 10h | gap pp | M | 2.86 | 3.05 | **+0.196** [+0.096, +0.299] | |

**Verdict: MARGINAL.** No cell improves. MAE is significantly worse on both skill and calibration. Stopped; not propagated. Importance not run.

## Wider screen — 1h, 5h, 10h: MARGINAL, confirmed

Same run, rule and screen as the hour-of-day wider screen above.

| cell | measure | M/A | baseline | + r2, \|beta\| | new − old [95% CI] | horizon |
|---|---|---|---|---|---|---|
| MFE 1h | skill % | M | +4.88 | +4.86 | −0.025 [−0.079, +0.026] | HOLDS |
| MFE 1h | gap pp | M | 1.10 | 1.09 | −0.017 [−0.068, +0.029] | |
| MFE 5h | skill % | M | +4.50 | +4.55 | +0.052 [−0.011, +0.120] | IMPROVES |
| MFE 5h | gap pp | M | 2.37 | 2.32 | **−0.053** [−0.099, −0.007] | |
| MFE 10h | both | M | — | — | reproduces +0.034 / +0.021 | HOLDS |
| MAE 1h | skill % | M | +1.70 | +1.79 | +0.095 [−0.008, +0.184] | LOSES |
| MAE 1h | gap pp | M | 2.23 | 2.36 | **+0.127** [+0.041, +0.197] | |
| MAE 5h | skill % | M | +2.31 | +2.28 | −0.033 [−0.155, +0.103] | LOSES |
| MAE 5h | gap pp | M | 2.84 | 2.95 | **+0.109** [+0.020, +0.196] | |
| MAE 10h | both | M | — | — | reproduces −0.163 / +0.196 | LOSES |

**Verdict: MFE NOT CLEAR** (improves at 5h only, by calibration, by 0.05pp). **MAE RULED OUT** (loses at all three horizons, always on calibration). **Hedge quality is MARGINAL, confirmed.**

**Across the 12 cells:** 2 improve, 4 lose, 6 hold. Both improvements are lone 5h calibration gains, one per candidate, with nothing either side of them. Against 12 cells that is no better than noise. The one consistent pattern is harm: hedge quality makes MAE calibration worse at every horizon tested.

**Reading, not tested:** hedge quality was earlier found to separate spreads that revert from spreads that don't (a direction question). Here it adds nothing to *how far* the spread travels, and it costs MAE calibration. The two findings don't conflict: one is about direction, the other about distance.

---

# COMBINED — all four new columns together. EXPLORATORY, 2026-10-11

Tag: **COMBINED**. **Exploratory: no adoption verdict is issued, whatever the result.** r2/|beta| are confirmed harmful to MAE calibration (HEDGE-QUALITY), and the hour pair is confirmed harmful to MFE skill at 10h (HOUR-OF-DAY). A positive cell here earns more scrutiny, not less.

`newfeat.py --stage combined`, log `logs/newfeat_combined.log` (145s). Reused `newfeat.npz`; the stored columns equal a fresh read of meta exactly. Nine columns: the baseline five per direction (vol_48_1m for MAE, vol_48 for MFE) + hour_sin, hour_cos, r2, |beta|. QTREE only. One fit per direction, scored at 1h, 5h, 10h, paired against the cached baseline QTREE (fingerprints 9e332d92a294 / 5bd8d15af8c8, both matched). 6 cells × 2 measures.

**How "different" was judged, fixed before the run.** Each cell's predicted outcome comes from the two individual tests: LOSES if either lost there, IMPROVES if either improved and neither lost, HOLDS otherwise. The combined outcome either matches (AS PREDICTED) or does not (DIFFERENT). Stated in advance: the prediction is generous, because it counts the two lone 5h gains, already judged noise, as predicted IMPROVES.

| cell | measure | M/A | baseline | + four | new − old [95% CI] | outcome | hour alone | hedge alone | vs prediction |
|---|---|---|---|---|---|---|---|---|---|
| MFE 1h | skill % | M | +4.88 | +5.10 | +0.219 [−0.066, +0.502] | HOLDS | +0.119 | −0.025 | as predicted |
| MFE 1h | gap pp | M | 1.10 | 1.04 | −0.062 [−0.167, +0.049] | | +0.023 | −0.017 | |
| MFE 5h | skill % | M | +4.50 | +4.54 | +0.033 [−0.130, +0.189] | HOLDS | +0.031 | +0.052 | DIFFERENT (worse) |
| MFE 5h | gap pp | M | 2.37 | 2.43 | +0.062 [−0.035, +0.153] | | +0.018 | −0.053 | |
| MFE 10h | skill % | M | +4.56 | +4.37 | **−0.191** [−0.379, −0.014] | LOSES | −0.218 | +0.034 | as predicted |
| MFE 10h | gap pp | M | 2.45 | 2.51 | +0.059 [−0.037, +0.127] | | +0.029 | +0.021 | |
| MAE 1h | skill % | M | +1.70 | +1.45 | −0.247 [−0.709, +0.155] | HOLDS | −0.197 | +0.095 | DIFFERENT (better) |
| MAE 1h | gap pp | M | 2.23 | 2.24 | +0.006 [−0.067, +0.168] | | +0.053 | +0.127 | |
| MAE 5h | skill % | M | +2.31 | +2.31 | −0.002 [−0.321, +0.302] | IMPROVES | +0.056 | −0.033 | DIFFERENT (better) |
| MAE 5h | gap pp | M | 2.84 | 2.67 | **−0.164** [−0.273, −0.034] | | −0.153 | +0.109 | |
| MAE 10h | skill % | M | +2.77 | +2.66 | −0.109 [−0.357, +0.108] | LOSES | −0.104 | −0.163 | as predicted |
| MAE 10h | gap pp | M | 2.86 | 2.97 | **+0.115** [+0.026, +0.228] | | −0.029 | +0.196 | |

The "hour alone" and "hedge alone" columns are the published HOUR-OF-DAY / HEDGE-QUALITY wider-screen deltas, carried in for comparison (M, from that run).

## Permutation importance — all nine, skill points vs climatology, held out

20 shuffles, day-clustered 95% interval, per-horizon refit before horizon enforcement. IMPORTANCE's units. The vol_48 row is vol_48 for MFE and vol_48_1m for MAE.

| feature | M/A | MFE 1h | MFE 5h | MFE 10h | MAE 1h | MAE 5h | MAE 10h |
|---|---|---|---|---|---|---|---|
| refit skill | M | +5.11% | +4.54% | +4.37% | +1.49% | +2.41% | +2.70% |
| vol_48 / vol_48_1m | M | +3.55 | +4.68 | +4.65 | +1.81 | +3.50 | +4.13 |
| vratio | M | +0.54 | +0.19 | +0.19 | +0.44 | +0.11 | +0.16 |
| vol_slope | M | +4.00 | +2.02 | +1.09 | +1.50 | +0.83 | +0.54 |
| sandwich | M | +0.64 | +0.70 | +0.97 | +0.08 | +0.10 | +0.11 |
| off_mark | M | +0.04 | +0.06 | +0.02 | +0.07 | +0.02 | +0.04 |
| hour_sin | M | +0.11 | +0.03 | +0.02 | +0.97 | +0.45 | +0.41 |
| hour_cos | M | +0.14 | +0.06 | −0.10 | +0.98 | +0.76 | +0.54 |
| r2 | M | +0.02 | +0.02 | +0.00 | −0.01 | +0.05 | +0.05 |
| abs_beta | M | −0.00 | +0.02 | +0.06 | +0.02 | +0.05 | +0.14 |
| **hour pair (joint)** | M | +0.29 [+0.01, +0.58] | +0.16 [−0.02, +0.33] | −0.11 [−0.26, +0.05] | +0.06 [−0.34, +0.40] | +0.21 [−0.07, +0.45] | +0.12 [−0.09, +0.32] |
| **hedge pair (joint)** | M | +0.01 [−0.03, +0.06] | +0.03 [−0.03, +0.09] | +0.07 [−0.02, +0.16] | +0.02 [−0.05, +0.08] | +0.10 [+0.03, +0.18] | +0.18 [+0.09, +0.27] |
| **all four new** | M | +0.31 [+0.03, +0.59] | +0.17 [−0.00, +0.32] | −0.04 [−0.21, +0.12] | +0.12 [−0.24, +0.44] | +0.31 [+0.05, +0.60] | +0.33 [+0.11, +0.55] |
| old five | M | +9.42 | +8.60 | +8.37 | +3.96 | +4.55 | +4.71 |

Single-feature intervals are in the log.

**Read the hour pair from the joint row, not the single rows.** Shuffling hour_sin alone, or hour_cos alone, moves a row off the unit circle to a (sin, cos) combination that never occurs. On MAE that inflates each single column to 0.4–1.0 points, while the pair shuffled together is worth 0.06–0.21 and never clears zero. The single-column numbers measure the tree's reaction to impossible inputs, not reliance on the hour.

## What it says

- **The combination does nothing positive that an individual test did not already show.** The one improving cell, MAE 5h calibration (−0.164), is the same size as hour alone at that cell (−0.153). That gain was already judged a lone, noise-level result.
- **MFE behaves like hour alone.** The 10h skill loss is there (−0.191 vs −0.218). The MFE 5h "DIFFERENT" is the pre-declared artifact: hedge's lone 5h gain did not survive. It means nothing.
- **The one real difference is on MAE: the hedge pair's calibration harm softens.** Alone, r2/|beta| made MAE calibration worse at all three horizons (+0.127, +0.109, +0.196). Combined, it is flat at 1h (+0.006) and 5h (−0.164), and smaller at 10h (+0.115, still a significant loss). This is a difference in the *harm*, not a new gain. Whether it is a real interaction or noise was not tested: that needs a paired combined-vs-individual comparison, which this run did not make.
- **Importance confirms the new columns carry little.** Together the four new columns are worth at most 0.33 skill points against 4–9 for the old five. Where the model does use them (MAE 5h/10h), the paired test shows no net gain, and at 10h a calibration loss. On MAE 10h, vol_48_1m drops from 4.94 (VOL48-1M) to 4.13 here: weight moved onto the new columns without improving the forecast.

No adoption verdict, as briefed. Nothing in the registry was written.

## COMBINED, full registry — four models × five horizons × two directions. EXPLORATORY

Tag: **COMBINED** (continued). **Exploratory: no adoption verdict, whatever the result.** `newfeat.py --stage combined_registry`, log `logs/newfeat_combined_registry.log` (7,687s; 6,800s of it kNN permutation importance). The same nine columns and `newfeat.npz`. Linear QR, QTREE, kNN and CQR are each refitted at all five horizons, two-pass enforced per model, and compared paired against that model's own cached baseline. Climatology is the fixed denominator. **40 cells, stated before the run.**

**Rule, fixed before the run.**
- Per cell: IMPROVES / HOLDS / LOSES, as before.
- The individual tests were QTREE only, at 1h/5h/10h. Those six cells must reproduce the 3-horizon COMBINED run, so they can't be new.
- No cell-level prediction exists for the other 34 cells. The individual tests' finding is "no gain", so HOLDS or LOSES counts as *consistent* and IMPROVES counts as **NEW**: flagged for extra scrutiny, not adopted.
- A model "shows movement" if any of its 10 cells is IMPROVES or LOSES. Importance is run at each moved cell.
- 80 paired tests: by chance alone, about 2 would fire on each side.

| check | M/A |
|---|---|
| QTREE reproduces the 3-horizon COMBINED deltas, all six cells | M, exact to the printed precision |
| kNN and CQR rebuilt from their parts, vs the registry functions, all 10 direction-horizons | M, max diff **0** |
| Linear QR LP fallbacks (alpha > 0) | M, 0 |
| baseline fingerprints | M, 9e332d92a294 (MFE) / 5bd8d15af8c8 (MAE), both match |

### Paired, per model, against its own 5-feature baseline

Bold = the interval clears zero. Skill: + helps. Gap: − is better calibrated.

| model | cell | M/A | skill base → +four | skill Δ [95% CI] | gap base → +four | gap Δ [95% CI] | outcome | vs prediction |
|---|---|---|---|---|---|---|---|---|
| Linear QR | MFE 0.5h | M | +4.39 → +4.39 | -0.004 [-0.106,+0.105] | 0.75 → 0.75 | -0.002 [-0.081,+0.057] | HOLDS | consistent |
| Linear QR | MFE 1h | M | +4.69 → +4.64 | -0.047 [-0.147,+0.044] | 1.06 → 1.02 | -0.034 [-0.128,+0.044] | HOLDS | consistent |
| Linear QR | MFE 2h | M | +5.23 → +5.16 | -0.068 [-0.199,+0.055] | 1.42 → 1.50 | +0.081 [-0.050,+0.160] | HOLDS | consistent |
| Linear QR | MFE 5h | M | +4.88 → +4.79 | -0.095 [-0.243,+0.057] | 2.34 → 2.28 | -0.062 [-0.141,+0.036] | HOLDS | consistent |
| Linear QR | MFE 10h | M | +4.94 → +4.82 | -0.115 [-0.318,+0.093] | 2.41 → 2.33 | -0.087 [-0.161,+0.086] | HOLDS | consistent |
| Linear QR | MAE 0.5h | M | +2.39 → +2.40 | +0.006 [-0.069,+0.088] | 2.16 → 2.19 | +0.032 [-0.029,+0.085] | HOLDS | consistent |
| Linear QR | MAE 1h | M | +2.25 → +2.22 | -0.037 [-0.107,+0.027] | 2.45 → 2.49 | +0.041 [-0.028,+0.099] | HOLDS | consistent |
| Linear QR | MAE 2h | M | +2.32 → +2.27 | -0.045 [-0.106,+0.026] | 2.76 → 2.74 | -0.020 [-0.089,+0.048] | HOLDS | consistent |
| Linear QR | MAE 5h | M | +2.74 → +2.67 | -0.077 [-0.219,+0.070] | 3.04 → 3.10 | +0.056 [-0.027,+0.132] | HOLDS | consistent |
| Linear QR | MAE 10h | M | +3.21 → +3.24 | +0.029 [-0.125,+0.209] | 3.03 → 3.17 | **+0.140** [+0.053,+0.228] | LOSES | consistent |
| QTREE | MFE 0.5h | M | +4.55 → +4.74 | **+0.185** [+0.013,+0.374] | 0.62 → 0.58 | -0.038 [-0.168,+0.105] | IMPROVES | NEW |
| QTREE | MFE 1h | M | +4.88 → +5.10 | +0.219 [-0.066,+0.502] | 1.10 → 1.04 | -0.062 [-0.167,+0.049] | HOLDS | as predicted |
| QTREE | MFE 2h | M | +4.87 → +4.94 | +0.071 [-0.210,+0.332] | 1.48 → 1.48 | +0.008 [-0.141,+0.145] | HOLDS | consistent |
| QTREE | MFE 5h | M | +4.50 → +4.54 | +0.033 [-0.130,+0.189] | 2.37 → 2.43 | +0.062 [-0.035,+0.153] | HOLDS | DIFFERENT (worse than IMPROVES), reproduced |
| QTREE | MFE 10h | M | +4.56 → +4.37 | **-0.191** [-0.379,-0.014] | 2.45 → 2.51 | +0.059 [-0.037,+0.127] | LOSES | as predicted |
| QTREE | MAE 0.5h | M | +1.93 → +1.90 | -0.023 [-0.364,+0.307] | 1.99 → 1.92 | -0.064 [-0.120,+0.069] | HOLDS | consistent |
| QTREE | MAE 1h | M | +1.70 → +1.45 | -0.247 [-0.709,+0.155] | 2.23 → 2.24 | +0.006 [-0.067,+0.168] | HOLDS | DIFFERENT (better than LOSES), reproduced |
| QTREE | MAE 2h | M | +1.88 → +1.66 | -0.221 [-0.676,+0.130] | 2.52 → 2.41 | -0.105 [-0.190,+0.087] | HOLDS | consistent |
| QTREE | MAE 5h | M | +2.31 → +2.31 | -0.002 [-0.321,+0.302] | 2.84 → 2.67 | **-0.164** [-0.273,-0.034] | IMPROVES | DIFFERENT (better than LOSES), reproduced |
| QTREE | MAE 10h | M | +2.77 → +2.66 | -0.109 [-0.357,+0.108] | 2.86 → 2.97 | **+0.115** [+0.026,+0.228] | LOSES | as predicted |
| kNN | MFE 0.5h | M | +4.39 → +3.85 | **-0.535** [-0.904,-0.130] | 0.69 → 0.88 | +0.190 [-0.091,+0.400] | LOSES | consistent |
| kNN | MFE 1h | M | +4.60 → +3.93 | **-0.671** [-1.065,-0.284] | 0.97 → 1.22 | **+0.249** [+0.053,+0.489] | LOSES | consistent |
| kNN | MFE 2h | M | +4.68 → +4.13 | **-0.546** [-1.009,-0.093] | 1.47 → 1.75 | **+0.286** [+0.117,+0.451] | LOSES | consistent |
| kNN | MFE 5h | M | +4.28 → +3.95 | -0.330 [-0.680,+0.035] | 2.40 → 2.61 | **+0.208** [+0.074,+0.366] | LOSES | consistent |
| kNN | MFE 10h | M | +4.23 → +3.79 | **-0.438** [-0.778,-0.100] | 2.48 → 2.61 | +0.126 [-0.019,+0.270] | LOSES | consistent |
| kNN | MAE 0.5h | M | +1.67 → +1.25 | **-0.419** [-0.750,-0.084] | 2.21 → 2.00 | **-0.209** [-0.377,-0.037] | LOSES | consistent |
| kNN | MAE 1h | M | +1.48 → +0.98 | **-0.498** [-0.785,-0.234] | 2.42 → 2.25 | -0.171 [-0.338,+0.048] | LOSES | consistent |
| kNN | MAE 2h | M | +1.65 → +1.33 | -0.319 [-0.664,+0.018] | 2.86 → 2.63 | **-0.226** [-0.413,-0.029] | IMPROVES | NEW |
| kNN | MAE 5h | M | +2.04 → +1.88 | -0.161 [-0.569,+0.300] | 3.08 → 2.92 | -0.164 [-0.394,+0.042] | HOLDS | consistent |
| kNN | MAE 10h | M | +2.48 → +2.32 | -0.163 [-0.701,+0.326] | 3.20 → 2.99 | **-0.208** [-0.426,-0.010] | IMPROVES | NEW |
| CQR | MFE 0.5h | M | +4.55 → +4.73 | **+0.181** [+0.017,+0.367] | 0.68 → 0.63 | -0.042 [-0.111,+0.106] | IMPROVES | NEW |
| CQR | MFE 1h | M | +4.92 → +5.12 | +0.205 [-0.078,+0.498] | 0.80 → 0.91 | +0.109 [-0.211,+0.199] | HOLDS | consistent |
| CQR | MFE 2h | M | +4.92 → +4.98 | +0.062 [-0.224,+0.324] | 1.18 → 1.25 | +0.069 [-0.092,+0.172] | HOLDS | consistent |
| CQR | MFE 5h | M | +4.62 → +4.65 | +0.033 [-0.128,+0.186] | 1.89 → 1.95 | +0.062 [-0.047,+0.129] | HOLDS | consistent |
| CQR | MFE 10h | M | +4.70 → +4.49 | **-0.205** [-0.390,-0.027] | 1.86 → 2.01 | **+0.149** [+0.049,+0.227] | LOSES | consistent |
| CQR | MAE 0.5h | M | +1.96 → +1.93 | -0.030 [-0.377,+0.303] | 1.99 → 2.03 | +0.045 [-0.052,+0.170] | HOLDS | consistent |
| CQR | MAE 1h | M | +1.78 → +1.54 | -0.247 [-0.708,+0.156] | 2.02 → 1.97 | -0.051 [-0.123,+0.109] | HOLDS | consistent |
| CQR | MAE 2h | M | +1.98 → +1.76 | -0.217 [-0.671,+0.138] | 2.41 → 2.21 | -0.200 [-0.307,+0.008] | HOLDS | consistent |
| CQR | MAE 5h | M | +2.46 → +2.46 | +0.001 [-0.312,+0.303] | 2.55 → 2.31 | **-0.249** [-0.359,-0.129] | IMPROVES | NEW |
| CQR | MAE 10h | M | +2.92 → +2.82 | -0.101 [-0.349,+0.118] | 2.38 → 2.43 | +0.055 [-0.047,+0.160] | HOLDS | consistent |

| model | M/A | MFE: improves / holds / loses | MAE: improves / holds / loses | sig. better (skill, gap) | sig. worse (skill, gap) |
|---|---|---|---|---|---|
| Linear QR | M | 0 / 5 / 0 | 0 / 4 / 1 | 0, 0 | 0, 1 |
| QTREE | M | 1 / 3 / 1 | 1 / 3 / 1 | 1, 1 | 1, 1 |
| kNN | M | 0 / 0 / 5 | 2 / 1 / 2 | 0, 3 | 6, 3 |
| CQR | M | 1 / 3 / 1 | 1 / 4 / 0 | 1, 1 | 1, 1 |
| **all 40** | M | **6 improve, 23 hold, 11 lose** | | **7** | **14** |

### Permutation importance at every moved cell — group rows

All four models moved, so 17 cells. Skill points against climatology, held out, 20 shuffles, day-clustered 95% interval, per-horizon predictions before horizon enforcement. Single-column rows for all nine features are in the log. Read the hour pair from the joint row, as before.

| cell | M/A | outcome | vol_48 / vol_48_1m | hour pair | hedge pair | all four new | old five |
|---|---|---|---|---|---|---|---|
| Linear QR MAE 10h | M | LOSES | +5.920 [+5.218,+6.738] | +0.160 [+0.044,+0.272] | +0.088 [-0.011,+0.189] | +0.230 [+0.086,+0.400] | +5.645 [+4.840,+6.567] |
| QTREE MFE 0.5h | M | IMPROVES | +2.927 [+2.613,+3.254] | +0.298 [+0.127,+0.456] | -0.041 [-0.086,+0.011] | +0.301 [+0.135,+0.475] | +9.021 [+8.039,+10.051] |
| QTREE MFE 10h | M | LOSES | +4.646 [+4.033,+5.178] | -0.109 [-0.258,+0.046] | +0.075 [-0.022,+0.157] | -0.042 [-0.211,+0.123] | +8.373 [+7.552,+9.236] |
| QTREE MAE 5h | M | IMPROVES | +3.507 [+3.023,+4.025] | +0.214 [-0.062,+0.468] | +0.099 [+0.028,+0.177] | +0.309 [+0.048,+0.584] | +4.571 [+3.969,+5.208] |
| QTREE MAE 10h | M | LOSES | +4.135 [+3.593,+4.798] | +0.125 [-0.087,+0.321] | +0.184 [+0.096,+0.274] | +0.294 [+0.073,+0.504] | +4.730 [+4.139,+5.437] |
| kNN MFE 0.5h | M | LOSES | +2.091 [+1.802,+2.369] | +0.170 [-0.123,+0.510] | -0.073 [-0.208,+0.065] | +0.216 [-0.076,+0.553] | +7.043 [+6.271,+7.936] |
| kNN MFE 1h | M | LOSES | +2.331 [+2.048,+2.603] | +0.123 [-0.140,+0.382] | -0.039 [-0.219,+0.110] | +0.122 [-0.171,+0.396] | +7.467 [+6.653,+8.265] |
| kNN MFE 2h | M | LOSES | +2.767 [+2.426,+3.121] | +0.195 [-0.125,+0.482] | +0.056 [-0.084,+0.206] | +0.247 [-0.125,+0.573] | +7.510 [+6.818,+8.336] |
| kNN MFE 5h | M | LOSES | +3.050 [+2.593,+3.470] | +0.232 [-0.026,+0.510] | +0.076 [-0.073,+0.217] | +0.244 [-0.024,+0.523] | +7.172 [+6.457,+7.935] |
| kNN MFE 10h | M | LOSES | +3.308 [+2.865,+3.695] | +0.011 [-0.260,+0.255] | +0.134 [-0.009,+0.269] | +0.079 [-0.189,+0.332] | +7.193 [+6.444,+7.904] |
| kNN MAE 0.5h | M | LOSES | +0.961 [+0.748,+1.172] | -0.083 [-0.457,+0.258] | +0.176 [+0.031,+0.337] | +0.117 [-0.226,+0.465] | +4.169 [+3.552,+4.779] |
| kNN MAE 1h | M | LOSES | +1.269 [+0.977,+1.556] | -0.184 [-0.428,+0.066] | +0.158 [-0.026,+0.349] | +0.026 [-0.257,+0.301] | +3.779 [+3.081,+4.518] |
| kNN MAE 2h | M | IMPROVES | +1.513 [+1.200,+1.802] | +0.026 [-0.246,+0.295] | +0.195 [+0.004,+0.372] | +0.220 [-0.115,+0.573] | +3.897 [+3.240,+4.629] |
| kNN MAE 10h | M | IMPROVES | +2.584 [+2.167,+3.062] | +0.160 [-0.261,+0.583] | +0.292 [+0.126,+0.464] | +0.369 [-0.063,+0.807] | +4.423 [+3.844,+5.086] |
| CQR MFE 0.5h | M | IMPROVES | +2.932 [+2.607,+3.266] | +0.311 [+0.134,+0.470] | -0.043 [-0.088,+0.013] | +0.290 [+0.119,+0.465] | +8.982 [+8.003,+10.077] |
| CQR MFE 10h | M | LOSES | +4.734 [+4.142,+5.269] | -0.096 [-0.239,+0.056] | +0.068 [-0.027,+0.150] | -0.045 [-0.229,+0.122] | +8.573 [+7.759,+9.348] |
| CQR MAE 5h | M | IMPROVES | +3.494 [+3.003,+3.989] | +0.230 [-0.043,+0.481] | +0.110 [+0.034,+0.184] | +0.325 [+0.051,+0.608] | +4.583 [+3.949,+5.246] |

### What it says

- **Nothing here is a new gain.** 6 cells improve and 11 lose. There are 7 significantly-better tests against 14 significantly-worse, out of 80, where chance alone gives about 2 on each side. The losses are the pattern.
- **The five NEW cells come down to two results, and neither is clean.**
  - *QTREE and CQR at MFE 0.5h* (skill +0.18 each) are one result, not two: CQR is QTREE recentred on val. It traces to the **hour pair**, worth +0.30–0.31 there, interval clear of zero. It is a single horizon. 1h is directional (+0.2, not significant), 2h–5h hold, and by 10h the same model *loses* skill. A short-horizon hour effect is possible. One cell against an expected ~2 chance hits is not evidence of it.
  - *CQR at MAE 5h* (gap −0.25) is QTREE's own MAE 5h result passed through CQR. Hour alone gave −0.153 at that cell before. It is the lone 5h calibration gain already judged noise, reproduced, not new.
  - *kNN at MAE 2h and 10h* gain calibration while losing skill at the same cells (−0.32 and −0.16, not significant). The hedge pair is the one group with weight there (+0.20, +0.29). The model is not better: kNN loses at MAE 0.5h and 1h, and at all five MFE horizons.
- **kNN is clearly damaged** by the four extra columns: 6 significant skill losses and 3 calibration losses, the bulk of all harm in this run. Yet in its MFE cells the new columns' own importance never clears zero. *Reading, not tested:* kNN weighs every standardised column equally in its distance, so four uninformative columns dilute the neighbour match on the columns that matter. It is a property of kNN, not information in the new columns.
- **Linear QR barely moves.** 9 of 10 cells hold. The one significant result is a MAE 10h calibration loss (+0.14). The four columns are worth 0.23 points in that cell against 5.6 for the old five.
- **Did the combination do anything the individual tests did not predict?** No, beyond what the 3-horizon COMBINED run already found (hedge's MAE calibration harm softens in QTREE). The individual tests said "no gain from either candidate", and across four models and five horizons that holds. The new harm is kNN, and it is dilution, not a combined effect of the features.
- **Across every cell, the four new columns together are worth at most ~0.37 skill points.** The old five are worth 3.8–9.0. Where the new columns carry significant weight, the hour pair at MFE 0.5h and the hedge pair on MAE, the paired test shows no lasting gain.

No adoption verdict, as briefed. Nothing in the registry was written.

---

# MARKET-VOL — universe-wide volatility, full registry: MARGINAL, 2026-10-11

Tag: **MARKET-VOL**, against the current registry baseline (MAE on vol_48_1m, cache 5bd8d15af8c8; MFE on vol_48, cache 9e332d92a294; both matched). `newfeat.py --stage market_vol`, log `logs/newfeat_market_vol.log` (809s). Feature saved to `research/datasets/market_vol.npz`.

**The feature.** For each ticker in the pair universe: the mean absolute 30-minute log-return over the 48 bars ending at the entry bar (closes t−48..t, the same 24 hours vol_48 covers). Then the **median** across tickers, excluding the episode's two legs. A ticker counts only if all 49 closes are finite, which means it was listed at least 24 hours before entry. **Universe:** the 212 tradeable tickers. BTC and ETH are in the panel only as market factors and are never paired, so they are left out. **Normalisation:** raw ÷ its median over TRAIN rows (4.413e-03 log-return per 30m), so 1.0 is a typical train-period universe. This is a positive rescale and changes no model: Linear QR and kNN standardise on train inside build_context, and trees are scale-invariant.

**Rule, fixed before the run,** per direction (20 cells = 4 models × 5 horizons):
- *Confirmed harm* is any LOSES cell, except a kNN LOSES cell where market_vol's own importance interval does not clear zero. That case is read as distance dilution.
- A direction *clears* if it has no confirmed harm and IMPROVES in 11 or more of its 20 cells.
- One direction clears → propagate to that direction only. Both clear → propagate to both. Neither → MARGINAL.
- **Gaps filled:** "majority" = 11 of 20; "explained by dilution" = the importance test above.

## Build checks — all passed before scoring

| check | M/A |
|---|---|
| bar_index points at entry_time in the panel, every episode | M, yes (asserted) |
| look-ahead: 500 episodes recomputed from a slice ending at the entry bar | M, last row read at offset **+0**; max diff 4.8e-18 |
| leg exclusion: either leg inside its own average | M, **0 of 53,757** (asserted) |
| legs live at entry, and so actually removed | M, 53,757 of 53,757 |
| tickers per episode | M, min 129, median 201, max 210 |
| thin episodes (< 100 tickers, half the median) | M, **0** |
| market_vol median / 5–95% / max | M, 1.008 / 0.708–1.564 / 7.44 |
| Spearman(market_vol, vol_48) / (market_vol, vol_48_1m) | M, **0.041** / 0.064: new information, not a copy of the pair's own volatility |

| quarter | M/A | episodes | tickers min / median / max |
|---|---|---|---|
| 2025Q2 | M | 149 | 129 / 130 / 130 |
| 2025Q3 | M | 3,653 | 130 / 134 / 145 |
| 2025Q4 | M | 6,439 | 145 / 169 / 176 |
| 2026Q1 | M | 8,804 | 176 / 183 / 187 |
| 2026Q2 | M | 13,424 | 187 / 200 / 208 |
| 2026Q3 | M | 19,363 | 208 / 210 / 210 |
| 2026Q4 | M | 1,925 | 210 / 210 / 210 |

The universe grows from 130 to 210 tickers across the history. Train sees 130–187 tickers and held out sees 208–210. A median is robust to that, but the train and held-out universes are not the same set of names.

## Paired, per model, against its own 5-feature baseline

Bold = the interval clears zero. Skill: + helps. Gap: − is better calibrated.

| model | cell | M/A | skill base → +mvol | skill Δ [95% CI] | gap base → +mvol | gap Δ [95% CI] | outcome |
|---|---|---|---|---|---|---|---|
| Linear QR | MFE 0.5h | M | +4.39 → +4.44 | +0.052 [-0.026,+0.136] | 0.75 → 0.70 | -0.055 [-0.110,+0.086] | HOLDS |
| Linear QR | MFE 1h | M | +4.69 → +4.75 | **+0.056** [+0.002,+0.112] | 1.06 → 1.05 | -0.013 [-0.071,+0.043] | IMPROVES |
| Linear QR | MFE 2h | M | +5.23 → +5.24 | +0.018 [-0.008,+0.045] | 1.42 → 1.43 | +0.018 [-0.033,+0.070] | HOLDS |
| Linear QR | MFE 5h | M | +4.88 → +4.86 | -0.019 [-0.064,+0.027] | 2.34 → 2.34 | +0.002 [-0.055,+0.050] | HOLDS |
| Linear QR | MFE 10h | M | +4.94 → +4.98 | +0.041 [-0.047,+0.139] | 2.41 → 2.39 | -0.021 [-0.114,+0.061] | HOLDS |
| Linear QR | MAE 0.5h | M | +2.39 → +2.39 | -0.005 [-0.046,+0.039] | 2.16 → 2.14 | -0.017 [-0.099,+0.082] | HOLDS |
| Linear QR | MAE 1h | M | +2.25 → +2.28 | +0.025 [-0.011,+0.060] | 2.45 → 2.44 | -0.016 [-0.099,+0.084] | HOLDS |
| Linear QR | MAE 2h | M | +2.32 → +2.39 | **+0.071** [+0.022,+0.121] | 2.76 → 2.72 | -0.044 [-0.146,+0.064] | IMPROVES |
| Linear QR | MAE 5h | M | +2.74 → +2.84 | **+0.101** [+0.012,+0.187] | 3.04 → 3.01 | -0.029 [-0.132,+0.092] | IMPROVES |
| Linear QR | MAE 10h | M | +3.21 → +3.37 | **+0.164** [+0.017,+0.315] | 3.03 → 3.04 | +0.016 [-0.118,+0.171] | IMPROVES |
| QTREE | MFE 0.5h | M | +4.55 → +4.52 | -0.036 [-0.327,+0.182] | 0.62 → 0.68 | +0.068 [-0.058,+0.220] | HOLDS |
| QTREE | MFE 1h | M | +4.88 → +4.82 | -0.058 [-0.220,+0.092] | 1.10 → 1.12 | +0.020 [-0.063,+0.112] | HOLDS |
| QTREE | MFE 2h | M | +4.87 → +4.82 | -0.045 [-0.171,+0.065] | 1.48 → 1.46 | -0.016 [-0.116,+0.131] | HOLDS |
| QTREE | MFE 5h | M | +4.50 → +4.47 | -0.033 [-0.162,+0.107] | 2.37 → 2.27 | **-0.106** [-0.180,-0.023] | IMPROVES |
| QTREE | MFE 10h | M | +4.56 → +4.43 | -0.130 [-0.408,+0.147] | 2.45 → 2.22 | **-0.231** [-0.466,-0.016] | IMPROVES |
| QTREE | MAE 0.5h | M | +1.93 → +1.88 | -0.050 [-0.422,+0.284] | 1.99 → 2.07 | +0.079 [-0.040,+0.282] | HOLDS |
| QTREE | MAE 1h | M | +1.70 → +1.88 | +0.179 [-0.229,+0.540] | 2.23 → 2.37 | +0.134 [-0.028,+0.325] | HOLDS |
| QTREE | MAE 2h | M | +1.88 → +2.19 | +0.307 [-0.007,+0.605] | 2.52 → 2.60 | +0.089 [-0.112,+0.334] | HOLDS |
| QTREE | MAE 5h | M | +2.31 → +2.54 | +0.222 [-0.097,+0.524] | 2.84 → 2.77 | -0.073 [-0.257,+0.144] | HOLDS |
| QTREE | MAE 10h | M | +2.77 → +2.75 | -0.026 [-0.368,+0.280] | 2.86 → 2.96 | +0.102 [-0.168,+0.391] | HOLDS |
| kNN | MFE 0.5h | M | +4.39 → +4.32 | -0.066 [-0.180,+0.069] | 0.69 → 0.73 | +0.042 [-0.122,+0.178] | HOLDS |
| kNN | MFE 1h | M | +4.60 → +4.46 | **-0.139** [-0.272,-0.001] | 0.97 → 1.10 | +0.127 [-0.014,+0.299] | LOSES |
| kNN | MFE 2h | M | +4.68 → +4.61 | -0.075 [-0.235,+0.081] | 1.47 → 1.53 | +0.060 [-0.051,+0.222] | HOLDS |
| kNN | MFE 5h | M | +4.28 → +4.19 | -0.090 [-0.232,+0.041] | 2.40 → 2.45 | +0.049 [-0.052,+0.153] | HOLDS |
| kNN | MFE 10h | M | +4.23 → +4.22 | -0.011 [-0.149,+0.139] | 2.48 → 2.51 | +0.030 [-0.110,+0.152] | HOLDS |
| kNN | MAE 0.5h | M | +1.67 → +1.75 | +0.079 [-0.358,+0.390] | 2.21 → 1.99 | **-0.219** [-0.341,-0.042] | IMPROVES |
| kNN | MAE 1h | M | +1.48 → +1.60 | +0.120 [-0.272,+0.433] | 2.42 → 2.28 | -0.137 [-0.271,+0.028] | HOLDS |
| kNN | MAE 2h | M | +1.65 → +1.77 | +0.118 [-0.200,+0.459] | 2.86 → 2.70 | -0.159 [-0.363,+0.060] | HOLDS |
| kNN | MAE 5h | M | +2.04 → +2.17 | +0.128 [-0.161,+0.407] | 3.08 → 2.96 | -0.123 [-0.325,+0.091] | HOLDS |
| kNN | MAE 10h | M | +2.48 → +2.63 | +0.151 [-0.233,+0.551] | 3.20 → 3.03 | -0.171 [-0.413,+0.114] | HOLDS |
| CQR | MFE 0.5h | M | +4.55 → +4.51 | -0.037 [-0.330,+0.181] | 0.68 → 0.74 | +0.065 [-0.042,+0.210] | HOLDS |
| CQR | MFE 1h | M | +4.92 → +4.85 | -0.064 [-0.225,+0.081] | 0.80 → 0.88 | +0.082 [-0.080,+0.136] | HOLDS |
| CQR | MFE 2h | M | +4.92 → +4.86 | -0.054 [-0.178,+0.059] | 1.18 → 1.23 | +0.052 [-0.109,+0.177] | HOLDS |
| CQR | MFE 5h | M | +4.62 → +4.59 | -0.029 [-0.162,+0.117] | 1.89 → 1.74 | **-0.153** [-0.249,-0.055] | IMPROVES |
| CQR | MFE 10h | M | +4.70 → +4.55 | -0.150 [-0.426,+0.131] | 1.86 → 1.71 | -0.153 [-0.362,+0.076] | HOLDS |
| CQR | MAE 0.5h | M | +1.96 → +1.91 | -0.044 [-0.422,+0.283] | 1.99 → 2.09 | +0.101 [-0.078,+0.282] | HOLDS |
| CQR | MAE 1h | M | +1.78 → +1.98 | +0.197 [-0.207,+0.556] | 2.02 → 2.10 | +0.073 [-0.131,+0.306] | HOLDS |
| CQR | MAE 2h | M | +1.98 → +2.28 | +0.305 [-0.012,+0.601] | 2.41 → 2.45 | +0.044 [-0.166,+0.305] | HOLDS |
| CQR | MAE 5h | M | +2.46 → +2.66 | +0.206 [-0.109,+0.498] | 2.55 → 2.53 | -0.029 [-0.223,+0.202] | HOLDS |
| CQR | MAE 10h | M | +2.92 → +2.88 | -0.035 [-0.368,+0.263] | 2.38 → 2.47 | +0.091 [-0.181,+0.400] | HOLDS |

## market_vol's own importance at every moved cell

| model | cell | M/A | outcome | market_vol importance, skill points [95% CI] |
|---|---|---|---|---|
| Linear QR | MFE 1h | M | IMPROVES | −0.019 [−0.069, +0.042] |
| QTREE | MFE 5h | M | IMPROVES | −0.025 [−0.147, +0.117] |
| QTREE | MFE 10h | M | IMPROVES | +0.028 [−0.235, +0.312] |
| kNN | MFE 1h | M | LOSES | −0.093 [−0.207, +0.018] → dilution |
| CQR | MFE 5h | M | IMPROVES | −0.027 [−0.161, +0.120] |
| Linear QR | MAE 2h | M | IMPROVES | **+0.073** [+0.019, +0.123] |
| Linear QR | MAE 5h | M | IMPROVES | **+0.121** [+0.028, +0.213] |
| Linear QR | MAE 10h | M | IMPROVES | **+0.213** [+0.038, +0.385] |
| kNN | MAE 0.5h | M | IMPROVES | −0.008 [−0.443, +0.287] |

## Decision — MARGINAL, by the rule fixed before the run

| direction | M/A | IMPROVES (need 11) | confirmed harm | kNN losses read as dilution | |
|---|---|---|---|---|---|
| MFE | M | 4 of 20 | 0 | 1 (kNN 1h) | does not clear |
| MAE | M | 4 of 20 | 0 | 0 | does not clear |

**Verdict: MARGINAL.** Neither direction reaches 11 of 20. Reported and stopped; nothing propagated.

## What it says — a different shape from every earlier candidate

- **No harm anywhere.** This is the first candidate in this thread with zero confirmed harm. Of 80 paired tests, **8 are significantly better and 1 is worse**, where chance alone gives about 2 on each side. Hour-of-day, hedge quality and the four combined all leaned toward harm (the combination ran 7 better to 14 worse).
- **One coherent result: Linear QR on MAE.**
  - Skill improves at 2h, 5h and 10h (+0.07, +0.10, +0.16), growing with horizon, and 1h leans the same way.
  - At each of those cells, market_vol's own importance clears zero (+0.07, +0.12, +0.21). The gain traces to the column, not to refit noise.
  - Linear QR's MAE 10h skill goes from +3.21% to +3.37%, the highest MAE skill of any model so far. That level is a later look at already-scored rows; the paired difference is the new measurement.
  - This is the pattern vol_48_1m showed before it was adopted: consistent across horizons, growing with horizon, traceable to the column.
- **The other improvements don't trace to the column.** QTREE and CQR MFE 5h/10h and kNN MAE 0.5h improve on calibration, but market_vol's importance there is indistinguishable from zero. Treat them as refit variation.
- **The tree models lean positive on MAE skill but never clear.** QTREE and CQR gain +0.18 to +0.31 at MAE 1h–5h, every interval touching zero.
- **Why the rule says MARGINAL anyway:** it asks for a majority of all 20 cells per direction, across all four models. A gain confined to one model can't clear that by design, however clean it is. Whether a single-model result deserves its own follow-up is a decision for the plan, not taken here.

## Linear QR / MAE — all five horizons: ADOPT for this model and direction, 2026-10-12

Still tag **MARKET-VOL**. `newfeat.py --stage mvol_linear`, log `logs/newfeat_mvol_linear.log` (310s). Linear QR only, MAE only. Baseline: the current MAE features (vol_48_1m, vratio, vol_slope, sandwich, off_mark), paired against the cached Linear QR MAE predictions (5bd8d15af8c8). New: the same plus market_vol, refitted at all five horizons and two-pass enforced. No LP fallbacks.

**What is new here.** The MARKET-VOL run above already scored all five horizons. The five paired deltas reproduce it exactly (asserted), so they are a check, not a new measurement. New: market_vol's importance at 0.5h and 1h, the five-horizon net effect, and the 10h plain miss. Importance at 2h/5h/10h is a fresh draw by the same method; it agrees with the earlier one to within 0.002.

**Rule, fixed before the run.** ADOPT if both hold:
- **(a) No harm:** no horizon has a significantly worse skill or gap.
- **(b) Net improvement:** the mean of the five paired skill gains has a day-clustered 95% interval entirely above zero. The same day resamples are used at every horizon, so the average is resampled jointly.

**Gap filled:** the brief's "no real harm" and "net effect a genuine improvement" are read as (a) and (b).

| h | M/A | skill base → +mvol | skill Δ [95% CI] | gap base → +mvol | gap Δ [95% CI] | market_vol importance [95% CI] |
|---|---|---|---|---|---|---|
| 0.5h | M | +2.39 → +2.39 | −0.005 [−0.046, +0.039] | 2.16 → 2.14 | −0.017 [−0.099, +0.082] | −0.009 [−0.044, +0.042] |
| 1h | M | +2.25 → +2.28 | +0.025 [−0.011, +0.060] | 2.45 → 2.44 | −0.016 [−0.099, +0.084] | +0.039 [−0.003, +0.078] |
| 2h | M | +2.32 → +2.39 | **+0.071** [+0.022, +0.121] | 2.76 → 2.72 | −0.044 [−0.146, +0.064] | **+0.071** [+0.019, +0.121] |
| 5h | M | +2.74 → +2.84 | **+0.101** [+0.012, +0.187] | 3.04 → 3.01 | −0.029 [−0.132, +0.092] | **+0.122** [+0.032, +0.221] |
| 10h | M | +3.21 → +3.37 | **+0.164** [+0.017, +0.315] | 3.03 → 3.04 | +0.016 [−0.118, +0.171] | **+0.211** [+0.040, +0.385] |

| decision input | M/A | value |
|---|---|---|
| (a) horizons with a significantly worse measure | M | **none** |
| (b) mean paired skill gain, five horizons | M | **+0.071** [+0.011, +0.132] |

**Verdict: ADOPT market_vol for Linear QR / MAE.** Both conditions hold. The gain is zero at 0.5h, leans positive at 1h, and is confirmed and growing from 2h to 10h. At each horizon, market_vol's own importance matches the size of the skill gain, so the gain is the column's. Calibration doesn't move at any horizon: every gap interval straddles zero. **The registry rebuild for this model and direction is the next build. Nothing was written to the registry here.**

## Plain miss — MAE 10h, average distance between the actual move and the median guess

Same units and framing as **PLAIN-MISS**: mean |actual − q50|, in sigma, held out, 18,064 rows.

| model | M/A | average miss, σ | vs climatology |
|---|---|---|---|
| Climatology | M | 1.949 (reproduces PLAIN-MISS) | — |
| Linear QR, without market_vol | M | 1.908 (reproduces PLAIN-MISS) | −2.1% |
| **Linear QR, with market_vol** | M | **1.905** | −2.2% |

| number | M/A |
|---|---|
| with − without | M, **−0.0026σ** [−0.0053, −0.0001] |

**In plain terms:** adding market-wide volatility makes the 10h median guess miss by 0.0026σ less on average. That is real (the interval clears zero, just) and very small: about a tenth of a percent of the typical miss. It moves Linear QR's lead over climatology from 2.1% to 2.2%. The +0.16-point skill gain at 10h is measured over all five quantiles. This figure covers the median alone. How the gain splits across quantiles was not measured.

---

# ROLLING-WINDOW — a trailing 9-month train against the full history: SAME OR WORSE, 2026-10-12

Tag: **ROLLING-WINDOW**. `rolling_window.py`, log `logs/rolling_window.log` (523s). The full registry: five models × five horizons × two directions = 50 cells, each scored on HO1 (8,200 rows, 39 days) and HO2 (9,864 rows, 40 days). Current best config: MAE on vol_48_1m, MFE on vol_48. Full-history predictions are the cached registry (fingerprints 9e332d92a294 / 5bd8d15af8c8, both matched).

**A corrected premise.** The brief assumed a ~667-day fit block. On the 53,757-episode population, the 1-minute backfill wall sets the start, and the fit block spans **386 days**. A 12-month window would have dropped about 3% of train. So the window is the shortest the brief allows: **9 months before the held-out start, training rows on or after 2025-10-18.**

| span | M/A | dates | rows | days |
|---|---|---|---|---|
| full train | M | 2025-06-26 → 2026-04-30 | 22,645 | 309 |
| window train | M | 2025-10-18 → 2026-04-30 | 17,965 (79.3%) | 195 |
| dropped | M | 2025-06-26 → 2025-10-17 | 4,680 | 114 |
| val (unchanged) | M | 2026-05-01 → 2026-07-17 | 13,048 | 78 |
| held out (unchanged) | M | 2026-07-18 → 2026-10-04 | 18,064 | 79 |

**Only the training span changes.** Val, held out and every hyperparameter are untouched. Climatology's quantiles come from the window. Linear QR and kNN standardise on the window, and kNN draws neighbours from the smaller pool. Skill for both versions uses one fixed denominator: the cached full-history Climatology.

| check | M/A |
|---|---|
| full-history QTREE through this script's builder vs the cache, MFE / MAE | M, **0** / **0**: the builder reproduces the registry |
| Linear QR LP fallbacks | M, 0 |

**Rule, fixed before the run.** Per cell and half, on the paired gap difference (window − full): TIGHTER if the interval is entirely below zero, LOOSER if entirely above, SAME otherwise. **RECENCY MATTERS** if, on HO2, at least 26 of 50 cells are TIGHTER and at most 2 are LOOSER. Otherwise **SAME OR WORSE**. **Gap filled:** "meaningfully tighter, especially on HO2" is read as that HO2 gate. HO1 and skill are reported, not gated.

## Counts

| model | dir | M/A | HO1 tighter | HO1 looser | HO2 tighter | HO2 looser |
|---|---|---|---|---|---|---|
| Climatology | MFE | M | 0 | 1 | 0 | 3 |
| Climatology | MAE | M | 0 | 2 | 0 | **5** |
| Linear QR | MFE | M | 0 | 0 | 2 | 0 |
| Linear QR | MAE | M | 1 | 0 | 0 | 2 |
| QTREE | MFE | M | 0 | 0 | 1 | 0 |
| QTREE | MAE | M | 0 | 1 | 0 | 4 |
| kNN | MFE | M | 0 | 0 | 1 | 0 |
| kNN | MAE | M | 0 | 0 | 0 | 1 |
| CQR | MFE | M | 0 | 0 | 1 | 0 |
| CQR | MAE | M | 0 | 1 | 0 | 1 |

| half | M/A | gap TIGHTER | gap LOOSER | gap SAME | skill sig. better | skill sig. worse |
|---|---|---|---|---|---|---|
| HO1 | M | 1 | 5 | 44 | **14** | 1 |
| HO2 | M | 5 | **16** | 29 | **11** | 2 |

**Verdict: SAME OR WORSE.** On HO2, 5 of 50 cells are tighter (26 needed) and 16 are looser (2 allowed). **Recency alone doesn't fix the calibration drift. It makes it worse on HO2.** The earlier inconclusive recurrence result stands. The walk-forward build is not justified by this test.

## Every cell with a significant change

41 of the 100 cells. Bold = the interval clears zero. The full 100-cell table is in the log.

| half | model | cell | M/A | gap full → window | gap Δ [95% CI] | | skill full → window | skill Δ [95% CI] |
|---|---|---|---|---|---|---|---|---|
| HO1 | Climatology | MFE 0.5h | M | 0.66 → 0.56 | -0.098 [-0.253,+0.100] | SAME | +0.00 → +0.08 | **+0.083** [+0.015,+0.140] |
| HO1 | Climatology | MFE 10h | M | 1.46 → 1.68 | **+0.217** [+0.020,+0.258] | LOOSER | +0.00 → -0.08 | **-0.076** [-0.138,-0.002] |
| HO1 | Climatology | MAE 2h | M | 1.51 → 1.57 | **+0.054** [+0.010,+0.105] | LOOSER | +0.00 → +0.03 | **+0.033** [+0.005,+0.063] |
| HO1 | Climatology | MAE 5h | M | 1.59 → 1.79 | **+0.200** [+0.088,+0.246] | LOOSER | +0.00 → +0.02 | +0.015 [-0.014,+0.057] |
| HO1 | Linear QR | MFE 0.5h | M | 0.48 → 0.57 | +0.095 [-0.122,+0.222] | SAME | +3.78 → +4.05 | **+0.275** [+0.176,+0.364] |
| HO1 | Linear QR | MFE 1h | M | 0.60 → 0.66 | +0.059 [-0.088,+0.321] | SAME | +4.38 → +4.60 | **+0.224** [+0.088,+0.347] |
| HO1 | Linear QR | MAE 0.5h | M | 1.53 → 1.56 | +0.032 [-0.015,+0.089] | SAME | +2.48 → +2.59 | **+0.106** [+0.051,+0.171] |
| HO1 | Linear QR | MAE 1h | M | 1.68 → 1.70 | +0.022 [-0.033,+0.095] | SAME | +2.48 → +2.67 | **+0.192** [+0.113,+0.272] |
| HO1 | Linear QR | MAE 2h | M | 1.71 → 1.59 | **-0.127** [-0.180,-0.021] | TIGHTER | +2.44 → +2.64 | **+0.199** [+0.099,+0.300] |
| HO1 | Linear QR | MAE 5h | M | 1.60 → 1.60 | -0.002 [-0.083,+0.089] | SAME | +2.75 → +2.94 | **+0.188** [+0.058,+0.307] |
| HO1 | QTREE | MAE 0.5h | M | 1.41 → 1.49 | +0.073 [-0.018,+0.188] | SAME | +2.00 → +2.26 | **+0.266** [+0.113,+0.424] |
| HO1 | QTREE | MAE 1h | M | 1.47 → 1.48 | +0.010 [-0.090,+0.122] | SAME | +1.89 → +2.07 | **+0.180** [+0.050,+0.298] |
| HO1 | QTREE | MAE 5h | M | 1.37 → 1.54 | **+0.168** [+0.021,+0.274] | LOOSER | +2.15 → +2.25 | +0.101 [-0.023,+0.222] |
| HO1 | CQR | MAE 0.5h | M | 1.15 → 1.26 | **+0.112** [+0.031,+0.268] | LOOSER | +2.05 → +2.31 | **+0.269** [+0.118,+0.426] |
| HO1 | CQR | MAE 1h | M | 1.01 → 1.04 | +0.029 [-0.130,+0.130] | SAME | +1.96 → +2.15 | **+0.184** [+0.059,+0.300] |
| HO2 | Climatology | MFE 2h | M | 2.55 → 2.88 | **+0.326** [+0.172,+0.421] | LOOSER | +0.00 → -0.11 | -0.106 [-0.238,+0.005] |
| HO2 | Climatology | MFE 5h | M | 3.32 → 3.56 | **+0.241** [+0.121,+0.282] | LOOSER | +0.00 → -0.12 | **-0.117** [-0.178,-0.048] |
| HO2 | Climatology | MFE 10h | M | 3.10 → 3.32 | **+0.223** [+0.086,+0.272] | LOOSER | +0.00 → -0.09 | **-0.086** [-0.159,-0.002] |
| HO2 | Climatology | MAE 0.5h | M | 2.48 → 2.54 | **+0.055** [+0.029,+0.130] | LOOSER | +0.00 → +0.00 | +0.004 [-0.042,+0.059] |
| HO2 | Climatology | MAE 1h | M | 2.89 → 2.94 | **+0.049** [+0.020,+0.078] | LOOSER | +0.00 → +0.03 | **+0.031** [+0.002,+0.066] |
| HO2 | Climatology | MAE 2h | M | 3.23 → 3.35 | **+0.120** [+0.089,+0.152] | LOOSER | +0.00 → +0.01 | +0.006 [-0.029,+0.046] |
| HO2 | Climatology | MAE 5h | M | 3.80 → 4.05 | **+0.249** [+0.201,+0.306] | LOOSER | +0.00 → -0.04 | -0.044 [-0.086,+0.001] |
| HO2 | Climatology | MAE 10h | M | 4.26 → 4.33 | **+0.071** [+0.027,+0.115] | LOOSER | +0.00 → +0.07 | +0.072 [-0.011,+0.145] |
| HO2 | Linear QR | MFE 0.5h | M | 1.10 → 1.09 | -0.014 [-0.118,+0.040] | SAME | +4.90 → +5.15 | **+0.254** [+0.046,+0.444] |
| HO2 | Linear QR | MFE 1h | M | 1.64 → 1.62 | -0.014 [-0.120,+0.070] | SAME | +4.95 → +5.20 | **+0.256** [+0.111,+0.404] |
| HO2 | Linear QR | MFE 5h | M | 3.25 → 3.07 | **-0.180** [-0.223,-0.067] | TIGHTER | +4.84 → +4.88 | +0.050 [-0.027,+0.112] |
| HO2 | Linear QR | MFE 10h | M | 3.08 → 2.89 | **-0.194** [-0.303,-0.048] | TIGHTER | +4.65 → +4.73 | +0.079 [-0.015,+0.156] |
| HO2 | Linear QR | MAE 1h | M | 3.30 → 3.41 | **+0.116** [+0.031,+0.181] | LOOSER | +2.07 → +2.28 | **+0.207** [+0.035,+0.377] |
| HO2 | Linear QR | MAE 2h | M | 3.84 → 3.91 | +0.077 [-0.020,+0.161] | SAME | +2.21 → +2.42 | **+0.205** [+0.069,+0.334] |
| HO2 | Linear QR | MAE 5h | M | 4.40 → 4.48 | **+0.079** [+0.008,+0.170] | LOOSER | +2.73 → +2.86 | +0.125 [-0.056,+0.286] |
| HO2 | Linear QR | MAE 10h | M | 4.73 → 4.73 | -0.006 [-0.075,+0.059] | SAME | +3.51 → +3.70 | **+0.183** [+0.023,+0.325] |
| HO2 | QTREE | MFE 10h | M | 3.12 → 3.03 | **-0.091** [-0.166,-0.015] | TIGHTER | +4.28 → +4.32 | +0.041 [-0.101,+0.161] |
| HO2 | QTREE | MAE 0.5h | M | 2.63 → 2.64 | +0.018 [-0.066,+0.135] | SAME | +1.87 → +2.09 | **+0.225** [+0.087,+0.378] |
| HO2 | QTREE | MAE 1h | M | 3.07 → 3.18 | **+0.109** [+0.013,+0.180] | LOOSER | +1.54 → +1.75 | **+0.213** [+0.060,+0.355] |
| HO2 | QTREE | MAE 2h | M | 3.50 → 3.79 | **+0.292** [+0.216,+0.370] | LOOSER | +1.81 → +1.88 | +0.074 [-0.056,+0.212] |
| HO2 | QTREE | MAE 5h | M | 4.19 → 4.28 | **+0.095** [+0.008,+0.196] | LOOSER | +2.45 → +2.45 | -0.001 [-0.142,+0.147] |
| HO2 | QTREE | MAE 10h | M | 4.55 → 4.63 | **+0.085** [+0.017,+0.171] | LOOSER | +3.15 → +3.13 | -0.021 [-0.197,+0.171] |
| HO2 | CQR | MFE 5h | M | 2.81 → 2.62 | **-0.189** [-0.279,-0.031] | TIGHTER | +4.55 → +4.65 | +0.104 [-0.022,+0.222] |
| HO2 | CQR | MAE 0.5h | M | 2.69 → 2.68 | -0.010 [-0.133,+0.190] | SAME | +1.88 → +2.11 | **+0.230** [+0.096,+0.379] |
| HO2 | CQR | MAE 1h | M | 2.89 → 2.89 | +0.002 [-0.088,+0.076] | SAME | +1.64 → +1.87 | **+0.229** [+0.075,+0.372] |
| HO2 | CQR | MAE 2h | M | 3.42 → 3.59 | **+0.174** [+0.083,+0.256] | LOOSER | +1.95 → +2.06 | +0.111 [-0.022,+0.242] |

## What it says

- **Calibration gets worse with recent-only training, and it is worst where it was meant to help.** On HO2, 16 cells loosen against 5 that tighten. The clearest case is **Climatology: 8 of its 10 HO2 cells loosen**, all five on MAE. Climatology has no features. So the unconditional distribution of the most recent seven months sits *further* from HO2 than the full history does. Dropping old data doesn't bring training closer to the drifted period. It moves it away.
- **Skill moves the other way.** The window improves skill in 14 HO1 cells and 11 HO2 cells, against 1 and 2 worse, where chance gives about 1 on each side. The gains come almost entirely from the feature models at short horizons (0.5h to 2h) and from Linear QR, about +0.2 to +0.3 points. Climatology gains no skill.
- **Reading, not tested:** recent data seems to carry a sharper conditional relationship between features and travel, which is what skill rewards. At the same time it carries a worse estimate of the overall *level*, which is what calibration measures. The two move in opposite directions in this one test.
- **Weak-contrast caveat, as stated before the run:** the window drops only the oldest 21% of train. A shorter window was outside the brief's 9–12 month range and was not tried.

Nothing in the registry was written.

---

# REGISTRY-CONSOLIDATED — the standing registry is Climatology, Linear QR, CQR, 2026-10-12

Tag: **REGISTRY-CONSOLIDATED**. A decision record with no new measurement, so it has no M/A rows. Code: `envelope.py` (`MODELS`), effective for every stage written from here on.

- **Kept:** Climatology (the fixed denominator), Linear QR, CQR.
- **Retired as registry entries:** QTREE and kNN. Nothing re-fits them going forward. **Every published QTREE and kNN number above stays as the record. Nothing was deleted.**
- **QTREE stays as code**, because it is CQR's internal machinery: CQR is QTREE recentred and widened on val. It's a component of CQR, not a registry entry competing for a slot.
- **kNN stays as code** only so the historical stages that published kNN numbers still reproduce them.

What the code does to keep the record intact:

| change | why |
|---|---|
| `RETIRED_MODELS` (QTREE, kNN) and `REGISTRY_UNTIL_2026_10_12` (the old five, in published order) | Historical stages are pinned to the five-model list, so their published numbers still reproduce: `vol1m.mae_registry` (VOL48-1M-REGISTRY) and `rolling_window.py` (ROLLING-WINDOW). `dependence.py --model` still accepts QTREE. |
| `save_cache` carries forward every cache key a stage does not rewrite | Without it, the next three-model refit would silently delete the cached QTREE/kNN predictions that importance.py, copula.py, vol1m.py, newfeat.py and rolling_window.py read. It is safe because load_or_fit has already refused any cache whose fingerprint differs. |
| The legacy-cache verifier refits every cheap model the cache holds, not only the requested ones; stages look fitters up in `ALL_FITTERS` | Climatology alone doesn't depend on the features, so it could not catch a feature change. The verifier keeps checking QTREE and kNN cells where they exist. |

Not yet run under the consolidated registry: everything. The first stage to run under it will refit or reload three models, not five.

---

# TAIL-CLASSIFIER — is this episode likely to be violent: BOTH MODELS CLEAR, logistic slightly ahead, 2026-10-12

Tag: **TAIL-CLASSIFIER**. `tail_classifier.py`, log `logs/tail_classifier.log` (191s). Matched 53,757-episode set, harness.Split unchanged (train 22,645 / val 13,048 / held out 18,064, ≥ 2026-07-18, touched once).

**A magnitude target, different in kind** from the envelope quantiles (how far, as a distribution) and from the planned direction target (which way). Per horizon: violent = the spread's largest **upward** move exceeds its train 90th percentile, **or** its largest **downward** move exceeds its own. Moves come from 1-minute closes, in entry sigma, unclamped. **Not sign-folded:** MAE/MFE are unfolded back to up/down, so each side of the market is held to its own threshold and the entry sign plays no part in the label. Thresholds come from TRAIN rows only.

**Features:** the confirmed five, with both direction-matched volatility columns because the target spans both directions: vol_48, vol_48_1m, vratio, vol_slope, sandwich, off_mark. **Models:** logistic regression (standardised on train, default L2) and the harness gradient-boosted classifier (harness.TREE, iterations chosen on val by AUC).

**Rule, fixed before the run.** A cell passes the project's classification bar (harness.passes) only if all three hold: held-out AUC > 0.55 (GATE_AUC, reused); day-clustered 95% CI lower bound > 0.50; and AUC above the whole permutation null (15 row-shuffles + 15 day-shuffles of the fit-block labels, refitted identically, with both models facing the same shuffles). A model **CLEARS** if it passes at 3 or more of the 5 horizons. **Gap filled:** the brief didn't say how many horizons; majority was chosen as the bar.

*Added 2026-10-13 after review (Code Checker); no number changed.* The 3-of-5 bar was the builder's choice, **not precedent**: the recurrence track (`drift_recur.py`) used 70%: 7 of 10 cells at a majority of decisive cuts, with at least 2 decisive cuts. The five horizons are nested windows from the same entry, so 3 of 5 is not five independent tests. The test ran **10 cells** (2 models × 5 horizons). Chance passes expected: at most about 0.3 of 10, because the permutation leg alone lets a null cell through with probability at most 1/31 (30 shuffles). All 10 passed with AUC 0.70–0.72. **The result to carry is GBDT − logistic, not the pass:** the EITHER target (STATE.md, AUC 0.6647 / 0.6807) already showed magnitude is predictable, so a clear was expected.

| check | M/A |
|---|---|
| unfold: up/down from MAE/MFE vs read straight off the raw 30m path | M, max diff **0** |
| sign(z_entry) alone, AUC by horizon | M, 0.496 / 0.493 / 0.499 / 0.505 / 0.509: the label carries no direction, as designed |

## Thresholds and base rates

| h | M/A | up p90, σ | down p90, σ | train | val | held out | HO1 | HO2 |
|---|---|---|---|---|---|---|---|---|
| 0.5h | M | 1.582 | 1.605 | 0.193 | 0.157 | 0.180 | 0.176 | 0.184 |
| 1h | M | 2.158 | 2.194 | 0.195 | 0.161 | 0.177 | 0.172 | 0.181 |
| 2h | M | 2.949 | 3.001 | 0.195 | 0.153 | 0.173 | 0.171 | 0.175 |
| 5h | M | 4.275 | 4.372 | 0.196 | 0.162 | 0.179 | 0.183 | 0.175 |
| 10h | M | 5.755 | 5.802 | 0.196 | 0.172 | 0.180 | 0.195 | 0.168 |

The share of violent episodes is about 19.5% on train and 17–18% on held out. The later periods are somewhat calmer at the same thresholds.

## The ten cells

| h | model | M/A | held-out AUC [95% CI] | permutation null max (day-shuffle range) | iters | gate |
|---|---|---|---|---|---|---|
| 0.5h | logistic | M | **0.7150** [0.6991, 0.7318] | 0.6685 (0.3179–0.6143) | — | PASS |
| 0.5h | GBDT | M | **0.7093** [0.6880, 0.7272] | 0.5434 (0.4263–0.5278) | 76 | PASS |
| 1h | logistic | M | **0.7125** [0.6961, 0.7289] | 0.7029 (0.3321–0.5817) | — | PASS |
| 1h | GBDT | M | **0.7069** [0.6863, 0.7278] | 0.5486 (0.4141–0.5359) | 47 | PASS |
| 2h | logistic | M | **0.7086** [0.6929, 0.7248] | 0.6215 (0.3239–0.6036) | — | PASS |
| 2h | GBDT | M | **0.7034** [0.6863, 0.7212] | 0.5427 (0.4008–0.5417) | 65 | PASS |
| 5h | logistic | M | **0.7063** [0.6907, 0.7208] | 0.6343 (0.2978–0.6202) | — | PASS |
| 5h | GBDT | M | **0.7003** [0.6856, 0.7145] | 0.5643 (0.4205–0.5643) | 20 | PASS |
| 10h | logistic | M | **0.7144** [0.6995, 0.7323] | 0.6660 (0.3128–0.6660) | — | PASS |
| 10h | GBDT | M | **0.7104** [0.6957, 0.7284] | 0.6062 (0.4690–0.5655) | 41 | PASS |

*Added 2026-10-13 after review (Code Checker); no number changed.* **The logistic passes are real but narrow at 1h.** Its permutation null is wide: the row-shuffle max reaches 0.7029 at 1h, only 0.0096 below the real 0.7125, and the day-shuffle range at 5h runs 0.2978–0.6202. GBDT's null stays near 0.5 (max 0.54–0.61), so it is the stronger evidence. *Reading, not tested:* a logistic model fitted to shuffled labels still ranks by a random linear direction, and in this feature space any such direction loads on volatility, so it scores far from 0.5 with a random sign.

## Does complexity help? — paired held-out AUC, GBDT − logistic

| h | M/A | GBDT − logistic [95% CI] | |
|---|---|---|---|
| 0.5h | M | −0.0057 [−0.0130, +0.0014] | no difference |
| 1h | M | −0.0055 [−0.0118, +0.0006] | no difference |
| 2h | M | **−0.0052** [−0.0099, −0.0005] | logistic better |
| 5h | M | **−0.0060** [−0.0098, −0.0022] | logistic better |
| 10h | M | **−0.0040** [−0.0072, −0.0005] | logistic better |

## Decision

**Verdict: BOTH CLEAR, at 5 of 5 horizons each.** Per the brief, the next prompt is the tail-specific quantile refinement for the flagged subset. It was not started.

**Complexity does not help on the tail.** The boosted classifier is never better. It is significantly worse at 2h, 5h and 10h, by about 0.005 AUC: small, but one-directional. At 5h it stopped after 20 iterations on val. This matches the rest of the project: the simple linear model leads.

## How to read it

- **AUC 0.71 is strong for this project, and it is not without precedent.** Direction and reversion targets sat near 0.50 (unfolded reversion's 0.59 was a sign artifact). A related earlier magnitude target, "did the spread move far at all" (EITHER), scored 0.6647. This result fits that pattern: magnitude is predictable, direction is not.
- **The signal is very likely the familiar one: volatility.** The target asks whether the spread will move a long way in sigma units, and recent volatility in sigma units (vol_48) has been the dominant predictor of travel distance throughout. *Reading, not tested:* importance was not part of this brief. A rerun with importance would show whether anything beyond the volatility columns contributes.
- **Why logistic's permutation null is so wide** (row-shuffle maxima up to 0.70): a logistic model fit to shuffled labels still ranks held-out rows by *some* linear mix of the features. When one feature strongly predicts the real target, a random sign or weight on it can land far above or below 0.5. That is the null working as intended. It made logistic's 1h pass narrow (0.7125 against a null max of 0.7029). Every other cell clears its null by 0.01 or more.

Nothing in the registry was written.

---

# TAIL-REFINE — step 1, does the classifier know anything new: PASSES by the rule, 2026-10-12

Tag: **TAIL-REFINE**. `tail_classifier.py --stage incremental`, log `logs/tail_refine.log`. The same population, split and "violent" labels as **TAIL-CLASSIFIER**. The logistic classifier was refitted and reproduces the published AUCs to 4 decimals at all five horizons (asserted). Registry caches were fingerprint-checked: 9e332d92a294 (MFE) and 5bd8d15af8c8 (MAE), both matched. Held-out rows were scored before in TAIL-CLASSIFIER. The paired differences here are the new measurement.

**Rule, fixed before the run.** NEW TAIL INFORMATION if the logistic classifier beats ALL FOUR comparators (vol_48 alone, vol_48_1m alone, Linear QR q95, CQR q95), each by a paired day-clustered AUC difference clearing zero, at 3 or more of 5 horizons. Otherwise the volatility signal is restated: stop.

**Gaps filled, before the run:**
- The registry has no q90. **q95**, the nearest quantile it fits, is used.
- The target covers either side, while the registry forecasts MAE and MFE separately. The comparator score is the **larger of the predicted MAE q95 and MFE q95**.
- Registry predictions are the cached ones. market_vol is adopted for Linear QR / MAE, but that rebuild hasn't been done, so it is not included.

## Held-out AUC for "violent", and the classifier's paired margin

| h | score | M/A | AUC [95% CI] | classifier − this [95% CI] | beats? |
|---|---|---|---|---|---|
| 0.5h | **logistic classifier** | M | 0.7150 [0.6991, 0.7318] | — | |
| 0.5h | vol_48 alone | M | 0.6371 [0.6248, 0.6520] | **+0.0779** [+0.0571, +0.0981] | yes |
| 0.5h | vol_48_1m alone | M | 0.6228 [0.6044, 0.6416] | **+0.0922** [+0.0668, +0.1198] | yes |
| 0.5h | Linear QR q95 | M | 0.7000 [0.6779, 0.7185] | **+0.0150** [+0.0097, +0.0209] | yes |
| 0.5h | CQR q95 | M | 0.6937 [0.6740, 0.7110] | **+0.0213** [+0.0156, +0.0265] | yes |
| 1h | **logistic classifier** | M | 0.7125 [0.6961, 0.7289] | — | |
| 1h | vol_48 alone | M | 0.6570 [0.6420, 0.6716] | **+0.0554** [+0.0357, +0.0765] | yes |
| 1h | vol_48_1m alone | M | 0.6463 [0.6290, 0.6632] | **+0.0662** [+0.0431, +0.0920] | yes |
| 1h | Linear QR q95 | M | 0.6875 [0.6660, 0.7080] | **+0.0250** [+0.0172, +0.0323] | yes |
| 1h | CQR q95 | M | 0.6804 [0.6600, 0.7001] | **+0.0320** [+0.0250, +0.0386] | yes |
| 2h | **logistic classifier** | M | 0.7086 [0.6929, 0.7248] | — | |
| 2h | vol_48 alone | M | 0.6598 [0.6424, 0.6745] | **+0.0489** [+0.0299, +0.0674] | yes |
| 2h | vol_48_1m alone | M | 0.6508 [0.6329, 0.6693] | **+0.0579** [+0.0381, +0.0787] | yes |
| 2h | Linear QR q95 | M | 0.6873 [0.6686, 0.7056] | **+0.0213** [+0.0141, +0.0291] | yes |
| 2h | CQR q95 | M | 0.6734 [0.6545, 0.6908] | **+0.0352** [+0.0266, +0.0450] | yes |
| 5h | **logistic classifier** | M | 0.7063 [0.6907, 0.7208] | — | |
| 5h | vol_48 alone | M | 0.6740 [0.6570, 0.6895] | **+0.0323** [+0.0182, +0.0450] | yes |
| 5h | vol_48_1m alone | M | 0.6704 [0.6528, 0.6852] | **+0.0359** [+0.0212, +0.0513] | yes |
| 5h | Linear QR q95 | M | 0.6958 [0.6803, 0.7112] | **+0.0105** [+0.0035, +0.0179] | yes |
| 5h | CQR q95 | M | 0.6741 [0.6589, 0.6895] | **+0.0322** [+0.0232, +0.0412] | yes |
| 10h | **logistic classifier** | M | 0.7144 [0.6995, 0.7323] | — | |
| 10h | vol_48 alone | M | 0.6870 [0.6716, 0.7023] | **+0.0273** [+0.0162, +0.0386] | yes |
| 10h | vol_48_1m alone | M | 0.6867 [0.6715, 0.7047] | **+0.0277** [+0.0155, +0.0403] | yes |
| 10h | Linear QR q95 | M | 0.7096 [0.6937, 0.7293] | +0.0047 [−0.0014, +0.0105] | **no** |
| 10h | CQR q95 | M | 0.6883 [0.6742, 0.7036] | **+0.0260** [+0.0177, +0.0350] | yes |

**Verdict by the rule: NEW TAIL INFORMATION. The classifier beats all four at 4 of 5 horizons (0.5h–5h).** At 10h, Linear QR's own q95 ties it.

## Logistic permutation importance — AUC points lost when shuffled, held out

10 shuffles per set, day-clustered 95% interval.

| feature | M/A | 0.5h | 1h | 2h | 5h | 10h |
|---|---|---|---|---|---|---|
| vol_48 | M | +0.024 | +0.039 | +0.042 | +0.049 | +0.048 |
| vol_48_1m | M | +0.032 | +0.032 | +0.046 | +0.064 | +0.072 |
| vratio | M | +0.022 | +0.014 | +0.010 | +0.005 | +0.003 |
| vol_slope | M | +0.085 | +0.067 | +0.058 | +0.036 | +0.028 |
| sandwich | M | −0.000 | −0.000 | −0.000 | +0.001 | +0.001 |
| off_mark | M | −0.001 | −0.000 | −0.000 | +0.000 | +0.000 |
| **vol pair, jointly** | M | **+0.096** [+0.086, +0.105] | **+0.117** [+0.107, +0.125] | **+0.139** [+0.126, +0.151] | **+0.177** [+0.162, +0.192] | **+0.194** [+0.178, +0.212] |
| **other four, jointly** | M | **+0.122** [+0.102, +0.142] | **+0.093** [+0.076, +0.114] | **+0.080** [+0.062, +0.098] | **+0.048** [+0.035, +0.059] | **+0.037** [+0.026, +0.048] |

Single-feature intervals are in the log.

## Probability calibration, carried forward

| h | M/A | mean predicted, held out (HO1 / HO2) | actual: train | actual: held out (HO1 / HO2) |
|---|---|---|---|---|
| 0.5h | M | 0.193 (0.188 / 0.197) | 0.193 | 0.180 (0.176 / 0.184) |
| 1h | M | 0.196 (0.191 / 0.200) | 0.195 | 0.177 (0.172 / 0.181) |
| 2h | M | 0.197 (0.194 / 0.201) | 0.195 | 0.173 (0.171 / 0.175) |
| 5h | M | 0.202 (0.198 / 0.204) | 0.196 | 0.179 (0.183 / 0.175) |
| 10h | M | 0.199 (0.196 / 0.202) | 0.196 | 0.180 (0.195 / 0.168) |

The classifier's probabilities run about 2 points high on held out, as predicted. They match the train base rate, not the calmer held-out one. At 10h on HO2 they run 3.4 points high.

## What it says

- **The rule is met, and the meaning is narrower than "new information."** The classifier beats volatility alone by a wide margin (+0.03 to +0.09). It beats the registry's own q95 by a modest one (+0.01 to +0.03), and ties Linear QR at 10h.
- **Its extra power comes from features the registry already has.** After the volatility pair, the weight is **vol_slope** (+0.03 to +0.09) and some **vratio**. sandwich and off_mark contribute nothing. Both registry models use vol_slope and vratio. So the classifier is not seeing anything the quantile models cannot see. It **combines the same inputs better for this specific yes/no question**. A model trained directly on "violent" beats a q95 trained for a different job and read off as a proxy.
- **vol_slope's weight falls with horizon and the volatility pair's rises.** Short-horizon violence is about volatility *picking up*. Long-horizon violence is about volatility *level*. Where volatility level dominates (10h), the registry's q95 has already captured it, and the classifier's edge disappears.
- **Implication for Step 2, as a report:** a flagged-subset quantile model would be fitted on the same features. Whatever it gains has to come from fitting them separately on the violent subset, not from new inputs.

**Step 2 was not started.** Open before it can run: (1) what makes an episode "flagged" (a probability cut-off or a top share); (2) what the deciles are deciles of. The "decile 10 is 1.84x too narrow" baseline the brief cites could not be found in this file or the logs, so it is not yet clear what Step 2 should reproduce.

## TAIL-REFINE — step 2, a Linear QR on flagged episodes: DOES NOT WORK, 0 of 10, 2026-10-12

`tail_classifier.py --stage refine`, log `logs/tail_refine_step2.log` (3,311s; the Linear QR solves on the flagged subsets are slow). No LP fallbacks. Registry caches fingerprint-matched. The logistic classifier reproduced TAIL-CLASSIFIER at every horizon (asserted).

**Design choices, made by the user before the build:**
- **Flag** = the top 20% of episodes by classifier score. The cut-off is the 80th percentile of TRAIN scores, per horizon.
- **Deciles** = predicted-magnitude deciles, the counted slice family in envelope.py: deciles of the registry Linear QR's predicted median over held-out rows. They are fixed by the registry, so both versions are sliced on identical rows.

**The subset model.** Linear QR with the registry's own features per direction, fitted on flagged TRAIN rows only and standardised on them. Only the q-axis is enforced: flags differ by horizon, so there is no common row set for the horizon pass. **Refined** = the subset model on flagged held-out rows and the registry Linear QR everywhere else.

**Rule, fixed before the run.** Per direction and horizon, decile 10 is FIXED if the refined |q95 coverage − 0.95| in decile 10 is smaller than the registry's, with the paired interval clearing zero, AND on the flagged rows neither the gap nor skill is significantly worse. A direction WORKS at 3 or more of 5 horizons.

## The flag

| h | M/A | flagged share: train / val / held out | flagged held-out rows | violent rate, flagged / unflagged (held out) |
|---|---|---|---|---|
| 0.5h | M | 0.200 / 0.167 / 0.203 | 3,662 | 0.364 / 0.134 |
| 1h | M | 0.200 / 0.170 / 0.205 | 3,705 | 0.364 / 0.128 |
| 2h | M | 0.200 / 0.177 / 0.208 | 3,755 | 0.353 / 0.126 |
| 5h | M | 0.200 / 0.189 / 0.215 | 3,881 | 0.352 / 0.131 |
| 10h | M | 0.200 / 0.191 / 0.212 | 3,837 | 0.365 / 0.130 |

The flag works as a sorter: flagged episodes are violent about 2.8 times as often as unflagged ones.

## On the flagged held-out rows — subset model vs registry Linear QR, paired

| h | dir | M/A | q95 cover reg → subset | gap pp reg → subset, diff [95% CI] | skill reg → subset, diff [95% CI] |
|---|---|---|---|---|---|
| 0.5h | MFE | M | 0.961 → 0.952 | 0.85 → 0.75, −0.093 [−0.544, +0.325] | +6.63 → +6.20, **−0.438** [−0.811, −0.096] |
| 0.5h | MAE | M | 0.955 → 0.958 | 1.39 → 2.22, **+0.825** [+0.031, +1.018] | +2.96 → +2.09, **−0.868** [−1.360, −0.406] |
| 1h | MFE | M | 0.961 → 0.950 | 1.00 → 0.80, −0.200 [−0.357, +0.307] | +7.29 → +6.99, −0.294 [−0.594, +0.010] |
| 1h | MAE | M | 0.958 → 0.959 | 1.56 → 2.40, +0.848 [−0.035, +1.035] | +1.84 → +1.16, **−0.678** [−1.077, −0.281] |
| 2h | MFE | M | 0.945 → 0.939 | 1.87 → 2.08, +0.213 [−0.141, +0.412] | +9.28 → +8.74, **−0.538** [−0.840, −0.242] |
| 2h | MAE | M | 0.957 → 0.959 | 1.44 → 2.76, **+1.321** [+0.532, +1.483] | +2.25 → +1.43, **−0.822** [−1.252, −0.385] |
| 5h | MFE | M | 0.944 → 0.942 | 2.22 → 2.14, −0.088 [−0.244, +0.054] | +9.03 → +8.94, −0.088 [−0.260, +0.114] |
| 5h | MAE | M | 0.955 → 0.959 | 1.55 → 2.30, **+0.747** [+0.297, +0.933] | +2.13 → +1.85, −0.288 [−0.686, +0.042] |
| 10h | MFE | M | 0.941 → 0.946 | 2.18 → 1.65, **−0.526** [−0.669, −0.203] | +9.00 → +9.03, +0.027 [−0.162, +0.206] |
| 10h | MAE | M | 0.950 → 0.953 | 1.08 → 2.23, **+1.145** [+0.045, +1.327] | +3.07 → +2.61, **−0.462** [−1.022, −0.044] |

## Decile 10 of predicted magnitude — the registry is not too narrow there

"x narrow" = the q95 miss rate ÷ its nominal 5%. 1.00x is exact, and above 1 is too narrow.

| h | dir | M/A | q95 cover reg / refined | x narrow reg | x narrow refined | refined − registry, \|cover − 0.95\| [95% CI] |
|---|---|---|---|---|---|---|
| 0.5h | MFE | M | 0.966 / 0.970 | 0.68x | 0.60x | +0.0039 [−0.0006, +0.0081] |
| 0.5h | MAE | M | 0.954 / 0.949 | 0.93x | 1.02x | −0.0026 [−0.0078, +0.0074] |
| 1h | MFE | M | 0.968 / 0.963 | 0.64x | 0.74x | −0.0050 [−0.0095, +0.0005] |
| 1h | MAE | M | 0.953 / 0.951 | 0.94x | 0.97x | −0.0017 [−0.0039, +0.0041] |
| 2h | MFE | M | 0.946 / 0.947 | 1.08x | 1.05x | −0.0017 [−0.0050, +0.0033] |
| 2h | MAE | M | 0.955 / 0.950 | 0.90x | 1.00x | −0.0050 [−0.0085, +0.0085] |
| 5h | MFE | M | 0.946 / 0.944 | 1.08x | 1.12x | +0.0017 [−0.0036, +0.0035] |
| 5h | MAE | M | 0.952 / 0.952 | 0.96x | 0.95x | +0.0006 [−0.0056, +0.0043] |
| 10h | MFE | M | 0.947 / 0.952 | 1.06x | 0.95x | −0.0007 [−0.0095, +0.0081] |
| 10h | MAE | M | 0.950 / 0.947 | 1.00x | 1.06x | +0.0029 [−0.0062, +0.0073] |

Every decile, and q75 coverage, are in the log.

**Verdict: DOES NOT WORK. Decile 10 fixed at 0 of 5 horizons in both directions.**

## What it says

- **On this measure there was nothing to fix.** The current registry's Linear QR covers its q95 correctly in the top predicted-magnitude decile: 0.64x to 1.08x of nominal at every horizon, in both directions, on 1,807 held-out rows each. The "1.84x too narrow" decile-10 problem the brief describes does not appear for this registry on the matched 53,757-episode set with the 1-minute target. It may come from an earlier population, the 30-minute target, a different model, or a different slicing, and its source couldn't be found.
- **The subset model is worse where it was fitted.** On the flagged rows, skill is significantly worse in 6 of 10 cells and never significantly better. MAE calibration is significantly worse at 4 of 5 horizons. The one improvement is MFE 10h calibration (−0.53pp), with skill unchanged. Fitting on 20% of the training rows costs more precision than the specialisation buys.
- **Together with step 1:** the classifier sorts episodes well (flagged episodes are violent 2.8 times as often). But its edge over the registry came from the same features. A quantile model refitted on its flagged subset cannot use that edge, and the registry already handles the top predicted decile.

**The tail problem, as briefed, stays open, with a corrected starting point.** On this registry and population, the top *predicted* decile is calibrated. If a tail failure remains, it lives somewhere this slicing does not look. Nothing in the registry was written.

---

# META-LABEL — skip / half-size flagged trades: STOPPED at Step 0, ledgers not found, 2026-10-12

Tag: **META-LABEL**. No script was written and nothing was run beyond file searches. Step 0's first check failed, and the brief says to stop there.

**The check.** Locate the three 6-month `run_portfolio_backtest.py` ledgers behind the 12,597 trades, totalling about 12,597.

| finding | M/A |
|---|---|
| where the 12,597 figure comes from | M, commit 9f79fd6 (2026-09-12): "12,597 backtested trades in three independent 6-month windows", 2025-06 → 2026-09 |
| those ledgers in git | M, **never committed**. No commit adds a 6-month ledger. |
| `research/portfolio_backtest_trades.csv`, the backtest's default output path | M, **35 trades, one day (2026-06-12)**. Every run overwrites this file. |
| whole-disk search for `w2d_*.csv` / `*stop10*.csv` | M, none on disk. The w2d ledgers exist in git only. They were added on 2026-09-27, after the 12,597 figure, and are 35-day stop-sweep runs. |
| every trade-level CSV in `research/` checked for row count and span | M, no file or set of three spans six months each from 2025-06 to 2026-09 or totals ~12,597 |

**Also relevant if the ledgers turn up:** they predate commit c287477 (2026-09-27), which found every `opened_at` stamped **one bar early** and the slot invariant printing "max concurrent open: 19 (cap 10)" without failing. Trades would need a +1-bar entry correction before matching to episodes, and the slot-contention measure would be unreliable.

**What exists instead (listed, not chosen):**

| file(s) | M/A | trades | span | in the clean window (≥ 2026-07-18)? |
|---|---|---|---|---|
| `exit_study/grid_run/grid_w2_s050.csv` (2-day window, 0.5σ stop) | M | 3,844 | 2026-08-17 → 2026-09-21 | entirely |
| `exit_study/lookback/lb*_seed*.csv`, `exit_study/rank/*.csv` | M | 415–3,613 each | 2026-08-17 → 2026-09-21 | entirely |
| `rank_experiment/*.csv` | M | up to 12,815 | 2024-09-24 → 2026-06-12 | **none**: all contaminated or validation |

None of these is the 12,597-trade baseline. Using one instead is a change of plan, and the call is the user's.

## META-LABEL Step 0 on `grid_w2_s050.csv` (user's Option 1): STOPPED, 78 clean matched trades, 2026-10-12

`meta_label.py`, log `logs/meta_label_step0.log`. Ledger: `research/exit_study/grid_run/grid_w2_s050.csv`, 3,844 trades, 2026-08-17 → 2026-09-21. Stamps: 2-day window, ratio hedge, entry 3σ, stop 0.5σ, 10 slots, 1-minute exit checks, stop fill 1.005x, 72h cooldown, ranked by theta, 20x.

| check | M/A |
|---|---|
| A. generated after the one-bar entry fix (c287477) | M, **yes**. Max concurrent open 10 (cap 10), no pair open twice at once, min hours_held 0.00 (the bug floored it at 0.50). Written 19:52 against the fix's 19:50 commit, and it carries the cfg_* stamps that fix introduced. |
| B. engine applied liquidation | **no** (from code history). It entered in 440d658, after this ledger. That commit says these ledgers predate it and booked stops at 1.005x, not the measured 1.04x. Any measured damage is a floor. |
| C. trades on a pair with no episode in disloc_meta | M, **3,361 of 3,844**. The episode set samples 3,000 pairs, at most 20 episodes each. |
| C. matched to the exact decision bar (episode label = opened_at − 30 min) | M, **78 of 3,844 = 2.0%**. Within 1 / 2 / 4 / 48 / 336 bars of it: 87 / 97 / 117 / 203 / 353. |
| D. clean / validation / contaminated, matched | M, 78 / 0 / 0. All 3,844 trades are in the clean window. |
| E. 30-minute bars with all 10 slots full | M, **1,453 of 1,680 = 86.5%**; median slots open 10 |
| E. candidates turned away for full slots or one-per-ticker | **not measurable**: the ledger records taken trades only |
| F. classifier AUC, train vs held out: 0.5h / 1h / 2h / 5h / 10h | M, 0.7383 vs 0.7150 / 0.7290 vs 0.7125 / 0.7124 vs 0.7086 / 0.6992 vs 0.7063 / 0.6963 vs 0.7144. At most 0.023 higher on train, and lower on train from 5h. |
| median hold in this ledger → nearest horizon | M, 0.50h → 0.5h |

**Verdict: STOP.** There are 78 clean matched trades, and the brief requires 500. Step 1 was not run. The flag-share comparison needs scored trades, so it was not computed either.

**Why, and what it implies:**
- The cause is the episode set's design, not the ledger. disloc_meta samples pairs, so 87% of trades are on pairs it never saw.
- Scoring every trade would mean computing the six classifier features at each trade's own entry bar from the price panel and 1-minute data, instead of borrowing a sampled episode's. That is a new build, not done here.
- Slot contention is heavy (all slots full 86.5% of the time). Under the brief's rule, even a positive result here would only earn a full backtest run with the rule wired in.
- The classifier barely overfits (≤0.023 AUC), so that is not a concern for a later run.
- This ledger's window (17 Aug – 21 Sep) is the previously identified favourable window ("The edge was the window"). Any result on it would carry that caveat.

## META-LABEL Step 0b + Step 1 — features at every trade's entry bar; skip and half-size: VOID (corrected 2026-10-12, was "shelved")

`meta_label.py --stage step1`, log `logs/meta_label_step1.log` (45s). Ledger `grid_w2_s050.csv`, 3,844 trades, all in the clean window.

**Stated before any number:**
- All 10 slots are full 86.5% of the time, so this can rule the rule OUT, never IN.
- Stops are booked at 1.005x, so the stop-overshoot leak is not in this ledger.
- The engine that wrote it applies no liquidation.
- 17 Aug–21 Sep is the previously identified favourable window.

**Step 0b, the entry-bar feature function.** No new feature logic. Geometry is built exactly as mkdisloc builds an episode: rolling_spread_stats on the pair's joint finite panel region, read at the entry bar, giving a 336-bar sigma-unit window stored as float32. Then `envfeat.build` computes the five window features and `vol1m.trailing_features` computes vol_48_1m. `envfeat.build` gained optional `W` and `M` arguments so it can take these inputs; its logic is unchanged. The entry bar's label is opened_at − 30 min.

| check | M/A |
|---|---|
| envfeat max index touched past the entry bar | M, 0 (asserted) |
| 1-minute reads, last minute relative to the entry label | M, +29: the entry bar's close |
| 1m path vs the 30m window at the marks | M, 0.062 of the float32 budget |
| **reproduction on the 78 trades matched to an episode's exact decision bar** | M, five envfeat features **0.000e+00** (float32); vol_48_1m **0.000e+00** |
| complete feature rows | M, **3,844 of 3,844**; none missing |

## The flag

The 0.5h classifier (median hold 0.50h) reproduces AUC 0.7150. Cut-off = 80th percentile of its TRAIN scores (TAIL-REFINE), never tuned on trades.

| number | M/A |
|---|---|
| share flagged: **trades** | M, **0.857** (3,293 of 3,844) |
| share flagged: episodes, train / validation / held out | M, 0.200 / **0.167** / 0.203 |
| flagged trades: mean R / total R / win rate | M, +0.445 / +1,464.0 / 0.197 |
| unflagged trades: mean R / total R / win rate | M, +0.314 / +173.0 / 0.194 |
| exit mix, flagged / unflagged: adverse move, take profit | M, 0.80 / 0.81, 0.20 / 0.19 |

## Step 1 — the arms against taking every trade

Paired differences against ALL. Day-clustered 95% intervals (trade entry day, 1,000 resamples).

| measure | M/A | ALL | SKIP | HALF | SKIP − ALL [95% CI] | HALF − ALL [95% CI] |
|---|---|---|---|---|---|---|
| mean R per trade | M | +0.4259 | +0.3140 | +0.2354 | −0.1119 [−0.3779, +0.1323] | **−0.1904** [−0.2756, −0.1010] |
| total R | M | +1,637.0 | +173.0 | +905.0 | **−1,464.0** [−2,072.0, −800.7] | **−732.0** [−1,036.0, −400.4] |
| trades | M | 3,844 | 551 | 3,844 | −3,293 | 0 |
| win rate | M | 0.197 | 0.194 | 0.197 | −0.003 [−0.037, +0.028] | 0.000 |

The median overshoot ratio is not reported: every stop in this ledger is booked at exactly 1.005x, so it carries no information.

## Random null — the same 3,293 trades chosen at random, 1,000 draws

| arm | measure | M/A | real | null p5 / median / p95 | real's percentile |
|---|---|---|---|---|---|
| SKIP | mean R | M | +0.3140 | +0.2025 / +0.4275 / +0.6507 | 19.3th |
| SKIP | total R | M | +173.0 | +111.6 / +235.5 / +358.5 | 19.3th |
| HALF | mean R | M | +0.2354 | +0.2274 / +0.2436 / +0.2596 | 19.3th |
| HALF | total R | M | +905.0 | +874.3 / +936.3 / +997.8 | 19.3th |

**Verdict, as first recorded: SKIP and HALF both fail to beat the random null on total R ("shelved").**

**CORRECTED to VOID (user review, 2026-10-12). The test could not answer its question, so the idea is not shelved:**
- **Two-sided target.** "Violent" means an outsized move EITHER way, so the flag marks likely winners as well as likely losers.
- **86% flag rate.** A cut-off that flags 86% of trades cannot test a skip rule.
- **Hard-coded fills.** The ledger books every stop at 1.005x, so the stop-overshoot cost the rule was meant to avoid is not in the data.

The numbers below stand as measured. The conclusion is withdrawn. Superseded by META-LABEL v2.

## What it says

- **The flag doesn't separate trades; it flags almost all of them.** 86% of trades score above the cut-off that flags 17% of validation episodes. The system's ranking already selects the most volatile dislocations, which are what the classifier calls violent. So "skip the flagged" means "skip most of the book".
- **Flagged trades do better, not worse.** Mean R is +0.45 flagged against +0.31 unflagged, and win rates are equal. Both arms do worse than a random skip of the same size: the real result sits at the 19th percentile of the null.
- **The result fits the rest of the project:** volatility predicts how far a spread travels, not which way. A trade that will travel far is as likely to reach mu as to hit its stop, and the take-profit wins carry the mean.
- **Caveats, as stated before the run:** a favourable window, 1.005x stop fills and no liquidation all make this ledger kinder than reality. None of them would turn a rule that loses to random skipping into one that wins.

---

# META-LABEL v2 — a one-sided envelope flag on replayed stop fills: STOPPED at gate 3, 2026-10-12

Tag: **META-LABEL** (v2). `meta_label_v2.py`, log `logs/meta_label_v2.log`. The rule, flags and every gap-fill are fixed in the docstring. The run stopped at gate 3, as the brief requires. Gates 1 and 2 passed.

| gate | M/A |
|---|---|
| 1. Linear QR refit, train only, five horizons, vs cached held-out predictions: MFE / MAE | M, max diff **0.00e+00** / **0.00e+00** |
| 2. trades with complete features at their own entry bar | M, **3,844 of 3,844** |
| 2. entry geometry recomputed vs the ledger's own: beta / sigma | M, max diff 3.81e-08 / max relative diff 5.19e-09 |
| 3. exit reason, replay vs ledger | M, 3,844 of 3,844 agree |
| 3. take-profit / time-stop trades reproducing exit time and R to 1e-9 | M, **756 of 757** |
| 3. stop-outs reproducing exit time, and the ledger R when booked at 1.005x through pnl() | M, **3,085 of 3,087** |

**The three misses, fully explained.** Trades 3810 (O/TRX), 3843 (UB/WLD) and 3851 (DATA/JUP) all exit in the run's last half hour.

| trade | M/A | opened | ledger close | replay exit |
|---|---|---|---|---|
| 3810 | M | 09-20 14:30 | 09-21 00:30 | 09-21 00:22 |
| 3843 | M | 09-20 19:00 | 09-21 00:30 | 09-21 00:23 |
| 3851 | M | 09-21 00:00 | 09-21 00:30 | 09-21 00:04 |

The engine loaded 1-minute prices only up to the window end (cfg_end_date 2026-09-21 00:00), so after that it could check exits only at the final 30-minute close (00:30). That is where the ledger closes all three. The replay sees the real 1-minute path and exits earlier. **This is a boundary artifact of the run, not a replay error.** Every other trade reproduces exactly.

**Not run past the gate:** the replayed overshoot distribution, the no-stop arm, the flags and the scoreboard. The fix and the decision are in the session report.

## META-LABEL v2 — completed run on ONCE-A-MINUTE stop fills: DOES NOT SURVIVE (not the live fill), 2026-10-12

`meta_label_v2.py`, log `logs/meta_label_v2.log`. Gates 1–3 all pass, after the engine data cut-off was added to the gate replay only (user-approved): **3,844 of 3,844 trades reproduce the ledger's exit reason, exit time and R exactly.** The analysis replay uses the true 1-minute path. Only trades 3810, 3843 and 3851 change: R −1.517→−1.271, +6.743→+6.522, −3.470→−1.522.

**READ THIS FIRST. These fills are not live fills.** The replay fills each stop at the first 1-minute close past it. Paper trading with the tick-watching stop monitor (`research/from_vm/scanner_trades.csv`, 13–29 Sep) measures stop fills of:

| stop fill | M/A | median | mean | p90 | max |
|---|---|---|---|---|---|
| live paper trading, 316 stop-outs | M | **1.015x** | 1.031x | 1.074x | 1.43x |
| this replay, 3,087 stop-outs | M | 1.237x | 1.458x | 1.944x | — |
| the ledger, as booked | M | 1.005x (setting) | | | |

So **v2's premise, that the ledger's 1.005x hid a large overshoot leak, does not hold for the live system.** The once-a-minute replay overstates stop cost roughly tenfold. Everything below describes a stop checked once a minute, not the live book. A re-run on measured fills is pending the user's choice of fill rule.

| number | M/A |
|---|---|
| mean R / total R / total $: ledger at 1.005x | M, +0.4259 / +1,637.0 / — |
| mean R / total R / total $: once-a-minute replay | M, **+0.0617** / +237.3 / **−$1,138** |
| overshoot cost, once-a-minute fills vs exact stop fills | M, 1,415.0 R in total |
| no-stop arm: take profit / liquidated at 20x / time stop | M, 2,734 (71.1%) / 834 (21.7%) / 276 (7.2%) |
| no-stop arm: mean R / total R / total $ | M, +0.4662 / +1,792.1 / +$3,727 |
| trades entered beyond 3.5σ | M, 1,178 (31%) |

**Flags** (top 20% of the 3,844 trades by prediction, 769 each). Predicted MFE q50 was never ≤ 0, so the +inf rule never applied. A and B overlap little: 30 trades at 0.5h, up to 207 at 10h. Flag A cut-offs, MAE q95 in σ: 4.39 / 6.10 / 8.09 / 11.63 / 15.11. Flag B cut-offs, MAE q50 ÷ MFE q50: 0.850 / 0.882 / 0.927 / 0.987 / 0.999.

### Scoreboard, all trades, once-a-minute fills — arm minus take-everything

Day-clustered 95% intervals. "pct" = the real arm's percentile in the random null (1,000 draws).

| cell | M/A | Δ mean R [CI] | Δ total R [CI] | Δ $ [CI] | pct R | pct $ |
|---|---|---|---|---|---|---|
| A 0.5h SKIP | M | +0.0003 [−0.0693, +0.0685] | −46.6 [−326.2, +218.8] | +477 [−106, +1,163] | 50.6 | 96.4 |
| A 0.5h HALF | M | −0.0061 [−0.0444, +0.0276] | −23.3 [−163.1, +109.4] | +238 [−53, +581] | 50.6 | 96.4 |
| B 0.5h SKIP | M | −0.0145 [−0.0724, +0.0386] | −91.9 [−288.2, +111.4] | +79 [−337, +464] | 29.6 | 15.2 |
| B 0.5h HALF | M | −0.0120 [−0.0395, +0.0136] | −46.0 [−144.1, +55.7] | +40 [−168, +232] | 29.6 | 15.2 |
| A 1h SKIP | M | −0.0011 [−0.0693, +0.0672] | −50.8 [−324.4, +208.1] | +485 [−100, +1,155] | 48.1 | 96.8 |
| A 1h HALF | M | −0.0066 [−0.0435, +0.0266] | −25.4 [−162.2, +104.1] | +242 [−50, +578] | 48.1 | 96.8 |
| B 1h SKIP | M | −0.0238 [−0.0986, +0.0428] | −120.7 [−398.5, +136.2] | +130 [−397, +609] | 22.5 | 27.7 |
| B 1h HALF | M | −0.0157 [−0.0525, +0.0171] | −60.4 [−199.2, +68.1] | +65 [−198, +304] | 22.5 | 27.7 |
| A 2h SKIP | M | +0.0202 [−0.0550, +0.0845] | +14.5 [−259.9, +271.4] | +523 [−89, +1,231] | 76.3 | 97.6 |
| A 2h HALF | M | +0.0019 [−0.0345, +0.0346] | +7.3 [−129.9, +135.7] | +262 [−45, +615] | 76.3 | 97.6 |
| B 2h SKIP | M | −0.0197 [−0.0877, +0.0396] | −107.9 [−364.8, +144.4] | +21 [−441, +432] | 23.9 | 7.9 |
| B 2h HALF | M | −0.0140 [−0.0484, +0.0182] | −54.0 [−182.4, +72.2] | +10 [−221, +216] | 23.9 | 7.9 |
| A 5h SKIP | M | +0.0056 [−0.0794, +0.0855] | −30.2 [−349.4, +267.0] | +493 [−137, +1,206] | 57.3 | 96.0 |
| A 5h HALF | M | −0.0039 [−0.0460, +0.0337] | −15.1 [−174.7, +133.5] | +246 [−68, +603] | 57.3 | 96.0 |
| B 5h SKIP | M | −0.0319 [−0.0902, +0.0237] | −145.6 [−375.7, +102.2] | +163 [−330, +733] | 12.8 | 31.7 |
| B 5h HALF | M | −0.0189 [−0.0510, +0.0129] | −72.8 [−187.8, +51.1] | +82 [−165, +367] | 12.8 | 31.7 |
| A 10h SKIP | M | −0.0060 [−0.0891, +0.0702] | −66.0 [−382.4, +260.4] | +370 [−214, +1,011] | 40.0 | 83.0 |
| A 10h HALF | M | −0.0086 [−0.0510, +0.0317] | −33.0 [−191.2, +130.2] | +185 [−107, +506] | 40.0 | 83.0 |
| B 10h SKIP | M | −0.0390 [−0.1070, +0.0178] | −167.3 [−414.1, +86.0] | +137 [−278, +612] | 7.8 | 24.9 |
| B 10h HALF | M | −0.0218 [−0.0557, +0.0107] | −83.6 [−207.1, +43.0] | +69 [−139, +306] | 7.8 | 24.9 |

**Reading rule: 0 of 20 cells beat the null's 95th percentile on both total R and $. No cell is significantly worse on dollars. DOES NOT SURVIVE.** Flag A sits at the 96–98th percentile on dollars at 0.5h–5h but at the 48–76th on R. The dollar effect is not an R effect. It most likely comes from the fivefold growth in position size, so which trades the flag drops matters more in dollars late in the window. That reading was not tested.

### Where the loss lives (once-a-minute fills)

Premium = with-stop R minus no-stop R, mean per trade. Negative means the stop costs money.

| flag | M/A | share of trades | share of overshoot cost | premium, flagged | premium, unflagged |
|---|---|---|---|---|---|
| A 0.5h | M | 0.200 | 0.257 | −0.620 | −0.351 |
| A 1h | M | 0.200 | 0.253 | −0.524 | −0.375 |
| A 2h | M | 0.200 | 0.260 | −0.594 | −0.357 |
| A 5h | M | 0.200 | 0.257 | −1.148 | −0.219 |
| A 10h | M | 0.200 | 0.255 | −0.847 | −0.294 |
| B 0.5h | M | 0.200 | 0.146 | **+0.164** | −0.547 |
| B 1h | M | 0.200 | 0.151 | **+0.196** | −0.555 |
| B 2h | M | 0.200 | 0.155 | +0.018 | −0.510 |
| B 5h | M | 0.200 | 0.156 | +0.028 | −0.513 |
| B 10h | M | 0.200 | 0.155 | +0.040 | −0.516 |

All trades: premium −0.405. With once-a-minute fills, the stop costs 0.40R per trade against holding to take profit, time stop or liquidation. Flag A trades carry about 26% of the overshoot cost on 20% of trades. Flag B is the only group the stop helps on average. Both statements hold only under once-a-minute fills.

**Beyond 3.5σ (1,178 trades), reported, not gated:** 0 of 20 cells beat the null on both measures. Flag A's share there is 29–33%, flag B's 12–14%. Full table in the log.

**SPA / StepM:** not produced. arch 8.0.0's StepM raises when its step-down loop removes every arm, because the loop tests the last step's count rather than the running total. Handled in the code (at that size every arm counts as superior). It will run with the re-run.

**SPA / StepM, once-a-minute fills** (the completed re-run, 36 days of daily P&L), beside the rule:

| measure | M/A | SPA lower / consistent / upper | StepM smallest adjusted p |
|---|---|---|---|
| total R | M | 0.567 / 0.784 / 0.784 | 0.785 (A 2h SKIP) |
| dollars | M | 0.106 / 0.106 / 0.106 | 0.110 (A 2h SKIP) |

---

## META-LABEL v2 — LIVE FILLS (user's Option 2): DOES NOT SURVIVE on 0 of 200 seeds; skipping costs R in every cell, 2026-10-13

`meta_label_v2.py --stage fills`, log `logs/meta_label_v2_fills.log` (2,286s). Per-trade state comes from the `--stage main` run (gates 1–3 passed, all 3,844 trades reproduce the ledger exactly), saved to `research/datasets/meta_label_v2_state.npz`.

**Method.**
- Each replayed stop keeps its replayed TIME. Its FILL is drawn with replacement from the 316 stop-outs measured in paper trading with the tick-watching monitor (`research/from_vm/scanner_trades.csv`, adverse_move, no blind gap).
- 200 seeds. Every number below is the median [min, max] over seeds.
- Stop R and $ are linear in the fill ratio, so both are evaluated exactly through the engine's `pnl()`.
- Added column: **$ at constant size**, every trade rescaled to the median gross notional (exact, because pnl is linear in size).
- The scoreboard runs on daily sums with bootstrap day counts, which is arithmetically identical to resampling trades by day.

**Note, as required:** random fill assignment removes any link between a trade's violence and its fill quality. If violent trades really fill worse, this understates what skipping them saves.

| number | M/A |
|---|---|
| measured live fills (316): median / mean / p90 / max | M, 1.0148x / 1.0308x / 1.0735x / 1.4318x |
| drawn fills per seed: median / mean / p90 | M, 1.015 [1.014, 1.015] / 1.031 [1.028, 1.033] / 1.077 [1.068, 1.079] |
| **take everything: mean R** | M, **+0.4051** [+0.4034, +0.4071] |
| take everything: total R | M, +1,557 [+1,551, +1,565] |
| take everything: total $ | M, +$705 [+$687, +$718] |
| take everything: $ at constant size (median gross notional) | M, +$447 [+$439, +$454] |

### Reading rule (unchanged, judged per seed)

| number | M/A |
|---|---|
| cells beating the null's 95th pct on BOTH total R and $, per seed | M, **0 [0, 0]** (about 1 expected by chance) |
| cells significantly worse on dollars, per seed | M, 0 [0, 0] |
| **seeds on which the rule SURVIVES** | M, **0 of 200** |

### The 20 cells — arm minus take-everything, median over 200 seeds

Ranges across seeds are narrow, within about ±2% of the median; full ranges are in the log. "pct" = the real arm's percentile in the random null.

| cell | M/A | Δ mean R | Δ total R [median 95% CI] | Δ $ [median 95% CI] | Δ $ const [median 95% CI] | pct R | pct $ | pct $const |
|---|---|---|---|---|---|---|---|---|
| A 0.5h SKIP | M | −0.026 | **−390.7** [−643.7, −158.6] | −138 [−678, +332] | −77 [−324, +148] | 14.4 | 50.4 | 56.4 |
| A 0.5h HALF | M | −0.051 | **−195.4** [−321.8, −79.3] | −69 [−339, +166] | −39 [−162, +74] | 14.4 | 50.4 | 56.4 |
| B 0.5h SKIP | M | +0.010 | **−279.8** [−470.7, −92.1] | −200 [−576, +113] | −120 [−354, +79] | 64.2 | 30.4 | 32.7 |
| B 0.5h HALF | M | −0.036 | **−139.9** [−235.3, −46.0] | −100 [−288, +56] | −60 [−177, +39] | 64.2 | 30.4 | 32.7 |
| A 1h SKIP | M | −0.026 | **−390.2** [−641.1, −159.4] | −122 [−658, +338] | −72 [−310, +146] | 16.5 | 53.4 | 57.4 |
| A 1h HALF | M | −0.051 | **−195.1** [−320.5, −79.7] | −61 [−329, +169] | −36 [−155, +73] | 16.5 | 53.4 | 57.4 |
| B 1h SKIP | M | −0.001 | **−315.2** [−577.1, −76.5] | −166 [−626, +228] | −115 [−381, +125] | 49.4 | 45.2 | 36.8 |
| B 1h HALF | M | −0.041 | **−157.6** [−288.5, −38.3] | −83 [−313, +114] | −58 [−191, +62] | 49.4 | 45.2 | 36.8 |
| A 2h SKIP | M | −0.007 | **−334.4** [−597.5, −105.9] | −99 [−651, +373] | −25 [−265, +193] | 38.5 | 64.9 | 81.9 |
| A 2h HALF | M | −0.044 | **−167.2** [−298.7, −52.9] | −50 [−325, +187] | −12 [−132, +96] | 38.5 | 64.9 | 81.9 |
| B 2h SKIP | M | +0.001 | **−308.8** [−558.8, −74.7] | −282 [−705, +79] | −143 [−398, +88] | 50.3 | 13.5 | 21.0 |
| B 2h HALF | M | −0.040 | **−154.4** [−279.4, −37.3] | −141 [−352, +40] | −72 [−199, +44] | 50.3 | 13.5 | 21.0 |
| A 5h SKIP | M | −0.021 | **−375.5** [−654.3, −132.0] | −78 [−675, +410] | −3 [−241, +220] | 23.3 | 66.7 | 87.5 |
| A 5h HALF | M | −0.049 | **−187.8** [−327.2, −66.0] | −39 [−338, +205] | −1 [−120, +110] | 23.3 | 66.7 | 87.5 |
| B 5h SKIP | M | −0.012 | **−347.3** [−565.2, −126.0] | −128 [−549, +277] | −132 [−367, +101] | 31.1 | 52.0 | 27.7 |
| B 5h HALF | M | −0.045 | **−173.7** [−282.6, −63.0] | −64 [−275, +138] | −66 [−184, +50] | 31.1 | 52.0 | 27.7 |
| A 10h SKIP | M | −0.031 | **−408.1** [−653.5, −158.2] | −173 [−708, +204] | −18 [−243, +192] | 13.4 | 41.8 | 80.9 |
| A 10h HALF | M | −0.053 | **−204.1** [−326.7, −79.1] | −87 [−354, +102] | −9 [−121, +96] | 13.4 | 41.8 | 80.9 |
| B 10h SKIP | M | −0.018 | **−368.4** [−618.1, −128.0] | −130 [−501, +228] | −111 [−334, +110] | 21.4 | 50.6 | 36.7 |
| B 10h HALF | M | −0.048 | **−184.2** [−309.1, −64.0] | −65 [−251, +114] | −55 [−167, +50] | 21.4 | 50.6 | 36.7 |

**All 20 arms lose total R significantly:** every median interval on Δ total R sits entirely below zero, and every point estimate is negative on every seed. No arm is significantly worse on dollars or constant-size dollars, but none is better either; every dollar interval straddles zero.

### Where the loss lives (live fills), median over seeds

| flag | M/A | share of trades | share of overshoot cost | stopping premium, flagged | stopping premium, unflagged |
|---|---|---|---|---|---|
| A 0.5h | M | 0.200 | 0.202 | −0.172 | −0.033 |
| A 1h | M | 0.200 | 0.202 | −0.083 | −0.056 |
| A 2h | M | 0.200 | 0.203 | −0.141 | −0.041 |
| A 5h | M | 0.200 | 0.200 | −0.698 | +0.098 |
| A 10h | M | 0.200 | 0.199 | −0.402 | +0.024 |
| B 0.5h | M | 0.200 | 0.200 | **+0.408** | −0.178 |
| B 1h | M | 0.200 | 0.199 | **+0.449** | −0.189 |
| B 2h | M | 0.200 | 0.199 | +0.279 | −0.146 |
| B 5h | M | 0.200 | 0.198 | +0.290 | −0.149 |
| B 10h | M | 0.200 | 0.198 | +0.302 | −0.152 |

With live fills, overshoot cost is spread in proportion to trades (about 20% per 20% flag), as random fills guarantee.

### Beyond 3.5σ (1,178 trades), reported not gated

0 [0, 0] cells beat the null on both measures on any seed. Every arm loses total R. Full table in the log.

### Multiple-testing checks, beside the rule — median [min, max] over 200 seeds

| measure | M/A | SPA lower | SPA consistent | SPA upper | StepM smallest adjusted p |
|---|---|---|---|---|---|
| total R | M | 0.723 [0.718, 0.728] | 0.723 [0.718, 0.728] | 1.000 | 0.725 [0.720, 0.730] |
| dollars | M | 0.757 [0.748, 0.764] | 0.942 [0.937, 0.945] | 0.942 | 0.945 [0.940, 0.945] |

Settings: daily P&L, days resampled independently (block size 1), 10,000 reps, studentized, seed 20261012. The StepM empty-set bug in arch 8.0.0 is handled; see the docstring. **No arm beats take-everything under any test.**

## What it says

- **With live-measured fills, skipping or half-sizing trades that the envelope expects to go against us loses R, every time.** All 20 arms give up 140–410 R of the book's 1,557. Each sits below the median of a random skip of the same size on R for flag A (13–39th percentile) and around it for flag B. Both multiple-testing checks agree: SPA p 0.72 on R and 0.94 on dollars.
- **Why:** with the stop filling close to its level, the high-adverse trades are not the losers. Flag B trades have the MOST to gain from the stop, a stopping premium of +0.28 to +0.45R, because the stop cuts their adverse paths cheaply. Their trips to mu still pay. Skipping them throws away winners along with their cheap losses.
- **v1 and v2 agree, for different reasons:** a volatility-based or envelope-based entry filter does not improve this book. It is ruled out under the brief's own caveats: slots are full 86.5% of the time and this is the favourable window. The unmodelled link between violence and fill quality would have to be large to reverse a loss this consistent.
- **Once-a-minute fills gave the opposite picture:** +0.06R per trade and dollar effects near significance for flag A (SPA p 0.11). That was an artifact of fills about 1.46x on average against the measured 1.03x.

Nothing in the registry or the live system was touched.

---

# WHY-IT-MOVED — a feature family for why the spread dislocated: screen B NO PASS, screen A ADOPT FOR MFE, 2026-10-13

Tag: **WHY-IT-MOVED**. Build: `whyfeat.py`, log `logs/whyfeat.log`, output `research/datasets/whyfeat.npz` (60,000 × 20). Screens: `whyscreen.py`, log `logs/whyscreen.log`. The first, untransformed screen B is kept as `logs/whyscreen_B.log`. Every gap-fill and rule is in the two docstrings, fixed before the runs. Nothing is read past the entry bar (audited per row).

## Step 1 — the market factor

A trailing correlation PCA at every bar over the previous 336 bars, first 3 components, Avellaneda–Lee eigenportfolio returns. Loadings are OLS betas over the same window.

| number | M/A |
|---|---|
| bars fitted / eligible tickers per bar | M, 36,258; median 149 [93, 214] |
| variance explained, all bars: PC1 / PC2 / PC3 (median) | M, 0.603 [p5 0.316, p95 0.771] / 0.019 / 0.014 |
| PC1 variance explained by quarter | M, 0.646 (24Q3), 0.675, 0.718, 0.686, 0.660, 0.604, 0.513, 0.437, **0.334 (26Q3)**, 0.457 (26Q4) |
| corr(PC1 return, BTC return), all bars | M, **0.741**; by quarter 0.67–0.86 |

The market factor's grip weakens through 2026: PC1 falls from about 0.65–0.72 of the variance to 0.33 by 2026Q3, as the universe grows from 93 to 214 tickers. Its correlation with BTC stays high throughout.

## Step 2 — the features (60,000 episodes; _1m on the 53,757)

Seven features at lookbacks of 4 and 12 bars: lone_share, common_share, mkt_move, vol_spike_mover, vol_spike_ratio, vadj_resid, lagger_spread (EDGE, the authors' `bidask` 2.1.0). Plus vol_spike_mover_1m, vol_spike_ratio_1m and vadj_resid_1m at 4 and 12 one-minute bars.

| check | M/A |
|---|---|
| look-ahead: max 30m index touched − entry index, every family | M, **+0** (must be ≤ 0) |
| look-ahead: 1-minute families, last minute read | M, **+29** (the entry bar's close) |
| coverage, 30m features | M, 59,707–59,952 of 60,000. Missing = a leg not in the factor fit (listing edge): 48–293 |
| coverage, _1m features | M, 52,742–53,603 of 53,757. Missing = 1m volume missing or zero median: 1–934; dominant leg undefined: 81–153 |
| any feature with Spearman > 0.8 against vol_48 or vol_48_1m | M, **none**. The largest is 0.26 (vadj_resid_4 vs vol_48_1m) |
| dominant leg is leg A, lookback 4 / 12 | M, 0.462 / 0.477 |
| dominant leg's contribution pushed the spread toward the dislocation, 4 / 12 | M, 0.937 / 0.944 |

Medians [p5, p95] for every feature are in the log. The volume features are heavily skewed: vol_spike_mover_1m_4 has a median of 6.9 and a p95 of 202.

**Transforms, fixed at the user's instruction before the final screens, not tuned:**
- log() on vol_spike_mover, vol_spike_ratio and lagger_spread, and their _1m versions. Values ≤ 0 become missing: 1–383 per column.
- sign(x)·log(1+|x|) on vadj_resid and vadj_resid_1m.

Then any missing value is filled with the TRAIN median. Every column is finite on at least 97% of the 53,757, above the 95% floor fixed before the run.

## Screen B — the best point toward mu within 10h (53,757 episodes)

**Base distributions, before any model.** Minutes 1–600 after the entry bar's close, on the frozen geometry. Depth = the 10h MFE (asserted equal).

| group | M/A | timing median (p25, p75), min | best point comes FIRST | reaches mu | depth median, σ |
|---|---|---|---|---|---|
| all 53,757 | M | 287 (81, 498) | 0.440 | 0.231 | 1.94 |
| train | M | 275 (71, 495) | 0.454 | 0.224 | 1.86 |
| held out | M | 305 (93, 502) | 0.416 | 0.244 | 2.04 |
| HO1 | M | 295 (83, 503) | 0.436 | 0.243 | 1.97 |
| HO2 | M | 311 (100, 502) | 0.399 | 0.245 | 2.10 |

| timing, share by hour | M/A | 0–1h | 1–2h | 2–3h | 3–4h | 4–5h | 5–6h | 6–7h | 7–8h | 8–9h | 9–10h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| real | M | 0.214 | 0.090 | 0.074 | 0.069 | 0.066 | 0.065 | 0.071 | 0.076 | 0.091 | 0.184 |
| arcsine law (driftless walk, theory) | M | 0.205 | 0.090 | 0.074 | 0.067 | 0.064 | 0.064 | 0.067 | 0.074 | 0.090 | 0.205 |
| sign-flipped paths (20 seeds) | M | 0.251 | 0.095 | 0.073 | 0.064 | 0.060 | 0.060 | 0.062 | 0.068 | 0.083 | 0.184 |

**Note, as instructed: the timing histogram matches the arcsine law for a driftless walk.** The U shape is what a random walk produces, not structure.

**The sign-flip null.** Each 1-minute increment's sign is randomised (bridging missing minutes), 20 seeds. Median [min, max] over seeds.

| group | M/A | timing median: real / flipped | best FIRST: real / flipped | depth median: real / flipped | reaches mu: real / flipped |
|---|---|---|---|---|---|
| all | M | 287 / 256 [251, 261] | **0.440 / 0.500** [0.495, 0.505] | **1.935 / 2.068** [2.046, 2.092] | **0.231 / 0.298** [0.296, 0.301] |
| held out | M | 305 / 255 [246, 265] | 0.416 / 0.498 | 2.044 / 2.025 | 0.244 / 0.289 |
| HO1 | M | 295 / 259 | 0.436 / 0.498 | 1.967 / 2.078 | 0.243 / 0.298 |
| HO2 | M | 311 / 251 | 0.399 / 0.499 | 2.096 / 1.987 | 0.245 / 0.282 |

**The real spread does worse toward mu than the same steps with random signs.** It goes against the trade first more often (44% best-first against 50%) and reaches mu less often (23% against 30%). It even has FEWER early best points than the null (21.4% against 25.1%). After a dislocation the path drifts AWAY from mu, consistent with "the spread never reverts". The near-arcsine shape is a coincidence of offsetting effects: steps are larger just after entry, which pushes the null's first hour up to 0.251, and the real path's adverse drift pulls it back down.

**Real minus flipped, by decile of each new feature** (all 400 cells in the log, day-clustered intervals):
- Depth is short by 0.2–0.6σ in **every** decile of **every** feature, and the best point comes first 3–9 points less often in every decile. The adverse drift is universal, not confined to a group.
- One consistent gradient, read rather than tested: the bigger the volume spike on the leg that moved, the larger the order deficit. vol_spike_ratio_1m_12 goes from −0.040 (decile 1) to −0.093 (decile 10), and vol_spike_ratio_4 from −0.043 to −0.087.

**Models** (six = vol_48, vol_48_1m, vratio, vol_slope, sandwich, off_mark; +20 = the new set). Paired, day-clustered.

| target | half | M/A | skill six | skill six+new | diff [95% CI] |
|---|---|---|---|---|---|
| timing (Linear QR, q25/50/75) | held out | M | +0.059% | −0.014% | −0.073 [−0.347, +0.178] |
| timing | HO1 | M | +0.040% | +0.088% | +0.048 [−0.330, +0.488] |
| timing | HO2 | M | +0.074% | −0.101% | −0.176 [−0.448, +0.157] |
| order (logistic, log-loss skill) | held out | M | −0.063% | −0.068% | −0.005 [−0.590, +0.473]; AUC 0.514 → 0.517 |
| order | HO1 | M | −0.062% | +0.234% | +0.296 [−0.085, +0.736]; AUC 0.505 → 0.531 |
| order | HO2 | M | −0.063% | −0.321% | −0.258 [−1.033, +0.583]; AUC 0.523 → 0.508 |

**Screen B: NO PASS.** No interval clears zero in both halves. Timing has essentially no skill even on the six (+0.06%). Order is a coin flip (AUC 0.50–0.53). Before the transforms, adding the features made timing significantly WORSE in both halves (HO1 −0.37, HO2 −0.63, log `whyscreen_B.log`). The transforms removed that harm but added no gain. Depth is the 10h MFE; see screen A. Order calibration by decile and per-feature permutation importance are in the log. vol_spike_mover_4/12 and the _1m volume spikes carry significant importance in timing, but the model as a whole gains nothing.

## Screen A — the envelope, Linear QR and CQR refitted on baseline + 20 transformed features

Paired against each model's cached registry prediction, day-clustered. MFE baseline on vol_48 (cache 9e332d92a294), MAE on vol_48_1m (5bd8d15af8c8), both fingerprint-matched.

| cell | M/A | skill base → +why | skill Δ [95% CI] | gap base → +why | gap Δ [95% CI] | outcome |
|---|---|---|---|---|---|---|
| MFE Linear QR 0.5h | M | +4.39 → +5.74 | **+1.346** [+0.536, +2.067] | 0.75 → 0.95 | +0.200 [−0.663, +0.787] | IMPROVES |
| MFE Linear QR 1h | M | +4.69 → +5.96 | **+1.270** [+0.456, +2.018] | 1.06 → 0.68 | −0.383 [−1.027, +0.346] | IMPROVES |
| MFE Linear QR 2h | M | +5.23 → +6.28 | **+1.053** [+0.378, +1.641] | 1.42 → 0.76 | **−0.653** [−1.153, −0.096] | IMPROVES |
| MFE Linear QR 5h | M | +4.88 → +5.46 | +0.575 [−0.022, +1.128] | 2.34 → 1.59 | **−0.754** [−1.113, −0.331] | IMPROVES |
| MFE Linear QR 10h | M | +4.94 → +5.21 | +0.269 [−0.271, +0.730] | 2.41 → 1.79 | **−0.618** [−0.898, −0.129] | IMPROVES |
| MFE CQR 0.5h | M | +4.55 → +5.85 | **+1.300** [+0.379, +2.220] | 0.68 → 0.82 | +0.143 [−0.667, +0.662] | IMPROVES |
| MFE CQR 1h | M | +4.92 → +6.09 | **+1.175** [+0.200, +2.103] | 0.80 → 0.59 | −0.210 [−0.988, +0.622] | IMPROVES |
| MFE CQR 2h | M | +4.92 → +6.26 | **+1.342** [+0.638, +2.063] | 1.18 → 0.61 | **−0.574** [−0.857, −0.065] | IMPROVES |
| MFE CQR 5h | M | +4.62 → +5.17 | **+0.552** [+0.007, +1.117] | 1.89 → 1.38 | **−0.513** [−0.863, −0.151] | IMPROVES |
| MFE CQR 10h | M | +4.70 → +5.17 | +0.471 [−0.002, +0.916] | 1.86 → 1.53 | −0.331 [−0.716, +0.122] | HOLDS |
| MAE Linear QR 0.5h | M | +2.39 → +2.24 | −0.151 [−0.709, +0.433] | 2.16 → 2.63 | **+0.470** [+0.250, +0.773] | LOSES |
| MAE Linear QR 1h | M | +2.25 → +1.84 | −0.414 [−1.067, +0.262] | 2.45 → 2.89 | **+0.440** [+0.177, +0.740] | LOSES |
| MAE Linear QR 2h | M | +2.32 → +1.73 | −0.588 [−1.362, +0.172] | 2.76 → 3.23 | **+0.469** [+0.222, +0.734] | LOSES |
| MAE Linear QR 5h | M | +2.74 → +2.12 | **−0.627** [−1.248, −0.034] | 3.04 → 3.29 | **+0.245** [+0.048, +0.471] | LOSES |
| MAE Linear QR 10h | M | +3.21 → +2.71 | −0.495 [−1.126, +0.028] | 3.03 → 3.39 | **+0.360** [+0.154, +0.544] | LOSES |
| MAE CQR 0.5h | M | +1.96 → +2.23 | +0.276 [−0.377, +0.927] | 1.99 → 2.19 | +0.199 [−0.026, +0.422] | HOLDS |
| MAE CQR 1h | M | +1.78 → +2.62 | **+0.831** [+0.233, +1.518] | 2.02 → 2.07 | +0.042 [−0.135, +0.385] | IMPROVES |
| MAE CQR 2h | M | +1.98 → +2.54 | +0.561 [−0.051, +1.175] | 2.41 → 2.44 | +0.038 [−0.150, +0.248] | HOLDS |
| MAE CQR 5h | M | +2.46 → +2.99 | +0.529 [−0.021, +1.047] | 2.55 → 2.49 | −0.060 [−0.197, +0.088] | HOLDS |
| MAE CQR 10h | M | +2.92 → +3.05 | +0.133 [−0.338, +0.548] | 2.38 → 2.52 | +0.144 [−0.023, +0.265] | HOLDS |

| adoption | M/A | result |
|---|---|---|
| market-vol rule, MFE (10 cells, majority 6) | M | **IMPROVES 9 of 10, harm 0 → CLEARS** |
| market-vol rule, MAE | M | IMPROVES 1 of 10, harm 5 → does not clear |
| per-model, MFE Linear QR: harm / mean skill gain | M | none / **+0.902** [+0.360, +1.392] → **ADOPT** |
| per-model, MFE CQR | M | none / **+0.968** [+0.415, +1.572] → **ADOPT** |
| per-model, MAE Linear QR | M | harm at all 5 horizons (calibration) / −0.455 [−1.024, +0.090] → do not adopt |
| per-model, MAE CQR | M | none / +0.466 [−0.006, +0.997] → do not adopt (interval touches zero) |

**Restates volatility: none.**

## What it says

- **Screen A, MFE: the largest feature gain this project has measured on the envelope.** Skill rises by about +1.0 to +1.35 points at 0.5h–2h in both models, against +0.07 to +0.16 for market-wide volatility. Calibration improves from 2h out. Both models are ADOPTED for MFE by the per-model rule, and the direction CLEARS the market-vol rule. **The registry rebuild is the next build and was not done.**
- **Screen A, MAE: no.** Linear QR's calibration gets worse at every horizon (+0.25 to +0.47pp) with all 20 columns added. CQR holds, with one improving cell. *Reading, not tested:* the features describe how a dislocation formed, which says more about how far it comes back (MFE) than about how far it keeps going (MAE).
- **Before the rebuild, three things the rule does not cover and that deserve a look:**
  1. A gain of this size from 20 columns at once. Which columns carry it is unknown; importance was not part of screen A.
  2. Whether the gain holds in HO1 and HO2 separately. Screen A does not split the halves.
  3. Whether a smaller subset gets the same gain.
  None of these was run. They are the user's call.
- **Screen B: when and in what order the best point comes cannot be predicted** by the existing six or the new twenty.
- **The sign-flip null is the key descriptive result:** real dislocations drift away from mu relative to a driftless walk with the same steps. The adverse drift shows up in every decile of every feature.
- *Corrected 2026-10-13 after review (Code Checker); no number changed.* **"Drifts away from mu" is not what the test shows.** The sign-flip null keeps each episode's step sizes and randomises their signs. Real reach can fall below it for two different reasons: drift away from mu, or paths that chop back and forth and so cover less net distance than their own steps would with random signs. The test cannot tell them apart. Read every "drift" in this section's screen B text (the paragraph after the sign-flip table and the decile bullet) as "real paths do worse toward mu than the same steps with random signs". *Reading, not tested:* Code Checker's train-only scratch check found mean 10h move toward mu ≈ −0.02σ (no meaningful drift) and net-travel ratio E[final²]/E[Σ step²] ≈ 0.48, which points to chop rather than drift. That is not a recorded measurement here.

Nothing in the registry or the live system was touched.

---

# WHY-IT-MOVED CHECKS — does screen A's MFE gain hold? NOT REAL by the fixed rule: it lives in HO2; subset of 4–5 groups replaces the 20, 2026-10-13

Tag: **WHY-CHECKS**. `whycheck.py`, log `logs/whycheck.log` (1,447s). MFE only, Linear QR and CQR, five horizons. Same population, split, 1-minute targets, transforms and fill as screen A (`whyscreen.why_columns`, one shared definition). Rules and gap-fills fixed in the docstring before the run, reviewed by Code Checker before the run. Nothing written to the registry or any cache.

**Gaps filled before the run:**
- "Six" = the MFE registry baseline, which has **five** features (vol_48, vratio, vol_slope, sandwich, off_mark). That is what screen A paired against; vol_48_1m belongs to MAE. Written "base" and "base+20".
- Subset rule: a group is kept if its **five-horizon-mean** val importance interval clears zero, chosen per model.
- "Significantly worse" for replacement = skill interval wholly below zero **or** gap interval wholly above zero, on the full held out. An empty subset would be read off check 2.
- "Positive in both halves" = the paired skill interval is **above zero** in each half (screen B's precedent). The point-estimate count is printed, not used. **This choice decides the verdict; see "What it says".**

| check | M/A |
|---|---|
| gate 0: base+20 refit reproduces screen A's 10 MFE skill and gap differences | M, **10 of 10** within 0.0005 (largest gap 0.0004) |
| MFE cache fingerprint | M, 9e332d92a294, matches |
| groups (7) | A, lone_share (2), common_share (2), mkt_move (2), lagger_spread (2), vol_spike_mover (4), vol_spike_ratio (4), vadj_resid (4); 1-minute twins grouped with the 30-minute feature |

Held-out levels are confirmatory (scored before by screen A); the HO1/HO2 split and the subset comparisons are new measurements.

## Check 2 — base+20 minus base, by half (paired, day-clustered)

Skill in points (+ helps); gap in pp (− better). HO1 n 8,200, HO2 n 9,864.

| cell | M/A | HO1 skill Δ [95% CI] | HO2 skill Δ [95% CI] | HO1 gap Δ [95% CI] | HO2 gap Δ [95% CI] |
|---|---|---|---|---|---|
| Linear QR 0.5h | M | +0.512 [−0.372, +1.465] | **+2.034** [+0.901, +2.946] | **+1.410** [+0.321, +1.705] WORSE | −0.120 [−1.018, +0.286] |
| Linear QR 1h | M | +0.207 [−0.855, +1.144] | **+2.145** [+1.086, +3.118] | +0.810 [−0.472, +1.441] | −0.406 [−0.998, +0.153] |
| Linear QR 2h | M | +0.139 [−0.554, +0.894] | **+1.809** [+0.931, +2.710] | +0.771 [−0.721, +1.400] | −0.409 [−1.073, +0.201] |
| Linear QR 5h | M | +0.353 [−0.210, +0.903] | +0.761 [−0.041, +1.795] | −0.915 [−1.439, +0.658] | −0.389 [−0.871, +0.041] |
| Linear QR 10h | M | +0.288 [−0.158, +0.679] | +0.252 [−0.408, +1.030] | −0.951 [−1.224, +0.402] | −0.341 [−0.847, +0.187] |
| CQR 0.5h | M | −0.170 [−1.311, +0.836] | **+2.513** [+1.280, +3.653] | **+1.583** [+0.204, +1.886] WORSE | +0.032 [−0.540, +0.300] |
| CQR 1h | M | +0.207 [−1.392, +1.995] | **+1.972** [+0.852, +3.028] | +1.363 [−0.120, +1.683] | −0.476 [−0.904, +0.151] |
| CQR 2h | M | +0.398 [−0.543, +1.401] | **+2.122** [+1.172, +2.957] | +1.029 [−0.433, +1.379] | −0.122 [−0.579, +0.200] |
| CQR 5h | M | +0.266 [−0.365, +0.881] | **+0.793** [+0.080, +1.728] | −0.361 [−1.267, +1.022] | −0.079 [−0.551, +0.322] |
| CQR 10h | M | +0.364 [−0.127, +0.751] | +0.563 [−0.138, +1.418] | −0.527 [−1.066, +0.710] | +0.034 [−0.511, +0.442] |

| reading rule | M/A | result |
|---|---|---|
| horizons with skill interval above zero in BOTH halves | M | Linear QR **0 of 5**, CQR **0 of 5** |
| (not used) point estimate above zero in both halves | M | Linear QR 5 of 5, CQR 4 of 5 |
| **gain is real** (3+ horizons, one model) | M | **NO** |

## Check 1 — grouped permutation importance in base+20 (20 shuffles; skill points lost; five-horizon mean [95% CI])

| group | M/A | Linear QR val | Linear QR held out | CQR val | CQR held out |
|---|---|---|---|---|---|
| vol_spike_mover (4) | M | **+2.422** [+2.094, +2.727] | **+2.317** [+1.895, +2.720] | **+3.286** [+2.852, +3.808] | **+3.216** [+2.631, +3.894] |
| vadj_resid (4) | M | +0.116 [+0.008, +0.240] | +0.180 [+0.099, +0.265] | **+0.913** [+0.636, +1.219] | **+1.038** [+0.854, +1.244] |
| vol_spike_ratio (4) | M | +0.611 [+0.477, +0.768] | +0.610 [+0.470, +0.751] | +0.122 [+0.084, +0.158] | +0.106 [+0.058, +0.148] |
| mkt_move (2) | M | +0.663 [+0.287, +1.140] | +0.445 [+0.267, +0.665] | +0.267 [+0.035, +0.630] | −0.018 [−0.156, +0.110] |
| lone_share (2) | M | +0.005 [−0.063, +0.071] | +0.057 [+0.002, +0.108] | +0.158 [+0.093, +0.241] | +0.124 [+0.043, +0.200] |
| common_share (2) | M | +0.183 [−0.092, +0.477] | +0.264 [−0.006, +0.546] | −0.021 [−0.169, +0.111] | −0.036 [−0.145, +0.058] |
| lagger_spread (2) | M | +0.013 [−0.003, +0.029] | +0.008 [−0.007, +0.020] | +0.001 [−0.006, +0.008] | +0.004 [−0.002, +0.010] |

Per-horizon cells are in the log. Importance is largest at 0.5h and fades with horizon (vol_spike_mover, Linear QR: +3.48 at 0.5h to +1.10 at 10h, held out). **Importance ranks groups by how much the fitted model leans on them; it is not their worth.** Shuffling vol_spike_mover costs 3.48 (Linear QR) and 5.52 (CQR) points at 0.5h, more than the twenty add on refit (about +1.3). *Reading, not tested:* shuffling breaks its correlation with columns the model also uses (vol_48, vol_spike_ratio, vadj_resid), so offsetting linear coefficients stop cancelling and the trees extrapolate.

## Check 3 — base+subset (subset chosen on val)

| model | M/A | subset (val) | columns |
|---|---|---|---|
| Linear QR | M | mkt_move, vol_spike_mover, vol_spike_ratio, vadj_resid | 14 of 20 |
| CQR | M | lone_share, mkt_move, vol_spike_mover, vol_spike_ratio, vadj_resid | 16 of 20 |

Held out, subset minus base+20 (skill / gap):

| cell | M/A | skill Δ [95% CI] | gap Δ [95% CI] | subset minus base, skill Δ |
|---|---|---|---|---|
| Linear QR 0.5h | M | −0.123 [−0.306, +0.046] | +0.003 [−0.109, +0.145] | +1.223 [+0.456, +1.880] |
| Linear QR 1h | M | −0.186 [−0.447, +0.050] | +0.086 [−0.042, +0.204] | +1.084 [+0.340, +1.824] |
| Linear QR 2h | M | −0.075 [−0.252, +0.109] | +0.016 [−0.115, +0.290] | +0.978 [+0.395, +1.550] |
| Linear QR 5h | M | +0.017 [−0.113, +0.160] | +0.062 [−0.101, +0.203] | +0.592 [+0.100, +1.092] |
| Linear QR 10h | M | +0.089 [−0.013, +0.212] | +0.133 [−0.030, +0.236] | +0.358 [−0.085, +0.746] |
| CQR 0.5h | M | −0.011 [−0.160, +0.161] | −0.028 [−0.163, +0.114] | +1.289 [+0.385, +2.232] |
| CQR 1h | M | **+0.148** [+0.028, +0.271] | +0.053 [−0.128, +0.217] | +1.323 [+0.341, +2.222] |
| CQR 2h | M | −0.084 [−0.196, +0.052] | −0.042 [−0.133, +0.089] | +1.257 [+0.612, +1.950] |
| CQR 5h | M | −0.032 [−0.118, +0.056] | +0.012 [−0.076, +0.088] | +0.521 [−0.018, +1.130] |
| CQR 10h | M | −0.023 [−0.122, +0.076] | −0.002 [−0.070, +0.083] | +0.448 [−0.052, +0.927] |

| reading rule | M/A | result |
|---|---|---|
| Linear QR: subset significantly worse than base+20 at any horizon (held out) | M | none → **subset REPLACES the 20** |
| CQR: same | M | none → **subset REPLACES the 20** |
| not in the rule: Linear QR subset vs base+20 in HO1 | M | significantly worse at 0.5h (−0.180 [−0.357, −0.003]) and 1h (−0.223 [−0.428, −0.001]) |

## What it says

- **By the rule fixed before the run, the gain is not real.** It is carried by HO2 (held-out episodes from 2026-08-26 on): +1.8 to +2.5 skill points at 0.5h–2h in both models, every interval clear of zero. In HO1 the skill gain is small (−0.2 to +0.5) and no interval clears zero, and at 0.5h calibration gets significantly **worse** in both models (+1.4 and +1.6pp).
- **The verdict turns on one gap-fill.** Read as "point estimate above zero in both halves", Linear QR passes 5 of 5 and the gain would count as real. Read as "interval above zero" (used, screen B's precedent), 0 of 5. The user decides which reading stands.
- **The models rely on vol_spike_mover most,** in both models and on both val and held out: the size of the volume spike on the leg that moved. Its own contribution is not measured (no refit without it). vadj_resid matters for CQR, vol_spike_ratio and mkt_move for Linear QR. lagger_spread carries nothing. common_share does not clear on the five-horizon mean, though Linear QR's 0.5h and 2h cells clear on both val and held out.
- **A smaller set does as well.** Dropping lagger_spread and common_share (and lone_share for Linear QR) costs nothing significant on the full held out, so by the rule the subset replaces the 20. In HO1 the Linear QR subset is slightly worse at 0.5h and 1h; not part of the rule.

Nothing in the registry or the live system was touched. MAE not touched.

---

# REACH-MU — which spreads come back to mu within 10 hours? NO SIGNAL: nothing beats volatility; nothing beats chance, 2026-10-13

Tag: **REACH-MU**. Step 0 `reachfeat.py`, log `logs/reachfeat.log` (296s), writes `datasets/reachfeat.npz` and `datasets/breadth_counts.npz`. Steps 1–3 `reachmu.py`: `--stage paths` (log `logs/reachmu_paths.log`, writes `datasets/reach_paths.npz`) and `--stage models` (log `logs/reachmu.log`, 626s). Rules and gap-fills fixed in the docstrings before the run, reviewed by Code Checker before the run. Matched 53,757 episodes, harness.Split unchanged. No stop. pair_triggers_true never read. Libraries added to `.venv`: lightgbm 4.7.0, shap 0.53.0, shapiq 1.7.0.

**Gaps filled before the run** (full text in the docstrings):
- The mover's 7-day residual sd uses the 336 bars before the lookback window (ddof 1, at least 168 finite).
- All fresh crossings before entry count. The episode's own pair is excluded from the leg breadth counts.
- "Some model" = the two models chosen on val: L1 logistic and the best tree. The other 13 tree configurations are reported but do not vote.
- "Depth curve improves beyond depth 1" = best tree minus the val-best depth-1 tree on flag share at 80% catch, interval below zero in both halves.
- STRONG = flag-share interval wholly below 0.5 and the flagged set's beyond-chance gap interval wholly above zero, both halves.
- Fixed transforms: log on vol_48, vol_48_1m, sigma, breadth_ratio; log1p on the two trigger counts. Hour and weekday at the decision time (entry + 30 min). Pre-registered pairs use the 12-bar versions. Every choice by val log loss.

## Step 0 — checks

| check | M/A |
|---|---|
| recomputed z at entry vs z_at_entry (mkdisloc geometry) | M, max diff **0**, 60,000 of 60,000; every entry bar is a fresh crossing |
| look-ahead, max index touched minus entry index | M, mover +0, past triggers −1, breadth +0 |
| mover_resid_z > 0 exactly when the dominant contribution widened the spread | M, 58,596 of 58,596 (4 bars); 58,555 of 58,555 (12 bars) |
| episodes with under 30 days of history | M, 6,432 of 60,000 |
| any Step 0 feature with Spearman > 0.8 vs vol_48 or vol_48_1m | M, **none**; largest is −0.303 (mover_ret_12 vs vol_48_1m) |

| feature (all 60,000) | M/A | finite | median | p5 | p95 |
|---|---|---|---|---|---|
| mover_resid_z_4 | M | 58,521 | 2.00 | −0.334 | 7.68 |
| mover_resid_z_12 | M | 58,424 | 1.76 | −0.137 | 6.12 |
| mover_ret_4 | M | 59,830 | 0.0275 | −0.0033 | 0.111 |
| mover_ret_12 | M | 59,707 | 0.0408 | −0.0032 | 0.152 |
| triggers_past_rate (per day) | M | 60,000 | 0.372 | 0.230 | 0.480 |
| triggers_past_30d | M | 60,000 | 11 | 3 | 17 |
| leg_a_breadth | M | 60,000 | 0.054 | 0 | 0.645 |
| leg_b_breadth | M | 60,000 | 0.052 | 0 | 0.598 |
| breadth_ratio | M | 60,000 | 7.93 | 1.21 | 83 |
| market_breadth | M | 60,000 | 0.0229 | 0.0068 | 0.125 |

Missing values filled with the train median; counts in the log (largest: vol_spike_ratio_1m_4, 1,378; mover_resid_z_12, 876).

## Step 1 — the chance bar and the mover

| number | M/A |
|---|---|
| depth vs the 10h MFE target | M, max diff 0 |
| reach mu within 10h | M, **12,424 of 53,757 (0.2311)** |
| mean chance probability (50 sign-flip seeds) | M, **0.2980** |

| block | M/A | n | real reach | mean chance | gap |
|---|---|---|---|---|---|
| train | M | 22,645 | 0.2235 | 0.3062 | −0.0827 |
| val | M | 13,048 | 0.2259 | 0.2978 | −0.0719 |
| HO1 | M | 8,200 | 0.2433 | 0.2955 | −0.0522 |
| HO2 | M | 9,864 | 0.2452 | 0.2818 | −0.0365 |

Mover medians [p5, p95]: mover_resid_z_12 train +1.75 [−0.30, +6.56], HO1 +1.85 [+0.32, +5.89], HO2 +1.67 [−0.21, +5.78]. On most episodes the mover widened the spread, by about 2 residual sd. All four distributions are in the log.

By decile of mover_resid_z_12 (train cut points), real reach minus chance: **negative in all 10 deciles in train** (−0.046 to −0.103) and **in all 10 in HO1** (−0.009 to −0.076). In HO2 it is mixed (−0.081 to +0.013). Reach does not rise with the size of the move. Full cells are in the log.

## Step 2 — the models (every choice on val log loss)

| model | M/A | val log loss | chosen settings | fitted trees, depth max (mean), leaves max (mean) |
|---|---|---|---|---|
| vol-only (vol_48, vol_48_1m, sigma) | M | 0.50559 | unpenalised | — |
| logistic L1 | M | **0.50161** | C = 0.1; 42 of 44 nonzero (sandwich, vadj_resid_1m_4 dropped) | — |
| depth 1 gbdt | M | 0.50343 | mdl 400, lr 0.1, 450 rounds | 450, 1 (1.00), 2 (2.0) |
| depth 2 gbdt | M | **0.50266** | mdl 400, lr 0.1, 175 rounds | 175, 2 (2.00), 4 (3.9) |
| depth 3 gbdt | M | 0.50328 | mdl 400, lr 0.03, 231 | 231, 3 (3.00), 8 (7.2) |
| depth 4 gbdt | M | 0.50377 | mdl 400, lr 0.03, 176 | 176, 4 (4.00), 16 (12.0) |
| depth 6 gbdt | M | 0.50360 | mdl 400, lr 0.1, 31 | 31, 6 (6.00), 36 (25.1) |
| depth 8 gbdt | M | 0.50371 | mdl 400, lr 0.03, 116 | 116, 8 (8.00), 44 (33.1) |
| unlimited gbdt | M | 0.50369 | leaves 64, mdl 400, lr 0.03, 95 | 95, 18 (11.16), 46 (43.4) |
| depth 1 / 2 / 3 / 4 dart | M | 0.50497 / 0.50385 / 0.50418 / 0.50460 | mdl 400; 600 / 600 / 300 / 300 rounds | depth and leaves as set (log) |
| depth 6 / 8 / unlimited dart | M | 0.50641 / 0.50664 / 0.50683 | mdl 400; 300 / 300 / 100 rounds | unlimited: depth max 19 (11.20), leaves max 47 (43.5) |

Best tree (val): **depth 2 gbdt**. Best model (val): **logistic L1**. Every configuration chose the largest min_data_in_leaf (400). Depth 6 and above never fill their leaf budget (25–43 mean leaves of 64–256 allowed).

## Step 3 — the headline (held out)

| model | half | M/A | catch 50%: flag / hit | catch 80%: flag / hit | catch 90%: flag / hit | top-20% hit | top-20% gap vs chance | AUC | log loss |
|---|---|---|---|---|---|---|---|---|---|
| random | HO1 | M | 0.500 / 0.243 | 0.800 / 0.243 | 0.900 / 0.243 | 0.243 | −0.052 | 0.500 | 0.55595 |
| vol-only | HO1 | M | 0.350 / 0.348 | 0.656 / 0.297 | 0.794 / 0.276 | 0.378 | −0.067 | 0.6483 | 0.53051 |
| **logistic L1** | HO1 | M | 0.342 / 0.356 | **0.650** / 0.299 | 0.784 / 0.279 | 0.391 | −0.059 | 0.6541 | 0.52720 |
| depth 2 gbdt | HO1 | M | 0.349 / 0.349 | 0.662 / 0.294 | 0.770 / 0.284 | 0.390 | −0.056 | 0.6547 | 0.52581 |
| random | HO2 | M | 0.500 / 0.245 | 0.800 / 0.245 | 0.900 / 0.245 | 0.245 | −0.037 | 0.500 | 0.55837 |
| vol-only | HO2 | M | 0.334 / 0.367 | 0.639 / 0.307 | 0.786 / 0.281 | 0.395 | −0.038 | 0.6582 | 0.52893 |
| **logistic L1** | HO2 | M | 0.330 / 0.372 | **0.637** / 0.308 | 0.788 / 0.280 | 0.415 | −0.029 | 0.6671 | 0.52436 |
| depth 2 gbdt | HO2 | M | 0.337 / 0.363 | 0.647 / 0.303 | 0.804 / 0.275 | 0.417 | −0.027 | 0.6606 | 0.52759 |

All 14 tree configurations, both halves, are in the log. Their flag share at 80% catch ranges over 0.640–0.662 (HO1) and 0.642–0.655 (HO2).

**Paired, day-clustered (A minus B):**

| comparison | M/A | HO1 flag80 | HO1 top-20 hit | HO2 flag80 | HO2 top-20 hit |
|---|---|---|---|---|---|
| logistic L1 − vol-only | M | −0.0062 [−0.0273, +0.0157] | +0.0134 [−0.0039, +0.0264] | −0.0020 [−0.0308, +0.0203] | **+0.0198** [+0.0049, +0.0337] |
| depth 2 gbdt − vol-only | M | +0.0060 [−0.0239, +0.0309] | +0.0116 [−0.0083, +0.0316] | +0.0078 [−0.0260, +0.0307] | **+0.0218** [+0.0010, +0.0397] |
| depth 2 gbdt − logistic L1 | M | +0.0122 [−0.0113, +0.0271] | −0.0018 [−0.0144, +0.0170] | +0.0098 [−0.0073, +0.0278] | +0.0020 [−0.0141, +0.0139] |
| depth 2 gbdt − depth 1 gbdt | M | +0.0091 [−0.0091, +0.0193] | +0.0024 [−0.0098, +0.0163] | +0.0047 [−0.0076, +0.0146] | +0.0000 [−0.0114, +0.0127] |

Non-voting configurations against vol-only: **no flag80 interval clears zero for any of the 14, in either half.** Several top-20% hit rates are significantly better than vol-only by +0.02–0.03, mostly in HO2 (rows in the log, marked "does not vote").

| candidate at 80% catch | M/A | flag share [95%] | beyond-chance gap of the flagged set [95%] |
|---|---|---|---|
| logistic L1, HO1 | M | 0.650 [0.621, 0.682] | −0.053 [−0.074, −0.030] |
| logistic L1, HO2 | M | 0.637 [0.595, 0.667] | −0.041 [−0.064, −0.017] |
| depth 2 gbdt, HO1 | M | 0.662 [0.627, 0.689] | −0.053 [−0.075, −0.027] |
| depth 2 gbdt, HO2 | M | 0.647 [0.605, 0.677] | −0.042 [−0.064, −0.020] |

| reading rule | M/A | result |
|---|---|---|
| SIGNAL (a candidate's flag80 significantly below vol-only in both halves) | M | **NO**: neither candidate clears in either half |
| REGIME-DEPENDENT | M | none |
| COMBINATIONS MATTER | M | **NO**: best tree is not better than logistic or depth 1 in either half |
| STRONG | M | **none**: flag share 0.64–0.66, and the flagged sets reach mu LESS often than chance |

**Depth curve** (flag share at 80% catch / top-20% hit; no intervals were printed although the log's header says "intervals"; the paired rows above carry them):

| boosting | half | M/A | d1 | d2 | d3 | d4 | d6 | d8 | unlimited |
|---|---|---|---|---|---|---|---|---|---|
| gbdt | HO1 | M | 0.653/0.387 | 0.662/0.390 | 0.649/0.398 | 0.640/0.407 | 0.642/0.395 | 0.643/0.404 | 0.645/0.401 |
| gbdt | HO2 | M | 0.642/0.417 | 0.647/0.417 | 0.655/0.418 | 0.650/0.420 | 0.652/0.420 | 0.652/0.421 | 0.652/0.421 |
| dart | HO1 | M | 0.644/0.388 | 0.649/0.399 | 0.644/0.396 | 0.652/0.405 | 0.654/0.401 | 0.660/0.396 | 0.656/0.401 |
| dart | HO2 | M | 0.650/0.408 | 0.652/0.418 | 0.651/0.416 | 0.646/0.418 | 0.643/0.416 | 0.647/0.405 | 0.655/0.424 |

Flat. Depth adds nothing.

Calibration by decile is in the log. All three models track the observed rate within a few points; the top decile predicts 0.40–0.45 against 0.42–0.47 observed.

## Importance (held out, grouped permutation, log-loss skill points lost)

| group | M/A | logistic L1 [95%] | depth 2 gbdt [95%] |
|---|---|---|---|
| vol_48 (+ vol_48_1m) | M | **+12.66** [+11.80, +13.63] | **+8.60** [+7.94, +9.32] |
| abs_z | M | **+1.99** [+1.57, +2.40] | **+1.20** [+0.94, +1.49] |
| vol_spike_mover | M | +0.50 [+0.30, +0.74] | +0.26 [+0.06, +0.48] |
| vol_slope | M | +0.35 [+0.16, +0.55] | +0.23 [+0.07, +0.40] |
| vol_spike_ratio | M | +0.21 [+0.13, +0.31] | +0.02 [−0.03, +0.06] |
| off_mark | M | +0.18 [+0.07, +0.26] | −0.01 [−0.03, +0.02] |
| vratio | M | +0.14 [+0.04, +0.26] | +0.12 [+0.04, +0.23] |
| sandwich | M | 0 (dropped by L1) | +0.23 [+0.14, +0.33] |
| vadj_resid | M | +0.01 [−0.08, +0.12] | +0.17 [+0.06, +0.30] |
| beta | M | −0.02 [−0.04, +0.01] | +0.11 [+0.02, +0.18] |
| lone_share | M | +0.01 [−0.01, +0.03] | +0.02 [+0.01, +0.03] |
| every Step 0 group, hour, weekday, sigma, r2, mkt_move, common_share, lagger_spread | M | no interval clears zero | no interval clears zero |

abs_z matters because the target's bar is |z|: a farther dislocation has farther to come back. The new Step 0 features (mover size, past triggers, breadth) carry nothing in either model.

## Interactions

SHAP interaction values, depth 2 gbdt, 5,000 held-out episodes (2,500 per half). shap TreeExplainer took under a second, so shapiq was not needed. Free + inactive memory beforehand: 1.63 GB; swap used 1.40 GB of 3.07 GB.

| top pair (rank) | M/A | interaction contrast, held out [95%] | HO1 | HO2 |
|---|---|---|---|---|
| vol_48 × vol_48_1m (1) | M | +0.035 [−0.003, +0.076] | +0.013 [−0.052, +0.080] | +0.042 [−0.007, +0.093] |
| sandwich × mkt_move_12 (2) | M | +0.006 [−0.029, +0.037] | +0.026 [−0.029, +0.087] | −0.001 [−0.041, +0.039] |
| vol_48_1m × mkt_move_12 (3) | M | −0.002 [−0.036, +0.033] | **+0.045** [+0.005, +0.089] | −0.032 [−0.069, +0.021] |
| vol_slope × vol_spike_mover_1m_4 (4) | M | −0.014 [−0.044, +0.011] | −0.028 | −0.005 |
| vol_48 × sandwich (5) | M | **+0.052** [+0.027, +0.080] | +0.018 [−0.038, +0.065] | **+0.062** [+0.030, +0.101] |
| vol_48 × vratio (6) | M | −0.003 [−0.029, +0.024] | −0.012 | +0.004 |
| vol_spike_mover_1m_12 × abs_z (7) | M | −0.016 [−0.045, +0.010] | −0.032 | −0.007 |
| vadj_resid_12 × leg_b_breadth (8) | M | **+0.030** [+0.004, +0.054] | +0.020 [−0.032, +0.064] | **+0.040** [+0.003, +0.069] |
| common_share_12 × mkt_move_12 (9) | M | −0.032 [−0.077, +0.022] | −0.056 | −0.033 |
| vol_slope × beta (10) | M | +0.001 [−0.023, +0.025] | +0.017 | −0.012 |

| pre-registered pair | M/A | contrast, held out [95%] | HO1 | HO2 |
|---|---|---|---|---|
| lone_share_12 × vol_spike_mover_12 (news, keeps running) | M | −0.007 [−0.041, +0.021] | −0.009 | −0.007 |
| common_share_12 × lagger_spread_12 (lag, catches up) | M | −0.010 [−0.040, +0.015] | −0.010 | −0.011 |
| breadth_ratio × vol_spike_mover_12 (one coin vs everyone, on volume) | M | +0.009 [−0.022, +0.039] | +0.029 | −0.007 |

Contrast = HH − HL − LH + LL reach rates, 2×2 at train medians; it was reported, not gated. All 2×2 cells are in the log. **No pair clears in both halves.** Two clear in HO2 only (vol_48 × sandwich, vadj_resid_12 × leg_b_breadth) and one in HO1 only. With 13 pairs × 2 halves tested, about 1 such clearance is expected by chance. **None of the three pre-registered combinations shows anything.**

## Liquidation at 20x (best model, logistic L1, flagged at 80% catch)

| number | M/A |
|---|---|
| 20x headroom in entry sigma, median [p5, p95] | M, 6.71 [2.71, 16.69] |
| HO1: flagged reverters hitting liquidation before mu | M, **32 of 1,596 (2.0%)**; all HO1 reverters 46 of 1,995 (2.3%) |
| HO2: same | M, **30 of 1,936 (1.6%)**; all HO2 reverters 44 of 2,419 (1.8%) |
| all 53,757: reverters hitting it before mu / any episode hitting it within 10h | M, 206 of 12,424 / 5,330 |
| liquidation assumptions | A, 1-minute closes, no fees, no funding, margin as liquidation_distance models it |

## What it says

- **No signal.** Picking reverters at entry works no better than volatility alone. To catch 80% of reverters every model flags about two-thirds of all episodes (0.64–0.66). Vol-only needs about the same (0.656, 0.639). No candidate's advantage clears zero in either half, so this is not regime-dependent either.
- **Combinations add nothing.** The val-chosen tree is depth 2, it does not beat the logistic model, and the depth curve is flat from depth 1 to unlimited.
- **The flagged reverters still do worse than chance.** Even the top 20% reach mu less often than a driftless path with the same steps would (−0.03 to −0.06 for the two candidates). This is the WHY-IT-MOVED sign-flip finding again: real paths reach mu less often than the same steps with random signs. The sign-flip test cannot say whether that is drift away from mu or paths that chop back and forth (see the correction under WHY-IT-MOVED). Picking the most volatile episodes raises the raw reach rate, because volatile spreads travel further, but it does not find spreads that revert.
- **The ranking is volatility plus distance.** vol_48 dominates both models, followed by |z|. Of the why-it-moved features only vol_spike_mover carries a little. Mover size, past triggers and breadth carry nothing.
- **A small edge at the very top, HO2 only.** Logistic L1 and the depth-2 tree raise the top-20% hit rate over vol-only by +0.02 in HO2, intervals clear. In HO1 it is smaller and does not clear. Not a signal by the rule.
- **Liquidation is not the issue at 20x.** About 2% of flagged reverters would be wiped out before reaching mu.

Nothing in the registry or the live system was touched. Nothing committed.

---

# REACH-MU v2 — prune, then perp vs index, spike detail, signed breadth: NO SIGNAL; the new families do not help; each helps in HO1 only, 2026-10-13

Tag: **REACH-MU-V2**. Step 2 features `reachfeat2.py`, log `logs/reachfeat2.log` (350s), writes `datasets/reachfeat2.npz` and `datasets/breadth_signed.npz`. Steps 1, 3, 4 `reachmu2.py`, log `logs/reachmu2.log` (75s). `reachmu.py` was refactored (`assemble_features`, `reach_group` shared); behaviour unchanged, verified by Code Checker (C 0.1, val log loss 0.50161, 42 of 44 nonzero, as in REACH-MU). Same target, population and split as REACH-MU. No funding data. No stop. Rules and gap-fills fixed in the docstrings before the run; Code Checker reviewed before the run.

**Gaps filled before the run:**
- The per-leg perp features enter the model as dominant and other (A and B are an arbitrary ticker order); signed_breadth_a/_b keep the brief's names.
- 2h features use the 4-bar dominant leg; 6h features and everything else use the 12-bar one.
- The last completed hour is H* = floor_hour(entry label − 30 min). The perp's hourly close is the 30m panel close at label H+30.
- med30 = the median of the 336 30m bars before the 6h window. Summed 1m volume equals 30m bar volume exactly (ratio 1.0 on BTC, DOGE, PEPE).
- retrace_started is scaled by the sd of raw 1m returns over the prior 7 days; there is no 1m factor model.
- Signed breadth needed a new table (the saved one is |z| ≥ 3 and unsigned).
- **basis_rel_move_diff_2 and _6 are dropped** at load: they are identical to basis_move_diff_2 and _6, because the hourly median cancels in a same-hour difference. 26 new features enter, not 28.
- Tree min_data_in_leaf over {100, 400, 1000, 2000}, extended because REACH-MU chose its 400 ceiling in every configuration. LR fixed at 0.05; rounds by early stopping on val. Each set is represented by its lowest-val-log-loss model.

## Step 2 — checks and the user's basis addition

| check | M/A |
|---|---|
| look-ahead: latest hourly close read vs the entry close | M, +0 min |
| look-ahead: 1m spike windows / med30 baseline / breadth | M, end at T+29 / −12 bars / +0 bars |
| recomputed finite-z counts = breadth_counts.npz | M, **True** |
| any new feature with Spearman > 0.8 vs vol_48 or vol_48_1m | M, **none**; largest −0.230 (breadth_change_4h vs vol_48_1m) |
| hourly basis grid | M, 18,298 hours × 214 coins; median 146 coins per hour |
| basis_rel_move_diff_L identical to basis_move_diff_L | M, True at 2h and 6h |

**How much of a leg's basis move is market-wide** (correlation with the cross-sectional median basis move, matched 53,757):

| lookback | leg | M/A | Pearson (R²) | Spearman |
|---|---|---|---|---|
| 2h | A | M | +0.068 (0.005) | +0.223 |
| 2h | B | M | +0.132 (0.017) | +0.231 |
| 2h | dominant | M | +0.060 (0.004) | +0.184 |
| 6h | A | M | +0.066 (0.004) | +0.231 |
| 6h | B | M | +0.104 (0.011) | +0.224 |
| 6h | dominant | M | +0.053 (0.003) | +0.190 |

Under 2% of a leg's basis move is market-wide by variance. The rank correlation of about 0.2 says the direction is shared more than the size.

| feature (matched 53,757) | M/A | finite | median [p5, p95] |
|---|---|---|---|
| basis_now_dom | M | 53,604 | −0.00067 [−0.00339, +0.00217] |
| basis_rel_now_dom | M | 53,604 | +0.00002 [−0.00263, +0.00281] |
| basis_move_dom_2 / _6 | M | 53,676 / 53,604 | −0.000002 [−0.00283, +0.00236] / −0.000007 [−0.00302, +0.00236] |
| index_share_dom_2 / _6 | M | 53,449 / 53,502 | +0.999 [+0.766, +1.236] / +0.999 [+0.868, +1.138] |
| impact_per_vol (log) | M | 53,370 | −6.13 [−8.45, −4.54] |
| wick_reject | M | 53,602 | 0.441 [0.229, 0.680] |
| retrace_started | M | 53,599 | −1.07 [−6.42, +1.15] |
| spike_persistence | M | 53,602 | 0.297 [0.064, 0.808] |
| mins_since_peak (log1p) | M | 53,602 | 4.32 [1.10, 5.79] |
| coinc_other / coinc_btc (log) | M | 53,602 | +0.31 [−1.17, +2.61] / +0.41 [−1.08, +2.56] |
| signed_breadth_a / _b | M | 53,757 | 0.226 [0.011, 0.876] / 0.224 [0.010, 0.838] |
| signed_breadth_gap | M | 53,604 | +0.392 [−0.228, +0.891] |
| breadth_change_1h / _4h | M | 53,604 | +0.110 [−0.053, +0.662] / +0.150 [−0.019, +0.724] |

The full table, with missing counts by cause, is in `logs/reachfeat2.log`. The main causes are an undefined dominant leg (81–153 rows) and a missing index or a flat perp (up to 790 for index_share_diff_2). The perp and index move almost one-for-one (index_share median 0.999). retrace_started is negative at the median: at entry the leg is still moving away, not back.

## Step 1 — the prune (validation only)

Logistic L1: C 0.1, val log loss 0.50161. Depth-2 tree: min_data_in_leaf 1000, 308 rounds, val log loss 0.50279.

| group | M/A | L1 val [95%] | depth-2 val [95%] | decision |
|---|---|---|---|---|
| vol_48 | M | +12.64 [+11.52, +13.79] | +8.02 [+7.20, +8.82] | keep (always) |
| abs_z | M | +1.83 [+1.37, +2.17] | +0.80 [+0.50, +1.07] | keep (always) |
| vol_spike_mover | M | +0.40 [+0.11, +0.64] | +0.15 [−0.02, +0.33] | keep |
| sigma | M | +0.32 [+0.11, +0.52] | +0.06 [−0.01, +0.13] | keep |
| off_mark | M | +0.29 [+0.17, +0.40] | 0.00 | keep |
| vol_slope | M | +0.26 [+0.07, +0.49] | +0.12 [−0.06, +0.31] | keep |
| vratio | M | +0.19 [+0.10, +0.28] | +0.25 [+0.16, +0.36] | keep |
| weekday | M | +0.16 [+0.03, +0.31] | +0.22 [+0.08, +0.37] | keep |
| vol_spike_ratio | M | +0.17 [+0.04, +0.31] | −0.02 [−0.06, +0.02] | keep |
| sandwich | M | 0.00 (L1 dropped it) | +0.22 [+0.10, +0.36] | keep |
| beta | M | −0.03 [−0.060, −0.0002] | +0.13 [+0.07, +0.20] | keep |
| r2 | M | +0.08 [+0.01, +0.15] | +0.03 [−0.01, +0.07] | keep |
| common_share | M | −0.05 [−0.11, +0.003] | +0.07 [+0.01, +0.14] | keep |
| lagger_spread | M | +0.06 [+0.002, +0.12] | +0.01 [−0.03, +0.05] | keep |
| lone_share, mkt_move, vadj_resid, mover_resid_z, mover_ret, triggers_past_rate, triggers_past_30d, breadth (a, b, ratio), market_breadth, hour | M | interval includes zero | interval includes zero | **DROP** |

**Kept: 14 groups, 24 columns. Dropped: 10 groups,** including every REACH-MU Step 0 feature. sigma survived, so kept+new contains every vol-only input.

## Step 3 — models (every setting on val)

| model | M/A | val log loss | settings |
|---|---|---|---|
| kept L1 | M | **0.50196** | C 0.1, 22 of 24 nonzero |
| kept d1 / d2 / d3 / d4 / d6 | M | 0.50401 / 0.50328 / 0.50375 / 0.50326 / 0.50306 | min_data_in_leaf 1000 / 400 / 1000 / 1000 / 1000 |
| kept+new L1 | M | **0.50010** | C 0.1, 44 of 50 nonzero |
| kept+new d1 / d2 / d3 / d4 / d6 | M | 0.50222 / 0.50206 / 0.50285 / 0.50241 / 0.50330 | min_data_in_leaf **100** in all five |

Representatives (lowest val log loss): **kept = kept L1**, **kept+new = kept+new L1**, the same learner, so the comparison isolates the new features. The kept+new trees all chose min_data_in_leaf 100, the bottom of the new grid: another boundary, this time on the other side. Rounds and fitted shapes are in the log.

## Step 4 — the headline (held out)

| model | half | M/A | catch 50%: flag / hit | catch 80%: flag / hit | catch 90%: flag / hit | top-20% hit | AUC |
|---|---|---|---|---|---|---|---|
| random | HO1 | M | 0.500 / 0.243 | 0.800 / 0.243 | 0.900 / 0.243 | 0.243 | 0.500 |
| vol-only | HO1 | M | 0.350 / 0.348 | 0.656 / 0.297 | 0.794 / 0.276 | 0.378 | 0.6483 |
| kept (L1) | HO1 | M | 0.346 / 0.352 | 0.648 / 0.301 | 0.788 / 0.278 | 0.387 | 0.6544 |
| **kept+new (L1)** | HO1 | M | 0.335 / 0.363 | **0.645** / 0.302 | 0.773 / 0.283 | 0.398 | 0.6610 |
| random | HO2 | M | 0.500 / 0.245 | 0.800 / 0.245 | 0.900 / 0.245 | 0.245 | 0.500 |
| vol-only | HO2 | M | 0.334 / 0.367 | 0.639 / 0.307 | 0.786 / 0.281 | 0.395 | 0.6582 |
| kept (L1) | HO2 | M | 0.326 / 0.376 | 0.636 / 0.309 | 0.782 / 0.282 | 0.422 | 0.6699 |
| **kept+new (L1)** | HO2 | M | 0.330 / 0.372 | **0.633** / 0.310 | 0.779 / 0.284 | 0.416 | 0.6694 |

All 12 kept and kept+new models are in the log. Flag share at 80% catch ranges over 0.633–0.655 (HO1) and 0.631–0.641 (HO2).

**Paired, day-clustered (A minus B):**

| comparison | M/A | HO1 flag80 | HO1 top-20 hit | HO2 flag80 | HO2 top-20 hit |
|---|---|---|---|---|---|
| **kept+new − kept** (the test of the new features) | M | −0.0030 [−0.0165, +0.0095] | +0.0110 [−0.0052, +0.0292] | −0.0027 [−0.0154, +0.0110] | −0.0061 [−0.0134, +0.0041] |
| kept+new − vol-only | M | −0.0117 [−0.0316, +0.0074] | +0.0201 [−0.0003, +0.0403] | −0.0058 [−0.0343, +0.0168] | **+0.0203** [+0.0075, +0.0315] |
| kept − vol-only (reported) | M | −0.0087 [−0.0276, +0.0092] | +0.0091 [−0.0094, +0.0247] | −0.0030 [−0.0308, +0.0116] | **+0.0264** [+0.0134, +0.0377] |

**Depth curve, kept+new** (flag share for an 80% catch / top-20% hit):

| half | M/A | L1 | d1 | d2 | d3 | d4 | d6 |
|---|---|---|---|---|---|---|---|
| HO1 | M | 0.645/0.398 | 0.645/0.398 | 0.643/0.401 | 0.633/0.404 | 0.641/0.403 | 0.640/0.395 |
| HO2 | M | 0.633/0.416 | 0.633/0.411 | 0.637/0.413 | 0.635/0.406 | 0.635/0.413 | 0.636/0.403 |

Flat again.

## Importance, held out, kept+new L1 (log-loss skill points lost)

| group | M/A | held out [95%] | HO1 [95%] | HO2 [95%] |
|---|---|---|---|---|
| vol_48 | M | +12.99 [+12.02, +14.01] | +12.39 [+11.06, +13.69] | +13.49 [+12.12, +14.94] |
| abs_z | M | +2.01 [+1.61, +2.42] | +1.55 [+0.96, +2.13] | +2.39 [+1.89, +2.91] |
| vol_spike_mover | M | +0.96 [+0.63, +1.27] | +1.22 [+0.78, +1.61] | +0.74 [+0.35, +1.29] |
| vol_spike_ratio | M | +0.34 [+0.20, +0.47] | +0.23 [+0.03, +0.45] | +0.44 [+0.26, +0.61] |
| **spike_detail [NEW]** | M | +0.17 [−0.05, +0.37] | **+0.33** [+0.09, +0.61] | +0.03 [−0.23, +0.33] |
| **signed_breadth [NEW]** | M | +0.16 [−0.01, +0.32] | **+0.27** [+0.08, +0.47] | +0.07 [−0.16, +0.33] |
| **perp_index [NEW]** | M | +0.08 [+0.01, +0.14] | **+0.12** [+0.04, +0.21] | +0.04 [−0.06, +0.16] |

Every other group and every member (with per-half intervals) is in the log. Members whose interval clears in either half: signed_breadth_a (HO2 +0.24, and held out), signed_breadth_b (held out only), signed_breadth_gap (HO1), breadth_change_4h (HO1), basis_move_diff_6 (HO1). Five perp-index members carry exactly zero, because L1 dropped them.

| reading rule | M/A | result |
|---|---|---|
| NEW FEATURES HELP (kept+new − kept, flag80 clears in both halves) | M | **NO**: clears in neither |
| SIGNAL OVERALL (kept+new − vol-only, both halves) | M | **NO**: clears in neither |
| REGIME-DEPENDENT (either rule clears in one half) | M | none |
| same learner, reported: kept+new L1 − kept L1 | M | identical to the gating row (both representatives are L1) |
| family perp_index | M | **clears in HO1 only (regime-dependent)** |
| family spike_detail | M | **clears in HO1 only (regime-dependent)** |
| family signed_breadth | M | **clears in HO1 only (regime-dependent)** |

## What it says

- **The new features do not help pick reverters.** Adding perp-vs-index, spike detail and signed breadth to the pruned set cuts the flag share for an 80% catch by 0.3 points in each half, with intervals straddling zero. Against volatility only, the gain is 0.6–1.2 points and not significant in either half.
- **No new family passes.** Each family's importance clears only in HO1, while the paired gain from adding them is null in both halves (HO1 −0.0030 [−0.0165, +0.0095]). In HO1 the model leans on them without ranking any better. That is reliance, not benefit.
- **The prune removed 10 of 24 groups**, including every REACH-MU Step 0 feature, without loss: kept L1 scores like the full logistic model did.
- **The ranking is still volatility plus distance from mu**, then the volume spike on the moving leg. The perp trades almost one-for-one with its index (median index share 0.999), and at entry the moving leg is still moving away (median retrace_started −1.07).

Nothing in the registry or the live system was touched. Nothing committed.

---

# DELAYED DECISION — who reverts, given the first 30–60 minutes after initial detection? NOT FOUND: the path adds nothing beyond where the spread now sits, 2026-10-13

Tag: **DELAYED**. `delayed.py`: `--stage paths` (log `logs/delayed_paths.log`, 232s, writes `datasets/delayed_paths.npz`) and `--stage models` (log `logs/delayed.log`, 132s). Vocabulary: **initial detection (t0)** = the first 3σ crossing (earlier work's "entry"); **decision point (d)** = t0 + 30 or t0 + 60 minutes. Same matched 53,757, harness.Split by t0, 1-minute closes, mu and σ frozen at t0. No stop. Rules and gap-fills fixed in the docstring before the run; Code Checker reviewed before the run.

**Gaps filled before the run:**
- "The full model" = the full model with the lowest val log loss among its L1 and five trees.
- new_lows counts minutes setting a new adverse extreme beyond the t0 close. mins_since_worst uses the first minute of the maximum adverse move. path_vol uses the changes within minutes 1..d.
- The volume-since-t0 baseline is the median of d-minute block sums over the 7 days ending at the t0 close; blocks and the window need 80% finite minutes.
- Fixed transforms: log path_vol; log1p new_lows and new_lows_late.
- Every model is L1, as the brief says, so vol-only is now penalised (REACH-MU's was not).
- min_data_in_leaf over {20, 50, 100, 400, 1000}; learning rate 0.05; rounds by early stopping on val.
- The kept set is the 14 REACH-MU-V2 groups, asserted to be 24 columns.

**Added after pre-run review (reported, NOT gating).** The brief fits position and the t0 model as L1 only, while the full model may be a tree. So THE TEST could credit the path with what a tree gets from vol + dist_now alone. Keeping the brief's test as written, position and the t0 model were also fitted with the same tree grid, and same-learner diagnostics were printed. The run was set to send any disagreement with the gating test to the user. **None occurred.**

## Step 0 — populations

| d | split | M/A | episodes | already reverted | dropped (missing minutes) | still open | reach_d | median minutes to mu: from t0 / from d |
|---|---|---|---|---|---|---|---|---|
| 30 | train | M | 22,645 | 143 | 0 | 22,502 | 0.2186 | 288 / 258 |
| 30 | val | M | 13,048 | 43 | 0 | 13,005 | 0.2234 | 309 / 279 |
| 30 | HO1 | M | 8,200 | 30 | 0 | 8,170 | 0.2405 | 299 / 269 |
| 30 | HO2 | M | 9,864 | 37 | 2 | 9,825 | 0.2423 | 281 / 251 |
| 60 | train | M | 22,645 | 391 | 0 | 22,254 | 0.2099 | 304 / 244 |
| 60 | val | M | 13,048 | 157 | 0 | 12,891 | 0.2165 | 319 / 259 |
| 60 | HO1 | M | 8,200 | 85 | 0 | 8,115 | 0.2354 | 304 / 244 |
| 60 | HO2 | M | 9,864 | 129 | 2 | 9,733 | 0.2352 | 293 / 233 |

All 53,757: already reverted by minute 30, **253**; by minute 60, **762**. Two episodes were dropped at each d for missing minutes.

| check | M/A |
|---|---|
| rebuilt depth and reach equal reach_paths.npz | M, exactly |
| path features read | M, minutes 1..d only |
| volume since t0, latest minute read | M, t0 close + 60 at d = 60 (must be ≤ d) |
| volume-since-t0 missing → train median | M, 149–154 per column (dominant leg undefined) |

**Spearman with dist_now / vol_48_1m (still open, d = 30; d = 60 in the log, similar):** worst_so_far +0.71 / +0.12; best_so_far −0.61 / +0.15; mins_since_worst −0.62 / 0.00; bounce_from_worst −0.48 / +0.16; slope_10 −0.40 / 0.00; path_vol +0.27 / +0.41; new_lows +0.66 / −0.01; new_lows_late +0.54 / −0.01; vol_since_dom +0.22 / −0.24. The path features are largely restatements of how far the spread now sits from mu. None exceeds 0.8 against vol_48_1m.

## Models (val log loss; every setting on val)

| model | M/A | d = 30 | d = 60 |
|---|---|---|---|
| vol-only L1 | M | 0.50317 | 0.49632 |
| position L1 (the bar) | M | 0.48429 | 0.45829 |
| t0 model L1 | M | 0.49981 | 0.49352 |
| full L1 | M | 0.47686 | 0.45203 |
| best position tree (diagnostic) | M | d2, 0.47923 | d1, 0.45467 |
| best t0 tree (diagnostic) | M | d4, 0.50096 | d2, 0.49428 |
| **full model (best of L1 + trees)** | M | **full d1, 0.47591** | **full d2, 0.45181** |

Several trees chose min_data_in_leaf 1000, the top of the grid (flagged GRID EDGE in the log): 2 of 5 full trees at d = 30 and 4 of 5 at d = 60. Every verdict below agrees between the L1 and tree comparisons, so no verdict depends on that edge.

## The headline (held out): flag share / hit rate needed to catch still-open reverters

| d | half | model | M/A | catch 50% | catch 80% | catch 90% | top-20% hit |
|---|---|---|---|---|---|---|---|
| 30 | HO1 | random | M | 0.500 / 0.241 | 0.800 / 0.241 | 0.900 / 0.241 | 0.241 |
| 30 | HO1 | vol-only L1 | M | 0.351 / 0.343 | 0.656 / 0.293 | 0.797 / 0.272 | 0.374 |
| 30 | HO1 | t0 model L1 | M | 0.344 / 0.349 | 0.654 / 0.294 | 0.790 / 0.274 | 0.381 |
| 30 | HO1 | **position L1** | M | 0.305 / 0.395 | **0.624** / 0.308 | 0.801 / 0.270 | 0.439 |
| 30 | HO1 | **full (d1)** | M | 0.296 / 0.406 | **0.610** / 0.315 | 0.760 / 0.285 | 0.438 |
| 30 | HO2 | random | M | 0.500 / 0.242 | 0.800 / 0.242 | 0.900 / 0.242 | 0.242 |
| 30 | HO2 | vol-only L1 | M | 0.336 / 0.361 | 0.639 / 0.303 | 0.787 / 0.277 | 0.392 |
| 30 | HO2 | t0 model L1 | M | 0.329 / 0.369 | 0.635 / 0.305 | 0.777 / 0.281 | 0.412 |
| 30 | HO2 | **position L1** | M | 0.285 / 0.425 | **0.600** / 0.323 | 0.755 / 0.289 | 0.461 |
| 30 | HO2 | **full (d1)** | M | 0.281 / 0.432 | **0.582** / 0.333 | 0.736 / 0.296 | 0.475 |
| 60 | HO1 | random | M | 0.500 / 0.235 | 0.800 / 0.235 | 0.900 / 0.235 | 0.235 |
| 60 | HO1 | vol-only L1 | M | 0.349 / 0.338 | 0.658 / 0.286 | 0.795 / 0.267 | 0.365 |
| 60 | HO1 | t0 model L1 | M | 0.346 / 0.340 | 0.658 / 0.286 | 0.791 / 0.268 | 0.368 |
| 60 | HO1 | **position L1** | M | 0.264 / 0.446 | **0.580** / 0.325 | 0.780 / 0.271 | 0.491 |
| 60 | HO1 | **full (d2)** | M | 0.258 / 0.457 | **0.570** / 0.330 | 0.738 / 0.287 | 0.492 |
| 60 | HO2 | random | M | 0.500 / 0.235 | 0.800 / 0.235 | 0.900 / 0.235 | 0.235 |
| 60 | HO2 | vol-only L1 | M | 0.338 / 0.348 | 0.643 / 0.293 | 0.791 / 0.268 | 0.372 |
| 60 | HO2 | t0 model L1 | M | 0.333 / 0.353 | 0.637 / 0.296 | 0.787 / 0.269 | 0.394 |
| 60 | HO2 | **position L1** | M | 0.256 / 0.460 | **0.557** / 0.338 | 0.737 / 0.287 | 0.484 |
| 60 | HO2 | **full (d2)** | M | 0.253 / 0.465 | **0.552** / 0.341 | 0.720 / 0.294 | 0.496 |

Every full tree and the diagnostic trees are in the log.

**Paired flag share at 80% catch, day-clustered 95% (A minus B; negative = A needs fewer flags):**

| comparison | M/A | d = 30 HO1 | d = 30 HO2 | d = 60 HO1 | d = 60 HO2 |
|---|---|---|---|---|---|
| **full − position (THE TEST)** | M | −0.0135 [−0.0352, +0.0077] | −0.0175 [−0.0460, +0.0001] | −0.0104 [−0.0385, +0.0116] | −0.0057 [−0.0236, +0.0144] |
| full − t0 model | M | **−0.0438** [−0.0735, −0.0139] | **−0.0526** [−0.0783, −0.0255] | **−0.0879** [−0.1198, −0.0532] | **−0.0851** [−0.1100, −0.0587] |
| **position − vol-only (dist_now alone)** | M | **−0.0322** [−0.0571, −0.0117] | **−0.0391** [−0.0674, −0.0188] | **−0.0780** [−0.1042, −0.0377] | **−0.0861** [−0.1168, −0.0593] |
| full − vol-only | M | −0.0457 [−0.0747, −0.0204] | −0.0566 [−0.0938, −0.0366] | −0.0884 [−0.1161, −0.0489] | −0.0917 [−0.1224, −0.0658] |
| full L1 − position L1 (diag) | M | −0.0071 [−0.0303, +0.0065] | −0.0190 [−0.0437, +0.0033] | −0.0012 [−0.0336, +0.0119] | −0.0104 [−0.0247, +0.0062] |
| best full tree − best position tree (diag) | M | −0.0042 [−0.0267, +0.0172] | −0.0144 [−0.0409, +0.0014] | −0.0067 [−0.0245, +0.0188] | −0.0081 [−0.0320, +0.0067] |
| full L1 − t0 L1 (diag) | M | −0.0375 [−0.0680, −0.0153] | −0.0541 [−0.0784, −0.0311] | −0.0787 [−0.1209, −0.0491] | −0.0898 [−0.1118, −0.0660] |
| best full tree − best t0 tree (diag) | M | −0.0414 [−0.0791, −0.0133] | −0.0507 [−0.0832, −0.0266] | −0.0891 [−0.1176, −0.0505] | −0.0839 [−0.1110, −0.0622] |

| reading rule | M/A | result |
|---|---|---|
| **FOUND SOMETHING** (full − position clears in both halves at d = 30 or d = 60) | M | **NO**: clears in neither half at either d. d = 30 HO2 is a knife edge (upper bound +0.0001), not near-significance. **The same-learner diagnostics agree at both d (clear in neither); no disagreement.** No d carried a pass. |
| STRONG | M | **none**: the full model's top-20% beyond-chance gap is wholly negative in every cell (below) |
| REGIME-DEPENDENT | M | none |
| how much is dist_now alone (position − vol-only) | M | **3.2–3.9 points at d = 30, 7.8–8.6 at d = 60**, clearing in both halves |
| the path on top (full − position) | M | 0.6–1.8 points, clearing nowhere |

## Chance bar (reading only; sign-flip from minute d, 50 seeds)

| d | half | M/A | still open: real / chance (gap) | full top 20%: real / chance, gap [95%] | full flag share at 80% catch [95%] |
|---|---|---|---|---|---|
| 30 | HO1 | M | 0.2405 / 0.2911 (−0.0506) | 0.4376 / 0.5049, **−0.0673** [−0.0930, −0.0345] | 0.6103 [0.5781, 0.6409] |
| 30 | HO2 | M | 0.2423 / 0.2805 (−0.0381) | 0.4748 / 0.5147, **−0.0399** [−0.0718, −0.0104] | 0.5824 [0.5394, 0.6107] |
| 60 | HO1 | M | 0.2354 / 0.2803 (−0.0449) | 0.4923 / 0.5279, **−0.0356** [−0.0588, −0.0122] | 0.5698 [0.5382, 0.6074] |
| 60 | HO2 | M | 0.2352 / 0.2770 (−0.0418) | 0.4956 / 0.5386, **−0.0429** [−0.0860, −0.0082] | 0.5515 [0.5160, 0.5813] |

Even the full model's top 20% reach mu less often than the same steps with random signs would, in every cell.

## What drives it (held out, full model; log-loss skill points lost)

| group | M/A | d = 30 held out [95%] | d = 60 held out [95%] | clears in both halves |
|---|---|---|---|---|
| t0 features (kept set) | M | +7.81 [+6.97, +8.65] | +6.61 [+5.85, +7.40] | yes, both d |
| dist_now | M | +3.94 [+3.34, +4.53] | +6.81 [+5.91, +7.65] | yes, both d |
| path shape (worst, best, bounce, mins since worst) | M | +1.12 [+0.78, +1.45] | +2.17 [+1.76, +2.57] | yes, both d |
| path_vol | M | +0.64 [+0.47, +0.81] | +0.63 [+0.46, +0.81] | yes, both d |
| volume since t0 | M | +0.23 [+0.10, +0.37] | +0.15 [+0.07, +0.26] | yes, both d |
| path momentum (slope_10, new_lows, new_lows_late) | M | +0.05 [−0.06, +0.15] | +0.07 [−0.02, +0.14] | no |

Per-half intervals are in the log. Path shape, path_vol and volume since t0 carry weight, yet adding them does not beat position in the paired test. The model leans on them, but their information overlaps with dist_now (Spearman up to 0.72).

**Profile, full model's top 20% vs bottom 50% (medians, untransformed):**

| feature | M/A | d = 30 HO1 | d = 30 HO2 | d = 60 HO1 | d = 60 HO2 |
|---|---|---|---|---|---|
| reach_d rate | M | 0.438 vs 0.141 | 0.475 vs 0.125 | 0.492 vs 0.119 | 0.496 vs 0.113 |
| dist_now (σ) | M | 2.50 vs 3.59 | 2.39 vs 3.59 | 2.19 vs 3.86 | 2.06 vs 3.73 |
| worst_so_far (σ) | M | 0.19 vs 0.50 | 0.15 vs 0.50 | 0.28 vs 0.82 | 0.22 vs 0.75 |
| best_so_far (σ) | M | 1.18 vs 0.26 | 1.27 vs 0.28 | 1.59 vs 0.36 | 1.71 vs 0.41 |
| mins_since_worst | M | 26 vs 14 | 27 vs 12 | 53 vs 23 | 54 vs 27 |
| bounce_from_worst (σ) | M | 1.11 vs 0.31 | 1.14 vs 0.32 | 1.54 vs 0.41 | 1.60 vs 0.46 |
| slope_10 (σ) | M | +0.21 vs −0.06 | +0.23 vs −0.02 | +0.14 vs −0.06 | +0.16 vs −0.03 |
| path_vol (σ per minute) | M | 0.19 vs 0.13 | 0.19 vs 0.13 | 0.18 vs 0.13 | 0.18 vs 0.13 |
| new_lows | M | 2 vs 5 | 1 vs 5 | 2 vs 7 | 2 vs 7 |
| new_lows_late | M | 0 vs 0 | 0 vs 0 | 0 vs 0 | 0 vs 0 |
| vol_since_dom (log ratio) | M | 1.09 vs 1.49 | 1.04 vs 1.38 | 0.82 vs 1.42 | 0.88 vs 1.21 |

A likely reverter at d has already been 1.2–1.7σ toward mu at its best, went less far against the trade (worst 0.15–0.28σ vs 0.50–0.82σ), set its worst point earlier, moved toward mu over the last 10 minutes (slope_10 median +0.14 to +0.23 vs −0.06 to −0.02), and has a more volatile path. Its dominant leg has traded less heavily since t0. These describe a spread that is already closer to mu, which dist_now captures on its own. new_lows_late is 0 at the median in both groups, so it carries little.

## What it says

- **Watching the first 30–60 minutes ranks raw reversion better, and only through where the spread now sits.** Knowing the current distance to mu cuts the flag share for an 80% catch by 3–4 points at 30 minutes and 8–9 points at 60, clearing in both halves. Everything else about the path adds 0.6–1.8 points on top, clearing nowhere. Same-learner comparisons agree. This is mostly barrier arithmetic: a spread already closer to mu is easier to reach. It ranks raw reach, not reversion beyond chance (next two bullets).
- **On episodes still open at d, features at d rank them better than features at t0:** by 4–5 points at 30 minutes and about 9 at 60, clearing in both halves. Most of that is dist_now: about 70% of the gain over vol-only at 30 minutes and about 90% at 60 (point-estimate shares; the paired point estimates add exactly). This is not a comparison of strategies. Deciding at t0 would include the early reverters, enter at a different price and face a different target. Whether waiting is a better trade is unmeasured.
- **Still no edge over chance.** The chance bar from minute d starts at the same distance, so it absorbs exactly what dist_now knows. Even the best-ranked fifth reaches mu less often than a random-sign path with the same steps. At 60 minutes the model still has to flag 55–57% of still-open episodes to catch 80% of reverters.
- **Few revert early:** 253 episodes (0.5%) by minute 30 and 762 (1.4%) by minute 60.

Nothing in the registry or the live system was touched. Nothing committed.

---

# DELAYED DECISION v2 — detection features refreshed at the decision point: NOT FOUND; refreshing adds nothing; dist_in_moves helps in HO1 only, 2026-10-13

Tag: **DELAYED-V2**. `delayed2.py`: `--stage refresh` (log `logs/delayed2_refresh.log`, 508s, writes `datasets/delayed2_refresh.npz`) and `--stage models` (log `logs/delayed2.log`, 196s). Refactors, behaviour proven unchanged by the gate below: `whyfeat.py` split into `prepare()` and `compute()`; `delayed.py` gained `path_features()`. Same populations, target (reach_d), path features, volume since t0, split and chance bar as DELAYED. t0 = initial detection; d = decision point (t0 + 30 / + 60 min). mu and σ stay frozen at t0 for the target. Rules and gap-fills fixed in the docstring before the run; Code Checker reviewed before the run.

**Gaps filled before the run:**
- Re-anchoring: bar J+k (k = d/30), entry_time + 30k; beta, alpha, mu, sigma and sign z stay at t0 (the frozen geometry the features are defined on). The dominant leg is re-derived at the new anchor. The 1m features use the original matched set.
- vol_slope_1m is not in the kept set, so it is not refreshed.
- **dist_in_moves = dist_now / (vol_48_1m_at_d × √(600 − d)).** The brief's × σ_t0 is dropped because dist_now and vol_48_1m are both already in frozen-σ units; keeping it would mix units (confirmed by Code Checker). It is a scaled distance, not a calibrated probability: mean |step| is not the step sd, and steps are not independent.
- z_roll_at_d is folded by sign(z at t0): positive = still on the dislocated side.
- **The downtick rule equals dist_now < 3 exactly** for still-open episodes (frozen |z| at d = need − seg[d] = dist_now; |z| ≥ 3 at t0, so being below 3 at d implies a crossing back).
- Separation score = single-feature AUC on train (no earlier run defined one).
- Learners as in DELAYED: full v1 and full v2 are each represented by the best of L1 + trees on val; position and position+ by L1 (the brief's bar). Same-learner diagnostics are printed beside every test, and any disagreement goes to the user (**none occurred**).
- Added after review: COMBINED importance groups, because t0, _at_d and _chg can rebuild one another, as can dist_now, dist_in_moves and z_roll. Family conclusions are read off the combined groups.

## Step 1 — the gate and the audit

| check | M/A |
|---|---|
| rebuilt W at k = 0 equals disloc.npz windows | M, **exactly** |
| k = 0 reproduces t0, values and NaN pattern, all 53,757: vol_48, vratio, vol_slope, sandwich, off_mark, vol_48_1m, 12 why-it-moved columns, beta, r2 | M, **all 20 exact (max diff 0)** |
| z_roll at k = 0 equals z_at_entry | M, exact |
| look-ahead, every family, k = 0, 1, 2 (index vs J+k; 1m minutes vs the anchor bar's close) | M, **+0 everywhere** |
| vol_48_1m reproduction ratio / vol_48 recomputation | M, 0.062 / ≤ 1.2e-07 at every k |
| refreshed missing → train median | M, 34–1,739 per column (largest vol_spike_ratio_1m_4_chg); full list in the log |

**Separation on train still-open (single-feature AUC; 0.5 = none, below 0.5 = lower values revert more):**

| feature | M/A | d = 30 | d = 60 |
|---|---|---|---|
| **dist_in_moves** | M | **0.292** | **0.260** |
| dist_now | M | 0.360 | 0.315 |
| z_roll_at_d | M | 0.373 | 0.341 |
| vol_48_1m_at_d / vol_48_at_d | M | 0.648 / 0.643 | 0.643 / 0.637 |
| vratio_at_d / sandwich_at_d | M | 0.612 / 0.616 | 0.628 / 0.614 |
| vratio_chg / r2_chg / sandwich_chg | M | 0.600 / 0.600 / 0.580 | 0.621 / 0.603 / 0.576 |
| vol_spike_mover_*_at_d / vol_spike_ratio_*_at_d | M | 0.470–0.481 | 0.451–0.480 |
| every other _at_d and _chg | M | 0.476–0.549 | 0.467–0.550 |

Medians for reverters vs non-reverters, every feature, are in the log. The strongest single feature is dist_in_moves, distance scaled by the volatility left. At d = 60, reverters' median is 1.31 typical moves against 1.98 for non-reverters. Among the changes, reverters' vratio falls less and their r2 falls less.

## Models (val log loss; every setting on val)

| model | M/A | d = 30 | d = 60 |
|---|---|---|---|
| vol-only L1 | M | 0.50317 | 0.49632 |
| position L1 (the bar) | M | 0.48428 | 0.45830 |
| position+ L1 | M | 0.48201 | 0.45516 |
| full v1 (rep.) | M | d1, 0.47591 | d2, 0.45181 |
| **full v2 (rep.)** | M | **L1, 0.47589** (50 of 78 nonzero) | **L1, 0.45054** (47 of 78) |

Several position+ and full v2 trees chose min_data_in_leaf at the grid edge (20 or 2000; flagged in the log). Both full v2 representatives are L1, so no verdict depends on that.

## The headline (held out): flag share / hit rate for still-open reverters

| d | half | model | M/A | catch 50% | catch 80% | catch 90% | top-20% hit |
|---|---|---|---|---|---|---|---|
| 30 | HO1 | vol-only | M | 0.350 / 0.343 | 0.656 / 0.293 | 0.796 / 0.272 | 0.374 |
| 30 | HO1 | **position** | M | 0.305 / 0.395 | **0.624** / 0.308 | 0.801 / 0.270 | 0.439 |
| 30 | HO1 | position+ | M | 0.306 / 0.394 | 0.610 / 0.316 | 0.791 / 0.274 | 0.443 |
| 30 | HO1 | full v1 (d1) | M | 0.296 / 0.406 | 0.610 / 0.315 | 0.760 / 0.285 | 0.438 |
| 30 | HO1 | **full v2 (L1)** | M | 0.294 / 0.410 | **0.614** / 0.313 | 0.770 / 0.281 | 0.447 |
| 30 | HO2 | vol-only | M | 0.336 / 0.360 | 0.638 / 0.304 | 0.787 / 0.277 | 0.390 |
| 30 | HO2 | **position** | M | 0.285 / 0.425 | **0.600** / 0.323 | 0.754 / 0.289 | 0.461 |
| 30 | HO2 | position+ | M | 0.284 / 0.427 | 0.596 / 0.325 | 0.751 / 0.290 | 0.464 |
| 30 | HO2 | full v1 (d1) | M | 0.281 / 0.432 | 0.582 / 0.333 | 0.736 / 0.296 | 0.475 |
| 30 | HO2 | **full v2 (L1)** | M | 0.279 / 0.434 | **0.586** / 0.331 | 0.741 / 0.294 | 0.470 |
| 60 | HO1 | vol-only | M | 0.349 / 0.338 | 0.658 / 0.286 | 0.795 / 0.267 | 0.365 |
| 60 | HO1 | **position** | M | 0.264 / 0.446 | **0.580** / 0.325 | 0.780 / 0.272 | 0.491 |
| 60 | HO1 | position+ | M | 0.255 / 0.462 | 0.566 / 0.333 | 0.765 / 0.277 | 0.495 |
| 60 | HO1 | full v1 (d2) | M | 0.258 / 0.457 | 0.570 / 0.330 | 0.738 / 0.287 | 0.492 |
| 60 | HO1 | **full v2 (L1)** | M | 0.253 / 0.465 | **0.569** / 0.331 | 0.743 / 0.285 | 0.493 |
| 60 | HO2 | vol-only | M | 0.338 / 0.348 | 0.643 / 0.293 | 0.791 / 0.268 | 0.372 |
| 60 | HO2 | **position** | M | 0.256 / 0.460 | **0.557** / 0.338 | 0.737 / 0.287 | 0.484 |
| 60 | HO2 | position+ | M | 0.255 / 0.461 | 0.552 / 0.341 | 0.718 / 0.295 | 0.493 |
| 60 | HO2 | full v1 (d2) | M | 0.253 / 0.465 | 0.552 / 0.341 | 0.720 / 0.294 | 0.496 |
| 60 | HO2 | **full v2 (L1)** | M | 0.257 / 0.458 | **0.549** / 0.343 | 0.703 / 0.301 | 0.495 |

All full v2 trees and the diagnostic trees are in the log.

**The downtick rule (dist_now < 3):**

| d | half | M/A | flag share | catch | hit | full v2 hit at the same share | position hit at the same share |
|---|---|---|---|---|---|---|---|
| 30 | HO1 | M | 0.349 | 0.463 | 0.319 | 0.391 | 0.381 |
| 30 | HO2 | M | 0.364 | 0.507 | 0.338 | 0.402 | 0.398 |
| 60 | HO1 | M | 0.385 | 0.573 | 0.351 | 0.397 | 0.388 |
| 60 | HO2 | M | 0.416 | 0.599 | 0.339 | 0.386 | 0.389 |

The downtick rule catches 46–60% of reverters by flagging 35–42% of still-open episodes. Ranking by the models instead raises the hit rate at the same share by 5–7 points (full v2) or 4–6 points (position). The rule is a cruder cut of the same quantity. These hit-rate gaps are point estimates with no interval. Full v2 and position sit within a point of each other at the same share (at d = 60 HO2 position is higher, 0.389 vs 0.386), which is the null test seen from another angle.

**Paired flag share at 80% catch, day-clustered 95% (A minus B; negative = A needs fewer flags):**

| comparison | M/A | d = 30 HO1 | d = 30 HO2 | d = 60 HO1 | d = 60 HO2 |
|---|---|---|---|---|---|
| **full v2 − position (THE TEST)** | M | −0.0098 [−0.0340, +0.0066] | −0.0135 [−0.0391, +0.0072] | −0.0111 [−0.0427, +0.0112] | −0.0081 [−0.0257, +0.0112] |
| **full v2 − full v1 (refreshing)** | M | +0.0037 [−0.0140, +0.0206] | +0.0040 [−0.0093, +0.0204] | −0.0007 [−0.0203, +0.0141] | −0.0025 [−0.0150, +0.0114] |
| **position+ − position (dist_in_moves)** | M | **−0.0140** [−0.0197, −0.0012] | −0.0042 [−0.0129, +0.0019] | **−0.0145** [−0.0296, −0.0050] | −0.0047 [−0.0099, +0.0078] |
| full v2 L1 − position L1 (diag) | M | identical to THE TEST (the representative is L1) | | | |
| best v2 tree − best position tree (diag) | M | −0.0042 [−0.0269, +0.0122] | −0.0127 [−0.0398, +0.0048] | −0.0067 [−0.0291, +0.0127] | −0.0095 [−0.0341, +0.0078] |
| full v2 L1 − full v1 L1 (diag) | M | −0.0027 [−0.0115, +0.0115] | +0.0057 [−0.0058, +0.0187] | −0.0099 [−0.0188, +0.0100] | +0.0023 [−0.0055, +0.0107] |
| best v2 tree − best v1 tree (diag) | M | +0.0000 [−0.0168, +0.0148] | +0.0016 [−0.0116, +0.0156] | +0.0000 [−0.0264, +0.0068] | −0.0013 [−0.0147, +0.0111] |
| best position+ tree − best position tree (diag) | M | −0.0034 [−0.0123, +0.0084] | −0.0040 [−0.0121, +0.0108] | −0.0131 [−0.0232, +0.0029] | −0.0012 [−0.0147, +0.0100] |
| position − vol-only (dist_now alone) | M | −0.0326 [−0.0564, −0.0117] | −0.0385 [−0.0672, −0.0194] | −0.0780 [−0.1042, −0.0377] | −0.0861 [−0.1166, −0.0594] |

| reading rule | M/A | result |
|---|---|---|
| **FOUND SOMETHING** (full v2 − position, both halves, d = 30 or 60) | M | **NO** at either d. Diagnostics agree (clear in neither). |
| REGIME-DEPENDENT (the test, one half) | M | none |
| **full v2 − full v1** (does refreshing add?) | M | **NO**: clears in neither half at either d. Diagnostics agree. |
| **position+ − position** (does dist_in_moves add?) | M | **NO; regime-dependent: HO1 only, at both d = 30 and d = 60.** The same-learner tree diagnostic clears in neither half; L1 vs L1 is the gating row itself. |

## Chance bar, full v2's top 20%

| d | half | M/A | still open: real / chance | top 20%: real / chance, gap [95%] |
|---|---|---|---|---|
| 30 | HO1 | M | 0.2405 / 0.2911 | 0.4474 / 0.5065, **−0.0591** [−0.0881, −0.0264] |
| 30 | HO2 | M | 0.2423 / 0.2805 | 0.4697 / 0.5123, **−0.0426** [−0.0718, −0.0077] |
| 60 | HO1 | M | 0.2354 / 0.2803 | 0.4929 / 0.5295, **−0.0366** [−0.0579, −0.0134] |
| 60 | HO2 | M | 0.2352 / 0.2770 | 0.4951 / 0.5415, **−0.0464** [−0.0847, −0.0071] |

Still below chance in every cell.

## Importance (held out, full v2 L1; log-loss skill points lost)

| group | M/A | d = 30 held out [95%] | d = 60 held out [95%] | clears both halves |
|---|---|---|---|---|
| **COMBINED position at d** (dist_now + dist_in_moves + z_roll) | M | **+5.23** [+4.51, +5.99] | **+11.81** [+10.64, +12.84] | yes, both d |
| **COMBINED refreshed family** (_at_d + _chg) | M | **+5.59** [+4.70, +6.38] | **+3.10** [+2.43, +3.67] | yes, both d |
| refreshed _at_d alone | M | +5.33 [+4.61, +6.04] | +2.74 [+2.16, +3.28] | yes, both d |
| dist_in_moves alone | M | +1.35 [+1.00, +1.68] | +5.21 [+4.42, +5.91] | yes, both d |
| dist_now alone | M | +1.63 [+1.15, +2.05] | +1.44 [+0.94, +1.85] | yes, both d |
| path shape | M | +0.94 [+0.58, +1.30] | +1.36 [+0.97, +1.77] | yes, both d |
| path_vol | M | +0.59 [+0.44, +0.76] | +0.40 [+0.28, +0.52] | yes, both d |
| t0 frozen | M | +0.40 [+0.05, +0.77] | +0.84 [+0.43, +1.33] | HO2 only, both d |
| changes _chg alone | M | +0.15 [−0.05, +0.35] | +0.22 [+0.05, +0.37] | HO1 only at d = 60 |
| path momentum | M | +0.09 [+0.01, +0.18] | +0.12 [+0.004, +0.24] | HO1 only at d = 60 |
| z_roll_at_d alone | M | +0.01 [−0.03, +0.03] | +0.06 [+0.01, +0.12] | HO2 only at d = 30 |
| volume since t0 | M | +0.01 [−0.01, +0.02] | +0.03 [−0.01, +0.06] | HO1 only at d = 60 |

Per-half intervals are in the log. The model leans heavily on the refreshed family, but mostly as a substitute for the frozen t0 features (t0 frozen falls from +7.8 in DELAYED to +0.4 here at d = 30). *Reading, not tested:* the refreshed family stands in for the t0 values; which members carry it was not measured (no member-level importance). The substitution does not improve the ranking (full v2 − full v1 is null).

## What it says

- **Refreshing the detection features at the decision point adds nothing.** Full v2 ranks still-open episodes no better than full v1 (DELAYED's model) and no better than the position bar, at 30 or 60 minutes, in either half. The like-for-like comparisons agree.
- **The model uses the refreshed features, but they substitute for the frozen ones rather than add to them.** *Reading, not tested:* the refreshed family at d does the work the t0 values did; which members carry it was not measured.
- **dist_in_moves (distance over the volatility left) is the best single variable on train** (single-feature AUC 0.71–0.74 read the other way: the more typical moves still to go, the fewer reverters), but on top of the position bar it helps only in HO1 (−1.4 points at both d) and not in HO2. Regime-dependent, not a pass.
- **The downtick rule is a crude version of the same thing.** It catches 46–60% of reverters at a 35–42% flag share; ranking by the models gives a higher hit rate at the same share (point estimates, no interval), with full v2 and position within a point of each other.
- **No edge over chance.** The best-ranked fifth still reaches mu less often than random-sign paths from the same starting point.

Nothing in the registry or the live system was touched. Nothing committed.

---

# CLOSED DECISIONS — recorded so they are not re-raised, 2026-10-13

Tag: **DECISIONS**. The user's decisions. Do not re-open them without a new brief.

| decision | A |
|---|---|
| **"Positive in both halves" means the 95% interval clears zero** in each half. A point estimate above zero never counts. This was the reading used in WHY-CHECKS. | A, user decision |
| **WHY-IT-MOVED adoption runs under "helps somewhere, harms nowhere"** (the user's prompt 3), not the original rule. The WHY-CHECKS reading rule ("real only if positive in both HO1 and HO2 at 3+ horizons") is not the adoption rule. | A, user decision |
| **Chop versus drift: record it** as a small measurement, a sign-flip null on 5-minute and 30-minute steps. Done in section CHOP-DRIFT below: mostly chop; no drift away from mu. | A, user decision |
| **Tree leaf-size range: do not widen.** REACH-MU, REACH-MU-V2, DELAYED and DELAYED-V2 all hit a min_data_in_leaf grid edge somewhere, and no verdict depended on it. | A, user decision |
| Pruning rule going forward (recorded in DELAYED): drop a group unless some model's validation interval is wholly above zero. | A, user decision |

---

# CHOP-DRIFT — the sign-flip shortfall is mostly chop, not drift; the mean move is slightly TOWARD mu, 2026-10-13

Tag: **CHOP-DRIFT**. `chopdrift.py`, log `logs/chopdrift.log` (32s). The user's decision (DECISIONS): a sign-flip null on 5- and 30-minute steps. Rules fixed in the docstring before the run. Matched 53,757; the folded move toward mu from t0's close, minutes 0..600, mu and σ frozen at t0; missing minutes bridged forward. For block size B the path is read at minutes 0, B, ..., 600, so the real path and the null see the same grid. Day-clustered 95% intervals.

| check | M/A |
|---|---|
| real reach on the 1-minute grid vs the saved target | M, agreement **1.0000** |

| group | M/A | n | mean 10h move toward mu, σ [95%] | B = 1: real / chance / gap [95%] | B = 5: real / chance / gap [95%] | B = 30: real / chance / gap [95%] |
|---|---|---|---|---|---|---|
| ALL | M | 53,757 | **+0.125** [+0.023, +0.222] | 0.231 / 0.298 / **−0.067** [−0.075, −0.059] | 0.217 / 0.262 / −0.044 [−0.052, −0.037] | 0.191 / 0.216 / **−0.026** [−0.034, −0.019] |
| train | M | 22,645 | −0.018 [−0.127, +0.107] | 0.224 / 0.307 / −0.083 [−0.093, −0.072] | 0.210 / 0.265 / −0.055 [−0.064, −0.045] | 0.184 / 0.217 / −0.033 [−0.042, −0.023] |
| val | M | 13,048 | +0.084 [−0.073, +0.234] | 0.226 / 0.297 / −0.071 [−0.085, −0.057] | 0.213 / 0.261 / −0.048 [−0.062, −0.034] | 0.185 / 0.213 / −0.029 [−0.042, −0.015] |
| HO1 | M | 8,200 | +0.147 [−0.164, +0.448] | 0.243 / 0.296 / −0.053 [−0.072, −0.027] | 0.228 / 0.263 / −0.035 [−0.055, −0.012] | 0.203 / 0.225 / −0.021 [−0.044, +0.003] |
| HO2 | M | 9,864 | **+0.492** [+0.233, +0.743] | 0.245 / 0.282 / −0.037 [−0.062, −0.016] | 0.231 / 0.252 / −0.021 [−0.044, −0.001] | 0.203 / 0.211 / −0.008 [−0.035, +0.013] |

| group | M/A | VR_1 [95%] | VR_5 [95%] | VR_30 [95%] | gap_30 − gap_1, paired [95%] |
|---|---|---|---|---|---|
| ALL | M | **0.597** [0.440, 0.765] | 0.588 [0.373, 0.874] | 0.805 [0.647, 0.940] | **+0.042** [+0.039, +0.044] |
| train | M | 0.480 [0.328, 0.749] | 0.427 [0.246, 0.863] | 0.704 [0.525, 0.961] | +0.050 [+0.046, +0.054] |
| val | M | 0.731 [0.682, 0.775] | 0.814 [0.761, 0.862] | 0.899 [0.832, 0.961] | +0.042 [+0.038, +0.047] |
| HO1 | M | 0.742 [0.548, 0.946] | 0.943 [0.790, 1.084] | 0.972 [0.822, 1.100] | +0.031 [+0.026, +0.037] |
| HO2 | M | 0.784 [0.660, 0.905] | 0.845 [0.717, 0.976] | 0.886 [0.785, 0.979] | +0.029 [+0.022, +0.036] |

VR_B = mean(final²) / mean(sum of squared B-minute steps): 1 for independent steps, below 1 when steps cancel. *Reading, not tested:* the intervals are wide because a few episodes with very large moves dominate both sums (with tails this heavy the fourth moment barely exists).

**Why VR_1 is the clean leg.** The gap is a difference of two probabilities that both fall as monitoring coarsens, so it can shrink partly from level compression alone. Drift can only raise final², so it cannot push VR below 1. Support that it is not just compression: the ratio real / chance moves toward 1 as well, from 0.775 (B = 1) to 0.831 (B = 5) to 0.882 (B = 30), on all rows (M).

| reading rule (all 53,757) | M/A | result |
|---|---|---|
| DRIFT AWAY (mean final move toward mu wholly < 0) | M | **NO** |
| DRIFT TOWARD (wholly > 0) | M | **YES**, +0.125σ; carried by HO2 (+0.49σ); train −0.02σ, not significant |
| CHOP (VR_1 wholly < 1 AND gap_30 − gap_1 wholly > 0) | M | **YES**: VR_1 0.60 (upper 0.77); the gap shrinks by 0.042 |
| shortfall surviving 30-minute steps (gap_30 wholly < 0) | M | **YES** on all rows (−0.026); not significant in HO1 or HO2 alone |

## What it says

- **The sign-flip shortfall is mostly chop, not drift.** Real spreads cover less net distance than their own steps would with random signs: the variance ratio at 1-minute steps is 0.60. Summing into 30-minute steps absorbs most of that cancellation, and the shortfall falls from −6.7 to −2.6 points.
- **There is no drift away from mu.** The average 10-hour move is slightly toward mu (+0.13σ), all of it from HO2 (+0.49σ); train shows none. The held-out block is a known favourable window (STATE s2), so DRIFT TOWARD on all rows describes that window, not a stable property. This replaces the old "drifts away from mu" reading, which the WHY-IT-MOVED correction had already withdrawn. The train figures Code Checker cited there as "Reading, not tested" (mean −0.02σ, VR_1 0.48) are now measured here.
- **A small shortfall survives 30-minute steps** (−2.6 points on all rows, clearing; not clearing in either held-out half alone). Some cancellation runs longer than 30 minutes, or there is a small effect the test cannot name.
- **What it means for the earlier results:** the "reaches mu less often than chance" and "below chance" statements in REACH-MU, DELAYED and DELAYED-V2 were measured against the 1-minute null and are **overstated**. That null overstates how far a random walk with these steps travels. Against a 30-minute null the shortfall is about 40% of the size (−0.026 vs −0.067). **The verdicts do not change, but not because the chance bar was only a reading tool:** it entered the STRONG rule (beyond-chance gap wholly > 0). STRONG also required flag share at 80% catch below 0.5, and that failed on its own in every cell (REACH-MU about 0.64; DELAYED 0.55–0.57 at 60 minutes).

Nothing in the registry or the live system was touched. Nothing committed.

---

# L1-WOBBLE — logistic L1 fits before 2026-10-13 were not exactly repeatable; no verdict affected

Tag: **L1-WOBBLE**. Found while rerunning DELAYED-V3. Fix approved by the user.

| finding | M/A |
|---|---|
| liblinear L1 with random_state unset shuffles randomly; max coefficient difference across unseeded refits (synthetic, 20,000 × 4) | M, 2.5e-05; seeded: 0.0 |
| position L1 at d = 30 refitted: DELAYED-V2 logged 0.48428, the v3 refit printed 0.48429 | M |
| DELAYED chose C 1.0 and DELAYED-V2 chose C 3.0 for the same position set at d = 30: a near-tie flip | M |
| smallest val-log-loss margin of any representative choice involving an L1, across REACH-MU, REACH-MU-V2, DELAYED and DELAYED-V2 (checked by Code Checker; REACH-MU's L1 vs best tree: 1.05e-3, 0.50161 vs 0.50266) | M, ≥ 2.2e-4, about twenty times the wobble; no choice could have flipped |

**Applies to:** every logistic L1 number in REACH-MU, REACH-MU-V2, DELAYED and DELAYED-V2. They carry a run-to-run wobble of about 1e-5 in val log loss and in the fitted scores. Every verdict rests on intervals hundreds of times wider, so none changes. Trees (LightGBM, deterministic) are unaffected.

**Fix from 2026-10-13:** `delayed.fit_l1` sets random_state=0. DELAYED-V3's refit gate checks the 15 deterministic trees exactly (5e-6) and the L1 fits within 1e-4.

---

# HL-BUILD1 — OKX retired; Hyperliquid bars built; STOPPED at the B2 missing-minutes gate

Tag: **HL-BUILD1**. Brief: docs/prompts/HL_BUILD1_BARS_AND_DISLOCATIONS.md (from the HyperLiquid Start planning session; user approved the full brief 2026-10-14). Logs in research/hyperliquid/logs/build1_*.log. Code Checker (Code Checker 2) passed every step listed.

**Part A: OKX retired.** (build1_a1_vm.log, build1_a2_files.log)

| finding | M/A |
|---|---|
| VM snapshot at 2026-10-14T18:13Z: equity 74.72, 10/10 positions open (9 up, 1 down), unrealized +6.51; positions left frozen, no synthetic closes | M |
| VM crontab: 3 lines removed (vm_housekeeping, vm_scan_cycle, collect_oi), backup ~/crontab.bak.20261014; `docker compose -f docker-compose.trading.yml down` removed pairs-stop-monitor and pairs-dashboard; instance left RUNNING | M |
| last scan cycle 18:05:50Z; last OI poll 18:20Z | M |
| final pull, VM static: ledger rows 2,043 local = 2,043 VM (no change between pulls); scan_history 32 = 32; OI day files 7 = 7 | M |
| moved to attic/: 7 OKX scripts and 3 adapters (git mv), user_data/data/okx (2.3 GB) to attic/okx_data/, 24 research/datasets entries (297 MB) to attic/okx_datasets/; both gitignored | M |

**Part B: Hyperliquid.**

| finding | M/A |
|---|---|
| asset_ctxs files 20250101..20261013: 650 (20260708 missing entirely), 6.4 GB lz4 (build1_raw_coverage.log) | M |
| B0 timestamp: best lag -1 min on all 5 coins (BTC 0.9982, ETH 0.9962, SOL 0.9897, HYPE 0.9955, DOGE 0.9357; margin over next lag ≥ 0.856; n 1,054 each), so row stamped T = close of the 1m bar labelled T-1m. PASS (build1_b0_timestamp.log) | M |
| B0 gap-fill: no full archive day lies inside the candle window, so 20261012 + 20261013 were used (1,056 stamps) | A |
| B2 gap-fill: 39,341 off-minute rows on 192 stamps dropped; each is its floor minute's snapshot taken 1-59 s late, so labelling it on the minute would be look-ahead (build1_offminute.log) | M |
| coins: 234 in coins.csv; 12 never have a valid mid (no files); 222 with bars; 56 delisted (44 with last valid mid before 2026-10-13, plus the 12), 178 live; 156 listed from 2025-01-01, 66 later | M |
| delisted flag corrected from 0 to 56 after run 3: the archive keeps delisted coins as empty-mid rows to the end (build1_corrections.log) | M |
| archive minute grid: 907,268 of 936,403 minutes present; 29,135 archive-wide missing | M |
| 30m close == 1m close at date+29, asserted on all 5,543,390 bars of 222 coins | M |
| filled (runs ≤ 5) 33,997 minutes; NaN 5,144,235 of 166,298,904 listed minutes; 6,354 long runs, **all archive-wide, 0 coin-specific** | M |
| missing share by month (BTC as the archive-wide profile): ≤ 0.001 for 2025-01..2026-04 and 2026-06; 2026-05 0.023, 07 0.032, 08 0.064, 09 0.284, 10 0.636 (October measured over the 17,683 in-window minutes) | M |
| **GATE: 178 of 222 coins (80.2%) have > 1% of listed minutes filled or NaN; threshold 5% → STOP.** With archive-wide minutes removed (receipt only), 0 of 222 | M |
| on disk, not uploaded: futures 1.79 GB, ctx 6.94 GB; raw cache kept in ~/.cache/hl_asset_ctxs | M |
| AWS cost: about $0.60 (6.4 GB requester-pays transfer); Cost Explorer showed $0 on 2026-10-14 because it lags | A |

**Not done, per the STOP:** B3 candle check, B4 dislocation set, the data_loader and envelope swap, the normalized-store rebuild, the S3 copy, deleting the raw cache.

---

# HL-BUILD2 — Hyperliquid bars and flow from the trade archive; the adaptive-trigger dislocation set

Tag: **HL-BUILD2**. Brief: docs/prompts/HL_BUILD2_TRADES_TO_BARS_AND_FLOW.md (HyperLiquid Start; user approved 2026-10-14), plus decisions relayed by the planner on 2026-10-15: the adaptive trigger, rule (iii) + (i) for archive gaps, old-format holes (a), and the execution-order tie-break. Logs in research/hyperliquid/logs/build2_*.log and research/dislocation_model/logs/mkdisloc_hl_adaptive.log. Code Checker (Code Checker 2) passed every step. **Results in this section are on Hyperliquid data, window 2025-05-25 14:32 to 2026-10-13.**

**Part C: housekeeping** (build2_c1_vm.log, build2_c2_launchd.log, build2_c3_cleanup.log)

| finding | M/A |
|---|---|
| GCP VM `pairs-trading` and its 20 GB disk deleted 2026-10-14T19:20:56Z; instances, disks and addresses lists all empty | M |
| VM tree archived first: attic/vm_final/vm_final_20261014.tar.gz, 307,771,513 B, sha256 781b1004…578c65a equal on both sides; 22,273 files / 555,756,735 B equal (excluding 73 macOS `._*` files) | M |
| Artifact Registry repo `pairs-trading` (231 MB) left in place, as the brief says | M |
| launchd `com.pairtrading.update-data` booted out (exit 0), plist moved to attic/launchd/; `com.pairtrading.scanner` not loaded, left | M |
| build-1 mid-price bars (444 files, 1.79 GB) and the raw asset_ctxs cache (6.4 GB) deleted after the 222 ctx files were checked | M |

**Part D: bars and flow from trades**

| finding | M/A |
|---|---|
| archive: old format 64 days / 1,507 hour files / 31.8 GB lz4; by-block 445 days / 10,667 files / 310.1 GB; window total 341.0 GB (build2_d_archive_listing.log) | M |
| window starts at the archive's first fill, 2025-05-25 14:32 (first fill 14:32:53.109). The user's earlier 14:00 start was moved by the planner's (a), applying "archive gaps are missing" | M |
| folder hour is not fill hour: spill-over up to 217 ms early, 0 late (pilot); each day reads its own 24 files plus the next day's hour 0 | M |
| exactly 1 taker per tid on every pilot day; dedupe on (tid, wallet) removed 0 (the 2025-07-27 "overlap" hour shares no fill) | M |
| universe: perps only; dropped '@' and '/' (spot), '#' (outcome), ':' (HIP-3), as the planner confirmed under the existing perps-only decision | A |
| tie-break for same-ms fills: EXECUTION ORDER (file → line → event in block). The brief's tid tie-break gave a 91% median close match against Hyperliquid's candles with 100% volume match (build2_d2_candles.log). By the candle's trade count: n=1 99.99%, n=2-5 90.5%, n>5 84.0% (build2_d2_nsplit.log). On 2026-10-13, tid matches 6 of 178 coins ≥ 99% against 178 of 178 for execution order (build2_d2_order_diag.log). Corrected as a brief bug (planner) | M |
| stage 1 (final): 507 days, all exit 0; 3 × r7g.4xlarge by date range, 11-14 min per part (part1 spot was interrupted and rerun on-demand); merged 507 × 3 files (build2_d2_run.log) | M |
| MISSING TIME, 114 of 729,208 minutes = 0.0156% (gate 0.1%) → PASS: 10 block gaps (54 blocks), 1 duplicate block (706113001, 2025-08-23 08:48:17 → 08:57:37, 10 min), 3 old-format file holes (the 14:32 window-start minute; 2025-06-08 09:44 → 10:27, 44 min; 2025-07-19 09:53 → 10:16, 24 min), the format switch (2025-07-27 08:45:48.7 → 08:49:59.4, 5 min) | M |
| GAP-FILL: the minutes between a duplicate block's two copies are marked missing | A |
| report only: 46 chain halts (consecutive blocks > 60 s apart; mostly ~1m10s on weekend mornings), kept as real quiet minutes; 53 market-wide empty old-format minutes remain after the file-edge rule, so there are holes inside old files that cannot be seen | M |
| CLOSES, rule (iii) (user, 2026-10-15): a close is NaN only if a hole lies between its last trade and the bar end. GAP-FILL: done at minute resolution, so a hole sharing the last trade's minute also invalidates the close | A |
| 30m NaN closes: 929 coin-bars under rule (iii), against 2,783 bars touching a hole; 32 distinct timestamps; 5 seams with ≥ 50% of live coins NaN (2025-06-08 09:30 and 10:00, 2025-07-19 09:30, 2025-07-27 11:30, 2025-09-27 09:00) | M |
| stage 2: 206 coins, 4,386,491 30m bars, every bar asserted (close == 1m close at H+29, open == 1m open at H, high/low/volume/notional == the 1m resample). 3:56 wall with 16 workers; output identical to the serial run (4 pilot days, sha256) | M |
| flow table: research/hyperliquid/flow/{COIN}.parquet, 206 files, 4,160,463,543 B on pt-research = S3 (build2_d2_rerun_pull_and_d2.log). Columns: n_trades, taker_buy_usd, taker_sell_usd, n_taker_wallets, open_taker_usd, close_taker_usd, twap_taker_usd (NaN before 2025-07-27 08:00), top3_taker_share, liq_forced_long_usd, liq_forced_short_usd, backstop_liq_usd, adl_usd; NaN on hole minutes. Unaffected by the tie-break change apart from being regenerated | M |
| D2 against Hyperliquid's candles (178 listed coins, ~3,460 min each): close match p0 0.9779, p50 0.9997, volume 100%; 177 of 178 ≥ 99% → PASS. SOPH 0.978 overall but 0.998 on traded minutes: a no-trade-minute definitional edge | M |
| coins: 206 with trades against build 1's 222; the 16 dropped were all delisted before 2025-05-25 (build2_coin_diff.log) | M |

**Part E: dislocation set, adaptive trigger** (mkdisloc_hl_adaptive.log)

| finding | M/A |
|---|---|
| trigger (user, 2026-10-15): fresh crossing of |z| above the 99th percentile of the pair's own |z| over the previous 96 bars; no absolute floor; everything else unchanged | A |
| panel 24,305 bars × 206 tickers (2025-05-25 15:00 → 2026-10-13 23:00; drop_forming_bars removed the 23:30 bar, covered by only 149 coins because lives end at each coin's last trade); 20,706 pairs; shortest usable segment 356 bars | M |
| 60,004 dislocations (the last pair overshoots 60,000), 3,004 distinct pairs, 473 days, 49 pairs too short; invariant max \|W[:,-1] − z\| = max \|Y[:,0] − z\| = 0; nan_windows asserted 0 | M |
| 70/30 day split at 2026-05-25: fit 41,941, held-out 18,063 | M |
| segments: 2,438 pairs split by NaN closes; 12,103 segments used, 407 too short; warm-up lost per split pair median 1,340 bars (~28 days), max 2,607; 0 pairs fully lost | M |
| seams: dislocations in the 14 days after a seam fall sharply after the two old-format seams (06-08: 2,330 → 615; 07-19: 1,964 → 76, as the 07-27 seam falls inside the warm-up), and hold roughly level after 07-27 (751 → 862) and 09-27 (1,412 → 1,164). The dips are option (i)'s warm-up; nothing piles up at the seams | M |
| threshold_at_entry p5/25/50/75/95: 1.260 / 1.744 / 2.118 / 2.539 / 3.259; \|z_at_entry\| 1.481 / 2.021 / 2.468 / 3.011 / 4.097; \|z\| < 2: 23.9%, 2-3: 50.7%, ≥ 3: 25.4% | M |
| true triggers per pair: median 386; per pair-month median 25.0 (mean 24.5, p95 35). The adaptive rule fires about daily per pair | M |
| stale: either leg ≥ 30 min since its last trade at the trigger bar: 0.79% (474) | M |
| beta_stab p5/50/95: 0.198 / 0.845 / 9.726; NaN for 3,375 (5.6%): triggers whose fit window starts before the segment's first finite beta | M |
| coins used 204 (BTC and ETH factor-only), 31 delisted coins included; long 50.8%, short 49.2% | M |
| per month: 2025-06 4,148 … 2026-10 2,841 (17 months, ~2,800-4,150 each) | M |

**Cost:** AWS ≈ $4-5 to date: EC2 ≈ $1.6, S3 transfer to GCP ≈ $2.5 (ctx and two bar/flow pulls), requester-pays requests a few cents; bucket 88 GB ≈ $2.2/month. Cost Explorer showed no data on 2026-10-15 because it lags. GCP: trial credits, ≈ $0.36/h while pt-research runs plus ≈ $10/month disk | A |

**Superseded but kept for provenance:** s3://…/build2/d1/ (tid tie-break bars, plain and rule-(iii) asm) and build2/code_d1_tid/. Deleting them saves ~45 GB.

---

# HL-FLOW1 — do flow features beat position? H1 / H2 / H3 and the market block

Tag: **HL-FLOW1**. Brief: docs/prompts/HL_BUILD3_FLOW_FEATURES_H1_H2_H3.md (HyperLiquid Start; user-approved 2026-10-15; I also confirmed the commit and the spend with the user directly). Logs in research/dislocation_model/logs/hl3_*.log and research/hyperliquid/logs/build3_*.log. Code Checker (Code Checker 2) passed every part. Verdict: the flow features add nothing to position on held-out data (0 of 210 cells), and the reference itself shows no beyond-chance edge. **Window and data: HL-BUILD2's, 2025-05-25 14:32 to 2026-10-13.**

**Part 0: commit and the side × dir flow columns**

| finding | M/A |
|---|---|
| build 2 committed locally on branch feat/hyperliquid-build2, commit 101624b, 86 files, not pushed. Left out on purpose (older or mixed work): CLAUDE.md, harness/envfeat/paths, envelope.py and the other untracked research files, the planner's docs, open_positions.json, the scripts/download_1m.sh rename. NUMBERS.md staged as HEAD + the three build 1/2 pieces only | A |
| stage 1 rerun with open_buy_usd, open_sell_usd, close_buy_usd, close_sell_usd: 507 days, all exit 0, on 3 × r7g.4xlarge **on-demand** (InstanceLifecycle None, checked); wall 13:34 / 13:10 / 11:07 min; stage 2 4:04 min; `check` empty after each. The side × dir sum identities are asserted on every row inside stage 1 | M |
| stage 2 gate unchanged: 114 of 729,208 missing minutes (0.0156%), 929 NaN 30m coin-bars (2,783 touching a hole), 32 timestamps, 206 coins, 4,386,491 bars asserted | M |
| comparison against the build 2 files (build3_part0_swap.log): 206 flow files / 131,600,580 rows, every old column bit-identical (0 differences); the new columns satisfy the identities on every non-NaN row, max abs error 2.98e-08 USD; 412 bar files equal. Flow table 6,071,182,484 B (was 4,160,463,543), equal to S3 | M |

**Part 1: split, target, chance bar, reference** (hl3_split.log, hl3_paths.log, hl3_reference.log)

| finding | M/A |
|---|---|
| split from the meta's day column only: CUT 2026-05-25 (fit 41,941 / held out 18,063, 142 days); HO1 = held-out days up to 2026-08-14 (9,057 rows, 82 days), HO2 from 2026-08-15 (9,006, 60 days) | M |
| population: 1-minute window exists for 60,004 of 60,004; finite on all 601 minutes 59,759; 245 (0.41%) lost to archive holes. Train 33,180, val 8,516 (validation cut 2026-03-20 on the matched population; 2026-03-19 on all rows), held out 18,063 | M |
| reach (depth ≥ \|z\| on 1-minute closes, mu frozen, no stop, 10h) = 0.3294 (19,685 of 59,759), asserted equal to the 10h MFE (max diff 0); mean chance probability (50 sign-flip seeds) 0.4464. The 30-minute-grid reach 0.2686 (3,633 episodes reach on 1-minute closes but not on the grid, none the other way) | M |
| reach rate against chance: train 0.3323 / 0.4709; val 0.3383 / 0.4400; HO1 0.3203 / 0.4197; HO2 0.3195 / 0.3892; \|z\| < 2: 0.4358 / 0.5449; 2-3: 0.3188 / 0.4448; ≥ 3: 0.2504 / 0.3569. Reach is below the sign-flip chance probability everywhere, consistent with the 1-minute chop seen on OKX (CHOP-DRIFT); not a below-chance signal | M |
| liquidation headroom at 20x: median 8.47 entry sigma; reverters hitting liquidation before mu 104 of 19,685 | M |
| reference (logistic on log vol_48, log vol_48_1m, log sigma, \|z\|): coefficients 0.457 / 0.183 / −0.030 / −0.453; val log loss 0.59723 (base rate 0.63999). Held out HO1 / HO2: AUC 0.6897 / 0.6886; flag share at 80% catch 0.629 / 0.630 (random 0.80); top-20% hit rate 0.536 / 0.531; beyond-chance gap at 80% catch −0.0968 [−0.1156, −0.0780] / −0.0658 [−0.0923, −0.0365] | M |
| **GATE: the reference's beyond-chance gap wholly above zero in both halves: NO.** The reference finds no beyond-chance edge, as on OKX. vol_48_1m checks: last minute read entry+29; reproduction 0.062 of budget; vol_48 from the 1-minute marks max diff 4.49e-08 | M |

**Part 2: the feature matrix** (hl3_flowfeat_build.log, hl3_flowfeat_validate.log)

| finding | M/A |
|---|---|
| 27 model inputs: H1 6, H2 6, H3 4, H3-TWAP 2, MARKET 9; context columns lone_mover (0.726 of rows), driver_is_A (0.483), flag_gap, hole60; net-weight NaN 0. flowfeat.npz (60,004 × 27) joined to disloc_meta by row position; flowfeat_legs.npz keeps the leg values and the un-normalised wallets_per_musd | M |
| NaN share: H1 and H2 0.31% (30m) / 0.07% (60m), open_close_ratio 0.98% / 0.44%; H3 0.31-0.34% / 0.07-0.08%; TWAP 11.90% / 11.68% (finite on 52,863 rows; NaN before 2025-07-27 08:00); MARKET 0.00%, liq_usd 0.04% / 0.07%, liq_7d_ratio 4.92% | M |
| flag_gap = 474 rows (stale legs). The span of no dislocation touches a seam bar (0), because a dislocation's fit + outcome span must be finite, so it cannot contain a bar where ≥ 99% of coins are NaN. 40 rows have a hole minute in [C−60, C) | M |
| validator: 500 random rows × 27 features = 13,500 comparisons from independent direct sums on arrays truncated at each row's cutoff; 0 mismatches, max abs diff 4.71e-04 (relative tolerance on large ratio values) → PASS | M |
| **Normalisation, a decision (planner, 2026-10-15):** dollar-scaled quantities (wallets_per_musd, the market liquidation total) are divided by their trailing 7-day median; ratios (the shares) are not. **Gap-fills:** flag_gap's seam clause uses the bar labels [T−335, T+20]; market_liq_7d_ratio is the per-valid-minute form of the 7d/28d ratio; the builder reads one coin at a time, not event windows only (the 7-day normalisers need history) | A |
| **Proxy caveat:** h3 top3 (notional-weighted mean of per-minute top-3 shares) and wallets_per_musd (per-minute distinct wallets summed over the window) are PROXIES, not window-level concentration | A |
| the backstop and ADL shares are almost always zero: nonzero rows train 116 / 59 (of 33,180), val 2 / 0, HO1 1 / 0, HO2 8 / 3 (hl3_nonzero.log). The forced share is nonzero on 15.6% of train, 12.7% of val, 13.8% of HO1 and 23.1% of HO2 rows. So H1's backstop and ADL features cannot be tested on held-out data | M |

**Part 3: the tests** (hl3_tests.log)

| finding | M/A |
|---|---|
| design fixed before any fit: 7 scored sets × 5 models × 2 halves × 3 measures = 210 cells; expected by chance at 95% two-sided 10.5 (5.3 in the good direction) | A |
| pruning on validation (ALL set, L1 and depth-2 tree): H1 drop, H2 keep (depth-2 interval [+0.0336, +0.1289]), H3 drop, MARKET keep (L1 interval [+0.0402, +0.2643]); KEPT = reference + H2 + MARKET | M |
| the KEPT set (reference + H2 + MARKET) has a WORSE validation log loss than the reference's best model (0.59486 against 0.59401): the pruning rule keeps a group when any one model's permutation interval is wholly above zero (as the user wrote it), so a kept group need not improve the fit. Report only | M |
| validation log loss of each set's best model: reference 0.59401 (d2); H1 0.59424; H2 0.59377; H3 0.59327; MARKET 0.59539; ALL 0.59462; KEPT 0.59486; H3-TWAP 0.59472 (reference on the same rows 0.59474) | M |
| **Result: 0 of 210 cells wholly on the good side, 0 on the bad side** (chance would give about 5 each). No set's representative model clears flag share at 80% catch in either half; reading rules give "no help" for H1, H2, H3, MARKET, ALL, H3-TWAP and KEPT. Differences against the reference are within ±0.006 (flag share), ±0.012 (top-20% hit rate), ±0.004 (gap) | M |
| same-learner diagnostics (L1 − L1; best tree − reference best tree): no set clears both halves; no disagreement with the gating test | M |
| permutation null (20 seeds, flow block row-permuted): the observed flag-share difference is below the null's minimum in 2 of 12 representative-half cells (H2 d4 HO1: −0.0032 vs −0.0031; ALL d3 HO2: −0.0020 vs −0.0007), each in one half only; 1 in 21 per cell is expected (about 0.6 of 12) | M |
| direction check (held-out correlation of each feature with the reference's residual): forced share + in HO1 only (+0.0192 [+0.0033, +0.0370], HO2 −0.0055); open push, open/close ratio − in HO1 only (e.g. ratio_60 −0.0278 [−0.0497, −0.0072]); TWAP share_30 + in HO2 only (+0.0257 [+0.0049, +0.0496]); H3 top3 and wallets, and all MARKET features: intervals include zero. Flagged "WRONG DIRECTION" in one half: backstop share HO2 (−0.0150, 8 nonzero rows) and ADL share HO2 (−0.0138, 3 nonzero rows); both rest on a handful of rows (the HO1 "ok" for backstop share rests on 1 nonzero row) | M |

**Part 4: the 10 October 2025 cascade** (hl3_crash.log; descriptive, fit period)

| finding | M/A |
|---|---|
| dislocations with trigger time in 2025-10-10 20:00 – 2025-10-11 02:00: n 194, reach 0.5103 against chance 0.6478 (gap −0.1375). By forced-share tercile (low / mid / high): reach 0.339 / 0.563 / 0.631, chance 0.568 / 0.705 / 0.671, gap −0.229 / −0.143 / −0.041. The 3 hours before: n 32, reach 0.3125, chance 0.8912 | M |
| pre-registered row: BTC fell > 5% in 30 minutes at only 9 minutes (the 2025-10-10 21:15-21:25 cluster, BTC low −10.1%, and one minute on 2026-02-06). Episodes within 3 hours after a shock: n 140, reach 0.6071, chance 0.5419, gap +0.0653; the rest n 59,619, gap −0.1175; difference of gaps +0.1827, day-clustered 95% [+0.0221, +0.2410] with only 266 of 300 resamples valid. **The interval is not meaningful: the 140 regime episodes fall on 3 calendar days (2025-10-10, 2025-10-11, 2026-02-06).** Descriptive, fit period, not a finding; one event drives this | M |
| hole check: 0 archive hole minutes in 2025-10-10 17:00 – 2025-10-11 03:00; the nearest seam is 13 days away | M |

**Cost** (estimates; Cost Explorer lags): AWS ≈ $2-3 for build 3: EC2 on-demand ≈ $1.0, transfer of the flow table and bars to Google Cloud ≈ $1.2-1.5; S3 +20 GB ≈ $0.5/month. GCP: trial credits | A

# HL-EVENT1 — coin-level event study: does flow precede triggers, does it predict reach, what happens after

Logs: hl4_coinevents.log, hl4_eventflow.log, hl4_evvalid.log, hl4_eventstudy.log (+hl4_profile.png), hl4_impact.log, hl4_tests.log, hl4_after.log (+hl4_after.png). Tags: M = measured in the log, A = assumed / stated rule.

**Part A: events and controls** (hl4_coinevents.log, hl4_eventflow.log, hl4_eventstudy.log)

| finding | M/A |
|---|---|
| 74,607 triggers over 204 coins, no cap (74,326 with a 10h outcome window; segments 924; per coin min 29 / median 405 / max 483). Long 59.3%, short 40.7%. \|z\| < 2 23.8%, 2-3 52.6%, ≥ 3 23.6% | M |
| target population (1-minute window finite): 73,967; lost to holes 359 (0.48%). reach 0.3223, mean chance 0.4372, gap −0.1150. fit gap −0.1355, HO1 −0.0681, HO2 −0.0642. 1-minute path reproduces the 30m z, max abs error 3.4e-13 | M |
| controls set 1 (matched, far from triggers): 370,125 links, 4.96 per event, 305 events (0.41%) with none. Set 2 (near-miss): 152,784 links, 2.05 per event, **22,927 events (30.73%) with none** — set 2 is thin | M |
| 103 events have an unknown volatility decile; 1,169 (1.57%) have a non-finite C24 flow window; 230,282 of 264,699 near-miss candidates were removed by the ±24h exclusion | M |
| validator (evvalid.py, 500 events + 500 links, arrays truncated at the cutoff): 60,000 comparisons, 0 mismatches → PASS | M |
| 160 cells (8 series × 5 windows × 2 sets × 2 held-out halves); 108 intervals exclude zero (chance 8.0); findings (same sign, both halves): 31 of 40 (chance 0.05 expected by chance under independence) | M |
| Q1, set 1, both halves: imbalance elevated before triggers in P1, P2, C6, C24 (e.g. P1 HO1 +0.0589 [+0.0469,+0.0713], HO2 +0.0752 [+0.0566,+0.0903]); opening push elevated in P1, P2, C6, C24; forced share elevated in P1 and C6 (P1 +0.0013/+0.0016 of taker notional); volume elevated in P1 only (+1.68/+2.74 × its trailing median) and **below** normal in P3 and C24 (opposite to the stated direction); top3 lower in P1; wallets lower in P1, P2, C6 and higher in P3; twap lower in P3; close: one half only | M |
| set 2 agrees in sign on imbalance (all four windows) and opening push (P1, C6, C24) | M |
| **Wording:** flow in the trigger's direction (imbalance, opening push) is elevated before triggers against both control sets. Signed imbalance co-moves with price by construction, so this shows the move was taker-driven; it does not separate flow from the price move that defines the trigger | A |
| **Caveat:** wallets and volume are heavy-tailed ratios; their intervals are wide and not stable (wallets P1 HO2 −1.75 [−4.16,−0.35]; wallets P2 fit +2.09 [+0.003,+6.42] against HO1/HO2 about −0.05). Read the sign, not the size | M |

**Part B: the impact model and the tests** (hl4_impact.log, hl4_tests.log)

| finding | M/A |
|---|---|
| impact model, fit period only, 2,994,639 bars, 200 coins, coin fixed effects: imbalance +0.2138 (se 0.0014), signed forced +0.3443 (se 0.0309); within-coin R² 0.0079 (held-out display 0.0128). At triggers, explained_share median 0.011 (p10 −0.105, p90 0.127), unexplained_move median +1.479σ | M |
| reference logistic at coin level: gap at 80% catch HO1 −0.0663 [−0.0937,−0.0404], HO2 −0.0614 [−0.0928,−0.0343]; gate NO (reach does not beat chance) | M |
| pruning kept VOLUME, IMPACT, MARKET. Validation log loss: ALL d1 0.57135, KEPT d1 0.57101, reference d1 0.57621 | M |
| design fixed before any fit: 270 cells, 13.5 expected by chance (6.8 each side). **Result: 40 good-side, 1 bad-side** (the bad cell: MARKET L1 HO2 top20 −0.0186). Good-side cells are almost all flag share at 80% catch; top-20% hit rate and beyond-chance gap are mostly inside zero | M |
| ALL and KEPT clear flag80 in both halves for every tree depth (e.g. ALL d1 HO1 −0.0190 [−0.0259,−0.0056], HO2 −0.0218 [−0.0383,−0.0081]; KEPT d2 −0.0181/−0.0300) and gap80 in both halves for ALL d3, ALL d4, KEPT d3 (e.g. KEPT d3 +0.0070 [+0.0002,+0.0140] / +0.0093 [+0.0015,+0.0182]). The gap gain is +0.007 to +0.012 on a reference gap of −0.066 / −0.061 | M |
| reading rules: ALL HELP and KEPT HELP, but not equally robust. **ALL: HELP, robust to the same-learner check** (representative d1 clears flag80 against the logistic reference, −0.0190 / −0.0218, and against d1 without flow, −0.0131 / −0.0127, and sits below the permutation null's minimum in both halves). **KEPT: HELP against the logistic only** (its d1 does not clear against d1 without flow; one of the three disagreements, for the user). Size: ALL needs about 2 percentage points fewer flags to catch 80% of reverters (flag share about 0.6); the beyond-chance gap improves +0.007 to +0.012 but stays negative, so flow helps rank reverters and creates no edge over chance; MARKET, FORCED, CONCENTRATION, IMPACT regime-dependent (one half); OPENCLOSE, VOLUME, CONC-TWAP no help | M |
| same-learner diagnostics: only ALL d1 − d1 clears both halves (HO1 −0.0131 [−0.0203,−0.0015], HO2 −0.0127 [−0.0286,−0.0017]). Three disagreements with the gating test: ALL L1, KEPT L1, KEPT d1 clear against the logistic reference but not against the same learner without flow — part of the gain is the model class | M |
| permutation null (20 seeds): observed flag80 gain below the null's minimum in both halves for ALL d1 (−0.0190 vs −0.0075, −0.0218 vs −0.0088) and KEPT d1 (−0.0123 vs −0.0076, −0.0222 vs −0.0084) and MARKET d1; one half for FORCED, CONCENTRATION, VOLUME, IMPACT | M |
| direction check: no expected-sign feature has a wholly wrong-sign interval in either half ("WRONG DIRECTION: none"). Forced +, open −, close +, unexplained_move + (HO1 +0.0526 [+0.0241,+0.0794], HO2 +0.0303 [−0.0021,+0.0608]) are inside zero or right-signed. Two-sided: top3_C24 and wallets_C24 + in HO1; twap − in HO1 only; mk_idx + in HO2 only | M |
| **B4 strong-event cut** (\|z\| ≥ 3 or forced P1 > 0; n 20,872; reach 0.2506; restricted reference gap −0.0150 HO1, −0.0517 HO2): **0 good-side hits of 42 cells** (1.1 expected); 1 bad (MARKET d4 HO1 top20 −0.0353) | M |
| Nothing in the flow features turns the coin-level reference into a gate pass (the reference gap stays negative; adding features moves it by about +0.01) | M |

**Part C: after the trigger** (hl4_after.log)

| finding | M/A |
|---|---|
| post-trigger flow over (0,+60] finite for 74,402 of 74,607 events | M |
| C1 (descriptive, CONDITIONED ON THE OUTCOME, not predictive): the only separation between reverters and non-reverters is the price itself (residual −0.69σ at +60, −3.2σ at +600, both halves); imbalance and opening push differ by ≤ 0.03 with intervals through zero except imbalance at +300 in HO1 only; forced differs by ≤ 0.0005 | M |
| first hour by what pushing flow did: continued (imbalance > 0) HO1 n 4,692 gap −0.1166 [−0.1413,−0.0892], HO2 n 3,508 gap −0.1024; dried up (post notional < 0.5 × pre) HO1 n 2,928 gap −0.0204 [−0.0488,+0.0110], HO2 n 1,976 gap −0.0366 [−0.0639,−0.0065]; flipped (< 0) HO1 n 5,228 gap −0.0516, HO2 n 3,622 gap −0.0432. Flow that continues has the worst reach against chance; flow that dries up the best. The category is known at +60; C2 tests whether first-hour flow adds to a +60 decision and finds no help (0 of 30 cells). Counts add up to the population: HO1 4,692 + 2,928 + 5,228 + 24 with undefined post-flow (n/a) = 12,872; HO2 3,508 + 1,976 + 3,622 + 1 exactly zero + 17 n/a = 9,124 (hl4_after.log) | M |
| C2 delayed decision at +60 min: 73,967 events, 2,180 already at mu (set aside), 71,787 open. reach 0.3017, chance 0.4195, gap −0.1178. Reference logistic AUC 0.7470 HO1 / 0.7464 HO2, gap80 −0.0774 / −0.0652. 30 cells, expected 1.5: **0 good-side**. Add-on models vs reference flag80: all intervals through zero (e.g. d2 HO1 −0.0026 [−0.0081,+0.0072]). Reading: not helped | M |

**Gap-fills (planner to rule if wrong):** (a) benchmark = equal-weight mean of other coins' returns (≥ 30 others), segment-wise index level; a bridged 1-minute benchmark level reproduces the 30m z (error 3e-13); (b) the residual profile is at 30m resolution; (c) volatility decile = std of the 48 returns b−48..b−1 ranked against the previous 336, trigger bar excluded; (d) ±24h exclusion applied to set 2 (ruling), which is why 30.73% of events have no set-2 control; (e) control acceptance requires a finite C24 flow window and finite 30m prices over b−48..b; (f) impact model scales by trailing 48-bar residual volatility and uses the previous bar's beta; (g) TWAP is its own sub-group (CONC-TWAP); (h) DRIED UP threshold 0.5 × pre notional; (i) C2 has no distance cap. Build 4 L1 fits are seeded (random_state=0); build 3's L1 rows are as logged (wobble ≤ 3e-4, see L1-WOBBLE).

**Cost** (estimate): GCP pt-research e2-highmem-8 about 4 hours of the trial credit; no AWS spend. VM left TERMINATED.

# HL-WALLET1 — exact wallet concentration (H3), wallet skill (H4) and the backstop wallets, rolling walk-forward

Logs: hyperliquid/logs/build5_pilot.log, build5_full.log; dislocation_model/logs/hl5_features.log, hl5_valid.log, hl5_tests.log (smoke test on the first 45 days: hl5_smoke_*.log, labelled smoke). Tags: M = measured in the log, A = assumed / stated rule.

**Parts 0-1: the wallet tables** (build5_pilot.log, build5_full.log)

| finding | M/A |
|---|---|
| pilot, 4 days (2025-06-01, 2025-07-27, 2025-10-10, 2026-07-08), one c7g.2xlarge on-demand (spot had no capacity): reconciliation with the flow table exact; 23.2 MB/day zstd on average (crash day 42.8 MB); 36-152 s per day; peak RSS 7.1 GB on the crash day | M |
| full run (build5/full2), 507 days, c7g.8xlarge on-demand, 12 days in parallel, 43.4 min, exits 507 × 0: T1 476,476,989 rows, T2 18,554,879, T3 22,538; 10.15 GB (T1 9.15, T2 1.00); peak RSS 7,144 MB (2025-10-10), median 2,036 MB; per-day wall median 58 s, max 158 s. Reconciliation of T1 taker/open/close/twap sums against the flow table per (coin, 5-minute bin): max abs diff ≤ 1.2e-7 USD (float summation order), (coin, bin) row counts equal on every day; absorbed USD in T1 equals T3 to 4.8e-7. Hole-flagged T1 rows 35,884 | M |
| **First full run was wrong in T3 and was replaced.** T3 read the wallets on the other side of ADL trades as the backstop absorbers (absorbed == ADL for every wallet, 21,635 wallets; reported at the time, A: that run's outputs were deleted and no surviving log holds the number; the fix is evidenced by full2's "wallets with absorbed == adl (both non-zero), all days: 0"). Raw fills of 2025-10-10 hour 21 show both fills of a backstop tid carry a "Liquidated…" dir (method "backstop"); the absorber is the one whose wallet is not the liquidated user. Fixed, T1 got two additive columns (absorbed_buy_usd / absorbed_sell_usd), the full run was redone (full2) and the wrong run deleted. T1 taker/forced columns, T2 and the reconciliation were unaffected | M |
| corrected T3: 4 absorber wallets over the whole window, 2.3157e9 USD: 0xb0a55f13d22f66e6d495ac98113841b2326e9540 1.4779e9 (63.8%), 0x2e3d94f0562703b25c83308a05046ddaf9a8dd14 8.131e8 (35.1%), 0x5e177e5e39c0f4e421f5865a6d8beed8d921cb70 2.46e7 (1.1%), 0x2ed5c4484ea3ff8b57d5f2fb152a40d9f2b68308 1.4e4. Backstop days with absorption: 2025-07-10, 2025-10-10 (2.26e9), 2025-11-12, 2026-04-02, 2026-04-08, 2026-07-17, 2026-08-22. ADL takers: 21,611 wallets, 2.2787e9 USD. The vault identity (HLP / liquidator) is for the user to confirm | M |
| **Definitional finding about the flow table:** build 2's backstop_liq_usd = backstop liquidations absorbed by a vault wallet + ADL trades (the bankrupt side of an ADL trade also carries a "Liquidated…" dir). On 2025-10-10: absorbed 2.2562e9 + ADL 2.1033e9 = 4.3595e9 = backstop_liq_usd; same on 2025-07-10, 2025-11-12, 2026-04-08, 2025-08-26; ADL totals equal adl_usd on all 14 days. Builds 3 and 4's backstop/ADL rows were untestable anyway (a handful of non-zero held-out rows). Any future use of backstop_liq_usd should subtract adl_usd, or use T3/T1 absorbed | M |
| gap-fill: T1 taker columns follow the flow table's rule (one-taker tid, on-book dir) rather than "crossed = true" so that wallet sums equal the flow table; other_taker_usd keeps the rest. twap_usd is NaN before 2025-07-27 08:00; the 08:00-08:45 bins that day come from the old format and carry twap 0, as in the flow table | A |

**Part 2: the features** (hl5_features.log, hl5_valid.log)

| finding | M/A |
|---|---|
| 597,516 rows (74,607 events, 522,909 control links) × 5 windows × 15 values; 743 s. NaN share of events on top1: P1 0.50%, P2 0.38%, P3 1.22%, C6 0.45%, C24 1.60%. P1 medians: top1 0.414, top3 0.769, hhi 0.268, n_wallets 13, persistent_share 0.528, bottom-decile share 0.148, top-decile share 0.144, prior-forced share 0.024, skill_mean 9.5e-5. twap_share finite on 90.7% of events | M |
| **backstop_share is zero for almost every event** (P1 median 0, p90 0). The BACKSTOP group has almost no variation, so its null result carries little information | M |
| independent validator (300 events + 300 links, plain pandas groupby per window from the raw T1/T2 files): 45,000 comparisons, 0 mismatches, max abs diff 9.4 (push_total of ~1e10 USD in float32; relative tolerance 1e-4) → PASS | M |
| gap-fills: "trigger's day" = UTC day of the bar label T; twap_share uses both sides' taker notional; skill deciles over wallets active on D-1 with skill from days < D; persistent_share needs ≥ 3 of the prior 7 days; backstop_share from the T1 absorbed columns; skill is NaN with < 5 active days of the prior 30; windows touching a missing minute or before 2025-05-25 14:35 are NaN. Many wallets can belong to one entity, behaviour drifts, and wallets that quit are never seen again (survivorship) | A |

**Part 3: the rolling tests** (hl5_tests.log, 5,620 s)

| finding | M/A |
|---|---|
| design fixed before any fit (rolling.py, docs/prompts/HL_BUILD6 "Rolling (walk-forward) test"): expanding window, first test block 180 days after the first event day, 30-day blocks → 11 folds (2025-11-27 .. 2026-10-23; the last is 3,230 rows), 1-day embargo before each test block and each validation block, validation = last 20% of each fold's fit days, every setting chosen on that fold's validation, reference-column NaNs filled per fold (0 rows needed filling in every fold). Pooled test rows 51,089 over 321 test days. Cells: 90 + 12 + 50 = 152, expected by chance 7.6 (3.8 per sign); folds are not cells | A, M |
| reference (unpenalised logistic, refitted per fold), pooled: flag80 0.6306 [0.6204,0.6404], top20 0.5381, **gap80 −0.0998 [−0.1135,−0.0855]**, AUC 0.6885. Gate (gap80 wholly above zero) NO. By fold gap80 −0.133, −0.114, −0.158, −0.130, −0.129, −0.089, −0.122, −0.044, −0.027, −0.049, −0.073 (folds 0-10; flag80 0.603 in fold 10) | M |
| **Result: 4 of 90 pooled cells are FINDINGS under the rolling rule (flag80, depth-1 tree, against the logistic reference, ≥ 2/3 of folds). The same-learner check does not confirm any of them (model-class gain); reported to the user as a disagreement between the gating test and the same-learner test. Our reading: no help. Size: 0.4-0.5 points of flag share, gap80 unchanged.**
| — the four: CONC_EXACT d1 −0.0046 [−0.0093,−0.0010] (9/11 folds), SKILL d1 −0.0039 [−0.0090,−0.0001] (9/11), ALL d1 −0.0054 [−0.0105,−0.0014] (11/11), KEPT d1 −0.0041 [−0.0088,−0.0004] (9/11).** Bad side 0. Expected by chance 2.2 per side. The gain is 0.4-0.5 percentage points of the flag share (0.63) and the beyond-chance gap does not move (all gap80 intervals include zero; best +0.0017) | M |
| the per-set rep models do not clear: CONC_EXACT −0.0037 [−0.0077,+0.0003], SKILL −0.0022 [−0.0071,+0.0016], BACKSTOP −0.0031 [−0.0077,+0.0012], ALL −0.0026 [−0.0082,+0.0008], KEPT −0.0019 [−0.0066,+0.0022]; reading: no help for all five. ALL's rep gain is on the good side in 11 of 11 folds (−0.000 to −0.011), small | M |
| same-learner diagnostics (set's model minus the reference set's same model, pooled flag80): none clears. ALL d1 −0.0015 [−0.0039,+0.0014], CONC_EXACT d1 −0.0007 [−0.0037,+0.0024], SKILL d1 +0.0000, KEPT d1 −0.0002. So the four findings against the logistic are the model class (depth-1 tree against the logistic), not the wallet features | M |
| permutation null (20 seeds, whole rolling pipeline on targets moved between whole days): the observed rep difference is inside the null range for all 5 sets × 3 measures (e.g. ALL flag80 observed −0.0026, null −0.0140 to +0.0075; CONC_EXACT −0.0037, null −0.0092 to +0.0082) | M |
| direction check (pooled correlation with the reference residual): WRONG DIRECTION none; n_wallets_C24 is right-signed (−0.0143 [−0.0239,−0.0033], 9/11 folds); every other expected-sign feature has an interval through zero; backstop_share two-sided, +0.005 to +0.008, through zero | M |
| strong-event row (|z| ≥ 3 or forced share P1 > 0; n 20,872, reach 0.2506): **0 findings of 12 cells**; one pooled interval on the BAD side: BACKSTOP rep gap80 −0.0032 [−0.0069,−0.0001] (the gap got worse; 1 bad-side hit against 0.3 expected) | M |
| single cut (CUT 2026-05-25, one fold, embargo applied; one like-for-like row, not counted): rep flag80 minus reference CONC_EXACT −0.0082 [−0.0145,−0.0010], SKILL −0.0034 [−0.0105,+0.0022], BACKSTOP −0.0059 [−0.0124,+0.0007], ALL −0.0095 [−0.0157,−0.0018], KEPT −0.0082 [−0.0145,−0.0010]; gap80 within ±0.002 of zero. The single recent window gives a slightly larger flag-share gain than the rolling pooled one; the rolling reading (no rep clears) governs | M |
| KEPT groups by fold: folds 0-1 none; fold 2 all three; folds 3-4 CONC_EXACT + BACKSTOP; fold 5 SKILL; folds 6-7 CONC_EXACT; fold 8 all three; folds 9-10 CONC_EXACT. Reps are depth-1 trees in most folds | M |
| **Q1 (events minus matched controls, test blocks only, pooled day-clustered interval, same sign in ≥ 2/3 of folds): 14 of 50 cells are findings (2.5 expected).** Bottom-decile-skill share is elevated before triggers in ALL 5 windows against BOTH control sets (+0.013 to +0.025 of the pushing notional; 10 of the 14 findings; 8 of 11 folds each): moves are pushed more by historically weak wallets. In the last hour, top-1 share −0.0176 and hhi −0.0212 against set 1 (82% of folds): pushing is less concentrated and from more wallets (n_wallets +8.1) just before triggers; hhi P3 +0.0085 against set 1 (more concentrated 6-24 h before). Other cells are regime-dependent (n_wallets P3/C24 lower, persistent_share P2/P3/C24 higher). Descriptive: a trigger is a large price move, so the pushing wallets are the ones moving price, and the control sets are matched on volatility, hour and weekday but not on the move itself | M, A |
| limits: many wallets can belong to one entity; wallet behaviour drifts; the skill is an in-sample past-30-day measure; wallets that stop trading drop out of the table (survivorship); the BACKSTOP group has almost no variation | A |

**Cost** (estimate): AWS ≈ $5-8 (pilot, two full runs of c7g.8xlarge ≈ 45 min each, S3 storage ≈ 10 GB), GCP pt-research about 6 hours of the trial credit for the features, validator and Part 3. Machines left terminated; `check` empty.

# HL-MASTER1 — master dataset, version 1 work area: events, labels (G0), hedge quality (G2), symmetric z (G2b), history (G3), both units. INTERIM: groups G4-G10, Part Z and release items 6-9 are not built yet.

Logs: research/dataset/logs/master_events.log, master_labels.log, master_label_summary.log, master_g2.log, master_g2_indep.log, master_tests_g2.log, master_coin.log, master_g2b_pair.log, master_g2b_coin.log, master_tests_g2b.log, master_g3.log, master_tests_g3.log. Definitions: docs/DATASET_DICTIONARY.md. Tags: M = measured in the log, A = assumed / stated rule.

| finding | M/A |
|---|---|
| **Stage A, the full pair population (master_events.log):** 6,697,756 triggers over 20,375 of 20,706 pairs, 2025-06-01 14:30 to 2026-10-13 13:00, median 384 per pair (max 500), long 51.0%; mkdisloc's rule unchanged (cap and window storage removed). The brief estimated ~8M; the smoke projection (6.4M) was closer. All 60,004 old rows reappear by (pair, entry_time) with z, beta, alpha, mu, sigma, r2, threshold equal to 0.0, beta_stab and mins_since_trade_a/b equal (NaN-equal), vol_48 within 4.5e-8; they are 0.90% of the full set | M |
| **G0 labels, pair (master_labels.log, master_label_summary.log):** label_gap 27,049 (0.40%; 4.2% in 2025-08, 3.5% in 2025-09, 0.7% in 2025-07, 0 from 2025-10 on). reach 2h/5h/10h 0.0758 / 0.1955 / 0.3288; mean chance 0.1589 / 0.3149 / 0.4503; adverse (widened by ≥ \|z\| within 10 h) 0.3202; median minutes to mu of reachers 247. Reproduces build 3 on 59,759 rows: reach 0 differences, first minute at mu 0, depth to 4.61e-7 (build 3 used the float32 z), label_gap 0. Chance: mean difference to build 3 +0.00005 [−0.00062,+0.00074] (day-clustered), per-row correlation 0.894 (different random draws; not exact, by construction, passed to the planner). The 1-minute path equals z at t = 0 (0.0) and the 30m outcomes at every 30th minute (max 7.6e-6) | M |
| **Chance fell over time while reach did not (descriptive):** mean chance_10h 0.47-0.50 in 2025-06..10, 0.40 by 2026-09; reach_10h 0.31-0.35 throughout (master_label_summary.log by month). CHOP-DRIFT caveat: the sign-flip chance uses each path's own 1-minute step sizes, so its level moves with how choppy the 1-minute path is; the decline describes step structure, not reversion getting harder | M, A |
| **Stop-aware payoff, pair, mean net return in sigma after fees (taker / maker), outcomes mu-first / stopped / neither:** s = 0.5: 0.160 / 0.757 / 0.083, −0.200 / −0.101; s = 1.0: 0.231 / 0.595 / 0.174, −0.174 / −0.074; s = 2.0: 0.292 / 0.368 / 0.340, −0.133 / −0.034; no stop: 0.329 / – / 0.671, −0.039 / +0.061 (median +0.42 / +0.51). **The maker figures assume both legs fill passively at entry and exit at the maker rate, with no missed fills and no adverse selection on passive fills; they are not a tradable estimate.** fee_sigma median 0.1745 taker (p5 0.066, p95 0.410), 0.0872 maker. Descriptive over all events, no selection; every mean is negative at the taker fee | M |
| **Coin unit labels (master_coin.log, master_label_summary.log):** 74,607 events over 204 coins; 1-minute path equals z at t = 0 to 2.84e-13; label_gap 640 (0.86%); reach 2h/5h/10h 0.0724 / 0.1887 / 0.3223; chance_10h 0.4374; reproduces build 4's reach and first minute at mu on all 73,967 finite-path events (0 differences, depth difference 0.0). Stop table: no-stop net taker −0.164, maker −0.009; fee_sigma taker median 0.282. **Coin unit fee flag (checker-ruled): the fee if the benchmark leg could be traded as one instrument at the taker rate, a lower bound on the real cost (~200 orders on thin coins)** | M, A |
| **G2 hedge quality (master_g2.log, master_g2_indep.log, master_tests_g2.log):** 6,697,756 rows × 24 columns. NaN: beta_stab 2.22%, beta_chg_7d 2.24%, halflife_h 0.72% (phi ≥ 1 or ≤ 0), corr_30m_7d 0.02%, vol_ratio_7d 0.02%, others 0. Medians: r2_2d 0.529, r2_7d 0.484, corr_30m_2d 0.537, corr_1m_24h 0.233, both_traded_share_24h 0.672, abs_beta 1.04, neutrality 0.19, crossings 19, half-life 14.2 h, phi 0.976. r2_2d equals the event table's r2 (asserted). Independent recomputation (second implementation, plain per-bar numpy, 2,000 events × 24 columns): 48,000 comparisons, 0 mismatches. Coin unit: same kernel with leg B = the benchmark level; sandwich NaN by definition; crossings/phi/half-life NaN for 1.04% of events younger than 336 bars | M |
| **G2 tests (master_tests_g2.log):** poison 1,000 events × (random overwrite, truncation) × 24 columns: 0 changes; labels respond (path changed in 100 of 100 events, path at t = 0 unchanged); global sign flip (500 events): every column identical; known answers: b = ±2a gives r2 = 1, corr = ±1, beta = ±0.5, neutrality 1/3, vol ratio 0.5, alternating spread gives 335 crossings, phi −1, half-life NaN, geometric 0.9^t gives phi 0.9, half-life 3.289 h; swap (1,000 events): r2, correlations, neutrality, traded share equal, beta/abs_beta/vol_ratio products = 1 | M |
| **Finding, orientation (master_tests_g2.log):** the trigger's z is not leg-symmetric. With the legs swapped \|z'\|/\|z\| has quantiles 5/25/50/75/95% 0.24 / 0.65 / 0.88 / 1.04 / 1.35; correlation of z with the sign-corrected z' 0.922; half-life, phi, vratio, vol_slope agree between orientations (correlation 1.000), crossings 0.83, sandwich 0.78. Cause: per-bar betas in the rolling spread series. The written integrity item 3 (hedge quality symmetric by construction) holds for the leg-pair statistics only; scope narrowed in the test, needs the planner's sign-off. User decision 2026-10-24: keep this event set as version 1; add G2b; the symmetric-trigger event table is parked | M, A |
| **G2b symmetric z (master_g2b_pair.log, master_g2b_coin.log, master_tests_g2b.log):** share of current events with trig_sym = 1: 35.84% (pair), 35.34% (coin); corr(z, z_sym) 0.9445 (0.9327), same sign 98.44% (97.20%); z_ratio quantiles 1/5/25/50/75/95/99%: 0.060 / 0.256 / 0.739 / 0.976 / 1.155 / 1.515 / 1.898; \|z_sym\| above threshold_sym at the event bar for 43.34%. NaN 0. Swap (1,000 events): z_sym' = −sign(beta) z_sym, sigma_sym' = sigma_sym/\|beta\|, threshold and trig unchanged, 0 failures; sign flip 500: 0; poison 1,000: 0; independent recomputation 1,000 events: 0 mismatches; sigma_sym equals the frozen-geometry window std to 4.3e-9 with window mean 0 | M |
| **G3 history (master_g3.log, master_tests_g3.log):** pair 6,697,756 rows × 21 columns, coin 74,607 × 14. Pair medians: 178 earlier triggers, 176 resolved, prev_reach_raw 0.326, shrunk 0.328, global as-of rate 0.331, last5_mean 0.2, 0.48 days since the last trigger, 6 triggers in 7 days, 268 minutes to mu. NaN: prev_reach_raw 0.56%, prev_mean_minutes_to_mu 1.35%. Tests: known answers incl. the boundary (T_i − T_j = 600 resolved, 599 not), recency order, shrinkage, as-of global rate, gap exclusion; label poison (all unresolved labels randomised) 200 coin events and 60 pair events: 0 changes; independent recomputation 2,000 + 2,000 events × 14 columns: 0 mismatches | M |
| **Incidents:** (1) the first labels run's log was replaced when a later gcp_run rsync overwrote the file under the running process (the parquet was complete); the run was repeated and the log kept. (2) G3's first run failed on an import path and float prefix counts; fixed and rerun. (3) The first G2 test run failed at the swap test (the finding above). Gap-fills: the realised-at-crossing gross (overshoot kept both ways), per-event chance seeding, frozen-geometry crossings/half-life, flat minutes as zero returns, the as-of global rate for shrinkage | A |
| **Open before release (reviewer, 2026-10-24):** (1) G3 poison on 1,000 events per unit (ran 200 coin / 60 pair); (2) G2b independent recomputation on 2,000 events (ran 1,000); (3) integrity item 5: labels against a straight re-walk of the 1-minute path for 2,000 events (not yet run; the 59,759 and 73,967 reproductions are not that item); (4) record the planner's sign-off on narrowing the swap test (integrity item 3) | A |
| **Not yet done (release items):** drift and seam tables per column by month (item 6), 20-event eyeball PNGs (7), provenance hashes and freezing (8), known-answer events for 2025-10-10 and three other days (9), and groups G4, G5, G6, G7, G8, G9, G10, Part Z | A |

**Cost** (estimate): GCP pt-research about 5 hours of the trial credit for this tranche; no AWS spend; machines idle-stop.

# HL-MASTER1 (continued) — tranche 2: G4 context, G9a market regime, the OI gate and level, funding/premium, G7 derivatives and vault inventory. G5 flow follows when its tests pass.

Logs: research/dataset/logs/master_ctx_ingest.log, master_static.log, master_funding.log, master_g4.log, master_tests_g4.log, master_g9a.log, master_tests_g9a.log, master_oi_lag.log, master_oi_gate.log, master_oi_diag.log, master_oi_gate2.log, master_oi_level.log, master_funding_check.log, master_g7.log, master_tests_g7.log; raw OI pass research/hyperliquid/logs/build7_oipilot.log, build7_oifull.log. Tags: M = measured in the log, A = assumed / stated rule.

| finding | M/A |
|---|---|
| **Raw pulls.** asset_ctxs 2023-05-20..2026-10-23: 1,252 of 1,253 days (2026-07-08 is absent from the bucket), 279,372,741 rows, 111,166 snapshots (0.040%) off the minute dropped in the OI stage; the VM's credentials cannot read the archive bucket (403), so the pull ran from the laptop to our S3 (derived parquet, 12 GB). fundingHistory API: 234 of 234 coins, 2,801,492 hourly rows 2025-05-15..2026-10-25. Sector (CoinGecko): 208 coins mapped ok, 4 ambiguous (AI, BABY, MEME, XAI), 22 unmapped (renamed or delisted tickers such as FTM, MATIC, MKR, RNDR, AI16Z); today's categories applied to the past (hindsight) | M, A |
| **G4 (67 columns pair, 32 coin).** Independent recomputation 2,000 pair events × 2 legs = 48,000 comparisons and 500 coin events = 6,000: 0 mismatches; poison (1,000 pair, 300 coin events; future raw inputs and trigger-day-onwards daily flow of all coins overwritten) 0 changes; swap and invariants PASS. Two bugs found by the first independent run and fixed: a negative-index error in my test, and rv windows that were allowed to start before the grid. NaN: a_ret_30d 4.07%, a_rv_24h_rel90 4.26%, a_liq_30d 0.62%. First trade earlier than the asset_ctxs listing date: 0 coins; 21 coins left-censored. a_tier1_max_leverage is NaN for 82% (the meta margin-table list lacks most ids) | M |
| **G9a (49 columns, both units).** Breadth recomputed from raw equals ev_market's (max diff 0.0). Independent recomputation of 2,000 distinct bars: 66,000 comparisons, 0 mismatches; the _seg columns: 18,000 comparisons, 0; poison: 60 truncations of the whole pipeline at o_j plus 8 overwrites of every raw array after o_j: 0 changes. Coverage: the strict 1-minute index return ret_idx_7d is NaN for 17.6% of bars (99.98% in 2025-08, 96.8% in 2025-09) and rank90_idx_abs_ret_7d for 38%; the _seg versions (planner ruling) are computed from the 30-minute index series; both versions are stored | M |
| **OI: units definition and gate.** Lag stage: L* = 0 (pooled hourly correlation 0.99979; 2,240,093 hour pairs). The gate as first written FAILED on drift (25.4% of coin-days; hourly correlation 99.99%). Diagnostic (planner-approved single pass, diagnostics only): slope of observed on reconstructed hourly change = 2.00000 (pooled 1.9983; per-coin median 2.00000; 17 of 18 months 2.0000). asset_ctxs open_interest = sum of |positions| (both sides) = 2 × one-sided OI; the brief's ½(|p'| − |p|) gives one-sided OI, asset_ctxs is gross, and every OI column is stored in gross units. With the units definition (oi_delta = Σ(|p'| − |p|), no fitted constant) the UNCHANGED gate: all 89,299 coin-days 99.94%, first half 99.93%, second half (held out, the verdict) 99.96%; ADL days 100%, liquidation-heavy days 99.87%, every month ≥ 99.6%, no coin below 95% → PASS. 2026-05: pooled slope 2.2% off exact, carried by 2026-05-25 and a few thin coins; the level was then built (206 coins, anchored only from the past, in_gap flag > 60 min) | M |
| **Funding/premium (API) against asset_ctxs** (master_funding_check.log; stop rule fixed first: funding correlation < 0.9): the API row stamped at hour H matches the ctx snapshot one minute before H: best L = 1, correlation 0.99997 (2,568,622 pairs; exact match 68.9%, median abs diff 3.2e-13); at L = 0 0.854. Premium correlation 0.88-0.93 at best (the ctx premium is the instantaneous value, the API premium an hourly average): reported, different quantities → PASS | M |
| **G7 (110 columns pair, 37 coin).** All OI columns in asset_ctxs units (gross), observed OI limit 120 min, reconstructed level with age/in_gap, fills-based windows, funding/premium with the as-of rule (a row stamped after t0, even by milliseconds, is not available), minute-level ctx versions, vault inventory (the four backstop wallets and the leader). Coverage (pair, leg A): oi_obs_usd NaN 4.01% (2026-05 1.7%, 2026-07 2.6%, 2026-08 7.4%, 2026-09 25.8%, 2026-10 62.5%); oi_rec_usd NaN 0.00% (the level carries the fills-based change across gaps; in_gap flags it); fund_last NaN 0.00%; ctx_funding_inst NaN 4.45%. Tests: independent recomputation 1,500 legs, 28,500 comparisons (observed OI, age, changes, reconstructed level and changes, funding as-of and means), 0 mismatches; poison (600 pair + 200 coin legs, overwrite and truncation of every raw input at or after t0, 37 columns) 0 changes; invariants PASS. First independent run failed on funding means (a test-side convention: exact timestamps vs minute labels); the test now follows the as-of rule on minute labels | M, A |
| **Open items.** G5 flow (built; its tests are being rerun after the planner's backstop/ADL ratio vs share split and an exact-sum precision fix); the targeted funding as-of poison check (planner condition); G6 wallets (build 5 tables) to join; G8 order-book pilot; G10 OKX; Part Z; release items 6-9 | A |

# HL-MASTER1 (continued) — tranche 3: G5 flow, G6 wallets, funding as-of check
Code: research/dataset/master_g5.py, master_g5_run.py, master_tests_g5.py; master_g6.py, master_g6_run.py, master_tests_g6.py; master_tests_g7.py --fund-only. Logs: research/dataset/logs/master_g5.log, master_tests_g5.log, master_g6.log, master_tests_g6_part1.log (invariants, independent), master_tests_g6_poison.log, master_tests_g7_fund.log, master_funding_check.log.

## [HL-FLOW5] G5 flow (139 columns per leg x a/b/net, plus 9 price-shape columns)
- Built with exact integer cumulative sums (int64 micro-USD): a float cumulative sum of 1e12-1e13 had given shares of 1.0000038 on tiny windows.
- backstop and ADL: backstop_ratio / adl_ratio (off-book / on-book, >= 0, unbounded) and backstop_share / adl_share = off-book / (on-book + off-book) in [0, 1] (the default). Planner ruling 2026-10-25. Ratio above 1 in 0.002-0.011% of legs (max 4.5).
- Tests: invariants PASS; swap on the building blocks PASS (100,000 events); independent recomputation 2,000 legs, 278,000 comparisons, 0 mismatches, worst error / tolerance 0.001; poison 1,000 pair legs + 300 coin legs, 139 columns each, 0 changes.
- Two test-side fixes on the way, both confirmed by the checker as test fixes (reference bin pick scored an empty bin as 1.0; poison values scaled to stay inside int64). The checker's later request (poison = original + uniform(1, 100)) is in.
- Observed NaN shares at the event rows (pair, leg a): mins_since_forced_any 72%, mins_since_forced_spike 93% (forced liquidations are sparse), ps_mins_since_big_step 31%, twap_share_60 8% (before 2025-07-27 08:00), all other columns under 2%.

## [HL-WALLET2] G6 wallets (13,470,119 legs: 13,395,512 pair legs, 74,607 coin legs; 27 columns x 4 windows per leg, plus net for shares and means)
- Windows 30 / 60 / 360 / 1440 min, ALL and HUMAN populations (the four HLP liquidator wallets and the vault leader excluded from HUMAN). The vaults are not dropped.
- vault_absorb_ratio (unbounded) and vault_absorb_share = absorbed / (absorbed + push_total_all) in [0, 1] (default): same ruling as G5. The first G6 test run failed on the bounded-share assertion and was fixed this way; the rebuild took 97 min.
- Coverage at the event rows (pair, leg a): NaN 0.4% at 60 min and 1.3% at 1440 min for the shares; nw has 0.06% / 1.3%. Median top1 share 0.41 (60 min) and 0.22 (1440 min); median wallets pushing 13 and 88; skill covers 99.9% / 97.9% of pushing notional at the median.
- vault_push_share has median 0 and 95th percentile 0: vaults rarely push on the legs of these events.
- Tests: invariants PASS; independent recomputation 2,000 legs, 216,000 comparisons, 0 mismatches, worst error / tolerance 0.001 (master_tests_g6_indep2000.log; the earlier runs, 1,200 legs and 1,839 legs / 198,612 comparisons, also 0 mismatches, are kept as receipts: the first capped at 4 legs per trade day over 481 days, so it fell short of 2,000, and the cap was raised to 6); poison 400 legs, 108 values each, 0 changes (waiver in [HL-WAIVERS]). Final poison size: 400 legs (the user's waiver, [HL-WAIVERS]). A rerun at 1,000 legs was started on the planner's request and stopped when the user accepted 400; it produced no result and none is quoted.
- Poison test fix: the first run crashed on the "removed" variant, because deleting the later T2 days made the wallet-id map miss wallets that T1 still holds. The id map is an index, not information (skill reads only days before the trigger's day), so the test now zeroes the values of those days and keeps the wallet column. Not a build change.

## [HL-FUND-ASOF] Targeted funding as-of check (planner condition)
- 500 events with t0 on an hour mark. Rows stamped in [t0, t0 + 60 s) perturbed: 0 G7 columns changed (required 0). The row stamped just before t0 perturbed: fund_last / prem_last moved by exactly the perturbation in 500 of 500. PASS: the minute-floor convention is as-of correct.
- Funding check (master_funding_check.py, rule corr >= 0.9, funding only): best lag 1 minute, corr 0.99997, PASS. Per-coin correlation at lag 0: median 0.72, lowest EIGEN 0.011, RENDER 0.166, PAXG 0.234, CFX 0.255 (per-coin figures are reported, not gated).

## [HL-WAIVERS] Recorded exceptions to the data-integrity list
- Integrity item 1 (poison test on 1,000 random events per group): G6 wallets ran at 400 legs (0 changes, master_tests_g6_poison_400.log). The user's decision of 2026-10-25, relayed by the planner (pair-trading-f6): "400 events is enough for the G6 poison test if it passes". This is an explicit waiver of the 1,000, not a silent shortfall. The G6 independent recomputation was raised from 1,200 to 2,000 legs for integrity item 2 (result in the next tranche).
- G8 slippage notional: the user's decision of 2026-10-25, relayed by the planner: no position will exceed $1k, so the extractor computes slip_buy_1k and slip_sell_1k only; the pilot's 10k/50k columns were removed (replaced, not kept). The first full extraction (28 days done, with 10k/50k) was stopped, its instance terminated and its partial output deleted.

## [HL-COINREWALK] Integrity item 5, coin unit: labels re-walk (research/dataset/master_coin_rewalk.py; logs master_coin_rewalk.log, master_coin_rewalk_stored.log)
- Independent benchmark: all 206 coins' 1m closes from the feathers, the 30m panel from the 30m bar files, the other-coins index return (>= 30 others), segments, the level L, the bridged 1m level, the path, then the labels. 500 events with finite paths + 100 events stored with label_gap = 1: label_gap agrees on 600 of 600; 500 paths x 8 labels = 4,000 comparisons, 0 mismatches; P(0) = z to 1e-9 on every path.
- Stored benchmark return series (coin stats), label logic and bridging re-done: 2,000 events x 8 labels = 16,000 comparisons, 0 mismatches; label_gap agrees on 2,000 of 2,000. Together these meet the 2,000-event count of item 5 (the checker's offer: 500 independent + 2,000 against the stored series).
- The m = 0 point is bridged inside the trigger bar like every other point: if one of that bar's 30 one-minute index returns is missing, the stored path (and label_gap = 1) has a NaN there even though z and L(b) are known. Reproduced, not changed. A possible rule refinement for the planner; it would change the coin unit's 0.86% gap share.
- The 30m bar files and the 1m closes labelled T + 29 agree exactly (max |diff| 0) wherever both exist. 38 coin-bars exist only in the 1m series: in every one the coin's FIRST 30m bar is missing from the 30m file. The coin's 1m series starts mid-bar (first trade 2 to 53 minutes into the bar; 4 to 28 1m rows in that bar, last row at T + 29) and the 30m file starts at the next bar. They are the listing partial bars of 38 coin listings, excluded by build 2's documented rule (30m bars are built only where the whole 30-minute window lies inside the coin's life: H = date_range(life[0].ceil("30min"), life[-1] - 29 min) in build2_assemble.py) (REQ, SOPH, RESOLV, ..., USELESS; the full list is in master_coin_rewalk.log). The benchmark follows the 30m files: the coin joins the cross-section at its first whole bar. Build 2's assert (close == 1m close at H + 29, NaN == NaN) ran over the bars that exist in the 30m files, so it could not see a bar that is absent.

## [HL-ORDERBOOK1] G8 order book (research/hyperliquid/build8_l2.py, build8_ec2.sh; research/dataset/master_g8.py, master_g8_run.py, master_tests_g8.py; logs build8_l2_pilot.log, build8_l2_full_dups.log, master_g8.log, master_tests_g8.log, l2sync.log)
- Extraction: EC2 us-east-2 (c7g.4xlarge, 14 days in parallel), 517 days 2025-05-25 to 2026-10-23, every day exit 0 (zero failed days), ended 2026-10-26 05:12 UTC; 496 day tables and 517 index files (21 days are entirely absent from the archive). Slippage notional $1k only (user decision 2026-10-25); the first run with 10k/50k (28 days done) was stopped and its output deleted. Duplicate (coin, minute) rows resolved at hour boundaries: 1,020,406 (earliest exchange time kept); rows outside their day dropped: 3,642.
- Coverage from the source: coin-hours present < expected on 50 of 517 days; 64,412 of 2,340,048 expected coin-hours missing (2.75%). Crossed or locked rows 0 in every month; non-monotone exchange-time steps are counted per month in the log (largest 10,199 in 2025-11) and are handled by taking the minimum exchange time per minute. Snapshots per coin-hour about 6,500 to 2026-05, 1,668 in 2026-06, 670 from 2026-07.
- Event columns: pair 6,697,756 rows x 114 columns, coin 74,607 rows x 41 columns. NaN share of a_spread_bp 7.0% (pair): 0% in most months, 25% / 35% in 2025-10 / 2025-11 and 26% in 2026-07 (the archive gap days); a_rel_bid_d10 11.3%.
- Tests (master_tests_g8.log): invariants PASS; independent recomputation 3,000 events, 159,300 comparisons (rel_* on 300), 0 mismatches; raw-level poison (every minute row at or after t0 overwritten) on 36 (coin, cutoff) trials: 0 changes, and the deliberately broken variant (row labelled t0 read) changes features in 34 of 36 trials, so the test can see the bug; a deleted t0-1 row gives NaN in all cases (nothing carried). Poison size 36 trials was accepted by the user on 2026-10-26 in place of a 1,000-event rerun (see [HL-WAIVERS]).

## [HL-MASTER1] Release report, version 1 (checker verdict at the end)
Rows and columns (event_id excluded), pair / coin unit: events 21 / 16, G0 labels 34 / 34, G2 24 / 24, G2b 5 / 5, G3 21 / 14, G4 67 / 32, G5 3 x 139 + 9 shape / 2 x 139 + 9, G6 108 + 108 + 92 net / 108, G7 110 / 37, G8 114 / 41, G9a 49 / 49. Totals: pair 6,697,756 rows x 1,179 columns (21 GB); coin 74,607 rows x 647 columns (172 MB). G10 (OKX) was removed from version 1 by the user. Part Z is deferred to after release.
- Hedge quality and history first: G2 (24) and G2b (5, exactly symmetric) cover 100% of rows except where a segment lacks history (G2 NaN 0.1 to 8% by seam); G3 (history, as-of resolution rule) 0.1 to 6.5% NaN by seam.
- Validations: labels reproduce build 3 / build 4 and the 60,004 old rows; labels re-walk 2,000 pair events (0 of 16,000 mismatches) and the coin unit 500 with an independent benchmark + 2,000 against the stored series (0 mismatches); poison tests per group (G3 1,000 per unit, G2b 1,000, G5 1,300 legs, G6 400 legs [waiver], G8 36 trials [waiver]); independent recomputation per group at 2,000 rows or more (G2 48,000 comparisons, G2b 2,000, G3 2,000 per unit, G4 48,000 + 6,000, G5 2,000 legs, G6 2,000 legs, G7 28,500 comparisons, G8 3,000 events, G9a 66,000); known-answer events 80 of 80 hand checks on 2025-10-10 and three other days; release checks ALL PASS (unique ids, grid, monotone labels, nested windows, OI >= 0, funding within the 0.04 per hour cap, 107 rows above 0.01 per hour confirmed against raw and live API).
- Gap handling: funding as-of 500 of 500; OI units finding (asset_ctxs open_interest = 2 x one-sided) with the gate passing on the held-out half (99.96%); order-book NaN never carried; ctx gaps (6% / 28% / 64% missing in Aug / Sep / Oct 2026) from the source and flagged in G7.
- Cost (estimates, A): order book about $18 (EC2 c7g.4xlarge about 9 h, cross-region transfer about $10, laptop pilot egress $0.7), VM hours not metered here.
- Known limitations: DATASET_DICTIONARY.md, "Known limitations of version 1" (the two coin-unit edge cases with counts, the waivers, the deferral of Part Z).
- Freeze: master_manifest.py (real copies in S3 under master/versions/v1/, sha256 of every group and code file, verify-on-read through open_version). Questions for the user: (1) commit the dataset code before freezing v1; (2) enable S3 versioning on master/versions/.
- Checker (pair-trading-78) verdict: PASS for release v1 (2026-10-26), see [HL-FREEZE-V1].

## [HL-DRIFT] Integrity item 6 (drift by month) and the receipts the checker asked for on 2026-10-26
- Drift rule (tag A): month flagged when |mean_m - mean_(m-1)| > 3 x sd of the column's monthly means (months with >= 200 values). Flagged: pair 313 of 1,110 columns (479 column-months), coin 203 of 590 (313). Causes assigned by master_drift_explain.py; fully explained: pair 217 columns (3 partly), coin 145 (9 partly); unexplained pair 96 columns / 111 column-months, coin 58 / 68, listed in docs/release_v1/drift_explained_{pair,coin}.csv and summarised in the dictionary ("Drift by month"). Logs master_colreport_pair.log, master_colreport_coin.log, master_drift_explain_pair.log, master_drift_explain_coin.log. The drift half is a v1 release item; it is NOT covered by the Part Z deferral (no waiver recorded; the user's words covered the side-by-side).
- Broken-variant misses (master_tests_g8.log, rerun): the broken variant (row labelled t0 read) is caught in 34 of 36 trials. The two misses are coin OGN at cutoffs 7478 and 22516: the raw table has neither a row labelled t0 nor one labelled t0 - 1 (OGN has no minute rows there), so the broken and the right variant both read NaN, with or without the poison. Not a finding.
- G6 poison size: final 400 legs (user waiver); the 1,000-leg rerun was started and stopped, no result.
- Snapshot-rate drop 2026-06 / 2026-07 is in the dictionary's "Seams and gaps" (order-book snapshot rate bullet) and in the drift causes (orderbook_rate).

- after_crash tightened (checker, 2026-10-26): requires the 2025-11 change to have the opposite sign to the 2025-10 change. Result unchanged: of the 135 pair columns flagged in both months, 135 reverse and 0 move the same way, so counts stay pair 116 / coin 73 column-months and the label is now a verified statement. One column name occurs in two group files (the drift table keys by column name; values identical).

## [HL-RECEIPTS] Log handling decisions, 2026-10-26
- master_tests_g8.log is a RECOVERED EXCERPT: the original rerun log (with the two explanation lines for the broken-variant misses, OGN at cutoffs 7478 and 22516) was overwritten by a stale copy during a sync. The excerpt carries the lines captured from that run's output. The user accepted it without a full rerun (decision 2026-10-26, relayed by the planner and confirmed by the checker); the file header says so.
- Two receipts were lost to sync overwrites (the first labels log, then this one). scripts/gcp_run.sh no longer pushes research/**/logs/ to the machine (pull-only). Before the freeze, the sha256 of every master_*.log was compared between the laptop and the VM: identical except two VM-only files (an empty chain log and the failed first freeze log), both removed before the freeze.
- The first freeze attempt failed with AccessDenied (the VM's AWS user is read-only on the bucket). On the user's choice (asked directly, 2026-10-26) the inline policy PutMasterVersions was added to IAM user pt-gcp-reader: s3:PutObject on arn:aws:s3:::pair-trading-hl-289869684922/master/versions/* only (no delete, no other prefix). A stray master_tests_g8.py process from the stopped chain 23 was found still running and killed (pid 39221) before the freeze.

## [HL-FREEZE-V1] Version 1 frozen (2026-10-26 18:30 UTC; research/dataset/master_manifest.py; log master_manifest_v1.log)
- s3://pair-trading-hl-289869684922/master/versions/v1/: 30 table files (pair 15 group files, coin 11, plus events), 22,485,133,277 bytes (22.5 GB), 32 S3 objects with MANIFEST.json and CHANGELOG.md; sha256 of every file in MANIFEST.json (pair events 6,697,756 rows, coin events 74,607 rows). verify-on-read tested (hash check passes on three files; open_version reads events through verify).
- Code identity: git HEAD 101624b40479 with 164 uncommitted paths (listed in the manifest); the identity rests on the sha256 of the 47 code files hashed, not on HEAD. The first freeze attempt (before git state was taken from the laptop, the machine has no .git, and with every master log read as a validator) was deleted before release and redone: the first manifest had an empty git head and 0 uncommitted paths, and it counted stale diagnostic logs as validators.
- Validators in the manifest: 27 final receipt logs (95 PASS / count lines captured, 58 of them PASS), and 57 superseded or diagnostic logs recorded by name and hash only (for example the first failed G6 run, the OI gate that failed before the units definition, the coin re-walk diagnostics, the stopped 1,000-leg poison runs). The single "FAIL" text is a heading in the OI gate log ("FAILURE BREAKDOWN").
- Checker (pair-trading-78) verdict: PASS for release v1 on 2026-10-26 (two edits requested and done: after_crash sign rule, G8 miss explanation excerpt); final confirmation of the manifest summary: CONFIRMED by pair-trading-78 on 2026-10-26 after checking the frozen S3 prefix (32 objects, 22,485,170,772 bytes).

## [HL-FREEZE-NOTES] Records that do not belong in v1's frozen CHANGELOG
- G10 (OKX cross-venue) removed from version 1: user decision of 2026-10-25, relayed by the planner pair-trading-f6 ("G10 OKX cross-venue is REMOVED from version 1, do not build it (brief updated)"). Never built.
- The first v1 manifest (built 2026-10-26 18:22 UTC on the VM, 22,485,133,277 bytes) was WRONG: the machine has no .git, so it recorded an empty git head and 0 uncommitted paths, and it counted every master_*.log, including stale diagnostics, as a validator. It was deleted from S3 and from the machine before anyone read it, and v1 was rebuilt at 18:30:15 UTC with the git state taken on the laptop and an explicit list of final receipt logs. "A released version is immutable" holds because v1 was never released before the rebuild. The frozen CHANGELOG does not mention it.
- IAM changes made in the release work, each with the user's approval: (1) role hl-build2-ec2 got read-only s3:ListBucket / s3:GetObject on hyperliquid-archive (2026-10-25, for the order-book extraction); (2) IAM user pt-gcp-reader got s3:PutObject on pair-trading-hl-289869684922/master/versions/* (2026-10-26, for the freeze copy). Open user questions about (2): remove the grant now that v1 is frozen and re-grant for the next freeze; enable S3 versioning or Object Lock on master/versions/.

## [HL-FREEZE-NOTES] (continued) Post-release actions, 2026-10-26, each confirmed by the user in this session
- Commit a2f7de5c8997495205dd439ea0b4923c76b0c40d on feat/hyperliquid-build2 (local, not pushed): 224 files (research/dataset including its small logs and 20 eyeball PNGs, build7_/build8_ scripts and logs, scripts/gcp_run.sh, DATASET_DICTIONARY.md, docs/release_v1, NUMBERS.md, docs/prompts, HYPERLIQUID_HANDOFF.md). Not staged: CLAUDE.md, data files (the build7_oipilot parquet folder was unstaged), the research/dislocation_model modules that the dataset code imports (flowfeat, evmarket, eventflow, coinevents, envelope and the hl3/hl4/hl5 files): v1's manifest hashes only flowfeat and evmarket among them, so those modules are still uncommitted; question for the user whether to commit them too.
- S3 versioning enabled on bucket pair-trading-hl-289869684922 (no Object Lock).
- IAM user pt-gcp-reader: the PutMasterVersions grant removed. A test write a few seconds after the removal still succeeded (policy propagation) and left one stray object, master/versions/v1/deny_test.txt; its version was deleted, and the prefix again holds 32 objects, 22,485,170,772 bytes (the manifest's total). A second test write later was denied (AccessDenied, exit 1).
- Commit e1fabe7 on feat/hyperliquid-build2 (planner cleanup, 2026-10-26) holds v1's full code: the dislocation_model modules that the dataset code imports (flowfeat, evmarket, eventflow, coinevents, envelope, envfeat, flowvalid, harness, paths, hl4_impact, importance) are committed there; dead code moved to attic/2026-10-26. Together with a2f7de5 this settles the open commit question; v1's manifest still hashes the files themselves.

## [HL-PARTZ1] Part Z: descriptive side-by-side on frozen v1 (post-release)
Code: research/dataset/master_partz.py; research/dataset/run_chain24.sh. Logs: research/dataset/logs/master_partz_pair.log, master_partz_coin.log (final run only: pair started 2026-10-27T01:59:08Z, coin 2026-10-27T02:18:03Z, sha256 3f3421e81459d06fa9ed6bd473640218f7d278e65c64c7c94ce3a5891bf4d17a). Outputs: docs/release_v1/partz_v1_{pair,coin}.csv (+_categorical, _deciles), PNGs partz_{pair,coin}_top_auc_adj.png.

| number | M/A | where |
|---|---|---|
| Orientation, not selection: nothing fitted, no split, no model; AUC > 0.5 = higher values go with reaching mu; rows not independent, no interval attached | A | docstring, master_partz.py |
| v1 hash verify before any number: pair 16 files, coin 13 files, all match MANIFEST.json | M | both logs, line 5 |
| Chance_10h strata cut BY VALUE, 51 distinct levels, each wholly inside one stratum; a decile skipped if < 1,000 rows or < 50 of a class | A | master_partz.py init()/column(), MIN_DEC/MIN_CLASS_DEC |
| auc_adj = n1*n0-weighted mean of the 10 per-decile AUCs; plain mean kept as auc_adj_plainmean, a diagnostic only | A | master_partz.py column() |
| CAVEAT: chance_10h is a label from the event's own future 1-minute steps, so the adjustment conditions on future choppiness -- descriptive only, not available at t=0; volatility-proxy columns shrink most under it by construction, not a finding | A | docstring, master_partz.py |
| Pair: 6,697,756 events, 6,670,707 usable (label_gap=0), reach_10h share 32.88%; 1,124 numeric columns, 15 categorical; 0 usable events with NaN chance_10h | M | master_partz_pair.log |
| Coin: 74,607 events, 73,967 usable, reach_10h share 32.23%; 599 numeric, 9 categorical; 0 usable events with NaN chance_10h | M | master_partz_coin.log |
| Pair: 1,112 of 1,124 columns get an adjusted AUC; 12 do not (9 constant, 3 failed the per-decile minimums: net_max_abs_imb_5m_bin, net_mins_since_forced_any, net_mins_since_forced_spike) | M | master_partz_pair.log; partz_v1_pair.csv |
| Coin: 590 of 599 get an adjusted AUC; 9 do not (4 constant, 5 failed the per-decile minimums: sandwich, a_mins_since_forced_spike, net_mins_since_forced_any, net_mins_since_forced_spike, net_max_abs_imb_5m_bin) | M | master_partz_coin.log; partz_v1_coin.csv |
| Pair: 286 stable-sign across >=6 months; 97 column-rows flagged drift-unexplained over 96 unique column names (beta_stab counted once per file) -- matches DATASET_DICTIONARY.md's 96 | M | master_partz_pair.log; partz_v1_pair.csv (97 rows/96 names); DATASET_DICTIONARY.md |
| Coin: 92 stable-sign; 58 drift-unexplained, 58 unique names | M | master_partz_coin.log; DATASET_DICTIONARY.md |
| Pair \|auc_adj-0.5\| quantiles 50/90/99/max 0.0012/0.0054/0.0219/0.0673 vs raw 0.0038/0.0220/0.0502/0.1279; correlation raw/adj 0.595; 132 of 137 columns with raw deviation > 0.02 fall by more than half once adjusted | M | master_partz_pair.log |
| Coin \|auc_adj-0.5\| quantiles 0.0019/0.0133/0.0328/0.0535 vs raw 0.0045/0.0324/0.0703/0.1044; correlation 0.446; 129 of 146 with raw deviation > 0.02 fall by more than half | M | master_partz_coin.log |
| Largest adjusted deviations, pair: vol_48@events.parquet (drift?) raw 0.6279 -> adj 0.5673 (stable, 17/0); threshold@events.parquet raw 0.3941 -> adj 0.4529 (0/17, stable); vratio@g2.parquet (drift?) raw 0.5950 -> 0.5464; beta_stab (drift?, both files) raw 0.4859 -> 0.5270 | M | master_partz_pair.log |
| Largest adjusted deviations, coin: vratio@g2.parquet raw 0.5981 -> 0.5535; threshold@events.parquet (drift?) raw 0.3956 -> 0.4468; neutrality@g2.parquet raw 0.4938 -> 0.5433; crossings_7d@g2.parquet raw 0.5620 -> 0.5362 | M | master_partz_coin.log |
| corr_30m_2d/7d@g2.parquet (pair raw ~0.52 -> adj ~0.47) and beta_stab (pair raw 0.486 -> adj 0.527) CROSS 0.5 under the adjustment: the measured AUCs flip side. Inside strata of similar chance_10h the column sits on the other side of 0.5 from its raw reading -- that is what the measurement shows; no cause is claimed | M, A | master_partz_pair.log |
| Duplicate columns: beta and beta_stab are each stored in two group files (events.parquet, g2.parquet) for pair (both duplicated); for coin only beta is stored twice (beta_stab is not in coin's events.parquet). auc differs by 1e-11 to 1e-9 between the two copies (pair beta 2.9e-11, beta_stab 1.7e-11; coin beta 2.1e-9) because g2.parquet stores them as float32 against events.parquet's float64, which moves rank-AUC ties at that scale. Every count above (adjusted-AUC count, stable-sign, drift-unexplained, "falls by more than half") counts a duplicated column twice. seg_bars/bars_into_segment are unrelated: two different column names computing one bit-identical quantity, not a stored duplicate -- not counted here | M | both logs' "duplicate columns" line; partz_v1_{pair,coin}.csv for the exact diffs |
| Process: two overlapping launches at about 19:00-19:01Z produced one corrupted log (equal-size rank-cut strata) and were discarded; a clean run at 21:26Z was superseded (duplicate columns unlabeled); a run at 01:32Z was superseded (the duplicate check bug found 0); the run at 01:59Z (pair) / 02:18Z (coin) is the final run and the only one cited anywhere in this entry | M, A | master_partz_pair.log, master_partz_coin.log headers (this entry's run only) |
| Categorical columns described (reach rate range by category, categories with >= 500 events) but not tested against any threshold; full per-category rows in the CSVs (pair 15 columns, coin 9) | M | partz_v1_{pair,coin}_categorical.csv |

Checker (pair-trading-49) verdict: PASS, 2026-10-27. Run on sha256 3f3421e81459d06fa9ed6bd473640218f7d278e65c64c7c94ce3a5891bf4d17a; every number of 3+ digits matched mechanically against master_partz_{pair,coin}.log (the 3 two-to-three-digit roundings 0.47/0.486/0.527 are of 0.4677-0.4700/0.4859/0.5270); missing-AUC columns, duplicate diffs and the 96-unique drift count checked against partz_v1_{pair,coin}.csv.

## [HL-MODEL1-HARNESS] HL-MODEL1 B2 (harness) / B3 (five proofs) / B4 (RSF feasibility, then STOP)
Code: research/model/harness.py, research/model/proofs_v1_pair.py, research/model/run_proofs.sh, research/model/b4_rsf_feasibility.py, research/model/run_b4_rsf.sh. Logs: research/model/logs/proofs_v1_pair.log, research/model/logs/b4_rsf_feasibility.log, research/model/logs/b4_fold_counts.log, research/model/logs/b4_vm_swap.log, research/model/logs/b4_rsf_done.log. B1 (frozen input list, inputs_v1_pair.csv, commit 2c7372d, checker PASS): 1,195 rows, IN 1,093 / OUT 102 -- context for the column counts below, not re-derived here.

| number | M/A | where |
|---|---|---|
| Search set: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows | M | proofs_v1_pair.log line 7; b4_rsf_feasibility.log line 7 |
| The 27,049 label_gap rows dropped equal the dataset's total label_gap count: the vault period (t0 >= 2026-07-13) has zero label_gap events. Checker's observation (round 2), carried forward so it isn't read as a filter bug | A | derived from the above count matching the dataset total |
| 8 expanding folds built; fold 7 (largest, closest to the full-search refit): train 3,979,894 / val 1,057,348 / test 311,654 events | M | b4_rsf_feasibility.log line 8 |
| Proof 1 (leak check): check_inputs correctly raised with a planted column; broken variant (skip check_inputs) scores it through the real fold-0 path, lift 0.5919 (>= 0.5 threshold) -- PASS | M | proofs_v1_pair.log lines 9-14 |
| Proof 3 (planted signal, target lift 0.08): pooled top fraction 0.1000 (352,594/3,525,909); solved delta 0.0889, realised expected lift 0.0799; null (delta=0) realised lift exactly 0.000000000; planted measured pooled lift 0.0795, 98.75% CI [0.0776, 0.0816], 8/8 folds positive, target inside interval; null measured -0.0006, CI [-0.0025, 0.0015] contains 0, 3/8 positive -- PASS | M | proofs_v1_pair.log lines 15-23 |
| Proof 4 (hazard round trip): 0 of 5,378,429 reach_10h mismatches against true labels; independent hand-check on 2,000 events, 0 bad boundaries; broken variant (floor(mtm/30)+1) gives 14/14 bad boundaries on the same 14 exact-multiple-of-30 events, proving the hand-check can fail -- PASS | M | proofs_v1_pair.log lines 24-28 |
| Proof 5 (vault/boundary asserts): build_folds, build_hazard_rows, score_fold each correctly raised on an injected vault-dated row; with assert_search_only monkeypatched to a no-op, none of the three raised, proving that assert (not date-range luck) is what catches it -- PASS | M | proofs_v1_pair.log lines 29-34 |
| Proof 6 (independent recompute, fold 0, no harness.py calls): 1 row tied at the top-10% cut (0.564784); train/val/test id sets equal; embargo drops match exactly (test 19,622, val 14,943); lift matches to 1e-9 (0.044413 both) -- PASS | M | proofs_v1_pair.log lines 35-40 |
| All 5 proofs PASS, run in 109s on the real 5,378,429-event search set (this is the rerun against the current harness.py, see the harness-change row below; the original 113s run's log was overwritten when run_proofs.sh wrote the rerun to the same hardcoded path, and only this rerun log survives) | M | proofs_v1_pair.log line 43 |
| Checker (pair-trading-49) verdict on B2/B3: PASS, after two full review rounds (round 1: 14 findings -- missing label_gap filter, missing own-stated safety assert in build_folds, event-split assertion, fold report, per-fold degenerate drop, check_inputs, tie-break bias, vectorised hazard rows, proofs that couldn't fail; round 2: ~4 more -- proof 3's null mis-specification, proof 4's can't-fail variant, bootstrap performance, proof 5/6 minors). All fixed and re-verified against synthetic and real data | A | this session; no single log line, process note |
| B4 RSF feasibility: fold 7's full train set (3,979,894 x 1,093 IN columns), N_TREES_TEST=8 (= VM core count, one tree per core so fit_s approximates one tree's wall time), max_depth=8/min_samples_leaf=1, n_jobs=-1 | M | b4_rsf_feasibility.log lines 1-9 |
| Load (train+val+test, one combined load_features call): 219s; float32 matrix 17.4+4.6+1.4 = 23.4 GB; peak RSS 52.9 GB -- about 2.3x the matrix size, unexplained. Checker's hypotheses (arrow memory-pool retention across 1,093 sequential per-column read_table calls, or take()/cast() intermediate copies not yet freed): not tested further, per the brief's no-further-runs rule once a timing answer is in hand. This gap blocks MEMORY sizing for a bigger machine, not the timing floor below -- RSS was measured before the fit started, and swap was off (see the swap row), so it doesn't affect the 2,440s figure | M (RSS numbers); A (the gap is unexplained, flagged not investigated) | b4_rsf_feasibility.log line 11 |
| Fit (8 trees, max_depth=8, min_samples_leaf=1): started at the 256s mark, never printed a "fit done" line; killed by the shell `timeout 2700` (exit_code=124) at the 2,700s mark, i.e. ran about 2,440s without returning (the timeout clock started a few seconds before the script's own [t] clock). The second depth setting (unrestricted depth, min_samples_leaf=1000) was never reached | M | b4_rsf_feasibility.log line 12 + line 13 |
| Swap on the VM: off (`swapon --show` empty, `free -h` shows Swap 0B/0B/0B), checked by lookup, no reboot or rerun. Going over the machine's 62 GB would have been an OOM kill, not exit 124, so the 2,440s figure is not explained by swap thrashing | M | research/model/logs/b4_vm_swap.log |
| Per-fold train / train+val event counts (all 8 folds, from a cheap build_folds call, no fitting): fold 0: train 1,401,515 / train+val 1,817,955; fold 1: 1,742,072 / 2,253,971; fold 2: 2,100,263 / 2,719,307; fold 3: 2,451,459 / 3,186,700; fold 4: 2,816,283 / 3,660,540; fold 5: 3,205,004 / 4,142,395; fold 6: 3,595,542 / 4,624,265; fold 7 (base): 3,979,894 / 5,037,242 | M | research/model/logs/b4_fold_counts.log |
| Per-fold scale factors (checker's fix: fold 7 is the LARGEST fold, so x8 is not a valid lower bound -- RSF fit cost grows at least linearly with row count, so each fold is scaled by its own count relative to fold 7): sum_k(train_k)/train_7 = 21,292,032/3,979,894 = 5.350 (not 8); sum_k(train_k+val_k)/train_7 = 27,442,375/3,979,894 = 6.895, used for the refit term (which trains on train+val, not train alone) | A (arithmetic on the row above) | derived |
| RSF verdict (LOWER BOUND only, since fit() never returned -- assuming the 8 trees ran in parallel, one per core; CPU use was not logged, but the wall-time bound below still holds even if threads partly serialised): core-seconds/tree > about 2,440. base_fit_floor_h(n_trees,c) = 2,440 x n_trees / c / 3600. One fold's floor (grid search + refit on train+val, PREDICT EXCLUDED because it was never measured) = base_fit_floor_h x [grid_size x 5.350 + 6.895]; summed across all 8 folds via the per-fold scaling above. VM (8 cores): every (n_trees, grid_size) combination tried [50,100,200] x [1,4,9] gives a floor from 52h to 933h -- all far over 24h, STOP on the VM outright. A notional 64-core machine: floor is under 24h only for 50 trees/grid 1 (6.5h), 50 trees/grid 4 (15.0h), and 100 trees/grid 1 (13.0h); every other combination (50/grid 9 =29.1h; 100/grid 4 or 9 =30.0h/58.3h; 200 trees at any grid = 25.9h/59.9h/116.6h) has a FLOOR already over 24h, so those are definitively infeasible | A (arithmetic derived from the one measured lower bound and the per-fold scaling; not a measured runtime) | derived from the rows above |
| A floor under 24h does NOT show feasibility (checker's fix): predict cost is entirely unmeasured and excluded from every number above; the bound assumes linear-in-rows fit cost and perfect parallel scaling, both optimistic; the real run's true cost could be well above the floor. Separately, grid_size=1 (the 50-trees and 100-trees/grid-1 cases) is not a valid A4 run at all -- A4 requires the model's settings (trees, depth, leaf size) to be chosen on validation, which needs a real grid, not one ungridded setting | A | this session, applying A4's own rule |
| VERDICT: RSF is shown unable to finish in 24h on the VM at every setting tried. On a notional 64-core machine it is shown unable to finish at every combination except 50 trees with grid 4, which this measurement leaves unresolved (its 15.0h floor is a real grid, but excludes predict cost entirely, so it does not establish feasibility -- only that this bound doesn't rule it out). B4 stops here because the user's amendment closes B4 early, not because the brief's 24h gate fired -- whether that unresolved case counts as the gate's own STOP is a gate-verdict question reported to the user, not decided here. Options reported, not acted on: (a) drop RSF from this round's candidate list and proceed with logistic + boosted trees; (b) revisit RSF later with a much larger machine, fewer input columns, or a smaller grid (all user decisions) | A | this session |
| harness.py changed since the B2/B3 PASS (sha256 ee650f660ae9...) to the version used in the B4-RSF log and on disk now (sha256 c06484599c87...): ONLY load_features changed (checker's round-2 B4 findings) -- file resolution now built from IN rows only, with an explicit assert that every loaded (file,column) pair is an IN row (fixes beta/beta_stab resolving to the wrong dropped copy); the merge-based loader was replaced with a preallocated float32 matrix + positional pyarrow take(), returning (X, columns) instead of a DataFrame. None of the 5 proofs call load_features (grep-verified; they use load_search_events, build_folds, build_hazard_rows, score_fold, pooled_lift, day_block_bootstrap, check_inputs, assert_search_only only). Required receipt (checker's finding): B3 proofs rerun against the current harness.py anyway -- ALL 5 PASS, every number byte-identical to the original run (0.5919; 0.0889/0.0799; 0.0795 CI[0.0776,0.0816] 8/8; -0.0006 CI[-0.0025,0.0015] 3/8; 0 hazard mismatches; 14/14 broken-variant boundaries; 1 tie at the fold-0 cutoff; embargo drops 19,622/14,943; lift 0.044413), confirming the unrelated change broke nothing | M | research/model/logs/proofs_v1_pair.log (rerun, sha256 harness c06484599c87..., 109s, ALL PASS: True) |
| Process note: the GCP VM stopped under the user's account-wide usage-limit pause mid-run (not the VM's own 30-min idle-stop); on restart its ephemeral external IP changed (34.133.180.214 -> 35.239.235.170), which stalled SSH until `gcloud compute config-ssh` was rerun. A first launch attempt (bare ssh, no venv on PATH) failed instantly (python not found, exit 127) and left a stale "done" marker file that was cleared before relaunching correctly through scripts/gcp_run.sh (which activates the venv and marks the VM busy) | A | this session, not a data finding |

## [HL-MODEL1-B5] HL-MODEL1 B5 Step 1: measure first (no optimisation yet)
Code: research/model/b5_profile.py (sha256 633cfdf46b596f454de691e3ed0b01563f9fe76383e0ebbb4d85840dabdb6e27), research/model/run_b5_profile.sh. harness.py unchanged (sha256 c06484599c879d050f30af898aaf078f754266208f29f3a82c2580f51c75548a, same as B2-B4). Log: research/model/logs/b5_profile.log (840s total, exit_code=0). A crashed first attempt (own instrumentation bug, fixed, not a harness.py issue) is kept at research/model/logs/b5_profile_crash1.log.

| number | M/A | where |
|---|---|---|
| First VM attempt crashed in load_search_events: TypeError, os.path.basename() on a pandas-opened file handle | M | b5_profile_crash1.log |
| Root cause and fix: pq.read_table was patched process-wide and pandas' own pd.read_parquet (used by MF.open_version at startup) also calls it, with a different argument shape than load_features's own direct calls. Fixed by scoping the pq.read_table/pc.cast patch to only the duration of each load_features call (load_features_patched); re-verified locally against the real crash scenario before relaunch | A | this session, checker round 2/3 |
| Fold 7 COMBINED load_features (train+val+test, 5,348,896 events, 1,093 cols), run FIRST in the process (cold page cache for manifest_verify; the column reads ran warm, see the column_read row): wall 226.75s = manifest_verify 110.96s (cold, 180-220 MB/s on most files) + column_read 34.97s + cast 0.13s + row_order_assert 2.95s (first touch) + uninstrumented remainder 77.73s (to_pandas/factorize-or-to_numpy + the strided per-column matrix write, scales with row count) | M | b5_profile.log lines 13-23 |
| Fold 0 COMBINED load_features (train+val+test, 2,246,804 events, 1,093 cols), run after fold 7 had already warmed the page cache: wall 91.71s = manifest_verify 15.72s (warm, ~1,300 MB/s on every file) + column_read 35.03s + cast 0.08s + row_order_assert 2.05s (cache was cleared before this block) + remainder 38.82s | M | b5_profile.log lines 130-140 |
| column_read cost (~35s total across 1,093 columns) is STABLE across every block (34.97 / 46.17 / 35.73 / 35.51 / 35.03 / 35.27 / 35.55 / 35.73s across the 8 blocks) -- BUT this cannot be read as "CPU-decompression-bound, not disk-I/O-bound" (checker, round 1 of B5 review): load_features processes one file at a time, and within a file it runs row_order_assert, then MF.verify (which reads and hashes the WHOLE file), THEN that file's column reads -- so every column read in every block, including the "cold" fold-7 combined block, ran immediately after its own file had just been pulled into the page cache by verify. The run cannot separate decompression time from cold-disk time; all 8 blocks' column reads are warm-cache reads. ~35s is the warm read+decompress cost of 1,093 full columns; the cold-read cost is not measured. What IS solid: every single pq.read_table call returns rows_returned = 6,697,756 (the file's full row count) regardless of how many of the requested event_ids are in it or which fold/block is running -- the full column is decompressed before any take-by-position, on every call, every time | M | b5_profile.log lines 13-238 (rows_returned line of every block; the 8 column_read sums above); harness.py:174-181 (verify happens once per file, immediately before that file's column loop) |
| Separate-vs-combined load_features comparison, read with the cache-state caveat: fold 7 (combined ran first, cold; separate ran second, partially warmed by the combined call) wall 292.66s (separate) vs 226.75s (combined), manifest_verify 73.41s vs 110.96s -- NOT a clean comparison, confounded by cache warmup order (noted in the log itself). Fold 0 (both combined and separate ran after fold 7 had fully warmed the cache -- a clean, matched comparison): wall 204.81s (3 separate calls) vs 91.71s (1 combined call), 2.23x; manifest_verify 47.45s vs 15.72s, 3.02x -- this is the uncontaminated reading, and it directly confirms the brief's named concern: loading train/val/test as 3 separate calls pays ~3x the manifest_verify cost of 1 combined call, because MF.verify re-hashes every group file on every load_features call with no caching | M | b5_profile.log lines 123-124, 240-241 |
| Inside load_features itself, the fold-7 combined load's peak equals its own starting RSS plus the matrix, with no measurable extra: rss_before 1.49 GB + X.nbytes 23.39 GB = 24.88 GB vs measured hwm_this_block 24.48 GB (peak is AT or slightly BELOW the naive sum, not above it). The same holds in every one of the 8 blocks (checked all 8: fold7.separate.train 1.55+17.40=18.95 vs hwm 18.77; .val 1.63+4.62=6.25 vs 6.20; .test 1.68+1.36=3.04 vs 3.01; fold0.combined 1.64+9.82=11.46 vs 11.30; fold0.separate.train 1.60+6.13=7.73 vs 7.72; .val 1.61+1.82=3.43 vs 3.42; .test 1.64+1.87=3.51 vs 3.47 -- every block's measured peak is within 0.01-0.40 GB of, and never above, baseline+matrix). B4's 52.9 GB peak RSS (vs the 23.4 GB matrix, "2.3x unexplained") is therefore a REAL process peak (ru_maxrss is the process's true high-water mark up to the moment it was printed, not an artifact) that did NOT happen inside load_features -- it happened somewhere else in that process. B4's only other work before that print was startup (load_search_events, which merges the full 6,697,756-row events/labels tables, and build_folds); the X_train/X_val/X_test slices are views, not copies, so they add nothing. B5 Step 1 did not measure startup memory (the first clear_refs call happens AFTER load_search_events/build_folds already ran, and fold 7's 1.45 GB baseline is AFTER whatever startup used was freed) -- so the brief's "explain the memory gap first" is NOT YET MET. The remaining candidate (load_search_events/build_folds) is unmeasured; whether to run a startup-memory measurement is a second run, put to the planner rather than run on our own initiative | M (the 8 blocks' peak-vs-baseline+matrix numbers; B4's 52.9GB figure); A (that the gap must therefore be in startup, by elimination) | b5_profile.log line 13 and the corresponding line of each of the other 7 blocks; B4's NUMBERS.md [HL-MODEL1-HARNESS] row "Load (train+val+test...): peak RSS 52.9 GB" |
| Arrow's own memory pool stays small throughout every block (pool_max_gb = 0.553 GB in every one of the 8 blocks; pool_after_gb -- sampled at the start and end of each block's column reads -- ends at 0.077 GB or less) -- RULES OUT "Arrow pool retention across the ~1,093 sequential per-column reads" as a cause of elevated RSS. The ~23.4 GB lives entirely in the plain numpy float32 matrix load_features preallocates and writes into directly, which is not Arrow-pool-managed memory | M | b5_profile.log line 13 (pool_max_gb) in every block |
| retained_gb (= VmRSS after del X; gc.collect() minus VmRSS before the block started) is ~0 in every block (0.06 / 0.08 / 0.06 / 0.00 / -0.04 / 0.00 / 0.03 / 0.00 GB, the negative value being measurement noise) -- RULES OUT "memory freed but held by the allocator" across a load_features call: deleting X and running gc.collect() returns essentially all of it to the OS every time | M | b5_profile.log line 13 (retained_gb) in every block |
| row_order_assert's existing cache (H._ROW_ORDER_CHECKED) works as designed: first call per file pays the real cost (2.05-2.95s across 15 files, cleared once per fold in this script); every later call in the same fold hits the cache (cached hits 15/15 for val and test in both folds) at ~0.00s. This is the OPPOSITE of manifest_verify, which has NO such cache and re-pays its cost on every single call regardless of whether the same file was just checked -- the asymmetry is itself evidence for the B5 "verify once per process" candidate | M | b5_profile.log lines 39, 68, 95, 122, 156, 185, 212, 239 |
| cast is cheap everywhere (0.05-0.14s total across 1,091 calls per block) -- the real cost inside the per-column loop is the read (decompression) and the uninstrumented remainder (to_pandas/factorize for the 2 string ticker columns, to_numpy for the rest, and the strided write into the preallocated matrix), not the numeric cast itself | M | b5_profile.log lines 20, 49, 76, 103, 137, 166, 193, 220 |
| build_hazard_rows (full search set, 5,378,429 events): 1.17s, 88,797,506 hazard rows, VmRSS 1.64 -> 3.11 GB. score_fold (311,654 events, random dummy scores): 89.3ms. day_block_bootstrap (2,000 resamples, A5's level): 0.68s. Hazard-row build and scoring are NOT a bottleneck -- essentially all of Step 1's cost is in load_features | M | b5_profile.log lines 244, 246-247 |
| User-approved follow-up run (separate script, b5_profile_startup.py, sha256 373972df7c2f3f405ef2c3df907c95816b902d1aab96d9b9772c2bc35322ec2a; harness.py unchanged, no instrumentation): startup (load_search_events + build_folds) peaks at ru_maxrss = 1.80 GB total (load_search_events own VmHWM 1.62 GB over 13.55s / 5,378,429 events; build_folds own VmHWM 1.80 GB over 16.84s / 8 folds). This is NOWHERE NEAR B4's 52.9 GB -- startup does not explain the gap on its own. b5_profile.py's main Step 1 run already executed B4's exact sequence in one process -- startup, then the fold-7 combined load_features call, same harness.py sha -- and its fold-7 block's VmHWM (24.48 GB) is an absolute process figure that already includes whatever stayed resident after startup (that block's own rss_before was 1.49 GB). So the SAME sequence (startup then fold-7 combined load) peaks at about 24.5 GB in total, not ~26 GB on top of startup (that would double-count the resident memory already inside the 24.48 GB figure). B4's 52.9 GB is NOT reproduced by the same code and sequence; the cause is UNEXPLAINED. Stopping here -- no further measurement run on this without the planner/user | M (the 3 startup numbers; 24.48 GB from b5_profile.log line 13); A (the same-sequence reading across two runs; unexplained) | b5_profile_startup.log (all lines); b5_profile.log line 13 |

Checker (Code Checker) verdict: FINAL PASS, 2026-10-27, after 2 review rounds plus 2 fix-ups on this section (round 1: 2 blocking -- the ru_maxrss/overstated "measurement artifact" framing on the B4 gap, and the column_read cache-warmth inference; round 2: 1 blocking -- double-counted the startup-run follow-up's ~26GB estimate against the already-inclusive 24.48GB figure) and a crash-then-fix cycle on the script itself (global pq.read_table/pc.cast patch broke on pandas' internal parquet reads at startup; fixed by scoping the patch to the duration of each load_features call only). The 52.9 GB vs 23.4 GB memory gap from B4 remains UNEXPLAINED after both this run and the user-approved startup-only follow-up; next step on this is the planner/user's call, not decided here. No optimisation was done in this step, per the brief's own rule.

### B5 Step 2 (i): bitwise equivalence on the current 1,093-column list
Code: research/model/harness.py (sha256 4e1fb5dcd75cb1265cf743feb5da838e74d5e7595dccda0524ad770eeb522a4f), research/model/b5_equivalence_step2.py (sha256 7467f87871a31b492844601b58ef4bc8df30a2829dffda774cc249364b08e204), research/model/run_b5_equivalence_step2.sh. Compared against a frozen snapshot of harness.py at commit 955469b (sha256 c06484599c879d050f30af898aaf078f754266208f29f3a82c2580f51c75548a), deleted after this step passed (git keeps 955469b; never committed as a parallel file). Log: research/model/logs/b5_equivalence_step2.log (1553s, exit_code=0, 26/26 checks PASS).

| number | M/A | where |
|---|---|---|
| Scope of the code change, confirmed by direct diff against commit 955469b before any proof was written: only load_features (3 changes: MF.verify cached per process keyed to the MANIFEST.json sha, per-file reads in a thread pool, ticker_a/ticker_b mapped to a fixed sorted(coins.csv) code instead of per-call pd.factorize), 2 new module-level helpers (_verify_once, _coin_code_map), and 1 new function (load_fold_features). build_folds, load_search_events, score_fold, day_block_bootstrap, build_hazard_rows, check_inputs, assert_search_only and every date/fold constant are byte-identical to 955469b | A | diff against 955469b, independently confirmed by the checker; the shas in log lines 1-4 |
| PROOF 1 (every non-ticker column bitwise identical OLD vs NEW, np.array_equal equal_nan=True + same dtype): PASS on fold 7 (1,091 columns, n=5,348,896 combined train+val+test) and fold 0 (1,091 columns, n=2,246,804) | M | log lines 13, 32 |
| PROOF 2a (NEW ticker_a/ticker_b match an independently-computed sorted(coins.csv) ground truth, AND match a_coin_code/b_coin_code read directly from g4.parquet): PASS, both legs, both folds (4 checks per fold, 8 total) | M | log lines 15-18, 34-37 |
| PROOF 2b (OLD's per-call factorize codes and NEW's fixed codes induce the SAME partition of rows -- every old-code group maps to exactly one new-code group and vice versa, even though the code VALUES differ by construction): PASS, both legs, both folds | M | log lines 19-20, 38-39 |
| PROOF 2c (ticker_a/ticker_b null count in the tested ids): 0/0, both folds -- explains why OLD's factorize-assigned -1-for-null code can never arise here | M | log lines 14, 33 |
| PROOF 3 (load_fold_features -- the new "load each fold once" helper -- bitwise identical to 3 separate load_features calls, ALL columns including ticker since both sides use the same new code): PASS, both folds, no bad columns | M | log lines 26, 45 |
| PROOF 4a (MF.verify called 0 times on 2 further load_features calls after a warm-up call, i.e. verify-once-per-process works): PASS, 0 actual calls | M | log line 50 |
| PROOF 4b (failing variant: after clearing the cache, the SAME counter reads the real per-file count, not 0 -- rules out a dead counter): PASS, 15/15 | M | log line 52 |
| PROOF 4c (failing variant: a corrupted cached manifest sha makes the next load_features call for that file RAISE, not silently trust a stale verify): PASS | M | log line 54 |
| BROKEN VARIANT 1 (columns_match, shared by PROOF 1 and PROOF 3, catches one changed cell in a non-ticker column of a synthetic matrix): PASS, correctly isolates the one tampered column | M | log line 8 |
| BROKEN VARIANT 2 (a tampered coin-code map, shifted +1 on the MOST FREQUENT ticker_a actually present in the tested ids -- ACE, 25,541 rows -- makes PROOF 2a's ground-truth check FAIL as designed): PASS | M | log lines 55, 57 |
| Peak memory (VmHWM, reset via /proc/self/clear_refs before each proof, not a lifetime high-water mark): fold 7 PROOF 1+2 block 48.54 GB, fold 7 PROOF 3 block 48.53 GB; fold 0 PROOF 1+2 block 22.25 GB, fold 0 PROOF 3 block 22.26 GB -- all comfortably under the VM's 62 GB, no swap. (Checker's round-2 finding: the first version of this script let fold 7's X_old/X_new, 23.4 GB each, survive into proof_3's own 4 more full-size matrices -- ~94 GB, an OOM kill. Fixed by deleting each proof's matrices and gc.collect() before returning; only ids/small frames survive into main().) | M | log lines 21, 27, 40, 46 |
| old_load_s / new_load_s (fold 7: 250.3 / 103.8; fold 0: 127.6 / 36.4) are CACHE-BIASED, INFORMAL ONLY, never a before/after speedup result -- NEW always ran immediately after OLD had just warmed the page cache for the exact same files and columns. The real before/after timing table, with matched cache states, is Step 3's job | A | log lines 11, 30 |
| Every log header in this run (and in B5 Step 1's logs) carries a STALE git_head (2c7372d, 32 uncommitted paths) from research/dataset/GIT_STATE.json, which was not refreshed to the actual HEAD (f43f451) before this run. The receipts rest on the file sha256 values printed in the same header lines, not on git_head, so this does not weaken any PASS above -- flagged to the planner as a broken refresh step, not fixed inside B5 (out of scope, unasked) | A | log line 5; this session |

Checker (Code Checker) verdict: FINAL PASS, 2026-10-27, after 2 review rounds (round 1: 3 blocking -- verify-once must key on the MANIFEST.json sha and assert it on later calls with a failing variant, PROOF 1 and PROOF 4 needed broken variants, the ticker-tamper broken variant had to use a coin actually present in the tested ids -- plus 4 minor; round 2: 1 blocking -- an OOM risk from fold 7's matrices surviving across proofs) and 1 tag fix on this section. Step (ii), the input-list revision dropping a_coin_code/b_coin_code, is a separate commit and review.

### B5 Step 2 (ii): input-list revision, a_coin_code/b_coin_code dropped as duplicate_dropped (1,093 -> 1,091)
| number | M/A | where |
|---|---|---|
| a_coin_code, b_coin_code (g4.parquet) flipped IN->OUT, category duplicate_dropped. inputs_v1_pair.csv: 1,195 rows unchanged, IN 1,093->1,091, OUT 102->104. New sha256 91cb311c74a2970144e9e2656faf71acce75c422dcf0c404512eb0560a2c0bcf (was bb2721ee...) | A | csv counts and sha, independently confirmed by the checker |
| B1's own duplicate audit found this bijection over the full IN set at B1 time (ticker_a<->a_coin_code and ticker_b<->b_coin_code, both directions 1:1) (M, dup_audit_v1_pair.log lines 9-10). B5 Step 2 (i)'s ticker-encoding fix makes ticker_a/b's LOADED values numerically equal to a_coin_code/b_coin_code on fold 7's and fold 0's tested search ids, and induce the same row partition as B1's bijection on those ids (M, PROOF 2a/2b, b5_equivalence_step2.log) -- full-unit equivalence rests on B1's bijection itself, not on PROOF 2a/2b being run over all 6,697,756 rows. This is B1's existing rule finally able to fire (ticker was a string at B1 time, so its numeric/affine test could not), not a new or changed rule | M (the two log citations above); A ("finally able to fire" characterisation) | dup_audit_v1_pair.log lines 9-10; b5_equivalence_step2.log PROOF 2a/2b |
| Tie-break: events.parquet precedes g4.parquet in B1's group order, so events.parquet/ticker_a, events.parquet/ticker_b are kept; g4.parquet/a_coin_code, g4.parquet/b_coin_code are dropped. No new script or VM run for this step -- both receipts already existed | A | docs/prompts/HL_MODEL1_REVERTER_MODEL.md line 135 |

Checker (Code Checker) verdict: FINAL PASS, 2026-10-27, after 1 review round (1 blocking -- the csv reason text overclaimed equivalence on every one of the 6,697,756 rows when PROOF 2a only tested fold 7's and fold 0's search ids directly; full-unit equivalence correctly rests on B1's own bijection, logged at B1 time, not on this proof -- plus 3 tag fixes).

### B5 Step 2 (iii): cached IN-matrix, built once on the revised 1,091-column list
Code: research/model/harness.py (sha256 423328afc950252fe37d5fbc7fb4c25d97475b36abe3860542357e5481ce56c7, additions only -- load_features_cached, load_fold_features_cached, _cache_info, CACHE_FORMAT -- nothing in the Step 2 (i)-proven path touched), research/model/build_cache_v1_pair.py (sha256 2cc8ac0dc984738e2ba93e3067c44c8e6f09b918e8f0e690d4176c2a53a5af46), research/model/run_build_cache_v1_pair.sh. Cache: research/datasets/model_cache/ivq_pair_v1_1091.npy (29.23 GB) + its manifest (never synced to the laptop -- lives under research/datasets/, excluded from scripts/gcp_run.sh's sync both ways). Log: research/model/logs/build_cache_v1_pair.log (started 2026-10-27T22:15:05Z, 1185s, finished ~2026-10-27T22:34:50Z, exit_code=0, 7/7 checks PASS). A first attempt (started 2026-10-27T21:59:47Z, OOM-killed by the kernel at 2026-10-27T22:09:29Z UTC per dmesg, exit_code=137, not a timeout) is kept at research/model/logs/build_cache_v1_pair_crash1.log.

| number | M/A | where |
|---|---|---|
| First attempt OOM-killed: a genuine kernel OOM kill (not a timeout), anon-rss 64.97 GB at the moment of the kill, inside the fold-7 equivalence block (both calls' check_inputs lines printed, then nothing) | M | build_cache_v1_pair_crash1.log; build_cache_v1_pair_crash1_dmesg.log |
| Fix (cause not established): the del X; gc.collect() diagnostic after the 29.2 GB build array only ever printed VmHWM (a high-water mark that cannot drop once set), so "freed cleanly" was asserted, never verified by a number -- fixed to reset (clear_peak_rss) and print the actual current VmRSS. The rerun shows the build array IS freed (0.95 GB, below). On that basis the first run's fold-7 block should have needed about 47 GB of anon memory (X_cache plus X_fresh, 23.3 GB each; the mmap pages behind X_cache are file-backed, not anon) -- the kill came at 64.97 GB anon, leaving about 18 GB UNEXPLAINED. Not chased further (same honest framing as Step 1's 52.9 GB gap). Independent of that gap, the fold-level equivalence check no longer holds X_cache and X_fresh at once regardless -- it now compares in chunks of 500,000 rows, peak 11.9 GB, removing the exposure whatever the actual cause was | A | this session, applying the checker's round-2 findings |
| On the rerun, the fixed diagnostic reads VmRSS = 0.95 GB after del X + gc.collect -- well under the ~5 GB tripwire, confirming the 29.2 GB build array is freed cleanly on this run | M | build_cache_v1_pair.log line 15 |
| Full build: 6,697,756 rows x 1,091 cols, load_features call 131.2s, X.nbytes=29.23 GB, VmHWM 30.49 GB (= baseline + matrix, no extra, same finding as Step 2 (i)/B5 Step 1); np.save 124.1s; disk free before save 49.2 GB (>= the 34.6 GB needed, asserted) | M | log lines 12-14 |
| Manifest: cache_sha256 bd5dc2549374d0a80c8b042425e34119289b17b753a49213ac28c1831c6ca544, v1_manifest_sha256 ecc630c38c4b5cff50c11e9b41b4651a2017e703f1ae7fbb9d0800dcd06fd837, inputs_sha256 91cb311c74a2970144e9e2656faf71acce75c422dcf0c404512eb0560a2c0bcf, coins_sha256 1f34fce7beb0dcbcae0c306eca34ea69f67dbcc48466ca191a746abb10b6e333, cache_format float32_fixed_coin_codes_v1 -- all four checked by _cache_info() before the cache is ever trusted | M | log lines 5-8, 16 |
| Equivalence (chunked, 500,000 rows/chunk): load_features_cached vs load_features, byte-identical on every chunk, both folds -- fold 7 (5,348,896 rows, 11 chunks) PASS, fold 0 (2,246,804 rows, 5 chunks) PASS. Memory: fold 7 rss_before 2.25 GB / VmHWM_this_block 11.89 GB; fold 0 rss_before 1.83 GB / VmHWM_this_block 11.81 GB -- both far under the VM's 62 GB, confirming the chunking fix | M | log lines 40-41, 54-55 |
| load_fold_features_cached shape check (NOT a full-content comparison -- the split is the same train/val/test position arithmetic Step 2 (i) PROOF 3 already proved for the parquet-side load_fold_features, and load_features_cached's full content is exactly what the chunked check above proves on these same ids): fold 7 shapes (3,979,894/1,057,348/311,654 x 1,091) match exactly; fold 0 shapes (1,401,515/416,440/428,849 x 1,091) match exactly | A (the "content is covered elsewhere" reasoning); M (the shape numbers themselves) | log lines 43, 57 |
| Broken variants: (a) arrays_match (shared by the real fold checks) catches one changed cell in a synthetic 2x2 array -- PASS; (b) a stale inputs_sha256 makes _cache_info() report invalid, not raise -- PASS; (c) a tampered cache_sha256 makes _cache_info() RAISE, not silently trust it -- PASS. (b) and (c) ran against a temporary CACHE_DIR with a symlinked .npy (never copies the 29 GB file); the real manifest on disk was never touched | M | log lines 9, 58-59 |
| git_head in this log (19adc081a8ba71d56bcf5064c110d720b2cd8a77) equals the actual HEAD -- the gcp_run.sh GIT_STATE.json refresh (committed separately, 19adc08) is confirmed working | M (log line 8); A (HEAD equality, confirmed independently by the checker at sync time) | log line 8 |

Checker (Code Checker) verdict: FINAL PASS, 2026-10-27, after 1 review round (3 fixes: the "root cause" framing was overstated -- the VmHWM-only diagnostic was shown to hide the memory state, not to cause the OOM, and an ~18 GB gap stays unexplained; the dmesg evidence was cited but not saved as a file, fixed by saving build_cache_v1_pair_crash1_dmesg.log; a tag fix on the git_head row). The virtio_balloon "Out of puff" lines found in the same dmesg window are recorded as adjacent context only, not drawn into any conclusion.

### B5 Step 2 (iv): B3 proofs rerun on the revised 1,091-column list
| number | M/A | where |
|---|---|---|
| proofs_v1_pair.py rerun against harness.py 423328af... and inputs_v1_pair.csv 91cb311c... (1,091 IN), no code changes to either proofs_v1_pair.py or run_proofs.sh. Diff against the committed log (955469b) is exactly 6 lines: the 2 shas, git_head+pid, load time (6s->17s, page-cache variance), check_inputs's column count (1,094->1,092, expected: 1,091 IN + 1 planted), and total wall (109s->222s, not chased, not a result). Every actual proof number is byte-identical: leak lift 0.5919; planted/null lift 0.0889/0.0799/0.0795 CI[0.0776,0.0816] 8/8 and -0.0006 CI[-0.0025,0.0015] 3/8; 0 hazard mismatches, 14/14 broken-variant boundaries; all 3 proof-5 raises plus the monkeypatched-off non-raises; proof 6's 1 tie / 19,622 / 14,943 / 0.044413. ALL PASS: True both before and after | M | research/model/logs/proofs_v1_pair.log; `git diff` against the 955469b version |

Checker (Code Checker) verdict: FINAL PASS, 2026-10-27 -- git diff independently confirmed exactly 6 lines changed, all expected; every proof number unchanged; header shas and git_head verified against the files and HEAD.

### B5 Step 2: hazard rows without copying features -- the per-event logistic core
Code: research/model/hazard_logistic.py (sha256 be657a4ca3d33ec94ae29a1a9132b61ea47966a46f5adedfddc2d34fdd028e58) -- the shipped `hazard_nll_grad`, which S1 imports. research/model/b5_hazard_logistic_proof.py (sha256 77eb6a2813070697caea6da48a4fc61ccc1afb5dc1fc94c6f2c081bffb0dbbd7). Log: research/model/logs/b5_hazard_logistic_proof.log (183s, exit_code=0, 4/4 PASS). A first real-data attempt failed PROOF 2 under the solver's default stop settings and is kept as research/model/logs/b5_hazard_logistic_proof_fail1.log.

| number | M/A | where |
|---|---|---|
| PROOF 1 (NLL and both gradients match the naive expanded-row baseline EXACTLY at 5 random weight vectors, 3,000-event smoke subset): PASS, max diffs 5e-11 to 2e-10 (grad_w), 1e-13 to 1e-12 (grad_b) | M | log lines 13-18 |
| Broken variant (hazard_nll_grad's own break_intercept=True skips the step-intercept add): makes the exact-match check FAIL as designed (naive nll 104357.37 vs broken 105660.29) | M | log line 19 |
| PROOF 2 (both fits optimised with tight L-BFGS-B settings -- ftol 1e-15, gtol 1e-10, maxiter/maxfun 15,000 -- per the planner's ruling after the first attempt's default-stop failure): both converged (naive 345/15000 iters, shipped 303/15000); |nll diff|=1.67e-09, max|coef diff|=9.31e-06, both under the stated 1e-4 -- PASS | M | log lines 20-21, 29-30 |
| No separation on the real smoke subset: every one of the 20 hazard steps has >=27 positive-label rows (label=1 counts [33,66,63,66,65,71,46,72,48,61,58,45,46,39,40,41,36,42,33,27]) -- the first attempt's failure was solver convergence precision on an unstandardised fit, not a structural non-identifiability, confirmed by a free local synthetic check (toy data with several zero-positive steps showed the SAME nll-matches-coefficients-don't pattern, driven by those steps' intercepts having no finite optimum) before the real rerun | M (real-data counts); A (the convergence-not-separation diagnosis) | log line 28; this session's synthetic check |

Checker (Code Checker) verdict: PASS, 2026-10-27.

### B5 Step 2: boosted-tree report (no code -- a written finding per the brief)
No model fit, no run. Memory numbers are arithmetic on already-measured counts (the full search set's event and hazard-row counts, measured in B5 Step 1/B2); the library-capability claims are LightGBM's own documented, well-known design (histogram-based training on bin indices), not something this session tested.

| number | M/A | where |
|---|---|---|
| Full search set: 5,378,429 events -> 88,797,506 hazard rows (16.51 rows/event average), 1,091 IN columns (current list) | M | research/model/logs/b5_profile.log ("build_hazard_rows: 5,378,429 events -> 88,797,506 hazard rows"); research/model/inputs_v1_pair.csv |
| Memory of the FULL (event x step) hazard matrix at full data, by dtype, at 1,091 feature columns (no step column): float64 775.0 GB; float32 387.5 GB; float16 193.8 GB; uint8 (binned, max_bin<=256) 96.9 GB. These are the RAW-ARRAY figures, superseded by the row below once LightGBM's own binned store is accounted for; kept for scale comparison only | A | arithmetic: 88,797,506 rows x 1,091 cols x bytes/value |
| What LightGBM actually does, corrected (checker's finding): the Python API DOES accept a virtual, chunked dataset -- `lgb.Sequence` (LightGBM >= 3.3), an object with `__getitem__`/`__len__` that LightGBM reads in BATCHES, binning from a sample (`bin_construct_sample_cnt`) and pushing rows chunk by chunk. The full raw (hazard-row x column) array never has to exist at once; only LightGBM's OWN binned store has to fit in memory. The row-count cost of the hazard expansion is still not avoidable the way the B5 logistic core avoids it (each hazard row has its own gradient/hessian, so no row can be collapsed) -- but the memory wall is about the BINNED store, not a raw materialised array | A (LightGBM's documented `lgb.Sequence`/`Dataset`/`max_bin` design, not tested here) | LightGBM docs: `Sequence`, `Dataset`, `max_bin`, `bin_construct_sample_cnt` |
| Memory of LightGBM's own binned store (the real limit, ~1 byte/feature/row at the default max_bin<=256, for the FIT rows only -- 1,092 columns: the 1,091 inputs plus the step index itself, A3's "step index as an input"): fold 7's train set alone (3,979,894 events, ~65,707,786 hazard rows) ~71.75 GB; fold 7's refit on train+val (5,037,242 events, ~83,164,531 hazard rows) ~90.82 GB; full search set (5,378,429 events, 88,797,506 hazard rows) ~96.97 GB. All three are over the VM's 64 GB, plus the gradient/hessian arrays (4-8 bytes/row, small by comparison) on top | A | arithmetic: hazard-row counts (B5 Step 1/B2, b5_profile.log) x 1,092 cols x 1 byte; refit row count scaled by the same 16.51 rows/event average |
| A coarser `max_bin` (<=15, 4-bit packing) would roughly halve the binned-store memory above -- this is a MODEL-QUALITY trade-off (coarser histograms), not something to apply unilaterally; it would go to the user through the planner if it were ever proposed | A | LightGBM docs: `max_bin` |
| The practical construction route matching the brief's own suggestion ("binning once at event level and expanding the uint8 bins rather than float32 values"), updated for `lgb.Sequence`: bin the EVENT-level matrix ONCE to uint8 (6,697,756 events x 1,091 cols x 1 byte = 7.3 GB total -- cheap, same scale as the existing float32 cache from Step 2 (iii) but 4x smaller), keep it as the backing store for a `lgb.Sequence` whose `__getitem__` looks up each requested hazard row's event position and appends the step value on the fly. LightGBM then pulls rows in small batches (`bin_construct_sample_cnt` for its initial sample, then training batches) -- NO hazard-row-level array, fold-sized or otherwise, is ever materialised transiently. This solves the TRANSIENT-materialisation problem completely; it does NOT solve the RESIDENT problem in the row above -- LightGBM's own binned store for the rows it is training on (71.75-96.97 GB, fold-7-train to full-data) still has to fit in memory during training, regardless of how the rows were fed in | A | LightGBM docs: `Sequence` |
| Implication for sizing (feeds B4's sizing spec, the next step after B5, per the brief's own note -- "not part of B5"): the transient-materialisation problem has a real, documented answer (`lgb.Sequence`); the RESIDENT-memory problem does not -- LightGBM's own binned store for fold 7's train set alone (~71.75 GB) already exceeds the VM's 64 GB, and the full-data refit (~90.82-96.97 GB) is further over. A bigger machine, a smaller IN column count, a coarser max_bin (quality trade-off, user decision), or training on a subset of folds at a time would need to be part of any boosted-tree sizing decision, same as the planner's standing options for the already-parked random survival forest | A | this session's own reasoning from the numbers above |

Checker (Code Checker) verdict: PASS, 2026-10-28, after 1 blocking fix (a factual error claiming LightGBM has no chunked/virtual dataset mechanism -- it does, `lgb.Sequence` -- which changed the stated reason for the memory wall from a transient-materialisation problem to LightGBM's own resident binned-store size; the conclusion that boosted trees exceed the VM's 64 GB stands, for the corrected reason).

### B5 Step 3: before/after on fold 7 (matched cache states), equivalence evidence, memory at full data -- STOP, report
Code: research/model/b5_step3_matched_comparison.py (sha256 3e0b8e50774c4602378ea5a8c679a3f601b6c292c7da8fc206302902275f6416). Log: research/model/logs/b5_step3_matched_comparison.log (443s, exit_code=0). OLD = the committed pre-B5-Step-2 harness (git show 955469b, sha256 c06484599c879d050f30af898aaf078f754266208f29f3a82c2580f51c75548a), a transient snapshot deleted after this run, never committed.

| number | M/A | where |
|---|---|---|
| Before/after on fold 7 (5,348,896 events), BOTH on the same warm page cache (one shared throwaway warm-up call) and BOTH paying manifest_verify fresh (NEW's own verify-cache was explicitly cleared before its timed call, so this is not biased by NEW's own optimisation getting a free pass) -- wall time: OLD 137.17s, NEW 63.94s, 2.15x | M | log lines 12, 14 |
| OLD's full stage breakdown (OLD is single-threaded, not affected by the instrumentation bug below): manifest_verify 15.80s, row_order_assert 2.34s, column_read 37.10s, cast 0.14s, remainder 81.79s (sums to the 137.17s wall time) | M | log line 12 |
| NEW's stage breakdown is DROPPED from this table (checker's ruling): the instrumentation's nested-call tracker (_DEPTH, a single global int) is not thread-safe, and NEW's load_features processes its 15 files via a real thread pool -- concurrent threads racing on the same counter mis-tag most top-level calls as "nested," which get excluded from the stage sums. Confirmed with a clean local repro (15 concurrent calls, synthetic data, no harness.py involved): 14 of 15 wrongly tagged, reported sum 0.054s vs true work 0.75s -- the same signature as NEW's logged manifest_verify=0.00s. This is a bug in THIS profiling script only; harness.py itself is not affected, and the wall-clock numbers above (measured outside any of this instrumentation) are not affected either | A | this session's diagnosis; local repro (not project data) |
| NEW's third call (own verify-cache already warm, a within-process repeat) came out SLOWER than its first call: 88.37s vs 63.94s. Reported as observed; not chased further, and no within-process-caching benefit is claimed from it (the opposite of what caching should show -- likely noise or a second instrumentation-related artifact, not investigated) | M (the number); A (that it's unexplained, not investigated further per the checker's ruling) | log line 16 |
| Equivalence evidence (summary, already committed in earlier Step 2 sections, not re-run here): Step 2 (i)'s 26/26 checks PASS (bitwise-identical output except the one intended ticker fix, both proven against an independent ground truth and against each other's row partition); Step 2 (iii)'s 7/7 checks PASS (the cached IN-matrix byte-identical to load_features, chunked to avoid the memory risk that caused one crash, fixed and reconfirmed); Step 2 (iv)'s B3 proofs rerun, every number unchanged except the expected 1,094->1,092 column count | M | NUMBERS.md [HL-MODEL1-B5] Step 2 (i), (iii), (iv) sections |
| Memory each model needs at full data: LOGISTIC (the per-event hazard core, B5 Step 2) uses the existing cached IN-matrix (29.23 GB float32, all 6,697,756 events x 1,091 columns, already built and memory-mapped -- Step 2 (iii)) plus small hazard-row bookkeeping (event position, step, label only, no feature replication -- tens of millions of small integers, not hundreds of GB) plus small per-event/per-step gradient accumulators. Expected to fit the VM's 64 GB even per-fold (fold 7's own feature slice is 23.34 GB, per this run's X.nbytes) -- but S1's own preprocessing (a standardised copy, missing indicators, coin one-hots, per R8) hasn't been measured; S1 Step 1 measures peak RSS. BOOSTED TREES (Step 2's tree report) need LightGBM's own binned training store, ~71.75 GB for fold 7's train set alone up to ~96.97 GB for a full-data refit -- over the VM's 64 GB at every scale checked, regardless of `lgb.Sequence` avoiding a separate materialised array (the RESIDENT store during training is still the wall, not a transient copy) | M (the 29.23 GB cache size, fold-7's 23.34 GB slice); A (the rest: derived from Step 2's own numbers, not separately measured here) | research/datasets/model_cache/ivq_pair_v1_1091.manifest.json (cache_sha256 bd5dc254...); NUMBERS.md [HL-MODEL1-B5] tree report section; b5_step3_matched_comparison.log line 12/14 (X.nbytes) |
| B5 STOPS here, as the brief asks. This feeds the B4 sizing spec (logistic + boosted trees, on the optimised code), which is the NEXT step, not part of B5 -- the AWS machine proposal for that still needs the user's yes, through the planner | A | this session, per the brief's own Step 3 instruction |

Checker (Code Checker) verdict: PASS, 2026-10-28, after 1 wording fix ("comfortably fits" -> "expected to fit; S1 Step 1 measures peak RSS" on the logistic memory row, since S1's own preprocessing hasn't been measured yet). B5 CLOSED.

## [HL-MODEL1-S1] Sizing: GCP threading, then the user-approved AWS r7i.16xlarge probe (3 attempts) -- STOP, report

GCP sizing (threaded exact kernel, S1 review round 5): hazard_nll_grad threaded across event-row chunks (ThreadPoolExecutor, same chunk boundaries, same sequential summation order as the un-threaded version -- bit-identical, re-proven by rerunning b5_hazard_logistic_proof.py, still 4/4 PASS) on the GCP VM's 8-vCPU slice (a slice of its host's memory bandwidth, which is why 4->8 threads barely moved the needle there). Fold 7 full-scale was never re-run on this threaded version on GCP; the "~26s/eval" figure used throughout this entry is ESTIMATED, not measured -- the old (un-threaded) probe's own measured ~67s/eval divided by the threaded 300k-event local benchmark's 2.6x speedup, i.e. 67/2.6 (tagged A below, not M). A float32 "fast path" (hazard_nll_grad_fast) was tried first, proven bit-exact-adjacent on objective/KKT but REJECTED by the planner after its predictions diverged beyond the stated tolerance on real smoke data at both grid points tested -- deleted entirely, no parallel path left in the code (git history only).

AWS probe (user-approved 2026-10-28, "a test of about an hour on one large AWS machine, likely under $10"; the direct run-instances/terminate calls needed the user's own approval in-session each time, separate from the planner's go-ahead, since Claude Code's own safety classifier blocks real-world AWS actions by default): r7i.16xlarge spot, ap-northeast-1 (Tokyo), one-time, hl-build2-ec2 instance profile (its S3 policy has GetObject+PutObject on the project bucket -- broader than strictly read-only; the checker and planner accepted using it as-is rather than make an IAM change, on the condition the job's own commands never issue a write/delete outside one approved logs/ prefix in attempts 2-3). Code delivered via a 10-file tarball (sha256 0aee906d2120c8635b02f755fc180055d0944800e7aa031c88090a3a1f27f500) uploaded to a private S3 prefix (not GitHub -- the public repo is ~12 commits behind local HEAD and missing B5 entirely), sha-checked on the instance before extraction.

| number | M/A | where |
|---|---|---|
| Attempt 1 (i-08b7bd7779421b38c): self-terminated after 59s, before downloading the payload -- two bugs in the launch script, both the builder's own: `exec > /var/log/s1-probe.log 2>&1` sent every print to a file instead of the console (so the real cause was invisible until reread later), and `apt-get install` never included `awscli`, so `aws s3 cp` almost certainly failed "command not found", the sha check then compared against a missing file, hit its mismatch branch, and shut the instance down. Cost: ~59s of spot time, ~$0.03 (A: duration measured via LaunchTime vs the console's own power-down timestamp; rate from real `describe-spot-price-history`, ~$1.9-2.1/hr in this AZ, not a published list price) | M (the failure and its duration); A (the exact cost, from the observed spot price) | research/model/aws_s1_probe_userdata.sh git history (attempt-1 version, not kept as a separate file -- the committed file is attempt 3's); this session's own console-output read |
| Attempt 2 (i-06a7f9e78b77a1812): setup fixed (official venv + pip-installed awscli, sidesteps Ubuntu's "externally-managed-environment" pip restriction) and ran cleanly through payload sha check, all 6 file shas matching local, and a 21 GB v1 data pull -- then went silent. Root cause (identified only on review, after the probe): r7i is Nitro-based, and `get-console-output` without `--latest` returns a frozen snapshot, not live output -- the builder's console polling never had a chance to see anything past that point, whether the job succeeded or failed. The instance ran for an unmeasured interval (confirmed "running" at ~21 min post-launch, confirmed "terminated" by the next check ~7 min later) then self-terminated via its OWN shutdown call (spot request status: "instance-terminated-by-user", i.e. the instance, not a spot reclaim) -- cause unrecoverable, since EBS DeleteOnTermination=true took /tmp/build_cache.log and /var/log/s1-probe.log with it. Cost: ~21-28 min of spot time, roughly $0.7-1.0 (A, bounded by the two "running" checks, not an exact duration) | M (setup success, the 21GB pull, the stall point, the termination reason code); A (the exact duration and therefore cost, bounded not exact) | research/model/logs/s1_aws_probe_attempt3.log does NOT cover this attempt -- attempt 2's own console read is this session's transcript only, nothing saved to a file |
| Attempt 3 (i-0ca0729668f562817): fixed visibility -- logs synced to S3 (`tmp/probe/logs/<instance-id>/`, the one write exception noted above) every 60s plus once more 120s before any shutdown (a single `trap finalize EXIT`, the only shutdown path besides a 90-min outer safety net), instance-id fetched via a real IMDSv2 token (`curl -sf`, not a bare `curl -s` that would silently accept a 401 error page as the instance id), and every failed upload printed rather than swallowed. Ran clean end to end, self-terminated on success (finalize exit_code=0). Duration: launch 13:40:20Z, "[S1-AWS-PROBE] ALL DONE" 14:04:24Z -> ~24.1 min of job time + the 120s final-sync sleep -> ~26 min of spot time, ~$0.85-0.95 (A, from the real spot price) | M (launch/done timestamps, from the log) | research/model/logs/s1_aws_probe_attempt3.log |
| Total probe cost across all 3 attempts: roughly $1.6-2.0, nowhere near the user's $10 ceiling or the "about an hour" time budget (total elapsed across all 3, including review/fix cycles between them, was several hours of wall time, but ACTUAL BILLED instance time across all 3 attempts combined is under 30 minutes) | A | sums of the three rows above |
| build_cache_v1_pair.py on AWS (rebuilt from S3 v1 raw data, not reused from GCP): 252s wall, 7/7 checks PASS, cache_sha256 bd5dc2549374d0a80c8b042425e34119289b17b753a49213ac28c1831c6ca544 -- IDENTICAL to the GCP-built cache's sha (checker's note: a genuine independent determinism check across two different machines/OSes, not assumed) | M | research/model/logs/s1_aws_probe_attempt3_build_cache.log |
| Preprocessing (fit_preprocessing + apply_preprocessing, train only, fold 7, 3,979,894 events, block-streamed): 755.84s, VmHWM=58.48GB, n_features=2,368 after the pipeline (904 NaN-indicator columns + 198+198 ticker one-hot levels, same breakdown as the GCP run) | M | research/model/logs/s1_aws_probe_attempt3.log |
| hazard_nll_grad (exact, bit-identical, threaded), 10 evals each, fold 7 full train, same null-model point as the GCP probes: n_threads=16 mean 7.210s VmHWM 72.23GB; n_threads=32 mean 6.579s VmHWM 101.85GB; n_threads=64 mean 6.248s VmHWM 110.75GB (best). All well under this instance's 512GB RAM | M | research/model/logs/s1_aws_probe_attempt3.log |
| Gram chunk sample (5 of 40 chunks, H_ww = X^T diag(d) X at the null model, BLAS pinned to 64 threads via threadpoolctl -- confirmed by `threadpool_info`: openblas/pthreads/SkylakeX, not assumed): mean 1.510s/chunk, VmHWM 44.94GB. Full fold-7 H_ww build, scaled linearly from the sample: 60.4s | M | research/model/logs/s1_aws_probe_attempt3.log |
| L-BFGS-B full-run projection, scaled from a 150h BASELINE -- checker's correction: that 150h figure is the checker's own ROUGH ESTIMATE from the smoke proof's iteration counts (~1h/fit), NOT a GCP measurement, even though the probe script's own print statement calls it "GCP-measured" (a labelling bug in s1_aws_thread_timing.py, not fixed post-hoc -- noted here instead). The "~26s/eval" GCP figure that 150h and the AWS scale factor are both built on is ITSELF estimated -- 67s/eval (the old, un-threaded probe's real measurement) divided by 2.6x (the threaded kernel's local 300k-event benchmark speedup), never re-measured on fold 7's full scale. At this instance's 6.248s/eval (estimated 0.240x scale vs that ~26s/eval figure): 36.0h on 1 machine, 18.0h on 2, 9.0h on 4 | A throughout (the 150h baseline, the ~26s/eval figure, the 0.240x scale, and the three machine-count figures were never M) | research/model/logs/s1_aws_probe_attempt3.log; this session's S1-review-round-5/6 messages (the 150h and ~26s/eval figures' origin) |
| Proximal Newton full-run projection, AS COMPUTED BY THE PROBE SCRIPT (Gram builds only): worst case (30 cold + 5 warm outer iterations) 23.2h on 1 machine, 11.6h on 2, 5.8h on 4; best case (10 cold + 2 warm) 9.5h on 1, 4.7h on 2, 2.4h on 4 -- BOTH UNDER-COUNT the real method. Checker's correction: the script's projection counts ONLY the H_ww Gram build per outer iteration; it omits the line-search's own objective/gradient evaluations (~6.2s each, typically 1-3 per outer iteration), the H_wb cross block, the coordinate-descent inner loop, and a SECOND, larger preprocessing pass for the refit (train+val, ~1.27x the single prep's 755.84s -- the script's refit term re-uses the single prep time, not a re-timed one). Expect the true total to be AT LEAST ~25% higher. Applying that floor: worst case ~29.0h on 1 machine (OVER the 24h gate), best case ~11.9h on 1 machine (still under) | A (the +25%-or-more adjustment and its two corrected figures are the checker's estimate, not measured) | research/model/logs/s1_aws_probe_attempt3.log (the raw, under-counting figures); checker's S1 review round 6 message (the correction) |
| Bottom line for the user's decision (solver choice and machine count, explicitly NOT made here): on this hardware, NEITHER solver is free of a choice to make. L-BFGS-B needs 2+ machines to clear 24h (18.0h/2, or 9.0h/4) or accepts ~36h on one. Proximal Newton's BEST case clears 24h on ONE machine even after the +25% correction (~11.9h), but its WORST case does not (~29.0h) -- the real outer-iteration count for a penalised, standardised, 2,368-feature fit has not been measured, only guessed at (the planner's own stated range, 10-30 cold + a handful warm) | A | this session's synthesis of the rows above |
| All AWS resources confirmed cleaned up after every attempt: instances terminated (confirmed via describe-instances state), EBS volumes gone with them (DeleteOnTermination=true, never verified as a separate step since the volume has no independent lifecycle once its instance is gone), S3 `tmp/probe/` deleted entirely after attempt 3 and confirmed empty via `aws s3 ls --recursive` (3 objects removed: the payload tarball + both log files) | M | this session's own aws cli output, each step |

Checker (Code Checker) verdict: pending this entry's review.

**Receipts follow-up (checker's finding, S1 review round 6, after the first commit landed):** the commit above's "checker PASS" covered the NUMBERS text only -- the checker required, and this session had not yet produced, a committed proof that the SHIPPED threaded hazard_nll_grad (sha bd9fe582...) is bit-identical to the pre-threading, B5-proven exact kernel. Fixed in a follow-up commit:
- `b5_hazard_logistic_proof.py` rerun on hazard_logistic.py sha bd9fe582...: 4/4 PASS (research/model/logs/b5_hazard_logistic_proof_rerun3.log).
- New `research/model/s1_hazard_threaded_proof.py`: OLD = `git show bdddaf1:research/model/hazard_logistic.py` (sha be657a4c..., the B5-CLOSED exact serial kernel, extracted on the laptop -- the VM has no `.git`, same established pattern as b5_equivalence_step2.py) vs NEW (bd9fe582...), on real smoke data, 5 random (w,b): NLL and both gradients match within rtol=1e-10 at every point, plus NEW's own break_intercept=True correctly FAILS the match. 2/2 PASS (research/model/logs/s1_hazard_threaded_proof.log). The frozen OLD snapshot is deleted after the run, never committed (same precedent as every other frozen-OLD comparison this project has used).
- `research/model/logs/s1_preprocess_proof.log` and `s1_model_proof.log` (both already run earlier in this session, 4/4 PASS each, but never saved/committed as receipts) are now committed.

| number | M/A | where |
|---|---|---|
| hazard_logistic.py (sha bd9fe582..., the threaded kernel every S1 fit will actually call) is bit-identical to the B5-proven exact kernel: 4/4 PASS against the naive expanded-row baseline, and 2/2 PASS (incl. a working broken variant) against the B5-committed exact serial kernel directly, on real smoke data, rtol=1e-10 | M | research/model/logs/b5_hazard_logistic_proof_rerun3.log; research/model/logs/s1_hazard_threaded_proof.log |

Checker (Code Checker) verdict: PASS, 2026-10-28 (labelling fix: the "~26s/eval" GCP figure, the 0.240x AWS scale, and the dependent 36h L-BFGS-B figures were tagged A, not M -- they were themselves derived from the 67s/2.6x scaling, never re-measured on fold 7's full scale).

## [HL-MODEL1-S1] Proximal Newton: solver, proof against tight L-BFGS-B, R6 amendment -- user-approved direction

User's decision (relayed by the planner, 2026-10-28): "yes newton on 2 machines." Build the proximal Newton solver (weighted Gram + coordinate descent + line search on the exact objective), prove it against tight exact L-BFGS-B, delete the L-BFGS-B path once proven, plan the run as 2 x r7i.16xlarge spot in Tokyo with folds split across them, using the AWS probe's S3-logging pattern. M1-M6 use-case metrics: build exactly as specified in the S1 brief, no additions (user reviewed and confirmed).

research/model/s1_newton.py: `build_hessian_blocks` reuses the proven hazard_nll_grad for nll/grad_w/grad_b unchanged, adds ONLY the second-order pieces -- H_ww (same per-event d_i aggregation pattern as s1_gram_timing.py's build_gram_ww, one parallel layer: serial Python chunks, BLAS threaded), H_wb (features x step-intercept cross block, built from a (n_events x 20) scatter of d_row into the (event,step) slot each hazard row already names), H_bb (diagonal, bincount of d_row by step). `coordinate_descent` solves the Schur-complement-reduced w-only quadratic (b eliminated in closed form, since H_bb is exactly diagonal and b is unpenalised) via cyclic CD, the same elastic-net proximal operator s1_model.py's FISTA uses, scaled per-coordinate by that coordinate's own Hessian diagonal. The outer loop runs a backtracking line search on the EXACT objective (not the quadratic model) before accepting a step.

| number | M/A | where |
|---|---|---|
| **R6 AMENDMENT (user-approved via the planner):** Newton's outer-iteration cap is max_outer=50, not R6's "at most 2,000 iterations" -- that figure was sized for a first-order method (FISTA/L-BFGS-B) where each iteration is cheap; for Newton, each outer iteration is a full Gram build (~60s on the AWS probe machine), so 2,000 would be ~33h for one fit alone. The objective and the stop rule (relative objective change < 1e-7) are UNCHANGED. A fit that hits 50 outer iterations, or whose final outer step had a capped (200-sweep) coordinate-descent sweep, is flagged in the log and must be flagged in the S1 report's per-fold table too, never silently dropped | A (the rule, now user-approved) | this session's S1 review round 6 messages |
| Newton proof on real smoke data (20,000 events, 371 features after preprocessing), MIDDLE (grid idx 4) and LOWEST (grid idx 7) penalties, cold start, R6's OWN settings (tol=1e-7, max_outer=50) vs L-BFGS-B driven tight (ftol=1e-15, maxiter=15000, finding the true optimum): MIDDLE converged in 7 outer iterations, rel|exact-objective diff|=3.16e-15, KKT 1.21e-11 (bound 1.0e-4), max|p_10h diff|=4.46e-7, top-10% overlap 1.0000 -- PASS. LOWEST converged in 7 outer iterations, rel|diff|=1.11e-14, KKT 1.69e-11, max|p_10h diff|=2.49e-6, overlap 1.0000 -- PASS. Both effectively at machine precision from the tight L-BFGS-B reference, at 7 outer iterations vs L-BFGS-B's own internal iteration count (not logged here, but on the order of dozens-to-hundreds the way FISTA/L-BFGS-B needed on this same smoke data in earlier S1 proofs) | M | research/model/logs/s1_newton_proof.log |
| FAILING VARIANT, finding: break_cross=True (zeroing the w/b cross-Hessian block, the first candidate for the proof's failing variant) does NOT reliably fail on real data -- it took 14 outer iterations instead of 7 but converged to the SAME final answer (rel|diff|=1.42e-9, still comfortably under every gate). The line search's own safeguard plus fresh re-linearisation each outer iteration let the fit self-correct from a degraded Hessian; it changes the path, not the destination. Reported in the log, NOT used as the proof's gated failing case | M | research/model/logs/s1_newton_proof.log |
| FAILING VARIANT, actually used: break_grad=True (negating grad_w into an ascent direction the line search cannot rescue) fails decisively: hit the 50-outer cap without converging, rel|exact-objective diff|=6.06 (not 6.06e-anything-small -- six times the true objective), KKT 3.5e-2 (350x over its own 1e-4 bound), max|p_10h diff|=0.93, top-10% overlap 0.099 (near-total disagreement). All three gates correctly FAIL | M | research/model/logs/s1_newton_proof.log |
| Local synthetic validation (8,000 events, 21 features, before the real-data run): Newton converged in 6-7 outer iterations at both grid points tested, matching a tight L-BFGS-B reference to rel|obj diff| 6.2e-16 and 1.9e-7 -- same pattern the real smoke data later confirmed, giving confidence before spending any VM time | A (synthetic data, not a receipt for the real model) | this session's local test output (not saved to a file) |
| b5_hazard_logistic_proof.py and the new s1_hazard_threaded_proof.py (pointwise, threaded vs the B5-closed exact serial kernel, rtol=1e-10, real smoke data) both still PASS on the hazard_logistic.py sha this Newton work builds on (bd9fe582...) -- committed in 5f8e7e2, unaffected by adding s1_newton.py (hazard_logistic.py itself is untouched by this entry) | M | research/model/logs/b5_hazard_logistic_proof_rerun3.log; research/model/logs/s1_hazard_threaded_proof.log |
| L-BFGS-B path (s1_model.fit_hazard_elastic_net_lbfgsb) NOT yet deleted, despite the planner's "delete once proven" instruction -- it is still the comparison baseline s1_newton_proof.py itself calls (driven tight, as the ground truth Newton is checked against), and the historical reference for s1_model_proof.py. Flagged back to the planner as a judgment call (keep it as the proof's reference tool, vs. delete it from the real-run code path only) rather than deleted unilaterally | A | this entry's own open question |
| RESOLVED (planner ruling): fit_hazard_elastic_net_lbfgsb moved into s1_newton_proof.py (its only remaining caller); FISTA (fit_hazard_elastic_net) deleted outright; s1_model.py cut down to lambda_max/build_grid/kkt_violation/null_step_intercepts only (shared by the real run and the proof); s1_model_proof.py, s1_sizing.py, s1_one_fit_probe.py and their run_*.sh wrappers deleted (git keeps them, their logs stay as receipts). Reran s1_newton_proof.py on GCP against the refactored files to get a receipt against the NEW shas (not just re-asserted against the old ones): s1_model.py 666e1ed7..., s1_newton_proof.py f5d66eaa... -- 3/3 checks PASS, same pattern as the original run (MIDDLE/LOWEST both 7 outer iterations, rel|diff| 3.16e-15/1.11e-14, break_grad correctly fails at the 50-outer cap) | M | research/model/logs/s1_newton_proof_rerun_refactor.log |

Checker (Code Checker) verdict: PASS (3/3, against s1_model.py 666e1ed7/s1_newton_proof.py f5d66eaa).

## [HL-MODEL1-S1] Step 2: full run script (s1_run.py) -- Checker-reviewed, not yet launched

research/model/s1_run.py: one fold at a time, restart-safe (skips a fold whose logs/s1/fold{k}_done.json already exists). Per fold: fit_preprocessing/apply_preprocessing on TRAIN only for the grid (R1/R4); for each l1_ratio in (1.0, 0.5), 8-point grid from lambda_max, Newton chained warm-started along the path; each point's val lift scored through harness.score_fold only; best by val_lift, R2/R8e tie-break (l1_ratio=1.0 first, then larger penalty). Selected fit's exact KKT violation and final rel_change are computed and logged (planner's requirement). M6 permutation importance runs on the selection fit, on val rows, for raw columns with a non-zero coefficient -- permutes the OUTPUT-column group a raw column maps to (its standardised value + missing indicator together, or a full ticker leg's one-hot columns together) directly on the already-built X_val, using the incremental-eta identity (model is linear in X) rather than a per-column float64 recast of the full matrix. Refit on train+val gets its OWN preprocessing stats and its OWN output-column list; its w starts cold (train-only vs train+val preprocessing can drop different degenerate/sd0 columns, so the two fits' w are not guaranteed the same width) -- step intercepts still warm-start (fixed length 20). Test is scored with the refit's stats, through harness.score_fold only.

| number | M/A | where |
|---|---|---|
| s1_newton.fit_hazard_elastic_net_newton now also returns rel_change (needed to log it per the planner's requirement; previously computed internally but discarded) | A (a code change, not a measurement) | research/model/s1_newton.py |
| Checker review, round 1: 1 BLOCKING (log rel_change + exact KKT for the selected fit and the refit, not just the convergence flag) and 2 SHOULD-FIX (permutation importance was copying+float64-casting the full X_val once per non-zero column -- hours per fold on a paid machine; free X_train/X_val before building the refit's X). All three fixed: incremental-eta permutation importance (O(n x |group|) per column, no full-matrix copy); del+gc.collect() before the refit; KKT/rel_change recorded in fold{k}_grid.json and fold{k}_done.json | M (the finding); A (the fixes, not yet re-timed at scale) | this session's SendMessage history with Code Checker |
| Dry run (Checker's requirement before any AWS launch): fold 0, a small real subset (3,000/1,000/1,000 train/val/test event ids), 1 l1_ratio x 2 lambdas, 5 real IN columns, via a throwaway monkeypatch script (not committed). Found two more real bugs: (a) the refit was warm-starting w from the selection fit's w, which broke when train-only and train+val preprocessing dropped a different number of degenerate/sd0 columns (184 vs 186 on this run) -- fixed to cold-start w (b still warm-starts, fixed length 20); (b) the coefficients CSV paired the SELECTION fit's out_cols with the REFIT's w -- wrong labels even when the widths happened to match -- fixed by capturing the refit's own out_cols_refit. Clean rerun after both fixes: selection 7 outer iters (KKT max_violation=8.0e-12, rel_change=1.1e-10), refit 4 outer iters (KKT=8.1e-13), all four output files written with correct shapes | M | research/model/logs/s1_run_dryrun_check3.log (the dryrun script and its scratch output dir were deleted after, not committed) |
| Checker review, round 2: VmHWM (a high-water mark) was being printed at the "after freeing selection-phase X" checkpoint, but a high-water mark can never drop, so the log could not show the free actually worked. Fixed: added vm_rss_mb() (current RSS, from /proc/self/status) alongside vm_hwm_mb() (kept for the peak) at every memory checkpoint | A (the fix; not yet re-timed/re-measured at full fold scale) | research/model/s1_run.py |
| s1_newton.py's rel_change addition reran through s1_newton_proof.py on GCP (new sha 979052a1) to get a receipt against the changed file, not just the old one: 3/3 checks PASS, same pattern as every prior run of this proof (MIDDLE/LOWEST both converge near machine precision vs tight L-BFGS-B; break_grad correctly fails) | M | research/model/logs/s1_newton_proof_rerun_relchange.log |

| Round 2 confirmed PASS by the Checker (s1_run.py sha f31cab39). Own finding, found while drafting the AWS launch script (before anything was sent): s1_newton.build_hessian_blocks had NO BLAS-thread scoping around its H_ww/H_wb matmul loop. Under the real launch script's env (OMP_NUM_THREADS=1, required so hazard_nll_grad's own ThreadPoolExecutor-over-chunks stays the sole parallel layer for THAT call), the Gram build would also run BLAS single-threaded -- not the ~60s/outer-iteration the 24h/2-machine sizing assumed (that figure came from a GRAM_BLAS_THREADS=64-scoped measurement, s1_aws_thread_timing.py). Fixed: threadpoolctl.threadpool_limits(limits=64, user_api="blas") now wraps ONLY the H_ww/H_wb loop; the hazard_nll_grad call for nll/grad_w/grad_b stays outside that scope, so the two parallel layers never nest. Logs threadpool_info() once per process and each Gram build's wall time. Checker's instruction: no separate paid re-time needed (the probe already measured this exact scoped pattern), but a tripwire instead -- GramBuildTooSlow is raised if the FIRST Gram build of the process exceeds 120s (2x the probe's ~60s), stopping the whole job before the remaining folds burn hours on a machine not delivering the sized BLAS speed. Reran s1_newton_proof.py on the new sha (BLAS threading can shift summation order slightly, so this needed a correctness recheck, not just a speed one): 3/3 PASS, threadpool_info confirms num_threads=64 inside the Gram scope | M (the finding, the proof rerun); A (the fix and the tripwire's 120s threshold, not yet re-timed on real AWS hardware -- that's the tripwire's own job on the real run) | research/model/logs/s1_newton_proof_rerun_gramblas.log |

Checker (Code Checker) verdict: PASS on the Gram-BLAS-scoping fix (committed 9209a96).

## [HL-MODEL1-S1] 2-machine AWS launch script -- Checker-reviewed, NOT launched

research/model/aws_s1_run_userdata_template.sh + aws_s1_run_launch_cmds.txt: same S3-log-sync/IMDSv2/venv pattern as the proven probe (attempt 3), running s1_run.py instead of the timing script. Fold split, balanced by REAL train-event count (checked against the checker's own proposed split with measured numbers, not estimated): machine A = folds 7,4,3,0 (10,649,151 train events), machine B = folds 6,5,2,1 (10,642,881) -- biggest fold first on each machine, planner's ruling, so the Gram-build tripwire (9209a96) fires early on both rather than hours in on one.

| number | M/A | where |
|---|---|---|
| Checker review round 1: BLOCKING -- the S3 log/output prefix was keyed by instance-id; a spot reclaim gives the replacement a NEW id, so a manual relaunch would start from an empty outputs/ and redo every already-finished fold (hours of paid compute each). Fixed: prefix keyed by MACHINE ROLE (A/B) instead; before s1_run.py runs, that role's outputs/ prefix is synced back into research/model/logs/s1/ first, and which done markers were found (or that none were) is logged. A reclaim still needs a MANUAL relaunch -- nothing relaunches automatically; the fix only stops a relaunch from redoing finished work | M (the finding); A (the fix) | research/model/aws_s1_run_userdata_template.sh |
| Payload check (before any upload): built from `git show HEAD:<path>` per file (HEAD=9209a96 at build time) for the 12-file dependency closure -- harness.py, hazard_logistic.py, s1_preprocess.py, s1_model.py, s1_newton.py, s1_run.py, build_cache_v1_pair.py, b5_profile.py (build_cache's rss_gb/clear_peak_rss), inputs_v1_pair.csv, coins.csv, master_manifest.py, paths.py (master_manifest's own sys.path dependency). tar.gz sha256 759f71e5e19fae01d50ec396bf56dcfb4d66c8493377df5067b8655321c63213, Checker-confirmed byte-identical to HEAD | M | this session's SendMessage history with Code Checker |
| Checker review round 2 (small, applied without re-send per the Checker): per-role prefix meant a relaunched instance would overwrite the previous one's s1-run.log/build_cache.log in S3 -- renamed to include instance-id (s1-run_${INSTANCE_ID}.log, build_cache_${INSTANCE_ID}.log) so every instance's own log survives. The pull-back sync's `|| true` was silently swallowing a failure -- now prints a WARNING naming the risk (finished folds in S3 may not be recognized) instead of failing silently | A | research/model/aws_s1_run_userdata_template.sh |
| Cost, worst/best case, 2 machines, r7i.16xlarge spot $3/hr cap: worst ~14.5h/machine (~$87 total), best ~6h/machine (~$36 total); hard cap via the 36h outer safety net ~$216 if a legitimately-slow-but-still-running job never finishes and never trips the (independent) GramBuildTooSlow tripwire | A (projected, not measured on these 2 machines yet) | research/model/aws_s1_run_launch_cmds.txt |

Checker (Code Checker) verdict: PASS. NOT YET LAUNCHED -- payload not yet uploaded to S3, instances not yet launched. Needs the user's own direct approval in-session before either `aws s3 cp` (the payload upload) or `aws ec2 run-instances` (either machine).

## [HL-MODEL1-S1] Real 2-machine run: both machines finished; Step 3 report

User's own direct "launch" approved both instances (machine A then, after a spot-quota block, machine B sequentially per the user's "run B later sequentially"). Machine A (folds 7,4,3,0): 30,214s (~8.4h) wall, exit_code=0, all 4 done markers. Machine B (folds 6,5,2,1): 29,085s (~8.1h) wall, exit_code=0, all 4 done markers. First Gram build on each: A 59.28s, B 55.74s, both well under the 120s tripwire -- the BLAS-scoping fix held on real full-scale folds, not just the proof's smoke data | M | research/model/logs/s1/fold*_done.json; S3 s1_run/logs/{A,B}/s1-run_*.log |

research/model/s1_report.py: reads the 8 folds' saved outputs (pulled from S3 into research/model/logs/s1/), computes Part A's gate through harness.score_fold/pooled_lift/day_block_bootstrap/pass_search and nothing else, then M1-M6. Report-time scoring (every top-k% ranking, the gate's lift/bootstrap) uses its OWN seed (REPORT_SEED=20261029), not a replay of training-time rng state -- flagged to the checker as a design choice, not assumed. M6's group rollup maps inputs_v1_pair.csv's 15 raw group files to the brief's "events, G2..G9" naming (g5_*/g6_* variants folded into G5/G6; g2b kept distinct from g2, a different raw file).

**Part A gate (A5, computed with harness functions only):**

| number | M/A | where |
|---|---|---|
| Per-fold lift: fold0=0.0326 fold1=0.0401 fold2=0.0509 fold3=0.0505 fold4=0.0430 fold5=0.0332 fold6=0.0306 fold7=0.0292. Pooled lift (concatenated top-10% sets and block populations) = 0.0394. 98.75% day-bootstrap interval (2,000 resamples) = (0.0316, 0.0475). Folds with lift > 0: 8/8 | M | research/model/logs/s1/report.json |
| **VERDICT: FAIL** -- pooled lift 0.0394 < 0.05 (checked first, per pass_search's own ordering, regardless of the fold-count result). The interval's lower end (0.0316) is itself > 0, and 8/8 folds are positive -- the model has a real, consistently positive signal, it just does not clear A5's 0.05 pooled-lift bar. No vault touched, per the gate's own rule (FAIL or not) | M | research/model/logs/s1/report.json |

**Use-case metrics (descriptive only, not a gate):**

| number | M/A | where |
|---|---|---|
| M1 Hit rate, pooled, top 10% vs all: 2h reach 0.234 (chance 0.355) vs all 0.075 (chance 0.158); 5h reach 0.436 (chance 0.547) vs all 0.195 (chance 0.315); 10h reach 0.585 (chance 0.668) vs all 0.328 (chance 0.451) | M | research/model/logs/s1/report.json |
| M2 Selectivity, pooled lift (10h) with 98.75% bootstrap CI: top1%=0.084 (0.070,0.099); top5%=0.053 (0.044,0.063); top10%=0.039 (0.032,0.047); top20%=0.026 (0.020,0.032) -- lift falls off as the slice widens, as expected. top10% EXACTLY equals the gate's own pooled lift (0.039447 both, asserted in the script) -- they are the same quantity, computed the same way (per-fold top-10% masks concatenated, never a single rank across all folds) | M | research/model/logs/s1/report.json |
| M3 Calibration: per-fold test log-loss 0.577-0.600, Brier 0.199-0.206 across all 8 folds -- tight range, no fold an outlier. 10-bin pooled reliability table (mean p_10h vs actual reach_10h) in report.json | M | research/model/logs/s1/report.json |
| M4 Speed: top-10% reach_10h_rate=0.585 vs rest 0.300; median minutes-to-mu among reachers 158min (top10) vs 267min (rest); share reaching within 2h 0.234 (top10) vs 0.058 (rest) -- the top decile both hits more AND hits faster | M | research/model/logs/s1/report.json |
| M5 Breadth: 191 coins with >=200 top-10% picks (by either leg, pooled); top-10-coins share of all top-10% picks = 0.100 (not concentrated in a handful of coins). By test block, lift ranges 0.029-0.051 across the 8 30-day blocks -- same pattern as the per-fold gate lift, no block materially different | M | research/model/logs/s1/report.json |
| Checker's finding, round 2: M1/M2/M4/M5's pooled figures were ranking ALL folds together (a single top_k_mask over the whole pooled df), not A5's own pooling (each test block's own top-k%, concatenated) -- this is why M2's pooled top-10% first came out as 0.0376, not matching the gate's 0.0394. Fixed: a new `pooled_top_mask` helper builds every pooled mask from per-fold masks, same as the gate. An assert now checks M2's pooled top-10% point equals the gate's pooled lift exactly (0.039447 both) -- it is the identical quantity under two names, so they must agree, not just correlate. The numbers above are the CORRECTED ones (M1/M2/M4/M5 all moved slightly; the gate itself was already correct and unchanged) | M | research/model/logs/s1_report.py |
| M6 Drivers: top-column share of validation permutation importance ranges 0.20 (fold 0) to 0.48 (fold 6) across folds -- NOT pruned (HL-MODEL1 rule), reported as-is. The 95 unexplained-drift IN columns' share of importance ranges 0.09-0.39 across folds, growing in the LATER folds (5,6,7) -- worth the planner's attention as a possible regime-drift signal, not acted on here. A6 watch-rule hits (a drift column appearing in a fold's own top 20): vol_48 in all 8 folds, net_volume_ratio_30 in fold 2, vratio in folds 5 and 6 | M | research/model/logs/s1/report.json |

One bug found and fixed during this script's own dry run (local, before sending to the checker): `load_unexplained_drift_columns` iterated over `load_column_group_map()` (a dict) as if it were a list of CSV rows -- `TypeError: string indices must be integers`. Fixed to `set(load_column_group_map().keys())`. Caught before any checker review, not after.

Checker (Code Checker) verdict: PASS (the pooling fix holds; M1's 10h figures cross-check to the same lift as M2/the gate). Committed 333640c.

## [HL-MODEL1-S1-D] The top 1% of picks, examined (user, 2026-10-29) -- descriptive, gate verdict unchanged

Per the brief's S1-D addendum: descriptive only, no refit, no vault, no profit/fee/stop metrics. Top X% = per test block (same rule as the gate/M2) -- per-fold top_k_mask concatenated, never a single rank across all 8 folds. Run on the GCP VM (research/model/s1d_top1pct.py), since item 5's driver columns beyond threshold/vol_48/sigma live in the g2-g9a group files, reachable only through the cached IN-matrix that exists there, not on the laptop. Own seed (SEED=20261029), logged.

**1. Size and robustness** (lift at top 1/2/5%, per-fold + pooled with 98.75% day-bootstrap CI):

| slice | n (fold0) | folds positive | pooled lift | CI |
|---|---|---|---|---|
| top 1% | 4,289 | 8/8 | 0.0841 | (0.0710, 0.0976) |
| top 2% | -- | 8/8 | 0.0699 | (0.0583, 0.0821) |
| top 5% | -- | 8/8 | 0.0531 | (0.0440, 0.0620) |

The edge rises as the slice narrows (0.053 at top5% -> 0.084 at top1%), smoothly, not a jump. Note on the top-1% interval: this is NOT the same number as S1's own M2 top-1% interval (0.0699, 0.0989, NUMBERS [HL-MODEL1-S1]) -- the bootstrap draws differ (S1-D uses its own seed, a separate script). S1's M2 figure is the reference; this one is labelled "S1-D rerun, own seed" so the record doesn't carry two unexplained intervals for the same quantity (checker's note) | M | research/model/logs/s1d_top1pct.log; research/model/logs/s1/s1d_report.json |

**2. Concentration:** 11,878 distinct pairs, 192 coins, 233 distinct UTC days represented in the top 1% (pooled). 14.8% of top-1% picks fall on its 10 busiest days; excluding those picks (the "all events" baseline is left UNCHANGED -- same convention as item 5's vol_48 check below, checker's note) the remaining top-1% picks still show lift 0.0895 (vs 0.0841 unrestricted -- removing the busiest days' picks does not hurt the edge). Top pair by count: HMSTR-NEO (n=29, gap=0.026); top coin by count: YZY (n=2,177, gap=-0.044, i.e. negative on its own -- YZY's own top-1% picks are not where this edge comes from). Full top-10 pairs/coins lists in s1d_report.json | M | research/model/logs/s1d_top1pct.log; research/model/logs/s1/s1d_report.json |

**3. What the picks look like** (median, top 1% vs the rest): z -0.98 vs 1.23 (picks skew to the SHORT-z side); |z|-threshold 0.35 vs 0.25 (a bigger margin past the trigger); sigma 0.0071 vs 0.0124 (LOWER vol in the underlying spread); vol_48 0.730 vs 0.378 (nearly double -- the model likes recent 48-bar realised vol to be elevated); r2 0.68 vs 0.50 (a cleaner recent fit); beta_stab 0.766 vs 0.832 (slightly less stable beta); mins_since_trade_a/b both 0 (median) in both groups; bars_into_segment 7,829 vs 7,583 (later into the segment); chance_10h 0.74 vs 0.46 (the baseline chance itself is already higher for these picks -- consistent with the model partly tracking chance_10h). utc_hour/weekday counts (full table in s1d_report.json) show no single hour or day dominating | M | research/model/logs/s1d_top1pct.log; research/model/logs/s1/s1d_report.json |

**4. Outcomes** (top 1% vs rest): reach_2h 0.360 vs 0.073 (chance 0.440 vs 0.155); reach_5h 0.559 vs 0.191 (chance 0.619 vs 0.312); reach_10h 0.687 vs 0.324 (chance 0.725 vs 0.448); median minutes-to-mu among reachers 110min (top1%) vs 250min (rest) -- top-1% picks that DO reach, reach much faster; share reaching within 30min 0.106 vs 0.010; within 60min 0.217 vs 0.029 | M | research/model/logs/s1/s1d_report.json |

**5. Drivers:** top 10 columns by summed validation permutation importance across all 8 folds: threshold, vol_48, sigma, sigma_sym, sandwich, weekend, ret_btc_7d, ret_idx_7d_seg, rv_eth_24h, abs_beta. Medians (top1% vs rest) move in the SAME direction as item 3 for the shared columns (vol_48 0.730 vs 0.378, sigma 0.0071 vs 0.0124); of the rest, sandwich (1.160 vs 0.633) and abs_beta (1.353 vs 1.036) are notably higher in the top 1%, ret_btc_7d/ret_idx_7d_seg both more negative (-0.011/-0.035 vs -0.004/-0.016). **The vol_48 check** (checker's finding, round 2 -- the first wording read backwards): of the top 1%'s 35,264 picks, 86.59% (n=30,534) ARE in the top decile of vol_48 over all test events (threshold 0.576) -- the top 1% is MOSTLY top-decile vol_48 events, not a population that avoids them. That removed set's own lift (against the same unchanged "all events" baseline) is 0.0831, close to the full top-1%'s 0.0841. The small remainder (n=4,730, 13.41%) shows a similar point lift, 0.0906, with a 98.75% day-bootstrap interval of (0.0660, 0.1133) -- wide, as expected at this n, and it does not clearly separate from the full top-1% or the removed-set figures. No conclusion beyond that: the top 1% is mostly top-decile vol_48 events, and the small remainder's lift looks similar, not higher or lower in any way this interval can support | M | research/model/logs/s1d_top1pct_rerun.log; research/model/logs/s1/s1d_report.json |

**10-line summary** (also at the end of the log): a consistent, narrowing-as-you-go edge (0.053 at top5% to 0.084 at top1%, 8/8 folds positive every slice); not concentrated in a handful of pairs/coins/days; picks skew to lower realised vol in the pair itself but higher recent 48-bar vol and a cleaner fit, with a bigger trigger margin; they both hit more and hit faster than the rest of the population; the top 1% is mostly top-decile vol_48 events, and the small remainder shows a similar point lift, not a different one. Descriptive only -- the gate verdict stays FAIL; whether this is worth following up is the user's call, not this report's.

Checker (Code Checker) verdict: PASS (the numbers are consistent -- 30,534 + 4,730 = 35,264, and the removed set's lift (0.0831) and the remainder's (0.0906) bracket the full top-1%'s 0.0841).

## [HL-MODEL1-S2] Step 1: boosted-tree sizing on fold 7 -- STOP, report options (brief's 24h gate tripped)

Per the S2 brief's Step 1: time the Dataset build, 200 trees at the grid's richest setting, one validation
predict, and project the full 8-fold run. First attempt (i-0387674b2d2b7334e, 2026-10-30) was OOM-killed
(exit 137) ~153s into `lgb.train()`, after both the train and val Datasets had built successfully (train
Dataset build: 468.4s, VmHWM 102.83GB). Retry (i-0a1d798aed2607db9) switched `force_row_wise=True` to
`force_col_wise=True` and finished cleanly (exit_code=0). The OOM did not recur with col-wise. That is
consistent with the row-wise copy (Total Bins 255,367 > 65,536, so 4-byte cells) as the cause, but the
row-wise copy itself was never measured directly, so this is evidence, not a confirmed cause. Checker
PASS on the code (959ca20) and launch files (6b50365).

| number | M/A | where |
|---|---|---|
| First attempt died: i-0387674b2d2b7334e, exit 137, killed ~153s into `lgb.train()`, after train (468.4s, VmHWM 102.83GB) and val Datasets both built successfully -- no tree was timed | M | research/model/logs/s2_step1_aws/i-0387674b2d2b7334e/s2-step1.log lines 364-366 |
| Fix: `force_col_wise=True` (was `force_row_wise=True`). The OOM did not recur with col-wise -- consistent with the row-wise copy (LightGBM's own Total Bins 255,367, over 65,536, needing 4-byte cells) as the cause, but the row-wise copy was never measured directly, so this is NOT a confirmed cause | M (Total Bins, the fix, the retry's success); A (the causal link to the OOM) | research/model/s2_tree_timing.py commit 959ca20; research/model/logs/s2_step1_aws/i-0a1d798aed2607db9/s2-step1.log line 368 |
| Retry: i-0a1d798aed2607db9, exit_code=0, 3200s total wall time. Cache sha confirmed bd5dc2549374d0a80c8b042425e34119289b17b753a49213ac28c1831c6ca544, matches | M | log lines 352, 607, 609 |
| Dataset build, fold 7 TRAIN (65,590,431 hazard rows): 463.1s, VmHWM=102.82GB. Val Dataset build (17,550,067 hazard rows): 123.4s, VmHWM=119.84GB -- this is the correct figure for the BUILD+TRAIN scale (not the predict-dominated peak below) | M | log lines 364-365 |
| Trained 200 trees (num_leaves=255, min_data_in_leaf=1,000, T4's richest grid setting): 2234.9s = 11.1744s/tree; VmHWM=97.52GB during training | M | log line 599 |
| Validation P(reach within 10h) predict at 200 trees: 46.0s; VmHWM_this_block=275.49GB. This is NOT a train-time or float64 figure: X_val is float32, and the script materialises TWO float32 copies of the 21,146,960 x 1,092 expanded matrix (np.repeat, then hstack) at once -- about 92GB each, on top of ~95GB already resident. An artifact of predicting in one piece; Step 2 should predict in chunks | M (the 275.49GB peak only); A (the dtype and the two-copy mechanism, read from the code, not measured directly; the ~92GB-each breakdown, arithmetic) | log line 600; research/model/s2_tree_timing.py predict block |
| Overall peak RSS this run: 275.49GB (the predict block above, not training or building). Report alongside the BUILD+TRAIN peak (119.84GB, the row above) -- r7i.16xlarge (460GB usable) fits either figure, scaled by the refit row-ratio (1.268x): ~349GB from the predict-peak figure, or ~152GB from the build+train figure. The script's own MACHINE PROPOSAL line mislabels the 275.49GB figure as "train-only peak" -- it is not; corrected here | M (both peak figures); A (both scaled projections, arithmetic) | log lines 601, 606 |
| Projection, UPPER-BOUND assumptions stated explicitly: every fold sized like fold 7 (the largest); all 4 grid fits timed at the richest setting (num_leaves=255); 2,000 trees per fit with no early stop; every checkpoint predict (20 per fit, T4's "every 100 trees") re-run FROM SCRATCH rather than accumulated incrementally. Per fold: load[7s] + hazard_build[6s] + ref_dataset[grid 30s + refit 38s] + dataset_build[grid 463s + refit 587s] + grid_train[4x2,000 trees = 89,395s] + grid_predict[4x20 checkpoints, 105x/fit = 19,328s] + refit_train[2,000 trees x 1.268 row-ratio = 28,329s] + refit_predict[14s] + scoring_allowance[300s, A, not measured] = 138,496s/fold. All 8 folds: 1,107,971s = 307.77h on 1 machine; 153.88h on 2 machines (same total compute, split in half) | M (per-block times); A (the scoring allowance, the upper-bound framing) | log lines 602-603 |
| Incremental-predict alternative (not applied): if checkpoint predicts accumulated raw scores between checkpoints instead of re-predicting from scratch, grid_predict would drop from 19,328s to ~1,840s per fold (10x/fit instead of 105x/fit) -- this alone would NOT clear the 24h gate: grid_train's own 89,395s/fold (~24.8h/fold x 8 folds) already exceeds it | A | arithmetic on the row above |
| Cost: ap-northeast-1 r7i.16xlarge $3.00/h spot (A, S1's own launch bid, not re-verified live) -> ~$923 total, same whether run on 1 or 2 machines (only wall-clock differs, not total spend). us-east-2 r7i.16xlarge $2.20/h (A, this session's lookup, not re-verified live) -> ~$677 total | A throughout | log lines 604-605 |
| **STOP (brief's 24h-on-2-machines gate): tripped by a wide margin (153.88h >> 24h).** Per the brief, listing the options here, applying none -- a grid cut is the user's call, before any validation result exists: (a) fewer max trees per fit (less than 2,000); (b) a smaller grid (fewer than 4 settings); (c) `max_bin` 63 instead of 255 (coarser bins; also roughly halves the binned-store memory, B5's own note); (d) incremental checkpoint-predict accumulation (row above) -- helps, does not clear the gate alone | A | docs/prompts/HL_MODEL1_S2_TREES.md Step 1 section; this entry's own rows above |
| AWS cleanup: i-0a1d798aed2607db9 confirmed terminated (T8b watcher log). S3 payload tarball and the `s2_step1/` logs prefix deleted after the checker's PASS on this section, per the launch file's own cleanup step | M | T8b watcher output; `aws s3 ls` confirmation after deletion |

Checker (Code Checker) verdict: PASS, 2026-10-30 (4 small wording/reference fixes applied in this commit: line refs on the retry row, dtype/two-copy mechanism retagged A not M on the predict row, the intro's review-round count replaced with the two commit shas; every 3+-digit number cross-checked against both logs).


## [HL-MODEL1-S1-F] Two follow-up checks on the S1 logistic results (user, 2026-10-31) -- gate verdict unchanged

Per the brief (docs/prompts/HL_MODEL1_S1_FOLLOWUPS.md): descriptive only, no refit, no vault, no profit.
Run on the GCP VM (`research/model/s1f_followups.py`), reading the 8 folds' saved test predictions,
`report.json` and `val_permutation_importance.csv`, plus v1 events/labels and the cached IN-matrix. Those
S1 receipts are excluded from the laptop<->VM sync (logs/ is pull-only there, by design); pushed via
`gcloud compute scp` before the run. F1's in-block ("the S1 way") lift was cross-checked against
report.json's own saved values at every fold and target -- exact match (max |diff| = 0.00e+00), asserted
in the script and confirmed in the log, since continuous p_10h scores make the top-q% mask independent
of this script's own RNG. Code Checker: script PASS (1 review round, 5 fixes: shared `top_k_mask`
import, the cross-check assert above, a 94-drift-column assert, a per-fold n_block cross-check between
`harness.build_folds` and the saved CSVs, a shift=None count per fold). This log/NUMBERS section went
through 2 review rounds: round 1 found 3 missing brief items (the full F1 per-fold table, the F2 main
table's event count/reach/chance(all), every top-20 column's shift listed) and 8 overclaim/wording
issues, all fixed below; round 2 found 2 small label/receipt fixes, also applied. Final verdict at the
end of this entry.

**Receipt check (checker's fix):** sha256 of `report.json` and all 16 per-fold CSVs matches, laptop
vs the VM, on every one of the 17 files -- the scp push did not alter anything, on top of the exact
in-block cross-check above. Full laptop/VM sha256 pairs: `research/model/logs/s1f_input_shas.log`.

### F1: fixed cut-off test (what a live system would actually have)

Folds 1-7 (fold 0 has no earlier block, not scored). Rule A = cutoff from the immediately previous
block; Rule B = cutoff pooled over all earlier blocks; "in-block" = S1's own hindsight ranking on the
same fold, included only for comparison over the same months. No (rule, fold, target) cell had 0 picks.

| target | rule | pooled lift (folds 1-7) | 98.75% CI |
|---|---|---|---|
| top 1% | Rule A (previous block) | 0.0782 | (0.0619, 0.0928) |
| top 1% | Rule B (all earlier blocks) | 0.0767 | (0.0589, 0.0938) |
| top 1% | in-block (S1's own ranking) | 0.0830 | (0.0670, 0.0986) |
| top 10% | Rule A (previous block) | 0.0385 | (0.0297, 0.0469) |
| top 10% | Rule B (all earlier blocks) | 0.0370 | (0.0279, 0.0459) |
| top 10% | in-block (S1's own ranking) | 0.0404 | (0.0328, 0.0487) |

**checker's fix (overclaim):** the point estimates are lower for both fixed rules than for in-block at
both targets. The 98.75% intervals overlap heavily between every rule pair above, and this entry does
not test the difference between them -- "loses a bit of edge, as expected" is not shown by this table;
only "the point estimate is lower" is.

#### F1 full per-fold tables (folds 1-7; no cell had n=0; checker's fix -- the brief's own table, not just a pointer to the JSON)

**top 1%, Rule A (cutoff = previous block's quantile):**

| fold | c_k | n | picks/active-day | share | reach_10h | chance_10h | gap | lift |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.7432 | 9622 | 320.7 | 0.0208 | 0.6407 | 0.6998 | -0.0591 | 0.0583 |
| 2 | 0.8045 | 8070 | 269.0 | 0.0168 | 0.6978 | 0.7437 | -0.0459 | 0.0948 |
| 3 | 0.8416 | 1598 | 53.3 | 0.0034 | 0.6984 | 0.7502 | -0.0518 | 0.0898 |
| 4 | 0.7576 | 3892 | 129.7 | 0.0082 | 0.6745 | 0.7062 | -0.0318 | 0.0839 |
| 5 | 0.7405 | 7175 | 239.2 | 0.0154 | 0.6903 | 0.7251 | -0.0348 | 0.0770 |
| 6 | 0.7772 | 2240 | 74.7 | 0.0053 | 0.7045 | 0.7449 | -0.0405 | 0.0883 |
| 7 | 0.7321 | 3032 | 131.8 | 0.0097 | 0.6768 | 0.7116 | -0.0348 | 0.0595 |

**top 1%, Rule B (cutoff = all earlier blocks pooled):**

| fold | c_k | n | picks/active-day | share | reach_10h | chance_10h | gap | lift |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.7432 | 9622 | 320.7 | 0.0208 | 0.6407 | 0.6998 | -0.0591 | 0.0583 |
| 2 | 0.7814 | 10600 | 353.3 | 0.0220 | 0.6857 | 0.7384 | -0.0528 | 0.0879 |
| 3 | 0.8098 | 2452 | 81.7 | 0.0051 | 0.6937 | 0.7470 | -0.0533 | 0.0883 |
| 4 | 0.7994 | 2254 | 75.1 | 0.0047 | 0.6788 | 0.7074 | -0.0286 | 0.0870 |
| 5 | 0.7903 | 3891 | 129.7 | 0.0084 | 0.7283 | 0.7397 | -0.0114 | 0.1004 |
| 6 | 0.7883 | 1878 | 62.6 | 0.0045 | 0.7103 | 0.7472 | -0.0369 | 0.0919 |
| 7 | 0.7822 | 1528 | 66.4 | 0.0049 | 0.6904 | 0.7239 | -0.0335 | 0.0608 |

**top 1%, in-block (S1's own hindsight ranking, same fold -- for comparison only):**

| fold | n | picks/active-day | share | reach_10h | chance_10h | gap | lift |
|---|---|---|---|---|---|---|---|
| 1 | 4633 | 154.4 | 0.0100 | 0.6724 | 0.7121 | -0.0397 | 0.0777 |
| 2 | 4815 | 160.5 | 0.0100 | 0.7159 | 0.7518 | -0.0359 | 0.1048 |
| 3 | 4768 | 158.9 | 0.0100 | 0.6768 | 0.7354 | -0.0586 | 0.0830 |
| 4 | 4772 | 159.1 | 0.0100 | 0.6660 | 0.7038 | -0.0378 | 0.0778 |
| 5 | 4653 | 155.1 | 0.0100 | 0.7191 | 0.7361 | -0.0170 | 0.0948 |
| 6 | 4217 | 140.6 | 0.0100 | 0.6803 | 0.7354 | -0.0551 | 0.0738 |
| 7 | 3117 | 135.5 | 0.0100 | 0.6760 | 0.7105 | -0.0345 | 0.0598 |

**top 10%, Rule A (cutoff = previous block's quantile):**

| fold | c_k | n | picks/active-day | share | reach_10h | chance_10h | gap | lift |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.4988 | 84285 | 2809.5 | 0.1820 | 0.5437 | 0.6308 | -0.0871 | 0.0303 |
| 2 | 0.5768 | 67362 | 2245.4 | 0.1399 | 0.5839 | 0.6821 | -0.0982 | 0.0425 |
| 3 | 0.6209 | 20015 | 667.2 | 0.0420 | 0.6348 | 0.7075 | -0.0726 | 0.0690 |
| 4 | 0.5222 | 45326 | 1510.9 | 0.0950 | 0.5889 | 0.6606 | -0.0717 | 0.0439 |
| 5 | 0.5164 | 61876 | 2062.5 | 0.1330 | 0.5675 | 0.6517 | -0.0843 | 0.0275 |
| 6 | 0.5506 | 29699 | 990.0 | 0.0704 | 0.5934 | 0.6857 | -0.0923 | 0.0365 |
| 7 | 0.5126 | 29546 | 1284.6 | 0.0948 | 0.5837 | 0.6485 | -0.0648 | 0.0295 |

**top 10%, Rule B (cutoff = all earlier blocks pooled):**

| fold | c_k | n | picks/active-day | share | reach_10h | chance_10h | gap | lift |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.4988 | 84285 | 2809.5 | 0.1820 | 0.5437 | 0.6308 | -0.0871 | 0.0303 |
| 2 | 0.5446 | 84424 | 2814.1 | 0.1754 | 0.5694 | 0.6714 | -0.1020 | 0.0387 |
| 3 | 0.5752 | 30399 | 1013.3 | 0.0638 | 0.6119 | 0.6954 | -0.0835 | 0.0581 |
| 4 | 0.5629 | 31257 | 1041.9 | 0.0655 | 0.6094 | 0.6735 | -0.0641 | 0.0515 |
| 5 | 0.5538 | 45319 | 1510.6 | 0.0974 | 0.5884 | 0.6667 | -0.0783 | 0.0335 |
| 6 | 0.5532 | 28978 | 965.9 | 0.0687 | 0.5947 | 0.6866 | -0.0919 | 0.0369 |
| 7 | 0.5481 | 21338 | 927.7 | 0.0685 | 0.6013 | 0.6607 | -0.0594 | 0.0350 |

**top 10%, in-block (S1's own hindsight ranking, same fold -- for comparison only):**

| fold | n | picks/active-day | share | reach_10h | chance_10h | gap | lift |
|---|---|---|---|---|---|---|---|
| 1 | 46321 | 1544.0 | 0.1000 | 0.5807 | 0.6580 | -0.0773 | 0.0401 |
| 2 | 48142 | 1604.7 | 0.1000 | 0.6064 | 0.6963 | -0.0898 | 0.0509 |
| 3 | 47677 | 1589.2 | 0.1000 | 0.5883 | 0.6794 | -0.0912 | 0.0505 |
| 4 | 47714 | 1590.5 | 0.1000 | 0.5858 | 0.6584 | -0.0726 | 0.0430 |
| 5 | 46521 | 1550.7 | 0.1000 | 0.5869 | 0.6655 | -0.0785 | 0.0332 |
| 6 | 42168 | 1405.6 | 0.1000 | 0.5738 | 0.6721 | -0.0983 | 0.0306 |
| 7 | 31166 | 1355.0 | 0.1000 | 0.5810 | 0.6461 | -0.0651 | 0.0292 |

"picks/active-day" = picks / (days with >=1 event in the block), not calendar days -- the brief's n_days
is `df["day"].nunique()` within the block, not the block's full calendar span (which is up to 30 days,
or 23 for fold 7).

### F2: why are folds 5-7 weaker?

Columns marked READ come straight from S1's saved `report.json` (training-time numbers, not
recomputed). COMPUTED columns are new to this check: `gap_all` = reach_10h_all - chance_10h_all; the
vol_48-vs-other-94-drift split re-reads each fold's `val_permutation_importance.csv` with the SAME
positive-importance-only, same-total convention `s1_report.py`'s own `drift_share_by_fold` uses --
cross-checked to equal that saved total exactly, all 8 folds (the log's `check_ok=True` on every line).

#### F2 main table, in full (checker's fix: event count and reach/chance(all) added -- n_block is COMPUTED (harness.build_folds' test_ids, cross-checked against the saved CSV row counts), reach/chance(all) are READ from report.json's m1_hit_rate)

| fold | n_block (COMPUTED) | reach_10h(all) (READ) | chance_10h(all) (READ) | gap(all) (COMPUTED) | lift@10% (READ) | lift@1% (READ) | drift share vol_48 (COMPUTED) | drift share other 94 (COMPUTED) | top column (READ) | top-col share (READ) |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 428849 | 0.3296 | 0.4507 | -0.1211 | 0.0326 | 0.0922 | 0.0722 | 0.0151 | sigma | 0.1986 |
| 1 | 463203 | 0.3295 | 0.4469 | -0.1174 | 0.0401 | 0.0777 | 0.1385 | 0.0092 | threshold | 0.2644 |
| 2 | 481419 | 0.3424 | 0.4831 | -0.1407 | 0.0509 | 0.1048 | 0.1605 | 0.0166 | threshold | 0.2866 |
| 3 | 476768 | 0.3259 | 0.4675 | -0.1416 | 0.0505 | 0.0830 | 0.1838 | 0.0063 | threshold | 0.3386 |
| 4 | 477137 | 0.3251 | 0.4408 | -0.1156 | 0.0430 | 0.0778 | 0.2258 | 0.0025 | threshold | 0.3810 |
| 5 | 465201 | 0.3275 | 0.4393 | -0.1118 | 0.0332 | 0.0948 | 0.3211 | 0.0024 | threshold | 0.4456 |
| 6 | 421678 | 0.3151 | 0.4439 | -0.1288 | 0.0306 | 0.0738 | 0.3902 | 0.0012 | threshold | 0.4819 |
| 7 | 311654 | 0.3284 | 0.4227 | -0.0943 | 0.0292 | 0.0598 | 0.3372 | 0.0007 | threshold | 0.4348 |

**checker's fix (overclaim):** "vol_48 ... overwhelmingly the dominant driver column by the later
folds" is wrong -- `threshold` is the top column in every one of folds 1-7 (0.26-0.48), above vol_48's
own 0.14-0.39 over the same folds. Corrected below: vol_48 is second only to `threshold`, and rising.

**Shift check** (event-level, refit = train+val per R1, vs that fold's test block; mean |shift| over the
drift and non-drift columns in each fold's own top 20):

| fold | drift cols in this fold's top 20 | mean \|shift\| drift cols | mean \|shift\| non-drift cols | top-20 cols with shift=None (zero IQR on the refit rows) |
|---|---|---|---|---|
| 0 | vol_48 (1 col) | 0.0502 | 0.2190 | 3/20 |
| 1 | vol_48 (1 col) | 0.0071 | 0.1504 | 2/20 |
| 2 | vol_48, net_volume_ratio_30 (2 cols) | 0.0352 | 0.2622 | 1/20 |
| 3 | vol_48 (1 col) | 0.0146 | 0.1226 | 2/20 |
| 4 | vol_48 (1 col) | 0.0052 | 0.1355 | 2/20 |
| 5 | vol_48, vratio (2 cols) | 0.0344 | 0.0634 | 2/20 |
| 6 | vol_48, vratio (2 cols) | 0.0261 | 0.1520 | 2/20 |
| 7 | vol_48 (1 col) | 0.0265 | 0.1275 | 2/20 |

**checker's fix (overclaim):** the "drift cols" mean above is over only 1-2 columns against roughly 17
non-drift columns per fold -- "non-drift shift larger at every fold" mostly says "vol_48's (and, in 3
folds, one other drift column's) own median barely moved," not that drift columns as a class move less.
vol_48's own median shift specifically is small in every fold (between 0.0052 and 0.0502 in absolute
value, fold 0 the largest) -- see the full per-column list below for the second drift column where one
exists (net_volume_ratio_30 in fold 2, vratio in folds 5-6).

#### F2 shift check: every top-20 column's shift, per fold (checker's fix -- the brief's own requirement; DRIFT columns marked)

**Fold 0** (3/20 columns had shift=None, zero IQR on the refit rows):

sigma=0.1391, threshold=-0.0105, DRIFT:vol_48=-0.0502, sigma_sym=0.1519, rv_eth_24h=0.2872, ret_btc_7d=-0.1443, ret_idx_7d_seg=-0.2234, ret_idx_24h=-0.1709, sandwich=-0.2009, volratio_eth=0.0210, weekend=None, ret_idx_24h_seg=-0.1745, abs_beta=0.0067, net_backstop_share_60=None, share_up_24h=-0.1887, rv_btc_1h=0.4473, rv_btc_7d=1.1512, z_ratio=-0.0018, net_adl_ratio_60=None, rank90_idx_abs_ret_7d_seg=-0.1841

**Fold 1** (2/20 columns had shift=None, zero IQR on the refit rows):

threshold=0.0013, sigma=0.0315, DRIFT:vol_48=-0.0071, sigma_sym=0.0312, sandwich=-0.3121, weekend=None, rank90_idx_rv_24h_seg=-0.5856, ret_btc_7d=0.2887, ret_idx_7d_seg=0.3884, ret_btc_1h=0.0215, abs_beta=0.0246, sess_europe=0.0000, volratio_btc=-0.2147, rv_btc_24h=-0.1477, sign_beta=None, rv_btc_7d=-0.2083, ps_efficiency=0.1561, ret_idx_24h_seg=-0.0126, trig_sym=0.0000, b_fund_mean_7d=-0.1324

**Fold 2** (1/20 columns had shift=None, zero IQR on the refit rows):

threshold=-0.0051, sigma=0.0911, DRIFT:vol_48=0.0496, sigma_sym=0.0813, sandwich=-0.0176, weekend=0.0000, abs_beta=0.0119, rank90_idx_abs_ret_7d_seg=0.5842, ps_efficiency=0.0026, ret_idx_7d_seg=-0.7114, sign_beta=None, ret_btc_1h=-0.1305, DRIFT:net_volume_ratio_30=-0.0208, coherence_7d=-0.1584, rv_btc_24h=1.1103, rv_eth_1h=0.4490, ret_btc_7d=-1.0873, z_ratio=-0.0165, trig_sym=0.0000, sess_europe=0.0000

**Fold 3** (2/20 columns had shift=None, zero IQR on the refit rows):

threshold=0.0059, DRIFT:vol_48=0.0146, sigma=-0.0049, sandwich=-0.1890, sigma_sym=-0.0037, weekend=0.0000, volratio_btc=0.2289, rv_btc_24h=0.8299, rank90_idx_rv_24h_seg=-0.0421, abs_beta=0.0032, ret_btc_7d=0.2583, ps_efficiency=0.0511, ret_idx_7d_seg=0.2250, z_ratio=-0.0068, trig_sym=0.0000, sign_beta=None, mkt_liq_ratio_7d_28d=-0.2202, sess_europe=0.0000, mins_since_trade_b=None, ret_eth_1h=0.0148

**Fold 4** (2/20 columns had shift=None, zero IQR on the refit rows):

threshold=0.0158, DRIFT:vol_48=-0.0052, sigma=-0.0051, sandwich=-0.3195, weekend=0.0000, sigma_sym=-0.0075, ps_efficiency=0.1373, mins_since_trade_a=None, rv_btc_24h=0.1783, ret_btc_7d=0.1696, z_ratio=-0.0049, mins_since_trade_b=None, ret_idx_7d_seg=0.2189, trig_sym=0.0000, mkt_liq_ratio_7d_28d=0.1891, sess_europe=0.0000, abs_beta=0.0221, vol_slope=-0.0012, volratio_btc=0.0538, rv_idx_7d=-0.9804

**Fold 5** (2/20 columns had shift=None, zero IQR on the refit rows):

threshold=-0.0441, DRIFT:vol_48=-0.0397, sigma=0.0173, sandwich=-0.2796, ps_efficiency=0.1330, mins_since_trade_a=None, n_other_triggers_same_bar=0.0508, weekend=0.0000, trig_sym=0.0000, abs_beta=-0.0173, mins_since_trade_b=None, sess_europe=0.0000, z_ratio=-0.0128, n_triggers_prev_24h=0.2412, volratio_idx_seg=-0.1100, threshold_sym=0.0271, vol_slope=-0.0187, crossings_7d=0.0000, DRIFT:vratio=-0.0291, rank90_idx_abs_ret_7d_seg=0.0618

**Fold 6** (2/20 columns had shift=None, zero IQR on the refit rows):

threshold=0.0300, DRIFT:vol_48=0.0108, sigma=0.1107, sandwich=-0.0323, abs_beta=0.0015, ps_efficiency=0.0655, volratio_btc=-0.0945, rank90_idx_rv_24h_seg=0.8466, mins_since_trade_a=None, rank90_idx_abs_ret_7d_seg=0.3638, trig_sym=0.0000, mins_since_trade_b=None, ps_max_step=-0.0702, crossings_7d=0.0000, b_ctx_impact_spread_bp=0.4270, corr_1m_24h=0.0041, z_ratio=-0.0273, a_slip_buy_1k=0.3191, vol_slope=-0.0390, DRIFT:vratio=-0.0413

**Fold 7** (2/20 columns had shift=None, zero IQR on the refit rows):

threshold=-0.0288, DRIFT:vol_48=-0.0265, sigma=0.1450, sandwich=-0.2118, abs_beta=0.0375, sigma_sym=0.1352, trig_sym=0.0000, ps_efficiency=0.1504, volratio_idx_seg=-0.4847, rv_btc_24h=0.1003, corr_1m_24h=-0.2069, z_ratio=-0.0133, volratio_btc=-0.0586, mins_since_trade_b=None, mins_since_trade_a=None, vol_slope=-0.0367, neutrality=0.0876, mkt_liq_ratio_7d_28d=-0.2689, n_other_triggers_same_bar=-0.1262, rank90_idx_rv_24h_seg=0.0759

| number | M/A | where |
|---|---|---|
| vol_48's OWN drift share rises sharply and close to monotonically from fold 0 (0.072) to fold 6 (0.390), then dips slightly at fold 7 (0.337) -- it is second only to `threshold` by the later folds (threshold 0.43-0.48, vol_48 0.32-0.39), and the gap between them narrows a lot over the window. The other 94 drift columns' combined share, by contrast, SHRINKS across the same folds (0.015 at fold 0 down to 0.0007 at fold 7) | M | table above; research/model/logs/s1f_followups.log F2 print lines |
| **checker's fix (overclaim):** per-fold lift is a point estimate with no per-fold interval here. lift@10% peaks at folds 2-3 (0.0509, 0.0505) and is lowest at fold 7 (0.0292). lift@1% is uneven -- fold 5 is 0.0948, close to fold 2's peak of 0.1048 -- and is also lowest at fold 7 (0.0598). Neither "the weakening is real" nor "genuinely weakens" is shown by point estimates alone | M | table above |
| The shift check does not show the drift columns in a fold's own top 20 moving systematically more than the non-drift columns: the drift-column mean is over only 1-2 columns per fold (vol_48 alone, or vol_48 plus one other), and vol_48's own median shift is small (0.0052-0.0502 in absolute value) in every fold, including 5-7. It does not track the rising drift-share trend either -- fold 0's shift (0.0502) is the largest of all 8, not the smallest | M | table above |
| 1-3 of each fold's top-20 columns had shift=None (zero IQR on the refit rows) -- small denominators for the non-drift mean in particular (roughly 17-19 columns, not a clean 20), noted here so the means above aren't read as over a full top 20 everywhere | M | table above |

**checker's fix (overclaim, median/IQR's own limit):** the median/IQR shift only detects a move in the
median. It cannot see a change in spread, in the tails, or in a column's relationship to the label --
**what the tables show, no cause claimed beyond them:** the model leans increasingly hard on `threshold`
and, second to it, specifically on vol_48 (not the drift group broadly) as the folds progress, and the
lift is lowest at fold 7 of all 8 (point estimates, not tested against each other) -- but the top-20
columns show no larger median shift in folds 5-7 than in the earlier folds. This check does not test
changes in spread, tails or the column-to-label relationship, so it cannot rule those out as a cause;
it only shows that a median shift in the top-20 columns is not the visible story here.

**10-line summary** (also at the end of the log): fixed cutoffs' point estimates are lower than S1's own
hindsight ranking at both targets, with heavily overlapping intervals (not tested against each other);
Rule A and Rule B are close to each other; no (rule,fold) cell had 0 picks; lift@10% peaks at folds 2-3
and is lowest at fold 7; lift@1% is uneven (fold 5 near the peak) and also lowest at fold 7; `threshold`
is the top driver column in every one of folds 1-7, with vol_48 second and rising (0.14 to 0.39 of
folds 1-7); the other 94 drift columns' combined share shrinks across the same folds; the shift check's
drift-column mean is over only 1-2 columns per fold, vol_48's own median shift stays small throughout
(largest at fold 0, not folds 5-7), and this check cannot see spread/tail/label-relationship changes;
gate verdict is still FAIL (NUMBERS [HL-MODEL1-S1]).

Code Checker: script PASS; log/NUMBERS PASS (round 2, after 2 small label/receipt fixes: n_block
relabelled COMPUTED not READ, and the laptop/VM sha256 pairs moved to their own committed log).


## [HL-MODEL1-S1-G] Top 1% deep dive: why it works and where it fails (user, 2026-11-06/07)

Brief: `docs/prompts/HL_MODEL1_S1_TOP1_DEEP.md` (amended by the planner: G3's proof 2026-11-06; G7
added 2026-11-06; distance-to-mu switched to sigma 2026-11-07; G8 added 2026-11-07, then corrected the
same day to "distance vs the model's probability," not reversion). Descriptive only -- the gate verdict
(FAIL, NUMBERS [HL-MODEL1-S1]) does not change; every slice here was chosen after seeing results, so a
good number is a lead, not a pass.

**Receipts.** Main run: `research/model/s1g_top1_deep.py` sha256
`8407acc1294db2c5227786acf0d8afc25e6b7fa4f66e1031aa30208f78168a7a`, on the GCP VM
(`research/model/logs/s1/s1g_top1_deep.log`), git_head 41a5f2f (120 uncommitted paths at run time --
this script and its brief were among them, now committed), cache manifest cache_sha256
`bd5dc254...831b` (matches the frozen v1 cache). Runtime 3,054s (~51 min). `fold*_coefs.csv` (G3's
input) was pushed to the VM via `gcloud compute scp` before this run, sha256-verified laptop vs VM for
all 8 files -- the pairs are in `research/model/logs/s1/s1g_coefs_push_shas.log`.

The file was edited twice after that run, to the version now being committed, sha256
`8f0dfa08e90fe0d3da88472df19c4e69f0e51238c872f7a0f78333cced6b220c`. Both edits ran as separate small
follow-up passes (`research/model/s1g_distance_patch.py`) rather than re-running the whole script (G3's
preprocessing alone is ~41 of the 51 minutes):
- **Edit 1** (sha256 `736e762efd8cf6c42db9364dec3900e831e50169ccec2bda68650b17b4864579`, size-in-sigma):
  changed only `_distance_to_mu` (added `_quartiles` helper) and one print line. Exact diff in
  `research/model/logs/s1/s1g_top1_deep_distance_diff.log` -- reconstructed precisely from this
  session's own edit transcript (neither version was ever committed to git, so no `git diff` exists,
  but the two edits applied are known exactly). Evidence this changed nothing else: the patch run
  recomputed the SAME pick sets (cross-checked against S1-F's saved per-fold n/c_k, same as the main
  run), and its |z| x sigma medians -- now the JSON-only field `abs_z_times_sigma_json_only` -- are
  0.014631 / 0.014909 / 0.016512 at q=0.01/0.005/0.001, matching the main run's own log lines exactly.
  `s1g_report.json` was rewritten in place by this pass; only `g7_tighter_cutoffs.distance_by_q`
  changed, nothing else in the file.
- **Edit 2** (G8, this NUMBERS section): added the `g8_distance_vs_probability` function; no change to
  any G1-G7 code. Run via the same follow-up script, which also added the new top-level
  `g8_distance_vs_probability` key to `s1g_report.json` (`distance_by_q` was recomputed again in the
  same pass -- idempotent, identical numbers to Edit 1's run). This pass ran on the LAPTOP, not the VM,
  and in doing so it overwrote Edit 1's own `s1g_distance_patch.log` (that log no longer shows Edit 1's
  sha or timestamp) -- see `research/model/logs/s1/s1g_top1_deep_distance_diff.log` for the full
  v1->v2->v3 chain.

**Pick set** = S1-F Rule A, q=1%, folds 1-7 (in test block k, events with p_10h >= the 99th percentile
of block k-1's p_10h): **n=35,629**, cross-checked (assert) against S1-F's own saved per-fold n and
c_k, not just the 35,629 total -- exact match, every fold. **Rest** = that block's other usable events.
G7/G8 repeat this at q=0.5% (n=17,699) and q=0.1% (n=3,638), same rule, same code path, no prior saved
value to check against for those two.

### G1. Trade count

"Day" below is the UTC day of t0 (entry_time + 30 min), the harness's own event-day convention.

| fold | median | mean | p10 | p90 | max | n_days |
|---|---|---|---|---|---|---|
| 1 | 241.5 | 320.7 | 86.8 | 669.4 | 799 | 30 |
| 2 | 153.0 | 269.0 | 49.1 | 586.3 | 1058 | 30 |
| 3 | 30.5 | 53.3 | 8.5 | 119.8 | 289 | 30 |
| 4 | 96.0 | 129.7 | 45.1 | 231.3 | 375 | 30 |
| 5 | 207.0 | 239.2 | 96.2 | 399.2 | 795 | 30 |
| 6 | 64.0 | 74.7 | 17.9 | 134.3 | 172 | 30 |
| 7 | 103.0 | 131.8 | 55.6 | 252.2 | 405 | 23 |
| pooled | 110.0 | 175.5 | 24.0 | 403.2 | 1058 | 203 |

| fold | peak | median | p90 |
|---|---|---|---|
| 1 | 346 | 49.00 | 160.00 |
| 2 | 326 | 30.00 | 138.00 |
| 3 | 138 | 5.00 | 20.00 |
| 4 | 177 | 20.00 | 60.00 |
| 5 | 295 | 36.00 | 96.00 |
| 6 | 63 | 13.00 | 31.00 |
| 7 | 111 | 22.00 | 57.00 |
| pooled | 346 | 22.00 | 94.00 |

peak per single coin: ZRO = 129; n_coins traded = 192

Convention (Checker-reviewed, accepted): "open at once" is time-weighted over the span from the first
pick's open to the last pick's close within the scope shown (not the full calendar) -- a day with zero
picks contributes nothing to this span by construction. The peak does not depend on this choice; the
median/p90 do.

### G2. Same starting chance, different result

Pooled folds 1-7, chance_10h cut into 10 bins by its own deciles (all usable block events, not just
picks).

| decile | chance_10h range | n_picks | reach_picks | n_rest | reach_rest | diff |
|---|---|---|---|---|---|---|
| 0 | 0.000-0.160 | 24 | 0.2083 | 290679 | 0.0934 | 0.1150 |
| 1 | 0.180-0.240 | 44 | 0.3182 | 257674 | 0.1688 | 0.1494 |
| 2 | 0.260-0.320 | 128 | 0.3750 | 333242 | 0.2218 | 0.1532 |
| 3 | 0.340-0.380 | 255 | 0.4667 | 294450 | 0.2669 | 0.1998 |
| 4 | 0.400-0.440 | 499 | 0.4870 | 321090 | 0.3059 | 0.1811 |
| 5 | 0.460-0.500 | 1040 | 0.5385 | 336127 | 0.3451 | 0.1934 |
| 6 | 0.520-0.560 | 1840 | 0.5679 | 330094 | 0.3864 | 0.1816 |
| 7 | 0.580-0.620 | 3302 | 0.6127 | 301638 | 0.4274 | 0.1853 |
| 8 | 0.640-0.680 | 5180 | 0.6556 | 248988 | 0.4662 | 0.1894 |
| 9 | 0.700-1.000 | 23317 | 0.7148 | 347449 | 0.5225 | 0.1923 |

In every decile, picks reach more often than the rest of that same decile -- the gap (diff column) is
roughly flat at 0.149-0.200 across deciles 1-9, lowest in decile 0 (thin, n=24 picks). 23,317 of the
35,629 picks (65%) sit in decile 9 alone (chance_10h 0.70-1.00), so the "same starting position"
comparison is weakest exactly where most of the picks are.

### G3. Why the model picked them (exact for a linear model)

**Proof (amended by the planner, see the brief):** the refit's step intercepts `b` were never saved by
`s1_run.py` -- checked directly against `fold*_coefs.csv`, `fold*_grid.json`, `fold*_done.json`; not
present in any of them. p_10h is strictly increasing in eta=X.w within a fold (same b's for every row),
so the proof is: the rebuilt eta separates picks from rest perfectly, and Spearman(eta, saved p_10h) >=
0.999999 over the block. **Both held in every one of folds 1-7** (separated=True, spearman=1.000000
everywhere, to 6 decimals, each with a real margin -- e.g. fold 1: min_eta_picks=1.347395 >
max_eta_rest=1.347322) -- the rebuilt eta orders every test event exactly as the saved p_10h does.

**Not covered by this proof:** the proof is about ranking (eta's order), not about the absolute
contribution levels below. A constant shift added to every event's eta would still pass both checks
but would move every "mean contribution" number here by that same constant -- so the per-column/
per-group **levels** are not proven exact, only the **pick-minus-rest differences** are the load-bearing
result.

**Fold 1** (n_test=463,203, n_picks=9,622): top 20 columns by |diff| --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.5091 | -0.0126 | +0.5217 |
| threshold | events | +0.3190 | -0.0064 | +0.3254 |
| sandwich | G2 | +0.0844 | -0.0605 | +0.1449 |
| sigma | events | +0.0784 | -0.0080 | +0.0864 |
| abs_beta | G2 | +0.0655 | +0.0043 | +0.0612 |
| mins_since_trade_b | events | +0.0390 | +0.0011 | +0.0379 |
| vratio | G2 | +0.0374 | -0.0003 | +0.0376 |
| mins_since_trade_a | events | +0.0391 | +0.0016 | +0.0375 |
| ps_efficiency | G5 | +0.0111 | -0.0122 | +0.0233 |
| z_ratio | G2 | -0.0178 | +0.0026 | -0.0204 |
| a_slip_buy_1k | G8 | +0.0209 | +0.0028 | +0.0181 |
| ps_max_step | G5 | +0.0148 | -0.0028 | +0.0176 |
| trig_sym | G2 | +0.0153 | -0.0000 | +0.0153 |
| sigma_sym | G2 | +0.0168 | +0.0020 | +0.0148 |
| sign_beta | G2 | +0.0274 | +0.0129 | +0.0146 |
| volratio_btc | G9 | +0.0303 | +0.0158 | +0.0145 |
| a_rv_7d | G4 | +0.0032 | -0.0105 | +0.0137 |
| sess_europe | G4 | +0.0105 | -0.0031 | +0.0136 |
| ret_btc_7d | G9 | -0.0402 | -0.0534 | +0.0131 |
| rank90_idx_rv_24h_seg | G9 | +0.0800 | +0.0690 | +0.0111 |
group totals (diff = picks - rest): G2 +0.2981, G3 +0.0070, G4 +0.0464, G5 +0.0531, G6 +0.0038, G7
+0.0115, G8 +0.0342, G9 +0.0606, coin_one_hot +0.0003, events +1.0148, missing_indicator -0.0031

**Fold 2** (n_test=481,419, n_picks=8,070): top 20 --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.5564 | +0.0059 | +0.5505 |
| threshold | events | +0.2939 | -0.0011 | +0.2950 |
| sandwich | G2 | +0.2224 | -0.0042 | +0.2266 |
| sigma | events | +0.1578 | -0.0203 | +0.1780 |
| mins_since_trade_a | events | +0.0526 | +0.0059 | +0.0468 |
| vratio | G2 | +0.0389 | +0.0016 | +0.0372 |
| sigma_sym | G2 | -0.0294 | +0.0072 | -0.0366 |
| coherence_7d | G9 | +0.0380 | +0.0016 | +0.0364 |
| mins_since_trade_b | events | +0.0375 | +0.0051 | +0.0324 |
| ps_efficiency | G5 | +0.0295 | -0.0015 | +0.0310 |
| ret_btc_1h | G9 | +0.0061 | -0.0197 | +0.0258 |
| ret_btc_7d | G9 | +0.1259 | +0.1002 | +0.0256 |
| volratio_btc | G9 | +0.0056 | -0.0157 | +0.0213 |
| ps_max_step | G5 | +0.0195 | -0.0014 | +0.0209 |
| rank90_idx_abs_ret_7d | G9 | +0.0907 | +0.0698 | +0.0208 |
| ret_idx_7d_seg | G9 | -0.0903 | -0.0717 | -0.0186 |
| rv_btc_24h | G9 | -0.1118 | -0.0938 | -0.0181 |
| rank90_idx_abs_ret_7d_seg | G9 | +0.0639 | +0.0460 | +0.0179 |
| rv_btc_7d | G9 | -0.0642 | -0.0468 | -0.0173 |
| weekend | G4 | +0.0142 | -0.0012 | +0.0154 |
group totals: G2 +0.2432, G3 +0.0041, G4 +0.0306, G5 +0.0487, G6 +0.0076, G7 +0.0093, G8 +0.0191, G9
+0.1225, coin_one_hot +0.0014, events +1.1108, missing_indicator -0.0002

**Fold 3** (n_test=476,768, n_picks=1,598): top 20 --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.7590 | +0.0032 | +0.7559 |
| threshold | events | +0.3207 | -0.0017 | +0.3224 |
| sandwich | G2 | +0.1334 | -0.0365 | +0.1699 |
| abs_beta | G2 | +0.1201 | -0.0013 | +0.1214 |
| sigma | events | +0.1046 | +0.0258 | +0.0788 |
| mins_since_trade_a | events | +0.0848 | +0.0101 | +0.0746 |
| mins_since_trade_b | events | +0.0748 | +0.0080 | +0.0668 |
| vratio | G2 | +0.0564 | -0.0003 | +0.0567 |
| rv_btc_24h | G9 | -0.0360 | -0.0663 | +0.0303 |
| neutrality | G2 | +0.0235 | -0.0008 | +0.0243 |
| ps_efficiency | G5 | +0.0195 | -0.0047 | +0.0242 |
| ps_max_step | G5 | +0.0187 | -0.0010 | +0.0198 |
| rank90_idx_rv_24h_seg | G9 | +0.0240 | +0.0056 | +0.0184 |
| rank90_idx_abs_ret_7d | G9 | -0.0137 | -0.0318 | +0.0180 |
| z_ratio | G2 | -0.0166 | +0.0003 | -0.0169 |
| rank90_idx_abs_ret_7d_seg | G9 | -0.0126 | -0.0293 | +0.0166 |
| crossings_7d | G2 | +0.0160 | +0.0007 | +0.0152 |
| sign_beta | G2 | +0.0171 | +0.0020 | +0.0152 |
| threshold_sym | G2 | +0.0130 | -0.0007 | +0.0137 |
| corr_1m_24h | G2 | +0.0246 | +0.0110 | +0.0136 |
group totals: G2 +0.4321, G3 +0.0063, G4 +0.0207, G5 +0.0543, G6 -0.0033, G7 +0.0047, G8 +0.0115, G9
+0.1191, coin_one_hot +0.0000, events +1.3011, missing_indicator +0.0053

**Fold 4** (n_test=477,137, n_picks=3,892): top 20 --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.6561 | -0.0090 | +0.6651 |
| threshold | events | +0.3177 | -0.0085 | +0.3263 |
| sandwich | G2 | +0.0876 | -0.0598 | +0.1474 |
| sigma | events | +0.1227 | +0.0178 | +0.1050 |
| mins_since_trade_b | events | +0.0727 | +0.0031 | +0.0696 |
| abs_beta | G2 | +0.0699 | +0.0011 | +0.0688 |
| mins_since_trade_a | events | +0.0672 | +0.0037 | +0.0635 |
| vratio | G2 | +0.0413 | -0.0017 | +0.0430 |
| z_ratio | G2 | -0.0166 | +0.0013 | -0.0179 |
| ps_efficiency | G5 | +0.0066 | -0.0102 | +0.0167 |
| threshold_sym | G2 | +0.0142 | -0.0020 | +0.0162 |
| trig_sym | G2 | +0.0156 | +0.0013 | +0.0143 |
| neutrality | G2 | +0.0149 | +0.0022 | +0.0128 |
| crossings_7d | G2 | +0.0121 | +0.0002 | +0.0119 |
| rank90_idx_abs_ret_7d_seg | G9 | +0.0060 | -0.0057 | +0.0118 |
| ret_btc_7d | G9 | -0.0055 | -0.0165 | +0.0111 |
| vol_slope | G2 | -0.0117 | -0.0009 | -0.0108 |
| ps_max_step | G5 | +0.0096 | -0.0011 | +0.0107 |
| rank90_idx_abs_ret_7d | G9 | +0.0075 | -0.0005 | +0.0079 |
| ret_eth_24h | G9 | +0.0026 | -0.0049 | +0.0074 |
group totals: G2 +0.2974, G3 +0.0043, G4 +0.0154, G5 +0.0489, G6 -0.0041, G7 +0.0058, G8 +0.0113, G9
+0.0435, coin_one_hot +0.0000, events +1.2390, missing_indicator -0.0031

**Fold 5** (n_test=465,201, n_picks=7,175): top 20 --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.6756 | -0.0232 | +0.6989 |
| threshold | events | +0.3399 | +0.0136 | +0.3263 |
| sandwich | G2 | +0.1040 | -0.0494 | +0.1535 |
| sigma | events | +0.1007 | -0.0056 | +0.1063 |
| mins_since_trade_a | events | +0.0419 | +0.0022 | +0.0397 |
| vratio | G2 | +0.0371 | -0.0013 | +0.0385 |
| abs_beta | G2 | +0.0286 | +0.0028 | +0.0259 |
| mins_since_trade_b | events | +0.0258 | +0.0023 | +0.0235 |
| ps_efficiency | G5 | +0.0117 | -0.0084 | +0.0201 |
| crossings_7d | G2 | +0.0181 | +0.0002 | +0.0179 |
| sigma_sym | G2 | -0.0169 | +0.0009 | -0.0178 |
| threshold_sym | G2 | +0.0167 | -0.0009 | +0.0176 |
| z_ratio | G2 | -0.0117 | +0.0012 | -0.0128 |
| a_slip_buy_1k | G8 | +0.0121 | +0.0015 | +0.0106 |
| trig_sym | G2 | +0.0119 | +0.0021 | +0.0098 |
| sess_europe | G4 | +0.0085 | +0.0001 | +0.0084 |
| ps_max_step | G5 | +0.0066 | -0.0015 | +0.0082 |
| vol_slope | G2 | -0.0098 | -0.0017 | -0.0081 |
| n_triggers_prev_24h | G9 | +0.0176 | +0.0100 | +0.0076 |
| r2 | events | +0.0000 | -0.0071 | +0.0071 |
group totals: G2 +0.2285, G3 +0.0028, G4 +0.0172, G5 +0.0308, G6 -0.0002, G7 +0.0121, G8 +0.0241, G9
+0.0181, coin_one_hot +0.0000, events +1.2014, missing_indicator -0.0014

**Fold 6** (n_test=421,678, n_picks=2,240): top 20 --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.8522 | -0.0003 | +0.8525 |
| threshold | events | +0.3267 | -0.0140 | +0.3407 |
| sandwich | G2 | +0.2251 | -0.0055 | +0.2306 |
| sigma | events | +0.0653 | -0.0099 | +0.0753 |
| vratio | G2 | +0.0220 | -0.0010 | +0.0231 |
| ps_efficiency | G5 | +0.0190 | -0.0035 | +0.0225 |
| mins_since_trade_a | events | +0.0175 | -0.0012 | +0.0187 |
| abs_beta | G2 | +0.0181 | -0.0003 | +0.0184 |
| crossings_7d | G2 | +0.0169 | -0.0012 | +0.0181 |
| mins_since_trade_b | events | +0.0179 | +0.0005 | +0.0174 |
| ps_max_step | G5 | +0.0142 | -0.0022 | +0.0164 |
| threshold_sym | G2 | +0.0132 | -0.0005 | +0.0137 |
| z_ratio | G2 | -0.0094 | -0.0006 | -0.0088 |
| rank90_idx_abs_ret_7d_seg | G9 | +0.0303 | +0.0215 | +0.0088 |
| sess_europe | G4 | +0.0067 | -0.0001 | +0.0069 |
| vol_slope | G2 | -0.0085 | -0.0020 | -0.0065 |
| trig_sym | G2 | +0.0073 | +0.0012 | +0.0061 |
| b_wallets_per_musd_1440 | G5 | +0.0013 | -0.0016 | +0.0028 |
| both_traded_share_24h | G2 | +0.0023 | -0.0003 | +0.0026 |
| a_slip_buy_1k | G8 | +0.0036 | +0.0011 | +0.0024 |
group totals: G2 +0.2966, G3 +0.0006, G4 +0.0081, G5 +0.0435, G6 +0.0002, G7 +0.0028, G8 +0.0064, G9
+0.0097, coin_one_hot +0.0000, events +1.3046, missing_indicator -0.0003

**Fold 7** (n_test=311,654, n_picks=3,032): top 20 --
| column | group | picks | rest | diff |
|---|---|---|---|---|
| vol_48 | events | +0.7667 | -0.0142 | +0.7809 |
| threshold | events | +0.3322 | +0.0118 | +0.3203 |
| sandwich | G2 | +0.1352 | -0.0402 | +0.1754 |
| sigma | events | +0.0822 | -0.0169 | +0.0991 |
| abs_beta | G2 | +0.0511 | +0.0015 | +0.0496 |
| ps_efficiency | G5 | +0.0157 | -0.0102 | +0.0259 |
| z_ratio | G2 | -0.0220 | +0.0011 | -0.0230 |
| vratio | G2 | +0.0213 | -0.0006 | +0.0219 |
| threshold_sym | G2 | +0.0187 | -0.0002 | +0.0189 |
| trig_sym | G2 | +0.0160 | +0.0007 | +0.0153 |
| mins_since_trade_a | events | +0.0129 | -0.0015 | +0.0144 |
| crossings_7d | G2 | +0.0124 | +0.0008 | +0.0115 |
| neutrality | G2 | +0.0114 | +0.0019 | +0.0095 |
| vol_slope | G2 | -0.0111 | -0.0026 | -0.0086 |
| ps_max_step | G5 | +0.0069 | -0.0010 | +0.0079 |
| volratio_btc | G9 | +0.0081 | +0.0013 | +0.0069 |
| mins_since_trade_b | events | +0.0064 | -0.0004 | +0.0068 |
| volratio_idx_seg | G9 | +0.0119 | +0.0052 | +0.0067 |
| b_wallets_per_musd_1440 | G5 | +0.0061 | -0.0003 | +0.0064 |
| r2 | events | -0.0021 | -0.0079 | +0.0058 |
group totals: G2 +0.2769, G3 +0.0013, G4 +0.0049, G5 +0.0392, G6 +0.0006, G7 +0.0006, G8 +0.0012, G9
+0.0302, coin_one_hot +0.0000, events +1.2272, missing_indicator -0.0019

`vol_48` and `threshold` are the two largest positive diff columns in every one of folds 1-7, with
`sandwich` (G2, hedge quality) consistently third. By group diff, `events` (vol_48, threshold, sigma
and the other raw event-level columns) is the largest positive-diff group in every fold, `G2` (hedge
quality) second; **`G9` (market regime -- BTC/ETH/index returns, realised vol, market liquidity,
trigger counts, identical for every event of a 30-min bar; input group G8 is g8.parquet, order book,
a different group) is positive in all 7 folds**, from +0.0097 (fold 6) to +0.1225 (fold 2).

### G4. Fixed slices (q=1%, pooled folds 1-7)

Lift is measured within each slice, against that slice's own events. Tercile cut points come from all
block events, folds 1-7 pooled. `hour` and `weekend`/`weekday` come from entry_time (S1-D's own
convention), not from t0.

| slice | n_slice | n_picks | share | reach_10h | chance_10h | lift | lift_lo | lift_hi |
|---|---|---|---|---|---|---|---|---|
| side_z_pos | 1579364 | 17535 | 0.0111 | 0.6736 | 0.7238 | 0.0729 | 0.0530 | 0.0931 |
| side_z_neg | 1517696 | 18094 | 0.0119 | 0.6802 | 0.7196 | 0.0833 | 0.0647 | 0.1020 |
| yzy_in_leg | 24550 | 1827 | 0.0744 | 0.6519 | 0.6929 | 0.0417 | -0.0670 | 0.1516 |
| yzy_not | 3072510 | 33802 | 0.0110 | 0.6783 | 0.7232 | 0.0783 | 0.0642 | 0.0922 |
| vol_48_low | 1032354 | 160 | 0.0002 | 0.4063 | 0.5816 | -0.0409 | -0.1464 | 0.1509 |
| vol_48_mid | 1032353 | 706 | 0.0007 | 0.6331 | 0.6788 | 0.0854 | 0.0253 | 0.1424 |
| vol_48_high | 1032353 | 34763 | 0.0337 | 0.6791 | 0.7232 | 0.0591 | 0.0450 | 0.0726 |
| r2_low | 1032354 | 8847 | 0.0086 | 0.6392 | 0.6822 | 0.0441 | 0.0112 | 0.0751 |
| r2_mid | 1032353 | 9751 | 0.0094 | 0.6671 | 0.7124 | 0.0846 | 0.0567 | 0.1126 |
| r2_high | 1032353 | 17031 | 0.0165 | 0.7022 | 0.7474 | 0.1064 | 0.0930 | 0.1204 |
| sigma_low | 1032354 | 23938 | 0.0232 | 0.6975 | 0.7447 | 0.0995 | 0.0867 | 0.1129 |
| sigma_mid | 1032353 | 7255 | 0.0070 | 0.6503 | 0.6869 | 0.0952 | 0.0679 | 0.1226 |
| sigma_high | 1032353 | 4436 | 0.0043 | 0.6100 | 0.6540 | 0.0461 | 0.0071 | 0.0838 |
| abs_z_minus_thresh_low | 1032354 | 8837 | 0.0086 | 0.7301 | 0.7619 | 0.0939 | 0.0792 | 0.1080 |
| abs_z_minus_thresh_mid | 1032353 | 10717 | 0.0104 | 0.7027 | 0.7438 | 0.0839 | 0.0648 | 0.1035 |
| abs_z_minus_thresh_high | 1032353 | 16075 | 0.0156 | 0.6306 | 0.6847 | 0.0638 | 0.0441 | 0.0842 |
| hour_00_06 | 779466 | 7046 | 0.0090 | 0.6635 | 0.7089 | 0.0770 | 0.0511 | 0.1038 |
| hour_06_12 | 723510 | 10756 | 0.0149 | 0.6777 | 0.7283 | 0.0814 | 0.0537 | 0.1049 |
| hour_12_18 | 915928 | 11053 | 0.0121 | 0.6764 | 0.7228 | 0.0735 | 0.0472 | 0.1034 |
| hour_18_24 | 678156 | 6774 | 0.0100 | 0.6909 | 0.7226 | 0.0859 | 0.0583 | 0.1143 |
| weekend | 871778 | 9715 | 0.0111 | 0.6726 | 0.7206 | 0.0708 | 0.0407 | 0.1009 |
| weekday | 2225282 | 25914 | 0.0116 | 0.6786 | 0.7220 | 0.0811 | 0.0640 | 0.0983 |
| fold_1 | 463203 | 9622 | 0.0208 | 0.6407 | 0.6998 | 0.0583 | 0.0258 | 0.0912 |
| fold_2 | 481419 | 8070 | 0.0168 | 0.6978 | 0.7437 | 0.0948 | 0.0626 | 0.1313 |
| fold_3 | 476768 | 1598 | 0.0034 | 0.6984 | 0.7502 | 0.0898 | 0.0131 | 0.1978 |
| fold_4 | 477137 | 3892 | 0.0082 | 0.6745 | 0.7062 | 0.0839 | 0.0505 | 0.1236 |
| fold_5 | 465201 | 7175 | 0.0154 | 0.6903 | 0.7251 | 0.0770 | 0.0479 | 0.1062 |
| fold_6 | 421678 | 2240 | 0.0053 | 0.7045 | 0.7449 | 0.0883 | 0.0486 | 0.1313 |
| fold_7 | 311654 | 3032 | 0.0097 | 0.6768 | 0.7116 | 0.0595 | 0.0110 | 0.1012 |

tercile cuts: vol_48 [0.3287, 0.4395]; r2 [0.2722, 0.6754]; sigma [0.00954, 0.01595]; abs_z_minus_thresh
[0.1418, 0.3985]

Side of the spread (z>0 vs z<0) and YZY-in-leg vs not show no sharp split (YZY's own interval is wide
and crosses zero, n=1,827). `vol_48_low` is a point estimate of -0.04 on n=160 picks, with an interval
of (-0.146, 0.151) that crosses zero -- this slice cannot tell whether the edge is absent or just small-n
noise. `r2`'s point lift rises from low to high tercile (0.044 -> 0.085 -> 0.106); `sigma`'s point lift
instead FALLS (0.0995 -> 0.0952 -> 0.0461) -- the two columns move in opposite directions across their
own terciles. Fold-by-fold point lift ranges 0.058 (fold 1) to 0.095 (fold 2); every fold's interval sits
above zero, but these are point estimates and folds are not tested against each other.

### G5. Anatomy of the misses

| column | reached | missed |
|---|---|---|
| z | -0.9971 | -0.9243 |
| abs_z_minus_thresh | 0.3176 | 0.4188 |
| sigma | 0.006986 | 0.007696 |
| vol_48 | 0.7100 | 0.7194 |
| r2 | 0.6703 | 0.6053 |
| beta_stab | 0.7231 | 0.8703 |
| mins_since_trade_a | 0.0 | 0.0 |
| mins_since_trade_b | 0.0 | 0.0 |
| bars_into_segment | 6889.0 | 6596.0 |
| chance_10h | 0.74 | 0.72 |

| column | side | n | q25 | median | q75 |
|---|---|---|---|---|---|
| depth_10h | picks_miss | 11509 | 0.6011 | 1.1600 | 1.7140 |
| depth_10h | rest_miss | 2070001 | 0.5726 | 1.1288 | 1.7697 |
| mae_sigma | picks_miss | 11509 | 2.9625 | 4.8636 | 7.8455 |
| mae_sigma | rest_miss | 2070001 | 0.9670 | 1.9729 | 3.6274 |

Caveat: medians and quartiles only -- they cannot see a change in spread, in the tails, or in a
column's relationship to the label. Misses had a larger |z|-threshold median than reaches (0.419 vs
0.318). For the misses themselves, picks' own misses go about as deep as the rest's misses (median
depth_10h 1.16 vs 1.13) but travel much further against the trade (away from mu, in sigma) once they do
miss: median mae_sigma 4.86 vs the rest's 1.97, and the gap widens at the 75th percentile (7.85 vs
3.63). depth_10h and mae_sigma are both in each event's OWN sigma, and picks' own sigma is small
(median 0.0070 reached, 0.0077 missed, from the table above) against the block's middle sigma tercile
of 0.0095-0.0159 (G4's tercile cuts) -- part of the 4.86-vs-1.97 gap may come from the smaller unit
picks are measured in, not from a larger move in price terms. Not computed further here.

### G6. Overconfidence at the top

| fold | n | mean p_10h | actual reach_10h |
|---|---|---|---|
| 1 | 9622 | 0.8167 | 0.6407 |
| 2 | 8070 | 0.8632 | 0.6978 |
| 3 | 1598 | 0.8913 | 0.6984 |
| 4 | 3892 | 0.8222 | 0.6745 |
| 5 | 7175 | 0.8114 | 0.6903 |
| 6 | 2240 | 0.8320 | 0.7045 |
| 7 | 3032 | 0.7978 | 0.6768 |

| quintile | n | mean p_10h | actual reach_10h |
|---|---|---|---|
| 0 | 7126 | 0.7569 | 0.6339 |
| 1 | 7126 | 0.7905 | 0.6569 |
| 2 | 7125 | 0.8225 | 0.6724 |
| 3 | 7126 | 0.8580 | 0.6953 |
| 4 | 7126 | 0.9193 | 0.7264 |

Mean p_10h (0.80-0.89 by fold) runs well above actual reach_10h (0.64-0.70) in every fold -- the model
is overconfident at this cut, consistently. The pooled-quintile table shows the same pattern holds
across the whole range of the picks' own p_10h: even the lowest quintile (mean p_10h 0.76) over-predicts
its own actual reach (0.63).

### G7. Tighter cut-offs: q=0.5% and q=0.1%, alongside q=1%

Cutoff table (n, picks/active day, share, reach, chance, gap, pooled lift+interval):

**q=0.01** -- per-fold n: 9622, 8070, 1598, 3892, 7175, 2240, 3032 (folds 1-7); reach_10h 0.641-0.705;
gap -0.059 to -0.032; lift 0.058-0.095; **pooled lift = 0.0782 (0.0631, 0.0942)**.
**q=0.005** -- per-fold n: 4900, 3951, 782, 1864, 3641, 1011, 1550; reach_10h 0.670-0.729; lift
0.062-0.101; **pooled lift = 0.0899 (0.0717, 0.1080)**.
**q=0.001** -- per-fold n: 1142, 686, 190, 324, 813, 130, 353; reach_10h 0.705-0.815; lift
0.054-0.167; **pooled lift = 0.1092 (0.0817, 0.1380)**.

Note: this run's own q=1% pooled interval, 0.0782 (0.0631, 0.0942), differs slightly from S1-F's saved
value for the same 35,629 picks, 0.0782 (0.0619, 0.0928) -- the point estimate matches to 4 decimals,
but the interval differs because this script's seed (and so its bootstrap resample order) differs from
S1-F's.

G1 items by q: q=0.01 picks/day median=110 max=1058, open-at-once peak=346; q=0.005 median=50 max=514
peak=242; q=0.001 median=8 max=167 peak=93. Peak coin ZRO at all three q.

Outcomes, **picks**: q=0.01 reach_2h/5h/10h=0.347/0.547/0.677 vs chance 0.433/0.614/0.722,
median_min_to_mu=115, share_30/60min=0.102/0.205. q=0.005: 0.377/0.574/0.699 vs 0.449/0.627/0.732,
median=104, 0.118/0.231. q=0.001: 0.441/0.628/0.738 vs 0.477/0.653/0.752, median=84, 0.156/0.293.

Outcomes, **rest** (for comparison, same three q's since "rest" is defined against each q's own picks):
reach_10h 0.324/0.326/0.327, chance_10h 0.448/0.449/0.450, median_min_to_mu 251/249/248 -- rest barely
moves across the three q's (it is almost the whole population at every q).

Distance to mu, IN SIGMA (the user's 2026-11-07 amendment -- this replaces price-percent as the report;
|z| x sigma is JSON-only now, field `abs_z_times_sigma_json_only`), **picks**:
q=0.01 median|z|=2.0389 (q25=1.6527, q75=2.5187), median|z|-threshold=0.3456 (0.1431, 0.7024);
q=0.005 median|z|=2.0486 (1.6657, 2.5245), median|z|-threshold=0.3576 (0.1489, 0.7288);
q=0.001 median|z|=2.0531 (1.6789, 2.5280), median|z|-threshold=0.3671 (0.1563, 0.7807).

Distance to mu, **rest** (for comparison): median|z| ~2.47 and median|z|-threshold ~0.245 at all three
q (rest is almost the whole population, so it barely differs by q).

G5 miss measures (picks' misses, by q): depth_10h median 1.16/1.18/1.19 (q=0.01/0.005/0.001), mae_sigma
median 4.86/5.25/6.09.

G6 calibration by fold, by q (point estimates; no interval or test supports a trend claim): q=0.01
already shown above; q=0.005 mean p_10h 0.86-0.92 vs actual 0.67-0.73 by fold; q=0.001 mean p_10h
0.91-0.97 vs actual 0.71-0.82 by fold.

G4 slices pooled, with n, by q: at q=0.001 several are very thin -- vol_48_low n=8 (point lift -0.32,
interval undefined, see below), vol_48_mid n=24, yzy_in_leg n=360, fold_6 n=130. Reported as is, per the
brief; nothing merged or dropped. Full tables in `s1g_report.json`.

**Tightening q, as point estimates (intervals overlap heavily -- (0.063, 0.094), (0.072, 0.108) and
(0.082, 0.138) -- the difference between q's is not tested):** pooled lift point estimate rises as q
tightens (0.078 -> 0.090 -> 0.109), and so does reach_10h among picks (0.677 -> 0.699 -> 0.738). Median
|z| barely moves (2.04 -> 2.05 -> 2.05); median |z|-threshold rises slightly (0.346 -> 0.358 -> 0.367).
Trade count falls sharply and close to proportionally with q (pooled median picks/day: 110, 50, 8; peak
open-at-once: 346, 242, 93). One slice (vol_48_low at q=0.001) hit harness.day_block_bootstrap's 0/0
case (a resample drew no pick day) and its interval is reported as undefined (None/None with a note),
not a silent NaN (Checker's blocking fix, verified before the real run).

### G8. Distance from mu against the model's probability (user, 2026-11-07, corrected same day: "not
distance vs reversion")

|z| decile edges (folds 1-7 pooled, all block events): 1.6693, 1.9228, 2.1187, 2.2942, 2.4679, 2.6530,
2.8665, 3.1422, 3.5866.

**All events, per bin** (n, model's p_10h mean/median/q25/q75; actual reach_10h side column):

| bin (|z| up to) | n | mean p_10h | median p_10h | q25 | q75 | actual reach_10h |
|---|---|---|---|---|---|---|
| 0 (<=1.669) | 309706 | 0.4550 | 0.4391 | 0.3480 | 0.5471 | 0.4856 |
| 1 (<=1.923) | 309706 | 0.4113 | 0.3908 | 0.3054 | 0.4972 | 0.4138 |
| 2 (<=2.119) | 309706 | 0.3843 | 0.3616 | 0.2803 | 0.4662 | 0.3784 |
| 3 (<=2.294) | 309706 | 0.3617 | 0.3375 | 0.2594 | 0.4391 | 0.3488 |
| 4 (<=2.468) | 309706 | 0.3423 | 0.3167 | 0.2417 | 0.4163 | 0.3273 |
| 5 (<=2.653) | 309706 | 0.3233 | 0.2960 | 0.2242 | 0.3946 | 0.3065 |
| 6 (<=2.867) | 309706 | 0.3052 | 0.2763 | 0.2069 | 0.3741 | 0.2869 |
| 7 (<=3.142) | 309706 | 0.2860 | 0.2552 | 0.1887 | 0.3519 | 0.2678 |
| 8 (<=3.587) | 309706 | 0.2648 | 0.2319 | 0.1667 | 0.3293 | 0.2443 |
| 9 (>3.587) | 309706 | 0.2448 | 0.2094 | 0.1384 | 0.3162 | 0.2198 |

All 10 bins have exactly n=309,706 (the decile edges are by construction). The model's p_10h falls
steadily from bin 0 to bin 9 (mean 0.455 down to 0.245), and so does actual reach_10h (0.486 down to
0.220) -- for the population as a whole, both the model's probability and the real outcome move the
SAME direction with |z|: lower at larger entry distance from mu.

**Correction (Checker's finding, round 2):** the first draft of this table gave per-bin pick counts
that matched neither `s1g_report.json` nor an independent rebuild (and were never actually read from
either) -- effectively invented, not measured. The table below is read directly from
`s1g_report.json`'s `g8_distance_vs_probability.picks_by_q`.

**Rule A picks on the same edges, by q** (n and p_10h stats per bin; actual reach_10h side column):

**q=0.01**
| bin | n | mean p_10h | median p_10h | q25 | q75 | actual reach_10h |
|---|---|---|---|---|---|---|
| 0 | 9261 | 0.8257 | 0.8171 | 0.7786 | 0.8637 | 0.7403 |
| 1 | 5815 | 0.8303 | 0.8237 | 0.7819 | 0.8689 | 0.7011 |
| 2 | 4476 | 0.8323 | 0.8250 | 0.7849 | 0.8706 | 0.6941 |
| 3 | 3534 | 0.8320 | 0.8243 | 0.7850 | 0.8714 | 0.6777 |
| 4 | 2893 | 0.8312 | 0.8247 | 0.7830 | 0.8710 | 0.6526 |
| 5 | 2431 | 0.8301 | 0.8225 | 0.7814 | 0.8700 | 0.6503 |
| 6 | 2135 | 0.8292 | 0.8212 | 0.7829 | 0.8662 | 0.6286 |
| 7 | 1869 | 0.8299 | 0.8231 | 0.7807 | 0.8676 | 0.6132 |
| 8 | 1635 | 0.8316 | 0.8255 | 0.7839 | 0.8702 | 0.5554 |
| 9 | 1580 | 0.8281 | 0.8211 | 0.7804 | 0.8656 | 0.5190 |

**q=0.005**
| bin | n | mean p_10h | median p_10h | q25 | q75 | actual reach_10h |
|---|---|---|---|---|---|---|
| 0 | 4474 | 0.8681 | 0.8638 | 0.8290 | 0.9011 | 0.7637 |
| 1 | 2909 | 0.8710 | 0.8671 | 0.8318 | 0.9035 | 0.7116 |
| 2 | 2243 | 0.8733 | 0.8686 | 0.8340 | 0.9072 | 0.7231 |
| 3 | 1817 | 0.8719 | 0.8686 | 0.8325 | 0.9053 | 0.6924 |
| 4 | 1438 | 0.8722 | 0.8697 | 0.8340 | 0.9050 | 0.6815 |
| 5 | 1212 | 0.8722 | 0.8692 | 0.8324 | 0.9055 | 0.6683 |
| 6 | 1067 | 0.8698 | 0.8652 | 0.8324 | 0.9020 | 0.6626 |
| 7 | 918 | 0.8725 | 0.8675 | 0.8334 | 0.9059 | 0.6699 |
| 8 | 817 | 0.8728 | 0.8677 | 0.8353 | 0.9068 | 0.5851 |
| 9 | 804 | 0.8696 | 0.8630 | 0.8293 | 0.9038 | 0.5162 |

**q=0.001**
| bin | n | mean p_10h | median p_10h | q25 | q75 | actual reach_10h |
|---|---|---|---|---|---|---|
| 0 | 889 | 0.9355 | 0.9369 | 0.9130 | 0.9566 | 0.7975 |
| 1 | 598 | 0.9369 | 0.9385 | 0.9149 | 0.9571 | 0.7542 |
| 2 | 498 | 0.9358 | 0.9360 | 0.9126 | 0.9565 | 0.7791 |
| 3 | 360 | 0.9362 | 0.9352 | 0.9129 | 0.9595 | 0.7389 |
| 4 | 295 | 0.9338 | 0.9322 | 0.9110 | 0.9537 | 0.7153 |
| 5 | 252 | 0.9353 | 0.9379 | 0.9147 | 0.9543 | 0.6746 |
| 6 | 207 | 0.9363 | 0.9373 | 0.9114 | 0.9565 | 0.6908 |
| 7 | 197 | 0.9383 | 0.9355 | 0.9151 | 0.9617 | 0.7310 |
| 8 | 175 | 0.9381 | 0.9391 | 0.9142 | 0.9586 | 0.6114 |
| 9 | 167 | 0.9392 | 0.9386 | 0.9163 | 0.9610 | 0.5808 |

Picks are MOST concentrated in bin 0, the smallest-|z| bin (9,261 of 35,629 at q=0.01, 26%), and thin
out steadily through bin 9 (1,580, 4.4%) -- the opposite of the all-events population, where every bin
has the same n=309,706 by construction. Within every bin, picks' own mean p_10h (0.826-0.833 at q=0.01)
sits far above that bin's all-events mean p_10h (0.455 down to 0.245 across the same bins) -- picks are
the high-p_10h tail of each |z| bin, not an average sample of it. Actual reach_10h among picks falls
from 0.740 (bin 0) to 0.519 (bin 9) at q=0.01, and the same falling pattern holds at q=0.005 and
q=0.001 -- picks at larger |z| have a similar (q=0.01: 0.826-0.832, roughly flat) model probability but
a lower real reach, so the model's overconfidence (G6) is largest at the picks' own largest-|z| bins
(point estimates, no interval).

### 10-line summary
1. Pick set (q=1%): folds 1-7, n=35,629, exact match to S1-F. q=0.5%/0.1% in G7/G8 (n=17,699 / 3,638).
2. G1 (q=1%): pooled picks/day median 110 (range 24-403 at p10/p90), max 1,058 in one day. Open at once:
   peak 346, median 22, 90th percentile 94; busiest single coin ZRO peaks at 129 concurrent positions.
3. G2: picks beat the rest of their own chance_10h decile everywhere, by roughly a flat 0.149-0.200 in
   reach_10h across deciles 1-9 -- though 65% of all picks sit in the single highest decile.
4. G3: all 7 folds' rebuilt eta separate picks from rest perfectly and order every test event exactly as
   the saved p_10h does (Spearman 1.000000, real margins). vol_48 and threshold are the two largest
   positive contributors in every fold, `sandwich` (hedge quality) third, and the G9 market-regime group
   is positive in every fold too; absolute levels are not proven, only the pick-vs-rest differences are.
5. G4: `vol_48_low` (n=160) is a point estimate with an interval crossing zero -- can't tell if the edge
   is absent there. `r2`'s lift rises across its terciles; `sigma`'s instead falls. Side of spread and
   YZY-in-leg show no sharp split.
6. G5: misses had a larger |z|-threshold gap than reaches. Picks' own misses go about as deep as the
   rest's misses but travel much further against the trade once they do miss (median 4.86 sigma vs 1.97
   sigma) -- medians/quartiles only, cannot see spread or tails directly.
7. G6: the model is overconfident at this cut in every fold and across the whole range of its own
   p_10h among picks -- mean p_10h runs 10-20 points above actual reach_10h everywhere checked.
8. G7: as point estimates (intervals overlap heavily, not tested against each other), tightening q from
   1% to 0.1% moves lift from 0.078 to 0.109 and reach from 0.68 to 0.74, while cutting trade count
   sharply (median picks/day 110 to 8); |z| barely moves, |z|-threshold rises slightly.
9. G8: across the whole population, both the model's p_10h and actual reach_10h fall steadily as |z|
   grows. Picks concentrate MOST in the smallest-|z| bin and thin out steadily toward the largest; within
   every bin their own mean p_10h is roughly flat (~0.83 at q=1%) while actual reach_10h among picks
   falls from the smallest to the largest |z| bin -- the model is most overconfident at picks' own
   largest-|z| end (point estimates, no interval).
10. Descriptive only -- every slice was chosen after seeing results. Gate verdict stays FAIL (NUMBERS
    [HL-MODEL1-S1]); no cause is claimed beyond what these tables show.

Code Checker: script PASS; log/NUMBERS PASS (round 3).

## [HL-MODEL1-S1-H] Recalibrating the logistic model's probabilities (user, 2026-11-07)

Brief: `docs/prompts/HL_MODEL1_S1_RECALIBRATION.md` (amended by the planner same day with the look-ahead guard, on the checker's finding). This NUMBERS section is itself generated by a script, per the 2026-11-07 standing rule in `CLAUDE.md` ('every figure in NUMBERS.md ... is printed by a script') and the planner's follow-up ruling after the first hand-written draft had wrong/missing figures -- the brief itself does not mention this requirement. Descriptive only -- the gate verdict (FAIL, NUMBERS [HL-MODEL1-S1]) does not change, no S1 refit, no vault, no fees/profit. Picks are never re-selected: Rule A on the RAW p_10h, exactly as S1-G, asserted against S1-G's own saved per-fold n for every (fold, q) -- held.

**Every number below is a variable filled in by** `research/model/s1h_numbers_gen.py` (this script, its own log `research/model/logs/s1/s1h_numbers_gen.log`), reading `research/model/logs/s1/s1h_report.json`, which is itself entirely the printed/saved output of `research/model/s1h_recalibration.py` (`research/model/logs/s1/s1h_recalibration.log`, run twice -- see the receipts paragraph below). Nothing here is typed from memory or by hand, per the 2026-11-07 standing rule.

**Receipts.** Script `research/model/s1h_recalibration.py`, run on the GCP VM, sklearn 1.9.1 (parsed from both run logs' own header lines; identical in both). Run 1 (sha256 `850d993db8f209da1687efbc3580c11ac58ba5af746e1d1ccb48e6b00fee794c`) is what Code Checker's round-1 review matched against. Run 2 (sha256 `6e6a5ae53bfd517ccb37646ab70b8d1e949d99cc0f09edcaf44a126a2d844db5`) added `n_fit_pool`, `n_fit_used`, `tied_groups`, `n_iso_saturated`, `n_iso_contradicted` and `n_iso_levels_test` to the saved `r1_fitted_maps` JSON (all already computed and already printed in run 1's log -- an additive save only, no logic changed) so this generator can read them directly. `research/model/logs/s1/s1h_run1_vs_run2.diff` diffs the two runs' logs with the sha/git_head/pid header lines excluded: 3 change-hunks found, and this script asserted (not assumed) that every one differs ONLY in its `[Xs]` elapsed-time stamp once that stamp is stripped from both sides -- every result number is byte-identical between the two runs.

**Crashed first attempt, kept for the record:** before either of the runs above, the very first launch crashed inside R4 with `KeyError: 'pick_0.01'` (compute_picks built the pick columns on its own internal copy of `df`, never mutating the caller's `df`, so `scored` -- built later from the caller's `df` -- never had them). Fixed by carrying the columns from `block_df` to `scored` by index, with `assert scored.index.equals(block_df.index)` added to check the assumption rather than rely on it. Both runs above are post-fix.

**Look-ahead guard** (planner's amendment): for horizon h, a fit-pool event counts only if t0 + h <= the scored month's test_start. Drop counts range from 492 (fold 2, h=2h) to 9,444 (fold 3, h=10h), against fit-pool sizes from 428,849 (fold 1, h=2h) to 3,214,255 (fold 7, h=2h). Drop count per fold and horizon (brief's R1-adjacent requirement):

| fold | horizon | n_fit_pool | n_dropped_guard | n_fit_used |
|---|---|---|---|---|
| 1 | 2h | 428,849 | 872 | 427,977 |
| 1 | 5h | 428,849 | 2,398 | 426,451 |
| 1 | 10h | 428,849 | 5,448 | 423,401 |
| 2 | 2h | 892,052 | 492 | 891,560 |
| 2 | 5h | 892,052 | 1,502 | 890,550 |
| 2 | 10h | 892,052 | 3,760 | 888,292 |
| 3 | 2h | 1,373,471 | 1,126 | 1,372,345 |
| 3 | 5h | 1,373,471 | 3,785 | 1,369,686 |
| 3 | 10h | 1,373,471 | 9,444 | 1,364,027 |
| 4 | 2h | 1,850,239 | 948 | 1,849,291 |
| 4 | 5h | 1,850,239 | 3,251 | 1,846,988 |
| 4 | 10h | 1,850,239 | 8,418 | 1,841,821 |
| 5 | 2h | 2,327,376 | 1,475 | 2,325,901 |
| 5 | 5h | 2,327,376 | 3,127 | 2,324,249 |
| 5 | 10h | 2,327,376 | 7,110 | 2,320,266 |
| 6 | 2h | 2,792,577 | 627 | 2,791,950 |
| 6 | 5h | 2,792,577 | 1,648 | 2,790,929 |
| 6 | 10h | 2,792,577 | 4,211 | 2,788,366 |
| 7 | 2h | 3,214,255 | 716 | 3,213,539 |
| 7 | 5h | 3,214,255 | 2,165 | 3,212,090 |
| 7 | 10h | 3,214,255 | 6,598 | 3,207,657 |

**Platt validity:** 21 of 21 (fold, horizon) fits had slope>0 (0 invalid). Every R2/R3/R4 pooled figure below is over the SAME set of events for raw, Platt and isotonic alike.

### R1. Fitted maps

Platt intercept/slope, per fold and horizon:

| fold | h=2h int/slope | h=5h int/slope | h=10h int/slope |
|---|---|---|---|
| 1 | 0.6722/1.2134 | 0.1371/0.9862 | 0.0396/0.8212 |
| 2 | 0.5602/1.2663 | -0.0088/1.0020 | -0.1081/0.8127 |
| 3 | 0.5661/1.2870 | -0.0625/1.0035 | -0.1675/0.8077 |
| 4 | 0.7302/1.3486 | 0.0175/1.0421 | -0.1336/0.8338 |
| 5 | 0.8116/1.3801 | 0.0664/1.0759 | -0.1089/0.8592 |
| 6 | 0.8908/1.4203 | 0.0851/1.1001 | -0.1133/0.8670 |
| 7 | 0.9387/1.4437 | 0.1063/1.1173 | -0.1044/0.8828 |

**Crossing point** p* is the raw probability where Platt(p*) == p* (solved from intercept + slope*logit(p*) = logit(p*)). Which side of p* gets pushed which way depends on whether slope is above or below 1 -- computed per horizon below from the 7 folds' own slopes, not asserted:

At h=2h: slope>1 in all 7 folds, so Platt moves predictions AWAY from p* on both sides -- it lowers predictions below p* and raises those above p* (slope ranges 1.2134 to 1.4437 across folds). In the pooled R3 decile table, Platt's mean is above raw's mean in 3 of 10 deciles.
At h=5h: slope is not consistently above or below 1 across the 7 folds -- mixed direction (slope ranges 0.9862 to 1.1173 across folds). In the pooled R3 decile table, Platt's mean is above raw's mean in 3 of 10 deciles.
At h=10h: slope<1 in all 7 folds, so Platt moves predictions TOWARD p* from both sides -- it raises predictions below p* and lowers those above p* (slope ranges 0.8077 to 0.8828 across folds). In the pooled R3 decile table, Platt's mean is above raw's mean in 6 of 10 deciles.

| fold | h=2h p* (slope) | h=5h p* (slope) | h=10h p* (slope) |
|---|---|---|---|
| 1 | 0.0411 (slope 1.2134) | 1.0000 (slope 0.9862) | 0.5551 (slope 0.8212) |
| 2 | 0.1087 (slope 1.2663) | 0.9886 (slope 1.0020) | 0.3595 (slope 0.8127) |
| 3 | 0.1221 (slope 1.2870) | 1.0000 (slope 1.0035) | 0.2950 (slope 0.8077) |
| 4 | 0.1096 (slope 1.3486) | 0.3977 (slope 1.0421) | 0.3093 (slope 0.8338) |
| 5 | 0.1058 (slope 1.3801) | 0.2943 (slope 1.0759) | 0.3157 (slope 0.8592) |
| 6 | 0.1072 (slope 1.4203) | 0.2993 (slope 1.1001) | 0.2990 (slope 0.8670) |
| 7 | 0.1076 (slope 1.4437) | 0.2879 (slope 1.1173) | 0.2909 (slope 0.8828) |

Isotonic corrected value at raw p=0.1..0.9, per fold and horizon:

**h=2h**
| fold | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.1262 | 0.2741 | 0.3897 | 0.4474 | 0.4727 | 0.6667 | 0.6667 | 0.6667 | 0.6667 |
| 2 | 0.1021 | 0.2500 | 0.3462 | 0.3882 | 0.4228 | 0.5690 | 0.5690 | 0.6012 | 0.7500 |
| 3 | 0.0969 | 0.2454 | 0.3563 | 0.4123 | 0.4383 | 0.5918 | 0.5918 | 0.6200 | 0.7500 |
| 4 | 0.1018 | 0.2527 | 0.3664 | 0.4125 | 0.4532 | 0.6029 | 0.6029 | 0.6029 | 0.6029 |
| 5 | 0.1034 | 0.2528 | 0.3665 | 0.4195 | 0.4507 | 0.5844 | 0.5844 | 0.5844 | 0.5844 |
| 6 | 0.1027 | 0.2586 | 0.3715 | 0.4337 | 0.4709 | 0.5761 | 0.5761 | 0.5761 | 0.5761 |
| 7 | 0.1027 | 0.2618 | 0.3701 | 0.4329 | 0.4724 | 0.5761 | 0.5761 | 0.5761 | 0.5761 |

**h=5h**
| fold | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.1094 | 0.2337 | 0.3502 | 0.4276 | 0.4941 | 0.5565 | 0.6358 | 0.7321 | 0.7590 |
| 2 | 0.0924 | 0.2025 | 0.3185 | 0.3951 | 0.4658 | 0.5000 | 0.5458 | 0.6534 | 0.7143 |
| 3 | 0.0882 | 0.1922 | 0.3043 | 0.3923 | 0.4631 | 0.5181 | 0.5699 | 0.6461 | 0.6774 |
| 4 | 0.0848 | 0.2018 | 0.3137 | 0.4039 | 0.4749 | 0.5245 | 0.5807 | 0.6333 | 0.6933 |
| 5 | 0.0808 | 0.2045 | 0.3223 | 0.4116 | 0.4810 | 0.5265 | 0.5789 | 0.6255 | 0.6835 |
| 6 | 0.0786 | 0.2011 | 0.3207 | 0.4141 | 0.4830 | 0.5331 | 0.5863 | 0.6274 | 0.7192 |
| 7 | 0.0774 | 0.2008 | 0.3212 | 0.4155 | 0.4854 | 0.5353 | 0.5844 | 0.6320 | 0.7192 |

**h=10h**
| fold | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.1244 | 0.2508 | 0.3516 | 0.4411 | 0.5201 | 0.5835 | 0.6062 | 0.6842 | 0.7685 |
| 2 | 0.1118 | 0.2162 | 0.3142 | 0.4045 | 0.4821 | 0.5523 | 0.5987 | 0.6400 | 0.7026 |
| 3 | 0.1070 | 0.2030 | 0.3005 | 0.3937 | 0.4732 | 0.5396 | 0.5950 | 0.6436 | 0.7100 |
| 4 | 0.1040 | 0.2018 | 0.3091 | 0.4002 | 0.4812 | 0.5437 | 0.5985 | 0.6461 | 0.7102 |
| 5 | 0.1015 | 0.1992 | 0.3129 | 0.4070 | 0.4869 | 0.5491 | 0.6057 | 0.6487 | 0.7143 |
| 6 | 0.1012 | 0.1973 | 0.3070 | 0.4021 | 0.4857 | 0.5500 | 0.6080 | 0.6535 | 0.7090 |
| 7 | 0.0987 | 0.1956 | 0.3077 | 0.4025 | 0.4883 | 0.5518 | 0.6122 | 0.6559 | 0.7073 |

At raw p=0.9, h=10h, isotonic's correction ranges 0.7026 to 0.7685 across the 7 folds (vs the uncorrected 0.9).

**Tied groups** (isotonic): the number of plateaus covering more than 1 distinct fit-set raw value -- i.e. runs where the step function maps >=2 different raw p's seen during fitting to the same output level. **Isotonic saturation on the test block:** n of test events where the isotonic output is exactly 0 or 1, how many of those contradict the label, and the number of distinct output levels actually produced on that test block (h=10h shown; h=2h/h=5h in the log):

| fold | tied_groups (fit) | saturated (test) | contradicted | distinct levels (test) |
|---|---|---|---|---|
| 1 | 130 | 18 | 0 | 281 |
| 2 | 173 | 3 | 1 | 263 |
| 3 | 209 | 2 | 2 | 269 |
| 4 | 219 | 0 | 0 | 257 |
| 5 | 235 | 0 | 0 | 260 |
| 6 | 236 | 0 | 0 | 256 |
| 7 | 257 | 0 | 0 | 278 |

### R2. Error scores (all events, not just picks), per fold and pooled

| horizon | fold | n | logloss raw | logloss Platt | logloss iso | brier raw | brier Platt | brier iso |
|---|---|---|---|---|---|---|---|---|
| 2h | 1 | 463,203 | 0.2351 | 0.2382 | 0.2380 | 0.0627 | 0.0634 | 0.0634 |
| 2h | 2 | 481,419 | 0.2682 | 0.2666 | 0.2665 | 0.0743 | 0.0741 | 0.0740 |
| 2h | 3 | 476,768 | 0.2405 | 0.2379 | 0.2376 | 0.0656 | 0.0653 | 0.0652 |
| 2h | 4 | 477,137 | 0.2390 | 0.2362 | 0.2356 | 0.0644 | 0.0641 | 0.0639 |
| 2h | 5 | 465,201 | 0.2428 | 0.2389 | 0.2384 | 0.0658 | 0.0651 | 0.0651 |
| 2h | 6 | 421,678 | 0.2243 | 0.2204 | 0.2199 | 0.0593 | 0.0588 | 0.0587 |
| 2h | 7 | 311,654 | 0.2325 | 0.2292 | 0.2289 | 0.0621 | 0.0617 | 0.0616 |
| 5h | 1 | 463,203 | 0.4508 | 0.4564 | 0.4561 | 0.1430 | 0.1448 | 0.1447 |
| 5h | 2 | 481,419 | 0.4705 | 0.4702 | 0.4699 | 0.1511 | 0.1510 | 0.1509 |
| 5h | 3 | 476,768 | 0.4522 | 0.4531 | 0.4523 | 0.1443 | 0.1448 | 0.1444 |
| 5h | 4 | 477,137 | 0.4436 | 0.4432 | 0.4419 | 0.1405 | 0.1405 | 0.1401 |
| 5h | 5 | 465,201 | 0.4480 | 0.4469 | 0.4463 | 0.1419 | 0.1416 | 0.1416 |
| 5h | 6 | 421,678 | 0.4361 | 0.4348 | 0.4339 | 0.1371 | 0.1368 | 0.1366 |
| 5h | 7 | 311,654 | 0.4494 | 0.4487 | 0.4475 | 0.1429 | 0.1429 | 0.1425 |
| 10h | 1 | 463,203 | 0.5919 | 0.5970 | 0.5964 | 0.2028 | 0.2048 | 0.2048 |
| 10h | 2 | 481,419 | 0.5999 | 0.5976 | 0.5969 | 0.2062 | 0.2053 | 0.2051 |
| 10h | 3 | 476,768 | 0.5838 | 0.5849 | 0.5833 | 0.1994 | 0.1999 | 0.1993 |
| 10h | 4 | 477,137 | 0.5835 | 0.5846 | 0.5828 | 0.1993 | 0.1998 | 0.1991 |
| 10h | 5 | 465,201 | 0.5906 | 0.5901 | 0.5896 | 0.2021 | 0.2019 | 0.2017 |
| 10h | 6 | 421,678 | 0.5774 | 0.5782 | 0.5769 | 0.1966 | 0.1968 | 0.1963 |
| 10h | 7 | 311,654 | 0.5865 | 0.5875 | 0.5856 | 0.2009 | 0.2013 | 0.2006 |

| horizon | n (pooled) | logloss raw | logloss Platt | logloss iso | brier raw | brier Platt | brier iso |
|---|---|---|---|---|---|---|---|
| 2h | 3,097,060 | 0.2411 | 0.2390 | 0.2387 | 0.0651 | 0.0649 | 0.0648 |
| 5h | 3,097,060 | 0.4504 | 0.4509 | 0.4501 | 0.1431 | 0.1433 | 0.1431 |
| 10h | 3,097,060 | 0.5879 | 0.5888 | 0.5876 | 0.2011 | 0.2015 | 0.2011 |

All 7/7 folds had a valid Platt fit at every horizon -- no matched-baseline fallback needed.

At h=2h, pooled log-loss is lowest for isotonic (0.2387) and highest for raw (0.2411) -- point estimates, no interval, not tested against each other.
At h=5h, pooled log-loss is lowest for isotonic (0.4501) and highest for Platt (0.4509) -- point estimates, no interval, not tested against each other.
At h=10h, pooled log-loss is lowest for isotonic (0.5876) and highest for Platt (0.5888) -- point estimates, no interval, not tested against each other.

Pooled at h=5h: Platt is WORSE than raw (0.4509 vs 0.4504) on log-loss.
Pooled at h=10h: Platt is WORSE than raw (0.5888 vs 0.5879) on log-loss.

At h=2h, isotonic's log-loss is lower than Platt's in 7 of 7 folds (pooled: iso 0.2387 vs Platt 0.2390).

Fold 1, h=2h (all events): raw=0.2351, Platt is WORSE than raw (0.2382 vs 0.2351), isotonic is WORSE than raw (0.2380 vs 0.2351) on log-loss.

### R3. Calibration by decile (pooled months 2-8, each horizon binned by its own raw p)

| horizon | bin | n | mean raw | mean Platt | mean iso | actual reach |
|---|---|---|---|---|---|---|
| 2h | 0 | 309706 | 0.0254 | 0.0161 | 0.0173 | 0.0111 |
| 2h | 1 | 309706 | 0.0381 | 0.0273 | 0.0257 | 0.0184 |
| 2h | 2 | 309706 | 0.0470 | 0.0363 | 0.0335 | 0.0252 |
| 2h | 3 | 309706 | 0.0555 | 0.0454 | 0.0423 | 0.0345 |
| 2h | 4 | 309706 | 0.0643 | 0.0555 | 0.0517 | 0.0451 |
| 2h | 5 | 309706 | 0.0742 | 0.0673 | 0.0644 | 0.0590 |
| 2h | 6 | 309706 | 0.0858 | 0.0820 | 0.0819 | 0.0773 |
| 2h | 7 | 309706 | 0.1009 | 0.1019 | 0.1053 | 0.1031 |
| 2h | 8 | 309706 | 0.1239 | 0.1337 | 0.1427 | 0.1416 |
| 2h | 9 | 309706 | 0.1884 | 0.2283 | 0.2295 | 0.2342 |
| 5h | 0 | 309706 | 0.0693 | 0.0652 | 0.0604 | 0.0456 |
| 5h | 1 | 309706 | 0.1028 | 0.0980 | 0.0901 | 0.0739 |
| 5h | 2 | 309706 | 0.1259 | 0.1214 | 0.1152 | 0.0984 |
| 5h | 3 | 309706 | 0.1475 | 0.1435 | 0.1396 | 0.1265 |
| 5h | 4 | 309706 | 0.1695 | 0.1663 | 0.1655 | 0.1550 |
| 5h | 5 | 309706 | 0.1936 | 0.1914 | 0.1949 | 0.1874 |
| 5h | 6 | 309706 | 0.2216 | 0.2207 | 0.2292 | 0.2240 |
| 5h | 7 | 309706 | 0.2570 | 0.2578 | 0.2704 | 0.2687 |
| 5h | 8 | 309706 | 0.3086 | 0.3120 | 0.3278 | 0.3285 |
| 5h | 9 | 309706 | 0.4362 | 0.4442 | 0.4296 | 0.4353 |
| 10h | 0 | 309706 | 0.1260 | 0.1506 | 0.1356 | 0.1139 |
| 10h | 1 | 309706 | 0.1844 | 0.2056 | 0.1934 | 0.1709 |
| 10h | 2 | 309706 | 0.2235 | 0.2409 | 0.2345 | 0.2137 |
| 10h | 3 | 309706 | 0.2592 | 0.2723 | 0.2717 | 0.2565 |
| 10h | 4 | 309706 | 0.2949 | 0.3033 | 0.3105 | 0.2980 |
| 10h | 5 | 309706 | 0.3329 | 0.3358 | 0.3470 | 0.3389 |
| 10h | 6 | 309706 | 0.3757 | 0.3722 | 0.3888 | 0.3812 |
| 10h | 7 | 309706 | 0.4281 | 0.4162 | 0.4334 | 0.4317 |
| 10h | 8 | 309706 | 0.5005 | 0.4769 | 0.4915 | 0.4899 |
| 10h | 9 | 309706 | 0.6536 | 0.6100 | 0.5824 | 0.5844 |

At the top (bin 9) raw-p_10h decile: raw overpredicts actual reach by 0.0692 (0.6536 vs 0.5844); Platt overpredicts by 0.0256 (0.6100); isotonic underpredicts by 0.0020 (0.5824).
At the bottom (bin 0) raw-p_10h decile: raw overpredicts actual reach by 0.0121 (0.1260 vs 0.1139); Platt overpredicts by 0.0367 (0.1506); isotonic overpredicts by 0.0217 (0.1356).

### R4. The picks (q=1%, 0.5%, 0.1%; per month and pooled over folds 1-7)

**q=0.01**
| fold | n | horizon | mean raw | mean Platt | mean iso | actual |
|---|---|---|---|---|---|---|
| 1 | 9622 | 2h | 0.2865 | 0.3904 | 0.3578 | 0.2957 |
| 1 | 9622 | 5h | 0.6002 | 0.6307 | 0.5518 | 0.4985 |
| 1 | 9622 | 10h | 0.8167 | 0.7826 | 0.6897 | 0.6407 |
| 2 | 8070 | 2h | 0.3212 | 0.4030 | 0.3417 | 0.3606 |
| 2 | 8070 | 5h | 0.6563 | 0.6546 | 0.5462 | 0.5633 |
| 2 | 8070 | 10h | 0.8632 | 0.8031 | 0.6848 | 0.6978 |
| 3 | 1598 | 2h | 0.3561 | 0.4487 | 0.3814 | 0.4280 |
| 3 | 1598 | 5h | 0.6981 | 0.6857 | 0.5791 | 0.6158 |
| 3 | 1598 | 10h | 0.8913 | 0.8255 | 0.7115 | 0.6984 |
| 4 | 3892 | 2h | 0.2876 | 0.3776 | 0.3329 | 0.3474 |
| 4 | 3892 | 5h | 0.6065 | 0.6146 | 0.5338 | 0.5475 |
| 4 | 3892 | 10h | 0.8222 | 0.7608 | 0.6683 | 0.6745 |
| 5 | 7175 | 2h | 0.2793 | 0.3764 | 0.3250 | 0.3735 |
| 5 | 7175 | 5h | 0.5936 | 0.6154 | 0.5269 | 0.5744 |
| 5 | 7175 | 10h | 0.8114 | 0.7609 | 0.6626 | 0.6903 |
| 6 | 2240 | 2h | 0.2937 | 0.4106 | 0.3488 | 0.3710 |
| 6 | 2240 | 5h | 0.6166 | 0.6466 | 0.5479 | 0.5701 |
| 6 | 2240 | 10h | 0.8320 | 0.7829 | 0.6785 | 0.7045 |
| 7 | 3032 | 2h | 0.2666 | 0.3708 | 0.3222 | 0.3470 |
| 7 | 3032 | 5h | 0.5761 | 0.6093 | 0.5263 | 0.5373 |
| 7 | 3032 | 10h | 0.7978 | 0.7533 | 0.6610 | 0.6768 |
| pooled | 35,629 | 2h | 0.2949 | 0.3913 | 0.3423 | 0.3467 |
| pooled | 35,629 | 5h | 0.6156 | 0.6329 | 0.5423 | 0.5469 |
| pooled | 35,629 | 10h | 0.8294 | 0.7799 | 0.6786 | 0.6770 |

**q=0.005**
| fold | n | horizon | mean raw | mean Platt | mean iso | actual |
|---|---|---|---|---|---|---|
| 1 | 4900 | 2h | 0.3263 | 0.4452 | 0.3963 | 0.3218 |
| 1 | 4900 | 5h | 0.6574 | 0.6851 | 0.5909 | 0.5282 |
| 1 | 4900 | 10h | 0.8622 | 0.8266 | 0.7198 | 0.6700 |
| 2 | 3951 | 2h | 0.3612 | 0.4579 | 0.3676 | 0.3958 |
| 2 | 3951 | 5h | 0.7093 | 0.7079 | 0.5771 | 0.5877 |
| 2 | 3951 | 10h | 0.9002 | 0.8451 | 0.7110 | 0.7140 |
| 3 | 782 | 2h | 0.4001 | 0.5081 | 0.4075 | 0.4182 |
| 3 | 782 | 5h | 0.7504 | 0.7395 | 0.6082 | 0.6189 |
| 3 | 782 | 10h | 0.9236 | 0.8663 | 0.7315 | 0.6931 |
| 4 | 1864 | 2h | 0.3257 | 0.4352 | 0.3657 | 0.3648 |
| 4 | 1864 | 5h | 0.6613 | 0.6710 | 0.5644 | 0.5660 |
| 4 | 1864 | 10h | 0.8654 | 0.8073 | 0.6926 | 0.6824 |
| 5 | 3641 | 2h | 0.3158 | 0.4339 | 0.3571 | 0.4122 |
| 5 | 3641 | 5h | 0.6476 | 0.6719 | 0.5562 | 0.6152 |
| 5 | 3641 | 10h | 0.8554 | 0.8072 | 0.6857 | 0.7286 |
| 6 | 1011 | 2h | 0.3288 | 0.4677 | 0.3792 | 0.4214 |
| 6 | 1011 | 5h | 0.6670 | 0.6997 | 0.5775 | 0.6004 |
| 6 | 1011 | 10h | 0.8713 | 0.8253 | 0.7004 | 0.7211 |
| 7 | 1550 | 2h | 0.2984 | 0.4245 | 0.3536 | 0.3813 |
| 7 | 1550 | 5h | 0.6250 | 0.6619 | 0.5537 | 0.5606 |
| 7 | 1550 | 10h | 0.8393 | 0.7964 | 0.6843 | 0.6916 |
| pooled | 17,699 | 2h | 0.3328 | 0.4469 | 0.3744 | 0.3766 |
| pooled | 17,699 | 5h | 0.6692 | 0.6872 | 0.5746 | 0.5743 |
| pooled | 17,699 | 10h | 0.8709 | 0.8238 | 0.7042 | 0.6990 |

**q=0.001**
| fold | n | horizon | mean raw | mean Platt | mean iso | actual |
|---|---|---|---|---|---|---|
| 1 | 1142 | 2h | 0.4189 | 0.5642 | 0.4610 | 0.3800 |
| 1 | 1142 | 5h | 0.7693 | 0.7897 | 0.6750 | 0.5998 |
| 1 | 1142 | 10h | 0.9338 | 0.9032 | 0.7990 | 0.7224 |
| 2 | 686 | 2h | 0.4553 | 0.5808 | 0.4292 | 0.4621 |
| 2 | 686 | 5h | 0.8130 | 0.8121 | 0.6542 | 0.6501 |
| 2 | 686 | 10h | 0.9568 | 0.9187 | 0.7813 | 0.7522 |
| 3 | 190 | 2h | 0.4945 | 0.6276 | 0.4621 | 0.5053 |
| 3 | 190 | 5h | 0.8426 | 0.8351 | 0.6650 | 0.6579 |
| 3 | 190 | 10h | 0.9677 | 0.9311 | 0.7793 | 0.7053 |
| 4 | 324 | 2h | 0.4219 | 0.5724 | 0.4260 | 0.4136 |
| 4 | 324 | 5h | 0.7775 | 0.7890 | 0.6296 | 0.5988 |
| 4 | 324 | 10h | 0.9384 | 0.8961 | 0.7375 | 0.7068 |
| 5 | 813 | 2h | 0.3987 | 0.5577 | 0.4094 | 0.5018 |
| 5 | 813 | 5h | 0.7531 | 0.7794 | 0.6112 | 0.6679 |
| 5 | 813 | 10h | 0.9259 | 0.8883 | 0.7266 | 0.7700 |
| 6 | 130 | 2h | 0.4112 | 0.5926 | 0.4332 | 0.5769 |
| 6 | 130 | 5h | 0.7684 | 0.8025 | 0.6281 | 0.7077 |
| 6 | 130 | 10h | 0.9354 | 0.9011 | 0.7364 | 0.8154 |
| 7 | 353 | 2h | 0.3700 | 0.5401 | 0.4083 | 0.3966 |
| 7 | 353 | 5h | 0.7221 | 0.7629 | 0.6063 | 0.5694 |
| 7 | 353 | 10h | 0.9088 | 0.8737 | 0.7225 | 0.7082 |
| pooled | 3,638 | 2h | 0.4204 | 0.5686 | 0.4343 | 0.4409 |
| pooled | 3,638 | 5h | 0.7739 | 0.7918 | 0.6439 | 0.6284 |
| pooled | 3,638 | 10h | 0.9362 | 0.9007 | 0.7633 | 0.7383 |

At 10h, each method's distance from actual, and which direction:

| q | raw gap | Platt gap | iso gap |
|---|---|---|---|
| 0.01 | overpredicts 0.1525 | overpredicts 0.1029 | overpredicts 0.0016 |
| 0.005 | overpredicts 0.1718 | overpredicts 0.1247 | overpredicts 0.0052 |
| 0.001 | overpredicts 0.1979 | overpredicts 0.1624 | overpredicts 0.0250 |

At 10h, isotonic is the closest of the three methods to actual at 3 of 3 q's.

Same breakdown at 2h and 5h:

| q | horizon | raw gap | Platt gap | iso gap |
|---|---|---|---|---|
| 0.01 | 2h | underpredicts 0.0518 | overpredicts 0.0445 | underpredicts 0.0045 |
| 0.01 | 5h | overpredicts 0.0688 | overpredicts 0.0860 | underpredicts 0.0045 |
| 0.005 | 2h | underpredicts 0.0438 | overpredicts 0.0703 | underpredicts 0.0022 |
| 0.005 | 5h | overpredicts 0.0949 | overpredicts 0.1129 | overpredicts 0.0003 |
| 0.001 | 2h | underpredicts 0.0205 | overpredicts 0.1277 | underpredicts 0.0066 |
| 0.001 | 5h | overpredicts 0.1455 | overpredicts 0.1634 | overpredicts 0.0155 |

### R5. The cut-off in real terms (q=1%, 10h)

| fold | c_k raw | c_k Platt | c_k isotonic |
|---|---|---|---|
| 1 | 0.7432 | 0.7134 | 0.6474 |
| 2 | 0.8045 | 0.7392 | 0.6400 |
| 3 | 0.8416 | 0.7653 | 0.6741 |
| 4 | 0.7576 | 0.6935 | 0.6290 |
| 5 | 0.7405 | 0.6883 | 0.6250 |
| 6 | 0.7772 | 0.7251 | 0.6535 |
| 7 | 0.7321 | 0.6864 | 0.6259 |

Raw cut-off ranges 0.7321 to 0.8416 across the 7 folds. In Platt terms it is 0.6864 to 0.7653; in isotonic terms, 0.6250 to 0.6741.

### R6. Horizon-order breaks (pooled months 2-8)

| method | n scored | n excluded (nan) | n(p2h>p5h) | n(p5h>p10h) |
|---|---|---|---|---|
| raw | 3,097,060 | 0 | 0 | 0 |
| platt | 3,097,060 | 0 | 0 | 0 |
| isotonic | 3,097,060 | 0 | 0 | 0 |

Zero breaks under all three methods. For raw, p_2h<=p_5h<=p_10h is guaranteed by S1's own hazard construction (each horizon's probability is a cumulative product over the same per-step hazards, extended to more steps). Platt and isotonic are each fitted PER HORIZON independently, so their own zero-break counts above are observed on this data, not guaranteed by construction.

### 10-line summary
1. Picks never re-selected: Rule A on raw p_10h, every (fold,q) n asserted equal to S1-G's saved value. q=1%/0.5%/0.1% n = 35,629/17,699/3,638.
2. Look-ahead guard dropped 492 to 9,444 fit-pool events across the 21 (fold,horizon) pairs, against fit-pool sizes of 428,849 to 3,214,255.
3. 21 of 21 (fold,horizon) Platt fits were valid (slope>0); 0 invalid.
4. R2 pooled log-loss: lowest at h=2h is isotonic (0.2387); lowest at h=10h is isotonic (0.5876). Platt is worse than raw at both h=5h and h=10h, pooled (point estimates, not tested).
5. R3 top raw-p_10h decile: raw overpredicts actual by 0.0692; isotonic underpredicts by 0.0020.
6. R4 q=1%, h=10h: raw overpredicts actual by 0.1525 (0.8294 vs 0.6770); isotonic overpredicts by 0.0016 (0.6786).
7. R5: the raw q=1% cut-off ranges 0.7321 to 0.8416 across folds; in isotonic terms, 0.6250 to 0.6741.
8. R6: zero horizon-order breaks under raw, Platt or isotonic, pooled over 3,097,060 scored events; raw's is guaranteed by construction, the corrections' are observed on this data.
9. Isotonic saturates (outputs exactly 0 or 1) on 23 test events at h=10h across all 7 folds, 3 of which contradict the label -- each costs 27.6310 nats (-ln(1e-12)) under the log-loss clip.
10. Descriptive only -- Spearman(raw p_10h, Platt p_10h)=1 asserted and held in every valid fold, so ranking (and the picks/lift) are unchanged. Gate verdict stays FAIL (NUMBERS [HL-MODEL1-S1]); no cause claimed beyond these tables.

Code Checker: script PASS; log/NUMBERS PASS (round 2).

## [HL-PROFIT1] Portfolio backtest, S1's live picks, build2 d3/asm price, slippage_spread_share=0.0

Runs ending above the $1000 start: 18/24.

| q | stop | fee | final_equity | total_return | n_trades | win_rate | profit_factor | sharpe | sortino | max_dd_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 155.63 | -0.8444 | 19,901 | 0.2808 | 0.7595 | -11.939 | -14.962 | -0.8444 |
| 0.01 | 0p5 | maker | 1203.04 | 0.2030 | 21,952 | 0.2801 | 1.0265 | 1.335 | 2.596 | -0.1664 |
| 0.01 | 1p0 | taker | 351.90 | -0.6481 | 17,742 | 0.4031 | 0.8865 | -6.230 | -9.808 | -0.6481 |
| 0.01 | 1p0 | maker | 2417.34 | 1.4173 | 17,982 | 0.4060 | 1.1082 | 5.473 | 13.443 | -0.0870 |
| 0.01 | 2p0 | taker | 929.58 | -0.0704 | 13,531 | 0.5536 | 0.9913 | -0.260 | -0.498 | -0.3352 |
| 0.01 | 2p0 | maker | 3613.17 | 2.6132 | 13,538 | 0.5521 | 1.1632 | 7.455 | 18.306 | -0.0669 |
| 0.01 | none | taker | 2205.99 | 1.2060 | 8,078 | 0.7065 | 1.1692 | 3.898 | 5.646 | -0.1293 |
| 0.01 | none | maker | 5034.35 | 4.0344 | 8,069 | 0.7081 | 1.3685 | 7.706 | 11.269 | -0.0982 |
| 0.005 | 0p5 | taker | 353.37 | -0.6466 | 13,201 | 0.2838 | 0.7900 | -7.337 | -9.797 | -0.6466 |
| 0.005 | 0p5 | maker | 1332.97 | 0.3330 | 13,703 | 0.2851 | 1.0709 | 2.220 | 4.660 | -0.0955 |
| 0.005 | 1p0 | taker | 701.18 | -0.2988 | 11,920 | 0.4143 | 0.9363 | -2.359 | -3.817 | -0.2988 |
| 0.005 | 1p0 | maker | 2374.42 | 1.3744 | 12,055 | 0.4158 | 1.1764 | 6.171 | 13.720 | -0.0630 |
| 0.005 | 2p0 | taker | 1250.74 | 0.2507 | 9,834 | 0.5617 | 1.0389 | 1.577 | 2.986 | -0.2284 |
| 0.005 | 2p0 | maker | 3315.02 | 2.3150 | 9,879 | 0.5618 | 1.2275 | 7.607 | 18.920 | -0.0488 |
| 0.005 | none | taker | 1960.18 | 0.9602 | 6,587 | 0.7164 | 1.1735 | 3.725 | 5.721 | -0.1254 |
| 0.005 | none | maker | 4138.00 | 3.1380 | 6,595 | 0.7196 | 1.3954 | 6.983 | 10.156 | -0.1093 |
| 0.001 | 0p5 | taker | 858.01 | -0.1420 | 3,326 | 0.2971 | 0.8717 | -2.449 | -3.904 | -0.1420 |
| 0.001 | 0p5 | maker | 1189.94 | 0.1899 | 3,361 | 0.2981 | 1.1814 | 2.785 | 6.791 | -0.0340 |
| 0.001 | 1p0 | taker | 1009.06 | 0.0091 | 3,259 | 0.4277 | 1.0063 | 0.185 | 0.343 | -0.0851 |
| 0.001 | 1p0 | maker | 1417.70 | 0.4177 | 3,285 | 0.4286 | 1.2820 | 4.307 | 11.127 | -0.0280 |
| 0.001 | 2p0 | taker | 1199.47 | 0.1995 | 3,085 | 0.5802 | 1.1132 | 2.031 | 3.212 | -0.0715 |
| 0.001 | 2p0 | maker | 1638.86 | 0.6389 | 3,112 | 0.5794 | 1.3348 | 5.073 | 9.224 | -0.0449 |
| 0.001 | none | taker | 1511.91 | 0.5119 | 2,573 | 0.7439 | 1.2673 | 3.650 | 4.253 | -0.0720 |
| 0.001 | none | maker | 2012.22 | 1.0122 | 2,583 | 0.7449 | 1.4690 | 6.057 | 7.877 | -0.0597 |

### Costs (USD and share of gross), per run
| q | stop | fee | gross | fee | fee_share | slippage | slip_share | funding_paid | fund_paid_share | funding_received | fund_recv_share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 526.03 | 1370.44 | 2.6053 | 0.00 | 0.0000 | 12.91 | 0.0245 | 12.96 | 0.0246 |
| 0.01 | 0p5 | maker | 1495.80 | 1294.28 | 0.8653 | 0.00 | 0.0000 | 35.61 | 0.0238 | 37.12 | 0.0248 |
| 0.01 | 1p0 | taker | 1198.63 | 1843.69 | 1.5382 | 0.00 | 0.0000 | 33.60 | 0.0280 | 30.55 | 0.0255 |
| 0.01 | 1p0 | maker | 3108.35 | 1686.49 | 0.5426 | 0.00 | 0.0000 | 88.87 | 0.0286 | 84.34 | 0.0271 |
| 0.01 | 2p0 | taker | 2182.91 | 2248.24 | 1.0299 | 0.00 | 0.0000 | 71.84 | 0.0329 | 66.75 | 0.0306 |
| 0.01 | 2p0 | maker | 4258.85 | 1641.65 | 0.3855 | 0.00 | 0.0000 | 148.07 | 0.0348 | 144.05 | 0.0338 |
| 0.01 | none | taker | 3135.27 | 1892.56 | 0.6036 | 0.00 | 0.0000 | 166.61 | 0.0531 | 129.89 | 0.0414 |
| 0.01 | none | maker | 5122.67 | 1031.67 | 0.2014 | 0.00 | 0.0000 | 262.47 | 0.0512 | 205.82 | 0.0402 |
| 0.005 | 0p5 | taker | 584.30 | 1230.12 | 2.1053 | 0.00 | 0.0000 | 11.62 | 0.0199 | 10.81 | 0.0185 |
| 0.005 | 0p5 | maker | 1134.53 | 801.90 | 0.7068 | 0.00 | 0.0000 | 21.40 | 0.0189 | 21.74 | 0.0192 |
| 0.005 | 1p0 | taker | 1267.62 | 1562.27 | 1.2324 | 0.00 | 0.0000 | 28.02 | 0.0221 | 23.85 | 0.0188 |
| 0.005 | 1p0 | maker | 2407.20 | 1029.44 | 0.4276 | 0.00 | 0.0000 | 53.19 | 0.0221 | 49.85 | 0.0207 |
| 0.005 | 2p0 | taker | 2102.00 | 1842.92 | 0.8767 | 0.00 | 0.0000 | 59.17 | 0.0282 | 50.84 | 0.0242 |
| 0.005 | 2p0 | maker | 3399.17 | 1068.82 | 0.3144 | 0.00 | 0.0000 | 99.37 | 0.0292 | 84.04 | 0.0247 |
| 0.005 | none | taker | 2447.87 | 1470.35 | 0.6007 | 0.00 | 0.0000 | 123.71 | 0.0505 | 106.37 | 0.0435 |
| 0.005 | none | maker | 3920.39 | 756.67 | 0.1930 | 0.00 | 0.0000 | 188.78 | 0.0482 | 163.05 | 0.0416 |
| 0.001 | 0p5 | taker | 326.73 | 467.66 | 1.4313 | 0.00 | 0.0000 | 4.86 | 0.0149 | 3.80 | 0.0116 |
| 0.001 | 0p5 | maker | 376.98 | 185.51 | 0.4921 | 0.00 | 0.0000 | 6.00 | 0.0159 | 4.47 | 0.0119 |
| 0.001 | 1p0 | taker | 507.23 | 496.47 | 0.9788 | 0.00 | 0.0000 | 9.23 | 0.0182 | 7.53 | 0.0148 |
| 0.001 | 1p0 | maker | 619.70 | 199.84 | 0.3225 | 0.00 | 0.0000 | 11.18 | 0.0180 | 9.02 | 0.0146 |
| 0.001 | 2p0 | taker | 720.56 | 515.55 | 0.7155 | 0.00 | 0.0000 | 18.91 | 0.0262 | 13.38 | 0.0186 |
| 0.001 | 2p0 | maker | 851.07 | 204.80 | 0.2406 | 0.00 | 0.0000 | 22.91 | 0.0269 | 15.50 | 0.0182 |
| 0.001 | none | taker | 1020.55 | 500.19 | 0.4901 | 0.00 | 0.0000 | 44.40 | 0.0435 | 35.95 | 0.0352 |
| 0.001 | none | maker | 1222.67 | 199.71 | 0.1633 | 0.00 | 0.0000 | 53.44 | 0.0437 | 42.70 | 0.0349 |

### CAGR (annualised, N days), per run
| q | stop | fee | cagr | cagr_n_days |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.9653 | 202 |
| 0.01 | 0p5 | maker | 0.3943 | 203 |
| 0.01 | 1p0 | taker | -0.8471 | 203 |
| 0.01 | 1p0 | maker | 3.8894 | 203 |
| 0.01 | 2p0 | taker | -0.1230 | 203 |
| 0.01 | 2p0 | maker | 9.0716 | 203 |
| 0.01 | none | taker | 3.1477 | 203 |
| 0.01 | none | maker | 17.2858 | 203 |
| 0.005 | 0p5 | taker | -0.8459 | 203 |
| 0.005 | 0p5 | maker | 0.6766 | 203 |
| 0.005 | 1p0 | taker | -0.4718 | 203 |
| 0.005 | 1p0 | maker | 3.7344 | 203 |
| 0.005 | 2p0 | taker | 0.4952 | 203 |
| 0.005 | 2p0 | maker | 7.6268 | 203 |
| 0.005 | none | taker | 2.3539 | 203 |
| 0.005 | none | maker | 11.8531 | 203 |
| 0.001 | 0p5 | taker | -0.2417 | 202 |
| 0.001 | 0p5 | maker | 0.3692 | 202 |
| 0.001 | 1p0 | taker | 0.0164 | 202 |
| 0.001 | 1p0 | maker | 0.8789 | 202 |
| 0.001 | 2p0 | taker | 0.3891 | 202 |
| 0.001 | 2p0 | maker | 1.4415 | 202 |
| 0.001 | none | taker | 1.1028 | 203 |
| 0.001 | none | maker | 2.5157 | 203 |

### Daily P&L, per run
| q | stop | fee | mean | median | share_positive_days | worst_day | best_day |
|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -4.1594 | -2.0211 | 0.1773 | -51.46 | 17.07 |
| 0.01 | 0p5 | maker | 0.9953 | -0.7687 | 0.4706 | -36.12 | 103.01 |
| 0.01 | 1p0 | taker | -3.1770 | -3.2575 | 0.3382 | -36.82 | 36.63 |
| 0.01 | 1p0 | maker | 6.9477 | 0.5036 | 0.5147 | -63.41 | 149.42 |
| 0.01 | 2p0 | taker | -0.3452 | -2.2062 | 0.4314 | -42.77 | 85.34 |
| 0.01 | 2p0 | maker | 12.8097 | 6.8271 | 0.6127 | -92.51 | 214.74 |
| 0.01 | none | taker | 5.9117 | 5.4990 | 0.5980 | -81.07 | 106.08 |
| 0.01 | none | maker | 19.7762 | 16.5426 | 0.6912 | -127.01 | 266.03 |
| 0.005 | 0p5 | taker | -3.1698 | -1.8603 | 0.2892 | -40.06 | 32.04 |
| 0.005 | 0p5 | maker | 1.6322 | -0.1914 | 0.4853 | -38.04 | 102.13 |
| 0.005 | 1p0 | taker | -1.4648 | -1.6963 | 0.3824 | -41.79 | 65.86 |
| 0.005 | 1p0 | maker | 6.7374 | 1.6062 | 0.5882 | -67.48 | 155.31 |
| 0.005 | 2p0 | taker | 1.2291 | -0.0761 | 0.5000 | -59.07 | 93.14 |
| 0.005 | 2p0 | maker | 11.3482 | 6.2665 | 0.6275 | -105.38 | 193.77 |
| 0.005 | none | taker | 4.7068 | 4.6412 | 0.6127 | -76.15 | 98.09 |
| 0.005 | none | maker | 15.3824 | 12.9803 | 0.7108 | -114.31 | 218.80 |
| 0.001 | 0p5 | taker | -0.6995 | -0.4821 | 0.3153 | -15.39 | 43.37 |
| 0.001 | 0p5 | maker | 0.9356 | 0.0000 | 0.4483 | -18.44 | 65.66 |
| 0.001 | 1p0 | taker | 0.0446 | -0.2128 | 0.3695 | -19.79 | 69.38 |
| 0.001 | 1p0 | maker | 2.0576 | 0.1903 | 0.5222 | -24.41 | 102.89 |
| 0.001 | 2p0 | taker | 0.9826 | 0.0000 | 0.4581 | -38.64 | 81.82 |
| 0.001 | 2p0 | maker | 3.1471 | 0.8258 | 0.5468 | -43.84 | 112.71 |
| 0.001 | none | taker | 2.5094 | 1.2082 | 0.6225 | -64.94 | 48.49 |
| 0.001 | none | maker | 4.9619 | 2.4452 | 0.6912 | -82.06 | 58.35 |

### Trades, per run
| q | stop | fee | win_rate(mu) | stop_share | timeout_share | mean_net | median_net | mean_roc | median_roc | mean_win | mean_loss | mean_holding_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.2808 | 0.7175 | 0.0017 | -0.0424 | -0.1319 | -0.0019 | -0.0077 | 0.4744 | -0.2458 | 45.0 |
| 0.01 | 0p5 | maker | 0.2801 | 0.7184 | 0.0015 | 0.0092 | -0.3251 | 0.0002 | -0.0057 | 1.2747 | -0.4866 | 45.8 |
| 0.01 | 1p0 | taker | 0.4031 | 0.5907 | 0.0063 | -0.0365 | -0.2867 | -0.0012 | -0.0097 | 0.7007 | -0.5426 | 77.8 |
| 0.01 | 1p0 | maker | 0.4060 | 0.5875 | 0.0065 | 0.0788 | -0.6194 | 0.0010 | -0.0077 | 1.9655 | -1.2363 | 78.7 |
| 0.01 | 2p0 | taker | 0.5536 | 0.4185 | 0.0279 | -0.0052 | 0.4073 | -0.0001 | 0.0075 | 1.0425 | -1.3730 | 133.1 |
| 0.01 | 2p0 | maker | 0.5521 | 0.4205 | 0.0273 | 0.1930 | 0.8274 | 0.0019 | 0.0093 | 2.4290 | -2.7279 | 133.3 |
| 0.01 | none | taker | 0.7065 | 0.0000 | 0.2935 | 0.1493 | 0.8188 | 0.0020 | 0.0113 | 1.3947 | -3.3891 | 285.5 |
| 0.01 | none | maker | 0.7081 | 0.0000 | 0.2919 | 0.5000 | 1.3273 | 0.0041 | 0.0132 | 2.4824 | -5.3857 | 286.0 |
| 0.005 | 0p5 | taker | 0.2838 | 0.7149 | 0.0012 | -0.0490 | -0.2124 | -0.0016 | -0.0075 | 0.6468 | -0.3261 | 43.0 |
| 0.005 | 0p5 | maker | 0.2851 | 0.7139 | 0.0010 | 0.0243 | -0.3174 | 0.0004 | -0.0056 | 1.2823 | -0.4798 | 43.2 |
| 0.005 | 1p0 | taker | 0.4143 | 0.5798 | 0.0060 | -0.0251 | -0.3907 | -0.0006 | -0.0093 | 0.8822 | -0.6752 | 74.5 |
| 0.005 | 1p0 | maker | 0.4158 | 0.5783 | 0.0058 | 0.1140 | -0.5356 | 0.0015 | -0.0073 | 1.8114 | -1.1138 | 75.0 |
| 0.005 | 2p0 | taker | 0.5617 | 0.4132 | 0.0251 | 0.0255 | 0.4523 | 0.0005 | 0.0074 | 1.1892 | -1.5298 | 128.2 |
| 0.005 | 2p0 | maker | 0.5618 | 0.4130 | 0.0252 | 0.2343 | 0.8114 | 0.0025 | 0.0094 | 2.1984 | -2.4235 | 127.8 |
| 0.005 | none | taker | 0.7164 | 0.0000 | 0.2836 | 0.1458 | 0.7904 | 0.0021 | 0.0112 | 1.3216 | -3.3106 | 279.2 |
| 0.005 | none | maker | 0.7196 | 0.0000 | 0.2804 | 0.4758 | 1.2726 | 0.0044 | 0.0132 | 2.2230 | -4.9208 | 278.3 |
| 0.001 | 0p5 | taker | 0.2971 | 0.7017 | 0.0012 | -0.0427 | -0.3293 | -0.0009 | -0.0070 | 0.9758 | -0.4737 | 37.6 |
| 0.001 | 0p5 | maker | 0.2981 | 0.7007 | 0.0012 | 0.0565 | -0.2853 | 0.0011 | -0.0052 | 1.2310 | -0.4445 | 37.7 |
| 0.001 | 1p0 | taker | 0.4277 | 0.5670 | 0.0052 | 0.0028 | -0.4352 | 0.0001 | -0.0086 | 1.0316 | -0.7691 | 64.9 |
| 0.001 | 1p0 | maker | 0.4286 | 0.5659 | 0.0055 | 0.1272 | -0.3965 | 0.0022 | -0.0067 | 1.3401 | -0.7930 | 65.2 |
| 0.001 | 2p0 | taker | 0.5802 | 0.4016 | 0.0182 | 0.0647 | 0.4202 | 0.0012 | 0.0076 | 1.0896 | -1.3730 | 110.5 |
| 0.001 | 2p0 | maker | 0.5794 | 0.4033 | 0.0174 | 0.2053 | 0.5985 | 0.0032 | 0.0095 | 1.3941 | -1.4849 | 109.9 |
| 0.001 | none | taker | 0.7439 | 0.0000 | 0.2561 | 0.1990 | 0.7389 | 0.0033 | 0.0115 | 1.2369 | -3.1339 | 257.4 |
| 0.001 | none | maker | 0.7449 | 0.0000 | 0.2551 | 0.3919 | 0.9907 | 0.0055 | 0.0134 | 1.5916 | -3.6519 | 257.2 |

### Skips by reason, per run
| q | stop | fee | book_full | min_order |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | 11788 | 3940 |
| 0.01 | 0p5 | maker | 13402 | 275 |
| 0.01 | 1p0 | taker | 16941 | 946 |
| 0.01 | 1p0 | maker | 17549 | 98 |
| 0.01 | 2p0 | taker | 21891 | 207 |
| 0.01 | 2p0 | maker | 22029 | 62 |
| 0.01 | none | taker | 27488 | 63 |
| 0.01 | none | maker | 27520 | 40 |
| 0.005 | 0p5 | taker | 3481 | 1017 |
| 0.005 | 0p5 | maker | 3767 | 229 |
| 0.005 | 1p0 | taker | 5392 | 387 |
| 0.005 | 1p0 | maker | 5540 | 104 |
| 0.005 | 2p0 | taker | 7734 | 131 |
| 0.005 | 2p0 | maker | 7754 | 66 |
| 0.005 | none | taker | 11049 | 63 |
| 0.005 | none | maker | 11060 | 44 |
| 0.001 | 0p5 | taker | 153 | 159 |
| 0.001 | 0p5 | maker | 157 | 120 |
| 0.001 | 1p0 | taker | 248 | 131 |
| 0.001 | 1p0 | maker | 256 | 97 |
| 0.001 | 2p0 | taker | 447 | 106 |
| 0.001 | 2p0 | maker | 443 | 83 |
| 0.001 | none | taker | 996 | 69 |
| 0.001 | none | maker | 1003 | 52 |

### Leverage and risk, per run
| q | stop | fee | peak_margin_used | mean_open | max_open | n_liquidations |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 496.72 | 4.04 | 10 | 0 |
| 0.01 | 0p5 | maker | 719.95 | 4.32 | 10 | 0 |
| 0.01 | 1p0 | taker | 500.11 | 5.42 | 10 | 0 |
| 0.01 | 1p0 | maker | 1320.88 | 5.52 | 10 | 0 |
| 0.01 | 2p0 | taker | 696.86 | 6.62 | 10 | 0 |
| 0.01 | 2p0 | maker | 1944.53 | 6.63 | 10 | 0 |
| 0.01 | none | taker | 1202.38 | 8.11 | 10 | 0 |
| 0.01 | none | maker | 2661.84 | 8.11 | 10 | 0 |
| 0.005 | 0p5 | taker | 498.72 | 3.15 | 10 | 0 |
| 0.005 | 0p5 | maker | 730.02 | 3.22 | 10 | 0 |
| 0.005 | 1p0 | taker | 498.39 | 4.12 | 10 | 0 |
| 0.005 | 1p0 | maker | 1249.12 | 4.17 | 10 | 0 |
| 0.005 | 2p0 | taker | 808.95 | 5.23 | 10 | 0 |
| 0.005 | 2p0 | maker | 1717.26 | 5.24 | 10 | 0 |
| 0.005 | none | taker | 1059.35 | 6.87 | 10 | 0 |
| 0.005 | none | maker | 2151.71 | 6.85 | 10 | 0 |
| 0.001 | 0p5 | taker | 497.34 | 1.89 | 10 | 0 |
| 0.001 | 0p5 | maker | 599.47 | 1.90 | 10 | 0 |
| 0.001 | 1p0 | taker | 538.31 | 2.27 | 10 | 0 |
| 0.001 | 1p0 | maker | 724.09 | 2.29 | 10 | 0 |
| 0.001 | 2p0 | taker | 644.85 | 2.71 | 10 | 0 |
| 0.001 | 2p0 | maker | 854.81 | 2.71 | 10 | 0 |
| 0.001 | none | taker | 814.76 | 3.72 | 10 | 0 |
| 0.001 | none | maker | 1071.54 | 3.70 | 10 | 0 |

### Liquidation events, per run
none, in any of the 24 runs.

### Splits: top/bottom 10 coins (net of trades involving the coin, each trade counted for both coins) and pairs (one run per q, stop=none, fee=maker; see the full section file for all 24)
**q0.01_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 648.67 |
| YZY | 400.22 |
| FTT | 263.89 |
| NOT | 250.39 |
| MEW | 231.19 |
| BOME | 230.27 |
| BLAST | 228.56 |
| TNSR | 224.14 |
| RSR | 187.62 |
| MAVIA | 170.91 |
**q0.01_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| ZK | -74.74 |
| COMP | -77.77 |
| KAITO | -80.37 |
| DASH | -84.28 |
| INIT | -84.38 |
| 2Z | -91.41 |
| SAGA | -129.48 |
| ORDI | -145.36 |
| HYPE | -150.03 |
| HYPER | -159.18 |
**q0.01_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| ACE/HMSTR | 34.19 |
| JUP/ZEC | 30.24 |
| MAVIA/YZY | 27.86 |
| CC/WLD | 27.53 |
| DYDX/WCT | 26.69 |
| STABLE/STBL | 25.56 |
| HMSTR/MINA | 25.47 |
| INJ/STRK | 25.13 |
| HMSTR/POLYX | 24.82 |
| NOT/ORDI | 24.48 |
**q0.01_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| ORDI/ZK | -39.41 |
| ORDI/REZ | -40.88 |
| ARB/COMP | -43.49 |
| CFX/KAITO | -48.72 |
| ETHFI/XLM | -51.26 |
| 2Z/DASH | -55.46 |
| APE/ZK | -61.57 |
| ADA/VVV | -61.87 |
| FARTCOIN/HYPE | -64.24 |
| HYPER/SAGA | -121.79 |

**q0.005_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 639.96 |
| YZY | 458.14 |
| BOME | 269.40 |
| NOT | 231.22 |
| FTT | 219.53 |
| TNSR | 185.39 |
| MAVIA | 171.63 |
| MEW | 162.69 |
| FOGO | 133.36 |
| kSHIB | 122.34 |
**q0.005_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| XLM | -44.51 |
| PUMP | -45.00 |
| APE | -47.43 |
| BSV | -55.58 |
| ZK | -64.58 |
| DOGE | -71.69 |
| TRX | -81.89 |
| HYPE | -85.23 |
| HYPER | -134.10 |
| SAGA | -150.70 |
**q0.005_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| MAVIA/YZY | 41.09 |
| YZY/ZRO | 36.59 |
| YZY/kSHIB | 28.35 |
| NOT/ORDI | 27.75 |
| CFX/SEI | 27.69 |
| HMSTR/NEO | 26.71 |
| JTO/POL | 23.48 |
| ACE/HMSTR | 23.25 |
| PEOPLE/POLYX | 21.84 |
| APT/HMSTR | 21.26 |
**q0.005_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| MON/PENGU | -38.82 |
| COMP/INJ | -39.15 |
| ORDI/REZ | -39.37 |
| ARB/COMP | -40.69 |
| HMSTR/SUPER | -42.97 |
| CFX/KAITO | -43.63 |
| PUMP/TRX | -53.98 |
| FARTCOIN/HYPE | -60.56 |
| APE/ZK | -60.81 |
| HYPER/SAGA | -116.37 |

**q0.001_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 373.31 |
| YZY | 218.16 |
| FOGO | 94.28 |
| MAVIA | 74.91 |
| NOT | 72.60 |
| BOME | 68.81 |
| MEGA | 67.30 |
| TST | 63.48 |
| STABLE | 39.67 |
| ARK | 39.26 |
**q0.001_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| PEOPLE | -29.14 |
| CFX | -30.05 |
| FARTCOIN | -30.39 |
| S | -31.68 |
| LTC | -33.91 |
| GRASS | -36.30 |
| INIT | -41.59 |
| HYPE | -45.29 |
| ZK | -46.19 |
| XLM | -52.42 |
**q0.001_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| HMSTR/TST | 27.63 |
| FOGO/MAVIA | 24.24 |
| MAVIA/YZY | 22.79 |
| MELANIA/TST | 17.09 |
| JUP/TST | 15.02 |
| HMSTR/MANTA | 13.51 |
| HMSTR/NEO | 13.45 |
| BOME/HMSTR | 12.81 |
| FOGO/STABLE | 12.07 |
| HMSTR/JTO | 11.75 |
**q0.001_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| TAO/kPEPE | -21.23 |
| BOME/INIT | -21.91 |
| DOOD/INIT | -23.00 |
| FOGO/TST | -23.35 |
| GRASS/PEOPLE | -24.00 |
| CFX/KAITO | -24.88 |
| TRB/XLM | -25.59 |
| MORPHO/S | -29.33 |
| FARTCOIN/HYPE | -29.63 |
| ORDI/ZK | -39.54 |

### Drawdown and distance to liquidation, per run
| q | stop | fee | max_dd_usd | max_dd_pct | dd_start | dd_bottom | dd_recovery | longest_underwater_days | min_dist_ratio | median_dist_ratio | date_of_min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -844.37 | -0.8444 | 2025-12-20 | 2026-07-11 | None | 203 | 4.0441 | 4.7083 | 2026-01-19 |
| 0.01 | 0p5 | maker | -240.21 | -0.1664 | 2026-05-07 | 2026-07-12 | None | 66 | 3.9968 | 4.4779 | 2026-04-23 |
| 0.01 | 1p0 | taker | -648.10 | -0.6481 | 2025-12-20 | 2026-07-12 | None | 204 | 3.9846 | 4.4371 | 2026-05-08 |
| 0.01 | 1p0 | maker | -230.48 | -0.0870 | 2026-06-29 | 2026-07-12 | None | 48 | 3.9846 | 4.4443 | 2025-12-23 |
| 0.01 | 2p0 | taker | -468.76 | -0.3352 | 2026-05-04 | 2026-07-12 | None | 69 | 3.9779 | 4.3502 | 2025-12-24 |
| 0.01 | 2p0 | maker | -258.77 | -0.0669 | 2026-06-30 | 2026-07-08 | None | 14 | 3.9768 | 4.3569 | 2025-12-24 |
| 0.01 | none | taker | -182.50 | -0.1293 | 2026-05-04 | 2026-05-09 | 2026-05-24 | 29 | 3.5797 | 4.3645 | 2026-04-18 |
| 0.01 | none | maker | -234.56 | -0.0982 | 2026-07-03 | 2026-07-12 | None | 15 | 3.5811 | 4.3493 | 2026-04-18 |
| 0.005 | 0p5 | taker | -646.63 | -0.6466 | 2025-12-20 | 2026-07-12 | None | 204 | 4.0742 | 5.8789 | 2026-04-29 |
| 0.005 | 0p5 | maker | -139.28 | -0.0955 | 2026-05-04 | 2026-07-12 | None | 69 | 4.0130 | 5.7659 | 2026-02-22 |
| 0.005 | 1p0 | taker | -298.82 | -0.2988 | 2025-12-20 | 2026-07-12 | None | 204 | 3.9838 | 4.9729 | 2026-05-08 |
| 0.005 | 1p0 | maker | -151.25 | -0.0630 | 2026-05-04 | 2026-06-03 | 2026-06-21 | 47 | 3.9860 | 5.0574 | 2026-04-22 |
| 0.005 | 2p0 | taker | -370.32 | -0.2284 | 2026-05-04 | 2026-07-12 | None | 69 | 3.9964 | 4.6065 | 2026-01-11 |
| 0.005 | 2p0 | maker | -154.97 | -0.0488 | 2026-05-04 | 2026-05-17 | 2026-06-09 | 35 | 4.0099 | 4.6494 | 2026-02-22 |
| 0.005 | none | taker | -167.22 | -0.1254 | 2026-05-04 | 2026-05-09 | 2026-06-05 | 31 | 3.6611 | 4.4155 | 2026-04-18 |
| 0.005 | none | maker | -230.44 | -0.1093 | 2026-05-04 | 2026-05-09 | 2026-05-13 | 13 | 3.6627 | 4.4142 | 2026-04-18 |
| 0.001 | 0p5 | taker | -141.99 | -0.1420 | 2025-12-20 | 2026-07-11 | None | 203 | 3.9933 | 16.8097 | 2026-04-22 |
| 0.001 | 0p5 | maker | -41.45 | -0.0340 | 2026-05-08 | 2026-05-18 | None | 69 | 3.9952 | 16.8111 | 2026-04-22 |
| 0.001 | 1p0 | taker | -93.89 | -0.0851 | 2026-05-04 | 2026-07-11 | None | 77 | 3.9942 | 14.1196 | 2026-04-22 |
| 0.001 | 1p0 | maker | -40.54 | -0.0280 | 2026-05-08 | 2026-05-18 | 2026-06-23 | 45 | 3.9969 | 14.1218 | 2026-04-22 |
| 0.001 | 2p0 | taker | -92.39 | -0.0715 | 2026-05-04 | 2026-07-11 | None | 68 | 3.9800 | 11.9673 | 2026-02-18 |
| 0.001 | 2p0 | maker | -77.09 | -0.0449 | 2026-06-28 | 2026-07-11 | None | 26 | 3.9810 | 11.9704 | 2026-02-18 |
| 0.001 | none | taker | -110.46 | -0.0720 | 2026-06-28 | 2026-07-11 | None | 58 | 3.9643 | 9.1351 | 2026-02-18 |
| 0.001 | none | maker | -127.69 | -0.0597 | 2026-06-28 | 2026-07-11 | None | 31 | 3.9722 | 9.1383 | 2026-02-18 |

### Monthly (fold) total P&L, per run
All 7 test blocks start/end exactly at 00:00:00 UTC (not mid-day). "outside" is the exit spill after fold 7's nominal end; sum(fold totals) + outside reconciles to final_equity - start to 1e-6 (asserted in the generator).

**q0.01_stop0p5_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -356.33 | -0.3563 |
| 2 | 30 | -207.34 | -0.3221 |
| 3 | 30 | -48.15 | -0.1104 |
| 4 | 30 | -86.47 | -0.2228 |
| 5 | 30 | -59.85 | -0.1984 |
| 6 | 30 | -48.98 | -0.2025 |
| 7 | 23 | -37.25 | -0.1931 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 18.62 | 0.0186 |
| 2 | 30 | 55.19 | 0.0542 |
| 3 | 30 | 13.66 | 0.0127 |
| 4 | 30 | 9.07 | 0.0083 |
| 5 | 30 | 308.70 | 0.2815 |
| 6 | 30 | -92.94 | -0.0661 |
| 7 | 23 | -108.04 | -0.0823 |
| outside | 1 | -1.23 | n/a |

**q0.01_stop1p0_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -114.28 | -0.1143 |
| 2 | 30 | -151.69 | -0.1713 |
| 3 | 30 | -35.43 | -0.0483 |
| 4 | 30 | -129.23 | -0.1850 |
| 5 | 30 | -22.46 | -0.0394 |
| 6 | 30 | -96.47 | -0.1764 |
| 7 | 23 | -97.52 | -0.2165 |
| outside | 1 | -1.02 | n/a |

**q0.01_stop1p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 279.49 | 0.2795 |
| 2 | 30 | 262.78 | 0.2054 |
| 3 | 30 | 112.92 | 0.0732 |
| 4 | 30 | 134.80 | 0.0814 |
| 5 | 30 | 675.01 | 0.3771 |
| 6 | 30 | -14.92 | -0.0061 |
| 7 | 23 | -27.59 | -0.0113 |
| outside | 1 | -5.14 | n/a |

**q0.01_stop2p0_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 17.87 | 0.0179 |
| 2 | 30 | 51.48 | 0.0506 |
| 3 | 30 | 1.93 | 0.0018 |
| 4 | 30 | -57.15 | -0.0533 |
| 5 | 30 | 257.38 | 0.2538 |
| 6 | 30 | -152.54 | -0.1200 |
| 7 | 23 | -185.18 | -0.1655 |
| outside | 1 | -4.20 | n/a |

**q0.01_stop2p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 301.39 | 0.3014 |
| 2 | 30 | 398.43 | 0.3062 |
| 3 | 30 | 191.32 | 0.1126 |
| 4 | 30 | 346.47 | 0.1832 |
| 5 | 30 | 1398.39 | 0.6249 |
| 6 | 30 | 129.18 | 0.0355 |
| 7 | 23 | -136.35 | -0.0362 |
| outside | 1 | -15.67 | n/a |

**q0.01_stopnone_feetaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 78.32 | 0.0783 |
| 2 | 30 | 229.80 | 0.2131 |
| 3 | 30 | 40.97 | 0.0313 |
| 4 | 30 | 180.18 | 0.1336 |
| 5 | 30 | 329.15 | 0.2152 |
| 6 | 30 | 205.90 | 0.1108 |
| 7 | 23 | 144.58 | 0.0700 |
| outside | 1 | -2.90 | n/a |

**q0.01_stopnone_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 199.85 | 0.1999 |
| 2 | 30 | 476.48 | 0.3971 |
| 3 | 30 | 189.09 | 0.1128 |
| 4 | 30 | 514.44 | 0.2758 |
| 5 | 30 | 1106.35 | 0.4649 |
| 6 | 30 | 780.84 | 0.2240 |
| 7 | 23 | 786.25 | 0.1843 |
| outside | 1 | -18.94 | n/a |

**q0.005_stop0p5_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -248.32 | -0.2483 |
| 2 | 30 | -147.58 | -0.1963 |
| 3 | 30 | -31.87 | -0.0527 |
| 4 | 30 | -83.52 | -0.1459 |
| 5 | 30 | -34.19 | -0.0700 |
| 6 | 30 | -45.66 | -0.1005 |
| 7 | 23 | -55.36 | -0.1354 |
| outside | 1 | -0.14 | n/a |

**q0.005_stop0p5_feemaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 28.70 | 0.0287 |
| 2 | 30 | 39.97 | 0.0389 |
| 3 | 30 | 6.17 | 0.0058 |
| 4 | 30 | -7.80 | -0.0073 |
| 5 | 30 | 298.08 | 0.2794 |
| 6 | 30 | -13.53 | -0.0099 |
| 7 | 23 | -18.14 | -0.0134 |
| outside | 1 | -0.48 | n/a |

**q0.005_stop1p0_feetaker** (n_months_positive=1/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -95.71 | -0.0957 |
| 2 | 30 | -52.12 | -0.0576 |
| 3 | 30 | -13.86 | -0.0163 |
| 4 | 30 | -54.27 | -0.0647 |
| 5 | 30 | 54.73 | 0.0698 |
| 6 | 30 | -71.98 | -0.0858 |
| 7 | 23 | -64.72 | -0.0844 |
| outside | 1 | -0.88 | n/a |

**q0.005_stop1p0_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 198.31 | 0.1983 |
| 2 | 30 | 274.78 | 0.2293 |
| 3 | 30 | 56.34 | 0.0382 |
| 4 | 30 | 121.74 | 0.0796 |
| 5 | 30 | 629.62 | 0.3813 |
| 6 | 30 | 22.72 | 0.0100 |
| 7 | 23 | 73.67 | 0.0320 |
| outside | 1 | -2.77 | n/a |

**q0.005_stop2p0_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 79.83 | 0.0798 |
| 2 | 30 | 109.18 | 0.1011 |
| 3 | 30 | 12.30 | 0.0103 |
| 4 | 30 | -20.07 | -0.0167 |
| 5 | 30 | 263.01 | 0.2227 |
| 6 | 30 | -84.67 | -0.0586 |
| 7 | 23 | -105.26 | -0.0774 |
| outside | 1 | -3.58 | n/a |

**q0.005_stop2p0_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 278.83 | 0.2788 |
| 2 | 30 | 444.56 | 0.3476 |
| 3 | 30 | 111.24 | 0.0645 |
| 4 | 30 | 222.50 | 0.1213 |
| 5 | 30 | 1044.32 | 0.5077 |
| 6 | 30 | 112.92 | 0.0364 |
| 7 | 23 | 109.69 | 0.0341 |
| outside | 1 | -9.04 | n/a |

**q0.005_stopnone_feetaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 71.67 | 0.0717 |
| 2 | 30 | 231.26 | 0.2158 |
| 3 | 30 | 13.36 | 0.0103 |
| 4 | 30 | 149.09 | 0.1133 |
| 5 | 30 | 314.78 | 0.2148 |
| 6 | 30 | 153.61 | 0.0863 |
| 7 | 23 | 32.40 | 0.0168 |
| outside | 1 | -5.98 | n/a |

**q0.005_stopnone_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 219.26 | 0.2193 |
| 2 | 30 | 482.39 | 0.3956 |
| 3 | 30 | 106.09 | 0.0623 |
| 4 | 30 | 452.32 | 0.2502 |
| 5 | 30 | 863.42 | 0.3820 |
| 6 | 30 | 569.06 | 0.1822 |
| 7 | 23 | 444.24 | 0.1203 |
| outside | 1 | 1.23 | n/a |

**q0.001_stop0p5_feetaker** (n_months_positive=1/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -28.55 | -0.0286 |
| 2 | 30 | -53.46 | -0.0550 |
| 3 | 30 | -5.83 | -0.0063 |
| 4 | 30 | -37.81 | -0.0414 |
| 5 | 30 | 20.92 | 0.0239 |
| 6 | 30 | -4.71 | -0.0053 |
| 7 | 23 | -32.56 | -0.0366 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 69.22 | 0.0692 |
| 2 | 30 | 8.47 | 0.0079 |
| 3 | 30 | 7.21 | 0.0067 |
| 4 | 30 | -15.20 | -0.0140 |
| 5 | 30 | 114.06 | 0.1066 |
| 6 | 30 | 8.82 | 0.0074 |
| 7 | 23 | -2.64 | -0.0022 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feetaker** (n_months_positive=2/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -6.60 | -0.0066 |
| 2 | 30 | -20.53 | -0.0207 |
| 3 | 30 | 4.29 | 0.0044 |
| 4 | 30 | -6.85 | -0.0070 |
| 5 | 30 | 82.17 | 0.0847 |
| 6 | 30 | -6.03 | -0.0057 |
| 7 | 23 | -37.40 | -0.0357 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 101.88 | 0.1019 |
| 2 | 30 | 57.06 | 0.0518 |
| 3 | 30 | 20.93 | 0.0181 |
| 4 | 30 | 24.51 | 0.0208 |
| 5 | 30 | 207.18 | 0.1720 |
| 6 | 30 | 9.85 | 0.0070 |
| 7 | 23 | -3.71 | -0.0026 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 30.24 | 0.0302 |
| 2 | 30 | 39.95 | 0.0388 |
| 3 | 30 | 10.37 | 0.0097 |
| 4 | 30 | -8.00 | -0.0074 |
| 5 | 30 | 174.93 | 0.1631 |
| 6 | 30 | 14.51 | 0.0116 |
| 7 | 23 | -62.53 | -0.0495 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 124.86 | 0.1249 |
| 2 | 30 | 114.42 | 0.1017 |
| 3 | 30 | 26.78 | 0.0216 |
| 4 | 30 | 26.22 | 0.0207 |
| 5 | 30 | 333.87 | 0.2584 |
| 6 | 30 | 39.61 | 0.0244 |
| 7 | 23 | -26.91 | -0.0162 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feetaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 134.81 | 0.1348 |
| 2 | 30 | 77.16 | 0.0680 |
| 3 | 30 | 3.65 | 0.0030 |
| 4 | 30 | 126.34 | 0.1039 |
| 5 | 30 | 175.11 | 0.1305 |
| 6 | 30 | 50.58 | 0.0333 |
| 7 | 23 | -57.41 | -0.0366 |
| outside | 1 | 1.66 | n/a |

**q0.001_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 247.85 | 0.2478 |
| 2 | 30 | 168.75 | 0.1352 |
| 3 | 30 | 21.58 | 0.0152 |
| 4 | 30 | 188.27 | 0.1309 |
| 5 | 30 | 325.78 | 0.2003 |
| 6 | 30 | 90.56 | 0.0464 |
| 7 | 23 | -32.94 | -0.0161 |
| outside | 1 | 2.39 | n/a |

### EV check (stop=none only; fold 1 not scored, no earlier test month to fit on)
EV quintiles rank realised net monotonically (quintile 0 to 4 non-decreasing) in 0/6 tables (e.g. q0.01_feetaker: quintile 1 mean_realised_net=0.3055 is above quintile 2's 0.0689). EV here is descriptive only -- it does not rank realised net in these tables, and no claim that it predicts profit should be drawn from this table.

**q0.01_feetaker** (n_scored=6790):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 1511 | -0.1074 | 0.1773 |
| 1 | 1231 | -0.0240 | 0.3055 |
| 2 | 1558 | 0.0821 | 0.0689 |
| 3 | 1375 | 0.1452 | 0.1016 |
| 4 | 1115 | 0.3383 | 0.2211 |

**q0.01_feemaker** (n_scored=6797):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 1422 | 0.0141 | 0.6115 |
| 1 | 1303 | 0.1227 | 0.8662 |
| 2 | 1466 | 0.2345 | 0.3563 |
| 3 | 1308 | 0.3080 | 0.5505 |
| 4 | 1298 | 0.5207 | 0.4662 |

**q0.005_feetaker** (n_scored=5420):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 1152 | -0.0613 | 0.2425 |
| 1 | 1077 | 0.0301 | 0.1386 |
| 2 | 1052 | 0.0839 | -0.0013 |
| 3 | 1122 | 0.1513 | 0.1744 |
| 4 | 1017 | 0.3386 | 0.2665 |

**q0.005_feemaker** (n_scored=5439):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 1144 | 0.1009 | 0.6043 |
| 1 | 1117 | 0.2115 | 0.5158 |
| 2 | 1303 | 0.2701 | 0.4779 |
| 3 | 870 | 0.3344 | 0.4848 |
| 4 | 1005 | 0.5481 | 0.6097 |

**q0.001_feetaker** (n_scored=1917):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 404 | 0.1075 | -0.1615 |
| 1 | 398 | 0.1563 | 0.2495 |
| 2 | 376 | 0.2296 | 0.4893 |
| 3 | 653 | 0.3947 | 0.2140 |
| 4 | 86 | 0.6538 | 0.2455 |

**q0.001_feemaker** (n_scored=1920):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 409 | 0.2747 | -0.0634 |
| 1 | 396 | 0.3302 | 0.4774 |
| 2 | 378 | 0.4057 | 0.7742 |
| 3 | 652 | 0.5522 | 0.4111 |
| 4 | 85 | 0.8223 | 0.4993 |

### cost-share diagnostic (OVERLAPPING accounts across the 24 runs, not a combined P&L)
n_trades=229,151 gross=43,937.08 fee=25,541.23 funding_net=221.80 net=18,174.04 fee_share_of_gross=0.5813

### Known gaps
- slippage excluded by the user's choice (legs are small); costs are a lower bound and results an upper bound (optimistic).
- max_leverage is today's snapshot (hindsight); limits were different in the past.
- liquidation is checked on 1-minute closes; a move inside a minute can liquidate earlier.
- maker fills are assumed to fill; in practice they may not.
- the test months were already used for the cut-off, the deep dive and the calibration: results are optimistic until the vault or paper-trading check.

### Equity curve PNGs
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feetaker.png
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feemaker.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feetaker.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feemaker.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feetaker.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feemaker.png
Full section (all 24 runs' splits, identical per-run tables): research/dislocation_model/logs/s1_profit1_numbers_section.md

## [HL-PROFIT1 open20] Portfolio backtest, S1's live picks, build2 d3/asm price, slippage_spread_share=0.0, max_open=20

Runs ending above the $1000 start: 19/24.

| q | stop | fee | final_equity | total_return | n_trades | win_rate | profit_factor | sharpe | sortino | max_dd_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 130.73 | -0.8693 | 22,681 | 0.2805 | 0.7599 | -9.821 | -11.419 | -0.8693 |
| 0.01 | 0p5 | maker | 1207.36 | 0.2074 | 28,556 | 0.2766 | 1.0215 | 1.081 | 1.957 | -0.1683 |
| 0.01 | 1p0 | taker | 270.90 | -0.7291 | 24,169 | 0.4035 | 0.8925 | -5.187 | -7.201 | -0.7291 |
| 0.01 | 1p0 | maker | 3525.20 | 2.5252 | 25,127 | 0.4052 | 1.1117 | 5.274 | 12.709 | -0.1275 |
| 0.01 | 2p0 | taker | 1132.54 | 0.1325 | 20,432 | 0.5519 | 1.0093 | 0.692 | 1.261 | -0.3969 |
| 0.01 | 2p0 | maker | 9270.44 | 8.2704 | 20,508 | 0.5517 | 1.1686 | 8.036 | 20.308 | -0.0968 |
| 0.01 | none | taker | 4036.05 | 3.0360 | 13,699 | 0.6996 | 1.1579 | 4.644 | 8.130 | -0.1627 |
| 0.01 | none | maker | 16935.92 | 15.9359 | 13,735 | 0.7004 | 1.3184 | 8.681 | 16.611 | -0.1749 |
| 0.005 | 0p5 | taker | 282.29 | -0.7177 | 15,108 | 0.2799 | 0.7736 | -7.071 | -9.032 | -0.7177 |
| 0.005 | 0p5 | maker | 1379.20 | 0.3792 | 16,106 | 0.2812 | 1.0685 | 2.069 | 4.227 | -0.1211 |
| 0.005 | 1p0 | taker | 616.25 | -0.3838 | 14,755 | 0.4115 | 0.9270 | -2.368 | -3.614 | -0.3838 |
| 0.005 | 1p0 | maker | 2768.95 | 1.7689 | 15,139 | 0.4115 | 1.1724 | 5.362 | 12.653 | -0.0723 |
| 0.005 | 2p0 | taker | 1509.28 | 0.5093 | 13,241 | 0.5609 | 1.0551 | 2.014 | 3.467 | -0.1926 |
| 0.005 | 2p0 | maker | 5736.34 | 4.7363 | 13,340 | 0.5611 | 1.2507 | 7.541 | 15.538 | -0.0805 |
| 0.005 | none | taker | 3369.67 | 2.3697 | 9,965 | 0.7121 | 1.1932 | 4.263 | 7.371 | -0.1618 |
| 0.005 | none | maker | 9749.47 | 8.7495 | 9,992 | 0.7137 | 1.3802 | 7.383 | 13.457 | -0.1370 |
| 0.001 | 0p5 | taker | 865.11 | -0.1349 | 3,427 | 0.2971 | 0.8807 | -1.888 | -3.313 | -0.1387 |
| 0.001 | 0p5 | maker | 1225.71 | 0.2257 | 3,469 | 0.2998 | 1.2094 | 2.665 | 7.744 | -0.0363 |
| 0.001 | 1p0 | taker | 1033.16 | 0.0332 | 3,430 | 0.4289 | 1.0221 | 0.438 | 0.898 | -0.0885 |
| 0.001 | 1p0 | maker | 1459.65 | 0.4597 | 3,465 | 0.4291 | 1.2959 | 3.956 | 11.955 | -0.0297 |
| 0.001 | 2p0 | taker | 1200.27 | 0.2003 | 3,369 | 0.5767 | 1.1055 | 1.776 | 3.010 | -0.0751 |
| 0.001 | 2p0 | maker | 1686.80 | 0.6868 | 3,404 | 0.5764 | 1.3295 | 4.609 | 9.292 | -0.0449 |
| 0.001 | none | taker | 1586.60 | 0.5866 | 3,144 | 0.7376 | 1.2475 | 3.168 | 3.568 | -0.1140 |
| 0.001 | none | maker | 2078.90 | 1.0789 | 3,164 | 0.7383 | 1.4042 | 4.654 | 5.132 | -0.1098 |

### Costs (USD and share of gross), per run
| q | stop | fee | gross | fee | fee_share | slippage | slip_share | funding_paid | fund_paid_share | funding_received | fund_recv_share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 520.66 | 1390.33 | 2.6703 | 0.00 | 0.0000 | 13.03 | 0.0250 | 13.42 | 0.0258 |
| 0.01 | 0p5 | maker | 1810.22 | 1603.43 | 0.8858 | 0.00 | 0.0000 | 46.42 | 0.0256 | 47.00 | 0.0260 |
| 0.01 | 1p0 | taker | 1407.26 | 2132.81 | 1.5156 | 0.00 | 0.0000 | 41.02 | 0.0292 | 37.47 | 0.0266 |
| 0.01 | 1p0 | maker | 5424.22 | 2889.76 | 0.5328 | 0.00 | 0.0000 | 157.14 | 0.0290 | 147.87 | 0.0273 |
| 0.01 | 2p0 | taker | 4088.10 | 3947.24 | 0.9655 | 0.00 | 0.0000 | 132.13 | 0.0323 | 123.81 | 0.0303 |
| 0.01 | 2p0 | maker | 13265.90 | 4991.71 | 0.3763 | 0.00 | 0.0000 | 447.43 | 0.0337 | 443.69 | 0.0334 |
| 0.01 | none | taker | 8126.25 | 5036.80 | 0.6198 | 0.00 | 0.0000 | 417.15 | 0.0513 | 363.75 | 0.0448 |
| 0.01 | none | maker | 20570.67 | 4576.51 | 0.2225 | 0.00 | 0.0000 | 1021.22 | 0.0496 | 962.99 | 0.0468 |
| 0.005 | 0p5 | taker | 529.24 | 1246.38 | 2.3550 | 0.00 | 0.0000 | 12.08 | 0.0228 | 11.51 | 0.0218 |
| 0.005 | 0p5 | maker | 1317.99 | 937.64 | 0.7114 | 0.00 | 0.0000 | 27.10 | 0.0206 | 25.94 | 0.0197 |
| 0.005 | 1p0 | taker | 1340.24 | 1720.46 | 1.2837 | 0.00 | 0.0000 | 32.66 | 0.0244 | 29.13 | 0.0217 |
| 0.005 | 1p0 | maker | 3116.97 | 1340.36 | 0.4300 | 0.00 | 0.0000 | 74.34 | 0.0238 | 66.68 | 0.0214 |
| 0.005 | 2p0 | taker | 3162.49 | 2644.72 | 0.8363 | 0.00 | 0.0000 | 85.90 | 0.0272 | 77.41 | 0.0245 |
| 0.005 | 2p0 | maker | 6760.11 | 2004.51 | 0.2965 | 0.00 | 0.0000 | 186.60 | 0.0276 | 167.33 | 0.0248 |
| 0.005 | none | taker | 5679.96 | 3274.99 | 0.5766 | 0.00 | 0.0000 | 274.91 | 0.0484 | 239.61 | 0.0422 |
| 0.005 | none | maker | 10958.52 | 2166.90 | 0.1977 | 0.00 | 0.0000 | 515.33 | 0.0470 | 473.18 | 0.0432 |
| 0.001 | 0p5 | taker | 347.62 | 481.39 | 1.3848 | 0.00 | 0.0000 | 5.00 | 0.0144 | 3.86 | 0.0111 |
| 0.001 | 0p5 | maker | 420.49 | 193.14 | 0.4593 | 0.00 | 0.0000 | 6.26 | 0.0149 | 4.61 | 0.0110 |
| 0.001 | 1p0 | taker | 560.94 | 526.01 | 0.9377 | 0.00 | 0.0000 | 10.32 | 0.0184 | 8.54 | 0.0152 |
| 0.001 | 1p0 | maker | 673.95 | 212.00 | 0.3146 | 0.00 | 0.0000 | 12.62 | 0.0187 | 10.32 | 0.0153 |
| 0.001 | 2p0 | taker | 758.66 | 553.72 | 0.7299 | 0.00 | 0.0000 | 20.96 | 0.0276 | 16.29 | 0.0215 |
| 0.001 | 2p0 | maker | 916.40 | 223.95 | 0.2444 | 0.00 | 0.0000 | 25.37 | 0.0277 | 19.73 | 0.0215 |
| 0.001 | none | taker | 1219.05 | 615.20 | 0.5047 | 0.00 | 0.0000 | 61.21 | 0.0502 | 43.96 | 0.0361 |
| 0.001 | none | maker | 1338.56 | 238.21 | 0.1780 | 0.00 | 0.0000 | 72.25 | 0.0540 | 50.80 | 0.0380 |

### CAGR (annualised, N days), per run
| q | stop | fee | cagr | cagr_n_days |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.9747 | 202 |
| 0.01 | 0p5 | maker | 0.4033 | 203 |
| 0.01 | 1p0 | taker | -0.9045 | 203 |
| 0.01 | 1p0 | maker | 8.6350 | 203 |
| 0.01 | 2p0 | taker | 0.2508 | 203 |
| 0.01 | 2p0 | maker | 53.8120 | 203 |
| 0.01 | none | taker | 11.2893 | 203 |
| 0.01 | none | maker | 160.9700 | 203 |
| 0.005 | 0p5 | taker | -0.8983 | 202 |
| 0.005 | 0p5 | maker | 0.7826 | 203 |
| 0.005 | 1p0 | taker | -0.5812 | 203 |
| 0.005 | 1p0 | maker | 5.2416 | 203 |
| 0.005 | 2p0 | taker | 1.0962 | 203 |
| 0.005 | 2p0 | maker | 22.1232 | 203 |
| 0.005 | none | taker | 7.8842 | 203 |
| 0.005 | none | maker | 59.0091 | 203 |
| 0.001 | 0p5 | taker | -0.2304 | 202 |
| 0.001 | 0p5 | maker | 0.4445 | 202 |
| 0.001 | 1p0 | taker | 0.0607 | 202 |
| 0.001 | 1p0 | maker | 0.9806 | 202 |
| 0.001 | 2p0 | taker | 0.3908 | 202 |
| 0.001 | 2p0 | maker | 1.5721 | 202 |
| 0.001 | none | taker | 1.2932 | 203 |
| 0.001 | none | maker | 2.7280 | 203 |

### Daily P&L, per run
| q | stop | fee | mean | median | share_positive_days | worst_day | best_day |
|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -4.2821 | -1.2179 | 0.2020 | -74.86 | 18.65 |
| 0.01 | 0p5 | maker | 1.0165 | -0.7887 | 0.4657 | -48.21 | 124.24 |
| 0.01 | 1p0 | taker | -3.5740 | -2.2311 | 0.3431 | -77.52 | 51.78 |
| 0.01 | 1p0 | maker | 12.3784 | 1.4245 | 0.5196 | -114.51 | 316.33 |
| 0.01 | 2p0 | taker | 0.6497 | -1.0191 | 0.4706 | -111.32 | 162.17 |
| 0.01 | 2p0 | maker | 40.5414 | 18.2574 | 0.6520 | -367.50 | 795.75 |
| 0.01 | none | taker | 14.8826 | 13.2884 | 0.6324 | -226.88 | 318.18 |
| 0.01 | none | maker | 78.1173 | 45.7313 | 0.7010 | -580.82 | 982.04 |
| 0.005 | 0p5 | taker | -3.5355 | -1.6245 | 0.2660 | -45.99 | 38.42 |
| 0.005 | 0p5 | maker | 1.8588 | -0.1563 | 0.4902 | -41.36 | 143.34 |
| 0.005 | 1p0 | taker | -1.8811 | -1.8573 | 0.3725 | -61.00 | 85.89 |
| 0.005 | 1p0 | maker | 8.6713 | 1.2776 | 0.5539 | -96.82 | 270.78 |
| 0.005 | 2p0 | taker | 2.4965 | 0.7539 | 0.5196 | -81.78 | 168.60 |
| 0.005 | 2p0 | maker | 23.2174 | 10.3922 | 0.6471 | -199.29 | 418.35 |
| 0.005 | none | taker | 11.6160 | 10.0456 | 0.6324 | -271.05 | 329.94 |
| 0.005 | none | maker | 42.8896 | 27.9889 | 0.7108 | -508.92 | 750.56 |
| 0.001 | 0p5 | taker | -0.6645 | -0.4765 | 0.3153 | -19.25 | 61.14 |
| 0.001 | 0p5 | maker | 1.1119 | 0.0000 | 0.4483 | -19.06 | 90.94 |
| 0.001 | 1p0 | taker | 0.1633 | -0.2423 | 0.3744 | -20.34 | 92.33 |
| 0.001 | 1p0 | maker | 2.2643 | 0.1943 | 0.5222 | -25.16 | 132.22 |
| 0.001 | 2p0 | taker | 0.9865 | 0.0000 | 0.4335 | -36.04 | 108.16 |
| 0.001 | 2p0 | maker | 3.3833 | 0.6392 | 0.5517 | -41.63 | 155.56 |
| 0.001 | none | taker | 2.8755 | 1.2255 | 0.6078 | -83.46 | 103.41 |
| 0.001 | none | maker | 5.2887 | 2.3997 | 0.6667 | -103.82 | 139.09 |

### Trades, per run
| q | stop | fee | win_rate(mu) | stop_share | timeout_share | mean_net | median_net | mean_roc | median_roc | mean_win | mean_loss | mean_holding_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.2805 | 0.7173 | 0.0023 | -0.0383 | -0.1123 | -0.0018 | -0.0078 | 0.4292 | -0.2225 | 46.8 |
| 0.01 | 0p5 | maker | 0.2766 | 0.7213 | 0.0021 | 0.0073 | -0.3123 | 0.0002 | -0.0058 | 1.2408 | -0.4691 | 47.4 |
| 0.01 | 1p0 | taker | 0.4035 | 0.5886 | 0.0079 | -0.0302 | -0.2369 | -0.0010 | -0.0098 | 0.6128 | -0.4743 | 81.2 |
| 0.01 | 1p0 | maker | 0.4052 | 0.5868 | 0.0080 | 0.1005 | -0.6538 | 0.0010 | -0.0078 | 2.4354 | -1.5277 | 82.0 |
| 0.01 | 2p0 | taker | 0.5519 | 0.4178 | 0.0303 | 0.0065 | 0.4744 | 0.0002 | 0.0077 | 1.2459 | -1.6087 | 138.5 |
| 0.01 | 2p0 | maker | 0.5517 | 0.4179 | 0.0303 | 0.4033 | 1.1568 | 0.0022 | 0.0096 | 4.9243 | -5.5345 | 138.8 |
| 0.01 | none | taker | 0.6996 | 0.0000 | 0.3004 | 0.2216 | 1.1361 | 0.0021 | 0.0114 | 2.2149 | -5.2723 | 290.4 |
| 0.01 | none | maker | 0.7004 | 0.0000 | 0.2996 | 1.1602 | 2.3024 | 0.0042 | 0.0134 | 6.4735 | -14.1357 | 290.1 |
| 0.005 | 0p5 | taker | 0.2799 | 0.7184 | 0.0018 | -0.0475 | -0.1825 | -0.0017 | -0.0076 | 0.5770 | -0.2920 | 43.7 |
| 0.005 | 0p5 | maker | 0.2812 | 0.7172 | 0.0016 | 0.0235 | -0.3173 | 0.0004 | -0.0056 | 1.2993 | -0.4794 | 44.4 |
| 0.005 | 1p0 | taker | 0.4115 | 0.5816 | 0.0070 | -0.0260 | -0.3499 | -0.0006 | -0.0094 | 0.7948 | -0.6089 | 76.8 |
| 0.005 | 1p0 | maker | 0.4115 | 0.5814 | 0.0071 | 0.1168 | -0.5240 | 0.0014 | -0.0074 | 1.9087 | -1.1613 | 77.6 |
| 0.005 | 2p0 | taker | 0.5609 | 0.4120 | 0.0271 | 0.0385 | 0.4816 | 0.0007 | 0.0076 | 1.2855 | -1.6349 | 131.3 |
| 0.005 | 2p0 | maker | 0.5611 | 0.4117 | 0.0272 | 0.3550 | 0.9403 | 0.0027 | 0.0096 | 3.0775 | -3.3367 | 131.0 |
| 0.005 | none | taker | 0.7121 | 0.0000 | 0.2879 | 0.2378 | 1.0723 | 0.0026 | 0.0113 | 1.9790 | -4.7750 | 281.5 |
| 0.005 | none | maker | 0.7137 | 0.0000 | 0.2863 | 0.8756 | 1.8855 | 0.0047 | 0.0134 | 4.2309 | -9.2604 | 281.1 |
| 0.001 | 0p5 | taker | 0.2971 | 0.7015 | 0.0015 | -0.0394 | -0.3271 | -0.0008 | -0.0070 | 0.9759 | -0.4696 | 37.9 |
| 0.001 | 0p5 | maker | 0.2998 | 0.6988 | 0.0014 | 0.0651 | -0.2846 | 0.0012 | -0.0051 | 1.2487 | -0.4445 | 38.1 |
| 0.001 | 1p0 | taker | 0.4289 | 0.5653 | 0.0058 | 0.0097 | -0.4306 | 0.0002 | -0.0085 | 1.0384 | -0.7665 | 65.3 |
| 0.001 | 1p0 | maker | 0.4291 | 0.5651 | 0.0058 | 0.1327 | -0.3889 | 0.0022 | -0.0067 | 1.3447 | -0.7893 | 65.5 |
| 0.001 | 2p0 | taker | 0.5767 | 0.4046 | 0.0187 | 0.0594 | 0.4110 | 0.0011 | 0.0076 | 1.0744 | -1.3405 | 111.0 |
| 0.001 | 2p0 | maker | 0.5764 | 0.4048 | 0.0188 | 0.2018 | 0.5838 | 0.0031 | 0.0095 | 1.3953 | -1.4699 | 111.1 |
| 0.001 | none | taker | 0.7376 | 0.0000 | 0.2624 | 0.1866 | 0.7284 | 0.0031 | 0.0115 | 1.2440 | -3.0904 | 260.5 |
| 0.001 | none | maker | 0.7383 | 0.0000 | 0.2617 | 0.3410 | 0.9457 | 0.0048 | 0.0134 | 1.5488 | -3.5876 | 260.2 |

### Skips by reason, per run
| q | stop | fee | book_full | margin | min_order |
|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 1382 | 4006 | 7560 |
| 0.01 | 0p5 | maker | 3012 | 3604 | 457 |
| 0.01 | 1p0 | taker | 3521 | 6045 | 1894 |
| 0.01 | 1p0 | maker | 5243 | 5112 | 147 |
| 0.01 | 2p0 | taker | 6515 | 8412 | 270 |
| 0.01 | 2p0 | maker | 7875 | 7143 | 103 |
| 0.01 | none | taker | 11686 | 10140 | 104 |
| 0.01 | none | maker | 13169 | 8666 | 59 |
| 0.005 | 0p5 | taker | 243 | 861 | 1487 |
| 0.005 | 0p5 | maker | 491 | 814 | 288 |
| 0.005 | 1p0 | taker | 702 | 1582 | 660 |
| 0.005 | 1p0 | maker | 1106 | 1303 | 151 |
| 0.005 | 2p0 | taker | 1813 | 2444 | 201 |
| 0.005 | 2p0 | maker | 2217 | 2042 | 100 |
| 0.005 | none | taker | 3662 | 3967 | 105 |
| 0.005 | none | maker | 4320 | 3321 | 66 |
| 0.001 | 0p5 | taker | 2 | 35 | 174 |
| 0.001 | 0p5 | maker | 16 | 30 | 123 |
| 0.001 | 1p0 | taker | 28 | 38 | 142 |
| 0.001 | 1p0 | maker | 33 | 33 | 107 |
| 0.001 | 2p0 | taker | 46 | 94 | 129 |
| 0.001 | 2p0 | maker | 66 | 74 | 94 |
| 0.001 | none | taker | 105 | 292 | 97 |
| 0.001 | none | maker | 202 | 199 | 73 |

### Leverage and risk, per run
| q | stop | fee | peak_margin_used | mean_open | max_open | n_liquidations |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 998.54 | 5.16 | 20 | 0 |
| 0.01 | 0p5 | maker | 1415.25 | 5.81 | 20 | 0 |
| 0.01 | 1p0 | taker | 1001.92 | 7.72 | 20 | 0 |
| 0.01 | 1p0 | maker | 4006.71 | 8.03 | 20 | 0 |
| 0.01 | 2p0 | taker | 1883.74 | 10.39 | 20 | 0 |
| 0.01 | 2p0 | maker | 10234.54 | 10.45 | 20 | 0 |
| 0.01 | none | taker | 4464.04 | 13.97 | 20 | 0 |
| 0.01 | none | maker | 18198.73 | 14.00 | 20 | 0 |
| 0.005 | 0p5 | taker | 998.74 | 3.71 | 20 | 0 |
| 0.005 | 0p5 | maker | 1456.90 | 3.88 | 20 | 0 |
| 0.005 | 1p0 | taker | 1001.87 | 5.27 | 20 | 0 |
| 0.005 | 1p0 | maker | 2917.35 | 5.40 | 20 | 0 |
| 0.005 | 2p0 | taker | 1859.87 | 7.20 | 20 | 0 |
| 0.005 | 2p0 | maker | 5845.77 | 7.24 | 20 | 0 |
| 0.005 | none | taker | 3811.02 | 10.46 | 20 | 0 |
| 0.005 | none | maker | 10558.82 | 10.47 | 20 | 0 |
| 0.001 | 0p5 | taker | 965.74 | 1.96 | 20 | 0 |
| 0.001 | 0p5 | maker | 1085.74 | 1.98 | 20 | 0 |
| 0.001 | 1p0 | taker | 1039.31 | 2.39 | 20 | 0 |
| 0.001 | 1p0 | maker | 1321.10 | 2.42 | 20 | 0 |
| 0.001 | 2p0 | taker | 1208.52 | 2.97 | 20 | 0 |
| 0.001 | 2p0 | maker | 1597.54 | 2.99 | 20 | 0 |
| 0.001 | none | taker | 1697.95 | 4.58 | 20 | 0 |
| 0.001 | none | maker | 2175.39 | 4.56 | 20 | 0 |

### Liquidation events, per run
none, in any of the 24 runs.

### Splits: top/bottom 10 coins (net of trades involving the coin, each trade counted for both coins) and pairs (one run per q, stop=none, fee=maker; see the full section file for all 24)
**q0.01_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 2582.71 |
| YZY | 1996.65 |
| TNSR | 1198.94 |
| NOT | 1159.20 |
| BOME | 1036.44 |
| MEW | 919.42 |
| RSR | 919.33 |
| FTT | 839.77 |
| USUAL | 664.87 |
| MAVIA | 638.84 |
**q0.01_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| AVNT | -347.70 |
| SAGA | -368.42 |
| HYPER | -369.29 |
| HYPE | -380.32 |
| WCT | -383.57 |
| COMP | -384.17 |
| KAS | -408.03 |
| MEGA | -440.76 |
| ZK | -460.97 |
| TRX | -498.88 |
**q0.01_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| GRASS/YZY | 143.59 |
| HYPE/ONDO | 131.48 |
| YZY/ZETA | 129.37 |
| MAVIA/YZY | 120.30 |
| CFX/SEI | 114.54 |
| NOT/ORDI | 110.58 |
| MAV/ZEREBRO | 107.96 |
| BCH/TNSR | 100.35 |
| MORPHO/UNI | 99.21 |
| APT/HMSTR | 96.15 |
**q0.01_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| MON/PENGU | -158.74 |
| 2Z/DASH | -165.19 |
| BCH/SOL | -167.57 |
| ETHFI/XLM | -174.18 |
| NEAR/TRX | -195.20 |
| GMX/RESOLV | -201.33 |
| PUMP/TRX | -202.35 |
| ADA/VVV | -209.91 |
| CFX/KAITO | -298.30 |
| HYPER/SAGA | -328.73 |

**q0.005_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 2074.14 |
| YZY | 1365.69 |
| BOME | 661.63 |
| TNSR | 563.53 |
| MAVIA | 559.02 |
| FTT | 535.30 |
| MEW | 518.74 |
| NOT | 509.87 |
| NEO | 360.87 |
| NIL | 348.45 |
**q0.005_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| JUP | -177.03 |
| APE | -182.59 |
| CFX | -184.02 |
| DOGE | -199.68 |
| ZK | -200.43 |
| HYPER | -218.64 |
| KAITO | -237.95 |
| INIT | -244.52 |
| TRX | -315.30 |
| SAGA | -332.86 |
**q0.005_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| GRASS/YZY | 92.37 |
| MAVIA/YZY | 85.85 |
| YZY/ZRO | 80.41 |
| YZY/ZETA | 76.79 |
| HMSTR/NEO | 75.76 |
| CFX/SEI | 67.25 |
| NOT/ORDI | 65.82 |
| YZY/kSHIB | 62.05 |
| BANANA/BOME | 58.16 |
| ADA/LTC | 57.33 |
**q0.005_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| MORPHO/S | -92.67 |
| MON/PENGU | -94.25 |
| IOTA/PYTH | -100.90 |
| NEAR/TRX | -122.83 |
| GMX/RESOLV | -124.78 |
| APE/ZK | -126.19 |
| PUMP/TRX | -129.59 |
| ORDI/ZK | -180.43 |
| CFX/KAITO | -191.68 |
| HYPER/SAGA | -230.00 |

**q0.001_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 441.38 |
| YZY | 228.67 |
| NOT | 102.88 |
| MEGA | 99.02 |
| BOME | 86.55 |
| FOGO | 84.36 |
| MAVIA | 75.19 |
| TST | 58.09 |
| MEW | 50.11 |
| ARK | 44.47 |
**q0.001_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| DYM | -33.96 |
| LTC | -34.90 |
| VINE | -37.55 |
| MORPHO | -39.33 |
| ZK | -40.98 |
| INIT | -41.44 |
| 0G | -43.40 |
| FARTCOIN | -54.77 |
| HYPE | -74.10 |
| XLM | -78.98 |
**q0.001_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| HMSTR/TST | 26.71 |
| FOGO/MAVIA | 23.17 |
| MAVIA/YZY | 22.97 |
| HMSTR/MANTA | 16.53 |
| MELANIA/TST | 16.23 |
| HMSTR/NEO | 15.20 |
| JUP/TST | 14.26 |
| HMSTR/MEGA | 13.72 |
| HMSTR/MOODENG | 13.56 |
| DOGE/HMSTR | 13.56 |
**q0.001_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| BOME/INIT | -22.41 |
| GRASS/PEOPLE | -23.21 |
| DOOD/INIT | -23.52 |
| CFX/KAITO | -25.50 |
| TRB/XLM | -26.69 |
| MORPHO/S | -30.04 |
| 0G/HMSTR | -37.46 |
| ORDI/ZK | -40.99 |
| ETHFI/XLM | -43.17 |
| FARTCOIN/HYPE | -61.18 |

### Drawdown and distance to liquidation, per run
| q | stop | fee | max_dd_usd | max_dd_pct | dd_start | dd_bottom | dd_recovery | longest_underwater_days | min_dist_ratio | median_dist_ratio | date_of_min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -869.27 | -0.8693 | 2025-12-20 | 2026-07-11 | None | 203 | 2.1086 | 4.3855 | 2025-12-28 |
| 0.01 | 0p5 | maker | -244.35 | -0.1683 | 2026-05-04 | 2026-07-12 | None | 71 | 2.0281 | 3.2225 | 2026-04-28 |
| 0.01 | 1p0 | taker | -729.10 | -0.7291 | 2025-12-20 | 2026-07-12 | None | 204 | 2.0438 | 2.6977 | 2026-02-17 |
| 0.01 | 1p0 | maker | -515.26 | -0.1275 | 2026-06-29 | 2026-07-12 | None | 42 | 2.0312 | 2.5449 | 2026-03-27 |
| 0.01 | 2p0 | taker | -745.38 | -0.3969 | 2026-05-06 | 2026-07-12 | None | 67 | 2.0177 | 2.3890 | 2026-03-19 |
| 0.01 | 2p0 | maker | -993.56 | -0.0968 | 2026-06-29 | 2026-07-12 | None | 15 | 2.0211 | 2.3736 | 2026-03-19 |
| 0.01 | none | taker | -432.70 | -0.1627 | 2026-05-04 | 2026-05-09 | 2026-06-06 | 32 | 1.9770 | 2.2901 | 2026-04-18 |
| 0.01 | none | maker | -1089.40 | -0.1749 | 2026-07-09 | 2026-07-12 | None | 10 | 1.9759 | 2.2730 | 2026-04-18 |
| 0.005 | 0p5 | taker | -717.71 | -0.7177 | 2025-12-20 | 2026-07-11 | None | 203 | 2.1341 | 6.0537 | 2026-01-02 |
| 0.005 | 0p5 | maker | -145.78 | -0.1211 | 2026-05-04 | 2026-05-18 | None | 74 | 2.0296 | 5.7416 | 2026-03-27 |
| 0.005 | 1p0 | taker | -383.75 | -0.3838 | 2025-12-20 | 2026-07-12 | None | 204 | 2.0525 | 4.5704 | 2026-03-27 |
| 0.005 | 1p0 | maker | -196.08 | -0.0723 | 2026-05-04 | 2026-05-18 | 2026-06-20 | 46 | 2.0181 | 4.4075 | 2026-03-27 |
| 0.005 | 2p0 | taker | -359.96 | -0.1926 | 2026-05-04 | 2026-07-12 | None | 69 | 2.0319 | 3.4959 | 2026-03-19 |
| 0.005 | 2p0 | maker | -258.92 | -0.0805 | 2026-05-04 | 2026-05-15 | 2026-05-21 | 16 | 2.0384 | 3.5222 | 2026-03-19 |
| 0.005 | none | taker | -529.94 | -0.1618 | 2026-05-04 | 2026-05-09 | 2026-06-07 | 33 | 2.0326 | 2.4922 | 2026-03-19 |
| 0.005 | none | maker | -936.00 | -0.1370 | 2026-05-04 | 2026-05-09 | 2026-05-21 | 16 | 2.0348 | 2.4982 | 2026-03-19 |
| 0.001 | 0p5 | taker | -138.74 | -0.1387 | 2025-12-20 | 2026-04-17 | None | 203 | 2.1324 | 16.8097 | 2026-03-27 |
| 0.001 | 0p5 | maker | -45.74 | -0.0363 | 2026-05-08 | 2026-05-18 | None | 69 | 2.0196 | 16.8111 | 2026-03-27 |
| 0.001 | 1p0 | taker | -100.31 | -0.0885 | 2026-05-04 | 2026-07-11 | None | 119 | 2.0222 | 14.1196 | 2026-03-27 |
| 0.001 | 1p0 | maker | -44.26 | -0.0297 | 2026-05-08 | 2026-05-18 | 2026-06-25 | 47 | 2.0236 | 14.1218 | 2026-03-27 |
| 0.001 | 2p0 | taker | -97.48 | -0.0751 | 2026-05-04 | 2026-07-11 | None | 68 | 2.0222 | 11.9673 | 2026-03-27 |
| 0.001 | 2p0 | maker | -79.35 | -0.0449 | 2026-06-28 | 2026-07-11 | None | 27 | 2.0193 | 11.9704 | 2026-04-22 |
| 0.001 | none | taker | -133.46 | -0.1140 | 2026-06-28 | 2026-07-11 | None | 47 | 2.0179 | 8.9403 | 2026-03-27 |
| 0.001 | none | maker | -132.06 | -0.1098 | 2026-06-28 | 2026-07-11 | None | 40 | 2.0197 | 8.9428 | 2026-03-27 |

### Monthly (fold) total P&L, per run
All 7 test blocks start/end exactly at 00:00:00 UTC (not mid-day). "outside" is the exit spill after fold 7's nominal end; sum(fold totals) + outside reconciles to final_equity - start to 1e-6 (asserted in the generator).

**q0.01_stop0p5_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -484.86 | -0.4849 |
| 2 | 30 | -215.06 | -0.4175 |
| 3 | 30 | -26.79 | -0.0893 |
| 4 | 30 | -58.93 | -0.2156 |
| 5 | 30 | -36.80 | -0.1717 |
| 6 | 30 | -28.48 | -0.1604 |
| 7 | 23 | -18.35 | -0.1231 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop0p5_feemaker** (n_months_positive=3/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -24.56 | -0.0246 |
| 2 | 30 | 17.91 | 0.0184 |
| 3 | 30 | 4.76 | 0.0048 |
| 4 | 30 | -27.20 | -0.0272 |
| 5 | 30 | 408.37 | 0.4206 |
| 6 | 30 | -84.09 | -0.0610 |
| 7 | 23 | -86.59 | -0.0669 |
| outside | 1 | -1.24 | n/a |

**q0.01_stop1p0_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -271.06 | -0.2711 |
| 2 | 30 | -115.23 | -0.1581 |
| 3 | 30 | -50.55 | -0.0824 |
| 4 | 30 | -125.51 | -0.2229 |
| 5 | 30 | -14.07 | -0.0321 |
| 6 | 30 | -74.72 | -0.1764 |
| 7 | 23 | -77.68 | -0.2227 |
| outside | 1 | -0.27 | n/a |

**q0.01_stop1p0_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 286.12 | 0.2861 |
| 2 | 30 | 492.55 | 0.3830 |
| 3 | 30 | 137.62 | 0.0774 |
| 4 | 30 | 172.64 | 0.0901 |
| 5 | 30 | 1376.39 | 0.6589 |
| 6 | 30 | 53.57 | 0.0155 |
| 7 | 23 | 15.86 | 0.0045 |
| outside | 1 | -9.56 | n/a |

**q0.01_stop2p0_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 30.95 | 0.0310 |
| 2 | 30 | 235.46 | 0.2284 |
| 3 | 30 | 37.68 | 0.0298 |
| 4 | 30 | -175.60 | -0.1347 |
| 5 | 30 | 474.05 | 0.4201 |
| 6 | 30 | -193.02 | -0.1204 |
| 7 | 23 | -272.47 | -0.1933 |
| outside | 1 | -4.52 | n/a |

**q0.01_stop2p0_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 638.01 | 0.6380 |
| 2 | 30 | 1332.80 | 0.8137 |
| 3 | 30 | 518.52 | 0.1745 |
| 4 | 30 | 557.50 | 0.1598 |
| 5 | 30 | 4360.97 | 1.0776 |
| 6 | 30 | 766.64 | 0.0912 |
| 7 | 23 | 130.88 | 0.0143 |
| outside | 1 | -34.86 | n/a |

**q0.01_stopnone_feetaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 240.88 | 0.2409 |
| 2 | 30 | 515.89 | 0.4157 |
| 3 | 30 | 159.68 | 0.0909 |
| 4 | 30 | 433.61 | 0.2263 |
| 5 | 30 | 1178.73 | 0.5016 |
| 6 | 30 | 311.31 | 0.0882 |
| 7 | 23 | 203.56 | 0.0530 |
| outside | 1 | -7.61 | n/a |

**q0.01_stopnone_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 690.27 | 0.6903 |
| 2 | 30 | 1338.18 | 0.7917 |
| 3 | 30 | 699.90 | 0.2311 |
| 4 | 30 | 1815.65 | 0.4870 |
| 5 | 30 | 5153.12 | 0.9295 |
| 6 | 30 | 3164.84 | 0.2959 |
| 7 | 23 | 3113.87 | 0.2246 |
| outside | 1 | -39.91 | n/a |

**q0.005_stop0p5_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -338.24 | -0.3382 |
| 2 | 30 | -175.13 | -0.2646 |
| 3 | 30 | -26.93 | -0.0553 |
| 4 | 30 | -76.82 | -0.1671 |
| 5 | 30 | -20.98 | -0.0548 |
| 6 | 30 | -31.41 | -0.0868 |
| 7 | 23 | -48.20 | -0.1458 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 19.27 | 0.0193 |
| 2 | 30 | 47.43 | 0.0465 |
| 3 | 30 | 3.94 | 0.0037 |
| 4 | 30 | -34.23 | -0.0320 |
| 5 | 30 | 342.94 | 0.3309 |
| 6 | 30 | 1.52 | 0.0011 |
| 7 | 23 | -1.18 | -0.0009 |
| outside | 1 | -0.49 | n/a |

**q0.005_stop1p0_feetaker** (n_months_positive=1/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -220.65 | -0.2207 |
| 2 | 30 | -35.72 | -0.0458 |
| 3 | 30 | -22.04 | -0.0296 |
| 4 | 30 | -62.03 | -0.0860 |
| 5 | 30 | 73.98 | 0.1122 |
| 6 | 30 | -52.23 | -0.0712 |
| 7 | 23 | -64.27 | -0.0943 |
| outside | 1 | -0.77 | n/a |

**q0.005_stop1p0_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 129.72 | 0.1297 |
| 2 | 30 | 358.85 | 0.3176 |
| 3 | 30 | 60.62 | 0.0407 |
| 4 | 30 | 110.60 | 0.0714 |
| 5 | 30 | 905.62 | 0.5456 |
| 6 | 30 | 65.84 | 0.0257 |
| 7 | 23 | 140.94 | 0.0536 |
| outside | 1 | -3.23 | n/a |

**q0.005_stop2p0_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 74.58 | 0.0746 |
| 2 | 30 | 211.99 | 0.1973 |
| 3 | 30 | 14.72 | 0.0114 |
| 4 | 30 | -105.97 | -0.0814 |
| 5 | 30 | 468.56 | 0.3920 |
| 6 | 30 | -67.69 | -0.0407 |
| 7 | 23 | -82.58 | -0.0517 |
| outside | 1 | -4.32 | n/a |

**q0.005_stop2p0_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 452.15 | 0.4522 |
| 2 | 30 | 860.68 | 0.5927 |
| 3 | 30 | 164.07 | 0.0709 |
| 4 | 30 | 214.34 | 0.0865 |
| 5 | 30 | 2238.44 | 0.8317 |
| 6 | 30 | 308.31 | 0.0625 |
| 7 | 23 | 513.99 | 0.0981 |
| outside | 1 | -15.65 | n/a |

**q0.005_stopnone_feetaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 272.23 | 0.2722 |
| 2 | 30 | 433.77 | 0.3409 |
| 3 | 30 | 89.28 | 0.0523 |
| 4 | 30 | 331.50 | 0.1846 |
| 5 | 30 | 818.13 | 0.3847 |
| 6 | 30 | 459.00 | 0.1559 |
| 7 | 23 | -11.56 | -0.0034 |
| outside | 1 | -22.68 | n/a |

**q0.005_stopnone_feemaker** (n_months_positive=7/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 554.03 | 0.5540 |
| 2 | 30 | 995.31 | 0.6405 |
| 3 | 30 | 281.05 | 0.1102 |
| 4 | 30 | 1077.30 | 0.3806 |
| 5 | 30 | 2866.03 | 0.7334 |
| 6 | 30 | 1846.28 | 0.2726 |
| 7 | 23 | 1186.33 | 0.1376 |
| outside | 1 | -56.85 | n/a |

**q0.001_stop0p5_feetaker** (n_months_positive=1/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -39.19 | -0.0392 |
| 2 | 30 | -48.73 | -0.0507 |
| 3 | 30 | -8.20 | -0.0090 |
| 4 | 30 | -39.70 | -0.0439 |
| 5 | 30 | 38.83 | 0.0449 |
| 6 | 30 | -4.75 | -0.0053 |
| 7 | 23 | -33.15 | -0.0369 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 66.11 | 0.0661 |
| 2 | 30 | 16.76 | 0.0157 |
| 3 | 30 | 6.69 | 0.0062 |
| 4 | 30 | -16.14 | -0.0148 |
| 5 | 30 | 147.03 | 0.1370 |
| 6 | 30 | 9.09 | 0.0074 |
| 7 | 23 | -3.83 | -0.0031 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feetaker** (n_months_positive=2/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -14.69 | -0.0147 |
| 2 | 30 | -10.09 | -0.0102 |
| 3 | 30 | 4.78 | 0.0049 |
| 4 | 30 | -7.99 | -0.0082 |
| 5 | 30 | 105.02 | 0.1080 |
| 6 | 30 | -6.17 | -0.0057 |
| 7 | 23 | -37.70 | -0.0352 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 91.84 | 0.0918 |
| 2 | 30 | 65.40 | 0.0599 |
| 3 | 30 | 26.69 | 0.0231 |
| 4 | 30 | 24.49 | 0.0207 |
| 5 | 30 | 243.86 | 0.2018 |
| 6 | 30 | 10.13 | 0.0070 |
| 7 | 23 | -2.76 | -0.0019 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 0.37 | 0.0004 |
| 2 | 30 | 38.86 | 0.0388 |
| 3 | 30 | 11.13 | 0.0107 |
| 4 | 30 | -8.32 | -0.0079 |
| 5 | 30 | 205.85 | 0.1975 |
| 6 | 30 | 14.52 | 0.0116 |
| 7 | 23 | -62.15 | -0.0492 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 102.06 | 0.1021 |
| 2 | 30 | 120.93 | 0.1097 |
| 3 | 30 | 35.45 | 0.0290 |
| 4 | 30 | 26.25 | 0.0209 |
| 5 | 30 | 386.76 | 0.3011 |
| 6 | 30 | 40.72 | 0.0244 |
| 7 | 23 | -25.36 | -0.0148 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 99.04 | 0.0990 |
| 2 | 30 | 120.30 | 0.1095 |
| 3 | 30 | -6.29 | -0.0052 |
| 4 | 30 | 126.11 | 0.1040 |
| 5 | 30 | 264.96 | 0.1979 |
| 6 | 30 | 53.49 | 0.0333 |
| 7 | 23 | -72.74 | -0.0439 |
| outside | 1 | 1.74 | n/a |

**q0.001_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 181.78 | 0.1818 |
| 2 | 30 | 166.62 | 0.1410 |
| 3 | 30 | 16.99 | 0.0126 |
| 4 | 30 | 184.39 | 0.1350 |
| 5 | 30 | 450.77 | 0.2909 |
| 6 | 30 | 92.80 | 0.0464 |
| 7 | 23 | -16.90 | -0.0081 |
| outside | 1 | 2.46 | n/a |

### EV check (stop=none only; fold 1 not scored, no earlier test month to fit on)
EV quintiles rank realised net monotonically (quintile 0 to 4 non-decreasing) in 0/6 tables (e.g. q0.01_feetaker: quintile 0 mean_realised_net=0.3363 is above quintile 1's 0.2034). EV here is descriptive only -- it does not rank realised net in these tables, and no claim that it predicts profit should be drawn from this table.

**q0.01_feetaker** (n_scored=11307):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 2498 | -0.0976 | 0.3363 |
| 1 | 2029 | -0.0002 | 0.2034 |
| 2 | 2503 | 0.1227 | 0.1884 |
| 3 | 2280 | 0.2009 | 0.2048 |
| 4 | 1997 | 0.4000 | 0.3078 |

**q0.01_feemaker** (n_scored=11341):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 2382 | 0.1089 | 1.4377 |
| 1 | 2694 | 0.3136 | 1.4952 |
| 2 | 1876 | 0.4339 | 0.3127 |
| 3 | 2282 | 0.5627 | 1.7777 |
| 4 | 2107 | 0.9421 | 1.5013 |

**q0.005_feetaker** (n_scored=7981):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 1756 | -0.0044 | 0.4156 |
| 1 | 1515 | 0.1084 | 0.1929 |
| 2 | 1575 | 0.1627 | 0.1061 |
| 3 | 1649 | 0.2328 | 0.2194 |
| 4 | 1486 | 0.4442 | 0.3723 |

**q0.005_feemaker** (n_scored=8014):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 1924 | 0.2403 | 1.2263 |
| 1 | 1366 | 0.3504 | 0.5510 |
| 2 | 1558 | 0.4006 | 1.1384 |
| 3 | 1589 | 0.5285 | 1.1967 |
| 4 | 1577 | 0.7710 | 0.8977 |

**q0.001_feetaker** (n_scored=2255):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 479 | 0.1101 | -0.0758 |
| 1 | 459 | 0.1569 | 0.2515 |
| 2 | 427 | 0.2244 | 0.4652 |
| 3 | 794 | 0.3538 | 0.2289 |
| 4 | 96 | 0.6128 | 0.3095 |

**q0.001_feemaker** (n_scored=2271):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 483 | 0.2184 | 0.0930 |
| 1 | 591 | 0.2775 | 0.7421 |
| 2 | 299 | 0.3570 | 0.2898 |
| 3 | 761 | 0.4625 | 0.3157 |
| 4 | 137 | 0.6783 | 0.6457 |

### cost-share diagnostic (OVERLAPPING accounts across the 24 runs, not a combined P&L)
n_trades=303,425 gross=94,314.48 fee=44,948.16 funding_net=309.54 net=49,056.78 fee_share_of_gross=0.4766

### Known gaps
- slippage excluded by the user's choice (legs are small); costs are a lower bound and results an upper bound (optimistic).
- max_leverage is today's snapshot (hindsight); limits were different in the past.
- liquidation is checked on 1-minute closes; a move inside a minute can liquidate earlier.
- maker fills are assumed to fill; in practice they may not.
- the test months were already used for the cut-off, the deep dive and the calibration: results are optimistic until the vault or paper-trading check.

### Equity curve PNGs
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feetaker_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feemaker_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feetaker_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feemaker_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feetaker_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feemaker_open20.png
Full section (all 24 runs' splits, identical per-run tables): research/dislocation_model/logs/s1_profit1_numbers_section_open20.md

## [HL-PROFIT1 taskB] |z| x p_cal descriptive grid, max_open=10, stop=none runs (DESCRIPTIVE ONLY -- no filter or rule chosen here)

distance = |z| (sigma, known at entry); probability = p_cal_10h; return per trade = net/notional; win_rate = share exit_reason==mu; profit_factor on net$.

**Any threshold read off this table needs the vault or paper-trading check before it means anything -- the test months already drove the cutoff, the deep dive and the calibration upstream of this same data.**

### Monotonicity across the 6 runs (script-counted, not eyeballed)
| measure | direction | monotone q0->q4 | top quintile has the highest value |
|---|---|---|---|
| abs_z_win_rate | decreasing q0->q4 | 2/6 | n/a |
| abs_z_mean_return | increasing q0->q4 | 0/6 | 6/6 |
| abs_z_median_return | increasing q0->q4 | 4/6 | 6/6 |
| p_cal_win_rate | increasing q0->q4 | 2/6 | n/a |
| p_cal_mean_return | increasing q0->q4 | 0/6 | 6/6 |
| p_cal_median_return | increasing q0->q4 | 0/6 | 0/6 |

### q0.01_stopnone_feetaker (n_trades=8,078)

|z| quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.519, 1.518] | 1616 | 0.7772 | 0.0003 | 0.0026 | 1.0901 |
| 1 | [1.518, 1.829] | 1615 | 0.7319 | 0.0006 | 0.0032 | 1.1296 |
| 2 | [1.829, 2.131] | 1616 | 0.7147 | 0.0009 | 0.0037 | 1.2746 |
| 3 | [2.131, 2.563] | 1615 | 0.6916 | 0.0006 | 0.0040 | 1.1015 |
| 4 | [2.563, 8.108] | 1616 | 0.6170 | 0.0013 | 0.0050 | 1.2293 |

p_cal_10h quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.6250, 0.6559] | 1785 | 0.6706 | 0.0007 | 0.0034 | 1.1591 |
| 1 | [0.6559, 0.6832] | 1636 | 0.6993 | 0.0007 | 0.0035 | 1.2090 |
| 2 | [0.6832, 0.6953] | 1474 | 0.7130 | 0.0008 | 0.0035 | 1.1907 |
| 3 | [0.6953, 0.7177] | 1655 | 0.7057 | 0.0006 | 0.0034 | 1.1179 |
| 4 | [0.7177, 0.8966] | 1528 | 0.7507 | 0.0010 | 0.0035 | 1.1766 |

5x5 grid (|z| quintile x p_cal quintile):
| |z| q \ p_cal q | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | n=375 wr=0.76 mret=0.000 pf=1.18 | n=374 wr=0.77 mret=0.000 pf=1.10 | n=298 wr=0.78 mret=0.000 pf=1.06 | n=317 wr=0.78 mret=-0.000 pf=1.00 | n=252 wr=0.81 mret=0.001 pf=1.09 |
| 1 | n=370 wr=0.75 mret=0.001 pf=1.46 | n=332 wr=0.73 mret=0.001 pf=1.16 | n=292 wr=0.72 mret=0.000 pf=1.02 | n=315 wr=0.70 mret=-0.000 pf=0.92 | n=306 wr=0.77 mret=0.001 pf=1.03 |
| 2 | n=328 wr=0.69 mret=0.001 pf=1.33 | n=319 wr=0.70 mret=0.001 pf=1.14 | n=302 wr=0.69 mret=0.000 pf=1.06 | n=335 wr=0.74 mret=0.002 pf=1.81 | n=332 wr=0.76 mret=0.001 pf=1.17 |
| 3 | n=375 wr=0.60 mret=0.000 pf=0.94 | n=315 wr=0.68 mret=0.000 pf=1.16 | n=289 wr=0.71 mret=0.001 pf=1.47 | n=324 wr=0.72 mret=0.000 pf=0.99 | n=312 wr=0.77 mret=0.001 pf=1.18 |
| 4 | n=337 wr=0.55 mret=0.001 pf=1.09 | n=296 wr=0.61 mret=0.002 pf=1.43 | n=293 wr=0.67 mret=0.002 pf=1.32 | n=364 wr=0.60 mret=0.001 pf=1.10 | n=326 wr=0.67 mret=0.002 pf=1.33 |

### q0.01_stopnone_feemaker (n_trades=8,069)

|z| quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.519, 1.513] | 1614 | 0.7844 | 0.0010 | 0.0032 | 1.3599 |
| 1 | [1.513, 1.822] | 1614 | 0.7274 | 0.0013 | 0.0038 | 1.4006 |
| 2 | [1.822, 2.126] | 1613 | 0.7241 | 0.0016 | 0.0043 | 1.5207 |
| 3 | [2.126, 2.547] | 1614 | 0.6952 | 0.0012 | 0.0046 | 1.2688 |
| 4 | [2.547, 8.108] | 1614 | 0.6097 | 0.0017 | 0.0055 | 1.3418 |

p_cal_10h quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.6250, 0.6559] | 1795 | 0.6813 | 0.0014 | 0.0041 | 1.3942 |
| 1 | [0.6559, 0.6832] | 1640 | 0.7024 | 0.0013 | 0.0041 | 1.4236 |
| 2 | [0.6832, 0.6953] | 1474 | 0.7056 | 0.0012 | 0.0040 | 1.3527 |
| 3 | [0.6953, 0.7177] | 1646 | 0.7047 | 0.0013 | 0.0040 | 1.3203 |
| 4 | [0.7177, 1.0000] | 1514 | 0.7523 | 0.0015 | 0.0040 | 1.3234 |

5x5 grid (|z| quintile x p_cal quintile):
| |z| q \ p_cal q | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | n=372 wr=0.78 mret=0.001 pf=1.57 | n=372 wr=0.77 mret=0.001 pf=1.36 | n=296 wr=0.77 mret=0.001 pf=1.23 | n=327 wr=0.77 mret=0.001 pf=1.20 | n=247 wr=0.83 mret=0.002 pf=1.35 |
| 1 | n=392 wr=0.74 mret=0.002 pf=1.78 | n=330 wr=0.73 mret=0.001 pf=1.54 | n=295 wr=0.72 mret=0.001 pf=1.28 | n=308 wr=0.68 mret=0.001 pf=1.15 | n=289 wr=0.76 mret=0.001 pf=1.09 |
| 2 | n=329 wr=0.70 mret=0.002 pf=1.65 | n=331 wr=0.71 mret=0.002 pf=1.37 | n=297 wr=0.69 mret=0.001 pf=1.18 | n=319 wr=0.75 mret=0.002 pf=2.18 | n=337 wr=0.77 mret=0.002 pf=1.42 |
| 3 | n=367 wr=0.63 mret=0.001 pf=1.14 | n=322 wr=0.67 mret=0.000 pf=1.27 | n=291 wr=0.70 mret=0.002 pf=1.83 | n=325 wr=0.71 mret=0.001 pf=1.20 | n=309 wr=0.77 mret=0.001 pf=1.22 |
| 4 | n=335 wr=0.54 mret=0.001 pf=1.20 | n=285 wr=0.60 mret=0.002 pf=1.59 | n=295 wr=0.64 mret=0.002 pf=1.34 | n=367 wr=0.62 mret=0.002 pf=1.22 | n=332 wr=0.65 mret=0.002 pf=1.51 |

### q0.005_stopnone_feetaker (n_trades=6,587)

|z| quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.519, 1.528] | 1318 | 0.7914 | 0.0006 | 0.0026 | 1.2022 |
| 1 | [1.528, 1.837] | 1317 | 0.7304 | 0.0005 | 0.0032 | 1.0779 |
| 2 | [1.837, 2.138] | 1317 | 0.7365 | 0.0011 | 0.0038 | 1.3484 |
| 3 | [2.138, 2.578] | 1317 | 0.6940 | 0.0001 | 0.0039 | 1.0057 |
| 4 | [2.578, 7.511] | 1318 | 0.6297 | 0.0016 | 0.0050 | 1.2655 |

p_cal_10h quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.6487, 0.6806] | 1333 | 0.6999 | 0.0007 | 0.0034 | 1.1898 |
| 1 | [0.6806, 0.6953] | 1533 | 0.7032 | 0.0006 | 0.0034 | 1.1393 |
| 2 | [0.6953, 0.7026] | 1281 | 0.7034 | 0.0007 | 0.0036 | 1.1385 |
| 3 | [0.7026, 0.7350] | 1147 | 0.7245 | 0.0006 | 0.0033 | 1.1072 |
| 4 | [0.7350, 0.8966] | 1293 | 0.7548 | 0.0013 | 0.0036 | 1.3225 |

5x5 grid (|z| quintile x p_cal quintile):
| |z| q \ p_cal q | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | n=315 wr=0.79 mret=0.001 pf=1.42 | n=311 wr=0.80 mret=0.001 pf=1.30 | n=260 wr=0.73 mret=-0.001 pf=0.73 | n=203 wr=0.82 mret=0.000 pf=1.21 | n=229 wr=0.83 mret=0.002 pf=1.58 |
| 1 | n=275 wr=0.75 mret=0.001 pf=1.07 | n=317 wr=0.71 mret=-0.000 pf=0.95 | n=263 wr=0.71 mret=0.000 pf=1.05 | n=191 wr=0.70 mret=-0.000 pf=0.95 | n=271 wr=0.79 mret=0.002 pf=1.55 |
| 2 | n=245 wr=0.71 mret=0.001 pf=1.36 | n=301 wr=0.66 mret=-0.000 pf=0.92 | n=250 wr=0.73 mret=0.002 pf=1.62 | n=255 wr=0.80 mret=0.002 pf=1.77 | n=266 wr=0.80 mret=0.002 pf=1.43 |
| 3 | n=258 wr=0.65 mret=-0.000 pf=0.95 | n=304 wr=0.68 mret=0.001 pf=1.16 | n=238 wr=0.72 mret=0.000 pf=1.00 | n=250 wr=0.70 mret=0.000 pf=0.94 | n=267 wr=0.72 mret=0.000 pf=1.00 |
| 4 | n=240 wr=0.57 mret=0.001 pf=1.31 | n=300 wr=0.67 mret=0.002 pf=1.38 | n=270 wr=0.63 mret=0.002 pf=1.39 | n=248 wr=0.61 mret=0.000 pf=0.98 | n=260 wr=0.65 mret=0.002 pf=1.34 |

### q0.005_stopnone_feemaker (n_trades=6,595)

|z| quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.519, 1.534] | 1319 | 0.7870 | 0.0012 | 0.0032 | 1.4186 |
| 1 | [1.534, 1.842] | 1319 | 0.7316 | 0.0009 | 0.0037 | 1.2175 |
| 2 | [1.842, 2.142] | 1319 | 0.7407 | 0.0019 | 0.0044 | 1.7588 |
| 3 | [2.142, 2.581] | 1319 | 0.7066 | 0.0009 | 0.0046 | 1.1774 |
| 4 | [2.581, 7.511] | 1319 | 0.6323 | 0.0024 | 0.0056 | 1.5044 |

p_cal_10h quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.6487, 0.6806] | 1335 | 0.6981 | 0.0011 | 0.0040 | 1.3464 |
| 1 | [0.6806, 0.6953] | 1535 | 0.7049 | 0.0013 | 0.0041 | 1.4069 |
| 2 | [0.6953, 0.7026] | 1272 | 0.7052 | 0.0015 | 0.0042 | 1.4296 |
| 3 | [0.7026, 0.7350] | 1150 | 0.7304 | 0.0013 | 0.0039 | 1.2999 |
| 4 | [0.7350, 1.0000] | 1303 | 0.7636 | 0.0020 | 0.0042 | 1.5957 |

5x5 grid (|z| quintile x p_cal quintile):
| |z| q \ p_cal q | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | n=317 wr=0.78 mret=0.001 pf=1.61 | n=310 wr=0.79 mret=0.001 pf=1.46 | n=261 wr=0.74 mret=0.000 pf=0.94 | n=198 wr=0.83 mret=0.001 pf=1.44 | n=233 wr=0.82 mret=0.002 pf=1.67 |
| 1 | n=276 wr=0.74 mret=0.001 pf=1.26 | n=321 wr=0.70 mret=0.000 pf=1.14 | n=254 wr=0.71 mret=0.000 pf=1.13 | n=197 wr=0.70 mret=0.000 pf=1.01 | n=271 wr=0.80 mret=0.002 pf=1.80 |
| 2 | n=243 wr=0.72 mret=0.002 pf=1.78 | n=303 wr=0.68 mret=0.001 pf=1.48 | n=247 wr=0.72 mret=0.002 pf=2.20 | n=261 wr=0.79 mret=0.003 pf=1.88 | n=265 wr=0.80 mret=0.002 pf=1.66 |
| 3 | n=259 wr=0.64 mret=-0.001 pf=0.88 | n=298 wr=0.69 mret=0.001 pf=1.41 | n=235 wr=0.75 mret=0.002 pf=1.70 | n=250 wr=0.73 mret=0.001 pf=1.21 | n=277 wr=0.73 mret=0.001 pf=1.19 |
| 4 | n=240 wr=0.58 mret=0.002 pf=1.64 | n=303 wr=0.67 mret=0.003 pf=1.55 | n=275 wr=0.62 mret=0.003 pf=1.50 | n=244 wr=0.61 mret=0.001 pf=1.18 | n=257 wr=0.67 mret=0.003 pf=1.85 |

### q0.001_stopnone_feetaker (n_trades=2,573)

|z| quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.519, 1.554] | 515 | 0.8078 | 0.0009 | 0.0025 | 1.2244 |
| 1 | [1.554, 1.862] | 514 | 0.7607 | 0.0013 | 0.0033 | 1.3258 |
| 2 | [1.862, 2.150] | 515 | 0.7845 | 0.0017 | 0.0041 | 1.5323 |
| 3 | [2.150, 2.589] | 514 | 0.7160 | 0.0003 | 0.0039 | 1.0213 |
| 4 | [2.589, 7.473] | 515 | 0.6505 | 0.0018 | 0.0053 | 1.3267 |

p_cal_10h quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.6962, 0.7193] | 615 | 0.7268 | 0.0006 | 0.0033 | 1.0740 |
| 1 | [0.7193, 0.7398] | 435 | 0.7747 | 0.0014 | 0.0035 | 1.3537 |
| 2 | [0.7398, 0.7685] | 730 | 0.7247 | 0.0014 | 0.0035 | 1.3608 |
| 3 | [0.7685, 0.7743] | 468 | 0.7479 | 0.0007 | 0.0042 | 1.2395 |
| 4 | [0.7743, 0.8966] | 325 | 0.7723 | 0.0023 | 0.0037 | 1.4581 |

5x5 grid (|z| quintile x p_cal quintile):
| |z| q \ p_cal q | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | n=133 wr=0.83 mret=0.001 pf=1.38 | n=77 wr=0.81 mret=0.000 pf=0.82 | n=142 wr=0.80 mret=0.001 pf=1.30 | n=102 wr=0.75 mret=-0.001 pf=0.82 | n=61 wr=0.89 mret=0.004 pf=3.67 |
| 1 | n=112 wr=0.71 mret=-0.000 pf=0.98 | n=82 wr=0.76 mret=-0.000 pf=0.87 | n=137 wr=0.81 mret=0.003 pf=2.73 | n=99 wr=0.74 mret=0.001 pf=1.68 | n=84 wr=0.79 mret=0.002 pf=1.20 |
| 2 | n=118 wr=0.75 mret=0.002 pf=1.41 | n=100 wr=0.84 mret=0.002 pf=1.51 | n=144 wr=0.80 mret=0.003 pf=2.15 | n=89 wr=0.80 mret=0.001 pf=1.43 | n=64 wr=0.72 mret=0.000 pf=0.98 |
| 3 | n=124 wr=0.70 mret=-0.001 pf=0.83 | n=95 wr=0.74 mret=0.002 pf=1.63 | n=150 wr=0.65 mret=-0.001 pf=0.73 | n=92 wr=0.78 mret=0.001 pf=1.38 | n=53 wr=0.79 mret=0.002 pf=1.38 |
| 4 | n=128 wr=0.64 mret=0.001 pf=1.06 | n=81 wr=0.73 mret=0.003 pf=1.99 | n=157 wr=0.59 mret=0.002 pf=1.33 | n=86 wr=0.67 mret=0.000 pf=1.16 | n=63 wr=0.68 mret=0.004 pf=1.54 |

### q0.001_stopnone_feemaker (n_trades=2,583)

|z| quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.519, 1.557] | 517 | 0.8085 | 0.0016 | 0.0032 | 1.4810 |
| 1 | [1.557, 1.863] | 516 | 0.7713 | 0.0020 | 0.0039 | 1.6115 |
| 2 | [1.863, 2.152] | 517 | 0.7756 | 0.0021 | 0.0046 | 1.7125 |
| 3 | [2.152, 2.583] | 516 | 0.7093 | 0.0009 | 0.0045 | 1.1581 |
| 4 | [2.583, 7.473] | 517 | 0.6596 | 0.0027 | 0.0060 | 1.5212 |

p_cal_10h quintiles:
| quintile | range | n | win_rate | mean_return | median_return | profit_factor |
|---|---|---|---|---|---|---|
| 0 | [0.6962, 0.7193] | 620 | 0.7258 | 0.0011 | 0.0039 | 1.2053 |
| 1 | [0.7193, 0.7398] | 434 | 0.7742 | 0.0020 | 0.0041 | 1.5351 |
| 2 | [0.7398, 0.7685] | 733 | 0.7312 | 0.0022 | 0.0041 | 1.6506 |
| 3 | [0.7685, 0.7743] | 463 | 0.7473 | 0.0015 | 0.0048 | 1.4987 |
| 4 | [0.7743, 0.8966] | 333 | 0.7688 | 0.0029 | 0.0042 | 1.7215 |

5x5 grid (|z| quintile x p_cal quintile):
| |z| q \ p_cal q | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | n=134 wr=0.84 mret=0.001 pf=1.83 | n=77 wr=0.81 mret=0.001 pf=0.97 | n=147 wr=0.79 mret=0.002 pf=1.39 | n=99 wr=0.74 mret=0.000 pf=1.04 | n=60 wr=0.90 mret=0.005 pf=5.98 |
| 1 | n=111 wr=0.71 mret=0.001 pf=1.20 | n=80 wr=0.76 mret=0.000 pf=1.03 | n=139 wr=0.83 mret=0.004 pf=4.11 | n=102 wr=0.73 mret=0.002 pf=1.76 | n=84 wr=0.81 mret=0.003 pf=1.63 |
| 2 | n=121 wr=0.74 mret=0.002 pf=1.48 | n=100 wr=0.84 mret=0.002 pf=1.75 | n=143 wr=0.79 mret=0.003 pf=2.40 | n=88 wr=0.77 mret=0.001 pf=1.35 | n=65 wr=0.71 mret=0.002 pf=1.64 |
| 3 | n=124 wr=0.69 mret=-0.000 pf=0.89 | n=96 wr=0.73 mret=0.002 pf=1.77 | n=148 wr=0.64 mret=-0.001 pf=0.88 | n=91 wr=0.78 mret=0.002 pf=1.71 | n=57 wr=0.77 mret=0.002 pf=1.40 |
| 4 | n=130 wr=0.63 mret=0.001 pf=1.12 | n=81 wr=0.73 mret=0.004 pf=2.18 | n=156 wr=0.62 mret=0.003 pf=1.66 | n=83 wr=0.72 mret=0.003 pf=1.70 | n=67 wr=0.66 mret=0.003 pf=1.39 |

Full section (this file, all 6 runs' tables): research/dislocation_model/logs/s1_profit1_taskb_section.md

## [HL-PROFIT1 z3_open10] Portfolio backtest, S1's live picks, build2 d3/asm price, slippage_spread_share=0.0, max_open=10 min_abs_z=3.0

Runs ending above the $1000 start: 19/24.

| q | stop | fee | final_equity | total_return | n_trades | win_rate | profit_factor | sharpe | sortino | max_dd_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 737.87 | -0.2621 | 3,518 | 0.1970 | 0.8163 | -3.817 | -5.064 | -0.2621 |
| 0.01 | 0p5 | maker | 1061.80 | 0.0618 | 3,586 | 0.1960 | 1.0435 | 0.849 | 1.381 | -0.0889 |
| 0.01 | 1p0 | taker | 850.88 | -0.1491 | 3,463 | 0.2844 | 0.9233 | -1.683 | -2.406 | -0.1626 |
| 0.01 | 1p0 | maker | 1213.24 | 0.2132 | 3,521 | 0.2846 | 1.1038 | 2.171 | 3.756 | -0.0748 |
| 0.01 | 2p0 | taker | 927.76 | -0.0722 | 3,276 | 0.3910 | 0.9717 | -0.538 | -0.833 | -0.1369 |
| 0.01 | 2p0 | maker | 1308.40 | 0.3084 | 3,294 | 0.3931 | 1.1099 | 2.369 | 4.248 | -0.0775 |
| 0.01 | none | taker | 1630.90 | 0.6309 | 2,569 | 0.5578 | 1.2164 | 3.079 | 5.146 | -0.0936 |
| 0.01 | none | maker | 2241.61 | 1.2416 | 2,585 | 0.5617 | 1.3753 | 4.838 | 8.829 | -0.0744 |
| 0.005 | 0p5 | taker | 941.85 | -0.0581 | 1,829 | 0.2132 | 0.9261 | -1.070 | -1.640 | -0.0897 |
| 0.005 | 0p5 | maker | 1129.26 | 0.1293 | 1,847 | 0.2128 | 1.1819 | 2.341 | 4.392 | -0.0382 |
| 0.005 | 1p0 | taker | 1066.38 | 0.0664 | 1,834 | 0.3086 | 1.0622 | 1.087 | 1.623 | -0.0575 |
| 0.005 | 1p0 | maker | 1299.70 | 0.2997 | 1,852 | 0.3110 | 1.2899 | 4.254 | 8.483 | -0.0286 |
| 0.005 | 2p0 | taker | 1139.55 | 0.1396 | 1,798 | 0.4171 | 1.0993 | 1.572 | 1.922 | -0.0547 |
| 0.005 | 2p0 | maker | 1394.95 | 0.3950 | 1,816 | 0.4185 | 1.2758 | 3.887 | 5.454 | -0.0417 |
| 0.005 | none | taker | 1456.85 | 0.4569 | 1,554 | 0.5656 | 1.2946 | 2.981 | 3.814 | -0.1206 |
| 0.005 | none | maker | 1765.32 | 0.7653 | 1,568 | 0.5702 | 1.4688 | 4.297 | 5.696 | -0.1062 |
| 0.001 | 0p5 | taker | 990.65 | -0.0093 | 397 | 0.2116 | 0.9454 | -0.352 | -0.472 | -0.0368 |
| 0.001 | 0p5 | maker | 1031.69 | 0.0317 | 397 | 0.2116 | 1.2227 | 1.277 | 1.988 | -0.0218 |
| 0.001 | 1p0 | taker | 1035.71 | 0.0357 | 395 | 0.3139 | 1.1660 | 1.071 | 1.263 | -0.0203 |
| 0.001 | 1p0 | maker | 1077.18 | 0.0772 | 395 | 0.3139 | 1.4024 | 2.228 | 2.785 | -0.0161 |
| 0.001 | 2p0 | taker | 1043.95 | 0.0439 | 394 | 0.4213 | 1.1563 | 0.995 | 0.791 | -0.0376 |
| 0.001 | 2p0 | maker | 1082.77 | 0.0828 | 395 | 0.4177 | 1.3135 | 1.795 | 1.430 | -0.0366 |
| 0.001 | none | taker | 1153.89 | 0.1539 | 383 | 0.6057 | 1.4530 | 2.758 | 2.875 | -0.0450 |
| 0.001 | none | maker | 1194.58 | 0.1946 | 384 | 0.6016 | 1.5825 | 3.349 | 3.535 | -0.0396 |

### Costs (USD and share of gross), per run
| q | stop | fee | gross | fee | fee_share | slippage | slip_share | funding_paid | fund_paid_share | funding_received | fund_recv_share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 204.93 | 467.93 | 2.2834 | 0.00 | 0.0000 | 6.11 | 0.0298 | 6.98 | 0.0340 |
| 0.01 | 0p5 | maker | 251.20 | 190.35 | 0.7578 | 0.00 | 0.0000 | 7.47 | 0.0297 | 8.43 | 0.0336 |
| 0.01 | 1p0 | taker | 348.32 | 497.39 | 1.4280 | 0.00 | 0.0000 | 12.23 | 0.0351 | 12.18 | 0.0350 |
| 0.01 | 1p0 | maker | 415.02 | 201.76 | 0.4861 | 0.00 | 0.0000 | 15.05 | 0.0363 | 15.03 | 0.0362 |
| 0.01 | 2p0 | taker | 431.26 | 504.79 | 1.1705 | 0.00 | 0.0000 | 21.22 | 0.0492 | 22.51 | 0.0522 |
| 0.01 | 2p0 | maker | 509.06 | 202.11 | 0.3970 | 0.00 | 0.0000 | 25.81 | 0.0507 | 27.26 | 0.0535 |
| 0.01 | none | taker | 1161.87 | 512.60 | 0.4412 | 0.00 | 0.0000 | 75.00 | 0.0646 | 56.62 | 0.0487 |
| 0.01 | none | maker | 1470.50 | 207.15 | 0.1409 | 0.00 | 0.0000 | 88.04 | 0.0599 | 66.30 | 0.0451 |
| 0.005 | 0p5 | taker | 209.30 | 267.76 | 1.2793 | 0.00 | 0.0000 | 2.98 | 0.0142 | 3.30 | 0.0158 |
| 0.005 | 0p5 | maker | 227.74 | 98.72 | 0.4335 | 0.00 | 0.0000 | 3.45 | 0.0152 | 3.69 | 0.0162 |
| 0.005 | 1p0 | taker | 355.18 | 289.35 | 0.8147 | 0.00 | 0.0000 | 6.62 | 0.0186 | 7.17 | 0.0202 |
| 0.005 | 1p0 | maker | 406.82 | 107.76 | 0.2649 | 0.00 | 0.0000 | 7.43 | 0.0183 | 8.06 | 0.0198 |
| 0.005 | 2p0 | taker | 434.30 | 296.14 | 0.6819 | 0.00 | 0.0000 | 11.55 | 0.0266 | 12.94 | 0.0298 |
| 0.005 | 2p0 | maker | 504.37 | 110.61 | 0.2193 | 0.00 | 0.0000 | 13.17 | 0.0261 | 14.36 | 0.0285 |
| 0.005 | none | taker | 736.02 | 278.17 | 0.3779 | 0.00 | 0.0000 | 33.84 | 0.0460 | 32.84 | 0.0446 |
| 0.005 | none | maker | 871.76 | 104.69 | 0.1201 | 0.00 | 0.0000 | 38.16 | 0.0438 | 36.40 | 0.0418 |
| 0.001 | 0p5 | taker | 50.37 | 59.63 | 1.1838 | 0.00 | 0.0000 | 0.77 | 0.0154 | 0.68 | 0.0136 |
| 0.001 | 0p5 | maker | 52.05 | 20.26 | 0.3892 | 0.00 | 0.0000 | 0.79 | 0.0152 | 0.70 | 0.0134 |
| 0.001 | 1p0 | taker | 96.32 | 60.73 | 0.6305 | 0.00 | 0.0000 | 1.87 | 0.0194 | 1.98 | 0.0206 |
| 0.001 | 1p0 | maker | 97.71 | 20.67 | 0.2116 | 0.00 | 0.0000 | 1.88 | 0.0192 | 2.03 | 0.0207 |
| 0.001 | 2p0 | taker | 104.57 | 60.50 | 0.5786 | 0.00 | 0.0000 | 3.23 | 0.0309 | 3.12 | 0.0298 |
| 0.001 | 2p0 | maker | 103.38 | 20.56 | 0.1989 | 0.00 | 0.0000 | 3.29 | 0.0318 | 3.24 | 0.0314 |
| 0.001 | none | taker | 216.89 | 61.78 | 0.2848 | 0.00 | 0.0000 | 9.12 | 0.0421 | 7.89 | 0.0364 |
| 0.001 | none | maker | 217.21 | 21.02 | 0.0968 | 0.00 | 0.0000 | 9.65 | 0.0444 | 8.04 | 0.0370 |

### CAGR (annualised, N days), per run
| q | stop | fee | cagr | cagr_n_days |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.4226 | 202 |
| 0.01 | 0p5 | maker | 0.1144 | 202 |
| 0.01 | 1p0 | taker | -0.2531 | 202 |
| 0.01 | 1p0 | maker | 0.4180 | 202 |
| 0.01 | 2p0 | taker | -0.1267 | 202 |
| 0.01 | 2p0 | maker | 0.6253 | 202 |
| 0.01 | none | taker | 1.4096 | 203 |
| 0.01 | none | maker | 3.2689 | 203 |
| 0.005 | 0p5 | taker | -0.1026 | 202 |
| 0.005 | 0p5 | maker | 0.2457 | 202 |
| 0.005 | 1p0 | taker | 0.1231 | 202 |
| 0.005 | 1p0 | maker | 0.6059 | 202 |
| 0.005 | 2p0 | taker | 0.2662 | 202 |
| 0.005 | 2p0 | maker | 0.8248 | 202 |
| 0.005 | none | taker | 0.9671 | 203 |
| 0.005 | none | maker | 1.7784 | 203 |
| 0.001 | 0p5 | taker | -0.0168 | 202 |
| 0.001 | 0p5 | maker | 0.0580 | 202 |
| 0.001 | 1p0 | taker | 0.0655 | 202 |
| 0.001 | 1p0 | maker | 0.1438 | 202 |
| 0.001 | 2p0 | taker | 0.0808 | 202 |
| 0.001 | 2p0 | maker | 0.1545 | 202 |
| 0.001 | none | taker | 0.2935 | 203 |
| 0.001 | none | maker | 0.3767 | 203 |

### Daily P&L, per run
| q | stop | fee | mean | median | share_positive_days | worst_day | best_day |
|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -1.2913 | -1.0186 | 0.2956 | -31.90 | 34.41 |
| 0.01 | 0p5 | maker | 0.3044 | -0.2885 | 0.4039 | -32.89 | 49.70 |
| 0.01 | 1p0 | taker | -0.7346 | -0.6985 | 0.3744 | -31.51 | 38.84 |
| 0.01 | 1p0 | maker | 1.0505 | 0.0000 | 0.4778 | -31.64 | 55.86 |
| 0.01 | 2p0 | taker | -0.3559 | -0.1611 | 0.4532 | -36.82 | 54.92 |
| 0.01 | 2p0 | maker | 1.5192 | 0.2925 | 0.5222 | -40.32 | 77.02 |
| 0.01 | none | taker | 3.0926 | 0.8230 | 0.5539 | -50.89 | 99.47 |
| 0.01 | none | maker | 6.0863 | 2.3690 | 0.5980 | -60.16 | 143.70 |
| 0.005 | 0p5 | taker | -0.2864 | -0.4056 | 0.3251 | -17.94 | 31.57 |
| 0.005 | 0p5 | maker | 0.6368 | 0.0000 | 0.4138 | -15.90 | 38.20 |
| 0.005 | 1p0 | taker | 0.3270 | 0.0000 | 0.4335 | -20.67 | 36.89 |
| 0.005 | 1p0 | maker | 1.4764 | 0.0000 | 0.4926 | -17.22 | 45.41 |
| 0.005 | 2p0 | taker | 0.6875 | 0.0000 | 0.4975 | -53.61 | 45.64 |
| 0.005 | 2p0 | maker | 1.9456 | 0.3535 | 0.5468 | -48.78 | 56.13 |
| 0.005 | none | taker | 2.2395 | 1.0694 | 0.5833 | -58.02 | 65.36 |
| 0.005 | none | maker | 3.7516 | 1.8656 | 0.6275 | -59.90 | 79.93 |
| 0.001 | 0p5 | taker | -0.0460 | 0.0000 | 0.2069 | -10.08 | 22.52 |
| 0.001 | 0p5 | maker | 0.1561 | 0.0000 | 0.2266 | -9.62 | 23.59 |
| 0.001 | 1p0 | taker | 0.1759 | 0.0000 | 0.2562 | -16.62 | 23.80 |
| 0.001 | 1p0 | maker | 0.3802 | 0.0000 | 0.2857 | -16.52 | 24.86 |
| 0.001 | 2p0 | taker | 0.2165 | 0.0000 | 0.3202 | -37.48 | 24.86 |
| 0.001 | 2p0 | maker | 0.4077 | 0.0000 | 0.3300 | -37.71 | 25.90 |
| 0.001 | none | taker | 0.7543 | 0.0000 | 0.3971 | -26.62 | 30.20 |
| 0.001 | none | maker | 0.9538 | 0.0000 | 0.4118 | -26.43 | 31.50 |

### Trades, per run
| q | stop | fee | win_rate(mu) | stop_share | timeout_share | mean_net | median_net | mean_roc | median_roc | mean_win | mean_loss | mean_holding_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.1970 | 0.7942 | 0.0088 | -0.0745 | -0.3690 | -0.0017 | -0.0085 | 1.6133 | -0.5103 | 57.4 |
| 0.01 | 0p5 | maker | 0.1960 | 0.7953 | 0.0086 | 0.0172 | -0.3363 | 0.0004 | -0.0065 | 2.0228 | -0.4980 | 57.4 |
| 0.01 | 1p0 | taker | 0.2844 | 0.6922 | 0.0234 | -0.0431 | -0.5389 | -0.0009 | -0.0115 | 1.7164 | -0.8045 | 95.9 |
| 0.01 | 1p0 | maker | 0.2846 | 0.6921 | 0.0233 | 0.0606 | -0.5319 | 0.0011 | -0.0096 | 2.1238 | -0.8377 | 96.0 |
| 0.01 | 2p0 | taker | 0.3910 | 0.5546 | 0.0543 | -0.0221 | -0.7352 | -0.0004 | -0.0147 | 1.7803 | -1.3521 | 156.6 |
| 0.01 | 2p0 | maker | 0.3931 | 0.5519 | 0.0549 | 0.0936 | -0.7615 | 0.0017 | -0.0125 | 2.1946 | -1.4964 | 157.3 |
| 0.01 | none | taker | 0.5578 | 0.0000 | 0.4422 | 0.2456 | 1.1205 | 0.0040 | 0.0176 | 2.1491 | -3.1721 | 376.9 |
| 0.01 | none | maker | 0.5617 | 0.0000 | 0.4383 | 0.4803 | 1.4532 | 0.0064 | 0.0196 | 2.6908 | -3.7009 | 375.3 |
| 0.005 | 0p5 | taker | 0.2132 | 0.7808 | 0.0060 | -0.0318 | -0.3936 | -0.0006 | -0.0081 | 1.8218 | -0.5507 | 53.5 |
| 0.005 | 0p5 | maker | 0.2128 | 0.7813 | 0.0060 | 0.0700 | -0.3257 | 0.0013 | -0.0062 | 2.0840 | -0.4921 | 54.1 |
| 0.005 | 1p0 | taker | 0.3086 | 0.6718 | 0.0196 | 0.0362 | -0.5593 | 0.0007 | -0.0107 | 1.9218 | -0.8581 | 90.3 |
| 0.005 | 1p0 | maker | 0.3110 | 0.6695 | 0.0194 | 0.1618 | -0.5023 | 0.0029 | -0.0088 | 2.2152 | -0.8271 | 90.5 |
| 0.005 | 2p0 | taker | 0.4171 | 0.5362 | 0.0467 | 0.0776 | -0.7163 | 0.0015 | -0.0131 | 1.9393 | -1.4047 | 146.4 |
| 0.005 | 2p0 | maker | 0.4185 | 0.5330 | 0.0485 | 0.2175 | -0.6629 | 0.0037 | -0.0111 | 2.2361 | -1.4334 | 147.6 |
| 0.005 | none | taker | 0.5656 | 0.0000 | 0.4344 | 0.2940 | 1.0352 | 0.0050 | 0.0177 | 2.0135 | -2.7838 | 367.3 |
| 0.005 | none | maker | 0.5702 | 0.0000 | 0.4298 | 0.4881 | 1.2785 | 0.0074 | 0.0197 | 2.3236 | -3.0460 | 365.8 |
| 0.001 | 0p5 | taker | 0.2116 | 0.7783 | 0.0101 | -0.0235 | -0.3929 | -0.0004 | -0.0079 | 1.8614 | -0.5525 | 55.6 |
| 0.001 | 0p5 | maker | 0.2116 | 0.7783 | 0.0101 | 0.0798 | -0.2981 | 0.0016 | -0.0058 | 2.0005 | -0.4592 | 55.3 |
| 0.001 | 1p0 | taker | 0.3139 | 0.6481 | 0.0380 | 0.0904 | -0.4984 | 0.0018 | -0.0098 | 1.9448 | -0.8089 | 97.8 |
| 0.001 | 1p0 | maker | 0.3139 | 0.6506 | 0.0354 | 0.1954 | -0.4183 | 0.0038 | -0.0080 | 2.0690 | -0.7237 | 96.6 |
| 0.001 | 2p0 | taker | 0.4213 | 0.5203 | 0.0584 | 0.1115 | -0.5745 | 0.0022 | -0.0113 | 1.8684 | -1.2780 | 149.8 |
| 0.001 | 2p0 | maker | 0.4177 | 0.5241 | 0.0582 | 0.2095 | -0.4930 | 0.0041 | -0.0095 | 1.9592 | -1.2111 | 149.3 |
| 0.001 | none | taker | 0.6057 | 0.0000 | 0.3943 | 0.4018 | 0.9572 | 0.0077 | 0.0181 | 1.9510 | -2.6133 | 351.2 |
| 0.001 | none | maker | 0.6016 | 0.0000 | 0.3984 | 0.5067 | 1.0547 | 0.0095 | 0.0197 | 2.0569 | -2.6302 | 353.6 |

### Skips by reason, per run
| q | stop | fee | book_full | min_order |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | 329 | 216 |
| 0.01 | 0p5 | maker | 332 | 145 |
| 0.01 | 1p0 | taker | 416 | 184 |
| 0.01 | 1p0 | maker | 423 | 119 |
| 0.01 | 2p0 | taker | 638 | 149 |
| 0.01 | 2p0 | maker | 682 | 87 |
| 0.01 | none | taker | 1442 | 52 |
| 0.01 | none | maker | 1443 | 35 |
| 0.005 | 0p5 | taker | 109 | 108 |
| 0.005 | 0p5 | maker | 112 | 87 |
| 0.005 | 1p0 | taker | 121 | 91 |
| 0.005 | 1p0 | maker | 124 | 70 |
| 0.005 | 2p0 | taker | 169 | 79 |
| 0.005 | 2p0 | maker | 171 | 59 |
| 0.005 | none | taker | 432 | 60 |
| 0.005 | none | maker | 437 | 41 |
| 0.001 | 0p5 | taker | 3 | 34 |
| 0.001 | 0p5 | maker | 2 | 35 |
| 0.001 | 1p0 | taker | 5 | 34 |
| 0.001 | 1p0 | maker | 5 | 34 |
| 0.001 | 2p0 | taker | 6 | 34 |
| 0.001 | 2p0 | maker | 5 | 34 |
| 0.001 | none | taker | 19 | 32 |
| 0.001 | none | maker | 21 | 29 |

### Leverage and risk, per run
| q | stop | fee | peak_margin_used | mean_open | max_open | n_liquidations |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 496.90 | 2.07 | 10 | 0 |
| 0.01 | 0p5 | maker | 542.45 | 2.08 | 10 | 0 |
| 0.01 | 1p0 | taker | 506.30 | 2.54 | 10 | 0 |
| 0.01 | 1p0 | maker | 623.13 | 2.56 | 10 | 0 |
| 0.01 | 2p0 | taker | 536.29 | 3.01 | 10 | 0 |
| 0.01 | 2p0 | maker | 697.54 | 3.03 | 10 | 0 |
| 0.01 | none | taker | 839.16 | 4.39 | 10 | 0 |
| 0.01 | none | maker | 1139.59 | 4.39 | 10 | 0 |
| 0.005 | 0p5 | taker | 494.81 | 1.65 | 10 | 0 |
| 0.005 | 0p5 | maker | 541.03 | 1.66 | 10 | 0 |
| 0.005 | 1p0 | taker | 534.65 | 1.96 | 10 | 0 |
| 0.005 | 1p0 | maker | 603.55 | 1.98 | 10 | 0 |
| 0.005 | 2p0 | taker | 568.59 | 2.35 | 10 | 0 |
| 0.005 | 2p0 | maker | 697.18 | 2.37 | 10 | 0 |
| 0.005 | none | taker | 736.94 | 3.34 | 10 | 0 |
| 0.005 | none | maker | 889.32 | 3.34 | 10 | 0 |
| 0.001 | 0p5 | taker | 502.69 | 1.32 | 10 | 0 |
| 0.001 | 0p5 | maker | 513.60 | 1.31 | 10 | 0 |
| 0.001 | 1p0 | taker | 514.06 | 1.58 | 10 | 0 |
| 0.001 | 1p0 | maker | 524.58 | 1.56 | 10 | 0 |
| 0.001 | 2p0 | taker | 513.79 | 1.59 | 10 | 0 |
| 0.001 | 2p0 | maker | 522.78 | 1.59 | 10 | 0 |
| 0.001 | none | taker | 541.53 | 2.04 | 10 | 0 |
| 0.001 | none | maker | 550.42 | 2.05 | 10 | 0 |

### Liquidation events, per run
none, in any of the 24 runs.

### Splits: top/bottom 10 coins (net of trades involving the coin, each trade counted for both coins) and pairs (one run per q, stop=none, fee=maker; see the full section file for all 24)
**q0.01_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 244.59 |
| YZY | 182.34 |
| MEGA | 140.56 |
| FOGO | 109.37 |
| NOT | 101.26 |
| MEW | 92.17 |
| MAVIA | 90.48 |
| ZETA | 66.06 |
| ARK | 60.22 |
| PENGU | 53.53 |
**q0.01_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| MNT | -36.18 |
| AVNT | -38.95 |
| TRX | -39.46 |
| PURR | -39.72 |
| DOGE | -43.10 |
| SAGA | -43.99 |
| VVV | -44.37 |
| KAITO | -48.25 |
| INIT | -53.45 |
| ORDI | -61.93 |
**q0.01_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| HMSTR/TST | 23.87 |
| YZY/ZETA | 23.29 |
| YZY/ZRO | 19.06 |
| YZY/kSHIB | 18.23 |
| CHILLGUY/FOGO | 17.25 |
| FOGO/MEGA | 16.22 |
| MELANIA/TST | 14.13 |
| ADA/NEAR | 12.89 |
| ARK/MAVIA | 12.86 |
| NOT/TST | 12.82 |
**q0.01_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| CFX/KAITO | -21.94 |
| HYPER/PEOPLE | -22.25 |
| BERA/DOGE | -22.36 |
| AVNT/SEI | -22.86 |
| LDO/XPL | -22.86 |
| BANANA/TNSR | -23.62 |
| DYM/INIT | -23.91 |
| TAO/kBONK | -24.30 |
| DOOD/INIT | -24.69 |
| SYRUP/UNI | -31.92 |

**q0.005_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 121.61 |
| YZY | 107.24 |
| MEGA | 99.98 |
| FOGO | 89.22 |
| TST | 51.71 |
| MEW | 50.10 |
| STABLE | 49.25 |
| MAVIA | 43.56 |
| NOT | 37.58 |
| FARTCOIN | 36.73 |
**q0.005_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| JUP | -21.54 |
| SAGA | -22.92 |
| SOL | -23.67 |
| TAO | -25.70 |
| BRETT | -28.06 |
| TIA | -28.70 |
| DOGE | -30.65 |
| XPL | -33.40 |
| DYM | -36.06 |
| VINE | -52.13 |
**q0.005_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| YZY/ZETA | 18.11 |
| HMSTR/TST | 17.94 |
| FOGO/MAVIA | 16.84 |
| CHILLGUY/FOGO | 16.83 |
| YZY/ZRO | 14.81 |
| MELANIA/TST | 14.38 |
| FOGO/STABLE | 12.22 |
| YZY/kSHIB | 11.46 |
| CAKE/RESOLV | 9.81 |
| LAYER/MEGA | 9.35 |
**q0.005_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| ARB/DOGE | -13.99 |
| BRETT/XPL | -14.85 |
| SOPH/XLM | -14.99 |
| SAGA/VVV | -16.47 |
| CFX/KAITO | -17.48 |
| TIA/XPL | -18.70 |
| TAO/kPEPE | -18.87 |
| DOOD/INIT | -19.03 |
| TAO/kBONK | -20.97 |
| BERA/DOGE | -22.01 |

**q0.001_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| FOGO | 59.86 |
| HMSTR | 48.54 |
| TST | 39.53 |
| ASTER | 29.09 |
| MEGA | 20.24 |
| NOT | 16.17 |
| GMX | 15.77 |
| XRP | 15.26 |
| CHILLGUY | 14.83 |
| STABLE | 13.49 |
**q0.001_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| kPEPE | -11.71 |
| GRASS | -13.39 |
| INIT | -13.55 |
| VVV | -15.79 |
| ZK | -16.44 |
| SAGA | -17.09 |
| TAO | -18.24 |
| VINE | -18.69 |
| ZEC | -23.53 |
| DYM | -25.62 |
**q0.001_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| FOGO/MAVIA | 16.18 |
| HMSTR/TST | 15.32 |
| MELANIA/TST | 12.28 |
| FOGO/STABLE | 11.62 |
| JUP/TST | 10.79 |
| CHILLGUY/FOGO | 8.56 |
| FOGO/TON | 6.92 |
| GMX/TST | 6.52 |
| AVAX/UNI | 6.42 |
| YZY/ZRO | 6.17 |
**q0.001_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| TST/ZEREBRO | -5.34 |
| TNSR/XPL | -5.66 |
| HYPE/PURR | -5.85 |
| ANIME/SOL | -7.80 |
| MEW/ZK | -8.83 |
| GRASS/JUP | -9.29 |
| ORDI/ZK | -9.58 |
| DOOD/INIT | -14.29 |
| SAGA/VVV | -15.79 |
| TAO/kPEPE | -16.18 |

### Drawdown and distance to liquidation, per run
| q | stop | fee | max_dd_usd | max_dd_pct | dd_start | dd_bottom | dd_recovery | longest_underwater_days | min_dist_ratio | median_dist_ratio | date_of_min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -262.13 | -0.2621 | 2025-12-20 | 2026-07-11 | None | 203 | 4.0144 | 12.2546 | 2026-02-22 |
| 0.01 | 0p5 | maker | -97.07 | -0.0889 | 2026-02-09 | 2026-04-19 | None | 152 | 4.0421 | 12.2441 | 2026-02-23 |
| 0.01 | 1p0 | taker | -165.22 | -0.1626 | 2026-02-09 | 2026-07-11 | None | 152 | 4.0339 | 11.1411 | 2026-02-22 |
| 0.01 | 1p0 | maker | -88.46 | -0.0748 | 2026-02-09 | 2026-04-18 | 2026-05-04 | 83 | 4.0132 | 11.1112 | 2026-02-22 |
| 0.01 | 2p0 | taker | -147.09 | -0.1369 | 2026-05-05 | 2026-07-11 | None | 75 | 4.0327 | 10.0596 | 2026-02-23 |
| 0.01 | 2p0 | maker | -97.31 | -0.0775 | 2026-03-28 | 2026-04-18 | 2026-04-28 | 67 | 4.0062 | 9.3717 | 2026-02-23 |
| 0.01 | none | taker | -110.54 | -0.0936 | 2026-05-05 | 2026-06-01 | 2026-06-22 | 61 | 2.6593 | 6.1937 | 2025-12-25 |
| 0.01 | none | maker | -97.79 | -0.0744 | 2026-02-10 | 2026-02-15 | 2026-02-18 | 43 | 2.6597 | 6.1962 | 2025-12-25 |
| 0.005 | 0p5 | taker | -89.89 | -0.0897 | 2026-02-09 | 2026-05-02 | None | 152 | 4.0144 | 19.9980 | 2026-02-22 |
| 0.005 | 0p5 | maker | -41.44 | -0.0382 | 2026-02-09 | 2026-05-02 | 2026-05-04 | 83 | 4.0676 | 19.9908 | 2026-02-22 |
| 0.005 | 1p0 | taker | -62.49 | -0.0575 | 2026-02-09 | 2026-05-02 | None | 152 | 4.0417 | 19.8729 | 2026-02-22 |
| 0.005 | 1p0 | maker | -35.83 | -0.0286 | 2026-05-07 | 2026-05-18 | 2026-06-19 | 42 | 4.0428 | 19.8618 | 2026-02-22 |
| 0.005 | 2p0 | taker | -61.62 | -0.0547 | 2026-02-09 | 2026-04-18 | 2026-05-04 | 83 | 4.0394 | 16.1811 | 2026-02-22 |
| 0.005 | 2p0 | maker | -53.21 | -0.0417 | 2026-04-16 | 2026-04-18 | 2026-05-03 | 45 | 4.0426 | 16.1869 | 2026-02-22 |
| 0.005 | none | taker | -148.36 | -0.1206 | 2026-02-09 | 2026-03-22 | 2026-05-03 | 82 | 3.9789 | 11.8488 | 2026-02-22 |
| 0.005 | none | maker | -144.50 | -0.1062 | 2026-02-09 | 2026-03-22 | 2026-04-21 | 70 | 3.9797 | 11.7421 | 2026-02-22 |
| 0.001 | 0p5 | taker | -37.31 | -0.0368 | 2026-01-29 | 2026-05-03 | None | 163 | 4.0684 | 39.8905 | 2026-02-22 |
| 0.001 | 0p5 | maker | -22.48 | -0.0218 | 2026-01-29 | 2026-04-18 | 2026-07-08 | 159 | 4.0694 | 39.8923 | 2026-02-22 |
| 0.001 | 1p0 | taker | -20.33 | -0.0203 | 2025-12-23 | 2025-12-31 | 2026-01-02 | 86 | 4.0656 | 39.8013 | 2026-02-22 |
| 0.001 | 1p0 | maker | -17.15 | -0.0161 | 2026-04-16 | 2026-04-18 | 2026-06-22 | 66 | 4.0447 | 39.8031 | 2026-02-22 |
| 0.001 | 2p0 | taker | -39.39 | -0.0376 | 2026-04-16 | 2026-04-19 | None | 86 | 4.0636 | 39.6664 | 2026-02-22 |
| 0.001 | 2p0 | maker | -39.23 | -0.0366 | 2026-04-16 | 2026-04-19 | 2026-06-19 | 63 | 4.0427 | 39.6682 | 2026-02-22 |
| 0.001 | none | taker | -49.69 | -0.0450 | 2026-02-10 | 2026-04-06 | 2026-04-17 | 65 | 4.0417 | 38.4163 | 2026-02-22 |
| 0.001 | none | maker | -44.33 | -0.0396 | 2026-02-10 | 2026-04-06 | 2026-04-16 | 64 | 4.0427 | 38.4180 | 2026-02-22 |

### Monthly (fold) total P&L, per run
All 7 test blocks start/end exactly at 00:00:00 UTC (not mid-day). "outside" is the exit spill after fold 7's nominal end; sum(fold totals) + outside reconciles to final_equity - start to 1e-6 (asserted in the generator).

**q0.01_stop0p5_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -57.19 | -0.0572 |
| 2 | 30 | -52.65 | -0.0558 |
| 3 | 30 | -24.92 | -0.0280 |
| 4 | 30 | -78.42 | -0.0906 |
| 5 | 30 | -10.91 | -0.0139 |
| 6 | 30 | -11.33 | -0.0146 |
| 7 | 23 | -26.70 | -0.0349 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 45.01 | 0.0450 |
| 2 | 30 | 26.40 | 0.0253 |
| 3 | 30 | -13.14 | -0.0123 |
| 4 | 30 | -63.23 | -0.0597 |
| 5 | 30 | 53.75 | 0.0540 |
| 6 | 30 | 7.57 | 0.0072 |
| 7 | 23 | 5.44 | 0.0051 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feetaker** (n_months_positive=2/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -39.36 | -0.0394 |
| 2 | 30 | 11.15 | 0.0116 |
| 3 | 30 | -31.02 | -0.0319 |
| 4 | 30 | -59.24 | -0.0630 |
| 5 | 30 | 2.81 | 0.0032 |
| 6 | 30 | -7.03 | -0.0079 |
| 7 | 23 | -26.43 | -0.0301 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 63.22 | 0.0632 |
| 2 | 30 | 95.56 | 0.0899 |
| 3 | 30 | -19.39 | -0.0167 |
| 4 | 30 | -35.27 | -0.0310 |
| 5 | 30 | 81.10 | 0.0735 |
| 6 | 30 | 17.48 | 0.0147 |
| 7 | 23 | 10.54 | 0.0088 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feetaker** (n_months_positive=3/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 22.26 | 0.0223 |
| 2 | 30 | 39.03 | 0.0382 |
| 3 | 30 | -29.55 | -0.0278 |
| 4 | 30 | -82.90 | -0.0804 |
| 5 | 30 | 60.26 | 0.0635 |
| 6 | 30 | -19.83 | -0.0196 |
| 7 | 23 | -61.51 | -0.0622 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feemaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 120.64 | 0.1206 |
| 2 | 30 | 129.34 | 0.1154 |
| 3 | 30 | -17.96 | -0.0144 |
| 4 | 30 | -56.45 | -0.0458 |
| 5 | 30 | 167.83 | 0.1428 |
| 6 | 30 | 3.64 | 0.0027 |
| 7 | 23 | -38.63 | -0.0287 |
| outside | 0 | 0.00 | n/a |

**q0.01_stopnone_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 200.14 | 0.2001 |
| 2 | 30 | 93.33 | 0.0778 |
| 3 | 30 | -75.14 | -0.0581 |
| 4 | 30 | 36.17 | 0.0297 |
| 5 | 30 | 301.04 | 0.2400 |
| 6 | 30 | -25.83 | -0.0166 |
| 7 | 23 | 97.84 | 0.0640 |
| outside | 1 | 3.34 | n/a |

**q0.01_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 285.50 | 0.2855 |
| 2 | 30 | 202.80 | 0.1578 |
| 3 | 30 | -60.80 | -0.0408 |
| 4 | 30 | 120.23 | 0.0842 |
| 5 | 30 | 477.04 | 0.3082 |
| 6 | 30 | 9.33 | 0.0046 |
| 7 | 23 | 198.23 | 0.0975 |
| outside | 1 | 9.28 | n/a |

**q0.005_stop0p5_feetaker** (n_months_positive=2/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -5.27 | -0.0053 |
| 2 | 30 | -6.90 | -0.0069 |
| 3 | 30 | -15.24 | -0.0154 |
| 4 | 30 | -44.48 | -0.0457 |
| 5 | 30 | -8.61 | -0.0093 |
| 6 | 30 | 4.61 | 0.0050 |
| 7 | 23 | 17.74 | 0.0192 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 49.86 | 0.0499 |
| 2 | 30 | 33.22 | 0.0316 |
| 3 | 30 | -6.47 | -0.0060 |
| 4 | 30 | -31.68 | -0.0294 |
| 5 | 30 | 24.12 | 0.0231 |
| 6 | 30 | 16.87 | 0.0158 |
| 7 | 23 | 43.33 | 0.0399 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 34.01 | 0.0340 |
| 2 | 30 | 38.02 | 0.0368 |
| 3 | 30 | -13.30 | -0.0124 |
| 4 | 30 | -29.83 | -0.0282 |
| 5 | 30 | 5.42 | 0.0053 |
| 6 | 30 | 5.86 | 0.0057 |
| 7 | 23 | 26.20 | 0.0252 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 94.97 | 0.0950 |
| 2 | 30 | 89.26 | 0.0815 |
| 3 | 30 | -4.55 | -0.0038 |
| 4 | 30 | -2.08 | -0.0018 |
| 5 | 30 | 44.13 | 0.0375 |
| 6 | 30 | 20.38 | 0.0167 |
| 7 | 23 | 57.60 | 0.0464 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 83.05 | 0.0830 |
| 2 | 30 | 42.70 | 0.0394 |
| 3 | 30 | -15.04 | -0.0134 |
| 4 | 30 | -44.63 | -0.0402 |
| 5 | 30 | 41.26 | 0.0387 |
| 6 | 30 | 7.09 | 0.0064 |
| 7 | 23 | 25.14 | 0.0226 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 146.15 | 0.1462 |
| 2 | 30 | 93.29 | 0.0814 |
| 3 | 30 | -6.23 | -0.0050 |
| 4 | 30 | -9.16 | -0.0074 |
| 5 | 30 | 90.26 | 0.0737 |
| 6 | 30 | 22.91 | 0.0174 |
| 7 | 23 | 57.73 | 0.0432 |
| outside | 0 | 0.00 | n/a |

**q0.005_stopnone_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 163.02 | 0.1630 |
| 2 | 30 | -7.99 | -0.0069 |
| 3 | 30 | -63.37 | -0.0549 |
| 4 | 30 | 83.65 | 0.0766 |
| 5 | 30 | 133.75 | 0.1138 |
| 6 | 30 | 28.59 | 0.0218 |
| 7 | 23 | 113.54 | 0.0849 |
| outside | 1 | 5.65 | n/a |

**q0.005_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 249.73 | 0.2497 |
| 2 | 30 | 39.15 | 0.0313 |
| 3 | 30 | -62.59 | -0.0486 |
| 4 | 30 | 114.18 | 0.0931 |
| 5 | 30 | 203.39 | 0.1517 |
| 6 | 30 | 51.02 | 0.0330 |
| 7 | 23 | 163.14 | 0.1023 |
| outside | 1 | 7.31 | n/a |

**q0.001_stop0p5_feetaker** (n_months_positive=3/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 7.15 | 0.0072 |
| 2 | 30 | -1.48 | -0.0015 |
| 3 | 30 | -4.37 | -0.0043 |
| 4 | 30 | -20.40 | -0.0204 |
| 5 | 30 | -3.99 | -0.0041 |
| 6 | 30 | 5.00 | 0.0051 |
| 7 | 23 | 8.72 | 0.0089 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 22.78 | 0.0228 |
| 2 | 30 | 4.52 | 0.0044 |
| 3 | 30 | -1.45 | -0.0014 |
| 4 | 30 | -16.93 | -0.0165 |
| 5 | 30 | 3.49 | 0.0035 |
| 6 | 30 | 6.53 | 0.0064 |
| 7 | 23 | 12.75 | 0.0125 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 17.79 | 0.0178 |
| 2 | 30 | 10.65 | 0.0105 |
| 3 | 30 | -0.66 | -0.0006 |
| 4 | 30 | -7.36 | -0.0072 |
| 5 | 30 | -1.40 | -0.0014 |
| 6 | 30 | 4.47 | 0.0044 |
| 7 | 23 | 12.23 | 0.0120 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 32.31 | 0.0323 |
| 2 | 30 | 16.95 | 0.0164 |
| 3 | 30 | 2.30 | 0.0022 |
| 4 | 30 | -3.42 | -0.0032 |
| 5 | 30 | 6.47 | 0.0062 |
| 6 | 30 | 6.02 | 0.0057 |
| 7 | 23 | 16.54 | 0.0156 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 15.57 | 0.0156 |
| 2 | 30 | 12.32 | 0.0121 |
| 3 | 30 | -3.19 | -0.0031 |
| 4 | 30 | -16.71 | -0.0163 |
| 5 | 30 | 21.79 | 0.0216 |
| 6 | 30 | 5.97 | 0.0058 |
| 7 | 23 | 8.18 | 0.0079 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 27.08 | 0.0271 |
| 2 | 30 | 18.59 | 0.0181 |
| 3 | 30 | -0.12 | -0.0001 |
| 4 | 30 | -12.99 | -0.0124 |
| 5 | 30 | 30.28 | 0.0293 |
| 6 | 30 | 7.58 | 0.0071 |
| 7 | 23 | 12.35 | 0.0115 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feetaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 69.95 | 0.0699 |
| 2 | 30 | 13.43 | 0.0126 |
| 3 | 30 | -20.73 | -0.0191 |
| 4 | 30 | 65.01 | 0.0612 |
| 5 | 30 | 4.62 | 0.0041 |
| 6 | 30 | 8.51 | 0.0075 |
| 7 | 23 | 11.04 | 0.0097 |
| outside | 1 | 2.05 | n/a |

**q0.001_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 79.61 | 0.0796 |
| 2 | 30 | 21.35 | 0.0198 |
| 3 | 30 | -18.63 | -0.0169 |
| 4 | 30 | 70.69 | 0.0653 |
| 5 | 30 | 13.46 | 0.0117 |
| 6 | 30 | 10.31 | 0.0088 |
| 7 | 23 | 15.61 | 0.0133 |
| outside | 1 | 2.18 | n/a |

### EV check (stop=none only; fold 1 not scored, no earlier test month to fit on)
EV quintiles rank realised net monotonically (quintile 0 to 4 non-decreasing) in 0/6 tables (e.g. q0.01_feetaker: quintile 2 mean_realised_net=0.3848 is above quintile 3's 0.0653). EV here is descriptive only -- it does not rank realised net in these tables, and no claim that it predicts profit should be drawn from this table.

**q0.01_feetaker** (n_scored=1992):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 486 | 0.5953 | 0.2152 |
| 1 | 316 | 0.6927 | 0.2774 |
| 2 | 431 | 0.8031 | 0.3848 |
| 3 | 464 | 0.9330 | 0.0653 |
| 4 | 295 | 1.1431 | 0.1485 |

**q0.01_feemaker** (n_scored=2005):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 490 | 0.7912 | 0.4596 |
| 1 | 359 | 0.9168 | 0.7153 |
| 2 | 406 | 1.0324 | 0.4888 |
| 3 | 359 | 1.1225 | 0.4025 |
| 4 | 391 | 1.3053 | 0.3392 |

**q0.005_feetaker** (n_scored=1151):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 237 | 0.6707 | 0.4844 |
| 1 | 303 | 0.7822 | 0.4219 |
| 2 | 164 | 0.8650 | 0.1258 |
| 3 | 229 | 0.9927 | 0.0145 |
| 4 | 218 | 1.1998 | 0.1315 |

**q0.005_feemaker** (n_scored=1165):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 242 | 0.8508 | 0.6829 |
| 1 | 261 | 0.9654 | 0.6113 |
| 2 | 213 | 1.0541 | 0.4534 |
| 3 | 228 | 1.1936 | 0.1266 |
| 4 | 221 | 1.4090 | 0.3022 |

**q0.001_feetaker** (n_scored=254):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 57 | 0.8887 | 0.5019 |
| 1 | 53 | 1.0142 | 0.9807 |
| 2 | 52 | 1.0831 | 0.0284 |
| 3 | 84 | 1.2600 | 0.1758 |
| 4 | 8 | 1.4653 | -1.6109 |

**q0.001_feemaker** (n_scored=256):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 57 | 1.0137 | 0.6255 |
| 1 | 53 | 1.1405 | 1.1171 |
| 2 | 53 | 1.2074 | 0.1287 |
| 3 | 85 | 1.3925 | 0.3004 |
| 4 | 8 | 1.5932 | -1.5306 |

### cost-share diagnostic (OVERLAPPING accounts across the 24 runs, not a combined P&L)
n_trades=43,050 gross=9,476.15 fee=4,662.41 funding_net=36.98 net=4,776.75 fee_share_of_gross=0.4920

### Known gaps
- slippage excluded by the user's choice (legs are small); costs are a lower bound and results an upper bound (optimistic).
- max_leverage is today's snapshot (hindsight); limits were different in the past.
- liquidation is checked on 1-minute closes; a move inside a minute can liquidate earlier.
- maker fills are assumed to fill; in practice they may not.
- the test months were already used for the cut-off, the deep dive and the calibration: results are optimistic until the vault or paper-trading check.
- in-sample: the |z| >= 3.0 threshold was chosen after seeing these test months' results; these numbers are not evidence for the rule until the vault or paper-trading check.

### Equity curve PNGs
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feetaker_z3_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feemaker_z3_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feetaker_z3_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feemaker_z3_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feetaker_z3_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feemaker_z3_open10.png
Full section (all 24 runs' splits, identical per-run tables): research/dislocation_model/logs/s1_profit1_numbers_section_z3_open10.md

## [HL-PROFIT1 z3_open20] Portfolio backtest, S1's live picks, build2 d3/asm price, slippage_spread_share=0.0, max_open=20 min_abs_z=3.0

Runs ending above the $1000 start: 19/24.

| q | stop | fee | final_equity | total_return | n_trades | win_rate | profit_factor | sharpe | sortino | max_dd_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 706.84 | -0.2932 | 3,744 | 0.1960 | 0.8054 | -3.849 | -4.563 | -0.2932 |
| 0.01 | 0p5 | maker | 1019.44 | 0.0194 | 3,819 | 0.1940 | 1.0129 | 0.301 | 0.409 | -0.1101 |
| 0.01 | 1p0 | taker | 781.15 | -0.2188 | 3,754 | 0.2789 | 0.8937 | -2.214 | -2.758 | -0.2188 |
| 0.01 | 1p0 | maker | 1146.15 | 0.1461 | 3,822 | 0.2802 | 1.0662 | 1.396 | 2.058 | -0.1181 |
| 0.01 | 2p0 | taker | 917.35 | -0.0826 | 3,718 | 0.3889 | 0.9726 | -0.400 | -0.531 | -0.1900 |
| 0.01 | 2p0 | maker | 1355.72 | 0.3557 | 3,767 | 0.3913 | 1.1046 | 2.038 | 2.971 | -0.1052 |
| 0.01 | none | taker | 1590.97 | 0.5910 | 3,280 | 0.5460 | 1.1575 | 2.022 | 2.362 | -0.2154 |
| 0.01 | none | maker | 2334.71 | 1.3347 | 3,314 | 0.5480 | 1.3050 | 3.405 | 4.111 | -0.1987 |
| 0.005 | 0p5 | taker | 902.08 | -0.0979 | 1,908 | 0.2070 | 0.8798 | -1.688 | -2.161 | -0.1259 |
| 0.005 | 0p5 | maker | 1093.07 | 0.0931 | 1,928 | 0.2064 | 1.1255 | 1.601 | 2.331 | -0.0609 |
| 0.005 | 1p0 | taker | 1016.13 | 0.0161 | 1,917 | 0.3026 | 1.0145 | 0.291 | 0.339 | -0.0875 |
| 0.005 | 1p0 | maker | 1232.16 | 0.2322 | 1,935 | 0.3034 | 1.2149 | 3.005 | 3.721 | -0.0461 |
| 0.005 | 2p0 | taker | 1088.05 | 0.0881 | 1,918 | 0.4093 | 1.0583 | 0.831 | 0.747 | -0.1020 |
| 0.005 | 2p0 | maker | 1335.78 | 0.3358 | 1,935 | 0.4109 | 1.2179 | 2.640 | 2.420 | -0.0946 |
| 0.005 | none | taker | 1678.67 | 0.6787 | 1,847 | 0.5696 | 1.3451 | 3.116 | 3.496 | -0.1398 |
| 0.005 | none | maker | 2035.80 | 1.0358 | 1,861 | 0.5707 | 1.4982 | 4.184 | 4.837 | -0.1240 |
| 0.001 | 0p5 | taker | 989.99 | -0.0100 | 399 | 0.2105 | 0.9418 | -0.377 | -0.502 | -0.0372 |
| 0.001 | 0p5 | maker | 1030.63 | 0.0306 | 399 | 0.2105 | 1.2138 | 1.232 | 1.901 | -0.0221 |
| 0.001 | 1p0 | taker | 1034.60 | 0.0346 | 399 | 0.3133 | 1.1597 | 1.036 | 1.210 | -0.0208 |
| 0.001 | 1p0 | maker | 1077.07 | 0.0771 | 399 | 0.3133 | 1.4001 | 2.226 | 2.795 | -0.0161 |
| 0.001 | 2p0 | taker | 1042.08 | 0.0421 | 399 | 0.4185 | 1.1486 | 0.949 | 0.750 | -0.0376 |
| 0.001 | 2p0 | maker | 1084.86 | 0.0849 | 399 | 0.4185 | 1.3198 | 1.855 | 1.495 | -0.0366 |
| 0.001 | none | taker | 1164.30 | 0.1643 | 397 | 0.6121 | 1.4758 | 2.964 | 3.154 | -0.0462 |
| 0.001 | none | maker | 1211.79 | 0.2118 | 398 | 0.6131 | 1.6258 | 3.691 | 4.011 | -0.0399 |

### Costs (USD and share of gross), per run
| q | stop | fee | gross | fee | fee_share | slippage | slip_share | funding_paid | fund_paid_share | funding_received | fund_recv_share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 192.47 | 486.52 | 2.5278 | 0.00 | 0.0000 | 6.37 | 0.0331 | 7.26 | 0.0377 |
| 0.01 | 0p5 | maker | 215.60 | 197.20 | 0.9147 | 0.00 | 0.0000 | 7.75 | 0.0360 | 8.80 | 0.0408 |
| 0.01 | 1p0 | taker | 294.85 | 514.63 | 1.7454 | 0.00 | 0.0000 | 13.07 | 0.0443 | 14.00 | 0.0475 |
| 0.01 | 1p0 | maker | 356.88 | 211.52 | 0.5927 | 0.00 | 0.0000 | 16.56 | 0.0464 | 17.34 | 0.0486 |
| 0.01 | 2p0 | taker | 500.38 | 586.35 | 1.1718 | 0.00 | 0.0000 | 25.67 | 0.0513 | 29.00 | 0.0580 |
| 0.01 | 2p0 | maker | 592.76 | 241.06 | 0.4067 | 0.00 | 0.0000 | 31.89 | 0.0538 | 35.90 | 0.0606 |
| 0.01 | none | taker | 1237.25 | 626.33 | 0.5062 | 0.00 | 0.0000 | 93.07 | 0.0752 | 73.13 | 0.0591 |
| 0.01 | none | maker | 1617.23 | 260.18 | 0.1609 | 0.00 | 0.0000 | 112.48 | 0.0696 | 90.15 | 0.0557 |
| 0.005 | 0p5 | taker | 175.44 | 273.56 | 1.5593 | 0.00 | 0.0000 | 3.24 | 0.0185 | 3.44 | 0.0196 |
| 0.005 | 0p5 | maker | 194.25 | 101.28 | 0.5214 | 0.00 | 0.0000 | 3.75 | 0.0193 | 3.84 | 0.0198 |
| 0.005 | 1p0 | taker | 309.54 | 294.13 | 0.9502 | 0.00 | 0.0000 | 7.64 | 0.0247 | 8.35 | 0.0270 |
| 0.005 | 1p0 | maker | 340.46 | 109.17 | 0.3207 | 0.00 | 0.0000 | 8.59 | 0.0252 | 9.46 | 0.0278 |
| 0.005 | 2p0 | taker | 396.21 | 310.12 | 0.7827 | 0.00 | 0.0000 | 13.26 | 0.0335 | 15.22 | 0.0384 |
| 0.005 | 2p0 | maker | 449.63 | 115.69 | 0.2573 | 0.00 | 0.0000 | 15.21 | 0.0338 | 17.05 | 0.0379 |
| 0.005 | none | taker | 1040.34 | 358.60 | 0.3447 | 0.00 | 0.0000 | 48.25 | 0.0464 | 45.18 | 0.0434 |
| 0.005 | none | maker | 1172.84 | 134.31 | 0.1145 | 0.00 | 0.0000 | 53.64 | 0.0457 | 50.91 | 0.0434 |
| 0.001 | 0p5 | taker | 49.95 | 59.87 | 1.1986 | 0.00 | 0.0000 | 0.77 | 0.0155 | 0.68 | 0.0137 |
| 0.001 | 0p5 | maker | 51.08 | 20.36 | 0.3986 | 0.00 | 0.0000 | 0.79 | 0.0155 | 0.70 | 0.0137 |
| 0.001 | 1p0 | taker | 95.80 | 61.32 | 0.6401 | 0.00 | 0.0000 | 1.87 | 0.0195 | 2.00 | 0.0208 |
| 0.001 | 1p0 | maker | 97.80 | 20.86 | 0.2132 | 0.00 | 0.0000 | 1.91 | 0.0196 | 2.04 | 0.0209 |
| 0.001 | 2p0 | taker | 103.33 | 61.18 | 0.5921 | 0.00 | 0.0000 | 3.26 | 0.0316 | 3.19 | 0.0309 |
| 0.001 | 2p0 | maker | 105.74 | 20.81 | 0.1968 | 0.00 | 0.0000 | 3.34 | 0.0316 | 3.27 | 0.0309 |
| 0.001 | none | taker | 230.69 | 64.81 | 0.2809 | 0.00 | 0.0000 | 9.61 | 0.0417 | 8.04 | 0.0348 |
| 0.001 | none | maker | 235.51 | 22.10 | 0.0938 | 0.00 | 0.0000 | 9.83 | 0.0417 | 8.21 | 0.0349 |

### CAGR (annualised, N days), per run
| q | stop | fee | cagr | cagr_n_days |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.4658 | 202 |
| 0.01 | 0p5 | maker | 0.0354 | 202 |
| 0.01 | 1p0 | taker | -0.3600 | 202 |
| 0.01 | 1p0 | maker | 0.2795 | 202 |
| 0.01 | 2p0 | taker | -0.1443 | 202 |
| 0.01 | 2p0 | maker | 0.7331 | 202 |
| 0.01 | none | taker | 1.3046 | 203 |
| 0.01 | none | maker | 3.5930 | 203 |
| 0.005 | 0p5 | taker | -0.1699 | 202 |
| 0.005 | 0p5 | maker | 0.1744 | 202 |
| 0.005 | 1p0 | taker | 0.0293 | 202 |
| 0.005 | 1p0 | maker | 0.4582 | 202 |
| 0.005 | 2p0 | taker | 0.1647 | 202 |
| 0.005 | 2p0 | maker | 0.6873 | 202 |
| 0.005 | none | taker | 1.5380 | 203 |
| 0.005 | none | maker | 2.5902 | 203 |
| 0.001 | 0p5 | taker | -0.0180 | 202 |
| 0.001 | 0p5 | maker | 0.0560 | 202 |
| 0.001 | 1p0 | taker | 0.0634 | 202 |
| 0.001 | 1p0 | maker | 0.1436 | 202 |
| 0.001 | 2p0 | taker | 0.0773 | 202 |
| 0.001 | 2p0 | maker | 0.1586 | 202 |
| 0.001 | none | taker | 0.3146 | 203 |
| 0.001 | none | maker | 0.4126 | 203 |

### Daily P&L, per run
| q | stop | fee | mean | median | share_positive_days | worst_day | best_day |
|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -1.4441 | -0.9032 | 0.3005 | -41.65 | 31.92 |
| 0.01 | 0p5 | maker | 0.0958 | -0.3237 | 0.4039 | -43.64 | 46.67 |
| 0.01 | 1p0 | taker | -1.0781 | -0.8905 | 0.3547 | -38.55 | 36.18 |
| 0.01 | 1p0 | maker | 0.7199 | -0.0333 | 0.4631 | -38.12 | 53.64 |
| 0.01 | 2p0 | taker | -0.4071 | -0.1596 | 0.4532 | -82.29 | 85.00 |
| 0.01 | 2p0 | maker | 1.7523 | 0.3031 | 0.5222 | -98.26 | 92.40 |
| 0.01 | none | taker | 2.8969 | 1.0255 | 0.5637 | -191.48 | 130.43 |
| 0.01 | none | maker | 6.5427 | 2.3746 | 0.6078 | -213.03 | 147.79 |
| 0.005 | 0p5 | taker | -0.4824 | -0.3989 | 0.3251 | -28.58 | 30.26 |
| 0.005 | 0p5 | maker | 0.4585 | 0.0000 | 0.4039 | -30.95 | 36.99 |
| 0.005 | 1p0 | taker | 0.0795 | 0.0000 | 0.4384 | -38.17 | 35.10 |
| 0.005 | 1p0 | maker | 1.1436 | 0.0000 | 0.4926 | -47.10 | 43.02 |
| 0.005 | 2p0 | taker | 0.4337 | 0.0461 | 0.5025 | -111.44 | 43.62 |
| 0.005 | 2p0 | maker | 1.6541 | 0.3967 | 0.5567 | -117.89 | 53.79 |
| 0.005 | none | taker | 3.3268 | 1.7390 | 0.6029 | -90.37 | 95.73 |
| 0.005 | none | maker | 5.0775 | 2.2721 | 0.6422 | -96.73 | 103.59 |
| 0.001 | 0p5 | taker | -0.0493 | 0.0000 | 0.2069 | -10.07 | 22.51 |
| 0.001 | 0p5 | maker | 0.1509 | 0.0000 | 0.2266 | -9.61 | 23.57 |
| 0.001 | 1p0 | taker | 0.1705 | 0.0000 | 0.2562 | -16.60 | 23.79 |
| 0.001 | 1p0 | maker | 0.3797 | 0.0000 | 0.2857 | -16.52 | 24.87 |
| 0.001 | 2p0 | taker | 0.2073 | 0.0000 | 0.3202 | -37.41 | 24.81 |
| 0.001 | 2p0 | maker | 0.4180 | 0.0000 | 0.3300 | -37.79 | 25.95 |
| 0.001 | none | taker | 0.8054 | 0.0000 | 0.3971 | -26.89 | 30.47 |
| 0.001 | none | maker | 1.0382 | 0.0000 | 0.4167 | -26.81 | 31.95 |

### Trades, per run
| q | stop | fee | win_rate(mu) | stop_share | timeout_share | mean_net | median_net | mean_roc | median_roc | mean_win | mean_loss | mean_holding_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.1960 | 0.7957 | 0.0083 | -0.0783 | -0.3616 | -0.0018 | -0.0085 | 1.5900 | -0.5053 | 56.5 |
| 0.01 | 0p5 | maker | 0.1940 | 0.7979 | 0.0081 | 0.0051 | -0.3292 | 0.0001 | -0.0065 | 1.9742 | -0.4930 | 56.4 |
| 0.01 | 1p0 | taker | 0.2789 | 0.6971 | 0.0240 | -0.0583 | -0.5161 | -0.0013 | -0.0116 | 1.6562 | -0.7790 | 94.9 |
| 0.01 | 1p0 | maker | 0.2802 | 0.6960 | 0.0238 | 0.0382 | -0.5235 | 0.0008 | -0.0097 | 2.0648 | -0.8231 | 95.2 |
| 0.01 | 2p0 | taker | 0.3889 | 0.5543 | 0.0568 | -0.0222 | -0.7620 | -0.0004 | -0.0149 | 1.8642 | -1.4087 | 156.8 |
| 0.01 | 2p0 | maker | 0.3913 | 0.5516 | 0.0571 | 0.0944 | -0.7961 | 0.0017 | -0.0126 | 2.3259 | -1.5802 | 157.8 |
| 0.01 | none | taker | 0.5460 | 0.0000 | 0.4540 | 0.1802 | 1.0469 | 0.0032 | 0.0174 | 2.0959 | -3.1057 | 382.6 |
| 0.01 | none | maker | 0.5480 | 0.0000 | 0.4520 | 0.4028 | 1.3963 | 0.0055 | 0.0192 | 2.6721 | -3.7176 | 382.1 |
| 0.005 | 0p5 | taker | 0.2070 | 0.7872 | 0.0058 | -0.0513 | -0.3872 | -0.0011 | -0.0082 | 1.7702 | -0.5422 | 53.0 |
| 0.005 | 0p5 | maker | 0.2064 | 0.7879 | 0.0057 | 0.0483 | -0.3220 | 0.0010 | -0.0062 | 2.0453 | -0.4878 | 53.2 |
| 0.005 | 1p0 | taker | 0.3026 | 0.6766 | 0.0209 | 0.0084 | -0.5442 | 0.0002 | -0.0108 | 1.8669 | -0.8445 | 90.7 |
| 0.005 | 1p0 | maker | 0.3034 | 0.6755 | 0.0212 | 0.1200 | -0.4904 | 0.0022 | -0.0088 | 2.1409 | -0.8171 | 91.3 |
| 0.005 | 2p0 | taker | 0.4093 | 0.5412 | 0.0495 | 0.0459 | -0.7049 | 0.0010 | -0.0132 | 1.9162 | -1.3931 | 146.2 |
| 0.005 | 2p0 | maker | 0.4109 | 0.5380 | 0.0512 | 0.1735 | -0.6655 | 0.0031 | -0.0112 | 2.2005 | -1.4245 | 148.0 |
| 0.005 | none | taker | 0.5696 | 0.0000 | 0.4304 | 0.3674 | 1.1302 | 0.0059 | 0.0181 | 2.2118 | -3.0210 | 366.2 |
| 0.005 | none | maker | 0.5707 | 0.0000 | 0.4293 | 0.5566 | 1.3605 | 0.0079 | 0.0200 | 2.5324 | -3.2949 | 365.9 |
| 0.001 | 0p5 | taker | 0.2105 | 0.7794 | 0.0100 | -0.0251 | -0.3926 | -0.0005 | -0.0079 | 1.8606 | -0.5509 | 55.3 |
| 0.001 | 0p5 | maker | 0.2105 | 0.7794 | 0.0100 | 0.0768 | -0.2983 | 0.0015 | -0.0058 | 1.9989 | -0.4592 | 55.3 |
| 0.001 | 1p0 | taker | 0.3133 | 0.6491 | 0.0376 | 0.0867 | -0.4979 | 0.0017 | -0.0098 | 1.9334 | -0.8057 | 97.5 |
| 0.001 | 1p0 | maker | 0.3133 | 0.6491 | 0.0376 | 0.1932 | -0.4063 | 0.0038 | -0.0079 | 2.0589 | -0.7188 | 97.5 |
| 0.001 | 2p0 | taker | 0.4185 | 0.5213 | 0.0602 | 0.1055 | -0.5710 | 0.0021 | -0.0112 | 1.8586 | -1.2642 | 150.0 |
| 0.001 | 2p0 | maker | 0.4185 | 0.5213 | 0.0602 | 0.2127 | -0.4899 | 0.0041 | -0.0094 | 1.9563 | -1.2060 | 150.0 |
| 0.001 | none | taker | 0.6121 | 0.0000 | 0.3879 | 0.4139 | 0.9628 | 0.0079 | 0.0181 | 1.9304 | -2.5965 | 348.2 |
| 0.001 | none | maker | 0.6131 | 0.0000 | 0.3869 | 0.5321 | 1.0700 | 0.0099 | 0.0199 | 2.0380 | -2.6442 | 347.7 |

### Skips by reason, per run
| q | stop | fee | book_full | margin | min_order |
|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 2 | 79 | 238 |
| 0.01 | 0p5 | maker | 7 | 73 | 164 |
| 0.01 | 1p0 | taker | 6 | 93 | 210 |
| 0.01 | 1p0 | maker | 21 | 78 | 142 |
| 0.01 | 2p0 | taker | 53 | 137 | 155 |
| 0.01 | 2p0 | maker | 83 | 121 | 92 |
| 0.01 | none | taker | 146 | 526 | 111 |
| 0.01 | none | maker | 178 | 510 | 61 |
| 0.005 | 0p5 | taker | 0 | 22 | 116 |
| 0.005 | 0p5 | maker | 1 | 22 | 95 |
| 0.005 | 1p0 | taker | 1 | 26 | 102 |
| 0.005 | 1p0 | maker | 1 | 26 | 84 |
| 0.005 | 2p0 | taker | 7 | 34 | 87 |
| 0.005 | 2p0 | maker | 7 | 35 | 69 |
| 0.005 | none | taker | 36 | 104 | 59 |
| 0.005 | none | maker | 47 | 91 | 47 |
| 0.001 | 0p5 | taker | 0 | 0 | 35 |
| 0.001 | 0p5 | maker | 0 | 0 | 35 |
| 0.001 | 1p0 | taker | 0 | 0 | 35 |
| 0.001 | 1p0 | maker | 0 | 0 | 35 |
| 0.001 | 2p0 | taker | 0 | 0 | 35 |
| 0.001 | 2p0 | maker | 0 | 0 | 35 |
| 0.001 | none | taker | 0 | 4 | 33 |
| 0.001 | none | maker | 0 | 4 | 32 |

### Leverage and risk, per run
| q | stop | fee | peak_margin_used | mean_open | max_open | n_liquidations |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 930.64 | 2.17 | 20 | 0 |
| 0.01 | 0p5 | maker | 1038.12 | 2.17 | 20 | 0 |
| 0.01 | 1p0 | taker | 974.10 | 2.73 | 20 | 0 |
| 0.01 | 1p0 | maker | 1116.51 | 2.75 | 20 | 0 |
| 0.01 | 2p0 | taker | 1107.75 | 3.41 | 20 | 0 |
| 0.01 | 2p0 | maker | 1321.85 | 3.47 | 20 | 0 |
| 0.01 | none | taker | 1572.26 | 5.68 | 20 | 0 |
| 0.01 | none | maker | 2249.98 | 5.73 | 20 | 0 |
| 0.005 | 0p5 | taker | 960.50 | 1.70 | 20 | 0 |
| 0.005 | 0p5 | maker | 1015.61 | 1.70 | 20 | 0 |
| 0.005 | 1p0 | taker | 995.73 | 2.08 | 20 | 0 |
| 0.005 | 1p0 | maker | 1097.65 | 2.09 | 20 | 0 |
| 0.005 | 2p0 | taker | 1067.97 | 2.50 | 20 | 0 |
| 0.005 | 2p0 | maker | 1181.59 | 2.53 | 20 | 0 |
| 0.005 | none | taker | 1538.38 | 3.95 | 20 | 0 |
| 0.005 | none | maker | 1843.29 | 3.96 | 20 | 0 |
| 0.001 | 0p5 | taker | 552.79 | 1.32 | 11 | 0 |
| 0.001 | 0p5 | maker | 564.55 | 1.32 | 11 | 0 |
| 0.001 | 1p0 | taker | 642.52 | 1.59 | 13 | 0 |
| 0.001 | 1p0 | maker | 645.55 | 1.59 | 13 | 0 |
| 0.001 | 2p0 | taker | 642.53 | 1.61 | 13 | 0 |
| 0.001 | 2p0 | maker | 645.55 | 1.61 | 13 | 0 |
| 0.001 | none | taker | 947.54 | 2.09 | 19 | 0 |
| 0.001 | none | maker | 951.83 | 2.09 | 19 | 0 |

### Liquidation events, per run
none, in any of the 24 runs.

### Splits: top/bottom 10 coins (net of trades involving the coin, each trade counted for both coins) and pairs (one run per q, stop=none, fee=maker; see the full section file for all 24)
**q0.01_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 253.49 |
| MEGA | 204.91 |
| YZY | 173.85 |
| FOGO | 144.33 |
| NOT | 123.27 |
| MAVIA | 118.65 |
| MEW | 118.26 |
| STABLE | 72.66 |
| ARK | 69.87 |
| NEAR | 66.90 |
**q0.01_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| VINE | -47.04 |
| KAITO | -47.73 |
| POL | -48.80 |
| ORDI | -59.92 |
| SAGA | -60.45 |
| AVNT | -66.16 |
| DYM | -66.27 |
| DOGE | -67.81 |
| INIT | -68.11 |
| XPL | -157.15 |
**q0.01_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| YZY/ZETA | 22.55 |
| HMSTR/TST | 22.22 |
| YZY/ZRO | 18.45 |
| FOGO/MAVIA | 18.13 |
| CHILLGUY/FOGO | 18.08 |
| YZY/kSHIB | 17.64 |
| FOGO/MEGA | 17.45 |
| JUP/LINK | 16.15 |
| AR/ZEC | 15.16 |
| BERA/MEGA | 14.93 |
**q0.01_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| ETC/XPL | -23.30 |
| DYM/INIT | -23.33 |
| POL/XPL | -23.62 |
| BANANA/TNSR | -23.84 |
| DOOD/INIT | -24.10 |
| LDO/XPL | -24.97 |
| BERA/DOGE | -25.97 |
| DOOD/ORDI | -28.97 |
| SYRUP/UNI | -33.08 |
| SUI/XPL | -50.76 |

**q0.005_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 152.63 |
| YZY | 126.91 |
| MEGA | 119.36 |
| TST | 115.02 |
| FOGO | 112.11 |
| NOT | 68.99 |
| MEW | 63.64 |
| MAVIA | 53.19 |
| STABLE | 53.05 |
| ASTER | 52.49 |
**q0.005_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| SAND | -23.62 |
| XPL | -25.16 |
| kBONK | -26.18 |
| BRETT | -27.51 |
| TAO | -29.34 |
| TIA | -29.74 |
| SOL | -31.07 |
| DOGE | -50.73 |
| VINE | -79.05 |
| DYM | -87.47 |
**q0.005_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| YZY/ZETA | 20.82 |
| HMSTR/TST | 19.43 |
| YZY/ZRO | 17.03 |
| CHILLGUY/FOGO | 16.67 |
| FOGO/MAVIA | 16.51 |
| MELANIA/TST | 15.57 |
| TST/ZEC | 15.17 |
| JUP/TST | 13.69 |
| YZY/kSHIB | 13.17 |
| FARTCOIN/HMSTR | 12.38 |
**q0.005_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| BRETT/XPL | -16.66 |
| SOPH/XLM | -16.87 |
| IOTA/PYTH | -18.08 |
| CFX/KAITO | -19.68 |
| BERA/SOL | -19.99 |
| TAO/kPEPE | -20.40 |
| TIA/XPL | -20.99 |
| DOOD/INIT | -21.89 |
| BERA/DOGE | -22.48 |
| TAO/kBONK | -22.66 |

**q0.001_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| FOGO | 60.66 |
| HMSTR | 49.19 |
| TST | 40.32 |
| ASTER | 29.51 |
| ZRO | 24.95 |
| MEGA | 20.43 |
| NOT | 16.34 |
| GMX | 16.00 |
| XRP | 15.40 |
| CHILLGUY | 15.02 |
**q0.001_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| GRASS | -10.88 |
| kPEPE | -11.88 |
| INIT | -13.73 |
| VVV | -16.02 |
| ZK | -16.62 |
| SAGA | -17.34 |
| TAO | -18.50 |
| VINE | -18.72 |
| ZEC | -23.88 |
| DYM | -25.96 |
**q0.001_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| FOGO/MAVIA | 16.42 |
| HMSTR/TST | 15.53 |
| MELANIA/TST | 12.45 |
| FOGO/STABLE | 11.79 |
| JUP/TST | 10.94 |
| CHILLGUY/FOGO | 8.68 |
| FOGO/TON | 7.02 |
| GMX/TST | 6.61 |
| AVAX/UNI | 6.51 |
| YZY/ZRO | 6.25 |
**q0.001_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| TST/ZEREBRO | -5.34 |
| TNSR/XPL | -5.74 |
| HYPE/PURR | -5.94 |
| ANIME/SOL | -7.91 |
| MEW/ZK | -8.95 |
| GRASS/JUP | -9.43 |
| ORDI/ZK | -9.72 |
| DOOD/INIT | -14.49 |
| SAGA/VVV | -16.02 |
| TAO/kPEPE | -16.41 |

### Drawdown and distance to liquidation, per run
| q | stop | fee | max_dd_usd | max_dd_pct | dd_start | dd_bottom | dd_recovery | longest_underwater_days | min_dist_ratio | median_dist_ratio | date_of_min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -293.16 | -0.2932 | 2025-12-20 | 2026-07-11 | None | 203 | 2.1225 | 12.2546 | 2026-03-16 |
| 0.01 | 0p5 | maker | -118.80 | -0.1101 | 2026-02-09 | 2026-04-19 | None | 152 | 2.1210 | 12.2441 | 2026-03-16 |
| 0.01 | 1p0 | taker | -218.85 | -0.2188 | 2025-12-20 | 2026-07-11 | None | 203 | 2.0978 | 11.0781 | 2026-03-16 |
| 0.01 | 1p0 | maker | -138.61 | -0.1181 | 2026-02-09 | 2026-04-18 | 2026-06-28 | 138 | 2.0972 | 10.9276 | 2026-03-16 |
| 0.01 | 2p0 | taker | -215.13 | -0.1900 | 2026-02-09 | 2026-07-11 | None | 152 | 2.0978 | 9.4556 | 2026-03-16 |
| 0.01 | 2p0 | maker | -140.95 | -0.1052 | 2026-03-28 | 2026-04-18 | 2026-05-03 | 67 | 2.1037 | 9.3701 | 2026-03-16 |
| 0.01 | none | taker | -292.64 | -0.2154 | 2026-02-11 | 2026-04-05 | 2026-05-03 | 80 | 2.0738 | 6.0875 | 2026-01-02 |
| 0.01 | none | maker | -314.23 | -0.1987 | 2026-02-11 | 2026-02-15 | 2026-04-24 | 71 | 2.0755 | 6.0150 | 2026-01-02 |
| 0.005 | 0p5 | taker | -125.91 | -0.1259 | 2025-12-20 | 2026-05-02 | None | 203 | 2.1384 | 19.9980 | 2026-02-22 |
| 0.005 | 0p5 | maker | -65.48 | -0.0609 | 2026-02-09 | 2026-05-02 | 2026-06-24 | 134 | 2.1394 | 19.9993 | 2026-02-22 |
| 0.005 | 1p0 | taker | -93.32 | -0.0875 | 2026-02-09 | 2026-05-02 | None | 152 | 2.1337 | 19.8729 | 2026-02-22 |
| 0.005 | 1p0 | maker | -53.69 | -0.0461 | 2026-02-09 | 2026-04-18 | 2026-05-04 | 83 | 2.1347 | 19.8618 | 2026-02-22 |
| 0.005 | 2p0 | taker | -115.40 | -0.1020 | 2026-04-16 | 2026-04-18 | None | 86 | 2.1323 | 16.1811 | 2026-02-22 |
| 0.005 | 2p0 | maker | -122.13 | -0.0946 | 2026-04-16 | 2026-04-18 | 2026-05-04 | 45 | 2.1333 | 16.1869 | 2026-02-22 |
| 0.005 | none | taker | -191.11 | -0.1398 | 2026-02-11 | 2026-03-22 | 2026-04-20 | 67 | 2.0973 | 11.6323 | 2026-02-15 |
| 0.005 | none | maker | -186.11 | -0.1240 | 2026-02-11 | 2026-03-22 | 2026-04-17 | 64 | 2.0984 | 11.7421 | 2026-02-15 |
| 0.001 | 0p5 | taker | -37.70 | -0.0372 | 2026-01-29 | 2026-05-03 | None | 163 | 3.6926 | 39.8905 | 2026-02-22 |
| 0.001 | 0p5 | maker | -22.78 | -0.0221 | 2026-01-29 | 2026-04-18 | 2026-07-08 | 159 | 3.6936 | 39.8923 | 2026-02-22 |
| 0.001 | 1p0 | taker | -20.88 | -0.0208 | 2025-12-23 | 2025-12-31 | 2026-01-02 | 86 | 3.6895 | 39.8013 | 2026-02-22 |
| 0.001 | 1p0 | maker | -17.14 | -0.0161 | 2026-04-16 | 2026-04-18 | 2026-06-22 | 66 | 3.6905 | 39.8031 | 2026-02-22 |
| 0.001 | 2p0 | taker | -39.32 | -0.0376 | 2026-04-16 | 2026-04-19 | None | 86 | 3.6873 | 39.6664 | 2026-02-22 |
| 0.001 | 2p0 | maker | -39.31 | -0.0366 | 2026-04-16 | 2026-04-19 | 2026-06-19 | 63 | 3.6883 | 39.6682 | 2026-02-22 |
| 0.001 | none | taker | -51.47 | -0.0462 | 2026-02-10 | 2026-04-06 | 2026-04-17 | 65 | 2.5586 | 38.4163 | 2025-12-31 |
| 0.001 | none | maker | -45.32 | -0.0399 | 2026-02-10 | 2026-04-06 | 2026-04-16 | 64 | 2.5607 | 38.4180 | 2025-12-31 |

### Monthly (fold) total P&L, per run
All 7 test blocks start/end exactly at 00:00:00 UTC (not mid-day). "outside" is the exit spill after fold 7's nominal end; sum(fold totals) + outside reconciles to final_equity - start to 1e-6 (asserted in the generator).

**q0.01_stop0p5_feetaker** (n_months_positive=0/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -80.44 | -0.0804 |
| 2 | 30 | -42.63 | -0.0464 |
| 3 | 30 | -31.90 | -0.0364 |
| 4 | 30 | -88.90 | -0.1052 |
| 5 | 30 | -14.20 | -0.0188 |
| 6 | 30 | -10.52 | -0.0142 |
| 7 | 23 | -24.57 | -0.0336 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 18.66 | 0.0187 |
| 2 | 30 | 34.66 | 0.0340 |
| 3 | 30 | -19.44 | -0.0185 |
| 4 | 30 | -73.93 | -0.0715 |
| 5 | 30 | 47.02 | 0.0490 |
| 6 | 30 | 7.27 | 0.0072 |
| 7 | 23 | 5.20 | 0.0051 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feetaker** (n_months_positive=1/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -66.46 | -0.0665 |
| 2 | 30 | -0.97 | -0.0010 |
| 3 | 30 | -37.25 | -0.0399 |
| 4 | 30 | -81.88 | -0.0915 |
| 5 | 30 | 2.81 | 0.0034 |
| 6 | 30 | -7.17 | -0.0088 |
| 7 | 23 | -27.93 | -0.0345 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 45.21 | 0.0452 |
| 2 | 30 | 88.84 | 0.0850 |
| 3 | 30 | -26.82 | -0.0237 |
| 4 | 30 | -62.72 | -0.0567 |
| 5 | 30 | 77.66 | 0.0743 |
| 6 | 30 | 16.87 | 0.0150 |
| 7 | 23 | 7.12 | 0.0062 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feetaker** (n_months_positive=3/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 74.85 | 0.0748 |
| 2 | 30 | 35.08 | 0.0326 |
| 3 | 30 | -44.59 | -0.0402 |
| 4 | 30 | -124.26 | -0.1166 |
| 5 | 30 | 58.45 | 0.0621 |
| 6 | 30 | -19.64 | -0.0196 |
| 7 | 23 | -62.54 | -0.0638 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feemaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 198.61 | 0.1986 |
| 2 | 30 | 139.23 | 0.1162 |
| 3 | 30 | -26.74 | -0.0200 |
| 4 | 30 | -94.32 | -0.0719 |
| 5 | 30 | 172.49 | 0.1418 |
| 6 | 30 | 3.76 | 0.0027 |
| 7 | 23 | -37.32 | -0.0268 |
| outside | 0 | 0.00 | n/a |

**q0.01_stopnone_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 226.54 | 0.2265 |
| 2 | 30 | -62.61 | -0.0510 |
| 3 | 30 | -82.41 | -0.0708 |
| 4 | 30 | 69.51 | 0.0643 |
| 5 | 30 | 291.57 | 0.2533 |
| 6 | 30 | -28.57 | -0.0198 |
| 7 | 23 | 170.78 | 0.1208 |
| outside | 1 | 6.16 | n/a |

**q0.01_stopnone_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 378.54 | 0.3785 |
| 2 | 30 | -2.14 | -0.0016 |
| 3 | 30 | -72.52 | -0.0527 |
| 4 | 30 | 161.11 | 0.1236 |
| 5 | 30 | 499.24 | 0.3408 |
| 6 | 30 | 7.44 | 0.0038 |
| 7 | 23 | 353.39 | 0.1792 |
| outside | 1 | 9.65 | n/a |

**q0.005_stop0p5_feetaker** (n_months_positive=2/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | -22.19 | -0.0222 |
| 2 | 30 | -12.10 | -0.0124 |
| 3 | 30 | -18.53 | -0.0192 |
| 4 | 30 | -56.48 | -0.0596 |
| 5 | 30 | -9.25 | -0.0104 |
| 6 | 30 | 4.42 | 0.0050 |
| 7 | 23 | 16.22 | 0.0183 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 41.22 | 0.0412 |
| 2 | 30 | 27.02 | 0.0260 |
| 3 | 30 | -9.54 | -0.0089 |
| 4 | 30 | -45.93 | -0.0434 |
| 5 | 30 | 22.50 | 0.0222 |
| 6 | 30 | 16.34 | 0.0158 |
| 7 | 23 | 41.45 | 0.0394 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 13.17 | 0.0132 |
| 2 | 30 | 30.50 | 0.0301 |
| 3 | 30 | -18.98 | -0.0182 |
| 4 | 30 | -48.33 | -0.0472 |
| 5 | 30 | 8.55 | 0.0088 |
| 6 | 30 | 5.95 | 0.0060 |
| 7 | 23 | 25.27 | 0.0255 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 78.45 | 0.0785 |
| 2 | 30 | 77.75 | 0.0721 |
| 3 | 30 | -9.70 | -0.0084 |
| 4 | 30 | -33.89 | -0.0296 |
| 5 | 30 | 44.67 | 0.0402 |
| 6 | 30 | 19.30 | 0.0167 |
| 7 | 23 | 55.58 | 0.0472 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 69.82 | 0.0698 |
| 2 | 30 | 57.24 | 0.0535 |
| 3 | 30 | -21.31 | -0.0189 |
| 4 | 30 | -88.32 | -0.0799 |
| 5 | 30 | 39.85 | 0.0392 |
| 6 | 30 | 6.77 | 0.0064 |
| 7 | 23 | 24.00 | 0.0226 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 138.19 | 0.1382 |
| 2 | 30 | 108.94 | 0.0957 |
| 3 | 30 | -11.00 | -0.0088 |
| 4 | 30 | -65.34 | -0.0529 |
| 5 | 30 | 87.69 | 0.0749 |
| 6 | 30 | 21.94 | 0.0174 |
| 7 | 23 | 55.35 | 0.0432 |
| outside | 0 | 0.00 | n/a |

**q0.005_stopnone_feetaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 224.24 | 0.2242 |
| 2 | 30 | 40.21 | 0.0328 |
| 3 | 30 | -77.20 | -0.0611 |
| 4 | 30 | 163.52 | 0.1377 |
| 5 | 30 | 128.23 | 0.0949 |
| 6 | 30 | 32.30 | 0.0218 |
| 7 | 23 | 160.85 | 0.1064 |
| outside | 1 | 6.51 | n/a |

**q0.005_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 298.49 | 0.2985 |
| 2 | 30 | 98.61 | 0.0759 |
| 3 | 30 | -71.79 | -0.0514 |
| 4 | 30 | 208.95 | 0.1577 |
| 5 | 30 | 203.31 | 0.1325 |
| 6 | 30 | 57.42 | 0.0330 |
| 7 | 23 | 232.38 | 0.1295 |
| outside | 1 | 8.43 | n/a |

**q0.001_stop0p5_feetaker** (n_months_positive=3/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 6.89 | 0.0069 |
| 2 | 30 | -1.47 | -0.0015 |
| 3 | 30 | -4.77 | -0.0047 |
| 4 | 30 | -20.38 | -0.0204 |
| 5 | 30 | -3.99 | -0.0041 |
| 6 | 30 | 5.00 | 0.0051 |
| 7 | 23 | 8.72 | 0.0089 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 22.05 | 0.0220 |
| 2 | 30 | 4.52 | 0.0044 |
| 3 | 30 | -1.77 | -0.0017 |
| 4 | 30 | -16.91 | -0.0165 |
| 5 | 30 | 3.49 | 0.0035 |
| 6 | 30 | 6.52 | 0.0064 |
| 7 | 23 | 12.74 | 0.0125 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feetaker** (n_months_positive=4/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 17.22 | 0.0172 |
| 2 | 30 | 10.64 | 0.0105 |
| 3 | 30 | -1.19 | -0.0012 |
| 4 | 30 | -7.36 | -0.0072 |
| 5 | 30 | -1.40 | -0.0014 |
| 6 | 30 | 4.47 | 0.0044 |
| 7 | 23 | 12.22 | 0.0120 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 32.54 | 0.0325 |
| 2 | 30 | 16.95 | 0.0164 |
| 3 | 30 | 1.97 | 0.0019 |
| 4 | 30 | -3.42 | -0.0032 |
| 5 | 30 | 6.47 | 0.0062 |
| 6 | 30 | 6.02 | 0.0057 |
| 7 | 23 | 16.54 | 0.0156 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feetaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 14.12 | 0.0141 |
| 2 | 30 | 12.30 | 0.0121 |
| 3 | 30 | -3.55 | -0.0035 |
| 4 | 30 | -16.68 | -0.0163 |
| 5 | 30 | 21.75 | 0.0216 |
| 6 | 30 | 5.96 | 0.0058 |
| 7 | 23 | 8.17 | 0.0079 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feemaker** (n_months_positive=5/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 29.39 | 0.0294 |
| 2 | 30 | 18.63 | 0.0181 |
| 3 | 30 | -0.46 | -0.0004 |
| 4 | 30 | -13.01 | -0.0124 |
| 5 | 30 | 30.34 | 0.0293 |
| 6 | 30 | 7.59 | 0.0071 |
| 7 | 23 | 12.37 | 0.0115 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feetaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 79.66 | 0.0797 |
| 2 | 30 | 14.81 | 0.0137 |
| 3 | 30 | -22.22 | -0.0203 |
| 4 | 30 | 65.60 | 0.0612 |
| 5 | 30 | 4.66 | 0.0041 |
| 6 | 30 | 8.58 | 0.0075 |
| 7 | 23 | 11.14 | 0.0097 |
| outside | 1 | 2.07 | n/a |

**q0.001_stopnone_feemaker** (n_months_positive=6/7):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 1 | 30 | 95.32 | 0.0953 |
| 2 | 30 | 21.66 | 0.0198 |
| 3 | 30 | -19.25 | -0.0172 |
| 4 | 30 | 71.69 | 0.0653 |
| 5 | 30 | 13.65 | 0.0117 |
| 6 | 30 | 10.46 | 0.0088 |
| 7 | 23 | 16.05 | 0.0135 |
| outside | 1 | 2.21 | n/a |

### EV check (stop=none only; fold 1 not scored, no earlier test month to fit on)
EV quintiles rank realised net monotonically (quintile 0 to 4 non-decreasing) in 0/6 tables (e.g. q0.01_feetaker: quintile 1 mean_realised_net=0.5007 is above quintile 2's 0.3238). EV here is descriptive only -- it does not rank realised net in these tables, and no claim that it predicts profit should be drawn from this table.

**q0.01_feetaker** (n_scored=2434):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 487 | 0.5632 | -0.0239 |
| 1 | 502 | 0.6610 | 0.5007 |
| 2 | 509 | 0.7856 | 0.3238 |
| 3 | 587 | 0.9255 | -0.1574 |
| 4 | 349 | 1.1536 | 0.1540 |

**q0.01_feemaker** (n_scored=2465):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 621 | 0.7841 | 0.5332 |
| 1 | 389 | 0.9112 | 0.5971 |
| 2 | 486 | 1.0195 | 0.5089 |
| 3 | 533 | 1.1445 | -0.0104 |
| 4 | 436 | 1.3600 | 0.3501 |

**q0.005_feetaker** (n_scored=1330):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 276 | 0.7419 | 0.4743 |
| 1 | 347 | 0.8546 | 0.5945 |
| 2 | 242 | 0.9407 | 0.1095 |
| 3 | 273 | 1.0158 | 0.0144 |
| 4 | 192 | 1.2412 | 0.4600 |

**q0.005_feemaker** (n_scored=1343):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 270 | 0.9180 | 0.6666 |
| 1 | 311 | 1.0311 | 0.8409 |
| 2 | 233 | 1.1092 | 0.5409 |
| 3 | 318 | 1.1735 | 0.0657 |
| 4 | 211 | 1.4144 | 0.7129 |

**q0.001_feetaker** (n_scored=257):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 57 | 0.8600 | 0.5064 |
| 1 | 52 | 0.9780 | 1.2513 |
| 2 | 55 | 1.0352 | -0.2260 |
| 3 | 78 | 1.1804 | 0.0935 |
| 4 | 15 | 1.3138 | -0.2771 |

**q0.001_feemaker** (n_scored=258):
| quintile | n | mean_ev | mean_realised_net |
|---|---|---|---|
| 0 | 58 | 0.9835 | 0.6273 |
| 1 | 52 | 1.1017 | 1.3999 |
| 2 | 55 | 1.1572 | -0.1124 |
| 3 | 77 | 1.3006 | 0.2628 |
| 4 | 16 | 1.4322 | -0.4218 |

### cost-share diagnostic (OVERLAPPING accounts across the 24 runs, not a combined P&L)
n_trades=47,656 gross=10,056.02 fee=5,151.97 funding_net=34.66 net=4,869.39 fee_share_of_gross=0.5123

### Known gaps
- slippage excluded by the user's choice (legs are small); costs are a lower bound and results an upper bound (optimistic).
- max_leverage is today's snapshot (hindsight); limits were different in the past.
- liquidation is checked on 1-minute closes; a move inside a minute can liquidate earlier.
- maker fills are assumed to fill; in practice they may not.
- the test months were already used for the cut-off, the deep dive and the calibration: results are optimistic until the vault or paper-trading check.
- in-sample: the |z| >= 3.0 threshold was chosen after seeing these test months' results; these numbers are not evidence for the rule until the vault or paper-trading check.

### Equity curve PNGs
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feetaker_z3_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feemaker_z3_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feetaker_z3_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feemaker_z3_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feetaker_z3_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feemaker_z3_open20.png
Full section (all 24 runs' splits, identical per-run tables): research/dislocation_model/logs/s1_profit1_numbers_section_z3_open20.md

## [HL-PROFIT1 horizons] Do the 2 h and 5 h predictions show which picks revert fast? (DESCRIPTIVE ONLY)

Descriptive only; the test months were already used for the cut-off and the calibration; no exit rule or filter chosen; any lead needs fresh data.

Test months only (folds 1-7). Picks: Rule A on raw p_10h. Probabilities: isotonic-corrected (S1-H). Quintiles from average rank over all picks of that q (ties share a bin). Trades: base HL-PROFIT1 logs, stop none, open cap 10, net / notional per traded pick. traded_* columns: traded picks only (subset set by the account's capacity -- the $1,000 account skipped picks when its book was full); n_traded is printed per bin. Script research/model/s1_profit1_horizons.py; log research/model/logs/s1/s1_profit1_horizons.log.

Receipts (script shas, trade counts, cross-checks), copied from the log:
```
[HORIZONS] sha256 s1_profit1_horizons.py: 028b58c55d8eafdb022162e84bd2eaa5a8d3506c54399d85be3807afe37b3f84
[HORIZONS] sha256 s1h_recalibration.py: 6e6a5ae53bfd517ccb37646ab70b8d1e949d99cc0f09edcaf44a126a2d844db5
[HORIZONS] sha256 harness.py: 423328afc950252fe37d5fbc7fb4c25d97475b36abe3860542357e5481ce56c7
[HORIZONS] start 2026-11-11T05:34:31Z UTC; test months only (folds 1-7); no vault row read
[HORIZONS] frame built: 3,097,060 test-month events (folds 1-7) [38s]
[HORIZONS] trades q=0.01 fee=maker: 8,069 trades from trades_q0.01_stopnone_feemaker.parquet; exit_reason counts {'mu': 5714, 'timeout': 2355}
[HORIZONS] trades q=0.01 fee=taker: 8,078 trades from trades_q0.01_stopnone_feetaker.parquet; exit_reason counts {'mu': 5707, 'timeout': 2371}
[HORIZONS] trades q=0.005 fee=maker: 6,595 trades from trades_q0.005_stopnone_feemaker.parquet; exit_reason counts {'mu': 4746, 'timeout': 1849}
[HORIZONS] trades q=0.005 fee=taker: 6,587 trades from trades_q0.005_stopnone_feetaker.parquet; exit_reason counts {'mu': 4719, 'timeout': 1868}
[HORIZONS] trades q=0.001 fee=maker: 2,583 trades from trades_q0.001_stopnone_feemaker.parquet; exit_reason counts {'mu': 1924, 'timeout': 659}
[HORIZONS] trades q=0.001 fee=taker: 2,573 trades from trades_q0.001_stopnone_feetaker.parquet; exit_reason counts {'mu': 1914, 'timeout': 659}
[HORIZONS] cross-check q=0.01 fee=maker: 8,069 traded picks, max |iso_10h - p_cal_10h| = 0.000e+00
[HORIZONS] cross-check q=0.01 fee=taker: 8,078 traded picks, max |iso_10h - p_cal_10h| = 0.000e+00
[HORIZONS] cross-check q=0.005 fee=maker: 6,595 traded picks, max |iso_10h - p_cal_10h| = 0.000e+00
[HORIZONS] cross-check q=0.005 fee=taker: 6,587 traded picks, max |iso_10h - p_cal_10h| = 0.000e+00
[HORIZONS] cross-check q=0.001 fee=maker: 2,583 traded picks, max |iso_10h - p_cal_10h| = 0.000e+00
[HORIZONS] cross-check q=0.001 fee=taker: 2,573 traded picks, max |iso_10h - p_cal_10h| = 0.000e+00
```

### q = 0.01: 35,629 picks; distinct corrected levels p_2h/p_5h/p_10h = 188/187/137

#### Q1 (q=0.01): does each horizon rank its own outcome? (quintiles of corrected p_h; actual reach_h)
h = 2 h
```
              n  actual_reach  mean_corrected_p
quintile                                       
1          7028        0.3028            0.2896
2          5786        0.3406            0.3123
3         10006        0.3301            0.3341
4          5771        0.3724            0.3646
5          7038        0.3983            0.4129
```
h = 5 h
```
             n  actual_reach  mean_corrected_p
quintile                                      
1         7064        0.5068            0.4941
2         7450        0.5188            0.5112
3         8298        0.5499            0.5358
4         5345        0.5676            0.5595
5         7472        0.5946            0.6140
```
h = 10 h
```
             n  actual_reach  mean_corrected_p
quintile                                      
1         6607        0.6602            0.6366
2         7094        0.6525            0.6511
3         7432        0.6773            0.6734
4         8511        0.6738            0.6924
5         5985        0.7285            0.7446
```

#### Q2 (q=0.01): speed by corrected p_2h quintile, fee=maker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
              n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                          
1          7028    0.3028    0.5053     0.6414     4508    130.0000  178.4565       828         322.0628                    0.0012
2          5786    0.3406    0.5460     0.6782     3924    120.0000  170.3626      1182         298.1599                    0.0017
3         10006    0.3301    0.5328     0.6701     6705    122.0000  172.1908      1662         297.1071                    0.0015
4          5771    0.3724    0.5670     0.6845     3950    103.0000  157.3516      1917         282.5216                    0.0010
5          7038    0.3983    0.5928     0.7151     5033     97.0000  153.3100      2480         263.5597                    0.0014
```
#### Q2 (q=0.01): speed by corrected p_2h quintile, fee=taker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
              n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                          
1          7028    0.3028    0.5053     0.6414     4508    130.0000  178.4565       827         327.1040                    0.0002
2          5786    0.3406    0.5460     0.6782     3924    120.0000  170.3626      1171         301.2989                    0.0011
3         10006    0.3301    0.5328     0.6701     6705    122.0000  172.1908      1644         295.2001                    0.0010
4          5771    0.3724    0.5670     0.6845     3950    103.0000  157.3516      1928         277.9829                    0.0005
5          7038    0.3983    0.5928     0.7151     5033     97.0000  153.3100      2508         263.7440                    0.0007
```
#### Q2 (q=0.01): speed by corrected p_5h quintile, fee=maker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
             n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                         
1         7064    0.3041    0.5068     0.6457     4561    131.0000  179.1640       746         324.6247                    0.0013
2         7450    0.3110    0.5188     0.6526     4862    128.0000  177.4947      1151         300.6308                    0.0016
3         8298    0.3491    0.5499     0.6861     5693    116.0000  167.3311      1706         294.3869                    0.0016
4         5345    0.3717    0.5676     0.6829     3650    103.0000  156.8085      1816         286.0452                    0.0010
5         7472    0.4022    0.5946     0.7165     5354     96.0000  152.3270      2650         263.4826                    0.0014
```
#### Q2 (q=0.01): speed by corrected p_5h quintile, fee=taker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
             n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                         
1         7064    0.3041    0.5068     0.6457     4561    131.0000  179.1640       754         329.1512                    0.0002
2         7450    0.3110    0.5188     0.6526     4862    128.0000  177.4947      1142         304.6918                    0.0010
3         8298    0.3491    0.5499     0.6861     5693    116.0000  167.3311      1688         292.9028                    0.0011
4         5345    0.3717    0.5676     0.6829     3650    103.0000  156.8085      1821         281.0977                    0.0005
5         7472    0.4022    0.5946     0.7165     5354     96.0000  152.3270      2673         263.2357                    0.0007
```

#### Q3 (q=0.01): inside each corrected-p_10h quintile, split by corrected p_2h vs the median of that quintile's own p_2h (above = strictly greater), fee=maker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_2h > med     0.2950  2932    0.3291    0.5372     0.6760     1982    125.0000  174.0247       479         283.5491                    0.0024
             p_2h <= med    0.2950  3675    0.3042    0.5118     0.6476     2380    130.0000  178.1672       430         337.0907                    0.0006
2            p_2h > med     0.3106  3248    0.3156    0.5252     0.6641     2157    128.0000  178.3403       695         297.6532                    0.0010
             p_2h <= med    0.3106  3846    0.3151    0.5138     0.6427     2472    124.0000  173.8981       523         305.4073                    0.0021
3            p_2h > med     0.3297  3296    0.3635    0.5604     0.6969     2297    111.0000  163.2051       687         296.0073                    0.0005
             p_2h <= med    0.3297  4136    0.3199    0.5237     0.6618     2737    126.0000  175.8301       621         307.9775                    0.0019
4            p_2h > med     0.3665  4141    0.3485    0.5491     0.6817     2823    114.0000  167.0461      1064         292.0865                    0.0014
             p_2h <= med    0.3665  4370    0.3469    0.5455     0.6664     2912    111.0000  164.1497      1121         292.4621                    0.0010
5            p_2h > med     0.4035  2987    0.4479    0.6394     0.7436     2221     84.0000  138.3363      1340         237.4381                    0.0016
             p_2h <= med    0.4035  2998    0.4056    0.5891     0.7135     2139     96.0000  151.5718      1109         278.9297                    0.0013
```
#### Q3 (q=0.01): inside each corrected-p_10h quintile, split by corrected p_2h vs the median of that quintile's own p_2h (above = strictly greater), fee=taker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_2h > med     0.2950  2932    0.3291    0.5372     0.6760     1982    125.0000  174.0247       482         291.0207                    0.0013
             p_2h <= med    0.2950  3675    0.3042    0.5118     0.6476     2380    130.0000  178.1672       430         340.6953                   -0.0003
2            p_2h > med     0.3106  3248    0.3156    0.5252     0.6641     2157    128.0000  178.3403       683         298.0146                    0.0007
             p_2h <= med    0.3106  3846    0.3151    0.5138     0.6427     2472    124.0000  173.8981       513         311.6257                    0.0014
3            p_2h > med     0.3297  3296    0.3635    0.5604     0.6969     2297    111.0000  163.2051       691         291.2431                   -0.0000
             p_2h <= med    0.3297  4136    0.3199    0.5237     0.6618     2737    126.0000  175.8301       622         310.0000                    0.0012
4            p_2h > med     0.3665  4141    0.3485    0.5491     0.6817     2823    114.0000  167.0461      1072         284.8694                    0.0008
             p_2h <= med    0.3665  4370    0.3469    0.5455     0.6664     2912    111.0000  164.1497      1117         289.6321                    0.0005
5            p_2h > med     0.4035  2987    0.4479    0.6394     0.7436     2221     84.0000  138.3363      1346         238.6501                    0.0011
             p_2h <= med    0.4035  2998    0.4056    0.5891     0.7135     2139     96.0000  151.5718      1122         277.8039                    0.0006
```
#### Q3 (q=0.01): inside each corrected-p_10h quintile, split by corrected p_5h vs the median of that quintile's own p_5h (above = strictly greater), fee=maker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_5h > med     0.4964  2897    0.3214    0.5312     0.6710     1944    126.0000  175.1379       468         296.5321                    0.0021
             p_5h <= med    0.4964  3710    0.3105    0.5167     0.6518     2418    127.0000  177.2072       441         321.9773                    0.0009
2            p_5h > med     0.5090  2657    0.3444    0.5529     0.6835     1816    118.0000  167.9185       795         295.1132                    0.0012
             p_5h <= med    0.5090  4437    0.2979    0.4988     0.6340     2813    131.0000  181.1646       423         312.0142                    0.0018
3            p_5h > med     0.5331  3429    0.3605    0.5634     0.6976     2392    113.0000  163.8541       603         297.0597                    0.0004
             p_5h <= med    0.5331  4003    0.3210    0.5199     0.6600     2642    125.0000  175.6964       705         305.6511                    0.0018
4            p_5h > med     0.5575  3925    0.3689    0.5699     0.6966     2734    107.0000  160.6668      1129         284.9619                    0.0014
             p_5h <= med    0.5575  4586    0.3295    0.5279     0.6544     3001    119.0000  170.0473      1056         300.1023                    0.0010
5            p_5h > med     0.6172  2919    0.4262    0.6218     0.7314     2135     91.0000  144.7855      1248         247.8886                    0.0015
             p_5h <= med    0.6172  3066    0.4273    0.6070     0.7257     2225     91.0000  144.8719      1201         264.8918                    0.0014
```
#### Q3 (q=0.01): inside each corrected-p_10h quintile, split by corrected p_5h vs the median of that quintile's own p_5h (above = strictly greater), fee=taker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_5h > med     0.4964  2897    0.3214    0.5312     0.6710     1944    126.0000  175.1379       471         302.1550                    0.0010
             p_5h <= med    0.4964  3710    0.3105    0.5167     0.6518     2418    127.0000  177.2072       441         327.5646                   -0.0000
2            p_5h > med     0.5090  2657    0.3444    0.5529     0.6835     1816    118.0000  167.9185       784         295.3699                    0.0007
             p_5h <= med    0.5090  4437    0.2979    0.4988     0.6340     2813    131.0000  181.1646       412         319.9951                    0.0014
3            p_5h > med     0.5331  3429    0.3605    0.5634     0.6976     2392    113.0000  163.8541       594         295.8182                   -0.0002
             p_5h <= med    0.5331  4003    0.3210    0.5199     0.6600     2642    125.0000  175.6964       719         303.6898                    0.0012
4            p_5h > med     0.5575  3925    0.3689    0.5699     0.6966     2734    107.0000  160.6668      1125         281.7084                    0.0008
             p_5h <= med    0.5575  4586    0.3295    0.5279     0.6544     3001    119.0000  170.0473      1064         293.2115                    0.0005
5            p_5h > med     0.6172  2919    0.4262    0.6218     0.7314     2135     91.0000  144.7855      1255         248.1347                    0.0010
             p_5h <= med    0.6172  3066    0.4273    0.6070     0.7257     2225     91.0000  144.8719      1213         265.0536                    0.0008
```

#### Q4 (q=0.01, fee=maker): traded picks still open at 2 h (holding > 120 min): 4,964 of 8,069 = 0.6152 (traded picks only, subset set by the account's capacity)
split by corrected p_2h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              828      0.6932     574        0.4983       439.9355                 -0.0011     254                  0.0064
2             1182      0.6734     796        0.5716       416.5892                 -0.0002     386                  0.0058
3             1662      0.6420    1067        0.5295       433.8847                 -0.0013     595                  0.0064
4             1917      0.5968    1144        0.5044       439.0122                 -0.0022     773                  0.0058
5             2480      0.5577    1383        0.5249       434.6703                 -0.0025    1097                  0.0063
```
exit reasons of the still-open ones: {'mu': 2609, 'timeout': 2355}
#### Q4 (q=0.01, fee=maker): traded picks still open at 5 h (holding > 300 min): 3,338 of 8,069 = 0.4137 (traded picks only, subset set by the account's capacity)
split by corrected p_5h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              746      0.4866     363        0.2700       551.2507                 -0.0047     383                  0.0069
2             1151      0.4240     488        0.3094       548.8648                 -0.0050     663                  0.0064
3             1706      0.4385     748        0.3249       539.1444                 -0.0044     958                  0.0063
4             1816      0.4097     744        0.2728       554.2876                 -0.0063    1072                  0.0061
5             2650      0.3755     995        0.2894       551.7839                 -0.0069    1655                  0.0064
```
exit reasons of the still-open ones: {'timeout': 2355, 'mu': 983}
#### Q4 (q=0.01, fee=taker): traded picks still open at 2 h (holding > 120 min): 4,930 of 8,078 = 0.6103 (traded picks only, subset set by the account's capacity)
split by corrected p_2h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              827      0.6953     575        0.4817       446.1461                 -0.0023     252                  0.0059
2             1171      0.6746     790        0.5544       420.7013                 -0.0008     381                  0.0052
3             1644      0.6350    1044        0.5287       435.0699                 -0.0018     600                  0.0060
4             1928      0.5871    1132        0.5062       437.8242                 -0.0028     796                  0.0053
5             2508      0.5538    1389        0.5176       437.9777                 -0.0032    1119                  0.0055
```
exit reasons of the still-open ones: {'mu': 2559, 'timeout': 2371}
#### Q4 (q=0.01, fee=taker): traded picks still open at 5 h (holding > 300 min): 3,353 of 8,078 = 0.4151 (traded picks only, subset set by the account's capacity)
split by corrected p_5h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              754      0.4973     375        0.2587       552.8080                 -0.0060     379                  0.0064
2             1142      0.4361     498        0.2992       550.6948                 -0.0052     644                  0.0058
3             1688      0.4348     734        0.3243       540.0995                 -0.0050     954                  0.0058
4             1821      0.4009     730        0.2712       554.7767                 -0.0069    1091                  0.0054
5             2673      0.3801    1016        0.2953       549.6909                 -0.0073    1657                  0.0056
```
exit reasons of the still-open ones: {'timeout': 2371, 'mu': 982}

### q = 0.005: 17,699 picks; distinct corrected levels p_2h/p_5h/p_10h = 152/139/107

#### Q1 (q=0.005): does each horizon rank its own outcome? (quintiles of corrected p_h; actual reach_h)
h = 2 h
```
             n  actual_reach  mean_corrected_p
quintile                                      
1         3352        0.3580            0.3259
2         3624        0.3466            0.3482
3         3685        0.3818            0.3707
4         3549        0.3567            0.3867
5         3489        0.4405            0.4395
```
h = 5 h
```
             n  actual_reach  mean_corrected_p
quintile                                      
1         3446        0.5563            0.5261
2         3700        0.5330            0.5498
3         3081        0.5949            0.5632
4         3933        0.5660            0.5815
5         3539        0.6264            0.6501
```
h = 10 h
```
             n  actual_reach  mean_corrected_p
quintile                                      
1         3520        0.6955            0.6647
2         3866        0.6831            0.6869
3         4328        0.6754            0.6961
4         2559        0.7229            0.7071
5         3426        0.7326            0.7726
```

#### Q2 (q=0.005): speed by corrected p_2h quintile, fee=maker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
             n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                         
1         3352    0.3580    0.5656     0.6948     2329    113.0000  164.8523      1227         300.5395                    0.0016
2         3624    0.3466    0.5436     0.6807     2467    116.0000  168.0657       814         294.4029                    0.0015
3         3685    0.3818    0.5772     0.6901     2543    100.0000  153.1860      1672         278.7584                    0.0010
4         3549    0.3567    0.5517     0.6901     2449    112.0000  167.3320      1128         293.1613                    0.0012
5         3489    0.4405    0.6346     0.7406     2584     86.0000  140.0205      1754         245.3655                    0.0019
```
#### Q2 (q=0.005): speed by corrected p_2h quintile, fee=taker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
             n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                         
1         3352    0.3580    0.5656     0.6948     2329    113.0000  164.8523      1226         300.4005                    0.0009
2         3624    0.3466    0.5436     0.6807     2467    116.0000  168.0657       809         294.3412                    0.0005
3         3685    0.3818    0.5772     0.6901     2543    100.0000  153.1860      1667         277.5291                    0.0006
4         3549    0.3567    0.5517     0.6901     2449    112.0000  167.3320      1144         294.3199                    0.0004
5         3489    0.4405    0.6346     0.7406     2584     86.0000  140.0205      1741         248.7542                    0.0013
```
#### Q2 (q=0.005): speed by corrected p_5h quintile, fee=maker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
             n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                         
1         3446    0.3485    0.5563     0.6904     2379    117.0000  168.4409      1187         299.8627                    0.0017
2         3700    0.3381    0.5330     0.6686     2474    118.0000  169.7090       806         305.2320                    0.0012
3         3081    0.3924    0.5949     0.7027     2165     98.0000  149.4596      1506         275.6042                    0.0011
4         3933    0.3740    0.5660     0.7005     2755    105.0000  162.1071      1361         286.4166                    0.0012
5         3539    0.4335    0.6264     0.7344     2599     87.0000  141.9600      1735         247.1009                    0.0019
```
#### Q2 (q=0.005): speed by corrected p_5h quintile, fee=taker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
             n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                         
1         3446    0.3485    0.5563     0.6904     2379    117.0000  168.4409      1181         299.6892                    0.0009
2         3700    0.3381    0.5330     0.6686     2474    118.0000  169.7090       796         305.0063                    0.0005
3         3081    0.3924    0.5949     0.7027     2165     98.0000  149.4596      1513         275.2075                    0.0006
4         3933    0.3740    0.5660     0.7005     2755    105.0000  162.1071      1372         286.9716                    0.0005
5         3539    0.4335    0.6264     0.7344     2599     87.0000  141.9600      1725         250.4377                    0.0012
```

#### Q3 (q=0.005): inside each corrected-p_10h quintile, split by corrected p_2h vs the median of that quintile's own p_2h (above = strictly greater), fee=maker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_2h > med     0.3289  1564    0.3683    0.5767     0.7014     1097    111.0000  161.4184       621         303.4412                    0.0010
             p_2h <= med    0.3289  1956    0.3522    0.5588     0.6907     1351    114.0000  166.3612       714         296.8095                    0.0013
2            p_2h > med     0.3494  1589    0.4003    0.6086     0.7074     1124     96.0000  144.9786       665         266.3398                    0.0014
             p_2h <= med    0.3494  2277    0.3259    0.5222     0.6662     1517    123.0000  174.6559       413         306.7240                    0.0012
3            p_2h > med     0.3767  2150    0.3367    0.5349     0.6800     1462    122.0000  174.4398       529         296.1796                    0.0015
             p_2h <= med    0.3767  2178    0.3421    0.5455     0.6708     1461    116.0000  166.6619       825         300.0642                    0.0013
4            p_2h > med     0.3799  1129    0.4269    0.6138     0.7272      821     85.0000  143.4007       589         276.6452                    0.0010
             p_2h <= med    0.3799  1430    0.4196    0.5916     0.7196     1029     94.0000  149.2828       544         262.5055                    0.0019
5            p_2h > med     0.4236  1628    0.4386    0.6314     0.7365     1199     85.0000  140.1943       789         250.8847                    0.0018
             p_2h <= med    0.4236  1798    0.4216    0.6168     0.7291     1311     94.0000  146.4683       906         246.6534                    0.0020
```
#### Q3 (q=0.005): inside each corrected-p_10h quintile, split by corrected p_2h vs the median of that quintile's own p_2h (above = strictly greater), fee=taker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_2h > med     0.3289  1564    0.3683    0.5767     0.7014     1097    111.0000  161.4184       628         302.6369                    0.0007
             p_2h <= med    0.3289  1956    0.3522    0.5588     0.6907     1351    114.0000  166.3612       705         295.9035                    0.0007
2            p_2h > med     0.3494  1589    0.4003    0.6086     0.7074     1124     96.0000  144.9786       668         266.9222                    0.0006
             p_2h <= med    0.3494  2277    0.3259    0.5222     0.6662     1517    123.0000  174.6559       407         310.0614                    0.0002
3            p_2h > med     0.3767  2150    0.3367    0.5349     0.6800     1462    122.0000  174.4398       539         295.8590                    0.0007
             p_2h <= med    0.3767  2178    0.3421    0.5455     0.6708     1461    116.0000  166.6619       820         296.1476                    0.0008
4            p_2h > med     0.3799  1129    0.4269    0.6138     0.7272      821     85.0000  143.4007       588         280.3810                    0.0002
             p_2h <= med    0.3799  1430    0.4196    0.5916     0.7196     1029     94.0000  149.2828       546         263.6648                    0.0009
5            p_2h > med     0.4236  1628    0.4386    0.6314     0.7365     1199     85.0000  140.1943       782         256.6228                    0.0011
             p_2h <= med    0.4236  1798    0.4216    0.6168     0.7291     1311     94.0000  146.4683       904         247.6294                    0.0014
```
#### Q3 (q=0.005): inside each corrected-p_10h quintile, split by corrected p_5h vs the median of that quintile's own p_5h (above = strictly greater), fee=maker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_5h > med     0.5265  1181    0.3531    0.5605     0.6799      803    111.0000  161.6824       575         314.1600                    0.0002
             p_5h <= med    0.5265  2339    0.3625    0.5699     0.7033     1645    113.0000  165.3489       760         289.1013                    0.0019
2            p_5h > med     0.5559  1577    0.4020    0.6088     0.7077     1116     96.0000  144.9122       670         266.1284                    0.0015
             p_5h <= med    0.5559  2289    0.3250    0.5225     0.6662     1525    123.0000  174.5489       408         307.5662                    0.0011
3            p_5h > med     0.5684  2085    0.3381    0.5362     0.6820     1422    122.0000  174.3319       498         296.0863                    0.0015
             p_5h <= med    0.5684  2243    0.3406    0.5439     0.6692     1501    116.0000  166.9714       856         299.9778                    0.0013
4            p_5h > med     0.5863  1234    0.4271    0.6232     0.7407      914     91.0000  144.0547       483         255.7950                    0.0016
             p_5h <= med    0.5863  1325    0.4189    0.5811     0.7064      936     92.0000  149.2286       650         280.3046                    0.0013
5            p_5h > med     0.6358  1450    0.4614    0.6559     0.7538     1093     82.0000  136.8637       737         227.5834                    0.0022
             p_5h <= med    0.6358  1976    0.4064    0.6002     0.7171     1417     96.0000  148.5681       958         264.8090                    0.0017
```
#### Q3 (q=0.005): inside each corrected-p_10h quintile, split by corrected p_5h vs the median of that quintile's own p_5h (above = strictly greater), fee=taker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p     n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                         
1            p_5h > med     0.5265  1181    0.3531    0.5605     0.6799      803    111.0000  161.6824       579         311.2073                    0.0001
             p_5h <= med    0.5265  2339    0.3625    0.5699     0.7033     1645    113.0000  165.3489       754         289.7599                    0.0012
2            p_5h > med     0.5559  1577    0.4020    0.6088     0.7077     1116     96.0000  144.9122       673         266.7073                    0.0007
             p_5h <= med    0.5559  2289    0.3250    0.5225     0.6662     1525    123.0000  174.5489       402         310.9577                    0.0000
3            p_5h > med     0.5684  2085    0.3381    0.5362     0.6820     1422    122.0000  174.3319       508         295.1988                    0.0006
             p_5h <= med    0.5684  2243    0.3406    0.5439     0.6692     1501    116.0000  166.9714       851         296.5311                    0.0008
4            p_5h > med     0.5863  1234    0.4271    0.6232     0.7407      914     91.0000  144.0547       482         255.4772                    0.0011
             p_5h <= med    0.5863  1325    0.4189    0.5811     0.7064      936     92.0000  149.2286       652         284.7929                    0.0002
5            p_5h > med     0.6358  1450    0.4614    0.6559     0.7538     1093     82.0000  136.8637       732         231.8634                    0.0015
             p_5h <= med    0.6358  1976    0.4064    0.6002     0.7171     1417     96.0000  148.5681       954         267.0985                    0.0010
```

#### Q4 (q=0.005, fee=maker): traded picks still open at 2 h (holding > 120 min): 3,921 of 6,595 = 0.5945 (traded picks only, subset set by the account's capacity)
split by corrected p_2h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1             1227      0.6561     805        0.5478       429.7081                 -0.0008     422                  0.0063
2              814      0.6192     504        0.4940       444.2341                 -0.0017     310                  0.0066
3             1672      0.5945     994        0.5161       433.9648                 -0.0024     678                  0.0061
4             1128      0.6197     699        0.5207       443.5508                 -0.0020     429                  0.0065
5             1754      0.5239     919        0.5495       425.2709                 -0.0019     835                  0.0061
```
exit reasons of the still-open ones: {'mu': 2072, 'timeout': 1849}
#### Q4 (q=0.005, fee=maker): traded picks still open at 5 h (holding > 300 min): 2,676 of 6,595 = 0.4058 (traded picks only, subset set by the account's capacity)
split by corrected p_5h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1             1187      0.4457     529        0.3384       540.4537                 -0.0041     658                  0.0063
2              806      0.4578     369        0.2846       550.3821                 -0.0057     437                  0.0071
3             1506      0.3904     588        0.2823       551.3673                 -0.0064     918                  0.0059
4             1361      0.4298     585        0.3179       542.6991                 -0.0056     776                  0.0063
5             1735      0.3487     605        0.3157       546.0380                 -0.0063    1130                  0.0063
```
exit reasons of the still-open ones: {'timeout': 1849, 'mu': 827}
#### Q4 (q=0.005, fee=taker): traded picks still open at 2 h (holding > 120 min): 3,909 of 6,587 = 0.5934 (traded picks only, subset set by the account's capacity)
split by corrected p_2h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1             1226      0.6550     803        0.5479       429.9614                 -0.0015     423                  0.0056
2              809      0.6156     498        0.4880       446.3072                 -0.0029     311                  0.0058
3             1667      0.5909     985        0.5107       434.2924                 -0.0028     682                  0.0054
4             1144      0.6189     708        0.5127       445.4534                 -0.0031     436                  0.0060
5             1741      0.5256     915        0.5377       430.0273                 -0.0026     826                  0.0056
```
exit reasons of the still-open ones: {'mu': 2041, 'timeout': 1868}
#### Q4 (q=0.005, fee=taker): traded picks still open at 5 h (holding > 300 min): 2,679 of 6,587 = 0.4067 (traded picks only, subset set by the account's capacity)
split by corrected p_5h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1             1181      0.4437     524        0.3359       541.1412                 -0.0051     657                  0.0057
2              796      0.4573     364        0.2885       549.8736                 -0.0064     432                  0.0062
3             1513      0.3900     590        0.2729       552.9000                 -0.0069     923                  0.0053
4             1372      0.4300     590        0.3085       545.2898                 -0.0066     782                  0.0058
5             1725      0.3542     611        0.3061       548.0180                 -0.0070    1114                  0.0058
```
exit reasons of the still-open ones: {'timeout': 1868, 'mu': 811}

### q = 0.001: 3,638 picks; distinct corrected levels p_2h/p_5h/p_10h = 79/68/50

#### Q1 (q=0.001): does each horizon rank its own outcome? (quintiles of corrected p_h; actual reach_h)
h = 2 h
```
            n  actual_reach  mean_corrected_p
quintile                                     
1         674        0.4125            0.3858
2         661        0.4523            0.4119
3         884        0.4548            0.4242
4         713        0.4250            0.4453
5         706        0.4561            0.5030
```
h = 5 h
```
            n  actual_reach  mean_corrected_p
quintile                                     
1         714        0.6190            0.5915
2         750        0.6227            0.6207
3         754        0.5836            0.6358
4         722        0.6510            0.6533
5         698        0.6691            0.7214
```
h = 10 h
```
             n  actual_reach  mean_corrected_p
quintile                                      
1          675        0.7378            0.7103
2          760        0.7289            0.7332
3         1022        0.7202            0.7675
4          651        0.7542            0.7743
5          530        0.7679            0.8524
```

#### Q2 (q=0.001): speed by corrected p_2h quintile, fee=maker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
            n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                        
1         674    0.4125    0.5846     0.7151      482     91.5000  151.1867       506         281.6838                    0.0008
2         661    0.4523    0.6369     0.7443      492     84.5000  133.7805       502         244.9661                    0.0023
3         884    0.4548    0.6425     0.7443      658     79.0000  139.2143       658         254.5456                    0.0013
4         713    0.4250    0.6171     0.7055      503     87.0000  133.0278       472         262.4555                    0.0016
5         706    0.4561    0.6558     0.7805      551     84.0000  146.6407       445         241.2494                    0.0037
```
#### Q2 (q=0.001): speed by corrected p_2h quintile, fee=taker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
            n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                        
1         674    0.4125    0.5846     0.7151      482     91.5000  151.1867       501         280.8922                    0.0002
2         661    0.4523    0.6369     0.7443      492     84.5000  133.7805       500         244.7840                    0.0017
3         884    0.4548    0.6425     0.7443      658     79.0000  139.2143       665         254.7774                    0.0006
4         713    0.4250    0.6171     0.7055      503     87.0000  133.0278       471         266.7686                    0.0008
5         706    0.4561    0.6558     0.7805      551     84.0000  146.6407       436         238.5252                    0.0032
```
#### Q2 (q=0.001): speed by corrected p_5h quintile, fee=maker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
            n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                        
1         714    0.4426    0.6190     0.7353      525     79.0000  140.8248       533         269.4015                    0.0010
2         750    0.4627    0.6227     0.7413      556     75.5000  136.3399       626         244.7396                    0.0020
3         754    0.3687    0.5836     0.7016      529    109.0000  154.8204       437         286.0137                    0.0019
4         722    0.4654    0.6510     0.7355      531     82.0000  131.1469       509         254.6523                    0.0012
5         698    0.4685    0.6691     0.7808      545     81.0000  140.7890       478         236.0397                    0.0033
```
#### Q2 (q=0.001): speed by corrected p_5h quintile, fee=taker (mtm = minutes_to_mu among those reaching within 10 h; traded_* = traded picks only, subset set by the account's capacity)
```
            n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
quintile                                                                                                                        
1         714    0.4426    0.6190     0.7353      525     79.0000  140.8248       533         268.5779                    0.0005
2         750    0.4627    0.6227     0.7413      556     75.5000  136.3399       625         244.5376                    0.0014
3         754    0.3687    0.5836     0.7016      529    109.0000  154.8204       439         290.6173                    0.0011
4         722    0.4654    0.6510     0.7355      531     82.0000  131.1469       509         253.8743                    0.0005
5         698    0.4685    0.6691     0.7808      545     81.0000  140.7890       467         234.2612                    0.0027
```

#### Q3 (q=0.001): inside each corrected-p_10h quintile, split by corrected p_2h vs the median of that quintile's own p_2h (above = strictly greater), fee=maker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p    n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                        
1            p_2h > med     0.3834  244    0.4467    0.6475     0.7582      185     83.0000  139.8865       190         251.9947                    0.0018
             p_2h <= med    0.3834  431    0.4339    0.6009     0.7262      313     80.0000  144.5974       311         278.8489                    0.0006
2            p_2h > med     0.4217  336    0.4464    0.6101     0.7143      240     91.5000  137.6458       275         258.7091                    0.0010
             p_2h <= med    0.4217  424    0.4717    0.6274     0.7406      314     70.5000  128.0892       363         242.8347                    0.0022
3            p_2h > med     0.4474  281    0.5018    0.6940     0.8114      228     75.0000  137.1667       200         218.8300                    0.0042
             p_2h <= med    0.4474  741    0.3752    0.5830     0.6856      508    101.5000  149.6358       448         282.1540                    0.0016
4            p_2h > med     0.4228   14    0.6429    0.7857     0.9286       13     56.0000  122.6154        14         156.7143                    0.0036
             p_2h <= med    0.4228  637    0.4568    0.6499     0.7504      478     79.0000  138.6862       449         258.8508                    0.0014
5            p_2h > med     0.4727  192    0.5052    0.6875     0.7969      153     79.0000  129.0654       108         202.9259                    0.0040
             p_2h <= med    0.4727  338    0.4201    0.6331     0.7515      254     92.0000  152.3307       225         265.9156                    0.0024
```
#### Q3 (q=0.001): inside each corrected-p_10h quintile, split by corrected p_2h vs the median of that quintile's own p_2h (above = strictly greater), fee=taker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p    n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                        
1            p_2h > med     0.3834  244    0.4467    0.6475     0.7582      185     83.0000  139.8865       189         250.2011                    0.0014
             p_2h <= med    0.3834  431    0.4339    0.6009     0.7262      313     80.0000  144.5974       310         280.0516                    0.0000
2            p_2h > med     0.4217  336    0.4464    0.6101     0.7143      240     91.5000  137.6458       276         258.8877                    0.0004
             p_2h <= med    0.4217  424    0.4717    0.6274     0.7406      314     70.5000  128.0892       360         241.2389                    0.0016
3            p_2h > med     0.4474  281    0.5018    0.6940     0.8114      228     75.0000  137.1667       200         221.0950                    0.0036
             p_2h <= med    0.4474  741    0.3752    0.5830     0.6856      508    101.5000  149.6358       445         286.6989                    0.0007
4            p_2h > med     0.4228   14    0.6429    0.7857     0.9286       13     56.0000  122.6154        14         156.7143                    0.0030
             p_2h <= med    0.4228  637    0.4568    0.6499     0.7504      478     79.0000  138.6862       454         258.2643                    0.0007
5            p_2h > med     0.4727  192    0.5052    0.6875     0.7969      153     79.0000  129.0654       107         202.7850                    0.0035
             p_2h <= med    0.4727  338    0.4201    0.6331     0.7515      254     92.0000  152.3307       218         260.7523                    0.0017
```
#### Q3 (q=0.001): inside each corrected-p_10h quintile, split by corrected p_5h vs the median of that quintile's own p_5h (above = strictly greater), fee=maker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p    n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                        
1            p_5h > med     0.5844  296    0.4899    0.6757     0.7838      232     71.0000  129.7500       217         229.4240                    0.0028
             p_5h <= med    0.5844  379    0.3984    0.5726     0.7018      266     96.0000  154.2707       284         298.6479                   -0.0003
2            p_5h > med     0.6196  322    0.4876    0.6211     0.7422      239     73.0000  133.8033       255         234.5333                    0.0028
             p_5h <= med    0.6196  438    0.4406    0.6187     0.7192      315     77.0000  131.0349       383         259.7598                    0.0009
3            p_5h > med     0.6358  275    0.5236    0.7018     0.7782      214     74.5000  123.1682       217         212.4839                    0.0035
             p_5h <= med    0.6358  747    0.3681    0.5810     0.6988      522    108.5000  155.0402       431         287.8469                    0.0018
4            p_5h > med     0.6534   14    0.6429    0.7857     0.9286       13     56.0000  122.6154        14         156.7143                    0.0036
             p_5h <= med    0.6534  637    0.4568    0.6499     0.7504      478     79.0000  138.6862       449         258.8508                    0.0014
5            p_5h > med     0.7590   12    0.4167    0.4167     0.4167        5     64.0000   61.6000         5         381.8000                    0.0030
             p_5h <= med    0.7590  518    0.4517    0.6583     0.7761      402     84.5000  144.6045       328         243.4085                    0.0029
```
#### Q3 (q=0.001): inside each corrected-p_10h quintile, split by corrected p_5h vs the median of that quintile's own p_5h (above = strictly greater), fee=taker; traded_* = traded picks only, subset set by the account's capacity
```
                          median_p    n  reach_2h  reach_5h  reach_10h  n_reach  mtm_median  mtm_mean  n_traded  traded_hold_min  traded_net_over_notional
p10_quintile split                                                                                                                                        
1            p_5h > med     0.5844  296    0.4899    0.6757     0.7838      232     71.0000  129.7500       217         230.4101                    0.0022
             p_5h <= med    0.5844  379    0.3984    0.5726     0.7018      266     96.0000  154.2707       282         298.2447                   -0.0007
2            p_5h > med     0.6196  322    0.4876    0.6211     0.7422      239     73.0000  133.8033       258         234.9961                    0.0022
             p_5h <= med    0.6196  438    0.4406    0.6187     0.7192      315     77.0000  131.0349       378         258.3862                    0.0003
3            p_5h > med     0.6358  275    0.5236    0.7018     0.7782      214     74.5000  123.1682       213         212.1502                    0.0030
             p_5h <= med    0.6358  747    0.3681    0.5810     0.6988      522    108.5000  155.0402       432         293.0833                    0.0010
4            p_5h > med     0.6534   14    0.6429    0.7857     0.9286       13     56.0000  122.6154        14         156.7143                    0.0030
             p_5h <= med    0.6534  637    0.4568    0.6499     0.7504      478     79.0000  138.6862       454         258.2643                    0.0007
5            p_5h > med     0.7590   12    0.4167    0.4167     0.4167        5     64.0000   61.6000         5         381.8000                    0.0022
             p_5h <= med    0.7590  518    0.4517    0.6583     0.7761      402     84.5000  144.6045       320         239.4781                    0.0023
```

#### Q4 (q=0.001, fee=maker): traded picks still open at 2 h (holding > 120 min): 1,426 of 2,583 = 0.5521 (traded picks only, subset set by the account's capacity)
split by corrected p_2h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              506      0.6008     304        0.5197       438.0033                 -0.0028     202                  0.0061
2              502      0.5339     268        0.5485       418.9776                 -0.0018     234                  0.0069
3              658      0.5304     349        0.5272       435.8109                 -0.0027     309                  0.0059
4              472      0.5614     265        0.4981       431.7245                 -0.0023     207                  0.0067
5              445      0.5393     240        0.6083       409.9250                  0.0007     205                  0.0071
```
exit reasons of the still-open ones: {'mu': 767, 'timeout': 659}
#### Q4 (q=0.001, fee=maker): traded picks still open at 5 h (holding > 300 min): 943 of 2,583 = 0.3651 (traded picks only, subset set by the account's capacity)
split by corrected p_5h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              533      0.3846     205        0.2927       547.2000                 -0.0075     328                  0.0063
2              626      0.3514     220        0.3136       543.9455                 -0.0055     406                  0.0060
3              437      0.4256     186        0.3118       540.0376                 -0.0064     251                  0.0080
4              509      0.3517     179        0.2626       562.7542                 -0.0071     330                  0.0058
5              478      0.3201     153        0.3268       545.9869                 -0.0050     325                  0.0072
```
exit reasons of the still-open ones: {'timeout': 659, 'mu': 284}
#### Q4 (q=0.001, fee=taker): traded picks still open at 2 h (holding > 120 min): 1,416 of 2,573 = 0.5503 (traded picks only, subset set by the account's capacity)
split by corrected p_2h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              501      0.5988     300        0.5167       438.0533                 -0.0033     201                  0.0055
2              500      0.5320     266        0.5451       419.3271                 -0.0023     234                  0.0062
3              665      0.5293     352        0.5256       437.1790                 -0.0036     313                  0.0053
4              471      0.5690     268        0.4963       434.3396                 -0.0031     203                  0.0061
5              436      0.5275     230        0.6043       412.0739                 -0.0000     206                  0.0067
```
exit reasons of the still-open ones: {'mu': 757, 'timeout': 659}
#### Q4 (q=0.001, fee=taker): traded picks still open at 5 h (holding > 300 min): 942 of 2,573 = 0.3661 (traded picks only, subset set by the account's capacity)
split by corrected p_5h quintile
```
          n_traded  share_open  open_n  open_exit_mu  open_hold_min  open_net_over_notional  gone_n  gone_net_over_notional
quintile                                                                                                                   
1              533      0.3827     204        0.2941       547.7353                 -0.0079     329                  0.0057
2              625      0.3520     220        0.3182       541.8364                 -0.0060     405                  0.0054
3              439      0.4328     190        0.3000       543.7316                 -0.0073     249                  0.0075
4              509      0.3517     179        0.2626       562.7542                 -0.0082     330                  0.0052
5              467      0.3191     149        0.3289       545.5101                 -0.0059     318                  0.0067
```
exit reasons of the still-open ones: {'timeout': 659, 'mu': 283}


## [HL-VAULT1 vault_open10] VAULT (opened once, 2026-11-12) Portfolio backtest, S1's live picks, build2 d3/asm price, slippage_spread_share=0.0, max_open=10

Runs ending above the $1000 start: 12/24.

| q | stop | fee | final_equity | total_return | n_trades | win_rate | profit_factor | sharpe | sortino | max_dd_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 304.04 | -0.6960 | 10,187 | 0.2754 | 0.6873 | -18.032 | -22.807 | -0.6960 |
| 0.01 | 0p5 | maker | 942.96 | -0.0570 | 10,433 | 0.2756 | 0.9813 | -0.814 | -1.809 | -0.1181 |
| 0.01 | 1p0 | taker | 442.27 | -0.5577 | 8,742 | 0.3976 | 0.7990 | -11.619 | -15.944 | -0.5577 |
| 0.01 | 1p0 | maker | 1162.00 | 0.1620 | 8,864 | 0.3980 | 1.0416 | 2.390 | 5.250 | -0.0747 |
| 0.01 | 2p0 | taker | 762.61 | -0.2374 | 6,618 | 0.5449 | 0.9280 | -3.488 | -4.799 | -0.2374 |
| 0.01 | 2p0 | maker | 1465.61 | 0.4656 | 6,662 | 0.5416 | 1.1078 | 5.360 | 8.931 | -0.0748 |
| 0.01 | none | taker | 1263.85 | 0.2639 | 3,789 | 0.7055 | 1.0977 | 2.671 | 4.077 | -0.0897 |
| 0.01 | none | maker | 2068.41 | 1.0684 | 3,832 | 0.7101 | 1.3176 | 8.099 | 13.636 | -0.0723 |
| 0.005 | 0p5 | taker | 515.89 | -0.4841 | 6,050 | 0.2737 | 0.6978 | -13.520 | -18.248 | -0.4841 |
| 0.005 | 0p5 | maker | 974.05 | -0.0260 | 6,183 | 0.2733 | 0.9852 | -0.451 | -1.066 | -0.0886 |
| 0.005 | 1p0 | taker | 592.44 | -0.4076 | 5,659 | 0.3960 | 0.7958 | -9.706 | -13.528 | -0.4076 |
| 0.005 | 1p0 | maker | 1074.18 | 0.0742 | 5,752 | 0.3950 | 1.0317 | 1.393 | 2.835 | -0.0621 |
| 0.005 | 2p0 | taker | 731.46 | -0.2685 | 4,827 | 0.5403 | 0.8853 | -4.673 | -6.431 | -0.2685 |
| 0.005 | 2p0 | maker | 1216.83 | 0.2168 | 4,878 | 0.5396 | 1.0769 | 3.014 | 4.593 | -0.0658 |
| 0.005 | none | taker | 1268.65 | 0.2687 | 3,150 | 0.7102 | 1.1349 | 3.231 | 5.358 | -0.0810 |
| 0.005 | none | maker | 1777.04 | 0.7770 | 3,156 | 0.7113 | 1.3371 | 7.741 | 14.250 | -0.0516 |
| 0.001 | 0p5 | taker | 888.73 | -0.1113 | 1,300 | 0.2838 | 0.7397 | -6.506 | -10.388 | -0.1120 |
| 0.001 | 0p5 | maker | 1025.86 | 0.0259 | 1,312 | 0.2851 | 1.0717 | 1.308 | 3.650 | -0.0373 |
| 0.001 | 1p0 | taker | 883.13 | -0.1169 | 1,290 | 0.3915 | 0.7797 | -6.091 | -7.648 | -0.1176 |
| 0.001 | 1p0 | maker | 1016.54 | 0.0165 | 1,303 | 0.3914 | 1.0339 | 0.824 | 1.491 | -0.0410 |
| 0.001 | 2p0 | taker | 860.32 | -0.1397 | 1,272 | 0.5252 | 0.7916 | -5.633 | -6.136 | -0.1404 |
| 0.001 | 2p0 | maker | 979.53 | -0.0205 | 1,284 | 0.5241 | 0.9688 | -0.778 | -0.993 | -0.0476 |
| 0.001 | none | taker | 1083.23 | 0.0832 | 1,149 | 0.7433 | 1.1256 | 1.928 | 2.171 | -0.0559 |
| 0.001 | none | maker | 1229.95 | 0.2300 | 1,158 | 0.7470 | 1.3393 | 4.548 | 5.053 | -0.0512 |

### Costs (USD and share of gross), per run
| q | stop | fee | gross | fee | fee_share | slippage | slip_share | funding_paid | fund_paid_share | funding_received | fund_recv_share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 237.00 | 933.51 | 3.9389 | 0.00 | 0.0000 | 5.50 | 0.0232 | 6.05 | 0.0255 |
| 0.01 | 0p5 | maker | 471.59 | 529.37 | 1.1225 | 0.00 | 0.0000 | 9.30 | 0.0197 | 10.04 | 0.0213 |
| 0.01 | 1p0 | taker | 370.80 | 929.62 | 2.5071 | 0.00 | 0.0000 | 10.63 | 0.0287 | 11.72 | 0.0316 |
| 0.01 | 1p0 | maker | 658.24 | 497.74 | 0.7562 | 0.00 | 0.0000 | 16.48 | 0.0250 | 17.99 | 0.0273 |
| 0.01 | 2p0 | taker | 665.46 | 906.60 | 1.3624 | 0.00 | 0.0000 | 17.87 | 0.0269 | 21.62 | 0.0325 |
| 0.01 | 2p0 | maker | 883.86 | 422.76 | 0.4783 | 0.00 | 0.0000 | 24.74 | 0.0280 | 29.26 | 0.0331 |
| 0.01 | none | taker | 932.87 | 672.40 | 0.7208 | 0.00 | 0.0000 | 32.37 | 0.0347 | 35.76 | 0.0383 |
| 0.01 | none | maker | 1358.79 | 295.41 | 0.2174 | 0.00 | 0.0000 | 42.54 | 0.0313 | 47.58 | 0.0350 |
| 0.005 | 0p5 | taker | 205.09 | 689.49 | 3.3619 | 0.00 | 0.0000 | 3.53 | 0.0172 | 3.82 | 0.0186 |
| 0.005 | 0p5 | maker | 290.27 | 316.63 | 1.0908 | 0.00 | 0.0000 | 4.82 | 0.0166 | 5.23 | 0.0180 |
| 0.005 | 1p0 | taker | 279.96 | 688.54 | 2.4594 | 0.00 | 0.0000 | 6.49 | 0.0232 | 7.51 | 0.0268 |
| 0.005 | 1p0 | maker | 383.56 | 310.59 | 0.8098 | 0.00 | 0.0000 | 8.68 | 0.0226 | 9.89 | 0.0258 |
| 0.005 | 2p0 | taker | 378.34 | 648.85 | 1.7150 | 0.00 | 0.0000 | 11.48 | 0.0303 | 13.45 | 0.0356 |
| 0.005 | 2p0 | maker | 494.87 | 280.83 | 0.5675 | 0.00 | 0.0000 | 14.50 | 0.0293 | 17.30 | 0.0350 |
| 0.005 | none | taker | 797.04 | 529.68 | 0.6646 | 0.00 | 0.0000 | 25.45 | 0.0319 | 26.75 | 0.0336 |
| 0.005 | none | maker | 985.06 | 213.16 | 0.2164 | 0.00 | 0.0000 | 30.56 | 0.0310 | 35.71 | 0.0363 |
| 0.001 | 0p5 | taker | 85.50 | 196.63 | 2.2999 | 0.00 | 0.0000 | 0.84 | 0.0098 | 0.71 | 0.0083 |
| 0.001 | 0p5 | maker | 96.91 | 70.95 | 0.7321 | 0.00 | 0.0000 | 0.88 | 0.0091 | 0.78 | 0.0080 |
| 0.001 | 1p0 | taker | 77.90 | 194.58 | 2.4979 | 0.00 | 0.0000 | 1.49 | 0.0191 | 1.31 | 0.0168 |
| 0.001 | 1p0 | maker | 86.86 | 70.11 | 0.8072 | 0.00 | 0.0000 | 1.61 | 0.0185 | 1.41 | 0.0162 |
| 0.001 | 2p0 | taker | 49.95 | 189.52 | 3.7942 | 0.00 | 0.0000 | 2.81 | 0.0563 | 2.70 | 0.0540 |
| 0.001 | 2p0 | maker | 47.59 | 67.92 | 1.4271 | 0.00 | 0.0000 | 3.02 | 0.0634 | 2.87 | 0.0604 |
| 0.001 | none | taker | 274.19 | 190.02 | 0.6930 | 0.00 | 0.0000 | 8.99 | 0.0328 | 8.05 | 0.0294 |
| 0.001 | none | maker | 298.50 | 67.89 | 0.2274 | 0.00 | 0.0000 | 9.22 | 0.0309 | 8.57 | 0.0287 |

### CAGR (annualised, N days), per run
| q | stop | fee | cagr | cagr_n_days |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.9911 | 92 |
| 0.01 | 0p5 | maker | -0.2079 | 92 |
| 0.01 | 1p0 | taker | -0.9607 | 92 |
| 0.01 | 1p0 | maker | 0.8143 | 92 |
| 0.01 | 2p0 | taker | -0.6588 | 92 |
| 0.01 | 2p0 | maker | 3.5568 | 92 |
| 0.01 | none | taker | 1.5321 | 92 |
| 0.01 | none | maker | 16.8753 | 92 |
| 0.005 | 0p5 | taker | -0.9276 | 92 |
| 0.005 | 0p5 | maker | -0.0991 | 92 |
| 0.005 | 1p0 | taker | -0.8747 | 92 |
| 0.005 | 1p0 | maker | 0.3283 | 92 |
| 0.005 | 2p0 | taker | -0.7108 | 92 |
| 0.005 | 2p0 | maker | 1.1784 | 92 |
| 0.005 | none | taker | 1.5704 | 92 |
| 0.005 | none | maker | 8.7870 | 92 |
| 0.001 | 0p5 | taker | -0.3737 | 92 |
| 0.001 | 0p5 | maker | 0.1066 | 92 |
| 0.001 | 1p0 | taker | -0.3892 | 92 |
| 0.001 | 1p0 | maker | 0.0673 | 92 |
| 0.001 | 2p0 | taker | -0.4495 | 92 |
| 0.001 | 2p0 | maker | -0.0788 | 92 |
| 0.001 | none | taker | 0.3732 | 92 |
| 0.001 | none | maker | 1.2731 | 92 |

### Daily P&L, per run
| q | stop | fee | mean | median | share_positive_days | worst_day | best_day |
|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -7.4835 | -7.0443 | 0.1720 | -47.14 | 11.80 |
| 0.01 | 0p5 | maker | -0.6133 | -2.3240 | 0.3978 | -25.47 | 55.02 |
| 0.01 | 1p0 | taker | -5.9971 | -5.9036 | 0.2258 | -33.81 | 27.83 |
| 0.01 | 1p0 | maker | 1.7420 | 0.1595 | 0.5161 | -21.93 | 63.27 |
| 0.01 | 2p0 | taker | -2.5525 | -2.6573 | 0.4301 | -46.05 | 33.71 |
| 0.01 | 2p0 | maker | 5.0066 | 2.8763 | 0.5914 | -48.42 | 65.85 |
| 0.01 | none | taker | 2.8371 | 3.6333 | 0.5591 | -65.49 | 64.64 |
| 0.01 | none | maker | 11.4883 | 11.6972 | 0.6989 | -70.34 | 94.71 |
| 0.005 | 0p5 | taker | -5.2055 | -4.5954 | 0.1613 | -24.77 | 19.35 |
| 0.005 | 0p5 | maker | -0.2791 | -1.7507 | 0.4086 | -17.70 | 47.13 |
| 0.005 | 1p0 | taker | -4.3824 | -3.6501 | 0.2688 | -25.06 | 28.08 |
| 0.005 | 1p0 | maker | 0.7976 | -0.3319 | 0.4839 | -25.35 | 55.38 |
| 0.005 | 2p0 | taker | -2.8875 | -2.0895 | 0.3333 | -33.77 | 42.94 |
| 0.005 | 2p0 | maker | 2.3315 | 1.5839 | 0.5376 | -40.14 | 82.76 |
| 0.005 | none | taker | 2.8887 | 3.7632 | 0.6022 | -36.62 | 66.21 |
| 0.005 | none | maker | 8.3553 | 9.1796 | 0.6774 | -42.11 | 95.51 |
| 0.001 | 0p5 | taker | -1.1964 | -1.0216 | 0.2366 | -8.72 | 12.65 |
| 0.001 | 0p5 | maker | 0.2781 | -0.2390 | 0.4086 | -7.70 | 21.73 |
| 0.001 | 1p0 | taker | -1.2566 | -0.5770 | 0.3118 | -13.32 | 10.82 |
| 0.001 | 1p0 | maker | 0.1779 | 0.0000 | 0.4409 | -9.82 | 20.19 |
| 0.001 | 2p0 | taker | -1.5020 | -0.3594 | 0.3871 | -20.09 | 13.04 |
| 0.001 | 2p0 | maker | -0.2201 | 0.2796 | 0.5161 | -16.70 | 19.56 |
| 0.001 | none | taker | 0.8949 | 0.7902 | 0.5699 | -34.22 | 36.22 |
| 0.001 | none | maker | 2.4726 | 2.1594 | 0.6344 | -35.46 | 42.94 |

### Trades, per run
| q | stop | fee | win_rate(mu) | stop_share | timeout_share | mean_net | median_net | mean_roc | median_roc | mean_win | mean_loss | mean_holding_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.2754 | 0.7242 | 0.0004 | -0.0683 | -0.2080 | -0.0023 | -0.0077 | 0.5455 | -0.3014 | 45.3 |
| 0.01 | 0p5 | maker | 0.2756 | 0.7239 | 0.0006 | -0.0055 | -0.2742 | -0.0001 | -0.0058 | 1.0376 | -0.4034 | 45.6 |
| 0.01 | 1p0 | taker | 0.3976 | 0.5991 | 0.0033 | -0.0638 | -0.3222 | -0.0018 | -0.0101 | 0.6361 | -0.5278 | 78.4 |
| 0.01 | 1p0 | maker | 0.3980 | 0.5984 | 0.0036 | 0.0183 | -0.4193 | 0.0004 | -0.0081 | 1.1416 | -0.7336 | 77.7 |
| 0.01 | 2p0 | taker | 0.5449 | 0.4317 | 0.0234 | -0.0359 | 0.3116 | -0.0008 | 0.0071 | 0.8344 | -1.1166 | 134.6 |
| 0.01 | 2p0 | maker | 0.5416 | 0.4359 | 0.0225 | 0.0699 | 0.4852 | 0.0012 | 0.0087 | 1.2967 | -1.4524 | 134.2 |
| 0.01 | none | taker | 0.7055 | 0.0000 | 0.2945 | 0.0696 | 0.6392 | 0.0013 | 0.0117 | 1.0669 | -2.6707 | 294.1 |
| 0.01 | none | maker | 0.7101 | 0.0000 | 0.2899 | 0.2788 | 0.9435 | 0.0039 | 0.0137 | 1.5472 | -3.4792 | 291.2 |
| 0.005 | 0p5 | taker | 0.2737 | 0.7260 | 0.0003 | -0.0800 | -0.2655 | -0.0022 | -0.0076 | 0.6762 | -0.3643 | 41.5 |
| 0.005 | 0p5 | maker | 0.2733 | 0.7260 | 0.0006 | -0.0042 | -0.2691 | -0.0001 | -0.0056 | 1.0198 | -0.3906 | 41.9 |
| 0.005 | 1p0 | taker | 0.3960 | 0.6008 | 0.0032 | -0.0720 | -0.3731 | -0.0018 | -0.0100 | 0.7085 | -0.5842 | 70.4 |
| 0.005 | 1p0 | maker | 0.3950 | 0.6012 | 0.0038 | 0.0129 | -0.3991 | 0.0003 | -0.0079 | 1.0542 | -0.6744 | 70.7 |
| 0.005 | 2p0 | taker | 0.5403 | 0.4419 | 0.0178 | -0.0556 | 0.2710 | -0.0013 | 0.0064 | 0.7873 | -1.0664 | 124.5 |
| 0.005 | 2p0 | maker | 0.5396 | 0.4428 | 0.0176 | 0.0445 | 0.4224 | 0.0008 | 0.0082 | 1.1353 | -1.2801 | 123.9 |
| 0.005 | none | taker | 0.7102 | 0.0000 | 0.2898 | 0.0853 | 0.5922 | 0.0016 | 0.0113 | 0.9750 | -2.3935 | 288.1 |
| 0.005 | none | maker | 0.7113 | 0.0000 | 0.2887 | 0.2462 | 0.8250 | 0.0037 | 0.0132 | 1.3043 | -2.9067 | 288.2 |
| 0.001 | 0p5 | taker | 0.2838 | 0.7162 | 0.0000 | -0.0856 | -0.3353 | -0.0018 | -0.0072 | 0.8661 | -0.4571 | 34.5 |
| 0.001 | 0p5 | maker | 0.2851 | 0.7149 | 0.0000 | 0.0197 | -0.2580 | 0.0004 | -0.0051 | 1.0338 | -0.3846 | 34.6 |
| 0.001 | 1p0 | taker | 0.3915 | 0.6085 | 0.0000 | -0.0906 | -0.4381 | -0.0019 | -0.0094 | 0.8258 | -0.6725 | 56.6 |
| 0.001 | 1p0 | maker | 0.3914 | 0.6086 | 0.0000 | 0.0127 | -0.3711 | 0.0003 | -0.0075 | 0.9891 | -0.6153 | 56.7 |
| 0.001 | 2p0 | taker | 0.5252 | 0.4678 | 0.0071 | -0.1098 | 0.1860 | -0.0023 | 0.0039 | 0.7977 | -1.1041 | 100.8 |
| 0.001 | 2p0 | maker | 0.5241 | 0.4681 | 0.0078 | -0.0159 | 0.2849 | -0.0003 | 0.0059 | 0.9414 | -1.0804 | 100.7 |
| 0.001 | none | taker | 0.7433 | 0.0000 | 0.2567 | 0.0724 | 0.5202 | 0.0014 | 0.0101 | 0.8584 | -2.3668 | 265.5 |
| 0.001 | none | maker | 0.7470 | 0.0000 | 0.2530 | 0.1986 | 0.6651 | 0.0036 | 0.0122 | 1.0165 | -2.5578 | 262.9 |

### Skips by reason, per run
| q | stop | fee | book_full | min_order |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | 2574 | 1186 |
| 0.01 | 0p5 | maker | 3064 | 450 |
| 0.01 | 1p0 | taker | 4486 | 719 |
| 0.01 | 1p0 | maker | 4741 | 342 |
| 0.01 | 2p0 | taker | 6962 | 367 |
| 0.01 | 2p0 | maker | 7060 | 225 |
| 0.01 | none | taker | 10010 | 148 |
| 0.01 | none | maker | 10018 | 97 |
| 0.005 | 0p5 | taker | 544 | 594 |
| 0.005 | 0p5 | maker | 641 | 364 |
| 0.005 | 1p0 | taker | 1033 | 496 |
| 0.005 | 1p0 | maker | 1118 | 318 |
| 0.005 | 2p0 | taker | 2006 | 355 |
| 0.005 | 2p0 | maker | 2078 | 232 |
| 0.005 | none | taker | 3881 | 157 |
| 0.005 | none | maker | 3909 | 123 |
| 0.001 | 0p5 | taker | 22 | 158 |
| 0.001 | 0p5 | maker | 23 | 145 |
| 0.001 | 1p0 | taker | 31 | 159 |
| 0.001 | 1p0 | maker | 32 | 145 |
| 0.001 | 2p0 | taker | 47 | 161 |
| 0.001 | 2p0 | maker | 50 | 146 |
| 0.001 | none | taker | 201 | 130 |
| 0.001 | none | maker | 201 | 121 |

### Leverage and risk, per run
| q | stop | fee | peak_margin_used | mean_open | max_open | n_liquidations |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 499.36 | 4.06 | 10 | 0 |
| 0.01 | 0p5 | maker | 516.36 | 4.17 | 10 | 0 |
| 0.01 | 1p0 | taker | 500.08 | 5.53 | 10 | 0 |
| 0.01 | 1p0 | maker | 609.40 | 5.56 | 10 | 0 |
| 0.01 | 2p0 | taker | 501.15 | 6.91 | 10 | 0 |
| 0.01 | 2p0 | maker | 764.81 | 6.94 | 10 | 0 |
| 0.01 | none | taker | 679.20 | 8.46 | 10 | 0 |
| 0.01 | none | maker | 1097.55 | 8.46 | 10 | 0 |
| 0.005 | 0p5 | taker | 493.70 | 2.79 | 10 | 0 |
| 0.005 | 0p5 | maker | 508.79 | 2.86 | 10 | 0 |
| 0.005 | 1p0 | taker | 497.11 | 3.73 | 10 | 0 |
| 0.005 | 1p0 | maker | 552.64 | 3.81 | 10 | 0 |
| 0.005 | 2p0 | taker | 498.69 | 5.13 | 10 | 0 |
| 0.005 | 2p0 | maker | 622.95 | 5.16 | 10 | 0 |
| 0.005 | none | taker | 633.58 | 7.08 | 10 | 0 |
| 0.005 | none | maker | 879.65 | 7.10 | 10 | 0 |
| 0.001 | 0p5 | taker | 460.30 | 1.55 | 10 | 0 |
| 0.001 | 0p5 | maker | 513.67 | 1.56 | 10 | 0 |
| 0.001 | 1p0 | taker | 460.17 | 1.70 | 10 | 0 |
| 0.001 | 1p0 | maker | 509.34 | 1.71 | 10 | 0 |
| 0.001 | 2p0 | taker | 469.88 | 2.09 | 10 | 0 |
| 0.001 | 2p0 | maker | 496.12 | 2.10 | 10 | 0 |
| 0.001 | none | taker | 546.26 | 3.34 | 10 | 0 |
| 0.001 | none | maker | 613.95 | 3.33 | 10 | 0 |

### Liquidation events, per run
none, in any of the 24 runs.

### Splits: top/bottom 10 coins (net of trades involving the coin, each trade counted for both coins) and pairs (one run per q, stop=none, fee=maker; see the full section file for all 24)
**q0.01_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 321.32 |
| TNSR | 106.02 |
| WLFI | 84.99 |
| NOT | 79.33 |
| UNI | 77.74 |
| SAGA | 73.64 |
| APT | 64.48 |
| MEME | 56.57 |
| ONDO | 54.03 |
| BOME | 49.52 |
**q0.01_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| BCH | -30.63 |
| STX | -31.75 |
| PENGU | -31.77 |
| WLD | -33.36 |
| DASH | -34.66 |
| XLM | -47.15 |
| ZEC | -53.15 |
| W | -71.34 |
| ETHFI | -87.87 |
| LINEA | -111.72 |
**q0.01_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| APT/UNI | 28.23 |
| SPX/ZRO | 18.48 |
| HMSTR/TAO | 17.10 |
| SOPH/W | 16.61 |
| HMSTR/MELANIA | 15.83 |
| PUMP/SKR | 12.67 |
| BLUR/GRIFFAIN | 11.85 |
| MET/REZ | 11.64 |
| HMSTR/MOVE | 11.47 |
| HMSTR/NOT | 11.35 |
**q0.01_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| JTO/MINA | -21.13 |
| SKR/W | -21.87 |
| GRASS/ZRO | -22.13 |
| DOGE/KAITO | -25.58 |
| PENGU/ZEC | -25.91 |
| SKR/WLD | -27.26 |
| CHIP/STX | -27.61 |
| ETHFI/NOT | -31.47 |
| OP/WLD | -39.08 |
| LINEA/W | -90.54 |

**q0.005_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 156.84 |
| TNSR | 87.56 |
| WLFI | 63.72 |
| SAGA | 63.52 |
| MEME | 46.92 |
| WIF | 39.84 |
| VIRTUAL | 39.27 |
| NOT | 37.94 |
| FET | 37.69 |
| UNI | 36.63 |
**q0.005_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| CASHCAT | -23.40 |
| kLUNC | -23.59 |
| XLM | -24.44 |
| KAITO | -24.81 |
| STRK | -27.02 |
| JTO | -29.08 |
| STX | -33.37 |
| ARB | -48.82 |
| FARTCOIN | -65.06 |
| ETHFI | -77.00 |
**q0.005_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| NEAR/WLFI | 10.55 |
| PUMP/SKR | 10.08 |
| FET/STBL | 9.71 |
| OP/ZRO | 9.38 |
| HMSTR/IO | 9.29 |
| SOPH/kLUNC | 8.77 |
| FET/TIA | 8.61 |
| AXS/NOT | 8.43 |
| SAGA/WLFI | 8.12 |
| APE/SPX | 7.96 |
**q0.005_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| FARTCOIN/GOAT | -14.66 |
| ANIME/CASHCAT | -15.85 |
| DASH/POL | -16.09 |
| AAVE/KAITO | -17.22 |
| RSR/STRK | -17.36 |
| AR/JUP | -20.87 |
| JTO/MINA | -21.46 |
| CHIP/STX | -21.62 |
| ETHFI/NOT | -25.28 |
| ARB/FARTCOIN | -30.55 |

**q0.001_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| TNSR | 38.12 |
| HMSTR | 33.04 |
| APT | 23.15 |
| SKR | 20.73 |
| WLFI | 20.39 |
| CASHCAT | 18.89 |
| WIF | 17.95 |
| REZ | 16.88 |
| CC | 16.75 |
| ADA | 16.65 |
**q0.001_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| LINEA | -14.87 |
| ETHFI | -15.31 |
| GMT | -15.68 |
| ME | -17.94 |
| 0G | -18.84 |
| MET | -21.04 |
| NEAR | -23.14 |
| HEMI | -23.52 |
| ACE | -29.02 |
| kLUNC | -37.74 |
**q0.001_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| CASHCAT/MOODENG | 8.33 |
| AAVE/XPL | 6.34 |
| MINA/kPEPE | 6.27 |
| FET/STBL | 5.94 |
| PUMP/SKR | 5.52 |
| HMSTR/SUSHI | 5.43 |
| APT/LIT | 5.22 |
| MET/REZ | 5.19 |
| IO/NOT | 5.16 |
| WIF/ZEN | 5.01 |
**q0.001_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| ME/ORDI | -8.42 |
| LIT/NEAR | -8.53 |
| 0G/kLUNC | -8.56 |
| ME/SUI | -8.66 |
| DOT/W | -8.78 |
| DOT/GRASS | -9.35 |
| DASH/POL | -14.06 |
| ACE/HEMI | -17.22 |
| ACE/SUSHI | -17.55 |
| MET/W | -20.61 |

### Drawdown and distance to liquidation, per run
| q | stop | fee | max_dd_usd | max_dd_pct | dd_start | dd_bottom | dd_recovery | longest_underwater_days | min_dist_ratio | median_dist_ratio | date_of_min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -695.96 | -0.6960 | 2026-07-12 | 2026-10-13 | None | 93 | 4.0781 | 4.4310 | 2026-09-09 |
| 0.01 | 0p5 | maker | -118.08 | -0.1181 | 2026-07-12 | 2026-08-11 | 2026-09-08 | 57 | 4.0646 | 4.4298 | 2026-09-07 |
| 0.01 | 1p0 | taker | -557.73 | -0.5577 | 2026-07-12 | 2026-10-13 | None | 93 | 4.0718 | 4.3636 | 2026-09-30 |
| 0.01 | 1p0 | maker | -75.54 | -0.0747 | 2026-07-25 | 2026-08-08 | 2026-08-25 | 30 | 4.0739 | 4.3517 | 2026-09-30 |
| 0.01 | 2p0 | taker | -237.39 | -0.2374 | 2026-07-12 | 2026-10-13 | None | 93 | 3.9964 | 4.3091 | 2026-10-05 |
| 0.01 | 2p0 | maker | -91.98 | -0.0748 | 2026-08-28 | 2026-09-06 | 2026-09-08 | 12 | 4.0066 | 4.3022 | 2026-10-05 |
| 0.01 | none | taker | -97.12 | -0.0897 | 2026-07-23 | 2026-08-20 | 2026-08-25 | 32 | 3.7426 | 4.3141 | 2026-08-22 |
| 0.01 | none | maker | -102.65 | -0.0723 | 2026-09-29 | 2026-10-04 | 2026-10-07 | 10 | 3.8077 | 4.3171 | 2026-08-22 |
| 0.005 | 0p5 | taker | -484.11 | -0.4841 | 2026-07-12 | 2026-10-13 | None | 93 | 4.1664 | 5.6067 | 2026-08-09 |
| 0.005 | 0p5 | maker | -88.56 | -0.0886 | 2026-07-12 | 2026-08-08 | 2026-09-08 | 57 | 4.0805 | 5.4048 | 2026-09-09 |
| 0.005 | 1p0 | taker | -407.61 | -0.4076 | 2026-07-12 | 2026-10-12 | None | 93 | 4.0437 | 5.0112 | 2026-09-02 |
| 0.005 | 1p0 | maker | -63.84 | -0.0621 | 2026-08-28 | 2026-09-06 | 2026-09-08 | 44 | 4.0107 | 4.9968 | 2026-09-02 |
| 0.005 | 2p0 | taker | -268.54 | -0.2685 | 2026-07-12 | 2026-10-13 | None | 93 | 4.0249 | 4.5307 | 2026-07-17 |
| 0.005 | 2p0 | maker | -70.58 | -0.0658 | 2026-08-29 | 2026-09-06 | 2026-09-08 | 16 | 4.0295 | 4.5440 | 2026-07-17 |
| 0.005 | none | taker | -82.88 | -0.0810 | 2026-07-22 | 2026-07-27 | 2026-09-02 | 41 | 3.9220 | 4.4239 | 2026-09-27 |
| 0.005 | none | maker | -55.37 | -0.0516 | 2026-07-23 | 2026-07-27 | 2026-07-31 | 7 | 3.9976 | 4.4228 | 2026-09-27 |
| 0.001 | 0p5 | taker | -111.99 | -0.1120 | 2026-07-12 | 2026-10-12 | None | 93 | 4.1776 | 19.8922 | 2026-08-29 |
| 0.001 | 0p5 | maker | -37.26 | -0.0373 | 2026-07-12 | 2026-08-17 | 2026-09-07 | 56 | 4.2484 | 19.8935 | 2026-08-29 |
| 0.001 | 1p0 | taker | -117.59 | -0.1176 | 2026-07-12 | 2026-10-12 | None | 93 | 4.2755 | 16.1972 | 2026-09-07 |
| 0.001 | 1p0 | maker | -41.05 | -0.0410 | 2026-07-16 | 2026-08-16 | 2026-09-07 | 52 | 4.2792 | 16.1989 | 2026-09-07 |
| 0.001 | 2p0 | taker | -140.38 | -0.1404 | 2026-07-12 | 2026-10-12 | None | 93 | 4.1528 | 12.0889 | 2026-09-07 |
| 0.001 | 2p0 | maker | -47.70 | -0.0476 | 2026-07-16 | 2026-08-15 | None | 89 | 4.1972 | 12.0909 | 2026-09-07 |
| 0.001 | none | taker | -57.24 | -0.0559 | 2026-07-22 | 2026-07-26 | 2026-09-07 | 46 | 4.2416 | 8.8098 | 2026-09-08 |
| 0.001 | none | maker | -53.07 | -0.0512 | 2026-07-22 | 2026-07-26 | 2026-08-07 | 16 | 4.2430 | 8.8126 | 2026-09-08 |

### Vault block total P&L, per run
One block (fold 8): from the vault start to the day after the last vault event, 00:00:00 UTC. "outside" is the exit spill after that end; block + outside reconciles to final_equity - start to 1e-6 (asserted in the generator).

**q0.01_stop0p5_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -695.96 | -0.6960 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop0p5_feemaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -57.04 | -0.0570 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -557.73 | -0.5577 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 162.00 | 0.1620 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -237.39 | -0.2374 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 465.61 | 0.4656 |
| outside | 0 | 0.00 | n/a |

**q0.01_stopnone_feetaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 263.85 | 0.2639 |
| outside | 0 | 0.00 | n/a |

**q0.01_stopnone_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 1068.41 | 1.0684 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -484.11 | -0.4841 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feemaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -25.95 | -0.0260 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -407.56 | -0.4076 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 74.18 | 0.0742 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -268.54 | -0.2685 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 216.83 | 0.2168 |
| outside | 0 | 0.00 | n/a |

**q0.005_stopnone_feetaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 268.65 | 0.2687 |
| outside | 0 | 0.00 | n/a |

**q0.005_stopnone_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 777.04 | 0.7770 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -111.27 | -0.1113 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 25.86 | 0.0259 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -116.87 | -0.1169 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 16.54 | 0.0165 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -139.68 | -0.1397 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feemaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -20.47 | -0.0205 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feetaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 83.23 | 0.0832 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 229.95 | 0.2300 |
| outside | 0 | 0.00 | n/a |

### EV check: not run on the vault (the expanding-window fit needs earlier test months' trades of the same tag; not part of the HL-VAULT1 brief)

### cost-share diagnostic (OVERLAPPING accounts across the 24 runs, not a combined P&L)
n_trades=108,850 gross=10,410.20 fee=9,912.84 funding_net=-32.24 net=529.60 fee_share_of_gross=0.9522

### Known gaps
- slippage excluded by the user's choice (legs are small); costs are a lower bound and results an upper bound (optimistic).
- max_leverage is today's snapshot (hindsight); limits were different in the past.
- liquidation is checked on 1-minute closes; a move inside a minute can liquidate earlier.
- maker fills are assumed to fill; in practice they may not.
- the vault was opened once; no pass/fail rule; settings were frozen before any vault row was read. The model, pick and calibration caveats of this vault run are in the [HL-VAULT1] summary section.

### Equity curve PNGs
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feetaker_vault_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feemaker_vault_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feetaker_vault_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feemaker_vault_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feetaker_vault_open10.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feemaker_vault_open10.png
Full section (all 24 runs' splits, identical per-run tables): research/dislocation_model/logs/s1_profit1_numbers_section_vault_open10.md

## [HL-VAULT1 vault_open20] VAULT (opened once, 2026-11-12) Portfolio backtest, S1's live picks, build2 d3/asm price, slippage_spread_share=0.0, max_open=20

Runs ending above the $1000 start: 12/24.

| q | stop | fee | final_equity | total_return | n_trades | win_rate | profit_factor | sharpe | sortino | max_dd_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 265.02 | -0.7350 | 11,732 | 0.2739 | 0.6907 | -15.882 | -20.571 | -0.7350 |
| 0.01 | 0p5 | maker | 888.71 | -0.1113 | 12,546 | 0.2703 | 0.9691 | -1.259 | -2.807 | -0.1616 |
| 0.01 | 1p0 | taker | 333.44 | -0.6666 | 11,305 | 0.3930 | 0.7942 | -11.826 | -16.226 | -0.6666 |
| 0.01 | 1p0 | maker | 1162.68 | 0.1627 | 11,712 | 0.3920 | 1.0311 | 1.808 | 4.088 | -0.0928 |
| 0.01 | 2p0 | taker | 624.30 | -0.3757 | 9,915 | 0.5400 | 0.9176 | -3.688 | -5.604 | -0.3757 |
| 0.01 | 2p0 | maker | 1617.45 | 0.6174 | 10,040 | 0.5351 | 1.0868 | 4.263 | 7.438 | -0.0979 |
| 0.01 | none | taker | 1432.51 | 0.4325 | 6,513 | 0.6983 | 1.0868 | 2.603 | 3.502 | -0.1497 |
| 0.01 | none | maker | 3357.10 | 2.3571 | 6,590 | 0.7021 | 1.2996 | 8.089 | 13.879 | -0.1313 |
| 0.005 | 0p5 | taker | 506.80 | -0.4932 | 6,443 | 0.2736 | 0.7088 | -11.204 | -15.696 | -0.4932 |
| 0.005 | 0p5 | maker | 982.21 | -0.0178 | 6,650 | 0.2716 | 0.9907 | -0.193 | -0.461 | -0.0975 |
| 0.005 | 1p0 | taker | 531.09 | -0.4689 | 6,358 | 0.3886 | 0.7820 | -8.891 | -12.090 | -0.4690 |
| 0.005 | 1p0 | maker | 1032.24 | 0.0322 | 6,554 | 0.3863 | 1.0122 | 0.581 | 1.125 | -0.0881 |
| 0.005 | 2p0 | taker | 611.58 | -0.3884 | 6,035 | 0.5324 | 0.8577 | -5.200 | -7.289 | -0.3884 |
| 0.005 | 2p0 | maker | 1129.57 | 0.1296 | 6,175 | 0.5307 | 1.0373 | 1.468 | 2.504 | -0.0814 |
| 0.005 | none | taker | 1296.18 | 0.2962 | 4,779 | 0.7039 | 1.0920 | 2.191 | 2.803 | -0.1451 |
| 0.005 | none | maker | 2173.02 | 1.1730 | 4,811 | 0.7042 | 1.2837 | 5.878 | 7.683 | -0.0899 |
| 0.001 | 0p5 | taker | 894.23 | -0.1058 | 1,323 | 0.2857 | 0.7574 | -5.670 | -9.913 | -0.1065 |
| 0.001 | 0p5 | maker | 1033.83 | 0.0338 | 1,335 | 0.2861 | 1.0917 | 1.550 | 4.745 | -0.0373 |
| 0.001 | 1p0 | taker | 884.71 | -0.1153 | 1,322 | 0.3911 | 0.7890 | -5.601 | -7.369 | -0.1160 |
| 0.001 | 1p0 | maker | 1022.97 | 0.0230 | 1,335 | 0.3918 | 1.0456 | 1.050 | 2.060 | -0.0410 |
| 0.001 | 2p0 | taker | 856.19 | -0.1438 | 1,314 | 0.5221 | 0.7939 | -5.234 | -5.938 | -0.1445 |
| 0.001 | 2p0 | maker | 985.89 | -0.0141 | 1,329 | 0.5214 | 0.9795 | -0.446 | -0.610 | -0.0467 |
| 0.001 | none | taker | 1125.03 | 0.1250 | 1,279 | 0.7475 | 1.1695 | 2.112 | 2.219 | -0.0905 |
| 0.001 | none | maker | 1299.05 | 0.2991 | 1,288 | 0.7484 | 1.3964 | 4.447 | 4.672 | -0.0799 |

### Costs (USD and share of gross), per run
| q | stop | fee | gross | fee | fee_share | slippage | slip_share | funding_paid | fund_paid_share | funding_received | fund_recv_share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 257.30 | 993.00 | 3.8594 | 0.00 | 0.0000 | 6.17 | 0.0240 | 6.89 | 0.0268 |
| 0.01 | 0p5 | maker | 504.38 | 617.06 | 1.2234 | 0.00 | 0.0000 | 11.31 | 0.0224 | 12.70 | 0.0252 |
| 0.01 | 1p0 | taker | 404.11 | 1072.73 | 2.6545 | 0.00 | 0.0000 | 12.16 | 0.0301 | 14.21 | 0.0352 |
| 0.01 | 1p0 | maker | 816.39 | 656.88 | 0.8046 | 0.00 | 0.0000 | 22.01 | 0.0270 | 25.18 | 0.0308 |
| 0.01 | 2p0 | taker | 852.66 | 1231.85 | 1.4447 | 0.00 | 0.0000 | 24.92 | 0.0292 | 28.41 | 0.0333 |
| 0.01 | 2p0 | maker | 1292.97 | 681.00 | 0.5267 | 0.00 | 0.0000 | 40.56 | 0.0314 | 46.04 | 0.0356 |
| 0.01 | none | taker | 1626.08 | 1200.65 | 0.7384 | 0.00 | 0.0000 | 57.93 | 0.0356 | 65.01 | 0.0400 |
| 0.01 | none | maker | 3010.10 | 665.93 | 0.2212 | 0.00 | 0.0000 | 95.21 | 0.0316 | 108.14 | 0.0359 |
| 0.005 | 0p5 | taker | 228.98 | 722.41 | 3.1548 | 0.00 | 0.0000 | 3.74 | 0.0163 | 3.96 | 0.0173 |
| 0.005 | 0p5 | maker | 325.32 | 343.35 | 1.0554 | 0.00 | 0.0000 | 5.34 | 0.0164 | 5.57 | 0.0171 |
| 0.005 | 1p0 | taker | 258.96 | 728.87 | 2.8146 | 0.00 | 0.0000 | 7.01 | 0.0271 | 8.01 | 0.0309 |
| 0.005 | 1p0 | maker | 374.50 | 343.47 | 0.9172 | 0.00 | 0.0000 | 9.83 | 0.0263 | 11.05 | 0.0295 |
| 0.005 | 2p0 | taker | 347.39 | 737.80 | 2.1238 | 0.00 | 0.0000 | 12.86 | 0.0370 | 14.85 | 0.0427 |
| 0.005 | 2p0 | maker | 464.65 | 338.49 | 0.7285 | 0.00 | 0.0000 | 17.58 | 0.0378 | 21.00 | 0.0452 |
| 0.005 | none | taker | 1120.43 | 829.48 | 0.7403 | 0.00 | 0.0000 | 39.58 | 0.0353 | 44.80 | 0.0400 |
| 0.005 | none | maker | 1534.81 | 367.34 | 0.2393 | 0.00 | 0.0000 | 52.85 | 0.0344 | 58.40 | 0.0381 |
| 0.001 | 0p5 | taker | 95.24 | 200.84 | 2.1088 | 0.00 | 0.0000 | 0.90 | 0.0094 | 0.73 | 0.0076 |
| 0.001 | 0p5 | maker | 106.57 | 72.55 | 0.6808 | 0.00 | 0.0000 | 0.98 | 0.0092 | 0.79 | 0.0074 |
| 0.001 | 1p0 | taker | 85.07 | 200.12 | 2.3525 | 0.00 | 0.0000 | 1.58 | 0.0186 | 1.34 | 0.0158 |
| 0.001 | 1p0 | maker | 95.56 | 72.32 | 0.7569 | 0.00 | 0.0000 | 1.71 | 0.0179 | 1.45 | 0.0152 |
| 0.001 | 2p0 | taker | 53.00 | 196.61 | 3.7098 | 0.00 | 0.0000 | 2.96 | 0.0558 | 2.76 | 0.0520 |
| 0.001 | 2p0 | maker | 57.19 | 71.08 | 1.2428 | 0.00 | 0.0000 | 3.19 | 0.0558 | 2.97 | 0.0519 |
| 0.001 | none | taker | 337.85 | 211.70 | 0.6266 | 0.00 | 0.0000 | 9.74 | 0.0288 | 8.63 | 0.0255 |
| 0.001 | none | maker | 376.64 | 76.42 | 0.2029 | 0.00 | 0.0000 | 10.47 | 0.0278 | 9.31 | 0.0247 |

### CAGR (annualised, N days), per run
| q | stop | fee | cagr | cagr_n_days |
|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.9948 | 92 |
| 0.01 | 0p5 | maker | -0.3738 | 92 |
| 0.01 | 1p0 | taker | -0.9872 | 92 |
| 0.01 | 1p0 | maker | 0.8185 | 92 |
| 0.01 | 2p0 | taker | -0.8457 | 92 |
| 0.01 | 2p0 | maker | 5.7377 | 92 |
| 0.01 | none | taker | 3.1620 | 92 |
| 0.01 | none | maker | 121.0980 | 92 |
| 0.005 | 0p5 | taker | -0.9326 | 92 |
| 0.005 | 0p5 | maker | -0.0687 | 92 |
| 0.005 | 1p0 | taker | -0.9188 | 92 |
| 0.005 | 1p0 | maker | 0.1341 | 92 |
| 0.005 | 2p0 | taker | -0.8578 | 92 |
| 0.005 | 2p0 | maker | 0.6215 | 92 |
| 0.005 | none | taker | 1.7989 | 92 |
| 0.005 | none | maker | 20.7404 | 92 |
| 0.001 | 0p5 | taker | -0.3582 | 92 |
| 0.001 | 0p5 | maker | 0.1411 | 92 |
| 0.001 | 1p0 | taker | -0.3849 | 92 |
| 0.001 | 1p0 | maker | 0.0943 | 92 |
| 0.001 | 2p0 | taker | -0.4599 | 92 |
| 0.001 | 2p0 | maker | -0.0548 | 92 |
| 0.001 | none | taker | 0.5958 | 92 |
| 0.001 | none | maker | 1.8236 | 92 |

### Daily P&L, per run
| q | stop | fee | mean | median | share_positive_days | worst_day | best_day |
|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -7.9031 | -5.8209 | 0.1720 | -45.49 | 22.59 |
| 0.01 | 0p5 | maker | -1.1967 | -2.3734 | 0.3871 | -29.43 | 82.57 |
| 0.01 | 1p0 | taker | -7.1674 | -6.2554 | 0.2258 | -42.71 | 36.21 |
| 0.01 | 1p0 | maker | 1.7492 | 1.0075 | 0.5376 | -29.26 | 111.85 |
| 0.01 | 2p0 | taker | -4.0398 | -2.7909 | 0.3548 | -56.13 | 78.21 |
| 0.01 | 2p0 | maker | 6.6392 | 5.5338 | 0.6237 | -76.53 | 162.74 |
| 0.01 | none | taker | 4.6506 | 3.9712 | 0.6129 | -100.23 | 121.41 |
| 0.01 | none | maker | 25.3452 | 19.3743 | 0.7097 | -136.53 | 236.86 |
| 0.005 | 0p5 | taker | -5.3032 | -4.5194 | 0.1613 | -35.07 | 29.28 |
| 0.005 | 0p5 | maker | -0.1913 | -1.7876 | 0.3871 | -21.43 | 63.25 |
| 0.005 | 1p0 | taker | -5.0420 | -3.4889 | 0.2688 | -35.51 | 43.11 |
| 0.005 | 1p0 | maker | 0.3466 | -0.6666 | 0.4839 | -31.09 | 81.70 |
| 0.005 | 2p0 | taker | -4.1766 | -2.3129 | 0.3333 | -38.31 | 63.87 |
| 0.005 | 2p0 | maker | 1.3932 | 0.0837 | 0.5054 | -50.15 | 115.45 |
| 0.005 | none | taker | 3.1847 | 4.6978 | 0.6022 | -98.32 | 144.29 |
| 0.005 | none | maker | 12.6132 | 13.2561 | 0.6989 | -154.03 | 225.70 |
| 0.001 | 0p5 | taker | -1.1374 | -1.0278 | 0.2366 | -8.77 | 19.17 |
| 0.001 | 0p5 | maker | 0.3638 | -0.2409 | 0.4086 | -7.76 | 23.78 |
| 0.001 | 1p0 | taker | -1.2397 | -0.5770 | 0.3118 | -13.32 | 18.47 |
| 0.001 | 1p0 | maker | 0.2470 | 0.0000 | 0.4409 | -9.89 | 23.01 |
| 0.001 | 2p0 | taker | -1.5463 | -0.4356 | 0.3763 | -20.09 | 23.50 |
| 0.001 | 2p0 | maker | -0.1517 | 0.2830 | 0.5161 | -16.70 | 28.32 |
| 0.001 | none | taker | 1.3444 | 0.8187 | 0.5806 | -58.45 | 46.30 |
| 0.001 | none | maker | 3.2156 | 1.7135 | 0.6452 | -56.70 | 55.08 |

### Trades, per run
| q | stop | fee | win_rate(mu) | stop_share | timeout_share | mean_net | median_net | mean_roc | median_roc | mean_win | mean_loss | mean_holding_min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.2739 | 0.7258 | 0.0003 | -0.0626 | -0.1884 | -0.0022 | -0.0078 | 0.5114 | -0.2788 | 46.1 |
| 0.01 | 0p5 | maker | 0.2703 | 0.7292 | 0.0005 | -0.0089 | -0.2681 | -0.0002 | -0.0059 | 1.0278 | -0.3938 | 46.0 |
| 0.01 | 1p0 | taker | 0.3930 | 0.6039 | 0.0031 | -0.0590 | -0.2808 | -0.0019 | -0.0103 | 0.5776 | -0.4727 | 79.4 |
| 0.01 | 1p0 | maker | 0.3920 | 0.6044 | 0.0036 | 0.0139 | -0.4214 | 0.0003 | -0.0083 | 1.1656 | -0.7369 | 79.5 |
| 0.01 | 2p0 | taker | 0.5400 | 0.4360 | 0.0240 | -0.0379 | 0.2792 | -0.0009 | 0.0071 | 0.7674 | -1.0217 | 137.6 |
| 0.01 | 2p0 | maker | 0.5351 | 0.4404 | 0.0245 | 0.0615 | 0.4778 | 0.0010 | 0.0086 | 1.4042 | -1.5691 | 137.3 |
| 0.01 | none | taker | 0.6983 | 0.0000 | 0.3017 | 0.0664 | 0.6678 | 0.0012 | 0.0119 | 1.1391 | -2.8282 | 299.2 |
| 0.01 | none | maker | 0.7021 | 0.0000 | 0.2979 | 0.3577 | 1.0554 | 0.0038 | 0.0139 | 2.0872 | -4.6528 | 297.9 |
| 0.005 | 0p5 | taker | 0.2736 | 0.7261 | 0.0003 | -0.0765 | -0.2633 | -0.0021 | -0.0076 | 0.6819 | -0.3616 | 41.8 |
| 0.005 | 0p5 | maker | 0.2716 | 0.7278 | 0.0006 | -0.0027 | -0.2725 | -0.0000 | -0.0057 | 1.0523 | -0.3972 | 42.0 |
| 0.005 | 1p0 | taker | 0.3886 | 0.6081 | 0.0033 | -0.0738 | -0.3573 | -0.0020 | -0.0101 | 0.6796 | -0.5539 | 71.2 |
| 0.005 | 1p0 | maker | 0.3863 | 0.6097 | 0.0040 | 0.0049 | -0.3963 | 0.0001 | -0.0081 | 1.0455 | -0.6578 | 71.4 |
| 0.005 | 2p0 | taker | 0.5324 | 0.4502 | 0.0174 | -0.0644 | 0.2366 | -0.0016 | 0.0062 | 0.7203 | -0.9794 | 124.9 |
| 0.005 | 2p0 | maker | 0.5307 | 0.4517 | 0.0177 | 0.0210 | 0.3847 | 0.0004 | 0.0077 | 1.0814 | -1.2235 | 124.5 |
| 0.005 | none | taker | 0.7039 | 0.0000 | 0.2961 | 0.0620 | 0.5979 | 0.0012 | 0.0112 | 1.0091 | -2.4862 | 291.4 |
| 0.005 | none | maker | 0.7042 | 0.0000 | 0.2958 | 0.2438 | 0.8769 | 0.0033 | 0.0131 | 1.4881 | -3.3239 | 291.2 |
| 0.001 | 0p5 | taker | 0.2857 | 0.7143 | 0.0000 | -0.0800 | -0.3359 | -0.0017 | -0.0072 | 0.8828 | -0.4594 | 34.4 |
| 0.001 | 0p5 | maker | 0.2861 | 0.7139 | 0.0000 | 0.0253 | -0.2590 | 0.0005 | -0.0052 | 1.0547 | -0.3872 | 34.4 |
| 0.001 | 1p0 | taker | 0.3911 | 0.6089 | 0.0000 | -0.0872 | -0.4398 | -0.0018 | -0.0094 | 0.8405 | -0.6755 | 56.3 |
| 0.001 | 1p0 | maker | 0.3918 | 0.6082 | 0.0000 | 0.0172 | -0.3719 | 0.0004 | -0.0075 | 1.0064 | -0.6199 | 56.5 |
| 0.001 | 2p0 | taker | 0.5221 | 0.4703 | 0.0076 | -0.1094 | 0.1756 | -0.0023 | 0.0037 | 0.8101 | -1.1078 | 100.2 |
| 0.001 | 2p0 | maker | 0.5214 | 0.4703 | 0.0083 | -0.0106 | 0.2829 | -0.0002 | 0.0059 | 0.9677 | -1.0896 | 100.0 |
| 0.001 | none | taker | 0.7475 | 0.0000 | 0.2525 | 0.0978 | 0.5363 | 0.0019 | 0.0105 | 0.8865 | -2.4102 | 261.4 |
| 0.001 | none | maker | 0.7484 | 0.0000 | 0.2516 | 0.2322 | 0.6818 | 0.0041 | 0.0125 | 1.0599 | -2.5662 | 261.2 |

### Skips by reason, per run
| q | stop | fee | book_full | margin | min_order |
|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 211 | 362 | 1642 |
| 0.01 | 0p5 | maker | 422 | 419 | 560 |
| 0.01 | 1p0 | taker | 471 | 939 | 1232 |
| 0.01 | 1p0 | maker | 939 | 823 | 473 |
| 0.01 | 2p0 | taker | 1546 | 1805 | 681 |
| 0.01 | 2p0 | maker | 1817 | 1745 | 345 |
| 0.01 | none | taker | 3274 | 3823 | 337 |
| 0.01 | none | maker | 3910 | 3290 | 157 |
| 0.005 | 0p5 | taker | 68 | 50 | 627 |
| 0.005 | 0p5 | maker | 118 | 39 | 381 |
| 0.005 | 1p0 | taker | 85 | 138 | 607 |
| 0.005 | 1p0 | maker | 122 | 137 | 375 |
| 0.005 | 2p0 | taker | 220 | 393 | 540 |
| 0.005 | 2p0 | maker | 336 | 330 | 347 |
| 0.005 | none | taker | 957 | 1141 | 311 |
| 0.005 | none | maker | 1167 | 1014 | 196 |
| 0.001 | 0p5 | taker | 0 | 0 | 157 |
| 0.001 | 0p5 | maker | 0 | 0 | 145 |
| 0.001 | 1p0 | taker | 0 | 0 | 158 |
| 0.001 | 1p0 | maker | 0 | 0 | 145 |
| 0.001 | 2p0 | taker | 1 | 4 | 161 |
| 0.001 | 2p0 | maker | 1 | 4 | 146 |
| 0.001 | none | taker | 15 | 46 | 140 |
| 0.001 | none | maker | 15 | 49 | 128 |

### Leverage and risk, per run
| q | stop | fee | peak_margin_used | mean_open | max_open | n_liquidations |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 978.29 | 4.75 | 20 | 0 |
| 0.01 | 0p5 | maker | 999.15 | 5.05 | 20 | 0 |
| 0.01 | 1p0 | taker | 971.20 | 7.24 | 20 | 0 |
| 0.01 | 1p0 | maker | 1240.57 | 7.50 | 20 | 0 |
| 0.01 | 2p0 | taker | 986.60 | 10.58 | 20 | 0 |
| 0.01 | 2p0 | maker | 1782.37 | 10.69 | 20 | 0 |
| 0.01 | none | taker | 1566.00 | 14.79 | 20 | 0 |
| 0.01 | none | maker | 3486.20 | 14.89 | 20 | 0 |
| 0.005 | 0p5 | taker | 849.66 | 2.99 | 20 | 0 |
| 0.005 | 0p5 | maker | 1009.84 | 3.08 | 20 | 0 |
| 0.005 | 1p0 | taker | 948.31 | 4.24 | 20 | 0 |
| 0.005 | 1p0 | maker | 1042.55 | 4.37 | 20 | 0 |
| 0.005 | 2p0 | taker | 961.60 | 6.43 | 20 | 0 |
| 0.005 | 2p0 | maker | 1163.41 | 6.56 | 20 | 0 |
| 0.005 | none | taker | 1317.75 | 10.84 | 20 | 0 |
| 0.005 | none | maker | 2142.25 | 10.90 | 20 | 0 |
| 0.001 | 0p5 | taker | 742.70 | 1.57 | 16 | 0 |
| 0.001 | 0p5 | maker | 810.04 | 1.57 | 16 | 0 |
| 0.001 | 1p0 | taker | 835.08 | 1.73 | 18 | 0 |
| 0.001 | 1p0 | maker | 910.33 | 1.74 | 18 | 0 |
| 0.001 | 2p0 | taker | 912.02 | 2.14 | 20 | 0 |
| 0.001 | 2p0 | maker | 990.82 | 2.16 | 20 | 0 |
| 0.001 | none | taker | 1130.42 | 3.67 | 20 | 0 |
| 0.001 | none | maker | 1291.07 | 3.68 | 20 | 0 |

### Liquidation events, per run
none, in any of the 24 runs.

### Splits: top/bottom 10 coins (net of trades involving the coin, each trade counted for both coins) and pairs (one run per q, stop=none, fee=maker; see the full section file for all 24)
**q0.01_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 748.23 |
| TNSR | 305.31 |
| TRUMP | 171.82 |
| WLFI | 167.02 |
| UNI | 141.82 |
| NOT | 134.44 |
| SOPH | 118.92 |
| SAGA | 117.25 |
| MEME | 109.50 |
| APT | 106.66 |
**q0.01_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| POLYX | -59.13 |
| FARTCOIN | -62.35 |
| XLM | -63.31 |
| STX | -67.56 |
| ZEC | -84.11 |
| MON | -99.60 |
| JTO | -125.16 |
| ZRO | -139.22 |
| S | -174.59 |
| ETHFI | -183.61 |
**q0.01_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| SOPH/W | 40.74 |
| APT/UNI | 35.74 |
| HMSTR/TAO | 32.34 |
| NEAR/WLD | 31.25 |
| SEI/UNI | 29.79 |
| SPX/ZRO | 28.66 |
| TNSR/UNI | 26.77 |
| TNSR/TRUMP | 24.97 |
| NEAR/WLFI | 23.60 |
| HMSTR/MELANIA | 23.20 |
**q0.01_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| AR/JUP | -40.80 |
| CHIP/STX | -41.92 |
| JTO/JUP | -43.62 |
| ENA/NEAR | -50.04 |
| ETHFI/NOT | -50.32 |
| ADA/FARTCOIN | -50.52 |
| JTO/MINA | -59.38 |
| OP/WLD | -59.46 |
| MON/ZRO | -67.67 |
| S/ZRO | -93.36 |

**q0.005_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| HMSTR | 250.73 |
| WLFI | 120.21 |
| TNSR | 108.86 |
| GRAM | 67.19 |
| SOPH | 65.11 |
| FET | 63.24 |
| VIRTUAL | 62.21 |
| REZ | 61.21 |
| NOT | 58.74 |
| UNI | 57.65 |
**q0.005_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| ACE | -35.36 |
| STX | -36.03 |
| JTO | -41.20 |
| kLUNC | -45.65 |
| MINA | -45.78 |
| STRK | -46.66 |
| LINEA | -50.81 |
| ARB | -101.73 |
| ETHFI | -115.68 |
| FARTCOIN | -159.68 |
**q0.005_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| SOPH/W | 25.93 |
| APE/DASH | 18.36 |
| GRAM/VIRTUAL | 14.79 |
| CC/GRASS | 12.75 |
| DOT/kSHIB | 12.00 |
| FET/STBL | 11.90 |
| OP/ZRO | 11.87 |
| PUMP/SKR | 11.73 |
| STABLE/VIRTUAL | 11.63 |
| PUMP/UNI | 11.50 |
**q0.005_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| INIT/LINK | -22.68 |
| GRASS/ZRO | -23.13 |
| AR/JUP | -25.46 |
| CHIP/STX | -25.73 |
| ACE/HBAR | -25.97 |
| JTO/MINA | -27.38 |
| ADA/FARTCOIN | -30.04 |
| ETHFI/NOT | -31.43 |
| MET/TRUMP | -49.62 |
| ARB/FARTCOIN | -88.08 |

**q0.001_stopnone_feemaker** -- top 10 coins:
| coin | net |
|---|---|
| TNSR | 42.80 |
| HMSTR | 38.51 |
| WLFI | 35.35 |
| CC | 27.79 |
| XMR | 25.00 |
| ZORA | 24.78 |
| APT | 22.92 |
| SKR | 22.51 |
| CASHCAT | 22.11 |
| NEO | 21.69 |
**q0.001_stopnone_feemaker** -- bottom 10 coins:
| coin | net |
|---|---|
| ACE | -14.92 |
| GMT | -15.83 |
| ME | -16.42 |
| HEMI | -18.62 |
| 0G | -19.05 |
| APEX | -20.00 |
| MET | -21.32 |
| XLM | -24.18 |
| NEAR | -30.49 |
| kLUNC | -41.34 |
**q0.001_stopnone_feemaker** -- top 10 pairs:
| pair | net |
|---|---|
| CASHCAT/MOODENG | 8.45 |
| AAVE/XPL | 6.66 |
| MINA/kPEPE | 6.40 |
| FET/STBL | 6.07 |
| ALT/HMSTR | 5.95 |
| PUMP/SKR | 5.65 |
| HMSTR/SUSHI | 5.52 |
| BERA/COMP | 5.31 |
| MET/REZ | 5.31 |
| IO/NOT | 5.19 |
**q0.001_stopnone_feemaker** -- bottom 10 pairs:
| pair | net |
|---|---|
| DOT/W | -8.72 |
| 0G/kLUNC | -8.76 |
| ME/SUI | -8.86 |
| OP/XLM | -9.03 |
| DOT/GRASS | -9.35 |
| ACE/SUSHI | -9.88 |
| LINK/NEAR | -12.16 |
| DASH/POL | -13.97 |
| ACE/HEMI | -16.87 |
| MET/W | -21.08 |

### Drawdown and distance to liquidation, per run
| q | stop | fee | max_dd_usd | max_dd_pct | dd_start | dd_bottom | dd_recovery | longest_underwater_days | min_dist_ratio | median_dist_ratio | date_of_min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -734.98 | -0.7350 | 2026-07-12 | 2026-10-13 | None | 93 | 2.1510 | 3.4745 | 2026-09-07 |
| 0.01 | 0p5 | maker | -161.59 | -0.1616 | 2026-07-12 | 2026-08-11 | 2026-09-08 | 57 | 2.1314 | 3.2261 | 2026-09-07 |
| 0.01 | 1p0 | taker | -666.56 | -0.6666 | 2026-07-12 | 2026-10-13 | None | 93 | 2.1561 | 2.5992 | 2026-07-24 |
| 0.01 | 1p0 | maker | -92.80 | -0.0928 | 2026-07-12 | 2026-08-09 | 2026-08-25 | 43 | 2.1368 | 2.5282 | 2026-07-24 |
| 0.01 | 2p0 | taker | -375.70 | -0.3757 | 2026-07-12 | 2026-10-13 | None | 93 | 2.1136 | 2.3478 | 2026-09-27 |
| 0.01 | 2p0 | maker | -170.64 | -0.0979 | 2026-09-26 | 2026-10-03 | None | 17 | 2.1155 | 2.3412 | 2026-09-27 |
| 0.01 | none | taker | -162.27 | -0.1497 | 2026-08-13 | 2026-08-20 | 2026-08-27 | 21 | 2.0643 | 2.2861 | 2026-08-24 |
| 0.01 | none | maker | -173.37 | -0.1313 | 2026-09-02 | 2026-09-06 | 2026-09-07 | 9 | 2.0380 | 2.2714 | 2026-08-05 |
| 0.005 | 0p5 | taker | -493.20 | -0.4932 | 2026-07-12 | 2026-10-13 | None | 93 | 2.1317 | 5.6067 | 2026-09-07 |
| 0.005 | 0p5 | maker | -97.47 | -0.0975 | 2026-07-12 | 2026-08-17 | 2026-09-08 | 57 | 2.1030 | 5.3154 | 2026-09-07 |
| 0.005 | 1p0 | taker | -468.95 | -0.4690 | 2026-07-12 | 2026-10-12 | None | 93 | 2.1603 | 4.7013 | 2026-08-26 |
| 0.005 | 1p0 | maker | -88.12 | -0.0881 | 2026-07-12 | 2026-09-06 | 2026-09-08 | 57 | 2.1634 | 4.6043 | 2026-08-09 |
| 0.005 | 2p0 | taker | -388.42 | -0.3884 | 2026-07-12 | 2026-10-13 | None | 93 | 2.1406 | 3.4345 | 2026-09-02 |
| 0.005 | 2p0 | maker | -81.64 | -0.0814 | 2026-08-29 | 2026-09-06 | 2026-09-08 | 47 | 2.1555 | 3.4248 | 2026-09-08 |
| 0.005 | none | taker | -153.71 | -0.1451 | 2026-07-22 | 2026-08-20 | 2026-09-02 | 41 | 2.1069 | 2.4181 | 2026-09-27 |
| 0.005 | none | maker | -154.03 | -0.0899 | 2026-09-22 | 2026-09-23 | 2026-09-29 | 10 | 2.1094 | 2.4328 | 2026-09-27 |
| 0.001 | 0p5 | taker | -106.50 | -0.1065 | 2026-07-12 | 2026-10-12 | None | 93 | 2.8603 | 19.8922 | 2026-09-07 |
| 0.001 | 0p5 | maker | -37.26 | -0.0373 | 2026-07-12 | 2026-08-17 | 2026-08-29 | 47 | 2.8624 | 19.8935 | 2026-09-26 |
| 0.001 | 1p0 | taker | -116.01 | -0.1160 | 2026-07-12 | 2026-10-12 | None | 93 | 2.6084 | 16.1972 | 2026-09-07 |
| 0.001 | 1p0 | maker | -41.05 | -0.0410 | 2026-07-16 | 2026-08-16 | 2026-08-29 | 43 | 2.6111 | 16.1989 | 2026-09-07 |
| 0.001 | 2p0 | taker | -144.51 | -0.1445 | 2026-07-12 | 2026-10-12 | None | 93 | 2.3252 | 12.0889 | 2026-09-07 |
| 0.001 | 2p0 | maker | -46.87 | -0.0467 | 2026-07-16 | 2026-08-15 | 2026-09-26 | 71 | 2.3171 | 12.0909 | 2026-09-07 |
| 0.001 | none | taker | -92.93 | -0.0905 | 2026-07-22 | 2026-07-28 | 2026-09-07 | 46 | 2.1844 | 8.6800 | 2026-09-26 |
| 0.001 | none | maker | -83.14 | -0.0799 | 2026-07-22 | 2026-07-28 | 2026-08-28 | 36 | 2.1861 | 8.6825 | 2026-09-26 |

### Vault block total P&L, per run
One block (fold 8): from the vault start to the day after the last vault event, 00:00:00 UTC. "outside" is the exit spill after that end; block + outside reconciles to final_equity - start to 1e-6 (asserted in the generator).

**q0.01_stop0p5_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -734.98 | -0.7350 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop0p5_feemaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -111.29 | -0.1113 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -666.56 | -0.6666 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop1p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 162.68 | 0.1627 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -375.70 | -0.3757 |
| outside | 0 | 0.00 | n/a |

**q0.01_stop2p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 617.45 | 0.6174 |
| outside | 0 | 0.00 | n/a |

**q0.01_stopnone_feetaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 432.51 | 0.4325 |
| outside | 0 | 0.00 | n/a |

**q0.01_stopnone_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 2357.10 | 2.3571 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -493.20 | -0.4932 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop0p5_feemaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -17.79 | -0.0178 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -468.91 | -0.4689 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop1p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 32.24 | 0.0322 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -388.42 | -0.3884 |
| outside | 0 | 0.00 | n/a |

**q0.005_stop2p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 129.57 | 0.1296 |
| outside | 0 | 0.00 | n/a |

**q0.005_stopnone_feetaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 296.18 | 0.2962 |
| outside | 0 | 0.00 | n/a |

**q0.005_stopnone_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 1173.02 | 1.1730 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -105.77 | -0.1058 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop0p5_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 33.83 | 0.0338 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -115.29 | -0.1153 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop1p0_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 22.97 | 0.0230 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feetaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -143.81 | -0.1438 |
| outside | 0 | 0.00 | n/a |

**q0.001_stop2p0_feemaker** (n_months_positive=0/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | -14.11 | -0.0141 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feetaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 125.03 | 0.1250 |
| outside | 0 | 0.00 | n/a |

**q0.001_stopnone_feemaker** (n_months_positive=1/1):
| fold | n_days | total_pnl_usd | total_pnl_pct |
|---|---|---|---|
| 8 | 93 | 299.05 | 0.2991 |
| outside | 0 | 0.00 | n/a |

### EV check: not run on the vault (the expanding-window fit needs earlier test months' trades of the same tag; not part of the HL-VAULT1 brief)

### cost-share diagnostic (OVERLAPPING accounts across the 24 runs, not a combined P&L)
n_trades=138,683 gross=14,626.14 fee=12,631.95 funding_net=-51.60 net=2,045.79 fee_share_of_gross=0.8637

### Known gaps
- slippage excluded by the user's choice (legs are small); costs are a lower bound and results an upper bound (optimistic).
- max_leverage is today's snapshot (hindsight); limits were different in the past.
- liquidation is checked on 1-minute closes; a move inside a minute can liquidate earlier.
- maker fills are assumed to fill; in practice they may not.
- the vault was opened once; no pass/fail rule; settings were frozen before any vault row was read. The model, pick and calibration caveats of this vault run are in the [HL-VAULT1] summary section.

### Equity curve PNGs
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feetaker_vault_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.01_feemaker_vault_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feetaker_vault_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.005_feemaker_vault_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feetaker_vault_open20.png
- research/dislocation_model/logs/s1_profit1_equity_q0.001_feemaker_vault_open20.png
Full section (all 24 runs' splits, identical per-run tables): research/dislocation_model/logs/s1_profit1_numbers_section_vault_open20.md

## [HL-VAULT1] Summary VAULT (opened once, 2026-11-12): test months vs vault, vault lift and calibration (scripts s1_vault_report.py, s1_profit1_numbers_gen.py with PROFIT1_VAULT=1)

### Side by side: test months vs vault, same 24 runs, both max_open
Test period 2025-12-21 .. 2026-07-12 (exclusive end); vault 2026-07-13 .. last vault event day. Window length in days (CAGR basis): test_open10 [202, 203], test_open20 [202, 203], vault_open10 [92], vault_open20 [92]. Equity and return are NOT per-month comparable (the vault is about 3 months, the test period about 7); CAGR extrapolates a short window. Runs ending above the $1,000 start: test_open10 18/24, test_open20 19/24, vault_open10 12/24, vault_open20 12/24.

**final equity ($)**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 155.63 | 130.73 | 304.04 | 265.02 |
| 0.01 | 0p5 | maker | 1,203.04 | 1,207.36 | 942.96 | 888.71 |
| 0.01 | 1p0 | taker | 351.90 | 270.90 | 442.27 | 333.44 |
| 0.01 | 1p0 | maker | 2,417.34 | 3,525.20 | 1,162.00 | 1,162.68 |
| 0.01 | 2p0 | taker | 929.58 | 1,132.54 | 762.61 | 624.30 |
| 0.01 | 2p0 | maker | 3,613.17 | 9,270.44 | 1,465.61 | 1,617.45 |
| 0.01 | none | taker | 2,205.99 | 4,036.05 | 1,263.85 | 1,432.51 |
| 0.01 | none | maker | 5,034.35 | 16,935.92 | 2,068.41 | 3,357.10 |
| 0.005 | 0p5 | taker | 353.37 | 282.29 | 515.89 | 506.80 |
| 0.005 | 0p5 | maker | 1,332.97 | 1,379.20 | 974.05 | 982.21 |
| 0.005 | 1p0 | taker | 701.18 | 616.25 | 592.44 | 531.09 |
| 0.005 | 1p0 | maker | 2,374.42 | 2,768.95 | 1,074.18 | 1,032.24 |
| 0.005 | 2p0 | taker | 1,250.74 | 1,509.28 | 731.46 | 611.58 |
| 0.005 | 2p0 | maker | 3,315.02 | 5,736.34 | 1,216.83 | 1,129.57 |
| 0.005 | none | taker | 1,960.18 | 3,369.67 | 1,268.65 | 1,296.18 |
| 0.005 | none | maker | 4,138.00 | 9,749.47 | 1,777.04 | 2,173.02 |
| 0.001 | 0p5 | taker | 858.01 | 865.11 | 888.73 | 894.23 |
| 0.001 | 0p5 | maker | 1,189.94 | 1,225.71 | 1,025.86 | 1,033.83 |
| 0.001 | 1p0 | taker | 1,009.06 | 1,033.16 | 883.13 | 884.71 |
| 0.001 | 1p0 | maker | 1,417.70 | 1,459.65 | 1,016.54 | 1,022.97 |
| 0.001 | 2p0 | taker | 1,199.47 | 1,200.27 | 860.32 | 856.19 |
| 0.001 | 2p0 | maker | 1,638.86 | 1,686.80 | 979.53 | 985.89 |
| 0.001 | none | taker | 1,511.91 | 1,586.60 | 1,083.23 | 1,125.03 |
| 0.001 | none | maker | 2,012.22 | 2,078.90 | 1,229.95 | 1,299.05 |

**return**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.8444 | -0.8693 | -0.6960 | -0.7350 |
| 0.01 | 0p5 | maker | 0.2030 | 0.2074 | -0.0570 | -0.1113 |
| 0.01 | 1p0 | taker | -0.6481 | -0.7291 | -0.5577 | -0.6666 |
| 0.01 | 1p0 | maker | 1.4173 | 2.5252 | 0.1620 | 0.1627 |
| 0.01 | 2p0 | taker | -0.0704 | 0.1325 | -0.2374 | -0.3757 |
| 0.01 | 2p0 | maker | 2.6132 | 8.2704 | 0.4656 | 0.6174 |
| 0.01 | none | taker | 1.2060 | 3.0360 | 0.2639 | 0.4325 |
| 0.01 | none | maker | 4.0344 | 15.9359 | 1.0684 | 2.3571 |
| 0.005 | 0p5 | taker | -0.6466 | -0.7177 | -0.4841 | -0.4932 |
| 0.005 | 0p5 | maker | 0.3330 | 0.3792 | -0.0260 | -0.0178 |
| 0.005 | 1p0 | taker | -0.2988 | -0.3838 | -0.4076 | -0.4689 |
| 0.005 | 1p0 | maker | 1.3744 | 1.7689 | 0.0742 | 0.0322 |
| 0.005 | 2p0 | taker | 0.2507 | 0.5093 | -0.2685 | -0.3884 |
| 0.005 | 2p0 | maker | 2.3150 | 4.7363 | 0.2168 | 0.1296 |
| 0.005 | none | taker | 0.9602 | 2.3697 | 0.2687 | 0.2962 |
| 0.005 | none | maker | 3.1380 | 8.7495 | 0.7770 | 1.1730 |
| 0.001 | 0p5 | taker | -0.1420 | -0.1349 | -0.1113 | -0.1058 |
| 0.001 | 0p5 | maker | 0.1899 | 0.2257 | 0.0259 | 0.0338 |
| 0.001 | 1p0 | taker | 0.0091 | 0.0332 | -0.1169 | -0.1153 |
| 0.001 | 1p0 | maker | 0.4177 | 0.4597 | 0.0165 | 0.0230 |
| 0.001 | 2p0 | taker | 0.1995 | 0.2003 | -0.1397 | -0.1438 |
| 0.001 | 2p0 | maker | 0.6389 | 0.6868 | -0.0205 | -0.0141 |
| 0.001 | none | taker | 0.5119 | 0.5866 | 0.0832 | 0.1250 |
| 0.001 | none | maker | 1.0122 | 1.0789 | 0.2300 | 0.2991 |

**CAGR (annualised from the window)**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.9653 | -0.9747 | -0.9911 | -0.9948 |
| 0.01 | 0p5 | maker | 0.3943 | 0.4033 | -0.2079 | -0.3738 |
| 0.01 | 1p0 | taker | -0.8471 | -0.9045 | -0.9607 | -0.9872 |
| 0.01 | 1p0 | maker | 3.8894 | 8.6350 | 0.8143 | 0.8185 |
| 0.01 | 2p0 | taker | -0.1230 | 0.2508 | -0.6588 | -0.8457 |
| 0.01 | 2p0 | maker | 9.0716 | 53.8120 | 3.5568 | 5.7377 |
| 0.01 | none | taker | 3.1477 | 11.2893 | 1.5321 | 3.1620 |
| 0.01 | none | maker | 17.2858 | 160.9700 | 16.8753 | 121.0980 |
| 0.005 | 0p5 | taker | -0.8459 | -0.8983 | -0.9276 | -0.9326 |
| 0.005 | 0p5 | maker | 0.6766 | 0.7826 | -0.0991 | -0.0687 |
| 0.005 | 1p0 | taker | -0.4718 | -0.5812 | -0.8747 | -0.9188 |
| 0.005 | 1p0 | maker | 3.7344 | 5.2416 | 0.3283 | 0.1341 |
| 0.005 | 2p0 | taker | 0.4952 | 1.0962 | -0.7108 | -0.8578 |
| 0.005 | 2p0 | maker | 7.6268 | 22.1232 | 1.1784 | 0.6215 |
| 0.005 | none | taker | 2.3539 | 7.8842 | 1.5704 | 1.7989 |
| 0.005 | none | maker | 11.8531 | 59.0091 | 8.7870 | 20.7404 |
| 0.001 | 0p5 | taker | -0.2417 | -0.2304 | -0.3737 | -0.3582 |
| 0.001 | 0p5 | maker | 0.3692 | 0.4445 | 0.1066 | 0.1411 |
| 0.001 | 1p0 | taker | 0.0164 | 0.0607 | -0.3892 | -0.3849 |
| 0.001 | 1p0 | maker | 0.8789 | 0.9806 | 0.0673 | 0.0943 |
| 0.001 | 2p0 | taker | 0.3891 | 0.3908 | -0.4495 | -0.4599 |
| 0.001 | 2p0 | maker | 1.4415 | 1.5721 | -0.0788 | -0.0548 |
| 0.001 | none | taker | 1.1028 | 1.2932 | 0.3732 | 0.5958 |
| 0.001 | none | maker | 2.5157 | 2.7280 | 1.2731 | 1.8236 |

**trades**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 19,901 | 22,681 | 10,187 | 11,732 |
| 0.01 | 0p5 | maker | 21,952 | 28,556 | 10,433 | 12,546 |
| 0.01 | 1p0 | taker | 17,742 | 24,169 | 8,742 | 11,305 |
| 0.01 | 1p0 | maker | 17,982 | 25,127 | 8,864 | 11,712 |
| 0.01 | 2p0 | taker | 13,531 | 20,432 | 6,618 | 9,915 |
| 0.01 | 2p0 | maker | 13,538 | 20,508 | 6,662 | 10,040 |
| 0.01 | none | taker | 8,078 | 13,699 | 3,789 | 6,513 |
| 0.01 | none | maker | 8,069 | 13,735 | 3,832 | 6,590 |
| 0.005 | 0p5 | taker | 13,201 | 15,108 | 6,050 | 6,443 |
| 0.005 | 0p5 | maker | 13,703 | 16,106 | 6,183 | 6,650 |
| 0.005 | 1p0 | taker | 11,920 | 14,755 | 5,659 | 6,358 |
| 0.005 | 1p0 | maker | 12,055 | 15,139 | 5,752 | 6,554 |
| 0.005 | 2p0 | taker | 9,834 | 13,241 | 4,827 | 6,035 |
| 0.005 | 2p0 | maker | 9,879 | 13,340 | 4,878 | 6,175 |
| 0.005 | none | taker | 6,587 | 9,965 | 3,150 | 4,779 |
| 0.005 | none | maker | 6,595 | 9,992 | 3,156 | 4,811 |
| 0.001 | 0p5 | taker | 3,326 | 3,427 | 1,300 | 1,323 |
| 0.001 | 0p5 | maker | 3,361 | 3,469 | 1,312 | 1,335 |
| 0.001 | 1p0 | taker | 3,259 | 3,430 | 1,290 | 1,322 |
| 0.001 | 1p0 | maker | 3,285 | 3,465 | 1,303 | 1,335 |
| 0.001 | 2p0 | taker | 3,085 | 3,369 | 1,272 | 1,314 |
| 0.001 | 2p0 | maker | 3,112 | 3,404 | 1,284 | 1,329 |
| 0.001 | none | taker | 2,573 | 3,144 | 1,149 | 1,279 |
| 0.001 | none | maker | 2,583 | 3,164 | 1,158 | 1,288 |

**win rate (exit at mu)**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.2808 | 0.2805 | 0.2754 | 0.2739 |
| 0.01 | 0p5 | maker | 0.2801 | 0.2766 | 0.2756 | 0.2703 |
| 0.01 | 1p0 | taker | 0.4031 | 0.4035 | 0.3976 | 0.3930 |
| 0.01 | 1p0 | maker | 0.4060 | 0.4052 | 0.3980 | 0.3920 |
| 0.01 | 2p0 | taker | 0.5536 | 0.5519 | 0.5449 | 0.5400 |
| 0.01 | 2p0 | maker | 0.5521 | 0.5517 | 0.5416 | 0.5351 |
| 0.01 | none | taker | 0.7065 | 0.6996 | 0.7055 | 0.6983 |
| 0.01 | none | maker | 0.7081 | 0.7004 | 0.7101 | 0.7021 |
| 0.005 | 0p5 | taker | 0.2838 | 0.2799 | 0.2737 | 0.2736 |
| 0.005 | 0p5 | maker | 0.2851 | 0.2812 | 0.2733 | 0.2716 |
| 0.005 | 1p0 | taker | 0.4143 | 0.4115 | 0.3960 | 0.3886 |
| 0.005 | 1p0 | maker | 0.4158 | 0.4115 | 0.3950 | 0.3863 |
| 0.005 | 2p0 | taker | 0.5617 | 0.5609 | 0.5403 | 0.5324 |
| 0.005 | 2p0 | maker | 0.5618 | 0.5611 | 0.5396 | 0.5307 |
| 0.005 | none | taker | 0.7164 | 0.7121 | 0.7102 | 0.7039 |
| 0.005 | none | maker | 0.7196 | 0.7137 | 0.7113 | 0.7042 |
| 0.001 | 0p5 | taker | 0.2971 | 0.2971 | 0.2838 | 0.2857 |
| 0.001 | 0p5 | maker | 0.2981 | 0.2998 | 0.2851 | 0.2861 |
| 0.001 | 1p0 | taker | 0.4277 | 0.4289 | 0.3915 | 0.3911 |
| 0.001 | 1p0 | maker | 0.4286 | 0.4291 | 0.3914 | 0.3918 |
| 0.001 | 2p0 | taker | 0.5802 | 0.5767 | 0.5252 | 0.5221 |
| 0.001 | 2p0 | maker | 0.5794 | 0.5764 | 0.5241 | 0.5214 |
| 0.001 | none | taker | 0.7439 | 0.7376 | 0.7433 | 0.7475 |
| 0.001 | none | maker | 0.7449 | 0.7383 | 0.7470 | 0.7484 |

**profit factor**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 0.7595 | 0.7599 | 0.6873 | 0.6907 |
| 0.01 | 0p5 | maker | 1.0265 | 1.0215 | 0.9813 | 0.9691 |
| 0.01 | 1p0 | taker | 0.8865 | 0.8925 | 0.7990 | 0.7942 |
| 0.01 | 1p0 | maker | 1.1082 | 1.1117 | 1.0416 | 1.0311 |
| 0.01 | 2p0 | taker | 0.9913 | 1.0093 | 0.9280 | 0.9176 |
| 0.01 | 2p0 | maker | 1.1632 | 1.1686 | 1.1078 | 1.0868 |
| 0.01 | none | taker | 1.1692 | 1.1579 | 1.0977 | 1.0868 |
| 0.01 | none | maker | 1.3685 | 1.3184 | 1.3176 | 1.2996 |
| 0.005 | 0p5 | taker | 0.7900 | 0.7736 | 0.6978 | 0.7088 |
| 0.005 | 0p5 | maker | 1.0709 | 1.0685 | 0.9852 | 0.9907 |
| 0.005 | 1p0 | taker | 0.9363 | 0.9270 | 0.7958 | 0.7820 |
| 0.005 | 1p0 | maker | 1.1764 | 1.1724 | 1.0317 | 1.0122 |
| 0.005 | 2p0 | taker | 1.0389 | 1.0551 | 0.8853 | 0.8577 |
| 0.005 | 2p0 | maker | 1.2275 | 1.2507 | 1.0769 | 1.0373 |
| 0.005 | none | taker | 1.1735 | 1.1932 | 1.1349 | 1.0920 |
| 0.005 | none | maker | 1.3954 | 1.3802 | 1.3371 | 1.2837 |
| 0.001 | 0p5 | taker | 0.8717 | 0.8807 | 0.7397 | 0.7574 |
| 0.001 | 0p5 | maker | 1.1814 | 1.2094 | 1.0717 | 1.0917 |
| 0.001 | 1p0 | taker | 1.0063 | 1.0221 | 0.7797 | 0.7890 |
| 0.001 | 1p0 | maker | 1.2820 | 1.2959 | 1.0339 | 1.0456 |
| 0.001 | 2p0 | taker | 1.1132 | 1.1055 | 0.7916 | 0.7939 |
| 0.001 | 2p0 | maker | 1.3348 | 1.3295 | 0.9688 | 0.9795 |
| 0.001 | none | taker | 1.2673 | 1.2475 | 1.1256 | 1.1695 |
| 0.001 | none | maker | 1.4690 | 1.4042 | 1.3393 | 1.3964 |

**Sharpe (daily, sqrt 365)**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -11.939 | -9.821 | -18.032 | -15.882 |
| 0.01 | 0p5 | maker | 1.335 | 1.081 | -0.814 | -1.259 |
| 0.01 | 1p0 | taker | -6.230 | -5.187 | -11.619 | -11.826 |
| 0.01 | 1p0 | maker | 5.473 | 5.274 | 2.390 | 1.808 |
| 0.01 | 2p0 | taker | -0.260 | 0.692 | -3.488 | -3.688 |
| 0.01 | 2p0 | maker | 7.455 | 8.036 | 5.360 | 4.263 |
| 0.01 | none | taker | 3.898 | 4.644 | 2.671 | 2.603 |
| 0.01 | none | maker | 7.706 | 8.681 | 8.099 | 8.089 |
| 0.005 | 0p5 | taker | -7.337 | -7.071 | -13.520 | -11.204 |
| 0.005 | 0p5 | maker | 2.220 | 2.069 | -0.451 | -0.193 |
| 0.005 | 1p0 | taker | -2.359 | -2.368 | -9.706 | -8.891 |
| 0.005 | 1p0 | maker | 6.171 | 5.362 | 1.393 | 0.581 |
| 0.005 | 2p0 | taker | 1.577 | 2.014 | -4.673 | -5.200 |
| 0.005 | 2p0 | maker | 7.607 | 7.541 | 3.014 | 1.468 |
| 0.005 | none | taker | 3.725 | 4.263 | 3.231 | 2.191 |
| 0.005 | none | maker | 6.983 | 7.383 | 7.741 | 5.878 |
| 0.001 | 0p5 | taker | -2.449 | -1.888 | -6.506 | -5.670 |
| 0.001 | 0p5 | maker | 2.785 | 2.665 | 1.308 | 1.550 |
| 0.001 | 1p0 | taker | 0.185 | 0.438 | -6.091 | -5.601 |
| 0.001 | 1p0 | maker | 4.307 | 3.956 | 0.824 | 1.050 |
| 0.001 | 2p0 | taker | 2.031 | 1.776 | -5.633 | -5.234 |
| 0.001 | 2p0 | maker | 5.073 | 4.609 | -0.778 | -0.446 |
| 0.001 | none | taker | 3.650 | 3.168 | 1.928 | 2.112 |
| 0.001 | none | maker | 6.057 | 4.654 | 4.548 | 4.447 |

**max drawdown**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | -0.8444 | -0.8693 | -0.6960 | -0.7350 |
| 0.01 | 0p5 | maker | -0.1664 | -0.1683 | -0.1181 | -0.1616 |
| 0.01 | 1p0 | taker | -0.6481 | -0.7291 | -0.5577 | -0.6666 |
| 0.01 | 1p0 | maker | -0.0870 | -0.1275 | -0.0747 | -0.0928 |
| 0.01 | 2p0 | taker | -0.3352 | -0.3969 | -0.2374 | -0.3757 |
| 0.01 | 2p0 | maker | -0.0669 | -0.0968 | -0.0748 | -0.0979 |
| 0.01 | none | taker | -0.1293 | -0.1627 | -0.0897 | -0.1497 |
| 0.01 | none | maker | -0.0982 | -0.1749 | -0.0723 | -0.1313 |
| 0.005 | 0p5 | taker | -0.6466 | -0.7177 | -0.4841 | -0.4932 |
| 0.005 | 0p5 | maker | -0.0955 | -0.1211 | -0.0886 | -0.0975 |
| 0.005 | 1p0 | taker | -0.2988 | -0.3838 | -0.4076 | -0.4690 |
| 0.005 | 1p0 | maker | -0.0630 | -0.0723 | -0.0621 | -0.0881 |
| 0.005 | 2p0 | taker | -0.2284 | -0.1926 | -0.2685 | -0.3884 |
| 0.005 | 2p0 | maker | -0.0488 | -0.0805 | -0.0658 | -0.0814 |
| 0.005 | none | taker | -0.1254 | -0.1618 | -0.0810 | -0.1451 |
| 0.005 | none | maker | -0.1093 | -0.1370 | -0.0516 | -0.0899 |
| 0.001 | 0p5 | taker | -0.1420 | -0.1387 | -0.1120 | -0.1065 |
| 0.001 | 0p5 | maker | -0.0340 | -0.0363 | -0.0373 | -0.0373 |
| 0.001 | 1p0 | taker | -0.0851 | -0.0885 | -0.1176 | -0.1160 |
| 0.001 | 1p0 | maker | -0.0280 | -0.0297 | -0.0410 | -0.0410 |
| 0.001 | 2p0 | taker | -0.0715 | -0.0751 | -0.1404 | -0.1445 |
| 0.001 | 2p0 | maker | -0.0449 | -0.0449 | -0.0476 | -0.0467 |
| 0.001 | none | taker | -0.0720 | -0.1140 | -0.0559 | -0.0905 |
| 0.001 | none | maker | -0.0597 | -0.1098 | -0.0512 | -0.0799 |

**min distance to liquidation (account / maintenance)**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 4.0441 | 2.1086 | 4.0781 | 2.1510 |
| 0.01 | 0p5 | maker | 3.9968 | 2.0281 | 4.0646 | 2.1314 |
| 0.01 | 1p0 | taker | 3.9846 | 2.0438 | 4.0718 | 2.1561 |
| 0.01 | 1p0 | maker | 3.9846 | 2.0312 | 4.0739 | 2.1368 |
| 0.01 | 2p0 | taker | 3.9779 | 2.0177 | 3.9964 | 2.1136 |
| 0.01 | 2p0 | maker | 3.9768 | 2.0211 | 4.0066 | 2.1155 |
| 0.01 | none | taker | 3.5797 | 1.9770 | 3.7426 | 2.0643 |
| 0.01 | none | maker | 3.5811 | 1.9759 | 3.8077 | 2.0380 |
| 0.005 | 0p5 | taker | 4.0742 | 2.1341 | 4.1664 | 2.1317 |
| 0.005 | 0p5 | maker | 4.0130 | 2.0296 | 4.0805 | 2.1030 |
| 0.005 | 1p0 | taker | 3.9838 | 2.0525 | 4.0437 | 2.1603 |
| 0.005 | 1p0 | maker | 3.9860 | 2.0181 | 4.0107 | 2.1634 |
| 0.005 | 2p0 | taker | 3.9964 | 2.0319 | 4.0249 | 2.1406 |
| 0.005 | 2p0 | maker | 4.0099 | 2.0384 | 4.0295 | 2.1555 |
| 0.005 | none | taker | 3.6611 | 2.0326 | 3.9220 | 2.1069 |
| 0.005 | none | maker | 3.6627 | 2.0348 | 3.9976 | 2.1094 |
| 0.001 | 0p5 | taker | 3.9933 | 2.1324 | 4.1776 | 2.8603 |
| 0.001 | 0p5 | maker | 3.9952 | 2.0196 | 4.2484 | 2.8624 |
| 0.001 | 1p0 | taker | 3.9942 | 2.0222 | 4.2755 | 2.6084 |
| 0.001 | 1p0 | maker | 3.9969 | 2.0236 | 4.2792 | 2.6111 |
| 0.001 | 2p0 | taker | 3.9800 | 2.0222 | 4.1528 | 2.3252 |
| 0.001 | 2p0 | maker | 3.9810 | 2.0193 | 4.1972 | 2.3171 |
| 0.001 | none | taker | 3.9643 | 2.0179 | 4.2416 | 2.1844 |
| 0.001 | none | maker | 3.9722 | 2.0197 | 4.2430 | 2.1861 |

**fee share of gross**
| q | stop | fee | test open10 | test open20 | vault open10 | vault open20 |
|---|---|---|---|---|---|---|
| 0.01 | 0p5 | taker | 2.6053 | 2.6703 | 3.9389 | 3.8594 |
| 0.01 | 0p5 | maker | 0.8653 | 0.8858 | 1.1225 | 1.2234 |
| 0.01 | 1p0 | taker | 1.5382 | 1.5156 | 2.5071 | 2.6545 |
| 0.01 | 1p0 | maker | 0.5426 | 0.5328 | 0.7562 | 0.8046 |
| 0.01 | 2p0 | taker | 1.0299 | 0.9655 | 1.3624 | 1.4447 |
| 0.01 | 2p0 | maker | 0.3855 | 0.3763 | 0.4783 | 0.5267 |
| 0.01 | none | taker | 0.6036 | 0.6198 | 0.7208 | 0.7384 |
| 0.01 | none | maker | 0.2014 | 0.2225 | 0.2174 | 0.2212 |
| 0.005 | 0p5 | taker | 2.1053 | 2.3550 | 3.3619 | 3.1548 |
| 0.005 | 0p5 | maker | 0.7068 | 0.7114 | 1.0908 | 1.0554 |
| 0.005 | 1p0 | taker | 1.2324 | 1.2837 | 2.4594 | 2.8146 |
| 0.005 | 1p0 | maker | 0.4276 | 0.4300 | 0.8098 | 0.9172 |
| 0.005 | 2p0 | taker | 0.8767 | 0.8363 | 1.7150 | 2.1238 |
| 0.005 | 2p0 | maker | 0.3144 | 0.2965 | 0.5675 | 0.7285 |
| 0.005 | none | taker | 0.6007 | 0.5766 | 0.6646 | 0.7403 |
| 0.005 | none | maker | 0.1930 | 0.1977 | 0.2164 | 0.2393 |
| 0.001 | 0p5 | taker | 1.4313 | 1.3848 | 2.2999 | 2.1088 |
| 0.001 | 0p5 | maker | 0.4921 | 0.4593 | 0.7321 | 0.6808 |
| 0.001 | 1p0 | taker | 0.9788 | 0.9377 | 2.4979 | 2.3525 |
| 0.001 | 1p0 | maker | 0.3225 | 0.3146 | 0.8072 | 0.7569 |
| 0.001 | 2p0 | taker | 0.7155 | 0.7299 | 3.7942 | 3.7098 |
| 0.001 | 2p0 | maker | 0.2406 | 0.2444 | 1.4271 | 1.2428 |
| 0.001 | none | taker | 0.4901 | 0.5047 | 0.6930 | 0.6266 |
| 0.001 | none | maker | 0.1633 | 0.1780 | 0.2274 | 0.2029 |

### Vault lift (S1's measure; reported, not gated)
gap = mean(reach_10h) - mean(chance_10h); lift = gap(top) - gap(all vault events). All 1,280,088 vault events: reach_10h 0.3263, chance_10h 0.4055, gap -0.0792. Interval: day-block bootstrap, 2000 resamples, level 0.9875, seed 20261112. Test-month reference (s1d_report.json, pooled top 1%, 8 folds): lift 0.0841 [0.0710, 0.0976], 8/8 folds positive.

| set | n | share of vault events | mean p_10h | mean p_cal_10h | actual reach_10h | chance_10h | gap | lift | lo | hi |
|---|---|---|---|---|---|---|---|---|---|---|
| own top 1% by p_10h | 12,801 | 1.0000% | 0.8031 | 0.6647 | 0.6873 | 0.7043 | -0.0170 | 0.0621 | 0.0358 | 0.0870 |
| Rule A picks q=0.01 | 13,947 | 1.0895% | 0.7973 | 0.6617 | 0.6836 | 0.7024 | -0.0188 | 0.0604 | 0.0353 | 0.0858 |
| Rule A picks q=0.005 | 7,188 | 0.5615% | 0.8392 | 0.6848 | 0.7003 | 0.7171 | -0.0168 | 0.0624 | 0.0330 | 0.0916 |
| Rule A picks q=0.001 | 1,480 | 0.1156% | 0.9135 | 0.7263 | 0.7547 | 0.7477 | 0.0070 | 0.0862 | 0.0371 | 0.1267 |

### Vault calibration at 2 h, 5 h, 10 h (predicted vs actual; reported, not gated)
Deciles are cut from the vault events' own p (S1-H's R3 recipe). Test-month columns are s1h_report.json's R3 deciles (folds 1-7 pooled, out-of-fold test predictions of the per-fold models), read not recomputed; the vault is scored by the single pre-vault refit, a different fit, so the two sides are not the same model. 2 h and 5 h have raw p only: step 4 fitted the isotonic map p_cal at 10 h only, and none is fitted here.

**2 h**
| bucket | n | mean predicted | actual reach | actual - predicted | test-month mean predicted | test-month actual |
|---|---|---|---|---|---|---|
| decile 0 | 128,009 | 0.0242 | 0.0125 | -0.0117 | 0.0254 | 0.0111 |
| decile 1 | 128,009 | 0.0362 | 0.0171 | -0.0191 | 0.0381 | 0.0184 |
| decile 2 | 128,009 | 0.0445 | 0.0235 | -0.0210 | 0.0470 | 0.0252 |
| decile 3 | 128,008 | 0.0523 | 0.0318 | -0.0205 | 0.0555 | 0.0345 |
| decile 4 | 128,009 | 0.0603 | 0.0418 | -0.0185 | 0.0643 | 0.0451 |
| decile 5 | 128,009 | 0.0690 | 0.0557 | -0.0133 | 0.0742 | 0.0590 |
| decile 6 | 128,008 | 0.0793 | 0.0725 | -0.0068 | 0.0858 | 0.0773 |
| decile 7 | 128,009 | 0.0926 | 0.0970 | +0.0044 | 0.1009 | 0.1031 |
| decile 8 | 128,009 | 0.1124 | 0.1365 | +0.0241 | 0.1239 | 0.1416 |
| decile 9 | 128,009 | 0.1677 | 0.2207 | +0.0529 | 0.1884 | 0.2342 |
| all vault events | 1,280,088 | 0.0739 | 0.0709 | -0.0029 | n/a | n/a |
| own top 1% by p_2h | 12,801 | 0.2696 | 0.3429 | +0.0734 | n/a | n/a |
| Rule A picks q=0.01 | 13,947 | 0.2655 | 0.3387 | +0.0732 | 0.2949 | 0.3467 |
| Rule A picks q=0.005 | 7,188 | 0.2975 | 0.3670 | +0.0695 | 0.3328 | 0.3766 |
| Rule A picks q=0.001 | 1,480 | 0.3763 | 0.4230 | +0.0466 | 0.4204 | 0.4409 |

**5 h**
| bucket | n | mean predicted | actual reach | actual - predicted | test-month mean predicted | test-month actual |
|---|---|---|---|---|---|---|
| decile 0 | 128,009 | 0.0667 | 0.0478 | -0.0189 | 0.0693 | 0.0456 |
| decile 1 | 128,009 | 0.0987 | 0.0738 | -0.0250 | 0.1028 | 0.0739 |
| decile 2 | 128,009 | 0.1205 | 0.0986 | -0.0220 | 0.1259 | 0.0984 |
| decile 3 | 128,008 | 0.1406 | 0.1239 | -0.0167 | 0.1475 | 0.1265 |
| decile 4 | 128,009 | 0.1608 | 0.1529 | -0.0080 | 0.1695 | 0.1550 |
| decile 5 | 128,009 | 0.1827 | 0.1863 | +0.0036 | 0.1936 | 0.1874 |
| decile 6 | 128,008 | 0.2080 | 0.2244 | +0.0164 | 0.2216 | 0.2240 |
| decile 7 | 128,009 | 0.2397 | 0.2679 | +0.0282 | 0.2570 | 0.2687 |
| decile 8 | 128,009 | 0.2855 | 0.3290 | +0.0435 | 0.3086 | 0.3285 |
| decile 9 | 128,009 | 0.3998 | 0.4281 | +0.0284 | 0.4362 | 0.4353 |
| all vault events | 1,280,088 | 0.1903 | 0.1933 | +0.0030 | n/a | n/a |
| own top 1% by p_5h | 12,801 | 0.5821 | 0.5543 | -0.0277 | n/a | n/a |
| Rule A picks q=0.01 | 13,947 | 0.5756 | 0.5499 | -0.0256 | 0.6156 | 0.5469 |
| Rule A picks q=0.005 | 7,188 | 0.6250 | 0.5769 | -0.0480 | 0.6692 | 0.5743 |
| Rule A picks q=0.001 | 1,480 | 0.7303 | 0.6324 | -0.0978 | 0.7739 | 0.6284 |

**10 h**
| bucket | n | mean predicted | actual reach | actual - predicted | mean p_cal_10h | actual - p_cal | test-month mean predicted | test-month actual |
|---|---|---|---|---|---|---|---|---|
| decile 0 | 128,009 | 0.1218 | 0.1086 | -0.0132 | 0.1186 | -0.0100 | 0.1260 | 0.1139 |
| decile 1 | 128,009 | 0.1779 | 0.1656 | -0.0122 | 0.1725 | -0.0069 | 0.1844 | 0.1709 |
| decile 2 | 128,009 | 0.2150 | 0.2126 | -0.0023 | 0.2123 | +0.0003 | 0.2235 | 0.2137 |
| decile 3 | 128,008 | 0.2483 | 0.2522 | +0.0039 | 0.2502 | +0.0020 | 0.2592 | 0.2565 |
| decile 4 | 128,009 | 0.2814 | 0.2965 | +0.0151 | 0.2890 | +0.0074 | 0.2949 | 0.2980 |
| decile 5 | 128,009 | 0.3162 | 0.3376 | +0.0213 | 0.3261 | +0.0114 | 0.3329 | 0.3389 |
| decile 6 | 128,008 | 0.3556 | 0.3842 | +0.0286 | 0.3666 | +0.0176 | 0.3757 | 0.3812 |
| decile 7 | 128,009 | 0.4034 | 0.4312 | +0.0278 | 0.4110 | +0.0202 | 0.4281 | 0.4317 |
| decile 8 | 128,009 | 0.4692 | 0.4928 | +0.0236 | 0.4688 | +0.0240 | 0.5005 | 0.4899 |
| decile 9 | 128,009 | 0.6127 | 0.5820 | -0.0307 | 0.5625 | +0.0194 | 0.6536 | 0.5844 |
| all vault events | 1,280,088 | 0.3202 | 0.3263 | +0.0062 | 0.3178 | +0.0086 | n/a | n/a |
| own top 1% by p_10h | 12,801 | 0.8031 | 0.6873 | -0.1158 | 0.6647 | +0.0226 | n/a | n/a |
| Rule A picks q=0.01 | 13,947 | 0.7973 | 0.6836 | -0.1137 | 0.6617 | +0.0219 | 0.8294 | 0.6770 |
| Rule A picks q=0.005 | 7,188 | 0.8392 | 0.7003 | -0.1389 | 0.6848 | +0.0156 | 0.8709 | 0.6990 |
| Rule A picks q=0.001 | 1,480 | 0.9135 | 0.7547 | -0.1587 | 0.7263 | +0.0284 | 0.9362 | 0.7383 |

### Known gaps (vault run)
- slippage excluded by the user's choice (legs are small): costs are a lower bound and results an upper bound.
- max_leverage is today's snapshot (hindsight); maker fills are assumed to fill; liquidation is checked on 1-minute closes.
- the vault was opened once (features in step 3, backtest in step 5, labels again here in step 6); no pass/fail rule; settings were frozen before any vault row was read.
- model JSON known_gaps: pre-vault model reuses fold 7's lam on 1.35x its train rows (summed loss, see s1_newton.py/hazard_logistic.py), so the relative penalty is slightly weaker; same rule as every fold's refit (1.27x, fold 7's own train+val vs train).
- model JSON known_gaps: 2a (fold 0 refit-only reproduction, round 3) FAILED its pre-set tolerance 6.557e-05 (outside it: p_2h 637, p_5h 9,765, p_10h 40,238 of 428,849 fold 0 test events) and was ACCEPTED on the user's explicit yes as solver-level agreement; max |delta p| per horizon: p_2h 0.001748, p_5h 0.002003, p_10h 0.001832. Attributed to the unsaved warm-start intercepts b0 (s1_run.py refit starts b from the selection fit) plus the lasso's non-strict convexity (unproven). Source: research/model/logs/s1/vault_pull/vault-refit_i-095394542d9f95783.log via diagnostics/vault_2a_maxdiff.py.
- inner coordinate-descent cap: [FITPREVAULT] inner CD sweep cap (200): hit at 7 of 7 outer steps (round 3's 2a log shows CD-CAPPED on every outer step; compare with this count)
- [VAULTSCORE] events with at least one unseen leg: 24,094 of 1,280,088
- p_cal pool: folds [0, 1, 2, 3, 4, 5, 6, 7], guard_inclusive=True, n_fit 3,525,909 (S1-H's recipe literally, per the planner's ruling 2026-11-12; the brief's wording said folds 1-7 and a strict guard).

## [HL-VAULT1 iso25] VAULT (opened once, 2026-11-12): isotonic maps for 2 h and 5 h on the vault, calibration at 2/5/10 h next to S1-H's test months (script s1_vault_iso_2h5h.py)

Reported, not gated. The 2 h and 5 h maps are fitted on the pooled test-fold predictions of folds 0-7 with S1-H's guard at the horizon's own length (t0 + h <= vault start), the 10 h map is the existing p_cal_10h of step 4. Test-month columns are s1h_report.json (isotonic maps fitted per fold on earlier folds, scored on that fold's out-of-fold predictions); the vault is scored by the single pre-vault refit with one map fitted on folds 0-7. Different fits, so the two sides are not the same model. Deciles are the vault's own (cut-offs from the vault's raw p); the test deciles are the test months' own.

**2 h** -- all vault events: log loss raw 0.2328, calibrated 0.2291; Brier raw 0.0623, calibrated 0.0617. S1-H pooled test months: log loss raw 0.2411, isotonic 0.2387; Brier raw 0.0651, isotonic 0.0648. Calibrated values at exactly 0 or 1 on the vault: 84, contradicted by the label: 1.

| bucket | n | mean raw p | mean calibrated p | actual reach | actual - calibrated | test mean raw | test mean calibrated | test actual |
|---|---|---|---|---|---|---|---|---|
| decile 0 | 128,009 | 0.0242 | 0.0131 | 0.0125 | -0.0007 | 0.0254 | 0.0173 | 0.0111 |
| decile 1 | 128,009 | 0.0362 | 0.0197 | 0.0171 | -0.0026 | 0.0381 | 0.0257 | 0.0184 |
| decile 2 | 128,009 | 0.0445 | 0.0258 | 0.0235 | -0.0023 | 0.0470 | 0.0335 | 0.0252 |
| decile 3 | 128,008 | 0.0523 | 0.0336 | 0.0318 | -0.0018 | 0.0555 | 0.0423 | 0.0345 |
| decile 4 | 128,009 | 0.0603 | 0.0425 | 0.0418 | -0.0008 | 0.0643 | 0.0517 | 0.0451 |
| decile 5 | 128,009 | 0.0690 | 0.0538 | 0.0557 | +0.0019 | 0.0742 | 0.0644 | 0.0590 |
| decile 6 | 128,008 | 0.0793 | 0.0692 | 0.0725 | +0.0033 | 0.0858 | 0.0819 | 0.0773 |
| decile 7 | 128,009 | 0.0926 | 0.0911 | 0.0970 | +0.0059 | 0.1009 | 0.1053 | 0.1031 |
| decile 8 | 128,009 | 0.1124 | 0.1238 | 0.1365 | +0.0127 | 0.1239 | 0.1427 | 0.1416 |
| decile 9 | 128,009 | 0.1677 | 0.2084 | 0.2207 | +0.0123 | 0.1884 | 0.2295 | 0.2342 |
| all vault events | 1,280,088 | 0.0739 | 0.0681 | 0.0709 | +0.0028 | n/a | n/a | n/a |
| own top 1% by p_2h | 12,801 | 0.2696 | 0.3261 | 0.3429 | +0.0169 | n/a | n/a | n/a |
| Rule A picks q=0.01 | 13,947 | 0.2655 | 0.3218 | 0.3387 | +0.0169 | 0.2949 | 0.3423 | 0.3467 |
| Rule A picks q=0.005 | 7,188 | 0.2975 | 0.3540 | 0.3670 | +0.0130 | 0.3328 | 0.3744 | 0.3766 |
| Rule A picks q=0.001 | 1,480 | 0.3763 | 0.4114 | 0.4230 | +0.0116 | 0.4204 | 0.4343 | 0.4409 |

**5 h** -- all vault events: log loss raw 0.4501, calibrated 0.4484; Brier raw 0.1430, calibrated 0.1425. S1-H pooled test months: log loss raw 0.4504, isotonic 0.4501; Brier raw 0.1431, isotonic 0.1431. Calibrated values at exactly 0 or 1 on the vault: 1, contradicted by the label: 0.

| bucket | n | mean raw p | mean calibrated p | actual reach | actual - calibrated | test mean raw | test mean calibrated | test actual |
|---|---|---|---|---|---|---|---|---|
| decile 0 | 128,009 | 0.0667 | 0.0496 | 0.0478 | -0.0018 | 0.0693 | 0.0604 | 0.0456 |
| decile 1 | 128,009 | 0.0987 | 0.0756 | 0.0738 | -0.0018 | 0.1028 | 0.0901 | 0.0739 |
| decile 2 | 128,009 | 0.1205 | 0.0979 | 0.0986 | +0.0007 | 0.1259 | 0.1152 | 0.0984 |
| decile 3 | 128,008 | 0.1406 | 0.1231 | 0.1239 | +0.0008 | 0.1475 | 0.1396 | 0.1265 |
| decile 4 | 128,009 | 0.1608 | 0.1485 | 0.1529 | +0.0044 | 0.1695 | 0.1655 | 0.1550 |
| decile 5 | 128,009 | 0.1827 | 0.1762 | 0.1863 | +0.0100 | 0.1936 | 0.1949 | 0.1874 |
| decile 6 | 128,008 | 0.2080 | 0.2107 | 0.2244 | +0.0137 | 0.2216 | 0.2292 | 0.2240 |
| decile 7 | 128,009 | 0.2397 | 0.2499 | 0.2679 | +0.0180 | 0.2570 | 0.2704 | 0.2687 |
| decile 8 | 128,009 | 0.2855 | 0.3050 | 0.3290 | +0.0239 | 0.3086 | 0.3278 | 0.3285 |
| decile 9 | 128,009 | 0.3998 | 0.4090 | 0.4281 | +0.0191 | 0.4362 | 0.4296 | 0.4353 |
| all vault events | 1,280,088 | 0.1903 | 0.1846 | 0.1933 | +0.0087 | n/a | n/a | n/a |
| own top 1% by p_5h | 12,801 | 0.5821 | 0.5303 | 0.5543 | +0.0240 | n/a | n/a | n/a |
| Rule A picks q=0.01 | 13,947 | 0.5756 | 0.5267 | 0.5499 | +0.0233 | 0.6156 | 0.5423 | 0.5469 |
| Rule A picks q=0.005 | 7,188 | 0.6250 | 0.5545 | 0.5769 | +0.0225 | 0.6692 | 0.5746 | 0.5743 |
| Rule A picks q=0.001 | 1,480 | 0.7303 | 0.6093 | 0.6324 | +0.0231 | 0.7739 | 0.6439 | 0.6284 |

**10 h** -- all vault events: log loss raw 0.5848, calibrated 0.5838; Brier raw 0.2000, calibrated 0.1996. S1-H pooled test months: log loss raw 0.5879, isotonic 0.5876; Brier raw 0.2011, isotonic 0.2011. Calibrated values at exactly 0 or 1 on the vault: 1, contradicted by the label: 0.

| bucket | n | mean raw p | mean calibrated p | actual reach | actual - calibrated | test mean raw | test mean calibrated | test actual |
|---|---|---|---|---|---|---|---|---|
| decile 0 | 128,009 | 0.1218 | 0.1186 | 0.1086 | -0.0100 | 0.1260 | 0.1356 | 0.1139 |
| decile 1 | 128,009 | 0.1779 | 0.1725 | 0.1656 | -0.0069 | 0.1844 | 0.1934 | 0.1709 |
| decile 2 | 128,009 | 0.2150 | 0.2123 | 0.2126 | +0.0003 | 0.2235 | 0.2345 | 0.2137 |
| decile 3 | 128,008 | 0.2483 | 0.2502 | 0.2522 | +0.0020 | 0.2592 | 0.2717 | 0.2565 |
| decile 4 | 128,009 | 0.2814 | 0.2890 | 0.2965 | +0.0074 | 0.2949 | 0.3105 | 0.2980 |
| decile 5 | 128,009 | 0.3162 | 0.3261 | 0.3376 | +0.0114 | 0.3329 | 0.3470 | 0.3389 |
| decile 6 | 128,008 | 0.3556 | 0.3666 | 0.3842 | +0.0176 | 0.3757 | 0.3888 | 0.3812 |
| decile 7 | 128,009 | 0.4034 | 0.4110 | 0.4312 | +0.0202 | 0.4281 | 0.4334 | 0.4317 |
| decile 8 | 128,009 | 0.4692 | 0.4688 | 0.4928 | +0.0240 | 0.5005 | 0.4915 | 0.4899 |
| decile 9 | 128,009 | 0.6127 | 0.5625 | 0.5820 | +0.0194 | 0.6536 | 0.5824 | 0.5844 |
| all vault events | 1,280,088 | 0.3202 | 0.3178 | 0.3263 | +0.0086 | n/a | n/a | n/a |
| own top 1% by p_10h | 12,801 | 0.8031 | 0.6647 | 0.6873 | +0.0226 | n/a | n/a | n/a |
| Rule A picks q=0.01 | 13,947 | 0.7973 | 0.6617 | 0.6836 | +0.0219 | 0.8294 | 0.6786 | 0.6770 |
| Rule A picks q=0.005 | 7,188 | 0.8392 | 0.6848 | 0.7003 | +0.0156 | 0.8709 | 0.7042 | 0.6990 |
| Rule A picks q=0.001 | 1,480 | 0.9135 | 0.7263 | 0.7547 | +0.0284 | 0.9362 | 0.7633 | 0.7383 |


## [HL-TARGET2 step C] Penalised linear refit on y_taker (L1 / elastic net, squared loss), walk-forward test folds 1-7 (DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/s2c_refit.py (run, AWS), s2c_lib.py, s2c_readout.py (readout), s2c_spot_cost.py, s2c_numbers_gen.py (this section). Rules: research/model/s2c_rules.md. Logs: research/model/logs/s2c_gate_fold0_aws.log (fold 0), research/model/logs/s2c_run_folds1-7_aws.log, research/model/diagnostics/s2c_readout.log, s2c_spot_cost.log. Vault not opened.

### Run receipts (from the logs)
```
[S2C-AWS] instance id: i-024116861fca98103, machine role: C, folds=1,2,3,4,5,6,7
[S2C-AWS] payload sha256: 0f06408b8c50cc356aabba72e9822027a9b1b3436c96eb0248c2832d72001270 (expected 0f06408b8c50cc356aabba72e9822027a9b1b3436c96eb0248c2832d72001270)
[S2C] label file /root/Pair_Trading/research/model/logs/s2/s2_labels_search.parquet sha256 4f2c825d69c0 (the search file; the vault label file is never opened); out /root/Pair_Trading/research/model/logs/s2c; seed 20261120; threads for the Gram 32 [0s]
[S2C] all requested folds done [14763s]
[S2C-AWS] ALL DONE: Sat Nov 21 23:55:56 UTC 2026
[S2C-AWS] instance id: i-007bd08c37164e3b2, machine role: C, folds=0,1,2,3,4,5,6,7   <- fold-0 gate
[S2C] fold 0: DONE (1000s); fits not converged 6 of 16, refit converged True; VmHWM 26317 MB [1038s]
[S2C-COST] i-024116861fca98103 r7i.8xlarge ap-northeast-1d; launch 2026-11-21T19:41:24Z; end 2026-11-21T23:59:09Z (end time given on the command line (the watcher's first sighting of terminated); AWS no longer returns the stop time); seconds 15465
[S2C-COST]   from 11-21 19:41:24Z price $0.8035/h for 11916 s
[S2C-COST]   from 11-21 23:00:00Z price $0.8007/h for 3549 s
[S2C-COST] total spot cost $3.45 (instance only; EBS and data transfer not included); the cap was $3.00/h x 4.30 h = $12.89
```

### Per fold (from fold{k}_done.json and fold{k}_grid.json)
| fold | labelled train / val / test | selected (l1_ratio, lam_idx) | selected fit converged | validation top-10% mean (bp) | fits not converged of 16 | CD seconds (selection) | refit converged | refit sweeps | refit KKT | refit non-zeros | fold seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 (not a scored test fold) | 1,320,026 / 321,467 / 359,625 | (1.0, 1) | True | +12.46 | 6 | 432.0 | True | 481 | 9.64e-11 | 22 | 1000.0 |
| 1 | 1,610,891 / 368,118 / 463,203 | (1.0, 6) | False | -8.71 | 6 | 583.9 | False | 20000 | 2.38e-04 | 890 | 1558.4 |
| 2 | 1,820,012 / 619,044 / 476,503 | (1.0, 5) | False | +18.55 | 6 | 531.0 | False | 20000 | 8.21e-05 | 635 | 1595.6 |
| 3 | 2,171,208 / 730,325 / 471,642 | (1.0, 7) | False | -2.98 | 7 | 623.1 | False | 20000 | 5.94e-04 | 1177 | 1965.5 |
| 4 | 2,535,475 / 835,790 / 471,982 | (1.0, 7) | False | -14.02 | 7 | 640.9 | False | 20000 | 1.25e-04 | 1216 | 2161.2 |
| 5 | 2,919,837 / 927,190 / 456,598 | (0.5, 0) | True | -3.52 | 7 | 614.1 | True | 67 | 3.30e-10 | 39 | 2280.1 |
| 6 | 3,306,349 / 1,014,070 / 411,750 | (0.5, 4) | True | -0.21 | 6 | 608.3 | True | 1253 | 2.40e-10 | 807 | 2558.3 |
| 7 | 3,686,395 / 1,037,328 / 291,315 | (1.0, 3) | False | +2.98 | 6 | 542.0 | False | 20000 | 2.66e-05 | 278 | 2602.2 |

### Readout (copied from s2c_readout.log; test folds 1-7; 3 groups, no correction)
```
########## BANNER: Selected fit hit the 20,000-sweep cap in folds 1, 2, 3, 4, 7 (not converged) ##########
########## BANNER: Refit hit the 20,000-sweep cap in folds 1, 2, 3, 4, 7 (not converged) ##########
per-fold table (from done.json / grid.json; test folds 1..7):
  fold | selected fit capped | refit capped | refit sweeps | refit KKT | validation top-10% mean (bp)
  1 | y | y | 20000 | 2.38e-04 | -8.71
  2 | y | y | 20000 | 8.21e-05 | +18.55
  3 | y | y | 20000 | 5.94e-04 | -2.98
  4 | y | y | 20000 | 1.25e-04 | -14.02
  5 | n | n | 67 | 3.30e-10 | -3.52
  6 | n | n | 1253 | 2.40e-10 | -0.21
  7 | y | y | 20000 | 2.66e-05 | +2.98
labelled test events 3,042,993 (status ok, folds 1..7); predictions 3,042,993; every labelled test event has exactly one prediction; fold = harness TEST_BLOCK_STARTS block (equal to the file's on every row)
bootstrap: 203 UTC days from 2025-12-21, 29 blocks of 7 days, B 2000, seed 20261120 (the step B resamples); group sizes per fold are ceil(k% x the fold's labelled events)
===== FIT SUMMARY per fold (selection on validation, refit on train + val) =====
fold 1: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 1.33e-04, sweeps 20000) ***
fold 2: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 1.31e-04, sweeps 20000) ***
fold 3: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 8.80e-05, sweeps 20000) ***
fold 4: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 5.67e-05, sweeps 20000) ***
fold 7: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 4.16e-08, sweeps 20000) ***
===== READOUT: top k% by prediction within each fold, pooled; y_taker (3 groups, no correction) =====
  top 1% by the step C prediction: n 30,434; mean +29.06 bp; 7-day-block 95% [-0.64, +61.71]; single-day 95% [+0.28, +57.93]; share > 0 57.3%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3); not pass
  top 5% by the step C prediction: n 152,154; mean -2.36 bp; 7-day-block 95% [-15.46, +13.53]; single-day 95% [-14.66, +9.78]; share > 0 55.4%; folds with mean > 0: 3 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +24.1, -6.8, -23.7, +8.4, -14.4, -14.0, +15.3); not pass
  top 10% by the step C prediction: n 304,303; mean -7.00 bp; 7-day-block 95% [-16.89, +4.83]; single-day 95% [-16.42, +1.78]; share > 0 55.0%; folds with mean > 0: 2 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +14.7, -13.1, -20.8, -0.2, -21.2, -8.7, +4.5); not pass
groups examined 3, passing 0 (no multiple-testing correction; one passing group is not a finding)
===== descriptive, decides nothing: pooled over the folds whose refit converged (5, 6); same groups, same resamples, no verdict =====
  top 1% by the step C prediction, converged-refit folds only: n 8,684; mean +2.53 bp; 7-day-block 95% [-65.63, +104.16]; single-day 95% [-57.22, +70.69]; share > 0 53.5%; folds with mean > 0: 1 of 2 (folds 5, 6: +46.6, -46.4); descriptive, no verdict
  top 5% by the step C prediction, converged-refit folds only: n 43,418; mean -14.22 bp; 7-day-block 95% [-50.00, +22.80]; single-day 95% [-43.20, +12.07]; share > 0 53.6%; folds with mean > 0: 0 of 2 (folds 5, 6: -14.4, -14.0); descriptive, no verdict
  top 10% by the step C prediction, converged-refit folds only: n 86,835; mean -15.28 bp; 7-day-block 95% [-41.78, +6.77]; single-day 95% [-36.14, +1.63]; share > 0 53.6%; folds with mean > 0: 0 of 2 (folds 5, 6: -21.2, -8.7); descriptive, no verdict
  ALL labelled test events, converged-refit folds only: n 868,348; mean -15.84 bp; 7-day-block 95% [-25.79, -8.05]; single-day 95% [-23.51, -8.56]; share > 0 52.6%; folds with mean > 0: 0 of 2 (folds 5, 6: -17.9, -13.5); descriptive, no verdict
===== BASELINES recomputed here from the label file (same code, same resamples) =====
  ALL labelled test events: n 3,042,993; mean -12.54 bp; 7-day-block 95% [-16.82, -7.99]; single-day 95% [-17.36, -8.14]; share > 0 53.6%; folds with mean > 0: 0 of 7 (folds 1, 2, 3, 4, 5, 6, 7: -8.1, -16.0, -12.2, -14.7, -17.9, -13.5, -1.0); not pass
  |z0_mid| 5 and above (step B's best fixed group): n 41,118; mean +34.13 bp; 7-day-block 95% [-2.93, +68.71]; single-day 95% [+0.83, +66.17]; share > 0 60.6%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +55.2, +63.9, +35.7, -4.3, +15.9, -16.5, +107.0); not pass
===== MAKER SCENARIO (fee 1.5 bp, no spread, every order fills at mid; labelled scenario, not a bound), same groups =====
  top 1% by the step C prediction (y_maker): n 30,434; mean +48.96 bp; 7-day-block 95% [+17.75, +84.24]; single-day 95% [+20.10, +78.72]; share > 0 60.6%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +62.4, +61.4, -11.2, +95.9, +80.7, -31.3, +92.2); PASS
  top 5% by the step C prediction (y_maker): n 152,154; mean +14.24 bp; 7-day-block 95% [+0.77, +30.49]; single-day 95% [+1.73, +26.59]; share > 0 59.0%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +38.7, +8.7, -9.0, +25.6, +10.7, -0.1, +29.3); PASS
  top 10% by the step C prediction (y_maker): n 304,303; mean +8.56 bp; 7-day-block 95% [-1.37, +20.26]; single-day 95% [-0.87, +17.18]; share > 0 58.9%; folds with mean > 0: 6 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +28.6, +2.2, -6.6, +15.7, +0.3, +5.0, +18.1); not pass
  ALL labelled test events (y_maker): n 3,042,993; mean +2.09 bp; 7-day-block 95% [-2.13, +6.50]; single-day 95% [-2.71, +6.42]; share > 0 57.6%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +5.3, -0.8, +2.5, +0.6, -2.6, +0.5, +13.1); not pass
```

### Top 10 weights by mean |w| (standardised scale; each fold's own refit; copied from the log)
```
  rv_idx_24h: mean w +30.5307, mean |w| 30.5307, non-zero in 6 of 7 folds
  ticker_b__code113: mean w +28.8993, mean |w| 28.8993, non-zero in 4 of 7 folds
  rv_idx_24h_seg: mean w -28.3805, mean |w| 28.4026, non-zero in 5 of 7 folds
  ret_idx_24h: mean w -22.5463, mean |w| 22.5463, non-zero in 6 of 7 folds
  rank90_idx_abs_ret_7d__isnan: mean w -20.6678, mean |w| 20.6678, non-zero in 6 of 7 folds
  net_vault_absorb_ratio_60: mean w -20.0310, mean |w| 20.0410, non-zero in 5 of 7 folds
  ticker_b__code174: mean w -18.8138, mean |w| 18.8138, non-zero in 2 of 7 folds
  d_chg1h_slip_sell_1k__isnan: mean w +17.6288, mean |w| 17.6288, non-zero in 3 of 7 folds
  ticker_a__code113: mean w +17.0300, mean |w| 17.0300, non-zero in 3 of 7 folds
  d_rv_24h_rel90__isnan: mean w -16.9877, mean |w| 16.9877, non-zero in 4 of 7 folds
```

Caveats (from the readout log): per-event equal-weighted, not a portfolio return; many events share a coin and a minute; no multiple-testing correction; the maker scenario is a labelled scenario; the vault is not opened (vault scoring is a separate later call).

## [HL-SIZE1] How big is a dislocation at entry (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Script: research/model/diagnostics/size1_dislocation.py; log: research/model/diagnostics/size1_dislocation.log (sha256 of the log: 13780c347b37); this section: size1_numbers_gen.py. Brief: docs/prompts/HL_SIZE1_DISLOCATION_SIZE.md. Vault not opened.

### Inputs, join and receipt (from the log)
```
script sha256 2df8357d8131
self-tests passed: capture ratio is a ratio of sums; prize formula hand case 30 bp; buckets partition (edges to the upper bucket); unweighted half-spreads would differ from the weighted cost
label file /Users/elvisobondo/Pair_Trading/research/model/logs/s2/s2_labels_search.parquet sha256 4f2c825d69c0
test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00; status ok (labelled) 3,042,993; other status 54,067 (not used)
[HARNESS] load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
events loaded through harness.load_search_events (events.parquet + labels.parquet usable filter, t0 < SEARCH_END): 5,378,429 search events
JOIN on event_id: 3,042,993 labelled test rows, 3,042,993 matched to a saved sigma (and beta), 0 unmatched
check: stored wa vs 1/(1+|beta|) from the joined beta, max abs diff 2.98e-08 (float32 storage); sigma min 7.333e-04 median 1.219e-02 max 3.823e-01 (log units of the spread)
RECEIPT max |y_taker - (captured - taker cost + funding)| over 3,042,993 rows = 5.388e-05 bp (mean 1.741e-07); tolerance 0.001
events with stored z0_mid <= 0, stretch gone in mid terms, prize shown by absolute value: 1,606 (0.053%); the brief's |z0_mid| turns them into positive sizes; in the buckets and ALL they enter by their absolute value
check: mean of (wxa + wxb) 0.99989; taker cost parts mean: fees 8.999 bp, half-spread in 4.423 bp, half-spread out 4.204 bp
===== PROFIT1 test-month median notional (column `notional` = margin x leverage, per trade) =====
taker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker.parquet (sha256 f775de7592ee), trades 8,078, t0 2025-12-21 .. 2026-07-11, median notional $237.22 (mean $260.33)
taker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker_open20.parquet (sha256 5e617687ffcc), trades 13,699, t0 2025-12-21 .. 2026-07-11, median notional $329.46 (mean $408.53)
maker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker.parquet (sha256 29f10a8d8d8e), trades 8,069, t0 2025-12-21 .. 2026-07-11, median notional $339.05 (mean $426.19)
maker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker_open20.parquet (sha256 05969e37cfc9), trades 13,735, t0 2025-12-21 .. 2026-07-11, median notional $678.43 (mean $1,110.62)
```

### Readout (bp of the trade's money, N = 1)
```
===== READOUT (test months, status ok, per-event equal-weighted; bp = bp of the trade's money N = 1) =====
the 5 |z0_mid| buckets hold 3,042,993 rows = all 3,042,993
--- ALL: n 3,042,993
  measure                 mean      median         p10         p90
  size (sigma)           2.538       2.431       1.599       3.576
  prize bp             171.062     139.189      62.349     314.962
  captured bp            6.081      29.486    -184.714     181.885
  taker cost bp         17.626      15.478      11.669      24.136
  maker cost bp          3.000       2.999       2.958       3.042
  funding bp (own line)      -0.992       0.022      -2.061       1.870
  capture ratio (sum captured / sum prize) 0.0355; share prize > taker cost 99.53%; share prize > maker cost 99.98%
--- |z0_mid| < 2: n 803,430
  measure                 mean      median         p10         p90
  size (sigma)           1.630       1.697       1.225       1.947
  prize bp             110.620      91.517      44.016     199.787
  captured bp            3.287      32.866    -154.515     135.925
  taker cost bp         18.080      15.439      11.674      24.817
  maker cost bp          2.999       2.999       2.963       3.035
  funding bp (own line)      -0.123       0.012      -1.494       1.695
  capture ratio (sum captured / sum prize) 0.0297; share prize > taker cost 98.42%; share prize > maker cost 99.93%
--- |z0_mid| 2 - 3: n 1,511,901
  measure                 mean      median         p10         p90
  size (sigma)           2.468       2.454       2.096       2.867
  prize bp             163.447     138.626      70.649     285.818
  captured bp            3.546      24.537    -181.193     173.665
  taker cost bp         17.051      15.279      11.606      23.230
  maker cost bp          3.000       2.999       2.958       3.042
  funding bp (own line)      -0.394       0.038      -1.788       1.891
  capture ratio (sum captured / sum prize) 0.0217; share prize > taker cost 99.93%; share prize > maker cost 100.00%
--- |z0_mid| 3 - 4: n 568,164
  measure                 mean      median         p10         p90
  size (sigma)           3.381       3.332       3.056       3.799
  prize bp             228.364     197.355     102.982     389.547
  captured bp            8.021      30.553    -221.078     225.379
  taker cost bp         17.773      15.709      11.745      24.362
  maker cost bp          3.000       2.998       2.954       3.048
  funding bp (own line)      -1.548       0.025      -2.862       1.995
  capture ratio (sum captured / sum prize) 0.0351; share prize > taker cost 99.94%; share prize > maker cost 100.00%
--- |z0_mid| 4 - 5: n 118,380
  measure                 mean      median         p10         p90
  size (sigma)           4.372       4.317       4.051       4.795
  prize bp             303.869     263.603     138.251     515.274
  captured bp           23.551      50.910    -264.223     295.100
  taker cost bp         19.654      16.611      11.982      27.262
  maker cost bp          2.999       2.996       2.946       3.054
  funding bp (own line)      -5.057      -0.040     -12.063       2.154
  capture ratio (sum captured / sum prize) 0.0775; share prize > taker cost 99.85%; share prize > maker cost 100.00%
--- |z0_mid| 5 and above: n 41,118
  measure                 mean      median         p10         p90
  size (sigma)           5.917       5.629       5.091       7.216
  prize bp             457.934     385.861     189.023     812.620
  captured bp           76.757      99.935    -341.529     465.326
  taker cost bp         22.063      18.481      12.812      31.998
  maker cost bp          2.992       2.989       2.925       3.062
  funding bp (own line)     -20.569      -0.749     -67.657       2.104
  capture ratio (sum captured / sum prize) 0.1676; share prize > taker cost 99.92%; share prize > maker cost 100.00%
--- tier: least liquid third (grouping label, not point-in-time): n 1,701,727
  measure                 mean      median         p10         p90
  size (sigma)           2.536       2.422       1.565       3.612
  prize bp             170.192     138.130      62.494     311.916
  captured bp            7.929      31.394    -180.466     181.712
  taker cost bp         20.000      17.326      13.006      27.230
  maker cost bp          2.999       2.999       2.957       3.041
  funding bp (own line)      -1.469       0.000      -2.621       1.903
  capture ratio (sum captured / sum prize) 0.0466; share prize > taker cost 99.18%; share prize > maker cost 99.97%
--- tier: middle third (grouping label, not point-in-time): n 1,005,686
  measure                 mean      median         p10         p90
  size (sigma)           2.539       2.438       1.633       3.541
  prize bp             177.356     145.232      65.028     326.290
  captured bp            3.687      28.456    -195.673     187.142
  taker cost bp         15.420      14.365      11.631      19.700
  maker cost bp          3.000       2.999       2.957       3.043
  funding bp (own line)      -0.555       0.052      -1.712       1.945
  capture ratio (sum captured / sum prize) 0.0208; share prize > taker cost 99.96%; share prize > maker cost 100.00%
--- tier: most liquid third (grouping label, not point-in-time): n 335,580
  measure                 mean      median         p10         p90
  size (sigma)           2.542       2.450       1.664       3.513
  prize bp             156.613     126.946      55.121     294.090
  captured bp            3.882      23.435    -172.941     166.118
  taker cost bp         12.201      11.873      10.185      14.550
  maker cost bp          3.000       2.999       2.960       3.042
  funding bp (own line)       0.115       0.084      -1.069       1.522
  capture ratio (sum captured / sum prize) 0.0248; share prize > taker cost 99.98%; share prize > maker cost 100.00%
```

### Dollar table
```
===== DOLLAR TABLE (means of the bp table x notional / 1e4; per trade) =====
NOTE: the notionals are from PROFIT1 q 1% trades (the top-1% picks of each run), not a size for these events; each is named by its run, none is 'the' median.
--- notional: $1,000 per trade
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                17.1062      0.6081        1.7626        0.3000
  |z0_mid| < 2                                       11.0620      0.3287        1.8080        0.2999
  |z0_mid| 2 - 3                                     16.3447      0.3546        1.7051        0.3000
  |z0_mid| 3 - 4                                     22.8364      0.8021        1.7773        0.3000
  |z0_mid| 4 - 5                                     30.3869      2.3551        1.9654        0.2999
  |z0_mid| 5 and above                               45.7934      7.6757        2.2063        0.2992
  tier: least liquid third (grouping label, not p    17.0192      0.7929        2.0000        0.2999
  tier: middle third (grouping label, not point-i    17.7356      0.3687        1.5420        0.3000
  tier: most liquid third (grouping label, not po    15.6613      0.3882        1.2201        0.3000
--- notional: PROFIT1 test median, taker open10 ($237.22)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                 4.0580      0.1443        0.4181        0.0712
  |z0_mid| < 2                                        2.6242      0.0780        0.4289        0.0712
  |z0_mid| 2 - 3                                      3.8774      0.0841        0.4045        0.0712
  |z0_mid| 3 - 4                                      5.4174      0.1903        0.4216        0.0712
  |z0_mid| 4 - 5                                      7.2085      0.5587        0.4663        0.0712
  |z0_mid| 5 and above                               10.8633      1.8209        0.5234        0.0710
  tier: least liquid third (grouping label, not p     4.0374      0.1881        0.4745        0.0712
  tier: middle third (grouping label, not point-i     4.2073      0.0875        0.3658        0.0712
  tier: most liquid third (grouping label, not po     3.7152      0.0921        0.2894        0.0712
--- notional: PROFIT1 test median, taker open20 ($329.46)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                 5.6358      0.2003        0.5807        0.0988
  |z0_mid| < 2                                        3.6445      0.1083        0.5957        0.0988
  |z0_mid| 2 - 3                                      5.3850      0.1168        0.5618        0.0988
  |z0_mid| 3 - 4                                      7.5237      0.2642        0.5855        0.0989
  |z0_mid| 4 - 5                                     10.0114      0.7759        0.6475        0.0988
  |z0_mid| 5 and above                               15.0872      2.5289        0.7269        0.0986
  tier: least liquid third (grouping label, not p     5.6072      0.2612        0.6589        0.0988
  tier: middle third (grouping label, not point-i     5.8432      0.1215        0.5080        0.0988
  tier: most liquid third (grouping label, not po     5.1598      0.1279        0.4020        0.0989
--- notional: PROFIT1 test median, maker open10 ($339.05)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                 5.7999      0.2062        0.5976        0.1017
  |z0_mid| < 2                                        3.7506      0.1115        0.6130        0.1017
  |z0_mid| 2 - 3                                      5.5417      0.1202        0.5781        0.1017
  |z0_mid| 3 - 4                                      7.7427      0.2719        0.6026        0.1017
  |z0_mid| 4 - 5                                     10.3028      0.7985        0.6664        0.1017
  |z0_mid| 5 and above                               15.5264      2.6025        0.7480        0.1015
  tier: least liquid third (grouping label, not p     5.7704      0.2688        0.6781        0.1017
  tier: middle third (grouping label, not point-i     6.0133      0.1250        0.5228        0.1017
  tier: most liquid third (grouping label, not po     5.3100      0.1316        0.4137        0.1017
--- notional: PROFIT1 test median, maker open20 ($678.43)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                11.6053      0.4125        1.1958        0.2035
  |z0_mid| < 2                                        7.5048      0.2230        1.2266        0.2035
  |z0_mid| 2 - 3                                     11.0887      0.2406        1.1568        0.2035
  |z0_mid| 3 - 4                                     15.4929      0.5441        1.2057        0.2036
  |z0_mid| 4 - 5                                     20.6154      1.5978        1.3334        0.2035
  |z0_mid| 5 and above                               31.0676      5.2074        1.4968        0.2030
  tier: least liquid third (grouping label, not p    11.5463      0.5379        1.3569        0.2035
  tier: middle third (grouping label, not point-i    12.0324      0.2501        1.0461        0.2035
  tier: most liquid third (grouping label, not po    10.6251      0.2634        0.8277        0.2036
```

### Sensitivity and caveats (from the log)
```
SENSITIVITY (ALL, rows with z0_mid > 0 only, 3,041,387 rows): mean prize 171.140 bp (all rows 171.062), capture ratio 0.0356 (all rows 0.0355)
CAVEATS: the size is measured at entry, not at its peak after entry (peak size needs the minute-by-minute prices and its own go). The prize assumes a full return to mu under the event's own beta, mu and sigma, to first order in log returns. Mid prices, no depth. Per-event equal-weighted, many events share a coin and a minute: this describes the label, not a portfolio. Descriptive only: no bootstrap, no test, no pass/fail. Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```

## [HL-SIZE1 top 1%] The HL-SIZE1 measures on the model's top 1% picks (S1 reach-mu model and the step C refit), test months, status ok (DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/size1_top1.py (uses size1_dislocation.py for the measures); log research/model/diagnostics/size1_top1.log (sha256 of the log: 4d5f6bad0a47); this section: size1_top1_numbers_gen.py. Requested by the user 2026-11-23 (both models side by side). Vault not opened.

### Receipts (from the log)
```
script sha256 171f041800f5; size1_dislocation.py sha256 2df8357d8131
self-tests passed: top-1% keeps ceil(0.01 n) with the highest value first (a floor variant would keep one fewer on n = 250)
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
labelled test events 3,042,993; S1 top 1% 30,652; step C top 1% 30,434; in both 271
RECEIPT S1 top 1%: n 30,652 (s2_target_stepb.log 30,652); mean y_taker -19.975 bp (log -19.975)
RECEIPT step C top 1%: n 30,434 (s2c_readout.log 30,434); mean y_taker 29.060 bp (log 29.060)
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
JOIN on event_id: 3,042,993 labelled test rows, all matched to a saved sigma and beta
RECEIPT max |y_taker - (captured - taker cost + funding)| over 3,042,993 rows = 5.388e-05 bp; tolerance 0.001
RECEIPT ALL mean prize 171.062 bp (size1_dislocation.log 171.062)
PROFIT1 q 1% run taker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker.parquet (sha256 f775de7592ee), median notional $237.22
PROFIT1 q 1% run taker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker_open20.parquet (sha256 5e617687ffcc), median notional $329.46
PROFIT1 q 1% run maker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker.parquet (sha256 29f10a8d8d8e), median notional $339.05
PROFIT1 q 1% run maker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker_open20.parquet (sha256 05969e37cfc9), median notional $678.43
```

### Readout (bp of the trade's money, N = 1)
```
===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted) =====
--- ALL labelled test events (reference): n 3,042,993
  measure                 mean      median         p10         p90
  size (sigma)           2.538       2.431       1.599       3.576
  prize bp             171.062     139.189      62.349     314.962
  captured bp            6.081      29.486    -184.714     181.885
  taker cost bp         17.626      15.478      11.669      24.136
  maker cost bp          3.000       2.999       2.958       3.042
  funding bp (own line)      -0.992       0.022      -2.061       1.870
  capture ratio (sum captured / sum prize) 0.0355; share prize > taker cost 99.53%; share prize > maker cost 99.98%
  y_taker mean -12.538 bp (= captured - taker cost + funding, as printed above)
  exit reason 1 (exit at mu (trigger on the mid spread)): 954,083 events (31.35%); mean prize 135.658, mean captured 143.951, mean taker cost 18.556, mean funding -0.170 bp
  exit reason 2 (timeout at minute 600): 2,088,910 events (68.65%); mean prize 187.232, mean captured -56.890, mean taker cost 17.202, mean funding -1.367 bp
  |z0_mid| mix of the group: < 2: 26.4% | 2 - 3: 49.7% | 3 - 4: 18.7% | 4 - 5: 3.9% | 5 and above: 1.4%
  tier mix of the group: least liquid third: 55.9% | middle third: 33.0% | most liquid third: 11.0%
--- S1 top 1% (p_10h, reach-mu model): n 30,652
  measure                 mean      median         p10         p90
  size (sigma)           1.937       1.847       0.938       3.014
  prize bp              57.661      47.649      21.324     103.360
  captured bp            3.673      32.736    -120.952      90.613
  taker cost bp         23.450      17.779      11.960      38.445
  maker cost bp          3.000       3.000       2.972       3.029
  funding bp (own line)      -0.198       0.000      -1.222       1.238
  capture ratio (sum captured / sum prize) 0.0637; share prize > taker cost 88.24%; share prize > maker cost 99.36%
  y_taker mean -19.975 bp (= captured - taker cost + funding, as printed above)
  exit reason 1 (exit at mu (trigger on the mid spread)): 19,661 events (64.14%); mean prize 53.119, mean captured 58.988, mean taker cost 23.551, mean funding 0.009 bp
  exit reason 2 (timeout at minute 600): 10,991 events (35.86%); mean prize 65.786, mean captured -95.276, mean taker cost 23.270, mean funding -0.569 bp
  |z0_mid| mix of the group: < 2: 57.8% | 2 - 3: 32.0% | 3 - 4: 7.9% | 4 - 5: 1.7% | 5 and above: 0.7%
  tier mix of the group: least liquid third: 70.1% | middle third: 22.8% | most liquid third: 7.1%
--- STEP C top 1% (y_taker refit): n 30,434
  measure                 mean      median         p10         p90
  size (sigma)           3.602       3.127       1.821       6.269
  prize bp             338.149     249.418      95.858     694.466
  captured bp           59.216      60.394    -239.023     381.493
  taker cost bp         22.893      17.335      11.958      30.238
  maker cost bp          2.992       2.993       2.932       3.052
  funding bp (own line)      -7.263      -0.055     -18.623       2.223
  capture ratio (sum captured / sum prize) 0.1751; share prize > taker cost 99.12%; share prize > maker cost 99.98%
  y_taker mean 29.060 bp (= captured - taker cost + funding, as printed above)
  exit reason 1 (exit at mu (trigger on the mid spread)): 8,166 events (26.83%); mean prize 278.695, mean captured 282.120, mean taker cost 28.808, mean funding -1.070 bp
  exit reason 2 (timeout at minute 600): 22,268 events (73.17%); mean prize 359.952, mean captured -22.526, mean taker cost 20.724, mean funding -9.534 bp
  |z0_mid| mix of the group: < 2: 14.7% | 2 - 3: 31.9% | 3 - 4: 21.9% | 4 - 5: 12.0% | 5 and above: 19.6%
  tier mix of the group: least liquid third: 57.5% | middle third: 31.9% | most liquid third: 10.7%
```

### Dollar table
```
===== DOLLAR TABLE (means x notional / 1e4; per trade) =====
NOTE: the PROFIT1 notionals come from q 1% trades of each run, named by run; $1,000 is the headline scale.
--- notional: $1,000 per trade
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)       17.1062      0.6081        1.7626        0.3000
  S1 top 1% (p_10h, reach-mu model)           5.7661      0.3673        2.3450        0.3000
  STEP C top 1% (y_taker refit)              33.8149      5.9216        2.2893        0.2992
--- notional: PROFIT1 q 1% taker open10 median ($237.22)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)        4.0580      0.1443        0.4181        0.0712
  S1 top 1% (p_10h, reach-mu model)           1.3679      0.0871        0.5563        0.0712
  STEP C top 1% (y_taker refit)               8.0217      1.4047        0.5431        0.0710
--- notional: PROFIT1 q 1% taker open20 median ($329.46)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)        5.6358      0.2003        0.5807        0.0988
  S1 top 1% (p_10h, reach-mu model)           1.8997      0.1210        0.7726        0.0988
  STEP C top 1% (y_taker refit)              11.1407      1.9509        0.7542        0.0986
--- notional: PROFIT1 q 1% maker open10 median ($339.05)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)        5.7999      0.2062        0.5976        0.1017
  S1 top 1% (p_10h, reach-mu model)           1.9550      0.1245        0.7951        0.1017
  STEP C top 1% (y_taker refit)              11.4650      2.0077        0.7762        0.1015
--- notional: PROFIT1 q 1% maker open20 median ($678.43)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)       11.6053      0.4125        1.1958        0.2035
  S1 top 1% (p_10h, reach-mu model)           3.9119      0.2492        1.5909        0.2035
  STEP C top 1% (y_taker refit)              22.9410      4.0174        1.5531        0.2030
```

### Caveats (from the log)
```
CAVEATS: size measured at entry, not at its peak. The prize assumes a full return to mu under the event's own beta, mu, sigma. Mid prices, no depth. Per-event equal-weighted; many events share a coin and a minute. Descriptive: no bootstrap, no test, no pass/fail. The step C top 1% is the saved refit's out-of-fold ranking (capped fits in folds 1, 2, 3, 4, 7 per the planner's banner). Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```

## [HL-MIDPICKS1] Do the top picks survive a signal built from mids? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/midpicks1.py; log research/model/diagnostics/midpicks1.log (sha256 of the log: 0a198b2039ce); this section: midpicks1_numbers_gen.py. Brief: docs/prompts/HL_MIDPICKS1_MID_SIGNAL_PICKS.md. The class file is HL-MIDTRIG1's (the same trigger rule on a 30-minute mid panel); it uses mid data at and after the trigger bar, so it describes and never filters. Vault not opened.

### Receipts (from the log)
```
script sha256 a27b209361d1; size1_dislocation.py 2df8357d8131
self-tests passed: subsets are disjoint and with outside_window cover the 5 saved classes; the bootstrap collapses on a constant, centres on 0 for zero-mean noise, gives NaN for an empty subset; stamp mapping on a toy
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT groups: ALL 3,042,993; S1 top 1% 30,652 (mean y_taker -19.975, equal to s2_target_stepb.log); step C top 1% 30,434 (mean 29.060, equal to s2c_readout.log)
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
RECEIPT measures: max |y_taker - (captured - taker cost + funding)| = 5.388e-05 bp (tolerance 0.001)
class file /Users/elvisobondo/Pair_Trading/research/model/logs/s2/midtrig1_class.parquet sha256 82aa29bc5883: rows 9,877,551; matched 3,409,744, mid_matched 3,409,744, close_only_hole 926,030, mid_only 634,237, close_only_mids_present 551,574, near 429,121, mid_near 428,092, outside_window 89,009
RECEIPT bar-to-time map: on all 5,378,429 saved events with a label row, t0 in 30-minute steps from the epoch minus bar_index is one constant (971215); the map is exact there and is used to date mid-side bars
JOIN of the labelled test events to the class file: 3,042,993 of 3,042,993 matched; unmatched 0
JOIN S1 top 1%: 30,652 of 30,652 matched; unmatched 0
JOIN step C top 1%: 30,434 of 30,434 matched; unmatched 0
bootstrap: 203 UTC days from 2025-12-21, 29 blocks of 7 days, B 2000, seed 20261120 (the step B resamples)
RECEIPT resamples: nd 203 and blocks 29 equal the s2c_readout.log bootstrap line (203 days, 29 blocks), so the resample index sets are the step B / step C ones
```

### Readout (bp of the trade's money, N = 1)
```
===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted; class = what the MID signal does with the same event) =====
--- ALL labelled test events (reference): n 3,042,993
  class mix: matched (same bar) 2,229,405 (73.26%); near (+-1 bar) 293,118 (9.63%); close-only, mids present 382,263 (12.56%); close-only, mid hole 130,393 (4.29%); outside the comparison window 7,814 (0.26%)
  class                                    n    mean y     prize  captured  taker cost  exit at mu
  matched (same bar)               2,229,405    -11.54    179.20      6.45       16.84       30.3%
  near (+-1 bar)                     293,118    -32.23    142.69    -12.15       19.35       29.5%
  close-only, mids present           382,263     -7.11    140.11     14.63       21.28       38.3%
  close-only, mid hole               130,393     -3.80    188.35     13.41       16.74       32.2%
  outside the comparison window        7,814     29.53    140.34     44.17       14.75       45.1%
  MID SIGNAL KEEPS IT (matched + near): n 2,522,523; mean y_taker -13.94 bp; 7-day-block 95% [-18.37, -9.03]; day-block 95% [-19.23, -9.16]; folds with mean > 0: 0 of 7 (folds 1..7: -8.9, -17.4, -13.3, -15.3, -18.7, -17.4, -2.6); descriptive, no verdict
  CLOSE-ONLY (mid signal does not fire: mids present + mid hole): n 512,656; mean y_taker -6.27 bp; 7-day-block 95% [-9.54, -3.24]; day-block 95% [-10.28, -2.61]; folds with mean > 0: 1 of 7 (folds 1..7: -1.8, -8.1, -6.0, -10.7, -12.7, -5.7, +1.2); descriptive, no verdict
  events in neither subset (outside the comparison window): 7,814
--- S1 top 1% (p_10h, reach-mu model): n 30,652
  class mix: matched (same bar) 18,025 (58.81%); near (+-1 bar) 4,441 (14.49%); close-only, mids present 6,736 (21.98%); close-only, mid hole 1,395 (4.55%); outside the comparison window 55 (0.18%)
  class                                    n    mean y     prize  captured  taker cost  exit at mu
  matched (same bar)                  18,025    -16.70     65.76      3.35       19.93       61.5%
  near (+-1 bar)                       4,441    -35.12     51.59     -8.30       26.43       57.8%
  close-only, mids present             6,736    -21.58     39.83     10.76       32.06       75.3%
  close-only, mid hole                 1,395     -5.18     58.34     13.10       18.24       64.5%
  outside the comparison window           55    -47.05     61.56    -31.38       15.60       56.4%
  MID SIGNAL KEEPS IT (matched + near): n 22,466; mean y_taker -20.34 bp; 7-day-block 95% [-25.21, -15.52]; day-block 95% [-24.97, -16.14]; folds with mean > 0: 0 of 7 (folds 1..7: -17.2, -19.3, -28.1, -15.3, -28.4, -21.8, -9.5); descriptive, no verdict
  CLOSE-ONLY (mid signal does not fire: mids present + mid hole): n 8,131; mean y_taker -18.77 bp; 7-day-block 95% [-24.27, -13.26]; day-block 95% [-23.25, -14.44]; folds with mean > 0: 0 of 7 (folds 1..7: -9.8, -23.0, -18.5, -22.6, -39.5, -8.9, -5.4); descriptive, no verdict
  events in neither subset (outside the comparison window): 55
--- STEP C top 1% (y_taker refit): n 30,434
  class mix: matched (same bar) 24,101 (79.19%); near (+-1 bar) 1,769 (5.81%); close-only, mids present 2,564 (8.42%); close-only, mid hole 1,856 (6.10%); outside the comparison window 144 (0.47%)
  class                                    n    mean y     prize  captured  taker cost  exit at mu
  matched (same bar)                  24,101     43.65    357.72     71.89       21.41       26.2%
  near (+-1 bar)                       1,769    -19.56    234.86     13.53       29.69       27.4%
  close-only, mids present             2,564      3.01    215.86     41.47       37.09       35.8%
  close-only, mid hole                 1,856    -95.22    353.14    -53.25       16.78       20.0%
  outside the comparison window          144    250.07    315.42    264.12       13.91       50.0%
  MID SIGNAL KEEPS IT (matched + near): n 25,870; mean y_taker +39.33 bp; 7-day-block 95% [+12.00, +71.70]; day-block 95% [+10.98, +69.16]; folds with mean > 0: 5 of 7 (folds 1..7: +48.7, +45.5, -27.9, +79.3, +57.3, -6.0, +69.2); descriptive, no verdict
  CLOSE-ONLY (mid signal does not fire: mids present + mid hole): n 4,420; mean y_taker -38.24 bp; 7-day-block 95% [-81.20, +32.95]; day-block 95% [-90.60, +23.18]; folds with mean > 0: 4 of 7 (folds 1..7: +8.3, +41.7, -29.6, +18.7, -49.0, -95.4, +45.5); descriptive, no verdict
  events in neither subset (outside the comparison window): 144
```

### Mid-only events and caveats (from the log)
```
===== MID-ONLY events (the mid signal fires, the close signal does not), test months, by month of t0; NOT scored: they have no label and no model score (features are built from closes) =====
mid-only events in the test months 347,542 (all mid-only rows 634,237); labelled (status ok) saved test events 3,042,993. NOT like for like: the mid-only count is every mid-bar event, the saved count is labelled events only
  2025-12: mid-only 17,059; labelled (status ok) saved test events that month 170,090
  2026-01: mid-only 51,555; labelled (status ok) saved test events that month 479,142
  2026-02: mid-only 60,690; labelled (status ok) saved test events that month 446,014
  2026-03: mid-only 67,402; labelled (status ok) saved test events that month 494,981
  2026-04: mid-only 56,908; labelled (status ok) saved test events that month 471,539
  2026-05: mid-only 48,215; labelled (status ok) saved test events that month 442,578
  2026-06: mid-only 37,173; labelled (status ok) saved test events that month 408,681
  2026-07: mid-only 8,540; labelled (status ok) saved test events that month 129,968
CAVEATS: the class uses mid data at and after the trigger bar, which is future information: it describes, it is never a filter, a feature or a trading rule. The step C picks come from the capped refit folds (1, 2, 3, 4, 7). Per-event equal-weighted; no multiple-testing correction; nothing passes or fails. Prize and cost as size1_dislocation.py (mids, no depth). Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```

## [HL-FUND1] Does funding at entry predict funding paid, and does skipping adverse funding help? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/fund1_filter.py; log research/model/diagnostics/fund1_filter.log (sha256 of the log: ca12f929cd5f); this section: fund1_numbers_gen.py. Brief: docs/prompts/HL_FUND1_FUNDING_FILTER.md. The entry estimate uses only fundingHistory prints whose RAW stamp is at or before t0. Vault not opened.

### Receipts and entry estimate (from the log)
```
script sha256 ca5d1eb3eaaa; size1_dislocation.py 2df8357d8131
self-tests passed (raw-stamp rule): at t0 on the hour a print stamped 0.04 s later is unusable and the previous hour's print is used (a floored-hour variant would take it); a print stamped 888 s after the hour is usable at hour:30 and unusable at the hour; a print after t0 is never used; the 2 h limit holds on raw stamps (7200 s usable, 7200.04 s not); sign: a long leg pays a positive rate, a short leg receives it; the filter is strict (< threshold)
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT groups: ALL labelled test events 3,042,993; step C top 1% 30,434 with mean y_taker 29.060 (equal to s2c_readout.log)
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
fundinghist: 192 of 192 coins of the test events have a file; without a file: []; hour axis 4,889 hours from epoch hour 490626
raw print stamps in the files used (hour axis range): 927,014 prints; offset after their hour slot: 0 prints above 60 s (0.000%), maximum 0.3 s; none is stamped before its slot (true by construction: the slot is the floor of the stamp). A coin with no file: the label pays 0 funding for that leg; here the estimate is missing.
RECEIPT funding: scalar recompute from the raw fundinghist files on 10,000 seeded events; max |recomputed - stored funding_bp| = 3.351e-12 bp (tolerance 1e-3)
t0 on the hour: 1,431,539 of 3,042,993 events (47.0%); of these 1,411,722 used the previous hour's print for at least one leg (the current hour's print is stamped after t0); t0 at :30 events whose estimate used the current-hour print on both legs: 1,611,454 of 1,611,454
entry estimate: events 3,042,993; estimate available 3,042,993 (100.00%); missing: coin with no file 0, no print within 2 h 0
  ALL: n 3,042,993; estimate available 3,042,993; missing no file 0; missing no print 0
  step C top 1%: n 30,434; estimate available 30,434; missing no file 0; missing no print 0
f_hat_bp_per_h over events with an estimate: mean -0.0335, median -0.0001, p1 -1.826, p99 1.184 bp/h; realised funding_bp mean -0.992; hours held mean 8.23
RECEIPT resamples: 203 days and 29 blocks equal the s2c_readout.log bootstrap line; B 2000, seed 20261120
```

### Prediction (bp of the trade's money)
```
===== PREDICTION: does the entry estimate predict the funding paid? (bp of the trade's money) =====
--- ALL labelled test events (reference): events with an estimate 3,042,993
  f_hat_bp_per_h vs realised funding_bp: Pearson +0.4136, Spearman +0.6729; vs realised funding_bp per hour held (events with >= 1 hour, n 2,991,652; 51,341 events paid 0 hours and are left out): Pearson +0.4648, Spearman +0.6943
   decile         n  mean f_hat bp/h  mean realised funding bp  mean y_taker bp
        1   304,300          -0.9567                    -9.491          -15.546
        2   304,299          -0.1689                    -1.909          -17.150
        3   304,299          -0.0849                    -1.254          -13.256
        4   304,300          -0.0364                    -0.671          -12.036
        5   304,299          -0.0106                    -0.405          -12.963
        6   304,299           0.0105                    -0.303          -13.099
        7   304,300           0.0358                    -0.140          -10.681
        8   304,299           0.0798                     0.162          -11.026
        9   304,299           0.1519                     0.605           -9.682
       10   304,299           0.6443                     3.483           -9.940
--- STEP C top 1% (y_taker refit): events with an estimate 30,434
  f_hat_bp_per_h vs realised funding_bp: Pearson +0.1766, Spearman +0.5799; vs realised funding_bp per hour held (events with >= 1 hour, n 29,630; 804 events paid 0 hours and are left out): Pearson +0.1988, Spearman +0.5962
   decile         n  mean f_hat bp/h  mean realised funding bp  mean y_taker bp
        1     3,044          -1.6362                   -21.412           -1.161
        2     3,043          -0.2299                    -8.830           52.666
        3     3,044          -0.1003                   -14.614           -3.978
        4     3,043          -0.0434                    -9.584           34.796
        5     3,043          -0.0134                    -3.884           34.279
        6     3,044           0.0092                    -4.115           26.470
        7     3,043           0.0371                    -4.650           39.883
        8     3,044           0.0853                    -3.173           25.980
        9     3,043           0.1688                    -2.955           45.262
       10     3,043           1.0194                     0.592           36.422
  decile 1 = most adverse estimate (lowest f_hat); ties broken by a seeded random key
```

### Filter (skip if f_hat_10h < threshold)
```
===== FILTER: skip an event if f_hat_10h < threshold (HEADLINE -10 bp; sensitivity 0, -5, -20); 4 thresholds x 2 groups = 8 cells examined; no correction =====
--- ALL labelled test events (reference)
  unfiltered group: n 3,042,993; mean y_taker -12.54 bp; 7-day-block 95% [-16.82, -7.99]; day-block 95% [-17.36, -8.14]; folds with mean > 0: 0 of 7 (folds 1..7: -8.1, -16.0, -12.2, -14.7, -17.9, -13.5, -1.0)
  unfiltered, events with an estimate only: n 3,042,993; mean y_taker -12.54 bp; 7-day-block 95% [-16.82, -7.99]; day-block 95% [-17.36, -8.14]; folds with mean > 0: 0 of 7 (folds 1..7: -8.1, -16.0, -12.2, -14.7, -17.9, -13.5, -1.0)
  threshold -10 bp (HEADLINE): kept 2,980,900 = 98.0% of the group; skipped 62,093; no estimate (in neither) 0
    kept: n 2,980,900; mean y_taker -12.37 bp; 7-day-block 95% [-16.79, -7.71]; day-block 95% [-17.21, -8.10]; folds with mean > 0: 0 of 7 (folds 1..7: -7.9, -13.5, -12.4, -15.2, -18.6, -13.5, -1.6)
    skipped: n 62,093; mean y_taker -20.36 bp; mean realised funding -26.03 bp; mean f_hat_10h -28.72 bp
    change of the kept mean: +0.16 bp against the unfiltered group (-12.54), +0.16 bp against the group's events with an estimate (-12.54); kept mean realised funding -0.47 bp
  threshold 0 bp: kept 1,520,555 = 50.0% of the group; skipped 1,522,438; no estimate (in neither) 0
    kept: n 1,520,555; mean y_taker -10.88 bp; 7-day-block 95% [-16.06, -5.34]; day-block 95% [-16.37, -5.74]; folds with mean > 0: 0 of 7 (folds 1..7: -6.5, -9.7, -12.9, -14.4, -18.6, -6.9, -3.8)
    skipped: n 1,522,438; mean y_taker -14.19 bp; mean realised funding -2.74 bp; mean f_hat_10h -2.51 bp
    change of the kept mean: +1.65 bp against the unfiltered group (-12.54), +1.65 bp against the group's events with an estimate (-12.54); kept mean realised funding +0.76 bp
  threshold -5 bp: kept 2,899,582 = 95.3% of the group; skipped 143,411; no estimate (in neither) 0
    kept: n 2,899,582; mean y_taker -12.31 bp; 7-day-block 95% [-16.72, -7.76]; day-block 95% [-17.10, -8.03]; folds with mean > 0: 0 of 7 (folds 1..7: -7.7, -12.9, -12.3, -15.6, -18.8, -13.2, -2.0)
    skipped: n 143,411; mean y_taker -17.20 bp; mean realised funding -15.77 bp; mean f_hat_10h -16.33 bp
    change of the kept mean: +0.23 bp against the unfiltered group (-12.54), +0.23 bp against the group's events with an estimate (-12.54); kept mean realised funding -0.26 bp
  threshold -20 bp: kept 3,015,589 = 99.1% of the group; skipped 27,404; no estimate (in neither) 0
    kept: n 3,015,589; mean y_taker -12.36 bp; 7-day-block 95% [-16.70, -7.74]; day-block 95% [-17.19, -8.02]; folds with mean > 0: 0 of 7 (folds 1..7: -8.1, -14.3, -12.2, -14.8, -18.2, -13.6, -1.4)
    skipped: n 27,404; mean y_taker -32.56 bp; mean realised funding -38.32 bp; mean f_hat_10h -47.65 bp
    change of the kept mean: +0.18 bp against the unfiltered group (-12.54), +0.18 bp against the group's events with an estimate (-12.54); kept mean realised funding -0.65 bp
--- STEP C top 1% (y_taker refit)
  unfiltered group: n 30,434; mean y_taker +29.06 bp; 7-day-block 95% [-0.64, +61.71]; day-block 95% [+0.28, +57.93]; folds with mean > 0: 5 of 7 (folds 1..7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3)
  unfiltered, events with an estimate only: n 30,434; mean y_taker +29.06 bp; 7-day-block 95% [-0.64, +61.71]; day-block 95% [+0.28, +57.93]; folds with mean > 0: 5 of 7 (folds 1..7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3)
  threshold -10 bp (HEADLINE): kept 29,193 = 95.9% of the group; skipped 1,241; no estimate (in neither) 0
    kept: n 29,193; mean y_taker +30.09 bp; 7-day-block 95% [-0.32, +64.23]; day-block 95% [-0.05, +60.09]; folds with mean > 0: 5 of 7 (folds 1..7: +54.4, +48.0, -28.1, +78.1, +47.6, -60.7, +77.2)
    skipped: n 1,241; mean y_taker +4.88 bp; mean realised funding -27.85 bp; mean f_hat_10h -31.86 bp
    change of the kept mean: +1.03 bp against the unfiltered group (+29.06), +1.03 bp against the group's events with an estimate (+29.06); kept mean realised funding -6.39 bp
  threshold 0 bp: kept 14,970 = 49.2% of the group; skipped 15,464; no estimate (in neither) 0
    kept: n 14,970; mean y_taker +34.80 bp; 7-day-block 95% [+3.53, +68.54]; day-block 95% [+3.05, +66.47]; folds with mean > 0: 5 of 7 (folds 1..7: +42.6, +78.4, -12.6, +76.1, +46.8, -67.2, +71.7)
    skipped: n 15,464; mean y_taker +23.50 bp; mean realised funding -11.52 bp; mean f_hat_10h -3.98 bp
    change of the kept mean: +5.74 bp against the unfiltered group (+29.06), +5.74 bp against the group's events with an estimate (+29.06); kept mean realised funding -2.87 bp
  threshold -5 bp: kept 28,204 = 92.7% of the group; skipped 2,230; no estimate (in neither) 0
    kept: n 28,204; mean y_taker +31.36 bp; 7-day-block 95% [-0.40, +65.53]; day-block 95% [+0.71, +61.42]; folds with mean > 0: 5 of 7 (folds 1..7: +53.8, +52.6, -26.7, +78.6, +55.2, -67.8, +77.4)
    skipped: n 2,230; mean y_taker -0.09 bp; mean realised funding -24.53 bp; mean f_hat_10h -20.80 bp
    change of the kept mean: +2.30 bp against the unfiltered group (+29.06), +2.30 bp against the group's events with an estimate (+29.06); kept mean realised funding -5.90 bp
  threshold -20 bp: kept 29,681 = 97.5% of the group; skipped 753; no estimate (in neither) 0
    kept: n 29,681; mean y_taker +29.05 bp; 7-day-block 95% [-1.13, +63.17]; day-block 95% [-0.74, +58.95]; folds with mean > 0: 5 of 7 (folds 1..7: +48.2, +48.0, -28.8, +75.6, +47.8, -57.6, +75.4)
    skipped: n 753; mean y_taker +29.27 bp; mean realised funding -28.27 bp; mean f_hat_10h -43.15 bp
    change of the kept mean: -0.01 bp against the unfiltered group (+29.06), -0.01 bp against the group's events with an estimate (+29.06); kept mean realised funding -6.73 bp
```

### Caveats (from the log)
```
CAVEATS: the step C picks come from the capped refit folds (1, 2, 3, 4, 7). Per-event equal-weighted. Hours held are known only after the trade, so the per-hour comparison is descriptive. The entry estimate uses only prints whose RAW stamp is at or before t0 (on the hour the current hour's print is stamped after t0 and is not used). 8 cells examined, no correction, nothing passes or fails; one good threshold is not a finding; anything kept forward is scored on the vault only at the end of the plan. Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```

## [HL-MAKER1] Do limit orders on the step C top picks fill, at what net, and are filled trades worse than missed ones? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/maker1_lib.py, maker1_tests.py (log maker1_tests.log), maker1_run.py; log research/model/diagnostics/maker1_run.log (sha256 of the log: 7ab78228f867); this section: maker1_numbers_gen.py. Brief: docs/prompts/HL_MAKER1_LIMIT_ORDERS.md (rulings 1-10, A-K). Units: bp of the trade's money (N = 1, both legs together). Vault not opened.

### Headline outcome (printed from the log)
HEADLINE cells passing: 0 of 3. The headline is STRICT, W = 5, bars counted from t0+1 / k_x+1 (ruling D). The t0 line (bars counted from t0 / k_x) is a labelled SENSITIVITY line, shown beside the headline, not the answer. Mean net per ATTEMPTED trade, bp of the trade's money, N = 1; missed trades count 0.

| group | headline mean net bp [7-day 95%] (folds > 0 of 7) | sensitivity t0 line mean net bp [7-day 95%] (folds > 0 of 7) | baseline taker y_taker, same retained set [7-day 95%] | headline readout |
|---|---|---|---|---|
| step C top 1% | +17.78 [-4.97, +43.60] (5) | +37.32 [+11.46, +64.28] (6) | +35.83 [+5.48, +67.51] | interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass |
| step C top 5% | -6.34 [-16.29, +5.81] (3) | +4.07 [-5.75, +16.65] (4) | +0.78 [-10.95, +15.47] | interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: False -> not pass |
| \|z0_mid\| >= 5 | +9.03 [-17.37, +33.77] (5) | +35.79 [+8.40, +62.64] (5) | +44.91 [+10.46, +78.03] | interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass |

Label note: the run script cites brief sha 62341f06e313 for ruling L; the brief file is now sha 176aa34a2f28 (file modified 22:51 local time; the run log was last written 22:57). The planner agreed no rerun is needed. Retained-set shortfalls (ruling L, user's yes) are in the retained-set block below.

### Receipts, data read and book resolution (from the log)
```
script sha256 89d43f8fbb7a; maker1_lib.py 855c95bd69a8; size1_dislocation.py 2df8357d8131
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT groups (equal to s2c_readout.log and size1_dislocation.log): step C top 1% n 30,434 (mean y_taker +29.060); top 5% n 152,154 (-2.356); |z0_mid| >= 5 n 41,118 (+34.125); overlaps: top1 and top5 30,434, top5 and z>=5 11,942, top1 and z>=5 5,952
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
union of the three groups: 181,330 events
coins 192; axis epoch minutes 29437948 .. 29730828 = 2025-12-21 00:28:00+00:00 .. 2026-07-12 09:48:00+00:00 (292,881 minutes); no stamp from 2026-07-13 on is read
G8 slim: 202 day files read (53,346,741 rows used), last day file read 20260711; days on the axis with no slim file: ['20260708', '20260712']; good rows 51,795,195 of 53,346,741
1-minute bars: coins without a bar file []; last bar stamp read 2026-07-12 09:48:00+00:00 (no bar from 2026-07-13 on); tick (K6 estimate) present for 1480 of 1536 coin-months; bars with a high and low on the axis 53,899,163
funding: coins without a fundinghist file [] (pay 0); hour axis 4,884 hours
===== BOOK RESOLUTION: counts by stamp type, over legs of the union set (stamp / earlier (-1) / later (+1) / none) =====
  place t0 (stamp / -1)      stamp   351,456  earlier    4,370  later        0  none   6,834  (later not allowed at a placement stamp)
  place k_x (stamp / -1)     stamp   350,686  earlier    3,579  later        0  none   8,395  (later not allowed at a placement stamp)
  cross k_x (+-1)            stamp   350,686  earlier    3,579  later    3,024  none   5,371
  cross k_x+1 (+-1)          stamp   350,395  earlier    4,052  later      992  none   7,221
  cross k_x+2 (+-1)          stamp   347,308  earlier    4,466  later    1,179  none   9,707
  cross k_x+5 (+-1)          stamp   346,331  earlier    1,861  later    3,665  none  10,803
  cross k_x+6 (+-1)          stamp   348,043  earlier    2,077  later    4,624  none   7,916
  cross k_x+15 (+-1)         stamp   354,427  earlier    1,224  later    1,723  none   5,286
  cross k_x+16 (+-1)         stamp   355,484  earlier      873  later    1,079  none   5,224
```

### Retained set (events whose every needed stamp resolves)
```
===== RETAINED SET (no_cross_mid excluded; ONE set for all cells and groups) =====
  step C top 1%: group 30,434; retained 27,383 (89.98%); excluded 3,051
      SELECTION (ruling L): baseline taker y_taker, retained n 27,383 mean +35.83 bp; EXCLUDED n 3,051 mean -31.68 bp; group 30,434 mean +29.06 bp. The fill result is read only against the retained baseline.
      first failing stamp place t0 (stamp / -1): 618 events (day file absent 0; minute absent 618; crossed / no mid / bad spread 0)
      first failing stamp place k_x (stamp / -1): 483 events (day file absent 0; minute absent 483; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+1 (+-1): 196 events (day file absent 0; minute absent 196; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+2 (+-1): 504 events (day file absent 0; minute absent 504; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+5 (+-1): 755 events (day file absent 0; minute absent 755; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+6 (+-1): 126 events (day file absent 0; minute absent 126; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+15 (+-1): 324 events (day file absent 0; minute absent 324; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+16 (+-1): 45 events (day file absent 0; minute absent 45; crossed / no mid / bad spread 0)
      SHORTFALL: retained 89.98% is below the 90% rule; CLEARED for this run by planner ruling L (brief sha 62341f06e313), no change to the stamps or the rule; the shortfall is part of the readout.
  step C top 5%: group 152,154; retained 137,350 (90.27%); excluded 14,804
      SELECTION (ruling L): baseline taker y_taker, retained n 137,350 mean +0.78 bp; EXCLUDED n 14,804 mean -31.45 bp; group 152,154 mean -2.36 bp. The fill result is read only against the retained baseline.
      first failing stamp place t0 (stamp / -1): 3,231 events (day file absent 0; minute absent 3,231; crossed / no mid / bad spread 0)
      first failing stamp place k_x (stamp / -1): 2,655 events (day file absent 0; minute absent 2,655; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+1 (+-1): 1,002 events (day file absent 0; minute absent 1,002; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+2 (+-1): 1,620 events (day file absent 0; minute absent 1,620; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+5 (+-1): 3,564 events (day file absent 3; minute absent 3,561; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+6 (+-1): 769 events (day file absent 0; minute absent 769; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+15 (+-1): 1,657 events (day file absent 2; minute absent 1,655; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+16 (+-1): 306 events (day file absent 0; minute absent 306; crossed / no mid / bad spread 0)
  |z0_mid| >= 5: group 41,118; retained 36,911 (89.77%); excluded 4,207
      SELECTION (ruling L): baseline taker y_taker, retained n 36,911 mean +44.91 bp; EXCLUDED n 4,207 mean -60.47 bp; group 41,118 mean +34.13 bp. The fill result is read only against the retained baseline.
      first failing stamp place t0 (stamp / -1): 611 events (day file absent 0; minute absent 611; crossed / no mid / bad spread 0)
      first failing stamp place k_x (stamp / -1): 1,171 events (day file absent 0; minute absent 1,171; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+1 (+-1): 511 events (day file absent 0; minute absent 511; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+2 (+-1): 419 events (day file absent 0; minute absent 419; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+5 (+-1): 929 events (day file absent 0; minute absent 929; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+6 (+-1): 91 events (day file absent 0; minute absent 91; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+15 (+-1): 316 events (day file absent 0; minute absent 316; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+16 (+-1): 159 events (day file absent 0; minute absent 159; crossed / no mid / bad spread 0)
      SHORTFALL: retained 89.77% is below the 90% rule; CLEARED for this run by planner ruling L (brief sha 62341f06e313), no change to the stamps or the rule; the shortfall is part of the readout.
legs with no tick (strict = lenient): entry 0 of 327,386, exit 0 of 327,386; legs with a bar missing in the first entry bars t0+1..t0+5: 0 of 327,386
RECEIPT half-spread entry t0: legs compared 322,486 (label clean, my row = the stamp row); max |diff| 0.00000 bp; share within 1e-3 bp 100.000%; label-clean legs where my row is NOT the stamp row (my good-row test stricter than the label's): 0
RECEIPT half-spread exit k_x: legs compared 322,486 (label clean, my row = the stamp row); max |diff| 0.00000 bp; share within 1e-3 bp 100.000%; label-clean legs where my row is NOT the stamp row (my good-row test stricter than the label's): 0
```

### Receipts, readout per group and cell
```
RECEIPT funding: lib funding (fill t0, exit k_x) vs the label's funding_bp on 163,693 retained events: within 1e-3 bp 163,693 (100.000%); max |diff| 0.0000 bp; differing events 0, of which flagged by the label (funding_missing / funding_hours_missing != 0) 0 and NOT flagged 0; label-flagged events in the retained set 0; coins with no fundinghist file []
exit reasons in the retained set, step C top 1%: reason mu 7,533; timeout 19,850
exit reasons in the retained set, step C top 5%: reason mu 38,617; timeout 98,733
exit reasons in the retained set, |z0_mid| >= 5: reason mu 7,043; timeout 29,868
legs with no bar in the first exit bars k_x+1..k_x+5: 0 of 327,386; in k_x+1..k_x+15: 0
legs with no bar in the first entry bars t0+1..t0+15: 0 of 327,386
RECEIPT resamples: 203 days and 29 blocks equal the s2c_readout.log bootstrap line; B 2000, seed 20261120
===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted; attempted = retained events; missed trades count 0) =====
############ step C top 1%: attempted (retained) 27,383 of 30,434
  SAME retained set: baseline taker y_taker mean +35.83 bp [7-day +5.48, +67.51]; label maker scenario (fee 1.5, no spread, every order fills at the mid) +56.05 bp [+24.20, +91.23]
  --- rule LENIENT, W = 1
    fill rates: entry legs filled 49.1%; trades both 21.1% / one 56.1% / none 22.8%; exit legs (reason mu, both entry legs filled; n 2,730): maker-filled 46.0%, crossed 54.0%
    mean net per ATTEMPTED trade +18.34 bp [7-day-block 95% -5.93, +45.40] (day-block -2.50, +40.90); folds with mean > 0: 6 of 7 (folds 1..7: +41.6, +2.6, +2.0, +58.3, +23.8, -46.3, +50.7); per FILLED trade (>= 1 leg) +23.76; per both-filled trade +42.13; median / p10 / p90 +0.00 / -186.31 / +251.43
    cost parts per attempted trade (bp): gross +25.63; maker/taker fee in 0.73; fee out 2.11; funding -4.45; half-spread paid at taker exits (inside gross) 2.53
  --- rule LENIENT, W = 5
    fill rates: entry legs filled 68.2%; trades both 45.2% / one 46.1% / none 8.7%; exit legs (reason mu, both entry legs filled; n 6,212): maker-filled 65.5%, crossed 34.5%
    mean net per ATTEMPTED trade +18.55 bp [7-day-block 95% -4.20, +44.87] (day-block -3.86, +42.13); folds with mean > 0: 5 of 7 (folds 1..7: +46.9, -5.5, +4.7, +48.7, +27.8, -37.5, +50.3); per FILLED trade (>= 1 leg) +20.32; per both-filled trade +35.17; median / p10 / p90 +0.00 / -227.64 / +283.49
    cost parts per attempted trade (bp): gross +28.29; maker/taker fee in 1.02; fee out 2.81; funding -5.91; half-spread paid at taker exits (inside gross) 3.11
  --- rule LENIENT, W = 15
    fill rates: entry legs filled 78.9%; trades both 62.0% / one 34.0% / none 4.1%; exit legs (reason mu, both entry legs filled; n 8,694): maker-filled 78.1%, crossed 21.9%
    mean net per ATTEMPTED trade +21.30 bp [7-day-block 95% -6.24, +51.20] (day-block -5.28, +47.93); folds with mean > 0: 5 of 7 (folds 1..7: +48.1, +13.1, -12.7, +43.5, +46.7, -43.3, +60.3); per FILLED trade (>= 1 leg) +22.21; per both-filled trade +32.10; median / p10 / p90 +12.75 / -247.07 / +312.10
    cost parts per attempted trade (bp): gross +31.82; maker/taker fee in 1.18; fee out 3.16; funding -6.18; half-spread paid at taker exits (inside gross) 3.39
  --- rule STRICT, W = 1
    fill rates: entry legs filled 45.8%; trades both 18.2% / one 55.1% / none 26.7%; exit legs (reason mu, both entry legs filled; n 2,344): maker-filled 44.4%, crossed 55.6%
    mean net per ATTEMPTED trade +18.38 bp [7-day-block 95% -5.66, +45.22] (day-block -3.02, +40.69); folds with mean > 0: 6 of 7 (folds 1..7: +41.0, +4.8, +2.0, +58.2, +25.1, -45.9, +45.4); per FILLED trade (>= 1 leg) +25.05; per both-filled trade +43.55; median / p10 / p90 +0.00 / -178.11 / +247.01
    cost parts per attempted trade (bp): gross +25.45; maker/taker fee in 0.68; fee out 1.97; funding -4.43; half-spread paid at taker exits (inside gross) 2.24
  --- rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 65.4%; trades both 41.5% / one 47.8% / none 10.7%; exit legs (reason mu, both entry legs filled; n 5,648): maker-filled 64.0%, crossed 36.0%
    mean net per ATTEMPTED trade +17.78 bp [7-day-block 95% -4.97, +43.60] (day-block -4.30, +41.02); folds with mean > 0: 5 of 7 (folds 1..7: +44.6, -3.7, +1.6, +47.4, +29.6, -36.4, +45.5); per FILLED trade (>= 1 leg) +19.91; per both-filled trade +34.38; median / p10 / p90 +0.00 / -224.29 / +280.94
    cost parts per attempted trade (bp): gross +27.30; maker/taker fee in 0.97; fee out 2.71; funding -5.85; half-spread paid at taker exits (inside gross) 2.83
    HEADLINE READOUT: interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass
    net by entry status (headline cell):
      both legs filled: n 11,364 (41.5%); mean net +34.38 bp; mean gross +48.95; fee in 1.50; fee out 4.01; funding -9.06
      one leg filled: n 13,086 (47.8%); mean net +7.34 bp; mean gross +14.63; fee in 0.73; fee out 2.19; funding -4.37
      none filled (missed): n 2,933 (10.7%); mean net +0.00 bp; mean gross +0.00; fee in 0.00; fee out 0.00; funding +0.00
    ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):
      both legs filled: n 11,364; y_taker +20.05 [-19.56, +60.92]; reach-mu share 24.9% [21.9, 28.2]; label gross at mid +49.19 [+12.73, +88.26]
      one leg filled: n 13,086; y_taker +38.05 [+12.66, +69.31]; reach-mu share 27.6% [24.6, 30.8]; label gross at mid +67.07 [+39.26, +102.29]
      none filled (missed): n 2,933; y_taker +87.02 [+31.49, +141.73]; reach-mu share 37.3% [29.3, 45.3]; label gross at mid +122.52 [+66.12, +182.36]
  --- rule STRICT, W = 15
    fill rates: entry legs filled 76.7%; trades both 58.5% / one 36.4% / none 5.1%; exit legs (reason mu, both entry legs filled; n 8,212): maker-filled 76.8%, crossed 23.2%
    mean net per ATTEMPTED trade +20.15 bp [7-day-block 95% -6.60, +49.31] (day-block -6.58, +46.24); folds with mean > 0: 5 of 7 (folds 1..7: +45.2, +12.2, -13.1, +42.1, +47.7, -43.0, +55.3); per FILLED trade (>= 1 leg) +21.23; per both-filled trade +30.97; median / p10 / p90 +8.95 / -245.71 / +309.63
    cost parts per attempted trade (bp): gross +30.50; maker/taker fee in 1.15; fee out 3.08; funding -6.12; half-spread paid at taker exits (inside gross) 3.21
  --- EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 72.2%; trades both 51.5% / one 41.4% / none 7.1%; exit legs (reason mu, both entry legs filled; n 7,282): maker-filled 68.9%, crossed 31.1%
    mean net per ATTEMPTED trade +37.32 bp [7-day-block 95% +11.46, +64.28] (day-block +10.69, +64.83); folds with mean > 0: 6 of 7 (folds 1..7: +52.5, +43.1, +8.8, +79.8, +52.0, -39.2, +63.2); per FILLED trade (>= 1 leg) +40.17; per both-filled trade +54.15; median / p10 / p90 +15.64 / -223.04 / +331.83
    cost parts per attempted trade (bp): gross +47.45; maker/taker fee in 1.08; fee out 2.94; funding -6.12; half-spread paid at taker exits (inside gross) 2.98
  cells of the 6 with mean net per attempted trade > 0: 6 of 6
############ step C top 5%: attempted (retained) 137,350 of 152,154
  SAME retained set: baseline taker y_taker mean +0.78 bp [7-day -10.95, +15.47]; label maker scenario (fee 1.5, no spread, every order fills at the mid) +17.42 bp [+5.03, +33.10]
  --- rule LENIENT, W = 1
    fill rates: entry legs filled 48.4%; trades both 19.9% / one 57.0% / none 23.1%; exit legs (reason mu, both entry legs filled; n 14,182): maker-filled 45.5%, crossed 54.5%
    mean net per ATTEMPTED trade -4.39 bp [7-day-block 95% -13.61, +6.67] (day-block -12.95, +4.01); folds with mean > 0: 3 of 7 (folds 1..7: +15.1, -19.6, -12.0, +7.2, -4.6, -20.8, +7.0); per FILLED trade (>= 1 leg) -5.71; per both-filled trade -1.29; median / p10 / p90 +0.00 / -171.59 / +175.32
    cost parts per attempted trade (bp): gross +0.41; maker/taker fee in 0.72; fee out 2.10; funding -1.98; half-spread paid at taker exits (inside gross) 2.02
  --- rule LENIENT, W = 5
    fill rates: entry legs filled 68.9%; trades both 45.3% / one 47.4% / none 7.4%; exit legs (reason mu, both entry legs filled; n 32,532): maker-filled 66.0%, crossed 34.0%
    mean net per ATTEMPTED trade -5.97 bp [7-day-block 95% -16.16, +6.71] (day-block -15.37, +3.25); folds with mean > 0: 3 of 7 (folds 1..7: +17.0, -23.6, -14.7, +0.6, -2.6, -21.2, +6.7); per FILLED trade (>= 1 leg) -6.44; per both-filled trade -0.79; median / p10 / p90 +0.00 / -211.23 / +198.55
    cost parts per attempted trade (bp): gross +0.65; maker/taker fee in 1.03; fee out 2.86; funding -2.73; half-spread paid at taker exits (inside gross) 2.64
  --- rule LENIENT, W = 15
    fill rates: entry legs filled 79.4%; trades both 61.9% / one 34.9% / none 3.1%; exit legs (reason mu, both entry legs filled; n 43,978): maker-filled 77.5%, crossed 22.5%
    mean net per ATTEMPTED trade -6.58 bp [7-day-block 95% -18.31, +7.95] (day-block -17.44, +4.28); folds with mean > 0: 2 of 7 (folds 1..7: +18.0, -20.3, -24.5, -0.3, -1.6, -19.4, +6.1); per FILLED trade (>= 1 leg) -6.79; per both-filled trade -2.48; median / p10 / p90 +5.20 / -225.67 / +207.53
    cost parts per attempted trade (bp): gross +0.72; maker/taker fee in 1.19; fee out 3.19; funding -2.92; half-spread paid at taker exits (inside gross) 2.86
  --- rule STRICT, W = 1
    fill rates: entry legs filled 45.0%; trades both 17.0% / one 56.2% / none 26.9%; exit legs (reason mu, both entry legs filled; n 12,028): maker-filled 43.8%, crossed 56.2%
    mean net per ATTEMPTED trade -3.96 bp [7-day-block 95% -12.98, +6.99] (day-block -12.54, +4.35); folds with mean > 0: 3 of 7 (folds 1..7: +15.9, -19.2, -11.8, +7.8, -4.5, -19.6, +6.3); per FILLED trade (>= 1 leg) -5.42; per both-filled trade -1.89; median / p10 / p90 +0.00 / -165.31 / +171.55
    cost parts per attempted trade (bp): gross +0.62; maker/taker fee in 0.67; fee out 1.96; funding -1.95; half-spread paid at taker exits (inside gross) 1.69
  --- rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 66.1%; trades both 41.3% / one 49.6% / none 9.2%; exit legs (reason mu, both entry legs filled; n 29,506): maker-filled 64.4%, crossed 35.6%
    mean net per ATTEMPTED trade -6.34 bp [7-day-block 95% -16.29, +5.81] (day-block -15.61, +2.91); folds with mean > 0: 3 of 7 (folds 1..7: +16.1, -23.4, -16.0, +0.6, -2.0, -21.8, +5.8); per FILLED trade (>= 1 leg) -6.97; per both-filled trade -2.02; median / p10 / p90 +0.00 / -208.61 / +196.31
    cost parts per attempted trade (bp): gross +0.07; maker/taker fee in 0.99; fee out 2.75; funding -2.67; half-spread paid at taker exits (inside gross) 2.35
    HEADLINE READOUT: interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: False -> not pass
    net by entry status (headline cell):
      both legs filled: n 56,671 (41.3%); mean net -2.02 bp; mean gross +7.61; fee in 1.50; fee out 4.00; funding -4.13
      one leg filled: n 68,110 (49.6%); mean net -11.09 bp; mean gross -6.19; fee in 0.74; fee out 2.22; funding -1.94
      none filled (missed): n 12,569 (9.2%); mean net +0.00 bp; mean gross +0.00; fee in 0.00; fee out 0.00; funding +0.00
    ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):
      both legs filled: n 56,671; y_taker -12.75 [-27.67, +5.75]; reach-mu share 26.0% [24.6, 27.7]; label gross at mid +9.02 [-5.59, +27.26]
      one leg filled: n 68,110; y_taker +4.98 [-4.66, +17.11]; reach-mu share 28.4% [26.8, 30.1]; label gross at mid +27.43 [+17.22, +40.83]
      none filled (missed): n 12,569; y_taker +39.04 [+14.99, +63.66]; reach-mu share 36.1% [33.2, 38.9]; label gross at mid +68.13 [+44.12, +93.89]
  --- rule STRICT, W = 15
    fill rates: entry legs filled 77.1%; trades both 58.3% / one 37.6% / none 4.0%; exit legs (reason mu, both entry legs filled; n 41,276): maker-filled 76.1%, crossed 23.9%
    mean net per ATTEMPTED trade -7.27 bp [7-day-block 95% -18.99, +7.23] (day-block -18.14, +3.29); folds with mean > 0: 2 of 7 (folds 1..7: +16.3, -20.7, -25.3, -1.1, -1.4, -19.8, +5.0); per FILLED trade (>= 1 leg) -7.58; per both-filled trade -3.66; median / p10 / p90 +2.72 / -224.57 / +205.83
    cost parts per attempted trade (bp): gross -0.15; maker/taker fee in 1.15; fee out 3.12; funding -2.85; half-spread paid at taker exits (inside gross) 2.62
  --- EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 71.2%; trades both 49.2% / one 44.0% / none 6.8%; exit legs (reason mu, both entry legs filled; n 36,512): maker-filled 69.2%, crossed 30.8%
    mean net per ATTEMPTED trade +4.07 bp [7-day-block 95% -5.75, +16.65] (day-block -5.78, +14.05); folds with mean > 0: 4 of 7 (folds 1..7: +22.0, -4.0, -9.8, +13.1, +9.0, -13.8, +14.5); per FILLED trade (>= 1 leg) +4.37; per both-filled trade +11.05; median / p10 / p90 +4.43 / -204.53 / +216.48
    cost parts per attempted trade (bp): gross +10.78; maker/taker fee in 1.06; fee out 2.91; funding -2.74; half-spread paid at taker exits (inside gross) 2.41
  cells of the 6 with mean net per attempted trade > 0: 0 of 6
############ |z0_mid| >= 5: attempted (retained) 36,911 of 41,118
  SAME retained set: baseline taker y_taker mean +44.91 bp [7-day +10.46, +78.03]; label maker scenario (fee 1.5, no spread, every order fills at the mid) +64.11 bp [+29.72, +96.67]
  --- rule LENIENT, W = 1
    fill rates: entry legs filled 48.9%; trades both 22.7% / one 52.4% / none 24.9%; exit legs (reason mu, both entry legs filled; n 2,736): maker-filled 48.7%, crossed 51.3%
    mean net per ATTEMPTED trade +4.19 bp [7-day-block 95% -18.25, +25.99] (day-block -20.66, +27.97); folds with mean > 0: 4 of 7 (folds 1..7: +15.1, +40.4, +36.5, -41.2, -20.9, -38.3, +40.0); per FILLED trade (>= 1 leg) +5.58; per both-filled trade +8.10; median / p10 / p90 +0.00 / -247.87 / +289.77
    cost parts per attempted trade (bp): gross +19.74; maker/taker fee in 0.73; fee out 2.13; funding -12.70; half-spread paid at taker exits (inside gross) 2.35
  --- rule LENIENT, W = 5
    fill rates: entry legs filled 68.7%; trades both 47.2% / one 43.0% / none 9.8%; exit legs (reason mu, both entry legs filled; n 5,366): maker-filled 66.9%, crossed 33.1%
    mean net per ATTEMPTED trade +9.69 bp [7-day-block 95% -16.87, +34.58] (day-block -18.82, +36.63); folds with mean > 0: 5 of 7 (folds 1..7: +15.3, +58.6, +41.4, -46.5, +1.4, -41.9, +43.5); per FILLED trade (>= 1 leg) +10.74; per both-filled trade +15.06; median / p10 / p90 +6.12 / -338.47 / +343.25
    cost parts per attempted trade (bp): gross +30.49; maker/taker fee in 1.03; fee out 2.92; funding -16.86; half-spread paid at taker exits (inside gross) 3.03
  --- rule LENIENT, W = 15
    fill rates: entry legs filled 77.7%; trades both 60.8% / one 33.8% / none 5.4%; exit legs (reason mu, both entry legs filled; n 7,092): maker-filled 77.3%, crossed 22.7%
    mean net per ATTEMPTED trade +15.09 bp [7-day-block 95% -13.74, +42.66] (day-block -14.30, +41.96); folds with mean > 0: 4 of 7 (folds 1..7: +31.1, +65.1, +41.8, -47.6, -0.7, -31.5, +48.6); per FILLED trade (>= 1 leg) +15.96; per both-filled trade +22.90; median / p10 / p90 +20.57 / -357.14 / +365.41
    cost parts per attempted trade (bp): gross +37.21; maker/taker fee in 1.16; fee out 3.24; funding -17.72; half-spread paid at taker exits (inside gross) 3.28
  --- rule STRICT, W = 1
    fill rates: entry legs filled 46.6%; trades both 20.4% / one 52.3% / none 27.3%; exit legs (reason mu, both entry legs filled; n 2,456): maker-filled 46.6%, crossed 53.4%
    mean net per ATTEMPTED trade +3.34 bp [7-day-block 95% -19.31, +25.23] (day-block -21.48, +27.22); folds with mean > 0: 4 of 7 (folds 1..7: +13.9, +39.5, +37.2, -42.1, -22.2, -37.9, +36.1); per FILLED trade (>= 1 leg) +4.59; per both-filled trade +5.00; median / p10 / p90 +0.00 / -246.22 / +287.15
    cost parts per attempted trade (bp): gross +18.70; maker/taker fee in 0.69; fee out 2.03; funding -12.64; half-spread paid at taker exits (inside gross) 2.18
  --- rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 66.7%; trades both 44.5% / one 44.5% / none 11.0%; exit legs (reason mu, both entry legs filled; n 5,046): maker-filled 65.3%, crossed 34.7%
    mean net per ATTEMPTED trade +9.03 bp [7-day-block 95% -17.37, +33.77] (day-block -19.27, +35.93); folds with mean > 0: 5 of 7 (folds 1..7: +14.5, +58.6, +41.3, -47.4, +0.3, -41.1, +39.7); per FILLED trade (>= 1 leg) +10.15; per both-filled trade +14.73; median / p10 / p90 +2.40 / -337.57 / +342.35
    cost parts per attempted trade (bp): gross +29.70; maker/taker fee in 1.00; fee out 2.84; funding -16.83; half-spread paid at taker exits (inside gross) 2.87
    HEADLINE READOUT: interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass
    net by entry status (headline cell):
      both legs filled: n 16,407 (44.5%); mean net +14.73 bp; mean gross +43.24; fee in 1.50; fee out 4.19; funding -22.82
      one leg filled: n 16,431 (44.5%); mean net +5.57 bp; mean gross +23.53; fee in 0.74; fee out 2.20; funding -15.02
      none filled (missed): n 4,073 (11.0%); mean net +0.00 bp; mean gross +0.00; fee in 0.00; fee out 0.00; funding +0.00
    ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):
      both legs filled: n 16,407; y_taker +1.08 [-36.57, +39.41]; reach-mu share 15.4% [12.4, 18.6]; label gross at mid +43.33 [+9.04, +79.19]
      one leg filled: n 16,431; y_taker +54.04 [+11.33, +90.40]; reach-mu share 20.0% [17.1, 23.0]; label gross at mid +96.29 [+55.83, +130.93]
      none filled (missed): n 4,073; y_taker +184.65 [+118.50, +247.95]; reach-mu share 30.2% [23.9, 38.0]; label gross at mid +218.26 [+155.71, +279.99]
  --- rule STRICT, W = 15
    fill rates: entry legs filled 75.9%; trades both 58.1% / one 35.6% / none 6.2%; exit legs (reason mu, both entry legs filled; n 6,758): maker-filled 76.1%, crossed 23.9%
    mean net per ATTEMPTED trade +13.73 bp [7-day-block 95% -15.00, +41.15] (day-block -15.71, +40.46); folds with mean > 0: 4 of 7 (folds 1..7: +30.5, +65.2, +41.6, -51.0, -3.1, -30.9, +42.6); per FILLED trade (>= 1 leg) +14.64; per both-filled trade +21.38; median / p10 / p90 +17.51 / -357.11 / +364.22
    cost parts per attempted trade (bp): gross +35.72; maker/taker fee in 1.13; fee out 3.18; funding -17.68; half-spread paid at taker exits (inside gross) 3.16
  --- EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 73.0%; trades both 52.8% / one 40.3% / none 6.8%; exit legs (reason mu, both entry legs filled; n 6,628): maker-filled 69.4%, crossed 30.6%
    mean net per ATTEMPTED trade +35.79 bp [7-day-block 95% +8.40, +62.64] (day-block +3.50, +66.32); folds with mean > 0: 5 of 7 (folds 1..7: +24.0, +106.3, +54.6, -14.4, +40.2, -18.2, +69.7); per FILLED trade (>= 1 leg) +38.42; per both-filled trade +44.42; median / p10 / p90 +30.86 / -337.52 / +397.01
    cost parts per attempted trade (bp): gross +57.53; maker/taker fee in 1.09; fee out 3.05; funding -17.61; half-spread paid at taker exits (inside gross) 3.09
  cells of the 6 with mean net per attempted trade > 0: 6 of 6
```

### Counts and caveats (from the log)
```
COUNTS: 3 groups x 6 cells = 18 cells examined (the groups overlap: the top 1% is inside the top 5%); headline cells passing: 0 of 3; no multiple-testing correction; one passing cell is not a finding. A group passes only if the 7-day interval is wholly above 0, n >= 1,000 attempted and >= 5 of 7 folds have a mean > 0.
CAVEATS: no queue position is observed, so LENIENT / STRICT is a range, not a point. Per-event equal-weighted, not a portfolio return. Folds = TEST_BLOCK_STARTS. The step C picks come from the capped refit folds (1, 2, 3, 4, 7). The tick is the COSTS1 K6 estimate and the last month's tick uses closes only up to the cut; K6 also uses closes AFTER the order inside the same calendar month, so the tick is not strictly point-in-time (planner ruled K6, ruling C). The fill price is the limit (no price improvement). Prices are G8 book mids and half-spreads; no depth. Vault not opened.
check: vault_loader not imported; the vault label file was not opened; last bar and last G8 day read are printed above
```

## [HL-CUT1] Step C with a cutoff known in advance (trailing 7-day 99th-percentile cutoff) instead of the within-fold top 1% (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/cut1_cutoff.py; log research/model/diagnostics/cut1_cutoff.log (sha256 of the log: 48281448b839); this section: cut1_numbers_gen.py. Brief: docs/prompts/HL_CUT1_FIXED_CUTOFF.md (rulings 1-5). Units: y_taker in bp of the trade's money (N = 1, both legs together). No refit; saved step C predictions only. Vault not opened.

### Headline outcome (parsed from the log): rules passing 0 of 3
| rule | n traded | % of labelled events | mean y_taker bp [7-day 95%] (day-block 95%) | folds > 0 of 7 | closes at mu % | median hold min | verdict |
|---|---|---|---|---|---|---|---|
| HEADLINE trailing cutoff: pred >= the rank-ceil(0.99 N) order statistic of the trailing 7 days of the fold | 42,097 | 1.383 | +17.96 [-7.65, +50.26] (-11.22, +45.51) | 5 | 28.4 | 600 | not pass |
| SECONDARY pred > 0 bp | 709,818 | 23.326 | -11.52 [-18.41, -2.74] (-22.34, -2.07) | 3 | 31.0 | 600 | not pass |
| SECONDARY pred > 20 bp | 324,652 | 10.669 | -13.84 [-23.40, +3.96] (-31.88, +1.56) | 3 | 31.4 | 600 | not pass |
| REFERENCE within-fold top 1% | 30,434 | 1.000 | +29.06 [-0.64, +61.71] (+0.28, +57.93) | 5 | 26.8 | 600 | reference |
| REFERENCE \|z0_mid\| >= 5 | 41,118 | 1.351 | +34.13 [-2.93, +68.71] (+0.83, +66.17) | 5 | 18.6 | 600 | reference |
| REFERENCE within-fold top 1% restricted to events with t0 >= fold start + 24 h (the headline's eligible set; ruling 5) | 29,672 | 0.975 | +27.93 [-2.33, +61.95] (-0.97, +57.34) | 5 | 26.7 | 600 | reference |

### Receipts and trailing cutoff by fold (from the log)
```
script sha256 7a1220fd4d15; size1_dislocation.py 2df8357d8131
self-tests passed: no cutoff under 24 h of fold history and one at exactly 24 h; the cutoff equals a naive order-statistic loop over [t - 7 d, t); old events leave the window after 7 days; a pred at the stamp is excluded for that stamp and included for the next (a <= window variant differs: caught); order statistic ranks 99 of 100 and 100 of 101 and integer rank equal to ceil(0.99 N) for N up to 20,000; ties traded
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT resamples: 203 days and 29 blocks equal the s2c_readout.log bootstrap line; B 2000, seed 20261120
RECEIPT references equal s2c_readout.log: within-fold top 1% n 30,434 mean +29.060 bp; |z0_mid| >= 5 n 41,118 mean +34.125 bp; 7-day and day-block intervals equal to 2 decimals
===== TRAILING CUTOFF (99th-percentile order statistic, rank ceil(0.99 N), of the same fold's labelled predictions in [t0 - 7 d, t0)); values in bp of the step C pred =====
  fold 1: events 463,203; under 24 h of fold history (NOT traded, counted) 16,698; cutoff min +38.25 / median +46.06 / max +63.56; fold pred median -12.19
  fold 2: events 476,503; under 24 h of fold history (NOT traded, counted) 9,063; cutoff min +5.36 / median +92.95 / max +116.20; fold pred median +18.26
  fold 3: events 471,642; under 24 h of fold history (NOT traded, counted) 15,660; cutoff min +14.87 / median +32.88 / max +58.63; fold pred median -29.14
  fold 4: events 471,982; under 24 h of fold history (NOT traded, counted) 14,624; cutoff min +11.43 / median +31.61 / max +45.70; fold pred median -22.08
  fold 5: events 456,598; under 24 h of fold history (NOT traded, counted) 15,129; cutoff min -11.29 / median -11.06 / max -10.76; fold pred median -11.82
  fold 6: events 411,750; under 24 h of fold history (NOT traded, counted) 16,060; cutoff min +7.43 / median +15.62 / max +27.46; fold pred median -9.83
  fold 7: events 291,315; under 24 h of fold history (NOT traded, counted) 11,260; cutoff min +6.31 / median +11.91 / max +17.33; fold pred median -13.21
  all folds: events 3,042,993; not traded for under 24 h of history 98,494 (3.24%); with a cutoff 2,944,499
  fold 1: HEADLINE traded 6,043 = 1.305% of the fold's 463,203 events and 1.353% of its 446,505 with a cutoff (target 1%)
  fold 2: HEADLINE traded 11,536 = 2.421% of the fold's 476,503 events and 2.468% of its 467,440 with a cutoff (target 1%)
  fold 3: HEADLINE traded 6,101 = 1.294% of the fold's 471,642 events and 1.338% of its 455,982 with a cutoff (target 1%)
  fold 4: HEADLINE traded 5,907 = 1.252% of the fold's 471,982 events and 1.292% of its 457,358 with a cutoff (target 1%)
  fold 5: HEADLINE traded 4,252 = 0.931% of the fold's 456,598 events and 0.963% of its 441,469 with a cutoff (target 1%)
  fold 6: HEADLINE traded 5,117 = 1.243% of the fold's 411,750 events and 1.293% of its 395,690 with a cutoff (target 1%)
  fold 7: HEADLINE traded 3,141 = 1.078% of the fold's 291,315 events and 1.122% of its 280,055 with a cutoff (target 1%)
```

### Readout (from the log)
```
===== READOUT (y_taker, bp of the trade's money N = 1; per-event equal-weighted) =====
  HEADLINE trailing cutoff: pred >= the rank-ceil(0.99 N) order statistic of the trailing 7 days of the fold
    n traded 42,097 (1.383% of the 3,042,993 labelled events; 1.430% of the 2,944,499 with >= 24 h of history); n per fold [6043, 11536, 6101, 5907, 4252, 5117, 3141]
    mean y_taker +17.96 bp [7-day-block 95% -7.65, +50.26] (day-block -11.22, +45.51); folds with mean > 0: 5 of 7 (folds 1..7: +42.2, -6.3, +3.5, +53.0, +58.1, -47.3, +74.7)
    share that close at mu 28.4%; median hold 600 min (mean 504); READOUT: 7-day interval wholly above 0: False; n >= 1,000: True; folds > 0 >= 5 of 7: True -> not pass
  SECONDARY pred > 0 bp
    n traded 709,818 (23.326% of the 3,042,993 labelled events; 24.107% of the 2,944,499 with >= 24 h of history); n per fold [146328, 306232, 75471, 73631, 5, 81852, 26299]
    mean y_taker -11.52 bp [7-day-block 95% -18.41, -2.74] (day-block -22.34, -2.07); folds with mean > 0: 3 of 7 (folds 1..7: +3.9, -21.0, -17.7, -3.7, +16.6, -10.5, +6.0)
    share that close at mu 31.0%; median hold 600 min (mean 498); READOUT: 7-day interval wholly above 0: False; n >= 1,000: True; folds > 0 >= 5 of 7: False -> not pass
  SECONDARY pred > 20 bp
    n traded 324,652 (10.669% of the 3,042,993 labelled events; 11.026% of the 2,944,499 with >= 24 h of history); n per fold [49096, 231552, 23311, 15879, 0, 3855, 959]
    mean y_taker -13.84 bp [7-day-block 95% -23.40, +3.96] (day-block -31.88, +1.56); folds with mean > 0: 3 of 7 (folds 1..7: +14.3, -21.2, -23.8, +18.4, n/a, -48.6, +173.2)
    share that close at mu 31.4%; median hold 600 min (mean 497); READOUT: 7-day interval wholly above 0: False; n >= 1,000: True; folds > 0 >= 5 of 7: False -> not pass
  REFERENCE within-fold top 1%
    n traded 30,434 (1.000% of the 3,042,993 labelled events; 1.034% of the 2,944,499 with >= 24 h of history); n per fold [4633, 4766, 4717, 4720, 4566, 4118, 2914]
    mean y_taker +29.06 bp [7-day-block 95% -0.64, +61.71] (day-block +0.28, +57.93); folds with mean > 0: 5 of 7 (folds 1..7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3)
    share that close at mu 26.8%; median hold 600 min (mean 512); reference line, not one of the 3 rules
  REFERENCE |z0_mid| >= 5
    n traded 41,118 (1.351% of the 3,042,993 labelled events; 1.396% of the 2,944,499 with >= 24 h of history); n per fold [8004, 6534, 6567, 7008, 5505, 4459, 3041]
    mean y_taker +34.13 bp [7-day-block 95% -2.93, +68.71] (day-block +0.83, +66.17); folds with mean > 0: 5 of 7 (folds 1..7: +55.2, +63.9, +35.7, -4.3, +15.9, -16.5, +107.0)
    share that close at mu 18.6%; median hold 600 min (mean 538); reference line, not one of the 3 rules
  REFERENCE within-fold top 1% restricted to events with t0 >= fold start + 24 h (the headline's eligible set; ruling 5)
    n traded 29,672 (0.975% of the 3,042,993 labelled events; 1.008% of the 2,944,499 with >= 24 h of history); n per fold [4528, 4766, 4529, 4711, 4270, 4081, 2787]
    mean y_taker +27.93 bp [7-day-block 95% -2.33, +61.95] (day-block -0.97, +57.34); folds with mean > 0: 5 of 7 (folds 1..7: +47.1, +45.0, -28.7, +74.3, +42.0, -53.5, +78.8)
    share that close at mu 26.7%; median hold 600 min (mean 513); reference line, not one of the 3 rules
COUNTS: 3 rules examined (1 headline, 2 secondary); rules passing: 0 of 3; no multiple-testing correction; the three reference lines are not counted. Describes; the user decides.
```

### Caveats (from the log)
```
CAVEATS: the step C picks come from the capped refit folds (1, 2, 3, 4, 7). "Labelled" (status ok) depends on exit mids found after the trade, known only afterwards; this applies to the top-1% reference and to the labelled predictions in the trailing window as well. Per-event equal-weighted, overlapping trades, not a portfolio. The cutoff is a percentile of the predictions only; no outcome enters it. The fold start is the TEST_BLOCK_STARTS date; the first fold's history is the fold itself.
check: vault_loader not imported; the vault label file was not opened
```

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

## [CORNER view 1] Per-pair train events and share that reached mu within 10 h

Script: research/model/diagnostics/corner1_pairs.py (sha256 bafd19f4c1d1). Log: research/model/diagnostics/corner1_pairs.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (split == train, label_gap == 1 dropped). Per-pair CSV (data, not committed): research/model/logs/corner1/pairs_train.csv. Everything below is the log, verbatim.

```
[CORNER1] script corner1_pairs.py sha256 bafd19f4c1d1
[CORNER1] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[CORNER1] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244
[CORNER1] rows in file 5,374,981; split counts: test 2,900,109, train 2,474,872

[CORNER1] train events in file: 2,474,872
[CORNER1] label_gap == 1 events dropped: 54,451
[CORNER1] train events used: 2,420,421   reached mu within 10 h: 761,255
[CORNER1] overall share (baseline) = 761,255 / 2,420,421 = 31.4513%
[CORNER1] per-pair CSV written: /Users/elvisobondo/Pair_Trading/research/model/logs/corner1/pairs_train.csv  (16,739 rows; data file, not committed)

[CORNER1] pairs with at least one used train event: 16,739
[CORNER1] pairs with >= 10 events: 16,477
[CORNER1] pairs with >= 30 events: 16,285
[CORNER1] pairs with >= 100 events: 13,535

[CORNER1] pairs with share over X (strictly greater):   all pairs (16,739)  |  pairs with >= 30 events (16,285)
[CORNER1]   share > 50%:      96  |       65
[CORNER1]   share > 60%:      27  |        5
[CORNER1]   share > 70%:       9  |        0

[CORNER1] share among pairs with >= 30 events: median 31.2849%, 10th percentile 24.2604%, 90th percentile 38.7500%

[CORNER1] TOP 20 pairs by share (>= 30 events; display cut only)
    ticker_a     ticker_b  n_events  n_reach    share
         ICP       MORPHO        30       21   70.00%
        MEGA          YZY        50       32   64.00%
        MEGA      VIRTUAL        52       33   63.46%
        ALGO           CC        45       28   62.22%
         ADA           CC        33       20   60.61%
         ICP          YZY        36       21   58.33%
          CC         WLFI        33       19   57.58%
          CC         COMP        40       23   57.50%
          CC        ETHFI        40       23   57.50%
         YZY          ZRO        96       55   57.29%
        HEMI         PAXG        71       40   56.34%
         ACE         MEGA        43       24   55.81%
         SKY          YZY        70       39   55.71%
        MERL          MET        56       31   55.36%
          CC         MINA        38       21   55.26%
          CC        SUSHI        40       22   55.00%
          2Z          BSV        55       30   54.55%
          CC         NEAR        33       18   54.55%
         BSV           CC        35       19   54.29%
          CC        HMSTR        39       21   53.85%

[CORNER1] BOTTOM 20 pairs by share (>= 30 events; display cut only)
    ticker_a     ticker_b  n_events  n_reach    share
        AERO         ZETA        35        2    5.71%
         MET          TAO        57        5    8.77%
        LINK          ZEC        66        6    9.09%
        DOOD          ICP        33        3    9.09%
        AERO        USUAL        32        3    9.38%
        AERO          YGG        32        3    9.38%
       ASTER          INJ        80        8   10.00%
         JTO          ZEC        60        6   10.00%
         BNB        LINEA       109       12   11.01%
         MET         ORDI        63        7   11.11%
         MET          POL        54        6   11.11%
        APEX          ZEC        60        7   11.67%
     VIRTUAL          ZEC        60        7   11.67%
         MET        SYRUP        50        6   12.00%
       ASTER        PENGU        82       10   12.20%
          0G     FARTCOIN        72        9   12.50%
        AERO          GMT        32        4   12.50%
         BNB          MET        55        7   12.73%
        AERO        PROVE        31        4   12.90%
         GMT         PUMP       131       17   12.98%

[CORNER1] vault_loader not imported (asserted). DONE
```

## [CORNER view 2] Does a good pair stay good? Per-pair share in two halves of the train months

Script: research/model/diagnostics/corner2_stability.py (sha256 90021ff1da2f). Log: research/model/diagnostics/corner2_stability.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (split == train, label_gap == 1 dropped; same file as view 1). Per-pair CSV (data, not committed): research/model/logs/corner2/pairs_halves.csv. Everything below is the log, verbatim.

```
[CORNER2] script corner2_stability.py sha256 90021ff1da2f
[CORNER2] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[CORNER2] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244

[CORNER2] train events in file 2,474,872; label_gap == 1 dropped 54,451; used 2,420,421
[CORNER2] first t0 2025-06-01 15:00:00, last t0 2025-12-20 23:30:00, midpoint 2025-09-10 19:15:00  (half 1: t0 < midpoint; half 2: t0 >= midpoint)
[CORNER2] half 1: events 1,048,049, reached mu 330,894, baseline share 31.5724%
[CORNER2] half 2: events 1,372,372, reached mu 430,361, baseline share 31.3589%
[CORNER2] per-pair CSV written: /Users/elvisobondo/Pair_Trading/research/model/logs/corner2/pairs_halves.csv  (16,739 rows; data file, not committed)

[CORNER2] pairs with at least one used train event: 16,739
[CORNER2] pairs with >= 30 events in BOTH halves (comparison set): 13,056
[CORNER2] pairs with >= 30 events in exactly ONE half: 3,229  (half 1 only 0, half 2 only 3,229)

[CORNER2] FIFTHS of the comparison set by first-half share (lowest fifth first); second-half baseline (all pairs, all half-2 events) = 31.3589%
 fifth  pairs  first-half share  second-half share  half-2 baseline
     1  2,612            21.92%             30.76%           31.36%
     2  2,611            27.64%             30.82%           31.36%
     3  2,611            31.38%             31.37%           31.36%
     4  2,611            35.08%             31.71%           31.36%
     5  2,611            41.49%             32.16%           31.36%
   all 13,056            31.56%             31.37%           31.36%   (whole comparison set pooled)

[CORNER2] comparison-set pairs with first-half share > 50%: 83
[CORNER2]   pooled first-half share 52.91% (3,440 / 6,501); pooled second-half share 33.65% (2,440 / 7,251)
[CORNER2]   still > 50% in the second half: 2 of 83

[CORNER2] comparison-set pairs with first-half share > 40%: 1,456
[CORNER2]   pooled first-half share 43.74% (50,818 / 116,174); pooled second-half share 32.36% (41,371 / 127,851)
[CORNER2]   still > 40% in the second half: 196 of 1,456

[CORNER2] Spearman rank correlation, first-half vs second-half share, comparison set (13,056 pairs): 0.0765

[CORNER2] TOP 20 comparison-set pairs by first-half share
  ticker_a   ticker_b |    n1 reach1  share1 |    n2 reach2  share2
     BRETT        FET |    67     41  61.19% |    85     26  30.59%
       FTT        IMX |    76     45  59.21% |    86     35  40.70%
       FTT        YGG |    80     46  57.50% |    90     35  38.89%
    PROMPT       SOPH |    72     41  56.94% |    79     26  32.91%
        IO       PURR |    82     46  56.10% |    89     22  24.72%
       NIL        TON |    75     42  56.00% |    93     37  39.78%
       ARK        DYM |    84     47  55.95% |    84     33  39.29%
      ALGO          W |    77     43  55.84% |    80     27  33.75%
      BLUR        DYM |    77     43  55.84% |    88     24  27.27%
       FTT       STRK |    79     44  55.70% |    91     33  36.26%
    PROMPT       SAND |    85     47  55.29% |    80     21  26.25%
    POPCAT        SUI |    80     44  55.00% |    87     33  37.93%
    PROMPT        TAO |    80     44  55.00% |    81     26  32.10%
   BIGTIME      MAVIA |    71     39  54.93% |    81     28  34.57%
       APE        BNB |    82     45  54.88% |    96     22  22.92%
      GALA       PYTH |    95     52  54.74% |    83     29  34.94%
       FTT         ME |    86     47  54.65% |    88     30  34.09%
   BIGTIME    MOODENG |    66     36  54.55% |    89     33  37.08%
     PROVE       PUMP |    33     18  54.55% |   100     23  23.00%
       FTT       GOAT |    79     43  54.43% |    93     31  33.33%

[CORNER2] vault_loader not imported (asserted). DONE
```

## [CORNER view 3] Per-coin share that reached mu within 10 h, two halves of the train months

Script: research/model/diagnostics/corner3_coins.py (sha256 0abe50b86a26). Log: research/model/diagnostics/corner3_coins.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (split == train, label_gap == 1 dropped; same file as views 1 and 2). Per-coin CSV (data, not committed): research/model/logs/corner3/coins_halves.csv. Everything below is the log, verbatim.

```
[CORNER3] script corner3_coins.py sha256 0abe50b86a26
[CORNER3] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[CORNER3] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244

[CORNER3] RULE: a coin's events are every pair event where the coin is ticker_a or ticker_b; each pair event counts ONCE FOR EACH OF ITS TWO COINS.
[CORNER3] train events in file 2,474,872; label_gap == 1 dropped 54,451; used pair events 2,420,421 (= 4,840,842 coin-event rows)
[CORNER3] first t0 2025-06-01 15:00:00, last t0 2025-12-20 23:30:00, midpoint 2025-09-10 19:15:00 (equals the view 2 midpoint, asserted)
[CORNER3] half 1: pair events 1,048,049, reached mu 330,894, pair-event baseline share 31.5724%
[CORNER3] half 2: pair events 1,372,372, reached mu 430,361, pair-event baseline share 31.3589%
[CORNER3] per-coin CSV written: /Users/elvisobondo/Pair_Trading/research/model/logs/corner3/coins_halves.csv  (184 rows; data file, not committed)

[CORNER3] coins with at least one used train event: 184
[CORNER3] comparison set (>= 300 events in BOTH halves): 166 coins; left out: 18 coins

[CORNER3] FULL PER-COIN TABLE, comparison set, sorted by half-1 share (highest first); 166 coins
      coin | half 1: n  reach  share | half 2: n  reach  share | all months: n  reach  share
       FTT |  13,038  5,314 40.76% |  15,716  5,103 32.47% |  28,754 10,417 36.23%
       YZY |   2,017    806 39.96% |  15,441  6,291 40.74% |  17,458  7,097 40.65%
    PROMPT |  12,186  4,436 36.40% |  15,504  5,136 33.13% |  27,690  9,572 34.57%
     BLAST |  12,444  4,512 36.26% |  14,883  5,844 39.27% |  27,327 10,356 37.90%
      PAXG |  14,181  5,120 36.10% |  15,247  4,942 32.41% |  29,428 10,062 34.19%
      USTC |  13,562  4,792 35.33% |  15,499  5,650 36.45% |  29,061 10,442 35.93%
       DYM |  12,739  4,463 35.03% |  15,764  4,806 30.49% |  28,503  9,269 32.52%
   BIGTIME |  12,236  4,239 34.64% |  15,555  5,131 32.99% |  27,791  9,370 33.72%
      COMP |  12,589  4,359 34.63% |  15,923  5,944 37.33% |  28,512 10,303 36.14%
   MOODENG |  13,167  4,545 34.52% |  15,627  5,080 32.51% |  28,794  9,625 33.43%
     LAYER |  13,565  4,659 34.35% |  15,603  5,319 34.09% |  29,168  9,978 34.21%
       ACE |  13,608  4,654 34.20% |  15,890  4,917 30.94% |  29,498  9,571 32.45%
      GOAT |  13,550  4,633 34.19% |  15,636  5,235 33.48% |  29,186  9,868 33.81%
        ME |  12,750  4,359 34.19% |  15,543  4,981 32.05% |  28,293  9,340 33.01%
       FET |  12,485  4,266 34.17% |  15,651  4,294 27.44% |  28,136  8,560 30.42%
     TRUMP |  13,327  4,552 34.16% |  15,685  4,883 31.13% |  29,012  9,435 32.52%
      ZETA |  12,644  4,315 34.13% |  15,005  5,054 33.68% |  27,649  9,369 33.89%
       ZRO |  12,916  4,405 34.10% |  15,427  4,546 29.47% |  28,343  8,951 31.58%
      TNSR |  11,710  3,988 34.06% |  15,186  4,679 30.81% |  26,896  8,667 32.22%
       CRV |  13,717  4,658 33.96% |  15,254  4,350 28.52% |  28,971  9,008 31.09%
     PROVE |   3,971  1,346 33.90% |  15,621  4,974 31.84% |  19,592  6,320 32.26%
      MERL |  12,692  4,302 33.90% |  14,882  4,759 31.98% |  27,574  9,061 32.86%
     MAVIA |  13,793  4,674 33.89% |  15,381  5,832 37.92% |  29,174 10,506 36.01%
     USUAL |  12,659  4,289 33.88% |  15,216  4,725 31.05% |  27,875  9,014 32.34%
       ADA |  13,568  4,591 33.84% |  15,372  5,125 33.34% |  28,940  9,716 33.57%
       APE |  12,440  4,193 33.71% |  15,033  4,964 33.02% |  27,473  9,157 33.33%
     kPEPE |  13,787  4,647 33.71% |  15,872  5,301 33.40% |  29,659  9,948 33.54%
       UMA |  12,797  4,313 33.70% |  15,681  5,655 36.06% |  28,478  9,968 35.00%
       IMX |  13,154  4,430 33.68% |  15,313  4,555 29.75% |  28,467  8,985 31.56%
     kLUNC |  12,247  4,115 33.60% |  15,543  4,480 28.82% |  27,790  8,595 30.93%
      GALA |  12,903  4,335 33.60% |  15,347  5,016 32.68% |  28,250  9,351 33.10%
       TON |  13,263  4,450 33.55% |  15,994  5,297 33.12% |  29,257  9,747 33.32%
      IOTA |  13,361  4,479 33.52% |  15,416  4,879 31.65% |  28,777  9,358 32.52%
       MAV |  12,504  4,178 33.41% |  15,228  4,850 31.85% |  27,732  9,028 32.55%
   MELANIA |  12,257  4,090 33.37% |  16,457  5,725 34.79% |  28,714  9,815 34.18%
        OM |  12,369  4,122 33.33% |  14,969  5,603 37.43% |  27,338  9,725 35.57%
       SUI |  13,428  4,457 33.19% |  15,478  4,922 31.80% |  28,906  9,379 32.45%
       NIL |  12,243  4,051 33.09% |  16,288  5,512 33.84% |  28,531  9,563 33.52%
     TURBO |  12,566  4,157 33.08% |  15,289  4,802 31.41% |  27,855  8,959 32.16%
       REZ |  13,163  4,353 33.07% |  15,192  4,786 31.50% |  28,355  9,139 32.23%
      MEME |  12,262  4,048 33.01% |  15,910  4,859 30.54% |  28,172  8,907 31.62%
      STRK |  12,620  4,155 32.92% |  15,966  4,329 27.11% |  28,586  8,484 29.68%
      ONDO |  13,651  4,493 32.91% |  15,251  4,914 32.22% |  28,902  9,407 32.55%
       ARK |  12,822  4,219 32.90% |  15,818  5,351 33.83% |  28,640  9,570 33.41%
      BERA |  12,926  4,249 32.87% |  15,994  4,656 29.11% |  28,920  8,905 30.79%
       BSV |  12,698  4,167 32.82% |  15,156  4,561 30.09% |  27,854  8,728 31.33%
       NEO |  12,256  4,019 32.79% |  15,216  4,629 30.42% |  27,472  8,648 31.48%
       TRX |  13,713  4,496 32.79% |  15,837  5,061 31.96% |  29,550  9,557 32.34%
       GMT |  12,927  4,237 32.78% |  15,584  4,941 31.71% |  28,511  9,178 32.19%
      PURR |  12,485  4,079 32.67% |  15,469  4,606 29.78% |  27,954  8,685 31.07%
       XAI |  12,933  4,214 32.58% |  15,469  4,765 30.80% |  28,402  8,979 31.61%
     HMSTR |  12,144  3,954 32.56% |  16,405  5,996 36.55% |  28,549  9,950 34.85%
      SAGA |  12,281  3,998 32.55% |  15,822  4,808 30.39% |  28,103  8,806 31.33%
       DOT |  12,933  4,209 32.54% |  15,200  4,658 30.64% |  28,133  8,867 31.52%
      NEAR |  13,373  4,344 32.48% |  15,627  4,645 29.72% |  29,000  8,989 31.00%
      SAND |  12,969  4,208 32.45% |  15,192  5,149 33.89% |  28,161  9,357 33.23%
    PENDLE |  13,250  4,297 32.43% |  15,389  4,405 28.62% |  28,639  8,702 30.39%
      LINK |  13,180  4,274 32.43% |  15,382  4,686 30.46% |  28,562  8,960 31.37%
      DYDX |  13,788  4,468 32.40% |  15,802  4,918 31.12% |  29,590  9,386 31.72%
   ZEREBRO |  12,640  4,093 32.38% |  17,104  5,472 31.99% |  29,744  9,565 32.16%
      PYTH |  12,514  4,050 32.36% |  15,506  5,312 34.26% |  28,020  9,362 33.41%
     ANIME |  12,531  4,053 32.34% |  16,034  4,731 29.51% |  28,565  8,784 30.75%
  CHILLGUY |  12,709  4,110 32.34% |  15,686  5,056 32.23% |  28,395  9,166 32.28%
    kNEIRO |  13,517  4,371 32.34% |  15,340  5,074 33.08% |  28,857  9,445 32.73%
       YGG |  12,011  3,870 32.22% |  15,851  4,936 31.14% |  27,862  8,806 31.61%
       BNB |  14,145  4,552 32.18% |  15,842  4,108 25.93% |  29,987  8,660 28.88%
     MANTA |  12,135  3,902 32.15% |  15,016  4,441 29.58% |  27,151  8,343 30.73%
     kSHIB |  12,804  4,116 32.15% |  15,469  5,052 32.66% |  28,273  9,168 32.43%
        IO |  12,421  3,989 32.11% |  15,439  4,862 31.49% |  27,860  8,851 31.77%
     BRETT |  11,871  3,812 32.11% |  15,720  5,015 31.90% |  27,591  8,827 31.99%
       GMX |  12,494  4,003 32.04% |  15,567  5,197 33.38% |  28,061  9,200 32.79%
      RUNE |  12,384  3,966 32.03% |  15,360  5,208 33.91% |  27,744  9,174 33.07%
       ZEN |  13,088  4,190 32.01% |  14,656  3,967 27.07% |  27,744  8,157 29.40%
      SOPH |  12,706  4,057 31.93% |  15,261  4,388 28.75% |  27,967  8,445 30.20%
       LTC |  13,536  4,318 31.90% |  15,515  5,235 33.74% |  29,051  9,553 32.88%
       ALT |  12,881  4,104 31.86% |  15,778  5,130 32.51% |  28,659  9,234 32.22%
       WCT |  12,848  4,087 31.81% |  15,479  4,508 29.12% |  28,327  8,595 30.34%
    PEOPLE |  13,111  4,163 31.75% |  15,379  4,767 31.00% |  28,490  8,930 31.34%
       WLD |  13,377  4,247 31.75% |  15,261  5,007 32.81% |  28,638  9,254 32.31%
      MINA |  11,656  3,694 31.69% |  14,899  5,067 34.01% |  26,555  8,761 32.99%
      CAKE |  12,264  3,884 31.67% |  15,212  4,259 28.00% |  27,476  8,143 29.64%
      CELO |  11,683  3,694 31.62% |  14,890  4,549 30.55% |  26,573  8,243 31.02%
    POPCAT |  12,995  4,107 31.60% |  15,634  5,258 33.63% |  28,629  9,365 32.71%
      HBAR |  13,452  4,249 31.59% |  15,653  4,860 31.05% |  29,105  9,109 31.30%
      ORDI |  12,729  4,020 31.58% |  15,288  4,499 29.43% |  28,017  8,519 30.41%
       MEW |  13,226  4,176 31.57% |  15,424  4,891 31.71% |  28,650  9,067 31.65%
       SPX |  13,380  4,223 31.56% |  15,247  4,668 30.62% |  28,627  8,891 31.06%
    kFLOKI |  12,373  3,904 31.55% |  15,311  4,983 32.55% |  27,684  8,887 32.10%
         W |  12,752  4,021 31.53% |  14,830  4,509 30.40% |  27,582  8,530 30.93%
       KAS |  12,794  4,030 31.50% |  15,285  4,736 30.98% |  28,079  8,766 31.22%
       TRB |  13,078  4,103 31.37% |  16,053  5,097 31.75% |  29,131  9,200 31.58%
      BOME |  12,675  3,975 31.36% |  15,368  5,099 33.18% |  28,043  9,074 32.36%
      PNUT |  12,926  4,045 31.29% |  15,341  5,072 33.06% |  28,267  9,117 32.25%
     POLYX |  12,212  3,816 31.25% |  15,068  4,889 32.45% |  27,280  8,705 31.91%
      DOOD |  12,601  3,933 31.21% |  15,531  4,045 26.04% |  28,132  7,978 28.36%
       SCR |  11,802  3,682 31.20% |  14,842  4,486 30.23% |  26,644  8,168 30.66%
      AVAX |  13,672  4,265 31.20% |  15,957  4,787 30.00% |  29,629  9,052 30.55%
       UNI |  12,940  4,036 31.19% |  15,249  4,219 27.67% |  28,189  8,255 29.28%
       ENS |  12,270  3,824 31.17% |  15,238  4,975 32.65% |  27,508  8,799 31.99%
       GAS |  12,679  3,944 31.11% |  15,363  5,014 32.64% |  28,042  8,958 31.94%
       INJ |  13,772  4,280 31.08% |  15,332  4,885 31.86% |  29,104  9,165 31.49%
        ZK |  12,353  3,835 31.05% |  15,598  4,664 29.90% |  27,951  8,499 30.41%
       MNT |  14,276  4,431 31.04% |  15,386  4,006 26.04% |  29,662  8,437 28.44%
      BLUR |  12,603  3,911 31.03% |  14,971  4,642 31.01% |  27,574  8,553 31.02%
      DOGE |  12,643  3,912 30.94% |  15,211  5,101 33.53% |  27,854  9,013 32.36%
     PENGU |  13,164  4,069 30.91% |  15,475  4,718 30.49% |  28,639  8,787 30.68%
     KAITO |  12,464  3,851 30.90% |  15,245  4,839 31.74% |  27,709  8,690 31.36%
      VINE |  13,904  4,285 30.82% |  16,186  5,381 33.24% |  30,090  9,666 32.12%
      NXPC |  13,702  4,221 30.81% |  15,323  4,322 28.21% |  29,025  8,543 29.43%
       FIL |  12,502  3,846 30.76% |  15,225  4,394 28.86% |  27,727  8,240 29.72%
       STX |  13,241  4,066 30.71% |  14,967  4,940 33.01% |  28,208  9,006 31.93%
     SUSHI |  13,477  4,136 30.69% |  15,467  4,816 31.14% |  28,944  8,952 30.93%
       APT |  12,622  3,869 30.65% |  15,726  4,962 31.55% |  28,348  8,831 31.15%
      MOVE |  13,520  4,126 30.52% |  15,731  5,357 34.05% |  29,251  9,483 32.42%
      ALGO |  12,812  3,897 30.42% |  15,319  4,814 31.43% |  28,131  8,711 30.97%
     EIGEN |  12,491  3,792 30.36% |  14,919  4,308 28.88% |  27,410  8,100 29.55%
       XRP |  13,385  4,057 30.31% |  15,291  4,156 27.18% |  28,676  8,213 28.64%
        OP |  12,666  3,839 30.31% |  15,371  5,102 33.19% |  28,037  8,941 31.89%
       ETC |  12,672  3,840 30.30% |  15,222  4,639 30.48% |  27,894  8,479 30.40%
    RENDER |  13,471  4,079 30.28% |  15,269  5,046 33.05% |  28,740  9,125 31.75%
       BIO |  12,855  3,884 30.21% |  15,624  4,841 30.98% |  28,479  8,725 30.64%
     HYPER |  13,699  4,139 30.21% |  14,688  4,798 32.67% |  28,387  8,937 31.48%
       SNX |  12,980  3,914 30.15% |  15,582  4,599 29.51% |  28,562  8,513 29.81%
       TIA |  13,377  4,029 30.12% |  15,466  4,884 31.58% |  28,843  8,913 30.90%
       CFX |  13,277  3,998 30.11% |  15,415  4,573 29.67% |  28,692  8,571 29.87%
      AAVE |  13,789  4,146 30.07% |  14,710  4,801 32.64% |  28,499  8,947 31.39%
       JUP |  13,014  3,908 30.03% |  15,580  4,779 30.67% |  28,594  8,687 30.38%
   VIRTUAL |  13,029  3,910 30.01% |  15,670  5,198 33.17% |  28,699  9,108 31.74%
       SEI |  13,505  4,052 30.00% |  15,484  4,807 31.04% |  28,989  8,859 30.56%
       ENA |  14,245  4,273 30.00% |  15,442  4,477 28.99% |  29,687  8,750 29.47%
       XLM |  12,946  3,872 29.91% |  15,442  4,706 30.48% |  28,388  8,578 30.22%
       FXS |  13,439  4,013 29.86% |  15,475  4,423 28.58% |  28,914  8,436 29.18%
       TAO |  13,437  4,005 29.81% |  15,973  4,391 27.49% |  29,410  8,396 28.55%
     SUPER |  12,538  3,737 29.81% |  15,634  4,576 29.27% |  28,172  8,313 29.51%
       JTO |  12,911  3,837 29.72% |  15,220  4,841 31.81% |  28,131  8,678 30.85%
    BANANA |  12,932  3,840 29.69% |  15,497  4,811 31.04% |  28,429  8,651 30.43%
       WIF |  13,196  3,905 29.59% |  15,377  5,239 34.07% |  28,573  9,144 32.00%
      ATOM |  12,144  3,575 29.44% |  15,150  4,820 31.82% |  27,294  8,395 30.76%
       LDO |  12,753  3,751 29.41% |  15,420  4,724 30.64% |  28,173  8,475 30.08%
      ZORA |  13,360  3,928 29.40% |  15,096  3,876 25.68% |  28,456  7,804 27.42%
        AR |  12,964  3,796 29.28% |  15,710  5,148 32.77% |  28,674  8,944 31.19%
       ARB |  13,678  3,996 29.21% |  15,304  4,839 31.62% |  28,982  8,835 30.48%
  FARTCOIN |  13,410  3,915 29.19% |  15,181  4,593 30.25% |  28,591  8,508 29.76%
     SYRUP |   9,788  2,848 29.10% |  15,080  4,660 30.90% |  24,868  7,508 30.19%
       RSR |  13,024  3,788 29.08% |  15,806  4,508 28.52% |  28,830  8,296 28.78%
        IP |  13,997  4,064 29.03% |  15,753  5,160 32.76% |  29,750  9,224 31.01%
       NOT |  13,448  3,901 29.01% |  15,278  4,702 30.78% |  28,726  8,603 29.95%
         S |  13,230  3,834 28.98% |  14,923  4,417 29.60% |  28,153  8,251 29.31%
      HYPE |  14,006  4,048 28.90% |  15,607  5,083 32.57% |  29,613  9,131 30.83%
      BABY |  12,623  3,616 28.65% |  15,157  5,019 33.11% |  27,780  8,635 31.08%
       TST |  13,737  3,915 28.50% |  15,343  4,217 27.48% |  29,080  8,132 27.96%
       XPL |   2,233    633 28.35% |  16,425  4,725 28.77% |  18,658  5,358 28.72%
     GRASS |  13,446  3,795 28.22% |  15,514  4,360 28.10% |  28,960  8,155 28.16%
     ETHFI |  12,423  3,493 28.12% |  15,448  5,238 33.91% |  27,871  8,731 31.33%
     kBONK |  13,586  3,801 27.98% |  15,399  4,807 31.22% |  28,985  8,608 29.70%
       VVV |  12,363  3,420 27.66% |  15,260  4,782 31.34% |  27,623  8,202 29.69%
     AIXBT |  11,942  3,303 27.66% |  15,771  4,848 30.74% |  27,713  8,151 29.41%
      INIT |  13,032  3,592 27.56% |  15,650  4,675 29.87% |  28,682  8,267 28.82%
       POL |  12,016  3,306 27.51% |  15,564  5,145 33.06% |  27,580  8,451 30.64%
       SOL |  12,917  3,552 27.50% |  15,418  5,031 32.63% |  28,335  8,583 30.29%
  GRIFFAIN |  12,328  3,386 27.47% |  15,685  5,124 32.67% |  28,013  8,510 30.38%
    RESOLV |  10,923  3,000 27.46% |  15,442  4,390 28.43% |  26,365  7,390 28.03%
    MORPHO |  13,004  3,539 27.21% |  15,447  4,396 28.46% |  28,451  7,935 27.89%
      PUMP |   7,631  1,996 26.16% |  15,230  4,246 27.88% |  22,861  6,242 27.30%
       BCH |  12,630  3,143 24.89% |  15,437  4,398 28.49% |  28,067  7,541 26.87%
      WLFI |   1,603    387 24.14% |  16,145  5,453 33.78% |  17,748  5,840 32.91%

[CORNER3] LEFT-OUT COINS (fewer than 300 events in at least one half), sorted by all-months events; 18 coins
      coin | half 1: n  reach  share | half 2: n  reach  share | all months: n  reach  share
     LINEA |     261    210 80.46% |  15,957  4,487 28.12% |  16,218  4,697 28.96%
      AVNT |       0      0     n/a |  14,033  4,327 30.83% |  14,033  4,327 30.83%
       SKY |       0      0     n/a |  13,904  4,986 35.86% |  13,904  4,986 35.86%
     ASTER |       0      0     n/a |  13,472  3,514 26.08% |  13,472  3,514 26.08%
        0G |       0      0     n/a |  12,827  3,576 27.88% |  12,827  3,576 27.88%
      STBL |       0      0     n/a |  12,582  3,817 30.34% |  12,582  3,817 30.34%
      HEMI |       0      0     n/a |  12,271  3,788 30.87% |  12,271  3,788 30.87%
      APEX |       0      0     n/a |  12,219  4,209 34.45% |  12,219  4,209 34.45%
        2Z |       0      0     n/a |  11,258  3,521 31.28% |  11,258  3,521 31.28%
       ZEC |       0      0     n/a |  11,172  2,762 24.72% |  11,172  2,762 24.72%
       MON |       0      0     n/a |  10,639  2,915 27.40% |  10,639  2,915 27.40%
       MET |       0      0     n/a |  10,130  2,904 28.67% |  10,130  2,904 28.67%
      MEGA |       0      0     n/a |   8,237  3,073 37.31% |   8,237  3,073 37.31%
        CC |       0      0     n/a |   7,145  2,770 38.77% |   7,145  2,770 38.77%
       ICP |       0      0     n/a |   5,647  1,866 33.04% |   5,647  1,866 33.04%
      AERO |       0      0     n/a |   5,128  1,501 29.27% |   5,128  1,501 29.27%
    STABLE |       0      0     n/a |     754    163 21.62% |     754    163 21.62%
      FOGO |       0      0     n/a |     167     11  6.59% |     167     11  6.59%

[CORNER3] FIFTHS of the comparison set by half-1 share (lowest fifth first); half-2 pair-event baseline = 31.3589%
 fifth  coins  half-1 share  half-2 share  half-2 baseline
     1     34        28.50%        30.63%           31.36%
     2     33        30.47%        30.95%           31.36%
     3     33        31.64%        31.16%           31.36%
     4     33        32.71%        31.51%           31.36%
     5     33        34.53%        32.85%           31.36%
   all    166        31.57%        31.42%           31.36%   (whole comparison set pooled)

[CORNER3] comparison-set coins with half-1 share > 35%: 7
[CORNER3]   pooled half-1 share 36.73% (29,443 / 80,167); pooled half-2 share 34.96% (37,772 / 108,054)
[CORNER3]   still > 35% in half 2: 3 of 7

[CORNER3] comparison-set coins with half-1 share > 40%: 1
[CORNER3]   pooled half-1 share 40.76% (5,314 / 13,038); pooled half-2 share 32.47% (5,103 / 15,716)
[CORNER3]   still > 40% in half 2: 0 of 1

[CORNER3] Spearman rank correlation, half-1 vs half-2 share, comparison set (166 coins): 0.2652

[CORNER3] vault_loader not imported (asserted). DONE
```

## [CORNER view 4] Reach-mu share by dislocation size (|z| at entry), train months and two halves

Script: research/model/diagnostics/corner4_size.py (sha256 c413f193beef). Log: research/model/diagnostics/corner4_size.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (split == train, label_gap == 1 dropped; same file as views 1 to 3). CSV (data, not committed): research/model/logs/corner4/size_bands.csv. Everything below is the log, verbatim.

```
[CORNER4] script corner4_size.py sha256 c413f193beef
[CORNER4] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[CORNER4] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244

[CORNER4] size column: abs_z of events_summary.parquet = |z| at entry (sigma units)
[CORNER4] train events in file 2,474,872; label_gap == 1 dropped 54,451; used 2,420,421
[CORNER4] first t0 2025-06-01 15:00:00, last t0 2025-12-20 23:30:00, midpoint 2025-09-10 19:15:00 (equals the view 2 midpoint, asserted)
[CORNER4] baseline share: all train months 31.4513% (761,255 / 2,420,421); half 1 31.5724% (330,894 / 1,048,049); half 2 31.3589% (430,361 / 1,372,372)
[CORNER4] |z| on the used events: min 0.3855, 1st percentile 1.1485, median 2.4616, 99th percentile 5.5246, max 9.6652

[CORNER4] BAND TABLE, |z| in [lo, hi), fixed edges
               |       all train months        |            half 1             |            half 2            
               |    events  reached   share |    events  reached   share |    events  reached   share
      [0, 2.5) | 1,262,980  463,448  36.69% |   547,217  204,442  37.36% |   715,763  259,006  36.19%
      [2.5, 3) |   564,308  156,279  27.69% |   250,846   69,041  27.52% |   313,462   87,238  27.83%
      [3, 3.5) |   309,356   76,638  24.77% |   135,038   32,965  24.41% |   174,318   43,673  25.05%
      [3.5, 4) |   144,242   33,337  23.11% |    61,454   13,682  22.26% |    82,788   19,655  23.74%
      [4, 4.5) |    65,887   14,633  22.21% |    27,027    5,684  21.03% |    38,860    8,949  23.03%
      [4.5, 5) |    31,956    7,202  22.54% |    12,677    2,592  20.45% |    19,279    4,610  23.91%
        [5, 6) |    26,476    6,038  22.81% |     9,238    1,883  20.38% |    17,238    4,155  24.10%
        [6, 7) |     8,776    2,200  25.07% |     2,364      417  17.64% |     6,412    1,783  27.81%
        [7, 8) |     4,167      961  23.06% |     1,216      150  12.34% |     2,951      811  27.48%
       [8, 10) |     2,273      519  22.83% |       972       38   3.91% |     1,301      481  36.97%
     [10, inf) |         0        0      n/a |         0        0      n/a |         0        0      n/a

[CORNER4] CUMULATIVE TABLE, |z| >= edge
               |       all train months        |            half 1             |            half 2            
               |    events  reached   share |    events  reached   share |    events  reached   share
          >= 3 |   593,133  141,528  23.86% |   249,986   57,411  22.97% |   343,147   84,117  24.51%
          >= 4 |   139,535   31,553  22.61% |    53,494   10,764  20.12% |    86,041   20,789  24.16%
          >= 5 |    41,692    9,718  23.31% |    13,790    2,488  18.04% |    27,902    7,230  25.91%
          >= 6 |    15,216    3,680  24.19% |     4,552      605  13.29% |    10,664    3,075  28.84%
          >= 8 |     2,273      519  22.83% |       972       38   3.91% |     1,301      481  36.97%
         >= 10 |         0        0      n/a |         0        0      n/a |         0        0      n/a

[CORNER4] TOP 1% by |z| (all train months): k = ceil(0.01 x 2,420,421) = 24,205; cutoff = the 24,205-th largest |z| = 5.5246; events with |z| >= cutoff: 24,205
[CORNER4]   all train months: events 24,205, reached 5,780, share 23.8794%
[CORNER4]   same cutoff in half 1: events 7,424, reached 1,194, share 16.0830%  (half-1 baseline 31.5724%)
[CORNER4]   same cutoff in half 2: events 16,781, reached 4,586, share 27.3285%  (half-2 baseline 31.3589%)
[CORNER4] CSV written: /Users/elvisobondo/Pair_Trading/research/model/logs/corner4/size_bands.csv  (18 rows; data file, not committed)

[CORNER4] vault_loader not imported (asserted). DONE
```

## [CORNER view 5] |z| at entry for events that reached mu vs failed, in the best pairs (share > 50%) and best coins (share > 35%)

Script: research/model/diagnostics/corner5_zsplit.py (sha256 6c789e4c0ec0). Log: research/model/diagnostics/corner5_zsplit.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (split == train, label_gap == 1 dropped; same file as views 1 to 4). No minimum-event limits (user rule 2026-12-08). CSVs (data, not committed): research/model/logs/corner5/. Everything below is the log, verbatim.

```
[CORNER5] script corner5_zsplit.py sha256 6c789e4c0ec0
[CORNER5] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[CORNER5] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244

[CORNER5] no minimum-event limits anywhere (user rule 2026-12-08); counts shown, nothing cut. All train months, no halves. Size column: abs_z = |z| at entry.
[CORNER5] train events in file 2,474,872; label_gap == 1 dropped 54,451; used 2,420,421; reached 761,255; baseline share 31.4513%
[CORNER5] band edges of |z|: [0,2.5), [2.5,3), [3,4), [4,5), [5,inf)
[CORNER5] pairs in the data: 16,739; pairs with all-months share > 50% (no event minimum): 96
[CORNER5] coins in the data: 184; coins with all-months share > 35% (no event minimum; coin events = pair events containing the coin, each once per coin): 11: YZY, CC, BLAST, MEGA, FTT, COMP, MAVIA, USTC, SKY, OM, UMA

[CORNER5] PER PAIR: all 96 pairs with all-months share > 50%, sorted by share (highest first)
                  |                      | REACHED: median |z| : count per band                              | FAILED: median |z| : count per band
                  | events reached  share |          [0,2.5) [2.5,3)  [3,4)  [4,5) [5,inf) |          [0,2.5) [2.5,3)  [3,4)  [4,5) [5,inf)
     EIGEN-STABLE |      2      2 100.00% |  2.300 :      1      1      0      0      0 |    n/a :      0      0      0      0      0
         FOGO-SEI |      2      2 100.00% |  1.216 :      2      0      0      0      0 |    n/a :      0      0      0      0      0
       FOGO-HMSTR |      1      1 100.00% |  1.193 :      1      0      0      0      0 |    n/a :      0      0      0      0      0
         FOGO-TRX |      1      1 100.00% |  4.460 :      0      0      0      1      0 |    n/a :      0      0      0      0      0
         FOGO-YZY |      1      1 100.00% |  1.496 :      1      0      0      0      0 |    n/a :      0      0      0      0      0
      PYTH-STABLE |      1      1 100.00% |  2.219 :      1      0      0      0      0 |    n/a :      0      0      0      0      0
         STABLE-W |      5      4 80.00% |  2.858 :      2      0      2      0      0 |  3.627 :      0      0      1      0      0
     STABLE-TRUMP |      4      3 75.00% |  3.642 :      1      0      2      0      0 |  2.395 :      1      0      0      0      0
       STABLE-WLD |      4      3 75.00% |  3.483 :      0      0      2      1      0 |  1.784 :      1      0      0      0      0
       ICP-MORPHO |     30     21 70.00% |  1.912 :     17      3      1      0      0 |  2.704 :      4      2      1      2      0
      AAVE-STABLE |      3      2 66.67% |  2.783 :      0      2      0      0      0 |  2.566 :      0      1      0      0      0
        AR-STABLE |      3      2 66.67% |  3.063 :      0      1      1      0      0 |  3.696 :      0      0      1      0      0
      AVNT-STABLE |      3      2 66.67% |  3.306 :      0      1      0      1      0 |  2.910 :      0      1      0      0      0
        DOOD-FOGO |      3      2 66.67% |  1.930 :      2      0      0      0      0 |  2.370 :      1      0      0      0      0
      DOOD-STABLE |      3      2 66.67% |  1.772 :      2      0      0      0      0 |  2.870 :      0      1      0      0      0
        IO-STABLE |      3      2 66.67% |  1.697 :      2      0      0      0      0 |  2.329 :      1      0      0      0      0
       KAS-STABLE |      3      2 66.67% |  2.465 :      1      0      1      0      0 |  3.684 :      0      0      1      0      0
       MET-STABLE |      3      2 66.67% |  2.162 :      2      0      0      0      0 |  1.862 :      1      0      0      0      0
       STABLE-ZEN |      3      2 66.67% |  3.220 :      0      1      1      0      0 |  2.735 :      0      1      0      0      0
         MEGA-YZY |     50     32 64.00% |  2.762 :     13      9      7      2      1 |  2.170 :     11      2      4      1      0
     MEGA-VIRTUAL |     52     33 63.46% |  1.946 :     24      5      3      1      0 |  2.990 :      6      4      6      3      0
          AERO-CC |     24     15 62.50% |  2.639 :      5      8      2      0      0 |  2.790 :      4      1      4      0      0
     STABLE-TURBO |      8      5 62.50% |  3.470 :      0      2      2      1      0 |  2.605 :      1      1      1      0      0
       STABLE-XPL |      8      5 62.50% |  3.018 :      0      1      4      0      0 |  2.073 :      3      0      0      0      0
          ALGO-CC |     45     28 62.22% |  2.214 :     19      4      4      1      0 |  2.317 :     10      3      4      0      0
         ICP-USTC |     26     16 61.54% |  2.710 :      7      5      3      0      1 |  2.552 :      4      3      1      2      0
           ADA-CC |     33     20 60.61% |  2.205 :     11      3      5      1      0 |  2.377 :      8      3      2      0      0
        AERO-HYPE |     22     13 59.09% |  2.021 :     11      2      0      0      0 |  2.734 :      4      2      1      2      0
          ICP-YZY |     36     21 58.33% |  2.426 :     11      4      4      2      0 |  2.541 :      7      6      1      1      0
        AERO-USTC |     26     15 57.69% |  2.539 :      7      5      2      1      0 |  2.460 :      7      2      2      0      0
          CC-WLFI |     33     19 57.58% |  2.547 :      9      7      2      0      1 |  2.458 :      7      4      1      1      1
          CC-COMP |     40     23 57.50% |  2.052 :     18      3      1      0      1 |  2.491 :      9      4      2      2      0
         CC-ETHFI |     40     23 57.50% |  2.015 :     17      4      2      0      0 |  3.351 :      7      1      6      2      1
          YZY-ZRO |     96     55 57.29% |  2.121 :     36     14      3      0      2 |  2.753 :     14     11     10      4      2
     CHILLGUY-ICP |     28     16 57.14% |  2.122 :     11      2      3      0      0 |  2.822 :      5      1      6      0      0
       STABLE-ZRO |      7      4 57.14% |  2.252 :      2      2      0      0      0 |  2.754 :      1      1      1      0      0
        HEMI-PAXG |     71     40 56.34% |  2.212 :     24     10      4      1      1 |  2.548 :     14      7      7      2      1
         ACE-MEGA |     43     24 55.81% |  2.058 :     19      3      2      0      0 |  2.384 :     10      3      1      1      4
          SKY-YZY |     70     39 55.71% |  2.440 :     22      8      7      2      0 |  2.480 :     16     10      5      0      0
       STABLE-WCT |      9      5 55.56% |  2.470 :      3      2      0      0      0 |  1.873 :      3      0      0      1      0
         MERL-MET |     56     31 55.36% |  2.226 :     22      4      5      0      0 |  2.974 :      7      6      9      3      0
          CC-MINA |     38     21 55.26% |  2.275 :     18      1      1      1      0 |  2.669 :      4      7      5      1      0
         CC-SUSHI |     40     22 55.00% |  2.367 :     15      4      2      1      0 |  2.378 :     10      1      5      2      0
           2Z-BSV |     55     30 54.55% |  2.133 :     17      6      6      0      1 |  2.736 :      9      7      7      0      2
          CC-NEAR |     33     18 54.55% |  2.049 :     12      4      2      0      0 |  2.017 :     10      1      4      0      0
           BSV-CC |     35     19 54.29% |  2.470 :     10      4      4      1      0 |  2.398 :     11      1      2      2      0
      ICP-ZEREBRO |     24     13 54.17% |  2.571 :      6      6      0      1      0 |  2.847 :      4      3      3      1      0
         CC-HMSTR |     39     21 53.85% |  1.986 :     18      1      2      0      0 |  2.529 :      9      4      1      3      1
          ICP-SCR |     28     15 53.57% |  2.732 :      6      6      3      0      0 |  2.169 :      7      4      2      0      0
           ME-YZY |    103     55 53.40% |  2.268 :     39     11      4      1      0 |  2.776 :     19     11      9      4      5
            AR-CC |     45     24 53.33% |  2.471 :     13      4      5      2      0 |  2.375 :     12      6      3      0      0
          CC-MERL |     45     24 53.33% |  2.020 :     18      3      3      0      0 |  2.532 :      9      5      5      1      1
        GOAT-MEGA |     47     25 53.19% |  2.291 :     17      4      3      1      0 |  2.523 :     10      7      3      1      1
         MEGA-UMA |     47     25 53.19% |  2.020 :     17      2      5      1      0 |  2.903 :      7      6      7      2      0
          ICP-TRX |     32     17 53.12% |  2.584 :      8      6      3      0      0 |  2.501 :      7      5      3      0      0
            CC-OM |     49     26 53.06% |  2.637 :     10     11      4      1      0 |  2.700 :      9      5      7      2      0
        INIT-MEGA |     49     26 53.06% |  2.400 :     15      8      3      0      0 |  2.347 :     13      4      5      1      0
         MEGA-TRB |     49     26 53.06% |  2.423 :     14      4      8      0      0 |  2.543 :     11      7      1      4      0
       AERO-KAITO |     34     18 52.94% |  2.261 :     12      5      1      0      0 |  2.664 :      6      5      5      0      0
       APEX-HMSTR |     70     37 52.86% |  2.245 :     24      8      2      1      2 |  2.796 :     14      9      7      1      2
           2Z-SPX |     72     38 52.78% |  1.986 :     29      5      3      1      0 |  2.513 :     16      5     11      2      0
        MAVIA-SKY |     74     39 52.70% |  2.125 :     27      6      5      1      0 |  2.676 :     15      4      7      5      4
          KAS-YZY |     93     49 52.69% |  2.321 :     28      9     10      0      2 |  2.479 :     22      8      8      3      3
          CAKE-CC |     38     20 52.63% |  2.197 :     14      0      5      1      0 |  2.329 :     10      3      4      1      0
           CC-MET |     40     21 52.50% |  2.174 :     11      7      3      0      0 |  2.412 :     11      4      4      0      0
        CELO-MEGA |     40     21 52.50% |  2.469 :     11      8      2      0      0 |  2.639 :      7      5      5      1      1
        IOTA-MEGA |     44     23 52.27% |  2.477 :     12      7      3      1      0 |  2.577 :     10     10      1      0      0
        BLAST-ENS |    157     82 52.23% |  2.396 :     49     21      9      3      0 |  2.615 :     28     18     18      8      3
         MEGA-NEO |     48     25 52.08% |  1.918 :     16      1      7      1      0 |  2.935 :      7      6      9      1      0
         AERO-TON |     25     13 52.00% |  2.395 :      8      3      2      0      0 |  2.842 :      4      4      4      0      0
          NIL-YZY |    106     55 51.89% |  2.402 :     32      7     13      3      0 |  2.694 :     22     13     10      3      3
      MEGA-PEOPLE |     54     28 51.85% |  2.317 :     15      6      6      1      0 |  2.760 :     11      7      6      2      0
        BLAST-YGG |    172     89 51.74% |  2.261 :     53     19     14      3      0 |  2.536 :     40     17     16      3      7
          ICP-MON |     29     15 51.72% |  2.174 :     13      0      2      0      0 |  2.474 :      7      2      3      1      1
         AERO-FTT |     31     16 51.61% |  2.302 :     10      4      2      0      0 |  2.513 :      7      3      4      1      0
          APE-ICP |     31     16 51.61% |  2.159 :     10      4      1      1      0 |  3.161 :      4      3      6      2      0
          ICP-IMX |     31     16 51.61% |  2.812 :      5      7      4      0      0 |  2.807 :      7      2      4      2      0
        FTT-MAVIA |    171     88 51.46% |  2.165 :     60      9     11      8      0 |  2.901 :     29     15     21     14      4
          MET-YZY |     70     36 51.43% |  2.284 :     25      9      2      0      0 |  2.888 :     12     14      6      1      1
            2Z-CC |     35     18 51.43% |  2.611 :      8      8      0      2      0 |  2.554 :      8      5      3      0      1
           CC-TON |     39     20 51.28% |  2.042 :     14      4      2      0      0 |  2.756 :      5      7      7      0      0
         MEGA-XLM |     41     21 51.22% |  2.414 :     12      4      4      1      0 |  2.876 :      8      3      6      3      0
         CC-EIGEN |     43     22 51.16% |  2.242 :     17      3      1      1      0 |  2.370 :     13      3      4      1      0
         MEGA-STX |     45     23 51.11% |  2.093 :     13      3      6      1      0 |  2.802 :      8      6      5      3      0
         AIXBT-CC |     47     24 51.06% |  2.657 :     10      5      7      1      1 |  2.405 :     14      4      5      0      0
          MEGA-ZK |     47     24 51.06% |  2.582 :     11      6      7      0      0 |  2.632 :      8      8      4      2      1
          MAVIA-W |    190     97 51.05% |  2.286 :     62     14     14      3      4 |  2.667 :     42     21     23      3      4
         MEGA-TIA |     51     26 50.98% |  2.357 :     14      2      8      2      0 |  2.067 :     14      4      6      1      0
      BLAST-SUSHI |    155     79 50.97% |  2.515 :     38     21     17      1      2 |  2.591 :     35     16     14      8      3
         SAGA-YZY |    114     58 50.88% |  2.171 :     38     10      8      1      1 |  2.665 :     21     18     12      1      4
          MNT-YZY |    116     59 50.86% |  2.265 :     38     15      3      1      2 |  2.617 :     26     15     13      3      0
         APEX-LDO |     69     35 50.72% |  2.448 :     18      9      7      0      1 |  2.360 :     23      3      7      1      0
         IOTA-SKY |     75     38 50.67% |  2.328 :     20     12      4      2      0 |  2.440 :     21     11      3      0      2
           OP-SKY |     81     41 50.62% |  2.364 :     23     12      5      1      0 |  2.425 :     21      6      8      2      3
           IO-YZY |     95     48 50.53% |  2.365 :     29     12      5      1      1 |  2.737 :     19     14      9      2      3
      MAVIA-TURBO |    173     87 50.29% |  2.375 :     53     18     11      4      1 |  2.750 :     35     17     23      7      4

[CORNER5] PER COIN: all 11 coins with all-months share > 35%, sorted by share (highest first); a pair event counts once for each of its two coins
                  |                      | REACHED: median |z| : count per band                              | FAILED: median |z| : count per band
                  | events reached  share |          [0,2.5) [2.5,3)  [3,4)  [4,5) [5,inf) |          [0,2.5) [2.5,3)  [3,4)  [4,5) [5,inf)
              YZY | 17,458  7,097 40.65% |  2.328 :  4,246  1,487  1,010    251    103 |  2.532 :  4,991  2,451  1,912    467    540
               CC |  7,145  2,770 38.77% |  2.258 :  1,763    573    368     55     11 |  2.461 :  2,285  1,005    881    166     38
            BLAST | 27,327 10,356 37.90% |  2.320 :  6,214  2,039  1,634    352    117 |  2.602 :  7,532  4,057  3,969  1,045    368
             MEGA |  8,237  3,073 37.31% |  2.397 :  1,694    685    586     82     26 |  2.577 :  2,349  1,324  1,104    276    111
              FTT | 28,754 10,417 36.23% |  2.296 :  6,346  2,042  1,464    409    156 |  2.568 :  8,513  4,113  3,758  1,104    849
             COMP | 28,512 10,303 36.14% |  2.320 :  6,205  2,009  1,356    353    380 |  2.515 :  8,973  4,358  3,421    869    588
            MAVIA | 29,174 10,506 36.01% |  2.320 :  6,289  2,109  1,535    411    162 |  2.596 :  8,430  4,156  4,193  1,266    623
             USTC | 29,061 10,442 35.93% |  2.401 :  5,757  2,023  1,808    518    336 |  2.616 :  8,276  3,858  4,178  1,570    737
              SKY | 13,904  4,986 35.86% |  2.272 :  3,077    951    717    168     73 |  2.470 :  4,616  1,959  1,622    459    262
               OM | 27,338  9,725 35.57% |  2.314 :  5,864  1,833  1,468    356    204 |  2.530 :  8,505  4,304  3,470    833    501
              UMA | 28,478  9,968 35.00% |  2.328 :  5,860  1,873  1,491    506    238 |  2.531 :  8,945  4,161  3,843  1,059    502

[CORNER5] POOLED, the 96 pairs together (4,505 pair events)
      band |    events  reached   share | all-events share (all-events n)
   [0,2.5) |     2,399    1,461  60.90% |           36.69% (   1,262,980)
   [2.5,3) |       987      504  51.06% |           27.69% (     564,308)
     [3,4) |       810      349  43.09% |           24.25% (     453,598)
     [4,5) |       211       72  34.12% |           22.32% (      97,843)
   [5,inf) |        98       25  25.51% |           23.31% (      41,692)
 all bands |     4,505    2,411  53.52% |           31.45% (   2,420,421)
[CORNER5]   median |z|: reached 2.3012, failed 2.5878   (all used events: reached 2.3093, failed 2.5314)

[CORNER5] POOLED COINS rule: a pair event is counted ONCE if either coin is in the set of 11 coins (239,640 pair events; 5,748 of them have both coins in the set)

[CORNER5] POOLED, the 11 coins together
      band |    events  reached   share | all-events share (all-events n)
   [0,2.5) |   123,813   51,957  41.96% |           36.69% (   1,262,980)
   [2.5,3) |    52,166   17,157  32.89% |           27.69% (     564,308)
     [3,4) |    44,678   13,045  29.20% |           24.25% (     453,598)
     [4,5) |    12,254    3,367  27.48% |           22.32% (      97,843)
   [5,inf) |     6,729    1,751  26.02% |           23.31% (      41,692)
 all bands |   239,640   87,277  36.42% |           31.45% (   2,420,421)
[CORNER5]   median |z|: reached 2.3234, failed 2.5536   (all used events: reached 2.3093, failed 2.5314)
[CORNER5] CSVs written under /Users/elvisobondo/Pair_Trading/research/model/logs/corner5/ (per_pair.csv, per_coin.csv, pooled.csv; data files, not committed)

[CORNER5] vault_loader not imported (asserted). DONE
```

## [CORNER example] One real FTT-MAVIA event in dollars (explanation only, no statistics)

Script: research/model/diagnostics/corner_example_ftt_mavia.py (sha256 1476de9d221c). Log: research/model/diagnostics/corner_example_ftt_mavia.log. Inputs: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet, .../v2/pair/events.parquet (423,002,506 bytes), .../laptop/research/model/logs/fill1/mids/20250810.parquet. Everything below is the log, verbatim.
Add-on (planner, user asked 2026-12-08): the 4-hour table before entry was added at sha 1476de9d221c. Lines before the add-on are unchanged except the script sha line (first commit of this section: sha cdb12428a457, commit 6c16d40).

```
[EXAMPLE] script corner_example_ftt_mavia.py sha256 1476de9d221c
[EXAMPLE] summary s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet  local sha256 20660258d244
[EXAMPLE] geometry s3://pair-trading-hl-289869684922/master/versions/v2/pair/events.parquet  local size 423,002,506 bytes sha256 1651f71c63bb

[EXAMPLE] FTT-MAVIA events (either order): 298; train with label_gap == 0: 171
[EXAMPLE] rule: the event whose abs_z is closest to 2.0, tie -> earliest entry_time. The three closest:
           event_id 2674176  entry_time 2025-08-10 03:30:00  abs_z 2.000739  distance from 2.0 0.000739
           event_id 2674130  entry_time 2025-06-05 22:30:00  abs_z 2.005480  distance from 2.0 0.005480
           event_id 2674167  entry_time 2025-08-03 11:30:00  abs_z 1.988786  distance from 2.0 0.011214
[EXAMPLE] mid day file 20250810.parquet: s3://pair-trading-hl-289869684922/laptop/research/model/logs/fill1/mids/20250810.parquet  size 1,471,722 bytes sha256 edb510971f5f

[EXAMPLE] THE EVENT
  event_id 2674176 (build_event_id 3307760); coin A = FTT, coin B = MAVIA (stored order; spread = ln A - beta ln B - alpha)
  entry_time (bar label T) 2025-08-10 03:30:00; entry stamp t0 = T + 30 min = 2025-08-10 04:00:00 UTC
  abs_z 2.000739  (stored z +2.000739, so the spread is ABOVE its mean)
  reach_10h 1  minutes_to_mu 594

[EXAMPLE] ENTRY MIDS (dollars, stamped t0)
  FTT: $0.959700  (ln -0.041135; source ctxs (real))
  MAVIA: $0.177730  (ln -1.727490; source ctxs (real))

[EXAMPLE] GEOMETRY (frozen at entry; log units, and x100 as %, since a log change of 0.01 is about 1%)
  alpha  +0.811900  = +81.1900 %
  beta   +0.506615  (hedge ratio, no unit)
  mu     +0.000343  = +0.0343 %   (mean of the spread)
  sigma  0.010893  = 1.0893 %   (sd of the spread)
  spread at entry = ln A - beta ln B - alpha = +0.022136  = +2.2136 %
  z = (spread - mu) / sigma = (+0.022136 - +0.000343) / 0.010893 = +2.000739   stored z +2.000739   difference 0.00e+00
  gap |spread - mu| = 0.021794  = 2.1794 %   (= |z| x sigma = 2.1794 %)

[EXAMPLE] THE $300 TRADE (whole trade, both legs). Leg weights: HL-TARGET2 y_taker convention (research/model/s2_target_rules.md section 4; s2_target_build.py geometry()):
  wa = 1 / (1 + |beta|), wb = |beta| / (1 + |beta|); dir_a = -1 if z >= 0 else +1; dir_b = (+1 if z >= 0 else -1) x sign(beta); dir +1 = long
  wa 0.663740, wb 0.336260
  leg A FTT: $199.12  SHORT (sell)   (207.483524 units at $0.959700)
  leg B MAVIA: $100.88  LONG (buy)   (567.591638 units at $0.177730)

[EXAMPLE] EXIT: REACHED mu at minute 594 (the first minute with the spread back at its mean); stamp 2025-08-10 13:54:00 UTC
  path check: P[594] = -0.050837 (sign(z) x P = -0.050837); P[593] = +0.304165
  FTT: $0.915450 (source ctxs (real))  return -4.6108%  leg P&L $+9.1811
  MAVIA: $0.169220 (source ctxs (real))  return -4.7882%  leg P&L $-4.8302
  GROSS P&L total $+4.3509  (+145.03 bp of the $300)

[EXAMPLE] TAKER FEES at 4.5 bp per fill, four fills (dollars):
  entry A: $0.0896
  entry B: $0.0454
  exit A: $0.0855
  exit B: $0.0432
  fees total $0.2637
  gross $+4.3509 - fees $0.2637 = $+4.0872 after fees (+136.24 bp of the $300)
  NOT included: half-spread costs (the gap between mid and the price a market order actually pays) and funding. The mids above are mid prices, not fill prices.

[EXAMPLE] ADD-ON: THE 4 HOURS BEFORE ENTRY, every 30 min (UTC, day file 20250810; mid stamped S = 1-minute close labelled S - 1). Frozen at entry: alpha +0.811900, beta +0.506615, mu +0.000343, sigma 0.010893. z at earlier stamps uses this entry-time fit, not the z live at that stamp
  spread = ln A - beta ln B - alpha, shown as % (x100) and as z = (spread - mu) / sigma; % change is from the first stamp; src 1 ctxs / 2 G8 / 3 synthetic
  stamp (UTC)              FTT mid    MAVIA mid   FTT chg% MAVIA chg%   spread %        z  src FTT/MAVIA
  2025-08-10 00:00      0.942220     0.177870    +0.0000   +0.0000    +0.3356  +0.2766  1/1
  2025-08-10 00:30      0.944200     0.177900    +0.2101   +0.0169    +0.5369  +0.4615  1/1
  2025-08-10 01:00      0.953370     0.178570    +1.1834   +0.3935    +1.3130  +1.1739  1/1
  2025-08-10 01:30      0.954130     0.178280    +1.2640   +0.2305    +1.4750  +1.3227  1/1
  2025-08-10 02:00      0.952830     0.178070    +1.1261   +0.1124    +1.3984  +1.2523  1/1
  2025-08-10 02:30      0.956140     0.177120    +1.4774   -0.4217    +2.0162  +1.8195  1/1
  2025-08-10 03:00      0.955040     0.177110    +1.3606   -0.4273    +1.9039  +1.7164  1/1
  2025-08-10 03:30      0.953360     0.177410    +1.1823   -0.2586    +1.6421  +1.4761  1/1
  2025-08-10 04:00      0.959700     0.177730    +1.8552   -0.0787    +2.2136  +2.0007  1/1
  full 4 h (00:00 to 04:00): FTT +1.8552 %, MAVIA -0.0787 %
  last row checks: mids equal the entry mids; z +2.000739 equals the stored z +2.000739 (asserted)

[EXAMPLE] vault_loader not imported (asserted). DONE
```

## [CORNER view 6] Monthly re-pick of the top 10 coins from earlier months, scored in the next month

Script: research/model/diagnostics/corner6_repick.py (sha256 1c26dc7bd58a). Log: research/model/diagnostics/corner6_repick.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (local copy sha256 20660258d244). CSVs (data, not committed): research/model/logs/corner6/repick_months.csv, repick_picks.csv. Rule note: a coin's earlier events count only if t0 + 10 h <= the first instant of the scored month (checker ruling, look-ahead; stricter than the brief's "t0 before the start of the month"). No minimum-event limits. Everything below is the log, verbatim.

```
[CORNER6] script corner6_repick.py sha256 1c26dc7bd58a
[CORNER6] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[CORNER6] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244

[CORNER6] train events in file 2,474,872; label_gap == 1 dropped 54,451; used 2,420,421 (reached 761,255, share 31.4513%)
[CORNER6] first t0 2025-06-01 15:00:00, last t0 2025-12-20 23:30:00, midpoint 2025-09-10 19:15:00 (equals the view 2 midpoint, asserted)
[CORNER6] coin events: each pair event counts once for each of its two coins. No minimum-event limits. Small = |z| < 2.5. Pick = top 10 coins by earlier share (ties: more earlier events, then name).

[CORNER6] MONTHS (calendar months of t0, UTC)
   month |            first t0 |             last t0 |    events  reached   share | small events  reached   share
 2025-06 | 2025-06-01 15:00:00 | 2025-06-30 23:30:00 |   321,527  107,043  33.29% |      172,520   67,500  39.13%
 2025-07 | 2025-07-01 00:00:00 | 2025-07-31 23:30:00 |   268,194   81,231  30.29% |      136,480   49,267  36.10%
 2025-08 | 2025-08-01 00:00:00 | 2025-08-31 23:30:00 |   332,844  102,837  30.90% |      176,038   64,103  36.41%
 2025-09 | 2025-09-01 00:00:00 | 2025-09-30 23:30:00 |   376,080  114,224  30.37% |      195,123   70,371  36.06%
 2025-10 | 2025-10-01 00:00:00 | 2025-10-31 23:30:00 |   413,830  131,594  31.80% |      215,089   76,580  35.60%
 2025-11 | 2025-11-01 00:00:00 | 2025-11-30 23:30:00 |   429,317  137,947  32.13% |      228,723   84,870  37.11%
 2025-12 | 2025-12-01 00:00:00 | 2025-12-20 23:30:00 |   278,629   86,379  31.00% |      139,007   50,757  36.51%

[CORNER6] MONTH 2025-07: coins ranked from events whose outcome is known by 2025-07-01, t0 + 10 h <= 2025-07-01 (coins with an earlier event: 160; earlier coin-event rows 633,768)
                                   |    events  reached   share
       month baseline (all events) |   268,194   81,231  30.29%
              (a) >= 1 picked coin |    30,827    8,704  28.23%
             (c) both coins picked |       848      259  30.54%
  month small baseline (|z| < 2.5) |   136,480   49,267  36.10%
       (b) >= 1 picked coin, small |    15,946    5,497  34.47%
      (c) both coins picked, small |       452      169  37.39%
  picks (top 10 by earlier share; earlier = coin events with t0 + 10 h <= 2025-07-01; month = coin events in 2025-07):
  rank       coin | earlier events earlier share | month events month share
     1        FTT |          4,354        44.97% |        2,624      39.41%
     2      BLAST |          4,205        42.81% |        2,519      28.11%
     3        GAS |          3,698        41.10% |        3,105      27.31%
     4       COMP |          3,883        40.82% |        2,931      29.00%
     5    MOODENG |          4,100        40.59% |        3,680      31.30%
     6       PAXG |          4,274        40.01% |        3,863      23.48%
     7        ARK |          4,271        39.64% |        3,292      20.38%
     8       STRK |          3,867        39.59% |        3,225      29.74%
     9        DYM |          3,994        39.26% |        3,297      30.18%
    10       SAND |          4,012        39.13% |        3,139      26.73%

[CORNER6] MONTH 2025-08: coins ranked from events whose outcome is known by 2025-08-01, t0 + 10 h <= 2025-08-01 (coins with an earlier event: 162; earlier coin-event rows 1,175,408)
                                   |    events  reached   share
       month baseline (all events) |   332,844  102,837  30.90%
              (a) >= 1 picked coin |    40,132   13,176  32.83%
             (c) both coins picked |     1,139      365  32.05%
  month small baseline (|z| < 2.5) |   176,038   64,103  36.41%
       (b) >= 1 picked coin, small |    20,915    8,031  38.40%
      (c) both coins picked, small |       600      223  37.17%
  picks (top 10 by earlier share; earlier = coin events with t0 + 10 h <= 2025-08-01; month = coin events in 2025-08):
  rank       coin | earlier events earlier share | month events month share
     1        FTT |          7,029        43.04% |        4,525      37.94%
     2      BLAST |          6,794        37.37% |        3,870      35.45%
     3        ADA |          7,838        36.82% |        4,219      29.08%
     4    MOODENG |          7,828        36.22% |        3,923      32.83%
     5       ONDO |          7,682        35.99% |        4,225      31.55%
     6       MERL |          6,863        35.90% |        4,590      31.68%
     7       IOTA |          7,717        35.88% |        4,139      30.76%
     8        ZRO |          7,682        35.88% |        3,696      32.06%
     9       COMP |          6,785        35.65% |        4,246      35.33%
    10       ZETA |          7,283        35.60% |        3,838      31.06%

[CORNER6] MONTH 2025-09: coins ranked from events whose outcome is known by 2025-09-01, t0 + 10 h <= 2025-09-01 (coins with an earlier event: 166; earlier coin-event rows 1,832,600)
                                   |    events  reached   share
       month baseline (all events) |   376,080  114,224  30.37%
              (a) >= 1 picked coin |    43,578   14,190  32.56%
             (c) both coins picked |     1,167      398  34.10%
  month small baseline (|z| < 2.5) |   195,123   70,371  36.06%
       (b) >= 1 picked coin, small |    22,687    8,807  38.82%
      (c) both coins picked, small |       588      231  39.29%
  picks (top 10 by earlier share; earlier = coin events with t0 + 10 h <= 2025-09-01; month = coin events in 2025-09):
  rank       coin | earlier events earlier share | month events month share
     1        FTT |         11,431        41.15% |        4,268      34.40%
     2      BLAST |         10,571        36.61% |        4,573      36.96%
     3     PROMPT |         10,269        35.57% |        4,894      38.41%
     4       PAXG |         12,541        35.53% |        4,714      38.88%
     5       COMP |         11,019        35.46% |        4,552      33.88%
     6      PROVE |          2,369        35.33% |        4,230      25.79%
     7    MOODENG |         11,730        35.10% |        4,260      28.69%
     8       GOAT |         11,978        35.00% |        4,478      27.69%
     9       MERL |         11,118        34.88% |        4,270      29.32%
    10        FET |         11,030        34.74% |        4,506      30.40%

[CORNER6] MONTH 2025-10: coins ranked from events whose outcome is known by 2025-10-01, t0 + 10 h <= 2025-10-01 (coins with an earlier event: 172; earlier coin-event rows 2,584,958)
                                   |    events  reached   share
       month baseline (all events) |   413,830  131,594  31.80%
              (a) >= 1 picked coin |    47,652   15,735  33.02%
             (c) both coins picked |     1,282      432  33.70%
  month small baseline (|z| < 2.5) |   215,089   76,580  35.60%
       (b) >= 1 picked coin, small |    24,548    9,373  38.18%
      (c) both coins picked, small |       692      261  37.72%
  picks (top 10 by earlier share; earlier = coin events with t0 + 10 h <= 2025-10-01; month = coin events in 2025-10):
  rank       coin | earlier events earlier share | month events month share
     1      ASTER |            844        45.97% |        5,066      23.63%
     2        FTT |         15,775        39.16% |        5,363      36.29%
     3       AVNT |            580        37.41% |        5,138      25.44%
     4        SKY |            840        37.38% |        5,089      39.81%
     5        NIL |         15,365        36.86% |        4,931      26.49%
     6       PAXG |         17,372        36.80% |        4,817      30.70%
     7      BLAST |         15,227        36.77% |        4,703      40.42%
     8     PROMPT |         15,248        36.62% |        4,659      31.51%
     9        YZY |          4,900        35.67% |        4,585      44.19%
    10      MAVIA |         16,593        35.55% |        4,583      32.97%

[CORNER6] MONTH 2025-11: coins ranked from events whose outcome is known by 2025-11-01, t0 + 10 h <= 2025-11-01 (coins with an earlier event: 179; earlier coin-event rows 3,416,602)
                                   |    events  reached   share
       month baseline (all events) |   429,317  137,947  32.13%
              (a) >= 1 picked coin |    45,142   15,362  34.03%
             (c) both coins picked |     1,150      407  35.39%
  month small baseline (|z| < 2.5) |   228,723   84,870  37.11%
       (b) >= 1 picked coin, small |    23,811    9,278  38.97%
      (c) both coins picked, small |       578      220  38.06%
  picks (top 10 by earlier share; earlier = coin events with t0 + 10 h <= 2025-11-01; month = coin events in 2025-11):
  rank       coin | earlier events earlier share | month events month share
     1        YZY |          9,564        40.12% |        4,691      39.65%
     2        SKY |          6,045        39.09% |        4,808      35.25%
     3        FTT |         21,183        38.50% |        4,311      29.09%
     4      BLAST |         19,927        37.63% |        4,424      39.62%
     5       APEX |          4,442        36.76% |        4,841      33.30%
     6     PROMPT |         19,989        35.55% |        4,809      30.71%
     7       USTC |         21,280        35.44% |        4,518      42.78%
     8       PAXG |         22,138        35.34% |        4,213      27.23%
     9        ZEC |          3,868        35.01% |        4,664      20.09%
    10      MAVIA |         21,361        34.94% |        5,013      41.91%

[CORNER6] MONTH 2025-12: coins ranked from events whose outcome is known by 2025-12-01, t0 + 10 h <= 2025-12-01 (coins with an earlier event: 182; earlier coin-event rows 4,264,626)
                                   |    events  reached   share
       month baseline (all events) |   278,629   86,379  31.00%
              (a) >= 1 picked coin |    30,374   10,802  35.56%
             (c) both coins picked |       785      308  39.24%
  month small baseline (|z| < 2.5) |   139,007   50,757  36.51%
       (b) >= 1 picked coin, small |    15,881    6,595  41.53%
      (c) both coins picked, small |       405      176  43.46%
  picks (top 10 by earlier share; earlier = coin events with t0 + 10 h <= 2025-12-01; month = coin events in 2025-12):
  rank       coin | earlier events earlier share | month events month share
     1        YZY |         14,045        40.43% |        3,176      43.83%
     2         CC |          3,861        38.67% |        3,101      37.60%
     3      BLAST |         24,262        37.90% |        2,963      37.16%
     4        SKY |         10,796        37.25% |        3,049      30.44%
     5        FTT |         25,410        36.94% |        3,258      30.91%
     6       USTC |         25,994        36.24% |        2,991      32.03%
     7      MAVIA |         26,247        36.20% |        2,795      33.56%
     8      HMSTR |         24,964        35.39% |        3,557      31.01%
     9         OM |         24,095        35.34% |        3,136      36.86%
    10       COMP |         25,310        35.26% |        3,133      43.44%

[CORNER6] TOTAL over the scored months 2025-07 .. 2025-12 (6 months), events and reached pooled
                                   |    events  reached   share
      pooled baseline (all events) | 2,098,894  654,212  31.17%
              (a) >= 1 picked coin |   237,705   77,969  32.80%
             (c) both coins picked |     6,371    2,169  34.04%
 pooled small baseline (|z| < 2.5) | 1,090,460  395,948  36.31%
       (b) >= 1 picked coin, small |   123,788   47,581  38.44%
      (c) both coins picked, small |     3,315    1,280  38.61%

[CORNER6] CSVs written: /Users/elvisobondo/Pair_Trading/research/model/logs/corner6/repick_months.csv (7 rows), /Users/elvisobondo/Pair_Trading/research/model/logs/corner6/repick_picks.csv (60 rows); data files, not committed

[CORNER6] vault_loader not imported (asserted). DONE
```

## [CORNER tally] Running tally of the increments (rerun after each view; this section is replaced in place)

Script: research/model/diagnostics/corner_tally.py (sha256 033543d93cc2). Log: research/model/diagnostics/corner_tally.log. Input: s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet (local copy sha256 20660258d244). Rows 0-2 are checked against the 'total' row of research/model/logs/corner6/repick_months.csv (view 6). The picks use view 6's rule (t0 + 10 h <= month start, no minimum-event limits). Everything below is the log, verbatim.

```
[TALLY] script corner_tally.py sha256 033543d93cc2
[TALLY] input s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet
[TALLY] local copy /private/tmp/claude-501/s/424268604529/scratchpad/corner1_in/events_summary.parquet  size 106,215,424 bytes  sha256 20660258d244

[TALLY] train events in file 2,474,872; label_gap == 1 dropped 54,451; used 2,420,421 (reached 761,255, share 31.4513%); midpoint 2025-09-10 19:15:00 (= view 2, asserted)
[TALLY] scored months (view 6): 2025-07, 2025-08, 2025-09, 2025-10, 2025-11, 2025-12; first scored t0 2025-07-01 00:00:00, last t0 2025-12-20 23:30:00
[TALLY] picks 2025-07: FTT, BLAST, GAS, COMP, MOODENG, PAXG, ARK, STRK, DYM, SAND
[TALLY] picks 2025-08: FTT, BLAST, ADA, MOODENG, ONDO, MERL, IOTA, ZRO, COMP, ZETA
[TALLY] picks 2025-09: FTT, BLAST, PROMPT, PAXG, COMP, PROVE, MOODENG, GOAT, MERL, FET
[TALLY] picks 2025-10: ASTER, FTT, AVNT, SKY, NIL, PAXG, BLAST, PROMPT, YZY, MAVIA
[TALLY] picks 2025-11: YZY, SKY, FTT, BLAST, APEX, PROMPT, USTC, PAXG, ZEC, MAVIA
[TALLY] picks 2025-12: YZY, CC, BLAST, SKY, FTT, USTC, MAVIA, HMSTR, OM, COMP

[TALLY] STACKED TABLE over the scored months 2025-07 .. 2025-12, each row inside the rows above it; points = percentage points of share
                                     row |    events  reached   share | vs row above  vs row 0
                           0  all events | 2,098,894  654,212  31.17% |          n/a       n/a
                          1  + |z| < 2.5 | 1,090,460  395,948  36.31% |        +5.14     +5.14
   2  + >= 1 coin in that month's top 10 |   123,788   47,581  38.44% |        +2.13     +7.27
[TALLY] receipt: rows 0, 1, 2 equal the 'total' row of /Users/elvisobondo/Pair_Trading/research/model/logs/corner6/repick_months.csv (sha256 7faa35f26d89) (baseline, small baseline, (b) >= 1 picked coin small): events and reached (asserted)

[TALLY] CUTS TESTED THAT ADD LITTLE OUT OF SAMPLE (source log, lines read from it)
  PAIRS (view 2): research/model/diagnostics/corner2_stability.log (sha256 fab5ef93e59c)
    [CORNER2] Spearman rank correlation, first-half vs second-half share, comparison set (13,056 pairs): 0.0765
    [CORNER2] half 2: events 1,372,372, reached mu 430,361, baseline share 31.3589%
    [CORNER2] FIFTHS of the comparison set by first-half share (lowest fifth first); second-half baseline (all pairs, all half-2 events) = 31.3589%
     fifth  pairs  first-half share  second-half share  half-2 baseline
         5  2,611            41.49%             32.16%           31.36%

[TALLY] vault_loader not imported (asserted). DONE
```
