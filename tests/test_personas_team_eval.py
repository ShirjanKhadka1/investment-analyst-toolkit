"""Tests for the personas team eval script (Round 10, PR 10.3)."""

import json
from pathlib import Path
from unittest import mock

import pytest

from scripts import evaluate_personas_team
from toolkit import personas_team

ROOT = Path(__file__).resolve().parent.parent


def _run_eval(tmp_path, date="2026-11-28"):
    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", date, "--output", str(output)])
    return code, output


def test_eval_exits_zero_and_writes_summary(personas_team_eval):
    # Round 30.1 EVAL-DEDUP: the full evaluation runs once per
    # pytest process in tests/conftest.py; assertions unchanged.
    code, summary = personas_team_eval
    assert code == 0
    assert summary["verdict"] == "win"
    assert summary["verdicts"] == {"headline": "win",
                                   "earnings": "win"}
    assert summary["estimates_doc_published"] is True
    assert summary["run_id"] == personas_team.RUN_ID
    assert summary["symbol"] == "AAPL"
    assert summary["as_of"] == "2026-11-27"
    assert summary["last_close"] == pytest.approx(358.54)
    scores = summary["scores"]
    assert sum(1 for s in scores.values()
               if s["score"] == "sourced") == 5
    assert scores["earnings"]["score"] == "sourced"
    stances = summary["stances"]
    assert stances["us_large_cap_fundamentals"]["stance"] == "constructive"
    assert stances["etf_index"]["stance"] == "constructive"
    assert stances["fx_macro"]["stance"] == "cautious"
    assert stances["crypto"]["stance"] == "cautious"
    assert stances["earnings"]["stance"] == "constructive"
    assert stances["earnings"]["basis"] == "PRIOR-YEAR"
    agreement = summary["agreement"]
    assert agreement["rate"] == pytest.approx(0.4)
    assert agreement["matching_pairs"] == 4
    assert agreement["n_pairs"] == 10
    assert agreement["chance_baseline"] == pytest.approx(1.0 / 3.0)
    sentiment = summary["sentiment"]
    assert sentiment["label"] == "LOW-CONFIDENCE"
    assert sentiment["headline_count"] == 2
    assert sentiment["sources"] == ["EDGAR submissions (data.sec.gov)"]
    assert sentiment["score"] is None
    assert sentiment["total_counted"] == 0
    # Round 11.2: the same team, measured on the second filer.
    assert summary["asml_verdict"] == "win"
    asml = summary["asml"]
    assert asml["run_id"] == "personas-team-asml-2026-11-27"
    assert asml["symbol"] == "ASML"
    assert asml["as_of"] == "2026-11-27"
    assert asml["filer"] == "ASML HOLDING NV"
    assert asml["sic"] == "3559"
    assert asml["last_close"] == pytest.approx(1325.82)
    assert asml["n_sourced"] == 4
    asml_scores = asml["scores"]
    assert [asml_scores[k]["score"]
            for k in personas_team.PERSONA_KEYS] == [
        "sourced", "sourced", "sourced", "sourced", "UNKNOWN"]
    asml_stances = asml["stances"]
    assert asml_stances["us_large_cap_fundamentals"]["stance"] == \
        "constructive"
    assert asml_stances["etf_index"]["stance"] == "constructive"
    assert asml_stances["fx_macro"]["stance"] == "cautious"
    assert asml_stances["crypto"]["stance"] == "cautious"
    assert asml_stances["earnings"]["stance"] == "UNKNOWN"
    asml_agreement = asml["agreement"]
    assert asml_agreement["rate"] == pytest.approx(1.0 / 3.0)
    assert asml_agreement["matching_pairs"] == 2
    assert asml_agreement["n_pairs"] == 6
    assert asml["sentiment"]["label"] == "NO HEADLINES"
    assert asml["sentiment"]["headline_count"] == 0
    # Round 12.2: the same team, measured on the third filer.
    assert summary["sap_verdict"] == "win"
    sap = summary["sap"]
    assert sap["run_id"] == "personas-team-sap-2026-11-27"
    assert sap["symbol"] == "SAP"
    assert sap["as_of"] == "2026-11-27"
    assert sap["filer"] == "SAP SE"
    assert sap["sic"] == "7372"
    assert sap["last_close"] == pytest.approx(213.65)
    assert sap["n_sourced"] == 4
    sap_scores = sap["scores"]
    assert [sap_scores[k]["score"]
            for k in personas_team.PERSONA_KEYS] == [
        "sourced", "sourced", "sourced", "sourced", "UNKNOWN"]
    sap_stances = sap["stances"]
    assert sap_stances["us_large_cap_fundamentals"]["stance"] == \
        "constructive"
    assert sap_stances["etf_index"]["stance"] == "constructive"
    assert sap_stances["fx_macro"]["stance"] == "cautious"
    assert sap_stances["crypto"]["stance"] == "cautious"
    assert sap_stances["earnings"]["stance"] == "UNKNOWN"
    sap_agreement = sap["agreement"]
    assert sap_agreement["rate"] == pytest.approx(1.0 / 3.0)
    assert sap_agreement["matching_pairs"] == 2
    assert sap_agreement["n_pairs"] == 6
    assert sap["sentiment"]["label"] == "NO HEADLINES"
    assert sap["sentiment"]["headline_count"] == 0
    # Round 13.2: the same team, measured on the fourth filer.
    assert summary["toyota_verdict"] == "win"
    toyota = summary["toyota"]
    assert toyota["run_id"] == "personas-team-toyota-2026-12-01"
    assert toyota["symbol"] == "TM"
    assert toyota["as_of"] == "2026-12-01"
    assert toyota["filer"] == "TOYOTA MOTOR CORP/"
    assert toyota["sic"] == "3711"
    assert toyota["last_close"] == pytest.approx(213.65)
    assert toyota["n_sourced"] == 4
    toyota_scores = toyota["scores"]
    assert [toyota_scores[k]["score"]
            for k in personas_team.PERSONA_KEYS] == [
        "sourced", "sourced", "sourced", "sourced", "UNKNOWN"]
    toyota_stances = toyota["stances"]
    assert toyota_stances["us_large_cap_fundamentals"]["stance"] == \
        "constructive"
    assert toyota_stances["etf_index"]["stance"] == "constructive"
    assert toyota_stances["fx_macro"]["stance"] == "cautious"
    assert toyota_stances["crypto"]["stance"] == "cautious"
    assert toyota_stances["earnings"]["stance"] == "UNKNOWN"
    toyota_agreement = toyota["agreement"]
    assert toyota_agreement["rate"] == pytest.approx(1.0 / 3.0)
    assert toyota_agreement["matching_pairs"] == 2
    assert toyota_agreement["n_pairs"] == 6
    # Three in-window 6-Ks — the first foreign filer with any —
    # generic text, zero lexicon matches.
    assert toyota["sentiment"]["label"] == "LOW-CONFIDENCE"
    assert toyota["sentiment"]["headline_count"] == 3
    assert toyota["sentiment"]["score"] is None
    assert toyota["sentiment"]["total_counted"] == 0


def test_eval_summary_reproducible(tmp_path):
    _, first = _run_eval(tmp_path / "a")
    _, second = _run_eval(tmp_path / "b")
    assert first.read_text(encoding="utf-8") == second.read_text(
        encoding="utf-8")


def test_eval_exits_nonzero_when_no_agreement_rate(tmp_path):
    """Fewer than 2 non-UNKNOWN stances -> exit 1 (no edge)."""
    aapl = json.loads(
        (ROOT / "examples" / "real-aapl-2026-11-27.json").read_text(
            encoding="utf-8"))
    market = json.loads(
        (ROOT / "examples" / "personas-team-inputs-2026-11-27.json")
        .read_text(encoding="utf-8"))
    result = personas_team.run_personas_team(aapl, market)
    for key in personas_team.PERSONA_KEYS:
        result["stances"][key] = {"persona": key, "stance": "UNKNOWN",
                                  "reason": "patched"}
        result["scores"][key] = {"persona": key, "score": "UNKNOWN",
                                 "sourced_values": [],
                                 "reason": "patched"}
    result["agreement"] = personas_team.agreement_rate(
        {k: "UNKNOWN" for k in personas_team.PERSONA_KEYS})
    with mock.patch.object(
            evaluate_personas_team.personas_team,
            "run_personas_team", return_value=result):
        code, output = _run_eval(tmp_path)
    assert code == 1
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "no edge"
    assert summary["agreement"]["rate"] is None
