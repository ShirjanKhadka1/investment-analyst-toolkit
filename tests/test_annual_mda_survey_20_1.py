"""Tests for the Round 20.1 annual-filing outlook survey: MD&A
of the most recent 10-K / 20-F (protocol §20.1).

The survey reads the MD&A sections frozen by
``scripts/fetch_annual_mda_20_1.py``
(``examples/annual-mda-{aapl,msft,asml,sap}-2026-12-08.json`` —
most recent 10-K / 20-F per filer as of the build date, per the
submissions index) for a tabular forecast, with the Toyota
exhibit in
``examples/earnings-guidance-toyota-2026-12-01.json`` as the
control. The detector is fixed in the protocol and REUSED from
18.3 — ``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py``, not rewritten: a
region contains BOTH a column header token "Forecast" AND at
least two distinct row labels, each with a numeric value in
that forecast column. These tests prove the control, the frozen
MD&A fixtures, and the survey evidence — no synthetic detector
tests here, the detector is 18.3's and is already proven there.

Expected survey outcome on the frozen fixtures: NEGATIVE — the
two frozen MD&A sections carry no tabular forecast under the
fixed detector, and the other two filers are UNKNOWN:

* AAPL (10-K, filed 2026-11-03): MD&A frozen, 17,631 chars —
  0 "Forecast" tokens, 0 "forecast" any case, 0 "outlook", 0
  outlook-header tables, 0 prose guidance figures; its only
  tables are historical Consolidated Statements.
* SAP (20-F, filed 2026-02-26): MD&A frozen, 86,338 chars —
  1 "Forecast" token (an IDC report title in a footnote, whose
  region carries 0 row labels), 6 "forecast" any case, 23
  "outlook", 0 prose guidance figures — and 5 outlook-header
  tables (evidence, not passes): the "Performance Against Our
  Outlook for 2025" comparison table and the forward "Outlook
  for 2026" table under "Financial Targets and Prospects",
  both headed "Outlook", never "Forecast".
* MSFT (10-K, filed 2026-07-29): UNKNOWN — the fixed end
  marker never matches the Item 7A section heading in the
  flattened text (its only occurrences are the table of
  contents and a cross-reference).
* ASML (20-F, filed 2026-02-25): UNKNOWN — the fixed start
  marker occurs exactly once in the whole filing, in the back
  index, never as a section heading.

That negative is the published result, not a failure: the
per-filer evidence pins what each MD&A actually carries. No
filer passes the detector, so there is no second-stage
shape-rules commit and no parse commit — the selection rule is
fixed (first passing filer in AAPL, MSFT, ASML, SAP order).

Two build-time findings about the protocol's extraction wording
are pinned here, because the protocol assumes facts the real
filings do not have (see ``fetch_annual_mda_20_1.py``): (1)
``normalize_text`` does NOT map curly apostrophes to straight,
so the matcher maps U+2019/U+2018 at search time only and the
frozen text keeps the curly apostrophe ("Management\u2019s");
(2) "first occurrence" is not the section — each marker occurs
1-8 times (table of contents, cross-references, back index) —
so the frozen section runs from the first SECTION-HEADING
occurrence of the start marker to the first section-heading
occurrence of the end marker after it.
"""

import json
import re
from pathlib import Path

from scripts import survey_forecast_tables_20_1 as survey_mod

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = (ROOT / "examples"
                  / "earnings-guidance-toyota-2026-12-01.json")
FIXTURES = {
    ticker: ROOT / "examples" / f"annual-mda-{ticker.lower()}-2026-12-08.json"
    for ticker in ("AAPL", "MSFT", "ASML", "SAP")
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

def test_aapl_fixture_provenance_and_mda():
    """The frozen AAPL fixture is the protocol's fixed target —
    the most recent 10-K as of the build date (filed
    2026-11-03, accession 0000320193-26-000026) — with the MD&A
    section frozen from the Item 7 heading to the Item 7A
    heading. The stored matched start string keeps the curly
    apostrophe the flattened text carries (normalize_text does
    NOT map it to straight)."""
    payload = _load_fixture("AAPL")
    assert payload["as_of"] == "2026-12-08"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "AAPL"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-11-03"
    assert filing["accession_number"] == "0000320193-26-000026"
    assert filing["document"] == "aapl-20260926.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/320193/"
        "000032019326000026/aapl-20260926.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 17631
    assert mda["start_span"] == [141413, 141498]
    assert mda["end_span"] == [159044, 159102]
    assert mda["start_marker_matched"] == (
        "Management\u2019s Discussion and Analysis of Financial "
        "Condition and Results of Operations")
    assert mda["end_marker_matched"] == (
        "Quantitative and Qualitative Disclosures About Market Risk")
    # 5 start occurrences, exactly one a section heading; 2 end
    # occurrences, exactly one a section heading. The literal
    # first occurrence of each is the table of contents.
    assert len(mda["start_occurrences"]) == 5
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "mention", "mention", "heading", "mention"]
    assert len(mda["end_occurrences"]) == 2
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "heading"]
    text = record["mda_text"]
    assert len(text) == 17631
    assert text.startswith(
        "Management\u2019s Discussion and Analysis of Financial "
        "Condition and Results of Operations The following "
        "discussion should be read in conjunction with the "
        "consolidated financial statements")
    assert "Total net sales" in text
    assert "The Company is exposed to economic risk" not in text


def test_msft_fixture_unknown_end_marker():
    """MSFT's most recent 10-K (filed 2026-07-29, accession
    0001193125-26-323660) is UNKNOWN: the start marker's
    section heading exists (Item 7, all caps, at 175712) but
    the end marker occurs only twice — table of contents and
    a cross-reference — never as the Item 7A section heading
    after the start, so no MD&A end exists to freeze."""
    payload = _load_fixture("MSFT")
    record = payload["filers"][0]
    assert record["ticker"] == "MSFT"
    filing = record["filing"]
    assert filing["form"] == "10-K"
    assert filing["filed"] == "2026-07-29"
    assert filing["accession_number"] == "0001193125-26-323660"
    assert filing["document"] == "msft-20260630.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000119312526323660/msft-20260630.htm")
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert mda["start_span"] == [175712, 175797]
    assert mda["start_marker_matched"] == (
        "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
        "CONDITION AND RESULTS OF OPERATIONS")
    assert mda["end_span"] is None
    assert mda["end_marker_matched"] is None
    assert len(mda["start_occurrences"]) == 6
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "mention", "mention", "heading", "mention",
        "mention"]
    assert len(mda["end_occurrences"]) == 2
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "mention"]
    assert "never as a section heading after the MD&A start" in mda[
        "reason"]


def test_asml_fixture_unknown_start_marker():
    """ASML's most recent 20-F (filed 2026-02-25, accession
    0001628280-26-011378) is UNKNOWN: the start marker occurs
    exactly once in the whole 1.37M-char filing, in the
    back-of-document index — never as a section heading — so
    there is no MD&A start to freeze."""
    payload = _load_fixture("ASML")
    record = payload["filers"][0]
    assert record["ticker"] == "ASML"
    filing = record["filing"]
    assert filing["form"] == "20-F"
    assert filing["filed"] == "2026-02-25"
    assert filing["accession_number"] == "0001628280-26-011378"
    assert filing["document"] == "asml-20251231.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/937966/"
        "000162828026011378/asml-20251231.htm")
    mda = record["mda"]
    assert mda["status"] == "unknown"
    assert record["mda_text"] is None
    assert record["guidance"] is None
    assert mda["start_span"] is None
    assert mda["end_span"] is None
    assert len(mda["start_occurrences"]) == 1
    assert mda["start_occurrences"][0]["classification"] == "mention"
    assert len(mda["end_occurrences"]) == 1
    assert mda["end_occurrences"][0]["classification"] == "mention"
    assert "never as a section heading" in mda["reason"]


def test_sap_fixture_provenance_and_mda():
    """The frozen SAP fixture is the protocol's fixed target —
    the most recent 20-F as of the build date (filed
    2026-02-26, accession 0001104659-26-020058) — with the MD&A
    section frozen from the Item 5 heading to the Item 6
    heading. 8 start occurrences, exactly one a section
    heading; 7 end occurrences, exactly one a section
    heading. The literal first occurrence of each is the table
    of contents."""
    payload = _load_fixture("SAP")
    assert payload["as_of"] == "2026-12-08"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "SAP"
    filing = record["filing"]
    assert filing["form"] == "20-F"
    assert filing["filed"] == "2026-02-26"
    assert filing["accession_number"] == "0001104659-26-020058"
    assert filing["document"] == "sap-20251231x20f.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/1000184/"
        "000110465926020058/sap-20251231x20f.htm")
    mda = record["mda"]
    assert mda["status"] == "frozen"
    assert mda["mda_chars"] == 86338
    assert mda["start_span"] == [318042, 318086]
    assert mda["end_span"] == [404380, 404422]
    assert mda["start_marker_matched"] == (
        "OPERATING AND FINANCIAL REVIEW AND PROSPECTS")
    assert mda["end_marker_matched"] == (
        "DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES")
    assert len(mda["start_occurrences"]) == 8
    assert [o["classification"] for o in mda["start_occurrences"]] == [
        "mention", "mention", "mention", "mention", "mention",
        "heading", "mention", "mention"]
    assert len(mda["end_occurrences"]) == 7
    assert [o["classification"] for o in mda["end_occurrences"]] == [
        "mention", "mention", "mention", "heading", "mention",
        "mention", "mention"]
    text = record["mda_text"]
    assert len(text) == 86338
    assert text.startswith(
        "OPERATING AND FINANCIAL REVIEW AND PROSPECTS Overview "
        "For information on our principal sources of revenue")
    assert "Performance Against Our Outlook for 2025" in text
    assert "Financial Targets and Prospects" in text
    assert "Outlook for 2026" in text


def test_fixtures_carry_no_email_address():
    """The EDGAR contact email goes into the SEC User-Agent
    only — no frozen fixture carries an email address (contact
    addresses are redacted at record time)."""
    for ticker in ("AAPL", "MSFT", "ASML", "SAP"):
        assert EMAIL_RE.search(
            FIXTURES[ticker].read_text(encoding="utf-8")) is None


def test_frozen_mda_prose_guidance_unknown():
    """The 13.3 prose parse on both frozen MD&A sections is
    UNKNOWN with 0 figures: neither MD&A states a forward
    guidance figure in an 'expect' context parseable by
    toolkit.guidance — AAPL's MD&A reports results with no
    outlook section at all, and SAP's outlook is tabular
    ('Outlook for 2026'), not prose."""
    for ticker in ("AAPL", "SAP"):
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


def test_aapl_no_tabular_forecast():
    """AAPL: 0 "Forecast" tokens, 0 "forecast" any case, 0
    "outlook", 0 outlook-header tables — the MD&A carries no
    outlook section at all. Its only tables are historical
    Consolidated Statements with period columns."""
    result = survey_mod.run_survey()["per_filer"]["AAPL"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 0
    assert result["forecast_contexts"] == []
    assert result["n_outlook_tokens"] == 0
    assert result["n_consolidated_statements"] == 1
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert result["outlook_header"]["n_tables"] == 0
    assert result["outlook_header"]["n_outlook_header_tokens"] == 0
    assert "historical Consolidated Statements tables" in result[
        "finding"]


def test_sap_no_forecast_header_but_outlook_tables():
    """SAP: exactly 1 "Forecast" token — an IDC report title in
    a footnote ("IDC Worldwide Enterprise Resource Planning
    Applications Software Forecast, 2025-2029"), whose region
    carries 0 row labels — so the fixed detector does not pass.
    The 6 case-insensitive "forecast" hits are that title plus
    "forecasted" hedging prose. But the MD&A carries 5
    outlook-header tables (evidence, not passes): the
    "Performance Against Our Outlook for 2025" comparison
    table and the forward "Outlook for 2026" table."""
    result = survey_mod.run_survey()["per_filer"]["SAP"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 1
    assert result["n_forecast_any_case"] == 6
    assert result["n_outlook_tokens"] == 23
    assert result["n_consolidated_statements"] == 4
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert result["detection"]["regions"] == [{
        "labels": [],
        "n_labels": 0,
        "region_chars": 296,
        "region_end": 9113,
        "region_start": 8817,
        "token_span_end": 8825,
        "token_span_start": 8817,
    }]
    assert any("IDC Worldwide Enterprise Resource Planning "
               "Applications Software Forecast" in ctx
               for ctx in result["forecast_contexts"])
    outlook = result["outlook_header"]
    assert outlook["n_outlook_header_tokens"] == 9
    assert outlook["n_tables"] == 5
    assert [t["token_span_start"] for t in outlook["tables"]] == [
        9155, 9700, 9727, 80702, 81102]
    # The forward "Outlook for 2026" table (token @81102) and
    # the "Performance Against Our Outlook for 2025" table
    # (tokens @9155/@9700/@9727) both carry the same five
    # outlook metrics as row labels.
    by_span = {t["token_span_start"]: t for t in outlook["tables"]}
    assert by_span[81102]["labels"] == [
        "cloud and software revenue",
        "cloud revenue",
        "free cash flow",
        "operating profit",
        "research and development",
    ]
    assert by_span[9700]["labels"] == [
        "cloud and software revenue",
        "cloud revenue",
        "free cash flow",
        "operating margin",
        "operating profit",
    ]


def test_sap_outlook_for_2026_table_figures():
    """The forward "Outlook for 2026" table in SAP's frozen
    MD&A is real, numeric, and headed "Outlook", never
    "Forecast" — cloud revenue €25.8-26.2 billion, cloud and
    software revenue €36.3-36.8 billion, operating profit
    (non-IFRS) €11.9-12.3 billion, free cash flow approximately
    €10 billion. The fixed detector does not count it: that is
    the binding constraint the blunt section names, and the
    table is published here as evidence, not as a pass."""
    text = _record("SAP")["mda_text"]
    table = text[80702:82600]
    assert "Outlook for 2026" in table
    assert "Cloud revenue \u20ac21.02 billion \u20ac25.8 billion to " \
        "\u20ac26.2 billion" in table
    assert "Cloud and software revenue \u20ac32.54 billion " \
        "\u20ac36.3 billion to \u20ac36.8 billion" in table
    assert "Operating profit (non-IFRS) \u20ac10.42 billion " \
        "\u200b \u20ac11.9 billion to \u20ac12.3 billion" in table
    assert "Free cash flow" in table
    assert "Approximately \u20ac10 billion" in table
    assert "Forecast" not in table


# --- Survey outcome and selection --------------------------------

def test_survey_outcome_negative_on_frozen_fixtures():
    """The survey is complete over the two frozen MD&A sections
    (AAPL, SAP) with the Toyota control passing, and neither
    passes — the outcome is NEGATIVE with per-filer evidence,
    MSFT and ASML UNKNOWN with their exact reasons, and no
    second filer is selected."""
    result = survey_mod.run_survey()
    assert result["protocol"] == "docs/round-20-protocol.md §20.1"
    assert result["survey_order"] == ["AAPL", "MSFT", "ASML", "SAP"]
    assert result["control_passes"] is True
    assert result["surveyed"] == ["AAPL", "SAP"]
    assert set(result["per_filer"]) == {"AAPL", "SAP"}
    assert result["per_filer"]["AAPL"]["passes"] is False
    assert result["per_filer"]["SAP"]["passes"] is False
    assert set(result["unknown"]) == {"ASML", "MSFT"}
    assert "never as a section heading after the MD&A start" in \
        result["unknown"]["MSFT"]
    assert "never as a section heading" in result["unknown"]["ASML"]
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
    output = tmp_path / "survey-20-1.json"
    code = survey_mod.main(["--output", str(output)])
    assert code == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["outcome"] == "negative"


# --- Wiring: the eval's round_20_1 section ----------------------

def test_eval_round_20_1_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 20.1 verdict in a new
    round_20_1 section (win: the survey is complete over the
    two frozen MD&A sections with the Toyota control passing,
    and the negative is published with evidence — the
    protocol's win condition names the published negative as
    meeting it), keeps the earlier verdicts, and still exits 0
    on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-08", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_20_1 = summary["round_20_1"]
    assert round_20_1["verdict"] == "win"
    assert round_20_1["outcome"] == "negative"
    assert round_20_1["second_filer"] is None
    assert round_20_1["control_passes"] is True
    assert round_20_1["surveyed"] == ["AAPL", "SAP"]
    assert set(round_20_1["unknown"]) == {"ASML", "MSFT"}
    control = round_20_1["control"]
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
    aapl = round_20_1["per_filer"]["AAPL"]
    assert aapl["passes"] is False
    assert aapl["n_forecast_tokens"] == 0
    assert aapl["n_forecast_any_case"] == 0
    assert aapl["n_outlook_tokens"] == 0
    assert aapl["outlook_header"]["n_tables"] == 0
    assert aapl["n_prose_guidance_figures"] == 0
    sap = round_20_1["per_filer"]["SAP"]
    assert sap["passes"] is False
    assert sap["n_forecast_tokens"] == 1
    assert sap["n_forecast_any_case"] == 6
    assert sap["n_outlook_tokens"] == 23
    assert sap["outlook_header"]["n_tables"] == 5
    assert sap["outlook_header"]["n_outlook_header_tokens"] == 9
    assert sap["n_prose_guidance_figures"] == 0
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
