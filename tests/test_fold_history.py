"""Tests for the fold-history store (Round 22, PR 22.2; protocol §22.2).

Append-only hash-chained JSONL (same prev_hash discipline as
calls-v2.jsonl): one row per settled knn15_5d prediction, with
validation, duplicate refusal and chain verification. No network,
no live rows — synthetic rows only.
"""
import json

from toolkit.fold_history import (
    GENESIS_PREV_HASH,
    append_fold_row,
    fold_row_from_settled_call,
    load_fold_history,
    verify_fold_chain,
)
from toolkit.knn15_5d_call import RULE_ID, RULE_VERSION


def _row(date="2026-12-15", symbol="SPY", p_up_raw=0.6,
         realised_direction="up", source="forward"):
    return {
        "prediction_date": date,
        "symbol": symbol,
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "p_up_raw": p_up_raw,
        "realised_direction": realised_direction,
        "horizon_days": 5,
        "source": source,
        "training_window_bars": 1008,
    }


# --- append / chain ----------------------------------------------------------

def test_first_row_chains_to_genesis(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    stored = append_fold_row(path, _row())
    assert stored["prev_hash"] == GENESIS_PREV_HASH
    assert load_fold_history(path) == [stored]
    assert verify_fold_chain(path) == []


def test_second_row_chains_to_first(tmp_path):
    from toolkit.decision_log import row_hash

    path = tmp_path / "fold-history.jsonl"
    first = append_fold_row(path, _row())
    second = append_fold_row(path, _row(date="2026-12-16",
                                        symbol="AAPL", p_up_raw=0.4,
                                        realised_direction="down"))
    assert second["prev_hash"] == row_hash(first)
    assert verify_fold_chain(path) == []
    assert [r["symbol"] for r in load_fold_history(path)] == [
        "SPY", "AAPL"]


def test_missing_file_loads_empty_and_verifies_clean(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    assert load_fold_history(path) == []
    assert verify_fold_chain(path) == []


def test_tampered_row_breaks_the_chain(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    append_fold_row(path, _row())
    append_fold_row(path, _row(date="2026-12-16", symbol="AAPL"))
    lines = path.read_text(encoding="utf-8").splitlines()
    edited = json.loads(lines[0])
    edited["p_up_raw"] = 0.9333  # tamper: change the logged probability
    lines[0] = json.dumps(edited, sort_keys=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    problems = verify_fold_chain(path)
    assert problems
    assert "prev_hash mismatch" in problems[0]


def test_appended_rows_are_lf_and_sorted_keys(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    append_fold_row(path, _row())
    raw = path.read_bytes()
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")
    assert json.loads(raw.decode("utf-8"))["symbol"] == "SPY"


# --- validation --------------------------------------------------------------

def test_validation_rejects_bad_fields(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    bad_rows = [
        dict(_row(), p_up_raw=1.2),           # outside [0, 1]
        dict(_row(), p_up_raw=-0.1),
        dict(_row(), p_up_raw="0.6"),          # not a number
        dict(_row(), realised_direction="flat"),
        dict(_row(), source="live"),           # not forward|backtest
        dict(_row(), prediction_date="15/12/2026"),
        dict(_row(), horizon_days=0),
        dict(_row(), horizon_days=5.5),
        dict(_row(), training_window_bars=0),
        dict(_row(), symbol=""),
        dict(_row(), rule_version=""),
    ]
    for bad in bad_rows:
        try:
            append_fold_row(path, bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted invalid row: {bad}")
    assert load_fold_history(path) == []


def test_missing_required_field_refused(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    row = _row()
    del row["p_up_raw"]
    try:
        append_fold_row(path, row)
    except ValueError as exc:
        assert "p_up_raw" in str(exc)
    else:
        raise AssertionError("missing p_up_raw was accepted")


def test_p_up_raw_endpoints_allowed(tmp_path):
    # A unanimous neighbourhood (0/15 or 15/15 up) is a legal
    # raw probability, even though the live rule rarely issues it.
    path = tmp_path / "fold-history.jsonl"
    append_fold_row(path, _row(p_up_raw=0.0, realised_direction="down"))
    append_fold_row(path, _row(date="2026-12-16", symbol="AAPL",
                               p_up_raw=1.0, realised_direction="up"))
    assert verify_fold_chain(path) == []


def test_backtest_source_rows_allowed(tmp_path):
    # The schema accepts backtest rows (the protocol permits them
    # when retained); the store at build time simply holds none.
    path = tmp_path / "fold-history.jsonl"
    stored = append_fold_row(path, _row(source="backtest"))
    assert stored["source"] == "backtest"
    assert verify_fold_chain(path) == []


# --- duplicates --------------------------------------------------------------

def test_duplicate_prediction_refused(tmp_path):
    path = tmp_path / "fold-history.jsonl"
    append_fold_row(path, _row())
    try:
        append_fold_row(path, _row(p_up_raw=0.7333,
                                   realised_direction="down"))
    except ValueError as exc:
        assert "already exists" in str(exc)
    else:
        raise AssertionError("duplicate fold row was accepted")
    assert len(load_fold_history(path)) == 1


def test_same_date_different_symbol_and_same_symbol_different_date_ok(
        tmp_path):
    path = tmp_path / "fold-history.jsonl"
    append_fold_row(path, _row())
    append_fold_row(path, _row(symbol="AAPL"))  # same date, other ticker
    append_fold_row(path, _row(date="2026-12-16"))  # same ticker, other date
    assert len(load_fold_history(path)) == 3
    assert verify_fold_chain(path) == []


def test_verify_catches_a_duplicate_written_by_hand(tmp_path):
    # The chain check also flags a duplicate that bypassed append.
    path = tmp_path / "fold-history.jsonl"
    first = append_fold_row(path, _row())
    duplicate = dict(first)
    duplicate["prev_hash"] = "genesis"  # hand-written, chain ignored
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(duplicate, sort_keys=True) + "\n")
    problems = verify_fold_chain(path)
    assert any("duplicate" in p for p in problems)


# --- fold_row_from_settled_call ----------------------------------------------

def _settled_call(**overrides):
    call = {
        "date": "2026-12-08",
        "symbol": "SPY",
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "confidence": 0.6,
        "horizon_days": 5,
        "training_window_bars": 1008,
        "status": "settled",
    }
    call.update(overrides)
    return call


def test_fold_row_from_settled_call():
    row = fold_row_from_settled_call(_settled_call(), "up")
    assert row == {
        "prediction_date": "2026-12-08",
        "symbol": "SPY",
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "p_up_raw": 0.6,
        "realised_direction": "up",
        "horizon_days": 5,
        "source": "forward",
        "training_window_bars": 1008,
    }


def test_fold_row_from_settled_call_down_direction():
    row = fold_row_from_settled_call(
        _settled_call(confidence=0.3333333333333333), "down")
    assert row["p_up_raw"] == 0.3333333333333333
    assert row["realised_direction"] == "down"


def test_fold_row_resolves_window_for_pre_22_2_calls():
    # A knn15_5d call logged under 21.3 has no training_window_bars
    # field; the window is fixed by its rule version (1008).
    call = _settled_call()
    del call["training_window_bars"]
    row = fold_row_from_settled_call(call, "up")
    assert row["training_window_bars"] == 1008


def test_fold_row_refuses_price_rule_calls():
    call = _settled_call(rule_id="sma50_trend", rule_version="1.0.0",
                         confidence=0.5)
    del call["training_window_bars"]
    try:
        fold_row_from_settled_call(call, "up")
    except ValueError as exc:
        assert "knn15_5d predictions only" in str(exc)
    else:
        raise AssertionError("price-rule call was accepted")


def test_fold_row_refuses_unknown_rule_version_without_window():
    call = _settled_call(rule_version="9.9.9")
    del call["training_window_bars"]
    try:
        fold_row_from_settled_call(call, "up")
    except ValueError as exc:
        assert "no training window recorded" in str(exc)
    else:
        raise AssertionError("unknown version without window accepted")


def test_fold_row_refuses_bad_realised_direction():
    try:
        fold_row_from_settled_call(_settled_call(), "flat")
    except ValueError as exc:
        assert "realised_direction" in str(exc)
    else:
        raise AssertionError("bad realised_direction was accepted")
