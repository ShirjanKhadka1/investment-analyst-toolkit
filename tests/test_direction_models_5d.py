"""Tests for the 5-day direction evaluation (Round 11, PR 11.3).

Fast tests run on synthetic series only — no network. The one
full-fixture test (walk-forward + comparison on the committed
``examples/direction-5d-2026-11-30.json``) is marked slow and
runs nightly, like the other full walk-forward evaluations.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import direction_models_5d as dm5

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "direction-5d-2026-11-30.json"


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
# Features
# ---------------------------------------------------------------------------

def test_features_warm_up_and_known_answers():
    closes = _rising_closes(260)
    feats = dm5.direction_features_5d(closes)
    assert len(feats) == 260
    assert all(f is None for f in feats[:200])
    assert feats[200] is not None
    row = feats[200]
    # Rising 0.1% a day: mom5 = (1.001**5 - 1), mom20 = (1.001**20 - 1).
    assert row["mom5"] == pytest.approx(1.001 ** 5 - 1)
    assert row["mom20"] == pytest.approx(1.001 ** 20 - 1)
    # Flat-ish rising series: price above its 200-day mean.
    assert row["dist200"] > 0
    # RSI of a monotonically rising series is 100 -> scaled 1.0.
    assert row["rsi14"] == pytest.approx(1.0)
    # Constant 0.1% daily returns: population std of the last 30 is 0.
    assert row["vol30"] == pytest.approx(0.0, abs=1e-12)


def test_features_no_look_ahead():
    closes = _oscillating_closes(260)
    before = dm5.direction_features_5d(closes)
    # Append a future close: every earlier row must be unchanged.
    after = dm5.direction_features_5d(closes + [closes[-1] * 1.5])
    assert before == after[:260]


def test_features_reject_non_positive_closes():
    closes = _rising_closes(260)
    closes[100] = 0.0
    with pytest.raises(ValueError, match="positive"):
        dm5.direction_features_5d(closes)


def test_feature_rows_5d_label_and_tie_rule():
    closes = _rising_closes(260)
    X, y, indices = dm5.feature_rows_5d(closes)
    # Rows start at 200 and run to len-6 (need close at i+5).
    assert indices[0] == 200
    assert indices[-1] == 260 - 5 - 1
    assert all(v == 1 for v in y)  # rising series: every 5-day move up
    assert len(X[0]) == 5
    # Flat series: close[i+5] == close[i] counts as down (0).
    flat = [100.0] * 260
    _X, y_flat, _idx = dm5.feature_rows_5d(flat)
    assert all(v == 0 for v in y_flat)


def test_score_fixed_weights_are_the_8d2_mapping():
    # Only mom5 nonzero (standardised): sigmoid(0.3 * 2).
    assert dm5.score_fixed_proba([2.0, 0.0, 0.0, 0.0, 0.0],
                                 [0.0] * 5, [1.0] * 5) == pytest.approx(
        1.0 / (1.0 + math.exp(-0.6)))
    # Only vol30 nonzero: sigmoid(-0.2 * 2) — volatility weighs negative.
    assert dm5.score_fixed_proba([0.0, 0.0, 0.0, 0.0, 2.0],
                                 [0.0] * 5, [1.0] * 5) == pytest.approx(
        1.0 / (1.0 + math.exp(0.4)))
    # Zero training std maps the feature to 0 (no division by zero).
    assert dm5.score_fixed_proba([5.0, 0.0, 0.0, 0.0, 0.0],
                                 [0.0] * 5, [0.0, 1.0, 1.0, 1.0, 1.0]
                                 ) == pytest.approx(0.5)


# ---------------------------------------------------------------------------
# Walk-forward
# ---------------------------------------------------------------------------

def test_walk_forward_5d_small_series():
    closes = _rising_closes(300)
    result = dm5.walk_forward_direction_5d(closes, "SPY")
    # Origins 252..294 (len-6 = 294): 43 folds.
    assert result["n_test"] == 43
    assert result["train_size"] == 252
    for fold in result["folds"]:
        assert fold["outcome"] == 1  # rising series
        for model in dm5.MODELS_5D:
            p = fold["probs"][model]
            assert 0.0 <= p <= 1.0
        assert fold["baselines"]["coin_flip"] == 0.5
        # Training labels are all 1: base rate is 1.0.
        assert fold["baselines"]["base_rate"] == pytest.approx(1.0)
        assert fold["regime"] in ("high", "low")


def test_walk_forward_5d_rule_fallback_for_unknown_symbol():
    closes = _oscillating_closes(300)
    result = dm5.walk_forward_direction_5d(closes, "FAKE")
    assert result["n_test"] > 0
    # No pre-registered rule for FAKE: the rule baseline falls
    # back to the base rate on every fold.
    assert all(f["direction_rule_fallback"] for f in result["folds"])
    assert all(f["baselines"]["direction_rule"]
               == f["baselines"]["base_rate"] for f in result["folds"])


def test_walk_forward_5d_rejects_bad_inputs():
    with pytest.raises(ValueError, match="non-empty string"):
        dm5.walk_forward_direction_5d(_rising_closes(300), "")
    with pytest.raises(ValueError, match="test set"):
        dm5.walk_forward_direction_5d(_rising_closes(300), "SPY",
                                      train_size=0)
    with pytest.raises(ValueError, match="positive"):
        dm5.walk_forward_direction_5d(
            [100.0] * 150 + [0.0] + [100.0] * 149, "SPY")


# ---------------------------------------------------------------------------
# Decision rule
# ---------------------------------------------------------------------------

def _fake_results(model_probs, base_probs, outcomes, symbols=("SPY",)):
    """Walk-forward-shaped results with prescribed probabilities.

    ``model_probs`` / ``base_probs`` map model/baseline name to a
    per-fold probability (same every fold); ``outcomes`` is the
    per-fold outcome list, shared across symbols.
    """
    out = []
    for symbol in symbols:
        folds = []
        for i, outcome in enumerate(outcomes):
            folds.append({
                "origin": 252 + i, "outcome": outcome, "regime": "low",
                "probs": {m: p for m, p in model_probs.items()},
                "baselines": {b: p for b, p in base_probs.items()},
                "direction_rule_fallback": False,
            })
        out.append({"symbol": symbol, "n_closes": 300,
                    "train_size": 252, "n_test": len(folds),
                    "folds": folds})
    return out


def test_compare_5d_edge_when_model_beats_all_baselines():
    # 100 folds, 60 up / 40 down: the model forecasts 0.9 on up
    # folds and 0.1 on down folds — Brier 0.01, accuracy 1.0.
    outcomes = [1] * 60 + [0] * 40
    folds = []
    for i, outcome in enumerate(outcomes):
        p = 0.9 if outcome == 1 else 0.1
        folds.append({
            "origin": 252 + i, "outcome": outcome, "regime": "low",
            "probs": {"logistic_gd": p, "gaussian_nb": 0.5,
                      "score_fixed": 0.5, "logistic_regime": p},
            "baselines": {"coin_flip": 0.5, "base_rate": 0.6,
                          "direction_rule": 0.5},
            "direction_rule_fallback": False,
        })
    results = [{"symbol": "SPY", "n_closes": 400, "train_size": 252,
                "n_test": len(folds), "folds": folds}]
    compared = dm5.compare_direction_models_5d(results)
    lg = compared["models"]["logistic_gd"]
    assert lg["mean_brier"] == pytest.approx(0.01)
    assert lg["verdict"] == "edge"
    # Accuracy 1.0 > up-rate 0.6: the accuracy check passes.
    assert lg["accuracy_check_passes"] is True
    assert lg["accuracy_at_0.5"] == pytest.approx(1.0)
    for baseline in dm5.BASELINES_5D:
        assert lg["per_baseline"][baseline]["beats_baseline"] is True
    # The 0.5 models do not beat anything.
    assert compared["models"]["gaussian_nb"]["verdict"] == "no edge"


def test_compare_5d_no_edge_when_per_symbol_check_fails():
    # SPY: the model is near-perfect (Brier 0.01). VT: the model
    # forecasts 0.75 on every fold (Brier 0.2625, worse than the
    # 0.25 coin flip). Pooled Brier 0.136 beats every baseline
    # with the CI entirely below zero — but the per-symbol check
    # must still block "edge", because the win is one symbol's.
    outcomes = [1] * 60 + [0] * 40
    spy_folds = []
    vt_folds = []
    for i, outcome in enumerate(outcomes):
        p_spy = 0.9 if outcome == 1 else 0.1
        spy_folds.append({
            "origin": 252 + i, "outcome": outcome, "regime": "low",
            "probs": {"logistic_gd": p_spy, "gaussian_nb": 0.5,
                      "score_fixed": 0.5, "logistic_regime": 0.5},
            "baselines": {"coin_flip": 0.5, "base_rate": 0.6,
                          "direction_rule": 0.5},
            "direction_rule_fallback": False,
        })
        vt_folds.append({
            "origin": 252 + i, "outcome": outcome, "regime": "low",
            "probs": {"logistic_gd": 0.75, "gaussian_nb": 0.5,
                      "score_fixed": 0.5, "logistic_regime": 0.5},
            "baselines": {"coin_flip": 0.5, "base_rate": 0.6,
                          "direction_rule": 0.5},
            "direction_rule_fallback": False,
        })
    results = [
        {"symbol": "SPY", "n_closes": 400, "train_size": 252,
         "n_test": len(spy_folds), "folds": spy_folds},
        {"symbol": "VT", "n_closes": 400, "train_size": 252,
         "n_test": len(vt_folds), "folds": vt_folds},
    ]
    compared = dm5.compare_direction_models_5d(results)
    lg = compared["models"]["logistic_gd"]
    # The pooled check passes on the coin flip (mean Brier lower
    # AND the CI entirely below zero)...
    coin = lg["per_baseline"]["coin_flip"]
    assert lg["mean_brier"] < coin["baseline_brier"]
    assert coin["ci_95"][1] < 0
    # ...but VT does not beat the coin flip on its own, so the
    # per-symbol check blocks the edge.
    assert coin["per_symbol_beats"] == {"SPY": True, "VT": False}
    assert lg["verdict"] == "no edge"


def test_compare_5d_no_edge_when_accuracy_check_fails():
    # 60 up / 40 down. The model forecasts 0.7 on up folds and
    # 0.6 on down folds: Brier 0.198, beating every baseline
    # pooled with the CI entirely below zero — but it calls "up"
    # on every fold, so its accuracy is 0.6, exactly the up-rate.
    # The accuracy check (strictly greater than the up-rate) must
    # block "edge": the model's hard calls carry no signal beyond
    # always predicting up.
    outcomes = [1] * 60 + [0] * 40
    folds = []
    for i, outcome in enumerate(outcomes):
        p = 0.7 if outcome == 1 else 0.6
        folds.append({
            "origin": 252 + i, "outcome": outcome, "regime": "low",
            "probs": {"logistic_gd": p, "gaussian_nb": 0.5,
                      "score_fixed": 0.5, "logistic_regime": 0.5},
            "baselines": {"coin_flip": 0.5, "base_rate": 0.6,
                          "direction_rule": 0.5},
            "direction_rule_fallback": False,
        })
    results = [{"symbol": "SPY", "n_closes": 400, "train_size": 252,
                "n_test": len(folds), "folds": folds}]
    compared = dm5.compare_direction_models_5d(results)
    lg = compared["models"]["logistic_gd"]
    assert lg["mean_brier"] == pytest.approx(0.198)
    for baseline in dm5.BASELINES_5D:
        assert lg["per_baseline"][baseline]["beats_baseline"] is True
    assert lg["accuracy_at_0.5"] == pytest.approx(0.6)
    assert lg["pooled_up_rate"] == pytest.approx(0.6)
    assert lg["accuracy_check_passes"] is False
    assert lg["verdict"] == "no edge"


def test_compare_5d_regime_head_to_head_both_branches():
    outcomes = [1] * 60 + [0] * 40
    folds = []
    for i, outcome in enumerate(outcomes):
        p = 0.9 if outcome == 1 else 0.1
        folds.append({
            "origin": 252 + i, "outcome": outcome, "regime": "low",
            "probs": {"logistic_gd": 0.5, "gaussian_nb": 0.5,
                      "score_fixed": 0.5, "logistic_regime": p},
            "baselines": {"coin_flip": 0.5, "base_rate": 0.6,
                          "direction_rule": 0.5},
            "direction_rule_fallback": False,
        })
    results = [{"symbol": "SPY", "n_closes": 400, "train_size": 252,
                "n_test": len(folds), "folds": folds}]
    compared = dm5.compare_direction_models_5d(results)
    assert compared["regime_conditioning"]["verdict"] == "improves"
    # Swap them: the regime model is now the uninformative one.
    for fold in folds:
        fold["probs"]["logistic_gd"], fold["probs"]["logistic_regime"] = (
            fold["probs"]["logistic_regime"], fold["probs"]["logistic_gd"])
    compared = dm5.compare_direction_models_5d(results)
    assert compared["regime_conditioning"]["verdict"] == "no edge"


def test_compare_5d_bootstrap_is_deterministic():
    results = _fake_results(
        {"logistic_gd": 0.6, "gaussian_nb": 0.5, "score_fixed": 0.5,
         "logistic_regime": 0.6},
        {"coin_flip": 0.5, "base_rate": 0.6, "direction_rule": 0.5},
        [1, 0] * 50)
    first = dm5.compare_direction_models_5d(results)
    second = dm5.compare_direction_models_5d(results)
    assert first == second


def test_compare_5d_rejects_empty_results():
    with pytest.raises(ValueError, match="no walk-forward results"):
        dm5.compare_direction_models_5d([])
    with pytest.raises(ValueError, match="no folds"):
        dm5.compare_direction_models_5d(
            [{"symbol": "SPY", "n_closes": 300, "train_size": 252,
              "n_test": 0, "folds": []}])


# ---------------------------------------------------------------------------
# Eval script
# ---------------------------------------------------------------------------

def test_eval_script_fails_without_fixture(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts"
                             / "evaluate_direction_models_5d.py"),
         "--fixture", str(tmp_path / "missing.json"),
         "--output", str(tmp_path / "out.json")],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 2
    assert "fixture missing" in proc.stderr
    assert not (tmp_path / "out.json").exists()


# ---------------------------------------------------------------------------
# Fetch script: bar-completeness truncation
# ---------------------------------------------------------------------------

def test_fetch_truncation_keeps_complete_bars_and_drops_partial():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fetch_direction_5d_data",
        ROOT / "scripts" / "fetch_direction_5d_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # All bars complete (last 2026-11-27, a Friday whose session
    # closed long ago): nothing is dropped.
    pairs = [(f"2026-11-{d:02d}", 100.0 + d) for d in range(23, 28)]
    assert module._truncate_to_complete_bars(pairs, "SPY") == pairs
    # A trailing bar dated in the future is still in progress.
    future = pairs + [("2099-01-01", 200.0)]
    kept = module._truncate_to_complete_bars(future, "SPY")
    assert kept == pairs


# ---------------------------------------------------------------------------
# Full fixture (slow — runs nightly)
# ---------------------------------------------------------------------------

@pytest.mark.slow
def test_eval_script_on_committed_fixture(tmp_path):
    """The full 5-day eval on the committed fixture, end to end.

    Runs the eval script (walk-forward + comparison + reliability
    bins) and pins the structural facts: 3 symbols, 499 closes
    each, 242 folds per symbol (origins 252..493), 726 pooled,
    all four models with a verdict, both baselines tables present.
    The verdicts themselves are whatever the data says — they are
    asserted in the model card, not pinned here.
    """
    assert FIXTURE.exists()
    out = tmp_path / "direction-5d-eval-results.json"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts"
                             / "evaluate_direction_models_5d.py"),
         "--fixture", str(FIXTURE), "--date", "2026-11-30",
         "--output", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "VERDICT:" in proc.stdout
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["symbols"] == ["SPY", "AAPL", "VT"]
    assert summary["pooled"]["n_folds"] == 726
    assert summary["pooled"]["n_symbols"] == 3
    for row in summary["per_symbol"]:
        assert row["n_closes"] == 499
        assert row["n_test"] == 242
        assert row["last_date"] == "2026-11-27"
    for model in dm5.MODELS_5D:
        entry = summary["pooled"]["models"][model]
        assert entry["verdict"] in ("edge", "no edge")
        assert set(entry["per_baseline"]) == set(dm5.BASELINES_5D)
        for baseline in dm5.BASELINES_5D:
            assert "per_symbol_beats" in entry["per_baseline"][baseline]
            assert set(entry["per_baseline"][baseline]
                       ["per_symbol_beats"]) == {"SPY", "AAPL", "VT"}
    # Determinism: a second run reproduces the pooled numbers.
    out2 = tmp_path / "direction-5d-eval-results-2.json"
    proc2 = subprocess.run(
        [sys.executable, str(ROOT / "scripts"
                             / "evaluate_direction_models_5d.py"),
         "--fixture", str(FIXTURE), "--date", "2026-11-30",
         "--output", str(out2)],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc2.returncode == 0, proc2.stderr[-2000:]
    summary2 = json.loads(out2.read_text(encoding="utf-8"))
    assert summary2["pooled"] == summary["pooled"]
