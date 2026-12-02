"""Tests for the calibrated 5-day direction variant (Round 12, PR 12.3).

Fast tests run on synthetic series only — no network. The one
full-fixture test (calibrated eval script on the committed
``examples/direction-5d-2026-11-30.json``) is marked slow and
runs nightly, like the other full walk-forward evaluations.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import direction_models_5d as dm5
from toolkit.predictive import calibrated_probability, platt_calibrate

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "direction-5d-2026-11-30.json"
SCRIPT = ROOT / "scripts" / "evaluate_direction_models_5d_calibrated.py"


def _rising_closes(n, start=100.0, step=0.001):
    """Deterministic rising closes (every 5-day move is up)."""
    closes = [start]
    for _ in range(1, n):
        closes.append(closes[-1] * (1.0 + step))
    return closes


def _oscillating_closes(n, start=100.0):
    """Deterministic oscillating closes (up/down alternating days)."""
    closes = [start]
    for i in range(1, n):
        closes.append(closes[-1] * (1.0 + (0.01 if i % 2 else -0.01)))
    return closes


# ---------------------------------------------------------------------------
# Walk-forward with calibration
# ---------------------------------------------------------------------------

def test_calibrate_default_is_raw():
    """Default walk-forward is unchanged from 11.3: raw probs,
    every fold flagged uncalibrated."""
    result = dm5.walk_forward_direction_5d(_rising_closes(300), "SPY")
    assert result["n_test"] == 43
    for fold in result["folds"]:
        assert fold["probs"] == fold["raw_probs"]
        assert all(not flag for flag in fold["calibrated"].values())


def test_calibrated_flags_turn_on_after_min_folds():
    """Calibration starts only once >= 30 past folds exist."""
    result = dm5.walk_forward_direction_5d(
        _oscillating_closes(320), "SPY", calibrate=True)
    assert result["n_test"] == 63
    for i, fold in enumerate(result["folds"]):
        expected = i >= dm5.CALIBRATION_MIN_FOLDS_5D
        assert all(flag == expected
                   for flag in fold["calibrated"].values()), i
        for model in dm5.MODELS_5D:
            assert 0.0 <= fold["probs"][model] <= 1.0
    # The first 30 folds issue raw probabilities verbatim.
    for fold in result["folds"][:dm5.CALIBRATION_MIN_FOLDS_5D]:
        assert fold["probs"] == fold["raw_probs"]
    # Later folds are actually moved by calibration somewhere.
    later = result["folds"][dm5.CALIBRATION_MIN_FOLDS_5D:]
    assert any(fold["probs"][m] != fold["raw_probs"][m]
               for fold in later for m in dm5.MODELS_5D)


def test_calibrated_prob_uses_past_folds_only():
    """Fold j's calibrated probability is exactly the Platt fit
    on folds 0..j-1 — no look-ahead, by recomputation."""
    result = dm5.walk_forward_direction_5d(
        _oscillating_closes(320), "SPY", calibrate=True)
    folds = result["folds"]
    for j in (30, 40, 55):
        fold = folds[j]
        assert fold["calibrated"]["logistic_gd"]
        for model in dm5.MODELS_5D:
            past_raw = [f["raw_probs"][model] for f in folds[:j]]
            past_out = [f["outcome"] for f in folds[:j]]
            fit = platt_calibrate(past_raw, past_out)
            expected = calibrated_probability(
                fold["raw_probs"][model], fit["a"], fit["b"])
            assert fold["probs"][model] == pytest.approx(expected), (
                model, j)


def test_changing_later_closes_does_not_change_earlier_folds():
    """No look-ahead across the series: changing the tail of the
    closes leaves every earlier fold's issued probabilities
    untouched."""
    closes = _oscillating_closes(320)
    before = dm5.walk_forward_direction_5d(closes, "SPY", calibrate=True)
    changed = closes[:300] + [c * 1.05 for c in closes[300:]]
    after = dm5.walk_forward_direction_5d(changed, "SPY", calibrate=True)
    # Folds with origin < 295 cannot see closes >= 300 (features
    # use closes up to the origin; labels use close origin+5).
    for f_before, f_after in zip(before["folds"][:40],
                                 after["folds"][:40]):
        assert f_before["probs"] == f_after["probs"]
        assert f_before["raw_probs"] == f_after["raw_probs"]
        assert f_before["calibrated"] == f_after["calibrated"]


# ---------------------------------------------------------------------------
# Calibrated-vs-raw comparison
# ---------------------------------------------------------------------------

def _fake_calibrated_results(cal_probs, raw_probs, outcomes,
                             symbols=("SPY",)):
    """Walk-forward-shaped results with prescribed calibrated/raw
    probabilities. ``cal_probs`` / ``raw_probs`` map model name to
    a per-fold probability function of the outcome (a callable
    taking the outcome) or a constant."""
    def _resolve(spec, outcome):
        return spec(outcome) if callable(spec) else spec

    out = []
    for symbol in symbols:
        folds = []
        for i, outcome in enumerate(outcomes):
            folds.append({
                "origin": 252 + i, "outcome": outcome, "regime": "low",
                "probs": {m: _resolve(p, outcome)
                          for m, p in cal_probs.items()},
                "raw_probs": {m: _resolve(p, outcome)
                              for m, p in raw_probs.items()},
                "calibrated": {m: True for m in dm5.MODELS_5D},
                "baselines": {"coin_flip": 0.5, "base_rate": 0.5,
                              "direction_rule": 0.5},
                "direction_rule_fallback": False,
            })
        out.append({"symbol": symbol, "n_closes": 300,
                    "train_size": 252, "n_test": len(folds),
                    "folds": folds})
    return out


def _all_models(value):
    return {m: value for m in dm5.MODELS_5D}


def test_compare_calibrated_beats_raw_only():
    # Calibrated is anti-predictive but less so than raw: it
    # beats raw and still loses to the coin flip.
    results = _fake_calibrated_results(
        _all_models(lambda o: 0.3 if o == 1 else 0.7),
        _all_models(lambda o: 0.2 if o == 1 else 0.8),
        [1, 0] * 50)
    compared = dm5.compare_calibrated_direction_models_5d(results)
    assert compared["n_folds"] == 100
    assert compared["n_symbols"] == 1
    for model in dm5.MODELS_5D:
        entry = compared["models"][model]
        assert entry["mean_brier_calibrated"] == pytest.approx(0.49)
        assert entry["mean_brier_raw"] == pytest.approx(0.64)
        assert entry["mean_brier_diff"] == pytest.approx(-0.15)
        assert entry["ci_95"][1] < 0
        assert entry["beats_raw"] is True
        assert entry["vs_coin_flip"]["beats_coin_flip"] is False
        assert entry["bar_cleared"] == "raw"


def test_compare_calibrated_beats_coin_flip():
    # Calibrated 0.6/0.4 in the right direction: Brier 0.16,
    # beats raw (0.5) and the coin flip (0.25) on every symbol.
    results = _fake_calibrated_results(
        _all_models(lambda o: 0.6 if o == 1 else 0.4),
        _all_models(0.5),
        [1, 0] * 50, symbols=("SPY", "AAPL"))
    compared = dm5.compare_calibrated_direction_models_5d(results)
    for model in dm5.MODELS_5D:
        entry = compared["models"][model]
        assert entry["mean_brier_calibrated"] == pytest.approx(0.16)
        assert entry["beats_raw"] is True
        assert entry["vs_coin_flip"]["beats_coin_flip"] is True
        assert entry["vs_coin_flip"]["per_symbol_beats_coin_flip"] == {
            "SPY": True, "AAPL": True}
        assert entry["bar_cleared"] == "coin_flip"


def test_compare_calibrated_no_edge_when_identical():
    results = _fake_calibrated_results(
        _all_models(0.6), _all_models(0.6), [1, 0] * 50)
    compared = dm5.compare_calibrated_direction_models_5d(results)
    for model in dm5.MODELS_5D:
        entry = compared["models"][model]
        assert entry["mean_brier_diff"] == pytest.approx(0.0)
        assert entry["beats_raw"] is False
        assert entry["bar_cleared"] == "neither"


def test_compare_calibrated_no_edge_when_ci_straddles_zero():
    # Calibrated 0.6 always vs raw 0.5: the per-fold diffs are
    # constant and positive, so the CI sits above zero, not below.
    results = _fake_calibrated_results(
        _all_models(lambda o: 0.6),
        _all_models(0.5),
        [1, 0] * 50)
    compared = dm5.compare_calibrated_direction_models_5d(results)
    for model in dm5.MODELS_5D:
        entry = compared["models"][model]
        # Calibrated 0.6 always: Brier 0.26 vs raw 0.25 — worse,
        # and the per-fold diffs are constant, so the CI sits
        # above zero, not below.
        assert entry["beats_raw"] is False
        assert entry["bar_cleared"] == "neither"


def test_compare_calibrated_per_symbol_briers():
    results = _fake_calibrated_results(
        _all_models(lambda o: 0.6 if o == 1 else 0.4),
        _all_models(0.5),
        [1, 0] * 50, symbols=("SPY", "AAPL"))
    compared = dm5.compare_calibrated_direction_models_5d(results)
    for model in dm5.MODELS_5D:
        entry = compared["models"][model]
        assert entry["per_symbol_brier_calibrated"] == {
            "SPY": pytest.approx(0.16), "AAPL": pytest.approx(0.16)}
        assert entry["per_symbol_brier_raw"] == {
            "SPY": pytest.approx(0.25), "AAPL": pytest.approx(0.25)}


def test_compare_calibrated_is_deterministic():
    results = _fake_calibrated_results(
        _all_models(lambda o: 0.3 if o == 1 else 0.7),
        _all_models(lambda o: 0.2 if o == 1 else 0.8),
        [1, 0] * 50)
    first = dm5.compare_calibrated_direction_models_5d(results)
    second = dm5.compare_calibrated_direction_models_5d(results)
    assert first == second


def test_compare_calibrated_rejects_bad_inputs():
    with pytest.raises(ValueError, match="no walk-forward results"):
        dm5.compare_calibrated_direction_models_5d([])
    with pytest.raises(ValueError, match="no folds"):
        dm5.compare_calibrated_direction_models_5d(
            [{"symbol": "SPY", "n_closes": 300, "train_size": 252,
              "n_test": 0, "folds": []}])
    # A fold without raw_probs cannot be compared: the error
    # must say to run with calibrate=True.
    raw_only = dm5.walk_forward_direction_5d(_rising_closes(300), "SPY")
    del raw_only["folds"][0]["raw_probs"]
    with pytest.raises(ValueError, match="calibrate=True"):
        dm5.compare_calibrated_direction_models_5d(raw_only)


# ---------------------------------------------------------------------------
# Eval script
# ---------------------------------------------------------------------------

def test_calibrated_eval_script_fails_without_fixture(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(tmp_path / "missing.json"),
         "--output", str(tmp_path / "out.json")],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 2
    assert "fixture missing" in proc.stderr
    assert not (tmp_path / "out.json").exists()


# ---------------------------------------------------------------------------
# Full fixture (slow — runs nightly)
# ---------------------------------------------------------------------------

@pytest.mark.slow
def test_calibrated_eval_script_on_committed_fixture(tmp_path):
    """The full calibrated 5-day eval on the committed fixture,
    end to end.

    Runs the calibrated eval script (walk-forward with expanding
    Platt calibration + calibrated-vs-raw comparison) and pins
    the structural facts: 3 symbols, 499 closes each, 242 folds
    per symbol (origins 252..493), 726 pooled, 636 calibrated
    folds (the first 30 per symbol are issued raw), all four
    models with a bar_cleared verdict. The verdicts themselves
    are whatever the data says — they are asserted in the model
    card, not pinned here.
    """
    assert FIXTURE.exists()
    out = tmp_path / "direction-5d-calibrated-eval-results.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(FIXTURE), "--date", "2026-12-02",
         "--output", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "VERDICT:" in proc.stdout
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["symbols"] == ["SPY", "AAPL", "VT"]
    assert summary["pooled"]["n_folds"] == 726
    assert summary["pooled"]["n_symbols"] == 3
    assert summary["pooled"]["n_calibrated_folds"] == 636
    assert summary["calibration"]["min_past_folds"] == 30
    for row in summary["per_symbol"]:
        assert row["n_closes"] == 499
        assert row["n_test"] == 242
        assert row["n_calibrated_folds"] == 212
        assert row["last_date"] == "2026-11-27"
    for model in dm5.MODELS_5D:
        entry = summary["pooled"]["models"][model]
        assert entry["bar_cleared"] in ("raw", "coin_flip", "neither")
        assert set(entry["per_symbol_brier_calibrated"]) == {
            "SPY", "AAPL", "VT"}
        assert set(entry["per_symbol_brier_raw"]) == {
            "SPY", "AAPL", "VT"}
        assert entry["calibrated_only"]["n_folds"] == 636
    # Determinism: a second run reproduces the pooled numbers.
    out2 = tmp_path / "direction-5d-calibrated-eval-results-2.json"
    proc2 = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(FIXTURE), "--date", "2026-12-02",
         "--output", str(out2)],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc2.returncode == 0, proc2.stderr[-2000:]
    summary2 = json.loads(out2.read_text(encoding="utf-8"))
    assert summary2["pooled"] == summary["pooled"]
