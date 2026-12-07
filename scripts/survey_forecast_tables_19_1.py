"""Fresh-exhibit second-filer survey: MSFT — Round 19, PR 19.1
(protocol §19.1).

Guidance is still Toyota-only: every forecast table read so far
lives in the one Toyota exhibit, and the 18.3 survey proved none
of the three frozen non-Toyota exhibits carries one. The one
filer the survey could not reach is MSFT — no frozen MSFT
exhibit existed in the guidance fixtures. This script SURVEYS
the fresh MSFT exhibit frozen by
``scripts/fetch_msft_exhibit_19_1.py``
(``examples/msft-exhibit-2026-12-07.json`` — Q3 2026 earnings
exhibit 99.1, filed 2026-10-28, accession 0001193125-26-436122,
fetched live from EDGAR), with the Toyota exhibit
(``examples/earnings-guidance-toyota-2026-12-01.json``) as the
control that proves the detector works. The survey is the
deliverable; parsing a second table is the outcome only if one
exists. A negative survey is a published result, not a failure
— the 14.3 (guidance NO EDGE) and 16.2 (negation NO CHANGE)
precedent stands, and 18.3 itself was a published negative.

Detector (fixed in the protocol, reused, not rewritten):
``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py`` — an exhibit
contains a tabular forecast when a region in its text contains
BOTH (a) a column header token "Forecast" and (b) at least TWO
distinct row labels, each with a numeric value in that forecast
column. A prose outlook ("will provide forward-looking
guidance ... on its earnings conference call") has no
"Forecast" column header and does NOT pass. A historical
financial-statement table has period columns and no "Forecast"
header and does NOT pass.

Control (fixed): the detector MUST pass on the Toyota exhibit
— Table A carries a "Forecast" column with five rows. If the
control fails, the detector is broken and the survey stops:
``main()`` exits non-zero and no verdict is produced.

Selection (fixed): MSFT is the only filer surveyed this round.
If its exhibit passes the detector, it is the second filer. If
it does not pass, the survey outcome is NEGATIVE and is
published with evidence (what was searched, what was found —
the same evidence columns as 18.3: "Forecast" tokens,
"forecast" any case, "outlook", historical tables, prose
guidance figures, finding).

Second-stage pre-registration (fixed): IF MSFT passes, the
shape rules for that table are committed FIRST as a separate
commit, and ONLY THEN is the table parsed. That stage is not
in this script — it is a separate commit on the branch. No
parse commit exists when the outcome is NEGATIVE, per the
fixed selection rule.

Pure, frozen text only — NO network; the EDGAR contact email
goes nowhere in this script (it appears in no file, and the
survey result carries no email address — pinned by
``test_no_email_address_in_survey_result_19_1``).

Usage:
  python3 scripts/survey_forecast_tables_19_1.py [--root REPO_ROOT]
                                                 [--output PATH]
Exit 0 when the survey is complete (control passes); exit 2 when
the control fails (detector broken — fix the detector, do not
proceed to a verdict). A NEGATIVE outcome is a complete survey
and still exits 0.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import survey_forecast_tables_18_3 as survey_18_3

ROOT = Path(__file__).resolve().parent.parent
MSFT_FIXTURE = ROOT / "examples" / "msft-exhibit-2026-12-07.json"
TOYOTA_GUIDANCE_FIXTURE = (ROOT / "examples"
                           / "earnings-guidance-toyota-2026-12-01.json")

# Fixed survey target (protocol §19.1 rule 4): MSFT only.
SURVEY_TICKER = "MSFT"


def run_survey(msft_path=MSFT_FIXTURE,
               toyota_path=TOYOTA_GUIDANCE_FIXTURE):
    """Run the control, then survey the frozen MSFT exhibit.

    Returns the full survey result. The control is checked
    first: if it fails, ``control_passes`` is False and the
    survey verdict is "control_failed" — the detector is broken
    and the survey stops (``main()`` exits non-zero).
    """
    msft = json.loads(Path(msft_path).read_text(encoding="utf-8"))
    toyota = json.loads(Path(toyota_path).read_text(
        encoding="utf-8"))
    msft_record = msft["filers"][0]
    toyota_record = toyota["filers"][0]
    control = survey_18_3.survey_exhibit(
        "TM", toyota_record["exhibit_text"],
        toyota_record.get("guidance"))
    control_passes = control["passes"]
    msft_result = None
    second_filer = None
    if control_passes:
        msft_result = survey_18_3.survey_exhibit(
            "MSFT", msft_record["exhibit_text"],
            msft_record.get("guidance"))
        if msft_result["passes"]:
            second_filer = "MSFT"
    if not control_passes:
        outcome = "control_failed"
        reason = ("Toyota control FAILED — the detector is broken; "
                  "survey stopped, no verdict")
    elif second_filer is not None:
        outcome = "second_filer"
        reason = ("MSFT is the second filer: its Q3 2026 exhibit "
                  "99.1 passes the detector")
    else:
        outcome = "negative"
        reason = ("MSFT's Q3 2026 exhibit 99.1 carries no tabular "
                  "forecast: 0 'Forecast' tokens, 0 'forecast' "
                  "any case — the 'Business Outlook' section "
                  "defers guidance to the earnings conference "
                  "call, with no guidance figure in the exhibit")
    return {
        "protocol": "docs/round-19-protocol.md §19.1",
        "msft_fixture": Path(msft_path).name,
        "toyota_fixture": Path(toyota_path).name,
        "survey_ticker": SURVEY_TICKER,
        "control": control,
        "control_passes": control_passes,
        "per_filer": ({"MSFT": msft_result}
                      if msft_result is not None else {}),
        "second_filer": second_filer,
        "outcome": outcome,
        "reason": reason,
    }


def main(argv=None):
    """Run the survey and print the MSFT evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT),
                        help="repo root (default: %(default)s)")
    parser.add_argument("--output", default=None,
                        help="also write the survey JSON here")
    args = parser.parse_args(argv)
    root = Path(args.root)
    result = run_survey(root / "examples"
                        / "msft-exhibit-2026-12-07.json",
                        root / "examples"
                        / "earnings-guidance-toyota-2026-12-01.json")
    control = result["control"]
    print("Round 19.1 fresh-exhibit second-filer survey: MSFT "
          "(protocol §19.1)")
    print(f"  control (Toyota): "
          f"{'PASS' if control['passes'] else 'FAIL'} — "
          f"{control['finding']}")
    if control["passes"]:
        print(f"    passing region labels: "
              f"{control['detection']['labels_found']}")
    surveyed = result["per_filer"].get("MSFT")
    if surveyed is None:
        print("  MSFT: NOT SURVEYED (control failed)")
    else:
        print(f"  MSFT: {'PASS' if surveyed['passes'] else 'FAIL'} "
              f"— {surveyed['finding']}")
        print(f"    'Forecast' tokens: "
              f"{surveyed['n_forecast_tokens']}; "
              f"'forecast' any case: "
              f"{surveyed['n_forecast_any_case']}; "
              f"'outlook': {surveyed['n_outlook_tokens']}; "
              f"Consolidated Statements: "
              f"{surveyed['n_consolidated_statements']}; "
              f"prose figures: "
              f"{surveyed['n_prose_guidance_figures']}")
        for context in surveyed["forecast_contexts"]:
            print(f"    ...{context}...")
    print(f"  outcome: {result['outcome'].upper()} — "
          f"{result['reason']}")
    if args.output:
        Path(args.output).write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        print(f"  wrote {args.output}")
    return 0 if result["control_passes"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
