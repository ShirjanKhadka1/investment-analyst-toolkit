"""Tests for Round 18, PR 18.2: Supplemental 2 table reader —
R&D, depreciation, capex and balance-sheet rows (protocol
§18.2).

SYNTHETIC FIRST, in file order: the reader is proven on
synthetic Supplemental-2-shaped tables — all six parent rows,
geo sub-rows under two parents (with a negative value), a
9-number balance-sheet row (forecast UNKNOWN, never guessed),
a duplicated sub-row label within a sub-group (that sub-row
UNKNOWN), a missing parent row (that metric UNKNOWN), a
duplicated parent row (that metric UNKNOWN), a "(Note N)"
reference after a forecast value (not read as a value), a
contents-page reference to Supplemental 2 before the real
table (skipped by the locator), and a table with no
"Forecast" header token (whole region UNKNOWN) — BEFORE any
test runs it on the Toyota fixture. The Toyota tests then
check the frozen fixture, the span discipline, both
pre-registered sum cross-checks (a)/(b), the Table A and
16.3/17.2 regressions, and the eval's new round_18_2
section.

The published Toyota figures (R&D 1,600.0, depreciation
1,650.0, capex 2,300.0, JPY billion) are cross-checks, never
targets: the rule is structural, and a mismatch would be
published as a failure, not tuned away.
"""

import json
from pathlib import Path

from toolkit import guidance, table_guidance

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = ROOT / "examples" / "earnings-guidance-toyota-2026-12-01.json"

_RD_STEM = "R&D Expenses"
_DEP_STEM = "Depreciation Expenses"
_CAPEX_STEM = "Capital Expenditures"
_TLA_STEM = "Total Liquid Assets"
_TA_STEM = "Total Assets"
_EQUITY_STEM = "Toyota Motor Corporation Shareholders' Equity"

_S2_GEO_LABELS = ("Japan", "North America", "Europe", "Asia",
                  "Other")


def _fmt(value):
    return f"{value:,.1f}"


def _row(label, values):
    return f"{label} " + " ".join(_fmt(v) for v in values)


def _dep_geo():
    return {
        "Japan": [100.0 + j for j in range(9)],
        "North America": [200.0 + j for j in range(9)],
        # A leading "-" is a negative value (column 1).
        "Europe": [30.0, -3.5, 32.0, 33.0, 34.0, 35.0, 36.0,
                   37.0, 38.0],
        "Asia": [40.0 + j for j in range(9)],
        "Other": [5.0 + j for j in range(9)],
    }


def _capex_geo():
    return {
        "Japan": [10.0 + j for j in range(9)],
        "North America": [20.0 + j for j in range(9)],
        "Europe": [3.0 + j for j in range(9)],
        "Asia": [4.0 + j for j in range(9)],
        "Other": [1.0 + j for j in range(9)],
    }


def _totals(geo):
    """Period-column totals: the parent row is the geo
    sub-rows' column sum by construction, so the synthetic
    sum cross-checks pass."""
    return [round(sum(geo[lab][j] for lab in _S2_GEO_LABELS), 4)
            for j in range(9)]


def _synthetic_supplemental_2(year="2030", prior="2029",
                              units="billions", drop_parent=None,
                              duplicate_subrow=None,
                              duplicate_parent=None,
                              forecast_header=True,
                              contents_reference=True):
    """One flattened-text Supplemental 2 table, mirroring the
    Toyota layout: a contents-page listing naming
    Supplemental 1/2/3 (the first "Supplemental 2" marker
    carries no fixed label and is skipped by the locator),
    the real table with column headers (FY{prior}/FY{year}
    quarters plus a Forecast 12 months column), the three
    flow parents (R&D, Depreciation, Capital Expenditures —
    Depreciation and Capex carry geographic sub-rows), the
    three balance-sheet parents (9 numbers, no forecast
    column), ratio rows and subsidiary counts after the
    parents (not parsed), and a trailing Supplemental 3
    marker. ``drop_parent`` is a parent stem to omit
    entirely; ``duplicate_subrow`` is a (parent stem, label)
    pair whose row is repeated inside that parent's
    geographic sub-group; ``duplicate_parent`` is a parent
    stem whose row is repeated in the region;
    ``forecast_header`` drops the "Forecast" token from the
    column-header area. The Equity label carries the
    typographic apostrophe (U+2019) exactly as the frozen
    fixture does, so the reader's apostrophe normalisation
    is proven on synthetic text too."""
    y, p = int(year), int(prior)
    text = ""
    if contents_reference:
        text += ("Table of Contents Supplemental 1 Supplemental 2 "
                 "Supplemental 3 ")
    forecast = ("Forecast 12 months " if forecast_header
                else "12 months ")
    header = (
        f"Supplemental 2 Table of Contents Supplemental Material "
        f"for Financial Results for FY{year} First Half "
        f"(Consolidated) < IFRS > FY{prior} FY{year} FY{year} "
        f"1Q ({p}/4-6) 2Q ({p}/7-9) First Half 6 months "
        f"({p}/4-9) 3Q ({p}/10-12) 4Q ({y}/1-3) 12 months "
        f"('{str(p)[2:]}/4-'{str(y)[2:]}/3) 1Q ({y}/4-6) "
        f"2Q ({y}/7-9) First Half 6 months ({y}/4-9) "
        f"{forecast}('{str(y)[2:]}/4-'{str(y + 1)[2:]}/3) ")
    text += header
    dep_geo = _dep_geo()
    capex_geo = _capex_geo()
    dep_parent = _totals(dep_geo) + [999.9]
    capex_parent = _totals(capex_geo) + [888.8]

    def _block(parent_label, parent_values, geo, note,
               duplicate=None, duplicate_subrow=None):
        rows = [_row(parent_label, parent_values)]
        if note is not None:
            rows[0] += f" {note}"
        if duplicate is not None:
            rows.append(_row(
                f"{duplicate} ({units} of yen)",
                [1.0 + j for j in range(10)]))
        if geo is not None:
            rows.append("Geographic Information")
            geo_rows = [_row(lab, geo[lab])
                        for lab in _S2_GEO_LABELS]
            if duplicate_subrow is not None:
                _, dup_label = duplicate_subrow
                dup_at = _S2_GEO_LABELS.index("Europe")
                geo_rows.insert(
                    dup_at + 1,
                    _row(dup_label, [7.7] * 9))
            rows.extend(geo_rows)
        return " ".join(rows) + " "

    equity_label = ("Toyota Motor Corporation "
                    "Shareholders\u2019 Equity "
                    f"({units} of yen)")
    parents = [
        (_RD_STEM,
         [11.0, 22.0, 33.0, 44.0, 55.0, 66.0, 77.0, 88.0, 99.0,
          111.0], None, "(Note 6)"),
        (_DEP_STEM, dep_parent, dep_geo, "(Note 7)"),
        (_CAPEX_STEM, capex_parent, capex_geo, "(Note 7)"),
        (_TLA_STEM,
         [17000.0, 17700.0, 17700.0, 18000.0, 17400.0, 17400.0,
          14700.0, 15100.0, 15100.0], None, "(Note 8)"),
        (_TA_STEM,
         [93000.0, 97000.0, 97000.0, 102000.0, 105000.0,
          105000.0, 102000.0, 101000.0, 101000.0], None, None),
        (_EQUITY_STEM,
         [36000.0, 37400.0, 37400.0, 38900.0, 39900.0, 39900.0,
          37300.0, 37400.0, 37400.0], None, "(Note 12)"),
    ]
    for stem, values, geo, note in parents:
        if stem == drop_parent:
            continue
        label = (equity_label if stem == _EQUITY_STEM
                 else f"{stem} ({units} of yen)")
        dup = duplicate_parent if duplicate_parent == stem \
            else None
        dup_sub = duplicate_subrow if (
            duplicate_subrow is not None
            and duplicate_subrow[0] == stem) else None
        text += _block(label, values, geo, note,
                       duplicate=dup, duplicate_subrow=dup_sub)
    # Ratio rows and subsidiary counts sit after the parents
    # and are NOT parsed this round.
    text += ("Return on Equity (%) 10.1 Return on Asset (%) 3.9 "
             "Number of Consolidated Subsidiaries (including "
             "Structured Entities) 602 Number of Associates and "
             "Joint Ventures Accounted for Using the Equity "
             "Method 159 ")
    return text + "Supplemental 3"


def _assert_spans(text, figures):
    """Every figure's span is an offset into the exhibit text
    and its span text is exactly its value token."""
    for figure in figures:
        assert text[figure["span_start"]:figure["span_end"]] \
            == figure["span_text"]
        assert float(figure["span_text"].replace(",", "")) == \
            figure["value"]
        assert figure["span_start"] < figure["span_end"]
        assert figure["source"] == "table"
        assert figure["table"] == "table_b"
        assert figure["region"] == "supplemental_2"


def _subrow(parsed, parent_stem, label):
    matches = [row for row in parsed["sub_rows"]
               if row["parent_stem"] == parent_stem
               and row["group"] == "geographic"
               and row["label"] == label]
    assert len(matches) == 1, (parent_stem, label, matches)
    return matches[0]


# --- Synthetic tables: the reader, proven before Toyota -------

def test_synthetic_all_parents_geo_subrows_and_notes():
    text = _synthetic_supplemental_2()
    parsed = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2030"
    assert parsed["table"] == "table_b"
    assert parsed["region"] == "supplemental_2"
    figures = parsed["figures"]
    assert len(figures) == 3
    assert [f["metric"] for f in figures] == [
        "R&D Expenses (billions of yen)",
        "Depreciation Expenses (billions of yen)",
        "Capital Expenditures (billions of yen)"]
    assert [f["value"] for f in figures] == [111.0, 999.9, 888.8]
    assert [f["unit"] for f in figures] == ["JPY billion"] * 3
    assert [f["currency"] for f in figures] == ["JPY"] * 3
    assert [f["qualifier"] for f in figures] == [None] * 3
    assert [parsed["metrics"][stem]["n_numbers"]
            for stem in (_RD_STEM, _DEP_STEM, _CAPEX_STEM)] == \
        [10, 10, 10]
    _assert_spans(text, figures)
    # Balance-sheet parents: grounded, 9 numbers, forecast
    # UNKNOWN — never guessed.
    for stem in (_TLA_STEM, _TA_STEM, _EQUITY_STEM):
        metric = parsed["metrics"][stem]
        assert metric["status"] == "grounded"
        assert metric["n_numbers"] == 9
        assert metric["value"] is None
        assert "no forecast column" in metric["reason"]
    assert parsed["metrics"][_TLA_STEM]["values"] == [
        17000.0, 17700.0, 17700.0, 18000.0, 17400.0, 17400.0,
        14700.0, 15100.0, 15100.0]
    assert parsed["metrics"][_EQUITY_STEM]["values"] == [
        36000.0, 37400.0, 37400.0, 38900.0, 39900.0, 39900.0,
        37300.0, 37400.0, 37400.0]
    # The "(Note N)" after a forecast value is NOT a value:
    # R&D's forecast is 111.0, not 6; Depreciation's is
    # 999.9, not 7; Equity's row still has exactly 9 numbers,
    # not 10 (the 12 in "(Note 12)" is not consumed).
    assert parsed["metrics"][_RD_STEM]["n_numbers"] == 10
    assert parsed["metrics"][_EQUITY_STEM]["n_numbers"] == 9
    # 10 sub-rows: 5 geographic under each of Depreciation
    # and Capital Expenditures; R&D and the three
    # balance-sheet parents carry no sub-group header, so no
    # sub-rows.
    assert len(parsed["sub_rows"]) == 10
    assert all(row["status"] == "grounded"
               for row in parsed["sub_rows"])
    assert all(row["source"] == "table"
               and row["table"] == "table_b"
               and row["region"] == "supplemental_2"
               and row["group"] == "geographic"
               for row in parsed["sub_rows"])
    assert all(row["value"] is None for row in parsed["sub_rows"])
    assert all(row["n_numbers"] == 9 for row in parsed["sub_rows"])
    assert all("no forecast column" in row["reason"]
               for row in parsed["sub_rows"])
    assert not [row for row in parsed["sub_rows"]
                if row["parent_stem"] in
                (_RD_STEM, _TLA_STEM, _TA_STEM, _EQUITY_STEM)]
    assert not [row for row in parsed["sub_rows"]
                if row["label"] == "Elimination"]
    # A leading "-" is a negative value.
    assert _subrow(parsed, _DEP_STEM, "Europe")["values"] == [
        30.0, -3.5, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0]
    assert _subrow(parsed, _CAPEX_STEM, "Japan")["values"] == [
        10.0 + j for j in range(9)]
    # Every sub-row value span is an offset into the text.
    for row in parsed["sub_rows"]:
        for span in row["spans"]:
            assert text[span["span_start"]:span["span_end"]] \
                == span["span_text"]
    # The synthetic sum cross-checks pass: the five regions
    # sum directly to the parent total (no Elimination row).
    sums = table_guidance.check_supplemental_2_subrow_sums(parsed)
    assert set(sums) == {
        "a_geographic_depreciation_expenses",
        "b_geographic_capital_expenditures"}
    assert all(check["passed"] for check in sums.values())
    assert all(check["max_abs_diff"] == 0.0
               for check in sums.values())


def test_synthetic_contents_reference_skipped_by_locator():
    # The contents-page reference to Supplemental 2 (no fixed
    # label in its region) is skipped; the real table parses.
    text = _synthetic_supplemental_2(contents_reference=True)
    parsed = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert parsed["status"] == "grounded"
    assert [f["value"] for f in parsed["figures"]] == [
        111.0, 999.9, 888.8]
    # Without the contents reference the same table parses
    # identically.
    plain = _synthetic_supplemental_2(contents_reference=False)
    parsed_plain = table_guidance.parse_table(
        plain, "table_b_supplemental_2")
    assert parsed_plain["status"] == "grounded"
    assert [f["value"] for f in parsed_plain["figures"]] == [
        111.0, 999.9, 888.8]
    # A text carrying ONLY the contents-page reference (no
    # real table) is UNKNOWN.
    only_contents = ("Table of Contents Supplemental 1 "
                     "Supplemental 2 Supplemental 3 ")
    parsed_only = table_guidance.parse_table(
        only_contents, "table_b_supplemental_2")
    assert parsed_only["status"] == "UNKNOWN"
    assert "no Supplemental 2 region carries" in \
        parsed_only["reason"]


def test_synthetic_duplicated_subrow_label_is_unknown():
    # "Japan" occurs twice inside the Depreciation geographic
    # sub-group: that sub-row is UNKNOWN, the other
    # Depreciation sub-rows still parse, and Capital
    # Expenditures' Japan (a different parent's block) is
    # unaffected.
    text = _synthetic_supplemental_2(
        duplicate_subrow=(_DEP_STEM, "Japan"))
    parsed = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert parsed["status"] == "grounded"
    japan = _subrow(parsed, _DEP_STEM, "Japan")
    assert japan["status"] == "UNKNOWN"
    assert "2 times" in japan["reason"]
    assert japan["value"] is None
    assert _subrow(parsed, _DEP_STEM,
                   "North America")["status"] == "grounded"
    assert _subrow(parsed, _DEP_STEM,
                   "North America")["values"] == \
        [200.0 + j for j in range(9)]
    assert _subrow(parsed, _CAPEX_STEM,
                   "Japan")["status"] == "grounded"
    assert _subrow(parsed, _CAPEX_STEM,
                   "Japan")["values"] == [10.0 + j for j in range(9)]


def test_synthetic_missing_parent_row_is_unknown():
    # The Total Assets row is absent entirely: that metric is
    # UNKNOWN, the other five parents still parse.
    text = _synthetic_supplemental_2(drop_parent=_TA_STEM)
    parsed = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 3
    assert [f["value"] for f in parsed["figures"]] == [
        111.0, 999.9, 888.8]
    assert parsed["metrics"][_TA_STEM]["status"] == "UNKNOWN"
    assert "does not occur" in parsed["metrics"][_TA_STEM]["reason"]
    assert parsed["metrics"][_TLA_STEM]["status"] == "grounded"
    assert parsed["metrics"][_EQUITY_STEM]["status"] == "grounded"
    _assert_spans(text, parsed["figures"])


def test_synthetic_duplicated_parent_row_is_unknown():
    # "R&D Expenses (billions of yen)" occurs twice in the
    # region: that metric is UNKNOWN (protocol §18.2 rule 2 —
    # "else that metric UNKNOWN"), the other five parents
    # still parse.
    text = _synthetic_supplemental_2(duplicate_parent=_RD_STEM)
    parsed = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 2
    assert [f["value"] for f in parsed["figures"]] == [
        999.9, 888.8]
    assert parsed["metrics"][_RD_STEM]["status"] == "UNKNOWN"
    assert "2 times" in parsed["metrics"][_RD_STEM]["reason"]
    assert parsed["metrics"][_DEP_STEM]["status"] == "grounded"


def test_synthetic_no_forecast_header_is_unknown():
    # The column-header area carries no "Forecast" token:
    # the whole region is UNKNOWN.
    text = _synthetic_supplemental_2(forecast_header=False)
    parsed = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert "Forecast" in parsed["reason"]


def test_parse_table_dispatch_18_2():
    text = _synthetic_supplemental_2()
    supp2 = table_guidance.parse_table(
        text, "table_b_supplemental_2")
    assert supp2["status"] == "grounded"
    assert len(supp2["figures"]) == 3
    # The other readers are unchanged by the extension: the
    # synthetic Supplemental 2 text carries no Table A
    # section, no Supplemental 1 table and no FX rows.
    assert table_guidance.parse_table(
        text, "table_a")["status"] == "UNKNOWN"
    assert table_guidance.parse_table(
        text, "table_b")["status"] == "UNKNOWN"
    assert table_guidance.parse_table(
        text, "table_b_subrows")["status"] == "UNKNOWN"
    try:
        table_guidance.parse_table(text, "table_c")
    except ValueError as exc:
        assert "table_c" in str(exc)
        assert "table_b_supplemental_2" in str(exc)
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


def _toyota_supplemental_2():
    return table_guidance.parse_table(
        _toyota_text(), "table_b_supplemental_2")


def test_toyota_flow_parents_with_spans_and_forecasts():
    parsed = _toyota_supplemental_2()
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2027"
    assert parsed["table"] == "table_b"
    assert parsed["region"] == "supplemental_2"
    figures = parsed["figures"]
    assert len(figures) == 3
    assert [f["metric"] for f in figures] == [
        "R&D Expenses (billions of yen)",
        "Depreciation Expenses (billions of yen)",
        "Capital Expenditures (billions of yen)"]
    assert [f["value"] for f in figures] == [1600.0, 1650.0, 2300.0]
    assert [f["unit"] for f in figures] == ["JPY billion"] * 3
    assert [f["currency"] for f in figures] == ["JPY"] * 3
    assert [f["qualifier"] for f in figures] == [None] * 3
    assert all(parsed["metrics"][stem]["n_numbers"] == 10
               for stem in (_RD_STEM, _DEP_STEM, _CAPEX_STEM))
    _assert_spans(_toyota_text(), figures)


def test_toyota_balance_sheet_parents_forecast_unknown():
    """All three balance-sheet parents parse with 9 numbers
    and forecast UNKNOWN — never guessed."""
    parsed = _toyota_supplemental_2()
    for stem in (_TLA_STEM, _TA_STEM, _EQUITY_STEM):
        metric = parsed["metrics"][stem]
        assert metric["status"] == "grounded"
        assert metric["n_numbers"] == 9
        assert metric["value"] is None
        assert "no forecast column" in metric["reason"]
        assert metric["region"] == "supplemental_2"
    assert parsed["metrics"][_TLA_STEM]["values"] == [
        17016.3, 17709.5, 17709.5, 18005.8, 17418.0, 17418.0,
        14727.6, 15171.5, 15171.5]
    assert parsed["metrics"][_TA_STEM]["values"] == [
        93468.1, 97574.8, 97574.8, 102344.5, 105522.3, 105522.3,
        102635.1, 101980.7, 101980.7]
    assert parsed["metrics"][_EQUITY_STEM]["values"] == [
        36040.2, 37492.1, 37492.1, 38974.6, 39918.8, 39918.8,
        37308.8, 37447.0, 37447.0]
    # No balance-sheet parent emits a forecast figure.
    assert [f["metric"] for f in parsed["figures"]] == [
        "R&D Expenses (billions of yen)",
        "Depreciation Expenses (billions of yen)",
        "Capital Expenditures (billions of yen)"]


def test_toyota_geo_subrows_parse():
    """All 10 geo sub-rows parse (5 under each of
    Depreciation Expenses and Capital Expenditures); R&D and
    the three balance-sheet parents carry no sub-group
    header, so no sub-rows. Every fixture sub-row has 9
    numbers — no forecast column — so every forecast is
    UNKNOWN, never guessed. No Elimination sub-row exists in
    Supplemental 2."""
    parsed = _toyota_supplemental_2()
    assert len(parsed["sub_rows"]) == 10
    assert all(row["status"] == "grounded"
               for row in parsed["sub_rows"])
    assert all(row["value"] is None for row in parsed["sub_rows"])
    assert all(row["n_numbers"] == 9 for row in parsed["sub_rows"])
    assert all(row["source"] == "table"
               and row["table"] == "table_b"
               and row["region"] == "supplemental_2"
               and row["group"] == "geographic"
               for row in parsed["sub_rows"])
    for parent_stem in (_DEP_STEM, _CAPEX_STEM):
        geo = [row for row in parsed["sub_rows"]
               if row["parent_stem"] == parent_stem]
        assert [row["label"] for row in geo] == list(_S2_GEO_LABELS)
    assert not [row for row in parsed["sub_rows"]
                if row["parent_stem"] in
                (_RD_STEM, _TLA_STEM, _TA_STEM, _EQUITY_STEM)]
    assert not [row for row in parsed["sub_rows"]
                if row["label"] == "Elimination"]
    # Spot-check full value lists.
    assert _subrow(parsed, _DEP_STEM, "Japan")["values"] == [
        143.5, 155.5, 299.1, 164.2, 179.0, 642.4, 163.6, 165.4,
        329.0]
    assert _subrow(parsed, _DEP_STEM, "Other")["values"] == [
        9.2, 10.1, 19.3, 10.6, 14.1, 44.1, 15.4, 14.9, 30.3]
    assert _subrow(parsed, _CAPEX_STEM, "North America")["values"] == [
        125.4, 165.2, 290.6, 165.4, 215.8, 671.9, 105.6, 139.8,
        245.5]
    assert _subrow(parsed, _CAPEX_STEM, "Asia")["values"] == [
        28.5, 62.1, 90.6, 114.2, 159.2, 364.2, 42.3, 67.0, 109.4]
    # Every sub-row value span is an offset into the text.
    for row in parsed["sub_rows"]:
        assert row["parent"] in (
            "Depreciation Expenses (billions of yen)",
            "Capital Expenditures (billions of yen)")
        for span in row["spans"]:
            assert _toyota_text()[span["span_start"]:
                                  span["span_end"]] \
                == span["span_text"]
            assert float(span["span_text"].replace(",", "")) \
                in row["values"]


def test_toyota_sum_cross_checks_a_and_b():
    """(a) Depreciation geographic sub-rows sum to the parent
    total within ±1.0 billion yen per period column; (b) the
    same for Capital Expenditures. The five regions sum
    directly — no Elimination row in Supplemental 2."""
    parsed = _toyota_supplemental_2()
    sums = table_guidance.check_supplemental_2_subrow_sums(parsed)
    assert set(sums) == {
        "a_geographic_depreciation_expenses",
        "b_geographic_capital_expenditures"}
    assert all(check["passed"] for check in sums.values())
    assert all(check["missing"] == []
               for check in sums.values())
    assert sums["a_geographic_depreciation_expenses"][
        "max_abs_diff"] == 0.3
    assert sums["a_geographic_depreciation_expenses"]["diffs"] == [
        -0.1, -0.3, -0.1, -0.2, -0.2, -0.1, -0.2, -0.1, -0.3]
    assert sums["b_geographic_capital_expenditures"][
        "max_abs_diff"] == 0.4
    assert sums["b_geographic_capital_expenditures"]["diffs"] == [
        -0.1, -0.2, -0.2, -0.2, -0.2, -0.3, -0.4, -0.1, -0.1]
    for check in sums.values():
        assert len(check["diffs"]) == 9
        assert all(abs(diff) <= 1.0 for diff in check["diffs"])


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


# --- Regressions: Table A, 16.3 two rows, 17.2 extension ------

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


def test_table_b_16_3_regression_still_two_figures():
    """parse_supplementary_table is UNCHANGED by the 18.2
    extension: still exactly the two 16.3 rows."""
    parsed = table_guidance.parse_supplementary_table(
        _toyota_text())
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2027"
    figures = parsed["figures"]
    assert len(figures) == 2
    assert [f["metric"] for f in figures] == [
        "Sales Revenues (billions of yen)",
        "Operating Income (billions of yen)"]
    assert [f["value"] for f in figures] == [53500.0, 3900.0]
    assert [f["unit"] for f in figures] == [
        "JPY billion", "JPY billion"]
    # Spans only: the 16.3 figures carry no "region" key.
    for figure in figures:
        assert _toyota_text()[figure["span_start"]:
                              figure["span_end"]] \
            == figure["span_text"]


def test_table_b_17_2_regression_still_five_parents():
    """parse_supplementary_table_extended is UNCHANGED by the
    18.2 extension: still five parent figures, 20 sub-rows
    and both FX premise values."""
    parsed = table_guidance.parse_table(
        _toyota_text(), "table_b_subrows")
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 5
    assert [f["value"] for f in parsed["figures"]] == [
        53500.0, 3900.0, 600.0, 4960.0, 3570.0]
    assert len(parsed["sub_rows"]) == 20
    assert all(row["status"] == "grounded"
               for row in parsed["sub_rows"])
    assert parsed["fx"]["Yen to US Dollar Rate"]["forecast"] \
        == 157.0
    assert parsed["fx"]["Yen to Euro Rate"]["forecast"] == 182.0


def test_table_a_regression_guidance_for_record_still_table_a():
    """guidance_for_record still falls back to the Table A
    reader (5 figures, source table) — the 18.2 wiring adds
    Supplemental 2 reporting in the eval, it does not change
    the fallback."""
    parsed = guidance.guidance_for_record(_toyota_record())
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 5
    assert all(f.get("source") == "table"
               for f in parsed["figures"])


# --- Wiring: the eval's round_18_2 section ----------------------

def test_eval_round_18_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 18.2 verdict in a new
    round_18_2 section (win: all three flow parent rows parse
    with spans and forecasts, all three balance-sheet parents
    parse with forecast UNKNOWN, all 10 geo sub-rows parse,
    both sum cross-checks pass), keeps the 13.3, 14.2, 14.3,
    15.1, 15.2, 15.3, 16.1, 16.2, 16.3, 17.1, 17.2 and 17.3
    verdicts, and still exits 0 on the 11.1/11.2/12.2 win
    rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-07", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_18_2 = summary["round_18_2"]
    assert round_18_2["verdict"] == "win"
    table_b = round_18_2["table_b"]
    assert table_b["status"] == "grounded"
    assert table_b["horizon"] == "FY2027"
    assert table_b["region"] == "supplemental_2"
    assert table_b["n_figures"] == 3
    assert [f["metric"] for f in table_b["figures"]] == [
        "R&D Expenses (billions of yen)",
        "Depreciation Expenses (billions of yen)",
        "Capital Expenditures (billions of yen)"]
    assert [f["value"] for f in table_b["figures"]] == [
        1600.0, 1650.0, 2300.0]
    assert all(f["source"] == "table"
               for f in table_b["figures"])
    assert all(f["table"] == "table_b"
               and f["region"] == "supplemental_2"
               for f in table_b["figures"])
    assert len(table_b["sub_rows"]) == 10
    assert all(row["status"] == "grounded"
               for row in table_b["sub_rows"])
    assert all(row["value"] is None
               for row in table_b["sub_rows"])
    for stem in (_TLA_STEM, _TA_STEM, _EQUITY_STEM):
        metric = table_b["metrics"][stem]
        assert metric["status"] == "grounded"
        assert metric["n_numbers"] == 9
        assert metric["value"] is None
    assert round_18_2["cross_checks"] == {
        "a_geographic_depreciation_expenses": True,
        "b_geographic_capital_expenditures": True,
    }
    assert all(check["passed"] for check in
               round_18_2["sum_checks"].values())
    assert round_18_2["sum_checks"][
        "a_geographic_depreciation_expenses"]["max_abs_diff"] == 0.3
    assert round_18_2["sum_checks"][
        "b_geographic_capital_expenditures"]["max_abs_diff"] == 0.4
    # The three flow parents have no Table A counterpart.
    assert "no Table A counterpart" in \
        round_18_2["table_a_note"]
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
    assert summary["round_16_3"]["cross_checks"] == {
        "a_sales_revenues_x1000": True,
        "b_operating_income_x1000": True,
    }
    assert summary["round_17_2"]["verdict"] == "win"
    assert summary["round_17_3"]["verdict"] == "win"
