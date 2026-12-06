"""Tests for Round 17, PR 17.2: Table B sub-rows, more parent
rows and FX rates (protocol §17.2).

SYNTHETIC FIRST, in file order: the extended reader is proven
on synthetic Supplemental-1-shaped tables — all five parent
rows, both sub-groups under Sales Revenues and Operating
Income, FX rows with and without "as premise:", a 10-number
sub-row (forecast parses) beside 9-number sub-rows (forecast
UNKNOWN, never guessed), a duplicated sub-row label within a
sub-group (that sub-row UNKNOWN), a missing parent row (that
metric UNKNOWN), a sub-row label occurring in two different
parents' blocks (each scoped correctly), and a duplicated
parent label (whole table refused) — BEFORE any test runs it
on the Toyota fixture. The Toyota tests then check the frozen
fixture, the span discipline, the two pre-registered Table A
cross-checks (a)/(b), the four pre-registered sum cross-checks
(c)/(d), both FX premise values, the Table A regression and
the 16.3 two-row regression, and the eval's new round_17_2
section.

The published Table A figures (income before income taxes
4,960,000; net income 3,570,000, JPY million) are
cross-checks, never targets: the rule is structural, and a
mismatch would be published as a failure, not tuned away.
"""

import json
from pathlib import Path

from toolkit import guidance, table_guidance

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = ROOT / "examples" / "earnings-guidance-toyota-2026-12-01.json"

_SALES_STEM = "Sales Revenues"
_OI_STEM = "Operating Income"
_SHARE_STEM = ("Share of Profit (Loss) of Investments Accounted "
               "for Using the Equity Method")
_INCOME_STEM = "Income before Income Taxes"
_NET_STEM = "Net Income Attributable to Toyota Motor Corporation"

_GEO_LABELS = ("Japan", "North America", "Europe", "Asia", "Other",
               "Elimination")
_SEG_LABELS = ("Automotive", "Financial Services", "All Other",
               "Elimination")


def _fmt(value):
    return f"{value:,.1f}"


def _row(label, values):
    return f"{label} " + " ".join(_fmt(v) for v in values)


def _sales_geo():
    return {
        "Japan": [100.0 + j for j in range(9)],
        "North America": [200.0 + j for j in range(9)],
        "Europe": [300.0 + j for j in range(9)],
        "Asia": [400.0 + j for j in range(9)],
        "Other": [50.0 + j for j in range(9)],
        "Elimination": [-10.0 - j for j in range(9)],
    }


def _sales_seg():
    return {
        "Automotive": [900.0 + 2 * j for j in range(9)],
        "Financial Services": [100.0 + j for j in range(9)],
        "All Other": [50.0 + j for j in range(9)],
        "Elimination": [-10.0 for _ in range(9)],
    }


def _oi_geo(ten_number_japan=True):
    values = {
        "Japan": [10.0 + j for j in range(9)],
        "North America": [20.0 + j for j in range(9)],
        "Europe": [30.0 + j for j in range(9)],
        "Asia": [40.0 + j for j in range(9)],
        "Other": [5.0 + j for j in range(9)],
        "Elimination": [-1.0 - j for j in range(9)],
    }
    if ten_number_japan:
        # The 10th token is the forecast column.
        values["Japan"] = values["Japan"] + [999.9]
    return values


def _oi_seg():
    return {
        "Automotive": [90.0 + 3 * j for j in range(9)],
        "Financial Services": [10.0 + j for j in range(9)],
        "All Other": [5.0 + j for j in range(9)],
        "Elimination": [-1.0 - j for j in range(9)],
    }


def _parent_totals(geo, seg):
    """Period-column totals: geo and segment sub-rows agree
    by construction, so the parent row is their common sum
    (the synthetic sum cross-checks then pass)."""
    totals = [sum(geo[lab][j] for lab in _GEO_LABELS)
              for j in range(9)]
    assert totals == [sum(seg[lab][j] for lab in _SEG_LABELS)
                      for j in range(9)]
    return totals


def _synthetic_table_b_17_2(year="2030", prior="2029",
                            units="billions", drop_parent=None,
                            duplicate_subrow=None,
                            usd_premise=True, euro_premise=False,
                            oi_japan_ten=True):
    """One flattened-text Supplemental 1 table, mirroring the
    Toyota layout: column headers (FY{prior}/FY{year} quarters
    plus a Forecast 12 months column), FX rows, the Number of
    Employees row, all five parent rows with geographic and
    business-segment sub-rows under Sales Revenues and
    Operating Income, ratio rows after the parents that carry
    them, and a dividend row after Net Income (not parsed).
    ``drop_parent`` is a parent stem to omit entirely;
    ``duplicate_subrow`` is a (parent stem, group, label)
    triple whose row is repeated inside that sub-group;
    ``usd_premise`` / ``euro_premise`` control the "as
    premise:" forecast assumption on each FX row."""
    y, p = int(year), int(prior)
    header = (
        f"Supplemental Material for Financial Results for FY{year} "
        f"First Half (Consolidated) < IFRS > FY{prior} FY{year} "
        f"FY{year} 1Q ({p}/4-6) 2Q ({p}/7-9) First Half 6 months "
        f"({p}/4-9) 3Q ({p}/10-12) 4Q ({y}/1-3) 12 months "
        f"('{str(p)[2:]}/4-'{str(y)[2:]}/3) 1Q ({y}/4-6) "
        f"2Q ({y}/7-9) First Half 6 months ({y}/4-9) "
        f"Forecast 12 months ('{str(y)[2:]}/4-'{str(y + 1)[2:]}/3) "
        "Foreign Exchange Rates ")
    usd = "Yen to US Dollar Rate 145 147 146 154 157 151 160 159 159"
    if usd_premise:
        usd += " as premise:157"
    eur = "Yen to Euro Rate 164 172 168 179 184 175 185 183 184"
    if euro_premise:
        eur += " as premise:182"
    body = (header + usd + " " + eur + " Number of Employees "
            "389,144 390,024 390,024 390,241 390,927 390,927 "
            "367,990 367,173 367,173 (Note 2) ")
    sales_geo = _sales_geo()
    sales_seg = _sales_seg()
    oi_geo = _oi_geo(ten_number_japan=oi_japan_ten)
    oi_seg = _oi_seg()
    sales_parent = _parent_totals(sales_geo, sales_seg) + [2000.0]
    oi_parent = _parent_totals(oi_geo, oi_seg) + [500.0]

    def _block(parent_label, parent_values, geo, seg,
               ratio_label=None, duplicate=None):
        rows = [_row(parent_label, parent_values)]
        if ratio_label is not None:
            rows.append(
                f"({ratio_label}) (%) (9.5 ) (6.8 ) (8.1 ) (8.9 ) "
                "(4.5 ) (7.4 ) (7.9 ) (8.4 ) (8.1 ) (7.3 )")
        if geo is not None:
            rows.append("Geographic Information")
            geo_rows = [_row(lab, geo[lab]) for lab in _GEO_LABELS]
            if duplicate is not None and \
                    duplicate[1] == "geographic":
                _, _, dup_label = duplicate
                dup_at = _GEO_LABELS.index("Europe")
                geo_rows.insert(
                    dup_at + 1,
                    _row(dup_label, [7.7] * 9))
            rows.extend(geo_rows)
        if seg is not None:
            rows.append("Business Segment")
            seg_rows = [_row(lab, seg[lab]) for lab in _SEG_LABELS]
            if duplicate is not None and \
                    duplicate[1] == "segment":
                _, _, dup_label = duplicate
                dup_at = _SEG_LABELS.index("Financial Services")
                seg_rows.insert(
                    dup_at + 1,
                    _row(dup_label, [8.8] * 9))
            rows.extend(seg_rows)
        return " ".join(rows) + " "

    parents = [
        (_SALES_STEM, sales_parent, sales_geo, sales_seg, None),
        (_OI_STEM, oi_parent, oi_geo, oi_seg,
         "Operating Income Ratio"),
        (_SHARE_STEM,
         [11.0, 22.0, 33.0, 44.0, 55.0, 66.0, 77.0, 88.0, 99.0,
          111.0], None, None, None),
        (_INCOME_STEM,
         [101.0, 202.0, 303.0, 404.0, 505.0, 606.0, 707.0, 808.0,
          909.0, 1010.0], None, None,
         "Income before Income Taxes Ratio"),
        (_NET_STEM,
         [21.0, 42.0, 63.0, 84.0, 105.0, 126.0, 147.0, 168.0,
          189.0, 210.0], None, None, "Net Income Ratio"),
    ]
    for stem, values, geo, seg, ratio in parents:
        if stem == drop_parent:
            continue
        # The duplicate row belongs to this parent's block
        # only when the triple names this parent.
        dup = duplicate_subrow if (
            duplicate_subrow is not None
            and duplicate_subrow[0] == stem) else None
        body += _block(
            f"{stem} ({units} of yen)", values, geo, seg, ratio,
            duplicate=dup)
    body += ("Cash Dividends (billions of yen) - 586.5 586.5 - "
             "651.6 1,238.2 - 588.9 588.9 (Note 3) ")
    return body + "Table of Contents Supplemental 2"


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


def _subrow(parsed, parent_stem, group, label):
    matches = [row for row in parsed["sub_rows"]
               if row["parent_stem"] == parent_stem
               and row["group"] == group
               and row["label"] == label]
    assert len(matches) == 1, (parent_stem, group, label, matches)
    return matches[0]


# --- Synthetic tables: the reader, proven before Toyota -------

def test_synthetic_all_parents_subrows_and_fx():
    text = _synthetic_table_b_17_2()
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2030"
    assert parsed["table"] == "table_b"
    figures = parsed["figures"]
    assert len(figures) == 5
    assert [f["metric"] for f in figures] == [
        "Sales Revenues (billions of yen)",
        "Operating Income (billions of yen)",
        ("Share of Profit (Loss) of Investments Accounted for "
        "Using the Equity Method (billions of yen)"),
        "Income before Income Taxes (billions of yen)",
        ("Net Income Attributable to Toyota Motor Corporation "
        "(billions of yen)")]
    assert [f["value"] for f in figures] == [
        2000.0, 500.0, 111.0, 1010.0, 210.0]
    assert [f["unit"] for f in figures] == ["JPY billion"] * 5
    assert [f["currency"] for f in figures] == ["JPY"] * 5
    assert [f["qualifier"] for f in figures] == [None] * 5
    assert all(parsed["metrics"][stem]["n_numbers"] == 10
               for stem in (_SALES_STEM, _OI_STEM, _SHARE_STEM,
                            _INCOME_STEM, _NET_STEM))
    _assert_spans(text, figures)
    # 20 sub-rows: 6 geographic + 4 segment under each of
    # the Sales Revenues and Operating Income parents; the
    # other three parents carry no sub-group headers, so no
    # sub-rows.
    assert len(parsed["sub_rows"]) == 20
    assert all(row["status"] == "grounded"
               for row in parsed["sub_rows"])
    assert all(row["source"] == "table"
               and row["table"] == "table_b"
               for row in parsed["sub_rows"])
    # A 10-number sub-row carries a forecast (last token,
    # with a span); every 9-number sub-row has NO forecast
    # column — forecast UNKNOWN, never guessed.
    oi_japan = _subrow(parsed, _OI_STEM, "geographic", "Japan")
    assert oi_japan["n_numbers"] == 10
    assert oi_japan["value"] == 999.9
    assert oi_japan["span_text"] == "999.9"
    assert text[oi_japan["span_start"]:oi_japan["span_end"]] \
        == "999.9"
    assert oi_japan["values"] == [10.0 + j for j in range(9)] \
        + [999.9]
    sales_japan = _subrow(parsed, _SALES_STEM, "geographic",
                          "Japan")
    assert sales_japan["n_numbers"] == 9
    assert sales_japan["value"] is None
    assert sales_japan["span_start"] is None
    assert sales_japan["values"] == [100.0 + j for j in range(9)]
    assert "no forecast column" in sales_japan["reason"]
    # Every sub-row value span is an offset into the text.
    for row in parsed["sub_rows"]:
        for span in row["spans"]:
            assert text[span["span_start"]:span["span_end"]] \
                == span["span_text"]
    # FX: USD carries an "as premise:" forecast assumption,
    # Euro does not — its forecast is UNKNOWN, its values
    # still parse.
    fx = parsed["fx"]
    usd = fx["Yen to US Dollar Rate"]
    assert usd["status"] == "grounded"
    assert usd["values"] == [145.0, 147.0, 146.0, 154.0, 157.0,
                             151.0, 160.0, 159.0, 159.0]
    assert usd["forecast"] == 157.0
    assert usd["unit"] == "rate"
    assert text[usd["forecast_span_start"]:
                usd["forecast_span_end"]] == "157"
    eur = fx["Yen to Euro Rate"]
    assert eur["status"] == "grounded"
    assert eur["values"] == [164.0, 172.0, 168.0, 179.0, 184.0,
                             175.0, 185.0, 183.0, 184.0]
    assert eur["forecast"] is None
    assert "as premise:" in eur["reason"]
    # The synthetic sum cross-checks pass: geo and segment
    # sub-rows + Elimination sum to the parent totals.
    sums = table_guidance.check_table_b_subrow_sums(parsed)
    assert all(check["passed"] for check in sums.values())
    assert set(sums) == {
        "c_geographic_sales", "c_geographic_operating_income",
        "d_segment_sales", "d_segment_operating_income"}
    assert all(check["max_abs_diff"] == 0.0
               for check in sums.values())


def test_synthetic_fx_without_premise_forecast_unknown():
    text = _synthetic_table_b_17_2(usd_premise=False,
                                   euro_premise=False)
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    usd = parsed["fx"]["Yen to US Dollar Rate"]
    assert usd["status"] == "grounded"
    assert usd["values"][0] == 145.0
    assert usd["forecast"] is None
    assert "as premise:" in usd["reason"]


def test_synthetic_fx_with_premise_on_both_rows():
    text = _synthetic_table_b_17_2(euro_premise=True)
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    assert parsed["fx"]["Yen to Euro Rate"]["forecast"] == 182.0
    assert parsed["fx"]["Yen to US Dollar Rate"]["forecast"] \
        == 157.0


def test_synthetic_duplicated_subrow_label_is_unknown():
    # "Japan" occurs twice inside the Sales Revenues
    # geographic sub-group: that sub-row is UNKNOWN, the
    # other Sales sub-rows still parse, and Operating
    # Income's Japan (a different parent's block) is
    # unaffected.
    text = _synthetic_table_b_17_2(
        duplicate_subrow=(_SALES_STEM, "geographic", "Japan"))
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    assert parsed["status"] == "grounded"
    japan = _subrow(parsed, _SALES_STEM, "geographic", "Japan")
    assert japan["status"] == "UNKNOWN"
    assert "2 times" in japan["reason"]
    assert japan["value"] is None
    assert _subrow(parsed, _SALES_STEM, "geographic",
                   "North America")["status"] == "grounded"
    assert _subrow(parsed, _SALES_STEM, "geographic",
                   "North America")["values"] == \
        [200.0 + j for j in range(9)]
    assert _subrow(parsed, _OI_STEM, "geographic",
                   "Japan")["status"] == "grounded"
    assert _subrow(parsed, _OI_STEM, "geographic",
                   "Japan")["value"] == 999.9


def test_synthetic_missing_parent_row_is_unknown():
    # The Share of Profit row is absent entirely: that
    # metric is UNKNOWN, the other four parents still parse.
    text = _synthetic_table_b_17_2(drop_parent=_SHARE_STEM)
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 4
    assert [f["value"] for f in parsed["figures"]] == [
        2000.0, 500.0, 1010.0, 210.0]
    assert parsed["metrics"][_SHARE_STEM]["status"] == "UNKNOWN"
    assert "does not occur" in \
        parsed["metrics"][_SHARE_STEM]["reason"]
    _assert_spans(text, parsed["figures"])


def test_synthetic_subrow_label_scoped_per_parent():
    # "Japan" occurs in two different parents' blocks; each
    # instance is scoped to its own block with its own
    # values — the Sales values are not the Operating Income
    # values.
    text = _synthetic_table_b_17_2()
    parsed = table_guidance.parse_table(text, "table_b_subrows")
    sales_japan = _subrow(parsed, _SALES_STEM, "geographic",
                          "Japan")
    oi_japan = _subrow(parsed, _OI_STEM, "geographic", "Japan")
    assert sales_japan["values"] == [100.0 + j for j in range(9)]
    assert oi_japan["values"][:9] == [10.0 + j for j in range(9)]
    assert sales_japan["values"] != oi_japan["values"][:9]
    assert sales_japan["parent"] == \
        "Sales Revenues (billions of yen)"
    assert oi_japan["parent"] == \
        "Operating Income (billions of yen)"
    # "All Other" wins over "Other": the segment sub-row is
    # "All Other", and no geographic "Other" leaks into the
    # segment group.
    assert _subrow(parsed, _SALES_STEM, "segment",
                   "All Other")["values"] == \
        [50.0 + j for j in range(9)]
    assert _subrow(parsed, _SALES_STEM, "geographic",
                   "Other")["values"] == [50.0 + j for j in range(9)]


def test_synthetic_duplicated_parent_refuses_whole_table():
    text = _synthetic_table_b_17_2()
    duplicate = text.replace(
        "Geographic Information Japan 100.0",
        "Net Income Attributable to Toyota Motor Corporation "
        "(billions of yen) 1.0 2.0 3.0 Geographic Information "
        "Japan 100.0", 1)
    parsed = table_guidance.parse_table(duplicate,
                                        "table_b_subrows")
    assert parsed["status"] == "UNKNOWN"
    assert parsed["figures"] == []
    assert _NET_STEM in parsed["reason"]
    assert "2 times" in parsed["reason"]


def test_parse_table_dispatch_17_2():
    text = _synthetic_table_b_17_2()
    extended = table_guidance.parse_table(text, "table_b_subrows")
    assert extended["status"] == "grounded"
    assert len(extended["figures"]) == 5
    # The 16.3 two-row reader is unchanged by the extension.
    assert len(table_guidance.parse_table(
        text, "table_b")["figures"]) == 2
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


def _toyota_extended():
    return table_guidance.parse_table(
        _toyota_text(), "table_b_subrows")


def test_toyota_extended_five_parents_with_spans():
    parsed = _toyota_extended()
    assert parsed["status"] == "grounded"
    assert parsed["horizon"] == "FY2027"
    assert parsed["table"] == "table_b"
    figures = parsed["figures"]
    assert len(figures) == 5
    assert [f["metric"] for f in figures] == [
        "Sales Revenues (billions of yen)",
        "Operating Income (billions of yen)",
        ("Share of Profit (Loss) of Investments Accounted for "
        "Using the Equity Method (billions of yen)"),
        "Income before Income Taxes (billions of yen)",
        ("Net Income Attributable to Toyota Motor Corporation "
        "(billions of yen)")]
    assert [f["value"] for f in figures] == [
        53500.0, 3900.0, 600.0, 4960.0, 3570.0]
    assert [f["unit"] for f in figures] == ["JPY billion"] * 5
    assert [f["currency"] for f in figures] == ["JPY"] * 5
    assert [f["qualifier"] for f in figures] == [None] * 5
    assert all(parsed["metrics"][stem]["n_numbers"] == 10
               for stem in (_SALES_STEM, _OI_STEM, _SHARE_STEM,
                            _INCOME_STEM, _NET_STEM))
    _assert_spans(_toyota_text(), figures)


def test_toyota_subrows_parse_table():
    """All 20 sub-rows parse (6 geographic + 4 segment under
    each of Sales Revenues and Operating Income); the other
    three parents carry no sub-group headers, so no sub-rows.
    Every fixture sub-row has 9 numbers — no forecast column
    — so every forecast is UNKNOWN, never guessed."""
    parsed = _toyota_extended()
    assert len(parsed["sub_rows"]) == 20
    assert all(row["status"] == "grounded"
               for row in parsed["sub_rows"])
    assert all(row["value"] is None for row in parsed["sub_rows"])
    assert all(row["n_numbers"] == 9 for row in parsed["sub_rows"])
    assert all(row["source"] == "table"
               and row["table"] == "table_b"
               for row in parsed["sub_rows"])
    for parent_stem in (_SALES_STEM, _OI_STEM):
        geo = [row for row in parsed["sub_rows"]
               if row["parent_stem"] == parent_stem
               and row["group"] == "geographic"]
        seg = [row for row in parsed["sub_rows"]
               if row["parent_stem"] == parent_stem
               and row["group"] == "segment"]
        assert [row["label"] for row in geo] == list(_GEO_LABELS)
        assert [row["label"] for row in seg] == list(_SEG_LABELS)
    assert not [row for row in parsed["sub_rows"]
                if row["parent_stem"] in
                (_SHARE_STEM, _INCOME_STEM, _NET_STEM)]
    # Spot-check full value lists, including negatives.
    assert _subrow(parsed, _SALES_STEM, "geographic",
                   "Japan")["values"] == [
        5210.7, 5302.5, 10513.2, 5812.3, 5748.4, 22074.1,
        5824.5, 5928.0, 11752.5]
    assert _subrow(parsed, _SALES_STEM, "segment",
                   "Automotive")["values"] == [
        11039.6, 11060.8, 22100.5, 12072.7, 11244.4, 45417.7,
        12012.7, 11968.3, 23981.1]
    assert _subrow(parsed, _OI_STEM, "geographic",
                   "North America")["values"] == [
        -21.1, -46.7, -67.8, 162.8, -287.5, -192.5, 185.4,
        -19.2, 166.1]
    assert _subrow(parsed, _OI_STEM, "segment",
                   "Elimination")["values"] == [
        -5.0, 5.8, 0.8, -3.7, 8.1, 5.3, -13.7, 5.3, -8.4]
    # Every sub-row value span is an offset into the text.
    for row in parsed["sub_rows"]:
        assert row["parent"] in (
            "Sales Revenues (billions of yen)",
            "Operating Income (billions of yen)")
        for span in row["spans"]:
            assert _toyota_text()[span["span_start"]:
                                  span["span_end"]] \
                == span["span_text"]
            assert float(span["span_text"].replace(",", "")) \
                in row["values"]


def test_toyota_fx_rows_with_premise_values():
    parsed = _toyota_extended()
    fx = parsed["fx"]
    usd = fx["Yen to US Dollar Rate"]
    assert usd["status"] == "grounded"
    assert usd["values"] == [145.0, 147.0, 146.0, 154.0, 157.0,
                             151.0, 160.0, 159.0, 159.0]
    assert usd["forecast"] == 157.0
    assert usd["unit"] == "rate"
    assert _toyota_text()[usd["forecast_span_start"]:
                          usd["forecast_span_end"]] == "157"
    eur = fx["Yen to Euro Rate"]
    assert eur["status"] == "grounded"
    assert eur["values"] == [164.0, 172.0, 168.0, 179.0, 184.0,
                             175.0, 185.0, 183.0, 184.0]
    assert eur["forecast"] == 182.0
    assert eur["unit"] == "rate"
    assert _toyota_text()[eur["forecast_span_start"]:
                          eur["forecast_span_end"]] == "182"


def test_toyota_cross_check_a_income_before_taxes_x1000():
    """(a) Table B income-before-income-taxes forecast x 1000
    equals the Table A value (4,960,000, JPY million)."""
    text = _toyota_text()
    extended = _toyota_extended()
    income_b = next(
        f for f in extended["figures"]
        if f["metric"] ==
        "Income before Income Taxes (billions of yen)")
    assert income_b["value"] == 4960.0
    table_a = table_guidance.parse_forecast_table(text)
    income_a = next(
        f for f in table_a["figures"]
        if f["metric"] == "Income before income taxes")
    assert income_a["value"] == 4960000.0
    assert income_b["value"] * 1000 == income_a["value"]


def test_toyota_cross_check_b_net_income_x1000():
    """(b) Table B net-income forecast x 1000 equals the
    Table A value (3,570,000, JPY million)."""
    text = _toyota_text()
    extended = _toyota_extended()
    net_b = next(
        f for f in extended["figures"]
        if f["metric"] == "Net Income Attributable to Toyota "
                         "Motor Corporation (billions of yen)")
    assert net_b["value"] == 3570.0
    table_a = table_guidance.parse_forecast_table(text)
    net_a = next(
        f for f in table_a["figures"]
        if f["metric"] == "Net income attributable to Toyota "
                         "Motor Corporation")
    assert net_a["value"] == 3570000.0
    assert net_b["value"] * 1000 == net_a["value"]


def test_toyota_sum_cross_checks_c_and_d():
    """(c) geographic sub-rows + Elimination sum to the parent
    total within ±1.0 billion yen per period column, for both
    parents; (d) the same for business-segment sub-rows."""
    parsed = _toyota_extended()
    sums = table_guidance.check_table_b_subrow_sums(parsed)
    assert set(sums) == {
        "c_geographic_sales", "c_geographic_operating_income",
        "d_segment_sales", "d_segment_operating_income"}
    assert all(check["passed"] for check in sums.values())
    assert all(check["missing"] == []
               for check in sums.values())
    assert sums["c_geographic_sales"]["max_abs_diff"] == 0.3
    assert sums["d_segment_sales"]["max_abs_diff"] == 0.1
    assert sums["c_geographic_operating_income"][
        "max_abs_diff"] == 0.3
    assert sums["d_segment_operating_income"][
        "max_abs_diff"] == 0.2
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


# --- Regressions: Table A and the 16.3 two rows ---------------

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
    """parse_supplementary_table is UNCHANGED by the 17.2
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
    _assert_spans(_toyota_text(), figures)


def test_table_a_regression_guidance_for_record_still_table_a():
    """guidance_for_record still falls back to the Table A
    reader (5 figures, source table) — the 17.2 wiring adds
    Table B sub-row reporting in the eval, it does not change
    the fallback."""
    parsed = guidance.guidance_for_record(_toyota_record())
    assert parsed["status"] == "grounded"
    assert len(parsed["figures"]) == 5
    assert all(f.get("source") == "table"
               for f in parsed["figures"])


# --- Wiring: the eval's round_17_2 section ----------------------

def test_eval_round_17_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 17.2 verdict in a new
    round_17_2 section (win: all five parent rows parse with
    spans, both Table A cross-checks pass, all 20 sub-rows
    parse, all four sum cross-checks pass, both FX rows parse
    with premise values), keeps the 13.3, 14.2, 14.3, 15.1,
    15.2, 15.3, 16.1, 16.2 and 16.3 verdicts, and still exits
    0 on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-07", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["toyota_verdict"] == "win"
    round_17_2 = summary["round_17_2"]
    assert round_17_2["verdict"] == "win"
    table_b = round_17_2["table_b"]
    assert table_b["status"] == "grounded"
    assert table_b["horizon"] == "FY2027"
    assert table_b["n_figures"] == 5
    assert [f["metric"] for f in table_b["figures"]] == [
        "Sales Revenues (billions of yen)",
        "Operating Income (billions of yen)",
        ("Share of Profit (Loss) of Investments Accounted for "
        "Using the Equity Method (billions of yen)"),
        "Income before Income Taxes (billions of yen)",
        ("Net Income Attributable to Toyota Motor Corporation "
        "(billions of yen)")]
    assert [f["value"] for f in table_b["figures"]] == [
        53500.0, 3900.0, 600.0, 4960.0, 3570.0]
    assert all(f["source"] == "table"
               for f in table_b["figures"])
    assert all(f["table"] == "table_b"
               for f in table_b["figures"])
    assert len(table_b["sub_rows"]) == 20
    assert all(row["status"] == "grounded"
               for row in table_b["sub_rows"])
    assert table_b["fx"]["Yen to US Dollar Rate"]["forecast"] \
        == 157.0
    assert table_b["fx"]["Yen to Euro Rate"]["forecast"] == 182.0
    assert round_17_2["cross_checks"] == {
        "a_income_before_income_taxes_x1000": True,
        "b_net_income_x1000": True,
        "c_geographic_sales": True,
        "c_geographic_operating_income": True,
        "d_segment_sales": True,
        "d_segment_operating_income": True,
    }
    assert all(check["passed"] for check in
               round_17_2["sum_checks"].values())
    # Table A alongside Table B in the same section.
    table_a = round_17_2["table_a"]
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
    assert summary["round_16_3"]["verdict"] == "win"
    assert summary["round_16_3"]["cross_checks"] == {
        "a_sales_revenues_x1000": True,
        "b_operating_income_x1000": True,
    }
