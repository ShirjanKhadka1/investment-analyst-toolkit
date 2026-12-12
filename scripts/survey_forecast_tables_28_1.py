"""Annual-filing outlook survey, re-judged exhibits: ASML
and HMC MD&As under the heading-plus-subsection-label
rule — Round 28, PR 28.1 (protocol §28.1).

Guidance remains Toyota-only across 15 filers in scope
including Toyota: 9 annual MD&As surveyed, 5 UNKNOWN
(ASML, JNJ, JPM, XOM, HMC), and the Toyota control. This
script SURVEYS the MD&A sections frozen by
``scripts/fetch_annual_mda_28_1.py``
(``examples/annual-mda-asml-2026-12-12.json`` and
``examples/annual-mda-hmc-2026-12-12.json`` — the recorded
filings ASML 0001628280-26-011378 and HMC
0001193125-26-274991, re-fetched live 2026-12-12 and
re-judged under the pre-registered R1–R6 rule), with the
Toyota exhibit
(``examples/earnings-guidance-toyota-2026-12-01.json``)
as the control that proves the detector works. For each
filer the rule converts, the survey runs with the
unchanged detector and the Toyota control; a filer that
stays UNKNOWN is recorded with its complete mechanical
reason under the new rule.

Freeze outcome, recorded before the survey: neither
filer converts. ASML's two candidates (start block
36543, end block 36590, both without ids) pass R1, R2
and R6 (vacuous — no in-anchor occurrence of either
marker carries an href fragment) but are rejected by
R3: the block after the 'A. Operating Results' label
carries 5 words and 0 sentence terminators, and the
block after the 'A. Directors and Senior Management'
label carries 2 words and 0 terminators — the back-index
listing, exactly the shape R3 exists to reject. HMC's
end candidate (block 2698, id ``toc116494_21``) passes
R1, R2 and R6 (the table of contents link's fragment
``toc116494_21`` equals the candidate block's id) but is
rejected by R3: the block after the 'A. Directors and
Senior Management' label is narrative prose of 45 words
with 1 sentence terminator, below R3's pre-registered
minimum of 50 words and two terminators. The thresholds
were fixed before inspection and are not tuned after
it; HMC's Item 6 section plainly exists (the following
blocks carry 190 and 171 words), but the block
immediately after the label does not meet R3 as written,
so no end boundary is frozen. Both filers stay UNKNOWN
with the measured reasons in their fixtures, the survey
records them UNKNOWN, and the body read stays at 45
chunks. The scope is unchanged: 15 filers in scope
including Toyota, 9 surveyed, 5 UNKNOWN (ASML, JNJ, JPM,
XOM, HMC), and the Toyota control.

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

Selection (fixed): the converted filers are surveyed.
If a surveyed MD&A passes the detector, it is the
second filer. If none does, the survey outcome is
NEGATIVE and is published with evidence (what was
searched, what was found — the same evidence columns as
18.3/19.1/20.1, PLUS the "outlook-header tables" column
carried over from 20.1). The outlook-header evidence is
imported from 20.1 (``outlook_header_tables``), not
rewritten.

UNKNOWN: a filer whose MD&A could not be frozen is
UNKNOWN with the exact reason from its fixture (a
missing fixture means the live fetch failed at build
time — the 17.3 precedent — and the survey records it
UNKNOWN). If both filers are UNKNOWN, the PR is a
documented acceptance, not a failed PR (protocol §28.1:
the rule is encoded and separates the synthetic shapes,
ASML and HMC are re-judged under it with every
rejection measured and published, and no previously
published score moves).

Second-stage pre-registration (fixed): IF a converted
filer passes the detector, the shape rules for that
table are committed FIRST as a separate commit, and
ONLY THEN is the table parsed. That stage is not in
this script — it is a separate commit on the branch.
No parse commit exists when no filer converts or the
outcome is NEGATIVE, per the fixed selection rule.

Pure, frozen text only — NO network; the EDGAR contact
email goes nowhere in this script (it appears in no
file, and the survey result carries no email address —
pinned by ``test_no_email_address_in_results`` in the
28.1 tests).

Usage:
  python3 scripts/survey_forecast_tables_28_1.py [--root REPO_ROOT]
                                                 [--output PATH]
Exit 0 when the survey is complete (control passes and
at least one filer surveyed); exit 2 when the control
fails (detector broken — fix the detector, do not
proceed to a verdict) or when both filers are UNKNOWN
(documented acceptance). A NEGATIVE outcome is a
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

# Fixed survey order (protocol §28.1): the two re-judged
# exhibits, in the protocol's order.
SURVEY_ORDER = ("ASML", "HMC")
AS_OF = "2026-12-12"

# Frozen-fixture dates (protocol §28.1): both re-judged
# fixtures are dated 2026-12-12.
FIXTURE_AS_OF = {ticker: AS_OF for ticker in SURVEY_ORDER}


def fixture_path(root, ticker, fixture_as_of=None):
    """Frozen MD&A fixture for one filer.

    ``fixture_as_of`` maps tickers to fixture dates; the
    default is the 28.1 map (ASML/HMC 2026-12-12)."""
    as_of = (fixture_as_of or FIXTURE_AS_OF).get(ticker, AS_OF)
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-{as_of}.json")


def run_survey(root=ROOT, toyota_path=TOYOTA_GUIDANCE_FIXTURE,
               fixture_as_of=None, protocol=None):
    """Run the control, then survey the frozen 28.1 MD&A
    fixtures.

    Returns the full survey result. The control is
    checked first: if it fails, ``control_passes`` is
    False and the survey verdict is "control_failed" —
    the detector is broken and the survey stops
    (``main()`` exits non-zero).

    ``fixture_as_of`` maps tickers to fixture dates
    (default: the 28.1 map). ``protocol`` names the
    protocol section (default: the 28.1 section).
    """
    root = Path(root)
    fixture_as_of = fixture_as_of or FIXTURE_AS_OF
    protocol = protocol or "docs/round-28-protocol.md §28.1"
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
        reason = ("ASML and HMC UNKNOWN — no MD&A section "
                  "could be frozen for either filer under "
                  "the heading-plus-subsection-label rule "
                  "(both rejected by R3 with the measured "
                  "values in their fixtures); the PR is a "
                  "documented acceptance, not a failed PR "
                  "(protocol §28.1: the rule is encoded "
                  "and separates the synthetic shapes, "
                  "both filers are re-judged with every "
                  "rejection measured and published, and "
                  "no previously published score moves)")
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
    print("Round 28.1 re-judged-exhibit outlook survey: ASML "
          "and HMC MD&As under the heading-plus-subsection-"
          "label rule (protocol §28.1)")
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
