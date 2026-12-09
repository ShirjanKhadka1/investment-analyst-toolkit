"""Tests for the Round 21.1 annual-filing outlook survey, wave 2:
MD&A of the most recent 10-K (protocol §21.1).

The survey reads the MD&A sections frozen by
``scripts/fetch_annual_mda_21_1.py``
(``examples/annual-mda-{nvda,amzn,googl,meta,jpm,jnj,xom,pg}-2026-12-09.json``
— most recent 10-K per filer as of the build date, per the
submissions index) for a tabular forecast, with the Toyota
exhibit in
``examples/earnings-guidance-toyota-2026-12-01.json`` as the
control. The detector is fixed in the protocol and REUSED from
18.3 — ``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py``, not rewritten: a
region contains BOTH a column header token "Forecast" AND at
least two distinct row labels, each with a numeric value in
that forecast column. The outlook-header evidence is imported
from 20.1 (``outlook_header_tables``), not rewritten. These
tests prove the control, the frozen MD&A fixtures, the new
revision-table field, and the survey evidence — no synthetic
detector tests here, the detector is 18.3's and is already
proven there.

Expected survey outcome on the frozen fixtures: NEGATIVE — the
four frozen MD&A sections carry no tabular forecast under the
fixed detector (all four carry ZERO "Forecast" tokens), and
the other four filers are UNKNOWN:

* NVDA (10-K, filed 2026-02-25): MD&A frozen, 34,156 chars —
  0 "Forecast" tokens, 1 "forecast" any case ("forecasts of
  future customer demand"), 0 "outlook", 0 outlook-header
  tables, 0 prose guidance figures, revision table no; its
  only tables are historical Consolidated Statements.
* AMZN (10-K, filed 2026-02-06): MD&A frozen, 46,350 chars —
  0 "Forecast" tokens, 4 "forecast" any case ("forecasted
  customer demand", "forecasted earnings", "forecasts of
  income and loss"), 0 "outlook", 0 outlook-header tables,
  0 prose guidance figures, revision table no.
* GOOGL (10-K, filed 2026-02-05): MD&A frozen, 17,531 chars —
  0 "Forecast" tokens, 0 "forecast" any case, 0 "outlook",
  0 outlook-header tables, 0 prose guidance figures,
  revision table no — no guidance at all.
* META (10-K, filed 2026-01-29): MD&A frozen, 60,627 chars —
  0 "Forecast" tokens, 1 "forecast" any case ("forecasted
  income (loss) before provision"), 1 "outlook" ("business
  outlook" in an impairment-assessment sentence, not
  guidance), 0 outlook-header tables, 0 prose guidance
  figures, revision table no.
* JPM (10-K, filed 2026-02-13): UNKNOWN — the fixed end
  marker never matches the Item 7A section heading in the
  flattened text (its only occurrences are the table of
  contents and cross-references); the real heading is
  punctuated with a period, which the fixed classifier reads
  as a cross-reference mention.
* JNJ (10-K, filed 2026-02-11): UNKNOWN — the fixed start
  marker is absent from the whole filing: JNJ words its Item
  7 title differently ("Management's discussion and analysis
  of results of operations and financial condition").
* XOM (10-K, filed 2026-02-18): UNKNOWN — the fixed rule's
  first "heading" is an Item 1 cross-reference, so the span
  it freezes ends before the Financial Section where the real
  MD&A lives; the freeze is rejected by the mechanical
  verification (a second heading occurrence of the start
  marker strictly inside the span), and no end marker exists
  after the true MD&A start in the whole filing.
* PG (10-K, filed 2026-08-04): UNKNOWN — the fixed start
  marker occurs exactly twice, never as a section heading
  (table of contents, then a cross-reference); the real Item
  7 heading is punctuated with a period, which the fixed
  classifier reads as a cross-reference mention.

That negative is the published result, not a failure: the
per-filer evidence pins what each MD&A actually carries. No
filer passes the detector, so there is no second-stage
shape-rules commit and no parse commit — the selection rule is
fixed (first passing filer in NVDA, AMZN, GOOGL, META, JPM,
JNJ, XOM, PG order).

Build-time findings about the protocol's extraction wording
are pinned here, because the protocol assumes facts the real
filings do not have (see ``fetch_annual_mda_21_1.py``):
(1) ``normalize_text`` does NOT map curly apostrophes to
straight, so the matcher maps U+2019/U+2018 at search time
only and the frozen text keeps the curly apostrophe
("Management\u2019s"); (2) "first occurrence" is not the
section — each marker occurs 2-38 times (table of contents,
cross-references, back index) — so the frozen section runs
from the first SECTION-HEADING occurrence of the start marker
to the first section-heading occurrence of the end marker
after it; (3) the SEC tickers table maps XOM to CIK 2115436,
a holding company that files no 10-K — the 10-K filer is CIK
34088; (4) JNJ words its Item 7 title differently, so the
fixed start marker is absent; (5) a "." after a marker marks
a cross-reference mention in the fixed classifier, but PG and
JPM punctuate the real section heading with a period, so both
land UNKNOWN; (6) XOM's first "heading" is an Item 1
cross-reference (":" is not in the fixed non-heading set), so
the frozen span holds no MD&A at all and is rejected by the
mechanical verification.
"""

import json
import re
from pathlib import Path

from scripts import fetch_annual_mda_21_1 as fetch_mod
from scripts import survey_forecast_tables_21_1 as survey_mod

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = (ROOT / "examples"
                  / "earnings-guidance-toyota-2026-12-01.json")
FIXTURES = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-09.json"
    for ticker in ("NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ",
                   "XOM", "PG")
}

# The secrets gate's email pattern (toolkit.guidance._EMAIL_RE).
EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _load_fixture(ticker):
    return json.loads(FIXTURES[ticker].read_text(encoding="utf-8"))


def _record(ticker):
    return _load_fixture(ticker)["filers"][0]


def _toyota_record():
    return json.loads(TOYOTA_FIXTURE.read_text(
        encoding="utf-8"))["filers"][0]


# --- Frozen fixtures: provenance and MD&A extraction -----------

def test_nvda_fixture_provenance_and_mda():
    """The frozen NVDA fixture is the protocol's fixed target —
    the most recent 10-K as of the build date (filed
    2026-02-25, accession 0001045810-26-000021) — with the MD&A
    section frozen from the Item 7 heading to the Item 7A
    heading. The stored matched start string carries a straight
    apostrophe here (NVDA's flattened text uses one)."""
    payload = _load_fixture("NVDA")
    assert payload["as_of"] == "2026-12-09"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "NVDA"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-02-25"
    assert filing["accession_number"] == "0001045810-26-000021"
    assert filing["document"] == "nvda-20260125.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/1045810/"
        "000104581026000021/nvda-20260125.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 34156
    assert mda["start_span"] == [204141, 204226]
    assert mda["end_span"] == [238297, 238355]
    assert mda["start_marker_matched"] == (
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures about Market Risk")
    # 2 start occurrences, exactly one a section heading; 2 end
    # occurrences, exactly one a section heading. The literal
    # first occurrence of each is the table of contents.
    assert len(mda["start_occurrences"]) == 2
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "heading"]
    assert len(mda["end_occurrences"]) == 2
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "heading"]
    text = record["mda_text"]
    assert len(text) == 34156
    assert text.startswith(
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations The following "
        "discussion and analysis of our financial condition")
    assert "Consolidated Statements" in text
    assert "Quantitative and Qualitative" not in text


def test_amzn_fixture_provenance_and_mda():
    """The frozen AMZN fixture is the protocol's fixed target —
    the most recent 10-K as of the build date (filed
    2026-02-06, accession 0001018724-26-000004) — with the MD&A
    section frozen from the Item 7 heading to the Item 7A
    heading. 6 start occurrences, exactly one a section
    heading; 3 end occurrences, TWO a section heading (the end
    is the first heading after the start). The stored matched
    start string keeps the curly apostrophe the flattened text
    carries."""
    payload = _load_fixture("AMZN")
    assert payload["as_of"] == "2026-12-09"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "AMZN"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-02-06"
    assert filing["accession_number"] == "0001018724-26-000004"
    assert filing["document"] == "amzn-20251231.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/1018724/"
        "000101872426000004/amzn-20251231.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 46350
    assert mda["start_span"] == [115216, 115301]
    assert mda["end_span"] == [161566, 161624]
    assert mda["start_marker_matched"] == (
        "Management\u2019s Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures About Market Risk")
    assert len(mda["start_occurrences"]) == 6
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "mention", "heading", "mention", "mention",
        "mention"]
    assert len(mda["end_occurrences"]) == 3
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "heading", "heading"]
    text = record["mda_text"]
    assert len(text) == 46350
    assert text.startswith(
        "Management\u2019s Discussion and Analysis of Financial "
        "Condition and Results of Operations Forward-Looking "
        "Statements This Annual Report on Form 10-K includes")
    assert "Net sales" in text
    assert "Quantitative and Qualitative" not in text


def test_googl_fixture_provenance_and_mda():
    """The frozen GOOGL fixture is the protocol's fixed target —
    the most recent 10-K as of the build date (filed
    2026-02-05, accession 0001652044-26-000018) — with the MD&A
    section frozen from the Item 7 heading to the Item 7A
    heading. 4 start occurrences, exactly one a section
    heading; 3 end occurrences, two a section heading. The
    stored matched strings are all-caps with the curly
    apostrophe the flattened text carries."""
    payload = _load_fixture("GOOGL")
    assert payload["as_of"] == "2026-12-09"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "GOOGL"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-02-05"
    assert filing["accession_number"] == "0001652044-26-000018"
    assert filing["document"] == "goog-20251231.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/1652044/"
        "000165204426000018/goog-20251231.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 17531
    assert mda["start_span"] == [168795, 168880]
    assert mda["end_span"] == [186326, 186384]
    assert mda["start_marker_matched"] == (
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures About Market Risk")
    assert len(mda["start_occurrences"]) == 4
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "mention", "mention", "heading"]
    assert len(mda["end_occurrences"]) == 3
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "heading", "heading"]
    text = record["mda_text"]
    assert len(text) == 17531
    assert text.startswith(
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS Please read the "
        "following discussion and analysis")
    assert "Revenue" in text
    assert "Quantitative and Qualitative" not in text


def test_meta_fixture_provenance_and_mda():
    """The frozen META fixture is the protocol's fixed target —
    the most recent 10-K as of the build date (filed
    2026-01-29, accession 0001628280-26-003942) — with the MD&A
    section frozen from the Item 7 heading to the Item 7A
    heading. 4 start occurrences, exactly one a section
    heading; 2 end occurrences, exactly one a section
    heading."""
    payload = _load_fixture("META")
    assert payload["as_of"] == "2026-12-09"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "META"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-01-29"
    assert filing["accession_number"] == "0001628280-26-003942"
    assert filing["document"] == "meta-20251231.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/1326801/"
        "000162828026003942/meta-20251231.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 60627
    assert mda["start_span"] == [308249, 308334]
    assert mda["end_span"] == [368876, 368934]
    assert mda["start_marker_matched"] == (
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures About Market Risk")
    assert len(mda["start_occurrences"]) == 4
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "heading", "mention", "mention"]
    assert len(mda["end_occurrences"]) == 2
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "heading"]
    text = record["mda_text"]
    assert len(text) == 60627
    assert text.startswith(
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations You should read "
        "the following discussion of our financial condition")
    assert "Total revenue" in text
    assert "Quantitative and Qualitative" not in text


def test_jpm_fixture_unknown_end_marker():
    """JPM's most recent 10-K (filed 2026-02-13, accession
    0001628280-26-008131) is UNKNOWN: the start marker's
    section heading exists (Item 7, sentence case, at 243110)
    but the end marker occurs only three times — table of
    contents and two cross-references — never as the Item 7A
    section heading after the start, so no MD&A end exists to
    freeze. The real Item 7A heading is punctuated with a
    period (". Refer to the Market Risk Management section
    ..."), which the fixed classifier reads as a
    cross-reference mention."""
    payload = _load_fixture("JPM")
    record = payload["filers"][0]
    assert record["ticker"] == "JPM"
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
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert mda["start_span"] == [243110, 243195]
    assert mda["start_marker_matched"] == (
        "Management\u2019s discussion and analysis of financial "
        "condition and results of operations")
    assert mda["end_span"] is None
    assert mda["end_marker_matched"] is None
    assert len(mda["start_occurrences"]) == 4
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "heading", "mention", "mention"]
    assert len(mda["end_occurrences"]) == 3
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "mention", "mention"]
    assert "never as a section heading after the MD&A start" in mda[
        "reason"]


def test_jnj_fixture_unknown_start_marker_absent():
    """JNJ's most recent 10-K (filed 2026-02-11, accession
    0000200406-26-000016, CIK 200406 per the SEC tickers table)
    is UNKNOWN: the fixed start marker is absent from the whole
    flattened filing (0 occurrences) — JNJ words its Item 7
    title differently ("Management's discussion and analysis of
    results of operations and financial condition")."""
    payload = _load_fixture("JNJ")
    record = payload["filers"][0]
    assert record["ticker"] == "JNJ"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-02-11"
    assert filing["accession_number"] == "0000200406-26-000016"
    assert filing["document"] == "jnj-20251228.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/200406/"
        "000020040626000016/jnj-20251228.htm")
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert mda["start_span"] is None
    assert mda["end_span"] is None
    assert len(mda["start_occurrences"]) == 0
    assert len(mda["end_occurrences"]) == 2
    assert "absent from the flattened filing text" in mda["reason"]


def test_xom_fixture_unknown_rejected_span():
    """XOM's most recent 10-K (filed 2026-02-18, accession
    0000034088-26-000045, CIK 34088 — the 10-K filer, not the
    tickers-table 2115436, which files no 10-K) is UNKNOWN:
    the fixed rule's first "heading" is an Item 1
    cross-reference at 64769, so the span it freezes
    (64769-150740) ends before the Financial Section where the
    real MD&A lives — the freeze is rejected by the mechanical
    verification (a second heading occurrence of the start
    marker strictly inside the span, at 67943). The rejected
    spans stay in the record as the audit trail."""
    payload = _load_fixture("XOM")
    record = payload["filers"][0]
    assert record["ticker"] == "XOM"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-02-18"
    assert filing["accession_number"] == "0000034088-26-000045"
    assert filing["document"] == "xom-20251231.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/34088/"
        "000003408826000045/xom-20251231.htm")
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert mda["mda_chars"] == 0
    assert mda["start_span"] == [64769, 64854]
    assert mda["end_span"] == [150740, 150798]
    assert len(mda["start_occurrences"]) == 38
    assert len(mda["end_occurrences"]) == 2
    assert "frozen span rejected" in mda["reason"]
    assert "at offset 67943" in mda["reason"]
    assert "not the MD&A section" in mda["reason"]


def test_pg_fixture_unknown_start_marker():
    """PG's most recent 10-K (filed 2026-08-04, accession
    0000080424-26-000103) is UNKNOWN: the fixed start marker
    occurs exactly twice — table of contents, then a
    cross-reference — never as a section heading. The real Item
    7 heading is punctuated with a period (". Forward-Looking
    Statements"), which the fixed classifier reads as a
    cross-reference mention."""
    payload = _load_fixture("PG")
    record = payload["filers"][0]
    assert record["ticker"] == "PG"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-08-04"
    assert filing["accession_number"] == "0000080424-26-000103"
    assert filing["document"] == "pg-20260630.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/80424/"
        "000008042426000103/pg-20260630.htm")
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert mda["start_span"] is None
    assert mda["end_span"] is None
    assert len(mda["start_occurrences"]) == 2
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "mention"]
    assert len(mda["end_occurrences"]) == 2
    assert "never as a section heading" in mda["reason"]


def test_fixtures_carry_no_email_address():
    """The EDGAR contact email goes into the SEC User-Agent
    only — no frozen fixture carries an email address (contact
    addresses are redacted at record time)."""
    for ticker in ("NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ",
                   "XOM", "PG"):
        assert EMAIL_RE.search(
            FIXTURES[ticker].read_text(encoding="utf-8")) is None


def test_frozen_mda_prose_guidance_unknown():
    """The 13.3 prose parse on all four frozen MD&A sections is
    UNKNOWN with 0 figures: no MD&A states a forward guidance
    figure in an 'expect' context parseable by
    toolkit.guidance — NVDA/AMZN report results with only
    demand-forecast prose, GOOGL carries no guidance at all,
    and META's only 'outlook' is an impairment-assessment
    phrase."""
    for ticker in ("NVDA", "AMZN", "GOOGL", "META"):
        guidance = _record(ticker)["guidance"]
        assert guidance["status"] == "UNKNOWN"
        assert guidance.get("figures") in (None, [])


# --- Control and surveyed MD&A sections --------------------------

def test_control_passes_on_toyota_exhibit():
    """The detector MUST pass on the Toyota exhibit — Table A
    carries a "Forecast" column with five rows. If this fails,
    the detector is broken and the survey stops."""
    record = _toyota_record()
    from scripts import survey_forecast_tables_18_3 as survey_18_3
    result = survey_18_3.survey_exhibit(
        "TM", record["exhibit_text"], record.get("guidance"))
    assert result["passes"] is True
    assert result["n_forecast_tokens"] == 4
    assert result["detection"]["passing_region"] == 0
    assert result["detection"]["labels_found"] == [
        ("earnings per share attributable to toyota motor "
         "corporation - basic"),
        "income before income taxes",
        "net income attributable to toyota motor corporation",
        "operating income",
        "sales revenues",
    ]


def test_nvda_no_tabular_forecast():
    """NVDA: 0 "Forecast" tokens, 1 "forecast" any case
    ("forecasts of future customer demand" — inventory and
    capacity purchase commitments), 0 "outlook", 0
    outlook-header tables, revision table no — the MD&A
    carries no outlook section at all. Its only tables are
    historical Consolidated Statements with period columns."""
    result = survey_mod.run_survey()["per_filer"]["NVDA"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 1
    assert result["detection"]["regions"] == []
    assert len(result["forecast_contexts"]) == 1
    assert "forecasts of future customer demand" in \
        result["forecast_contexts"][0]
    assert result["n_outlook_tokens"] == 0
    assert result["n_consolidated_statements"] == 1
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert result["outlook_header"]["n_tables"] == 0
    assert result["outlook_header"]["n_outlook_header_tokens"] == 0
    assert result["revision_table"]["present"] is False
    assert result["revision_table"]["n_prior_forecast_tokens"] == 0
    assert result["revision_table"]["n_tables"] == 0
    assert "historical Consolidated Statements tables" in result[
        "finding"]


def test_amzn_no_tabular_forecast():
    """AMZN: 0 "Forecast" tokens, 4 "forecast" any case
    ("forecasted customer demand", "forecasted earnings",
    "forecasts of income and loss"), 0 "outlook", 0
    outlook-header tables, revision table no."""
    result = survey_mod.run_survey()["per_filer"]["AMZN"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 4
    assert len(result["forecast_contexts"]) == 3
    assert any("forecasted customer demand" in ctx
               for ctx in result["forecast_contexts"])
    assert any("forecasted earnings" in ctx
               for ctx in result["forecast_contexts"])
    assert any("forecasts of income and loss" in ctx
               for ctx in result["forecast_contexts"])
    assert result["n_outlook_tokens"] == 0
    assert result["n_consolidated_statements"] == 2
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert result["outlook_header"]["n_tables"] == 0
    assert result["revision_table"]["present"] is False
    assert result["revision_table"]["n_prior_forecast_tokens"] == 0
    assert "historical Consolidated Statements tables" in result[
        "finding"]


def test_googl_no_tabular_forecast():
    """GOOGL: 0 "Forecast" tokens, 0 "forecast" any case, 0
    "outlook", 0 outlook-header tables, revision table no —
    no guidance at all."""
    result = survey_mod.run_survey()["per_filer"]["GOOGL"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 0
    assert result["forecast_contexts"] == []
    assert result["n_outlook_tokens"] == 0
    assert result["n_consolidated_statements"] == 0
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert result["outlook_header"]["n_tables"] == 0
    assert result["outlook_header"]["n_outlook_header_tokens"] == 0
    assert result["revision_table"]["present"] is False
    assert result["revision_table"]["n_prior_forecast_tokens"] == 0
    assert result["revision_table"]["regions"] == []
    assert "no guidance at all" in result["finding"]


def test_meta_no_tabular_forecast_prose_outlook_only():
    """META: 0 "Forecast" tokens, 1 "forecast" any case
    ("forecasted income (loss) before provision"), 1
    "outlook" — "business outlook" in an impairment-assessment
    sentence, not a guidance outlook — 0 outlook-header
    tables, revision table no."""
    result = survey_mod.run_survey()["per_filer"]["META"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 1
    assert len(result["forecast_contexts"]) == 1
    assert "forecasted income (loss) before provision" in \
        result["forecast_contexts"][0]
    assert result["n_outlook_tokens"] == 1
    assert result["n_consolidated_statements"] == 3
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert result["outlook_header"]["n_tables"] == 0
    assert result["outlook_header"]["n_outlook_header_tokens"] == 0
    assert result["revision_table"]["present"] is False
    assert result["revision_table"]["n_prior_forecast_tokens"] == 0
    assert "prose outlook only" in result["finding"]
    text = _record("META")["mda_text"]
    assert "business outlook" in text


# --- Revision-table field (synthetic-first proof) ---------------

def test_revision_table_present_on_prior_forecast_header():
    """The revision-table field counts a region that carries
    BOTH a "Prior Forecast" header token AND at least two
    distinct row labels with numeric values — the "Forecast"
    token of the "Prior Forecast" header itself anchors the
    region, and the 30-character lookback catches the
    qualifier sitting before it."""
    result = survey_mod.revision_table_presence(
        "Prior Forecast Revenue 100 Operating income 50")
    assert result["present"] is True
    assert result["n_prior_forecast_tokens"] == 1
    assert result["n_tables"] == 1
    table = result["tables"][0]
    assert table["prior_forecast_tokens"][0]["matched"] == \
        "Prior Forecast"
    assert table["labels"] == ["operating income", "revenue"]
    assert table["n_labels"] == 2


def test_revision_table_absent_without_prior_header_or_labels():
    """No prior-forecast header → no revision table, even with
    a "Forecast" column and two labelled rows; and a "Prior
    Forecast" header with fewer than two labelled rows is not
    a table either — both conditions are required."""
    no_prior = survey_mod.revision_table_presence(
        "Forecast Revenue 100 Operating income 50")
    assert no_prior["present"] is False
    assert no_prior["n_prior_forecast_tokens"] == 0
    assert no_prior["n_tables"] == 0
    one_label = survey_mod.revision_table_presence(
        "Prior Forecast Revenue 100")
    assert one_label["present"] is False
    assert one_label["n_prior_forecast_tokens"] == 1
    assert one_label["n_tables"] == 0
    assert survey_mod.revision_table_presence(
        "no forecast table here at all") == {
            "present": False, "n_prior_forecast_tokens": 0,
            "regions": [], "tables": [], "n_tables": 0}


# --- Frozen-span verification (synthetic-first proof) ----------

def _mda_record(start_span, end_span, start_occs):
    return {
        "status": "frozen",
        "reason": "MD&A section frozen",
        "start_span": start_span,
        "end_span": end_span,
        "start_occurrences": start_occs,
        "end_occurrences": [],
        "mda_chars": 400,
    }


def test_verify_frozen_span_keeps_clean_span():
    """A frozen span with exactly one heading occurrence of the
    start marker passes verification unchanged."""
    record = _mda_record(
        [100, 150], [500, 550],
        [{"span_start": 10, "span_end": 60,
          "classification": "mention"},
         {"span_start": 100, "span_end": 150,
          "classification": "heading"},
         {"span_start": 600, "span_end": 650,
          "classification": "mention"}])
    text, out = fetch_mod.verify_frozen_span("MD&A text", record)
    assert text == "MD&A text"
    assert out["status"] == "frozen"


def test_verify_frozen_span_rejects_inner_heading():
    """A frozen span containing a second heading occurrence of
    the start marker strictly inside it is rejected as UNKNOWN
    with the exact reason — the span started at a
    cross-reference, not the section heading."""
    record = _mda_record(
        [100, 150], [500, 550],
        [{"span_start": 10, "span_end": 60,
          "classification": "mention"},
         {"span_start": 100, "span_end": 150,
          "classification": "heading"},
         {"span_start": 300, "span_end": 350,
          "classification": "heading"},
         {"span_start": 600, "span_end": 650,
          "classification": "mention"}])
    text, out = fetch_mod.verify_frozen_span("MD&A text", record)
    assert text is None
    assert out["status"] == "unknown"
    assert out["mda_chars"] == 0
    assert "frozen span rejected" in out["reason"]
    assert "at offset 300" in out["reason"]
    assert "not the MD&A section" in out["reason"]


# --- Survey outcome and selection --------------------------------

def test_survey_outcome_negative_on_frozen_fixtures():
    """The survey is complete over the four frozen MD&A sections
    (NVDA, AMZN, GOOGL, META) with the Toyota control passing,
    and none passes — the outcome is NEGATIVE with per-filer
    evidence, JPM, JNJ, XOM and PG UNKNOWN with their exact
    reasons, and no second filer is selected."""
    result = survey_mod.run_survey()
    assert result["protocol"] == "docs/round-21-protocol.md §21.1"
    assert result["survey_order"] == [
        "NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ", "XOM", "PG"]
    assert result["control_passes"] is True
    assert result["surveyed"] == ["AMZN", "GOOGL", "META", "NVDA"]
    assert set(result["per_filer"]) == {
        "AMZN", "GOOGL", "META", "NVDA"}
    for ticker in result["surveyed"]:
        assert result["per_filer"][ticker]["passes"] is False
        assert result["per_filer"][ticker][
            "revision_table"]["present"] is False
    assert set(result["unknown"]) == {"JNJ", "JPM", "PG", "XOM"}
    assert "never as a section heading after the MD&A start" in \
        result["unknown"]["JPM"]
    assert "absent from the flattened filing text" in \
        result["unknown"]["JNJ"]
    assert "frozen span rejected" in result["unknown"]["XOM"]
    assert "never as a section heading" in result["unknown"]["PG"]
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert "no surveyed MD&A carries a tabular forecast" in result[
        "reason"]


def test_control_failure_stops_survey(tmp_path):
    """If the control fails, the detector is broken: no filer
    is surveyed and the outcome is control_failed."""
    toyota_path = tmp_path / "toyota.json"
    toyota_path.write_text(json.dumps({"filers": [{
        "ticker": "TM",
        "exhibit_text": "no forecast table here at all",
        "guidance": {"status": "UNKNOWN", "reason": "none"},
    }]}), encoding="utf-8")
    result = survey_mod.run_survey(ROOT, toyota_path)
    assert result["control_passes"] is False
    assert result["outcome"] == "control_failed"
    assert result["per_filer"] == {}
    assert result["surveyed"] == []
    assert result["second_filer"] is None


def test_no_email_address_in_survey_result():
    """The EDGAR contact email goes nowhere in this survey —
    the result carries no email address."""
    result = survey_mod.run_survey()
    dumped = json.dumps(result)
    assert "@" not in dumped


def test_main_exits_zero_on_complete_negative_survey(tmp_path):
    """main() exits 0 when the survey is complete — a NEGATIVE
    outcome is a complete survey, not a failure — and writes
    the JSON when --output is given."""
    output = tmp_path / "survey-21-1.json"
    code = survey_mod.main(["--output", str(output)])
    assert code == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["outcome"] == "negative"


# --- Wiring: the eval's round_21_1 section ----------------------

def test_eval_round_21_1_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 21.1 verdict in a new
    round_21_1 section (win: the survey is complete over the
    four frozen MD&A sections with the Toyota control passing,
    and the negative is published with evidence — the
    protocol's win condition names the published negative as
    meeting it), keeps the earlier verdicts, and still exits 0
    on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-09", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_21_1 = summary["round_21_1"]
    assert round_21_1["verdict"] == "win"
    assert round_21_1["outcome"] == "negative"
    assert round_21_1["second_filer"] is None
    assert round_21_1["control_passes"] is True
    assert round_21_1["surveyed"] == ["AMZN", "GOOGL", "META", "NVDA"]
    assert set(round_21_1["unknown"]) == {"JNJ", "JPM", "PG", "XOM"}
    control = round_21_1["control"]
    assert control["passes"] is True
    assert control["n_forecast_tokens"] == 4
    assert control["detection"]["labels_found"] == [
        ("earnings per share attributable to toyota motor "
         "corporation - basic"),
        "income before income taxes",
        "net income attributable to toyota motor corporation",
        "operating income",
        "sales revenues",
    ]
    nvda = round_21_1["per_filer"]["NVDA"]
    assert nvda["passes"] is False
    assert nvda["n_forecast_tokens"] == 0
    assert nvda["n_forecast_any_case"] == 1
    assert nvda["n_outlook_tokens"] == 0
    assert nvda["outlook_header"]["n_tables"] == 0
    assert nvda["revision_table"]["present"] is False
    assert nvda["n_prose_guidance_figures"] == 0
    amzn = round_21_1["per_filer"]["AMZN"]
    assert amzn["passes"] is False
    assert amzn["n_forecast_tokens"] == 0
    assert amzn["n_forecast_any_case"] == 4
    assert amzn["revision_table"]["present"] is False
    googl = round_21_1["per_filer"]["GOOGL"]
    assert googl["passes"] is False
    assert googl["n_forecast_tokens"] == 0
    assert googl["n_forecast_any_case"] == 0
    assert googl["revision_table"]["present"] is False
    meta = round_21_1["per_filer"]["META"]
    assert meta["passes"] is False
    assert meta["n_forecast_tokens"] == 0
    assert meta["n_outlook_tokens"] == 1
    assert meta["revision_table"]["present"] is False
    # Earlier verdicts still report.
    assert summary["round_13_3"]["guidance"]["verdict"] == "win"
    assert summary["round_13_3"]["sentiment"]["verdict"] == \
        "no edge"
    assert summary["round_14_2"]["verdict"] == "win"
    assert summary["round_14_3"]["guidance"]["verdict"] == "win"
    assert summary["round_15_1"]["guidance"]["verdict"] == "win"
    assert summary["round_15_1"]["guidance"]["cross_checks"] == {
        "a_sales_revenues_53500000": True,
        "a_operating_income_3900000": True,
        "b_table_b_agreement": True,
    }
    assert summary["round_15_2"]["verdict"] == "win"
    assert summary["round_15_3"]["verdict"] == "win"
    assert summary["round_16_3"]["verdict"] == "win"
    assert summary["round_17_3"]["verdict"] == "win"
    assert summary["round_18_1"]["verdict"] == "win"
    assert summary["round_18_2"]["verdict"] == "win"
    assert summary["round_18_3"]["verdict"] == "win"
    assert summary["round_18_3"]["outcome"] == "negative"
    assert summary["round_19_1"]["verdict"] == "win"
    assert summary["round_19_1"]["outcome"] == "negative"
    assert summary["round_19_2"]["verdict"] == "win"
    assert summary["round_19_3"]["verdict"] == "win"
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
