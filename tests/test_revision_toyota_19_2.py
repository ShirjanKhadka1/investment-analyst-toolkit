"""Tests for the Round 19.2 Toyota forecast revision
(protocol §19.2).

The comparison is proven on synthetic old/new pairs BEFORE
the frozen run — raised, lowered, unchanged, magnitude
bands, undefined magnitude on previous 0, UNKNOWN on a
missing row, unit normalisation million -> billion. The
frozen exhibits are run only after the synthetic suite
passes.

Expected revision on the frozen fixtures: the prior exhibit
is the 2026-08-04 6-K exhibit 99.1 (the mechanical walk's
outcome — the 2026-08-07 6-K is a treasury-stock notice
with no "results of operations" item, so it fails the §14.3
gate; the walk, not the expected date, selects the prior
exhibit). Table A measures 5 revisions (sales lowered,
operating income / income before taxes / net income / EPS
raised); Supplemental 1 (5), Supplemental 2 (3) and FX (2)
are UNKNOWN per the pre-registered cross-check gate — the
prior Q1 exhibit carries 6 period columns, so the
9-column sum checks (17.2 (c)/(d), 18.2 (a)/(b)) fail on
shape, and the prior FX rows carry no forecast under the
fixed "as premise:" pattern. No row is silently dropped:
all 15 rows are published with old/new values as read and
either a measured direction or an UNKNOWN reason.
"""

import json
import re
from pathlib import Path

import pytest

from scripts import revision_toyota_19_2 as revision_mod

ROOT = Path(__file__).resolve().parent.parent
PRIOR_FIXTURE = (ROOT / "examples"
                 / "earnings-guidance-toyota-prior-2026-12-07.json")
CURRENT_FIXTURE = (ROOT / "examples"
                   / "earnings-guidance-toyota-2026-12-01.json")


def _fig(value, unit):
    return {"value": value, "unit": unit}


# --- Synthetic-first: the comparison rule ---

def test_compare_raised():
    result = revision_mod.compare_revision(
        _fig(3400000.0, "JPY million"), _fig(3900000.0, "JPY million"))
    assert result["status"] == "measured"
    assert result["direction"] == "raised"
    assert result["magnitude_pct"] == pytest.approx(14.705882, abs=1e-4)
    assert result["magnitude_band"] == "medium"
    assert result["reason"] is None


def test_compare_lowered():
    result = revision_mod.compare_revision(
        _fig(54000000.0, "JPY million"), _fig(53500000.0, "JPY million"))
    assert result["status"] == "measured"
    assert result["direction"] == "lowered"
    assert result["magnitude_pct"] == pytest.approx(0.925926, abs=1e-4)
    assert result["magnitude_band"] == "small"


def test_compare_unchanged():
    result = revision_mod.compare_revision(
        _fig(1600.0, "JPY billion"), _fig(1600.0, "JPY billion"))
    assert result["status"] == "measured"
    assert result["direction"] == "unchanged"
    assert result["magnitude_pct"] == pytest.approx(0.0)
    assert result["magnitude_band"] == "small"


def test_magnitude_bands():
    # Boundaries of the 17.1 bands: small <5%, medium 5-15%,
    # large >=15%.
    assert revision_mod.magnitude_band(0.0) == "small"
    assert revision_mod.magnitude_band(4.999) == "small"
    assert revision_mod.magnitude_band(5.0) == "medium"
    assert revision_mod.magnitude_band(14.999) == "medium"
    assert revision_mod.magnitude_band(15.0) == "large"
    assert revision_mod.magnitude_band(50.0) == "large"
    assert revision_mod.magnitude_band(None) == "undefined"


def test_compare_large_magnitude():
    result = revision_mod.compare_revision(
        _fig(100.0, "JPY billion"), _fig(120.0, "JPY billion"))
    assert result["direction"] == "raised"
    assert result["magnitude_pct"] == pytest.approx(20.0)
    assert result["magnitude_band"] == "large"


def test_compare_undefined_magnitude_previous_zero():
    # Previous value 0 -> magnitude "undefined", direction
    # still follows the sign.
    raised = revision_mod.compare_revision(
        _fig(0.0, "JPY million"), _fig(100.0, "JPY million"))
    assert raised["direction"] == "raised"
    assert raised["magnitude_pct"] is None
    assert raised["magnitude_band"] == "undefined"
    lowered = revision_mod.compare_revision(
        _fig(0.0, "JPY million"), _fig(-50.0, "JPY million"))
    assert lowered["direction"] == "lowered"
    assert lowered["magnitude_pct"] is None
    assert lowered["magnitude_band"] == "undefined"


def test_compare_zero_to_zero_is_unchanged_undefined():
    result = revision_mod.compare_revision(
        _fig(0.0, "JPY million"), _fig(0.0, "JPY million"))
    assert result["direction"] == "unchanged"
    assert result["magnitude_pct"] is None
    assert result["magnitude_band"] == "undefined"


def test_compare_unknown_on_missing_row():
    missing_old = revision_mod.compare_revision(
        None, _fig(157.0, "rate"))
    assert missing_old["status"] == "UNKNOWN"
    assert missing_old["direction"] == "UNKNOWN"
    assert missing_old["magnitude_pct"] is None
    assert missing_old["magnitude_band"] == "UNKNOWN"
    assert "prior exhibit" in missing_old["reason"]
    missing_new = revision_mod.compare_revision(
        _fig(160.0, "rate"), None)
    assert missing_new["status"] == "UNKNOWN"
    assert "current exhibit" in missing_new["reason"]
    missing_both = revision_mod.compare_revision(None, None)
    assert missing_both["status"] == "UNKNOWN"
    assert "both exhibits" in missing_both["reason"]


def test_compare_unit_normalisation_million_to_billion():
    # 54,000 JPY million == 54 JPY billion: equal after
    # normalisation -> unchanged.
    equal = revision_mod.compare_revision(
        _fig(54000.0, "JPY million"), _fig(54.0, "JPY billion"))
    assert equal["direction"] == "unchanged"
    assert equal["magnitude_pct"] == pytest.approx(0.0)
    assert equal["old_normalised"] == pytest.approx(
        equal["new_normalised"])
    # 54,000 JPY million vs 53.5 JPY billion: lowered, small.
    lowered = revision_mod.compare_revision(
        _fig(54000.0, "JPY million"), _fig(53.5, "JPY billion"))
    assert lowered["direction"] == "lowered"
    assert lowered["magnitude_pct"] == pytest.approx(0.925926,
                                                     abs=1e-4)
    assert lowered["magnitude_band"] == "small"


def test_compare_unknown_unit_not_in_fixed_map():
    result = revision_mod.compare_revision(
        _fig(100.0, "JPY trillion"), _fig(100.0, "JPY trillion"))
    assert result["status"] == "UNKNOWN"
    assert "not in the fixed unit-normalisation map" in result[
        "reason"]


# --- Frozen run: the two Toyota exhibits ---

def _frozen_result():
    return revision_mod.run_revision(PRIOR_FIXTURE, CURRENT_FIXTURE)


def test_frozen_prior_is_the_walk_outcome():
    result = _frozen_result()
    filing = result["prior_filing"]
    assert filing["form"] == "6-K"
    assert filing["filed"] == "2026-08-04"
    assert filing["exhibit"] == "99.1"
    assert filing["accession_number"] == "0001193125-26-331392"
    assert filing["document"] == "d258414dex991.htm"
    # The walk is recorded: the 2026-08-07 6-K failed the
    # §14.3 gate (treasury-stock notice, no "results of
    # operations" item) and two earlier 6-Ks failed too.
    walk = result["prior_discovery"]["walk"]
    assert [attempt["filed"] for attempt in walk] == [
        "2026-11-04", "2026-10-05", "2026-09-03", "2026-08-07",
        "2026-08-04"]
    assert [attempt["passed"] for attempt in walk] == [
        False, False, False, False, True]
    assert walk[3]["reason"] == (
        "filing names no 'results of operations' item")
    current = result["current_filing"]
    assert current["filed"] == "2026-11-05"
    assert current["exhibit"] == "99.2"


def test_frozen_revision_covers_all_15_rows():
    result = _frozen_result()
    assert result["n_rows"] == 15
    assert len(result["rows"]) == 15
    assert [row["metric"] for row in result["rows"]] == [
        "Sales revenues",
        "Operating income",
        "Income before income taxes",
        "Net income attributable to Toyota Motor Corporation",
        ("Earnings per share attributable to Toyota Motor "
         "Corporation - Basic"),
        "Sales Revenues (billions of yen)",
        "Operating Income (billions of yen)",
        ("Share of Profit (Loss) of Investments Accounted for "
         "Using the Equity Method (billions of yen)"),
        "Income before Income Taxes (billions of yen)",
        ("Net Income Attributable to Toyota Motor Corporation "
         "(billions of yen)"),
        "R&D Expenses (billions of yen)",
        "Depreciation Expenses (billions of yen)",
        "Capital Expenditures (billions of yen)",
        "Yen to US Dollar Rate",
        "Yen to Euro Rate",
    ]
    assert result["n_measured"] == 5
    assert result["n_unknown"] == 10
    assert result["outcome"] == "partial"


def _row_by_metric(result, metric):
    return next(row for row in result["rows"]
                if row["metric"] == metric)


def test_frozen_table_a_revisions_measured():
    result = _frozen_result()
    assert result["table_a_gate_passes"] is True
    assert result["prior_cross_checks"]["table_a"][
        "b_table_b_agreement"] is True
    assert result["prior_cross_checks"]["table_a"][
        "a_structural_sales_operating_income_x1000"] is True
    assert result["prior_cross_checks"]["table_a"][
        "supporting_income_before_income_taxes_x1000"] is True
    assert result["prior_cross_checks"]["table_a"][
        "supporting_net_income_x1000"] is True
    expected = [
        ("Sales revenues", 54000000.0, 53500000.0, "lowered",
         0.925926, "small"),
        ("Operating income", 3400000.0, 3900000.0, "raised",
         14.705882, "medium"),
        ("Income before income taxes", 4570000.0, 4960000.0,
         "raised", 8.533917, "medium"),
        ("Net income attributable to Toyota Motor Corporation",
         3250000.0, 3570000.0, "raised", 9.846154, "medium"),
        (("Earnings per share attributable to Toyota Motor "
          "Corporation - Basic"), 272.17, 299.95, "raised",
         10.206856, "medium"),
    ]
    for metric, old, new, direction, magnitude, band in expected:
        row = _row_by_metric(result, metric)
        assert row["table"] == "table_a"
        assert row["status"] == "measured"
        assert row["old"]["value"] == pytest.approx(old)
        assert row["new"]["value"] == pytest.approx(new)
        assert row["direction"] == direction
        assert row["magnitude_pct"] == pytest.approx(
            magnitude, abs=1e-4)
        assert row["magnitude_band"] == band
        assert row["reason"] is None


def test_frozen_table_a_spans_contained():
    """Every measured row's old/new spans point at the value
    token in the frozen exhibit text."""
    result = _frozen_result()
    prior_text = json.loads(
        PRIOR_FIXTURE.read_text(encoding="utf-8")
    )["filers"][0]["exhibit_text"]
    current_text = json.loads(
        CURRENT_FIXTURE.read_text(encoding="utf-8")
    )["filers"][0]["exhibit_text"]
    for row in result["rows"]:
        if row["status"] != "measured":
            continue
        for figure, text in ((row["old"], prior_text),
                             (row["new"], current_text)):
            assert text[figure["span_start"]:figure["span_end"]] \
                == figure["span_text"]


def test_frozen_supplemental_1_unknown_sum_gate():
    result = _frozen_result()
    assert result["supplemental_1_gate_passes"] is False
    sums = result["prior_cross_checks"]["supplemental_1_sum"]
    assert sums == {
        "c_geographic_sales": False,
        "c_geographic_operating_income": False,
        "d_segment_sales": False,
        "d_segment_operating_income": False,
    }
    # The values parse and agree with Table A — the gate
    # failure is the check's fixed 9-column shape against
    # the Q1 exhibit's 6 period columns, not a numeric
    # disagreement; the rows still record what was read.
    for metric, old, new in [
            ("Sales Revenues (billions of yen)", 54000.0, 53500.0),
            ("Operating Income (billions of yen)", 3400.0, 3900.0),
            (("Share of Profit (Loss) of Investments Accounted "
              "for Using the Equity Method (billions of yen)"),
             580.0, 600.0),
            ("Income before Income Taxes (billions of yen)",
             4570.0, 4960.0),
            (("Net Income Attributable to Toyota Motor "
              "Corporation (billions of yen)"), 3250.0, 3570.0)]:
        row = _row_by_metric(result, metric)
        assert row["table"] == "supplemental_1"
        assert row["status"] == "UNKNOWN"
        assert row["direction"] == "UNKNOWN"
        assert row["magnitude_pct"] is None
        assert row["old"]["value"] == pytest.approx(old)
        assert row["new"]["value"] == pytest.approx(new)
        assert "17.2 (c)/(d)" in row["reason"]
        assert "fewer than 9 period-column values" in row["reason"]


def test_frozen_supplemental_2_unknown_sum_gate():
    result = _frozen_result()
    assert result["supplemental_2_gate_passes"] is False
    sums = result["prior_cross_checks"]["supplemental_2_sum"]
    assert sums == {
        "a_geographic_depreciation_expenses": False,
        "b_geographic_capital_expenditures": False,
    }
    for metric, old, new in [
            ("R&D Expenses (billions of yen)", 1600.0, 1600.0),
            ("Depreciation Expenses (billions of yen)", 1650.0,
             1650.0),
            ("Capital Expenditures (billions of yen)", 2300.0,
             2300.0)]:
        row = _row_by_metric(result, metric)
        assert row["table"] == "supplemental_2"
        assert row["status"] == "UNKNOWN"
        assert row["direction"] == "UNKNOWN"
        assert row["old"]["value"] == pytest.approx(old)
        assert row["new"]["value"] == pytest.approx(new)
        assert "18.2 (a)/(b)" in row["reason"]
        assert "fewer than 9 period-column values" in row["reason"]


def test_frozen_fx_unknown_no_premise_forecast():
    result = _frozen_result()
    for metric, new_value in [
            ("Yen to US Dollar Rate", 157.0),
            ("Yen to Euro Rate", 182.0)]:
        row = _row_by_metric(result, metric)
        assert row["table"] == "fx"
        assert row["status"] == "UNKNOWN"
        assert row["direction"] == "UNKNOWN"
        assert row["old"] is None
        assert row["new"]["value"] == pytest.approx(new_value)
        assert row["new"]["unit"] == "rate"
        assert "no 'as premise:' forecast assumption" in row[
            "reason"]
    # The reader's fixed premise pattern needs the number
    # immediately after the colon; the prior exhibit writes
    # "as premise: 160" with a space, so the forecast is
    # UNKNOWN under the unchanged reader — never guessed.
    assert result["prior_fx"]["Yen to US Dollar Rate"][
        "forecast"] is None
    assert result["prior_fx"]["Yen to Euro Rate"][
        "forecast"] is None


def test_frozen_six_column_diagnostic_agrees():
    """Diagnostic only (never the gate): over the 6 period
    columns the Q1 exhibit actually carries, the sub-row
    sums agree with the parent totals within +/-1.0 — the
    gate failure is shape, not a numeric disagreement."""
    result = _frozen_result()
    diagnostic = result["prior_six_column_sum_diagnostic"]
    assert diagnostic["supplemental_1"]["period_columns"] == 6
    assert diagnostic["supplemental_1"][
        "max_abs_diff"] == pytest.approx(0.3, abs=1e-9)
    assert diagnostic["supplemental_2"]["period_columns"] == 6
    assert diagnostic["supplemental_2"][
        "max_abs_diff"] == pytest.approx(0.4, abs=1e-9)


def test_no_email_address_in_revision_result():
    """The EDGAR contact email goes nowhere in this module —
    the result carries no email address."""
    result = _frozen_result()
    dumped = json.dumps(result)
    assert "@" not in dumped
    assert re.search(r"\S+@\S+", dumped) is None


def test_prior_fixture_carries_no_email_address():
    dumped = PRIOR_FIXTURE.read_text(encoding="utf-8")
    assert "@" not in dumped
