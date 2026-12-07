"""Tests for the Round 19.1 fresh-exhibit second-filer survey:
MSFT (protocol §19.1).

The survey reads the fresh MSFT exhibit frozen by
``scripts/fetch_msft_exhibit_19_1.py``
(``examples/msft-exhibit-2026-12-07.json`` — Q3 2026 earnings
exhibit 99.1, filed 2026-10-28, accession 0001193125-26-436122,
fetched live from EDGAR) for a tabular forecast, with the
Toyota exhibit in
``examples/earnings-guidance-toyota-2026-12-01.json`` as the
control. The detector is fixed in the protocol and REUSED from
18.3 — ``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py``, not rewritten: a
region contains BOTH a column header token "Forecast" AND at
least two distinct row labels, each with a numeric value in
that forecast column. These tests prove the control and the
frozen MSFT fixture — no synthetic detector tests here, the
detector is 18.3's and is already proven there.

Expected survey outcome on the frozen fixtures: NEGATIVE — the
MSFT exhibit carries no "Forecast" column header at all (0
tokens, 0 "forecast" any case). Its one "outlook" token is the
"Business Outlook" section, which defers guidance to the
earnings conference call ("Microsoft will provide
forward-looking guidance in connection with this quarterly
earnings announcement on its earnings conference call and
webcast") — no guidance figure in the exhibit (the 13.3 prose
parse is UNKNOWN, 0 figures), and the only tables are
historical statements with period columns (Income Statements,
Comprehensive Income Statements, Balance Sheets, Cash Flows
Statements). That negative is the published result, not a
failure: the per-filer evidence pins what the exhibit actually
carries instead. No second filer is selected, so there is no
second-stage shape-rules commit and no parse commit — the
selection rule is fixed (MSFT, one shot).
"""

import json
import re
from pathlib import Path

from scripts import survey_forecast_tables_19_1 as survey_mod

ROOT = Path(__file__).resolve().parent.parent
MSFT_FIXTURE = ROOT / "examples" / "msft-exhibit-2026-12-07.json"
TOYOTA_FIXTURE = (ROOT / "examples"
                  / "earnings-guidance-toyota-2026-12-01.json")

# The secrets gate's email pattern (toolkit.guidance._EMAIL_RE):
# a bare "@microsoft" handle in the exhibit's "About Microsoft"
# boilerplate is NOT an email address and must not trip it.
EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _load_fixture(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _msft_record():
    return _load_fixture(MSFT_FIXTURE)["filers"][0]


def _toyota_record():
    return _load_fixture(TOYOTA_FIXTURE)["filers"][0]


# --- Frozen fixture: provenance and flattening -------------------

def test_msft_fixture_provenance():
    """The frozen MSFT fixture is the protocol's fixed target
    exhibit — Q3 2026 exhibit 99.1, filed 2026-10-28, accession
    0001193125-26-436122 — with the full plain text frozen."""
    payload = _load_fixture(MSFT_FIXTURE)
    assert payload["as_of"] == "2026-12-07"
    assert len(payload["filers"]) == 1
    record = payload["filers"][0]
    assert record["ticker"] == "MSFT"
    filing = record["filing"]
    assert filing["form"] == "8-K"
    assert filing["exhibit"] == "99.1"
    assert filing["filed"] == "2026-10-28"
    assert filing["accession_number"] == "0001193125-26-436122"
    assert filing["document"] == "msft-ex99_1.htm"
    assert filing["url"] == (
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000119312526436122/msft-ex99_1.htm")
    text = record["exhibit_text"]
    assert len(text) > 10000
    assert text.startswith("EX-99.1")
    assert "Microsoft Announces First Quarter Results" in text
    assert "Revenue was $92.3 billion" in text


def test_msft_fixture_carries_no_email_address():
    """The EDGAR contact email goes into the SEC User-Agent
    only — the frozen fixture carries no email address (the
    press-contact address is redacted at record time; the one
    "@" in the text is the "@microsoft" handle in the "About
    Microsoft" boilerplate, which is not an email address)."""
    assert EMAIL_RE.search(
        Path(MSFT_FIXTURE).read_text(encoding="utf-8")) is None


def test_msft_prose_guidance_unknown():
    """The 13.3 prose parse on the frozen MSFT exhibit is
    UNKNOWN with 0 figures: the exhibit reports results
    (revenue $92.3 billion, up 19%) and defers guidance to the
    earnings call — no forward guidance figure is parseable."""
    record = _msft_record()
    guidance = record["guidance"]
    assert guidance["status"] == "UNKNOWN"
    assert guidance.get("figures") in (None, [])


# --- Control and frozen MSFT exhibit -----------------------------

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


def test_msft_no_tabular_forecast():
    """MSFT: 0 "Forecast" tokens, 0 "forecast" any case — the
    exhibit carries no tabular forecast at all. The one
    "outlook" token is the "Business Outlook" section deferring
    guidance to the earnings conference call, and the prose
    guidance parse is UNKNOWN with 0 figures."""
    result = survey_mod.run_survey()["per_filer"]["MSFT"]
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 0
    assert result["forecast_contexts"] == []
    assert result["n_outlook_tokens"] == 1
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert "prose outlook only" in result["finding"]


def test_msft_historical_tables_only():
    """MSFT's only tables are historical statements with period
    columns — Income Statements, Comprehensive Income
    Statements, Balance Sheets, Cash Flows Statements — none
    headed "Consolidated Statements" (the 18.3 detector's
    count stays 0) and none carrying a "Forecast" column."""
    text = _msft_record()["exhibit_text"]
    assert text.count("INCOME STATEMENTS") == 2
    assert text.count("BALANCE SHEETS") == 1
    assert "CASH FLOWS STATEMENTS" in text
    assert "Three Months Ended September 30, 2026" in text
    assert "Business Outlook" in text
    assert ("will provide forward-looking guidance in connection "
            "with this quarterly earnings announcement on its "
            "earnings conference call and webcast") in text


# --- Survey outcome and selection --------------------------------

def test_survey_outcome_negative_on_frozen_fixtures():
    """The survey is complete over the fresh MSFT exhibit with
    the Toyota control passing, and MSFT does not pass — the
    outcome is NEGATIVE with per-filer evidence, and no second
    filer is selected."""
    result = survey_mod.run_survey(MSFT_FIXTURE, TOYOTA_FIXTURE)
    assert result["protocol"] == "docs/round-19-protocol.md §19.1"
    assert result["survey_ticker"] == "MSFT"
    assert result["control_passes"] is True
    assert set(result["per_filer"]) == {"MSFT"}
    assert result["per_filer"]["MSFT"]["passes"] is False
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert "no tabular forecast" in result["reason"]


def test_control_failure_stops_survey(tmp_path):
    """If the control fails, the detector is broken: MSFT is
    not surveyed and the outcome is control_failed."""
    toyota_path = tmp_path / "toyota.json"
    toyota_path.write_text(json.dumps({"filers": [{
        "ticker": "TM",
        "exhibit_text": "no forecast table here at all",
        "guidance": {"status": "UNKNOWN", "reason": "none"},
    }]}), encoding="utf-8")
    result = survey_mod.run_survey(MSFT_FIXTURE, toyota_path)
    assert result["control_passes"] is False
    assert result["outcome"] == "control_failed"
    assert result["per_filer"] == {}
    assert result["second_filer"] is None


def test_no_email_address_in_survey_result():
    """The EDGAR contact email goes nowhere in this survey —
    the result carries no email address."""
    result = survey_mod.run_survey(MSFT_FIXTURE, TOYOTA_FIXTURE)
    dumped = json.dumps(result)
    assert "@" not in dumped


def test_main_exits_zero_on_complete_negative_survey(tmp_path):
    """main() exits 0 when the survey is complete — a NEGATIVE
    outcome is a complete survey, not a failure — and writes
    the JSON when --output is given."""
    output = tmp_path / "survey-19-1.json"
    code = survey_mod.main(["--output", str(output)])
    assert code == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["outcome"] == "negative"


# --- Wiring: the eval's round_19_1 section ----------------------

def test_eval_round_19_1_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 19.1 verdict in a new
    round_19_1 section (win: the survey is complete over the
    fresh MSFT exhibit with the Toyota control passing, and
    the negative is published with evidence — the protocol's
    win condition names the published negative as meeting it),
    keeps the earlier verdicts, and still exits 0 on the
    11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-07", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_19_1 = summary["round_19_1"]
    assert round_19_1["verdict"] == "win"
    assert round_19_1["outcome"] == "negative"
    assert round_19_1["second_filer"] is None
    assert round_19_1["control_passes"] is True
    control = round_19_1["control"]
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
    msft = round_19_1["per_filer"]["MSFT"]
    assert msft["passes"] is False
    assert msft["n_forecast_tokens"] == 0
    assert msft["n_forecast_any_case"] == 0
    assert msft["n_outlook_tokens"] == 1
    assert msft["n_prose_guidance_figures"] == 0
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
