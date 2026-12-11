"""Annual-filing outlook survey, new exhibit: Honda Motor (HMC)
MD&A — Round 27, PR 27.2 (protocol §27.2).

Guidance remains Toyota-only. With the Round 27 audit
correction, the scope before this exhibit is 14 filers
including Toyota: 9 annual MD&As surveyed (AAPL, MSFT, SAP,
AMZN, GOOGL, META, NVDA, PG, NFLX), 4 annual exhibits
UNKNOWN (ASML, JNJ, JPM, XOM), and the Toyota control — not
the 15 earlier Round 26 material stated; earlier records are
not rewritten. The filer is named in the protocol BEFORE any
inspection of its MD&A content: Honda Motor Co., Ltd. (HMC)
— a Japanese annual filer in the same disclosure tradition
as Toyota, not yet surveyed. This script SURVEYS the MD&A
section frozen by ``scripts/fetch_annual_mda_27_2.py``
(``examples/annual-mda-hmc-2026-12-11.json`` — the most
recent annual filing per the submissions index as of the
build date, Form 20-F filed 2026-06-18), with the Toyota
exhibit (``examples/earnings-guidance-toyota-2026-12-01.json``)
as the control that proves the detector works.

Freeze outcome, recorded before the survey: HMC is UNKNOWN.
The flattened classifier locates the Item 5 start heading
(flat 326237-326281, 1 heading of 7 occurrences) but the
Item 6 end marker occurs only as a table-of-contents entry
(flat 139445) and as the section heading at flat
431577-431619 followed by an index subsection label
('A.'), which the established classifier reads as a mention,
not a heading. The HTML-structure reader locates the same
start heading (block ``toc116494_15``) and likewise finds no
Item 6 section-heading occurrence: the end block
(``toc116494_21``) ends its block, but what follows across
the block boundary is the 'A.' subsection label, not body
prose. No end boundary exists for a frozen span in either
representation, so no span is frozen and no Item 8
substitution is made. This is the ASML shape (its Item 6
heading is likewise followed by 'A.'). The survey therefore
records HMC UNKNOWN with the complete mechanical reason and
the body read stays at 45 chunks; no substitute filer is
chosen. With HMC attempted, the scope is 15 filers in scope
including Toyota and HMC: 9 surveyed, 5 UNKNOWN (ASML, JNJ,
JPM, XOM, HMC), and the Toyota control.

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
§27.2: either HMC converts and is surveyed, or HMC is UNKNOWN
with the complete mechanical reason documented and no
substitution — either outcome is published as measured).

Second-stage pre-registration (fixed): IF the filer passes,
the shape rules for that table are committed FIRST as a
separate commit, and ONLY THEN is the table parsed. That stage
is not in this script — it is a separate commit on the branch.
No parse commit exists when the outcome is NEGATIVE or the
filer is UNKNOWN, per the fixed selection rule.

Pure, frozen text only — NO network; the EDGAR contact email
goes nowhere in this script (it appears in no file, and the
survey result carries no email address — pinned by
``test_no_email_address_in_results`` in the 27.2 tests).

Usage:
  python3 scripts/survey_forecast_tables_27_2.py [--root REPO_ROOT]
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

# Fixed survey order (protocol §27.2): the one new exhibit.
SURVEY_ORDER = ("HMC",)
AS_OF = "2026-12-11"

# Frozen-fixture date (protocol §27.2): the HMC fixture is
# dated 2026-12-11.
FIXTURE_AS_OF = {ticker: AS_OF for ticker in SURVEY_ORDER}


def fixture_path(root, ticker, fixture_as_of=None):
    """Frozen MD&A fixture for one filer.

    ``fixture_as_of`` maps tickers to fixture dates; the
    default is the 27.2 map (HMC 2026-12-11)."""
    as_of = (fixture_as_of or FIXTURE_AS_OF).get(ticker, AS_OF)
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-{as_of}.json")


def run_survey(root=ROOT, toyota_path=TOYOTA_GUIDANCE_FIXTURE,
               fixture_as_of=None, protocol=None):
    """Run the control, then survey the frozen HMC MD&A fixture.

    Returns the full survey result. The control is checked
    first: if it fails, ``control_passes`` is False and the
    survey verdict is "control_failed" — the detector is broken
    and the survey stops (``main()`` exits non-zero).

    ``fixture_as_of`` maps tickers to fixture dates (default:
    the 27.2 map, HMC 2026-12-11). ``protocol`` names the
    protocol section (default: the 27.2 section).
    """
    root = Path(root)
    fixture_as_of = fixture_as_of or FIXTURE_AS_OF
    protocol = protocol or "docs/round-27-protocol.md §27.2"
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
        reason = ("HMC UNKNOWN — no MD&A section could be frozen "
                  "for the filer; the PR is a documented "
                  "acceptance, not a failed PR (protocol §27.2: "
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
    print("Round 27.2 new-exhibit outlook survey: HMC MD&A of "
          "the most recent annual filing (protocol §27.2)")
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
