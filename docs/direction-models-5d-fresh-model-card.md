# Direction-models (5-day, fresh symbols) model card (Round 14, PR 14.1)

Research only. Never a buy/sell/hold recommendation. A past
out-of-sample Brier score is not a guarantee of future accuracy.

## Protocol

Pre-registered in `docs/round-14-protocol.md` §14.1 **before**
any implementation and before this evaluation ran. This card
was written before the eval ran: the feature sets, the model
definitions and the win condition were fixed first, and the
results section is filled in only after the eval script
finishes. Nothing was tuned after seeing results.

## Run

- **Run date:** 2026-12-03. **Data:** the committed 4-year
  fixture `examples/direction-5d-fresh-2026-12-03.json` — Yahoo
  daily closes, range 4y, fetched once at the Round 14 run
  date, `as_of` 2026-12-03 recorded in the fixture before the
  evaluation ran. No padding, no substitution: all six
  symbols returned 1002 closes, above the protocol minimum
  of 950.
- **Series:** 1002 closes per symbol, 2022-12-05 to
  2026-12-02 (745 out-of-sample folds per symbol, 4470
  pooled, 4290 calibrated folds — the first 30 folds per
  symbol are issued raw, before the Platt history exists).
- **Symbols:** MSFT, NVDA, AMZN, QQQ, IWM, GLD — six symbols
  never evaluated in Rounds 11–13. Three mega-cap tech
  names, two index ETFs (Nasdaq-100, Russell 2000
  small-cap), one commodity (gold). No symbol was
  substituted after seeing results.
- **Evaluation:** expanding walk-forward from 252 closes,
  5-day horizon, Brier primary, log score secondary;
  comparison via the forecast harness's
  `paired_bootstrap_ci` (2000 resamples, seed 20261130).
  Reproduce with:

```text
python3 scripts/evaluate_direction_models_5d_v2.py \
    --fixture examples/direction-5d-fresh-2026-12-03.json \
    --date 2026-12-03 --min-symbol-beats 5 \
    --protocol docs/round-14-protocol.md --protocol-section 14.1 \
    --output docs/direction-models-5d-fresh-eval-results.json
```

Determinism check: the evaluation was run twice on 2026-12-03
and the results JSON reproduced exactly on the second run
(the slow test `test_fresh_eval_script_on_committed_fixture`
re-runs the eval on the committed fixture as part of the full
suite; its output diffs identical against
`docs/direction-models-5d-fresh-eval-results.json` apart from
the recorded fixture-path string, which differs because the
test invokes the script with an absolute path). The
walk-forward uses no randomness anywhere in the fits; the
bootstrap comparison is seeded, seed 20261130. The slow test
pins the structural facts of the run.

## Feature sets

- **F5 (old, unchanged):** mom5, mom20, dist200, rsi14,
  vol30 — the 11.3 set, same definitions as
  `toolkit/direction_models_5d.py`.
- **F8 (new in 13.1, unchanged):** F5 plus mom60 (price /
  close 60 bars ago − 1), dist50 (price / 50-day mean − 1),
  vol_ratio (30-day return std / 90-day return std; 1.0
  when the 90-day std is zero — equal vols, no signal
  either way). All closes-only, no look-ahead by
  construction.

## Models

Existing, re-run on the new fixture raw + calibrated (the
comparability baseline): logistic_gd, gaussian_nb,
score_fixed (F5), logistic_regime (F5). Same
hyperparameters as 11.3/12.3; expanding Platt calibration
with `CALIBRATION_MIN_FOLDS_5D = 30`.

The two 13.1 edge holders, all on F8, raw + calibrated,
same hyperparameters as 13.1:

- **knn15:** k-nearest neighbours, k = 15, standardised
  Euclidean distance on the F8 features (standardisation
  from the training window only), probability = fraction of
  the 15 neighbours that are up. Distance ties break by
  training-row order (deterministic).
- **adaboost_stumps:** AdaBoost-lite on decision stumps, 50
  stumps, exact best-split search, P(up) = sigmoid of the
  alpha-weighted vote.
- **ensemble_mean:** simple mean of the calibrated
  probabilities of gaussian_nb (F8) and logistic_gd (F8).
  No fitted weights. Reported under the same bar
  separately, never folded into the verdict.

Implementation: `toolkit/direction_models_5d.py` (stdlib
only). The eval script
`scripts/evaluate_direction_models_5d_v2.py` now reads its
symbols from the fixture and takes `--min-symbol-beats`;
with no options it reproduces the 13.1 run exactly
(verified: re-running it on the 13.1 fixture reproduces
`docs/direction-models-5d-v2-eval-results.json` apart from
the recorded fixture-path string, which differs because
the re-run was invoked with a relative path).

## Win condition (primary, §14.1)

EDGE CONFIRMED iff knn15 AND adaboost_stumps each beat the
coin flip (0.2500) out-of-sample on the fresh-symbol
fixture with the paired-bootstrap CI excluding zero AND
beat the coin flip on at least 5 of the 6 symbols. Both
models, both conditions, or the verdict is "edge NOT
confirmed on fresh symbols" and it is published as such,
with the full per-symbol table. ensemble_mean is reported
under the same bar separately and never folded into the
verdict.

## Adaptive-overfitting caveat

Rounds 11–13 evaluated on overlapping folds of the same
three symbols. This run is the fresh-symbol test the 13.1
card asked for: none of MSFT, NVDA, AMZN, QQQ, IWM, GLD
was evaluated in Rounds 11–13, and the models and win
condition were fixed before the fixture was fetched. What
this run does NOT settle: the folds still overlap within
each fresh symbol (consecutive 5-day windows share 4 of 5
days, so the bootstrap CIs are optimistic — the
per-symbol check is the guard against that optimism), and
the models were still never run live, never logged a call,
never scored forward. A time-forward window is not
available yet: the fixture ends 2026-12-02 and only two
trading days of post-fixture data exist, so no 5-day
forward window can be scored — that is a future-round
item once a full quarter of post-fixture data exists.

## Results — EDGE CONFIRMED: knn15 and adaboost_stumps beat the coin flip on fresh symbols

Pooled across MSFT + NVDA + AMZN + QQQ + IWM + GLD (4470
folds; 4290 calibrated). Lower Brier is better; 0.25 is
the score of always forecasting 0.5. "Diff" is calibrated
− raw Brier.

| Model | Calibrated Brier | Raw Brier | Mean log (cal / raw) | Diff vs raw + 95% CI | Beats raw | vs coin flip | Bar cleared |
| --- | --- | --- | --- | --- | --- | --- | --- |
| logistic_gd | 0.2479 | 0.2509 | 0.6905 / 0.6981 | −0.0030 [−0.0055, −0.0006] | **yes** | −0.0021 [−0.0056, +0.0016] | **raw** |
| gaussian_nb | 0.2479 | 0.2636 | 0.6991 / 0.7981 | −0.0157 [−0.0197, −0.0118] | **yes** | −0.0021 [−0.0057, +0.0017] | **raw** |
| score_fixed | 0.2498 | 0.3183 | 0.6947 / 0.9174 | −0.0685 [−0.0774, −0.0598] | **yes** | −0.0002 [−0.0040, +0.0035] | **raw** |
| logistic_regime | 0.2472 | 0.2497 | 0.6890 / 0.6957 | −0.0025 [−0.0049, −0.0001] | **yes** | −0.0028 [−0.0062, +0.0009] | **raw** |
| knn15 | 0.2382 | 0.2410 | 0.6727 / 0.7076 | −0.0028 [−0.0055, −0.0003] | **yes** | −0.0118 [−0.0161, −0.0076] | **coin_flip** |
| adaboost_stumps | 0.2323 | 0.2320 | 0.6635 / 0.6702 | +0.0002 [−0.0021, +0.0025] | no | −0.0177 [−0.0217, −0.0134] | **coin_flip** |
| ensemble_mean | 0.2455 | 0.2545 | 0.6865 / 0.7117 | −0.0090 [−0.0124, −0.0057] | **yes** | −0.0045 [−0.0082, −0.0006] | **coin_flip** |

This is the forward proof the 13.1 edge needed, under
the pre-registered §14.1 win condition (both edge holders
beat the coin flip pooled with the CI excluding zero AND
on at least 5 of the 6 symbols). Both holders clear it on
all six symbols, not just five:

- **knn15 clears the coin-flip bar.** Calibrated Brier
  0.2382 vs the coin flip's 0.2500, diff −0.0118 with CI
  [−0.0161, −0.0076] entirely below zero, and it beats the
  coin flip on every symbol (MSFT 0.2497, NVDA 0.2327,
  AMZN 0.2480, QQQ 0.2375, IWM 0.2385, GLD 0.2227).
  Unlike in 13.1, it also beats its own raw probabilities
  here (diff −0.0028, CI [−0.0055, −0.0003]) — the Platt
  map helps knn15 on the fresh symbols. Its weakest cell
  is MSFT at 0.2497: it beats the coin flip by 0.0003, a
  squeak — the 5-of-6 rule would have passed even if MSFT
  had failed, and the pooled CI is what carries the
  verdict, but the MSFT margin is the thin spot in this
  run and is stated as such.
- **adaboost_stumps clears the coin-flip bar by the
  most, again.** Calibrated Brier 0.2323, diff vs the coin
  flip −0.0177 with CI [−0.0217, −0.0134] entirely below
  zero, and it beats the coin flip on every symbol (MSFT
  0.2244, NVDA 0.2357, AMZN 0.2371, QQQ 0.2284, IWM
  0.2392, GLD 0.2289). Its RAW probabilities are again
  marginally better (0.2320): calibration does not help
  adaboost (diff +0.0002, CI [−0.0021, +0.0025] — not
  significant, but the sign is the wrong way, as in
  13.1). Its worst cell is IWM at 0.2392 — a comfortable
  margin, unlike knn15's MSFT.
- **ensemble_mean clears the coin-flip bar this time.**
  Calibrated Brier 0.2455, diff vs the coin flip −0.0045
  with CI [−0.0082, −0.0006] entirely below zero, and it
  beats the coin flip on every symbol (MSFT 0.2453, NVDA
  0.2445, AMZN 0.2497, QQQ 0.2484, IWM 0.2472, GLD
  0.2379). In 13.1 it missed the bar by 0.000009 on the CI
  upper bound; on the fresh symbols it clears it. This is
  reported under the same bar separately and never folded
  into the verdict — the verdict stands on the two edge
  holders alone — but the 13.1 "ensembling no-edge members
  does not manufacture an edge" reading does not survive
  this fixture: the ensemble of the same two members
  clears the bar here. Whether that is the fresh symbols
  being easier for the logistic family or noise is not
  settled by this run.

The old models, re-run on the new fixture, behave as
before: all four beat raw but none beats the coin flip
pooled (their CIs all straddle zero). logistic_regime
(0.2472) sits essentially on the pooled base rate
(0.2471).

Per symbol (mean Brier, calibrated / raw; lower is better):

| Symbol | logistic_gd | gaussian_nb | score_fixed | logistic_regime | knn15 | adaboost_stumps | ensemble_mean | coin_flip |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT (n = 745) | 0.2505 / 0.2555 | 0.2478 / 0.2719 | 0.2516 / 0.3287 | 0.2502 / 0.2564 | 0.2497 / 0.2528 | 0.2244 / 0.2239 | 0.2453 / 0.2574 | 0.2500 |
| NVDA (n = 745) | 0.2505 / 0.2583 | 0.2472 / 0.2512 | 0.2479 / 0.3016 | 0.2506 / 0.2567 | 0.2327 / 0.2364 | 0.2357 / 0.2366 | 0.2445 / 0.2448 | 0.2500 |
| AMZN (n = 745) | 0.2505 / 0.2513 | 0.2471 / 0.2533 | 0.2552 / 0.3309 | 0.2481 / 0.2473 | 0.2480 / 0.2550 | 0.2371 / 0.2350 | 0.2497 / 0.2501 | 0.2500 |
| QQQ (n = 745) | 0.2500 / 0.2494 | 0.2515 / 0.2687 | 0.2495 / 0.3176 | 0.2489 / 0.2494 | 0.2375 / 0.2434 | 0.2284 / 0.2283 | 0.2484 / 0.2566 | 0.2500 |
| IWM (n = 745) | 0.2445 / 0.2463 | 0.2507 / 0.2630 | 0.2504 / 0.3180 | 0.2449 / 0.2463 | 0.2385 / 0.2381 | 0.2392 / 0.2396 | 0.2472 / 0.2589 | 0.2500 |
| GLD (n = 745) | 0.2414 / 0.2448 | 0.2431 / 0.2737 | 0.2440 / 0.3130 | 0.2405 / 0.2420 | 0.2227 / 0.2205 | 0.2289 / 0.2288 | 0.2379 / 0.2589 | 0.2500 |

Both edge models beat the coin flip on all six symbols.
For context, the pooled base-rate baseline is 0.2471 and
both edge models beat it (knn15 0.2382, adaboost 0.2323),
as does ensemble_mean (0.2455). The direction-rule
baseline is the base rate on all six fresh symbols: no
pre-registered direction rule exists for these symbols
(the rule lives in `toolkit/direction_rules.py` for the
7-ticker watchlist only), so the walk-forward falls back
to the base rate on every fold by design — no rule was
invented for a new symbol, and the direction-rule column
carries no independent information on this fixture. The
5-day up-rates in the test folds are high (MSFT 0.549,
NVDA 0.575, AMZN 0.546, QQQ 0.583, IWM 0.540, GLD 0.595;
pooled 0.564 — the window includes the 2023–2026 bull
market and gold's 2024–2026 run), which is why the base
rate is a strong baseline here; the edge models beat it
anyway.

Calibrated-only slice (4290 folds where calibration was
actually active; the first 30 folds per symbol are issued
raw and count for both series in the headline numbers
above):

| Model | Calibrated Brier | Raw Brier | Diff + 95% CI | Beats raw |
| --- | --- | --- | --- | --- |
| logistic_gd | 0.2470 | 0.2502 | −0.0032 [−0.0059, −0.0005] | yes |
| gaussian_nb | 0.2462 | 0.2626 | −0.0164 [−0.0208, −0.0122] | yes |
| score_fixed | 0.2493 | 0.3207 | −0.0714 [−0.0806, −0.0621] | yes |
| logistic_regime | 0.2462 | 0.2487 | −0.0026 [−0.0052, −0.0000] | yes |
| knn15 | 0.2379 | 0.2409 | −0.0030 [−0.0056, −0.0003] | yes |
| adaboost_stumps | 0.2322 | 0.2319 | +0.0003 [−0.0023, +0.0027] | no |
| ensemble_mean | 0.2445 | 0.2539 | −0.0094 [−0.0130, −0.0059] | yes |

The slice agrees with the headline verdicts in every case:
the same six models beat raw, the same one does not.
(logistic_regime's calibrated-only CI clears zero by a
rounding hair — its upper bound is −0.0000 — so its
"beats raw" is a squeak, not a margin.) The headline
numbers are scored on ALL 4470 folds, the same as the
1-day evaluation — the slice is a diagnostic, not a
second verdict.

## 11.3-window subset (comparability slice)

Folds whose origin date falls in 2024-12-02..2026-11-27
(2982 folds, 497 per symbol). These folds train on the
expanding 4y history, so they are NOT the 11.3 folds —
the slice is for comparability, not the verdict.

| Model | Calibrated Brier | Raw Brier | vs coin flip (new models) |
| --- | --- | --- | --- |
| logistic_gd | 0.2479 | 0.2492 | — |
| gaussian_nb | 0.2475 | 0.2674 | — |
| score_fixed | 0.2508 | 0.3199 | — |
| logistic_regime | 0.2472 | 0.2485 | — |
| knn15 | 0.2358 | 0.2416 | −0.0142 [−0.0189, −0.0099], beats on every symbol |
| adaboost_stumps | 0.2346 | 0.2331 | −0.0154 [−0.0195, −0.0114], beats on every symbol |
| ensemble_mean | 0.2461 | 0.2577 | −0.0039 [−0.0074, −0.0004], beats on every symbol |

Secondary bar (report only): knn15 (0.2358) and
adaboost_stumps (0.2346) both beat 12.3's gaussian_nb
calibrated 0.2407 on the overlapping window. The edge is
not a full-window artefact: both models also clear the
coin-flip bar on the 11.3 window alone, with the CI
excluding zero and every symbol beating the coin flip —
and so does ensemble_mean on this fixture.

## Calibration — the edge models are roughly honest

Reliability bins for the issued (calibrated)
probabilities, pooled 4470 folds. All three models
clearing a bar are shown (the protocol asks for bins for
any model clearing a bar).

knn15, calibrated:

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.0, 0.1) | 4 | 0.044 | 0.250 |
| [0.1, 0.2) | 12 | 0.165 | 0.250 |
| [0.2, 0.3) | 65 | 0.259 | 0.415 |
| [0.3, 0.4) | 237 | 0.361 | 0.371 |
| [0.4, 0.5) | 731 | 0.459 | 0.454 |
| [0.5, 0.6) | 1342 | 0.553 | 0.542 |
| [0.6, 0.7) | 1256 | 0.645 | 0.603 |
| [0.7, 0.8) | 620 | 0.743 | 0.700 |
| [0.8, 0.9) | 186 | 0.831 | 0.763 |
| [0.9, 1.0] | 17 | 0.938 | 0.706 |

The middle bins sit close to the diagonal (0.553 →
0.542, 0.645 → 0.603, 0.743 → 0.700) — the model's
confidence is roughly honest where most folds live. The
tails are thin and noisy (n = 4 and n = 12 at the bottom,
n = 17 at the top) and the top bin over-forecasts (0.938
→ 0.706). kNN never issues an extreme probability in
bulk: nothing below 0.2 in any number, and only 17 folds
above 0.9 — the 15-neighbour fraction caps how confident
it can get, which is part of why its Brier is good.

adaboost_stumps, calibrated:

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.0, 0.1) | 21 | 0.030 | 0.333 |
| [0.1, 0.2) | 14 | 0.171 | 0.429 |
| [0.2, 0.3) | 40 | 0.260 | 0.475 |
| [0.3, 0.4) | 214 | 0.361 | 0.341 |
| [0.4, 0.5) | 776 | 0.459 | 0.419 |
| [0.5, 0.6) | 1398 | 0.552 | 0.506 |
| [0.6, 0.7) | 1204 | 0.647 | 0.654 |
| [0.7, 0.8) | 563 | 0.739 | 0.723 |
| [0.8, 0.9) | 150 | 0.841 | 0.760 |
| [0.9, 1.0] | 90 | 0.965 | 0.844 |

The middle bins are again close to the diagonal (0.552
→ 0.506, 0.647 → 0.654, 0.739 → 0.723). The bottom bins
are small (n = 21, 14, 40) and noisy (0.030 → 0.333,
0.260 → 0.475) — the model is confident-down on a few
folds and wrong about half the time — and the top bin
over-forecasts (0.965 → 0.844, n = 90). The stump vote
saturates at the extremes, and Platt does not fully tame
it — which is consistent with calibration not helping
adaboost's Brier at all.

ensemble_mean, calibrated:

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.0, 0.1) | 3 | 0.047 | 1.000 |
| [0.1, 0.2) | 10 | 0.156 | 0.400 |
| [0.2, 0.3) | 19 | 0.251 | 0.526 |
| [0.3, 0.4) | 36 | 0.350 | 0.694 |
| [0.4, 0.5) | 234 | 0.469 | 0.500 |
| [0.5, 0.6) | 2130 | 0.556 | 0.514 |
| [0.6, 0.7) | 1507 | 0.638 | 0.598 |
| [0.7, 0.8) | 403 | 0.739 | 0.675 |
| [0.8, 0.9) | 103 | 0.845 | 0.777 |
| [0.9, 1.0] | 25 | 0.935 | 0.680 |

The bulk bins track the diagonal (0.556 → 0.514, 0.638
→ 0.598, 0.739 → 0.675). The extreme bins are tiny
(n = 3, 10, 19 at the bottom) and read as noise
(0.047 → 1.000 on 3 folds). The ensemble's probabilities
are the most compressed of the three — almost everything
lives in [0.5, 0.7) — which is why its Brier is the
worst of the three bar-clearers despite clearing the bar.

## What this means

- **The 13.1 edge survives contact with fresh symbols.**
  knn15 and adaboost_stumps beat the coin flip
  out-of-sample with the CI excluding zero on six symbols
  the programme had never evaluated, under a bar fixed
  before the fixture was fetched — and on all six, not
  just the five the win condition required. The edge is
  no longer a three-symbol result: it now holds on nine
  symbols across two fixtures (SPY/AAPL/VT + the six
  here), including a commodity (GLD, the best knn15 cell
  at 0.2227) and a small-cap index (IWM).
- **The thin spot is named, not hidden.** knn15 on MSFT
  beats the coin flip by 0.0003 (0.2497). One symbol
  flipping would not have changed the verdict under the
  5-of-6 rule, but a reader who only looks at the pooled
  number should know the MSFT cell is a squeak. adaboost
  has no such cell (worst: IWM 0.2392).
- **The ensemble result changed.** In 13.1 ensemble_mean
  missed the coin-flip bar by 0.000009; here it clears
  it outright (−0.0045, CI [−0.0082, −0.0006], 6/6).
  The 13.1 reading — averaging two no-edge members does
  not manufacture an edge — does not describe this
  fixture. The honest reading is that the ensemble clears
  the bar on these symbols and missed it by a hair on the
  13.1 symbols; it is a weaker edge than the two holders,
  and it was never part of the verdict either way.
- **Calibration is a mixed story again.** knn15's edge
  is helped by calibration this time (it beats raw, unlike
  in 13.1); adaboost's raw probabilities are still better
  than its calibrated ones. The 12.3 lesson (calibration
  fixes the probability, not the ranking) still holds —
  here the ranking improved from the models, and the
  calibration helped one of them and hurt the other by a
  rounding.
- **Caveat, as in 13.1:** consecutive 5-day windows
  overlap (4 of 5 days shared), so the bootstrap CIs are
  optimistic. The per-symbol check is the guard against
  that optimism for the coin-flip bar — and both edge
  models pass it on all six symbols. The up-rates are
  high (pooled 0.564), so the window is still a bull
  market plus a gold run, not a neutral market.
- **No claim is made from this evaluation alone.** The
  models were never run live, no calls were logged, and
  nothing here enters the track record. The next step for
  this edge is a forward test (log calls, score them),
  not a bigger claim.

## What still keeps this from being the most advanced, and why

- The edge is now confirmed on nine symbols on two
  fixtures, but it has still never been run live, never
  logged a call, never been scored forward. Until knn15 /
  adaboost_stumps survive a forward test, the edge is a
  backtest result, not a track record — and the
  time-forward re-test is still open, waiting on a full
  quarter of post-fixture data.
- The 1-day direction verdict is still "no edge", and the
  four old 5-day models are still no-edge vs the coin
  flip. The programme's direction breadth is nine symbols;
  the 5-day horizon is still the only one with an edge.
- Volatility remains the only edge with a live ledger
  behind it. Direction now has a confirmed edge on paper
  across two fixtures; the gap between paper and live is
  the next thing to close.
