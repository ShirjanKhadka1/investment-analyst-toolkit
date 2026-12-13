"""Blocker census tests (Round 29, PR 29.2; protocol §29.2).

Synthetic only — no network, no live prices, no live call
logged. Summary rows are built from diagnostic fields alone
(the §29.2 anonymisation standard) and fed to
``scripts/blocker_census.py``. Pins:

- the §29.2 classification rules: protocol-named by-design
  cases (EURUSD=X zero entry-bar volume, open counting call
  blocking while model calls are open), slot discipline,
  market-calendar stale shapes, the trading-day requirement
  before any code-side blocker can be named, and the
  field-provable runner shapes that separate runner logic from
  model rules (staleness-gate field inconsistency, the
  1008-bar fetch-range shape) — while shapes the fields cannot
  separate (missing entry-bar volume, missing volumes on
  equities, fetch failures) stay insufficient evidence, never
  a guessed blocker;
- the fix candidate is the most frequent code-side blocker
  reason by trading-day observations across symbols, or None
  when none qualifies;
- the census rollup reproduces ``forward_clock_rollup`` over
  exactly the same rows;
- the committed census artifact
  (``docs/blocker-census-29-2.json``) is internally consistent:
  every observed (symbol, reason) classified exactly once with
  a §29.2 class, every code-side blocker citing a trading-day
  run present in the artifact, and the rollup block matching a
  recomputation from the artifact's own run diagnostics.
"""
import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_census = _load_module(
    "blocker_census", REPO_ROOT / "scripts" / "blocker_census.py")
_rollup = _load_module(
    "forward_clock_rollup",
    REPO_ROOT / "scripts" / "forward_clock_rollup.py")

SUNDAY = "2026-12-13"   # not a US trading day
MONDAY = "2026-12-14"   # US trading day
TUESDAY = "2026-12-15"  # US trading day


def _diag(reason, outcome, abstention=None, fallback=None,
          detail=None):
    return {"reason": reason, "outcome": outcome,
            "model_abstention_reason": abstention,
            "fallback_rule_id": fallback,
            "detail": detail or {}}


def _row(as_of, diagnostics):
    return {"as_of": as_of, "calls_logged": 0, "calls_settled": 0,
            "missed_days": 0, "provisional_logged": 0,
            "head_hash": None,
            "run_started_utc": f"{as_of}T22:00:00+00:00",
            "last_bar_date": {},
            "forward_clock_diagnostics": diagnostics,
            "n_settled": 0}


def _class_of(result, symbol, reason):
    for entry in result["classification"]:
        if (entry["symbol"] == symbol
                and entry["reason"] == reason):
            return entry
    raise AssertionError(f"no classification for {symbol} {reason}")


# --- zero rows -------------------------------------------------------------

def test_zero_rows_census_is_plainly_empty():
    result = _census.census([])
    assert result["runs_observed"] == 0
    assert result["first_run_date"] is None
    assert result["classification"] == []
    assert result["code_side_blockers"] == []
    assert result["code_side_reasons"] == []
    assert result["fix_candidate"] is None


def test_missing_file_reports_zero_runs(tmp_path, capsys):
    missing = tmp_path / "run-summaries.jsonl"
    assert _census.main([str(missing)]) == 0
    out = capsys.readouterr().out
    assert '"runs_observed": 0' in out
    assert not missing.exists()  # read-only


# --- protocol-named by-design cases ----------------------------------------

def test_eurusd_zero_volume_is_by_design_even_on_sunday():
    result = _census.census([_row(SUNDAY, {
        "EURUSD=X": _diag(
            "zero_entry_bar_volume", "price_rule_fallback",
            abstention="zero_entry_bar_volume",
            fallback="mom20_sign",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1300, "entry_volume": 0.0}),
    })])
    entry = _class_of(result, "EURUSD=X", "zero_entry_bar_volume")
    assert entry["class"] == _census.BY_DESIGN
    assert "protocol-named" in entry["justification"]
    assert result["fix_candidate"] is None


def test_open_blocking_while_model_call_open_is_by_design():
    result = _census.census([_row(SUNDAY, {
        "SPY": _diag(
            "open_counting_call_blocking", "no_call",
            detail={"call_id": "c9ea78dbaa003464",
                    "rule_id": "knn15_5d",
                    "call_date": "2026-12-11",
                    "bar_date": "2026-12-10"}),
    })])
    entry = _class_of(result, "SPY", "open_counting_call_blocking")
    assert entry["class"] == _census.BY_DESIGN
    assert "model calls are open" in entry["justification"]


def test_open_blocking_by_price_rule_is_slot_discipline():
    result = _census.census([_row(MONDAY, {
        "VT": _diag(
            "open_counting_call_blocking", "no_call",
            detail={"call_id": "x", "rule_id": "sma50_trend",
                    "call_date": "2026-12-11",
                    "bar_date": "2026-12-10"}),
    })])
    entry = _class_of(result, "VT", "open_counting_call_blocking")
    assert entry["class"] == _census.BY_DESIGN
    assert "slot discipline" in entry["justification"]


def test_cooldown_and_already_logged_are_by_design():
    result = _census.census([_row(MONDAY, {
        "AAPL": _diag(
            "cooldown_not_yet_due", "no_call",
            detail={"latest_bar_date": "2026-12-10",
                    "next_due_date": "2026-12-17"}),
        "SPY": _diag(
            "already_logged_that_day", "no_call",
            detail={"call_id": "x", "rule_id": "knn15_5d",
                    "call_date": MONDAY, "bar_date": "2026-12-11"}),
    })])
    assert _class_of(result, "AAPL",
                     "cooldown_not_yet_due")["class"] == (
        _census.BY_DESIGN)
    assert _class_of(result, "SPY",
                     "already_logged_that_day")["class"] == (
        _census.BY_DESIGN)


def test_model_call_made_is_achieved_not_a_blocker():
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "model_call_made", "model_call_made",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254,
                    "entry_volume": 1.0e8,
                    "direction": "up", "p_up": 0.6,
                    "provisional": False}),
    })])
    entry = _class_of(result, "SPY", "model_call_made")
    assert entry["class"] == _census.ACHIEVED
    assert result["code_side_blockers"] == []


# --- trading-day requirement ------------------------------------------------

def test_blocker_shape_on_sunday_only_is_insufficient_evidence():
    result = _census.census([_row(SUNDAY, {
        "SPY": _diag(
            "fewer_than_1008_bars", "price_rule_fallback",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 251, "entry_volume": 1.0e8}),
    })])
    entry = _class_of(result, "SPY", "fewer_than_1008_bars")
    assert entry["class"] == _census.INSUFFICIENT
    assert entry["trading_day_runs"] == []
    assert result["fix_candidate"] is None


def test_stale_bars_on_sunday_only_is_market_calendar():
    result = _census.census([_row(SUNDAY, {
        "ISF.L": _diag(
            "stale_bars", "no_call",
            detail={"entry_bar_date": "2026-12-10",
                    "latest_completed_bar_date": "2026-12-11",
                    "bars_visible": 1261}),
    })])
    entry = _class_of(result, "ISF.L", "stale_bars")
    assert entry["class"] == _census.MARKET_CALENDAR


def test_fetch_failure_is_insufficient_evidence():
    for day in (SUNDAY, MONDAY):
        result = _census.census([_row(day, {
            "VT": _diag("fetch_failure", "no_call",
                        detail={"error": "boom"}),
        })])
        assert _class_of(result, "VT",
                         "fetch_failure")["class"] == (
            _census.INSUFFICIENT)


# --- shapes the fields cannot separate stay insufficient ---------------------

def test_missing_entry_bar_volume_is_insufficient_evidence():
    # Provider volume lag and runner alignment are
    # indistinguishable on the diagnostic fields (the runner
    # filters volumes to the point-in-time bar dates, so a
    # supplied entry-date volume cannot be dropped there) —
    # never a guessed blocker, even on a trading day.
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "missing_entry_bar_volume", "price_rule_fallback",
            abstention="missing_entry_bar_volume",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254, "entry_volume": None}),
    })])
    entry = _class_of(result, "SPY", "missing_entry_bar_volume")
    assert entry["class"] == _census.INSUFFICIENT
    assert entry["trading_day_runs"] == [MONDAY]
    assert result["fix_candidate"] is None


def test_missing_volumes_separates_btc_from_equities():
    result = _census.census([_row(MONDAY, {
        "BTC-USD": _diag(
            "missing_volumes", "price_rule_fallback",
            abstention="missing_volumes", fallback="mom20_sign",
            detail={"entry_bar_date": "2026-12-13",
                    "bars_visible": 1827, "entry_volume": None}),
        "SPY": _diag(
            "missing_volumes", "price_rule_fallback",
            abstention="missing_volumes", fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254, "entry_volume": None}),
    })])
    assert _class_of(result, "BTC-USD",
                     "missing_volumes")["class"] == (
        _census.BY_DESIGN)
    assert _class_of(result, "SPY", "missing_volumes")["class"] == (
        _census.INSUFFICIENT)


def test_model_abstention_other_is_model_side_by_design():
    result = _census.census([_row(MONDAY, {
        "VT": _diag(
            "model_abstention_other", "price_rule_fallback",
            abstention="model_abstention_other",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254, "entry_volume": 1.0e8}),
    })])
    entry = _class_of(result, "VT", "model_abstention_other")
    assert entry["class"] == _census.BY_DESIGN
    assert "future pre-registered item" in entry["justification"]


def test_zero_volume_on_equity_is_positive_volume_gate():
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "zero_entry_bar_volume", "price_rule_fallback",
            abstention="zero_entry_bar_volume",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254, "entry_volume": 0.0}),
    })])
    assert _class_of(result, "SPY",
                     "zero_entry_bar_volume")["class"] == (
        _census.BY_DESIGN)


# --- field-provable code-side separators on trading-day runs -----------------

def test_fewer_than_1008_fetch_range_shape_is_code_side():
    result = _census.census([_row(MONDAY, {
        "AAPL": _diag(
            "fewer_than_1008_bars", "price_rule_fallback",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 251, "entry_volume": 1.0e8}),
    })])
    assert _class_of(result, "AAPL",
                     "fewer_than_1008_bars")["class"] == (
        _census.CODE_SIDE)
    assert result["fix_candidate"] == {
        "reason": "fewer_than_1008_bars",
        "symbols": ["AAPL"],
        "trading_day_observations": 1}


def test_fewer_than_1008_genuine_depth_is_by_design():
    result = _census.census([_row(MONDAY, {
        "AAPL": _diag(
            "fewer_than_1008_bars", "price_rule_fallback",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1000, "entry_volume": 1.0e8}),
    })])
    assert _class_of(result, "AAPL",
                     "fewer_than_1008_bars")["class"] == (
        _census.BY_DESIGN)


def test_fewer_than_1008_inconsistent_fields_are_code_side():
    result = _census.census([_row(MONDAY, {
        "AAPL": _diag(
            "fewer_than_1008_bars", "price_rule_fallback",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254, "entry_volume": 1.0e8}),
    })])
    assert _class_of(result, "AAPL",
                     "fewer_than_1008_bars")["class"] == (
        _census.CODE_SIDE)


def test_fewer_than_1008_without_visible_count_is_insufficient():
    result = _census.census([_row(MONDAY, {
        "AAPL": _diag(
            "fewer_than_1008_bars", "price_rule_fallback",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11"}),
    })])
    assert _class_of(result, "AAPL",
                     "fewer_than_1008_bars")["class"] == (
        _census.INSUFFICIENT)


def test_stale_with_non_trading_expected_date_is_code_side():
    # 2026-12-12 is a Saturday: a runner expecting a completed
    # US bar that day, with an older entry bar, has
    # miscomputed the staleness gate.
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "stale_bars", "no_call",
            detail={"entry_bar_date": "2026-12-11",
                    "latest_completed_bar_date": "2026-12-12",
                    "bars_visible": 1254}),
    })])
    assert _class_of(result, "SPY", "stale_bars")["class"] == (
        _census.CODE_SIDE)


def test_stale_with_entry_not_older_than_expected_is_code_side():
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "stale_bars", "no_call",
            detail={"entry_bar_date": "2026-12-11",
                    "latest_completed_bar_date": "2026-12-11",
                    "bars_visible": 1254}),
    })])
    assert _class_of(result, "SPY", "stale_bars")["class"] == (
        _census.CODE_SIDE)


def test_stale_with_expected_after_run_date_is_code_side():
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "stale_bars", "no_call",
            detail={"entry_bar_date": "2026-12-11",
                    "latest_completed_bar_date": "2026-12-16",
                    "bars_visible": 1254}),
    })])
    assert _class_of(result, "SPY", "stale_bars")["class"] == (
        _census.CODE_SIDE)


def test_stale_with_trading_expected_date_is_insufficient():
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "stale_bars", "no_call",
            detail={"entry_bar_date": "2026-12-10",
                    "latest_completed_bar_date": "2026-12-11",
                    "bars_visible": 1254}),
    })])
    assert _class_of(result, "SPY", "stale_bars")["class"] == (
        _census.INSUFFICIENT)


def test_stale_with_unknown_expected_date_is_insufficient():
    result = _census.census([_row(MONDAY, {
        "SPY": _diag(
            "stale_bars", "no_call",
            detail={"entry_bar_date": "2026-12-11",
                    "latest_completed_bar_date": None,
                    "bars_visible": 1254}),
    })])
    assert _class_of(result, "SPY", "stale_bars")["class"] == (
        _census.INSUFFICIENT)


def test_price_rule_abstained_fetch_range_shape_is_code_side():
    result = _census.census([_row(MONDAY, {
        "VT": _diag(
            "price_rule_abstained", "no_call",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 251, "entry_volume": 1.0e8}),
    })])
    assert _class_of(result, "VT",
                     "price_rule_abstained")["class"] == (
        _census.CODE_SIDE)


def test_price_rule_abstained_full_fetch_is_by_design():
    result = _census.census([_row(MONDAY, {
        "VT": _diag(
            "price_rule_abstained", "no_call",
            abstention="fewer_than_1008_bars",
            fallback="sma50_trend",
            detail={"entry_bar_date": "2026-12-11",
                    "bars_visible": 1254, "entry_volume": 1.0e8}),
    })])
    assert _class_of(result, "VT",
                     "price_rule_abstained")["class"] == (
        _census.BY_DESIGN)


def test_fix_candidate_aggregates_reason_across_symbols():
    rows = [
        _row(MONDAY, {
            "SPY": _diag(
                "fewer_than_1008_bars", "price_rule_fallback",
                abstention="fewer_than_1008_bars",
                fallback="sma50_trend",
                detail={"entry_bar_date": "2026-12-11",
                        "bars_visible": 251,
                        "entry_volume": 1.0e8}),
            "VT": _diag(
                "stale_bars", "no_call",
                detail={"entry_bar_date": "2026-12-11",
                        "latest_completed_bar_date": "2026-12-12",
                        "bars_visible": 1254}),
        }),
        _row(TUESDAY, {
            "AAPL": _diag(
                "fewer_than_1008_bars", "price_rule_fallback",
                abstention="fewer_than_1008_bars",
                fallback="sma50_trend",
                detail={"entry_bar_date": "2026-12-14",
                        "bars_visible": 252,
                        "entry_volume": 1.0e8}),
            "VT": _diag(
                "stale_bars", "no_call",
                detail={"entry_bar_date": "2026-12-14",
                        "latest_completed_bar_date": "2026-12-12",
                        "bars_visible": 1255}),
        }),
    ]
    result = _census.census(rows)
    # Both reasons have 2 trading-day observations; the tie
    # breaks on earliest first trading-day run (both MONDAY),
    # then reason name: fewer_than_1008_bars < stale_bars.
    assert result["fix_candidate"] == {
        "reason": "fewer_than_1008_bars",
        "symbols": ["AAPL", "SPY"],
        "trading_day_observations": 2}
    assert result["code_side_reasons"][0]["reason"] == (
        "fewer_than_1008_bars")
    assert result["code_side_reasons"][1]["reason"] == "stale_bars"


# --- rollup reproduction + CLI ------------------------------------------------

def test_census_rollup_reproduces_forward_clock_rollup():
    rows = [
        _row(SUNDAY, {
            "SPY": _diag("open_counting_call_blocking", "no_call",
                         detail={"rule_id": "knn15_5d"}),
            "EURUSD=X": _diag(
                "zero_entry_bar_volume", "price_rule_fallback",
                abstention="zero_entry_bar_volume",
                fallback="mom20_sign"),
        }),
        _row(MONDAY, {
            "SPY": _diag("model_call_made", "model_call_made"),
            "EURUSD=X": _diag(
                "zero_entry_bar_volume", "price_rule_fallback",
                abstention="zero_entry_bar_volume",
                fallback="mom20_sign"),
        }),
    ]
    result = _census.census(rows)
    assert result["rollup"] == _rollup.rollup(rows)
    assert result["runs"][0]["us_trading_day"] is False
    assert result["runs"][1]["us_trading_day"] is True


def test_cli_writes_out_json(tmp_path, capsys):
    path = tmp_path / "run-summaries.jsonl"
    path.write_text(json.dumps(_row(MONDAY, {
        "SPY": _diag("model_call_made", "model_call_made"),
    })) + "\n", encoding="utf-8")
    out_path = tmp_path / "census.json"
    assert _census.main([str(path), "--out", str(out_path)]) == 0
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written["runs_observed"] == 1
    assert "runs=1" in capsys.readouterr().out


def test_cli_records_fetch_block(tmp_path):
    path = tmp_path / "run-summaries.jsonl"
    path.write_text("", encoding="utf-8")
    out_path = tmp_path / "census.json"
    assert _census.main([
        str(path), "--out", str(out_path),
        "--branch-tip", "abc123",
        "--fetched-utc", "2026-12-13T06:00:00+00:00",
        "--source-sha", "absent-404"]) == 0
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written["fetch"]["branch_tip"] == "abc123"
    assert written["fetch"]["run_summaries_blob_sha"] == (
        "absent-404")


# --- committed census artifact --------------------------------------------------

def test_committed_census_artifact_is_consistent():
    artifact = json.loads(
        (REPO_ROOT / "docs" / "blocker-census-29-2.json")
        .read_text(encoding="utf-8"))
    valid_classes = {_census.CODE_SIDE, _census.BY_DESIGN,
                     _census.MARKET_CALENDAR, _census.INSUFFICIENT,
                     _census.ACHIEVED}
    # Every observed (symbol, reason) classified exactly once.
    observed = set()
    for run in artifact["runs"]:
        for symbol, diagnostic in (
                run["forward_clock_diagnostics"] or {}).items():
            observed.add((symbol, diagnostic["reason"]))
    classified = [(c["symbol"], c["reason"])
                  for c in artifact["classification"]]
    assert sorted(classified) == sorted(observed)
    assert len(classified) == len(set(classified))
    run_dates = {run["as_of"] for run in artifact["runs"]}
    trading_dates = {run["as_of"] for run in artifact["runs"]
                     if run["us_trading_day"]}
    for entry in artifact["classification"]:
        assert entry["class"] in valid_classes
        assert entry["justification"]
        assert set(entry["runs"]) <= run_dates
        assert set(entry["trading_day_runs"]) <= trading_dates
        if entry["class"] == _census.CODE_SIDE:
            assert entry["trading_day_runs"], (
                "code-side blocker without a trading-day run")
        if entry["reason"] == "model_call_made":
            assert entry["class"] == _census.ACHIEVED
    # Rollup block reproduces from the artifact's own diagnostics.
    summaries = [{
        "as_of": run["as_of"],
        "forward_clock_diagnostics":
            run["forward_clock_diagnostics"],
    } for run in artifact["runs"]]
    assert _rollup.rollup(summaries) == artifact["rollup"]
    assert artifact["runs_observed"] == len(artifact["runs"])
    # Fix candidate, when named, is a listed code-side reason.
    if artifact["fix_candidate"] is not None:
        listed = {r["reason"]
                  for r in artifact["code_side_reasons"]}
        assert artifact["fix_candidate"]["reason"] in listed
        top = artifact["code_side_reasons"][0]
        assert artifact["fix_candidate"]["reason"] == top["reason"]
        assert (artifact["fix_candidate"]
                ["trading_day_observations"]
                == top["trading_day_observations"])
    else:
        assert artifact["code_side_blockers"] == []
        assert artifact["code_side_reasons"] == []
