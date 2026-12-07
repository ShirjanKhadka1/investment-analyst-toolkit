"""Second-filer forecast-table survey — Round 18, PR 18.3 (protocol §18.3).

Guidance is still Toyota-only: every forecast table read so far
lives in the one Toyota exhibit. The frozen guidance fixture
(``examples/earnings-guidance-2026-11-27.json``) carries exhibit
texts for three other filers — AAPL, ASML, SAP — from the 13.3
guidance eval (ASML and SAP grounded 6 figures each from prose;
AAPL UNKNOWN, its exhibit carries no guidance figure). No frozen
MSFT exhibit exists in the guidance fixtures. This script SURVEYS
the three frozen non-Toyota exhibits for a tabular forecast, with
the Toyota exhibit (``examples/earnings-guidance-toyota-2026-12-01.json``)
as a control that proves the detector works. The survey is the
deliverable; parsing a second table is the outcome only if one
exists. A negative survey is a published result, not a failure —
the 14.3 (guidance NO EDGE) and 16.2 (negation NO CHANGE)
precedent stands.

Detector (fixed in the protocol, mechanical, no outcome tuning):
an exhibit contains a tabular forecast when a region in its text
contains BOTH (a) a column header token "Forecast" and (b) at
least TWO distinct row labels, each with a numeric value in that
forecast column. A prose outlook ("expects ... to be between
€34 billion and €39 billion") has no "Forecast" column header
and does NOT pass. A historical financial-statement table has
period columns and no "Forecast" header and does NOT pass.

Operationalisation (fixed here, before the survey runs — the
exhibit texts are flattened, newline-free, so rows are identified
by fixed labels, the same discipline as the 16.3/17.2 table
machinery):

* "Forecast" is matched case-sensitively, as a whole word
  (``\\bForecast\\b``). A lowercase "forecast" in prose ("demand
  forecasts", forward-looking-statement boilerplate) is NOT a
  column header and does not form a region.
* A region runs from one "Forecast" token to the next section
  boundary — the next "Supplemental \\d" marker or the next
  "Table of Contents" marker — or the end of the text, capped
  at 10,000 characters so a region with no following marker
  cannot swallow the rest of the document. The Toyota Table A
  region ends at "Table of Contents" ~700 characters after its
  "Forecast" token; the Supplemental regions end at the next
  "Supplemental \\d" marker within a few thousand characters.
* Row labels are matched from the fixed ``ROW_LABELS`` lexicon
  (generic financial-statement row labels: the five Table A
  labels from ``toolkit.table_guidance``, the Table B parent
  labels from 16.3/17.2/18.2, and the prose guidance metrics
  already grounded in the 13.3 fixture). Matching is
  case-insensitive on whitespace-normalised text, whole phrase.
  A label counts when it occurs in the region AND a numeric
  token occurs after the label's end within the region — the
  flattened-text reading of "a numeric value in that forecast
  column" (the forecast value is the last numeric token of the
  row, as in 16.3/17.2; requiring the number to follow the
  label excludes the year/date numbers in the section header,
  which precede the labels). Distinct labels are counted by
  their normalised form; the detector passes when any one
  region counts at least two.

Control (fixed): the detector MUST pass on the Toyota exhibit
— Table A carries a "Forecast" column with five rows. If the
control fails, the detector is broken and the survey stops:
``main()`` exits non-zero and no verdict is produced.

Survey order (fixed): ASML, then SAP, then AAPL. MSFT is NOT
surveyed — no frozen MSFT exhibit exists in the guidance
fixtures, and fetching a new exhibit live is OUT OF SCOPE this
round; the absence is recorded, not filled.

Selection (fixed): the FIRST filer in the survey order whose
exhibit passes the detector is the second filer. If none passes,
the survey outcome is NEGATIVE and is published with per-filer
evidence (what was searched, what was found — prose outlook
only / historical tables only / no guidance at all).

Second-stage pre-registration (fixed): IF a second filer passes,
the shape rules for that table are committed FIRST as a separate
commit, and ONLY THEN is the table parsed. That stage is not in
this script — it is a separate commit on the branch.

Pure, frozen text only — NO network; the EDGAR contact email
goes nowhere in this script (it appears in no file, and the
survey result carries no email address — pinned by
``test_no_email_address_in_survey_result``).

Usage:
  python3 scripts/survey_forecast_tables_18_3.py [--root REPO_ROOT]
                                                 [--output PATH]
Exit 0 when the survey is complete (control passes); exit 2 when
the control fails (detector broken — fix the detector, do not
proceed to a verdict). A NEGATIVE outcome is a complete survey
and still exits 0.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"
TOYOTA_GUIDANCE_FIXTURE = (ROOT / "examples"
                           / "earnings-guidance-toyota-2026-12-01.json")

# Fixed survey order (protocol §18.3 rule 3).
SURVEY_ORDER = ("ASML", "SAP", "AAPL")

# The detector's column-header token: case-sensitive, whole word.
FORECAST_TOKEN_RE = re.compile(r"\bForecast\b")
# Any case-insensitive "forecast" — evidence only, never a header.
FORECAST_ANY_RE = re.compile(r"forecast", re.IGNORECASE)
OUTLOOK_RE = re.compile(r"outlook", re.IGNORECASE)
CONSOLIDATED_STATEMENTS_RE = re.compile(
    r"Consolidated Statements", re.IGNORECASE)
BOUNDARY_RE = re.compile(r"Supplemental \d|Table of Contents")
NUMBER_RE = re.compile(r"-?\d[\d,]*(\.\d+)?")

# A region with no following boundary marker is capped so it
# cannot swallow the rest of the document.
REGION_CAP = 10000
# Short excerpt kept around each lowercase "forecast" hit, for
# the per-filer evidence (what the prose hits actually are).
CONTEXT_CHARS = 120
MAX_CONTEXTS = 3

# Fixed row-label lexicon for the detector's condition (b).
# Generic financial-statement row labels, drawn from vocabulary
# the toolkit already parses or has already grounded — nothing
# invented for this survey:
# * the five Table A labels (toolkit.table_guidance fixed
#   vocabulary);
# * the Table B parent labels (16.3/17.2/18.2 fixed labels);
# * the prose guidance metrics already grounded in the 13.3
#   fixture (total net sales, gross margin, R&D costs, cloud
#   revenue, cloud and software revenue, operating profit,
#   operating margin, free cash flow).
ROW_LABELS = (
    # Table A (15.1 fixed vocabulary).
    "Sales revenues",
    "Operating income",
    "Income before income taxes",
    "Net income attributable to Toyota Motor Corporation",
    "Earnings per share attributable to Toyota Motor Corporation - Basic",
    # Table B parents (16.3/17.2/18.2 fixed labels).
    "Sales Revenues (billions of yen)",
    "Operating Income (billions of yen)",
    ("Share of Profit (Loss) of Investments Accounted for Using "
     "the Equity Method (billions of yen)"),
    "Income before Income Taxes (billions of yen)",
    ("Net Income Attributable to Toyota Motor Corporation "
     "(billions of yen)"),
    "R&D Expenses (billions of yen)",
    "Depreciation Expenses (billions of yen)",
    "Capital Expenditures (billions of yen)",
    "Total Liquid Assets (billions of yen)",
    "Total Assets (billions of yen)",
    "Toyota Motor Corporation Shareholders' Equity (billions of yen)",
    "Yen to US Dollar Rate",
    "Yen to Euro Rate",
    # Generic statement / prose-guidance labels any filer's
    # forecast table would plausibly use.
    "Total net sales",
    "Net sales",
    "Total revenues",
    "Revenues",
    "Revenue",
    "Gross margin",
    "Gross profit",
    "Operating profit",
    "Operating margin",
    "Net income",
    "Net profit",
    "Earnings per share",
    "Diluted EPS",
    "R&D costs",
    "Research and development",
    "Cloud revenue",
    "Cloud and software revenue",
    "Free cash flow",
)


def _normalize(text):
    """Collapse whitespace and normalise dashes, exactly as
    ``toolkit.table_guidance._normalize`` — the fixtures store
    text already normalised by it, so spans are offsets into
    the stored text."""
    text = text.replace("\u00a0", " ")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", text).strip()


def _label_regex(label):
    """Whole-phrase regex for one fixed label, on normalised
    (single-space, lowercase) text."""
    norm = _normalize(label).lower()
    pattern = r"(?<!\w)" + re.escape(norm).replace(r"\ ", r"\s+") + r"(?!\w)"
    return re.compile(pattern)


_LABEL_RES = {label: _label_regex(label) for label in ROW_LABELS}


def _labels_with_numbers(region):
    """Distinct fixed row labels in ``region`` (normalised,
    lowercase) that each have a numeric token after the label's
    end within the region. Returns {label: span_start}.

    A label that is a substring of another counted label (e.g.
    "revenues" inside "sales revenues", "net income" inside
    "net income attributable to Toyota Motor Corporation")
    is the SAME row, not a second one — only the longest of
    each substring family counts. The Toyota Table A region
    therefore counts exactly its five rows.
    """
    norm = _normalize(region).lower()
    found = {}
    for label, regex in _LABEL_RES.items():
        match = regex.search(norm)
        if match is None:
            continue
        # A numeric value in the forecast column: a numeric
        # token after the label within the region. Requiring
        # the number to FOLLOW the label excludes the year/date
        # numbers in the section header, which precede it.
        if NUMBER_RE.search(norm, match.end()) is None:
            continue
        found[_normalize(label).lower()] = match.start()
    kept = {}
    for label in sorted(found, key=len, reverse=True):
        if any(label in other for other in kept):
            continue
        kept[label] = found[label]
    return kept


def detect_forecast_table(text):
    """Run the fixed detector on one exhibit's text.

    Returns a dict: ``passes`` (bool), ``n_forecast_tokens``,
    ``regions`` (one entry per "Forecast" token, with the labels
    counted in that region), ``passing_region`` (index into
    ``regions`` or None), ``labels_found`` (the passing region's
    labels, or []), ``reason``.
    """
    tokens = list(FORECAST_TOKEN_RE.finditer(text))
    regions = []
    for token in tokens:
        boundary = BOUNDARY_RE.search(text, token.end())
        region_end = len(text)
        if boundary is not None:
            region_end = boundary.start()
        region_end = min(region_end, token.start() + REGION_CAP)
        region = text[token.start():region_end]
        labels = _labels_with_numbers(region)
        regions.append({
            "token_span_start": token.start(),
            "token_span_end": token.end(),
            "region_start": token.start(),
            "region_end": region_end,
            "region_chars": region_end - token.start(),
            "labels": sorted(labels),
            "n_labels": len(labels),
        })
    passing = next((i for i, r in enumerate(regions)
                    if r["n_labels"] >= 2), None)
    if not tokens:
        reason = ("no 'Forecast' column-header token in the "
                  "exhibit text")
    elif passing is None:
        reason = ("'Forecast' token(s) present but no region "
                  "carries two distinct row labels with a numeric "
                  "value after the label")
    else:
        reason = (f"region {passing} carries "
                  f"{regions[passing]['n_labels']} distinct row "
                  f"labels with numeric values")
    return {
        "passes": passing is not None,
        "n_forecast_tokens": len(tokens),
        "regions": regions,
        "passing_region": passing,
        "labels_found": (regions[passing]["labels"]
                         if passing is not None else []),
        "reason": reason,
    }


def _forecast_contexts(text):
    """Short excerpts around case-insensitive "forecast" hits
    (evidence of what the prose hits actually are), capped."""
    contexts = []
    for match in FORECAST_ANY_RE.finditer(text):
        if len(contexts) >= MAX_CONTEXTS:
            break
        start = max(0, match.start() - CONTEXT_CHARS)
        end = min(len(text), match.end() + CONTEXT_CHARS)
        contexts.append(text[start:end].replace("\n", " "))
    return contexts


def survey_exhibit(ticker, text, prose_guidance=None):
    """Survey one filer's frozen exhibit. ``prose_guidance`` is
    the fixture's guidance record for that filer (13.3 prose
    parse), carried as context — never a detector input."""
    detection = detect_forecast_table(text)
    prose = prose_guidance or {}
    figures = prose.get("figures") or []
    if prose.get("status") == "grounded":
        prose_summary = f"{len(figures)} prose guidance figure(s)"
    else:
        reason = prose.get("reason", "UNKNOWN")
        if len(reason) > 80:
            reason = reason[:80].rsplit(" ", 1)[0] + " ..."
        prose_summary = f"no prose guidance figure ({reason})"
    if detection["passes"]:
        finding = ("TABULAR FORECAST: " + detection["reason"])
    elif detection["n_forecast_tokens"] == 0:
        parts = []
        if OUTLOOK_RE.search(text):
            parts.append("prose outlook only")
        if CONSOLIDATED_STATEMENTS_RE.search(text):
            parts.append("historical Consolidated Statements "
                         "tables with period columns only")
        if not parts:
            parts.append("no guidance at all")
        finding = ("NO tabular forecast — " + "; ".join(parts)
                   + f" ({prose_summary})")
    else:
        finding = ("NO tabular forecast — " + detection["reason"]
                   + f" ({prose_summary})")
    return {
        "ticker": ticker,
        "passes": detection["passes"],
        "n_forecast_tokens": detection["n_forecast_tokens"],
        "n_forecast_any_case": len(FORECAST_ANY_RE.findall(text)),
        "forecast_contexts": _forecast_contexts(text),
        "n_outlook_tokens": len(OUTLOOK_RE.findall(text)),
        "n_consolidated_statements": len(
            CONSOLIDATED_STATEMENTS_RE.findall(text)),
        "prose_guidance_status": prose.get("status", "UNKNOWN"),
        "n_prose_guidance_figures": len(figures),
        "detection": detection,
        "finding": finding,
    }


def run_survey(guidance_path=GUIDANCE_FIXTURE,
               toyota_path=TOYOTA_GUIDANCE_FIXTURE):
    """Run the control, then the survey in the fixed order.

    Returns the full survey result. The control is checked
    first: if it fails, ``control_passes`` is False and the
    survey verdict is "control_failed" — the detector is broken
    and the survey stops (``main()`` exits non-zero).
    """
    guidance = json.loads(Path(guidance_path).read_text(
        encoding="utf-8"))
    toyota = json.loads(Path(toyota_path).read_text(
        encoding="utf-8"))
    by_ticker = {f["ticker"]: f for f in guidance["filers"]}
    toyota_record = toyota["filers"][0]
    control = survey_exhibit("TM", toyota_record["exhibit_text"],
                             toyota_record.get("guidance"))
    control_passes = control["passes"]
    per_filer = {}
    second_filer = None
    if control_passes:
        for ticker in SURVEY_ORDER:
            record = by_ticker[ticker]
            result = survey_exhibit(
                ticker, record["exhibit_text"],
                record.get("guidance"))
            per_filer[ticker] = result
            if second_filer is None and result["passes"]:
                second_filer = ticker
    msft = {
        "ticker": "MSFT",
        "surveyed": False,
        "reason": ("no frozen MSFT exhibit exists in the guidance "
                   "fixtures, and fetching a new exhibit live is "
                   "OUT OF SCOPE this round (protocol §18.3 rule "
                   "3); the absence is recorded, not filled"),
    }
    if not control_passes:
        outcome = "control_failed"
        reason = ("Toyota control FAILED — the detector is broken; "
                  "survey stopped, no verdict")
    elif second_filer is not None:
        outcome = "second_filer"
        reason = (f"{second_filer} is the first filer in the "
                  f"survey order whose exhibit passes the detector")
    else:
        outcome = "negative"
        reason = ("no frozen non-Toyota exhibit carries a tabular "
                  "forecast: ASML prose outlook only, SAP prose "
                  "outlook only, AAPL no guidance at all")
    return {
        "protocol": "docs/round-18-protocol.md §18.3",
        "guidance_fixture": Path(guidance_path).name,
        "toyota_fixture": Path(toyota_path).name,
        "survey_order": list(SURVEY_ORDER),
        "control": control,
        "control_passes": control_passes,
        "per_filer": per_filer,
        "msft": msft,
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
    result = run_survey(root / "examples"
                        / "earnings-guidance-2026-11-27.json",
                        root / "examples"
                        / "earnings-guidance-toyota-2026-12-01.json")
    control = result["control"]
    print("Round 18.3 second-filer forecast-table survey "
          "(protocol §18.3)")
    print(f"  control (Toyota): "
          f"{'PASS' if control['passes'] else 'FAIL'} — "
          f"{control['finding']}")
    if control["passes"]:
        print(f"    passing region labels: "
              f"{control['detection']['labels_found']}")
    for ticker in SURVEY_ORDER:
        surveyed = result["per_filer"].get(ticker)
        if surveyed is None:
            print(f"  {ticker}: NOT SURVEYED (control failed)")
            continue
        print(f"  {ticker}: {'PASS' if surveyed['passes'] else 'FAIL'} "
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
    print(f"  MSFT: NOT SURVEYED — {result['msft']['reason']}")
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
