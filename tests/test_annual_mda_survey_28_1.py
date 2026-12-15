"""Tests for the Round 28.1 heading-plus-subsection-label
freeze rule (protocol §28.1).

Guidance remains Toyota-only across 15 filers in scope
including Toyota: 9 annual MD&As surveyed, 5 UNKNOWN
(ASML, JNJ, JPM, XOM, HMC), and the Toyota control. ASML
and HMC are UNKNOWN for the same recorded mechanical
reason: the Item 6 end heading (ASML: both Item 5 and
Item 6 markers) is followed by an index subsection label
(``A.``), read as a mention by both the flattened
classifier and the HTML-structure reader. The
pre-registered rule (R1–R6, thresholds fixed in the
protocol before any Round 28 inspection) may return
heading for such an occurrence only when R1–R5 all hold
and R6 does not mismatch. The synthetic corpus below is
the protocol's step 1: it proves the checks separate the
genuine shape (heading + ``A.`` label + narrative) from
the index shapes before any live filing is re-judged.
The recorded ASML (0001628280-26-011378) and HMC
(0001193125-26-274991) filings are then re-fetched and
re-judged with the full freeze procedure (flattened
first, HTML second, new path third); only their outcomes
may change.

No network anywhere: every test reads synthetic HTML,
stubbed fetch functions, or the committed fixtures.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from scripts import fetch_annual_mda_28_1 as fetch_28_1
from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from scripts import survey_forecast_tables_26_2 as survey_26_2
from scripts import survey_forecast_tables_27_2 as survey_27_2
from scripts import survey_forecast_tables_28_1 as survey_28_1
from toolkit import guidance as guidance_mod
from toolkit import headlines
from toolkit import html_headings as html_mod
from toolkit import mda_body_read as body_mod
from toolkit import mda_figure_nonread_diagnostic as figure_diag_mod

ROOT = Path(__file__).resolve().parent.parent

START_MARKER = fetch_20_1.MARKERS["20-F"][0]
END_MARKER = fetch_20_1.MARKERS["20-F"][1]

# The secrets gate's email pattern (toolkit.guidance._EMAIL_RE).
EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _flatten(html):
    return guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))


def _narrative(seed):
    """A narrative-prose block: >=50 words, >=2 sentence
    terminators, does not begin with a digit (R3/R5 shape)."""
    return (
        f"<p>The company reported revenue growth across all "
        f"segments during fiscal year {seed} as demand "
        f"remained resilient in every major market. "
        f"Operating income increased because gross margins "
        f"expanded while operating expenses grew more slowly "
        f"than revenue across the group. Management expects "
        f"continued investment in production capacity, "
        f"research and development, and working capital over "
        f"the coming periods, and it reviews these plans "
        f"against market conditions each quarter.</p>")


def _narrative_blocks(n):
    return "".join(_narrative(2000 + i) for i in range(n))


# The genuine shape: Item 5 and Item 6 headings, each
# followed by an "A." subsection label and then narrative
# prose; the table of contents links point at the heading
# blocks' ids (R6 consistent); the span carries 25
# narrative blocks and well over 5000 flattened chars.
GENUINE_HTML = (
    "<html><body>"
    "<p><a href=\"#toc5\">Item 5. Operating and Financial "
    "Review and Prospects 12</a></p>"
    "<p><a href=\"#toc6\">Item 6. Directors, Senior "
    "Management and Employees 40</a></p>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    "<p>A. Operating Results</p>"
    + _narrative_blocks(25)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management</p>"
    + _narrative(3000)
    + "</body></html>")

# The back-index shape (the ASML shape): the markers occur
# in a cross-reference listing — label follows label, no
# narrative prose follows either label, and the listing
# sits ~1000 flattened chars end to end.
INDEX_HTML = (
    "<html><body>"
    + _narrative_blocks(3)
    + "<p id=\"idx5\">Item 5. Operating and Financial "
    "Review and Prospects</p>"
    "<p>A. Operating Results</p>"
    "<p>B. Liquidity and Capital Resources</p>"
    "<p id=\"idx6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management</p>"
    "<p>See the index of cross references for the page "
    "numbers of each item in this annual report.</p>"
    "</body></html>")

# Genuine headings and labels with narrative, but the span
# is short: 3 narrative blocks, far under 5000 chars and
# 20 narrative blocks (R5 must reject).
SHORT_SPAN_HTML = (
    "<html><body>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    "<p>A. Operating Results</p>"
    + _narrative_blocks(3)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management</p>"
    + _narrative(3000)
    + "</body></html>")

# Genuine span, but a SECOND start heading sits strictly
# inside it (the JPM lesson — R4 must reject).
SECOND_HEADING_HTML = (
    "<html><body>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    "<p>A. Operating Results</p>"
    + _narrative_blocks(12)
    + "<p>OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    + _narrative_blocks(13)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management</p>"
    + _narrative(3000)
    + "</body></html>")

# A "B."-first label after the end heading: an index
# fragment, not a section's first subsection (R2 must
# reject).
B_FIRST_HTML = (
    "<html><body>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    + _narrative_blocks(25)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>B. Compensation</p>"
    + _narrative(3000)
    + "</body></html>")

# The end candidate sits INSIDE an <a> element (a table of
# contents link, not a heading — R1 / the existing
# in-anchor rule must reject).
IN_ANCHOR_HTML = (
    "<html><body>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    + _narrative_blocks(25)
    + "<p><a href=\"#toc6\">Item 6. Directors, Senior "
    "Management and Employees</a></p>"
    "<p>A. Directors and Senior Management</p>"
    + _narrative(3000)
    + "</body></html>")

# The table of contents link for the end marker points at
# a DIFFERENT id than the candidate block's (R6 must
# reject).
ANCHOR_MISMATCH_HTML = (
    "<html><body>"
    "<p><a href=\"#elsewhere6\">Item 6. Directors, Senior "
    "Management and Employees 40</a></p>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    + _narrative_blocks(25)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management</p>"
    + _narrative(3000)
    + "</body></html>")

# The label block is over 160 characters (R2 must reject).
LONG_LABEL_HTML = (
    "<html><body>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    + _narrative_blocks(25)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management of the Company "
    "and Its Consolidated Subsidiaries Including the "
    "Members of the Supervisory Board and the Board of "
    "Management and Other Senior Officers of the Group</p>"
    + _narrative(3000)
    + "</body></html>")

# The label block carries a sentence after the label's own
# period (R2 must reject: a paragraph, not a label).
SENTENCE_LABEL_HTML = (
    "<html><body>"
    "<p id=\"toc5\">Item 5. Operating and Financial Review "
    "and Prospects</p>"
    + _narrative_blocks(25)
    + "<p id=\"toc6\">Item 6. Directors, Senior Management "
    "and Employees</p>"
    "<p>A. Directors and Senior Management. The directors "
    "are listed below.</p>"
    + _narrative(3000)
    + "</body></html>")


def _occurrences(html, marker):
    blocks = html_mod.parse_html_blocks(html)
    return blocks, html_mod.find_marker_occurrences(blocks, marker)


def _candidate_record(html, marker, block_id):
    """The measured R1-R3/R6 record for the marker
    occurrence in the block with ``block_id``."""
    blocks, occurrences = _occurrences(html, marker)
    other_marker = (END_MARKER if marker == START_MARKER
                    else START_MARKER)
    other = html_mod.find_marker_occurrences(blocks, other_marker)
    for occurrence in occurrences:
        block = blocks[occurrence["block_index"]]
        if block["attrs"].get("id") == block_id:
            return fetch_28_1.evaluate_label_candidate(
                blocks, occurrence, occurrences, other)
    raise AssertionError(f"no {marker!r} occurrence in {block_id}")


def _freeze_28_1(html):
    """The full freeze procedure on synthetic HTML:
    flattened first, HTML second (27.2), new path third."""
    from scripts import fetch_annual_mda_27_2 as fetch_27_2
    text = _flatten(html)
    mda_text, record = fetch_20_1.extract_mda(text, "20-F")
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    if record["status"] != "frozen":
        mda_text, record, _ = fetch_27_2.freeze_from_html(
            text, record, html, form="20-F")
    if record["status"] != "frozen":
        mda_text, record, _ = fetch_28_1.freeze_from_html_28_1(
            text, record, html, form="20-F")
    return text, mda_text, record


# --- html_headings: the additive anchor-href extension -----

def test_occurrences_carry_anchor_href():
    """The 28.1 additive extension: an in-anchor occurrence
    records the single href it sat inside; a heading
    occurrence records None; existing fields are
    unchanged."""
    blocks, occurrences = _occurrences(GENUINE_HTML, END_MARKER)
    by_id = {}
    for occurrence in occurrences:
        block = blocks[occurrence["block_index"]]
        by_id[block["attrs"].get("id")] = occurrence
    toc = [o for o in occurrences if o["in_anchor"]]
    assert len(toc) == 1
    assert toc[0]["anchor_href"] == "#toc6"
    assert toc[0]["matched"].startswith("Directors")
    heading = by_id["toc6"]
    assert heading["in_anchor"] is False
    assert heading["anchor_href"] is None
    # Blocks carry per-character hrefs, parallel to flags.
    toc_block = blocks[toc[0]["block_index"]]
    assert len(toc_block["anchor_hrefs"]) == len(
        toc_block["text"])
    assert set(toc_block["anchor_hrefs"]) == {"#toc6", None} or \
        set(toc_block["anchor_hrefs"]) == {"#toc6"}


# --- The successor classifier: precedence -------------------

def test_existing_heading_keeps_its_classification():
    """A marker the existing classification already reads
    as a heading (ends its block, body prose follows)
    stays a heading under the successor, with no label-rule
    record — the new path never re-judges it."""
    html = ("<html><body><p>ITEM 6. DIRECTORS, SENIOR "
            "MANAGEMENT AND EMPLOYEES</p>"
            + _narrative(3000) + "</body></html>")
    blocks, occurrences = _occurrences(html, END_MARKER)
    is_heading, reason, record = (
        fetch_28_1.classify_html_occurrence_28_1(
            blocks, occurrences[0], occurrences))
    assert is_heading is True
    assert record is None
    old_heading, old_reason = fetch_24_2.classify_html_occurrence(
        blocks[occurrences[0]["block_index"]], occurrences[0],
        blocks[occurrences[0]["block_index"] + 1])
    assert (is_heading, reason) == (old_heading, old_reason)


def test_non_label_mention_keeps_its_classification():
    """A mention for any other reason (here: a table of
    contents page number) stays a mention under the
    successor, with no label-rule record."""
    html = ("<html><body><p>Item 6. Directors, Senior "
            "Management and Employees 40</p>"
            + _narrative(3000) + "</body></html>")
    blocks, occurrences = _occurrences(html, END_MARKER)
    is_heading, reason, record = (
        fetch_28_1.classify_html_occurrence_28_1(
            blocks, occurrences[0], occurrences))
    assert is_heading is False
    assert record is None
    assert "page number" in reason


def test_flattened_classifier_is_unchanged():
    """The flattened classifier still reads a label-followed
    occurrence as a mention — the new path is HTML-only."""
    is_heading, reason = fetch_20_1._classify_after(
        " A. Operating Results", 0)
    assert is_heading is False
    assert "index subsection label" in reason


# --- R1-R3/R6 on the synthetic shapes -----------------------

def test_genuine_shape_accepted_by_r1_r2_r3_r6():
    """Genuine heading + 'A.' label + narrative: both the
    start and end candidates pass R1-R3 and R6 with the
    measured values recorded."""
    start = _candidate_record(GENUINE_HTML, START_MARKER, "toc5")
    assert start["accepted"] is True
    assert start["rejected_by"] == []
    assert start["r1"]["passed"] is True
    assert start["r1"]["in_anchor"] is False
    assert start["r1"]["marker_ends_block"] is True
    assert start["r2"]["next_block_text"] == "A. Operating Results"
    assert start["r2"]["next_block_chars"] == len(
        "A. Operating Results")
    assert start["r2"]["periods_after_label"] == 0
    assert start["r3"]["after_block_words"] >= 50
    assert start["r3"]["sentence_terminators"] >= 2
    assert start["r3"]["begins_with_digit"] is False
    assert start["r6"]["vacuous"] is False
    assert start["r6"]["anchor_fragments"] == ["toc5"]
    assert start["r6"]["candidate_block_id"] == "toc5"
    end = _candidate_record(GENUINE_HTML, END_MARKER, "toc6")
    assert end["accepted"] is True
    assert end["r6"]["anchor_fragments"] == ["toc6"]


def test_back_index_shape_rejected():
    """The back-index listing: the block after the label is
    another label (start) or a short cross-reference note
    (end) — R3 rejects both candidates, with the measured
    values recorded."""
    start = _candidate_record(INDEX_HTML, START_MARKER, "idx5")
    assert start["accepted"] is False
    assert start["rejected_by"] == ["r3"]
    assert start["r3"]["is_label"] is True
    assert start["r3"]["after_block_words"] < 50
    end = _candidate_record(INDEX_HTML, END_MARKER, "idx6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3"]
    assert end["r3"]["after_block_words"] < 50
    assert end["r3"]["sentence_terminators"] < 2


def test_b_first_label_rejected_by_r2():
    """A 'B.'-first label is an index fragment: R2 rejects
    (matches_any_label but not matches_a_label)."""
    end = _candidate_record(B_FIRST_HTML, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r2"]
    assert end["r2"]["matches_a_label"] is False
    assert end["r2"]["matches_any_label"] is True
    assert end["r2"]["next_block_text"] == "B. Compensation"


def test_in_anchor_candidate_rejected():
    """An in-anchor candidate is a table of contents link,
    never a heading: the existing classification rejects
    it before the label rule, and R1 measured directly
    also rejects it (in_anchor True)."""
    blocks, occurrences = _occurrences(IN_ANCHOR_HTML, END_MARKER)
    assert len(occurrences) == 1
    occurrence = occurrences[0]
    assert occurrence["in_anchor"] is True
    is_heading, reason, record = (
        fetch_28_1.classify_html_occurrence_28_1(
            blocks, occurrence, occurrences))
    assert is_heading is False
    assert record is None
    assert "inside an <a> element" in reason
    measured = fetch_28_1.evaluate_label_candidate(
        blocks, occurrence, occurrences)
    assert measured["r1"]["passed"] is False
    assert measured["r1"]["in_anchor"] is True
    assert "r1" in measured["rejected_by"]


def test_anchor_target_mismatch_rejected_by_r6():
    """The table of contents link points at a different id
    than the candidate block's: R6 rejects, with both
    values recorded."""
    end = _candidate_record(
        ANCHOR_MISMATCH_HTML, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r6"]
    assert end["r6"]["vacuous"] is False
    assert end["r6"]["anchor_fragments"] == ["elsewhere6"]
    assert end["r6"]["candidate_block_id"] == "toc6"


def test_long_label_block_rejected_by_r2():
    """A label block over 160 characters is not a label:
    R2 rejects on length alone (no sentence period)."""
    end = _candidate_record(LONG_LABEL_HTML, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r2"]
    assert end["r2"]["next_block_chars"] > 160
    assert end["r2"]["periods_after_label"] == 0
    assert end["r2"]["matches_a_label"] is True


def test_sentence_carrying_label_rejected_by_r2():
    """A label block carrying a sentence after the label's
    own period is a paragraph: R2 rejects."""
    end = _candidate_record(
        SENTENCE_LABEL_HTML, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r2"]
    assert end["r2"]["periods_after_label"] >= 1
    assert end["r2"]["next_block_chars"] <= 160


def test_r1_rejects_label_inside_the_heading_block():
    """R1's teeth: when the label sits in the SAME block as
    the marker (the marker does not end its block), the
    existing classification still reads a label mention,
    and R1 rejects it — the marker is not a title line."""
    html = ("<html><body><p>Item 6. Directors, Senior "
            "Management and Employees A. Directors</p>"
            + _narrative(3000) + "</body></html>")
    blocks, occurrences = _occurrences(html, END_MARKER)
    is_heading, reason, record = (
        fetch_28_1.classify_html_occurrence_28_1(
            blocks, occurrences[0], occurrences))
    assert is_heading is False
    assert record is not None
    assert record["r1"]["passed"] is False
    assert record["r1"]["marker_ends_block"] is False
    assert "R1" in reason


def test_r6_vacuous_when_no_anchor_occurrence():
    """With no in-anchor occurrence of the marker anywhere,
    R6 is vacuous and the fact is recorded; the candidate
    is judged by R1-R3 alone."""
    start = _candidate_record(SHORT_SPAN_HTML, START_MARKER, "toc5")
    assert start["r6"]["vacuous"] is True
    assert start["r6"]["passed"] is True
    assert start["r6"]["anchor_fragments"] == []
    assert start["accepted"] is True


# --- The freeze: R4 and R5 span checks ----------------------

def test_genuine_shape_freezes_via_label_rule():
    """The genuine shape freezes through the new path only:
    the flattened classifier and the 24.2 HTML reader both
    fail first, the successor locates both headings via
    the label rule, R4 passes (unchanged verifier), and
    R5 passes with the measured span and narrative-block
    count recorded."""
    text, mda_text, record = _freeze_28_1(GENUINE_HTML)
    assert record["status"] == "frozen"
    assert record["mda_chars"] >= 5000
    assert mda_text == text[record["start_span"][0]:
                             record["end_span"][0]]
    assert record["label_rule"]["r4"]["passed"] is True
    r5 = record["label_rule"]["r5"]
    assert r5["passed"] is True
    assert r5["enforced"] is True
    assert r5["span_chars"] == record["mda_chars"]
    assert r5["n_narrative_blocks"] == 25
    start_heading = record["html_28_1"]["start"]["heading"]
    end_heading = record["html_28_1"]["end"]["heading"]
    assert start_heading["via_label_rule"] is True
    assert end_heading["via_label_rule"] is True
    assert start_heading["block_id"] == "toc5"
    assert end_heading["block_id"] == "toc6"


def test_back_index_shape_stays_unknown():
    """The back-index listing stays UNKNOWN under the new
    path: no start heading is located, and the recorded
    reason carries the measured R3 rejection."""
    _text, mda_text, record = _freeze_28_1(INDEX_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert "rejected by R3" in record["label_rule"]["start"]
    assert "Heading-plus-subsection-label rule (28.1)" in (
        record["reason"])


def test_short_span_rejected_by_r5():
    """Label + narrative but a span under 5000 chars with
    under 20 narrative blocks: the candidates pass
    R1-R3/R6, the span is built, and R5 rejects it — the
    filer stays UNKNOWN with the measured values."""
    _text, mda_text, record = _freeze_28_1(SHORT_SPAN_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    r5 = record["label_rule"]["r5"]
    assert r5["passed"] is False
    assert r5["enforced"] is True
    assert r5["span_chars"] < 5000
    assert r5["n_narrative_blocks"] == 3
    assert "R5 rejected" in record["reason"]
    assert record["label_rule"]["r4"]["passed"] is True


def test_second_start_heading_rejected_by_r4():
    """A second start heading strictly inside the span:
    R4 (the unchanged verify_frozen_span) rejects the
    candidate span and the filer stays UNKNOWN."""
    _text, mda_text, record = _freeze_28_1(SECOND_HEADING_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert record["label_rule"]["r4"]["passed"] is False
    assert "R4 rejected" in record["reason"]
    assert "second heading occurrence" in record["reason"]


def test_b_first_shape_stays_unknown():
    """The 'B.'-first shape: the start freezes by the
    existing HTML path (prose follows), the end candidate
    is rejected by R2, and the filer stays UNKNOWN with
    the measured reason."""
    _text, mda_text, record = _freeze_28_1(B_FIRST_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert "rejected by R2" in record["label_rule"]["end"]


def test_anchor_mismatch_shape_stays_unknown():
    """The anchor-target mismatch shape stays UNKNOWN:
    the end candidate is rejected by R6 with the fragment
    and candidate id recorded."""
    _text, mda_text, record = _freeze_28_1(ANCHOR_MISMATCH_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert "rejected by R6" in record["label_rule"]["end"]
    assert "elsewhere6" in record["label_rule"]["end"]


def test_locate_records_every_candidate():
    """The 28.1 diagnosis records every occurrence with
    its classification and the measured label-rule record
    for label-mention candidates, so a non-location is
    auditable rule by rule."""
    text = _flatten(INDEX_HTML)
    heading, diagnosis = fetch_28_1.locate_html_heading_28_1(
        INDEX_HTML, text, START_MARKER, other_marker=END_MARKER)
    assert heading is None
    assert diagnosis["n_occurrences"] == 1
    entry = diagnosis["occurrences"][0]
    assert entry["classification"] == "mention"
    assert entry["label_rule"]["rejected_by"] == ["r3"]
    assert entry["anchor_href"] is None


# --- The live fetch path, stubbed (no network) -------------

ASML_FIXTURE = (ROOT / "examples"
                / "annual-mda-asml-2026-12-12.json")
HMC_FIXTURE = (ROOT / "examples"
               / "annual-mda-hmc-2026-12-12.json")
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _stub_fetch(monkeypatch, html, accession="0001193125-26-274991",
                document="d116494d20f.htm", filed="2026-06-18"):
    """Stub the EDGAR submissions index and document fetch
    so fetch_filer runs end to end without network. The
    index carries a newer 6-K before the annual 20-F, so
    the most-recent selection is exercised."""
    submissions = {
        "filings": {"recent": {
            "form": ["6-K", "20-F"],
            "accessionNumber": ["0001193125-26-999999",
                                accession],
            "filingDate": ["2026-12-10", filed],
            "primaryDocument": ["d999999d6k.htm", document],
        }}}
    monkeypatch.setattr(fetch_28_1.edgar, "fetch_submissions",
                        lambda cik, user_agent=None: submissions)
    monkeypatch.setattr(fetch_28_1.edgar, "_get_text",
                        lambda url, user_agent=None: html)


def test_fetch_filer_stubbed_genuine_converts(monkeypatch):
    """End to end, stubbed: the genuine shape converts via
    the label rule — flattened and 24.2 HTML fail first,
    the 28.1 path freezes, freeze_method records the
    label rule."""
    _stub_fetch(monkeypatch, GENUINE_HTML)
    record, error = fetch_28_1.fetch_filer(
        fetch_28_1.TARGETS[1], "test-agent")
    assert error is None
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["freeze_method"] == (
        "html_structure_28_1_label_rule")
    assert record["mda"]["mda_chars"] >= 5000
    assert record["mda_text"] is not None
    assert record["guidance"] is not None


def test_fetch_filer_stubbed_index_stays_unknown(monkeypatch):
    """End to end, stubbed: the back-index shape stays
    UNKNOWN through all three paths, with the measured
    R3 rejection in the fixture record."""
    _stub_fetch(monkeypatch, INDEX_HTML,
                accession="0001628280-26-011378",
                document="asml-20251231.htm", filed="2026-02-25")
    record, error = fetch_28_1.fetch_filer(
        fetch_28_1.TARGETS[0], "test-agent")
    assert error is None
    assert record["mda"]["status"] == "unknown"
    assert record["mda"]["freeze_method"] == "unknown"
    assert "rejected by R3" in record["mda"]["label_rule"]["start"]
    assert record["mda_text"] is None
    assert record["guidance"] is None


def test_fetch_filer_accession_mismatch_stops(monkeypatch):
    """A different document than the frozen fixture's
    accession stops the run for that filer: error, no
    record."""
    _stub_fetch(monkeypatch, GENUINE_HTML,
                accession="0001193125-27-000001")
    record, error = fetch_28_1.fetch_filer(
        fetch_28_1.TARGETS[1], "test-agent")
    assert record is None
    assert "STOP" in error
    assert "0001193125-26-274991" in error


# --- The frozen 28.1 fixtures ------------------------------

def test_asml_fixture_rejected_by_r3_back_index():
    """The live ASML re-judgement (accession
    0001628280-26-011378): both candidates pass R1/R2,
    R6 is vacuous, and R3 rejects both — 5 words / 0
    terminators after the start label, 2 words / 0 after
    the end label. UNKNOWN, no span, no substitution."""
    record = _load(ASML_FIXTURE)["filers"][0]
    assert record["filing"]["accession_number"] == (
        "0001628280-26-011378")
    assert record["filing"]["document"] == "asml-20251231.htm"
    assert record["filing"]["filed"] == "2026-02-25"
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert mda["freeze_method"] == "unknown"
    assert mda["mda_chars"] == 0
    assert record["mda_text"] is None
    assert "Heading-plus-subsection-label rule (28.1)" in (
        mda["reason"])
    start_diag = mda["html_28_1"]["start"]["diagnosis"]
    assert start_diag["n_occurrences"] == 1
    start_cand = start_diag["occurrences"][0]
    assert start_cand["block_index"] == 36543
    assert start_cand["block_id"] is None
    lr = start_cand["label_rule"]
    assert lr["rejected_by"] == ["r3"]
    assert lr["r1"]["passed"] is True
    assert lr["r2"]["next_block_text"] == "A. Operating Results"
    assert lr["r2"]["next_block_chars"] == 20
    assert lr["r2"]["periods_after_label"] == 0
    assert lr["r3"]["after_block_words"] == 5
    assert lr["r3"]["sentence_terminators"] == 0
    assert lr["r6"]["vacuous"] is True
    assert lr["r6"]["passed"] is True
    end_diag = mda["html_28_1"]["end"]["diagnosis"]
    end_cand = end_diag["occurrences"][0]
    assert end_cand["block_index"] == 36590
    lr_end = end_cand["label_rule"]
    assert lr_end["rejected_by"] == ["r3"]
    assert lr_end["r3"]["after_block_words"] == 2
    assert lr_end["r3"]["sentence_terminators"] == 0
    assert lr_end["r6"]["vacuous"] is True
    assert mda["label_rule"]["r4"] is None
    assert mda["label_rule"]["r5"] is None


def test_hmc_fixture_rejected_by_r3_measured():
    """The live HMC re-judgement (accession
    0001193125-26-274991): the end candidate passes R1,
    R2 and R6 (anchor fragment toc116494_21 equals the
    candidate block's id) and is rejected by R3 alone —
    45 words and 1 sentence terminator after the label,
    below the pre-registered 50 words and two
    terminators. UNKNOWN; the thresholds are not tuned."""
    record = _load(HMC_FIXTURE)["filers"][0]
    assert record["filing"]["accession_number"] == (
        "0001193125-26-274991")
    assert record["filing"]["document"] == "d116494d20f.htm"
    assert record["filing"]["filed"] == "2026-06-18"
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert mda["freeze_method"] == "unknown"
    assert mda["mda_chars"] == 0
    assert record["mda_text"] is None
    start_heading = mda["html_28_1"]["start"]["heading"]
    assert start_heading["block_id"] == "toc116494_15"
    assert start_heading["flat_span"] == [326237, 326281]
    assert start_heading["via_label_rule"] is False
    end_diag = mda["html_28_1"]["end"]["diagnosis"]
    assert end_diag["n_occurrences"] == 2
    toc_occ, cand = end_diag["occurrences"]
    assert toc_occ["in_anchor"] is True
    assert toc_occ["anchor_href"] == "#toc116494_21"
    assert cand["block_index"] == 2698
    assert cand["block_id"] == "toc116494_21"
    lr = cand["label_rule"]
    assert lr["rejected_by"] == ["r3"]
    assert lr["r1"]["passed"] is True
    assert lr["r1"]["in_anchor"] is False
    assert lr["r1"]["marker_ends_block"] is True
    assert lr["r2"]["passed"] is True
    assert lr["r2"]["next_block_text"] == (
        "A. Directors and Senior Management")
    assert lr["r2"]["next_block_chars"] == 34
    assert lr["r2"]["periods_after_label"] == 0
    assert lr["r3"]["passed"] is False
    assert lr["r3"]["after_block_words"] == 45
    assert lr["r3"]["sentence_terminators"] == 1
    assert lr["r3"]["begins_with_digit"] is False
    assert lr["r3"]["is_label"] is False
    assert lr["r3"]["is_marker_occurrence"] is False
    assert lr["r6"]["passed"] is True
    assert lr["r6"]["vacuous"] is False
    assert lr["r6"]["anchor_fragments"] == ["toc116494_21"]
    assert lr["r6"]["candidate_block_id"] == "toc116494_21"
    assert "rejected by R3" in mda["reason"]
    assert "words=45" in mda["reason"]


def test_existing_fixtures_unchanged():
    """The 28.1 fixtures ADD to the tree: the published
    ASML (2026-12-08) and HMC (2026-12-11) fixtures keep
    their UNKNOWN records and reasons."""
    asml_old = _load(ROOT / "examples"
                     / "annual-mda-asml-2026-12-08.json")
    assert asml_old["filers"][0]["mda"]["status"] == "unknown"
    assert "never as a section heading" in (
        asml_old["filers"][0]["mda"]["reason"])
    hmc_old = _load(ROOT / "examples"
                    / "annual-mda-hmc-2026-12-11.json")
    assert hmc_old["filers"][0]["mda"]["status"] == "unknown"
    assert "no end boundary exists" in (
        hmc_old["filers"][0]["mda"]["reason"])


# --- The 28.1 survey + the regression re-runs --------------

def _survey_reproduction(fresh, published):
    """The survey reproduction gate, mirrored from the
    eval: control, surveyed list, UNKNOWN set, outcome,
    per-filer evidence."""
    mismatches = []
    if fresh["control_passes"] != published["control_passes"]:
        mismatches.append("control_passes")
    if fresh["surveyed"] != published["surveyed"]:
        mismatches.append("surveyed")
    if sorted(fresh["unknown"]) != sorted(published["unknown"]):
        mismatches.append("unknown")
    if fresh["outcome"] != published["outcome"]:
        mismatches.append("outcome")
    for ticker in published["surveyed"]:
        fresh_row = fresh["per_filer"].get(ticker)
        if fresh_row is None:
            mismatches.append(f"{ticker} missing")
            continue
        published_row = published["per_filer"][ticker]
        for field in ("mda_chars", "n_forecast_tokens",
                      "n_forecast_any_case", "n_outlook_tokens"):
            if fresh_row[field] != published_row[field]:
                mismatches.append(f"{ticker} {field}")
        if fresh_row["outlook_header"]["n_tables"] != (
                published_row["outlook_header"]["n_tables"]):
            mismatches.append(f"{ticker} outlook tables")
    return mismatches


def test_survey_both_unknown_control_passes():
    """The 28.1 survey: the Toyota control passes (4
    'Forecast' tokens, 5 Table A rows), ASML and HMC are
    UNKNOWN with the measured R3 reasons, outcome
    all_unknown — a documented acceptance."""
    result = survey_28_1.run_survey(ROOT)
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert len(result["control"]["detection"][
        "labels_found"]) == 5
    assert result["surveyed"] == []
    assert sorted(result["unknown"]) == ["ASML", "HMC"]
    assert result["outcome"] == "all_unknown"
    assert result["second_filer"] is None
    assert "rejected by R3" in result["unknown"]["ASML"]
    assert "rejected by R3" in result["unknown"]["HMC"]
    assert "words=45" in result["unknown"]["HMC"]


def test_survey_reruns_reproduce_published_records():
    """The regression gate (protocol §28.1 step 3): the
    20.1, 21.1, 23.2, 24.2, 26.2 and 27.2 survey scopes
    reproduce the published records with 0 mismatches —
    the new path changed only ASML's and HMC's fixtures,
    and neither outcome moved."""
    published = _load(ROOT / "docs"
                      / "personas-team-eval-results.json")
    rerun_20_1 = survey_20_1.run_survey(
        ROOT,
        fixture_as_of={**survey_20_1.FIXTURE_AS_OF,
                       "MSFT": "2026-12-11"},
        protocol="docs/round-28-protocol.md §28.1")
    assert _survey_reproduction(
        rerun_20_1, published["round_24_2"]) == []
    rerun_21_1 = survey_21_1.run_survey(
        ROOT,
        fixture_as_of={**survey_21_1.FIXTURE_AS_OF,
                       "JPM": "2026-12-11", "PG": "2026-12-10"},
        protocol="docs/round-28-protocol.md §28.1")
    assert _survey_reproduction(
        rerun_21_1,
        published["round_24_2"]["survey_21_1"]) == []
    rerun_23_2 = survey_21_1.run_survey(
        ROOT,
        fixture_as_of={**survey_21_1.FIXTURE_AS_OF,
                       "JPM": "2026-12-10", "PG": "2026-12-10"},
        protocol="docs/round-28-protocol.md §28.1")
    assert _survey_reproduction(
        rerun_23_2, published["round_23_2"]) == []
    rerun_26_2 = survey_26_2.run_survey(
        ROOT, protocol="docs/round-28-protocol.md §28.1")
    assert _survey_reproduction(
        rerun_26_2, published["round_26_2"]) == []
    rerun_27_2 = survey_27_2.run_survey(
        ROOT, protocol="docs/round-28-protocol.md §28.1")
    assert _survey_reproduction(
        rerun_27_2, published["round_27_2"]) == []


# --- The body read: stays at 45 chunks ----------------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_28_1(direction=False):
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_28_1,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_28_1,
        expected_chunks=body_mod.EXPECTED_CHUNKS_28_1,
        protocol="docs/round-28-protocol.md §28.1",
        shortfall_note=body_mod.SHORTFALL_NOTE_28_1,
        direction_fallback=direction)


def test_body_read_28_1_stays_45_chunks():
    """The 28.1 body read covers 12 exhibits: 9 scored, 3
    UNKNOWN (ASML, JPM, HMC), 45 chunks — figure 4/45,
    combined 37/45 with the direction fallback (36/45
    under 18.1), lexicon 38/45, direction 20/45. Neither
    re-judged filer contributes chunks."""
    result = _body_read_28_1(direction=True)
    assert result["protocol"] == "docs/round-28-protocol.md §28.1"
    assert result["n_exhibits"] == 12
    assert result["complete"] is True
    assert result["outcome"] == "measured"
    assert result["n_scored"] == 9
    assert result["n_unknown"] == 3
    assert result["n_chunks"] == 45
    assert result["expected_chunks"] == 60
    assert result["chunks_shortfall"] == 15
    assert "ASML, JPM and HMC are UNKNOWN" in result[
        "shortfall_reason"]
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 37
    assert result["n_lexicon_non_none"] == 38
    assert result["n_direction_non_none"] == 20
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    for ticker in ("ASML", "HMC"):
        assert per[ticker]["status"] == "unknown"
        assert per[ticker]["n_chunks"] == 0
        assert per[ticker]["chunks"] is None
        assert "rejected by R3" in per[ticker]["reason"]
    assert per["ASML"]["accession_number"] == (
        "0001628280-26-011378")
    assert per["HMC"]["accession_number"] == (
        "0001193125-26-274991")
    default = _body_read_28_1()
    assert default["n_combined_non_none"] == 36
    assert "n_direction_non_none" not in default


def test_body_read_27_2_scope_still_45_chunks():
    """The 27.2 scope is unchanged by this extension: 12
    exhibits, 9 scored, 45 chunks, figure 4/45, combined
    37/45 with direction, lexicon 38/45, direction
    20/45."""
    result = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_27_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_27_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_27_2,
        protocol="docs/round-27-protocol.md §27.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_27_2,
        direction_fallback=True)
    assert result["n_exhibits"] == 12
    assert result["n_chunks"] == 45
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 37
    assert result["n_lexicon_non_none"] == 38
    assert result["n_direction_non_none"] == 20


def test_frozen_reeval_zero_mismatches_all_scopes():
    """The frozen re-eval: the 22.3 rates over the same
    30 chunks, 23.2 over 35, 24.2 over 40 and 26.2 over
    45 reproduce chunk-by-chunk with 0 mismatches; the
    28.1 default read against the published 26.2 body
    passes with 0 new chunks."""
    lexicon = _lexicon()
    published_22_3 = figure_diag_mod.load_published_round_22_3(
        ROOT)
    published_23_2 = (
        figure_diag_mod.load_published_round_23_2_body(ROOT))
    published_24_2 = (
        figure_diag_mod.load_published_round_24_2_body(ROOT))
    published_26_2 = (
        figure_diag_mod.load_published_round_26_2_body(ROOT))
    scopes = (
        (body_mod.run_mda_body_read(ROOT, lexicon),
         published_22_3),
        (body_mod.run_mda_body_read(
            ROOT, lexicon, body_order=body_mod.BODY_ORDER_23_2,
            exhibit_as_of=body_mod.EXHIBIT_AS_OF_23_2,
            expected_chunks=body_mod.EXPECTED_CHUNKS_23_2,
            protocol="docs/round-23-protocol.md §23.2",
            shortfall_note=body_mod.SHORTFALL_NOTE_23_2),
         published_23_2),
        (body_mod.run_mda_body_read(
            ROOT, lexicon, body_order=body_mod.BODY_ORDER_24_2,
            exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
            expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
            protocol="docs/round-24-protocol.md §24.2",
            shortfall_note=body_mod.SHORTFALL_NOTE_24_2),
         published_24_2),
        (body_mod.run_mda_body_read(
            ROOT, lexicon, body_order=body_mod.BODY_ORDER_26_2,
            exhibit_as_of=body_mod.EXHIBIT_AS_OF_26_2,
            expected_chunks=body_mod.EXPECTED_CHUNKS_26_2,
            protocol="docs/round-26-protocol.md §26.2",
            shortfall_note=body_mod.SHORTFALL_NOTE_26_2),
         published_26_2),
    )
    for rerun, published in scopes:
        gate = figure_diag_mod.check_reproduction(
            rerun, published)
        assert gate["passed"] is True
        assert gate["n_mismatches"] == 0
    gate_28_1 = figure_diag_mod.check_reproduction(
        _body_read_28_1(), published_26_2)
    assert gate_28_1["passed"] is True
    assert gate_28_1["n_mismatches"] == 0
    assert gate_28_1["n_new_chunks"] == 0


def test_no_email_address_in_results():
    """The EDGAR contact email appears in no result: the
    survey, the body read and both 28.1 fixtures carry
    no email address."""
    survey = survey_28_1.run_survey(ROOT)
    assert "@" not in json.dumps(survey)
    assert not EMAIL_RE.search(json.dumps(survey))
    body = _body_read_28_1(direction=True)
    assert "@" not in json.dumps(body)
    for fixture in (ASML_FIXTURE, HMC_FIXTURE):
        text = Path(fixture).read_text(encoding="utf-8")
        assert not EMAIL_RE.search(text)


# --- The eval verdict -------------------------------------------

def test_eval_round_28_1_verdict_and_earlier_verdicts(personas_team_eval):
    """The eval record: round_28_1 verdict win, outcome
    all_unknown, rule encoded with no tuning, both
    diagnoses measured, regression gates passed with 0
    mismatches, body 45 chunks — and the earlier round
    verdicts unchanged."""
    # Round 30.1 EVAL-DEDUP: the full evaluation runs once per
    # pytest process in tests/conftest.py; assertions unchanged.
    code, result = personas_team_eval
    assert code == 0
    r = result["round_28_1"]
    assert r["verdict"] == "win"
    assert r["outcome"] == "all_unknown"
    assert r["accepted_unknown"] is True
    assert r["control_passes"] is True
    assert r["surveyed"] == []
    assert sorted(r["unknown"]) == ["ASML", "HMC"]
    assert r["rule"]["encoded"] is True
    assert r["rule"]["sony_fallback_run"] is False
    assert r["rule"]["thresholds_tuned_after_inspection"] is False
    assert r["rule"]["thresholds"] == {
        "label_max_chars": 160,
        "narrative_min_words": 50,
        "narrative_min_terminators": 2,
        "span_min_chars": 5000,
        "span_min_narrative_blocks": 20,
    }
    assert r["filer_counts"]["filers_in_scope_including_toyota"] == 15
    assert r["filer_counts"]["n_surveyed"] == 9
    assert r["filer_counts"]["n_unknown"] == 5
    assert r["filer_counts"]["converted_by_rule"] == []
    assert r["survey_reproduction"]["passed"] is True
    assert r["survey_reproduction"]["n_mismatches"] == 0
    for scope in ("round_20_1", "round_21_1", "round_23_2",
                  "round_24_2", "round_26_2", "round_27_2"):
        assert r["survey_reproduction"][scope]["passed"] is True
        assert r["survey_reproduction"][scope][
            "n_mismatches"] == 0
    assert r["frozen_reeval"]["passed"] is True
    assert r["frozen_reeval"]["n_mismatches"] == 0
    assert r["body"]["n_chunks"] == 45
    assert r["body"]["n_figure_non_none"] == 4
    assert r["body"]["n_combined_non_none"] == 37
    assert r["body"]["n_lexicon_non_none"] == 38
    assert r["body"]["n_direction_non_none"] == 20
    assert r["body_18_1_counts"]["n_combined_non_none"] == 36
    hmc_cand = r["diagnoses"]["HMC"]["label_candidates"][
        "end"][0]
    assert hmc_cand["label_rule"]["rejected_by"] == ["r3"]
    assert hmc_cand["label_rule"]["r3"][
        "after_block_words"] == 45
    asml_cand = r["diagnoses"]["ASML"]["label_candidates"][
        "start"][0]
    assert asml_cand["label_rule"]["r3"][
        "after_block_words"] == 5
    # Earlier verdicts unchanged (24.2 is published
    # "partial": MSFT converted, JPM did not).
    assert result["round_27_2"]["verdict"] == "win"
    assert result["round_26_2"]["verdict"] == "win"
    assert result["round_24_2"]["verdict"] == "partial"
    assert result["round_20_1"]["verdict"] == "win"
    assert result["round_21_1"]["verdict"] == "win"
