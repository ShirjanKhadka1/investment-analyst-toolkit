"""Calibration evaluation over the fold-history store (Round 22, PR 22.2; protocol §22.2).

Reads the fold-history store (``toolkit/fold_history.py``), fits
Platt (logistic on raw P(up)) and reports Brier (calibrated vs
raw) with a bootstrap 95% CI on the difference — the SAME method
as the v2 evaluation (``scripts/evaluate_direction_models_5d_v2.py``,
Round 13, PR 13.1):

- Expanding Platt: rows are walked in prediction-date order; a
  row's calibrated probability is fitted ONLY on earlier rows,
  once at least ``CALIBRATION_MIN_FOLDS_5D`` (30) past rows exist
  — the evaluated row's outcome is never in its own fit (the 8.2
  pattern). Before 30 past rows the raw probability is issued
  and the row is flagged uncalibrated.
- Brier (calibrated vs raw) on ALL rows in the evaluated set
  (uncalibrated rows contribute a zero difference, exactly as
  v2's headline numbers do), with the calibrated-only slice
  reported alongside.
- 95% CI: paired bootstrap on the per-row Brier differences
  (``toolkit.forecast_harness.paired_bootstrap_ci``),
  ``CALIBRATED_BOOTSTRAP_RESAMPLES_5D`` (2000) resamples, seed
  ``CALIBRATED_BOOTSTRAP_SEED_5D`` (20261130) — seeded, so the
  verdict is deterministic for a given store.

The bar (pre-registered in ``docs/round-22-protocol.md`` §22.2,
unchanged by this PR): the switch to calibrated P(up) (rule
v1.2.0) requires >= 100 settled FORWARD rows in the store AND
the calibrated-vs-raw Brier difference 95% CI entirely below
zero. Until then P(up) stays raw v1.1.0. The switch itself is a
later PR, not this one.

CI scope (clarification recorded as a dated amendment in the
protocol, 2026-12-10 — the bar itself is unchanged): the bar's
CI is the store-wide evaluation CI, and the forward-only slice
is reported alongside it. The distinction is theoretical today:
no v2 backfill was retained, so the store holds forward rows
only by construction, and the store-wide and forward-only
evaluations coincide.

Stdlib only. Original code for this toolkit. Research only.
"""

from __future__ import annotations

from toolkit.direction_models_5d import (
    CALIBRATED_BOOTSTRAP_RESAMPLES_5D,
    CALIBRATED_BOOTSTRAP_SEED_5D,
    CALIBRATION_MIN_FOLDS_5D,
)
from toolkit.fold_history import load_fold_history
from toolkit.forecast_harness import paired_bootstrap_ci
from toolkit.predictive import (
    brier_score,
    calibrated_probability,
    platt_calibrate,
)

__all__ = [
    "MIN_FORWARD_ROWS",
    "calibration_verdict",
    "evaluate_calibration",
    "evaluate_store",
]

# Pre-registered switch bar (§22.2): >= 100 settled FORWARD rows.
MIN_FORWARD_ROWS = 100

_METHOD = (
    "expanding Platt (logistic on raw P(up)), fitted only on past "
    "fold-history rows, min 30 past rows; Brier (calibrated vs raw) "
    "with paired-bootstrap 95% CI on the difference, same method "
    "as the v2 evaluation (Round 13, PR 13.1)"
)


def _outcome(row):
    """0/1 outcome for a fold row (``"up"`` -> 1, ``"down"`` -> 0)."""
    return 1 if row["realised_direction"] == "up" else 0


def _expanding_evaluation(rows):
    """Expanding-Platt evaluation over ``rows`` (in store order).

    Returns the stats dict, or None when ``rows`` is empty.
    ``rows`` are walked in (prediction_date, symbol) order so the
    expanding fit is deterministic regardless of file order.
    """
    if not rows:
        return None
    ordered = sorted(rows, key=lambda r: (r["prediction_date"],
                                          r["symbol"]))
    raw_probs = [float(r["p_up_raw"]) for r in ordered]
    outcomes = [_outcome(r) for r in ordered]
    past_raw = []
    past_outcomes = []
    calibrated_probs = []
    calibrated_flags = []
    for raw, outcome in zip(raw_probs, outcomes):
        if len(past_raw) >= CALIBRATION_MIN_FOLDS_5D:
            fit = platt_calibrate(past_raw, past_outcomes)
            calibrated_probs.append(
                calibrated_probability(raw, fit["a"], fit["b"]))
            calibrated_flags.append(True)
        else:
            calibrated_probs.append(raw)
            calibrated_flags.append(False)
        past_raw.append(raw)
        past_outcomes.append(outcome)
    diffs = [(c - o) ** 2 - (r - o) ** 2
             for c, r, o in zip(calibrated_probs, raw_probs, outcomes)]
    lo, hi = paired_bootstrap_ci(
        diffs, resamples=CALIBRATED_BOOTSTRAP_RESAMPLES_5D,
        seed=CALIBRATED_BOOTSTRAP_SEED_5D)
    stats = {
        "n_rows": len(ordered),
        "n_calibrated": sum(calibrated_flags),
        "brier_raw": brier_score(raw_probs, outcomes),
        "brier_calibrated": brier_score(calibrated_probs, outcomes),
        "mean_brier_diff": sum(diffs) / len(diffs),
        "ci_95": [lo, hi],
    }
    # Calibrated-only slice: the rows where a Platt fit was
    # actually active (v2 reports the same slice: 2142 of 2232
    # folds). None when no row was calibrated yet.
    cal_idx = [i for i, flag in enumerate(calibrated_flags) if flag]
    if cal_idx:
        cal_diffs = [diffs[i] for i in cal_idx]
        cal_lo, cal_hi = paired_bootstrap_ci(
            cal_diffs, resamples=CALIBRATED_BOOTSTRAP_RESAMPLES_5D,
            seed=CALIBRATED_BOOTSTRAP_SEED_5D)
        stats["calibrated_only"] = {
            "n_rows": len(cal_idx),
            "brier_raw": brier_score([raw_probs[i] for i in cal_idx],
                                     [outcomes[i] for i in cal_idx]),
            "brier_calibrated": brier_score(
                [calibrated_probs[i] for i in cal_idx],
                [outcomes[i] for i in cal_idx]),
            "mean_brier_diff": sum(cal_diffs) / len(cal_diffs),
            "ci_95": [cal_lo, cal_hi],
        }
    else:
        stats["calibrated_only"] = None
    return stats


def evaluate_calibration(rows):
    """Evaluate calibration over fold-history ``rows``.

    Returns a JSON-able dict: store-wide stats, the forward-only
    slice, row counts by source, the method, and the constants —
    or all-None stats when the store is empty (the build-time
    state: no backfill was retained, no forward call has settled
    yet). Never raises on an empty store: "insufficient history"
    is a verdict, not an error.
    """
    rows = list(rows)
    n_forward = sum(1 for r in rows if r.get("source") == "forward")
    n_backtest = sum(1 for r in rows if r.get("source") == "backtest")
    forward_rows = [r for r in rows if r.get("source") == "forward"]
    result = {
        "method": _METHOD,
        "min_past_rows": CALIBRATION_MIN_FOLDS_5D,
        "bootstrap_resamples": CALIBRATED_BOOTSTRAP_RESAMPLES_5D,
        "bootstrap_seed": CALIBRATED_BOOTSTRAP_SEED_5D,
        "min_forward_rows": MIN_FORWARD_ROWS,
        "n_rows": len(rows),
        "n_forward": n_forward,
        "n_backtest": n_backtest,
        "store": _expanding_evaluation(rows),
        "forward_only": _expanding_evaluation(forward_rows),
    }
    return result


def calibration_verdict(evaluation):
    """The §22.2 verdict for an evaluation dict.

    - ``"insufficient history"`` when fewer than 100 settled
      FORWARD rows are in the store — whatever the CI says.
    - ``"bar met"`` when >= 100 forward rows exist AND the
      store-wide calibrated-vs-raw Brier difference 95% CI lies
      entirely below zero (the switch to calibrated P(up), rule
      v1.2.0, is then permitted — by a later PR, not this one).
    - ``"bar not met"`` otherwise (CI touches or crosses zero).

    The verdict is published in the forward model card whatever
    it is — including "insufficient history".
    """
    n_forward = evaluation["n_forward"]
    store = evaluation["store"]
    if n_forward < MIN_FORWARD_ROWS:
        return {
            "verdict": "insufficient history",
            "switch_permitted": False,
            "min_forward_rows": MIN_FORWARD_ROWS,
            "n_forward": n_forward,
            "ci_95": (store["ci_95"] if store is not None else None),
            "reason": (
                f"only {n_forward} settled forward rows in the "
                f"store; the switch bar needs >={MIN_FORWARD_ROWS}"),
        }
    ci_95 = store["ci_95"]
    if ci_95[1] < 0:
        return {
            "verdict": "bar met",
            "switch_permitted": True,
            "min_forward_rows": MIN_FORWARD_ROWS,
            "n_forward": n_forward,
            "ci_95": ci_95,
            "reason": (
                f"{n_forward} settled forward rows and the "
                f"calibrated-vs-raw Brier difference 95% CI "
                f"[{ci_95[0]:+.4f}, {ci_95[1]:+.4f}] lies entirely "
                "below zero — the switch to calibrated P(up) "
                "(rule v1.2.0) is permitted by a later PR"),
        }
    return {
        "verdict": "bar not met",
        "switch_permitted": False,
        "min_forward_rows": MIN_FORWARD_ROWS,
        "n_forward": n_forward,
        "ci_95": ci_95,
        "reason": (
            f"{n_forward} settled forward rows, but the "
            f"calibrated-vs-raw Brier difference 95% CI "
            f"[{ci_95[0]:+.4f}, {ci_95[1]:+.4f}] touches or "
            "crosses zero — P(up) stays raw v1.1.0"),
    }


def evaluate_store(path):
    """Load a fold-history store and evaluate it, with the verdict.

    Returns ``{"evaluation": ..., "verdict": ...}``. A missing
    file is an empty store (0 rows, "insufficient history").
    """
    rows = load_fold_history(path)
    evaluation = evaluate_calibration(rows)
    return {"evaluation": evaluation,
            "verdict": calibration_verdict(evaluation)}


def render_evaluation_text(result):
    """Human-readable rendering of an ``evaluate_store`` result."""
    evaluation = result["evaluation"]
    verdict = result["verdict"]
    lines = [
        "Fold-history calibration evaluation (§22.2)",
        "",
        (f"  rows in store: {evaluation['n_rows']} "
         f"({evaluation['n_forward']} forward, "
         f"{evaluation['n_backtest']} backtest)"),
        f"  method: {evaluation['method']}",
    ]
    store = evaluation["store"]
    if store is None:
        lines.append("  Brier: no rows — nothing to score")
    else:
        lines.append(
            f"  Brier calibrated {store['brier_calibrated']:.4f} vs raw "
            f"{store['brier_raw']:.4f} "
            f"(n={store['n_rows']}, "
            f"{store['n_calibrated']} calibrated)")
        lines.append(
            f"  mean Brier diff (cal - raw): "
            f"{store['mean_brier_diff']:+.4f} "
            f"95% CI [{store['ci_95'][0]:+.4f}, "
            f"{store['ci_95'][1]:+.4f}]")
        if store["calibrated_only"] is not None:
            cal = store["calibrated_only"]
            lines.append(
                f"  calibrated-only slice: Brier cal "
                f"{cal['brier_calibrated']:.4f} vs raw "
                f"{cal['brier_raw']:.4f}, diff "
                f"{cal['mean_brier_diff']:+.4f} "
                f"95% CI [{cal['ci_95'][0]:+.4f}, "
                f"{cal['ci_95'][1]:+.4f}] (n={cal['n_rows']})")
    lines += [
        "",
        f"VERDICT: {verdict['verdict']} — {verdict['reason']}",
    ]
    return "\n".join(lines)
