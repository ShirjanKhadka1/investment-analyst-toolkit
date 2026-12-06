"""Tests for Round 16, PR 16.3: the column-oriented
supplementary-table reader (protocol §16.3).

SYNTHETIC FIRST, in file order: the reader is proven on
synthetic column-oriented tables — a different fiscal year
with different figures, a "millions of yen" unit table, a
table with one metric row missing (that metric UNKNOWN), a
duplicated metric label (whole table refused), a table with
no "Forecast" token (UNKNOWN), a row with fewer than 2
numbers (that metric UNKNOWN), and text where the section
regex first matches a contents-page reference and a
vehicle-production page before the real table (the locator
skips both) — BEFORE any test runs it on the Toyota fixture.
The Toyota tests then check the frozen fixture, the span
discipline, both pre-registered cross-checks against Table A,
the Table A regression, and the eval's new round_16_3 section.

The two published 14.3 figures (sales revenues 53,500,000;
operating income 3,900,000, JPY million) are cross-checks,
never targets: the rule is structural, and a mismatch would
be published as a failure, not tuned away.
"""

import json
from pathlib import Path

from toolkit import guidance, table_guidance

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = ROOT / "examples" / "earnings-guidance-toyota-2026-12-01.json"

_SALES = "Sales Revenues (billions of yen)"
_OI = "Operating Income (billions of yen)"
_SALES_STEM = "Sales Revenues"
_OI_STEM = "Operating Income"

_SALES_NUMBERS = ("11,111.1 22,222.2 33,333.3 44,444.4 55,555.5 "
                  "66,666.6 77,777.7 88,888.8 99,999.9 123,456.7")
_OI_NUMBERS = ("1,111.1 2,222.2 3,333.3 4,444.4 5,555.5 6,666.6 "
               "7,777.7 8,888.8 9,999.9 10,111.2")


def _synthetic_table_b(year="2030", prior="2029", units="billions",
                       sales=_SALES_NUMBERS, oi=_OI_NUMBERS,
                       forecast=True, prefix=""):
    """One flattened-text supplementary table, mirroring the
    Toyota layout: column headers (FY{prior}/FY{year} quarters
    plus a Forecast 12 months column), FX rows, then the two
    metric rows and the operating-income ratio row. Pass
    ``sales=None`` or ``oi=None`` to drop that row entirely;
    ``forecast=False`` drops the "Forecast" token from the
    column headers. ``prefix`` is text placed before the
    table (a contents-page reference, another supplementary
    page) to prove the locator skips it."""
    y, p = int(year), int(prior)
    header = (
        f"Supplemental Material for Financial Results for FY{year} "
        f"First Half (Consolidated) < IFRS > FY{prior} FY{year} "
        f"FY{year} 1Q ({p}/4-6) 2Q ({p}/7-9) First Half 6 months "
        f"({p}/4-9) 3Q ({p}/10-12) 4Q ({y}/1-3) 12 months "
        f"('{str(p)[2:]}/4-'{str(y)[2:]}/3) 1Q ({y}/4-6) "
        f"2Q ({y}/7-9) First Half 6 months ({y}/4-9) "
        + ("Forecast 12 months " if forecast else "12 months ")
        + f"('{str(y)[2:]}/4-'{str(y + 1)[2:]}/3) ")
    body = (header
            + "Foreign Exchange Rates Yen to US Dollar Rate 145 147 "
              "146 154 157 151 160 159 159 as premise:157 "
              "Yen to Euro Rate 164 172 168 179 184 175 185 183 184 "
              "as premise:182 Number of Employees 389,144 390,024 "
              "390,024 390,241 390,927 390,927 367,990 367,173 "
              "367,173 (Note 2) ")
    if sales is not None:
        body += (f"Sales Revenues ({units} of yen) {sales} "
                 "Geographic Information Japan 5,210.7 5,302.5 "
                 "10,513.2 5,812.3 5,748.4 22,074.1 5,824.5 5,928.0 "
                 "11,752.5 North America 5,314.2 5,154.2 10,468.5 "
                 "5,676.8 4,934.2 21,079.6 6,105.7 5,816.3 11,922.1 ")
    if oi is not None:
        body += (f"Operating Income ({units} of yen) {oi} "
                 "(Operating Income Ratio) (%) (9.5 ) (6.8 ) (8.1 ) "
                 "(8.9 ) (4.5 ) (7.4 ) (7.9 ) (8.4 ) (8.1 ) (7.3 ) "
                 "Geographic Information Japan 645.0 472.1 1,117.1 "
                 "679.3 524.5 2,321.0 540.1 713.2 1,253.3 ")
    return prefix + body + " Table of Contents Supplemental 2"


def _assert_spans(text, figures):
    """Every figure's span is an offset into the exhibit text
    and its span text is exactly its value token."""
    for figure in figures:
        assert text[figure["span_start"]:figure["span_end"]] \
            == figure["span_text"]
        # The span text is exactly the value token: it parses
        # back to the figure's value (Table B tokens carry a
        # decimal, e.g. "53,500.0", so the comparison is
        # numeric, not a string round-trip through int()).
        assert float(figure["span_text"].replace(",", "")) == \
            figure["value"]
        assert figure["span_start"] < figure["span_end"]
        assert figure["source"] == "table"
        assert figure["table"] == "table_b"


# --- Synthetic tables: the reader, proven before Toyota -------

def test_synthetic_different_year_different_figures():
    text = _synthetic_table_b()
    parsed = table_guidance.parse_supplementary_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2030"
    assert parsed["table"] == "table_b"
    figures = parsed["figures"]
    assert len(figures) == 2
    assert [f["metric"] for f in figures] == [_SALES, _OI]
    assert [f["value"] for f in figures] == [123456.7, 10111.2]
    assert [f["unit"] for f in figures] == [
        "JPY billion", "JPY billion"]
    assert [f["currency"] for f in figures] == ["JPY", "JPY"]
    assert [f["qualifier"] for f in figures] == [None, None]
    assert parsed["metrics"][_SALES_STEM]["n_numbers"] == 10
    assert parsed["metrics"][_OI_STEM]["n_numbers"] == 10
    _assert_spans(text, figures)


def test_synthetic_millions_of_yen_units():
    # The unit word is recorded from the label's
    # parenthetical, never hardcoded to "billions".
    text = _synthetic_table_b(
        year="2028", prior="2027", units="millions",
        sales="11,111,111.1 22,222,222.2 33,333,333.3 44,444,444.4 "
              "55,555,555.5 66,666,666.6 77,777,777.7 88,888,888.8 "
              "99,999,999.9 123,456,789.0",
        oi="1,111,111.1 2,222,222.2 3,333,333.3 4,444,444.4 "
           "5,555,555.5 6,666,666.6 7,777,777.7 8,888,888.8 "
           "9,999,999.9 10,111,222.3")
    parsed = table_guidance.parse_supplementary_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2028"
    figures = parsed["figures"]
    assert [f["value"] for f in figures] == [
        123456789.0, 10111222.3]
    assert [f["unit"] for f in figures] == [
        "JPY million", "JPY million"]
    _assert_spans(text, figures)


def test_synthetic_one_metric_row_missing_is_unknown():
    # The operating-income row is absent entirely: that
    # metric is UNKNOWN, the sales figure still parses.
    text = _synthetic_table_b(oi=None)
    parsed = table_guidance.parse_supplementary_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2030"
    figures = parsed["figures"]
    assert len(figures) == 1
    assert figures[0]["metric"] == _SALES
    assert figures[0]["value"] == 123456.7
    assert parsed["metrics"][_OI_STEM]["status"] == "UNKNOWN"
    assert "does not occur" in parsed["metrics"][_OI_STEM]["reason"]
    _assert_spans(text, figures)


def test_synthetic_row_with_one_number_is_unknown():
    # A row with fewer than 2 numbers is UNKNOWN for that
    # metric, even though the label occurs exactly once.
    text = _synthetic_table_b(oi="10,111.2")
    parsed = table_guidance.parse_supplementary_table(text)
    assert parsed["status"] == "grounded"
    figures = parsed["figures"]
    assert len(figures) == 1
    assert figures[0]["metric"] == _SALES
    assert parsed["metrics"][_OI_STEM]["status"] == "UNKNOWN"
    assert "fewer than 2 numbers" in \
        parsed["metrics"][_OI_STEM]["reason"]
    assert parsed["metrics"][_OI_STEM]["n_numbers"] == 1


def test_synthetic_duplicated_label_refuses_whole_table():
    # "Sales Revenues (billions of yen)" occurs twice in the
    # region: attribution is ambiguous, so the reader refuses
    # the whole table rather than risk a figure under the
    # wrong metric.
    text = _synthetic_table_b()
    duplicate = text.replace(
        "Geographic Information Japan 5,210.7",
        f"{_SALES} 1.0 2.0 3.0 Geographic Information "
        "Japan 5,210.7", 1)
    parsed = table_guidance.parse_supplementary_table(duplicate)
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert _SALES_STEM in parsed["reason"]
    assert "2 times" in parsed["reason"]


def test_synthetic_no_forecast_token_is_unknown():
    text = _synthetic_table_b(forecast=False)
    parsed = table_guidance.parse_supplementary_table(text)
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert parsed["horizon"] == "FY2030"
    assert "Forecast" in parsed["reason"]


def test_synthetic_no_supplementary_table_is_unknown():
    parsed = table_guidance.parse_supplementary_table(
        "Sales Revenues (billions of yen) 53,500.0. "
        "No supplementary table here.")
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert parsed["horizon"] is None
    assert "no supplementary table section" in parsed["reason"]


def test_synthetic_locator_skips_contents_reference_and_other_pages():
    # The section regex also matches the contents-page
    # reference ("... First Half -1- Table of Contents") and
    # a vehicle-production supplementary page before the real
    # table; neither carries a metric label, so the locator
    # skips both and finds the table that does.
    prefix = (
        "Supplemental Material for Financial Results for FY2030 "
        "First Half -1- Table of Contents TOYOTA MOTOR "
        "CORPORATION FY2030 Semi-Annual Financial Summary "
        "Supplemental Material for Financial Results for FY2030 "
        "First Half (Consolidated) < IFRS > FY2029 FY2030 "
        "Vehicle Production (thousands of units) 2,301 2,321 "
        "4,622 2,362 2,309 9,293 Table of Contents ")
    text = _synthetic_table_b(prefix=prefix)
    parsed = table_guidance.parse_supplementary_table(text)
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2030"
    assert [f["value"] for f in parsed["figures"]] == [
        123456.7, 10111.2]
    _assert_spans(text, parsed["figures"])


def test_parse_table_dispatch():
    text = _synthetic_table_b()
    assert table_guidance.parse_table(
        text, "table_b")["status"] == "grounded"
    assert table_guidance.parse_table(
        text, "table_a")["status"] == "UNKNOWN"
    try:
        table_guidance.parse_table(text, "table_c")
    except ValueError as exc:
        assert "table_c" in str(exc)
    else:
        raise AssertionError("expected ValueError for shape "
                             "'table_c'")


# --- The frozen Toyota fixture: the reader applied -------------

def _toyota_record():
    data = json.loads(TOYOTA_FIXTURE.read_text(encoding="utf-8"))
    assert len(data["filers"]) == 1
    return data["filers"][0]


def _toyota_text():
    return _toyota_record()["exhibit_text"]


def test_toyota_table_b_two_figures_with_spans():
    parsed = table_guidance.parse_supplementary_table(_toyota_text())
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2027"
    assert parsed["table"] == "table_b"
    figures = parsed["figures"]
    assert len(figures) == 2
    assert [f["metric"] for f in figures] == [_SALES, _OI]
    assert [f["value"] for f in figures] == [53500.0, 3900.0]
    assert [f["unit"] for f in figures] == [
        "JPY billion", "JPY billion"]
    assert [f["currency"] for f in figures] == ["JPY", "JPY"]
    assert [f["qualifier"] for f in figures] == [None, None]
    assert parsed["metrics"][_SALES_STEM]["n_numbers"] == 10
    assert parsed["metrics"][_OI_STEM]["n_numbers"] == 10
    _assert_spans(_toyota_text(), figures)


def test_toyota_cross_check_a_sales_x1000_equals_table_a():
    """(a) Table B sales-revenues forecast x 1000 equals the
    Table A sales-revenues value (53,500,000, JPY million)."""
    text = _toyota_text()
    table_b = table_guidance.parse_supplementary_table(text)
    sales_b = next(
        f for f in table_b["figures"] if f["metric"] == _SALES)
    assert sales_b["value"] == 53500.0
    table_a = table_guidance.parse_forecast_table(text)
    sales_a = next(
        f for f in table_a["figures"]
        if f["metric"] == "Sales revenues")
    assert sales_a["value"] == 53500000.0
    assert sales_b["value"] * 1000 == sales_a["value"]


def test_toyota_cross_check_b_operating_income_x1000_equals_table_a():
    """(b) Table B operating-income forecast x 1000 equals the
    Table A operating-income value (3,900,000, JPY million)."""
    text = _toyota_text()
    table_b = table_guidance.parse_supplementary_table(text)
    oi_b = next(
        f for f in table_b["figures"] if f["metric"] == _OI)
    assert oi_b["value"] == 3900.0
    table_a = table_guidance.parse_forecast_table(text)
    oi_a = next(
        f for f in table_a["figures"]
        if f["metric"] == "Operating income")
    assert oi_a["value"] == 3900000.0
    assert oi_b["value"] * 1000 == oi_a["value"]


def test_toyota_table_b_helper_agrees_with_table_b_parse():
    """The 15.1 cross-check (b) helper still returns the same
    sales figure the Table B parse now produces."""
    text = _toyota_text()
    helper = table_guidance.table_b_sales_revenues_billions(text)
    assert helper == 53500.0
    table_b = table_guidance.parse_supplementary_table(text)
    sales_b = next(
        f for f in table_b["figures"] if f["metric"] == _SALES)
    assert helper == sales_b["value"]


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


# --- Table A regression: the 15.1 rule is unchanged -----------

def test_table_a_regression_toyota_five_figures():
    """parse_forecast_table still grounds the same 5 figures
    with the same values and units as 15.1 recorded."""
    parsed = table_guidance.parse_forecast_table(_toyota_text())
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2027"
    figures = parsed["figures"]
    assert len(figures) == 5
    assert [f["value"] for f in figures] == [
        53500000.0, 3900000.0, 4960000.0, 3570000.0, 299.95]
    assert [f["unit"] for f in figures] == [
        "JPY million"] * 4 + ["JPY"]
    assert [f["metric"] for f in figures] == list(
        table_guidance.METRIC_LABELS)


def test_table_a_regression_guidance_for_record_still_table_a():
    """guidance_for_record still falls back to the Table A
    reader (5 figures, source table) — the 16.3 wiring adds
    Table B reporting in the eval, it does not change the
    fallback."""
    parsed = guidance.guidance_for_record(_toyota_record())
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 5
    assert all(f.get("source") == "table"
               for f in parsed["figures"])


# --- Wiring: the eval's round_16_3 section ----------------------

def test_eval_round_16_3_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 16.3 verdict in a new
    round_16_3 section (win: both Table B rows parse with
    spans and both cross-checks pass), keeps the 13.3, 14.2,
    14.3, 15.1, 15.2 and 15.3 verdicts, and still exits 0 on
    the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-06", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_16_3 = summary["round_16_3"]
    assert round_16_3["verdict"] == "win"
    table_b = round_16_3["table_b"]
    assert table_b["status"] == "grounded"
    assert table_b["horizon"] == "FY2027"
    assert table_b["n_figures"] == 2
    assert [f["metric"] for f in table_b["figures"]] == [
        _SALES, _OI]
    assert [f["value"] for f in table_b["figures"]] == [
        53500.0, 3900.0]
    assert [f["unit"] for f in table_b["figures"]] == [
        "JPY billion", "JPY billion"]
    assert all(f["source"] == "table"
               for f in table_b["figures"])
    assert all(f["table"] == "table_b"
               for f in table_b["figures"])
    assert round_16_3["cross_checks"] == {
        "a_sales_revenues_x1000": True,
        "b_operating_income_x1000": True,
    }
    # Table A alongside Table B in the same section.
    table_a = round_16_3["table_a"]
    assert table_a["status"] == "grounded"
    assert table_a["n_figures"] == 5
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
