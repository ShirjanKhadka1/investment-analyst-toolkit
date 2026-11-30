"""Probabilistic 5-day direction models: P(up over next 5 trading days).

Round 11, PR 11.3. A DIFFERENT target from the failed 1-day
evaluation (Round 8.2), not a re-tune of it: the 1-day models all
lose to a coin flip, and this module tests whether momentum
persists over weeks. Stdlib only.

Target: at origin ``t`` the model forecasts the probability that
close ``t+5`` is above close ``t``, for SPY / AAPL / VT. The
label is 1 when close ``t+5`` is strictly above close ``t``,
else 0 (a flat close counts as down — the same tie rule as 8.2).

Features (5, fixed in docs/direction-models-5d-eval-protocol.md),
from closes only, each feature at bar ``i`` using closes up to
``i`` only: mom5, mom20, dist200 (distance from the 200-day
mean), rsi14 (scaled), vol30. Warm-up is 200 bars (the 200-day
mean window). The regime-conditioned model adds one binary
feature: 1 when the origin's volatility regime (``volatility_regime``
window 20, the same function and window as 8.2) is "high".

Models (4, no parameter search, no Platt calibration, no
ensembles — the 5-day eval issues the models' raw probabilities,
a deliberate pre-registered difference from 8.2, whose card
shows Platt calibration hurt logistic_gd and logistic_regime):

- logistic_gd: logistic regression fitted by plain batch gradient
  descent on standardised features (lr 0.10, 200 epochs, L2
  0.01) — the 8.2 learner, reused, not re-implemented.
- gaussian_nb: Gaussian naive Bayes, per-class mean/variance per
  feature, prior = training base rate — the 8.2 fitter, reused
  (it is width-generic since 11.3).
- score_fixed: a FIXED-weight score on standardised features
  passed through a sigmoid. The weights are the 8.2 per-feature
  weights mapped onto the 5-day feature set: mom5 0.3, mom20 0.5,
  dist200 0.4 (sma50_gap's weight, the distance-from-mean
  feature), rsi14 0.2, vol30 -0.2 (vol20's weight, the volatility
  feature). The 8.2 ret1 weight (0.1) has no 5-day counterpart
  and is dropped, not reassigned.
- logistic_regime: logistic_gd with the high-volatility
  indicator appended (same learner and hyperparams).

Evaluation discipline (MODEL RULES, protocol pre-registered in
docs/direction-models-5d-eval-protocol.md): expanding
walk-forward from 252 closes; Brier primary, log score
secondary; a model beats a baseline only out of sample, with a
seeded paired-bootstrap CI entirely on the winning side — AND,
because consecutive 5-day windows overlap (4 of 5 days shared),
the bootstrap CI is optimistic, so the verdict ALSO requires the
per-symbol check (beats the baseline on every symbol) and the
accuracy check (pooled accuracy at 0.5 exceeds the pooled 5-day
up-rate, the always-up accuracy). "Edge" only when a model beats
ALL THREE baselines (coin flip, base rate, direction rule) under
that rule; otherwise "no edge".

Research only: a probability of an up move over 5 days is not a
buy/sell/hold recommendation, and a past out-of-sample Brier
score is not a guarantee of future accuracy.
"""
from __future__ import annotations

import math

from .checks import validate_series
from .direction_models import (
    _bootstrap_ci,
    fit_gaussian_nb,
    fit_logistic,
    gaussian_nb_proba,
    log_score,
    logistic_proba,
    regime_label,
    reliability_bins,
)
from .direction_rules import direction_for
from .indicators import rsi as _rsi
from .predictive import brier_score

# Pre-registered protocol constants
# (docs/direction-models-5d-eval-protocol.md).
FEATURE_NAMES_5D = ("mom5", "mom20", "dist200", "rsi14", "vol30")
WARMUP_5D = 200
TRAIN_SIZE_5D = 252
HORIZON_5D = 5
LOGISTIC_LR = 0.10
LOGISTIC_EPOCHS = 200
LOGISTIC_L2 = 0.01
SCORE_WEIGHTS_5D = (0.3, 0.5, 0.4, 0.2, -0.2)
# SCORE_WEIGHTS_5D order matches FEATURE_NAMES_5D: mom5 0.3,
# mom20 0.5, dist200 0.4, rsi14 0.2, vol30 -0.2 (the 8.2 mapping).
REGIME_WINDOW_5D = 20
BOOTSTRAP_RESAMPLES_5D = 2000
BOOTSTRAP_SEED_5D = 20261130
RULE_UP_PROB = 0.75
RULE_DOWN_PROB = 0.25
PROB_CLIP = 1e-6

MODELS_5D = ("logistic_gd", "gaussian_nb", "score_fixed",
             "logistic_regime")
BASELINES_5D = ("coin_flip", "base_rate", "direction_rule")

__all__ = [
    "BASELINES_5D",
    "BOOTSTRAP_SEED_5D",
    "FEATURE_NAMES_5D",
    "HORIZON_5D",
    "MODELS_5D",
    "SCORE_WEIGHTS_5D",
    "TRAIN_SIZE_5D",
    "WARMUP_5D",
    "brier_score",
    "compare_direction_models_5d",
    "direction_features_5d",
    "feature_rows_5d",
    "log_score",
    "reliability_bins",
    "score_fixed_proba",
    "walk_forward_direction_5d",
]


def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _sigmoid(x):
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1.0 + ex)


def _population_std(xs):
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs)) if xs else 0.0


def _simple_returns(closes):
    return [closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes))]


# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------

def direction_features_5d(closes):
    """Feature dict per bar (None for warm-up bars), closes only.

    Each feature at index ``i`` uses closes ``[:i+1]`` only — no
    look-ahead by construction. A row exists (non-None) only for
    ``i >= 200`` (the 200-day mean window). RSI comes from
    ``toolkit/indicators.py`` (Wilder, window 14), scaled to
    ``(RSI - 50) / 50``.
    """
    closes = validate_series("closes", closes, min_length=1)
    if any(p <= 0 for p in closes):
        raise ValueError("closes must all be positive for direction_features_5d")
    rsi_values = _rsi(closes, window=14)
    out = []
    for i, price in enumerate(closes):
        if i < WARMUP_5D or rsi_values[i] is None:
            out.append(None)
            continue
        rets = _simple_returns(closes[:i + 1])
        out.append({
            "mom5": price / closes[i - 5] - 1.0,
            "mom20": price / closes[i - 20] - 1.0,
            "dist200": price / _mean(closes[i - 199:i + 1]) - 1.0,
            "rsi14": (rsi_values[i] - 50.0) / 50.0,
            "vol30": _population_std(rets[-30:]),
        })
    return out


def feature_rows_5d(closes):
    """(X, y, indices): feature rows + 5-day-ahead outcome.

    X rows are feature vectors in FEATURE_NAMES_5D order; y is 1
    when the close 5 trading days later is strictly above today's
    close, else 0 (a flat close counts as down — the tie rule
    fixed in the protocol). A row exists for every index ``i``
    with a complete feature row and a close at ``i + 5``.
    Features use closes up to ``i`` only; the label uses close
    ``i + 5`` (the outcome being forecast).
    """
    closes = validate_series("closes", closes,
                             min_length=WARMUP_5D + HORIZON_5D + 1)
    if any(p <= 0 for p in closes):
        raise ValueError("closes must all be positive for feature_rows_5d")
    feats = direction_features_5d(closes)
    X, y, indices = [], [], []
    for i in range(len(closes) - HORIZON_5D):
        if feats[i] is None:
            continue
        X.append([feats[i][name] for name in FEATURE_NAMES_5D])
        y.append(1 if closes[i + HORIZON_5D] > closes[i] else 0)
        indices.append(i)
    return X, y, indices


def score_fixed_proba(row, means, stds):
    """P(up over 5 days) from the FIXED-weight score.

    The weights are fixed in the protocol, not fitted. ``means`` /
    ``stds`` standardise the row (training-window stats, supplied
    by the caller); the score itself has no fitted parameters.
    A zero training std maps the feature to 0.
    """
    xs = [0.0 if stds[j] == 0 else (row[j] - means[j]) / stds[j]
          for j in range(len(FEATURE_NAMES_5D))]
    score = sum(w * v for w, v in zip(SCORE_WEIGHTS_5D, xs))
    return _sigmoid(score)


# ---------------------------------------------------------------------------
# Walk-forward evaluation
# ---------------------------------------------------------------------------

def walk_forward_direction_5d(closes, symbol, train_size=TRAIN_SIZE_5D):
    """Walk-forward 5-day direction probabilities for one symbol.

    Origins run from ``train_size`` to the sixth-last close. At
    each origin the models are refit on feature rows with index
    ``< origin`` only, and forecast P(up over the next 5 trading
    days). The issued probability is the model's raw probability
    — no Platt calibration, no ensembles (a pre-registered
    difference from the 1-day evaluation). Baselines are computed
    per origin from visible data only.

    Returns {"symbol", "n_closes", "train_size", "n_test", "folds"}
    where each fold carries origin, outcome, regime, issued
    probabilities per model, and the three baseline probabilities.
    """
    closes = validate_series("closes", closes,
                             min_length=train_size + HORIZON_5D + 1)
    if any(p <= 0 for p in closes):
        raise ValueError(
            "closes must all be positive for walk_forward_direction_5d")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(
            f"symbol must be a non-empty string, got {symbol!r}")
    if not 0 < train_size < len(closes) - HORIZON_5D:
        raise ValueError("train_size must leave a non-empty test set")
    X, y, indices = feature_rows_5d(closes)
    if not X:
        raise ValueError("no complete feature rows in the series")
    index_pos = {idx: k for k, idx in enumerate(indices)}
    # Regime label per feature row, computed ONCE for the whole
    # series: each label uses closes up to that row's index only,
    # so precomputing it cannot leak (and recomputing it inside
    # the origin loop would be O(n^3)). The origin loop reads,
    # never recomputes, these labels. Window 20, the same as 8.2.
    regimes = [regime_label(closes[:idx + 1], window=REGIME_WINDOW_5D)
               for idx in indices]
    folds = []
    for origin in range(train_size, len(closes) - HORIZON_5D):
        if origin not in index_pos:
            continue
        k = index_pos[origin]
        X_train, y_train = X[:k], y[:k]
        if len(X_train) < 10:
            continue
        logistic = fit_logistic(X_train, y_train, lr=LOGISTIC_LR,
                                epochs=LOGISTIC_EPOCHS, l2=LOGISTIC_L2)
        nb = fit_gaussian_nb(X_train, y_train)
        means = [_mean([row[j] for row in X_train])
                 for j in range(len(FEATURE_NAMES_5D))]
        stds = [_population_std([row[j] for row in X_train])
                for j in range(len(FEATURE_NAMES_5D))]
        row = X[k]
        origin_regime = regimes[k]
        X_ext_train = [r + [1.0 if reg == "high" else 0.0]
                       for r, reg in zip(X_train, regimes[:k])]
        regime_params = fit_logistic(X_ext_train, y_train,
                                     lr=LOGISTIC_LR,
                                     epochs=LOGISTIC_EPOCHS, l2=LOGISTIC_L2)
        probs = {
            "logistic_gd": logistic_proba(logistic, row),
            "gaussian_nb": gaussian_nb_proba(nb, row),
            "score_fixed": score_fixed_proba(row, means, stds),
            "logistic_regime": logistic_proba(
                regime_params,
                row + [1.0 if origin_regime == "high" else 0.0]),
        }
        # Baselines from visible data only.
        base_rate = _mean(y_train)
        # The direction-rule baseline exists only for symbols with
        # a pre-registered rule (the 7-ticker watchlist, in
        # toolkit/direction_rules.py — the track record's rules,
        # never extended here). For any other symbol the rule
        # baseline is undefined, so it falls back to the base rate
        # and the fold records the fallback; the other two
        # baselines (coin flip, base rate) are unaffected, and no
        # rule is invented for the new symbol.
        try:
            _rule_id, rule_dir = direction_for(
                symbol, closes[:origin + 1])
        except ValueError:
            rule_prob = base_rate
            rule_fallback = True
        else:
            rule_prob = (RULE_UP_PROB if rule_dir == "up" else
                         RULE_DOWN_PROB if rule_dir == "down" else
                         base_rate)
            rule_fallback = False
        folds.append({
            "origin": origin, "outcome": y[k],
            "regime": origin_regime,
            "probs": probs,
            "baselines": {"coin_flip": 0.5, "base_rate": base_rate,
                          "direction_rule": rule_prob},
            "direction_rule_fallback": rule_fallback,
        })
    return {"symbol": symbol, "n_closes": len(closes),
            "train_size": train_size, "n_test": len(folds), "folds": folds}


# ---------------------------------------------------------------------------
# Pooled comparison + decision rule
# ---------------------------------------------------------------------------

def _mean_brier(probs, outs):
    return brier_score(probs, outs)


def compare_direction_models_5d(walk_forward_results,
                                resamples=BOOTSTRAP_RESAMPLES_5D,
                                seed=BOOTSTRAP_SEED_5D):
    """Apply the protocol decision rule to 5-day walk-forward results.

    ``walk_forward_results`` is one result dict, or a list of them
    (one per symbol) — the list case pools per-fold Brier
    differences across symbols, which is the protocol's primary
    verdict. A model "beats baseline" only if ALL THREE hold:

    1. its pooled mean Brier is lower than the baseline's, AND
    2. the 95% paired-bootstrap CI on the mean Brier difference
       (model − baseline) lies entirely below zero, AND
    3. its mean Brier is lower than that baseline's on EVERY
       symbol individually (the per-symbol check — the bootstrap
       CI is optimistic because consecutive 5-day windows
       overlap, sharing 4 of 5 days).

    A model is "edge" only if it beats ALL THREE baselines under
    that rule AND passes the accuracy check (pooled accuracy at
    0.5 exceeds the pooled 5-day up-rate, the always-up
    accuracy); otherwise "no edge". Log score and reliability are
    reported, never decisive. The regime head-to-head
    (logistic_regime vs logistic_gd) uses the same pooled
    two-part rule and is reported under "regime_conditioning".

    Returns {"baselines", "n_folds", "n_symbols", "models": {...},
    "regime_conditioning": {...}}.
    """
    results = ([walk_forward_results] if isinstance(walk_forward_results, dict)
               else list(walk_forward_results))
    if not results:
        raise ValueError("no walk-forward results to compare")
    pooled = {m: {"probs": [], "outcomes": []} for m in MODELS_5D}
    pooled_base = {b: {"probs": [], "outcomes": []}
                   for b in BASELINES_5D}
    per_symbol = {m: {} for m in MODELS_5D}
    per_symbol_base = {b: {} for b in BASELINES_5D}
    n_folds = 0
    for result in results:
        symbol = result["symbol"]
        for m in MODELS_5D:
            per_symbol[m][symbol] = {"probs": [], "outcomes": []}
        for b in BASELINES_5D:
            per_symbol_base[b][symbol] = {"probs": [], "outcomes": []}
        for fold in result["folds"]:
            n_folds += 1
            for m in MODELS_5D:
                pooled[m]["probs"].append(fold["probs"][m])
                pooled[m]["outcomes"].append(fold["outcome"])
                per_symbol[m][symbol]["probs"].append(fold["probs"][m])
                per_symbol[m][symbol]["outcomes"].append(fold["outcome"])
            for b in BASELINES_5D:
                pooled_base[b]["probs"].append(fold["baselines"][b])
                pooled_base[b]["outcomes"].append(fold["outcome"])
                per_symbol_base[b][symbol]["probs"].append(
                    fold["baselines"][b])
                per_symbol_base[b][symbol]["outcomes"].append(
                    fold["outcome"])
    if n_folds == 0:
        raise ValueError("no folds to compare")
    pooled_outcomes = pooled[MODELS_5D[0]]["outcomes"]
    pooled_up_rate = _mean(pooled_outcomes)
    out_models = {}
    for model in MODELS_5D:
        probs = pooled[model]["probs"]
        outs = pooled[model]["outcomes"]
        mean_brier = _mean_brier(probs, outs)
        mean_log = log_score(probs, outs)
        accuracy = _mean([1.0 if (p > 0.5) == (o == 1) else 0.0
                          for p, o in zip(probs, outs)])
        per_baseline = {}
        for b in BASELINES_5D:
            base_probs = pooled_base[b]["probs"]
            base_brier = _mean_brier(base_probs, outs)
            diffs = [(p - o) ** 2 - (bp - o) ** 2
                     for p, bp, o in zip(probs, base_probs, outs)]
            mean_diff = _mean(diffs)
            lo, hi = _bootstrap_ci(diffs, resamples=resamples, seed=seed)
            per_symbol_beats = {}
            for symbol in per_symbol[model]:
                sym = per_symbol[model][symbol]
                sym_base = per_symbol_base[b][symbol]
                per_symbol_beats[symbol] = bool(
                    _mean_brier(sym["probs"], sym["outcomes"])
                    < _mean_brier(sym_base["probs"],
                                  sym_base["outcomes"]))
            beats = bool(mean_diff < 0 and hi < 0
                         and all(per_symbol_beats.values()))
            per_baseline[b] = {
                "baseline_brier": base_brier,
                "mean_brier_diff": mean_diff,
                "ci_95": (lo, hi),
                "per_symbol_beats": per_symbol_beats,
                "beats_baseline": beats,
            }
        accuracy_check = bool(accuracy > pooled_up_rate)
        verdict = ("edge" if all(per_baseline[b]["beats_baseline"]
                                 for b in BASELINES_5D)
                   and accuracy_check else "no edge")
        out_models[model] = {
            "mean_brier": mean_brier,
            "mean_log_score": mean_log,
            "accuracy_at_0.5": accuracy,
            "pooled_up_rate": pooled_up_rate,
            "accuracy_check_passes": accuracy_check,
            "n_folds": n_folds,
            "per_baseline": per_baseline,
            "verdict": verdict,
        }
    # Regime head-to-head: logistic_regime vs logistic_gd.
    reg_probs = pooled["logistic_regime"]["probs"]
    plain_probs = pooled["logistic_gd"]["probs"]
    outs = pooled["logistic_gd"]["outcomes"]
    reg_diffs = [(p - o) ** 2 - (q - o) ** 2
                 for p, q, o in zip(reg_probs, plain_probs, outs)]
    reg_mean_diff = _mean(reg_diffs)
    reg_lo, reg_hi = _bootstrap_ci(reg_diffs, resamples=resamples,
                                   seed=seed)
    regime = {
        "mean_brier_diff_vs_plain_logistic": reg_mean_diff,
        "ci_95": (reg_lo, reg_hi),
        "improves": bool(reg_mean_diff < 0 and reg_hi < 0),
        "verdict": ("improves" if reg_mean_diff < 0 and reg_hi < 0
                    else "no edge"),
    }
    return {"baselines": list(BASELINES_5D), "n_folds": n_folds,
            "n_symbols": len(results), "models": out_models,
            "regime_conditioning": regime}
