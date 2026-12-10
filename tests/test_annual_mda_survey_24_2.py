"""Tests for the Round 24.2 HTML-structure fix for JPM/MSFT
(protocol §24.2).

The 20.1 flattened-text classifier leaves JPM and MSFT UNKNOWN
for defects the flattening itself causes: MSFT's real Item 7A
heading is split across two ``<span>`` elements, so the
flattened text reads "QUALITAT IVE" and the fixed end marker
never matches the heading; JPM's real MD&A heading is the
short-form bold title "Management's discussion and analysis",
not the Item 7 marker at all. The fix
(``toolkit/html_headings.py`` + ``scripts/fetch_annual_mda_24_2.py``)
reads the HTML STRUCTURE beside the classifier — which is NOT
weakened or re-tuned — and maps the headings to flattened-text
offsets by provenance (HTML position, verified against the
block text).

The cases below are proven on the EXACT text inspected live
2026-12-10 (verbatim excerpts from the re-fetched filings),
never on invented wording. The re-freeze fixtures are the
frozen record: MSFT converts (51,259 chars, Item 7 heading
175712-175797 to Item 7A heading 226971-227030) and is
surveyed; JPM stays UNKNOWN with the corrected reason (its
MD&A heading IS located in the HTML, flat 434084-434120, but
no Item 7A end boundary exists after the true MD&A start).
The survey re-runs read the 2026-12-11 JPM/MSFT fixtures
while the 20.1/21.1 default runs — and their published
results — never move; the body read extends to the two new
exhibits (40 chunks, not the protocol's "40 if both land"
scored count in the 23.2 sense — 8 scored exhibits x 5).
No network anywhere: every test reads the committed fixtures
or synthetic HTML built from the exact inspected text.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from toolkit import guidance as guidance_mod
from toolkit import headlines
from toolkit import html_headings as html_mod
from toolkit import mda_body_read as body_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

START_MARKER = fetch_20_1.MARKERS["10-K"][0]
END_MARKER = fetch_20_1.MARKERS["10-K"][1]

# Frozen fixtures: the 20.1 set (2026-12-08), the 21.1 set
# (2026-12-09), the 23.2 re-freeze (JPM/PG 2026-12-10), and
# the 24.2 re-freeze (JPM/MSFT 2026-12-11).
FIXTURES_20_1 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-08.json"
    for ticker in ("AAPL", "MSFT", "ASML", "SAP")
}
FIXTURES_21_1 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-09.json"
    for ticker in ("NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ",
                   "XOM", "PG")
}
FIXTURES_23_2 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-10.json"
    for ticker in ("JPM", "PG")
}
FIXTURES_24_2 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-11.json"
    for ticker in ("JPM", "MSFT")
}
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

MSFT_HTML = (
    "<html><body>"
    "<table><tr><td><p><a href=\"#item_7a_quantitative_qualitative_disclos\">"
    "<span>Quantitative and Qualitative Disclosures About Market "
    "Risk</span></a></p></td><td><p>48</p></td></tr></table>"
    "<p>Forward-looking statements in this report are subject to "
    "risks discussed in &#8220;Risk Factors,&#8221; "
    "&#8220;Management&#8217;s Discussion and Analysis of "
    "Financial Condition and Results of Operations,&#8221; and "
    "&#8220;Quantitative and Qualitative Disclosures About Market "
    "Risk&#8221; (Part II, Item 7A of this Form 10-K). Readers "
    "are cautioned not to place undue reliance on "
    "forward-looking statements.</p>"
    "<p id=\"item_7_managements_discussion_analysis_f\">"
    "<span>ITEM 7. MANAGEMENT&#8217;S DISCUSSION AND ANALYSIS OF "
    "FINANCIAL CONDITION AND RESULTS OF OPERATIONS</span></p>"
    "<p>The following Management&#8217;s Discussion and Analysis "
    "of Financial Condition and Results of Operations "
    "(&#8220;MD&#38;A&#8221;) is intended to help the reader "
    "understand the results of operations.</p>"
    "<p>Summary of results for the year ended June 30, 2026. "
    "Revenue increased across every segment.</p>"
    "<p id=\"item_7a_quantitative_qualitative_disclos\">"
    "<span>ITEM 7A. QUANTITATIVE AND QUALITAT</span>"
    "<span>IVE DISCLOSURES ABOUT MARKET RISK</span></p>"
    "<p>RISKS We are exposed to economic risk from foreign "
    "exchange rates, interest rates, and equity prices.</p>"
    "</body></html>")

JPM_HTML = (
    "<html><body>"
    "<div><span>Item 7. Management&#8217;s Discussion and Analysis "
    "of Financial Condition and Results of Operations.</span></div>"
    "<div><span>Management&#8217;s discussion and analysis of "
    "financial condition and results of operations, entitled "
    "&#8220;Management&#8217;s discussion and analysis,&#8221; "
    "appears on pages 46&#8211;160.</span></div>"
    "<div>45</div>"
    "<div><div><span>Management&#8217;s discussion and "
    "analysis</span></div></div>"
    "<div>The following is Management&#8217;s discussion and "
    "analysis of the financial condition and results of "
    "operations (&#8220;MD&#38;A&#8221;) of JPMorganChase for the "
    "year ended December 31, 2025.</div>"
    "<div>EXECUTIVE OVERVIEW</div>"
    "<div>This executive overview of the MD&#38;A highlights "
    "selected information.</div>"
    "<div>MARKET RISK MANAGEMENT</div>"
    "<div>Market risk is the risk associated with the effect of "
    "changes in market factors.</div>"
    "</body></html>")


# --- The HTML block parser --------------------------------------

def test_blocks_join_inline_tags_without_separator():
    """A word split across <span> elements is recovered whole:
    MSFT's Item 7A heading reads "QUALITATIVE", where
    html_to_text inserts a space ("QUALITAT IVE")."""
    blocks = html_mod.parse_html_blocks(MSFT_HTML)
    heading = [b for b in blocks
               if b["attrs"].get("id")
               == "item_7a_quantitative_qualitative_disclos"]
    assert len(heading) == 1
    assert heading[0]["tag"] == "p"
    assert heading[0]["text"] == (
        "ITEM 7A. QUANTITATIVE AND QUALITATIVE DISCLOSURES "
        "ABOUT MARKET RISK")
    assert "QUALITAT IVE" not in heading[0]["text"]
    flat = _flatten(MSFT_HTML)
    assert "QUANTITAT IVE" in flat or "QUALITAT IVE" in flat


def test_blocks_carry_ids_and_anchor_flags():
    """Heading <p> elements carry their id; the Table of
    Contents occurrence sits inside an <a> element and the
    section heading does not."""
    blocks = html_mod.parse_html_blocks(MSFT_HTML)
    occs = html_mod.find_marker_occurrences(blocks, END_MARKER)
    assert len(occs) == 3
    by_block = {o["block_index"]: o for o in occs}
    toc = by_block[0]
    assert toc["in_anchor"] is True
    assert toc["matched"] == (
        "Quantitative and Qualitative Disclosures About Market "
        "Risk")
    heading = [o for o in occs
               if blocks[o["block_index"]]["attrs"].get("id")
               == "item_7a_quantitative_qualitative_disclos"]
    assert len(heading) == 1
    assert heading[0]["in_anchor"] is False
    assert heading[0]["matched"] == END_MARKER


def test_blocks_split_on_block_tags_not_inline_tags():
    """Block boundaries are <p>/<div>/<td> tags; <span> and
    <a> never break a block. JPM's title is one <div> block
    whose previous block is the page number "45" and whose
    next block is the intro paragraph."""
    blocks = html_mod.parse_html_blocks(JPM_HTML)
    titles = [i for i, b in enumerate(blocks)
              if b["text"] == fetch_24_2.JPM_TITLE]
    assert len(titles) == 1
    index = titles[0]
    assert blocks[index - 1]["text"] == "45"
    assert blocks[index + 1]["text"].startswith(
        "The following is ")
    assert fetch_24_2.JPM_INTRO_MARK in blocks[index + 1]["text"]


def test_provenance_flattening_byte_identical_to_pipeline():
    """The provenance replay is byte-identical to the standard
    pipeline (html_to_text + redact + normalize) — on the
    synthetic filings and on HTML carrying entities,
    whitespace runs, an email address, and en/em dashes."""
    for html in (MSFT_HTML, JPM_HTML):
        text, _ = html_mod.flatten_with_provenance(html)
        assert text == _flatten(html)
    nasty = (
        "<html><body><p>Contact  a&#46;b@example&#46;com  for "
        "details&#8212;see  the  note.</p>"
        "<div>First   line\n\nsecond\t\tline &#8217;quoted&#8217; "
        "&amp;  done.</div></body></html>")
    text, prov = html_mod.flatten_with_provenance(nasty)
    assert text == _flatten(nasty)
    assert "[email redacted]" in text
    assert "@" not in text
    assert len(prov) == len(text)
    assert all(isinstance(offset, int) for offset in prov)


def test_despaced_span_unique_zero_and_ambiguous():
    """Whitespace-insensitive search: a split word is found
    (the "QUALITAT IVE" span maps to the whole Item 7A
    heading), an absent text reports zero matches, and a
    recurring text reports ambiguous instead of guessing —
    the end marker itself is ambiguous in the flattened
    text (Table of Contents, cross-reference, and the
    split-word heading), which is exactly why the heading
    is located by provenance, not by de-spaced search."""
    flat = _flatten(MSFT_HTML)
    span, error = html_mod.despaced_flat_span(
        "ITEM 7A. QUANTITATIVE AND QUALITAT IVE DISCLOSURES "
        "ABOUT MARKET RISK", flat)
    assert error is None
    assert "QUALITAT IVE" in flat[span[0]:span[1]]
    span, error = html_mod.despaced_flat_span(END_MARKER, flat)
    assert span is None
    assert "ambiguous" in error
    assert "3 matches" in error
    span, error = html_mod.despaced_flat_span(
        "no such heading anywhere", flat)
    assert span is None
    assert "absent" in error
    flat_jpm = _flatten(JPM_HTML)
    span, error = html_mod.despaced_flat_span(
        fetch_24_2.JPM_TITLE, flat_jpm)
    assert span is None
    assert "ambiguous" in error


def test_block_flat_span_refuses_mismatch():
    """A mapped slice that does not match the block text is
    refused, never returned: the provenance range of a
    hand-built block list cannot vouch for text it does not
    contain."""
    flat = _flatten(MSFT_HTML)
    _, prov = html_mod.flatten_with_provenance(MSFT_HTML)
    blocks = [{"text": "ITEM 7A. QUANTITATIVE AND QUALITATIVE "
                       "DISCLOSURES ABOUT MARKET RISK",
               "html_start": 0},
              {"text": "zzz", "html_start": len(MSFT_HTML)}]
    span, error = html_mod.block_flat_span(
        blocks, 0, flat, prov, len(MSFT_HTML))
    assert span is None
    assert "does not match" in error


# --- The HTML classification -------------------------------------

def test_classify_msft_toc_link_is_mention():
    """MSFT's Table of Contents occurrence sits inside an <a>
    element: a mention, whatever follows it."""
    blocks = html_mod.parse_html_blocks(MSFT_HTML)
    occs = html_mod.find_marker_occurrences(blocks, END_MARKER)
    toc = occs[0]
    assert toc["in_anchor"] is True
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[0], toc, blocks[1])
    assert is_heading is False
    assert "inside an <a> element" in reason


def test_classify_msft_heading_ends_block_then_prose():
    """MSFT's Item 7A heading ends its block, outside any
    <a>, and the next block is body prose ("RISKS We are
    exposed ..."): a heading."""
    blocks = html_mod.parse_html_blocks(MSFT_HTML)
    occs = html_mod.find_marker_occurrences(blocks, END_MARKER)
    heading = next(
        o for o in occs
        if blocks[o["block_index"]]["attrs"].get("id")
        == "item_7a_quantitative_qualitative_disclos")
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[heading["block_index"]], heading,
        blocks[heading["block_index"] + 1])
    assert is_heading is True
    assert "title line" in reason
    assert "body prose" in reason


def test_classify_msft_citation_stays_mention():
    """MSFT's cross-reference occurrence is followed by
    '\\u201d (Part II, Item 7A of this Form 10-K)': the
    flattened rule reads it as a mention, and the HTML rule
    agrees."""
    blocks = html_mod.parse_html_blocks(MSFT_HTML)
    occs = html_mod.find_marker_occurrences(blocks, END_MARKER)
    assert len(occs) == 3
    cross = occs[1]
    assert cross["in_anchor"] is False
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[cross["block_index"]], cross, None)
    assert is_heading is False
    assert "parenthesised citation" in reason


def test_classify_pg_punctuated_heading_across_blocks():
    """PG's Item 7 heading block ends "... Operations." and
    the next block is "Forward-Looking Statements ...": the
    flattened text joins blocks with a space, so the
    terminator is looked past across the boundary and the
    occurrence is a heading — the HTML reader agrees with
    PG's frozen span."""
    pg_html = (
        "<html><body>"
        "<div><span>Item 7. Management&#8217;s Discussion and "
        "Analysis of Financial Condition and Results of "
        "Operations.</span></div>"
        "<div><span>Forward-Looking Statements Certain "
        "statements in this report, other than purely "
        "historical information.</span></div>"
        "<div><span>Item 7A. Quantitative and Qualitative "
        "Disclosures About Market Risk.</span></div>"
        "<div><span>The information required by this item is "
        "incorporated by reference to the section entitled "
        "Other Information in the MD&#38;A.</span></div>"
        "</body></html>")
    blocks = html_mod.parse_html_blocks(pg_html)
    start_occs = html_mod.find_marker_occurrences(
        blocks, START_MARKER)
    assert len(start_occs) == 1
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[0], start_occs[0], blocks[1])
    assert is_heading is True
    assert "body prose" in reason
    end_occs = html_mod.find_marker_occurrences(blocks, END_MARKER)
    assert len(end_occs) == 1
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[2], end_occs[0], blocks[3])
    assert is_heading is True
    assert "body prose" in reason


def test_classify_asml_index_entry_stays_mention():
    """ASML's back-index entry ends its block, but the next
    block is the index subsection label "A. Operating
    Results": the back index, not a section heading."""
    asml_html = (
        "<html><body>"
        "<div><span>Operating and Financial Review and "
        "Prospects</span></div>"
        "<div><span>A. Operating Results</span></div>"
        "<div><span>Directors, Senior Management and "
        "Employees</span></div>"
        "<div><span>A. Directors and Senior "
        "Management</span></div>"
        "</body></html>")
    blocks = html_mod.parse_html_blocks(asml_html)
    start_marker, end_marker = fetch_20_1.MARKERS["20-F"]
    occs = html_mod.find_marker_occurrences(blocks, start_marker)
    assert len(occs) == 1
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[0], occs[0], blocks[1])
    assert is_heading is False
    assert "not body prose" in reason
    occs = html_mod.find_marker_occurrences(blocks, end_marker)
    assert len(occs) == 1
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        blocks[2], occs[0], blocks[3])
    assert is_heading is False
    assert "not body prose" in reason


# --- The full HTML freeze / diagnosis, on synthetic filings ------

def test_locate_msft_heading_live_shape():
    """The MSFT shape end to end on synthetic HTML: the
    heading block maps to the flattened span by HTML
    position, the Table of Contents and cross-reference
    occurrences are mentions, and the marker's flat span is
    the split-word span ("QUALITAT IVE")."""
    flat = _flatten(MSFT_HTML)
    heading, diagnosis = fetch_24_2.locate_html_heading(
        MSFT_HTML, flat, END_MARKER)
    assert diagnosis["provenance_matches_pipeline"] is True
    assert diagnosis["n_occurrences"] == 3
    assert len(diagnosis["headings"]) == 1
    assert heading is not None
    assert heading["block_id"] == (
        "item_7a_quantitative_qualitative_disclos")
    assert heading["block_tag"] == "p"
    assert flat[heading["flat_span"][0]:
                heading["flat_span"][1]].replace(" ", "") == (
        END_MARKER.replace(" ", ""))
    assert "QUALITAT IVE" in flat[heading["flat_span"][0]:
                                  heading["flat_span"][1]]
    assert flat[heading["block_flat_span"][0]:
                heading["block_flat_span"][1]].startswith(
        "ITEM 7A. QUANTITATIVE AND QUALITAT IVE")


def test_freeze_msft_synthetic():
    """The MSFT shape end to end: the flattened classifier
    finds the Item 7 start but no end heading (the real
    heading is letter-spaced in the flattened text), the
    HTML reader supplies the end, verify_frozen_span passes,
    and the frozen text holds no 'Quantitative and
    Qualitative'."""
    flat = _flatten(MSFT_HTML)
    mda_text, record = fetch_20_1.extract_mda(flat, "10-K")
    assert record["status"] == "unknown"
    assert record["start_span"] is not None
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    assert record["status"] == "unknown"
    mda_text, record, _ = fetch_24_2.freeze_msft_from_html(
        flat, record, MSFT_HTML)
    assert record["status"] == "frozen"
    assert mda_text is not None
    assert record["mda_chars"] == len(mda_text)
    assert mda_text.startswith(
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert "Quantitative and Qualitative" not in mda_text
    assert record["end_occurrences"][-1]["classification"] == (
        "heading")
    assert record["end_occurrences"][-1]["source"] == (
        "html_structure")
    assert record["html"]["end"]["headings"][0]["block_id"] == (
        "item_7a_quantitative_qualitative_disclos")


def test_diagnose_jpm_synthetic():
    """The JPM shape end to end: the title block is located
    in the HTML (previous block the page number, next block
    the intro paragraph), no end heading exists after it, so
    no span is attempted and the filer stays UNKNOWN with
    the corrected reason."""
    flat = _flatten(JPM_HTML)
    mda_text, record = fetch_20_1.extract_mda(flat, "10-K")
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    mda_text, record, _ = fetch_24_2.diagnose_jpm_html(
        flat, record, JPM_HTML)
    assert mda_text is None
    assert record["status"] == "unknown"
    assert record["mda_chars"] == 0
    assert "short-form bold title block" in record["reason"]
    assert "no end boundary" in record["reason"]
    assert "no Item 8 substitution" in record["reason"]
    title = record["html"]["start"]["title"]
    assert title is not None
    assert flat[title["flat_span"][0]:
                title["flat_span"][1]] == fetch_24_2.JPM_TITLE
    assert flat[title["flat_span"][0] - 3:
                title["flat_span"][0]] == "45 "
    assert record["html"]["end_headings_after_true_start"] == []


def test_locate_heading_refuses_pipeline_mismatch(monkeypatch):
    """A provenance flattening that disagrees with the
    standard pipeline trusts no mapping: the heading is not
    located and the diagnosis records the refusal."""
    flat = _flatten(MSFT_HTML)
    monkeypatch.setattr(
        html_mod, "flatten_with_provenance",
        lambda html: (flat + "X", [0] * (len(flat) + 1)))
    heading, diagnosis = fetch_24_2.locate_html_heading(
        MSFT_HTML, flat, END_MARKER)
    assert heading is None
    assert diagnosis["provenance_matches_pipeline"] is False
    assert "disagrees" in diagnosis["error"]


# --- The re-frozen fixtures ------------------------------------

def test_msft_refreeze_fixture_provenance_and_mda():
    """The re-frozen MSFT fixture is the SAME filing the 20.1
    fixture froze (accession 0001193125-26-323660, filed
    2026-07-29, msft-20260630.htm) — now frozen, 51,259 chars,
    Item 7 heading 175712-175797 to Item 7A heading
    226971-227030 (block 226962-227030)."""
    payload = _load(FIXTURES_24_2["MSFT"])
    assert payload["as_of"] == "2026-12-11"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "MSFT"
    assert record["as_of"] == "2026-12-11"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-07-29"
    assert filing["accession_number"] == "0001193125-26-323660"
    assert filing["document"] == "msft-20260630.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000119312526323660/msft-20260630.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 51259
    assert mda["start_span"] == [175712, 175797]
    assert mda["end_span"] == [226971, 227030]
    assert mda["start_marker_matched"] == (
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert mda["end_marker_matched"] == (
        "QUANTITATIVE AND QUALITAT IVE DISCLOSURES ABOUT "
        "MARKET RISK")
    assert len(mda["start_occurrences"]) == 6
    assert [o["classification"]
            for o in mda["start_occurrences"]] == [
                "mention", "mention", "mention", "heading",
                "mention", "mention"]
    assert [o["span_start"]
            for o in mda["start_occurrences"]] == [
                38681, 40328, 41047, 175712, 175812, 176491]
    assert len(mda["end_occurrences"]) == 3
    assert [o["classification"]
            for o in mda["end_occurrences"]] == [
                "mention", "mention", "heading"]
    assert [o["span_start"]
            for o in mda["end_occurrences"]] == [
                38779, 41140, 226971]
    assert mda["end_occurrences"][2]["source"] == "html_structure"
    assert mda["end_occurrences"][2]["html_block"]["id"] == (
        "item_7a_quantitative_qualitative_disclos")
    assert mda["end_occurrences"][2]["html_block"][
        "html_offset"] == 1661456
    assert mda["html"]["end"]["headings"][0]["flat_span"] == [
        226971, 227030]
    assert mda["html"]["end"]["headings"][0][
        "block_flat_span"] == [226962, 227030]
    assert mda["html"]["end"][
        "provenance_matches_pipeline"] is True
    text = record["mda_text"]
    assert len(text) == 51259
    assert text.startswith(
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert text.endswith("ITEM 7A. ")
    assert "Quantitative and Qualitative" not in text
    assert record["guidance"]["status"] == "UNKNOWN"


def test_jpm_refreeze_fixture_unknown_with_corrected_reason():
    """The re-frozen JPM fixture is the SAME filing the 21.1
    fixture froze (accession 0001628280-26-008131, filed
    2026-02-13, jpm-20251231.htm) — still UNKNOWN, but with
    the corrected reason: the MD&A heading IS located in the
    HTML structure (short-form bold title block, flat
    434084-434120) and no Item 7A end boundary exists after
    the true MD&A start."""
    payload = _load(FIXTURES_24_2["JPM"])
    assert payload["as_of"] == "2026-12-11"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "JPM"
    assert record["as_of"] == "2026-12-11"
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
    assert "short-form bold title block" in mda["reason"]
    assert "flat 434084-434120" in mda["reason"]
    assert "no end boundary" in mda["reason"]
    assert "no Item 8 substitution" in mda["reason"]
    title = mda["html"]["start"]["title"]
    assert title is not None
    assert title["flat_span"] == [434084, 434120]
    assert title["html_offset"] == 2059314
    assert title["block_index"] == 1911
    assert mda["html"]["end_headings_after_true_start"] == []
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
    """No existing frozen fixture is changed: the 23.2 JPM/PG
    fixtures still carry their records, and the seven
    previously-surveyed filers keep their frozen spans."""
    old_jpm = _load(FIXTURES_23_2["JPM"])["filers"][0]["mda"]
    assert old_jpm["status"] == "unknown"
    assert "second heading occurrence" in old_jpm["reason"]
    assert "at offset 396856" in old_jpm["reason"]
    old_pg = _load(FIXTURES_23_2["PG"])["filers"][0]["mda"]
    assert old_pg["status"] == "frozen"
    assert old_pg["mda_chars"] == 91880
    assert old_pg["start_span"] == [112688, 112773]
    assert old_pg["end_span"] == [204568, 204626]
    old_msft = _load(FIXTURES_20_1["MSFT"])["filers"][0]["mda"]
    assert old_msft["status"] == "unknown"
    assert old_msft["start_span"] == [175712, 175797]
    assert old_msft["end_span"] is None
    assert "never as a section heading after the MD&A start" in (
        old_msft["reason"])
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
    aapl = _load(FIXTURES_20_1["AAPL"])["filers"][0]["mda"]
    assert aapl["status"] == "frozen"
    assert aapl["start_span"] == [141413, 141498]
    assert aapl["end_span"] == [159044, 159102]
    sap = _load(FIXTURES_20_1["SAP"])["filers"][0]["mda"]
    assert sap["status"] == "frozen"
    assert sap["start_span"] == [318042, 318086]
    assert sap["end_span"] == [404380, 404422]


def test_refreeze_accession_gate_refuses_different_document(
        monkeypatch):
    """The 24.2 re-freeze verifies the accession before any
    file is written: a submissions index whose most recent
    10-K is a different document is an error, not a
    re-freeze. No network: the submissions fetch is stubbed."""
    submissions = {
        "filings": {"recent": {
            "form": ["10-K"],
            "accessionNumber": ["0001193125-26-999999"],
            "filingDate": ["2026-07-29"],
            "primaryDocument": ["msft-20260630.htm"],
        }}}
    seen = {}

    def fake_fetch_submissions(cik, user_agent=None):
        seen["cik"] = cik
        return submissions

    monkeypatch.setattr(fetch_24_2.edgar, "fetch_submissions",
                        fake_fetch_submissions)
    record, error = fetch_24_2.fetch_filer(
        {"ticker": "MSFT", "cik": 789019, "form": "10-K",
         "accession_number": "0001193125-26-323660"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert record is None
    assert error is not None
    assert "0001193125-26-999999" in error
    assert "not the frozen fixture's 0001193125-26-323660" in error
    assert seen["cik"] == 789019


# --- The survey re-runs ------------------------------------------

def _survey_20_1(fixture_as_of=None, protocol=None):
    return survey_20_1.run_survey(
        ROOT, fixture_as_of=fixture_as_of, protocol=protocol)


def _survey_21_1(fixture_as_of=None, protocol=None):
    return survey_21_1.run_survey(
        ROOT, fixture_as_of=fixture_as_of, protocol=protocol)


def test_survey_rerun_20_1_msft_surveyed_outcome_negative():
    """The 20.1 re-run reads the 2026-12-11 MSFT fixture:
    MSFT is surveyed (51,259 chars, 0 'Forecast' tokens),
    ASML stays UNKNOWN, the Toyota control still passes, and
    the outcome stays NEGATIVE — no surveyed MD&A carries a
    tabular forecast."""
    result = _survey_20_1(FIXTURE_AS_OF_24_2_20_1,
                          "docs/round-24-protocol.md §24.2")
    assert result["protocol"] == "docs/round-24-protocol.md §24.2"
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert result["surveyed"] == ["AAPL", "MSFT", "SAP"]
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert sorted(result["unknown"]) == ["ASML"]
    assert "never as a section heading" in result["unknown"]["ASML"]
    msft = result["per_filer"]["MSFT"]
    assert msft["mda_chars"] == 51259
    assert msft["passes"] is False
    assert msft["n_forecast_tokens"] == 0
    assert msft["n_forecast_any_case"] == 1
    assert msft["n_outlook_tokens"] == 1
    assert msft["outlook_header"]["n_tables"] == 0
    assert msft["n_prose_guidance_figures"] == 0
    assert msft["filing"]["accession_number"] == (
        "0001193125-26-323660")
    # The two previously-surveyed filers are unchanged.
    assert result["per_filer"]["AAPL"]["mda_chars"] == 17631
    assert result["per_filer"]["AAPL"]["n_forecast_tokens"] == 0
    assert result["per_filer"]["SAP"]["mda_chars"] == 86338
    assert result["per_filer"]["SAP"]["n_forecast_tokens"] == 1
    assert result["fixtures"]["MSFT"] == (
        "annual-mda-msft-2026-12-11.json")
    assert result["fixtures"]["AAPL"] == (
        "annual-mda-aapl-2026-12-08.json")


def test_survey_default_run_still_20_1():
    """The default run is the 20.1 run: 2 surveyed, MSFT and
    ASML UNKNOWN with the OLD reasons — the published 20.1
    result never moves."""
    result = _survey_20_1()
    assert result["protocol"] == "docs/round-20-protocol.md §20.1"
    assert result["surveyed"] == ["AAPL", "SAP"]
    assert result["outcome"] == "negative"
    assert sorted(result["unknown"]) == ["ASML", "MSFT"]
    assert "never as a section heading after the MD&A start" in (
        result["unknown"]["MSFT"])


def test_survey_rerun_21_1_jpm_unknown_pg_surveyed():
    """The 21.1 re-run reads the 2026-12-11 JPM fixture and
    the 2026-12-10 PG fixture: PG is still surveyed (91,880
    chars, 0 'Forecast' tokens), JPM stays UNKNOWN with the
    corrected HTML reason, the Toyota control still passes,
    and the outcome stays NEGATIVE."""
    result = _survey_21_1(FIXTURE_AS_OF_24_2_21_1,
                          "docs/round-24-protocol.md §24.2")
    assert result["protocol"] == "docs/round-24-protocol.md §24.2"
    assert result["control_passes"] is True
    assert result["surveyed"] == ["AMZN", "GOOGL", "META",
                                  "NVDA", "PG"]
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert sorted(result["unknown"]) == ["JNJ", "JPM", "XOM"]
    assert "short-form bold title block" in result["unknown"]["JPM"]
    assert "no end boundary" in result["unknown"]["JPM"]
    assert "start marker" in result["unknown"]["JNJ"]
    assert "second heading occurrence" in result["unknown"]["XOM"]
    pg = result["per_filer"]["PG"]
    assert pg["mda_chars"] == 91880
    assert pg["passes"] is False
    assert pg["n_forecast_tokens"] == 0
    for ticker in ("NVDA", "AMZN", "GOOGL", "META"):
        assert result["per_filer"][ticker]["passes"] is False
        assert result["per_filer"][ticker][
            "n_forecast_tokens"] == 0
    assert result["fixtures"]["JPM"] == (
        "annual-mda-jpm-2026-12-11.json")
    assert result["fixtures"]["PG"] == (
        "annual-mda-pg-2026-12-10.json")


# --- The extended body read -------------------------------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_24_2():
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)


def test_body_read_extension_40_chunks_msft_scored_jpm_unknown():
    """The extended body read covers 10 exhibits: 8 scored
    (MSFT joins the 7 from 23.2), 2 UNKNOWN, 40 chunks — not
    the protocol's "40 chunks if both land" in the 23.2
    sense, because JPM stays UNKNOWN. The 22.3 rates over
    the same 30 chunks and the 23.2 rates over the same 35
    chunks are unchanged."""
    result = _body_read_24_2()
    assert result["protocol"] == "docs/round-24-protocol.md §24.2"
    assert result["survey_order"] == list(body_mod.BODY_ORDER_24_2)
    assert result["n_exhibits"] == 10
    assert result["complete"] is True
    assert result["outcome"] == "measured"
    assert result["n_scored"] == 8
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 40
    assert result["expected_chunks"] == 50
    assert result["chunks_shortfall"] == 10
    assert "ASML and JPM are UNKNOWN" in result[
        "shortfall_reason"]
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 32
    assert result["n_lexicon_non_none"] == 34
    assert result["figure_read_rate"] == 4 / 40
    assert result["combined_read_rate"] == 32 / 40
    assert result["lexicon_read_rate"] == 34 / 40
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    assert set(per) == set(body_mod.BODY_ORDER_24_2)
    msft = per["MSFT"]
    assert msft["status"] == "scored"
    assert msft["mda_chars"] == 51259
    assert msft["filed"] == "2026-07-29"
    assert msft["accession_number"] == "0001193125-26-323660"
    assert msft["n_chunks"] == 5
    assert msft["n_figure_non_none"] == 0
    assert msft["n_combined_non_none"] == 4
    assert msft["n_lexicon_non_none"] == 4
    assert [(c["score_lexicon_negation"], c["score_figure"],
             c["combined_score"]) for c in msft["chunks"]] == [
        (0.0, None, 0.0), (-1.0, None, -1.0),
        (None, None, None), (1.0, None, 1.0), (1.0, None, 1.0)]
    for chunk in msft["chunks"]:
        assert chunk["chunk_length"] == 2000
        assert len(chunk["chunk_text"]) == 2000
    jpm = per["JPM"]
    assert jpm["status"] == "unknown"
    assert jpm["n_chunks"] == 0
    assert jpm["chunks"] is None
    assert "short-form bold title block" in jpm["reason"]
    assert "no end boundary" in jpm["reason"]
    # The seven 23.2 exhibits keep their chunk counts.
    for ticker in ("AAPL", "SAP", "NVDA", "AMZN", "GOOGL",
                   "META", "PG"):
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


def test_body_read_23_2_scope_still_35_chunks():
    """The 23.2 scope is unchanged by this extension: 10
    exhibits, 7 scored, 35 chunks, figure 4/35."""
    result = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_23_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_23_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_23_2,
        protocol="docs/round-23-protocol.md §23.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_23_2)
    assert result["n_exhibits"] == 10
    assert result["n_scored"] == 7
    assert result["n_unknown"] == 3
    assert result["n_chunks"] == 35
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 28
    assert result["n_lexicon_non_none"] == 30


def test_no_email_address_in_results():
    survey20 = _survey_20_1(FIXTURE_AS_OF_24_2_20_1,
                             "docs/round-24-protocol.md §24.2")
    assert "@" not in json.dumps(survey20)
    survey21 = _survey_21_1(FIXTURE_AS_OF_24_2_21_1,
                             "docs/round-24-protocol.md §24.2")
    assert "@" not in json.dumps(survey21)
    body = _body_read_24_2()
    assert "@" not in json.dumps(body)
    for ticker in ("JPM", "MSFT"):
        assert "@" not in _load(FIXTURES_24_2[ticker]).__str__()


# --- The eval verdict -------------------------------------------

def test_eval_round_24_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 24.2 verdict in a new
    round_24_2 section (PARTIAL: the re-runs and the body
    read are complete and published, but the pre-registered
    win condition — JPM and MSFT surveyed — is met for MSFT
    only), keeps the earlier verdicts, and still exits 0 on
    the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_24_2 = summary["round_24_2"]
    assert round_24_2["verdict"] == "partial"
    assert round_24_2["outcome"] == "negative"
    assert round_24_2["control_passes"] is True
    assert round_24_2["surveyed"] == ["AAPL", "MSFT", "SAP"]
    assert round_24_2["second_filer"] is None
    assert "MSFT" in round_24_2["per_filer"]
    assert round_24_2["per_filer"]["MSFT"]["mda_chars"] == 51259
    assert "ASML" in round_24_2["unknown"]
    survey_21_1 = round_24_2["survey_21_1"]
    assert survey_21_1["surveyed"] == ["AMZN", "GOOGL", "META",
                                       "NVDA", "PG"]
    assert survey_21_1["outcome"] == "negative"
    assert "short-form bold title block" in (
        survey_21_1["unknown"]["JPM"])
    body = round_24_2["body"]
    assert body["n_exhibits"] == 10
    assert body["n_scored"] == 8
    assert body["n_unknown"] == 2
    assert body["n_chunks"] == 40
    assert body["expected_chunks"] == 50
    assert body["chunks_shortfall"] == 10
    assert body["n_figure_non_none"] == 4
    assert body["n_combined_non_none"] == 32
    assert body["n_lexicon_non_none"] == 34
    assert body["complete"] is True
    assert body["outcome"] == "measured"
    # Earlier verdicts still report.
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
    assert summary["round_21_1"]["surveyed"] == [
        "AMZN", "GOOGL", "META", "NVDA"]
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_19_3"]["verdict"] == "win"
