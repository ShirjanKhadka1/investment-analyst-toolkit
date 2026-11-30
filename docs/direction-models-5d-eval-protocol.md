# Direction-models (5-day) evaluation protocol (Round 11, PR 11.3) — PRE-REGISTERED

Written 2026-11-30, **before any 5-day evaluation was run and
before the 5-day data fixture was fetched**. This protocol fixes
the universe, target, models, parameters, features, baselines,
splits, scoring and decision rule in advance. No parameter is
tuned after seeing results; if the results are bad, the bad
result is published as "no edge", not re-tuned away. Model rules
(MASTER-ROADMAP.md): a model must beat its baseline out of
sample or be labelled "no edge".

This is a DIFFERENT target from the failed 1-day evaluation
(Round 8.2), not a re-tune of it: 1-day direction is "no edge"
(all six 8.2 entries lose to a coin flip on SPY/AAPL/VT; best
entry logistic_regime Brier 0.2549 vs coin flip 0.2500, CI
entirely above zero). The 5-day target tests whether momentum
persists over weeks, as the literature claims — if it does not,
the verdict is "no edge" here too, published with the exact
numbers.

## Pre-registered summary (everything fixed before the first run)

- **Target: 5-trading-day-ahead direction** — P(up over the
  next 5 trading days) for **SPY / AAPL / VT**. At origin `t`
  the model forecasts the probability that close `t+5` is above
  close `t`.
- **Models tried: 4 entries, no parameter search** — logistic
  gradient-descent (same hyperparams as 8.2), Gaussian naive
  Bayes, fixed-weight score (same per-feature weights as 8.2,
  mapped onto the 5-day feature set — see Models), and one
  regime-conditioned logistic variant (logistic + high-volatility
  indicator). No ensembles, no Platt calibration (see
  Calibration): the 5-day eval issues the models' raw
  probabilities, deliberately — the 8.2 card shows Platt
  calibration hurt logistic_gd and logistic_regime on the
  1-day target, so the 5-day test is run without it.
- **Features (5 + regime indicator, fixed):** mom5, mom20,
  dist200, rsi14-scaled, vol30 — all computed from closes only,
  each feature at bar `i` using closes up to `i` only — plus a
  high-volatility indicator used ONLY by the regime-conditioned
  model.
- **Primary score: Brier score** on the probability of an up
  move over 5 days. Secondary: log score (probabilities clipped
  to [1e-6, 1-1e-6]). Accuracy at 0.5 is reported and is part
  of the verdict rule (see Decision rule) — the 5-day windows
  overlap, so the bootstrap CI is optimistic and the verdict
  needs the extra checks.
- **Baselines (fixed):** 50% coin-flip, train-window base rate
  of 5-day up-moves, and the pre-registered direction rules
  (`sma50_trend` + `mom20_sign` for SPY, AAPL, VT) mapped to
  probabilities.
- **Splits:** expanding walk-forward from 252 closes, origins
  run from 252 to the sixth-last close, symbols SPY / AAPL / VT,
  Yahoo 2y closes fetched once at the Round 11 run date.
- **Decision rule:** pooled across symbols; a model beats a
  baseline only if its pooled mean Brier is lower AND the 95%
  paired-bootstrap CI on the mean Brier difference (model −
  baseline), from **2000 resamples, seed 20261130**, lies
  entirely below zero — AND it beats that baseline on EVERY
  symbol individually (per-symbol check) — AND its pooled
  accuracy at 0.5 exceeds the pooled 5-day up-rate (accuracy
  check). "Edge" only when a model beats ALL THREE baselines
  under that rule; otherwise "no edge".

## Universe and data

- Symbols: **SPY, AAPL, VT** — the same three as 8.2, liquid US
  equities from the programme's approved watchlist, with long
  Yahoo history. No crypto or FX (no daily-close concept for a
  24-hour market) and no NEPSE (no keyless daily feed exists
  for it).
- Source: Yahoo Finance chart API via the toolkit's own
  `toolkit.data.fetch_yahoo_prices(symbol, range_="2y",
  interval="1d")`, fetched once at the Round 11 run date
  (2026-11-30) by `scripts/fetch_direction_5d_data.py` and
  committed as `examples/direction-5d-2026-11-30.json`. Daily
  closes only, as returned by Yahoo; no adjustment, cleaning or
  filling. A fetch failure aborts the run — no invented prices.
  Tests read the committed fixture, never the network.
- Prices must be positive; a non-positive price raises instead
  of producing a return.
- Outcome: `y = 1` when close `t+5` is strictly above close
  `t`, else `0`. A flat close (exactly equal) counts as down
  (`0`) — the tie rule is fixed here, the same rule as 8.2, not
  chosen after seeing how many ties there are.

## Features (fixed here, computed from closes only)

At bar index `i` (closes `[:i+1]` only — no look-ahead), with
`P` the close at `i`:

| Feature | Definition |
|---|---|
| `mom5` | `P / P[i-5] - 1` (5-trading-day simple return) |
| `mom20` | `P / P[i-20] - 1` (20-trading-day simple return) |
| `dist200` | `P / mean(P[i-199..i]) - 1` (distance from the 200-day mean) |
| `rsi14` | `(RSI(14) - 50) / 50`, RSI from `toolkit/indicators.py` (Wilder) |
| `vol30` | population std of the last 30 one-day simple returns |

Warm-up: a feature row exists only for `i >= 200` (the 200-day
mean window). Standardisation (logistic and score models): each
feature is standardised with the mean and population std of that
feature over the training rows only; a zero training std maps
the feature to 0. Standardisation statistics are recomputed at
every origin from the training rows visible at that origin —
never from the test row.

## Regime indicator (fixed here)

The high-volatility indicator is `1` when the origin's
volatility regime is "high", else `0`, using the existing
`toolkit/predictive.py` `volatility_regime(window=20)` — the
SAME window and function as 8.2's regime label, extended, not
duplicated: rolling 20-day return std vs its own median over
the visible series. The regime label at an origin uses closes
visible at that origin only. The indicator is a feature of the
regime-conditioned model only; the three base models never see
it.

## Models (parameters fixed here, not fitted to the outcome)

All models are refit at every origin using only training rows
visible at that origin. Each outputs a probability of an up move
over the next 5 trading days, never a hard call. All stdlib
only; no LightGBM, no LSTM, no Transformers, no GATs, no
scikit-learn — the matrix row "Model zoo (LightGBM / LSTM /
Transformers / GATs)" stays NOT PLANNED.

1. **logistic_gd** — logistic regression fitted by plain batch
   gradient descent on the standardised features: learning rate
   0.10, 200 epochs, L2 penalty λ = 0.01, intercept unpenalised,
   weights initialised to 0. The same learner and hyperparams as
   8.2, on the 5-day feature set. No optimiser, no library.
2. **gaussian_nb** — Gaussian naive Bayes: per-class (up/down)
   mean and variance per feature, variance floored at 1e-6, prior
   = class base rate in the training rows. Log-probabilities are
   combined in log space (no underflow-prone raw products).
3. **score_fixed** — fixed-weight score on standardised features,
   `score = 0.3·mom5 + 0.5·mom20 + 0.4·dist200 + 0.2·rsi14
   − 0.2·vol30`, passed through a sigmoid. The weights are FIXED
   here, not fitted: they are the 8.2 per-feature weights, mapped
   onto the 5-day feature set — mom5 0.3 and mom20 0.5 as in 8.2;
   dist200 takes sma50_gap's weight (0.4, the distance-from-mean
   feature); rsi14 0.2 as in 8.2; vol30 takes vol20's weight
   (−0.2, the volatility feature). The 8.2 ret1 weight (0.1) has
   no 5-day counterpart and is dropped, not reassigned. The
   mapping is fixed here, before the first run — it is not tuned
   after seeing results.
4. **logistic_regime** — logistic_gd with one extra binary
   feature: the high-volatility indicator (see Regime indicator).
   Same learning rate, epochs and λ as logistic_gd. This is the
   regime-conditioning test: it is judged against plain
   logistic_gd, not only against the baselines.

No ensembles are evaluated on the 5-day target: the 8.2
ensembles added nothing over the base models (best ensemble
Brier 0.2561 vs best base 0.2549 on the 1-day target), and the
4-entry set is fixed here.

## Baselines (fixed here)

1. **coin_flip** — probability 0.5 at every fold. Its Brier
   score is exactly 0.25 on any outcome set.
2. **base_rate** — probability = the fraction of 5-day up-moves
   among the training rows at that origin (recomputed per
   origin, expanding). This is the always-predict-the-base-rate
   model: a model that merely outputs the base rate ties it,
   never beats it.
3. **direction_rule** — the pre-registered rule for the symbol
   from `toolkit/direction_rules.py` (`sma50_trend` + `mom20_sign`
   for SPY, AAPL, VT — the track-record rules), evaluated on
   closes visible at the origin only, mapped to a probability:
   UP → 0.75, DOWN → 0.25, no call → the base-rate probability
   at that origin. The 0.75 / 0.25 mapping is fixed here, the
   same mapping as 8.2: a hard rule carries no calibrated
   probability of its own, so it is scored as a moderately
   confident call, and the mapping is stated rather than tuned.
   The rule is a 1-day rule applied to a 5-day target — that is
   deliberate: it is the programme's pre-registered rule, and
   the comparison is against the fixed rule, not a re-tuned one.

## Walk-forward split

- Expanding window. The first origin sits after **252 closes**
  (~1 trading year of training, including the 200-bar feature
  warm-up). At origin `t` (close index) the model sees feature
  rows with index `< t` only and forecasts the probability that
  close `t+5` is above close `t`. Origins run from 252 to the
  sixth-last close (`len(closes) - 6` inclusive), so every origin
  has its 5-day outcome inside the series.
- Out-of-sample folds: all origins from 252 onward, per symbol.
  With ~2 years of daily data that is roughly 247 folds per
  symbol. Overlapping windows: consecutive origins' 5-day
  windows share 4 of 5 days, so fold errors are serially
  dependent — the paired-bootstrap CI is optimistic, which is
  why the verdict rule adds the per-symbol and accuracy checks
  (see Decision rule). The overlap is stated here, not
  discovered afterwards.

## Scoring

- **Primary: Brier score** — `mean((p − y)²)` over out-of-sample
  folds, per model and per baseline. Lower is better. 0 is
  perfect; 0.25 is the score of always forecasting 0.5.
- **Secondary: log score** — `mean(−(y·ln p + (1−y)·ln(1−p)))`
  with probabilities clipped to [1e-6, 1-1e-6]. Lower is better.
  Reported for completeness; it does **not** decide the verdict,
  because log score is dominated by a few very confident wrong
  calls.
- **Accuracy at 0.5** (call up when `p > 0.5`, down otherwise,
  `p = 0.5` counts as down) is reported per model — and it IS
  part of the verdict rule here (see Decision rule), unlike in
  8.2: with overlapping windows the Brier CI is optimistic, so a
  model must also show its hard calls beat always predicting up.
- Scores are reported per symbol and pooled across symbols.
- **Reliability bins:** the issued probabilities are grouped
  into 10 equal-width bins [0, 0.1), …, [0.9, 1.0]; per bin the
  card reports the count, the mean issued probability, and the
  observed up-rate. A bin with zero folds is reported as empty,
  not hidden. Reliability is a diagnostic, not a verdict rule.

## Calibration

- **None.** The 5-day eval issues the models' raw probabilities
  (no expanding Platt calibration, no ensembles). The 8.2 card
  shows Platt calibration hurt logistic_gd (raw Brier 0.2512 →
  issued 0.2559) and logistic_regime (0.2524 → 0.2549) on the
  1-day target, so the 5-day test is run without it — a
  deliberate, pre-registered difference from 8.2, fixed here
  before the first run. Raw and issued probabilities are the
  same thing in this evaluation, so no separate raw-Brier column
  is reported.

## Decision rule (the verdict, fixed before running)

Pooled across symbols (SPY + AAPL + VT). A model **beats a
baseline** only if ALL THREE hold:

1. its pooled mean Brier score is lower than the baseline's
   pooled mean Brier score, and
2. the 95% paired-bootstrap confidence interval on the mean
   Brier difference (model − baseline), from **2000 resamples,
   seed 20261130**, resampling per-fold Brier differences pooled
   across symbols, lies **entirely below zero**, and
3. the per-symbol check: its mean Brier score is lower than
   that baseline's mean Brier score on EACH symbol individually
   (SPY, AAPL and VT — 3 comparisons per baseline, 9 in total
   for the three baselines).

A model is labelled **"edge"** only if it beats ALL THREE
baselines under that rule AND passes the accuracy check:

- **Accuracy check:** its pooled accuracy at 0.5 exceeds the
  pooled 5-day up-rate (the accuracy of always predicting up).
  A model whose hard calls cannot beat always-up has no
  directional signal, however its Brier reads.

Otherwise it is labelled **"no edge"** — in the model card and
in the code's verdict strings. A win on log score alone never
counts. A win on accuracy alone never counts. A win on one
symbol alone never counts. A win on the pooled Brier + CI alone,
without the per-symbol and accuracy checks, never counts.

Regime conditioning is judged separately: `logistic_regime` is
said to improve on `logistic_gd` only if it beats it under the
same two-part pooled rule (lower pooled mean Brier AND the 95%
CI on the mean Brier difference entirely below zero, same
resamples and seed); otherwise regime conditioning is labelled
**"no edge"**.

## What counts as "models tried"

Four entries tried (logistic_gd, gaussian_nb, score_fixed,
logistic_regime). No parameter search was run and none will be
run for this PR: the learning rate, epochs, λ, fixed score
weights, regime window (20) and the 0.75 / 0.25 rule mapping are
fixed above. If no model beats the baselines, the PR still ships
with the "no edge" labels — the evaluation is the deliverable
either way. A "no edge" verdict here is a real result, not a
failed PR: the honest prior, after 8.2 and 8.3 both came back
"no edge" on direction, is that this one fails too.

## Reproducibility

The evaluation is run by `scripts/evaluate_direction_models_5d.py`
(stdlib only; network only for the Yahoo fetch in
`scripts/fetch_direction_5d_data.py`, which writes the committed
fixture). Its output is written to
`docs/direction-models-5d-eval-results.json` and printed in full,
and is the input to `docs/direction-models-5d-model-card.md`.
The offline test suite (`tests/test_direction_models_5d.py`)
never touches the network: it runs the same feature, scoring and
decision-rule code on synthetic fixture series, plus one slow
test on the committed fixture (marked `slow`, runs nightly).
