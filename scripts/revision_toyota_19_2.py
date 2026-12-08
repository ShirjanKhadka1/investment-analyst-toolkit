"""Forecast revision: Toyota FY2027, prior quarter vs current
(protocol §19.2, pre-registered in
``docs/round-19-protocol.md`` before any implementation).

The reader parses the current Toyota exhibit's forecasts —
Table A (15.1), Supplemental 1 parents (16.3/17.2),
Supplemental 2 flow parents (18.2), FX premise rows (17.2)
— but it has no revision history. This module runs the
EXISTING readers (``toolkit.table_guidance.parse_table``,
unchanged) on the frozen prior exhibit
(``examples/earnings-guidance-toyota-prior-2026-12-07.json``,
the 2026-08-04 6-K exhibit 99.1 selected by the mechanical
walk in ``scripts/fetch_toyota_prior_guidance_19_2.py``) and
on the frozen current exhibit
(``examples/earnings-guidance-toyota-2026-12-01.json``), and
publishes the revision table: 15 rows, each with old value,
new value, direction and magnitude — or UNKNOWN with the
exact reason. The revision read is a measurement of what
changed, not a direction signal: no sentiment score, no edge
claim, no trade call is made from it.

Comparison rule (fixed in the protocol, mechanical, no
outcome tuning): raised if new > old, lowered if new < old,
unchanged if exactly equal after unit normalisation via the
fixed map (millions <-> billions); magnitude =
|new - old| / |old| x 100, reported with the 17.1 bands
(small <5%, medium 5-15%, large >=15%), never a score
weight; previous value 0 -> magnitude "undefined",
direction still follows the sign. Rows UNKNOWN in either
exhibit (missing region, failed parse, failed cross-check)
are recorded UNKNOWN with the reason — never filled, never
carried forward. A gate-UNKNOWN row still records the
reader-derived old/new values as evidence (with spans)
alongside direction UNKNOWN: recording what the reader read
is evidence, not a fill — the direction is never invented.

Cross-checks (pre-registered, validation not targets):
- Table A (prior): 15.1 (b) applies literally (Table B
  sales x 1000 == Table A sales). 15.1 (a) as written names
  the CURRENT exhibit's published anchors (53,500,000 /
  3,900,000), which cannot validate the prior exhibit — the
  prior forecast differs by construction, and applying the
  current anchors to it would fail by design. Its structural
  analogue serves the same validation purpose (confirming
  the reader's positional column consumption lands sales
  and operating income on the right values, checked against
  an independent read in the same exhibit): Table A sales
  == Supplemental 1 Sales Revenues x 1000 AND Table A
  operating income == Supplemental 1 Operating Income
  x 1000. Recorded as ``a_structural`` with this reason, not
  as the literal check. The 17.2 (a)/(b)-style agreement
  (income before taxes / net income x 1000 == Table A) is
  reported as supporting evidence.
- Supplemental 1: the 17.2 sum cross-checks (c)/(d) must
  pass for the region. Supplemental 2: the 18.2 sum
  cross-checks (a)/(b) must pass for the region. If a
  cross-check fails, that region's revision is UNKNOWN with
  the mismatch published — no rule tuning to force
  agreement. The checks are run exactly as pre-registered
  (9 period columns); a Q1 exhibit's 6-column table fails
  them on shape, and that shape failure is the published
  reason — the check is not redefined to fit the data.

Pure, frozen text only — NO network; the EDGAR contact
email goes nowhere in this module.

Round 20, PR 20.2 (protocol §20.2) generalises the two
gates in ``toolkit.table_guidance`` (column-count-agnostic
sum checks, spacing-tolerant FX premise pattern). This
module's gate rules are pinned to the 19.2-fixed ones
(``SUM_PERIOD_COLUMNS_19_2`` / ``PREMISE_RE_19_2``,
defaults of ``_read_exhibit`` / ``build_revision`` /
``run_revision``) so the published 19.2 table recomputes
identically and the 19.2 section stays the historical
record — the pin is a preservation of the published
record, not a change to the 19.2 comparison or verdict.
The recomputed table lives in
``scripts/revision_toyota_20_2.py``.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import table_guidance as table_guidance_mod

ROOT = Path(__file__).resolve().parent.parent
PRIOR_FIXTURE = (ROOT / "examples"
                 / "earnings-guidance-toyota-prior-2026-12-07.json")
CURRENT_FIXTURE = (ROOT / "examples"
                   / "earnings-guidance-toyota-2026-12-01.json")

# Fixed unit-normalisation map (protocol §19.2 rule 3):
# millions <-> billions, JPY per share and FX rates unscaled.
UNIT_SCALE = {
    "JPY million": 1_000_000,
    "JPY billion": 1_000_000_000,
    "JPY": 1,
    "rate": 1,
}

# The 19.2-fixed gate rules, pinned as explicit parameters
# so the published 19.2 table recomputes identically after
# Round 20 generalises the toolkit defaults (protocol
# §20.2): the sum checks run over exactly 9 period columns
# (``SUM_PERIOD_COLUMNS_19_2``), and the FX premise pattern
# needs the number immediately after "as premise:" — no
# whitespace tolerated (``PREMISE_RE_19_2``). These are the
# defaults of ``_read_exhibit`` / ``build_revision`` /
# ``run_revision`` below; ``scripts/revision_toyota_20_2.py``
# passes the generalised rules instead
# (``period_columns=None``, ``premise_re=None``). Nothing
# about the 19.2 comparison or the 19.2 verdict changes.
SUM_PERIOD_COLUMNS_19_2 = 9
PREMISE_RE_19_2 = re.compile(r"as premise:(-?[\d,]+(?:\.\d+)?)")

# Rows in scope (fixed, 15 total). Table A labels are the
# reader's fixed vocabulary (``METRIC_LABELS``); the
# Supplemental 1/2 labels are the full labels as they occur
# in the exhibit (the reader's ``metric``); the FX rows are
# the fixed FX labels.
TABLE_A_LABELS = tuple(table_guidance_mod.METRIC_LABELS)
SUPPLEMENTAL_1_LABELS = (
    "Sales Revenues (billions of yen)",
    "Operating Income (billions of yen)",
    ("Share of Profit (Loss) of Investments Accounted for "
     "Using the Equity Method (billions of yen)"),
    "Income before Income Taxes (billions of yen)",
    ("Net Income Attributable to Toyota Motor Corporation "
     "(billions of yen)"),
)
SUPPLEMENTAL_2_FLOW_LABELS = (
    "R&D Expenses (billions of yen)",
    "Depreciation Expenses (billions of yen)",
    "Capital Expenditures (billions of yen)",
)
FX_LABELS = (
    "Yen to US Dollar Rate",
    "Yen to Euro Rate",
)

ROW_SPECS = (
    [("table_a", label) for label in TABLE_A_LABELS]
    + [("supplemental_1", label)
       for label in SUPPLEMENTAL_1_LABELS]
    + [("supplemental_2", label)
       for label in SUPPLEMENTAL_2_FLOW_LABELS]
    + [("fx", label) for label in FX_LABELS]
)


def magnitude_band(magnitude_pct):
    """The 17.1 bands for a revision magnitude: small <5%,
    medium 5-15%, large >=15%; None (previous value 0) ->
    "undefined"."""
    if magnitude_pct is None:
        return "undefined"
    if magnitude_pct < 5.0:
        return "small"
    if magnitude_pct < 15.0:
        return "medium"
    return "large"


def compare_revision(old, new):
    """Compare one row's old vs new forecast figure.

    ``old`` / ``new`` are ``{"value": float, "unit": str}``
    (the reader's figure, or the FX record's forecast) or
    None when the row is missing in that exhibit. Returns a
    record with ``status`` ("measured" or "UNKNOWN"),
    ``direction`` ("raised" / "lowered" / "unchanged" /
    "UNKNOWN"), ``magnitude_pct`` (float, or None when the
    previous value is 0 or the row is UNKNOWN),
    ``magnitude_band`` (the 17.1 band, or "undefined" /
    "UNKNOWN"), the normalised values, and ``reason``.
    """
    if old is None and new is None:
        return {"status": "UNKNOWN", "direction": "UNKNOWN",
                "magnitude_pct": None,
                "magnitude_band": "UNKNOWN",
                "old_normalised": None, "new_normalised": None,
                "reason": "row missing in both exhibits"}
    if old is None:
        return {"status": "UNKNOWN", "direction": "UNKNOWN",
                "magnitude_pct": None,
                "magnitude_band": "UNKNOWN",
                "old_normalised": None,
                "new_normalised": (
                    new["value"] * UNIT_SCALE[new["unit"]]
                    if new is not None and new["unit"] in UNIT_SCALE
                    else None),
                "reason": "row missing in the prior exhibit"}
    if new is None:
        return {"status": "UNKNOWN", "direction": "UNKNOWN",
                "magnitude_pct": None,
                "magnitude_band": "UNKNOWN",
                "old_normalised": (
                    old["value"] * UNIT_SCALE[old["unit"]]
                    if old["unit"] in UNIT_SCALE else None),
                "new_normalised": None,
                "reason": "row missing in the current exhibit"}
    if old["unit"] not in UNIT_SCALE:
        return {"status": "UNKNOWN", "direction": "UNKNOWN",
                "magnitude_pct": None,
                "magnitude_band": "UNKNOWN",
                "old_normalised": None, "new_normalised": None,
                "reason": f"old unit {old['unit']!r} is not in "
                          "the fixed unit-normalisation map"}
    if new["unit"] not in UNIT_SCALE:
        return {"status": "UNKNOWN", "direction": "UNKNOWN",
                "magnitude_pct": None,
                "magnitude_band": "UNKNOWN",
                "old_normalised": (
                    old["value"] * UNIT_SCALE[old["unit"]]),
                "new_normalised": None,
                "reason": f"new unit {new['unit']!r} is not in "
                          "the fixed unit-normalisation map"}
    old_norm = old["value"] * UNIT_SCALE[old["unit"]]
    new_norm = new["value"] * UNIT_SCALE[new["unit"]]
    if old_norm == new_norm:
        magnitude = 0.0 if old_norm != 0 else None
        return {"status": "measured", "direction": "unchanged",
                "magnitude_pct": magnitude,
                "magnitude_band": magnitude_band(magnitude),
                "old_normalised": old_norm,
                "new_normalised": new_norm, "reason": None}
    direction = "raised" if new_norm > old_norm else "lowered"
    if old_norm == 0:
        return {"status": "measured", "direction": direction,
                "magnitude_pct": None,
                "magnitude_band": "undefined",
                "old_normalised": old_norm,
                "new_normalised": new_norm, "reason": None}
    magnitude = abs(new_norm - old_norm) / abs(old_norm) * 100.0
    return {"status": "measured", "direction": direction,
            "magnitude_pct": magnitude,
            "magnitude_band": magnitude_band(magnitude),
            "old_normalised": old_norm,
            "new_normalised": new_norm, "reason": None}


def _figure_record(figure):
    """The comparison input for one reader figure, plus its
    span evidence."""
    if figure is None:
        return None
    return {"value": figure["value"], "unit": figure["unit"],
            "span_start": figure.get("span_start"),
            "span_end": figure.get("span_end"),
            "span_text": figure.get("span_text")}


def _fx_record(fx_detail):
    """The comparison input for one FX row: the "as premise:"
    forecast assumption, or None when the fixed premise
    pattern finds none (forecast UNKNOWN, never guessed)."""
    if fx_detail is None:
        return None
    forecast = fx_detail.get("forecast")
    if forecast is None:
        return None
    return {"value": forecast, "unit": "rate",
            "span_start": fx_detail.get("forecast_span_start"),
            "span_end": fx_detail.get("forecast_span_end"),
            "span_text": fx_detail.get("forecast_span_text")}


def _read_exhibit(text,
                  period_columns=SUM_PERIOD_COLUMNS_19_2,
                  premise_re=PREMISE_RE_19_2):
    """Run the EXISTING readers on one frozen exhibit text.
    Returns the parses plus the Table A cross-check inputs.
    No reader is modified; a failing reader reports UNKNOWN
    with its reason. The gate rules are the 19.2-fixed ones
    by default (9-column sum checks, fixed premise pattern)
    so the published 19.2 table recomputes identically;
    callers pass the generalised rules explicitly."""
    table_a = table_guidance_mod.parse_table(text, "table_a")
    supp_1 = table_guidance_mod.parse_table(
        text, "table_b_subrows", premise_re=premise_re)
    supp_2 = table_guidance_mod.parse_table(
        text, "table_b_supplemental_2")
    return {
        "table_a": table_a,
        "table_a_by_metric": {
            f["metric"]: f for f in table_a.get("figures") or []},
        "table_b_sales_revenues_billions":
            table_guidance_mod.table_b_sales_revenues_billions(
                text),
        "supplemental_1": supp_1,
        "supplemental_1_by_metric": {
            f["metric"]: f for f in supp_1.get("figures") or []},
        "supplemental_1_fx": supp_1.get("fx") or {},
        "supplemental_1_sum_checks":
            table_guidance_mod.check_table_b_subrow_sums(
                supp_1, period_columns=period_columns),
        "supplemental_2": supp_2,
        "supplemental_2_by_metric": {
            f["metric"]: f for f in supp_2.get("figures") or []},
        "supplemental_2_sum_checks":
            table_guidance_mod.check_supplemental_2_subrow_sums(
                supp_2, period_columns=period_columns),
    }


def _table_a_cross_checks(prior):
    """The prior exhibit's Table A cross-checks (protocol
    §19.2): 15.1 (b) literally, 15.1 (a) by its structural
    analogue (see the module docstring), plus the 17.2
    (a)/(b)-style agreement as supporting evidence."""
    a_figures = prior["table_a_by_metric"]
    b_figures = prior["supplemental_1_by_metric"]
    sales_a = a_figures.get("Sales revenues", {}).get("value")
    op_a = a_figures.get("Operating income", {}).get("value")
    income_a = a_figures.get(
        "Income before income taxes", {}).get("value")
    net_a = a_figures.get(
        "Net income attributable to Toyota Motor Corporation",
        {}).get("value")
    sales_b = b_figures.get(
        "Sales Revenues (billions of yen)", {}).get("value")
    op_b = b_figures.get(
        "Operating Income (billions of yen)", {}).get("value")
    income_b = b_figures.get(
        "Income before Income Taxes (billions of yen)",
        {}).get("value")
    net_b = b_figures.get(
        "Net Income Attributable to Toyota Motor Corporation "
        "(billions of yen)", {}).get("value")
    table_b_sales = prior["table_b_sales_revenues_billions"]
    cross_b = bool(
        table_b_sales is not None and sales_a is not None
        and table_b_sales * 1000 == sales_a)
    cross_a_structural = bool(
        sales_a is not None and sales_b is not None
        and sales_b * 1000 == sales_a
        and op_a is not None and op_b is not None
        and op_b * 1000 == op_a)
    agreement_income = bool(
        income_b is not None and income_a is not None
        and income_b * 1000 == income_a)
    agreement_net = bool(
        net_b is not None and net_a is not None
        and net_b * 1000 == net_a)
    return {
        "a_structural_sales_operating_income_x1000":
            cross_a_structural,
        "b_table_b_agreement": cross_b,
        "supporting_income_before_income_taxes_x1000":
            agreement_income,
        "supporting_net_income_x1000": agreement_net,
        "prior_table_a_sales_revenues": sales_a,
        "prior_table_a_operating_income": op_a,
        "prior_table_b_sales_revenues_billions": table_b_sales,
    }


def _six_column_sum_diagnostic(prior):
    """Diagnostic evidence ONLY (never the gate): do the
    prior exhibit's sub-rows sum to the parent totals over
    the 6 period columns the Q1 exhibit actually carries?
    The pre-registered sum checks require 9 period columns
    and fail on shape; this diagnostic distinguishes a shape
    failure from a numeric disagreement. Returns
    ``{region: {"max_abs_diff": float or None}}``."""
    diagnostic = {}
    supp_1 = prior["supplemental_1"]
    metrics_1 = supp_1.get("metrics") or {}
    sub_rows_1 = supp_1.get("sub_rows") or []
    diffs_1 = []
    for stem in ("Sales Revenues", "Operating Income"):
        parent = (metrics_1.get(stem) or {}).get("values") or []
        for group, labels in (
                ("geographic", ("Japan", "North America",
                                "Europe", "Asia", "Other",
                                "Elimination")),
                ("segment", ("Automotive", "Financial Services",
                             "All Other", "Elimination"))):
            by_label = {row["label"]: row for row in sub_rows_1
                        if row.get("parent_stem") == stem
                        and row.get("group") == group}
            if len(parent) < 6:
                continue
            for column in range(6):
                try:
                    total = sum(
                        (by_label[lab].get("values") or [])[column]
                        for lab in labels)
                except (KeyError, IndexError, TypeError):
                    continue
                diffs_1.append(abs(total - parent[column]))
    diagnostic["supplemental_1"] = {
        "period_columns": 6,
        "max_abs_diff": max(diffs_1) if diffs_1 else None,
        "n_columns_checked": len(diffs_1)}
    supp_2 = prior["supplemental_2"]
    metrics_2 = supp_2.get("metrics") or {}
    sub_rows_2 = supp_2.get("sub_rows") or []
    diffs_2 = []
    for stem in ("Depreciation Expenses",
                 "Capital Expenditures"):
        parent = (metrics_2.get(stem) or {}).get("values") or []
        by_label = {row["label"]: row for row in sub_rows_2
                    if row.get("parent_stem") == stem}
        if len(parent) < 6:
            continue
        for column in range(6):
            try:
                total = sum(
                    (by_label[lab].get("values") or [])[column]
                    for lab in ("Japan", "North America",
                                "Europe", "Asia", "Other"))
            except (KeyError, IndexError, TypeError):
                continue
            diffs_2.append(abs(total - parent[column]))
    diagnostic["supplemental_2"] = {
        "period_columns": 6,
        "max_abs_diff": max(diffs_2) if diffs_2 else None,
        "n_columns_checked": len(diffs_2)}
    return diagnostic


def build_revision(prior_text, current_text,
                   period_columns=SUM_PERIOD_COLUMNS_19_2,
                   premise_re=PREMISE_RE_19_2):
    """Build the 15-row revision table from the two frozen
    exhibit texts. Returns the rows (each with old/new
    values, direction, magnitude, status and reason), the
    per-region parses and cross-checks, and the outcome:
    "complete" when all 15 rows are measured, else
    "partial" (measured rows plus UNKNOWN rows with
    reasons — no row is ever silently dropped). The gate
    rules default to the 19.2-fixed ones (9-column sum
    checks, fixed premise pattern); the generalised rules
    are passed explicitly by ``revision_toyota_20_2``."""
    prior = _read_exhibit(prior_text, period_columns, premise_re)
    current = _read_exhibit(current_text, period_columns,
                            premise_re)
    cross_a = _table_a_cross_checks(prior)
    table_a_gate = bool(
        cross_a["a_structural_sales_operating_income_x1000"]
        and cross_a["b_table_b_agreement"])
    sum_1 = prior["supplemental_1_sum_checks"]
    sum_1_bools = {key: bool(check.get("passed"))
                   for key, check in sum_1.items()}
    supp_1_gate = bool(sum_1_bools) and all(sum_1_bools.values())
    sum_2 = prior["supplemental_2_sum_checks"]
    sum_2_bools = {key: bool(check.get("passed"))
                   for key, check in sum_2.items()}
    supp_2_gate = bool(sum_2_bools) and all(sum_2_bools.values())

    def _old_new(table, label, source):
        if table == "table_a":
            old_fig = prior["table_a_by_metric"].get(label)
            new_fig = current["table_a_by_metric"].get(label)
        elif table == "supplemental_1":
            old_fig = prior["supplemental_1_by_metric"].get(label)
            new_fig = current["supplemental_1_by_metric"].get(label)
        elif table == "supplemental_2":
            old_fig = prior["supplemental_2_by_metric"].get(label)
            new_fig = current["supplemental_2_by_metric"].get(label)
        else:  # fx
            old_fig = _fx_record(
                prior["supplemental_1_fx"].get(label))
            new_fig = _fx_record(
                current["supplemental_1_fx"].get(label))
            old_fig = ({"value": old_fig["value"],
                        "unit": "rate",
                        "span_start": old_fig["span_start"],
                        "span_end": old_fig["span_end"],
                        "span_text": old_fig["span_text"]}
                       if old_fig is not None else None)
            new_fig = ({"value": new_fig["value"],
                        "unit": "rate",
                        "span_start": new_fig["span_start"],
                        "span_end": new_fig["span_end"],
                        "span_text": new_fig["span_text"]}
                       if new_fig is not None else None)
            return old_fig, new_fig
        return _figure_record(old_fig), _figure_record(new_fig)

    def _gate_reason(table):
        if table == "table_a":
            if not table_a_gate:
                return ("prior Table A cross-checks failed "
                        "(15.1 (a) structural analogue and/or "
                        "(b)); the prior Table A read does not "
                        "count")
            return None
        if table == "supplemental_1":
            if not supp_1_gate:
                failed = sorted(
                    key for key, passed in sum_1_bools.items()
                    if not passed)
                reasons = "; ".join(
                    f"{key}: "
                    f"{sum_1[key].get('reason')}"
                    for key in failed)
                return ("prior Supplemental 1 sum cross-checks "
                        f"(17.2 (c)/(d)) failed ({reasons}); the "
                        "region's revision is UNKNOWN")
            return None
        if table == "supplemental_2":
            if not supp_2_gate:
                failed = sorted(
                    key for key, passed in sum_2_bools.items()
                    if not passed)
                reasons = "; ".join(
                    f"{key}: "
                    f"{sum_2[key].get('reason')}"
                    for key in failed)
                return ("prior Supplemental 2 sum cross-checks "
                        f"(18.2 (a)/(b)) failed ({reasons}); the "
                        "region's revision is UNKNOWN")
            return None
        # fx: the gate is per row (the premise forecast must
        # exist in both exhibits); handled below.
        return None

    rows = []
    for table, label in ROW_SPECS:
        old, new = _old_new(table, label, None)
        comparison = compare_revision(old, new)
        gate_reason = _gate_reason(table)
        if table == "fx":
            if old is None:
                reader_reason = (
                    prior["supplemental_1_fx"].get(label, {})
                    .get("reason")
                    or "FX row missing in the prior exhibit")
                fx_reason = (
                    "prior exhibit FX row: "
                    f"{reader_reason}")
                gate_reason = (fx_reason if gate_reason is None
                               else gate_reason + "; " + fx_reason)
            if new is None:
                reader_reason = (
                    current["supplemental_1_fx"].get(label, {})
                    .get("reason")
                    or "FX row missing in the current exhibit")
                fx_reason = (
                    "current exhibit FX row: "
                    f"{reader_reason}")
                gate_reason = (fx_reason if gate_reason is None
                               else gate_reason + "; " + fx_reason)
        if gate_reason is not None:
            row = {"table": table, "metric": label,
                   "old": old, "new": new,
                   "status": "UNKNOWN", "direction": "UNKNOWN",
                   "magnitude_pct": None,
                   "magnitude_band": "UNKNOWN",
                   "old_normalised":
                       comparison.get("old_normalised"),
                   "new_normalised":
                       comparison.get("new_normalised"),
                   "reason": gate_reason}
        elif comparison["status"] == "UNKNOWN":
            row = {"table": table, "metric": label,
                   "old": old, "new": new,
                   "status": "UNKNOWN", "direction": "UNKNOWN",
                   "magnitude_pct": None,
                   "magnitude_band": "UNKNOWN",
                   "old_normalised":
                       comparison.get("old_normalised"),
                   "new_normalised":
                       comparison.get("new_normalised"),
                   "reason": comparison["reason"]}
        else:
            row = {"table": table, "metric": label,
                   "old": old, "new": new,
                   "status": "measured",
                   "direction": comparison["direction"],
                   "magnitude_pct": comparison["magnitude_pct"],
                   "magnitude_band":
                       comparison["magnitude_band"],
                   "old_normalised":
                       comparison["old_normalised"],
                   "new_normalised":
                       comparison["new_normalised"],
                   "reason": None}
        rows.append(row)
    n_measured = sum(1 for row in rows
                     if row["status"] == "measured")
    return {
        "protocol": "docs/round-19-protocol.md §19.2",
        "prior_fixture": "examples/earnings-guidance-toyota-"
                         "prior-2026-12-07.json",
        "current_fixture": "examples/earnings-guidance-toyota-"
                           "2026-12-01.json",
        "rows": rows,
        "n_rows": len(rows),
        "n_measured": n_measured,
        "n_unknown": len(rows) - n_measured,
        "outcome": ("complete" if n_measured == len(rows)
                    else "partial"),
        "table_a_gate_passes": table_a_gate,
        "supplemental_1_gate_passes": supp_1_gate,
        "supplemental_2_gate_passes": supp_2_gate,
        "prior_cross_checks": {
            "table_a": cross_a,
            "supplemental_1_sum": sum_1_bools,
            "supplemental_2_sum": sum_2_bools,
        },
        "prior_sum_checks": {
            "supplemental_1": sum_1,
            "supplemental_2": sum_2,
        },
        "prior_six_column_sum_diagnostic":
            _six_column_sum_diagnostic(prior),
        "prior_parse_status": {
            "table_a": prior["table_a"]["status"],
            "table_a_horizon": prior["table_a"]["horizon"],
            "supplemental_1":
                prior["supplemental_1"]["status"],
            "supplemental_1_horizon":
                prior["supplemental_1"]["horizon"],
            "supplemental_2":
                prior["supplemental_2"]["status"],
            "supplemental_2_horizon":
                prior["supplemental_2"]["horizon"],
        },
        "current_parse_status": {
            "table_a": current["table_a"]["status"],
            "table_a_horizon": current["table_a"]["horizon"],
            "supplemental_1":
                current["supplemental_1"]["status"],
            "supplemental_1_horizon":
                current["supplemental_1"]["horizon"],
            "supplemental_2":
                current["supplemental_2"]["status"],
            "supplemental_2_horizon":
                current["supplemental_2"]["horizon"],
        },
        "prior_fx": {
            label: {
                "status": detail.get("status"),
                "forecast": detail.get("forecast"),
                "reason": detail.get("reason"),
            }
            for label, detail
            in prior["supplemental_1_fx"].items()},
        "current_fx": {
            label: {
                "status": detail.get("status"),
                "forecast": detail.get("forecast"),
                "reason": detail.get("reason"),
            }
            for label, detail
            in current["supplemental_1_fx"].items()},
    }


def run_revision(prior_path=PRIOR_FIXTURE,
                 current_path=CURRENT_FIXTURE,
                 period_columns=SUM_PERIOD_COLUMNS_19_2,
                 premise_re=PREMISE_RE_19_2):
    """Build the revision table from the two frozen fixtures.
    Returns the ``build_revision`` result plus the filing
    provenance of both exhibits. The gate rules default to
    the 19.2-fixed ones; pass ``period_columns=None`` and
    ``premise_re=None`` for the generalised §20.2 rules."""
    prior_data = json.loads(Path(prior_path).read_text(
        encoding="utf-8"))
    current_data = json.loads(Path(current_path).read_text(
        encoding="utf-8"))
    prior_record = prior_data["filers"][0]
    current_record = current_data["filers"][0]
    result = build_revision(prior_record["exhibit_text"],
                            current_record["exhibit_text"],
                            period_columns, premise_re)
    result["prior_filing"] = prior_record["filing"]
    result["current_filing"] = current_record["filing"]
    result["prior_discovery"] = prior_data.get("discovery")
    return result


def main(argv=None):
    result = run_revision()
    print(f"prior: {result['prior_filing']['form']} "
          f"{result['prior_filing']['filed']} exhibit "
          f"{result['prior_filing']['exhibit']} "
          f"({result['prior_filing']['accession_number']})")
    print(f"current: {result['current_filing']['form']} "
          f"{result['current_filing']['filed']} exhibit "
          f"{result['current_filing']['exhibit']} "
          f"({result['current_filing']['accession_number']})")
    print(f"rows: {result['n_measured']}/{result['n_rows']} "
          f"measured; outcome {result['outcome'].upper()}")
    for row in result["rows"]:
        old = row["old"]
        new = row["new"]
        old_s = (f"{old['value']} {old['unit']}"
                 if old is not None else "UNKNOWN")
        new_s = (f"{new['value']} {new['unit']}"
                 if new is not None else "UNKNOWN")
        print(f"  [{row['table']}] {row['metric']}: "
              f"{old_s} -> {new_s} {row['direction']} "
              f"({row['magnitude_pct']}% "
              f"{row['magnitude_band']})"
              + (f" — {row['reason']}"
                 if row["reason"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
