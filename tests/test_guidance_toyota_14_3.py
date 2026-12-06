"""Tests for Round 14, PR 14.3: company guidance for Toyota.

Two parts, in protocol order: first the ¥ / JPY currency
extension on synthetic strings (specified generically before
the Toyota exhibit was parsed — no new metric keywords, no
new horizon phrases, no window changes), then the committed
Toyota fixture itself, then the wiring of the Toyota result
into the personas team eval.

The Toyota finding (see the fixture tests below): the
earnings 6-K's exhibit states its FY2027 forecast as a table
in millions of yen — no "expect" prose, no range, no
¥/billion unit next to a figure, and the FY2027 horizon is
outside the parser's fixed 2026 horizon vocabulary — so the
fixed parser returns no figure and the 14.3 verdict was
UNKNOWN with the exact reason. Round 15, PR 15.1 supersedes
that verdict (not the prose finding): ``guidance_for_record``
now falls back to the forecast-table reader, which grounds
Toyota with 5 spanned figures — the three tests that asserted
the UNKNOWN outcome are updated here with a 15.1 note, and
the figure-level proof lives in
``tests/test_table_guidance_15_1.py``. The synthetic tests
prove the ¥/JPY extension itself works for prose-style yen
guidance.
"""

import json
from pathlib import Path

from toolkit import guidance

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "earnings-guidance-toyota-2026-12-01.json"


def _key(figure):
    return (figure["metric"], figure["horizon"],
            figure.get("low"), figure.get("high"),
            figure.get("value"), figure.get("unit"),
            figure.get("qualifier"))


# --- Synthetic ¥ / JPY strings: the currency extension ---------

def test_yen_between_range_trillion():
    figures = guidance.parse_guidance(
        "We expect full-year 2026 total net sales between "
        "¥14.2 trillion and ¥15.2 trillion.")
    assert len(figures) == 1
    figure = figures[0]
    assert _key(figure) == ("total net sales", "FY2026",
                            14.2, 15.2, None, "JPY trillion", None)
    assert figure["currency"] == "JPY"
    assert "14.2" in figure["span_text"]
    assert "15.2" in figure["span_text"]


def test_jpy_token_between_range_trillion():
    figures = guidance.parse_guidance(
        "We expect for 2026 total revenue between JPY 3.9 "
        "trillion and JPY 4.1 trillion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("total revenue", "FY2026",
                                3.9, 4.1, None, "JPY trillion", None)
    assert figures[0]["currency"] == "JPY"


def test_yen_range_of_operating_profit():
    figures = guidance.parse_guidance(
        "For 2026, Toyota expects operating profit in the "
        "outlook range of ¥3.9 - 4.1 trillion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("operating profit", "FY2026",
                                3.9, 4.1, None, "JPY trillion", None)
    assert figures[0]["currency"] == "JPY"


def test_yen_around_money():
    figures = guidance.parse_guidance(
        "For 2026, we expect R&D costs of around ¥1.2 trillion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("R&D costs", "FY2026", None, None,
                                1.2, "JPY trillion", "around")
    assert figures[0]["currency"] == "JPY"


def test_yen_range_then_metric_operating_profit():
    figures = guidance.parse_guidance(
        "For 2026, we expect ¥3.9 - 4.1 trillion operating "
        "profit.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("operating profit", "FY2026",
                                3.9, 4.1, None, "JPY trillion", None)


def test_yen_billion_unit():
    figures = guidance.parse_guidance(
        "We expect Q4 2026 total net sales between ¥500 billion "
        "and ¥520 billion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("total net sales", "Q4 2026",
                                500.0, 520.0, None, "JPY billion",
                                None)
    assert figures[0]["currency"] == "JPY"


def test_yen_range_without_expect_context_is_not_guidance():
    figures = guidance.parse_guidance(
        "Total net sales between ¥14.2 trillion and ¥15.2 "
        "trillion were reported for the quarter.")
    assert figures == []


# --- The committed Toyota fixture: provenance + the UNKNOWN ---

def _load_fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _record():
    data = _load_fixture()
    assert len(data["filers"]) == 1
    return data["filers"][0]


def test_fixture_toyota_provenance():
    data = _load_fixture()
    assert data["as_of"] == "2026-12-01"
    assert "fetched 2026-12-03" in data["source"]
    record = _record()
    assert record["ticker"] == "TM"
    assert record["as_of"] == "2026-12-01"
    filing = record["filing"]
    assert filing["form"] == "6-K"
    assert filing["filed"] == "2026-11-05"
    assert filing["accession_number"] == "0001193125-26-448368"
    assert filing["document"] == "d87505dex992.htm"
    assert filing["exhibit"] == "99.2"
    assert filing["url"].endswith("d87505dex992.htm")
    assert filing["filing_document"] == "d87505d6k.htm"
    assert len(record["exhibit_text"]) == 47138
    assert record["exhibit_text"].startswith(
        "EX-99.2 3 d87505dex992.htm FY2027 SEMI-ANNUAL FINANCIAL "
        "SUMMARY")


def test_fixture_toyota_no_parseable_figure():
    # The forecast IS in the exhibit — as a table in millions
    # of yen ("Forecast of Consolidated Results for FY2027 ...
    # Full-year 53,500,000 ... Million yen"), not as prose
    # ranges — so the fixed parser returns no figure.
    record = _record()
    text = record["exhibit_text"]
    assert "Forecast of Consolidated Results for FY2027" in text
    assert "53,500,000" in text
    assert guidance.parse_guidance(text) == []


def test_fixture_toyota_prose_cause_unchanged():
    # 15.1 supersedes the 14.3 UNKNOWN verdict (see
    # test_table_guidance_15_1.py: guidance_for_record now
    # grounds Toyota via the table reader). What stays true
    # from 14.3 is the prose cause: the two "expect" hits are
    # boilerplate, not guidance — both sit in the cautionary
    # forward-looking-statements paragraph ("plans and
    # expectations"), nowhere near a figure — and the exhibit's
    # horizon is FY2027 throughout, outside the prose parser's
    # fixed 2026 horizon vocabulary (the 15.1 FY2027 extension
    # adds the horizon but no "expect" appears near a figure,
    # so the prose parser still returns no figure).
    assert guidance.parse_guidance(_record()["exhibit_text"]) == []
    text = _record()["exhibit_text"]
    assert text.lower().count("expect") == 2
    assert "for 2026" not in text.lower()
    assert text.count("FY2027") == 73


def test_fixture_toyota_no_email_addresses():
    # The exhibit carries no contact addresses at all (and the
    # fetcher redacts any it finds at record time).
    assert "@" not in _record()["exhibit_text"]


def test_load_guidance_fixture_by_ticker_toyota():
    records = guidance.load_guidance_fixture(FIXTURE)
    assert sorted(records) == ["TM"]
    assert records["TM"]["filing"]["filed"] == "2026-11-05"


# --- The fetcher's Toyota selection + exhibit discovery --------

def test_toyota_earnings_exhibit_number_from_filing_text():
    from scripts import fetch_earnings_guidance as fetch_mod

    earnings_6k = (
        "<html><body>Material Contained in this Report: I. "
        "English translations of the original Japanese-language "
        "documents with respect to the Changes to Organizational "
        "Structure. II. English translations of the original "
        "Japanese-language documents with respect to the "
        "registrant's results of operations for the second "
        "quarter of FY2027 ended September 30, 2026. III. "
        "English translations of the second quarter of FY2027 "
        "Presentation Documents.</body></html>")
    assert fetch_mod._toyota_earnings_exhibit_number(
        earnings_6k) == 2
    statements_only = (
        "<html><body>Material Contained in this Report: I. The "
        "registrant's Unaudited Condensed Consolidated Financial "
        "Statements for the periods ended September 30, 2026, "
        "prepared in accordance with IFRS.</body></html>")
    assert fetch_mod._toyota_earnings_exhibit_number(
        statements_only) is None


def test_most_recent_earnings_6k_skips_the_securities_report():
    """Selection from the committed submissions recording,
    with the filing texts mocked (no network): the newest 6-K
    (2026-11-27) names only financial statements, so it is
    skipped and the 2026-11-05 earnings 6-K is selected."""
    from unittest import mock

    from scripts import fetch_earnings_guidance as fetch_mod

    statements_6k = (
        "<html><body>Material Contained in this Report: I. The "
        "registrant's Unaudited Condensed Consolidated Financial "
        "Statements for the periods ended September 30, 2026."
        "</body></html>")
    earnings_6k = (
        "<html><body>Material Contained in this Report: I. "
        "Changes to Organizational Structure. II. English "
        "translations of the original Japanese-language documents "
        "with respect to the registrant's results of operations "
        "for the second quarter of FY2027.</body></html>")

    def fake_get_text(url, user_agent=None):
        if "000119312526479077" in url:
            return statements_6k
        if "000119312526448368" in url:
            return earnings_6k
        raise AssertionError(f"unexpected fetch: {url}")

    with mock.patch.object(fetch_mod.edgar, "_get_text",
                           side_effect=fake_get_text):
        found = fetch_mod._most_recent_earnings_6k(
            ROOT / "examples" / "real-toyota-2026-12-01.json",
            "2026-12-01", user_agent="test@example.com")
    assert found == ("2026-11-05", "0001193125-26-448368",
                     "d87505d6k.htm", 2)


def test_find_toyota_exhibit_from_accession_index():
    """Exhibit discovery from a fake accession index (no
    network): exactly one document named ex99<n>.htm."""
    from unittest import mock

    from scripts import fetch_earnings_guidance as fetch_mod

    filing_html = (
        "<html><body>Material Contained in this Report: I. "
        "Changes. II. results of operations for the second "
        "quarter of FY2027.</body></html>")
    index = {"directory": {"item": [
        {"name": "d87505d6k.htm"},
        {"name": "d87505dex991.htm"},
        {"name": "d87505dex992.htm"},
        {"name": "d87505dex993.htm"},
    ]}}
    with mock.patch.object(fetch_mod.edgar, "_get_json",
                           return_value=index):
        doc, number = fetch_mod._find_toyota_exhibit(
            "test@example.com", 1094517, "0001193125-26-448368",
            filing_html)
    assert (doc, number) == ("d87505dex992.htm", 2)


# --- Wiring: the Toyota personas team eval ----------------------

def test_toyota_guidance_only_event_grounded_via_table_15_1():
    # 15.1 supersedes the 14.3 UNKNOWN event: the guidance-only
    # event now carries the table reader's grounded guidance
    # (see test_table_guidance_15_1.py for the figure-level
    # assertions). What stays true from 14.3 is the wiring
    # around it: the event names the real exhibit (99.2, not
    # the ASML/SAP 99.1), reports no values, and guidance alone
    # never sources the section or sets a stance.
    from toolkit import headlines as headlines_mod
    from toolkit import personas_team

    toyota = json.loads(
        (ROOT / "examples" / "real-toyota-2026-12-01.json")
        .read_text(encoding="utf-8"))
    market = json.loads(
        (ROOT / "examples" / "personas-team-inputs-2026-12-01.json")
        .read_text(encoding="utf-8"))
    headlines = json.loads(
        (ROOT / "examples" / "headlines-toyota-2026-12-01.json")
        .read_text(encoding="utf-8"))
    lexicon = headlines_mod.load_lexicon(
        ROOT / "examples" / "headline-sentiment-lexicon.json")
    result = personas_team.run_personas_team(
        toyota, market, headlines, lexicon,
        run_id=personas_team.RUN_ID_TM, symbol="TM",
        prior_as_of=personas_team.PRIOR_AS_OF_TM,
        quarter_end=None,
        guidance_record=_record())
    events = result["sections"]["earnings"]["events"]
    assert len(events) == 1
    event = events[0]
    assert event["date"] == "2026-11-05"
    assert isinstance(event["guidance"], dict)
    assert event["guidance"]["status"] == "grounded"
    assert len(event["guidance"]["figures"]) == 5
    assert all(f.get("source") == "table"
               for f in event["guidance"]["figures"])
    # The guidance-only event names the real exhibit (99.2,
    # not the ASML/SAP 99.1) and reports no values.
    assert "exhibit 99.2" in event["derivation"]
    # The input event (not the section row) carries the
    # reported values: a guidance-only event reports none.
    inputs = personas_team.build_personas_team_inputs(
        toyota, market, headlines,
        prior_as_of=personas_team.PRIOR_AS_OF_TM,
        quarter_end=None,
        guidance_record=_record())
    input_event = inputs["earnings_events"][0]
    assert input_event["reported_revenue"] is None
    assert input_event["reported_eps"] is None
    # Guidance alone never sources the section or sets a
    # stance — the 13.2 Toyota scores, stances and agreement
    # are unchanged.
    assert result["scores"]["earnings"]["score"] == "UNKNOWN"
    assert result["stances"]["earnings"]["stance"] == "UNKNOWN"
    assert result["agreement"]["rate"] == 1.0 / 3.0
    assert result["agreement"]["matching_pairs"] == 2
    assert [result["scores"][k]["score"]
            for k in personas_team.PERSONA_KEYS] == [
        "sourced", "sourced", "sourced", "sourced", "UNKNOWN"]


def test_eval_round_14_3_now_grounded_and_13_3_unchanged(tmp_path):
    """15.1 supersedes the 14.3 verdict: the eval script's
    round_14_3 section is a live re-computation, so it now
    reports Toyota grounded (5 figures, table source), while
    the 13.3 verdicts are unchanged and the eval still exits 0
    on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-03", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_14_3 = summary["round_14_3"]
    assert round_14_3["guidance"]["verdict"] == "win"
    assert "grounded" in round_14_3["guidance"]["reason"]
    toyota = round_14_3["guidance"]["toyota"]
    assert toyota["status"] == "grounded"
    assert toyota["n_figures"] == 5
    # The Toyota row now carries the guidance-only event.
    assert "14.3 guidance-only event" in \
        summary["toyota"]["earnings_reason"]
    # Round 13.3 is unchanged: grounded for ASML + SAP,
    # UNKNOWN for AAPL; sentiment still no edge.
    round_13_3 = summary["round_13_3"]
    assert round_13_3["guidance"]["verdict"] == "win"
    assert round_13_3["guidance"]["per_filer"]["ASML"]["status"] \
        == "grounded"
    assert round_13_3["guidance"]["per_filer"]["ASML"][
        "n_figures"] == 6
    assert round_13_3["guidance"]["per_filer"]["SAP"]["status"] \
        == "grounded"
    assert round_13_3["guidance"]["per_filer"]["SAP"][
        "n_figures"] == 6
    assert round_13_3["guidance"]["per_filer"]["AAPL"]["status"] \
        == "UNKNOWN"
    assert round_13_3["sentiment"]["verdict"] == "no edge"
