"""Forecast revision, recomputed: Toyota FY2027, prior quarter
vs current (protocol §20.2, pre-registered in
``docs/round-20-protocol.md`` before any implementation).

Round 19.2 published the revision table with 5 of 15 rows
measured: Supplemental 1 (5) and Supplemental 2 flow
parents (3) were UNKNOWN because the pre-registered sum
cross-checks were written for the half-year exhibit's
9-column tables and failed on shape against the prior Q1
exhibit ("parent row carries fewer than 9 period-column
values"), and the FX premise rows (2) were UNKNOWN because
the fixed reader pattern needed the number immediately
after "as premise:" while the prior exhibit writes "as
premise: 160" with a space. This module generalises those
two gates — nothing else changes — and recomputes the
revision table with the SAME comparison rule (19.2 rule 3:
raised/lowered/unchanged, 17.1 magnitude bands, previous 0
-> magnitude "undefined", UNKNOWN with reason, never
filled) and the SAME readers, run on the SAME frozen
exhibits:

1. Sum checks, generalised: the Supplemental 1 sum
   cross-checks (17.2 (c)/(d)) and Supplemental 2 sum
   cross-checks (18.2 (a)/(b)) run over WHATEVER number of
   period columns the parent row carries (N >= 2),
   comparing sub-row sums to parent totals on all N columns
   within the SAME +/-1.0bn yen tolerance. Only the fixed
   column count is removed. A parent row carrying fewer
   than 2 period-column values is still UNKNOWN.
2. FX premise pattern, spacing-tolerant: the reader
   tolerates optional whitespace between the colon and the
   number — "as premise:160" and "as premise: 160" both
   match. Nothing else widens: no new label variants, no
   unit changes, no other whitespace positions.

The generalisation is proven on synthetic tables BEFORE
the frozen run (see ``tests/test_revision_toyota_20_2.py``),
and the current 9-column exhibit still passes with
IDENTICAL values under the generalised rule — a regression
check, run before the prior exhibit and recorded in the
result as ``current_exhibit_regression``.

The 19.2 table is NOT overwritten: the before/after
comparison (``flipped_from_19_2``) is derived by running
the PINNED 19.2 build (``scripts/revision_toyota_19_2.py``
with its 19.2-fixed 9-column checks and fixed premise
pattern) on the same frozen exhibits — re-derived, never
copied from the eval-results JSON — and diffing it row by
row against the recomputed table. The revision read stays
a measurement, not a direction signal: no sentiment score,
no edge claim, no trade call is made from it.

Pure, frozen text only — NO network; the EDGAR contact
email goes nowhere in this module.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import revision_toyota_19_2 as revision_19_2
from toolkit import table_guidance as table_guidance_mod

ROOT = Path(__file__).resolve().parent.parent
PRIOR_FIXTURE = revision_19_2.PRIOR_FIXTURE
CURRENT_FIXTURE = revision_19_2.CURRENT_FIXTURE

# The generalisation, recorded as the diff it is (protocol
# §20.2 rules 1-2): the sum checks derive N per parent row
# (``period_columns=None``) instead of the fixed 9, and the
# FX premise pattern is the toolkit's spacing-tolerant
# ``_TABLE_B_PREMISE_RE`` (``premise_re=None`` selects the
# toolkit default). The patterns below are read off the
# compiled regexes at runtime — never typed — so the
# recorded diff is the actual diff.
FX_PREMISE_PATTERN_19_2 = revision_19_2.PREMISE_RE_19_2.pattern
FX_PREMISE_PATTERN_20_2 = \
    table_guidance_mod._TABLE_B_PREMISE_RE.pattern


def _flip_key(row):
    """The comparison identity of one revision row: status,
    direction, magnitude and the old/new values as read."""
    def _figure(figure):
        if figure is None:
            return None
        return (figure["value"], figure["unit"])
    return (row["status"], row["direction"],
            row["magnitude_pct"], row["magnitude_band"],
            _figure(row["old"]), _figure(row["new"]))


def _flip_side(row):
    """The before/after side of one flipped row: status,
    direction, magnitude and the old/new values as read."""
    def _figure(figure):
        if figure is None:
            return None
        return {"value": figure["value"], "unit": figure["unit"]}
    return {"status": row["status"],
            "direction": row["direction"],
            "magnitude_pct": row["magnitude_pct"],
            "magnitude_band": row["magnitude_band"],
            "old": _figure(row["old"]),
            "new": _figure(row["new"])}


def _current_exhibit_regression(current_text):
    """The current 9-column exhibit must still pass with
    IDENTICAL values under the generalised rule: run both
    the fixed-9 checks and the generalised checks on the
    current exhibit's parses and compare every column diff
    and every pass/fail. The generalised checks must also
    pass (N = 9 on this exhibit)."""
    supp_1 = table_guidance_mod.parse_table(
        current_text, "table_b_subrows")
    supp_2 = table_guidance_mod.parse_table(
        current_text, "table_b_supplemental_2")
    fixed_1 = table_guidance_mod.check_table_b_subrow_sums(
        supp_1, period_columns=9)
    general_1 = table_guidance_mod.check_table_b_subrow_sums(
        supp_1)
    fixed_2 = \
        table_guidance_mod.check_supplemental_2_subrow_sums(
            supp_2, period_columns=9)
    general_2 = \
        table_guidance_mod.check_supplemental_2_subrow_sums(
            supp_2)
    identical_1 = all(
        fixed_1[key]["diffs"] == general_1[key]["diffs"]
        and fixed_1[key]["passed"] == general_1[key]["passed"]
        and fixed_1[key]["max_abs_diff"]
        == general_1[key]["max_abs_diff"]
        for key in fixed_1)
    identical_2 = all(
        fixed_2[key]["diffs"] == general_2[key]["diffs"]
        and fixed_2[key]["passed"] == general_2[key]["passed"]
        and fixed_2[key]["max_abs_diff"]
        == general_2[key]["max_abs_diff"]
        for key in fixed_2)
    general_passes = (
        all(check["passed"] for check in general_1.values())
        and all(check["passed"] for check in general_2.values()))
    return {
        "passed": bool(identical_1 and identical_2
                       and general_passes),
        "identical_diffs": bool(identical_1 and identical_2),
        "generalised_checks_pass": bool(general_passes),
        "n_period_columns_generalised": {
            "supplemental_1": {
                key: check["n_period_columns"]
                for key, check in general_1.items()},
            "supplemental_2": {
                key: check["n_period_columns"]
                for key, check in general_2.items()},
        },
        "fixed_9_max_abs_diff": {
            "supplemental_1": {
                key: check["max_abs_diff"]
                for key, check in fixed_1.items()},
            "supplemental_2": {
                key: check["max_abs_diff"]
                for key, check in fixed_2.items()},
        },
        "generalised_max_abs_diff": {
            "supplemental_1": {
                key: check["max_abs_diff"]
                for key, check in general_1.items()},
            "supplemental_2": {
                key: check["max_abs_diff"]
                for key, check in general_2.items()},
        },
    }


def run_revision(prior_path=PRIOR_FIXTURE,
                 current_path=CURRENT_FIXTURE):
    """Build the recomputed revision table from the two
    frozen fixtures. Returns the generalised
    ``build_revision`` result (protocol §20.2) plus the 19.2
    before-table (re-derived with the pinned 19.2 rules on
    the same fixtures), the before/after flip list, the
    current-exhibit regression, and the recorded
    generalisation. The regression is computed on the
    current exhibit before the prior exhibit is run,
    per the protocol."""
    current_data = json.loads(Path(current_path).read_text(
        encoding="utf-8"))
    current_text = current_data["filers"][0]["exhibit_text"]
    regression = _current_exhibit_regression(current_text)
    before = revision_19_2.run_revision(prior_path,
                                        current_path)
    result = revision_19_2.run_revision(
        prior_path, current_path, period_columns=None,
        premise_re=None)
    result["protocol"] = "docs/round-20-protocol.md §20.2"
    before_rows = {row["metric"]: row
                   for row in before["rows"]}
    flipped = []
    for row in result["rows"]:
        before_row = before_rows[row["metric"]]
        if _flip_key(before_row) != _flip_key(row):
            flipped.append({
                "table": row["table"],
                "metric": row["metric"],
                "before": _flip_side(before_row),
                "after": _flip_side(row)})
    result["before_19_2"] = {
        "n_measured": before["n_measured"],
        "n_unknown": before["n_unknown"],
        "outcome": before["outcome"],
        "rows": before["rows"],
    }
    result["flipped_from_19_2"] = flipped
    result["n_flipped"] = len(flipped)
    result["current_exhibit_regression"] = regression
    result["generalisation"] = {
        "sum_checks": (
            "N derived per parent row (N = len(parent values) "
            "- 1, the last token being the forecast column), "
            "N >= 2, tolerance +/-1.0 billion yen unchanged; "
            "a parent row carrying fewer than 2 period-column "
            "values is still UNKNOWN"),
        "fx_premise_pattern_before": FX_PREMISE_PATTERN_19_2,
        "fx_premise_pattern_after": FX_PREMISE_PATTERN_20_2,
        "fx_pattern_diff": (
            "single \\s* added after the colon; nothing else "
            "widens"),
    }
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
    print(f"flipped from 19.2: {result['n_flipped']} rows")
    for flip in result["flipped_from_19_2"]:
        print(f"  [{flip['table']}] {flip['metric']}: "
              f"{flip['before']['status']} "
              f"({flip['before']['direction']}) -> "
              f"{flip['after']['status']} "
              f"({flip['after']['direction']})")
    regression = result["current_exhibit_regression"]
    print(f"current-exhibit regression: "
          f"{'PASS' if regression['passed'] else 'FAIL'} "
          f"(identical diffs: "
          f"{regression['identical_diffs']}, generalised "
          f"checks pass: "
          f"{regression['generalised_checks_pass']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
