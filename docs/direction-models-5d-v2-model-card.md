# Direction-models (5-day, v2) model card (Round 13, PR 13.1)

Research only. Never a buy/sell/hold recommendation. A past
out-of-sample Brier score is not a guarantee of future accuracy.

## Protocol

Pre-registered in `docs/round-13-protocol.md` §13.1 **before**
any implementation and before this evaluation ran. This card
was written before the eval ran: the feature sets, the model
definitions (including the AdaBoost probability mapping below)
and the win condition were fixed first, and the results
section is filled in only after the eval script finishes.
Nothing was tuned after seeing results.

## Run

- **Run date:** 2026-12-03. **Data:** the committed 4-year
  fixture `examples/direction-5d-4y-2026-12-03.json` — Yahoo
  daily closes, range 4y, fetched once at the Round 13 run
  date, `as_of` 2026-12-03 recorded in the fixture before the
  evaluation ran. No padding, no substitution: all three
  symbols returned 1001 closes, above the protocol minimum
  of 950.
- **Series:** 1001 closes per symbol, 2022-12-05 to
  2026-12-01 (744 out-of-sample folds per symbol, 2232
  pooled, 2142 calibrated folds — the first 30 folds per
  symbol are issued raw, before the Platt history exists).
- **Evaluation:** expanding walk-forward from 252 closes,
  5-day horizon, Brier primary, log score secondary;
  comparison via the forecast harness's
  `paired_bootstrap_ci` (2000 resamples, seed 20261130).
  Reproduce with:

```text
python3 scripts/evaluate_direction_models_5d_v2.py
```

Determinism check: the evaluation was run twice on 2026-12-03
and the results JSON reproduced byte-identically on the
second run (the walk-forward uses no randomness anywhere
in the fits; the bootstrap comparison is seeded, seed
20261130). The slow test
`test_v2_eval_script_on_committed_fixture` pins the
structural facts of the run.

## Feature sets

- **F5 (old, unchanged):** mom5, mom20, dist200, rsi14,
  vol30 — the 11.3 set, same definitions as
  `toolkit/direction_models_5d.py`.
- **F8 (new):** F5 plus mom60 (price / close 60 bars ago
  − 1), dist50 (price / 50-day mean − 1), vol_ratio
  (30-day return std / 90-day return std; 1.0 when the
  90-day std is zero — equal vols, no signal either way).
  All closes-only, no look-ahead by construction.
- score_fixed keeps the F5 weights from 11.3 (0.3, 0.5, 0.4,
  0.2, −0.2) and runs on F5 only — no new fixed weights are
  invented for F8.

## Models

Existing, re-run on the new fixture raw + calibrated (the
comparability baseline): logistic_gd, gaussian_nb,
score_fixed (F5), logistic_regime (F5). Same
hyperparameters as 11.3/12.3; expanding Platt calibration
with `CALIBRATION_MIN_FOLDS_5D = 30`.

New entries, all on F8, raw + calibrated:

- **knn15:** k-nearest neighbours, k = 15, standardised
  Euclidean distance on the F8 features (standardisation
  from the training window only), probability = fraction of
  the 15 neighbours that are up. Distance ties break by
  training-row order (deterministic).
- **adaboost_stumps:** AdaBoost-lite on decision stumps, 50
  stumps. Each stump is a single-feature threshold split on
  the raw features (a threshold split is invariant to the
  monotone per-feature standardisation). At each round the
  stump minimising the weighted error is found exactly: per
  feature the training rows are pre-sorted once, and the
  weighted error at every split between distinct values is
  swept in one pass with running class-weight sums — no
  threshold grid, no approximation. Stump weights follow
  the AdaBoost update, alpha = 0.5 * ln((1 − err) / err),
  with the error clipped to [1e-10, 0.5): a stump with
  weighted error >= 0.5 stops the boosting, and a
  zero-error stump takes the clipped alpha and stops the
  boosting (the training error is already zero — further
  identical stumps would only rescale the vote, not change
  a prediction).
- **Probability mapping for adaboost_stumps** (documented
  here before the eval runs — no 1-day AdaBoost pattern
  exists in the codebase to reuse): with h_t in {−1, +1}
  the stump votes and alpha_t the stump weights,
  F(x) = sum_t alpha_t * h_t(x) and P(up) = sigmoid(F(x)).
- **ensemble_mean:** simple mean of the calibrated
  probabilities of gaussian_nb (F8) and logistic_gd (F8).
  No fitted weights. The ensemble has no Platt fit of its
  own: its issued probability is the mean of its members'
  issued (calibrated) probabilities, and its raw
  probability is the mean of its members' raw
  probabilities, so its calibration is inherited from its
  members.

Implementation: `toolkit/direction_models_5d.py` (stdlib
only), reusing `platt_calibrate` /
`calibrated_probability` from `toolkit/predictive.py` and
`paired_bootstrap_ci` from `toolkit/forecast_harness.py`.
The walk-forward machinery is generalised to feature sets
(`feature_set="F5"/"F8"`, `models=...`) instead of
duplicated; `walk_forward_direction_5d_v2` runs F5 + F8 in
one result. The old defaults (F5 + the four 11.3 models)
reproduce 11.3/12.3 exactly — the existing 11.3/12.3 tests
still pass unchanged.

## Win condition (primary)

A NEW model (knn15, adaboost_stumps, or ensemble_mean)
beats the coin flip (0.2500) out-of-sample on the full
extended window with the paired-bootstrap CI excluding
zero AND beats the coin flip on every symbol. Both
conditions, or the verdict is "no edge" and it is published
as such. Beating raw calibration is NOT beating the coin
flip: the two bars are reported separately for every model.

## Secondary bar (report only, not required)

Beat 12.3's best calibrated entry on the overlapping window
(gaussian_nb calibrated 0.2407 on the 11.3 window,
2024-12-02..2026-11-27). Reported, never presented as the
win. The 11.3-window subset is a comparability slice only:
its folds train on the expanding 4y history, so they are
NOT the 11.3 folds.

## Adaptive-overfitting caveat

Rounds 11–13 evaluate on overlapping folds of the same
symbols. The 13.1 fixture extends to 4 years, so most folds
were never evaluated in 11.3/12.3, and the 11.3-window
numbers are reported separately as a slice — but the
verdict is on the full extended window, and even that
window shares symbols with the earlier rounds. A win here
would still be a win on symbols the programme has already
looked at three times. Treat any edge as provisional until
it survives a fresh symbol set or a live forward test.

## Results — EDGE: knn15 and adaboost_stumps beat the coin flip

Pooled across SPY + AAPL + VT (2232 folds; 2142 calibrated).
Lower Brier is better; 0.25 is the score of always
forecasting 0.5. "Diff" is calibrated − raw Brier.

| Model | Calibrated Brier | Raw Brier | Mean log (cal / raw) | Diff vs raw + 95% CI | Beats raw | vs coin flip | Bar cleared |
| --- | --- | --- | --- | --- | --- | --- | --- |
| logistic_gd | 0.2464 | 0.2483 | 0.6868 / 0.6941 | −0.0020 [−0.0053, +0.0016] | no | −0.0036 [−0.0090, +0.0013] | **neither** |
| gaussian_nb | 0.2450 | 0.2574 | 0.7044 / 0.8209 | −0.0125 [−0.0182, −0.0068] | **yes** | −0.0050 [−0.0112, +0.0010] | **raw** |
| score_fixed | 0.2486 | 0.3105 | 0.6940 / 0.8979 | −0.0620 [−0.0733, −0.0499] | **yes** | −0.0014 [−0.0077, +0.0044] | **raw** |
| logistic_regime | 0.2462 | 0.2488 | 0.6864 / 0.6950 | −0.0026 [−0.0060, +0.0008] | no | −0.0038 [−0.0091, +0.0011] | **neither** |
| knn15 | 0.2336 | 0.2364 | 0.6609 / 0.7008 | −0.0028 [−0.0071, +0.0014] | no | −0.0164 [−0.0221, −0.0105] | **coin_flip** |
| adaboost_stumps | 0.2314 | 0.2297 | 0.6642 / 0.6642 | +0.0016 [−0.0017, +0.0048] | no | −0.0186 [−0.0248, −0.0123] | **coin_flip** |
| ensemble_mean | 0.2445 | 0.2513 | 0.6844 / 0.7095 | −0.0068 [−0.0117, −0.0020] | **yes** | −0.0055 [−0.0112, +0.0000] | **raw** |

This is the first direction edge in the programme, under
the pre-registered §13.1 win condition (a NEW model beats
the coin flip pooled with the CI excluding zero AND on
every symbol). Two of the three new models clear it:

- **knn15 clears the coin-flip bar.** Calibrated Brier
  0.2336 vs the coin flip's 0.2500, diff −0.0164 with CI
  [−0.0221, −0.0105] entirely below zero, and it beats the
  coin flip on every symbol (SPY 0.2298, AAPL 0.2377, VT
  0.2335). It does NOT beat its own raw probabilities
  (diff −0.0028, CI [−0.0071, +0.0014] straddles zero) —
  the edge is in the raw kNN probabilities themselves,
  not in the calibration. Its log score improves with
  calibration (0.6609 vs 0.7008) even though Brier does
  not clear the bar.
- **adaboost_stumps clears the coin-flip bar by the
  most.** Calibrated Brier 0.2314, diff vs the coin flip
  −0.0186 with CI [−0.0248, −0.0123] entirely below zero,
  and it beats the coin flip on every symbol (SPY 0.2265,
  AAPL 0.2301, VT 0.2376). Its RAW probabilities are even
  better (0.2297, the best single entry in the whole
  evaluation): calibration slightly HURTS adaboost (diff
  +0.0016, CI [−0.0017, +0.0048] — not significant, but
  the sign is the wrong way). The Platt map barely moves
  its log score (0.6642 calibrated vs 0.6642 raw).
- **ensemble_mean misses the coin-flip bar by 0.000009.**
  Diff vs the coin flip −0.0055 with CI [−0.0112,
  +0.000009] — the upper bound is above zero by nine
  millionths, so the bar is not cleared. That is a miss,
  not a win; no rounding turns it into one. It does beat
  raw (diff −0.0068, CI [−0.0117, −0.0020]), so its bar
  is `raw`. The ensemble of two no-edge members is itself
  no-edge vs the coin flip — averaging two calibrated
  logistic-family probabilities does not inherit the
  neighbours' or the stumps' signal.

The old models, re-run on the new fixture, behave as
before: gaussian_nb (0.2450) and score_fixed (0.2486)
beat raw but not the coin flip; logistic_gd (0.2464) and
logistic_regime (0.2462) clear neither bar. The old
verdicts are not overturned by the longer window — the
new models are what changed, not the old ones.

Per symbol (mean Brier, calibrated / raw; lower is better):

| Symbol | logistic_gd | gaussian_nb | score_fixed | logistic_regime | knn15 | adaboost_stumps | ensemble_mean | coin_flip |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPY (n = 744) | 0.2455 / 0.2473 | 0.2439 / 0.2557 | 0.2448 / 0.3065 | 0.2454 / 0.2475 | 0.2298 / 0.2331 | 0.2265 / 0.2218 | 0.2435 / 0.2497 | 0.2500 |
| AAPL (n = 744) | 0.2485 / 0.2510 | 0.2460 / 0.2580 | 0.2549 / 0.3195 | 0.2483 / 0.2514 | 0.2377 / 0.2388 | 0.2301 / 0.2299 | 0.2447 / 0.2495 | 0.2500 |
| VT (n = 744) | 0.2452 / 0.2467 | 0.2450 / 0.2586 | 0.2460 / 0.3056 | 0.2449 / 0.2474 | 0.2335 / 0.2372 | 0.2376 / 0.2375 | 0.2454 / 0.2547 | 0.2500 |

Both edge models beat the coin flip on all three symbols
by a clear margin (worst cell: adaboost on VT, 0.2376;
knn15 on AAPL, 0.2377). For context, the pooled
base-rate baseline is 0.2438 and the direction-rule
baseline is 0.2935 — both edge models also beat the
base rate pooled (knn15 0.2336, adaboost 0.2314), and
every model beats the direction rule. The 5-day up-rates
in the test folds are high (SPY 0.598, AAPL 0.558, VT
0.600 — the window includes the 2023–2026 bull market),
which is why the base rate is a strong baseline here;
the edge models beat it anyway.

Calibrated-only slice (2142 folds where calibration was
actually active; the first 30 folds per symbol are issued
raw and count for both series in the headline numbers
above):

| Model | Calibrated Brier | Raw Brier | Diff + 95% CI | Beats raw |
| --- | --- | --- | --- | --- |
| logistic_gd | 0.2451 | 0.2472 | −0.0020 [−0.0056, +0.0016] | no |
| gaussian_nb | 0.2435 | 0.2565 | −0.0130 [−0.0190, −0.0072] | yes |
| score_fixed | 0.2460 | 0.3106 | −0.0646 [−0.0765, −0.0527] | yes |
| logistic_regime | 0.2450 | 0.2477 | −0.0027 [−0.0064, +0.0008] | no |
| knn15 | 0.2328 | 0.2357 | −0.0029 [−0.0075, +0.0019] | no |
| adaboost_stumps | 0.2287 | 0.2270 | +0.0017 [−0.0017, +0.0050] | no |
| ensemble_mean | 0.2432 | 0.2503 | −0.0071 [−0.0123, −0.0019] | yes |

The slice agrees with the headline verdicts in every case:
the same three models beat raw, the same four do not.
The headline numbers are scored on ALL 2232 folds, the
same as the 1-day evaluation — the slice is a diagnostic,
not a second verdict.

## 11.3-window subset (comparability slice)

Folds whose origin date falls in 2024-12-02..2026-11-27
(1488 folds, 496 per symbol). These folds train on the
expanding 4y history, so they are NOT the 11.3 folds —
the slice is for comparability, not the verdict.

| Model | Calibrated Brier | Raw Brier | vs coin flip (new models) |
| --- | --- | --- | --- |
| logistic_gd | 0.2474 | 0.2500 | — |
| gaussian_nb | 0.2463 | 0.2578 | — |
| score_fixed | 0.2502 | 0.3130 | — |
| logistic_regime | 0.2476 | 0.2501 | — |
| knn15 | 0.2319 | 0.2338 | −0.0181 [−0.0242, −0.0121], beats on every symbol |
| adaboost_stumps | 0.2335 | 0.2322 | −0.0165 [−0.0218, −0.0104], beats on every symbol |
| ensemble_mean | 0.2468 | 0.2523 | −0.0032 [−0.0083, +0.0023], does not beat |

Secondary bar (report only): knn15 (0.2319) and
adaboost_stumps (0.2335) both beat 12.3's gaussian_nb
calibrated 0.2407 on the overlapping window. The edge is
not a full-window artefact: both models also clear the
coin-flip bar on the 11.3 window alone, with the CI
excluding zero and every symbol beating the coin flip.

## Calibration — the edge models are roughly honest

Reliability bins for the issued (calibrated)
probabilities, pooled 2232 folds. Only the two models
clearing a bar are shown (the protocol asks for bins for
any model clearing a bar).

knn15, calibrated:

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.0, 0.1) | 0 | — | — |
| [0.1, 0.2) | 0 | — | — |
| [0.2, 0.3) | 21 | 0.271 | 0.333 |
| [0.3, 0.4) | 101 | 0.360 | 0.317 |
| [0.4, 0.5) | 253 | 0.457 | 0.466 |
| [0.5, 0.6) | 556 | 0.555 | 0.534 |
| [0.6, 0.7) | 996 | 0.648 | 0.648 |
| [0.7, 0.8) | 268 | 0.731 | 0.690 |
| [0.8, 0.9) | 29 | 0.816 | 0.552 |
| [0.9, 1.0] | 8 | 0.933 | 0.750 |

The middle bins sit close to the diagonal (0.555 →
0.534, 0.648 → 0.648 exactly, 0.731 → 0.690) — the
model's confidence is roughly honest where most folds
live. The tails are thin and noisy (n = 29 and n = 8 at
the top, n = 21 at the bottom) and the top bin
over-forecasts (0.816 → 0.552). kNN never issues an
extreme probability: nothing below 0.2, nothing above
0.94 — the 15-neighbour fraction caps how confident it
can get, which is part of why its Brier is good.

adaboost_stumps, calibrated:

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.0, 0.1) | 16 | 0.056 | 0.500 |
| [0.1, 0.2) | 24 | 0.164 | 0.167 |
| [0.2, 0.3) | 21 | 0.253 | 0.476 |
| [0.3, 0.4) | 74 | 0.361 | 0.324 |
| [0.4, 0.5) | 294 | 0.457 | 0.432 |
| [0.5, 0.6) | 666 | 0.554 | 0.562 |
| [0.6, 0.7) | 725 | 0.646 | 0.622 |
| [0.7, 0.8) | 354 | 0.743 | 0.751 |
| [0.8, 0.9) | 24 | 0.824 | 0.750 |
| [0.9, 1.0] | 34 | 0.963 | 0.706 |

The middle bins are again close to the diagonal (0.554
→ 0.562, 0.646 → 0.622, 0.743 → 0.751). The bottom bin
is small (n = 16) and reads 0.056 → 0.500 — the model
is confident-down on 16 folds and wrong half the time —
and the top bin over-forecasts (0.963 → 0.706, n = 34).
The stump vote saturates at the extremes, and Platt
does not fully tame it — which is consistent with
calibration not helping adaboost's Brier at all.

## What this means

- **Direction has an edge now, on the 5-day horizon,
  for two new model families — and only for them.**
  knn15 and adaboost_stumps beat the coin flip
  out-of-sample with the CI excluding zero and on every
  symbol, under a bar fixed before the eval ran. The
  11.3/12.3 verdict ("no edge") is overturned for the
  5-day target by the F8 feature set plus these two
  model families. The 1-day verdict is untouched: this
  PR says nothing about the 1-day target.
- **The edge is local, not general.** kNN looks at the
  15 most similar past 8-feature days; AdaBoost finds
  threshold splits. Both exploit short-horizon
  persistence the linear and naive-Bayes models miss.
  Whether that is momentum structure or a 4-year
  bull-market artefact is not settled by this eval: the
  window's up-rates are high (pooled 0.585), and both
  models also clear the bar on the 11.3 window alone,
  which helps, but neither fact is a forward test.
- **Calibration is not the story this time.** knn15's
  edge is in its raw probabilities; adaboost's raw
  probabilities are better than its calibrated ones.
  The 12.3 lesson (calibration fixes the probability,
  not the ranking) still holds — here the ranking itself
  improved, and it came from the models, not the Platt
  map.
- **ensemble_mean is the cautionary tale.** Averaging
  two calibrated logistic-family probabilities gives a
  model that beats raw and misses the coin flip by
  0.000009 on the CI. Ensembling no-edge members does
  not manufacture an edge.
- **No claim is made from this evaluation alone.** The
  models were never run live, no calls were logged, and
  nothing here enters the track record. The next step
  for this edge is a forward test (log calls, score
  them), not a bigger claim.
- **Caveat, as in 11.3:** consecutive 5-day windows
  overlap (4 of 5 days shared), so the bootstrap CIs
  are optimistic. The per-symbol check is the guard
  against that optimism for the coin-flip bar — and
  both edge models pass it on all three symbols by a
  clear margin, not a squeak. The adaptive-overfitting
  caveat above still applies: these are the same three
  symbols the programme has evaluated three times now.

## What still keeps this from being the most advanced, and why

- The edge is two models on three symbols on one
  horizon, found on overlapping folds of symbols the
  programme has already looked at three times. It has
  never been run live, never logged a call, never been
  scored forward. Until knn15 / adaboost_stumps survive
  a forward test (or a fresh symbol set), the edge is
  provisional — a backtest result, not a track record.
- The 1-day direction verdict is still "no edge", and
  the ensemble of the old model family is still
  no-edge. The programme's breadth is still three
  symbols for direction; a fourth filer (13.2) and the
  two UNKNOWNs (13.3) are still open.
- Volatility remains the only edge with a live ledger
  behind it. Direction now has an edge on paper; the
  gap between paper and live is the next thing to close.
