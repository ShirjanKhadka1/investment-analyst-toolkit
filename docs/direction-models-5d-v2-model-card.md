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

## Results

Results pending — this card was written before the eval
ran. The eval results JSON
(`docs/direction-models-5d-v2-eval-results.json`) is the
source of truth for the numbers below once the eval
finishes; this section is filled in from it, not from
memory.

<!-- RESULTS: to be filled after scripts/evaluate_direction_models_5d_v2.py runs -->

## What still keeps this from being the most advanced, and why

To be written with the results. The standing gap before
this PR: direction is "no edge" on both horizons, raw and
calibrated, and volatility remains the programme's one
edge.
