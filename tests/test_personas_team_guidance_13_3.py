"""Tests for the Round 13.3 guidance wiring (protocol §13.3a).

The guidance fixture is wired into the personas team runs:
AAPL's derived earnings event carries guidance UNKNOWN (its
exhibit gives no forward guidance figures), while ASML and SAP
— no quarterly XBRL, so no derived quarter — get a
guidance-only event carrying the grounded 6-K guidance. The
scoring and stance rules are unchanged: guidance alone never
sources the earnings section and never sets its stance.
"""

import json
from pathlib import Path

from toolkit import guidance as guidance_mod
from toolkit import headlines as headlines_mod
from toolkit import personas_team

ROOT = Path(__file__).resolve().parent.parent
AAPL_FIXTURE = ROOT / "examples" / "real-aapl-2026-11-27.json"
ASML_FIXTURE = ROOT / "examples" / "real-asml-2026-11-27.json"
SAP_FIXTURE = ROOT / "examples" / "real-sap-2026-11-27.json"
MARKET_FIXTURE = ROOT / "examples" / "personas-team-inputs-2026-11-27.json"
HEADLINES_FIXTURE = ROOT / "examples" / "headlines-aapl-2026-11-27.json"
HEADLINES_ASML_FIXTURE = ROOT / "examples" / "headlines-asml-2026-11-27.json"
HEADLINES_SAP_FIXTURE = ROOT / "examples" / "headlines-sap-2026-11-27.json"
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _records():
    return guidance_mod.load_guidance_fixture(GUIDANCE_FIXTURE)


def _run(filer_path, headlines_path, symbol, run_id,
         prior_as_of, quarter_end, guidance_record):
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    return personas_team.run_personas_team(
        _load(filer_path), _load(MARKET_FIXTURE),
        _load(headlines_path), lexicon,
        run_id=run_id, symbol=symbol, prior_as_of=prior_as_of,
        quarter_end=quarter_end,
        guidance_record=guidance_record)


def test_aapl_event_carries_guidance_unknown_with_reason():
    result = _run(AAPL_FIXTURE, HEADLINES_FIXTURE, "AAPL",
                  personas_team.RUN_ID,
                  personas_team.PRIOR_AS_OF_AAPL,
                  personas_team.QUARTER_END_AAPL,
                  _records()["AAPL"])
    events = result["sections"]["earnings"]["events"]
    assert len(events) == 1
    event = events[0]
    assert event["guidance"] == "UNKNOWN"
    assert "no forward guidance figure" in event["guidance_reason"]
    # The 11.1 PRIOR-YEAR read is untouched by the wiring.
    assert result["stances"]["earnings"]["stance"] == "constructive"
    assert result["stances"]["earnings"]["basis"] == "PRIOR-YEAR"
    assert result["scores"]["earnings"]["score"] == "sourced"


def test_asml_guidance_only_event_grounded():
    result = _run(ASML_FIXTURE, HEADLINES_ASML_FIXTURE, "ASML",
                  personas_team.RUN_ID_ASML,
                  personas_team.PRIOR_AS_OF_ASML, None,
                  _records()["ASML"])
    events = result["sections"]["earnings"]["events"]
    assert len(events) == 1
    event = events[0]
    assert event["date"] == "2026-10-14"
    guidance = event["guidance"]
    assert guidance["status"] == "grounded"
    assert len(guidance["figures"]) == 6
    assert guidance["source"]["accession_number"] == \
        "0001628280-26-065813"
    metrics = {f["metric"] for f in guidance["figures"]}
    assert metrics == {"total net sales", "gross margin",
                       "R&D costs", "SG&A costs"}
    # The input event (not the section row) carries the
    # reported values: a guidance-only event reports none.
    inputs = personas_team.build_personas_team_inputs(
        _load(ASML_FIXTURE), _load(MARKET_FIXTURE),
        _load(HEADLINES_ASML_FIXTURE),
        prior_as_of=personas_team.PRIOR_AS_OF_ASML,
        quarter_end=None,
        guidance_record=_records()["ASML"])
    input_event = inputs["earnings_events"][0]
    assert input_event["reported_revenue"] is None
    assert input_event["reported_eps"] is None
    # Guidance alone never sources the section or sets a stance.
    assert result["scores"]["earnings"]["score"] == "UNKNOWN"
    assert result["stances"]["earnings"]["stance"] == "UNKNOWN"
    assert result["agreement"]["rate"] == 2 / 6


def test_sap_guidance_only_event_grounded():
    result = _run(SAP_FIXTURE, HEADLINES_SAP_FIXTURE, "SAP",
                  personas_team.RUN_ID_SAP,
                  personas_team.PRIOR_AS_OF_SAP, None,
                  _records()["SAP"])
    events = result["sections"]["earnings"]["events"]
    assert len(events) == 1
    event = events[0]
    assert event["date"] == "2026-10-26"
    guidance = event["guidance"]
    assert guidance["status"] == "grounded"
    assert len(guidance["figures"]) == 6
    assert guidance["source"]["accession_number"] == \
        "0001104659-26-118617"
    metrics = {f["metric"] for f in guidance["figures"]}
    assert metrics == {"cloud revenue", "cloud revenue growth",
                       "cloud and software revenue",
                       "cloud and software revenue growth",
                       "operating profit (non-IFRS)",
                       "operating profit growth"}
    assert result["scores"]["earnings"]["score"] == "UNKNOWN"
    assert result["stances"]["earnings"]["stance"] == "UNKNOWN"


def test_no_guidance_record_is_backward_compatible():
    # Without a record the AAPL event is exactly as before 13.3,
    # and ASML gets no events at all.
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    aapl = personas_team.run_personas_team(
        _load(AAPL_FIXTURE), _load(MARKET_FIXTURE),
        _load(HEADLINES_FIXTURE), lexicon)
    event = aapl["sections"]["earnings"]["events"][0]
    assert event["guidance"] == "UNKNOWN"
    assert "guidance_reason" not in event
    asml = personas_team.run_personas_team(
        _load(ASML_FIXTURE), _load(MARKET_FIXTURE),
        _load(HEADLINES_ASML_FIXTURE), lexicon,
        run_id=personas_team.RUN_ID_ASML, symbol="ASML",
        prior_as_of=personas_team.PRIOR_AS_OF_ASML,
        quarter_end=None)
    assert asml["sections"]["earnings"]["events"] == []


def test_sentiment_items_list_matched_words():
    result = _run(AAPL_FIXTURE, HEADLINES_FIXTURE, "AAPL",
                  personas_team.RUN_ID,
                  personas_team.PRIOR_AS_OF_AAPL,
                  personas_team.QUARTER_END_AAPL,
                  _records()["AAPL"])
    items = result["sentiment"]["items"]
    assert len(items) == 2
    for item in items:
        assert item["pos_words"] == []
        assert item["neg_words"] == []
