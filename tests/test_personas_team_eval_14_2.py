"""Tests for the Round 14.2 eval wiring (protocol §14.2).

The eval script scores the extracted exhibit titles with the
13.3 lexicon UNCHANGED and reports the 14.2 verdict in a new
``round_14_2`` section of the eval output — without changing
the 11.1/11.2/12.2 exit rule or any score, stance, agreement
rate, or 13.3 verdict.
"""

import json
from pathlib import Path

from scripts import evaluate_personas_team

ROOT = Path(__file__).resolve().parent.parent


def _run_eval(tmp_path, date="2026-12-03"):
    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", date, "--output", str(output)])
    return code, json.loads(output.read_text(encoding="utf-8"))


def test_eval_reports_round_14_2_win_and_exits_zero(tmp_path):
    code, summary = _run_eval(tmp_path)
    assert code == 0
    assert summary["verdict"] == "win"
    round_14_2 = summary["round_14_2"]
    assert round_14_2["verdict"] == "win"
    assert round_14_2["reason"] == (
        "exhibit-title sentiment score non-None for 2 filer(s)")
    per_filer = round_14_2["per_filer"]
    assert per_filer["AAPL"]["score"] == 1.0
    assert per_filer["AAPL"]["matched_words"] == {
        "positive": ["record"], "negative": []}
    assert per_filer["AAPL"]["title"].startswith(
        "Apple reports fourth quarter results")
    assert (per_filer["AAPL"]["span_start"],
            per_filer["AAPL"]["span_end"]) == (68, 246)
    assert per_filer["ASML"]["score"] is None
    assert per_filer["ASML"]["matched_words"] == {
        "positive": [], "negative": []}
    assert per_filer["ASML"]["status"] == "extracted"
    assert per_filer["ASML"]["title"].startswith(
        "ASML reports \u20ac11.7 billion total net sales")
    assert (per_filer["ASML"]["span_start"],
            per_filer["ASML"]["span_end"]) == (71, 311)
    assert per_filer["SAP"]["score"] == 1.0
    assert per_filer["SAP"]["matched_words"] == {
        "positive": ["outstanding", "profit", "rise"],
        "negative": []}
    assert per_filer["SAP"]["title"].startswith(
        "Quarterly Statement Q3 2026")
    assert (per_filer["SAP"]["span_start"],
            per_filer["SAP"]["span_end"]) == (59, 657)
    # The titles are a labelled reading, never a prediction:
    # LOW-CONFIDENCE, one title per filer, filed dates carried.
    assert per_filer["AAPL"]["label"] == "LOW-CONFIDENCE"
    assert per_filer["AAPL"]["filed"] == "2026-11-02"
    assert per_filer["ASML"]["filed"] == "2026-10-14"
    assert per_filer["SAP"]["filed"] == "2026-10-26"


def test_eval_14_2_changes_nothing_else(tmp_path):
    _, summary = _run_eval(tmp_path)
    # The 13.3 verdicts are unchanged: guidance grounded for 2
    # of 3, filing-item sentiment still None on all three.
    round_13_3 = summary["round_13_3"]
    assert round_13_3["guidance"]["verdict"] == "win"
    assert round_13_3["sentiment"]["verdict"] == "no edge"
    # Scores, stances and agreement rates are identical to the
    # pre-14.2 runs on all four filers.
    assert summary["agreement"]["rate"] == 0.4
    assert summary["asml"]["agreement"]["rate"] == 2 / 6
    assert summary["sap"]["agreement"]["rate"] == 2 / 6
    assert summary["toyota"]["agreement"]["rate"] == 2 / 6
    assert summary["sentiment"]["score"] is None
    assert summary["asml"]["sentiment"]["score"] is None
