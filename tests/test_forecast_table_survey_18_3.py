"""Tests for the Round 18.3 second-filer forecast-table survey
(protocol §18.3).

The survey reads the three frozen non-Toyota exhibits in
``examples/earnings-guidance-2026-11-27.json`` (AAPL, ASML, SAP)
for a tabular forecast, with the Toyota exhibit in
``examples/earnings-guidance-toyota-2026-12-01.json`` as the
control. The detector is fixed in the protocol: a region
contains BOTH a column header token "Forecast" AND at least two
distinct row labels, each with a numeric value in that forecast
column. These tests prove the detector on synthetic texts BEFORE
the frozen fixtures are asserted on — prose outlook only,
historical tables only, one-label and no-number tables, and a
lowercase "forecast" must all fail; a two-label "Forecast" table
must pass; and the Toyota control must pass with exactly its
five Table A rows (the substring-label dedup: "revenues" inside
"sales revenues" is the same row, not a second one).

Expected survey outcome on the frozen fixtures: NEGATIVE — no
frozen non-Toyota exhibit carries a "Forecast" column header at
all (ASML 0 tokens, SAP 0, AAPL 0). That negative is the
published result, not a failure: the per-filer evidence pins
what each exhibit actually carries instead (ASML/SAP prose
outlook + historical tables; AAPL historical tables only, no
guidance at all). MSFT is not surveyed — no frozen MSFT exhibit
exists — and that absence is recorded, not filled.
"""

import json
from pathlib import Path

from scripts import survey_forecast_tables_18_3 as survey_mod

ROOT = Path(__file__).resolve().parent.parent
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"
TOYOTA_FIXTURE = (ROOT / "examples"
                  / "earnings-guidance-toyota-2026-12-01.json")


def _load_fixture(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _record(ticker):
    records = _load_fixture(GUIDANCE_FIXTURE)["filers"]
    return next(f for f in records if f["ticker"] == ticker)


def _toyota_record():
    return _load_fixture(TOYOTA_FIXTURE)["filers"][0]


# --- Detector on synthetic texts (synthetic-first) ---------------

def test_detector_passes_two_label_forecast_table():
    """A "Forecast" header region with two distinct row labels,
    each followed by numbers, passes."""
    text = ("Outlook for FY2027 Forecast Total net sales 44,000 "
            "45,000 Gross margin 56.0 57.0")
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is True
    assert result["n_forecast_tokens"] == 1
    assert result["labels_found"] == ["gross margin",
                                      "total net sales"]


def test_detector_fails_prose_outlook_only():
    """A prose outlook carries the labels and the numbers but
    no "Forecast" column header — it does NOT pass. Condition
    (a) does the work here."""
    text = ("ASML expects total net sales in Q4 2026 to be "
            "between \u20ac14.2 billion and \u20ac15.2 billion "
            "and gross margin around 57%.")
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0


def test_detector_fails_historical_table_only():
    """A historical financial-statement table has period
    columns and row labels with numbers, but no "Forecast"
    header — it does NOT pass."""
    text = ("CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS "
            "Three Months Ended September 26, 2026 Total net "
            "sales 11,700 Gross margin 57.5")
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0


def test_detector_fails_one_row_label_only():
    """A "Forecast" header with only ONE row label does NOT
    pass — the protocol requires at least two."""
    text = "Forecast Total net sales 44,000 45,000"
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 1
    assert result["regions"][0]["n_labels"] == 1


def test_detector_fails_labels_without_numbers():
    """A "Forecast" header with row labels but no numeric
    value after them does NOT pass."""
    text = "Forecast Total net sales Gross margin"
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is False
    assert result["regions"][0]["n_labels"] == 0


def test_detector_fails_lowercase_forecast():
    """A lowercase "forecast" in prose is NOT a column header
    — the token match is case-sensitive."""
    text = ("the company forecast total net sales of \u20ac44 "
            "billion and gross margin of 56%")
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0


def test_detector_region_ends_at_boundary():
    """A "Forecast" token whose region ends at the next
    "Table of Contents" marker before any row label does NOT
    pass."""
    text = ("Forecast of Consolidated Results Table of Contents "
            "Total net sales 44,000 Gross margin 56.0")
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is False
    assert result["regions"][0]["region_chars"] < 60


def test_detector_table_a_shape_counts_five_rows():
    """A Table A-shaped region counts exactly its five rows:
    substring labels ("revenues" inside "sales revenues",
    "net income" inside the longer net-income label) are the
    same row, not extra ones."""
    text = ("Forecast of Consolidated Results for FY2027 Sales "
            "revenues Operating income Income before income "
            "taxes Net income attributable to Toyota Motor "
            "Corporation Earnings per share attributable to "
            "Toyota Motor Corporation - Basic Million yen "
            "Full-year 53,500,000 5.6 3,900,000 3.6 4,960,000 "
            "-3.7 3,570,000 -7.2 299.95")
    result = survey_mod.detect_forecast_table(text)
    assert result["passes"] is True
    assert result["labels_found"] == [
        ("earnings per share attributable to toyota motor "
         "corporation - basic"),
        "income before income taxes",
        "net income attributable to toyota motor corporation",
        "operating income",
        "sales revenues",
    ]


# --- Control and frozen fixtures ----------------------------------

def test_control_passes_on_toyota_exhibit():
    """The detector MUST pass on the Toyota exhibit — Table A
    carries a "Forecast" column with five rows. If this fails,
    the detector is broken and the survey stops."""
    record = _toyota_record()
    result = survey_mod.survey_exhibit(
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


def test_asml_prose_outlook_only():
    """ASML: 0 "Forecast" tokens — the three lowercase
    "forecast" hits are prose/boilerplate ("demand forecasts",
    forward-looking-statement boilerplate), the guidance lives
    in a prose outlook (6 figures), and the only tables are
    historical Consolidated Statements with period columns."""
    record = _record("ASML")
    result = survey_mod.survey_exhibit(
        "ASML", record["exhibit_text"], record.get("guidance"))
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 3
    assert result["n_outlook_tokens"] == 9
    assert result["n_consolidated_statements"] == 5
    assert result["n_prose_guidance_figures"] == 6
    assert "prose outlook only" in result["finding"]
    assert "historical Consolidated Statements" in result["finding"]
    contexts = " ".join(result["forecast_contexts"])
    assert "demand forecasts" in contexts


def test_sap_prose_outlook_only():
    """SAP: 0 "Forecast" tokens — the one lowercase "forecast"
    hit is forward-looking-statement boilerplate, the guidance
    lives in a prose outlook (6 figures), and the only tables
    are historical Consolidated Statements with period
    columns."""
    record = _record("SAP")
    result = survey_mod.survey_exhibit(
        "SAP", record["exhibit_text"], record.get("guidance"))
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 1
    assert result["n_outlook_tokens"] == 10
    assert result["n_consolidated_statements"] == 4
    assert result["n_prose_guidance_figures"] == 6
    assert "prose outlook only" in result["finding"]
    assert "historical Consolidated Statements" in result["finding"]


def test_aapl_no_guidance_at_all():
    """AAPL: 0 "Forecast" tokens, 0 "forecast", 0 "outlook", 0
    prose guidance figures — the exhibit carries no guidance
    at all, only historical Condensed Consolidated Statements
    (all-caps, hence the case-insensitive count) with period
    columns."""
    record = _record("AAPL")
    result = survey_mod.survey_exhibit(
        "AAPL", record["exhibit_text"], record.get("guidance"))
    assert result["passes"] is False
    assert result["n_forecast_tokens"] == 0
    assert result["n_forecast_any_case"] == 0
    assert result["n_outlook_tokens"] == 0
    assert result["n_consolidated_statements"] == 2
    assert result["n_prose_guidance_figures"] == 0
    assert result["prose_guidance_status"] == "UNKNOWN"
    assert "no guidance at all" not in result["finding"]
    assert "historical Consolidated Statements" in result["finding"]


# --- Survey outcome, order and selection --------------------------

def test_survey_outcome_negative_on_frozen_fixtures():
    """The survey is complete over all three frozen exhibits
    with the Toyota control passing, and none passes — the
    outcome is NEGATIVE with per-filer evidence, and MSFT is
    recorded as not surveyed (no frozen exhibit exists)."""
    result = survey_mod.run_survey(GUIDANCE_FIXTURE, TOYOTA_FIXTURE)
    assert result["control_passes"] is True
    assert result["survey_order"] == ["ASML", "SAP", "AAPL"]
    assert set(result["per_filer"]) == {"ASML", "SAP", "AAPL"}
    assert all(not r["passes"]
               for r in result["per_filer"].values())
    assert result["second_filer"] is None
    assert result["outcome"] == "negative"
    assert result["msft"]["surveyed"] is False
    assert "no frozen MSFT exhibit" in result["msft"]["reason"]


def test_no_email_address_in_survey_result():
    """The EDGAR contact email goes nowhere in this survey —
    the result carries no email address."""
    result = survey_mod.run_survey(GUIDANCE_FIXTURE, TOYOTA_FIXTURE)
    dumped = json.dumps(result)
    assert "@" not in dumped


def _write_fixture(tmp_path, name, filers):
    path = tmp_path / name
    path.write_text(json.dumps({"filers": filers}),
                    encoding="utf-8")
    return path


def _filer(ticker, text):
    return {"ticker": ticker, "exhibit_text": text,
            "guidance": {"status": "UNKNOWN", "reason": "none"}}


def test_selection_first_passing_filer_in_order(tmp_path):
    """Selection rule (fixed): the FIRST filer in the survey
    order whose exhibit passes is the second filer — ASML
    passing selects ASML even though SAP also passes."""
    passing = ("Forecast Total net sales 44,000 45,000 "
               "Gross margin 56.0 57.0")
    prose = ("expects total net sales to be between 44 and 45 "
             "and gross margin around 56%")
    guidance_path = _write_fixture(tmp_path, "guidance.json", [
        _filer("AAPL", prose),
        _filer("ASML", passing),
        _filer("SAP", passing),
    ])
    toyota_path = _write_fixture(tmp_path, "toyota.json", [
        _filer("TM", "Forecast of Consolidated Results for "
                     "FY2027 Sales revenues Operating income "
                     "Income before income taxes Net income "
                     "attributable to Toyota Motor Corporation "
                     "Earnings per share attributable to Toyota "
                     "Motor Corporation - Basic Million yen "
                     "Full-year 53,500,000 5.6 3,900,000 3.6 "
                     "4,960,000 -3.7 3,570,000 -7.2 299.95"),
    ])
    result = survey_mod.run_survey(guidance_path, toyota_path)
    assert result["control_passes"] is True
    assert result["outcome"] == "second_filer"
    assert result["second_filer"] == "ASML"


def test_selection_skips_failing_filer_to_next(tmp_path):
    """ASML failing and SAP passing selects SAP — the order
    is ASML, then SAP, then AAPL."""
    passing = ("Forecast Total net sales 44,000 45,000 "
               "Gross margin 56.0 57.0")
    prose = ("expects total net sales to be between 44 and 45 "
             "and gross margin around 56%")
    guidance_path = _write_fixture(tmp_path, "guidance.json", [
        _filer("AAPL", prose),
        _filer("ASML", prose),
        _filer("SAP", passing),
    ])
    toyota_path = _write_fixture(tmp_path, "toyota.json", [
        _filer("TM", "Forecast Sales revenues Operating income "
                     "1,000 2,000"),
    ])
    result = survey_mod.run_survey(guidance_path, toyota_path)
    assert result["outcome"] == "second_filer"
    assert result["second_filer"] == "SAP"


def test_control_failure_stops_survey(tmp_path):
    """If the control fails, the detector is broken: no filer
    is surveyed and the outcome is control_failed."""
    prose = "expects total net sales to be between 44 and 45"
    guidance_path = _write_fixture(tmp_path, "guidance.json", [
        _filer("AAPL", prose),
        _filer("ASML", prose),
        _filer("SAP", prose),
    ])
    toyota_path = _write_fixture(tmp_path, "toyota.json", [
        _filer("TM", "no forecast table here at all"),
    ])
    result = survey_mod.run_survey(guidance_path, toyota_path)
    assert result["control_passes"] is False
    assert result["outcome"] == "control_failed"
    assert result["per_filer"] == {}
    assert result["second_filer"] is None


def test_main_exits_zero_on_complete_negative_survey(tmp_path):
    """main() exits 0 when the survey is complete — a NEGATIVE
    outcome is a complete survey, not a failure — and writes
    the JSON when --output is given."""
    output = tmp_path / "survey-18-3.json"
    code = survey_mod.main(["--output", str(output)])
    assert code == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["outcome"] == "negative"


# --- Wiring: the eval's round_18_3 section ----------------------

def test_eval_round_18_3_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 18.3 verdict in a new
    round_18_3 section (win: the survey is complete over all
    three frozen exhibits with the Toyota control passing, and
    the negative is published with per-filer evidence — the
    protocol's win condition names the published negative as
    meeting it), keeps the earlier verdicts, and still exits 0
    on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-07", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_18_3 = summary["round_18_3"]
    assert round_18_3["verdict"] == "win"
    assert round_18_3["outcome"] == "negative"
    assert round_18_3["second_filer"] is None
    assert round_18_3["control_passes"] is True
    control = round_18_3["control"]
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
    per_filer = round_18_3["per_filer"]
    assert set(per_filer) == {"ASML", "SAP", "AAPL"}
    assert per_filer["ASML"]["n_forecast_tokens"] == 0
    assert per_filer["ASML"]["n_prose_guidance_figures"] == 6
    assert per_filer["SAP"]["n_forecast_tokens"] == 0
    assert per_filer["SAP"]["n_prose_guidance_figures"] == 6
    assert per_filer["AAPL"]["n_forecast_tokens"] == 0
    assert per_filer["AAPL"]["n_prose_guidance_figures"] == 0
    assert round_18_3["msft"]["surveyed"] is False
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
