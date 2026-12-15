"""Trading-day blocker census tests (Round 30, PR 30.2;
protocol §30.2).

Synthetic only — no network, no live prices, no live call
logged. Summary rows are built from diagnostic fields alone
(the §29.2 anonymisation standard, reused unchanged) and fed
to ``scripts/blocker_census.py``. Pins:

- the §30.2 step-1 counts: total rows, rows with run dates
  on or after the since date, and how many of those fall on
  US trading days — computed from the rows by the script's
  ``since`` block and trading-day fields, never typed;
- every diagnostic reason observed in a trading-day row is
  classified under the unchanged §29.2 rules, with the
  trading-day run recorded on its classification entry;
- the protocol-named by-design cases on trading-day rows
  (``open_counting_call_blocking`` while model calls are
  open, ``zero_entry_bar_volume`` for EURUSD=X) stay
  by-design, so a trading-day census of slot-blocked slots
  names no fix;
- the machinery would still name a code-side blocker if a
  trading-day row evidenced one (the field-provable
  fetch-range shape), so a no-fix outcome is evidence, not
  a blind spot;
- the committed census artifact
  (``docs/blocker-census-30-2.json``) is internally
  consistent: protocol §30.2, every observed (symbol,
  reason) classified exactly once, every trading-day
  observation carried on its entry, the since/trading-day
  counts recomputed from the artifact's own runs, the
  rollup recomputed from its own run diagnostics, and the
  fix candidate consistent with the code-side lists.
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
PROTOCOL_30_2 = "docs/round-30-protocol.md §30.2"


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


def _blocked(symbol_rule):
    rule_id, call_id = symbol_rule
    return _diag(
        "open_counting_call_blocking", "no_call",
        detail={"call_id": call_id, "rule_id": rule_id,
                "call_date": "2026-12-11",
                "bar_date": "2026-12-10"})


# --- §30.2 step-1 counts ----------------------------------------------------

def test_since_block_counts_rows_and_trading_days():
    rows = [
        _row(SUNDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
        _row(MONDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
        _row(TUESDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
    ]
    result = _census.census(
        rows, protocol=PROTOCOL_30_2, since_date=MONDAY)
    assert result["protocol"] == PROTOCOL_30_2
    assert result["runs_observed"] == 3
    assert result["trading_day_runs_observed"] == 2
    assert result["trading_day_run_dates"] == [MONDAY, TUESDAY]
    assert result["since"] == {
        "since_date": MONDAY,
        "rows_on_or_after": 2,
        "run_dates_on_or_after": [MONDAY, TUESDAY],
        "trading_day_rows_on_or_after": 2,
        "trading_day_run_dates_on_or_after": [MONDAY, TUESDAY],
    }


def test_since_block_is_absent_without_a_since_date():
    result = _census.census(
        [_row(MONDAY, {"SPY": _blocked(("knn15_5d", "c1"))})])
    assert "since" not in result
    # The §29.2 default protocol string is preserved so the
    # 29.2 artifact stays reproducible byte-for-byte in shape.
    assert result["protocol"] == _census.DEFAULT_PROTOCOL
    assert result["trading_day_run_dates"] == [MONDAY]


def test_no_trading_day_row_is_stated_plainly():
    result = _census.census(
        [_row(SUNDAY, {"SPY": _blocked(("knn15_5d", "c1"))})],
        protocol=PROTOCOL_30_2, since_date=MONDAY)
    assert result["trading_day_runs_observed"] == 0
    assert result["trading_day_run_dates"] == []
    assert result["since"]["rows_on_or_after"] == 0
    assert result["since"]["trading_day_rows_on_or_after"] == 0
    assert result["fix_candidate"] is None


def test_empty_census_trading_day_counts_are_zero():
    result = _census.census(
        [], protocol=PROTOCOL_30_2, since_date=MONDAY)
    assert result["runs_observed"] == 0
    assert result["trading_day_runs_observed"] == 0
    assert result["since"]["rows_on_or_after"] == 0
    assert result["classification"] == []


# --- trading-day classification under the unchanged rules -------------------

def test_trading_day_slot_block_is_by_design_with_no_fix():
    # The shape the first live trading-day row carries: every
    # slot blocked by an open counting call. On a trading day
    # this is still slot discipline, never a code-side blocker.
    result = _census.census(
        [_row(MONDAY, {
            "SPY": _blocked(("knn15_5d", "c1")),
            "AAPL": _blocked(("knn15_5d", "c2")),
            "VT": _blocked(("sma50_trend", "c3")),
            "EURUSD=X": _blocked(("mom20_sign", "c4")),
        })],
        protocol=PROTOCOL_30_2, since_date=MONDAY)
    for symbol in ("SPY", "AAPL", "VT", "EURUSD=X"):
        entry = _class_of(
            result, symbol, "open_counting_call_blocking")
        assert entry["class"] == _census.BY_DESIGN
        assert entry["trading_day_runs"] == [MONDAY]
    assert "model calls are open" in _class_of(
        result, "SPY", "open_counting_call_blocking")[
        "justification"]
    assert result["code_side_blockers"] == []
    assert result["fix_candidate"] is None


def test_sunday_and_trading_day_rows_aggregate_per_entry():
    rows = [
        _row(SUNDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
        _row(MONDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
    ]
    result = _census.census(rows, protocol=PROTOCOL_30_2,
                            since_date=MONDAY)
    entry = _class_of(result, "SPY", "open_counting_call_blocking")
    assert entry["runs"] == [SUNDAY, MONDAY]
    assert entry["trading_day_runs"] == [MONDAY]
    assert entry["outcomes"] == {"no_call": 2}
    assert result["runs"][0]["us_trading_day"] is False
    assert result["runs"][1]["us_trading_day"] is True


def test_eurusd_zero_volume_on_trading_day_is_by_design():
    result = _census.census(
        [_row(MONDAY, {
            "EURUSD=X": _diag(
                "zero_entry_bar_volume", "price_rule_fallback",
                abstention="zero_entry_bar_volume",
                fallback="mom20_sign",
                detail={"entry_bar_date": "2026-12-11",
                        "bars_visible": 1300,
                        "entry_volume": 0.0}),
        })],
        protocol=PROTOCOL_30_2, since_date=MONDAY)
    entry = _class_of(result, "EURUSD=X", "zero_entry_bar_volume")
    assert entry["class"] == _census.BY_DESIGN
    assert "protocol-named" in entry["justification"]
    assert entry["trading_day_runs"] == [MONDAY]
    assert result["fix_candidate"] is None


def test_every_trading_day_reason_is_classified():
    result = _census.census(
        [_row(MONDAY, {
            "SPY": _diag("model_call_made", "model_call_made",
                         detail={"entry_bar_date": "2026-12-11",
                                 "bars_visible": 1254,
                                 "entry_volume": 1.0e8,
                                 "direction": "up", "p_up": 0.6,
                                 "provisional": False}),
            "VT": _diag(
                "missing_entry_bar_volume", "price_rule_fallback",
                abstention="missing_entry_bar_volume",
                fallback="sma50_trend",
                detail={"entry_bar_date": "2026-12-11",
                        "bars_visible": 1254,
                        "entry_volume": None}),
            "ISF.L": _diag(
                "stale_bars", "no_call",
                detail={"entry_bar_date": "2026-12-10",
                        "latest_completed_bar_date": "2026-12-11",
                        "bars_visible": 1261}),
        })],
        protocol=PROTOCOL_30_2, since_date=MONDAY)
    assert _class_of(result, "SPY", "model_call_made")["class"] == (
        _census.ACHIEVED)
    # Shapes the fields cannot separate stay insufficient
    # evidence on a trading day too — never a guessed blocker.
    assert _class_of(
        result, "VT", "missing_entry_bar_volume")["class"] == (
        _census.INSUFFICIENT)
    assert _class_of(result, "ISF.L", "stale_bars")["class"] == (
        _census.INSUFFICIENT)
    for entry in result["classification"]:
        assert entry["trading_day_runs"] == [MONDAY]
    assert result["fix_candidate"] is None


def test_code_side_shape_on_trading_day_would_name_a_fix():
    # Negative control for the no-fix outcome: had a
    # trading-day row carried a field-provable runner shape,
    # the same machinery names it. The live census names no
    # fix because no such row exists, not because the census
    # cannot see one.
    result = _census.census(
        [_row(MONDAY, {
            "AAPL": _diag(
                "fewer_than_1008_bars", "price_rule_fallback",
                abstention="fewer_than_1008_bars",
                fallback="sma50_trend",
                detail={"entry_bar_date": "2026-12-11",
                        "bars_visible": 251,
                        "entry_volume": 1.0e8}),
        })],
        protocol=PROTOCOL_30_2, since_date=MONDAY)
    assert _class_of(
        result, "AAPL", "fewer_than_1008_bars")["class"] == (
        _census.CODE_SIDE)
    assert result["fix_candidate"] == {
        "reason": "fewer_than_1008_bars",
        "symbols": ["AAPL"],
        "trading_day_observations": 1}


def test_model_side_abstention_is_never_fixed_mid_clock():
    result = _census.census(
        [_row(MONDAY, {
            "VT": _diag(
                "model_abstention_other", "price_rule_fallback",
                abstention="model_abstention_other",
                fallback="sma50_trend",
                detail={"entry_bar_date": "2026-12-11",
                        "bars_visible": 1254,
                        "entry_volume": 1.0e8}),
        })],
        protocol=PROTOCOL_30_2, since_date=MONDAY)
    entry = _class_of(result, "VT", "model_abstention_other")
    assert entry["class"] == _census.BY_DESIGN
    assert "future pre-registered item" in entry["justification"]
    assert result["fix_candidate"] is None


def test_rollup_reproduces_over_trading_day_rows():
    rows = [
        _row(SUNDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
        _row(MONDAY, {"SPY": _blocked(("knn15_5d", "c1"))}),
    ]
    result = _census.census(rows, protocol=PROTOCOL_30_2,
                            since_date=MONDAY)
    assert result["rollup"] == _rollup.rollup(rows)


# --- CLI ---------------------------------------------------------------------

def test_cli_records_protocol_since_and_fetch_block(tmp_path):
    path = tmp_path / "run-summaries.jsonl"
    path.write_text(
        json.dumps(_row(MONDAY, {
            "SPY": _blocked(("knn15_5d", "c1"))})) + "\n",
        encoding="utf-8")
    out_path = tmp_path / "census.json"
    assert _census.main([
        str(path), "--out", str(out_path),
        "--protocol", PROTOCOL_30_2,
        "--since-date", MONDAY,
        "--branch-tip", "abc123",
        "--fetched-utc", "2026-12-14T10:00:00+00:00",
        "--source-sha", "def456"]) == 0
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written["protocol"] == PROTOCOL_30_2
    assert written["since"]["rows_on_or_after"] == 1
    assert written["since"]["trading_day_rows_on_or_after"] == 1
    assert written["fetch"]["branch_tip"] == "abc123"
    assert written["fetch"]["run_summaries_blob_sha"] == "def456"


# --- committed census artifact ------------------------------------------------

def test_committed_census_artifact_is_consistent():
    artifact = json.loads(
        (REPO_ROOT / "docs" / "blocker-census-30-2.json")
        .read_text(encoding="utf-8"))
    assert artifact["protocol"] == PROTOCOL_30_2
    valid_classes = {_census.CODE_SIDE, _census.BY_DESIGN,
                     _census.MARKET_CALENDAR, _census.INSUFFICIENT,
                     _census.ACHIEVED}
    # Every observed (symbol, reason) classified exactly once.
    observed = set()
    trading_observed = {}
    for run in artifact["runs"]:
        for symbol, diagnostic in (
                run["forward_clock_diagnostics"] or {}).items():
            observed.add((symbol, diagnostic["reason"]))
            if run["us_trading_day"]:
                trading_observed.setdefault(
                    (symbol, diagnostic["reason"]), []).append(
                    run["as_of"])
    classified = [(c["symbol"], c["reason"])
                  for c in artifact["classification"]]
    assert sorted(classified) == sorted(observed)
    assert len(classified) == len(set(classified))
    run_dates = {run["as_of"] for run in artifact["runs"]}
    trading_dates = [run["as_of"] for run in artifact["runs"]
                     if run["us_trading_day"]]
    for entry in artifact["classification"]:
        assert entry["class"] in valid_classes
        assert entry["justification"]
        assert set(entry["runs"]) <= run_dates
        assert set(entry["trading_day_runs"]) <= set(trading_dates)
        # Every trading-day observation is carried on its entry.
        key = (entry["symbol"], entry["reason"])
        assert sorted(entry["trading_day_runs"]) == sorted(
            trading_observed.get(key, []))
        if entry["class"] == _census.CODE_SIDE:
            assert entry["trading_day_runs"], (
                "code-side blocker without a trading-day run")
        if entry["reason"] == "model_call_made":
            assert entry["class"] == _census.ACHIEVED
    # Step-1 counts recompute from the artifact's own runs.
    assert artifact["runs_observed"] == len(artifact["runs"])
    assert artifact["trading_day_runs_observed"] == len(
        trading_dates)
    assert artifact["trading_day_run_dates"] == trading_dates
    since = artifact["since"]
    assert since["since_date"] == "2026-12-14"
    on_or_after = [run for run in artifact["runs"]
                   if run["as_of"] >= since["since_date"]]
    assert since["rows_on_or_after"] == len(on_or_after)
    assert since["run_dates_on_or_after"] == [
        run["as_of"] for run in on_or_after]
    assert since["trading_day_rows_on_or_after"] == sum(
        1 for run in on_or_after if run["us_trading_day"])
    assert since["trading_day_run_dates_on_or_after"] == [
        run["as_of"] for run in on_or_after
        if run["us_trading_day"]]
    # Rollup block reproduces from the artifact's own diagnostics.
    summaries = [{
        "as_of": run["as_of"],
        "forward_clock_diagnostics":
            run["forward_clock_diagnostics"],
    } for run in artifact["runs"]]
    assert _rollup.rollup(summaries) == artifact["rollup"]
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


def test_committed_artifact_recomputes_from_its_own_rows():
    # The artifact is the script's output over its own run
    # diagnostics: recomputing the census from the artifact's
    # runs reproduces its classification and fix decision.
    artifact = json.loads(
        (REPO_ROOT / "docs" / "blocker-census-30-2.json")
        .read_text(encoding="utf-8"))
    summaries = [{
        "as_of": run["as_of"],
        "run_started_utc": run["run_started_utc"],
        "calls_logged": run["calls_logged"],
        "calls_settled": run["calls_settled"],
        "missed_days": run["missed_days"],
        "head_hash": run["head_hash"],
        "last_bar_date": run["last_bar_date"],
        "forward_clock_diagnostics":
            run["forward_clock_diagnostics"],
    } for run in artifact["runs"]]
    recomputed = _census.census(
        summaries, protocol=PROTOCOL_30_2,
        since_date=artifact["since"]["since_date"])
    assert recomputed["classification"] == (
        artifact["classification"])
    assert recomputed["code_side_blockers"] == (
        artifact["code_side_blockers"])
    assert recomputed["fix_candidate"] == artifact["fix_candidate"]
    assert recomputed["trading_day_run_dates"] == (
        artifact["trading_day_run_dates"])
    assert recomputed["since"] == artifact["since"]
