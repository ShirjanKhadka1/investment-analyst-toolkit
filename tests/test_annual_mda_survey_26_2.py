"""Tests for the Round 26.2 new exhibit: Netflix (NFLX) MD&A
(protocol §26.2).

The figure channel's honest headroom on the 40-chunk baseline
is exhausted (25.1). The next gain is a NEW exhibit, not a new
chunk count and not a wider rule. The filer is named in the
protocol BEFORE any inspection of its MD&A content: Netflix,
Inc. (NFLX) — a large-cap filer with a single-segment
narrative MD&A, not yet surveyed. The freeze
(``scripts/fetch_annual_mda_26_2.py``, recorded live
2026-12-10) is the flattened classifier first try: the Item 7
heading at flat 138680-138765 (1 heading of 5 occurrences)
to the Item 7A heading at 176191-176249 (1 heading of 2
occurrences), 37,511 chars, ``verify_frozen_span`` passes —
the HTML reader was not needed. The survey
(``scripts/survey_forecast_tables_26_2.py``, the 20.1
pattern) is NEGATIVE as expected — 0 'Forecast' tokens, 1
'forecast' any case, 0 'outlook', 0 outlook-header tables —
and the Toyota control passes. The 20.1/21.1 surveys re-run
and reproduce the published round_24_2 record exactly; the
body read extends to 45 chunks (9 scored — ASML and JPM stay
UNKNOWN); the frozen re-eval reproduces the 22.3 rates over
the same 30 chunks, the 23.2 rates over the same 35, and the
24.2 rates over the same 40, chunk-by-chunk with 0
mismatches.

The cases below are proven on the EXACT text inspected live
2026-12-11 (the frozen NFLX fixture) and on synthetic HTML
built from the exact inspected shapes (tag-for-tag, body
prose shortened, never invented headings). No network
anywhere: every test reads the committed fixtures, synthetic
HTML, or stubbed fetch functions.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_26_2 as fetch_26_2
from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from scripts import survey_forecast_tables_26_2 as survey_26_2
from toolkit import guidance as guidance_mod
from toolkit import headlines
from toolkit import mda_body_read as body_mod
from toolkit import mda_figure_nonread_diagnostic as figure_diag_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

START_MARKER = fetch_20_1.MARKERS["10-K"][0]
END_MARKER = fetch_20_1.MARKERS["10-K"][1]

NFLX_FIXTURE = (ROOT / "examples"
                / "annual-mda-nflx-2026-12-11.json")
FIXTURE_AS_OF_24_2_20_1 = {**survey_20_1.FIXTURE_AS_OF,
                           "MSFT": "2026-12-11"}
FIXTURE_AS_OF_24_2_21_1 = {**survey_21_1.FIXTURE_AS_OF,
                           "JPM": "2026-12-11", "PG": "2026-12-10"}

# The secrets gate's email pattern (toolkit.guidance._EMAIL_RE).
EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _flatten(html):
    return guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))


# Synthetic filings built from the EXACT inspected HTML
# structure (tag-for-tag shapes from the re-fetched filings,
# body prose shortened, never invented headings).

# The flattened classifier freezes this one first try: the
# Item 7 heading follows a Table of Contents mention (page
# number), and the Item 7A heading follows body prose.
NFLX_FLAT_HTML = (
    "<html><body>"
    "<p>Item 7. Management\u2019s Discussion and Analysis of "
    "Financial Condition and Results of Operations 42</p>"
    "<p>ITEM 7. MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF "
    "FINANCIAL CONDITION AND RESULTS OF OPERATIONS</p>"
    "<p>Netflix is a streaming entertainment company. We added "
    "members in every region during the year.</p>"
    "<p>Content costs rose as we invested in original "
    "programming across languages.</p>"
    "<p>ITEM 7A. QUANTITATIVE AND QUALITATIVE DISCLOSURES ABOUT "
    "MARKET RISK</p>"
    "<p>We are exposed to foreign currency exchange risk on our "
    "international revenues.</p>"
    "</body></html>")

# The Item 7A heading split across two <span> elements (the
# MSFT shape): the flattened text reads "QUALITAT IVE", so
# the flattened classifier fails on the end marker and the
# HTML reader must recover it.
NFLX_SPLIT_END_HTML = (
    "<html><body>"
    "<p>ITEM 7. MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF "
    "FINANCIAL CONDITION AND RESULTS OF OPERATIONS</p>"
    "<p>Netflix is a streaming entertainment company. We added "
    "members in every region during the year.</p>"
    "<p id=\"item_7a\"><span>ITEM 7A. QUANTITATIVE AND "
    "QUALITAT</span><span>IVE DISCLOSURES ABOUT MARKET "
    "RISK</span></p>"
    "<p>We are exposed to foreign currency exchange risk on our "
    "international revenues.</p>"
    "</body></html>")

# The Item 7 heading split across two <span> elements: the
# flattened text reads "OPERAT IONS", so the flattened
# classifier fails on the start marker and the HTML reader
# must recover both markers.
NFLX_SPLIT_START_HTML = (
    "<html><body>"
    "<p id=\"item_7\"><span>ITEM 7. MANAGEMENT\u2019S DISCUSSION "
    "AND ANALYSIS OF FINANCIAL CONDITION AND RESULTS OF "
    "OPERAT</span><span>IONS</span></p>"
    "<p>Netflix is a streaming entertainment company. We added "
    "members in every region during the year.</p>"
    "<p>ITEM 7A. QUANTITATIVE AND QUALITATIVE DISCLOSURES ABOUT "
    "MARKET RISK</p>"
    "<p>We are exposed to foreign currency exchange risk on our "
    "international revenues.</p>"
    "</body></html>")

# No Item 7A heading anywhere: the next section is Item 8,
# so neither the flattened classifier nor the HTML reader
# can freeze a span.
NFLX_NO_END_HTML = (
    "<html><body>"
    "<p>ITEM 7. MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF "
    "FINANCIAL CONDITION AND RESULTS OF OPERATIONS</p>"
    "<p>Netflix is a streaming entertainment company. We added "
    "members in every region during the year.</p>"
    "<p>ITEM 8. FINANCIAL STATEMENTS AND SUPPLEMENTARY DATA</p>"
    "<p>Consolidated statements of income follow.</p>"
    "</body></html>")

# The Item 7A heading BEFORE the Item 7 heading in document
# order: the falsifier — an end heading at or before the
# start is not a boundary, so no span is frozen.
NFLX_END_FIRST_HTML = (
    "<html><body>"
    "<p>ITEM 7A. QUANTITATIVE AND QUALITATIVE DISCLOSURES ABOUT "
    "MARKET RISK</p>"
    "<p>We are exposed to foreign currency exchange risk on our "
    "international revenues.</p>"
    "<p>ITEM 7. MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF "
    "FINANCIAL CONDITION AND RESULTS OF OPERATIONS</p>"
    "<p>Netflix is a streaming entertainment company.</p>"
    "</body></html>")


def _classify(html):
    """The flattened classifier plus the mechanical verifier,
    on synthetic HTML — the freeze procedure's first step."""
    text = _flatten(html)
    mda_text, record = fetch_20_1.extract_mda(text, "10-K")
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    return text, mda_text, record


# --- The freeze procedure: flattened first, HTML second ---

def test_freeze_nflx_synthetic_flattened_first_try():
    """The flattened classifier freezes the synthetic NFLX
    filing first try: the Table of Contents mention (page
    number) is not a heading, the Item 7 heading is, and
    the Item 7A heading ends the span — 267 chars, and the
    verifier passes (no second start heading inside)."""
    text, mda_text, record = _classify(NFLX_FLAT_HTML)
    assert record["status"] == "frozen"
    assert record["mda_chars"] == 267
    assert record["start_span"] == [105, 190]
    assert record["end_span"] == [372, 430]
    assert len(record["start_occurrences"]) == 2
    assert [o["classification"] for o in
            record["start_occurrences"]] == ["mention", "heading"]
    assert len(record["end_occurrences"]) == 1
    assert record["end_occurrences"][0]["classification"] == (
        "heading")
    assert mda_text == text[105:372]
    assert mda_text.startswith(
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert mda_text.endswith("ITEM 7A. ")


def test_freeze_from_html_split_end_recovers():
    """The HTML reader recovers the split Item 7A heading:
    the flattened classifier fails (the end marker is absent
    from the flattened text — it reads 'QUALITAT IVE'), and
    the HTML freeze lands 191 chars from the flattened start
    to the HTML end heading, with the diagnosis recorded."""
    text, _mda_text, record = _classify(NFLX_SPLIT_END_HTML)
    assert record["status"] == "unknown"
    assert "absent from the flattened filing text" in (
        record["reason"])
    frozen, record, diagnosis = fetch_26_2.freeze_from_html(
        text, record, NFLX_SPLIT_END_HTML)
    assert record["status"] == "frozen"
    assert record["mda_chars"] == 191
    assert record["start_span"] == [8, 93]
    assert record["end_span"] == [199, 258]
    assert frozen == text[8:199]
    assert frozen.startswith(
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert "HTML structure" in record["reason"]
    end_heading = diagnosis["end"]["heading"]
    assert end_heading["block_id"] == "item_7a"
    assert end_heading["flat_span"] == [199, 258]
    assert diagnosis["start"]["heading"] is not None


def test_freeze_from_html_split_start_recovers():
    """The HTML reader recovers the split Item 7 heading too:
    the flattened classifier fails (the start marker is
    absent — it reads 'OPERAT IONS'), and the HTML freeze
    lands 192 chars from the HTML start heading to the
    flattened end heading."""
    text, _mda_text, record = _classify(NFLX_SPLIT_START_HTML)
    assert record["status"] == "unknown"
    assert "absent from the flattened filing text" in (
        record["reason"])
    frozen, record, diagnosis = fetch_26_2.freeze_from_html(
        text, record, NFLX_SPLIT_START_HTML)
    assert record["status"] == "frozen"
    assert record["mda_chars"] == 192
    assert record["start_span"] == [8, 94]
    assert record["end_span"] == [200, 258]
    assert frozen == text[8:200]
    start_heading = diagnosis["start"]["heading"]
    assert start_heading["block_id"] == "item_7"
    assert start_heading["flat_span"] == [8, 94]


def test_freeze_from_html_no_end_anywhere_unknown():
    """Both methods fail, so the filer is UNKNOWN with the
    reason recorded: the Item 7 start heading IS located in
    the HTML, but no Item 7A end boundary exists after it in
    any representation — no span is frozen and no Item 8
    substitution is made (not pre-registered)."""
    text, _mda_text, record = _classify(NFLX_NO_END_HTML)
    assert record["status"] == "unknown"
    frozen, record, diagnosis = fetch_26_2.freeze_from_html(
        text, record, NFLX_NO_END_HTML)
    assert frozen is None
    assert record["status"] == "unknown"
    assert record["mda_chars"] == 0
    assert "no end boundary exists" in record["reason"]
    assert "no Item 8 substitution" in record["reason"]
    assert diagnosis["start"]["heading"] is not None
    assert diagnosis["end"]["heading"] is None


def test_freeze_from_html_end_before_start_unknown():
    """The falsifier: an Item 7A heading that precedes the
    Item 7 heading in document order is not a boundary — the
    HTML freeze refuses it and the filer stays UNKNOWN."""
    text, _mda_text, record = _classify(NFLX_END_FIRST_HTML)
    assert record["status"] == "unknown"
    frozen, record, _diagnosis = fetch_26_2.freeze_from_html(
        text, record, NFLX_END_FIRST_HTML)
    assert frozen is None
    assert record["status"] == "unknown"
    assert "lies at or before the Item 7 start heading" in (
        record["reason"])
    assert "no Item 8 substitution" in record["reason"]


# --- The live fetch path, stubbed (no network) -------------

def _stub_fetch(monkeypatch, html):
    """Stub the EDGAR submissions index and document fetch so
    fetch_filer runs end to end without network."""
    submissions = {
        "filings": {"recent": {
            "form": ["10-K"],
            "accessionNumber": ["0001065280-26-000034"],
            "filingDate": ["2026-01-23"],
            "primaryDocument": ["nflx-20251231.htm"],
        }}}
    monkeypatch.setattr(fetch_26_2.edgar, "fetch_submissions",
                        lambda cik, user_agent=None: submissions)
    monkeypatch.setattr(fetch_26_2.edgar, "_get_text",
                        lambda url, user_agent=None: html)


def test_fetch_filer_stubbed_flattened_first_try(monkeypatch):
    """The fetch path freezes via the flattened classifier
    first try and records the method — the HTML reader is
    never invoked, so the record carries no html diagnosis."""
    _stub_fetch(monkeypatch, NFLX_FLAT_HTML)
    record, error = fetch_26_2.fetch_filer(
        {"ticker": "NFLX", "cik": 1065280, "form": "10-K"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert error is None
    assert record["filing"]["accession_number"] == (
        "0001065280-26-000034")
    assert record["filing"]["filed"] == "2026-01-23"
    assert record["filing"]["document"] == "nflx-20251231.htm"
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["mda_chars"] == 267
    assert record["mda"]["freeze_method"] == (
        "flattened classifier")
    assert "html" not in record["mda"]
    assert record["guidance"] is not None
    assert record["guidance"].get("figures", []) == []


def test_fetch_filer_stubbed_html_fallback(monkeypatch):
    """The fetch path falls back to the HTML reader when the
    flattened classifier fails: the split end heading freezes
    the span and the method is recorded as html_structure."""
    _stub_fetch(monkeypatch, NFLX_SPLIT_END_HTML)
    record, error = fetch_26_2.fetch_filer(
        {"ticker": "NFLX", "cik": 1065280, "form": "10-K"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert error is None
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["mda_chars"] == 191
    assert record["mda"]["freeze_method"] == "html_structure"
    assert record["mda"]["html"]["end"]["heading"][
        "block_id"] == "item_7a"


# --- The frozen NFLX fixture ---------------------------------

def test_nflx_fixture_frozen_flattened_classifier():
    """The frozen NFLX fixture: the most recent 10-K per the
    submissions index (filed 2026-01-23, accession
    0001065280-26-000034), frozen by the flattened classifier
    first try — Item 7 heading 138680-138765 to Item 7A
    heading 176191-176249, 37,511 chars, verifier passed,
    no HTML diagnosis, 0 prose guidance figures."""
    payload = _load(NFLX_FIXTURE)
    assert payload["as_of"] == "2026-12-11"
    assert "most recent 10-K per the submissions index" in (
        payload["source"])
    assert "EDGAR Archives (www.sec.gov)" in payload["source"]
    record = payload["filers"][0]
    assert record["ticker"] == "NFLX"
    assert record["filing"]["accession_number"] == (
        "0001065280-26-000034")
    assert record["filing"]["document"] == "nflx-20251231.htm"
    assert record["filing"]["filed"] == "2026-01-23"
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 37511
    assert mda["start_span"] == [138680, 138765]
    assert mda["end_span"] == [176191, 176249]
    assert mda["freeze_method"] == "flattened classifier"
    assert "html" not in mda
    assert mda["start_marker_matched"] == (
        "Management\u2019s Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures About Market "
        "Risk")
    assert len(mda["start_occurrences"]) == 5
    assert sum(1 for o in mda["start_occurrences"]
               if o["classification"] == "heading") == 1
    assert len(mda["end_occurrences"]) == 2
    assert sum(1 for o in mda["end_occurrences"]
               if o["classification"] == "heading") == 1
    mda_text = record["mda_text"]
    assert len(mda_text) == 37511
    assert mda_text.startswith(
        "Management\u2019s Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda_text.endswith("Item 7A. ")
    assert record["guidance"].get("figures", []) == []


def test_existing_fixtures_unchanged():
    """No existing frozen fixture is changed: the 24.2
    MSFT/JPM re-freeze and the previously-surveyed filers
    keep their frozen spans and UNKNOWN reasons."""
    msft = _load(ROOT / "examples"
                 / "annual-mda-msft-2026-12-11.json"
                 )["filers"][0]["mda"]
    assert msft["status"] == "frozen"
    assert msft["mda_chars"] == 51259
    assert msft["start_span"] == [175712, 175797]
    assert msft["end_span"] == [226971, 227030]
    jpm = _load(ROOT / "examples"
                / "annual-mda-jpm-2026-12-11.json"
                )["filers"][0]["mda"]
    assert jpm["status"] == "unknown"
    assert "short-form bold title block" in jpm["reason"]
    assert "no end boundary" in jpm["reason"]
    pg = _load(ROOT / "examples"
               / "annual-mda-pg-2026-12-10.json"
               )["filers"][0]["mda"]
    assert pg["status"] == "frozen"
    assert pg["mda_chars"] == 91880
    aapl = _load(ROOT / "examples"
                 / "annual-mda-aapl-2026-12-08.json"
                 )["filers"][0]["mda"]
    assert aapl["status"] == "frozen"
    assert aapl["start_span"] == [141413, 141498]
    assert aapl["end_span"] == [159044, 159102]
    sap = _load(ROOT / "examples"
                / "annual-mda-sap-2026-12-08.json"
                )["filers"][0]["mda"]
    assert sap["status"] == "frozen"
    assert sap["start_span"] == [318042, 318086]
    assert sap["end_span"] == [404380, 404422]


# --- The NFLX survey + the 20.1/21.1 re-runs -----------------

def test_survey_nflx_negative():
    """The NFLX survey (20.1 pattern): NFLX is surveyed
    (37,511 chars, 0 'Forecast' tokens, 1 'forecast' any
    case, 0 'outlook', 0 outlook-header tables), the Toyota
    control passes (4 'Forecast' tokens, 5 Table A rows),
    and the outcome is NEGATIVE — no surveyed MD&A carries
    a tabular forecast."""
    result = survey_26_2.run_survey(
        ROOT, protocol="docs/round-26-protocol.md §26.2")
    assert result["protocol"] == "docs/round-26-protocol.md §26.2"
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert len(result["control"]["detection"]["labels_found"]) == 5
    assert result["surveyed"] == ["NFLX"]
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert result["unknown"] == {}
    nflx = result["per_filer"]["NFLX"]
    assert nflx["mda_chars"] == 37511
    assert nflx["passes"] is False
    assert nflx["n_forecast_tokens"] == 0
    assert nflx["n_forecast_any_case"] == 1
    assert nflx["n_outlook_tokens"] == 0
    assert nflx["outlook_header"]["n_tables"] == 0
    assert nflx["n_prose_guidance_figures"] == 0
    assert nflx["filing"]["accession_number"] == (
        "0001065280-26-000034")
    assert result["fixtures"]["NFLX"] == (
        "annual-mda-nflx-2026-12-11.json")
    # The single 'forecast' is prose, not a table header.
    assert any("our forecast of future earnings" in ctx
               for ctx in nflx["forecast_contexts"])


def _published_24_2():
    return _load(ROOT / "docs"
                 / "personas-team-eval-results.json")["round_24_2"]


def _assert_survey_reproduces(fresh, published):
    """The re-run reproduces the published round_24_2 survey
    exactly: control, surveyed list, UNKNOWN set, outcome,
    and per-filer evidence."""
    assert fresh["control_passes"] == published["control_passes"]
    assert fresh["surveyed"] == published["surveyed"]
    assert sorted(fresh["unknown"]) == sorted(
        published["unknown"])
    assert fresh["outcome"] == published["outcome"]
    for ticker in published["surveyed"]:
        for field in ("mda_chars", "n_forecast_tokens",
                      "n_forecast_any_case", "n_outlook_tokens"):
            assert fresh["per_filer"][ticker][field] == (
                published["per_filer"][ticker][field]), ticker
        assert fresh["per_filer"][ticker]["outlook_header"][
            "n_tables"] == published["per_filer"][ticker][
            "outlook_header"]["n_tables"], ticker


def test_survey_rerun_20_1_reproduces_published_24_2():
    """The 20.1 re-run reads the same fixtures as 24.2 (MSFT
    2026-12-11) and reproduces its record exactly: surveyed
    [AAPL, MSFT, SAP], unknown [ASML], outcome NEGATIVE,
    Toyota control passes."""
    result = survey_20_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_20_1,
        protocol="docs/round-26-protocol.md §26.2")
    _assert_survey_reproduces(result, _published_24_2())
    assert result["per_filer"]["MSFT"]["mda_chars"] == 51259
    assert result["per_filer"]["SAP"]["n_forecast_tokens"] == 1
    assert result["per_filer"]["SAP"]["outlook_header"][
        "n_tables"] == 5


def test_survey_rerun_21_1_reproduces_published_24_2():
    """The 21.1 re-run reads the same fixtures as 24.2 (JPM
    2026-12-11, PG 2026-12-10) and reproduces its record
    exactly: surveyed [AMZN, GOOGL, META, NVDA, PG], unknown
    [JNJ, JPM, XOM], outcome NEGATIVE, Toyota control
    passes."""
    result = survey_21_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_21_1,
        protocol="docs/round-26-protocol.md §26.2")
    _assert_survey_reproduces(
        result, _published_24_2()["survey_21_1"])
    assert result["per_filer"]["PG"]["mda_chars"] == 91880
    assert "short-form bold title block" in (
        result["unknown"]["JPM"])


def test_survey_default_runs_unchanged():
    """The default runs are the 20.1/21.1 runs: the published
    20.1/21.1 results never move."""
    result_20_1 = survey_20_1.run_survey(ROOT)
    assert result_20_1["protocol"] == (
        "docs/round-20-protocol.md §20.1")
    assert result_20_1["surveyed"] == ["AAPL", "SAP"]
    assert result_20_1["outcome"] == "negative"
    assert sorted(result_20_1["unknown"]) == ["ASML", "MSFT"]
    result_21_1 = survey_21_1.run_survey(ROOT)
    assert result_21_1["protocol"] == (
        "docs/round-21-protocol.md §21.1")
    assert result_21_1["surveyed"] == ["AMZN", "GOOGL", "META",
                                       "NVDA"]
    assert result_21_1["outcome"] == "negative"
    assert sorted(result_21_1["unknown"]) == ["JNJ", "JPM",
                                              "PG", "XOM"]


# --- The extended body read ----------------------------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_26_2():
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_26_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_26_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_26_2,
        protocol="docs/round-26-protocol.md §26.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_26_2)


def test_body_read_extension_45_chunks_nflx_scored():
    """The extended body read covers 11 exhibits: 9 scored
    (NFLX joins the 8 from 24.2), 2 UNKNOWN, 45 chunks —
    figure 4/45, combined 36/45, lexicon 38/45. NFLX's 5
    chunks read figure 0/5, combined 4/5, lexicon 4/5, and
    the 4 new combined and 4 new lexicon reads are exactly
    NFLX's — the 24.2 rates over the same 40 chunks do not
    move."""
    result = _body_read_26_2()
    assert result["protocol"] == "docs/round-26-protocol.md §26.2"
    assert result["survey_order"] == list(body_mod.BODY_ORDER_26_2)
    assert result["n_exhibits"] == 11
    assert result["complete"] is True
    assert result["outcome"] == "measured"
    assert result["n_scored"] == 9
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 45
    assert result["expected_chunks"] == 55
    assert result["chunks_shortfall"] == 10
    assert "ASML and JPM are UNKNOWN" in result[
        "shortfall_reason"]
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 36
    assert result["n_lexicon_non_none"] == 38
    assert result["figure_read_rate"] == 4 / 45
    assert result["combined_read_rate"] == 36 / 45
    assert result["lexicon_read_rate"] == 38 / 45
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    assert set(per) == set(body_mod.BODY_ORDER_26_2)
    nflx = per["NFLX"]
    assert nflx["status"] == "scored"
    assert nflx["mda_chars"] == 37511
    assert nflx["filed"] == "2026-01-23"
    assert nflx["accession_number"] == "0001065280-26-000034"
    assert nflx["n_chunks"] == 5
    assert nflx["n_figure_non_none"] == 0
    assert nflx["n_combined_non_none"] == 4
    assert nflx["n_lexicon_non_none"] == 4
    assert [(c["score_lexicon_negation"], c["score_figure"],
             c["combined_score"]) for c in nflx["chunks"]] == [
        (1.0, None, 1.0), (1.0, None, 1.0),
        (None, None, None), (0.0, None, 0.0), (0.0, None, 0.0)]
    for chunk in nflx["chunks"]:
        assert chunk["chunk_length"] == 2000
        assert len(chunk["chunk_text"]) == 2000
    # ASML and JPM stay UNKNOWN with their 24.2 reasons.
    assert per["ASML"]["status"] == "unknown"
    assert per["JPM"]["status"] == "unknown"
    assert "short-form bold title block" in per["JPM"]["reason"]
    assert "no end boundary" in per["JPM"]["reason"]
    # The eight 24.2 exhibits keep their chunk counts.
    for ticker in ("AAPL", "MSFT", "SAP", "NVDA", "AMZN",
                   "GOOGL", "META", "PG"):
        assert per[ticker]["n_chunks"] == 5
    assert per["NVDA"]["n_figure_non_none"] == 2
    assert per["META"]["n_figure_non_none"] == 2


def test_body_read_24_2_scope_still_40_chunks():
    """The 24.2 scope is unchanged by this extension: 10
    exhibits, 8 scored, 40 chunks, figure 4/40, combined
    32/40, lexicon 34/40."""
    result = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)
    assert result["n_exhibits"] == 10
    assert result["n_scored"] == 8
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 40
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 32
    assert result["n_lexicon_non_none"] == 34


def test_body_read_default_run_still_22_3():
    """The default run is the 22.3 run: 8 exhibits, 6 scored,
    30 chunks, figure 4/30 — the published 22.3 result
    never moves."""
    result = body_mod.run_mda_body_read(ROOT, _lexicon())
    assert result["protocol"] == "docs/round-22-protocol.md §22.3"
    assert result["n_exhibits"] == 8
    assert result["n_scored"] == 6
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 30
    assert result["expected_chunks"] == 40
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 24
    assert result["n_lexicon_non_none"] == 26


def test_frozen_reeval_zero_mismatches_all_scopes():
    """The frozen re-eval: the 22.3 rates over the same 30
    chunks, the 23.2 rates over the same 35, and the 24.2
    rates over the same 40 reproduce chunk-by-chunk with 0
    mismatches — only the 5 new NFLX chunks are new."""
    lexicon = _lexicon()
    published_22_3 = figure_diag_mod.load_published_round_22_3(
        ROOT)
    published_23_2 = (
        figure_diag_mod.load_published_round_23_2_body(ROOT))
    published_24_2 = (
        figure_diag_mod.load_published_round_24_2_body(ROOT))
    body_22_3 = body_mod.run_mda_body_read(ROOT, lexicon)
    gate_22_3 = figure_diag_mod.check_reproduction(
        body_22_3, published_22_3)
    assert gate_22_3["passed"] is True
    assert gate_22_3["n_mismatches"] == 0
    body_23_2 = body_mod.run_mda_body_read(
        ROOT, lexicon, body_order=body_mod.BODY_ORDER_23_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_23_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_23_2,
        protocol="docs/round-23-protocol.md §23.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_23_2)
    gate_23_2 = figure_diag_mod.check_reproduction(
        body_23_2, published_23_2)
    assert gate_23_2["passed"] is True
    assert gate_23_2["n_mismatches"] == 0
    body_24_2 = body_mod.run_mda_body_read(
        ROOT, lexicon, body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)
    gate_24_2 = figure_diag_mod.check_reproduction(
        body_24_2, published_24_2)
    assert gate_24_2["passed"] is True
    assert gate_24_2["n_mismatches"] == 0
    # The 26.2 read adds exactly the 5 NFLX chunks as new.
    body_26_2 = _body_read_26_2()
    gate_26_2 = figure_diag_mod.check_reproduction(
        body_26_2, published_24_2)
    assert gate_26_2["passed"] is True
    assert gate_26_2["n_mismatches"] == 0
    assert gate_26_2["n_new_chunks"] == 5


def test_no_email_address_in_results():
    survey26 = survey_26_2.run_survey(ROOT)
    assert "@" not in json.dumps(survey26)
    assert not EMAIL_RE.search(json.dumps(survey26))
    survey20 = survey_20_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_20_1,
        protocol="docs/round-26-protocol.md §26.2")
    assert "@" not in json.dumps(survey20)
    survey21 = survey_21_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_21_1,
        protocol="docs/round-26-protocol.md §26.2")
    assert "@" not in json.dumps(survey21)
    body = _body_read_26_2()
    assert "@" not in json.dumps(body)
    assert "@" not in _load(NFLX_FIXTURE).__str__()


# --- The eval verdict -------------------------------------------

def test_eval_round_26_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 26.2 verdict in a new
    round_26_2 section (WIN: NFLX converts and is surveyed
    NEGATIVE, the re-runs reproduce 24.2 exactly, the body
    read is 45 chunks, the frozen re-eval passes with 0
    mismatches), keeps the earlier verdicts, and still exits
    0 on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_26_2 = summary["round_26_2"]
    assert round_26_2["verdict"] == "win"
    assert round_26_2["outcome"] == "negative"
    assert round_26_2["control_passes"] is True
    assert round_26_2["surveyed"] == ["NFLX"]
    assert round_26_2["second_filer"] is None
    assert "NFLX" in round_26_2["per_filer"]
    assert round_26_2["per_filer"]["NFLX"]["mda_chars"] == 37511
    assert round_26_2["unknown"] == {}
    assert round_26_2["survey_reproduction"]["passed"] is True
    assert round_26_2["survey_reproduction"]["round_20_1"][
        "n_mismatches"] == 0
    assert round_26_2["survey_reproduction"]["round_21_1"][
        "n_mismatches"] == 0
    assert round_26_2["frozen_reeval"]["passed"] is True
    assert round_26_2["frozen_reeval"]["n_mismatches"] == 0
    assert round_26_2["diagnosis"]["ticker"] == "NFLX"
    assert round_26_2["diagnosis"]["accession_number"] == (
        "0001065280-26-000034")
    assert round_26_2["diagnosis"]["freeze_method"] == (
        "flattened classifier")
    assert round_26_2["diagnosis"]["mda_chars"] == 37511
    body = round_26_2["body"]
    assert body["n_exhibits"] == 11
    assert body["n_scored"] == 9
    assert body["n_unknown"] == 2
    assert body["n_chunks"] == 45
    assert body["expected_chunks"] == 55
    assert body["chunks_shortfall"] == 10
    assert body["n_figure_non_none"] == 4
    assert body["n_combined_non_none"] == 36
    assert body["n_lexicon_non_none"] == 38
    assert body["complete"] is True
    assert body["outcome"] == "measured"
    nflx_row = next(row for row in body["per_exhibit"]
                    if row["ticker"] == "NFLX")
    assert nflx_row["n_figure_non_none"] == 0
    assert nflx_row["n_combined_non_none"] == 4
    assert nflx_row["n_lexicon_non_none"] == 4
    # Earlier verdicts still report.
    assert summary["round_25_2"]["verdict"] == "accepted-unknown"
    assert summary["round_25_1"]["verdict"] == "win"
    assert summary["round_25_1"]["outcome"] == "negative"
    assert summary["round_24_2"]["verdict"] == "partial"
    assert summary["round_24_2"]["outcome"] == "negative"
    assert summary["round_24_2"]["body"]["n_chunks"] == 40
    assert summary["round_23_2"]["verdict"] == "partial"
    assert summary["round_23_2"]["outcome"] == "negative"
    assert summary["round_23_2"]["surveyed"] == [
        "AMZN", "GOOGL", "META", "NVDA", "PG"]
    assert summary["round_23_3"]["verdict"] == "win"
    assert summary["round_23_3"]["outcome"] == "classified"
    assert summary["round_22_3"]["verdict"] == "win"
    assert summary["round_22_3"]["outcome"] == "measured"
    assert summary["round_22_3"]["n_chunks"] == 30
    assert summary["round_21_2"]["verdict"] == "win"
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_21_1"]["outcome"] == "negative"
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_19_3"]["verdict"] == "win"
