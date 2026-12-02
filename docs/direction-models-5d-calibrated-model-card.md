# Direction-models (5-day, calibrated) model card (Round 12, PR 12.3)

Research only. Never a buy/sell/hold recommendation. A past
out-of-sample Brier score is not a guarantee of future accuracy.

## Protocol

Pre-registered in `docs/round-12-protocol.md` §12.3 **before**
any implementation and before this evaluation ran: the same
fixture/window as 11.3 (SPY / AAPL / VT daily closes from
Yahoo, range 2y, 499 closes per symbol, 2024-12-02 to
2026-11-27, 242 out-of-sample folds per symbol, 726 pooled),
expanding walk-forward from 252 closes, the same four 11.3
models with expanding Platt (logistic) calibration — the 8.2
pattern, reused, not re-invented: the Platt fit uses ONLY past
walk-forward folds, once >= 30 past folds exist
(`CALIBRATION_MIN_FOLDS_5D = 30`, fixed before the eval ran),
never the evaluated fold. Brier primary, log score secondary,
calibrated vs raw, out-of-sample; comparison via the forecast
harness's `paired_bootstrap_ci` (2000 resamples, seed
20261130 — the same settings as the 11.3 comparison).
Win condition: calibrated Brier beats raw Brier out-of-sample
with the bootstrap CI excluding zero. Nothing was tuned after
seeing results: the calibration window (30 past folds) was
fixed before the eval ran and is recorded here, not chosen
from the results. Reproduce with:

```text
python3 scripts/evaluate_direction_models_5d_calibrated.py
```

Determinism check: the evaluation was run twice on 2026-12-02
and the pooled numbers reproduced exactly on the second run
(the slow test `test_calibrated_eval_script_on_committed_fixture`
pins this).

## Two bars, stated separately

Beating raw calibration is NOT beating the coin flip. The
11.3 verdict (no edge vs coin flip, coin-flip Brier 0.2500)
stands unless the calibrated variant ALSO beats 0.2500
out-of-sample with its CI excluding zero AND beats the coin
flip on every symbol. Each model below is labelled with
exactly which bar it clears: `raw` (beats raw calibration
only), `coin_flip` (beats raw AND the coin flip), or `neither`.

## Run

- **Run date:** 2026-12-02. **Data:** the committed 11.3
  fixture `examples/direction-5d-2026-11-30.json` — no new
  fetch, no new data. The 11.3 evaluation and its results are
  untouched: `walk_forward_direction_5d` still issues raw
  probabilities by default, and the calibrated variant runs
  alongside it with `calibrate=True`.
- **Series:** 499 closes per symbol, 2024-12-02 to 2026-11-27
  (242 out-of-sample folds per symbol, 726 pooled, 636
  calibrated folds — the first 30 folds per symbol are issued
  raw, before the Platt history exists). 5-day up-rates in the
  test folds: SPY 0.500, AAPL 0.566, VT 0.533 (pooled 0.533).
- **Models tried:** the same 4 entries as 11.3 (logistic
  gradient-descent, lr 0.10 / 200 epochs / L2 0.01; Gaussian
  naive Bayes; fixed-weight score with the 8.2 per-feature
  weights mapped onto the 5-day feature set;
  regime-conditioned logistic with the high-volatility
  indicator, window 20), each now issued calibrated as well as
  raw.
- **Implementation:** `toolkit/direction_models_5d.py` (stdlib
  only), reusing `platt_calibrate` /
  `calibrated_probability` from `toolkit/predictive.py` and
  `paired_bootstrap_ci` from `toolkit/forecast_harness.py`
  (reused, not reimplemented). The 1-day module
  `toolkit/direction_models.py` is untouched.

## Results — two models beat raw, none beats the coin flip

Pooled across SPY + AAPL + VT (726 folds; 636 calibrated).
Lower Brier is better; 0.25 is the score of always
forecasting 0.5. "Diff" is calibrated − raw Brier.

| Model | Calibrated Brier | Raw Brier | Mean log (cal / raw) | Diff vs raw + 95% CI | Beats raw | vs coin flip | Bar cleared |
| --- | --- | --- | --- | --- | --- | --- | --- |
| logistic_gd | 0.2474 | 0.2567 | 0.7095 / 0.7179 | −0.0093 [−0.0190, +0.0006] | no | −0.0026 [−0.0147, +0.0098] | **neither** |
| gaussian_nb | 0.2407 | 0.2591 | 0.6881 / 0.9541 | −0.0184 [−0.0294, −0.0076] | **yes** | −0.0093 [−0.0220, +0.0037] | **raw** |
| score_fixed | 0.2641 | 0.3164 | 0.7236 / 0.9034 | −0.0523 [−0.0724, −0.0324] | **yes** | +0.0141 [+0.0033, +0.0250] | **raw** |
| logistic_regime | 0.2506 | 0.2584 | 0.7058 / 0.7223 | −0.0078 [−0.0174, +0.0020] | no | +0.0006 [−0.0105, +0.0121] | **neither** |

Calibration helps everywhere on Brier (all four diffs are
negative) and on log score (all four improve), but only two
of the four clear the protocol bar:

- **gaussian_nb clears the raw bar.** Calibrated Brier 0.2407
  vs raw 0.2591, diff −0.0184 with CI [−0.0294, −0.0076]
  entirely below zero. Its log score improves dramatically
  (0.6881 vs 0.9541): calibration tames the NB overconfidence
  the 11.3 card flagged (confidently wrong on correlated
  features). But it does NOT clear the coin-flip bar: the CI
  vs the coin flip is [−0.0220, +0.0037] — it straddles zero —
  and it fails the per-symbol check on VT (calibrated 0.2546
  there, above 0.2500). Its pooled calibrated Brier is below
  0.25, which is not the same as beating the coin flip: the
  interval and the per-symbol check both block the claim.
- **score_fixed clears the raw bar by the most** (diff
  −0.0523, CI [−0.0724, −0.0324]) — calibration rescues the
  fixed-weight score from its raw 0.3164, exactly as Platt
  did for the 8.2 score (raw 0.3348 → 0.2636). But the
  rescued score (0.2641) is still WORSE than the coin flip,
  significantly so: diff +0.0141 with CI [+0.0033, +0.0250]
  entirely above zero. A big calibration win on a model with
  no signal is still no signal.
- **logistic_gd misses the raw bar by 0.0006.** Diff −0.0093,
  CI [−0.0190, +0.0006] — the upper end just crosses zero.
  That is a miss, not a win; no rounding or re-seeding turns
  it into one. Its calibrated Brier (0.2474) is below 0.25
  pooled, but the CI vs the coin flip ([−0.0147, +0.0098])
  straddles zero and it loses to the coin flip on AAPL
  (0.2590), so the coin-flip bar is not cleared either.
- **logistic_regime misses both bars.** Diff −0.0078, CI
  [−0.0174, +0.0020]; vs the coin flip +0.0006, CI
  [−0.0105, +0.0121]. Regime conditioning adds nothing on
  the 5-day target, calibrated or raw.

Per symbol (mean Brier, calibrated / raw; lower is better):

| Symbol | logistic_gd | gaussian_nb | score_fixed | logistic_regime | coin_flip |
| --- | --- | --- | --- | --- | --- |
| SPY (n = 242) | 0.2408 / 0.2651 | 0.2347 / 0.2714 | 0.2745 / 0.3078 | 0.2433 / 0.2651 | 0.2500 |
| AAPL (n = 242) | 0.2590 / 0.2440 | 0.2329 / 0.2367 | 0.2563 / 0.3306 | 0.2611 / 0.2456 | 0.2500 |
| VT (n = 242) | 0.2424 / 0.2608 | 0.2546 / 0.2694 | 0.2613 / 0.3107 | 0.2475 / 0.2645 | 0.2500 |

Calibration improves Brier on 11 of the 12 symbol/model
cells — the exception is AAPL for the two logistic models
(logistic_gd 0.2590 vs raw 0.2440; logistic_regime 0.2611 vs
raw 0.2456), the one symbol where the raw models had any
signal in 11.3. On AAPL the raw logistic was already the
best entry and calibration pulls it back toward the base
rate, which costs Brier there. The calibrated gaussian_nb is
the best entry on SPY (0.2347) and AAPL (0.2329) but still
loses to the coin flip on VT (0.2546) — the per-symbol check
is what blocks the pooled coin-flip claim that its 0.2407
would otherwise suggest.

Calibrated-only slice (636 folds where calibration was
actually active; the first 30 folds per symbol are issued
raw and count for both series in the headline numbers above):

| Model | Calibrated Brier | Raw Brier | Diff + 95% CI | Beats raw |
| --- | --- | --- | --- | --- |
| logistic_gd | 0.2509 | 0.2614 | −0.0106 [−0.0223, +0.0003] | no |
| gaussian_nb | 0.2465 | 0.2675 | −0.0210 [−0.0340, −0.0086] | yes |
| score_fixed | 0.2657 | 0.3254 | −0.0597 [−0.0825, −0.0373] | yes |
| logistic_regime | 0.2546 | 0.2635 | −0.0089 [−0.0202, +0.0021] | no |

The slice agrees with the headline verdicts in every case:
the same two models beat raw, the same two do not. The
headline numbers are scored on ALL 726 folds, the same as
the 1-day evaluation — the slice is a diagnostic, not a
second verdict.

## Calibration — the over-forecasting is mostly fixed

Reliability bins for the calibrated probabilities, pooled
726 folds (compare with the 11.3 card's raw bins):

logistic_gd, calibrated:

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.0, 0.1) | 31 | 0.029 | 0.258 |
| [0.1, 0.2) | 15 | 0.143 | 0.400 |
| [0.2, 0.3) | 24 | 0.257 | 0.458 |
| [0.3, 0.4) | 29 | 0.352 | 0.448 |
| [0.4, 0.5) | 163 | 0.462 | 0.479 |
| [0.5, 0.6) | 269 | 0.551 | 0.532 |
| [0.6, 0.7) | 109 | 0.620 | 0.606 |
| [0.7, 0.8) | 31 | 0.744 | 0.710 |
| [0.8, 0.9) | 31 | 0.839 | 0.677 |
| [0.9, 1.0] | 24 | 0.952 | 0.792 |

The systematic over-forecasting of up moves is largely
gone: the middle bins now sit close to the diagonal (0.551
→ 0.532, 0.620 → 0.606, 0.744 → 0.710), where the raw model
read 0.551 → 0.439, 0.650 → 0.564, 0.738 → 0.562. The top
bins still over-forecast (0.952 → 0.792) and the bottom bin
under-forecasts (0.029 → 0.258, n = 31) — calibration
shrinks the extremes toward the base rate but the model
still cannot separate the tails. gaussian_nb shows the same
pattern, better: 0.559 → 0.520, 0.646 → 0.655, 0.963 →
0.833. score_fixed improves overall but its bins still
invert at the low end (0.249 → 0.548, 0.362 → 0.633):
calibration rescales its output, it does not give the
fixed-weight score a signal it never had.

## What this means

- **Calibration is a real, partial win — and only a partial
  one.** Two models now beat their own raw probabilities
  out-of-sample with the CI excluding zero, which is the
  protocol win condition for this PR. But no model beats the
  coin flip, so the 11.3 verdict stands: **direction is "no
  edge" on both horizons**, 1-day and 5-day, raw and
  calibrated. The honest prior for any future direction work
  is still that it fails too.
- **The gap between the two bars is the story.** gaussian_nb
  calibrated (0.2407) sits below 0.25 pooled yet cannot beat
  the coin flip: the CI straddles zero and VT fails. A
  sub-0.25 pooled Brier is not an edge — the interval and
  the per-symbol check exist precisely to stop that claim,
  and here they both bite.
- **Calibration fixes the probability, not the ranking.**
  The models' accuracy at 0.5 is unchanged by a monotone
  Platt map in substance, and the ranking of folds barely
  moves: what calibration buys is honest probabilities, not
  foresight. The one real edge remains volatility (Round
  7.2).
- **No claim is made from this evaluation alone.** The models
  were never run live, no calls were logged, and nothing here
  enters the track record.
- **Caveat, as in 11.3:** consecutive 5-day windows overlap
  (4 of 5 days shared), so the bootstrap CIs are optimistic.
  The per-symbol check is the guard against that optimism
  for the coin-flip bar; the raw bar has no per-symbol
  condition in the protocol, so the two raw-bar wins should
  be read as calibration wins, not as evidence of direction
  signal.
