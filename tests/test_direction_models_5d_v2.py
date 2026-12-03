"""Tests for the Round 13, PR 13.1 5-day direction v2 evaluation.

Fast tests run on synthetic series only — no network. The one
full-fixture test (the v2 eval script on the committed 4y
fixture) is marked slow and runs nightly, like the other full
walk-forward evaluations.
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import direction_models_5d as dm5

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "direction-5d-4y-2026-12-03.json"
SCRIPT = ROOT / "scripts" / "evaluate_direction_models_5d_v2.py"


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
# F8 features
# ---------------------------------------------------------------------------

def test_f8_features_known_answers():
    closes = _rising_closes(260)
    feats = dm5.direction_features_5d(closes, feature_set="F8")
    assert len(feats) == 260
    assert all(f is None for f in feats[:200])
    row = feats[200]
    assert set(row) == set(dm5.FEATURE_NAMES_5D_F8)
    # Rising 0.1% a day: mom60 = (1.001**60 - 1).
    assert row["mom60"] == pytest.approx(1.001 ** 60 - 1)
    # dist50: price above its 50-day mean on a rising series.
    assert row["dist50"] > 0
    # Constant 0.1% daily returns: both the 30-day and 90-day
    # return stds are 0, so vol_ratio is the neutral 1.0.
    assert row["vol30"] == pytest.approx(0.0, abs=1e-12)
    assert row["vol_ratio"] == pytest.approx(1.0)
    # The F5 features are unchanged by the F8 request.
    assert row["mom5"] == pytest.approx(1.001 ** 5 - 1)
    assert row["mom20"] == pytest.approx(1.001 ** 20 - 1)


def test_f8_vol_ratio_tracks_relative_volatility():
    # First 100 days calm (±0.1% alternating), then 100 days wild
    # (±2% alternating): at the end the 30-day vol is the wild vol
    # and the 90-day vol mixes calm + wild, so vol_ratio > 1.
    closes = [100.0]
    for i in range(1, 201):
        amp = 0.001 if i <= 150 else 0.02
        step = amp if i % 2 else -amp
        closes.append(closes[-1] * (1.0 + step))
    feats = dm5.direction_features_5d(closes, feature_set="F8")
    row = feats[200]
    assert row["vol_ratio"] > 1.0
    # And on the calm stretch alone the ratio is ~1 (both windows
    # see the same alternating returns).
    calm = [100.0]
    for i in range(1, 261):
        step = 0.001 if i % 2 else -0.001
        calm.append(calm[-1] * (1.0 + step))
    assert dm5.direction_features_5d(
        calm, feature_set="F8")[200]["vol_ratio"] == pytest.approx(1.0)


def test_f5_default_unchanged():
    closes = _rising_closes(260)
    feats = dm5.direction_features_5d(closes)
    assert set(feats[200]) == set(dm5.FEATURE_NAMES_5D)
    X5, y5, idx5 = dm5.feature_rows_5d(closes)
    X8, y8, idx8 = dm5.feature_rows_5d(closes, feature_set="F8")
    assert idx5 == idx8
    assert y5 == y8
    assert len(X5[0]) == 5
    assert len(X8[0]) == 8
    # The first five F8 columns are the F5 columns, in order.
    assert all(r8[:5] == r5 for r8, r5 in zip(X8, X5))


def test_feature_set_validation():
    closes = _rising_closes(260)
    with pytest.raises(ValueError, match="feature_set"):
        dm5.direction_features_5d(closes, feature_set="F9")
    with pytest.raises(ValueError, match="feature_set"):
        dm5.feature_rows_5d(closes, feature_set="F9")
    with pytest.raises(ValueError, match="F5 only"):
        dm5.walk_forward_direction_5d(
            closes, "SPY", feature_set="F8", models=("score_fixed",))
    with pytest.raises(ValueError, match="F8 only"):
        dm5.walk_forward_direction_5d(
            closes, "SPY", feature_set="F5", models=("knn15",))
    with pytest.raises(ValueError, match="unknown 5-day model"):
        dm5.walk_forward_direction_5d(
            closes, "SPY", models=("not_a_model",))


# ---------------------------------------------------------------------------
# knn15
# ---------------------------------------------------------------------------

def test_knn_separable_and_deterministic():
    X = [[0.0], [1.0], [2.0], [3.0], [10.0], [11.0], [12.0], [13.0]]
    y = [0, 0, 0, 0, 1, 1, 1, 1]
    knn = dm5.fit_knn(X, y, k=3)
    assert dm5.knn_proba(knn, [0.5]) == pytest.approx(0.0)
    assert dm5.knn_proba(knn, [12.5]) == pytest.approx(1.0)
    # A point between the clusters: the 3 nearest are the high
    # cluster's low end... (0.5 is 3 away from 3.0, 10.0 is 4.5
    # away) — the fraction is a count over exactly k neighbours.
    p = dm5.knn_proba(knn, [5.5])
    assert p in (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0)
    # Deterministic: same params, same row, same answer.
    assert dm5.knn_proba(knn, [5.5]) == p
    # k is capped at the training size.
    assert dm5.fit_knn(X, y, k=100)["k"] == len(X)
    with pytest.raises(ValueError, match="at least one training row"):
        dm5.fit_knn([], [])


def test_knn_standardisation_uses_training_window_only():
    # Two identical training rows far apart in one feature: the
    # standardisation must come from training, so a test row at
    # the training mean of that feature is at distance 0 on it.
    X = [[0.0, 100.0], [10.0, 100.0], [20.0, 100.0], [30.0, 100.0]]
    y = [0, 0, 1, 1]
    knn = dm5.fit_knn(X, y, k=2)
    # The second feature has zero training std: it contributes
    # nothing to the distance, whatever the test value is.
    assert dm5.knn_proba(knn, [5.0, 999.0]) == pytest.approx(
        dm5.knn_proba(knn, [5.0, 100.0]))


# ---------------------------------------------------------------------------
# adaboost_stumps
# ---------------------------------------------------------------------------

def test_adaboost_separable_stops_at_one_stump():
    rng = random.Random(1)
    X = [[rng.uniform(0, 5)] for _ in range(30)]
    X += [[rng.uniform(7, 12)] for _ in range(30)]
    y = [0] * 30 + [1] * 30
    boost = dm5.fit_adaboost_stumps(X, y)
    # One stump separates perfectly; boosting stops there (the
    # training error is already zero).
    assert boost["n_stumps"] == 1
    stump = boost["stumps"][0]
    assert 5.0 < stump["threshold"] < 7.0
    assert stump["polarity"] == 1
    assert dm5.adaboost_proba(boost, [2.0]) < 0.01
    assert dm5.adaboost_proba(boost, [10.0]) > 0.99


def test_adaboost_noisy_data_stays_bounded():
    rng = random.Random(7)
    # Pure noise: no stump can do much better than chance, so
    # boosting either stops early or adds weak stumps — either
    # way the probabilities stay in [0, 1] and finite.
    X = [[rng.uniform(0, 10)] for _ in range(60)]
    y = [rng.choice([0, 1]) for _ in range(60)]
    boost = dm5.fit_adaboost_stumps(X, y)
    assert 0 <= boost["n_stumps"] <= dm5.ADABOOST_STUMPS_5D
    for row in ([0.0], [5.0], [10.0]):
        p = dm5.adaboost_proba(boost, row)
        assert 0.0 <= p <= 1.0 and math.isfinite(p)
    # A constant feature cannot split: no stumps, prob 0.5.
    const = dm5.fit_adaboost_stumps([[3.0]] * 20, [0, 1] * 10)
    assert const["n_stumps"] == 0
    assert dm5.adaboost_proba(const, [3.0]) == pytest.approx(0.5)
    with pytest.raises(ValueError, match="at least one training row"):
        dm5.fit_adaboost_stumps([], [])


def test_adaboost_two_feature_threshold():
    # Two features; only the second separates. The stump must
    # pick feature 1, not feature 0.
    rng = random.Random(3)
    X = [[rng.uniform(0, 10), rng.uniform(0, 5)] for _ in range(30)]
    X += [[rng.uniform(0, 10), rng.uniform(7, 12)] for _ in range(30)]
    y = [0] * 30 + [1] * 30
    boost = dm5.fit_adaboost_stumps(X, y)
    assert boost["n_stumps"] == 1
    assert boost["stumps"][0]["feature"] == 1


# ---------------------------------------------------------------------------
# v2 walk-forward
# ---------------------------------------------------------------------------

def test_walk_forward_v2_smoke():
    closes = _oscillating_closes(300)
    wf = dm5.walk_forward_direction_5d_v2(
        closes, "SPY", train_size=252, calibrate=True)
    assert wf["n_test"] == 43
    assert wf["models"] == list(dm5.MODELS_5D_V2)
    assert wf["feature_sets"] == {
        "F5": list(dm5.MODELS_5D), "F8": list(dm5.MODELS_5D_F8)}
    for fold in wf["folds"]:
        assert set(fold["probs"]) == set(dm5.MODELS_5D_V2)
        assert set(fold["raw_probs"]) == set(dm5.MODELS_5D_V2)
        assert set(fold["calibrated"]) == set(dm5.MODELS_5D_V2)
        for model in dm5.MODELS_5D_V2:
            assert 0.0 <= fold["probs"][model] <= 1.0
            assert 0.0 <= fold["raw_probs"][model] <= 1.0
    # Calibration is off for the first 30 folds, on afterwards.
    assert all(not f["calibrated"]["knn15"] for f in wf["folds"][:30])
    assert all(f["calibrated"]["knn15"] for f in wf["folds"][30:])
    # ensemble_mean is the mean of the F8 members, not the F5
    # entries of the same names: check against a separate F8 run.
    wf8 = dm5.walk_forward_direction_5d(
        closes, "SPY", train_size=252, calibrate=True,
        feature_set="F8", models=dm5.MODELS_5D_F8)
    for fold, fold8 in zip(wf["folds"], wf8["folds"]):
        assert fold["origin"] == fold8["origin"]
        assert fold["raw_probs"]["ensemble_mean"] == pytest.approx(
            (fold8["raw_probs"]["gaussian_nb"]
             + fold8["raw_probs"]["logistic_gd"]) / 2.0)
        assert fold["probs"]["ensemble_mean"] == pytest.approx(
            (fold8["probs"]["gaussian_nb"]
             + fold8["probs"]["logistic_gd"]) / 2.0)


def test_walk_forward_v2_f5_entries_match_standalone_run():
    closes = _oscillating_closes(300)
    wf = dm5.walk_forward_direction_5d_v2(
        closes, "SPY", train_size=252, calibrate=True)
    wf5 = dm5.walk_forward_direction_5d(
        closes, "SPY", train_size=252, calibrate=True)
    for fold, fold5 in zip(wf["folds"], wf5["folds"]):
        for model in dm5.MODELS_5D:
            assert fold["probs"][model] == fold5["probs"][model]
            assert fold["raw_probs"][model] == fold5["raw_probs"][model]
            assert fold["calibrated"][model] == fold5["calibrated"][model]


# ---------------------------------------------------------------------------
# v2 comparison
# ---------------------------------------------------------------------------

def _fake_v2_results(cal_fn, raw_fn, outcomes, symbols=("SPY",)):
    """Fake v2 walk-forward results: every model issues cal_fn /
    raw_fn of the outcome, so the comparison is fully controlled."""
    results = []
    for symbol in symbols:
        folds = []
        for i, outcome in enumerate(outcomes):
            folds.append({
                "origin": 252 + i, "outcome": outcome,
                "regime": "low",
                "probs": {m: cal_fn(outcome)
                          for m in dm5.MODELS_5D_V2},
                "raw_probs": {m: raw_fn(outcome)
                              for m in dm5.MODELS_5D_V2},
                "calibrated": {m: True for m in dm5.MODELS_5D_V2},
                "baselines": {"coin_flip": 0.5, "base_rate": 0.5,
                              "direction_rule": 0.5},
                "direction_rule_fallback": False,
            })
        results.append({"symbol": symbol, "n_closes": 300,
                        "train_size": 252, "n_test": len(folds),
                        "folds": folds})
    return results


def test_compare_v2_new_model_clears_coin_flip_bar():
    # A new model issuing 0.9 on up folds and 0.1 on down folds
    # (Brier 0.01) while raw issues 0.5: it beats raw AND the
    # coin flip, on every symbol.
    results = _fake_v2_results(
        lambda o: 0.9 if o == 1 else 0.1,
        lambda o: 0.5,
        [1, 0] * 50, symbols=("SPY", "AAPL"))
    compared = dm5.compare_direction_models_5d_v2(results)
    assert compared["n_folds"] == 200
    for model in dm5.NEW_MODELS_5D_V2:
        entry = compared["models"][model]
        assert entry["is_new"] is True
        assert entry["mean_brier_calibrated"] == pytest.approx(0.01)
        assert entry["beats_raw"] is True
        assert entry["vs_coin_flip"]["beats_coin_flip"] is True
        assert entry["bar_cleared"] == "coin_flip"
    for model in dm5.MODELS_5D:
        assert compared["models"][model]["is_new"] is False


def test_compare_v2_per_symbol_check_blocks_coin_flip():
    # Great pooled, terrible on AAPL: the per-symbol check must
    # block the coin-flip bar. (SPY issues 0.9/0.1, AAPL issues
    # 0.1/0.9 — inverted.)
    spy = _fake_v2_results(lambda o: 0.9 if o == 1 else 0.1,
                           lambda o: 0.5, [1, 0] * 50, symbols=("SPY",))
    aapl = _fake_v2_results(lambda o: 0.1 if o == 1 else 0.9,
                            lambda o: 0.5, [1, 0] * 50, symbols=("AAPL",))
    compared = dm5.compare_direction_models_5d_v2(spy + aapl)
    for model in dm5.NEW_MODELS_5D_V2:
        entry = compared["models"][model]
        assert entry["vs_coin_flip"]["beats_coin_flip"] is False
        assert entry["bar_cleared"] == "neither"


def test_compare_v2_deterministic_and_rejects_bad_inputs():
    results = _fake_v2_results(
        lambda o: 0.3 if o == 1 else 0.7,
        lambda o: 0.2 if o == 1 else 0.8,
        [1, 0] * 50)
    first = dm5.compare_direction_models_5d_v2(results)
    second = dm5.compare_direction_models_5d_v2(results)
    assert first == second
    with pytest.raises(ValueError, match="no walk-forward results"):
        dm5.compare_direction_models_5d_v2([])
    with pytest.raises(ValueError, match="no folds"):
        dm5.compare_direction_models_5d_v2(
            [{"symbol": "SPY", "n_closes": 300, "train_size": 252,
              "n_test": 0, "folds": []}])
    # A fold missing the v2 entries cannot be compared.
    bad = dm5.walk_forward_direction_5d(_rising_closes(300), "SPY")
    with pytest.raises(ValueError, match="v2 entries"):
        dm5.compare_direction_models_5d_v2(bad)


# ---------------------------------------------------------------------------
# Eval script
# ---------------------------------------------------------------------------

def test_v2_eval_script_fails_without_fixture(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(tmp_path / "missing.json"),
         "--output", str(tmp_path / "out.json")],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 2
    assert "fixture missing" in proc.stderr
    assert not (tmp_path / "out.json").exists()


def test_v2_eval_script_rejects_short_fixture(tmp_path):
    fixture = {"run_date": "2026-12-03", "as_of": "2026-12-03",
               "symbols": ["SPY", "AAPL", "VT"], "range": "4y",
               "series": {}}
    for symbol in ("SPY", "AAPL", "VT"):
        pairs = [[f"2022-12-{5 + i:02d}", 100.0 + i]
                 for i in range(100)]
        fixture["series"][symbol] = {"symbol": symbol, "pairs": pairs}
    path = tmp_path / "short.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(path),
         "--output", str(tmp_path / "out.json")],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 2
    assert "need >= 950" in proc.stderr
    assert not (tmp_path / "out.json").exists()


# ---------------------------------------------------------------------------
# Full fixture (slow — runs nightly)
# ---------------------------------------------------------------------------

@pytest.mark.slow
def test_v2_eval_script_on_committed_fixture(tmp_path):
    """The full v2 5-day eval on the committed 4y fixture, end
    to end.

    Runs the v2 eval script (F5 + F8 walk-forward with expanding
    Platt calibration + the 13.1 comparison) and pins the
    structural facts: 3 symbols, 1001 closes each, 744 folds
    per symbol (origins 252..995), 2232 pooled, 2142 calibrated
    folds (the first 30 per symbol are issued raw), all seven
    entries with a bar_cleared verdict. The verdicts themselves
    are whatever the data says — they are asserted in the model
    card, not pinned here. Determinism of the seeded comparison
    is pinned in-memory by test_compare_v2_deterministic...;
    the walk-forward itself uses no randomness (no RNG anywhere
    in the fits), so one full run is enough here.
    """
    assert FIXTURE.exists()
    out = tmp_path / "direction-5d-v2-eval-results.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(FIXTURE), "--date", "2026-12-03",
         "--output", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "VERDICT:" in proc.stdout
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["symbols"] == ["SPY", "AAPL", "VT"]
    assert summary["pooled"]["n_folds"] == 2232
    assert summary["pooled"]["n_symbols"] == 3
    assert summary["pooled"]["n_calibrated_folds"] == 2142
    assert summary["calibration"]["min_past_folds"] == 30
    assert summary["fixture_as_of"] == "2026-12-03"
    for row in summary["per_symbol"]:
        assert row["n_closes"] == 1001
        assert row["n_test"] == 744
        assert row["n_calibrated_folds"] == 714
        assert row["first_date"] == "2022-12-05"
        assert row["last_date"] == "2026-12-01"
    for model in dm5.MODELS_5D_V2:
        entry = summary["pooled"]["models"][model]
        assert entry["bar_cleared"] in ("raw", "coin_flip", "neither")
        assert set(entry["per_symbol_brier_calibrated"]) == {
            "SPY", "AAPL", "VT"}
        assert set(entry["per_symbol_brier_raw"]) == {
            "SPY", "AAPL", "VT"}
        assert entry["calibrated_only"]["n_folds"] == 2142
    # The 11.3-window subset exists and is smaller than the full run.
    assert 0 < summary["window_11_3_subset"]["n_folds"] < 2232
    assert summary["verdict"] in ("EDGE", "NO EDGE")


# ---------------------------------------------------------------------------
# Round 14.1: symbols from the fixture, --min-symbol-beats rule
# ---------------------------------------------------------------------------

def _load_eval_script():
    """Import scripts/evaluate_direction_models_5d_v2.py as a module."""
    import importlib.util
    path = ROOT / "scripts" / "evaluate_direction_models_5d_v2.py"
    spec = importlib.util.spec_from_file_location(
        "evaluate_direction_models_5d_v2", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_fetch_script():
    """Import scripts/fetch_direction_5d_data.py as a module."""
    import importlib.util
    path = ROOT / "scripts" / "fetch_direction_5d_data.py"
    spec = importlib.util.spec_from_file_location(
        "fetch_direction_5d_data", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _vs_entry(mean_brier, mean_diff, ci_hi, per_symbol_beats):
    return {
        "mean_brier_calibrated": mean_brier,
        "vs_coin_flip": {
            "mean_brier_diff": mean_diff,
            "ci_95": [-0.02, ci_hi],
            "per_symbol_beats_coin_flip": per_symbol_beats,
        },
    }


def test_model_clears_coin_flip_bar_every_symbol_rule():
    eval_mod = _load_eval_script()
    # Pooled edge + every symbol beats: clears under the 13.1 rule.
    entry = _vs_entry(0.2336, -0.0164, -0.0105,
                      {"SPY": True, "AAPL": True, "VT": True})
    assert eval_mod._model_clears_coin_flip_bar(entry, None) is True
    # One symbol misses: blocked under the 13.1 rule.
    entry = _vs_entry(0.2336, -0.0164, -0.0105,
                      {"SPY": True, "AAPL": False, "VT": True})
    assert eval_mod._model_clears_coin_flip_bar(entry, None) is False
    # CI straddling zero blocks it even when every symbol beats.
    entry = _vs_entry(0.2445, -0.0055, 0.000009,
                      {"SPY": True, "AAPL": True, "VT": True})
    assert eval_mod._model_clears_coin_flip_bar(entry, None) is False


def test_model_clears_coin_flip_bar_five_of_six_rule():
    eval_mod = _load_eval_script()
    five_of_six = {"MSFT": True, "NVDA": True, "AMZN": True,
                   "QQQ": True, "IWM": True, "GLD": False}
    entry = _vs_entry(0.2336, -0.0164, -0.0105, five_of_six)
    # 5 of 6 clears the 14.1 rule...
    assert eval_mod._model_clears_coin_flip_bar(entry, 5) is True
    # ...but not the 13.1 every-symbol rule.
    assert eval_mod._model_clears_coin_flip_bar(entry, None) is False
    four_of_six = dict(five_of_six, IWM=False)
    entry = _vs_entry(0.2336, -0.0164, -0.0105, four_of_six)
    assert eval_mod._model_clears_coin_flip_bar(entry, 5) is False
    # Pooled Brier at/above the coin flip blocks it regardless.
    entry = _vs_entry(0.2500, -0.001, -0.0005, five_of_six)
    assert eval_mod._model_clears_coin_flip_bar(entry, 5) is False


def test_subset_stats_reads_symbols_and_applies_min_beats():
    eval_mod = _load_eval_script()
    symbols = ("MSFT", "NVDA", "AMZN", "QQQ", "IWM", "GLD")
    folds = []
    for symbol in symbols:
        for i in range(20):
            outcome = 1 if i % 2 else 0
            # knn15 issues a good probability everywhere except
            # GLD, where it issues the wrong side (Brier 0.81).
            good = 0.9 if outcome == 1 else 0.1
            bad = 0.1 if outcome == 1 else 0.9
            p = bad if symbol == "GLD" else good
            folds.append((symbol, {
                "probs": {m: p for m in dm5.MODELS_5D_V2},
                "raw_probs": {m: 0.5 for m in dm5.MODELS_5D_V2},
                "outcome": outcome,
                "baselines": {"coin_flip": 0.5},
            }))
    stats = eval_mod._subset_stats(
        folds, dm5.MODELS_5D_V2, 200, 20261130, symbols,
        min_symbol_beats=5)
    entry = stats["models"]["knn15"]
    assert set(entry["per_symbol_brier"]) == set(symbols)
    assert entry["per_symbol_brier"]["GLD"] == pytest.approx(0.81)
    assert entry["vs_coin_flip"]["per_symbol_beats_coin_flip"] == {
        "MSFT": True, "NVDA": True, "AMZN": True,
        "QQQ": True, "IWM": True, "GLD": False}
    # 5 of 6 beat the coin flip and the pooled CI excludes zero,
    # so the 14.1 rule clears it where the every-symbol rule
    # would not.
    assert entry["vs_coin_flip"]["beats_coin_flip"] is True
    stats_all = eval_mod._subset_stats(
        folds, dm5.MODELS_5D_V2, 200, 20261130, symbols)
    assert stats_all["models"]["knn15"]["vs_coin_flip"][
        "beats_coin_flip"] is False


def test_v2_eval_script_rejects_fixture_missing_a_listed_symbol(
        tmp_path):
    eval_mod = _load_eval_script()
    # GLD is listed FIRST so the script hits the missing series
    # before running any walk-forward (a missing symbol listed
    # after a present one would only fail after that symbol's
    # full evaluation).
    fixture = {"run_date": "2026-12-03", "as_of": "2026-12-03",
               "symbols": ["GLD", "MSFT", "NVDA", "AMZN", "QQQ", "IWM"],
               "range": "4y", "series": {}}
    for symbol in ("MSFT", "NVDA", "AMZN", "QQQ", "IWM"):
        pairs = [[f"2022-12-{5 + i:02d}", 100.0 + i]
                 for i in range(1000)]
        fixture["series"][symbol] = {"symbol": symbol, "pairs": pairs}
    path = tmp_path / "missing-symbol.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(path),
         "--output", str(tmp_path / "out.json")],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 2
    assert "has no series for GLD" in proc.stderr
    assert not (tmp_path / "out.json").exists()


def test_v2_eval_script_rejects_min_symbol_beats_zero(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(FIXTURE),
         "--min-symbol-beats", "0",
         "--output", str(tmp_path / "out.json")],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 2
    assert "--min-symbol-beats must be >= 1" in proc.stderr
    assert not (tmp_path / "out.json").exists()


def test_fetch_direction_5d_symbols_option(tmp_path, monkeypatch):
    """--symbols controls the fetched symbols; the default
    reproduces the 13.1 list. No network: the Yahoo fetch is
    stubbed and the bar-completeness truncation is bypassed.
    """
    fetch_mod = _load_fetch_script()
    seen = []

    def fake_fetch(symbol, range_="1y", interval="1d"):
        seen.append((symbol, range_))
        return [(f"2022-12-{5 + i:02d}", 100.0 + i)
                for i in range(100)]

    monkeypatch.setattr("toolkit.data.fetch_yahoo_prices", fake_fetch)
    monkeypatch.setattr(fetch_mod, "_truncate_to_complete_bars",
                        lambda pairs, symbol: pairs)
    out = tmp_path / "fresh.json"
    assert fetch_mod.main([
        "--range", "4y", "--run-date", "2026-12-03",
        "--symbols", "MSFT,NVDA,AMZN,QQQ,IWM,GLD",
        "--output", str(out)]) == 0
    fixture = json.loads(out.read_text(encoding="utf-8"))
    assert fixture["symbols"] == ["MSFT", "NVDA", "AMZN",
                                  "QQQ", "IWM", "GLD"]
    assert fixture["as_of"] == "2026-12-03"
    assert fixture["range"] == "4y"
    assert seen == [(s, "4y") for s in fixture["symbols"]]
    for symbol in fixture["symbols"]:
        record = fixture["series"][symbol]
        assert record["source"] == "Yahoo Finance chart API"
        assert len(record["pairs"]) == 100
    # Defaults: no --symbols reproduces the 13.1 symbol list.
    out2 = tmp_path / "default.json"
    assert fetch_mod.main([
        "--range", "4y", "--run-date", "2026-12-03",
        "--output", str(out2)]) == 0
    assert json.loads(out2.read_text(encoding="utf-8"))[
        "symbols"] == ["SPY", "AAPL", "VT"]


def test_fetch_direction_5d_symbols_rejects_duplicates_and_empty(
        tmp_path):
    fetch_mod = _load_fetch_script()
    with pytest.raises(SystemExit, match="twice"):
        fetch_mod.main(["--symbols", "MSFT,MSFT",
                        "--output", str(tmp_path / "x.json")])
    with pytest.raises(SystemExit, match="at least one symbol"):
        fetch_mod.main(["--symbols", " , ",
                        "--output", str(tmp_path / "x.json")])


# ---------------------------------------------------------------------------
# Full fresh fixture (slow — runs nightly)
# ---------------------------------------------------------------------------

FRESH_FIXTURE = ROOT / "examples" / "direction-5d-fresh-2026-12-03.json"
FRESH_SYMBOLS = ("MSFT", "NVDA", "AMZN", "QQQ", "IWM", "GLD")


@pytest.mark.slow
def test_fresh_eval_script_on_committed_fixture(tmp_path):
    """The full v2 5-day eval on the committed fresh 6-symbol
    fixture, end to end, under the 14.1 win condition (both
    edge holders beat the coin flip pooled with the CI
    excluding zero AND on at least 5 of the 6 symbols).

    Pins the structural facts: 6 symbols, 1002 closes each,
    745 folds per symbol (origins 252..996), 4470 pooled,
    4290 calibrated folds (the first 30 per symbol are issued
    raw), all seven entries with a bar_cleared verdict, and
    the win_condition block with the per-model symbol counts.
    The verdict itself is whatever the data says — it is
    asserted in the model card, not pinned here.
    """
    assert FRESH_FIXTURE.exists()
    out = tmp_path / "direction-5d-fresh-eval-results.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT),
         "--fixture", str(FRESH_FIXTURE), "--date", "2026-12-03",
         "--min-symbol-beats", "5",
         "--protocol", "docs/round-14-protocol.md",
         "--protocol-section", "14.1",
         "--output", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), check=False)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "VERDICT:" in proc.stdout
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["protocol"] == "docs/round-14-protocol.md"
    assert summary["protocol_section"] == "14.1"
    assert summary["symbols"] == list(FRESH_SYMBOLS)
    assert summary["pooled"]["n_folds"] == 4470
    assert summary["pooled"]["n_symbols"] == 6
    assert summary["pooled"]["n_calibrated_folds"] == 4290
    assert summary["calibration"]["min_past_folds"] == 30
    assert summary["fixture_as_of"] == "2026-12-03"
    for row in summary["per_symbol"]:
        assert row["n_closes"] == 1002
        assert row["n_test"] == 745
        assert row["n_calibrated_folds"] == 715
        assert row["first_date"] == "2022-12-05"
        assert row["last_date"] == "2026-12-02"
    for model in dm5.MODELS_5D_V2:
        entry = summary["pooled"]["models"][model]
        assert entry["bar_cleared"] in ("raw", "coin_flip", "neither")
        assert set(entry["per_symbol_brier_calibrated"]) == set(
            FRESH_SYMBOLS)
        assert set(entry["per_symbol_brier_raw"]) == set(FRESH_SYMBOLS)
        assert entry["calibrated_only"]["n_folds"] == 4290
    assert 0 < summary["window_11_3_subset"]["n_folds"] < 4470
    assert summary["verdict"] in ("EDGE CONFIRMED", "NOT CONFIRMED")
    win = summary["win_condition"]
    assert win["min_symbol_beats"] == 5
    assert win["edge_holders"] == ["knn15", "adaboost_stumps"]
    for model in dm5.NEW_MODELS_5D_V2:
        assert win["models"][model]["n_symbols"] == 6
        assert win["models"][model]["n_symbols_beat_coin_flip"] in range(
            7)
