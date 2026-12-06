"""Tests for Round 15, PR 15.1: the forecast-table reader +
FY2027 horizon (protocol §15.1).

SYNTHETIC FIRST, in file order: the reader is proven on
synthetic tables — different fiscal year, different figures,
a "Billion yen" unit table, a table with one metric missing
(that metric UNKNOWN), a table with no "Full-year" row (whole
table UNKNOWN), a table with a duplicated label (that metric
UNKNOWN), and text with no forecast section at all — BEFORE
any test runs it on the Toyota fixture. The Toyota tests then
check the frozen fixture, the span discipline, both
pre-registered cross-checks, the ``guidance_for_record``
fallback wiring, and that the FY2027 horizon extension leaves
the prose parser's AAPL/ASML/SAP results unchanged (verified
against the pre-change run, not assumed).

The two published 14.3 figures (sales revenues 53,500,000;
operating income 3,900,000) are cross-checks, never targets:
the rule is structural, and a mismatch would be published as
a failure, not tuned away.
"""

import json
from pathlib import Path

from toolkit import guidance, table_guidance

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = ROOT / "examples" / "earnings-guidance-toyota-2026-12-01.json"
FIXTURE_2026 = ROOT / "examples" / "earnings-guidance-2026-11-27.json"

_LABELS = table_guidance.METRIC_LABELS


def _synthetic_table(year="2030", prior="2029", units="Million yen",
                     figures="10,000,000 2.5 1,000,000 1.0 1,200,000 "
                             "-1.5 800,000 -2.0 150.25",
                     labels=None, full_year=True):
    """One flattened-text forecast table. ``labels`` defaults to
    all five labels in order; pass a shorter list (with the
    matching ``units``/``figures``) for a missing-column table.
    """
    labels = list(_LABELS) if labels is None else labels
    header = (f"3. Forecast of Consolidated Results for FY{year} "
              f"(April 1, {int(year) - 1} through March 31, {year}) "
              f"(% of change from FY{prior}) "
              + " ".join(labels) + " ")
    units_line = " ".join([f"{units} %"] * 4 + ["Yen"])
    body = header + units_line
    if full_year:
        body += f" Full-year {figures}"
    return body + " (Note) Revisions to the forecast: none"


def _assert_spans(text, figures):
    """Every figure's span is an offset into the exhibit text
    and its span text is exactly its value token."""
    for figure in figures:
        assert text[figure["span_start"]:figure["span_end"]] \
            == figure["span_text"]
        assert figure["span_text"].replace(",", "") == (
            str(int(figure["value"]))
            if figure["value"] == int(figure["value"])
            else str(figure["value"]))
        assert figure["span_start"] < figure["span_end"]
        assert figure["source"] == "table"


# --- Synthetic tables: the reader, proven before Toyota -------

def test_synthetic_different_year_different_figures():
    text = _synthetic_table()
    parsed = table_guidance.parse_forecast_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2030"
    figures = parsed["figures"]
    assert len(figures) == 5
    assert [f["metric"] for f in figures] == list(_LABELS)
    assert [f["value"] for f in figures] == [
        10000000.0, 1000000.0, 1200000.0, 800000.0, 150.25]
    assert [f["unit"] for f in figures] == [
        "JPY million"] * 4 + ["JPY"]
    assert [f["currency"] for f in figures] == ["JPY"] * 5
    assert [f["qualifier"] for f in figures] == [
        "2.5% vs FY2029", "1.0% vs FY2029", "-1.5% vs FY2029",
        "-2.0% vs FY2029", None]
    _assert_spans(text, figures)


def test_synthetic_billion_yen_units():
    text = _synthetic_table(
        year="2028", prior="2027", units="Billion yen",
        figures="60,500 3.1 4,200 2.0 5,100 -1.0 3,900 -0.5 410.75")
    parsed = table_guidance.parse_forecast_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2028"
    figures = parsed["figures"]
    assert len(figures) == 5
    assert [f["value"] for f in figures] == [
        60500.0, 4200.0, 5100.0, 3900.0, 410.75]
    # The unit word is recorded, never hardcoded to "Million".
    assert [f["unit"] for f in figures] == [
        "JPY billion"] * 4 + ["JPY"]
    assert [f["qualifier"] for f in figures] == [
        "3.1% vs FY2027", "2.0% vs FY2027", "-1.0% vs FY2027",
        "-0.5% vs FY2027", None]
    _assert_spans(text, figures)


def test_synthetic_one_metric_missing_is_unknown():
    # A coherent table with the "Operating income" column
    # removed entirely (label, unit token, data pair): that
    # metric is UNKNOWN, the other four still parse with
    # their own figures and units.
    labels = [label for label in _LABELS
              if label != "Operating income"]
    header = ("3. Forecast of Consolidated Results for FY2031 "
              "(April 1, 2030 through March 31, 2031) "
              "(% of change from FY2030) " + " ".join(labels) + " ")
    units_line = " ".join(["Million yen %"] * 3 + ["Yen"])
    text = (header + units_line
            + " Full-year 10,000,000 2.5 1,200,000 -1.5 800,000 "
              "-2.0 150.25 (Note) Revisions: none")
    parsed = table_guidance.parse_forecast_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2031"
    figures = parsed["figures"]
    assert [f["metric"] for f in figures] == labels
    assert [f["value"] for f in figures] == [
        10000000.0, 1200000.0, 800000.0, 150.25]
    assert [f["unit"] for f in figures] == [
        "JPY million"] * 3 + ["JPY"]
    assert [f["qualifier"] for f in figures] == [
        "2.5% vs FY2030", "-1.5% vs FY2030", "-2.0% vs FY2030",
        None]
    _assert_spans(text, figures)


def test_synthetic_no_full_year_row_is_unknown():
    text = _synthetic_table(full_year=False)
    parsed = table_guidance.parse_forecast_table(text)
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert parsed["horizon"] == "FY2030"
    assert "Full-year" in parsed["reason"]


def test_synthetic_no_forecast_section_is_unknown():
    parsed = table_guidance.parse_forecast_table(
        "Sales revenues 53,500,000. No forecast table here.")
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert parsed["horizon"] is None
    assert "no forecast table section" in parsed["reason"]


def test_synthetic_duplicated_label_is_unknown():
    # "Sales revenues" occurs twice in the header area:
    # column attribution is ambiguous, so the reader refuses
    # the whole table rather than risk a figure under the
    # wrong metric.
    header = ("3. Forecast of Consolidated Results for FY2030 "
              "(April 1, 2029 through March 31, 2030) "
              "(% of change from FY2029) Sales revenues "
              "Sales revenues Operating income "
              "Income before income taxes "
              "Net income attributable to Toyota Motor Corporation "
              "Earnings per share attributable to Toyota Motor "
              "Corporation - Basic ")
    units_line = " ".join(["Million yen %"] * 4 + ["Yen"])
    text = (header + units_line
            + " Full-year 10,000,000 2.5 1,000,000 1.0 1,200,000 "
              "-1.5 800,000 -2.0 150.25 (Note) Revisions: none")
    parsed = table_guidance.parse_forecast_table(text)
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert "Sales revenues" in parsed["reason"]
    assert "2 times" in parsed["reason"]


def test_table_b_helper_returns_none_without_the_row():
    assert table_guidance.table_b_sales_revenues_billions(
        "No supplementary table here.") is None


# --- The frozen Toyota fixture: the reader applied -------------

def _toyota_record():
    data = json.loads(TOYOTA_FIXTURE.read_text(encoding="utf-8"))
    assert len(data["filers"]) == 1
    return data["filers"][0]


def _toyota_text():
    return _toyota_record()["exhibit_text"]


def test_toyota_table_five_figures_with_spans():
    parsed = table_guidance.parse_forecast_table(_toyota_text())
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2027"
    figures = parsed["figures"]
    assert len(figures) == 5
    assert [f["metric"] for f in figures] == list(_LABELS)
    assert [f["value"] for f in figures] == [
        53500000.0, 3900000.0, 4960000.0, 3570000.0, 299.95]
    assert [f["unit"] for f in figures] == [
        "JPY million"] * 4 + ["JPY"]
    assert [f["currency"] for f in figures] == ["JPY"] * 5
    assert [f["qualifier"] for f in figures] == [
        "5.6% vs FY2026", "3.6% vs FY2026", "-3.7% vs FY2026",
        "-7.2% vs FY2026", None]
    _assert_spans(_toyota_text(), figures)


def test_toyota_cross_check_a_published_figures():
    """(a) The reader's sales-revenues and operating-income
    values equal the two figures already published in the
    14.3 PR body."""
    figures = table_guidance.parse_forecast_table(
        _toyota_text())["figures"]
    by_metric = {f["metric"]: f for f in figures}
    assert by_metric["Sales revenues"]["value"] == 53500000.0
    assert by_metric["Operating income"]["value"] == 3900000.0


def test_toyota_cross_check_b_table_b_agreement():
    """(b) The supplementary table's "Sales Revenues
    (billions of yen)" row ends 53,500.0; x 1000 it equals
    the Table A sales-revenues value."""
    text = _toyota_text()
    table_b = table_guidance.table_b_sales_revenues_billions(text)
    assert table_b == 53500.0
    figures = table_guidance.parse_forecast_table(text)["figures"]
    sales = next(f for f in figures
                 if f["metric"] == "Sales revenues")
    assert sales["value"] == table_b * 1000


def test_toyota_fixture_unchanged():
    # The 14.3 fixture stays frozen: same length, same start,
    # same provenance as the 14.3 test pins.
    record = _toyota_record()
    assert len(record["exhibit_text"]) == 47138
    assert record["exhibit_text"].startswith(
        "EX-99.2 3 d87505dex992.htm FY2027 SEMI-ANNUAL FINANCIAL "
        "SUMMARY")
    assert record["filing"]["accession_number"] == \
        "0001193125-26-448368"


# --- Wiring: guidance_for_record falls back to the table ------

def test_guidance_for_record_toyota_grounded_via_table():
    parsed = guidance.guidance_for_record(_toyota_record())
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 5
    assert all(f.get("source") == "table"
               for f in parsed["figures"])
    assert parsed["source"]["exhibit"] == "99.2"
    assert parsed["source"]["accession_number"] == \
        "0001193125-26-448368"


def test_guidance_for_record_aapl_still_unknown():
    # AAPL's exhibit carries neither prose guidance nor a
    # forecast table: still UNKNOWN, same reason substring.
    records = guidance.load_guidance_fixture(FIXTURE_2026)
    parsed = guidance.guidance_for_record(records["AAPL"])
    assert parsed["status"] == "UNKNOWN"
    assert "no forward guidance figure" in parsed["reason"]
    assert table_guidance.parse_forecast_table(
        records["AAPL"]["exhibit_text"])["status"] == "UNKNOWN"


# --- FY2027 horizon: prose re-run unchanged --------------------

def _prose_key(figure):
    return (figure["metric"], figure["horizon"],
            figure.get("low"), figure.get("high"),
            figure.get("value"), figure.get("unit"),
            figure.get("qualifier"))


def test_fy2027_horizon_phrases_present():
    phrases = dict(guidance.HORIZON_PHRASES)
    for phrase in ("fourth-quarter 2027", "fourth quarter 2027",
                   "full-year 2027", "full year 2027", "Q4 2027",
                   "for 2027", "in 2027", "FY2027"):
        assert phrase in phrases
    assert phrases["full-year 2027"] == "FY2027"
    assert phrases["Q4 2027"] == "Q4 2027"
    assert phrases["FY2027"] == "FY2027"


def test_fy2027_horizon_parses_synthetic_prose():
    figures = guidance.parse_guidance(
        "We expect full-year 2027 total net sales between "
        "¥14.2 trillion and ¥15.2 trillion.")
    assert len(figures) == 1
    assert _prose_key(figures[0]) == (
        "total net sales", "FY2027", 14.2, 15.2, None,
        "JPY trillion", None)


def test_prose_rerun_unchanged_for_all_four_filers():
    """The FY2027 extension changes no prose result: AAPL 0,
    ASML 6, SAP 6 figures with the exact pre-change keys, and
    Toyota still 0 from the prose parser (its forecast is a
    table). Expected tuples recorded from the pre-change run
    (2026-12-06, before the horizon edit)."""
    records = guidance.load_guidance_fixture(FIXTURE_2026)
    assert [_prose_key(f) for f in guidance.parse_guidance(
        records["AAPL"]["exhibit_text"])] == []
    assert [_prose_key(f) for f in guidance.parse_guidance(
        records["ASML"]["exhibit_text"])] == [
        ("total net sales", "FY2026", 44.0, 45.0, None,
         "EUR billion", None),
        ("gross margin", "FY2026", None, None, 56.0, "percent",
         "around"),
        ("total net sales", "Q4 2026", 14.2, 15.2, None,
         "EUR billion", None),
        ("gross margin", "Q4 2026", None, None, 57.0, "percent",
         "around"),
        ("R&D costs", "Q4 2026", None, None, 1.2, "EUR billion",
         "around"),
        ("SG&A costs", "Q4 2026", None, None, 0.4, "EUR billion",
         "around"),
    ]
    assert [_prose_key(f) for f in guidance.parse_guidance(
        records["SAP"]["exhibit_text"])] == [
        ("cloud revenue", "FY2026", 25.8, 26.2, None,
         "EUR billion", "towards the upper end"),
        ("cloud revenue growth", "FY2026", 23.0, 25.0, None,
         "percent", None),
        ("cloud and software revenue", "FY2026", 36.3, 36.8,
         None, "EUR billion", "towards the upper end"),
        ("cloud and software revenue growth", "FY2026", 12.0,
         13.0, None, "percent", None),
        ("operating profit (non-IFRS)", "FY2026", 11.8, 12.2,
         None, "EUR billion", None),
        ("operating profit growth", "FY2026", 13.0, 17.0, None,
         "percent", None),
    ]
    assert guidance.parse_guidance(_toyota_text()) == []


# --- Wiring: the Toyota personas team eval ----------------------

def test_toyota_guidance_only_event_grounded_via_table():
    from toolkit import headlines as headlines_mod
    from toolkit import personas_team

    toyota = json.loads(
        (ROOT / "examples" / "real-toyota-2026-12-01.json")
        .read_text(encoding="utf-8"))
    market = json.loads(
        (ROOT / "examples" / "personas-team-inputs-2026-12-01.json")
        .read_text(encoding="utf-8"))
    headlines = json.loads(
        (ROOT / "examples" / "headlines-toyota-2026-12-01.json")
        .read_text(encoding="utf-8"))
    lexicon = headlines_mod.load_lexicon(
        ROOT / "examples" / "headline-sentiment-lexicon.json")
    result = personas_team.run_personas_team(
        toyota, market, headlines, lexicon,
        run_id=personas_team.RUN_ID_TM, symbol="TM",
        prior_as_of=personas_team.PRIOR_AS_OF_TM,
        quarter_end=None,
        guidance_record=_toyota_record())
    events = result["sections"]["earnings"]["events"]
    assert len(events) == 1
    event = events[0]
    assert event["date"] == "2026-11-05"
    assert isinstance(event["guidance"], dict)
    assert event["guidance"]["status"] == "grounded"
    assert len(event["guidance"]["figures"]) == 5
    assert all(f.get("source") == "table"
               for f in event["guidance"]["figures"])
    assert "exhibit 99.2" in event["derivation"]
    # Guidance alone never sources the section or sets a
    # stance — the 13.2 Toyota scores, stances and agreement
    # are unchanged.
    assert result["scores"]["earnings"]["score"] == "UNKNOWN"
    assert result["stances"]["earnings"]["stance"] == "UNKNOWN"
    assert result["agreement"]["rate"] == 1.0 / 3.0
    assert result["agreement"]["matching_pairs"] == 2
    assert [result["scores"][k]["score"]
            for k in personas_team.PERSONA_KEYS] == [
        "sourced", "sourced", "sourced", "sourced", "UNKNOWN"]


def test_eval_round_15_1_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 15.1 verdict in a new
    round_15_1 section (win: Toyota grounded via the table,
    both cross-checks passing, prose re-run unchanged), keeps
    the 13.3 and 14.2 verdicts, and still exits 0 on the
    11.1/11.2/12.2 win rule. The live round_14_3 section now
    also reads grounded — it asks the same question ("Toyota
    guidance grounded?") that 15.1 answers yes."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-06", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_15_1 = summary["round_15_1"]
    assert round_15_1["guidance"]["verdict"] == "win"
    toyota = round_15_1["guidance"]["toyota"]
    assert toyota["status"] == "grounded"
    assert toyota["n_figures"] == 5
    assert round_15_1["guidance"]["figure_sources"] == ["table"]
    assert round_15_1["guidance"]["cross_checks"] == {
        "a_sales_revenues_53500000": True,
        "a_operating_income_3900000": True,
        "b_table_b_agreement": True,
    }
    assert round_15_1["prose_rerun"] == {
        "per_filer": {"AAPL": 0, "ASML": 6, "SAP": 6},
        "unchanged_vs_14_3": True,
    }
    # Round 13.3 is unchanged: grounded for ASML + SAP,
    # UNKNOWN for AAPL; sentiment still no edge.
    round_13_3 = summary["round_13_3"]
    assert round_13_3["guidance"]["verdict"] == "win"
    assert round_13_3["guidance"]["per_filer"]["ASML"][
        "n_figures"] == 6
    assert round_13_3["guidance"]["per_filer"]["SAP"][
        "n_figures"] == 6
    assert round_13_3["guidance"]["per_filer"]["AAPL"]["status"] \
        == "UNKNOWN"
    assert round_13_3["sentiment"]["verdict"] == "no edge"
    # Round 14.2 is unchanged (win on 2 of 3 titles).
    assert summary["round_14_2"]["verdict"] == "win"
    # Round 14.3 now reports the grounded answer: the section
    # is a live re-computation, not a frozen historical record.
    assert summary["round_14_3"]["guidance"]["verdict"] == "win"
    assert summary["round_14_3"]["guidance"]["toyota"]["status"] \
        == "grounded"
    assert summary["round_14_3"]["guidance"]["toyota"][
        "n_figures"] == 5
