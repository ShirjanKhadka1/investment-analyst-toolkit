# Direction-models (5-day) model card (Round 11, PR 11.3)

Research only. Never a buy/sell/hold recommendation. A past
out-of-sample Brier score is not a guarantee of future accuracy.

## Protocol

Pre-registered in `direction-models-5d-eval-protocol.md`
**before** the data fixture was fetched and before this
evaluation ran: SPY / AAPL / VT daily closes from Yahoo (range
2y), expanding walk-forward from 252 closes, 5-day-ahead P(up
over the next 5 trading days), Brier primary, log score
secondary, verdict by the pooled mean-Brier difference with a
95% paired-bootstrap CI (2000 resamples, seed 20261130) — AND
the per-symbol check AND the accuracy check (the 5-day windows
overlap, so the bootstrap CI is optimistic). A model is "edge"
only if it beats ALL THREE baselines (coin-flip, base rate,
direction rule) — lower pooled mean Brier AND the CI entirely
below zero for each, AND a lower mean Brier than that baseline
on EVERY symbol, AND a pooled accuracy at 0.5 above the pooled
5-day up-rate; otherwise "no edge". No parameter was tuned after
seeing results. No Platt calibration, no ensembles — the 5-day
eval issues the models' raw probabilities, a deliberate
pre-registered difference from 8.2. Reproduce with:

```text
python3 scripts/evaluate_direction_models_5d.py
```

Determinism check: the evaluation was run twice on 2026-11-30
and the pooled numbers reproduced exactly on the second run
(the slow test `test_eval_script_on_committed_fixture` pins
this).

## Run

- **Run date:** 2026-11-30. **Data:** Yahoo chart API via
  `toolkit.data.fetch_yahoo_prices`, range 2y, interval 1d,
  fetched once by `scripts/fetch_direction_5d_data.py` and
  committed as `examples/direction-5d-2026-11-30.json`.
- **Series:** 499 closes per symbol, 2024-12-02 to 2026-11-27
  (242 out-of-sample folds per symbol, 726 pooled). The fixture
  is truncated to the last COMPLETE bar (2026-11-27): the fetch
  ran while the 2026-11-30 session was still open, and the
  track record's `_bar_complete` rule dropped the partial bar
  rather than letting it enter as a label. Closes as returned by
  Yahoo; no adjustment, cleaning or filling. 5-day up-rates in
  the test folds: SPY 0.500, AAPL 0.566, VT 0.533 (pooled 0.533).
- **Models tried:** 4 entries (logistic gradient-descent,
  lr 0.10 / 200 epochs / L2 0.01; Gaussian naive Bayes;
  fixed-weight score with the 8.2 per-feature weights mapped
  onto the 5-day feature set; regime-conditioned logistic with
  the high-volatility indicator, window 20) plus the 3 baselines.
- **Implementation:** `toolkit/direction_models_5d.py` (stdlib
  only), reusing the 8.2 fitters from
  `toolkit/direction_models.py` (which gained two 1-line
  width-generic changes in this PR so the 5-wide rows reuse them;
  the 8.2 tests still pass unchanged).

## Results — no edge: no model beats the coin flip

Pooled across SPY + AAPL + VT (726 folds). Lower Brier is
better; 0.25 is the score of always forecasting 0.5.

| Model | Mean Brier | Mean log score | Accuracy @0.5 | Accuracy check | Verdict |
| --- | --- | --- | --- | --- | --- |
| coin_flip (baseline) | 0.2500 | 0.6931 | 0.467 | — | baseline |
| base_rate (baseline) | 0.2537 | — | 0.533 | — | baseline |
| direction_rule (baseline) | 0.3015 | — | — | — | baseline |
| logistic_gd | 0.2567 | 0.7179 | 0.551 | PASS | **no edge** |
| gaussian_nb | 0.2591 | 0.9541 | 0.624 | PASS | **no edge** |
| score_fixed | 0.3164 | 0.9034 | 0.493 | FAIL | **no edge** |
| logistic_regime | 0.2584 | 0.7223 | 0.558 | PASS | **no edge** |

Mean Brier difference vs each baseline (model − baseline) with
the 95% paired-bootstrap CI; "beats" only when the CI lies
entirely below zero AND the model beats that baseline on every
symbol:

| Model | vs coin_flip | vs base_rate | vs direction_rule |
| --- | --- | --- | --- |
| logistic_gd | +0.0067 [−0.0069, +0.0198] | +0.0029 [−0.0078, +0.0138] | −0.0448 [−0.0641, −0.0264] ✓ |
| gaussian_nb | +0.0091 [−0.0101, +0.0292] | +0.0054 [−0.0125, +0.0242] | −0.0423 [−0.0668, −0.0185] ✓ |
| score_fixed | +0.0664 [+0.0482, +0.0851] | +0.0627 [+0.0414, +0.0835] | +0.0149 [−0.0043, +0.0334] |
| logistic_regime | +0.0084 [−0.0055, +0.0224] | +0.0047 [−0.0063, +0.0158] | −0.0431 [−0.0626, −0.0238] ✓ |

Every model except the fixed-weight score beats the
direction-rule baseline — but that baseline is a straw man in
probability terms, as in 8.2: the fixed 0.75 / 0.25 mapping is
far too confident for a rule whose thresholded accuracy is only
0.496 on the 1-day target, so its Brier (0.3015 pooled here) is
much worse than guessing 0.5. Against the two honest baselines
every model loses on pooled Brier, and the CIs straddle zero:
on this window the models are indistinguishable from a coin
flip, not merely unlucky. The best entry, logistic_gd (Brier
0.2567), trails the coin flip by 0.0067 with a CI of [−0.0069,
+0.0198].

Per symbol (mean Brier; lower is better):

| Symbol | logistic_gd | gaussian_nb | score_fixed | logistic_regime | coin_flip | base_rate | direction_rule |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPY (n = 242) | 0.2651 | 0.2714 | 0.3078 | 0.2651 | 0.2500 | 0.2571 | 0.3042 |
| AAPL (n = 242) | 0.2440 | 0.2367 | 0.3306 | 0.2456 | 0.2500 | 0.2488 | 0.3187 |
| VT (n = 242) | 0.2608 | 0.2694 | 0.3107 | 0.2645 | 0.2500 | 0.2552 | 0.2815 |

Only AAPL shows any signal: logistic_gd, gaussian_nb and
logistic_regime all beat the coin flip and the base rate there
(NB best, Brier 0.2367). On SPY and VT no model beats the coin
flip at all — the failure is consistent across two of the three
symbols, and the per-symbol check is what blocks the pooled
"edge" that AAPL alone would suggest. The 5-day up-rate on SPY
is exactly 0.500 over this window: there is no drift to ride
there, and the models still lose to 0.5.

## The fixed-weight score fails outright

score_fixed (Brier 0.3164 pooled) is worse than every baseline
except nothing — it even loses to the direction-rule baseline
(0.3015), the only entry that does. Its raw sigmoid output is
wildly overconfident on the 5-day target (no Platt calibration
rescues it here, by design), and its accuracy (0.493) is below
the pooled up-rate (0.533), so it fails the accuracy check too.
The 8.2 score had the same disease on the 1-day target (raw
Brier 0.3348) and only Platt calibration pulled it back to
0.2636. The lesson carries over: a fixed-weight sigmoid is not
a probability without calibration, and this evaluation — which
issues raw probabilities by pre-registered design — exposes it
instead of hiding it.

## Calibration — the models over-forecast up moves

Reliability bins for the best entry (logistic_gd, pooled 726
folds; the other models look the same in substance):

| Bin | n | Mean issued p | Observed up-rate |
| --- | --- | --- | --- |
| [0.1, 0.2) | 14 | 0.152 | 0.571 |
| [0.2, 0.3) | 18 | 0.252 | 0.500 |
| [0.3, 0.4) | 15 | 0.360 | 0.267 |
| [0.4, 0.5) | 92 | 0.468 | 0.457 |
| [0.5, 0.6) | 157 | 0.551 | 0.439 |
| [0.6, 0.7) | 243 | 0.650 | 0.564 |
| [0.7, 0.8) | 96 | 0.738 | 0.562 |
| [0.8, 0.9) | 59 | 0.851 | 0.661 |
| [0.9, 1.0] | 32 | 0.944 | 0.781 |

The model systematically over-forecasts up moves: in every bin
above 0.5 the observed up-rate trails the mean issued
probability (0.551 → 0.439, 0.650 → 0.564, 0.944 → 0.781).
The one bright bin is [0.1, 0.2): 14 folds, mean p 0.152,
observed 0.571 — the model is under-confident when it is most
bearish, which is the mirror of the same miscalibration. The
Gaussian NB model is the most accurate at the 0.5 threshold
(0.624) but carries the worst log score (0.9541): it is right
more often and confidently wrong when it is wrong — the classic
NB overconfidence on correlated features (mom5/mom20/dist200
all move together).

## Regime conditioning — no edge

logistic_regime vs logistic_gd head-to-head: mean Brier
difference +0.0017, CI [−0.0026, +0.0063] — the conditioned
model is slightly WORSE than the plain logistic, and the CI
straddles zero. Regime conditioning shows "no edge" on the
5-day target, the same verdict as on the 1-day target (where
the regime variant was the best entry but still "no edge").
The high-volatility indicator adds nothing here: high-regime
folds are 101/242 (SPY), 105/242 (AAPL), 146/242 (VT).

## What this means

- **Direction is "no edge" on both horizons now.** 1-day (8.2)
  and 5-day (this evaluation) both fail against a coin flip on
  the same symbols with the same models. The honest prior for
  any future direction work is that it fails too — and the
  burden of proof is a win under this same rule, not a new
  target.
- **The one real edge remains volatility** (Round 7.2): EWMA
  and GARCH-lite beat the naive 20-day realised-vol baseline on
  QLIKE, and the volatility ledger is live on that result. A
  risk forecast, not a direction call.
- **AAPL is the only symbol with any signal**, on both horizons
  (8.2: AAPL logistic 0.2549 vs coin flip 0.2500 — still a loss;
  here: NB 0.2367 vs 0.2500 — a win on one symbol, not enough).
  A single-symbol win is not a programme-level edge, and the
  per-symbol check exists precisely to stop that claim.
- **No claim is made from this evaluation alone.** The models
  were never run live, no calls were logged, and nothing here
  enters the track record (which stays 0 settled calls — the
  settled-calls discrepancy is still unresolved and is not
  closed by this round).
