"""Annual-filing outlook survey, new exhibit: Netflix (NFLX) MD&A —
Round 26, PR 26.2 (protocol §26.2).

Guidance is still Toyota-only across 14 surveyed filers: every
forecast table read so far lives in the one Toyota exhibit, and
the 20.1/21.1 surveys (re-run in the eval) prove the annual
exhibits carry none. The figure channel's honest headroom on
the 40-chunk baseline is exhausted (25.1), so the next gain is
a NEW exhibit, not a new chunk count and not a wider rule. The
filer is named in the protocol BEFORE any inspection of its
MD&A content: Netflix, Inc. (NFLX) — a large-cap filer with a
single-segment narrative MD&A, not yet surveyed. This script
SURVEYS the MD&A section frozen by
``scripts/fetch_annual_mda_26_2.py``
(``examples/annual-mda-nflx-2026-12-11.json`` — the most recent
10-K per the submissions index as of the build date, frozen by
the flattened classifier first try: Item 7 heading at flat
138680-138765, Item 7A heading at 176191-176249, 37,511 chars),
with the Toyota exhibit
(``examples/earnings-guidance-toyota-2026-12-01.json``) as the
control that proves the detector works. The survey is the
deliverable; parsing a second table is the outcome only if one
exists. A negative survey is a published result, not a failure
— the 14.3 (guidance NO EDGE), 16.2 (negation NO CHANGE), 18.3,
19.1, 20.1 and 21.1 (survey NEGATIVE) precedent stands. If
NFLX passes, guidance stops being Toyota-only (15 surveyed
filers); if it does not, the negative stands across 15.

Detector (fixed in the protocol, reused, not rewritten):
``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py`` — an MD&A section
contains a tabular forecast when a region in its text contains
BOTH (a) a column header token "Forecast" and (b) at least TWO
distinct row labels, each with a numeric value in that forecast
column. A prose outlook ("we expect ...") has no "Forecast"
column header and does NOT pass. A historical financial-
statement table has period columns and no "Forecast" header
and does NOT pass.

Control (fixed): the detector MUST pass on the Toyota exhibit
— Table A carries a "Forecast" column with five rows. If the
control fails, the detector is broken and the survey stops:
``main()`` exits non-zero and no verdict is produced.

Selection (fixed): the one filer is surveyed. If its MD&A
passes the detector, it is the second filer. If it does not,
the survey outcome is NEGATIVE and is published with evidence
(what was searched, what was found — the same evidence columns
as 18.3/19.1/20.1, PLUS the "outlook-header tables" column
carried over from 20.1). The outlook-header evidence is
imported from 20.1 (``outlook_header_tables``), not rewritten.

UNKNOWN: a filer whose MD&A could not be frozen is UNKNOWN
with the exact reason from its fixture (a missing fixture means
the live fetch failed at build time — the 17.3 precedent — and
the survey records it UNKNOWN). If the filer is UNKNOWN, the
PR is a documented acceptance, not a failed PR (protocol
§26.2: either NFLX converts or the acceptance is documented
with the complete reason — no filer substitution after the
fact, which would be outcome-tuning).

Second-stage pre-registration (fixed): IF the filer passes,
the shape rules for that table are committed FIRST as a
separate commit, and ONLY THEN is the table parsed. That stage
is not in this script — it is a separate commit on the branch.
No parse commit exists when the outcome is NEGATIVE, per the
fixed selection rule.

Pure, frozen text only — NO network; the EDGAR contact email
goes nowhere in this script (it appears in no file, and the
survey result carries no email address — pinned by
``test_no_email_address_in_survey_result_26_2``).

Usage:
  python3 scripts/survey_forecast_tables_26_2.py [--root REPO_ROOT]
                                                 [--output PATH]
Exit 0 when the survey is complete (control passes and the
filer surveyed); exit 2 when the control fails (detector
broken — fix the detector, do not proceed to a verdict) or
when the filer is UNKNOWN (documented acceptance). A NEGATIVE
outcome is a complete survey and still exits 0.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import survey_forecast_tables_18_3 as survey_18_3
from scripts import survey_forecast_tables_20_1 as survey_20_1

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_GUIDANCE_FIXTURE = (ROOT / "examples"
                           / "earnings-guidance-toyota-2026-12-01.json")

# Fixed survey order (protocol §26.2): the one new exhibit.
SURVEY_ORDER = ("NFLX",)
AS_OF = "2026-12-11"

# Frozen-fixture date (protocol §26.2): the NFLX fixture is
# dated 2026-12-11.
FIXTURE_AS_OF = {ticker: AS_OF for ticker in SURVEY_ORDER}


def fixture_path(root, ticker, fixture_as_of=None):
    """Frozen MD&A fixture for one filer.

    ``fixture_as_of`` maps tickers to fixture dates; the
    default is the 26.2 map (NFLX 2026-12-11)."""
    as_of = (fixture_as_of or FIXTURE_AS_OF).get(ticker, AS_OF)
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-{as_of}.json")


def run_survey(root=ROOT, toyota_path=TOYOTA_GUIDANCE_FIXTURE,
               fixture_as_of=None, protocol=None):
    """Run the control, then survey the frozen NFLX MD&A fixture.

    Returns the full survey result. The control is checked
    first: if it fails, ``control_passes`` is False and the
    survey verdict is "control_failed" — the detector is broken
    and the survey stops (``main()`` exits non-zero).

    ``fixture_as_of`` maps tickers to fixture dates (default:
    the 26.2 map, NFLX 2026-12-11). ``protocol`` names the
    protocol section (default: the 26.2 section).
    """
    root = Path(root)
    fixture_as_of = fixture_as_of or FIXTURE_AS_OF
    protocol = protocol or "docs/round-26-protocol.md §26.2"
    toyota = json.loads(Path(toyota_path).read_text(encoding="utf-8"))
    toyota_record = toyota["filers"][0]
    control = survey_18_3.survey_exhibit(
        "TM", toyota_record["exhibit_text"],
        toyota_record.get("guidance"))
    control_passes = control["passes"]
    per_filer = {}
    unknown = {}
    second_filer = None
    if control_passes:
        for ticker in SURVEY_ORDER:
            path = fixture_path(root, ticker, fixture_as_of)
            if not path.exists():
                unknown[ticker] = (
                    "live fetch failed at build time: no frozen "
                    "fixture (17.3 precedent) — no substitute "
                    "filing, no cached copy")
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            record = payload["filers"][0]
            mda = record["mda"]
            if mda["status"] != "frozen" or not record.get("mda_text"):
                unknown[ticker] = mda.get(
                    "reason", "MD&A section not frozen")
                continue
            result = survey_18_3.survey_exhibit(
                ticker, record["mda_text"], record.get("guidance"))
            result["outlook_header"] = survey_20_1.outlook_header_tables(
                record["mda_text"])
            result["mda_chars"] = mda["mda_chars"]
            result["filing"] = record["filing"]
            per_filer[ticker] = result
            if second_filer is None and result["passes"]:
                second_filer = ticker
    surveyed = sorted(per_filer)
    if not control_passes:
        outcome = "control_failed"
        reason = ("Toyota control FAILED — the detector is broken; "
                  "survey stopped, no verdict")
    elif not surveyed:
        outcome = "all_unknown"
        reason = ("NFLX UNKNOWN — no MD&A section could be frozen "
                  "for the filer; the PR is a documented "
                  "acceptance, not a failed PR (protocol §26.2: "
                  "no filer substitution after the fact)")
    elif second_filer is not None:
        outcome = "second_filer"
        reason = (f"{second_filer} is the first filer in the "
                  "survey order whose MD&A passes the detector")
    else:
        parts = []
        for ticker in surveyed:
            r = per_filer[ticker]
            parts.append(
                f"{ticker} no tabular forecast "
                f"({r['n_forecast_tokens']} 'Forecast' tokens, "
                f"{r['n_forecast_any_case']} 'forecast' any case, "
                f"{r['n_outlook_tokens']} 'outlook', "
                f"{r['outlook_header']['n_tables']} outlook-header "
                f"table(s))")
        for ticker in sorted(unknown):
            parts.append(f"{ticker} UNKNOWN ({unknown[ticker]})")
        outcome = "negative"
        reason = ("no surveyed MD&A carries a tabular forecast: "
                  + "; ".join(parts))
    return {
        "protocol": protocol,
        "fixtures": {t: fixture_path(root, t, fixture_as_of).name
                     for t in SURVEY_ORDER},
        "toyota_fixture": Path(toyota_path).name,
        "survey_order": list(SURVEY_ORDER),
        "control": control,
        "control_passes": control_passes,
        "per_filer": per_filer,
        "unknown": unknown,
        "surveyed": surveyed,
        "second_filer": second_filer,
        "outcome": outcome,
        "reason": reason,
    }


def main(argv=None):
    """Run the survey and print the per-filer evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT),
                        help="repo root (default: %(default)s)")
    parser.add_argument("--output", default=None,
                        help="also write the survey JSON here")
    args = parser.parse_args(argv)
    root = Path(args.root)
    result = run_survey(
        root, root / "examples"
        / "earnings-guidance-toyota-2026-12-01.json")
    control = result["control"]
    print("Round 26.2 new-exhibit outlook survey: NFLX MD&A of "
          "the most recent 10-K (protocol §26.2)")
    print(f"  control (Toyota): "
          f"{'PASS' if control['passes'] else 'FAIL'} — "
          f"{control['finding']}")
    if control["passes"]:
        print(f"    passing region labels: "
              f"{control['detection']['labels_found']}")
    for ticker in SURVEY_ORDER:
        surveyed = result["per_filer"].get(ticker)
        if surveyed is None:
            print(f"  {ticker}: UNKNOWN — "
                  f"{result['unknown'].get(ticker, 'not surveyed (control failed)')}")
            continue
        print(f"  {ticker}: {'PASS' if surveyed['passes'] else 'FAIL'} "
              f"— {surveyed['finding']}")
        print(f"    MD&A chars: {surveyed['mda_chars']}; "
              f"'Forecast' tokens: "
              f"{surveyed['n_forecast_tokens']}; "
              f"'forecast' any case: "
              f"{surveyed['n_forecast_any_case']}; "
              f"'outlook': {surveyed['n_outlook_tokens']}; "
              f"Consolidated Statements: "
              f"{surveyed['n_consolidated_statements']}; "
              f"prose figures: "
              f"{surveyed['n_prose_guidance_figures']}; "
              f"outlook-header tables: "
              f"{surveyed['outlook_header']['n_tables']} "
              f"(of "
              f"{surveyed['outlook_header']['n_outlook_header_tokens']} "
              f"'Outlook' tokens)")
        for table in surveyed["outlook_header"]["tables"]:
            print(f"    outlook-header table @{table['token_span_start']}: "
                  f"labels {table['labels']}")
        for context in surveyed["forecast_contexts"]:
            print(f"    ...{context}...")
    print(f"  outcome: {result['outcome'].upper()} — "
          f"{result['reason']}")
    if args.output:
        Path(args.output).write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        print(f"  wrote {args.output}")
    ok = result["control_passes"] and bool(result["surveyed"])
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
