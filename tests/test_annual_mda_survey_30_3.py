"""Tests for the Round 30.3 Sony exhibit (protocol
§30.3).

Sony Group Corporation (SONY), named in §28.1's
fallback and §29.1's and uninspected until now, is
attempted under the established rules unchanged:
ticker, CIK and form resolved from the EDGAR ticker
table and submissions index only; the Item 5 section
frozen by the flattened classifier first, HTML
structure second, the heading-plus-subsection-label
path with R3W third (R1/R2/R4/R5/R6 and the R3W
constants 3 blocks / 5 words / 100 words / 50–2
exactly as registered in §29.1; nothing re-tuned for
Sony). The live attempt (CIK 313838, Form 20-F
accession 0001193125-26-274893, fetched 2026-12-14)
does not freeze: the Item 5 start heading is located
(block 1098, flat 342865-342909) but the Item 6 end
candidate (block 1634, no id) is rejected by R2 (the
next block is a bare 'A.', 2 chars, with the label
text in the following block), R3W (window blocks of
4, 59 and 3 words — no narrative block under the
50/2 definition, window total 66) and R6 (contents
fragment 'txa28719_20' against a candidate block
with no id). No end boundary exists, so Sony is
UNKNOWN with the complete mechanical reason in its
fixture — a valid documented outcome; no Item 8
substitution. The survey records SONY UNKNOWN
(outcome all_unknown) with the Toyota control
passing; no shape-rules or parse commits exist. The
body read extends to 13 exhibits and stays at 50
chunks (Sony contributes none). Scope becomes 16
filers including Toyota: 10 surveyed, 5 UNKNOWN.
Only Sony's outcome may change.

No network anywhere: every test reads synthetic HTML,
stubbed fetch functions, or the committed fixtures.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_27_2 as fetch_27_2
from scripts import fetch_annual_mda_29_1 as fetch_29_1
from scripts import fetch_annual_mda_30_3 as fetch_30_3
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
A_LABEL_END = "<p>A. Directors and Senior Management</p>"
B_LABEL = "<p>B. Compensation</p>"

# The Sony shape: the Item 5 start freezes by the
# existing path (body prose follows it); the Item 6 end
# candidate's label is split across blocks — a bare
# 'A.' block, then the label text in its own block —
# followed by a 59-word, one-terminator lead and a
# 3-word block. The contents link points at an id the
# candidate block does not carry.
SONY_SHAPE_HTML = (
    "<html><body>"
    "<p><a href=\"#txa20\">Item 6. Directors, Senior "
    "Management and Employees 40</a></p>"
    + START_HEAD
    + _narratives(25)
    + END_HEAD
    + "<p>A.</p>"
    + "<p>Directors and Senior Management</p>"
    + _p(59, 1)
    + "<p>Board of Directors</p>"
    + _narratives(3)
    + "</body></html>")

# The genuine shape (29.1 accept parity): both headings
# carry one-block 'A.' labels followed by narrative
# prose, contents links point at the heading ids.
GENUINE_HTML = (
    "<html><body>"
    "<p><a href=\"#toc5\">Item 5. Operating and Financial "
    "Review and Prospects 12</a></p>"
    "<p><a href=\"#toc6\">Item 6. Directors, Senior "
    "Management and Employees 40</a></p>"
    + START_HEAD + "<p>A. Operating Results</p>"
    + _narratives(25)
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


def _freeze_30_3(html):
    """The full freeze procedure on synthetic HTML:
    flattened first, HTML second (27.2), the windowed
    heading-plus-label path third (30.3 recording)."""
    text = _flatten(html)
    mda_text, record = fetch_20_1.extract_mda(text, "20-F")
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    if record["status"] != "frozen":
        mda_text, record, _ = fetch_27_2.freeze_from_html(
            text, record, html, form="20-F")
    if record["status"] != "frozen":
        mda_text, record, _ = fetch_30_3.freeze_from_html_30_3(
            text, record, html, form="20-F")
    return text, mda_text, record


# --- Constants and machinery reuse --------------------------

def test_constants_are_the_29_1_ones_unchanged():
    """The 30.3 constants are the §29.1 ones, reused
    verbatim — nothing re-tuned for Sony."""
    assert fetch_30_3.WINDOW_MAX_BLOCKS == 3
    assert fetch_30_3.FRAGMENT_MIN_WORDS == 5
    assert fetch_30_3.WINDOW_MIN_TOTAL_WORDS == 100
    assert fetch_30_3.NARRATIVE_MIN_WORDS == 50
    assert fetch_30_3.NARRATIVE_MIN_TERMINATORS == 2
    assert fetch_30_3.SPAN_MIN_CHARS == fetch_29_1.SPAN_MIN_CHARS
    assert (fetch_30_3.SPAN_MIN_NARRATIVE_BLOCKS
            == fetch_29_1.SPAN_MIN_NARRATIVE_BLOCKS)
    assert fetch_30_3.TICKER == "SONY"
    assert fetch_30_3.EXPECTED_FORM == "20-F"


# --- The Sony shape: split label, one-terminator lead ------

def test_sony_shape_rejected_by_r2_r3w_r6():
    """The Sony end-candidate shape: R1 passes (the
    marker ends its block, outside any anchor); R2
    rejects (the next block is a bare 'A.', 2 chars —
    the label text sits in the following block); R3W
    rejects (window blocks of 4, 59 and 3 words — the
    59-word lead carries 1 terminator, so no narrative
    block; window total 66); R6 rejects (the contents
    fragment 'txa20' does not equal the candidate
    block's id 'toc6')."""
    end = _candidate_record(SONY_SHAPE_HTML, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert end["rejected_by"] == ["r2", "r3w", "r6"]
    assert end["r1"]["passed"] is True
    assert end["r2"]["next_block_text"] == "A."
    assert end["r2"]["next_block_chars"] == 2
    assert end["r2"]["matches_a_label"] is False
    assert end["r2"]["matches_any_label"] is False
    r3w = end["r3w"]
    assert r3w["passed"] is False
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 66
    assert r3w["first_narrative_position"] is None
    assert r3w["condition_i_narrative_present"] is False
    assert r3w["condition_iii_window_total"] is False
    assert r3w["stopper"] is None
    label_text, lead, stub = r3w["window_blocks"]
    assert (label_text["words"],
            label_text["sentence_terminators"]) == (4, 0)
    assert label_text["is_fragment"] is False
    assert (lead["words"], lead["sentence_terminators"]) == (59, 1)
    assert lead["is_narrative"] is False
    assert lead["is_fragment"] is True
    assert (stub["words"], stub["sentence_terminators"]) == (3, 0)
    assert stub["is_fragment"] is False
    assert end["r6"]["passed"] is False
    assert end["r6"]["vacuous"] is False
    assert end["r6"]["anchor_fragments"] == ["txa20"]
    assert end["r6"]["candidate_block_id"] == "toc6"
    assert end["r3_28_1_reference"]["passed"] is False
    assert end["r3_28_1_reference"]["after_block_words"] == 4


def test_sony_shape_stays_unknown_through_freeze():
    """The Sony shape through the full freeze procedure:
    the Item 5 start heading is located, the Item 6
    end candidate is rejected by R2, R3W and R6, no
    end boundary exists, and the filer stays UNKNOWN
    with the measured reason — no span, no
    substitution."""
    _text, mda_text, record = _freeze_30_3(SONY_SHAPE_HTML)
    assert record["status"] == "unknown"
    assert mda_text is None
    assert record["mda_chars"] == 0
    assert ("Heading-plus-subsection-label rule with "
            "windowed R3 (29.1 machinery, applied "
            "under 30.3)") in record["reason"]
    assert "rejected by R2, R3W, R6" in record["label_rule"]["end"]
    assert "window_total_words=66" in record["label_rule"]["end"]
    assert record["label_rule"]["r4"] is None
    assert record["label_rule"]["r5"] is None
    start_heading = record["html_30_3"]["start"]["heading"]
    assert start_heading is not None
    assert record["html_30_3"]["end"]["heading"] is None


def test_split_label_alone_rejects_by_r2():
    """The split label alone (bare 'A.' block, label
    text in the next block) rejects by R2 even when
    narrative prose follows and the anchor is
    consistent: R2's one-block label shape is the
    registered rule, unchanged."""
    html = ("<html><body>" + START_HEAD + _narratives(25)
            + END_HEAD + "<p>A.</p>"
            + "<p>Directors and Senior Management</p>"
            + _narratives(3) + "</body></html>")
    end = _candidate_record(html, END_MARKER, "toc6")
    assert end["accepted"] is False
    assert "r2" in end["rejected_by"]
    assert end["r2"]["next_block_text"] == "A."


def test_one_terminator_lead_is_not_narrative():
    """A 59-word, one-terminator lead block is an
    opening fragment, not narrative prose: with a
    one-block label and narrative blocks after the
    lead, R3W accepts at position 2 (the HMC shape) —
    the Sony rejection comes from the window's whole
    measured content, not from the lead alone."""
    html = ("<html><body>" + START_HEAD + _narratives(25)
            + END_HEAD + A_LABEL_END + _p(59, 1)
            + _narratives(2) + "</body></html>")
    end = _candidate_record(html, END_MARKER, "toc6")
    assert end["accepted"] is True
    r3w = end["r3w"]
    assert r3w["first_narrative_position"] == 2
    assert r3w["window_blocks"][0]["is_narrative"] is False
    assert r3w["window_blocks"][0]["is_fragment"] is True


def test_genuine_shape_freezes_via_30_3_path():
    """The genuine shape freezes through the 30.3
    recording of the 29.1 path: both headings via the
    label rule, R4 passes (unchanged verifier), R5
    passes with the measured span recorded."""
    text, mda_text, record = _freeze_30_3(GENUINE_HTML)
    assert record["status"] == "frozen"
    assert record["mda_chars"] >= 5000
    assert mda_text == text[record["start_span"][0]:
                             record["end_span"][0]]
    assert record["label_rule"]["r4"]["passed"] is True
    r5 = record["label_rule"]["r5"]
    assert r5["passed"] is True
    assert r5["enforced"] is True
    assert r5["n_narrative_blocks"] == 25
    start_heading = record["html_30_3"]["start"]["heading"]
    end_heading = record["html_30_3"]["end"]["heading"]
    assert start_heading["via_label_rule"] is True
    assert end_heading["via_label_rule"] is True


def test_locate_records_window_measurements():
    """The 30.3 diagnosis records every occurrence with
    its classification and the measured R3W record
    for the label-mention candidate, so the
    non-location is auditable rule by rule."""
    text = _flatten(SONY_SHAPE_HTML)
    heading, diagnosis = fetch_29_1.locate_html_heading_29_1(
        SONY_SHAPE_HTML, text, END_MARKER, other_marker=START_MARKER)
    assert heading is None
    candidates = [e for e in diagnosis["occurrences"]
                  if e.get("label_rule")]
    assert len(candidates) == 1
    entry = candidates[0]
    assert entry["classification"] == "mention"
    assert entry["label_rule"]["rejected_by"] == ["r2", "r3w", "r6"]
    assert entry["label_rule"]["r3w"]["window_total_words"] == 66


# --- Resolution and the live fetch path, stubbed -----------

def _stub_edgar(monkeypatch, html, cik=313838,
                accession="0001193125-26-274893",
                document="d28719d20f.htm", filed="2026-06-18"):
    """Stub the EDGAR ticker table, submissions index
    and document fetch so fetch_sony runs end to end
    without network. The index carries a newer 6-K
    before the annual 20-F, so the most-recent
    selection is exercised."""
    submissions = {
        "name": "Sony Group Corp",
        "tickers": ["SONY", "SNEJF"],
        "filings": {"recent": {
            "form": ["6-K", "20-F"],
            "accessionNumber": ["0001193125-26-999999",
                                accession],
            "filingDate": ["2026-12-10", filed],
            "primaryDocument": ["d999999d6k.htm", document],
        }}}
    monkeypatch.setattr(fetch_30_3.edgar, "ticker_to_cik",
                        lambda ticker, user_agent=None: cik)
    monkeypatch.setattr(fetch_30_3.edgar, "fetch_submissions",
                        lambda cik_, user_agent=None: submissions)
    monkeypatch.setattr(fetch_30_3.edgar, "_get_text",
                        lambda url, user_agent=None: html)


def test_fetch_sony_stubbed_sony_shape_stays_unknown(monkeypatch):
    """End to end, stubbed: resolution records the
    CIK and the most recent 20-F; the Sony shape
    stays UNKNOWN through all three paths, with the
    measured R2/R3W/R6 rejection in the fixture
    record."""
    _stub_edgar(monkeypatch, SONY_SHAPE_HTML)
    record, error = fetch_30_3.fetch_sony("test-agent")
    assert error is None
    assert record["resolution"]["cik"] == 313838
    assert record["resolution"]["filing"][
        "accession_number"] == "0001193125-26-274893"
    assert record["filing"]["form"] == "20-F"
    assert record["mda"]["status"] == "unknown"
    assert record["mda"]["freeze_method"] == "unknown"
    assert "rejected by R2, R3W, R6" in (
        record["mda"]["label_rule"]["end"])
    assert record["mda_text"] is None
    assert record["guidance"] is None


def test_fetch_sony_stubbed_genuine_freezes(monkeypatch):
    """End to end, stubbed: the genuine shape freezes
    via the label rule under the 30.3 recording."""
    _stub_edgar(monkeypatch, GENUINE_HTML)
    record, error = fetch_30_3.fetch_sony("test-agent")
    assert error is None
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["freeze_method"] == (
        "html_structure_30_3_label_rule")
    assert record["mda"]["mda_chars"] >= 5000
    assert record["guidance"] is not None


def test_fetch_sony_no_annual_filing_is_documented_non_attempt(
        monkeypatch):
    """No 20-F in the submissions index: the item
    records the documented non-attempt with the
    resolution evidence and stops — no substitute
    filer."""
    submissions = {
        "name": "Sony Group Corp",
        "tickers": ["SONY"],
        "filings": {"recent": {
            "form": ["6-K"],
            "accessionNumber": ["0001193125-26-999999"],
            "filingDate": ["2026-12-10"],
            "primaryDocument": ["d999999d6k.htm"],
        }}}
    monkeypatch.setattr(fetch_30_3.edgar, "ticker_to_cik",
                        lambda ticker, user_agent=None: 313838)
    monkeypatch.setattr(fetch_30_3.edgar, "fetch_submissions",
                        lambda cik_, user_agent=None: submissions)
    record, error = fetch_30_3.fetch_sony("test-agent")
    assert record is None
    assert "documented non-attempt" in error
    assert "no 20-F" in error
    assert "313838" in error


def test_resolve_sony_records_evidence(monkeypatch):
    """Resolution records the registrant name, tickers
    and the most recent annual filing from the
    submissions index."""
    _stub_edgar(monkeypatch, GENUINE_HTML)
    resolution, error = fetch_30_3.resolve_sony("test-agent")
    assert error is None
    assert resolution["cik"] == 313838
    assert resolution["registrant_name"] == "Sony Group Corp"
    assert resolution["tickers"] == ["SONY", "SNEJF"]
    assert resolution["filing"]["document"] == "d28719d20f.htm"
    assert resolution["filing"]["filed"] == "2026-06-18"


# --- The frozen 30.3 fixture --------------------------------

SONY_FIXTURE = (ROOT / "examples"
                / "annual-mda-sony-2026-12-14.json")
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_sony_fixture_unknown_with_measured_reason():
    """The live Sony attempt (CIK 313838, accession
    0001193125-26-274893): the Item 5 start heading
    is located (block 1098, flat 342865-342909, 5
    start occurrences); the Item 6 end candidate
    (block 1634, no id, 8 end occurrences) passes R1
    and is rejected by R2 (next block 'A.', 2
    chars), R3W (window 4/59/3 words, no narrative
    block, total 66) and R6 (fragment 'txa28719_20'
    against candidate id None). UNKNOWN, no span, no
    substitution."""
    record = _load(SONY_FIXTURE)["filers"][0]
    assert record["ticker"] == "SONY"
    assert record["resolution"]["cik"] == 313838
    assert record["resolution"]["registrant_name"] == (
        "Sony Group Corp")
    assert record["filing"]["form"] == "20-F"
    assert record["filing"]["accession_number"] == (
        "0001193125-26-274893")
    assert record["filing"]["document"] == "d28719d20f.htm"
    assert record["filing"]["filed"] == "2026-06-18"
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert mda["freeze_method"] == "unknown"
    assert mda["mda_chars"] == 0
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert ("Heading-plus-subsection-label rule with "
            "windowed R3 (29.1 machinery, applied "
            "under 30.3)") in mda["reason"]
    start_diag = mda["html_30_3"]["start"]["diagnosis"]
    assert start_diag["n_occurrences"] == 5
    assert start_diag["provenance_matches_pipeline"] is True
    start_heading = mda["html_30_3"]["start"]["heading"]
    assert start_heading["block_index"] == 1098
    assert start_heading["block_id"] is None
    assert start_heading["flat_span"] == [342865, 342909]
    assert start_heading["via_label_rule"] is False
    end_diag = mda["html_30_3"]["end"]["diagnosis"]
    assert end_diag["n_occurrences"] == 8
    assert mda["html_30_3"]["end"]["heading"] is None
    candidates = [e for e in end_diag["occurrences"]
                  if e.get("label_rule")]
    assert len(candidates) == 1
    cand = candidates[0]
    assert cand["block_index"] == 1634
    assert cand["block_id"] is None
    lr = cand["label_rule"]
    assert lr["rejected_by"] == ["r2", "r3w", "r6"]
    assert lr["r1"]["passed"] is True
    assert lr["r1"]["in_anchor"] is False
    assert lr["r1"]["marker_ends_block"] is True
    assert lr["r2"]["passed"] is False
    assert lr["r2"]["next_block_text"] == "A."
    assert lr["r2"]["next_block_chars"] == 2
    assert lr["r2"]["matches_a_label"] is False
    r3w = lr["r3w"]
    assert r3w["passed"] is False
    assert r3w["window_size"] == 3
    assert r3w["window_total_words"] == 66
    assert r3w["first_narrative_position"] is None
    assert r3w["condition_i_narrative_present"] is False
    assert r3w["condition_ii_fragments_only"] is False
    assert r3w["condition_iii_window_total"] is False
    assert r3w["stopper"] is None
    label_text, lead, stub = r3w["window_blocks"]
    assert label_text["block_index"] == 1636
    assert (label_text["words"],
            label_text["sentence_terminators"]) == (4, 0)
    assert label_text["is_fragment"] is False
    assert lead["block_index"] == 1637
    assert (lead["words"], lead["sentence_terminators"]) == (59, 1)
    assert lead["is_narrative"] is False
    assert lead["is_fragment"] is True
    assert stub["block_index"] == 1638
    assert (stub["words"], stub["sentence_terminators"]) == (3, 0)
    assert lr["r6"]["passed"] is False
    assert lr["r6"]["vacuous"] is False
    assert lr["r6"]["anchor_fragments"] == ["txa28719_20"]
    assert lr["r6"]["candidate_block_id"] is None
    assert lr["r3_28_1_reference"]["passed"] is False
    assert lr["r3_28_1_reference"]["after_block_words"] == 4
    assert mda["label_rule"]["r4"] is None
    assert mda["label_rule"]["r5"] is None
    assert len(mda["start_occurrences"]) == 5
    assert len(mda["end_occurrences"]) == 8


def test_no_email_address_in_fixture():
    """The EDGAR contact email appears in no committed
    file: the Sony fixture carries no email address
    (the secrets gate's pattern)."""
    raw = SONY_FIXTURE.read_text(encoding="utf-8")
    assert EMAIL_RE.search(raw) is None


# --- The 30.3 survey + the regression re-runs ---------------

from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from scripts import survey_forecast_tables_26_2 as survey_26_2
from scripts import survey_forecast_tables_27_2 as survey_27_2
from scripts import survey_forecast_tables_28_1 as survey_28_1
from scripts import survey_forecast_tables_29_1 as survey_29_1
from scripts import survey_forecast_tables_30_3 as survey_30_3
from toolkit import headlines
from toolkit import mda_body_read as body_mod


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


def test_survey_sony_unknown_control_passes():
    """The 30.3 survey: the Toyota control passes (4
    'Forecast' tokens, 5 Table A rows), SONY is
    UNKNOWN with the measured R2/R3W/R6 reason,
    outcome all_unknown — guidance remains
    Toyota-only, no shape-rules or parse commits."""
    result = survey_30_3.run_survey(ROOT)
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert len(result["control"]["detection"][
        "labels_found"]) == 5
    assert result["surveyed"] == []
    assert sorted(result["unknown"]) == ["SONY"]
    assert result["outcome"] == "all_unknown"
    assert result["second_filer"] is None
    assert "rejected by R2, R3W, R6" in result["unknown"]["SONY"]
    assert "window_total_words=66" in result["unknown"]["SONY"]
    assert "342865" in result["reason"]


def test_no_email_address_in_results():
    """The survey result carries no email address."""
    result = survey_30_3.run_survey(ROOT)
    assert EMAIL_RE.search(json.dumps(result)) is None


def test_survey_reruns_reproduce_published_records():
    """The regression gate (protocol §30.3 step 4):
    the 20.1, 21.1, 23.2, 24.2, 26.2, 27.2, 28.1 and
    29.1 survey scopes reproduce the published
    records with 0 mismatches — this item changed
    only Sony's outcome."""
    published = _load(ROOT / "docs"
                      / "personas-team-eval-results.json")
    rerun_20_1 = survey_20_1.run_survey(
        ROOT,
        fixture_as_of={**survey_20_1.FIXTURE_AS_OF,
                       "MSFT": "2026-12-11"},
        protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_20_1, published["round_24_2"]) == []
    rerun_21_1 = survey_21_1.run_survey(
        ROOT,
        fixture_as_of={**survey_21_1.FIXTURE_AS_OF,
                       "JPM": "2026-12-11", "PG": "2026-12-10"},
        protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_21_1,
        published["round_24_2"]["survey_21_1"]) == []
    rerun_23_2 = survey_21_1.run_survey(
        ROOT,
        fixture_as_of={**survey_21_1.FIXTURE_AS_OF,
                       "JPM": "2026-12-10", "PG": "2026-12-10"},
        protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_23_2, published["round_23_2"]) == []
    rerun_26_2 = survey_26_2.run_survey(
        ROOT, protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_26_2, published["round_26_2"]) == []
    rerun_27_2 = survey_27_2.run_survey(
        ROOT, protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_27_2, published["round_27_2"]) == []
    rerun_28_1 = survey_28_1.run_survey(
        ROOT, protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_28_1, published["round_28_1"]) == []
    rerun_29_1 = survey_29_1.run_survey(
        ROOT, protocol="docs/round-30-protocol.md §30.3")
    assert _survey_reproduction(
        rerun_29_1, published["round_29_1"]) == []


# --- The body read: 13 exhibits, still 50 chunks ------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_30_3(direction=False):
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_30_3,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_30_3,
        expected_chunks=body_mod.EXPECTED_CHUNKS_30_3,
        protocol="docs/round-30-protocol.md §30.3",
        shortfall_note=body_mod.SHORTFALL_NOTE_30_3,
        direction_fallback=direction)


def test_body_read_30_3_stays_at_50_chunks():
    """The 30.3 body read covers 13 exhibits: 10
    scored, 3 UNKNOWN (ASML, JPM, SONY), 50 chunks —
    figure 4/50, combined 42/50 with the direction
    fallback (41/50 under 18.1), lexicon 43/50,
    direction 21/50. Sony contributes no chunks
    (the read extends by five only if frozen)."""
    result = _body_read_30_3(direction=True)
    assert result["protocol"] == "docs/round-30-protocol.md §30.3"
    assert result["n_exhibits"] == 13
    assert result["complete"] is True
    assert result["outcome"] == "measured"
    assert result["n_scored"] == 10
    assert result["n_unknown"] == 3
    assert result["n_chunks"] == 50
    assert result["expected_chunks"] == 65
    assert result["chunks_shortfall"] == 15
    assert "ASML, JPM and SONY are UNKNOWN" in result[
        "shortfall_reason"]
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 42
    assert result["n_lexicon_non_none"] == 43
    assert result["n_direction_non_none"] == 21
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    assert per["SONY"]["status"] == "unknown"
    assert per["SONY"]["n_chunks"] == 0
    assert "rejected by R2, R3W, R6" in per["SONY"]["reason"]
    assert per["SONY"]["accession_number"] == (
        "0001193125-26-274893")
    assert per["HMC"]["status"] == "scored"
    assert per["HMC"]["n_chunks"] == 5
    default = _body_read_30_3()
    assert default["n_combined_non_none"] == 41
    assert "n_direction_non_none" not in default


def test_body_read_29_1_scope_still_50_chunks():
    """The 29.1 scope is unchanged by this extension:
    12 exhibits, 10 scored, 50 chunks, figure 4/50,
    combined 42/50 with direction, lexicon 43/50,
    direction 21/50."""
    result = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_29_1,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_29_1,
        expected_chunks=body_mod.EXPECTED_CHUNKS_29_1,
        protocol="docs/round-29-protocol.md §29.1",
        shortfall_note=body_mod.SHORTFALL_NOTE_29_1,
        direction_fallback=True)
    assert result["n_exhibits"] == 12
    assert result["n_chunks"] == 50
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 42
    assert result["n_lexicon_non_none"] == 43
    assert result["n_direction_non_none"] == 21


def test_eval_round_30_3_published():
    """The regenerated eval JSON carries the 30.3
    verdict: win, outcome all_unknown, 16 filers in
    scope (10 surveyed, 5 UNKNOWN), survey
    reproduction and frozen re-eval at 0 mismatches,
    body 50 chunks."""
    published = _load(ROOT / "docs"
                      / "personas-team-eval-results.json")
    r30 = published["round_30_3"]
    assert r30["verdict"] == "win"
    assert r30["outcome"] == "all_unknown"
    assert r30["accepted_unknown"] is True
    assert r30["control_passes"] is True
    assert r30["surveyed"] == []
    assert sorted(r30["unknown"]) == ["SONY"]
    counts = r30["filer_counts"]
    assert counts["filers_in_scope_including_toyota"] == 16
    assert counts["n_surveyed"] == 10
    assert counts["n_unknown"] == 5
    assert counts["unknown"] == ["ASML", "JNJ", "JPM", "XOM", "SONY"]
    assert r30["survey_reproduction"]["passed"] is True
    assert r30["survey_reproduction"]["n_mismatches"] == 0
    assert r30["frozen_reeval"]["passed"] is True
    assert r30["frozen_reeval"]["n_mismatches"] == 0
    assert r30["body"]["n_chunks"] == 50
    assert r30["body"]["n_exhibits"] == 13
    assert r30["body"]["n_figure_non_none"] == 4
    assert r30["body"]["n_combined_non_none"] == 42
    assert r30["body"]["n_lexicon_non_none"] == 43
    assert r30["body"]["n_direction_non_none"] == 21
    diag = r30["diagnoses"]["SONY"]
    assert diag["cik"] == 313838
    assert diag["status"] == "unknown"
    assert diag["accession_number"] == "0001193125-26-274893"
    assert r30["rule"]["thresholds_tuned_after_inspection"] is False
    assert r30["rule"]["substitute_filer_chosen"] is False
    assert EMAIL_RE.search(json.dumps(r30)) is None
