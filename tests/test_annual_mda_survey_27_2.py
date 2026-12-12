"""Tests for the Round 27.2 guidance-beyond-Toyota exhibit:
Honda Motor (HMC) MD&A (protocol §27.2).

Guidance remains Toyota-only. With the Round 27 audit
correction, the scope before this exhibit is 14 filers
including Toyota: 9 annual MD&As surveyed (AAPL, MSFT, SAP,
AMZN, GOOGL, META, NVDA, PG, NFLX), 4 UNKNOWN (ASML, JNJ,
JPM, XOM), and the Toyota control — not the 15 earlier
Round 26 material stated. The filer is named in the
protocol BEFORE any inspection of its MD&A content: Honda
Motor Co., Ltd. (HMC), resolved from the EDGAR submissions
index only (CIK 715153; most recent annual filing Form
20-F, filed 2026-06-18, accession 0001193125-26-274991).
The freeze (``scripts/fetch_annual_mda_27_2.py``, recorded
live 2026-12-11) is UNKNOWN: the Item 5 start heading is
located in both representations (flat 326237-326281, 1
heading of 7 occurrences) but the Item 6 end marker has no
section-heading occurrence after it in either — its
section heading at flat 431577-431619 is followed by an
index subsection label ('A.'), read as a mention, the ASML
shape — so no end boundary exists, no span is frozen, and
no Item 8 substitution is made. The survey
(``scripts/survey_forecast_tables_27_2.py``) records HMC
UNKNOWN with the complete reason and the Toyota control
passes; the 20.1/21.1/26.2 surveys re-run and reproduce
the published records exactly; the body read stays at 45
chunks (figure 4/45, combined 37/45 with the direction
fallback and 36/45 under 18.1, lexicon 38/45, direction
20/45); the frozen re-eval reproduces the 22.3 (30), 23.2
(35), 24.2 (40) and 26.2 (45) scopes chunk-by-chunk with
0 mismatches. With HMC attempted, the corrected scope is
15 filers in scope including Toyota and HMC: 9 surveyed,
5 UNKNOWN, and the Toyota control.

The cases below are proven on the EXACT text inspected
live 2026-12-11 (the frozen HMC fixture) and on synthetic
HTML built from the exact inspected shapes (tag-for-tag,
body prose shortened, never invented headings). No network
anywhere: every test reads the committed fixtures,
synthetic HTML, or stubbed fetch functions.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_27_2 as fetch_27_2
from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from scripts import survey_forecast_tables_26_2 as survey_26_2
from scripts import survey_forecast_tables_27_2 as survey_27_2
from toolkit import guidance as guidance_mod
from toolkit import headlines
from toolkit import mda_body_read as body_mod
from toolkit import mda_figure_nonread_diagnostic as figure_diag_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

START_MARKER = fetch_20_1.MARKERS["20-F"][0]
END_MARKER = fetch_20_1.MARKERS["20-F"][1]

HMC_FIXTURE = (ROOT / "examples"
               / "annual-mda-hmc-2026-12-11.json")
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
# structure (tag-for-tag shapes from the fetched filing,
# body prose shortened, never invented headings).

# The flattened classifier freezes this one first try: the
# Item 5 heading follows a Table of Contents mention (page
# number), and the Item 6 heading is followed by body prose.
HMC_FLAT_HTML = (
    "<html><body>"
    "<p>Item 5. Operating and Financial Review and Prospects 42</p>"
    "<p>ITEM 5. OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    "<p>Honda is a manufacturer of automobiles and motorcycles. "
    "Revenue rose during the year.</p>"
    "<p>ITEM 6. DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES</p>"
    "<p>The directors of the company are listed in the table "
    "that follows in this section.</p>"
    "</body></html>")

# The exact inspected HMC shape: the Item 6 heading is
# followed by an index subsection label ('A. Directors and
# Senior Management'), so neither the flattened classifier
# nor the HTML reader reads it as a section heading — no
# end boundary exists (the ASML shape).
HMC_UNKNOWN_HTML = (
    "<html><body>"
    "<p>Item 5. Operating and Financial Review and Prospects 42</p>"
    "<p>ITEM 5. OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    "<p>Honda is a manufacturer of automobiles and motorcycles. "
    "Revenue rose during the year.</p>"
    "<p>ITEM 6. DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES</p>"
    "<p>A. Directors and Senior Management</p>"
    "<p>The directors of the company are listed in the table "
    "that follows.</p>"
    "</body></html>")

# The Item 6 heading split across two <span> elements (the
# MSFT shape): the flattened text reads "EMPLO YEES", so
# the flattened classifier fails on the end marker and the
# HTML reader must recover it.
HMC_SPLIT_END_HTML = (
    "<html><body>"
    "<p>ITEM 5. OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    "<p>Honda is a manufacturer of automobiles and motorcycles.</p>"
    "<p id=\"item_6\"><span>ITEM 6. DIRECTORS, SENIOR MANAGEMENT "
    "AND EMPLO</span><span>YEES</span></p>"
    "<p>The directors of the company are listed in the table "
    "that follows.</p>"
    "</body></html>")

# The Item 5 heading split across two <span> elements: the
# flattened text reads "PROSPE CTS", so the flattened
# classifier fails on the start marker and the HTML reader
# must recover both markers.
HMC_SPLIT_START_HTML = (
    "<html><body>"
    "<p id=\"item_5\"><span>ITEM 5. OPERATING AND FINANCIAL "
    "REVIEW AND PROSPE</span><span>CTS</span></p>"
    "<p>Honda is a manufacturer of automobiles and motorcycles.</p>"
    "<p>ITEM 6. DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES</p>"
    "<p>The directors of the company are listed in the table "
    "that follows.</p>"
    "</body></html>")

# No Item 6 heading anywhere: the next section is Item 7,
# so neither the flattened classifier nor the HTML reader
# can freeze a span.
HMC_NO_END_HTML = (
    "<html><body>"
    "<p>ITEM 5. OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    "<p>Honda is a manufacturer of automobiles and motorcycles.</p>"
    "<p>ITEM 7. MAJOR SHAREHOLDERS AND RELATED PARTY "
    "TRANSACTIONS</p>"
    "<p>Major shareholders are listed in the table that "
    "follows.</p>"
    "</body></html>")

# The Item 6 heading BEFORE the Item 5 heading in document
# order: the falsifier — an end heading at or before the
# start is not a boundary, so no span is frozen.
HMC_END_FIRST_HTML = (
    "<html><body>"
    "<p>ITEM 6. DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES</p>"
    "<p>The directors of the company are listed in the table "
    "that follows.</p>"
    "<p>ITEM 5. OPERATING AND FINANCIAL REVIEW AND PROSPECTS</p>"
    "<p>Honda is a manufacturer of automobiles and motorcycles.</p>"
    "</body></html>")


def _classify(html):
    """The flattened classifier plus the mechanical verifier,
    on synthetic HTML — the freeze procedure's first step."""
    text = _flatten(html)
    mda_text, record = fetch_20_1.extract_mda(text, "20-F")
    mda_text, record = fetch_21_1.verify_frozen_span(
        mda_text, record)
    return text, mda_text, record


# --- The freeze procedure: flattened first, HTML second ---

def test_freeze_hmc_synthetic_flattened_first_try():
    """The flattened classifier freezes the synthetic HMC
    filing first try when the Item 6 heading is followed by
    body prose: the Table of Contents mention (page number)
    is not a heading, the Item 5 heading is, and the Item 6
    heading ends the span — 139 chars, and the verifier
    passes (no second start heading inside)."""
    text, mda_text, record = _classify(HMC_FLAT_HTML)
    assert record["status"] == "frozen"
    assert record["mda_chars"] == 139
    assert record["start_span"] == [64, 108]
    assert record["end_span"] == [203, 245]
    assert len(record["start_occurrences"]) == 2
    assert [o["classification"] for o in
            record["start_occurrences"]] == ["mention", "heading"]
    assert len(record["end_occurrences"]) == 1
    assert record["end_occurrences"][0]["classification"] == (
        "heading")
    assert mda_text == text[64:203]
    assert mda_text.startswith(
        "OPERATING AND FINANCIAL REVIEW AND PROSPECTS")
    assert mda_text.endswith("ITEM 6. ")


def test_freeze_hmc_unknown_shape_both_methods_fail():
    """The exact inspected HMC shape stays UNKNOWN under
    both methods: the Item 5 start heading is located in
    both representations, but the Item 6 heading followed
    by an index subsection label ('A.') is a mention in
    both — no end boundary exists, no span is frozen, and
    no Item 8 substitution is made."""
    text, _mda_text, record = _classify(HMC_UNKNOWN_HTML)
    assert record["status"] == "unknown"
    assert record["start_span"] == [64, 108]
    assert record["end_occurrences"][0]["classification"] == (
        "mention")
    assert "index subsection label" in (
        record["end_occurrences"][0]["reason"])
    frozen, record, diagnosis = fetch_27_2.freeze_from_html(
        text, record, HMC_UNKNOWN_HTML, form="20-F")
    assert frozen is None
    assert record["status"] == "unknown"
    assert record["mda_chars"] == 0
    assert "no end boundary exists" in record["reason"]
    assert "no Item 8 substitution" in record["reason"]
    assert diagnosis["start"]["heading"] is not None
    assert diagnosis["start"]["heading"]["flat_span"] == [64, 108]
    assert diagnosis["end"]["heading"] is None


def test_freeze_from_html_split_end_recovers():
    """The HTML reader recovers the split Item 6 heading:
    the flattened classifier fails (the end marker is absent
    from the flattened text — it reads 'EMPLO YEES'), and
    the HTML freeze lands 109 chars from the flattened
    start to the HTML end heading, with the diagnosis
    recorded."""
    text, _mda_text, record = _classify(HMC_SPLIT_END_HTML)
    assert record["status"] == "unknown"
    assert "absent from the flattened filing text" in (
        record["reason"])
    frozen, record, diagnosis = fetch_27_2.freeze_from_html(
        text, record, HMC_SPLIT_END_HTML, form="20-F")
    assert record["status"] == "frozen"
    assert record["mda_chars"] == 109
    assert record["start_span"] == [8, 52]
    assert record["end_span"] == [117, 160]
    assert frozen == text[8:117]
    assert frozen.startswith(
        "OPERATING AND FINANCIAL REVIEW AND PROSPECTS")
    assert "HTML structure" in record["reason"]
    end_heading = diagnosis["end"]["heading"]
    assert end_heading["block_id"] == "item_6"
    assert end_heading["flat_span"] == [117, 160]
    assert diagnosis["start"]["heading"] is not None


def test_freeze_from_html_split_start_recovers():
    """The HTML reader recovers the split Item 5 heading
    too: the flattened classifier fails (the start marker
    is absent — it reads 'PROSPE CTS'), and the HTML
    freeze lands 110 chars from the HTML start heading to
    the flattened end heading."""
    text, _mda_text, record = _classify(HMC_SPLIT_START_HTML)
    assert record["status"] == "unknown"
    assert "absent from the flattened filing text" in (
        record["reason"])
    frozen, record, diagnosis = fetch_27_2.freeze_from_html(
        text, record, HMC_SPLIT_START_HTML, form="20-F")
    assert record["status"] == "frozen"
    assert record["mda_chars"] == 110
    assert record["start_span"] == [8, 53]
    assert record["end_span"] == [118, 160]
    assert frozen == text[8:118]
    start_heading = diagnosis["start"]["heading"]
    assert start_heading["block_id"] == "item_5"
    assert start_heading["flat_span"] == [8, 53]


def test_freeze_from_html_no_end_anywhere_unknown():
    """Both methods fail, so the filer is UNKNOWN with the
    reason recorded: the Item 5 start heading IS located
    in the HTML, but no Item 6 end boundary exists after
    it in any representation — no span is frozen and no
    Item 8 substitution is made (not pre-registered)."""
    text, _mda_text, record = _classify(HMC_NO_END_HTML)
    assert record["status"] == "unknown"
    frozen, record, diagnosis = fetch_27_2.freeze_from_html(
        text, record, HMC_NO_END_HTML, form="20-F")
    assert frozen is None
    assert record["status"] == "unknown"
    assert record["mda_chars"] == 0
    assert "no end boundary exists" in record["reason"]
    assert "no Item 8 substitution" in record["reason"]
    assert diagnosis["start"]["heading"] is not None
    assert diagnosis["end"]["heading"] is None


def test_freeze_from_html_end_before_start_unknown():
    """The falsifier: an Item 6 heading that precedes the
    Item 5 heading in document order is not a boundary —
    the HTML freeze refuses it and the filer stays
    UNKNOWN."""
    text, _mda_text, record = _classify(HMC_END_FIRST_HTML)
    assert record["status"] == "unknown"
    frozen, record, _diagnosis = fetch_27_2.freeze_from_html(
        text, record, HMC_END_FIRST_HTML, form="20-F")
    assert frozen is None
    assert record["status"] == "unknown"
    assert "lies at or before the Item 5 start heading" in (
        record["reason"])
    assert "no Item 8 substitution" in record["reason"]


# --- The live fetch path, stubbed (no network) -------------

def _stub_fetch(monkeypatch, html):
    """Stub the EDGAR submissions index and document fetch so
    fetch_filer runs end to end without network. The index
    carries a newer 6-K before the annual 20-F, so the
    most-recent-annual selection is exercised."""
    submissions = {
        "filings": {"recent": {
            "form": ["6-K", "20-F"],
            "accessionNumber": ["0001193125-26-999999",
                                "0001193125-26-274991"],
            "filingDate": ["2026-12-10", "2026-06-18"],
            "primaryDocument": ["d999999d6k.htm",
                                "d116494d20f.htm"],
        }}}
    monkeypatch.setattr(fetch_27_2.edgar, "fetch_submissions",
                        lambda cik, user_agent=None: submissions)
    monkeypatch.setattr(fetch_27_2.edgar, "_get_text",
                        lambda url, user_agent=None: html)


def test_most_recent_annual_records_form_found():
    """The annual selection is mechanical: the first 20-F
    or 10-K in the newest-first index is the most recent
    annual filing, and the form found is recorded — the
    filer never switches."""
    submissions = {"filings": {"recent": {
        "form": ["6-K", "10-K", "20-F"],
        "accessionNumber": ["a-6k", "a-10k", "a-20f"],
        "filingDate": ["2026-12-10", "2026-06-18",
                       "2025-06-18"],
        "primaryDocument": ["d6k.htm", "d10k.htm",
                            "d20f.htm"],
    }}}
    filing = fetch_27_2._most_recent_annual(submissions)
    assert filing["form"] == "10-K"
    assert filing["accession_number"] == "a-10k"
    assert fetch_27_2._most_recent_annual(
        {"filings": {"recent": {
            "form": ["6-K"], "accessionNumber": ["a"],
            "filingDate": ["2026-12-10"],
            "primaryDocument": ["d.htm"]}}}) is None
    assert fetch_27_2.TARGET == {
        "ticker": "HMC", "cik": 715153, "form": "20-F"}


def test_fetch_filer_stubbed_unknown_shape(monkeypatch):
    """The fetch path records the exact inspected outcome:
    the most recent annual filing is the 20-F (not the
    newer 6-K), both freeze methods fail on the 'A.'
    subsection label, and the method is recorded as
    unknown with the complete reason."""
    _stub_fetch(monkeypatch, HMC_UNKNOWN_HTML)
    record, error = fetch_27_2.fetch_filer(
        {"ticker": "HMC", "cik": 715153, "form": "20-F"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert error is None
    assert record["filing"]["form"] == "20-F"
    assert record["filing"]["accession_number"] == (
        "0001193125-26-274991")
    assert record["filing"]["filed"] == "2026-06-18"
    assert record["filing"]["document"] == "d116494d20f.htm"
    assert record["mda"]["status"] == "unknown"
    assert record["mda"]["mda_chars"] == 0
    assert record["mda"]["freeze_method"] == "unknown"
    assert "no end boundary exists" in record["mda"]["reason"]
    assert record["mda_text"] is None
    assert record["guidance"] is None


def test_fetch_filer_stubbed_html_fallback(monkeypatch):
    """The fetch path falls back to the HTML reader when
    the flattened classifier fails: the split end heading
    freezes the span and the method is recorded as
    html_structure."""
    _stub_fetch(monkeypatch, HMC_SPLIT_END_HTML)
    record, error = fetch_27_2.fetch_filer(
        {"ticker": "HMC", "cik": 715153, "form": "20-F"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert error is None
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["mda_chars"] == 109
    assert record["mda"]["freeze_method"] == "html_structure"
    assert record["mda"]["html"]["end"]["heading"][
        "block_id"] == "item_6"


def test_fetch_filer_stubbed_flattened_first_try(monkeypatch):
    """The fetch path freezes via the flattened classifier
    first try when the end heading is followed by body
    prose, and records the method — the HTML reader is
    never invoked, so the record carries no html
    diagnosis."""
    _stub_fetch(monkeypatch, HMC_FLAT_HTML)
    record, error = fetch_27_2.fetch_filer(
        {"ticker": "HMC", "cik": 715153, "form": "20-F"},
        "investment-analyst-toolkit/0.9.0 (research)")
    assert error is None
    assert record["mda"]["status"] == "frozen"
    assert record["mda"]["mda_chars"] == 139
    assert record["mda"]["freeze_method"] == (
        "flattened classifier")
    assert "html" not in record["mda"]
    assert record["guidance"] is not None


# --- The frozen HMC fixture ---------------------------------

def test_hmc_fixture_unknown_no_end_boundary():
    """The frozen HMC fixture: the most recent annual
    filing per the submissions index (Form 20-F filed
    2026-06-18, accession 0001193125-26-274991), UNKNOWN
    — Item 5 start heading 326237-326281 (1 heading of 7
    occurrences), Item 6 end marker 2 occurrences and 0
    headings (table-of-contents entry plus the section
    heading followed by an 'A.' subsection label), HTML
    start heading located (toc116494_15), HTML end
    heading absent, no frozen text."""
    payload = _load(HMC_FIXTURE)
    assert payload["as_of"] == "2026-12-11"
    assert "most recent annual filing (20-F) per the " \
        "submissions index" in payload["source"]
    assert "EDGAR Archives (www.sec.gov)" in payload["source"]
    record = payload["filers"][0]
    assert record["ticker"] == "HMC"
    assert record["filing"]["form"] == "20-F"
    assert record["filing"]["accession_number"] == (
        "0001193125-26-274991")
    assert record["filing"]["document"] == "d116494d20f.htm"
    assert record["filing"]["filed"] == "2026-06-18"
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert mda["mda_chars"] == 0
    assert mda["start_span"] == [326237, 326281]
    assert mda["end_span"] is None
    assert mda["freeze_method"] == "unknown"
    assert mda["start_marker"] == START_MARKER
    assert mda["end_marker"] == END_MARKER
    assert mda["start_marker_matched"] == (
        "Operating and Financial Review and Prospects")
    assert len(mda["start_occurrences"]) == 7
    assert sum(1 for o in mda["start_occurrences"]
               if o["classification"] == "heading") == 1
    assert len(mda["end_occurrences"]) == 2
    assert sum(1 for o in mda["end_occurrences"]
               if o["classification"] == "heading") == 0
    assert mda["end_occurrences"][1]["span_start"] == 431577
    assert "index subsection label" in (
        mda["end_occurrences"][1]["reason"])
    assert "no end boundary exists" in mda["reason"]
    assert "no Item 8 substitution" in mda["reason"]
    html = mda["html"]
    assert html["start"]["heading"]["block_id"] == (
        "toc116494_15")
    assert html["start"]["heading"]["flat_span"] == [
        326237, 326281]
    assert html["end"]["heading"] is None
    assert record["mda_text"] is None
    assert record["guidance"] is None


def test_existing_fixtures_unchanged():
    """No existing frozen fixture is changed: NFLX, the
    24.2 MSFT/JPM re-freeze, PG, SAP and ASML keep their
    frozen spans and UNKNOWN reasons."""
    nflx = _load(ROOT / "examples"
                 / "annual-mda-nflx-2026-12-11.json"
                 )["filers"][0]["mda"]
    assert nflx["status"] == "frozen"
    assert nflx["mda_chars"] == 37511
    msft = _load(ROOT / "examples"
                 / "annual-mda-msft-2026-12-11.json"
                 )["filers"][0]["mda"]
    assert msft["status"] == "frozen"
    assert msft["mda_chars"] == 51259
    jpm = _load(ROOT / "examples"
                / "annual-mda-jpm-2026-12-11.json"
                )["filers"][0]["mda"]
    assert jpm["status"] == "unknown"
    assert "no end boundary" in jpm["reason"]
    pg = _load(ROOT / "examples"
               / "annual-mda-pg-2026-12-10.json"
               )["filers"][0]["mda"]
    assert pg["status"] == "frozen"
    assert pg["mda_chars"] == 91880
    sap = _load(ROOT / "examples"
                / "annual-mda-sap-2026-12-08.json"
                )["filers"][0]["mda"]
    assert sap["status"] == "frozen"
    assert sap["start_span"] == [318042, 318086]
    assert sap["end_span"] == [404380, 404422]
    asml = _load(ROOT / "examples"
                 / "annual-mda-asml-2026-12-08.json"
                 )["filers"][0]["mda"]
    assert asml["status"] == "unknown"
    assert "index subsection label" in (
        asml["end_occurrences"][0]["reason"])


# --- The HMC survey + the 20.1/21.1/26.2 re-runs ------------

def test_survey_hmc_unknown_control_passes():
    """The HMC survey: HMC is UNKNOWN with the complete
    mechanical reason (no frozen MD&A, so no evidence
    columns), the Toyota control passes (4 'Forecast'
    tokens, 5 Table A rows), and the outcome is
    ALL_UNKNOWN — a documented acceptance, not a detector
    failure."""
    result = survey_27_2.run_survey(
        ROOT, protocol="docs/round-27-protocol.md §27.2")
    assert result["protocol"] == "docs/round-27-protocol.md §27.2"
    assert result["control_passes"] is True
    assert result["control"]["n_forecast_tokens"] == 4
    assert len(result["control"]["detection"]["labels_found"]) == 5
    assert result["surveyed"] == []
    assert result["second_filer"] is None
    assert result["outcome"] == "all_unknown"
    assert sorted(result["unknown"]) == ["HMC"]
    assert "no end boundary exists" in result["unknown"]["HMC"]
    assert "no Item 8 substitution" in result["unknown"]["HMC"]
    assert result["per_filer"] == {}
    assert result["fixtures"]["HMC"] == (
        "annual-mda-hmc-2026-12-11.json")


def _published_24_2():
    return _load(ROOT / "docs"
                 / "personas-team-eval-results.json")["round_24_2"]


def _assert_survey_reproduces(fresh, published):
    """The re-run reproduces the published survey exactly:
    control, surveyed list, UNKNOWN set, outcome, and
    per-filer evidence."""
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
    """The 20.1 re-run reads the same fixtures as 24.2
    (MSFT 2026-12-11) and reproduces its record exactly:
    surveyed [AAPL, MSFT, SAP], unknown [ASML], outcome
    NEGATIVE, Toyota control passes."""
    result = survey_20_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_20_1,
        protocol="docs/round-27-protocol.md §27.2")
    _assert_survey_reproduces(result, _published_24_2())
    assert result["per_filer"]["MSFT"]["mda_chars"] == 51259
    assert result["per_filer"]["SAP"]["n_forecast_tokens"] == 1
    assert result["per_filer"]["SAP"]["outlook_header"][
        "n_tables"] == 5


def test_survey_rerun_21_1_reproduces_published_24_2():
    """The 21.1 re-run reads the same fixtures as 24.2
    (JPM 2026-12-11, PG 2026-12-10) and reproduces its
    record exactly: surveyed [AMZN, GOOGL, META, NVDA,
    PG], unknown [JNJ, JPM, XOM], outcome NEGATIVE,
    Toyota control passes."""
    result = survey_21_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_21_1,
        protocol="docs/round-27-protocol.md §27.2")
    _assert_survey_reproduces(
        result, _published_24_2()["survey_21_1"])
    assert result["per_filer"]["PG"]["mda_chars"] == 91880
    assert "short-form bold title block" in (
        result["unknown"]["JPM"])


def test_survey_rerun_26_2_reproduces_published_26_2():
    """The 26.2 re-run reproduces the published round_26_2
    survey exactly: surveyed [NFLX], unknown [], outcome
    NEGATIVE, Toyota control passes."""
    published = _load(ROOT / "docs"
                      / "personas-team-eval-results.json"
                      )["round_26_2"]
    result = survey_26_2.run_survey(
        ROOT, protocol="docs/round-27-protocol.md §27.2")
    _assert_survey_reproduces(result, published)
    assert result["per_filer"]["NFLX"]["mda_chars"] == 37511


def test_survey_default_runs_unchanged():
    """The default runs are the 20.1/21.1/26.2 runs: the
    published results never move."""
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
    result_26_2 = survey_26_2.run_survey(ROOT)
    assert result_26_2["protocol"] == (
        "docs/round-26-protocol.md §26.2")
    assert result_26_2["surveyed"] == ["NFLX"]
    assert result_26_2["outcome"] == "negative"


# --- The body read: stays at 45 chunks -----------------------

def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read_27_2(direction=False):
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_27_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_27_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_27_2,
        protocol="docs/round-27-protocol.md §27.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_27_2,
        direction_fallback=direction)


def test_body_read_27_2_stays_45_chunks_hmc_unknown():
    """The 27.2 body read covers 12 exhibits: 9 scored, 3
    UNKNOWN (ASML, JPM, HMC), 45 chunks — figure 4/45,
    combined 37/45 with the direction fallback (36/45
    under 18.1; the one extra read is AAPL chunk 3's
    direction_only conversion from 26.3), lexicon 38/45,
    direction 20/45. HMC contributes no chunks."""
    result = _body_read_27_2(direction=True)
    assert result["protocol"] == "docs/round-27-protocol.md §27.2"
    assert result["survey_order"] == list(body_mod.BODY_ORDER_27_2)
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
    assert result["figure_read_rate"] == 4 / 45
    assert result["combined_read_rate"] == 37 / 45
    assert result["lexicon_read_rate"] == 38 / 45
    assert result["direction_read_rate"] == 20 / 45
    per = {row["ticker"]: row for row in result["per_exhibit"]}
    assert set(per) == set(body_mod.BODY_ORDER_27_2)
    hmc = per["HMC"]
    assert hmc["status"] == "unknown"
    assert hmc["form"] == "20-F"
    assert hmc["filed"] == "2026-06-18"
    assert hmc["accession_number"] == "0001193125-26-274991"
    assert hmc["mda_chars"] == 0
    assert hmc["n_chunks"] == 0
    assert hmc["chunks"] is None
    assert "no end boundary exists" in hmc["reason"]
    assert per["ASML"]["status"] == "unknown"
    assert per["JPM"]["status"] == "unknown"
    # The nine scored exhibits keep their chunk counts.
    for ticker in ("AAPL", "MSFT", "SAP", "NVDA", "AMZN",
                   "GOOGL", "META", "PG", "NFLX"):
        assert per[ticker]["n_chunks"] == 5
    assert per["NFLX"]["n_direction_non_none"] == 2
    # The 18.1 read (direction off) is the 26.2 record.
    default = _body_read_27_2()
    assert default["n_chunks"] == 45
    assert default["n_figure_non_none"] == 4
    assert default["n_combined_non_none"] == 36
    assert default["n_lexicon_non_none"] == 38
    assert "n_direction_non_none" not in default


def test_body_read_26_2_scope_still_45_chunks():
    """The 26.2 scope is unchanged by this extension: 11
    exhibits, 9 scored, 45 chunks, figure 4/45, combined
    36/45, lexicon 38/45."""
    result = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_26_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_26_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_26_2,
        protocol="docs/round-26-protocol.md §26.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_26_2)
    assert result["n_exhibits"] == 11
    assert result["n_scored"] == 9
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 45
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 36
    assert result["n_lexicon_non_none"] == 38


def test_body_read_default_run_still_22_3():
    """The default run is the 22.3 run: 8 exhibits, 6
    scored, 30 chunks, figure 4/30 — the published 22.3
    result never moves (the 23.3 diagnostic stays on this
    scope by design)."""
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
    """The frozen re-eval: the 22.3 rates over the same
    30 chunks, the 23.2 rates over the same 35, the 24.2
    rates over the same 40, and the 26.2 rates over the
    same 45 reproduce chunk-by-chunk with 0 mismatches —
    HMC adds no chunks, so the 27.2 default read against
    the published 26.2 body also passes with 0 new
    chunks."""
    lexicon = _lexicon()
    published_22_3 = figure_diag_mod.load_published_round_22_3(
        ROOT)
    published_23_2 = (
        figure_diag_mod.load_published_round_23_2_body(ROOT))
    published_24_2 = (
        figure_diag_mod.load_published_round_24_2_body(ROOT))
    published_26_2 = (
        figure_diag_mod.load_published_round_26_2_body(ROOT))
    assert published_26_2["n_chunks"] == 45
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
    body_26_2 = body_mod.run_mda_body_read(
        ROOT, lexicon, body_order=body_mod.BODY_ORDER_26_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_26_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_26_2,
        protocol="docs/round-26-protocol.md §26.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_26_2)
    gate_26_2 = figure_diag_mod.check_reproduction(
        body_26_2, published_26_2)
    assert gate_26_2["passed"] is True
    assert gate_26_2["n_mismatches"] == 0
    # The 27.2 read adds exactly no new chunks.
    body_27_2 = _body_read_27_2()
    gate_27_2 = figure_diag_mod.check_reproduction(
        body_27_2, published_26_2)
    assert gate_27_2["passed"] is True
    assert gate_27_2["n_mismatches"] == 0
    assert gate_27_2["n_new_chunks"] == 0


def test_no_email_address_in_results():
    survey27 = survey_27_2.run_survey(ROOT)
    assert "@" not in json.dumps(survey27)
    assert not EMAIL_RE.search(json.dumps(survey27))
    survey20 = survey_20_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_20_1,
        protocol="docs/round-27-protocol.md §27.2")
    assert "@" not in json.dumps(survey20)
    survey21 = survey_21_1.run_survey(
        ROOT, fixture_as_of=FIXTURE_AS_OF_24_2_21_1,
        protocol="docs/round-27-protocol.md §27.2")
    assert "@" not in json.dumps(survey21)
    survey26 = survey_26_2.run_survey(ROOT)
    assert "@" not in json.dumps(survey26)
    body = _body_read_27_2(direction=True)
    assert "@" not in json.dumps(body)
    assert "@" not in _load(HMC_FIXTURE).__str__()


# --- The eval verdict -------------------------------------------

def test_eval_round_27_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 27.2 verdict in a new
    round_27_2 section (WIN: HMC UNKNOWN with the complete
    mechanical reason and no substitution, the re-runs
    reproduce the published records exactly, the body read
    stays at 45 chunks, the frozen re-eval passes with 0
    mismatches in all four scopes, corrected count 15 in
    scope including Toyota and HMC with 9 surveyed and 5
    UNKNOWN stated separately), keeps the earlier
    verdicts, and still exits 0 on the 11.1/11.2/12.2 win
    rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-11", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_27_2 = summary["round_27_2"]
    assert round_27_2["verdict"] == "win"
    assert round_27_2["outcome"] == "all_unknown"
    assert round_27_2["accepted_unknown"] is True
    assert round_27_2["control_passes"] is True
    assert round_27_2["surveyed"] == []
    assert round_27_2["second_filer"] is None
    assert sorted(round_27_2["unknown"]) == ["HMC"]
    assert "no end boundary exists" in (
        round_27_2["unknown"]["HMC"])
    assert round_27_2["per_filer"] == {}
    assert round_27_2["survey_reproduction"]["passed"] is True
    for scope in ("round_20_1", "round_21_1", "round_26_2"):
        assert round_27_2["survey_reproduction"][scope][
            "n_mismatches"] == 0
    assert round_27_2["frozen_reeval"]["passed"] is True
    assert round_27_2["frozen_reeval"]["n_mismatches"] == 0
    for scope in ("round_22_3", "round_23_2", "round_24_2",
                  "round_26_2"):
        assert round_27_2["frozen_reeval"][scope][
            "n_mismatches"] == 0
    counts = round_27_2["filer_counts"]
    assert counts["filers_in_scope_including_toyota_and_hmc"] == 15
    assert counts["n_surveyed"] == 9
    assert counts["surveyed"] == [
        "AAPL", "MSFT", "SAP", "AMZN", "GOOGL", "META",
        "NVDA", "PG", "NFLX"]
    assert counts["n_unknown"] == 5
    assert counts["unknown"] == [
        "ASML", "JNJ", "JPM", "XOM", "HMC"]
    assert "14 filers in scope" in counts["audit_correction"]
    assert round_27_2["diagnosis"]["ticker"] == "HMC"
    assert round_27_2["diagnosis"]["cik"] == 715153
    assert round_27_2["diagnosis"]["form"] == "20-F"
    assert round_27_2["diagnosis"]["accession_number"] == (
        "0001193125-26-274991")
    assert round_27_2["diagnosis"]["freeze_method"] == "unknown"
    assert round_27_2["diagnosis"]["mda_chars"] == 0
    assert round_27_2["diagnosis"]["start_span"] == [
        326237, 326281]
    assert round_27_2["diagnosis"]["n_end_headings"] == 0
    body = round_27_2["body"]
    assert body["n_exhibits"] == 12
    assert body["n_scored"] == 9
    assert body["n_unknown"] == 3
    assert body["n_chunks"] == 45
    assert body["expected_chunks"] == 60
    assert body["chunks_shortfall"] == 15
    assert body["n_figure_non_none"] == 4
    assert body["n_combined_non_none"] == 37
    assert body["n_lexicon_non_none"] == 38
    assert body["n_direction_non_none"] == 20
    assert body["complete"] is True
    assert body["outcome"] == "measured"
    assert round_27_2["body_18_1_counts"][
        "n_combined_non_none"] == 36
    hmc_row = next(row for row in body["per_exhibit"]
                   if row["ticker"] == "HMC")
    assert hmc_row["status"] == "unknown"
    assert hmc_row["n_chunks"] == 0
    # Earlier verdicts still report.
    assert summary["round_26_3"]["verdict"] == "win"
    assert summary["round_26_2"]["verdict"] == "win"
    assert summary["round_26_2"]["outcome"] == "negative"
    assert summary["round_26_2"]["body"]["n_chunks"] == 45
    assert summary["round_25_2"]["verdict"] == "accepted-unknown"
    assert summary["round_25_1"]["verdict"] == "win"
    assert summary["round_25_1"]["outcome"] == "negative"
    assert summary["round_24_2"]["verdict"] == "partial"
    assert summary["round_24_2"]["outcome"] == "negative"
    assert summary["round_24_2"]["body"]["n_chunks"] == 40
    assert summary["round_23_2"]["verdict"] == "partial"
    assert summary["round_23_2"]["outcome"] == "negative"
    assert summary["round_23_3"]["verdict"] == "win"
    assert summary["round_22_3"]["verdict"] == "win"
    assert summary["round_22_3"]["n_chunks"] == 30
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_20_1"]["verdict"] == "win"
