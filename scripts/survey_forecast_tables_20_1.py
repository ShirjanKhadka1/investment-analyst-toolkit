"""Annual-filing outlook survey: MD&A of the most recent 10-K /
20-F — Round 20, PR 20.1 (protocol §20.1).

Guidance is still Toyota-only: every forecast table read so far
lives in the one Toyota exhibit, and two surveys now prove the
quarterly exhibits carry none — 18.3 over the three frozen
non-Toyota exhibits, 19.1 over Microsoft's fresh Q3 2026 exhibit.
MSFT's guidance lives on the earnings call, not in the filing.
The quarterly-exhibit well is dry. This script SURVEYS the
MD&A sections frozen by ``scripts/fetch_annual_mda_20_1.py``
(``examples/annual-mda-{aapl,msft,asml,sap}-2026-12-08.json`` —
the most recent 10-K / 20-F per filer as of the build date),
with the Toyota exhibit
(``examples/earnings-guidance-toyota-2026-12-01.json``) as the
control that proves the detector works. The survey is the
deliverable; parsing a second table is the outcome only if one
exists. A negative survey is a published result, not a failure
— the 14.3 (guidance NO EDGE), 16.2 (negation NO CHANGE), 18.3
and 19.1 (survey NEGATIVE) precedent stands.

Detector (fixed in the protocol, reused, not rewritten):
``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py`` — an MD&A section
contains a tabular forecast when a region in its text contains
BOTH (a) a column header token "Forecast" and (b) at least TWO
distinct row labels, each with a numeric value in that forecast
column. A prose outlook ("we expect cloud revenue ...") has no
"Forecast" column header and does NOT pass. A historical
financial-statement table has period columns and no "Forecast"
header and does NOT pass.

Control (fixed): the detector MUST pass on the Toyota exhibit
— Table A carries a "Forecast" column with five rows. If the
control fails, the detector is broken and the survey stops:
``main()`` exits non-zero and no verdict is produced.

Selection (fixed): the four filers are surveyed in the fixed
order AAPL, MSFT, ASML, SAP. If a filer's MD&A passes the
detector, it is the second filer. If none passes, the survey
outcome is NEGATIVE and is published with evidence (what was
searched, what was found — the same evidence columns as
18.3/19.1, PLUS an "outlook-header tables" column: any table
with an "Outlook" column header that the detector does not
count, recorded as evidence, not as a pass). The outlook-header
evidence reuses the detector's own region machinery (its
boundary regex, its 10,000-character region cap, its fixed
row-label lexicon with numeric values) with the token swapped
from "Forecast" to "Outlook" — a region counts as an
outlook-header table when it carries at least two distinct row
labels with numeric values.

UNKNOWN filers: a filer whose MD&A could not be frozen is
UNKNOWN with the exact reason from its fixture (a missing
fixture means the live fetch failed at build time — the 17.3
precedent — and the survey continues over the rest). At build
time that is MSFT (the fixed end marker never matches the
Item 7A section heading in the flattened text) and ASML (the
fixed start marker occurs exactly once in the whole filing, in
the back index — no section-heading occurrence exists). If ALL
four filers are UNKNOWN, the PR is a documented failure.

Second-stage pre-registration (fixed): IF a filer passes, the
shape rules for that table are committed FIRST as a separate
commit, and ONLY THEN is the table parsed. That stage is not
in this script — it is a separate commit on the branch. No
parse commit exists when the outcome is NEGATIVE, per the
fixed selection rule.

Round 24.2 re-run (protocol §24.2): the HTML-structure reader
in ``toolkit/html_headings.py`` converts MSFT — its Item 7A
heading is split across two ``<span>`` elements in the HTML,
so the flattened text reads "QUALITAT IVE" and the fixed end
marker never matches it — and the re-freeze script
``scripts/fetch_annual_mda_24_2.py`` writes the new fixture
dated 2026-12-11. ``run_survey`` therefore takes
``fixture_as_of`` (default: the 20.1 map above) so the re-run
reads the 2026-12-11 MSFT fixture while the 20.1 run —
and its published result — never moves. JPM stays UNKNOWN
in the 21.1 re-run (see ``survey_forecast_tables_21_1``);
the 20.1 re-run outcome stays NEGATIVE (expected — no
"Forecast" tables).

Pure, frozen text only — NO network; the EDGAR contact email
goes nowhere in this script (it appears in no file, and the
survey result carries no email address — pinned by
``test_no_email_address_in_survey_result_20_1``).

Usage:
  python3 scripts/survey_forecast_tables_20_1.py [--root REPO_ROOT]
                                                 [--output PATH]
Exit 0 when the survey is complete (control passes and at least
one filer surveyed); exit 2 when the control fails (detector
broken — fix the detector, do not proceed to a verdict) or when
all four filers are UNKNOWN (documented failure). A NEGATIVE
outcome is a complete survey and still exits 0.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import survey_forecast_tables_18_3 as survey_18_3

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_GUIDANCE_FIXTURE = (ROOT / "examples"
                           / "earnings-guidance-toyota-2026-12-01.json")

# Fixed survey order (protocol §20.1 rule 4).
SURVEY_ORDER = ("AAPL", "MSFT", "ASML", "SAP")
AS_OF = "2026-12-08"

# Frozen-fixture dates per filer (protocol §20.1): every 20.1
# fixture is dated 2026-12-08. The Round 24.2 re-run
# (protocol §24.2) passes fixture_as_of={"MSFT":
# "2026-12-11"} to read the re-frozen MSFT fixture; the
# default below is the 20.1 map, and the published 20.1
# result never moves.
FIXTURE_AS_OF = {ticker: AS_OF for ticker in SURVEY_ORDER}

# The outlook-header evidence token: case-sensitive, whole word
# — the "Outlook" analogue of the detector's "Forecast" token.
OUTLOOK_TOKEN_RE = re.compile(r"\bOutlook\b")


def fixture_path(root, ticker, fixture_as_of=None):
    """Frozen MD&A fixture for one filer.

    ``fixture_as_of`` maps tickers to fixture dates; the
    default is the 20.1 map (every fixture 2026-12-08). The
    Round 24.2 re-run passes the re-frozen MSFT date
    (2026-12-11)."""
    as_of = (fixture_as_of or FIXTURE_AS_OF).get(ticker, AS_OF)
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-{as_of}.json")


def outlook_header_tables(text):
    """Outlook-header tables in ``text`` (evidence, not a pass).

    Reuses the detector's own region machinery (boundary regex,
    region cap, fixed row-label lexicon) with the token swapped
    from "Forecast" to "Outlook": a region counts when it carries
    at least two distinct row labels, each with a numeric value.
    """
    regions = []
    for token in OUTLOOK_TOKEN_RE.finditer(text):
        boundary = survey_18_3.BOUNDARY_RE.search(text, token.end())
        region_end = len(text)
        if boundary is not None:
            region_end = boundary.start()
        region_end = min(region_end,
                         token.start() + survey_18_3.REGION_CAP)
        region = text[token.start():region_end]
        labels = survey_18_3._labels_with_numbers(region)
        regions.append({
            "token_span_start": token.start(),
            "token_span_end": token.end(),
            "region_start": token.start(),
            "region_end": region_end,
            "region_chars": region_end - token.start(),
            "labels": sorted(labels),
            "n_labels": len(labels),
        })
    tables = [r for r in regions if r["n_labels"] >= 2]
    return {
        "n_outlook_header_tokens": len(regions),
        "regions": regions,
        "tables": tables,
        "n_tables": len(tables),
    }


def run_survey(root=ROOT, toyota_path=TOYOTA_GUIDANCE_FIXTURE,
               fixture_as_of=None, protocol=None):
    """Run the control, then survey the frozen MD&A fixtures in
    the fixed order.

    Returns the full survey result. The control is checked
    first: if it fails, ``control_passes`` is False and the
    survey verdict is "control_failed" — the detector is broken
    and the survey stops (``main()`` exits non-zero).

    ``fixture_as_of`` maps tickers to fixture dates (default:
    the 20.1 map, every fixture 2026-12-08); the Round 24.2
    re-run passes the re-frozen MSFT date (2026-12-11).
    ``protocol`` names the protocol section (default: the 20.1
    section); the 24.2 re-run passes its own.
    """
    root = Path(root)
    fixture_as_of = fixture_as_of or FIXTURE_AS_OF
    protocol = protocol or "docs/round-20-protocol.md §20.1"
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
            result["outlook_header"] = outlook_header_tables(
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
        reason = ("all four filers UNKNOWN — no MD&A section could "
                  "be frozen for any filer; the PR is a documented "
                  "failure")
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
    print("Round 20.1 annual-filing outlook survey: MD&A of the "
          "most recent 10-K / 20-F (protocol §20.1)")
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
