"""Tests for the Round 20.2 column-count-agnostic revision
(protocol §20.2).

SYNTHETIC FIRST, in file order: the generalised sum checks
are proven on synthetic parses — passing and failing on
6-column, 9-column, 3-column and 12-column tables, a
parent row with fewer than 2 period values (UNKNOWN), and
the fixed-9 pin still reproducing the 19.2 shape failure
— and the FX premise pattern is proven on synthetic
strings and synthetic Supplemental-1 texts — zero, one
and two spaces after the colon match; a space BEFORE the
colon and a different label do not — BEFORE the frozen run.
The frozen exhibits are run only after the synthetic suite
passes.

Expected recomputation on the frozen fixtures: all 15 rows
measured (outcome COMPLETE) — the 10 rows UNKNOWN in 19.2
flip to measured, Table A unchanged. The prior Q1 exhibit's
6-column sum checks now pass (largest absolute column
mismatch 0.3 Supplemental 1, 0.4 Supplemental 2 — the same
numbers the 19.2 diagnostic reported as evidence only),
and the prior FX rows now read their spaced premise
forecasts (USD 160, EUR 181). No row is silently dropped:
all 15 rows are published with old/new values as read and
a measured direction.
"""

import json
import re
from pathlib import Path

import pytest

from scripts import revision_toyota_19_2 as revision_19_2
from scripts import revision_toyota_20_2 as revision_mod
from toolkit import table_guidance

ROOT = Path(__file__).resolve().parent.parent
PRIOR_FIXTURE = (ROOT / "examples"
                 / "earnings-guidance-toyota-prior-2026-12-07.json")
CURRENT_FIXTURE = (ROOT / "examples"
                   / "earnings-guidance-toyota-2026-12-01.json")

_GEO_LABELS_1 = ("Japan", "North America", "Europe", "Asia",
                 "Other", "Elimination")
_SEG_LABELS_1 = ("Automotive", "Financial Services", "All Other",
                 "Elimination")
_GEO_LABELS_2 = ("Japan", "North America", "Europe", "Asia",
                 "Other")


def _synthetic_parsed_supp_1(n_columns, break_column=None,
                             break_amount=1.5,
                             parent_n_values=None,
                             drop_subrow=None):
    """A Supplemental-1-shaped parsed dict with ``n_columns``
    period columns: geographic + segment sub-rows sum to the
    parent totals exactly, except ``break_column`` where the
    geographic Japan sub-row is off by ``break_amount`` (so
    the geographic checks fail on a numeric disagreement,
    the segment checks still pass). ``parent_n_values``
    overrides the parent row's value count (forecast token
    included) to build a short parent row; ``drop_subrow``
    is a (group, label) pair to omit from both parents."""
    geo = {}
    for index, label in enumerate(_GEO_LABELS_1):
        geo[label] = [100.0 * (index + 1) + col
                      for col in range(n_columns)]
    totals = [sum(geo[lab][col] for lab in _GEO_LABELS_1)
              for col in range(n_columns)]
    if break_column is not None:
        # Break AFTER the parent totals are fixed, so the
        # totals stay the unbroken sums and the geographic
        # sub-rows genuinely disagree with them.
        geo["Japan"][break_column] += break_amount
    seg = {
        "Financial Services": [100.0 + col
                               for col in range(n_columns)],
        "All Other": [50.0 + col for col in range(n_columns)],
        "Elimination": [-10.0 for _ in range(n_columns)],
    }
    seg["Automotive"] = [
        totals[col] - seg["Financial Services"][col]
        - seg["All Other"][col] - seg["Elimination"][col]
        for col in range(n_columns)]
    parent_values = totals + [9999.0]
    if parent_n_values is not None:
        parent_values = parent_values[:parent_n_values]
    metrics = {}
    sub_rows = []
    for stem in ("Sales Revenues", "Operating Income"):
        metrics[stem] = {"values": list(parent_values)}
        for group, labels, values in (
                ("geographic", _GEO_LABELS_1, geo),
                ("segment", _SEG_LABELS_1, seg)):
            for label in labels:
                if drop_subrow == (group, label):
                    continue
                sub_rows.append({
                    "parent_stem": stem, "group": group,
                    "label": label, "status": "grounded",
                    "values": list(values[label])})
    return {"metrics": metrics, "sub_rows": sub_rows}


def _synthetic_parsed_supp_2(n_columns, parent_n_values=None):
    """A Supplemental-2-shaped parsed dict with ``n_columns``
    period columns: the five geographic sub-rows sum to the
    parent totals exactly for both flow parents."""
    geo = {}
    for index, label in enumerate(_GEO_LABELS_2):
        geo[label] = [100.0 * (index + 1) + col
                      for col in range(n_columns)]
    totals = [sum(geo[lab][col] for lab in _GEO_LABELS_2)
              for col in range(n_columns)]
    parent_values = totals + [9999.0]
    if parent_n_values is not None:
        parent_values = parent_values[:parent_n_values]
    metrics = {}
    sub_rows = []
    for stem in ("Depreciation Expenses",
                 "Capital Expenditures"):
        metrics[stem] = {"values": list(parent_values)}
        for label in _GEO_LABELS_2:
            sub_rows.append({
                "parent_stem": stem, "group": "geographic",
                "label": label, "status": "grounded",
                "values": list(geo[label])})
    return {"metrics": metrics, "sub_rows": sub_rows}


# --- Synthetic-first: the generalised sum checks ---

@pytest.mark.parametrize("n_columns", [3, 6, 9, 12])
def test_synthetic_sum_checks_pass_on_any_column_count(
        n_columns):
    parsed = _synthetic_parsed_supp_1(n_columns)
    sums = table_guidance.check_table_b_subrow_sums(parsed)
    assert set(sums) == {
        "c_geographic_sales", "c_geographic_operating_income",
        "d_segment_sales", "d_segment_operating_income"}
    assert all(check["passed"] for check in sums.values())
    assert all(check["max_abs_diff"] == 0.0
               for check in sums.values())
    assert all(check["n_period_columns"] == n_columns
               for check in sums.values())
    assert all(len(check["diffs"]) == n_columns
               for check in sums.values())


@pytest.mark.parametrize("n_columns", [3, 6, 9, 12])
def test_synthetic_sum_checks_fail_on_numeric_mismatch(
        n_columns):
    # One geographic column is off by 1.5 (> +/-1.0): the
    # geographic checks fail with the mismatch published,
    # the segment checks still pass — the tolerance is
    # unchanged, only the fixed column count is removed.
    parsed = _synthetic_parsed_supp_1(
        n_columns, break_column=1, break_amount=1.5)
    sums = table_guidance.check_table_b_subrow_sums(parsed)
    assert sums["c_geographic_sales"]["passed"] is False
    assert sums["c_geographic_sales"]["max_abs_diff"] == \
        pytest.approx(1.5)
    assert sums["c_geographic_sales"]["diffs"][1] == \
        pytest.approx(1.5)
    assert sums["c_geographic_operating_income"]["passed"] \
        is False
    assert sums["d_segment_sales"]["passed"] is True
    assert sums["d_segment_operating_income"]["passed"] is True


def test_synthetic_sum_checks_tolerance_boundary():
    # A 1.0 mismatch passes (within +/-1.0); a 1.0001
    # mismatch fails — the tolerance itself is unchanged.
    passing = _synthetic_parsed_supp_1(
        6, break_column=0, break_amount=1.0)
    sums = table_guidance.check_table_b_subrow_sums(passing)
    assert sums["c_geographic_sales"]["passed"] is True
    assert sums["c_geographic_sales"]["max_abs_diff"] == \
        pytest.approx(1.0)
    failing = _synthetic_parsed_supp_1(
        6, break_column=0, break_amount=1.0001)
    sums = table_guidance.check_table_b_subrow_sums(failing)
    assert sums["c_geographic_sales"]["passed"] is False


def test_synthetic_sum_checks_parent_fewer_than_two_periods():
    # A parent row carrying fewer than 2 period-column
    # values is still UNKNOWN (no columns to check): 2
    # values is 1 period column + the forecast token, 1
    # value is 0 period columns, 0 values is no row.
    for parent_n_values in (2, 1, 0):
        parsed = _synthetic_parsed_supp_1(
            6, parent_n_values=parent_n_values)
        sums = table_guidance.check_table_b_subrow_sums(parsed)
        assert all(check["passed"] is False
                   for check in sums.values())
        assert all("fewer than 2 period-column values"
                   in check["reason"]
                   for check in sums.values())
    # The N = 2 boundary passes when the sub-rows agree.
    parsed = _synthetic_parsed_supp_1(2)
    sums = table_guidance.check_table_b_subrow_sums(parsed)
    assert all(check["passed"] for check in sums.values())
    assert all(check["n_period_columns"] == 2
               for check in sums.values())


def test_synthetic_sum_checks_missing_subrow_is_unknown():
    parsed = _synthetic_parsed_supp_1(
        6, drop_subrow=("geographic", "Japan"))
    sums = table_guidance.check_table_b_subrow_sums(parsed)
    assert sums["c_geographic_sales"]["passed"] is False
    assert sums["c_geographic_sales"]["missing"] == ["Japan"]
    assert "Japan" in sums["c_geographic_sales"]["reason"]
    assert sums["c_geographic_operating_income"]["passed"] \
        is False
    assert sums["d_segment_sales"]["passed"] is True


def test_synthetic_fixed_nine_pin_reproduces_19_2_shape():
    # The explicit pin is the 19.2-fixed behaviour: a
    # 6-column parent fails with the 19.2 reason, and a
    # 9-column parent passes — the pin is what keeps the
    # published 19.2 table recomputing identically.
    parsed = _synthetic_parsed_supp_1(6)
    sums = table_guidance.check_table_b_subrow_sums(
        parsed, period_columns=9)
    assert all(check["passed"] is False
               for check in sums.values())
    assert all("fewer than 9 period-column values"
               in check["reason"]
               for check in sums.values())
    parsed_9 = _synthetic_parsed_supp_1(9)
    sums_9 = table_guidance.check_table_b_subrow_sums(
        parsed_9, period_columns=9)
    assert all(check["passed"] for check in sums_9.values())


@pytest.mark.parametrize("n_columns", [3, 6, 9, 12])
def test_synthetic_supp_2_sum_checks_any_column_count(
        n_columns):
    parsed = _synthetic_parsed_supp_2(n_columns)
    sums = table_guidance.check_supplemental_2_subrow_sums(
        parsed)
    assert set(sums) == {
        "a_geographic_depreciation_expenses",
        "b_geographic_capital_expenditures"}
    assert all(check["passed"] for check in sums.values())
    assert all(check["n_period_columns"] == n_columns
               for check in sums.values())


def test_synthetic_supp_2_parent_fewer_than_two_periods():
    parsed = _synthetic_parsed_supp_2(6, parent_n_values=2)
    sums = table_guidance.check_supplemental_2_subrow_sums(
        parsed)
    assert all(check["passed"] is False
               for check in sums.values())
    assert all("fewer than 2 period-column values"
               in check["reason"]
               for check in sums.values())


# --- Synthetic-first: the spacing-tolerant FX pattern ---

def test_fx_pattern_zero_one_two_spaces_match():
    pattern = table_guidance._TABLE_B_PREMISE_RE
    for text in ("as premise:160", "as premise: 160",
                 "as premise:  160"):
        match = pattern.search(text)
        assert match is not None
        assert match.group(1) == "160"


def test_fx_pattern_space_before_colon_no_match():
    assert table_guidance._TABLE_B_PREMISE_RE.search(
        "as premise :160") is None


def test_fx_pattern_different_label_no_match():
    pattern = table_guidance._TABLE_B_PREMISE_RE
    for text in ("as premise is 160", "premise: 160",
                 "as premises: 160", "forecast: 160"):
        assert pattern.search(text) is None


def test_fx_pattern_is_the_single_whitespace_diff():
    # The generalisation is recorded as the single diff it
    # is: the 20.2 pattern is the 19.2-fixed pattern with
    # one ``\\s*`` added after the colon, nothing else.
    assert revision_mod.FX_PREMISE_PATTERN_19_2 == (
        r"as premise:(-?[\d,]+(?:\.\d+)?)")
    assert revision_mod.FX_PREMISE_PATTERN_20_2 == (
        r"as premise:\s*(-?[\d,]+(?:\.\d+)?)")


def _synthetic_fx_text(usd_premise, euro_premise):
    """A minimal Supplemental-1-shaped text: FX rows first
    (so the premise token precedes the first parent row),
    then two parent rows with no sub-group headers."""
    return (
        "Supplemental Material for Financial Results for FY2030 "
        "First Half (Consolidated) < IFRS > Forecast 12 months "
        "Foreign Exchange Rates "
        f"Yen to US Dollar Rate 145 147 154 157 151 160 "
        f"{usd_premise} "
        f"Yen to Euro Rate 164 172 179 184 175 185 "
        f"{euro_premise} "
        "Sales Revenues (billions of yen) "
        "100 200 300 400 500 600 700 "
        "Operating Income (billions of yen) "
        "10 20 30 40 50 60 70 ")


def test_synthetic_fx_spaced_premise_reads_via_reader():
    text = _synthetic_fx_text("as premise: 160",
                              "as premise:181")
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    usd = parsed["fx"]["Yen to US Dollar Rate"]
    assert usd["forecast"] == 160.0
    assert text[usd["forecast_span_start"]:
                usd["forecast_span_end"]] == "160"
    eur = parsed["fx"]["Yen to Euro Rate"]
    assert eur["forecast"] == 181.0
    assert text[eur["forecast_span_start"]:
                eur["forecast_span_end"]] == "181"


def test_synthetic_fx_two_spaces_reads_via_reader():
    # The reader normalises whitespace before matching, so
    # two spaces collapse to one — the literal two-space
    # match is proven on the pattern itself above.
    text = _synthetic_fx_text("as premise:  160", "")
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    assert parsed["fx"]["Yen to US Dollar Rate"][
        "forecast"] == 160.0
    assert parsed["fx"]["Yen to Euro Rate"]["forecast"] is None


def test_synthetic_fx_19_2_pin_still_needs_no_space():
    # The pinned 19.2 pattern on the same spaced text reads
    # no forecast — the pin is what keeps the published
    # 19.2 table recomputing identically. Both rows carry
    # the spaced token here, as in the real prior exhibit:
    # the reader's premise search runs to the next parent
    # row, so an unspaced premise on the LATER row would be
    # (correctly, per the fixed bound) the first match for
    # the earlier row — that cross-row reach is the fixed
    # reader's bound, not this round's change.
    text = _synthetic_fx_text("as premise: 160",
                              "as premise: 181")
    parsed = table_guidance.parse_table(
        text, "table_b_subrows",
        premise_re=revision_19_2.PREMISE_RE_19_2)
    assert parsed["fx"]["Yen to US Dollar Rate"][
        "forecast"] is None
    assert parsed["fx"]["Yen to Euro Rate"]["forecast"] is None


# --- Frozen run: the two Toyota exhibits ---

def _frozen_result():
    return revision_mod.run_revision(PRIOR_FIXTURE, CURRENT_FIXTURE)


def test_frozen_recomputed_covers_all_15_rows():
    result = _frozen_result()
    assert result["n_rows"] == 15
    assert len(result["rows"]) == 15
    assert result["n_measured"] == 15
    assert result["n_unknown"] == 0
    assert result["outcome"] == "complete"
    assert result["table_a_gate_passes"] is True
    assert result["supplemental_1_gate_passes"] is True
    assert result["supplemental_2_gate_passes"] is True


def _row_by_metric(result, metric):
    return next(row for row in result["rows"]
                if row["metric"] == metric)


def test_frozen_table_a_unchanged_from_19_2():
    result = _frozen_result()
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


def test_frozen_supplemental_1_measured():
    result = _frozen_result()
    expected = [
        ("Sales Revenues (billions of yen)", 54000.0, 53500.0,
         "lowered", 0.925926, "small"),
        ("Operating Income (billions of yen)", 3400.0, 3900.0,
         "raised", 14.705882, "medium"),
        (("Share of Profit (Loss) of Investments Accounted for "
          "Using the Equity Method (billions of yen)"),
         580.0, 600.0, "raised", 3.448276, "small"),
        ("Income before Income Taxes (billions of yen)",
         4570.0, 4960.0, "raised", 8.533917, "medium"),
        (("Net Income Attributable to Toyota Motor "
          "Corporation (billions of yen)"), 3250.0, 3570.0,
         "raised", 9.846154, "medium"),
    ]
    for metric, old, new, direction, magnitude, band in expected:
        row = _row_by_metric(result, metric)
        assert row["table"] == "supplemental_1"
        assert row["status"] == "measured"
        assert row["old"]["value"] == pytest.approx(old)
        assert row["new"]["value"] == pytest.approx(new)
        assert row["direction"] == direction
        assert row["magnitude_pct"] == pytest.approx(
            magnitude, abs=1e-4)
        assert row["magnitude_band"] == band
        assert row["reason"] is None


def test_frozen_supplemental_2_measured_unchanged():
    result = _frozen_result()
    for metric in [
            "R&D Expenses (billions of yen)",
            "Depreciation Expenses (billions of yen)",
            "Capital Expenditures (billions of yen)"]:
        row = _row_by_metric(result, metric)
        assert row["table"] == "supplemental_2"
        assert row["status"] == "measured"
        assert row["direction"] == "unchanged"
        assert row["magnitude_pct"] == pytest.approx(0.0)
        assert row["magnitude_band"] == "small"
        assert row["old"]["value"] == pytest.approx(
            row["new"]["value"])
        assert row["reason"] is None
    assert _row_by_metric(
        result, "R&D Expenses (billions of yen)")["old"][
        "value"] == pytest.approx(1600.0)
    assert _row_by_metric(
        result, "Depreciation Expenses (billions of yen)")["old"][
        "value"] == pytest.approx(1650.0)
    assert _row_by_metric(
        result, "Capital Expenditures (billions of yen)")["old"][
        "value"] == pytest.approx(2300.0)


def test_frozen_fx_measured():
    result = _frozen_result()
    usd = _row_by_metric(result, "Yen to US Dollar Rate")
    assert usd["table"] == "fx"
    assert usd["status"] == "measured"
    assert usd["old"]["value"] == pytest.approx(160.0)
    assert usd["new"]["value"] == pytest.approx(157.0)
    assert usd["direction"] == "lowered"
    assert usd["magnitude_pct"] == pytest.approx(
        1.875, abs=1e-4)
    assert usd["magnitude_band"] == "small"
    eur = _row_by_metric(result, "Yen to Euro Rate")
    assert eur["status"] == "measured"
    assert eur["old"]["value"] == pytest.approx(181.0)
    assert eur["new"]["value"] == pytest.approx(182.0)
    assert eur["direction"] == "raised"
    assert eur["magnitude_pct"] == pytest.approx(
        0.552486, abs=1e-4)
    assert eur["magnitude_band"] == "small"
    assert result["prior_fx"]["Yen to US Dollar Rate"][
        "forecast"] == pytest.approx(160.0)
    assert result["prior_fx"]["Yen to Euro Rate"][
        "forecast"] == pytest.approx(181.0)


def test_frozen_prior_sum_checks_pass_at_six_columns():
    result = _frozen_result()
    sums_1 = result["prior_sum_checks"]["supplemental_1"]
    assert all(check["passed"] for check in sums_1.values())
    assert all(check["n_period_columns"] == 6
               for check in sums_1.values())
    assert sums_1["c_geographic_sales"]["max_abs_diff"] == \
        pytest.approx(0.3, abs=1e-9)
    assert sums_1["c_geographic_operating_income"][
        "max_abs_diff"] == pytest.approx(0.2, abs=1e-9)
    sums_2 = result["prior_sum_checks"]["supplemental_2"]
    assert all(check["passed"] for check in sums_2.values())
    assert all(check["n_period_columns"] == 6
               for check in sums_2.values())
    assert sums_2["a_geographic_depreciation_expenses"][
        "max_abs_diff"] == pytest.approx(0.3, abs=1e-9)
    assert sums_2["b_geographic_capital_expenditures"][
        "max_abs_diff"] == pytest.approx(0.4, abs=1e-9)


def test_frozen_flips_from_19_2():
    result = _frozen_result()
    # The before-table is re-derived with the pinned 19.2
    # rules on the same fixtures — never copied from the
    # eval-results JSON — and still reads 5 measured / 10
    # UNKNOWN, partial.
    assert result["before_19_2"]["n_measured"] == 5
    assert result["before_19_2"]["n_unknown"] == 10
    assert result["before_19_2"]["outcome"] == "partial"
    assert result["n_flipped"] == 10
    flipped_metrics = [flip["metric"]
                       for flip in result["flipped_from_19_2"]]
    assert flipped_metrics == [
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
    for flip in result["flipped_from_19_2"]:
        assert flip["before"]["status"] == "UNKNOWN"
        assert flip["before"]["direction"] == "UNKNOWN"
        assert flip["after"]["status"] == "measured"
        assert flip["after"]["direction"] != "UNKNOWN"
    # Table A rows do not flip.
    table_a_metrics = {
        row["metric"] for row in result["rows"]
        if row["table"] == "table_a"}
    assert not (set(flipped_metrics) & table_a_metrics)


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
        assert row["status"] == "measured"
        for figure, text in ((row["old"], prior_text),
                             (row["new"], current_text)):
            assert text[figure["span_start"]:figure["span_end"]] \
                == figure["span_text"]


def test_frozen_current_exhibit_regression_identical():
    """The current 9-column exhibit still passes with
    IDENTICAL values under the generalised rule."""
    result = _frozen_result()
    regression = result["current_exhibit_regression"]
    assert regression["passed"] is True
    assert regression["identical_diffs"] is True
    assert regression["generalised_checks_pass"] is True
    assert all(n == 9 for n in
               regression["n_period_columns_generalised"][
                   "supplemental_1"].values())
    assert all(n == 9 for n in
               regression["n_period_columns_generalised"][
                   "supplemental_2"].values())
    for region in ("supplemental_1", "supplemental_2"):
        assert regression["fixed_9_max_abs_diff"][region] == \
            regression["generalised_max_abs_diff"][region]


def test_no_email_address_in_revision_result():
    """The EDGAR contact email goes nowhere in this module —
    the result carries no email address."""
    result = _frozen_result()
    dumped = json.dumps(result)
    assert "@" not in dumped
    assert re.search(r"\S+@\S+", dumped) is None
