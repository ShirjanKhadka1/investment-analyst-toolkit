"""Tests for the Round 23.2 PG/JPM punctuated-heading classifier
fix (protocol §23.2).

The 21.1 survey left JPM and PG UNKNOWN for the same
mechanical defect: the real section heading is punctuated
with a period, which the 20.1 classifier reads as a
cross-reference mention. The fix (finding 7, in
``scripts/fetch_annual_mda_20_1.py``) looks past a
heading-terminating "." or closing quote U+201D and
classifies by what follows the punctuation: a digit is a
TOC page number, a parenthesised citation or a lower-case
continuation is a cross-reference, an index subsection
label is a label, and a capital-letter sentence is body
prose.

The classifier cases below are proven on the EXACT text
inspected live 2026-12-10 (verbatim excerpts from the
re-fetched filings), never on invented wording. The
re-freeze fixtures are the frozen record: PG converts
(91,880 chars, Item 7 heading 112688-112773 to Item 7A
entry 204568-204626) and JPM stays UNKNOWN (the fixed
rule's freeze attempt is rejected by the 21.1 mechanical
verification). The survey re-run reads the 2026-12-10
JPM/PG fixtures while the 21.1 default run — and its
published result — never moves; the body read extends to
the two new exhibits (35 chunks, not the protocol's "40
if both land", because JPM stays UNKNOWN). No network
anywhere: every test reads the committed fixtures.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_23_2 as fetch_23_2
from scripts import survey_forecast_tables_21_1 as survey_mod
from toolkit import headlines
from toolkit import mda_body_read as body_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

START_MARKER = fetch_20_1.MARKERS["10-K"][0]
END_MARKER = fetch_20_1.MARKERS["10-K"][1]

# Frozen fixtures: the 21.1 set (2026-12-09) and the 23.2
# re-freeze (JPM/PG 2026-12-10).
FIXTURES_21_1 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-09.json"
    for ticker in ("NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ",
                   "XOM", "PG")
}
FIXTURES_23_2 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-10.json"
    for ticker in ("JPM", "PG")
}
FIXTURE_AS_OF_23_2 = {**survey_mod.FIXTURE_AS_OF,
                      "JPM": "2026-12-10", "PG": "2026-12-10"}

# The secrets gate's email pattern (toolkit.guidance._EMAIL_RE).
EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _occurrences(text, marker):
    return fetch_20_1._occurrences(text, marker)


def _classify(text, marker):
    """Classification of the FIRST marker occurrence in
    ``text`` (the text starts with the marker; the following
    prose may contain the marker words again, as the real
    JPM listing sentence does)."""
    occs = _occurrences(text, marker)
    assert len(occs) >= 1
    return occs[0]


# --- The fixed classifier, on the exact inspected text -------

def test_pg_start_heading_period_then_subsection_and_prose():
    """PG's real Item 7 heading: the marker is followed by
    '. Forward-Looking Statements Certain statements in this
    report, ...' — the first MD&A subsection title plus its
    body prose. A heading now, not a mention."""
    text = (START_MARKER + ". Forward-Looking Statements "
            "Certain statements in this report, other than "
            "purely historical information, including "
            "estimates, projections, statements relating to "
            "our business plans, objectives and expected "
            "operating results, and the assumptions upon which "
            "those statements are based, are "
            "\u201cforward-looking statements\u201d")
    occ = _classify(text, START_MARKER)
    assert occ["classification"] == "heading"
    assert occ["reason"] == "followed by '.' and body prose"


def test_pg_end_heading_period_then_incorporation_sentence():
    """PG's real Item 7A entry: the marker is followed by
    '. The information required by this item is incorporated
    by reference to the section entitled Other Information
    in the MD&A ...' — the genuine Item 7A boundary."""
    text = (END_MARKER + ". The information required by this "
            "item is incorporated by reference to the section "
            "entitled Other Information in the MD&A and Note "
            "9 to the Consolidated Financial Statements.")
    occ = _classify(text, END_MARKER)
    assert occ["classification"] == "heading"
    assert occ["reason"] == "followed by '.' and body prose"


def test_jpm_listing_entry_period_then_sentence_is_heading():
    """JPM's Item 7 listing entry: the marker is followed by
    '. Management's discussion and analysis of financial
    condition and results of operations, entitled ... ,
    appears on pages 46-160.' — a capital-letter sentence,
    so a heading under the mechanical rule. It is the
    second heading inside JPM's attempted span, which is
    what lets the mechanical verification reject it."""
    text = (START_MARKER + ". Management\u2019s discussion and "
            "analysis of financial condition and results of "
            "operations, entitled \u201cManagement\u2019s "
            "discussion and analysis,\u201d appears on pages "
            "46-160.")
    occ = _classify(text, START_MARKER)
    assert occ["classification"] == "heading"
    assert occ["reason"] == "followed by '.' and body prose"


def test_jpm_item_7a_entry_period_then_refer_sentence():
    """JPM's Item 7A entry: the marker is followed by
    '. Refer to the Market Risk Management section of
    Management's discussion and analysis on pages 133-142
    ...' — a capital-letter sentence, so a heading."""
    text = (END_MARKER + ". Refer to the Market Risk "
            "Management section of Management\u2019s discussion "
            "and analysis on pages 133-142 for a discussion "
            "of quantitative and qualitative disclosures "
            "about market risk.")
    occ = _classify(text, END_MARKER)
    assert occ["classification"] == "heading"
    assert occ["reason"] == "followed by '.' and body prose"


def test_period_then_page_number_stays_toc_mention():
    """A period followed by a page number is still a
    table-of-contents entry: JPM's TOC occurrences
    ('. 33 Item 7A. ...', '. 33 Item 8. ...') and PG's
    ('. 13 Item 7A. ...')."""
    for following in ((". 33 Item 7A. Quantitative and "
                       "Qualitative Disclosures About Market "
                       "Risk. 33 Item 8."),
                      (". 13 Item 7A. Quantitative and "
                       "Qualitative Disclosures about Market "
                       "Risk 32 Item 8.")):
        occ = _classify(START_MARKER + following, START_MARKER)
        assert occ["classification"] == "mention"
        assert occ["reason"] == ("followed by '.' and a page "
                                 "number (table-of-contents "
                                 "entry)")


def test_msft_quote_then_citation_stays_mention():
    """MSFT's end-marker occurrence: the marker is followed
    by '\\u201d (Part II, Item 7A of this Form 10-K)' — a
    parenthesised citation, not a heading. The decision rule
    does not convert it."""
    text = (END_MARKER + "\u201d (Part II, Item 7A of this "
            "Form 10-K). Readers are cautioned not to place "
            "undue reliance on forward-looking statements.")
    occ = _classify(text, END_MARKER)
    assert occ["classification"] == "mention"
    assert occ["reason"] == ("followed by '\u201d' and a "
                             "parenthesised citation "
                             "(cross-reference mention)")


def test_quote_then_lowercase_continuation_stays_mention():
    """A closing quote followed by a lower-case continuation
    is a cross-reference mid-sentence, not a heading:
    MSFT's start occurrence '\\u201d in our Annual Report on
    Form 10-K for the year ended June 30, 2025.'"""
    text = (START_MARKER + "\u201d in our Annual Report on "
            "Form 10-K for the year ended June 30, 2025.")
    occ = _classify(text, START_MARKER)
    assert occ["classification"] == "mention"
    assert occ["reason"] == ("followed by '\u201d' and a "
                             "lower-case continuation "
                             "(cross-reference mention)")


def test_period_then_index_label_stays_mention():
    """A period followed by an index subsection label ('A.
    Operating Results') is a label, not a heading."""
    occ = _classify(START_MARKER + ". A. Operating Results",
                    START_MARKER)
    assert occ["classification"] == "mention"
    assert "index subsection label" in occ["reason"]


def test_period_then_nothing_stays_mention():
    occ = _classify(START_MARKER + ".", START_MARKER)
    assert occ["classification"] == "mention"
    assert occ["reason"] == ("followed by '.' and nothing else "
                             "(cross-reference mention)")


def test_comma_and_paren_keep_immediate_mention():
    """A comma or an opening paren after a marker is a
    mid-sentence continuation, never a heading terminator,
    so only '.' and U+201D are looked past: JPM's '.
    ...' listing is the exception, these are not."""
    occ = _classify(START_MARKER + ", entitled "
                    "\u201cManagement\u2019s discussion and "
                    "analysis,\u201d appears on pages 46-160.",
                    START_MARKER)
    assert occ["classification"] == "mention"
    assert occ["reason"] == ("followed by ',' "
                             "(cross-reference mention)")
    occ = _classify(START_MARKER + " (\u201cMD&A\u201d) is "
                    "intended to help the reader understand "
                    "the results of operations",
                    START_MARKER)
    assert occ["classification"] == "mention"
    assert occ["reason"] == ("followed by '(' "
                             "(cross-reference mention)")


# --- The full extraction, on synthetic filings built from the
# --- exact inspected text --------------------------------------

def test_extract_mda_pg_synthetic_freezes():
    """The PG shape end to end: Item 6, then Item 7 with the
    punctuated heading, MD&A body, then the Item 7A entry —
    the fixed rule freezes from the Item 7 heading to the
    Item 7A entry, and the frozen text holds no 'Quantitative
    and Qualitative'."""
    text = (
        "Item 6. Intentionally Omitted. Item 7. "
        + START_MARKER + ". Forward-Looking Statements "
        "Certain statements in this report, other than purely "
        "historical information, including estimates, "
        "projections, statements relating to our business "
        "plans, objectives and expected operating results. "
        "OVERVIEW Our business is organised around five "
        "segments. Item 7A. " + END_MARKER + ". The "
        "information required by this item is incorporated by "
        "reference to the section entitled Other Information "
        "in the MD&A and Note 9 to the Consolidated Financial "
        "Statements. Item 8. Financial Statements and "
        "Supplementary Data.")
    mda_text, record = fetch_20_1.extract_mda(text, "10-K")
    assert record["status"] == "frozen"
    assert mda_text is not None
    assert mda_text.startswith(START_MARKER + ". Forward-Looking "
                                "Statements")
    assert "Quantitative and Qualitative" not in mda_text
    assert [o["classification"]
            for o in record["start_occurrences"]] == [
                "heading"]
    assert [o["classification"]
            for o in record["end_occurrences"]] == ["heading"]


def test_extract_mda_jpm_synthetic_rejected_by_verification():
    """The JPM shape end to end: the first heading-shaped
    start occurrence is the Item 1 cross-reference sentence
    ('... is provided in the [marker] section of this Form
    10-K ...'), the Item 7 listing entry is a second heading
    strictly inside the attempted span, so the mechanical
    verification rejects the freeze — the span started at a
    cross-reference, not the section heading."""
    text = (
        "Business segments & Corporate For management "
        "reporting purposes, the Firm has three reportable "
        "business segments. A description of the Firm\u2019s "
        "reportable business segments is provided in the "
        + START_MARKER + " section of this Form 10-K "
        "(\u201cManagement\u2019s discussion and analysis\u201d or "
        "\u201cMD&A\u201d) under the heading \u201cBusiness Segment "
        "& Corporate Results,\u201d which begins on page 46, "
        "and in Note 32. Competition JPMorganChase and its "
        "subsidiaries operate in highly competitive "
        "environments. Item 6. Reserved Item 7. "
        + START_MARKER + ". Management\u2019s discussion and "
        "analysis of financial condition and results of "
        "operations, entitled \u201cManagement\u2019s discussion "
        "and analysis,\u201d appears on pages 46-160. Item 7A. "
        + END_MARKER + ". Refer to the Market Risk Management "
        "section of Management\u2019s discussion and analysis "
        "on pages 133-142 for a discussion of quantitative "
        "and qualitative disclosures about market risk. 33 "
        "Parts II and III Item 8. Financial Statements and "
        "Supplementary Data.")
    mda_text, record = fetch_20_1.extract_mda(text, "10-K")
    assert record["status"] == "frozen"
    mda_text, record = fetch_21_1.verify_frozen_span(mda_text,
                                                      record)
    assert mda_text is None
    assert record["status"] == "unknown"
    assert record["mda_chars"] == 0
    assert "second heading occurrence" in record["reason"]
    assert "started at a cross-reference" in record["reason"]


# --- The re-frozen fixtures ------------------------------------

def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_pg_refreeze_fixture_provenance_and_mda():
    """The re-frozen PG fixture is the SAME filing the 21.1
    fixture froze (accession 0000080424-26-000103, filed
    2026-08-04, pg-20260630.htm) — now frozen, 91,880 chars,
    Item 7 heading 112688-112773 to Item 7A entry
    204568-204626."""
    payload = _load(FIXTURES_23_2["PG"])
    assert payload["as_of"] == "2026-12-10"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "PG"
    assert record["as_of"] == "2026-12-10"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-08-04"
    assert filing["accession_number"] == "0000080424-26-000103"
    assert filing["document"] == "pg-20260630.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/80424/"
        "000008042426000103/pg-20260630.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 91880
    assert mda["start_span"] == [112688, 112773]
    assert mda["end_span"] == [204568, 204626]
    assert mda["start_marker_matched"] == (
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures About Market Risk")
    assert len(mda["start_occurrences"]) == 2
    assert [o["classification"]
            for o in mda["start_occurrences"]] == [
                "mention", "heading"]
    assert [o["reason"] for o in mda["start_occurrences"]] == [
        "followed by a page number (table-of-contents entry)",
        "followed by '.' and body prose"]
    assert len(mda["end_occurrences"]) == 2
    assert [o["classification"]
            for o in mda["end_occurrences"]] == [
                "mention", "heading"]
    text = record["mda_text"]
    assert len(text) == 91880
    assert text.startswith(
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations. Forward-Looking "
        "Statements Certain statements in this report")
    assert "Quantitative and Qualitative" not in text
    assert "Other Information" in text
    assert record["guidance"]["status"] == "UNKNOWN"


def test_jpm_refreeze_fixture_unknown_with_corrected_reason():
    """The re-frozen JPM fixture is the SAME filing the 21.1
    fixture froze (accession 0001628280-26-008131, filed
    2026-02-13, jpm-20251231.htm) — still UNKNOWN, but with
    the corrected reason: the fixed rule's freeze attempt
    (243110-397253) is rejected by the mechanical
    verification, because the supposed start heading is an
    Item 1 cross-reference and a second heading occurrence
    (396856) sits strictly inside the span."""
    payload = _load(FIXTURES_23_2["JPM"])
    assert payload["as_of"] == "2026-12-10"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "JPM"
    assert record["as_of"] == "2026-12-10"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-02-13"
    assert filing["accession_number"] == "0001628280-26-008131"
    assert filing["document"] == "jpm-20251231.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/19617/"
        "000162828026008131/jpm-20251231.htm")
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert mda["mda_chars"] == 0
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert "second heading occurrence" in mda["reason"]
    assert "at offset 396856" in mda["reason"]
    assert "243110-397253" in mda["reason"]
    assert "started at a cross-reference" in mda["reason"]
    assert len(mda["start_occurrences"]) == 4
    assert [o["classification"]
            for o in mda["start_occurrences"]] == [
                "mention", "heading", "heading", "mention"]
    assert [o["span_start"]
            for o in mda["start_occurrences"]] == [
                239155, 243110, 396856, 396943]
    assert len(mda["end_occurrences"]) == 3
    assert [o["classification"]
            for o in mda["end_occurrences"]] == [
                "mention", "heading", "mention"]
    assert [o["span_start"]
            for o in mda["end_occurrences"]] == [
                239254, 397253, 397434]


def test_existing_fixtures_unchanged():
    """No existing frozen fixture is changed: the 21.1
    JPM/PG fixtures still carry the OLD classifications
    (every punctuated occurrence a mention), and the six
    previously-surveyed filers keep their frozen spans."""
    old_jpm = _load(FIXTURES_21_1["JPM"])["filers"][0]["mda"]
    assert old_jpm["status"] == "unknown"
    assert [o["classification"]
            for o in old_jpm["end_occurrences"]] == [
                "mention", "mention", "mention"]
    old_pg = _load(FIXTURES_21_1["PG"])["filers"][0]["mda"]
    assert old_pg["status"] == "unknown"
    assert [o["classification"]
            for o in old_pg["start_occurrences"]] == [
                "mention", "mention"]
    spans = {
        ("NVDA", "2026-12-09"): ([204141, 204226],
                                  [238297, 238355]),
        ("AMZN", "2026-12-09"): ([115216, 115301],
                                  [161566, 161624]),
        ("GOOGL", "2026-12-09"): ([168795, 168880],
                                   [186326, 186384]),
        ("META", "2026-12-09"): ([308249, 308334],
                                  [368876, 368934]),
    }
    for (ticker, _as_of), (start, end) in spans.items():
        mda = _load(FIXTURES_21_1[ticker])["filers"][0]["mda"]
        assert mda["status"] == "frozen"
        assert mda["start_span"] == start, ticker
        assert mda["end_span"] == end, ticker
    aapl = _load(ROOT / "examples"
                 / "annual-mda-aapl-2026-12-08.json")["filers"][0]["mda"]
    assert aapl["status"] == "frozen"
    assert aapl["start_span"] == [141413, 141498]
    assert aapl["end_span"] == [159044, 159102]
    sap = _load(ROOT / "examples"
                / "annual-mda-sap-2026-12-08.json")["filers"][0]["mda"]
    assert sap["status"] == "frozen"
    assert sap["start_span"] == [318042, 318086]
    assert sap["end_span"] == [404380, 404422]


def test_refreeze_accession_gate_refuses_different_document(
        monkeypatch):
    """The 23.2 re-freeze verifies the accession before any
    file is written: a submissions index whose most recent
    10-K is a different document is an error, not a
    re-freeze. No network: the submissions fetch is stubbed."""
    submissions = {
        "filings": {"recent": {
            "form": ["10-K"],
            "accessionNumber": ["0000080424-26-999999"],
            "filingDate": ["2026-08-04"],
            "primaryDocument": ["pg-20260630.htm"],
        }}}
    seen = {}

    def fake_fetch_submissions(cik, user_agent=None):
        seen["cik"] = cik
        return submissions

    monkeypatch.setattr(fetch_23_2.edgar, "fetch_submissions",
                        fake_fetch_submissions)
    record, error = fetch_23_2.fetch_filer(
        {"ticker": "PG", "cik": 80424, "form": "10-K",
         "accession_number": "0000080424-26-000103"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert record is None
    assert error is not None
    assert "0000080424-26-999999" in error
    assert "not the 21.1 fixture's 0000080424-26-000103" in error
    assert seen["cik"] == 80424


# --- The survey re-run ------------------------------------------

def _survey(fixture_as_of=None, protocol=None):
    return survey_mod.run_survey(
        ROOT, fixture_as_of=fixture_as_of, protocol=protocol)


def test_survey_rerun_pg_surveyed_jpm_unknown_outcome_negative():
    """The re-run reads the 2026-12-10 JPM/PG fixtures: PG
    is surveyed (91,880 chars, 0 'Forecast' tokens), JPM
    stays UNKNOWN with the corrected verification reason,
    the Toyota control still passes, and the outcome stays
    NEGATIVE — no surveyed MD&A carries a tabular forecast."""
    result = _survey(FIXTURE_AS_OF_23_2,
                     "docs/round-23-protocol.md §23.2")
    assert result["protocol"] == "docs/round-23-protocol.md §23.2"
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert result["surveyed"] == ["AMZN", "GOOGL", "META",
                                  "NVDA", "PG"]
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert sorted(result["unknown"]) == ["JNJ", "JPM", "XOM"]
    assert "second heading occurrence" in result["unknown"]["JPM"]
    assert "at offset 396856" in result["unknown"]["JPM"]
    assert "start marker" in result["unknown"]["JNJ"]
    assert "second heading occurrence" in result["unknown"]["XOM"]
    pg = result["per_filer"]["PG"]
    assert pg["mda_chars"] == 91880
    assert pg["passes"] is False
    assert pg["n_forecast_tokens"] == 0
    assert pg["n_forecast_any_case"] == 0
    assert pg["n_outlook_tokens"] == 1
    assert pg["outlook_header"]["n_tables"] == 0
    assert pg["revision_table"]["present"] is False
    assert pg["n_prose_guidance_figures"] == 0
    assert pg["filing"]["accession_number"] == (
        "0000080424-26-000103")
    # The four previously-surveyed filers are unchanged.
    for ticker in ("NVDA", "AMZN", "GOOGL", "META"):
        assert result["per_filer"][ticker]["passes"] is False
        assert result["per_filer"][ticker][
            "n_forecast_tokens"] == 0
    assert result["fixtures"]["PG"] == (
        "annual-mda-pg-2026-12-10.json")
    assert result["fixtures"]["JPM"] == (
        "annual-mda-jpm-2026-12-10.json")
    assert result["fixtures"]["NVDA"] == (
        "annual-mda-nvda-2026-12-09.json")


def test_survey_default_run_still_21_1():
    """The default run is the 21.1 run: 4 surveyed, JPM and
    PG UNKNOWN with the OLD reasons — the published 21.1
    result never moves."""
    result = _survey()
    assert result["protocol"] == "docs/round-21-protocol.md §21.1"
    assert result["surveyed"] == ["AMZN", "GOOGL", "META", "NVDA"]
    assert result["outcome"] == "negative"
    assert sorted(result["unknown"]) == ["JNJ", "JPM", "PG", "XOM"]
    assert "never as a section heading after the MD&A start" in (
        result["unknown"]["JPM"])
    assert "never as a section heading" in result["unknown"]["PG"]


# --- The extended body read -------------------------------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_23_2():
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_23_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_23_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_23_2,
        protocol="docs/round-23-protocol.md §23.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_23_2)


def test_body_read_extension_35_chunks_pg_scored_jpm_unknown():
    """The extended body read covers 10 exhibits: 7 scored
    (PG joins the 6 from 22.3), 3 UNKNOWN, 35 chunks — not
    the protocol's '40 chunks if both land', because JPM
    stays UNKNOWN. The 22.3 rates over the same 30 chunks
    are unchanged."""
    result = _body_read_23_2()
    assert result["protocol"] == "docs/round-23-protocol.md §23.2"
    assert result["survey_order"] == list(body_mod.BODY_ORDER_23_2)
    assert result["n_exhibits"] == 10
    assert result["complete"] is True
    assert result["outcome"] == "measured"
    assert result["n_scored"] == 7
    assert result["n_unknown"] == 3
    assert result["n_chunks"] == 35
    assert result["expected_chunks"] == 50
    assert result["chunks_shortfall"] == 15
    assert "MSFT, ASML and JPM are UNKNOWN" in result[
        "shortfall_reason"]
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 28
    assert result["n_lexicon_non_none"] == 30
    assert result["figure_read_rate"] == 4 / 35
    assert result["combined_read_rate"] == 28 / 35
    assert result["lexicon_read_rate"] == 30 / 35
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    assert set(per) == set(body_mod.BODY_ORDER_23_2)
    pg = per["PG"]
    assert pg["status"] == "scored"
    assert pg["mda_chars"] == 91880
    assert pg["filed"] == "2026-08-04"
    assert pg["accession_number"] == "0000080424-26-000103"
    assert pg["n_chunks"] == 5
    assert pg["n_figure_non_none"] == 0
    assert pg["n_combined_non_none"] == 4
    assert pg["n_lexicon_non_none"] == 4
    assert [(c["score_lexicon_negation"], c["score_figure"],
             c["combined_score"]) for c in pg["chunks"]] == [
        (1.0, None, 1.0), (-1.0, None, -1.0), (1.0, None, 1.0),
        (1.0, None, 1.0), (None, None, None)]
    for chunk in pg["chunks"]:
        assert chunk["chunk_length"] == 2000
        assert len(chunk["chunk_text"]) == 2000
    jpm = per["JPM"]
    assert jpm["status"] == "unknown"
    assert jpm["n_chunks"] == 0
    assert jpm["chunks"] is None
    assert "frozen span rejected" in jpm["reason"]
    assert "at offset 396856" in jpm["reason"]
    # The six 22.3 exhibits keep their chunk counts.
    for ticker in ("AAPL", "SAP", "NVDA", "AMZN", "GOOGL", "META"):
        assert per[ticker]["n_chunks"] == 5
    assert per["NVDA"]["n_figure_non_none"] == 2
    assert per["META"]["n_figure_non_none"] == 2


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


def test_no_email_address_in_results():
    survey = _survey(FIXTURE_AS_OF_23_2,
                     "docs/round-23-protocol.md §23.2")
    assert "@" not in json.dumps(survey)
    body = _body_read_23_2()
    assert "@" not in json.dumps(body)
    for ticker in ("JPM", "PG"):
        assert "@" not in _load(FIXTURES_23_2[ticker]).__str__()


# --- The eval verdict -------------------------------------------

def test_eval_round_23_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 23.2 verdict in a new
    round_23_2 section (PARTIAL: the re-run and the body
    read are complete and published, but the pre-registered
    win condition — JPM and PG surveyed — is met for PG
    only), keeps the earlier verdicts, and still exits 0 on
    the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_23_2 = summary["round_23_2"]
    assert round_23_2["verdict"] == "partial"
    assert round_23_2["outcome"] == "negative"
    assert round_23_2["control_passes"] is True
    assert round_23_2["surveyed"] == ["AMZN", "GOOGL", "META",
                                      "NVDA", "PG"]
    assert round_23_2["second_filer"] is None
    assert "PG" in round_23_2["per_filer"]
    assert round_23_2["per_filer"]["PG"]["mda_chars"] == 91880
    assert "second heading occurrence" in round_23_2["unknown"]["JPM"]
    body = round_23_2["body"]
    assert body["n_exhibits"] == 10
    assert body["n_scored"] == 7
    assert body["n_unknown"] == 3
    assert body["n_chunks"] == 35
    assert body["expected_chunks"] == 50
    assert body["chunks_shortfall"] == 15
    assert body["n_figure_non_none"] == 4
    assert body["n_combined_non_none"] == 28
    assert body["n_lexicon_non_none"] == 30
    assert body["complete"] is True
    assert body["outcome"] == "measured"
    # Earlier verdicts still report.
    assert summary["round_22_3"]["verdict"] == "win"
    assert summary["round_22_3"]["outcome"] == "measured"
    assert summary["round_22_3"]["n_chunks"] == 30
    assert summary["round_21_2"]["verdict"] == "win"
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_21_1"]["outcome"] == "negative"
    assert summary["round_21_1"]["surveyed"] == [
        "AMZN", "GOOGL", "META", "NVDA"]
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_19_3"]["verdict"] == "win"
