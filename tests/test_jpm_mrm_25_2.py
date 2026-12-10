"""Tests for the Round 25.2 JPM end-boundary idea (protocol
§25.2): end the MD&A span at the MARKET RISK MANAGEMENT
subsection heading — or document the acceptance.

The proof is complete (§25 audit correction 3): JPM's MD&A
heading IS located in HTML (flat 434084-434120) but no Item
7A end boundary exists after the true MD&A start in any
representation. The one pre-registered candidate idea is
that the MD&A narrative proper ends where the MARKET RISK
MANAGEMENT subsection begins. The diagnosis, recorded live
2026-12-10 with ``scripts/diagnose_jpm_mrm_25_2.py``, is
that the subsection is INSIDE the MD&A — the 18th of 24
TOC-listed MD&A subsections (17 before, 6 after) — and part
of Item 7A's own scope (Item 7A's body cross-refers to it,
pp. 133-142), so the candidate span 434084-715343 contains
17 section headings and ends mid-MD&A with 126,152 chars of
MD&A narrative following it. The mechanical verifier
passes on the candidate (no second start-marker heading
inside), so the other two freeze conditions are what reject
it. No span is frozen; JPM stays UNKNOWN and the PR
documents the acceptance (``round_25_2`` verdict
``accepted-unknown``).

The cases below are proven on synthetic HTML built from the
EXACT inspected structure (tag-for-tag shapes from the
re-fetched filing, body prose shortened, never invented
headings): the ``<td>`` all-caps heading, the title-case
Table of Contents entry inside an ``<a>`` with a page
number, the Item 7A cross-reference paragraph, the MD&A
contents listing, and the financial-statements heading.
No network anywhere: every test reads the committed
fixtures or the synthetic HTML.
"""

import json
import re
from pathlib import Path

from scripts import diagnose_jpm_mrm_25_2 as diag_25_2
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from scripts import survey_forecast_tables_20_1 as survey_20_1
from scripts import survey_forecast_tables_21_1 as survey_21_1
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

# Frozen fixtures: the 24.2 re-freeze (JPM/MSFT 2026-12-11)
# is the latest per filer; no 25.2 fixture is written — the
# idea does not freeze, so no fixture is re-written.
FIXTURES_24_2 = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-11.json"
    for ticker in ("JPM", "MSFT")
}
FIXTURE_AS_OF_25_2_20_1 = {**survey_20_1.FIXTURE_AS_OF,
                           "MSFT": "2026-12-11"}
FIXTURE_AS_OF_25_2_21_1 = {**survey_21_1.FIXTURE_AS_OF,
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


# Synthetic JPM-shaped filing built from the EXACT inspected
# HTML structure (tag-for-tag shapes from the re-fetched
# filing, body prose shortened, never invented headings):
# the Item 7A cross-reference paragraph comes before the
# MD&A (block 1201 in the live filing); the MD&A contents
# listing is title-case anchor entries with page numbers
# (blocks 1503-1567); the MD&A title is the short-form bold
# title block followed by the intro paragraph (blocks
# 1911-1912); the MARKET RISK MANAGEMENT heading is the
# all-caps <td> block (block 9347) with body prose after it;
# the financial statements begin with the title-case
# "Consolidated statements of income" heading (block 10375).
JPM_MRM_HTML = (
    "<html><body>"
    "<div>Item 7A. Quantitative and Qualitative Disclosures "
    "About Market Risk.</div>"
    "<div>Refer to the Market Risk Management section of "
    "Management&#8217;s discussion and analysis on pages "
    "133-142 for a discussion of quantitative and "
    "qualitative disclosures about market risk.</div>"
    "<div>33</div>"
    "<div><a href=\"#intro\">Introduction</a></div><div>46</div>"
    "<div><a href=\"#exec\">Executive Overview</a></div>"
    "<div>47</div>"
    "<div><a href=\"#invest\">Investment Portfolio Risk "
    "Management</a></div><div>132</div>"
    "<div><a href=\"#mrm\">Market Risk Management</a></div>"
    "<div>133</div>"
    "<div><a href=\"#country\">Country Risk Management</a></div>"
    "<div>143</div>"
    "<div><a href=\"#fls\">Forward-Looking Statements</a></div>"
    "<div>160</div>"
    "<div>45</div>"
    "<div><div><span>Management&#8217;s discussion and "
    "analysis</span></div></div>"
    "<div>The following is Management&#8217;s discussion and "
    "analysis of the financial condition and results of "
    "operations (&#8220;MD&#38;A&#8221;) of JPMorganChase for the "
    "year ended December 31, 2025.</div>"
    "<div>INTRODUCTION</div>"
    "<div>The MD&#38;A begins with an introduction to the "
    "firm.</div>"
    "<div>EXECUTIVE OVERVIEW</div>"
    "<div>The executive overview summarises performance.</div>"
    "<div>ROE 32%</div>"
    "<div>INVESTMENT PORTFOLIO RISK MANAGEMENT</div>"
    "<div>The firm manages its investment portfolio risk "
    "with limits and stress testing on these portfolios "
    "using specific scenarios.</div>"
    "<div>132</div>"
    "<div>JPMorgan Chase &amp; Co./2025 Form 10-K</div>"
    "<table><tr><td>MARKET RISK MANAGEMENT</td></tr></table>"
    "<div>Market risk is the risk associated with the effect "
    "of changes in market factors such as interest and "
    "foreign exchange rates.</div>"
    "<div>Market Risk Management</div>"
    "<div>Market Risk Management monitors market risks "
    "throughout the Firm.</div>"
    "<div>COUNTRY RISK MANAGEMENT</div>"
    "<div>Country risk is managed with limits by "
    "country.</div>"
    "<div>FORWARD-LOOKING STATEMENTS</div>"
    "<div>From time to time, the Firm has made forward-looking "
    "statements.</div>"
    "<div>Consolidated statements of income</div>"
    "<div>Year ended December 31, (in millions, except per "
    "share data)</div>"
    "</body></html>")


def _blocks_and_provenance(html):
    flat = _flatten(html)
    blocks = html_mod.parse_html_blocks(html)
    prov_text, provenance = html_mod.flatten_with_provenance(html)
    assert prov_text == flat
    return flat, blocks, provenance


def _synthetic_mda_record(flat, inner_heading=False):
    """A minimal mda_record for the synthetic filing: the
    flattened classifier's start occurrences are the title
    block itself (a heading, before the candidate span) —
    plus, when ``inner_heading`` is set, a second heading
    occurrence of the start marker strictly inside the
    candidate span, which is the 21.1 finding-6 shape."""
    title, _ = fetch_24_2.locate_jpm_title(
        _SYNTHETIC_HTML, flat)
    occurrences = [{
        "span_start": title["flat_span"][0],
        "span_end": title["flat_span"][1],
        "classification": "heading",
        "matched": title["block_text"],
        "reason": "synthetic title block",
    }]
    if inner_heading:
        heading, _ = diag_25_2.locate_mrm_heading(
            _SYNTHETIC_HTML, flat)
        occurrences.append({
            "span_start": heading["flat_span"][0] - 100,
            "span_end": heading["flat_span"][0] - 50,
            "classification": "heading",
            "matched": title["block_text"],
            "reason": "synthetic second heading inside span",
        })
    return {
        "status": "unknown",
        "start_span": title["flat_span"],
        "start_occurrences": occurrences,
    }


_SYNTHETIC_HTML = JPM_MRM_HTML


# --- The MARKET RISK MANAGEMENT heading -----------------------

def test_locate_mrm_heading_finds_body_heading_not_toc():
    """The heading is the all-caps <td> block in the body,
    not the title-case Table of Contents entry inside an
    <a> (block 1542, page 133 in the live filing) and not
    a body prose mention ('Market Risk Management
    monitors ...')."""
    flat = _flatten(JPM_MRM_HTML)
    heading, diagnosis = diag_25_2.locate_mrm_heading(
        JPM_MRM_HTML, flat)
    assert heading is not None
    assert heading["block_tag"] == "td"
    assert heading["block_text"] == "MARKET RISK MANAGEMENT"
    assert heading["flat_span"] == [
        flat.index("MARKET RISK MANAGEMENT"),
        flat.index("MARKET RISK MANAGEMENT")
        + len("MARKET RISK MANAGEMENT")]
    assert "JPMorgan Chase" in heading["prev_block"]
    assert heading["next_block"].startswith(
        "Market risk is the risk associated with")
    assert len(diagnosis["matches"]) == 1
    assert diagnosis["matches"][0]["in_anchor"] is False
    assert diagnosis["toc_entry"] is not None
    assert diagnosis["toc_entry"]["page"] == "133"
    toc_span = diagnosis["toc_entry"]["flat_span"]
    assert flat[toc_span[0]:toc_span[1]] == "Market Risk Management"


def test_locate_mrm_heading_refuses_pipeline_mismatch(monkeypatch):
    """A provenance flattening that disagrees with the
    standard pipeline locates nothing — the heading is
    refused, never guessed."""
    flat = _flatten(JPM_MRM_HTML)
    monkeypatch.setattr(
        html_mod, "flatten_with_provenance",
        lambda html: ("different text", [0] * len("different text")))
    heading, diagnosis = diag_25_2.locate_mrm_heading(
        JPM_MRM_HTML, flat)
    assert heading is None
    assert diagnosis["provenance_matches_pipeline"] is False
    assert "disagrees" in diagnosis["error"]


# --- The MD&A contents listing ------------------------------

def test_mda_contents_listing_position():
    """The MD&A's own contents listing has 6 subsections in
    the synthetic filing and Market Risk Management is the
    4th — 3 before it, 2 after it. In the live filing the
    listing has 24 subsections and it is the 18th (17
    before, 6 after)."""
    flat, blocks, provenance = _blocks_and_provenance(JPM_MRM_HTML)
    entries = diag_25_2.toc_entries(
        blocks, flat, provenance, len(JPM_MRM_HTML))
    assert [e["title"] for e in entries] == [
        "Introduction", "Executive Overview",
        "Investment Portfolio Risk Management",
        "Market Risk Management", "Country Risk Management",
        "Forward-Looking Statements"]
    assert [e["page"] for e in entries] == [
        "46", "47", "132", "133", "143", "160"]
    listing, diagnosis = diag_25_2.mda_contents_entries(entries)
    assert listing is not None
    assert diagnosis["listing_length"] == 6
    assert diagnosis["mrm_position"] == 4
    assert diagnosis["n_before_mrm"] == 3
    assert diagnosis["n_after_mrm"] == 2


def test_mda_contents_listing_refuses_broken_run():
    """A listing whose pages do not strictly increase, or
    whose endpoints are not the expected titles, is
    refused — the position of a subsection is only
    meaningful against the MD&A's own listing."""
    entries = [
        {"block_index": 0, "title": "Introduction", "page": "46",
         "flat_span": [0, 12]},
        {"block_index": 2, "title": "Market Risk Management",
         "page": "45", "flat_span": [20, 42]},
        {"block_index": 4, "title": "Forward-Looking Statements",
         "page": "160", "flat_span": [50, 76]},
    ]
    listing, diagnosis = diag_25_2.mda_contents_entries(entries)
    assert listing is None
    assert "does not run" in diagnosis["error"]


# --- Item 7A's own scope ------------------------------------

def test_item_7a_cross_reference_located():
    """Item 7A's body cross-refers to the MARKET RISK
    MANAGEMENT subsection inside the MD&A (pp. 133-142 in
    the live filing) — Item 7A is satisfied BY it, so the
    subsection is part of Item 7A's own scope, not a
    sibling section after the MD&A."""
    flat, blocks, provenance = _blocks_and_provenance(JPM_MRM_HTML)
    record, diagnosis = diag_25_2.item_7a_cross_reference(
        blocks, flat, provenance, len(JPM_MRM_HTML))
    assert record is not None
    assert record["text"].startswith(
        "Refer to the Market Risk Management section of "
        "Management\u2019s discussion and analysis on pages "
        "133-142")
    assert record["flat_span"] == [
        flat.index("Refer to the Market Risk Management"),
        flat.index("Refer to the Market Risk Management")
        + len(record["text"])]
    assert len(diagnosis["matches"]) == 1


# --- Headings inside and after the candidate span -----------

def test_section_headings_in_range_counts():
    """The candidate span (MD&A title -> MRM heading)
    contains all-caps blocks: the subsections before MRM
    and a table label ('ROE 32%'). The count is an
    upper bound — the Table of Contents count is the
    authoritative section-heading count."""
    flat, blocks, provenance = _blocks_and_provenance(JPM_MRM_HTML)
    title, _ = fetch_24_2.locate_jpm_title(JPM_MRM_HTML, flat)
    heading, _ = diag_25_2.locate_mrm_heading(JPM_MRM_HTML, flat)
    inside = diag_25_2.section_headings_in_range(
        blocks, flat, provenance, len(JPM_MRM_HTML),
        title["flat_span"][0], heading["flat_span"][0])
    texts = [t for _, _, t in inside]
    assert texts == ["INTRODUCTION", "EXECUTIVE OVERVIEW",
                     "ROE 32%",
                     "INVESTMENT PORTFOLIO RISK MANAGEMENT"]
    after = diag_25_2.section_headings_in_range(
        blocks, flat, provenance, len(JPM_MRM_HTML),
        heading["flat_span"][0], len(flat))
    after_texts = [t for _, _, t in after]
    assert "COUNTRY RISK MANAGEMENT" in after_texts
    assert "FORWARD-LOOKING STATEMENTS" in after_texts


def test_financial_statements_start_located():
    """The first financial-statement heading is the
    title-case 'Consolidated statements of income' body
    heading — not the Table of Contents entry (anchored)
    and not the auditor's-report prose that mentions the
    phrase."""
    flat, blocks, provenance = _blocks_and_provenance(JPM_MRM_HTML)
    record, diagnosis = diag_25_2.locate_financial_statements_start(
        blocks, flat, provenance, len(JPM_MRM_HTML))
    assert record is not None
    assert record["flat_span"] == [
        flat.index("Consolidated statements of income"),
        flat.index("Consolidated statements of income")
        + len("Consolidated statements of income")]
    assert len(diagnosis["matches"]) == 1


# --- The freeze evaluation ----------------------------------

def test_evaluate_freeze_rejects_candidate():
    """The candidate span fails two of the three freeze
    conditions: it contains section headings (3 TOC-listed
    subsections in the synthetic filing, 17 in the live
    one) and it does not read as the MD&A narrative proper
    (2 subsections and the narrative follow it). The
    mechanical verifier passes — no second start-marker
    heading inside — which is exactly why the other two
    conditions exist."""
    flat = _flatten(JPM_MRM_HTML)
    diagnosis, error = diag_25_2.diagnose_jpm(
        JPM_MRM_HTML, flat,
        _synthetic_mda_record(flat))
    assert error is None
    assert diagnosis["contents_diagnosis"]["listing_length"] == 6
    assert diagnosis["contents_diagnosis"]["mrm_position"] == 4
    assert diagnosis["contents_before_mrm"] == [
        "Introduction", "Executive Overview",
        "Investment Portfolio Risk Management"]
    assert diagnosis["contents_after_mrm"] == [
        "Country Risk Management", "Forward-Looking Statements"]
    assert diagnosis["mrm_subsection_chars"] is not None
    assert diagnosis["mrm_subsection_chars"] > 0
    assert diagnosis["chars_after_candidate_end"] > 0
    freeze = diagnosis["freeze"]
    assert freeze["freeze"] is False
    assert freeze["candidate_chars"] == (
        freeze["candidate_span"][1] - freeze["candidate_span"][0])
    conditions = {c["name"]: c for c in freeze["conditions"]}
    assert conditions["verify_frozen_span passes"]["passed"] is True
    assert conditions["no second heading inside the span"][
        "passed"] is False
    assert "3 TOC-listed" in conditions[
        "no second heading inside the span"]["reason"]
    assert conditions["reads as the MD&A narrative proper"][
        "passed"] is False
    assert "2 TOC-listed" in conditions[
        "reads as the MD&A narrative proper"]["reason"]


def test_evaluate_freeze_passes_when_conditions_hold():
    """The evaluation is not hard-coded to reject: when the
    span contains no subsection, ends at the MD&A's end,
    and the mechanical verifier passes, all three
    conditions pass and the span may be frozen."""
    record = {
        "status": "frozen",
        "start_span": [0, 10],
        "end_span": [100, 110],
        "start_occurrences": [{
            "span_start": 0, "span_end": 10,
            "classification": "heading",
            "matched": "title", "reason": "synthetic",
        }],
    }
    result = diag_25_2.evaluate_freeze(
        [0, 10], [100, 110], [], [], [], 100, record)
    assert result["freeze"] is True
    assert all(c["passed"] for c in result["conditions"])
    assert result["candidate_chars"] == 100


def test_evaluate_freeze_verify_fails_on_second_start_heading():
    """A second heading occurrence of the start marker
    strictly inside the span fails the mechanical
    condition too — the 21.1 finding-6 shape, where the
    span started at a cross-reference and swallowed later
    structure."""
    flat = _flatten(JPM_MRM_HTML)
    title, _ = fetch_24_2.locate_jpm_title(JPM_MRM_HTML, flat)
    heading, _ = diag_25_2.locate_mrm_heading(JPM_MRM_HTML, flat)
    record = _synthetic_mda_record(flat, inner_heading=True)
    result = diag_25_2.evaluate_freeze(
        title["flat_span"], heading["flat_span"], [], [], [],
        heading["flat_span"][0] + 1000, record)
    conditions = {c["name"]: c for c in result["conditions"]}
    assert conditions["verify_frozen_span passes"]["passed"] is False
    assert "second heading" in conditions[
        "verify_frozen_span passes"]["reason"]
    assert result["freeze"] is False


# --- The frozen record is untouched --------------------------

def test_jpm_fixture_still_unknown_no_span_frozen():
    """The 24.2 JPM fixture is untouched by this round: no
    span was frozen, mda_text is still None, and the
    status is still unknown with the corrected reason."""
    fixture = _load(FIXTURES_24_2["JPM"])
    filer = fixture["filers"][0]
    assert filer["ticker"] == "JPM"
    assert filer["mda"]["status"] == "unknown"
    assert filer["mda_text"] is None
    assert filer["mda"]["mda_chars"] == 0
    assert "no end boundary" in filer["mda"]["reason"]
    assert filer["mda"]["html"]["start"]["title"]["flat_span"] == [
        434084, 434120]


# --- The eval verdict ----------------------------------------

def test_eval_round_25_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 25.2 verdict in a new
    round_25_2 section (ACCEPTED-UNKNOWN: the candidate
    idea is rejected with the complete evidence trail, the
    survey re-runs reproduce the 24.2 rates exactly, and
    JPM stays UNKNOWN), keeps the earlier verdicts, and
    still exits 0 on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_25_2 = summary["round_25_2"]
    assert round_25_2["verdict"] == "accepted-unknown"
    assert round_25_2["outcome"] == "negative"
    assert round_25_2["control_passes"] is True
    assert round_25_2["surveyed"] == ["AAPL", "MSFT", "SAP"]
    assert round_25_2["second_filer"] is None
    assert "MSFT" in round_25_2["per_filer"]
    assert round_25_2["per_filer"]["MSFT"]["mda_chars"] == 51259
    assert "ASML" in round_25_2["unknown"]
    survey_21_1 = round_25_2["survey_21_1"]
    assert survey_21_1["surveyed"] == ["AMZN", "GOOGL", "META",
                                       "NVDA", "PG"]
    assert survey_21_1["outcome"] == "negative"
    assert "JPM" in survey_21_1["unknown"]
    assert "short-form bold title block" in (
        survey_21_1["unknown"]["JPM"])
    body = round_25_2["body"]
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
    diagnosis = round_25_2["diagnosis"]
    assert diagnosis["mrm_heading"]["flat_span"] == [715343, 715365]
    assert diagnosis["mrm_heading"]["block_index"] == 9347
    assert diagnosis["contents_listing_length"] == 24
    assert diagnosis["mrm_position"] == 18
    assert diagnosis["n_before_mrm"] == 17
    assert diagnosis["n_after_mrm"] == 6
    assert diagnosis["freeze"]["freeze"] is False
    assert diagnosis["freeze"]["conditions"][0]["passed"] is True
    assert diagnosis["freeze"]["conditions"][1]["passed"] is False
    assert diagnosis["freeze"]["conditions"][2]["passed"] is False
    assert "accepted-unknown" in round_25_2["reason"]
    assert "@" not in json.dumps(round_25_2)
    assert EMAIL_RE.search(json.dumps(round_25_2)) is None
    # Earlier verdicts still report.
    assert summary["round_24_2"]["verdict"] == "partial"
    assert summary["round_24_2"]["outcome"] == "negative"
    assert summary["round_24_2"]["surveyed"] == [
        "AAPL", "MSFT", "SAP"]
    assert summary["round_23_3"]["verdict"] == "win"
    assert summary["round_23_3"]["outcome"] == "classified"
    assert summary["round_23_2"]["verdict"] == "partial"
    assert summary["round_23_2"]["outcome"] == "negative"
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
