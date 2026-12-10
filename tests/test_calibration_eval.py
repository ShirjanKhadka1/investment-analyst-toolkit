"""Tests for the fold-history calibration evaluation (Round 22, PR 22.2; protocol §22.2).

Expanding Platt on synthetic fold rows (seeded RNG — deterministic,
no network): the bar logic, the expanding-fit minimum, the
calibrated-only slice, and the empty-store verdict. The numbers
here are synthetic by design; the live verdict is published in
the forward model card, not here.
"""
import json
import random

from toolkit.calibration_eval import (
    MIN_FORWARD_ROWS,
    calibration_verdict,
    evaluate_calibration,
    evaluate_store,
)
from toolkit.fold_history import append_fold_row

SYMBOLS = ["SPY", "AAPL", "VT"]


def _synthetic_rows(n, raw_levels, true_rate, seed, source="forward",
                    start_day=1):
    """``n`` fold rows with cycled raw levels and seeded outcomes.

    ``raw_levels`` are the issued raw P(up) values (cycled);
    ``true_rate`` maps a raw level to the true P(up) the outcome
    is drawn from. Prediction dates are consecutive weekdays from
    2026-12-01, three rows per date (one per symbol), so no two
    rows share (date, symbol, rule).
    """
    from datetime import date, timedelta

    rng = random.Random(seed)
    days = []
    day = date(2026, 12, 1)
    while len(days) < (n + len(SYMBOLS) - 1) // len(SYMBOLS):
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    rows = []
    for i in range(n):
        raw = raw_levels[i % len(raw_levels)]
        outcome_up = rng.random() < true_rate[raw]
        rows.append({
            "prediction_date": days[i // len(SYMBOLS)].isoformat(),
            "symbol": SYMBOLS[i % len(SYMBOLS)],
            "rule_id": "knn15_5d",
            "rule_version": "1.1.0",
            "p_up_raw": raw,
            "realised_direction": "up" if outcome_up else "down",
            "horizon_days": 5,
            "source": source,
            "training_window_bars": 1008,
        })
    return rows


# --- empty store -------------------------------------------------------------

def test_empty_store_is_insufficient_history_not_an_error():
    evaluation = evaluate_calibration([])
    assert evaluation["n_rows"] == 0
    assert evaluation["n_forward"] == 0
    assert evaluation["n_backtest"] == 0
    assert evaluation["store"] is None
    assert evaluation["forward_only"] is None
    verdict = calibration_verdict(evaluation)
    assert verdict["verdict"] == "insufficient history"
    assert verdict["switch_permitted"] is False
    assert verdict["ci_95"] is None
    assert "0 settled forward rows" in verdict["reason"]


def test_evaluate_store_on_missing_file_is_empty(tmp_path):
    result = evaluate_store(tmp_path / "fold-history.jsonl")
    assert result["evaluation"]["n_rows"] == 0
    assert result["verdict"]["verdict"] == "insufficient history"


# --- expanding fit -----------------------------------------------------------

def test_first_thirty_rows_are_uncalibrated():
    rows = _synthetic_rows(
        120, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.2, 0.4: 0.4, 0.6: 0.6, 0.8: 0.8}, seed=20261210)
    evaluation = evaluate_calibration(rows)
    store = evaluation["store"]
    assert store["n_rows"] == 120
    # Expanding Platt needs 30 past rows before it activates:
    # the first 30 rows are issued raw, the rest calibrated.
    assert store["n_calibrated"] == 120 - 30
    assert store["calibrated_only"]["n_rows"] == 120 - 30


def test_evaluation_is_deterministic():
    rows = _synthetic_rows(
        120, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.2, 0.4: 0.4, 0.6: 0.6, 0.8: 0.8}, seed=20261210)
    first = evaluate_calibration(rows)
    second = evaluate_calibration(rows)
    assert first == second


# --- the bar -----------------------------------------------------------------

def test_bar_met_on_systematically_overconfident_rows():
    # Raw probabilities are overconfident: the true up-rate is
    # shrunk toward 0.5 (0.2 -> 0.35, 0.8 -> 0.65). Platt
    # corrects the shrinkage, so calibrated Brier beats raw with
    # the CI entirely below zero at 120 forward rows.
    rows = _synthetic_rows(
        120, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.35, 0.4: 0.45, 0.6: 0.55, 0.8: 0.65}, seed=20261210)
    evaluation = evaluate_calibration(rows)
    store = evaluation["store"]
    assert store["brier_calibrated"] < store["brier_raw"]
    assert store["ci_95"][1] < 0
    verdict = calibration_verdict(evaluation)
    assert verdict["verdict"] == "bar met"
    assert verdict["switch_permitted"] is True
    assert "entirely below zero" in verdict["reason"]


def test_bar_not_met_on_well_calibrated_rows():
    # Outcomes drawn at the raw probability: calibration has
    # nothing to fix, so the CI straddles zero at 120 rows.
    rows = _synthetic_rows(
        120, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.2, 0.4: 0.4, 0.6: 0.6, 0.8: 0.8}, seed=20261210)
    evaluation = evaluate_calibration(rows)
    store = evaluation["store"]
    assert store["ci_95"][0] < 0 < store["ci_95"][1]
    verdict = calibration_verdict(evaluation)
    assert verdict["verdict"] == "bar not met"
    assert verdict["switch_permitted"] is False


def test_strong_effect_below_100_forward_rows_is_still_insufficient():
    # The same overconfident data, but only 99 forward rows: the
    # count condition fails whatever the CI says.
    rows = _synthetic_rows(
        99, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.35, 0.4: 0.45, 0.6: 0.55, 0.8: 0.65}, seed=20261210)
    evaluation = evaluate_calibration(rows)
    verdict = calibration_verdict(evaluation)
    assert verdict["verdict"] == "insufficient history"
    assert verdict["switch_permitted"] is False
    assert verdict["n_forward"] == 99
    assert MIN_FORWARD_ROWS == 100


def test_backtest_rows_do_not_count_toward_the_100_forward_bar():
    # 150 overconfident BACKTEST rows and no forward rows: the
    # evaluation itself scores the store, but the bar counts
    # forward rows only — still insufficient history.
    rows = _synthetic_rows(
        150, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.35, 0.4: 0.45, 0.6: 0.55, 0.8: 0.65}, seed=20261210,
        source="backtest")
    evaluation = evaluate_calibration(rows)
    assert evaluation["n_rows"] == 150
    assert evaluation["n_forward"] == 0
    assert evaluation["n_backtest"] == 150
    assert evaluation["store"]["ci_95"][1] < 0  # the effect is real
    verdict = calibration_verdict(evaluation)
    assert verdict["verdict"] == "insufficient history"
    assert verdict["switch_permitted"] is False


def test_forward_only_slice_matches_store_when_all_rows_forward():
    rows = _synthetic_rows(
        120, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.2, 0.4: 0.4, 0.6: 0.6, 0.8: 0.8}, seed=20261210)
    evaluation = evaluate_calibration(rows)
    assert evaluation["forward_only"] == evaluation["store"]


# --- evaluate_store round-trip -----------------------------------------------

def test_evaluate_store_reads_the_file(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    rows = _synthetic_rows(
        120, [0.2, 0.4, 0.6, 0.8],
        {0.2: 0.35, 0.4: 0.45, 0.6: 0.55, 0.8: 0.65}, seed=20261210)
    for row in rows:
        append_fold_row(path, row)
    result = evaluate_store(path)
    assert result["evaluation"]["n_rows"] == 120
    assert result["verdict"]["verdict"] == "bar met"


def test_evaluate_store_json_is_serialisable(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    for row in _synthetic_rows(
            40, [0.4, 0.6], {0.4: 0.4, 0.6: 0.6}, seed=20261210):
        append_fold_row(path, row)
    result = evaluate_store(path)
    # The CLI writes this dict as JSON — it must serialise.
    json.dumps(result, sort_keys=True)
    assert result["verdict"]["verdict"] == "insufficient history"
