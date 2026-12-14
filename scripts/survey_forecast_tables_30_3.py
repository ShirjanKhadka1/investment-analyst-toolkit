"""Annual-filing outlook survey, Sony exhibit — Round 30,
PR 30.3 (protocol §30.3).

Guidance remains Toyota-only across 15 filers in scope
including Toyota: 10 annual MD&As surveyed, 4 UNKNOWN
(ASML, JNJ, JPM, XOM), and the Toyota control. This
script SURVEYS the MD&A section frozen by
``scripts/fetch_annual_mda_30_3.py``
(``examples/annual-mda-sony-2026-12-14.json`` — Sony
Group Corporation, CIK 313838, Form 20-F accession
0001193125-26-274893, resolved from the EDGAR ticker
table and submissions index only and fetched live
2026-12-14), with the Toyota exhibit
(``examples/earnings-guidance-toyota-2026-12-01.json``)
as the control that proves the detector works.

Freeze outcome, recorded before the survey: Sony does
not freeze. The Item 5 start heading IS located (block
1098, flat 342865–342909, by the existing HTML path),
but the Item 6 end marker has no section-heading
occurrence after it under the successor classifier. Its
one label-rule candidate (block 1634, no id) passes R1
(the marker ends its block, outside any anchor) but is
rejected by R2, R3W and R6: the block after the marker
is a bare 'A.' (2 chars — the label's text,
'Directors and Senior Management', sits in the
following block, so R2's one-block label shape does not
match); the R3W window after the label holds that
4-word label text, a 59-word one-terminator lead block
(not narrative prose under the unchanged 50/2
definition), and a 3-word 'Board of Directors' block —
no narrative block, window total 66 words, all three
R3W conditions fail; and R6 finds the table of contents
link's fragment 'txa28719_20' does not equal the
candidate block's id (None). No end boundary exists for
a frozen span, so Sony is UNKNOWN with the complete
mechanical reason in its fixture, and no Item 8 or
financial-statements substitution is made. The
constants were fixed before inspection and are not
tuned after it. The scope becomes 16 filers including
Toyota once Sony is attempted: 10 surveyed, 5 UNKNOWN
(ASML, JNJ, JPM, XOM, SONY), and the Toyota control.
The body read does not grow (Sony contributes no
chunks).

Detector (fixed in the protocol, reused, not rewritten):
``survey_exhibit`` is imported from
``scripts/survey_forecast_tables_18_3.py`` — an MD&A
section contains a tabular forecast when a region in its
text contains BOTH (a) a column header token "Forecast"
and (b) at least TWO distinct row labels, each with a
numeric value in that forecast column. A prose outlook
("we expect ...") has no "Forecast" column header and
does NOT pass. A historical financial-statement table
has period columns and no "Forecast" header and does
NOT pass.

Control (fixed): the detector MUST pass on the Toyota
exhibit — Table A carries a "Forecast" column with five
rows. If the control fails, the detector is broken and
the survey stops: ``main()`` exits non-zero and no
verdict is produced.

Selection (fixed): Sony is surveyed if frozen. If its
MD&A passes the detector, it is the second filer. If
not, the survey outcome is NEGATIVE and is published
with evidence (what was searched, what was found — the
same evidence columns as 18.3/19.1/20.1, PLUS the
"outlook-header tables" column carried over from 20.1).
The outlook-header evidence is imported from 20.1
(``outlook_header_tables``), not rewritten.

UNKNOWN: a filer whose MD&A could not be frozen is
UNKNOWN with the exact reason from its fixture (a
missing fixture means the live fetch failed at build
time — the 17.3 precedent — and the survey records it
UNKNOWN).

Second-stage pre-registration (fixed): IF Sony passes
the detector, the shape rules for that table are
committed FIRST as a separate commit, and ONLY THEN is
the table parsed. That stage is not in this script — it
is a separate commit on the branch. No parse commit
exists when Sony is UNKNOWN or the outcome is NEGATIVE,
per the fixed selection rule.

Pure, frozen text only — NO network; the EDGAR contact
email goes nowhere in this script (it appears in no
file, and the survey result carries no email address —
pinned by ``test_no_email_address_in_results`` in the
30.3 tests).

Usage:
  python3 scripts/survey_forecast_tables_30_3.py [--root REPO_ROOT]
                                                 [--output PATH]
Exit 0 when the survey is complete (control passes and
Sony surveyed); exit 2 when the control fails (detector
broken — fix the detector, do not proceed to a verdict)
or when Sony is UNKNOWN. A NEGATIVE outcome is a
complete survey and still exits 0.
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

# Fixed survey order (protocol §30.3): the one named
# exhibit.
SURVEY_ORDER = ("SONY",)
AS_OF = "2026-12-14"

# Frozen-fixture dates (protocol §30.3): the Sony
# fixture is dated 2026-12-14.
FIXTURE_AS_OF = {ticker: AS_OF for ticker in SURVEY_ORDER}


def fixture_path(root, ticker, fixture_as_of=None):
    """Frozen MD&A fixture for one filer.

    ``fixture_as_of`` maps tickers to fixture dates; the
    default is the 30.3 map (SONY 2026-12-14)."""
    as_of = (fixture_as_of or FIXTURE_AS_OF).get(ticker, AS_OF)
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-{as_of}.json")


def run_survey(root=ROOT, toyota_path=TOYOTA_GUIDANCE_FIXTURE,
               fixture_as_of=None, protocol=None):
    """Run the control, then survey the frozen 30.3 MD&A
    fixture.

    Returns the full survey result. The control is
    checked first: if it fails, ``control_passes`` is
    False and the survey verdict is "control_failed" —
    the detector is broken and the survey stops
    (``main()`` exits non-zero).

    ``fixture_as_of`` maps tickers to fixture dates
    (default: the 30.3 map). ``protocol`` names the
    protocol section (default: the 30.3 section).
    """
    root = Path(root)
    fixture_as_of = fixture_as_of or FIXTURE_AS_OF
    protocol = protocol or "docs/round-30-protocol.md §30.3"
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
        reason = ("SONY UNKNOWN — its Item 5 section could "
                  "not be frozen under the established "
                  "rules: the Item 5 start heading is "
                  "located (flat 342865-342909) but the "
                  "Item 6 end candidate is rejected by "
                  "R2, R3W and R6 with the measured values "
                  "in its fixture (bare 'A.' label block; "
                  "window total 66 words with no narrative "
                  "block; contents fragment 'txa28719_20' "
                  "against a candidate block with no id), "
                  "so no end boundary exists for a frozen "
                  "span")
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
    print("Round 30.3 Sony outlook survey: SONY MD&A under "
          "the established freeze rules (protocol §30.3)")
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
