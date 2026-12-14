"""Tests for the Round 29.1 windowed-R3
heading-plus-subsection-label freeze rule (protocol
§29.1).

§28.1 encoded R1–R6 and re-judged ASML and HMC: both
UNKNOWN, rejected by R3 alone — R3 measures only the
block immediately after the label, and HMC's label is
followed by a 45-word, one-terminator lead block before
its 190- and 171-word narrative blocks, while ASML's
candidates are a back-index listing (5 and 2 words, no
terminators). §29.1 pre-registers R3W, replacing R3 on
the heading-plus-label path only (R1, R2, R4, R5, R6
unchanged; the flattened classifier unchanged): the
window is the blocks after the label, at most 3,
stopping early at a heading candidate, a marker
occurrence, or a subsection-label-shaped block; R3W
passes iff (i) at least one window block is narrative
prose (>=50 words, >=2 terminators, not digit-led, not
a label or marker), (ii) every block before the first
narrative block is an opening fragment (>=5 words, not
digit-led/label/marker/heading), and (iii) the window
total is at least 100 words. The constants (3 blocks,
5 words, 100 words, 50/2) were fixed in the protocol
before any Round 29 re-inspection.

The synthetic corpus below is the protocol's step 1: it
proves R3W separates the genuine subsection-head shape
from the index shapes before any live filing is
re-judged. The recorded ASML (0001628280-26-011378) and
HMC (0001193125-26-274991) filings are then re-fetched
and re-judged with the full freeze procedure (flattened
first, HTML second, heading-plus-label path with R3W
third); ASML is the negative control and must not
freeze. Only ASML's and HMC's outcomes may change.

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
from scripts import fetch_annual_mda_29_1 as fetch_29_1
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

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


def _block_text(n_words, n_terminators=2, digit_led=False):
    """Block text with exactly ``n_words`` whitespace-
    separated words and exactly ``n_terminators`` sentence
    terminators (each terminator is a period attached to
    one of the last tokens, so it adds no word)."""
    tokens = ["word"] * n_words
    if digit_led:
        tokens[0] = "2026"
    for i in range(n_terminators):
        tokens[n_words - 1 - i] = tokens[n_words - 1 - i] + "."
    return " ".join(tokens)


def _p(n_words, n_terminators=2, digit_led=False):
    return f"<p>{_block_text(n_words, n_terminators, digit_led)}</p>"


def _narrative(n_words=62):
    """A narrative-prose block: >=50 words, >=2 sentence
    terminators, not digit-led (the R3W (i) shape)."""
    return _p(n_words, 2)


def _narratives(n):
    return "".join(_narrative() for _ in range(n))


START_HEAD = ('<p id="toc5">Item 5. Operating and Financial '
              'Review and Prospects</p>')
END_HEAD = ('<p id="toc6">Item 6. Directors, Senior '
            'Management and Employees</p>')
A_LABEL_START = "<p>A. Operating Results</p>"
A_LABEL_END = "<p>A. Directors and Senior Management</p>"
B_LABEL = "<p>B. Compensation</p>"


def _end_shape_html(window_html, span_narratives=25):
    """A genuine span whose Item 5 start freezes by the
    existing path (body prose follows it) and whose Item
    6 end candidate carries the given window blocks after
    its 'A.' label."""
    return ("<html><body>" + START_HEAD
            + _narratives(span_narratives)
            + END_HEAD + A_LABEL_END + window_html
            + "</body></html>")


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
    + START_HEAD + A_LABEL_START
    + _narratives(25)
    + END_HEAD + A_LABEL_END
    + _narratives(3)
    + "</body></html>")

# The ASML back-index shape: both markers occur in a
# cross-reference listing — after each 'A.' label a short
# stub (5 words at the start candidate, 2 words at the
# end candidate, no terminators, no narrative block),
# then a 'B.' label. R3W must reject both candidates.
INDEX_HTML = (
    "<html><body>"
    + _narratives(3)
    + '<p id="idx5">Item 5. Operating and Financial '
    'Review and Prospects</p>'
    + A_LABEL_START
    + "<p>See the cross reference index</p>"
    + "<p>B. Liquidity and Capital Resources</p>"
    + '<p id="idx6">Item 6. Directors, Senior Management '
    'and Employees</p>'
    + A_LABEL_END
    + "<p>See index</p>"
    + B_LABEL
    + _narrative()
    + "</body></html>")

# Genuine window, but the span is short: 3 narrative
# blocks, far under 5000 chars and 20 narrative blocks
# (R5 must reject).
SHORT_SPAN_HTML = _end_shape_html(
    _narrative() + _narrative() + B_LABEL, span_narratives=3)

# Genuine span, but a SECOND start heading sits strictly
# inside it (the JPM lesson — R4 must reject).
SECOND_HEADING_HTML = (
    "<html><body>" + START_HEAD
    + _narratives(12)
    + "<p>OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    + _narratives(13)
    + END_HEAD + A_LABEL_END
    + _narratives(3)
    + "</body></html>")


def _occurrences(html, marker):
    blocks = html_mod.parse_html_blocks(html)
    return blocks, html_mod.find_marker_occurrences(blocks, marker)


def _candidate_record(html, marker, block_id):
    """The measured R1/R2/R3W/R6 record for the marker
    occurrence in the block with ``block_id``."""
    blocks, occurrences = _occurrences(html, marker)
    other_marker = (END_MARKER if marker == START_MARKER
                    else START_MARKER)
    other = html_mod.find_marker_occurrences(blocks, other_marker)
    for occurrence in occurrences:
        block = blocks[occurrence["block_index"]]
        if block["attrs"].get("id") == block_id:
            return fetch_29_1.evaluate_label_candidate_29_1(
                blocks, occurrence, occurrences, other)
    raise AssertionError(f"no {marker!r} occurrence in {block_id}")


def _end_candidate(window_html):
    """The end candidate's measured record for a window
    shape (the candidate block id is toc6)."""
    return _candidate_record(
        _end_shape_html(window_html), END_MARKER, "toc6")


def _freeze_29_1(html):
    """The full freeze procedure on synthetic HTML:
    flattened first, HTML second (27.2), the windowed
    heading-plus-label path third."""
    from scripts import fetch_annual_mda_27_2 as fetch_27_2
    text = _flatten(html)
    mda_text, record = fetch_20_1.extract_mda(text, "20-F")
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    if record["status"] != "frozen":
        mda_text, record, _ = fetch_27_2.freeze_from_html(
            text, record, html, form="20-F")
    if record["status"] != "frozen":
        mda_text, record, _ = fetch_29_1.freeze_from_html_29_1(
            text, record, html, form="20-F")
    return text, mda_text, record


# --- The successor classifier: precedence -------------------

def test_existing_heading_keeps_its_classification():
    """A marker the existing classification already reads
    as a heading (ends its block, body prose follows)
    stays a heading under the successor, with no label-
    rule record — the new path never re-judges it."""
    html = ("<html><body><p>ITEM 6. DIRECTORS, SENIOR "
            "MANAGEMENT AND EMPLOYEES</p>"
            + _narrative() + "</body></html>")
    blocks, occurrences = _occurrences(html, END_MARKER)
    is_heading, reason, record = (
        fetch_29_1.classify_html_occurrence_29_1(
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
            + _narrative() + "</body></html>")
    blocks, occurrences = _occurrences(html, END_MARKER)
    is_heading, reason, record = (
        fetch_29_1.classify_html_occurrence_29_1(
            blocks, occurrences[0], occurrences))
    assert is_heading is False
    assert record is None
    assert "page number" in reason


def test_flattened_classifier_is_unchanged():
    """The flattened classifier still reads a label-
    followed occurrence as a mention — the new path is
    HTML-only, and R3W replaces R3 there only."""
    is_heading, reason = fetch_20_1._classify_after(
        " A. Operating Results", 0)
    assert is_heading is False
    assert "index subsection label" in reason


def test_r3w_constants_are_the_preregistered_ones():
    """The R3W constants are the protocol's (3 blocks, 5
    words, 100 words), and the narrative/span constants
    are the existing §28.1 ones, reused unchanged."""
    assert fetch_29_1.WINDOW_MAX_BLOCKS == 3
    assert fetch_29_1.FRAGMENT_MIN_WORDS == 5
    assert fetch_29_1.WINDOW_MIN_TOTAL_WORDS == 100
    assert fetch_29_1.NARRATIVE_MIN_WORDS == 50
    assert fetch_29_1.NARRATIVE_MIN_TERMINATORS == 2
    assert fetch_29_1.SPAN_MIN_CHARS == fetch_28_1.SPAN_MIN_CHARS
    assert (fetch_29_1.SPAN_MIN_NARRATIVE_BLOCKS
            == fetch_28_1.SPAN_MIN_NARRATIVE_BLOCKS)


# --- R3W accept shapes (protocol step 1) --------------------

def test_genuine_narrative_immediately_accepted():
    """Genuine label + narrative block immediately
    (accept, R3 parity): the first window block is
    narrative, the window total clears 100 words, and
    the §28.1 R3 reference also passes — R3W accepts
    what R3 accepted."""
    end = _candidate_record(GENUINE_HTML, END_MARKER, "toc6")
    assert end["accepted"] is True
    assert end["rejected_by"] == []
    r3w = end["r3w"]
    assert r3w["passed"] is True
    assert r3w["first_narrative_position"] == 1
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 186
    assert r3w["condition_i_narrative_present"] is True
    assert r3w["condition_ii_fragments_only"] is True
    assert r3w["condition_iii_window_total"] is True
    assert r3w["stopper"] is None
    assert end["r3_28_1_reference"]["passed"] is True
    assert end["r6"]["anchor_fragments"] == ["toc6"]
    start = _candidate_record(GENUINE_HTML, START_MARKER, "toc5")
    assert start["accepted"] is True
    assert start["r3w"]["first_narrative_position"] == 1
    assert start["r6"]["anchor_fragments"] == ["toc5"]


def test_lead_fragment_then_narrative_accepted():
    """Label + short lead fragment (45 words, 1
    terminator — the HMC shape) + narrative block
    (accept): the lead is an opening fragment, the
    narrative block sits at position 2, and the window
    total clears 100. The §28.1 R3 reference rejects
    this shape (45 < 50, 1 < 2) — the window sees past
    the lead, R3 could not."""
    end = _end_candidate(_p(45, 1) + _narrative() + _narrative())
    assert end["accepted"] is True
    r3w = end["r3w"]
    assert r3w["first_narrative_position"] == 2
    assert r3w["window_total_words"] == 169
    lead = r3w["window_blocks"][0]
    assert lead["words"] == 45
    assert lead["sentence_terminators"] == 1
    assert lead["is_narrative"] is False
    assert lead["is_fragment"] is True
    assert end["r3_28_1_reference"]["passed"] is False
    assert end["r3_28_1_reference"]["after_block_words"] == 45
    assert end["r3_28_1_reference"]["sentence_terminators"] == 1


def test_two_fragments_narrative_at_position_3_accepted():
    """Label + two fragments + narrative block at
    position 3 (accept): both prior blocks are opening
    fragments and the window total (25 + 25 + 62) clears
    100."""
    end = _end_candidate(_p(25, 1) + _p(25, 1) + _narrative())
    assert end["accepted"] is True
    r3w = end["r3w"]
    assert r3w["first_narrative_position"] == 3
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 112
    assert r3w["prior_block_positions"] == [1, 2]
    assert all(e["is_fragment"]
               for e in r3w["window_blocks"][:2])


# --- R3W reject shapes (protocol step 1) --------------------

def test_three_fragments_no_narrative_rejected():
    """Three fragments totalling >=100 words with no
    narrative block (reject — prose mass without
    narrative): condition (iii) passes, condition (i)
    fails, and the freeze stays UNKNOWN."""
    html = _end_shape_html(_p(40, 1) + _p(40, 1) + _p(40, 1)
                           + _narrative())
    end = _candidate_record(html, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3w"]
    r3w = end["r3w"]
    assert r3w["window_total_words"] == 120
    assert r3w["condition_iii_window_total"] is True
    assert r3w["condition_i_narrative_present"] is False
    assert r3w["first_narrative_position"] is None
    assert all(not e["is_narrative"]
               for e in r3w["window_blocks"])
    _text, mda_text, record = _freeze_29_1(html)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert "rejected by R3W" in record["label_rule"]["end"]


def test_narrative_at_position_4_rejected():
    """Narrative block at position 4 (reject — outside
    the window): only 3 blocks are examined, the window
    holds the three fragments, and no narrative block is
    in it."""
    end = _end_candidate(_p(20, 1) + _p(20, 1) + _p(20, 1)
                         + _narrative())
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3w"]
    r3w = end["r3w"]
    assert len(r3w["examined_blocks"]) == 3
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 60
    assert r3w["first_narrative_position"] is None
    assert r3w["condition_i_narrative_present"] is False


def test_stub_under_5_words_rejected():
    """A fragment under 5 words before the narrative
    block (reject — link stub): conditions (i) and
    (iii) pass, condition (ii) fails on the stub's word
    count alone."""
    end = _end_candidate(_p(3, 0) + _narrative() + _narrative())
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3w"]
    r3w = end["r3w"]
    assert r3w["condition_i_narrative_present"] is True
    assert r3w["condition_iii_window_total"] is True
    assert r3w["condition_ii_fragments_only"] is False
    stub = r3w["window_blocks"][0]
    assert stub["words"] == 3
    assert stub["is_fragment"] is False
    assert stub["fragment_failures"] == ["words 3 < 5"]


def test_digit_led_block_rejected():
    """Digit-led narrative block (reject): a 62-word,
    2-terminator block beginning with a digit is not
    narrative prose, and as a prior block it is not an
    opening fragment either — condition (ii) fails
    while (i) and (iii) pass on the following blocks."""
    end = _end_candidate(_p(62, 2, digit_led=True)
                         + _narrative() + _narrative())
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3w"]
    r3w = end["r3w"]
    assert r3w["first_narrative_position"] == 2
    assert r3w["condition_i_narrative_present"] is True
    assert r3w["condition_iii_window_total"] is True
    assert r3w["condition_ii_fragments_only"] is False
    digit_block = r3w["window_blocks"][0]
    assert digit_block["begins_with_digit"] is True
    assert digit_block["is_narrative"] is False
    assert digit_block["is_fragment"] is False
    assert "digit-led" in digit_block["fragment_failures"]


def test_narrative_only_after_b_label_rejected():
    """Narrative only after a 'B.' label block (reject —
    the window stops): the window holds only the
    fragment before the 'B.' block, the stopper is
    recorded with its reason, and the freeze stays
    UNKNOWN. The window never crosses into the next
    subsection."""
    html = _end_shape_html(_p(25, 1) + B_LABEL + _narratives(2))
    end = _candidate_record(html, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3w"]
    r3w = end["r3w"]
    assert r3w["window_size"] == 1
    assert r3w["window_total_words"] == 25
    assert r3w["stopper"] is not None
    assert r3w["stopper"]["position"] == 2
    assert r3w["stopper"]["reasons"] == [
        "subsection-label-shaped"]
    stopper_block = r3w["examined_blocks"][1]
    assert stopper_block["in_window"] is False
    assert stopper_block["is_label"] is True
    _text, mda_text, record = _freeze_29_1(html)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert "rejected by R3W" in record["label_rule"]["end"]


def test_asml_back_index_shape_rejected():
    """Back-index shape with 5- and 2-word blocks and no
    narrative block (reject — the ASML shape): the
    start candidate's window holds only the 5-word stub
    before the 'B.' stopper (total 5), the end
    candidate's only the 2-word stub (total 2); both
    are rejected by R3W alone, and the freeze stays
    UNKNOWN with the window measurements in the
    recorded reason."""
    start = _candidate_record(INDEX_HTML, START_MARKER, "idx5")
    assert start["accepted"] is False
    assert start["rejected_by"] == ["r3w"]
    assert start["r1"]["passed"] is True
    assert start["r2"]["passed"] is True
    assert start["r6"]["vacuous"] is True
    r3w = start["r3w"]
    assert r3w["window_size"] == 1
    assert r3w["window_total_words"] == 5
    assert r3w["window_blocks"][0]["words"] == 5
    assert r3w["window_blocks"][0]["sentence_terminators"] == 0
    assert r3w["first_narrative_position"] is None
    assert r3w["stopper"]["reasons"] == [
        "subsection-label-shaped"]
    end = _candidate_record(INDEX_HTML, END_MARKER, "idx6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r3w"]
    assert end["r3w"]["window_total_words"] == 2
    assert end["r3w"]["window_blocks"][0]["words"] == 2
    assert end["r3w"]["window_blocks"][0]["is_fragment"] is False
    _text, mda_text, record = _freeze_29_1(INDEX_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert "rejected by R3W" in record["label_rule"]["start"]
    assert "window_total_words=5" in record["label_rule"]["start"]
    assert ("Heading-plus-subsection-label rule with "
            "windowed R3 (29.1)") in record["reason"]


def test_narrative_in_window_short_span_rejected_by_r5():
    """Narrative block inside the window but the frozen
    span under 5000 chars (reject by R5): the candidate
    passes R3W, the span is built, and R5 rejects it —
    the filer stays UNKNOWN with the measured values."""
    _text, mda_text, record = _freeze_29_1(SHORT_SPAN_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    r5 = record["label_rule"]["r5"]
    assert r5["passed"] is False
    assert r5["enforced"] is True
    assert r5["span_chars"] < 5000
    assert r5["n_narrative_blocks"] == 3
    assert "R5 rejected" in record["reason"]
    assert record["label_rule"]["r4"]["passed"] is True
    end_heading = record["html_29_1"]["end"]["heading"]
    assert end_heading["label_rule"]["r3w"]["passed"] is True


# --- Window mechanics: stoppers and boundaries --------------

def test_window_stops_at_heading_candidate():
    """The window stops early at a heading candidate: an
    ``h2`` block after the fragment stops the window
    before the narrative block, and the stopper reason
    is recorded."""
    end = _end_candidate(
        _p(25, 1) + "<h2>Compensation Overview</h2>"
        + _narratives(2))
    assert end["accepted"] is False
    r3w = end["r3w"]
    assert r3w["window_size"] == 1
    assert r3w["stopper"]["reasons"] == ["heading candidate"]
    stopper_block = r3w["examined_blocks"][1]
    assert stopper_block["block_tag"] == "h2"
    assert stopper_block["is_heading_candidate"] is True
    assert stopper_block["is_marker_occurrence"] is False


def test_window_stops_at_marker_occurrence():
    """The window stops early at a marker occurrence: a
    cross-reference block carrying a marker occurrence
    (classified a mention, so not a heading candidate)
    stops the window before the narrative block."""
    end = _end_candidate(
        _p(25, 1)
        + "<p>See Item 5. Operating and Financial Review "
        "and Prospects 12</p>"
        + _narratives(2))
    assert end["accepted"] is False
    r3w = end["r3w"]
    assert r3w["window_size"] == 1
    assert r3w["stopper"]["reasons"] == ["marker occurrence"]
    stopper_block = r3w["examined_blocks"][1]
    assert stopper_block["is_marker_occurrence"] is True
    assert stopper_block["is_heading_candidate"] is False


def test_window_never_exceeds_3_blocks():
    """The window is at most 3 blocks: with five
    narrative blocks after the label, exactly 3 are
    examined and the total counts those 3 only."""
    end = _end_candidate(_narratives(5))
    assert end["accepted"] is True
    r3w = end["r3w"]
    assert len(r3w["examined_blocks"]) == 3
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 186


def test_window_total_boundary_100():
    """Condition (iii) boundary: a window totalling
    exactly 100 words passes; 99 fails on (iii) alone,
    with (i) and (ii) passing in both."""
    at_100 = _end_candidate(_p(38, 1) + _narrative() + B_LABEL)
    assert at_100["r3w"]["window_total_words"] == 100
    assert at_100["accepted"] is True
    at_99 = _end_candidate(_p(37, 1) + _narrative() + B_LABEL)
    assert at_99["r3w"]["window_total_words"] == 99
    assert at_99["accepted"] is False
    assert at_99["rejected_by"] == ["r3w"]
    assert at_99["r3w"]["condition_i_narrative_present"] is True
    assert at_99["r3w"]["condition_ii_fragments_only"] is True
    assert at_99["r3w"]["condition_iii_window_total"] is False


def test_single_narrative_then_b_label_rejected_by_total():
    """A single narrative block followed immediately by
    the next subsection's 'B.' label: the window total
    (62) is under 100, so condition (iii) rejects —
    the prose-mass condition operating as registered.
    (The genuine accept shape carries following prose
    in the window, as a real subsection head does.)"""
    end = _end_candidate(_narrative() + B_LABEL + _narrative())
    assert end["accepted"] is False
    r3w = end["r3w"]
    assert r3w["window_size"] == 1
    assert r3w["first_narrative_position"] == 1
    assert r3w["condition_i_narrative_present"] is True
    assert r3w["condition_ii_fragments_only"] is True
    assert r3w["condition_iii_window_total"] is False


def test_narrative_definition_boundaries():
    """The narrative definition's boundaries: 50 words /
    2 terminators is narrative; 49 words is not (it is
    an opening fragment, so the shape still accepts on
    the following narrative block); 50 words / 1
    terminator is not narrative either."""
    exact = _end_candidate(_p(50, 2) + _narrative())
    assert exact["r3w"]["window_blocks"][0]["is_narrative"] is True
    assert exact["r3w"]["first_narrative_position"] == 1
    assert exact["accepted"] is True
    short = _end_candidate(_p(49, 2) + _narrative() + _narrative())
    assert short["r3w"]["window_blocks"][0]["is_narrative"] is False
    assert short["r3w"]["window_blocks"][0]["is_fragment"] is True
    assert short["r3w"]["first_narrative_position"] == 2
    assert short["accepted"] is True
    one_term = _end_candidate(_p(50, 1) + _narrative() + _narrative())
    assert (one_term["r3w"]["window_blocks"][0]["is_narrative"]
            is False)
    assert one_term["r3w"]["first_narrative_position"] == 2
    assert one_term["accepted"] is True


def test_fragment_boundaries():
    """The fragment floor's boundaries: a 5-word block
    with 0 terminators is an opening fragment (the
    fragment definition carries no terminator floor);
    a 4-word block is not."""
    five = _end_candidate(_p(5, 0) + _narrative() + _narrative())
    assert five["r3w"]["window_blocks"][0]["is_fragment"] is True
    assert five["r3w"]["window_blocks"][0][
        "sentence_terminators"] == 0
    assert five["accepted"] is True
    four = _end_candidate(_p(4, 1) + _narrative() + _narrative())
    assert four["r3w"]["window_blocks"][0]["is_fragment"] is False
    assert four["accepted"] is False
    assert four["r3w"]["condition_ii_fragments_only"] is False


# --- R1/R2/R6 parity (unchanged from §28.1) -----------------

def test_b_first_label_rejected_by_r2():
    """A 'B.'-first label is an index fragment: R2
    rejects (matches_any_label but not
    matches_a_label) — R2 is unchanged by R3W."""
    html = ("<html><body>" + START_HEAD + _narratives(25)
            + END_HEAD + B_LABEL + _narratives(3)
            + "</body></html>")
    end = _candidate_record(html, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert "r2" in end["rejected_by"]
    assert end["r2"]["matches_a_label"] is False
    assert end["r2"]["matches_any_label"] is True


def test_in_anchor_candidate_rejected():
    """An in-anchor candidate is a table of contents
    link, never a heading: the existing classification
    rejects it before the label rule, and R1 measured
    directly also rejects it."""
    html = ("<html><body>" + START_HEAD + _narratives(25)
            + "<p><a href=\"#toc6\">Item 6. Directors, Senior "
            "Management and Employees</a></p>"
            + A_LABEL_END + _narratives(3) + "</body></html>")
    blocks, occurrences = _occurrences(html, END_MARKER)
    assert len(occurrences) == 1
    occurrence = occurrences[0]
    assert occurrence["in_anchor"] is True
    is_heading, reason, record = (
        fetch_29_1.classify_html_occurrence_29_1(
            blocks, occurrence, occurrences))
    assert is_heading is False
    assert record is None
    assert "inside an <a> element" in reason
    measured = fetch_29_1.evaluate_label_candidate_29_1(
        blocks, occurrence, occurrences)
    assert measured["r1"]["passed"] is False
    assert "r1" in measured["rejected_by"]


def test_anchor_target_mismatch_rejected_by_r6():
    """The table of contents link points at a different
    id than the candidate block's: R6 rejects, with
    both values recorded — R6 is unchanged by R3W."""
    html = ("<html><body>"
            "<p><a href=\"#elsewhere6\">Item 6. Directors, "
            "Senior Management and Employees 40</a></p>"
            + START_HEAD + _narratives(25)
            + END_HEAD + A_LABEL_END + _narratives(3)
            + "</body></html>")
    end = _candidate_record(html, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r6"]
    assert end["r6"]["anchor_fragments"] == ["elsewhere6"]
    assert end["r6"]["candidate_block_id"] == "toc6"
    assert end["r3w"]["passed"] is True


def test_long_and_sentence_labels_rejected_by_r2():
    """Label blocks over 160 characters, or carrying a
    sentence after the label's own period, are not
    labels: R2 rejects both — unchanged by R3W."""
    long_html = ("<html><body>" + START_HEAD + _narratives(25)
                 + END_HEAD
                 + "<p>A. Directors and Senior Management of "
                 "the Company and Its Consolidated Subsidiaries "
                 "Including the Members of the Supervisory "
                 "Board and the Board of Management and Other "
                 "Senior Officers of the Group</p>"
                 + _narratives(3) + "</body></html>")
    end = _candidate_record(long_html, END_MARKER, "toc6")
    assert end["rejected_by"] == ["r2"]
    assert end["r2"]["next_block_chars"] > 160
    sentence_html = ("<html><body>" + START_HEAD + _narratives(25)
                     + END_HEAD
                     + "<p>A. Directors and Senior Management. "
                     "The directors are listed below.</p>"
                     + _narratives(3) + "</body></html>")
    end = _candidate_record(sentence_html, END_MARKER, "toc6")
    assert end["rejected_by"] == ["r2"]
    assert end["r2"]["periods_after_label"] >= 1


def test_r6_vacuous_when_no_anchor_occurrence():
    """With no in-anchor occurrence of the marker
    anywhere, R6 is vacuous and the fact is recorded;
    the candidate is judged by R1/R2/R3W alone."""
    end = _end_candidate(_narratives(3))
    assert end["r6"]["vacuous"] is True
    assert end["r6"]["passed"] is True
    assert end["accepted"] is True


# --- The freeze: R4 and R5 span checks ----------------------

def test_genuine_shape_freezes_via_windowed_label_rule():
    """The genuine shape freezes through the new path:
    the flattened classifier and the 24.2 HTML reader
    both fail first, the successor locates both headings
    via the label rule, R4 passes (unchanged verifier),
    and R5 passes with the measured span recorded."""
    text, mda_text, record = _freeze_29_1(GENUINE_HTML)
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
    start_heading = record["html_29_1"]["start"]["heading"]
    end_heading = record["html_29_1"]["end"]["heading"]
    assert start_heading["via_label_rule"] is True
    assert end_heading["via_label_rule"] is True
    assert end_heading["label_rule"]["r3w"][
        "first_narrative_position"] == 1


def test_lead_fragment_shape_freezes():
    """The HMC shape freezes: the end candidate's label
    is followed by a 45-word lead fragment and then
    narrative prose; R3W accepts at position 2, R4/R5
    pass, and the span freezes via the label rule."""
    html = _end_shape_html(_p(45, 1) + _narratives(3))
    _text, mda_text, record = _freeze_29_1(html)
    assert record["status"] == "frozen"
    assert mda_text is not None
    end_heading = record["html_29_1"]["end"]["heading"]
    assert end_heading["via_label_rule"] is True
    r3w = end_heading["label_rule"]["r3w"]
    assert r3w["first_narrative_position"] == 2
    assert r3w["window_total_words"] == 169
    assert record["label_rule"]["r4"]["passed"] is True
    assert record["label_rule"]["r5"]["passed"] is True


def test_second_start_heading_rejected_by_r4():
    """A second start heading strictly inside the span:
    R4 (the unchanged verify_frozen_span) rejects the
    candidate span and the filer stays UNKNOWN."""
    _text, mda_text, record = _freeze_29_1(SECOND_HEADING_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert record["label_rule"]["r4"]["passed"] is False
    assert "R4 rejected" in record["reason"]
    assert "second heading occurrence" in record["reason"]


def test_locate_records_window_measurements():
    """The 29.1 diagnosis records every occurrence with
    its classification and the measured R3W record
    (window blocks, stopper, conditions) for
    label-mention candidates, so a non-location is
    auditable rule by rule."""
    text = _flatten(INDEX_HTML)
    heading, diagnosis = fetch_29_1.locate_html_heading_29_1(
        INDEX_HTML, text, START_MARKER, other_marker=END_MARKER)
    assert heading is None
    assert diagnosis["n_occurrences"] == 1
    entry = diagnosis["occurrences"][0]
    assert entry["classification"] == "mention"
    assert entry["label_rule"]["rejected_by"] == ["r3w"]
    r3w = entry["label_rule"]["r3w"]
    assert r3w["window_size"] == 1
    assert r3w["examined_blocks"][0]["words"] == 5
    assert r3w["examined_blocks"][1]["stopper"] is True
    assert entry["anchor_href"] is None


# --- The live fetch path, stubbed (no network) -------------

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
    monkeypatch.setattr(fetch_29_1.edgar, "fetch_submissions",
                        lambda cik, user_agent=None: submissions)
    monkeypatch.setattr(fetch_29_1.edgar, "_get_text",
                        lambda url, user_agent=None: html)


def test_fetch_filer_stubbed_lead_fragment_converts(monkeypatch):
    """End to end, stubbed: the HMC shape (lead fragment
    then narrative) converts via the windowed label
    rule — flattened and 24.2 HTML fail first, the 29.1
    path freezes, freeze_method records the label
    rule."""
    _stub_fetch(monkeypatch, _end_shape_html(_p(45, 1)
                                             + _narratives(3)))
    record, error = fetch_29_1.fetch_filer(
        fetch_29_1.TARGETS[1], "test-agent")
    assert error is None
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["freeze_method"] == (
        "html_structure_29_1_label_rule")
    assert record["mda"]["mda_chars"] >= 5000
    assert record["mda_text"] is not None
    assert record["guidance"] is not None


def test_fetch_filer_stubbed_index_stays_unknown(monkeypatch):
    """End to end, stubbed: the ASML back-index shape
    stays UNKNOWN through all three paths, with the
    measured R3W rejection in the fixture record (the
    negative-control shape)."""
    _stub_fetch(monkeypatch, INDEX_HTML,
                accession="0001628280-26-011378",
                document="asml-20251231.htm", filed="2026-02-25")
    record, error = fetch_29_1.fetch_filer(
        fetch_29_1.TARGETS[0], "test-agent")
    assert error is None
    assert record["mda"]["status"] == "unknown"
    assert record["mda"]["freeze_method"] == "unknown"
    assert "rejected by R3W" in record["mda"]["label_rule"]["start"]
    assert record["mda_text"] is None
    assert record["guidance"] is None


def test_fetch_filer_accession_mismatch_stops(monkeypatch):
    """A different document than the frozen fixture's
    accession stops the run for that filer: error, no
    record."""
    _stub_fetch(monkeypatch, GENUINE_HTML,
                accession="0001193125-27-000001")
    record, error = fetch_29_1.fetch_filer(
        fetch_29_1.TARGETS[1], "test-agent")
    assert record is None
    assert "STOP" in error
    assert "0001193125-26-274991" in error


# --- The frozen 29.1 fixtures ------------------------------

ASML_FIXTURE = (ROOT / "examples"
                / "annual-mda-asml-2026-12-13.json")
HMC_FIXTURE = (ROOT / "examples"
               / "annual-mda-hmc-2026-12-13.json")
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_asml_fixture_rejected_by_r3w_negative_control():
    """The live ASML re-judgement (accession
    0001628280-26-011378): both candidates pass R1/R2,
    R6 is vacuous, and R3W rejects both — the start
    window holds a 5-word stub and a 1-word digit-led
    page number (total 6) before the 'B.' stopper, the
    end window a 2-word stub and a 1-word page number
    (total 3). ASML does not freeze: the negative
    control holds. UNKNOWN, no span, no substitution."""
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
    assert ("Heading-plus-subsection-label rule with "
            "windowed R3 (29.1)") in mda["reason"]
    start_diag = mda["html_29_1"]["start"]["diagnosis"]
    assert start_diag["n_occurrences"] == 1
    start_cand = start_diag["occurrences"][0]
    assert start_cand["block_index"] == 36543
    assert start_cand["block_id"] is None
    lr = start_cand["label_rule"]
    assert lr["rejected_by"] == ["r3w"]
    assert lr["r1"]["passed"] is True
    assert lr["r2"]["next_block_text"] == "A. Operating Results"
    assert lr["r2"]["next_block_chars"] == 20
    assert lr["r6"]["vacuous"] is True
    r3w = lr["r3w"]
    assert r3w["passed"] is False
    assert r3w["window_size"] == 2
    assert r3w["window_total_words"] == 6
    assert r3w["first_narrative_position"] is None
    assert r3w["condition_i_narrative_present"] is False
    assert r3w["condition_iii_window_total"] is False
    assert r3w["window_blocks"][0]["words"] == 5
    assert r3w["window_blocks"][0]["is_fragment"] is True
    assert r3w["window_blocks"][1]["words"] == 1
    assert r3w["window_blocks"][1]["begins_with_digit"] is True
    assert r3w["stopper"]["block_index"] == 36547
    assert r3w["stopper"]["reasons"] == [
        "subsection-label-shaped"]
    assert lr["r3_28_1_reference"]["after_block_words"] == 5
    end_diag = mda["html_29_1"]["end"]["diagnosis"]
    end_cand = end_diag["occurrences"][0]
    assert end_cand["block_index"] == 36590
    lr_end = end_cand["label_rule"]
    assert lr_end["rejected_by"] == ["r3w"]
    assert lr_end["r3w"]["window_total_words"] == 3
    assert lr_end["r3w"]["window_blocks"][0]["words"] == 2
    assert lr_end["r3w"]["stopper"]["block_index"] == 36594
    assert mda["label_rule"]["r4"] is None
    assert mda["label_rule"]["r5"] is None


def test_hmc_fixture_converts_under_r3w():
    """The live HMC re-judgement (accession
    0001193125-26-274991): the end candidate passes R1,
    R2, R3W and R6 — its window holds the 45-word lead
    fragment, then 190- and 171-word narrative blocks
    (first narrative at position 2, window total 406)
    — and the span passes R4 and R5 (105,340 chars,
    103 narrative blocks). HMC freezes via the label
    rule; the §28.1 R3 reference (45 words, 1
    terminator) still rejects, recorded in the
    fixture."""
    record = _load(HMC_FIXTURE)["filers"][0]
    assert record["filing"]["accession_number"] == (
        "0001193125-26-274991")
    assert record["filing"]["document"] == "d116494d20f.htm"
    assert record["filing"]["filed"] == "2026-06-18"
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["freeze_method"] == "html_structure_29_1_label_rule"
    assert mda["mda_chars"] == 105340
    assert mda["start_span"] == [326237, 326281]
    assert mda["end_span"] == [431577, 431619]
    assert record["mda_text"] is not None
    assert len(record["mda_text"]) == 105340
    start_heading = mda["html_29_1"]["start"]["heading"]
    assert start_heading["block_id"] == "toc116494_15"
    assert start_heading["block_index"] == 1900
    assert start_heading["via_label_rule"] is False
    end_heading = mda["html_29_1"]["end"]["heading"]
    assert end_heading["block_id"] == "toc116494_21"
    assert end_heading["block_index"] == 2698
    assert end_heading["via_label_rule"] is True
    lr = end_heading["label_rule"]
    assert lr["accepted"] is True
    assert lr["rejected_by"] == []
    assert lr["r1"]["passed"] is True
    assert lr["r2"]["next_block_text"] == (
        "A. Directors and Senior Management")
    assert lr["r2"]["next_block_chars"] == 34
    assert lr["r6"]["passed"] is True
    assert lr["r6"]["anchor_fragments"] == ["toc116494_21"]
    r3w = lr["r3w"]
    assert r3w["passed"] is True
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 406
    assert r3w["first_narrative_position"] == 2
    assert r3w["first_narrative_block_index"] == 2701
    assert r3w["condition_i_narrative_present"] is True
    assert r3w["condition_ii_fragments_only"] is True
    assert r3w["condition_iii_window_total"] is True
    assert r3w["stopper"] is None
    lead, narr1, narr2 = r3w["window_blocks"]
    assert (lead["words"], lead["sentence_terminators"]) == (45, 1)
    assert lead["is_fragment"] is True
    assert lead["is_narrative"] is False
    assert (narr1["words"], narr1["sentence_terminators"]) == (190, 7)
    assert narr1["is_narrative"] is True
    assert (narr2["words"], narr2["sentence_terminators"]) == (171, 8)
    assert narr2["is_narrative"] is True
    assert lr["r3_28_1_reference"]["passed"] is False
    assert lr["r3_28_1_reference"]["after_block_words"] == 45
    assert mda["label_rule"]["r4"]["passed"] is True
    r5 = mda["label_rule"]["r5"]
    assert r5["passed"] is True
    assert r5["enforced"] is True
    assert r5["span_chars"] == 105340
    assert r5["n_narrative_blocks"] == 103
    assert r5["n_blocks_between"] == 797


def test_existing_fixtures_unchanged():
    """The 29.1 fixtures ADD to the tree: the published
    ASML/HMC fixtures (2026-12-08/11 and the 28.1
    2026-12-12 re-judgements) keep their UNKNOWN
    records and reasons."""
    for name in ("annual-mda-asml-2026-12-08.json",
                 "annual-mda-asml-2026-12-12.json",
                 "annual-mda-hmc-2026-12-11.json",
                 "annual-mda-hmc-2026-12-12.json"):
        record = _load(ROOT / "examples" / name)["filers"][0]
        assert record["mda"]["status"] == "unknown"
    hmc_28_1 = _load(ROOT / "examples"
                     / "annual-mda-hmc-2026-12-12.json")
    assert "rejected by R3" in (
        hmc_28_1["filers"][0]["mda"]["reason"])


# --- The 29.1 survey + the regression re-runs --------------

from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from scripts import survey_forecast_tables_26_2 as survey_26_2
from scripts import survey_forecast_tables_27_2 as survey_27_2
from scripts import survey_forecast_tables_28_1 as survey_28_1
from scripts import survey_forecast_tables_29_1 as survey_29_1
from toolkit import headlines
from toolkit import mda_body_read as body_mod
from toolkit import mda_figure_nonread_diagnostic as figure_diag_mod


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


def test_survey_hmc_surveyed_negative_asml_unknown():
    """The 29.1 survey: the Toyota control passes (4
    'Forecast' tokens, 5 Table A rows), HMC is surveyed
    with no tabular forecast (0 'Forecast' tokens, 0
    'outlook', 0 outlook-header tables), ASML is
    UNKNOWN with the measured R3W reason, outcome
    negative — guidance remains Toyota-only."""
    result = survey_29_1.run_survey(ROOT)
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert len(result["control"]["detection"][
        "labels_found"]) == 5
    assert result["surveyed"] == ["HMC"]
    assert sorted(result["unknown"]) == ["ASML"]
    assert result["outcome"] == "negative"
    assert result["second_filer"] is None
    hmc = result["per_filer"]["HMC"]
    assert hmc["passes"] is False
    assert hmc["mda_chars"] == 105340
    assert hmc["n_forecast_tokens"] == 0
    assert hmc["n_forecast_any_case"] == 0
    assert hmc["n_outlook_tokens"] == 0
    assert hmc["n_consolidated_statements"] == 2
    assert hmc["n_prose_guidance_figures"] == 0
    assert hmc["outlook_header"]["n_tables"] == 0
    assert "rejected by R3W" in result["unknown"]["ASML"]
    assert "window_total_words=6" in result["unknown"]["ASML"]


def test_survey_reruns_reproduce_published_records():
    """The regression gate (protocol §29.1 step 3): the
    20.1, 21.1, 23.2, 24.2, 26.2, 27.2 and 28.1 survey
    scopes reproduce the published records with 0
    mismatches — R3W changed only HMC's outcome."""
    published = _load(ROOT / "docs"
                      / "personas-team-eval-results.json")
    rerun_20_1 = survey_20_1.run_survey(
        ROOT,
        fixture_as_of={**survey_20_1.FIXTURE_AS_OF,
                       "MSFT": "2026-12-11"},
        protocol="docs/round-29-protocol.md §29.1")
    assert _survey_reproduction(
        rerun_20_1, published["round_24_2"]) == []
    rerun_21_1 = survey_21_1.run_survey(
        ROOT,
        fixture_as_of={**survey_21_1.FIXTURE_AS_OF,
                       "JPM": "2026-12-11", "PG": "2026-12-10"},
        protocol="docs/round-29-protocol.md §29.1")
    assert _survey_reproduction(
        rerun_21_1,
        published["round_24_2"]["survey_21_1"]) == []
    rerun_23_2 = survey_21_1.run_survey(
        ROOT,
        fixture_as_of={**survey_21_1.FIXTURE_AS_OF,
                       "JPM": "2026-12-10", "PG": "2026-12-10"},
        protocol="docs/round-29-protocol.md §29.1")
    assert _survey_reproduction(
        rerun_23_2, published["round_23_2"]) == []
    rerun_26_2 = survey_26_2.run_survey(
        ROOT, protocol="docs/round-29-protocol.md §29.1")
    assert _survey_reproduction(
        rerun_26_2, published["round_26_2"]) == []
    rerun_27_2 = survey_27_2.run_survey(
        ROOT, protocol="docs/round-29-protocol.md §29.1")
    assert _survey_reproduction(
        rerun_27_2, published["round_27_2"]) == []
    rerun_28_1 = survey_28_1.run_survey(
        ROOT, protocol="docs/round-29-protocol.md §29.1")
    assert _survey_reproduction(
        rerun_28_1, published["round_28_1"]) == []


# --- The body read: grows to 50 chunks ----------------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_29_1(direction=False):
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_29_1,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_29_1,
        expected_chunks=body_mod.EXPECTED_CHUNKS_29_1,
        protocol="docs/round-29-protocol.md §29.1",
        shortfall_note=body_mod.SHORTFALL_NOTE_29_1,
        direction_fallback=direction)


def test_body_read_29_1_grows_to_50_chunks():
    """The 29.1 body read covers 12 exhibits: 10 scored
    (HMC joins), 2 UNKNOWN (ASML, JPM), 50 chunks —
    figure 4/50, combined 42/50 with the direction
    fallback (41/50 under 18.1), lexicon 43/50,
    direction 21/50. HMC's five chunks are all full
    2000-char chunks with figure None and lexicon
    non-None on every chunk."""
    result = _body_read_29_1(direction=True)
    assert result["protocol"] == "docs/round-29-protocol.md §29.1"
    assert result["n_exhibits"] == 12
    assert result["complete"] is True
    assert result["outcome"] == "measured"
    assert result["n_scored"] == 10
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 50
    assert result["expected_chunks"] == 60
    assert result["chunks_shortfall"] == 10
    assert "ASML and JPM are UNKNOWN" in result[
        "shortfall_reason"]
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 42
    assert result["n_lexicon_non_none"] == 43
    assert result["n_direction_non_none"] == 21
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    assert per["ASML"]["status"] == "unknown"
    assert per["ASML"]["n_chunks"] == 0
    assert "rejected by R3W" in per["ASML"]["reason"]
    assert per["ASML"]["accession_number"] == (
        "0001628280-26-011378")
    assert per["HMC"]["status"] == "scored"
    assert per["HMC"]["n_chunks"] == 5
    assert per["HMC"]["accession_number"] == (
        "0001193125-26-274991")
    for chunk in per["HMC"]["chunks"]:
        assert chunk["chunk_length"] == 2000
        assert chunk["score_figure"] is None
        assert chunk["score_lexicon_negation"] is not None
        assert chunk["combined_score"] is not None
    default = _body_read_29_1()
    assert default["n_combined_non_none"] == 41
    assert "n_direction_non_none" not in default


def test_body_read_28_1_scope_still_45_chunks():
    """The 28.1 scope is unchanged by this extension:
    12 exhibits, 9 scored, 45 chunks, figure 4/45,
    combined 37/45 with direction, lexicon 38/45,
    direction 20/45."""
    result = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_28_1,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_28_1,
        expected_chunks=body_mod.EXPECTED_CHUNKS_28_1,
        protocol="docs/round-28-protocol.md §28.1",
        shortfall_note=body_mod.SHORTFALL_NOTE_28_1,
        direction_fallback=True)
    assert result["n_exhibits"] == 12
    assert result["n_chunks"] == 45
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 37
    assert result["n_lexicon_non_none"] == 38
    assert result["n_direction_non_none"] == 20


def test_frozen_reeval_zero_mismatches_all_scopes():
    """The frozen re-eval: the 22.3 rates over the same
    30 chunks, 23.2 over 35, 24.2 over 40 and 26.2
    over 45 reproduce chunk-by-chunk with 0
    mismatches; the 29.1 default read against the
    published 26.2 body passes with 0 mismatches and
    exactly HMC's 5 new chunks."""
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
    gate_29_1 = figure_diag_mod.check_reproduction(
        _body_read_29_1(), published_26_2)
    assert gate_29_1["passed"] is True
    assert gate_29_1["n_mismatches"] == 0
    assert gate_29_1["n_new_chunks"] == 5


def test_no_email_address_in_results():
    """The EDGAR contact email appears in no result: the
    survey, the body read and both 29.1 fixtures carry
    no email address."""
    survey = survey_29_1.run_survey(ROOT)
    assert "@" not in json.dumps(survey)
    assert not EMAIL_RE.search(json.dumps(survey))
    body = _body_read_29_1(direction=True)
    assert "@" not in json.dumps(body)
    for fixture in (ASML_FIXTURE, HMC_FIXTURE):
        text = Path(fixture).read_text(encoding="utf-8")
        assert not EMAIL_RE.search(text)


# --- The eval verdict -------------------------------------------

def test_eval_round_29_1_verdict_and_earlier_verdicts(personas_team_eval):
    """The eval record: round_29_1 verdict win, outcome
    negative, rule encoded with no tuning, the ASML
    negative control held, HMC converted with the
    published window measurements, regression gates
    passed with 0 mismatches, body 50 chunks — and the
    earlier round verdicts unchanged."""
    # Round 30.1 EVAL-DEDUP: the full evaluation runs once per
    # pytest process in tests/conftest.py; assertions unchanged.
    code, result = personas_team_eval
    assert code == 0
    r = result["round_29_1"]
    assert r["verdict"] == "win"
    assert r["outcome"] == "negative"
    assert r["accepted_unknown"] is False
    assert r["control_passes"] is True
    assert r["surveyed"] == ["HMC"]
    assert sorted(r["unknown"]) == ["ASML"]
    assert r["second_filer"] is None
    assert r["rule"]["encoded"] is True
    assert r["rule"]["sony_fallback_run"] is False
    assert r["rule"]["negative_control_asml_frozen"] is False
    assert r["rule"]["thresholds_tuned_after_inspection"] is False
    assert r["rule"]["thresholds"] == {
        "window_max_blocks": 3,
        "fragment_min_words": 5,
        "window_min_total_words": 100,
        "narrative_min_words": 50,
        "narrative_min_terminators": 2,
        "label_max_chars": 160,
        "span_min_chars": 5000,
        "span_min_narrative_blocks": 20,
    }
    assert r["filer_counts"]["filers_in_scope_including_toyota"] == 15
    assert r["filer_counts"]["n_surveyed"] == 10
    assert r["filer_counts"]["n_unknown"] == 4
    assert r["filer_counts"]["converted_by_rule"] == ["HMC"]
    assert r["survey_reproduction"]["passed"] is True
    assert r["survey_reproduction"]["n_mismatches"] == 0
    for scope in ("round_20_1", "round_21_1", "round_23_2",
                  "round_24_2", "round_26_2", "round_27_2",
                  "round_28_1"):
        assert r["survey_reproduction"][scope]["passed"] is True
        assert r["survey_reproduction"][scope][
            "n_mismatches"] == 0
    assert r["frozen_reeval"]["passed"] is True
    assert r["frozen_reeval"]["n_mismatches"] == 0
    assert r["frozen_reeval"][
        "round_29_1_vs_published_26_2"]["n_new_chunks"] == 5
    assert r["body"]["n_chunks"] == 50
    assert r["body"]["n_figure_non_none"] == 4
    assert r["body"]["n_combined_non_none"] == 42
    assert r["body"]["n_lexicon_non_none"] == 43
    assert r["body"]["n_direction_non_none"] == 21
    assert r["body_18_1_counts"]["n_combined_non_none"] == 41
    hmc_cand = r["diagnoses"]["HMC"]["label_candidates"][
        "end"][0]
    assert hmc_cand["label_rule"]["accepted"] is True
    assert hmc_cand["label_rule"]["r3w"][
        "window_total_words"] == 406
    assert hmc_cand["label_rule"]["r3w"][
        "first_narrative_position"] == 2
    assert r["diagnoses"]["HMC"]["status"] == "frozen"
    assert r["diagnoses"]["HMC"]["mda_chars"] == 105340
    asml_cand = r["diagnoses"]["ASML"]["label_candidates"][
        "start"][0]
    assert asml_cand["label_rule"]["rejected_by"] == ["r3w"]
    assert asml_cand["label_rule"]["r3w"][
        "window_total_words"] == 6
    assert r["diagnoses"]["ASML"]["status"] == "unknown"
    # Earlier verdicts unchanged (24.2 is published
    # "partial": MSFT converted, JPM did not).
    assert result["round_28_1"]["verdict"] == "win"
    assert result["round_27_2"]["verdict"] == "win"
    assert result["round_26_2"]["verdict"] == "win"
    assert result["round_24_2"]["verdict"] == "partial"
    assert result["round_20_1"]["verdict"] == "win"
    assert result["round_21_1"]["verdict"] == "win"
