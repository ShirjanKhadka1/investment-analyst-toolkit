"""Fetch exhibit press-release titles for two earlier quarters per filer — Round 17, PR 17.3.

Protocol §17.3: the 15.2 feed read four quarters per filer.
This script reads the two EARLIER earnings quarters per filer
— Q3 2025 and Q2 2025 — for the same five filers, and appends
them to the frozen 20-title fixture to make the 30-title
fixture. Selection uses the SAME rules as 13.3/14.3/15.2, from
the COMMITTED submissions recordings, never a fresh list:

- AAPL: the most recent 8-Ks carrying Item 2.02.
- ASML/SAP/TM: the most recent 6-Ks with a press-release
  exhibit, exhibit discovery from the filing itself (ASML:
  the accession index press-release document; SAP: the
  exhibit 99.1 link in the 6-K; TM: the "results of
  operations" item numeral gives the exhibit number, the
  accession index supplies the document — the 14.3 gate).
- MSFT: the most recent 8-Ks carrying Item 2.02, exhibit 99.1
  from the accession index (the 8-K links it, but with empty
  anchor text, so the index is the discovery source).

The earnings test (a refinement of the literal rule,
documented here so the merge reviewer can judge it — the
same category as the 14.3 gate deviation): the literal
"most recent 6-K with a press-release exhibit" selects
NON-earnings filings for three quarters, because an AGM or
annual-report 6-K also carries a press-release exhibit — the
first run of this script proved it, and the literal-rule
titles are listed below so nothing is hidden. A 6-K is
therefore required to be an earnings filing by the filing's
own form, before its exhibit is read:

- ASML: the primary document must be the quarterly-filings
  form (``form6-kquarterlyfilings.htm``). The literal rule
  took the 2026-03-11 AGM 6-K (``form6-kagm.htm``) for Q4
  2025 — its press-release exhibit is the AGM agenda
  announcement, not results — while the Q4 2025 earnings
  6-K is 2026-01-28 on the quarterly-filings form.
- SAP: the 6-K itself must furnish a Quarterly Statement
  (the filing text contains "Quarterly Statement"). The
  literal rule took the 2026-05-08 AGM voting-results 6-K
  for Q1 2026 and the 2026-03-06 Integrated Report 2025 6-K
  for Q4 2025 — both link an exhibit 99.1, neither furnishes
  a Quarterly Statement — while the earnings 6-Ks are
  2026-04-28 (Q1 2026) and 2026-02-03 (Q4 2025).
- TM: unchanged — the "results of operations" item test
  (14.3) already is an earnings test.

The test is structural (the filing's own form/description),
never the title or the score: it cannot see whether a title
will extract or what it will score. The Q3 2026 selections
are unaffected by it (all three pass).

as_of is 2026-11-27 for AAPL/ASML/SAP, 2026-12-01 for TM and
2026-12-06 for MSFT (the same recordings 15.2 selected from).
A quarter's label is the calendar quarter of its most recent
quarter-end on or before the filing date (a filing on
2026-11-02 is Q3 2026, on 2026-01-29 is Q4 2025).

If a quarter's exhibit cannot be fetched or has no
press-release exhibit, the quarter is recorded UNKNOWN with
the reason — no substitution, no hand-fill. A 6-K that is
not an earnings filing (an AGM or annual-report 6-K, by the
earnings test above) is skipped and the walk takes the next
candidate in the same quarter; an 8-K Item 2.02 filing IS the
quarter's earnings filing, so a missing exhibit there is
UNKNOWN for the quarter. A network failure while discovering
or fetching an exhibit is UNKNOWN for the quarter, never a
silent skip to an older filing.

Microsoft's submissions recording is the COMMITTED fixture
``examples/real-msft-2026-12-06.json`` (fetched by 15.2); it
is selected from in the same run and never re-fetched. The
output fixture carries all 30 titles: the 20 frozen titles
from ``examples/exhibit-titles-2026-12-06.json`` (copied
verbatim, never re-fetched or re-scored here) plus the 10 new
(filer, quarter) cells fetched by this script.

Titles are extracted by ``toolkit.exhibit_titles`` (the 15.2
generalised rule: any exhibit number 99.N) from the fetched
exhibit plain text (``toolkit.guidance.html_to_text`` +
``redact_contact_emails`` + ``normalize_text``, as in 13.3);
span containment (``exhibit_text[span_start:span_end] ==
title``) is verified at fetch time, before the text is
discarded — the output fixture carries titles, spans and
filing provenance, not the exhibit texts. The 13.3/14.3
guidance fixtures stay frozen.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_exhibit_titles_multi.py [--output PATH]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 without writing anything if a fetch
fails.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fetch_earnings_guidance as feg

from toolkit import edgar
from toolkit import exhibit_titles as titles_mod
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "examples" / "exhibit-titles-2026-12-07.json"
MSFT_SUBMISSIONS_FIXTURE = ROOT / "examples" / "real-msft-2026-12-06.json"

# The two earlier earnings quarters, newest first (protocol §17.3).
TARGET_QUARTERS = ("Q3 2025", "Q2 2025")
# The frozen 20-title fixture (protocol §15.2) — copied verbatim
# into the output; never modified.
PREVIOUS_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-06.json"
# All six quarters in the 30-title fixture, newest first.
ALL_QUARTERS = ("Q3 2026", "Q2 2026", "Q1 2026", "Q4 2025",
                "Q3 2025", "Q2 2025")

FILERS = (
    {"ticker": "AAPL", "cik": 320193, "as_of": "2026-11-27",
     "fixture": ROOT / "examples" / "real-aapl-2026-11-27.json",
     "form": "8-K", "items": ("2.02",), "finder": "aapl",
     "earnings": None},
    {"ticker": "ASML", "cik": 937966, "as_of": "2026-11-27",
     "fixture": ROOT / "examples" / "real-asml-2026-11-27.json",
     "form": "6-K", "items": (), "finder": "asml",
     "earnings": ("primary_document",
                  "form6-kquarterlyfilings.htm")},
    {"ticker": "SAP", "cik": 1000184, "as_of": "2026-11-27",
     "fixture": ROOT / "examples" / "real-sap-2026-11-27.json",
     "form": "6-K", "items": (), "finder": "sap",
     "earnings": ("filing_text", "Quarterly Statement")},
    # Round 14.3: Toyota, the fourth filer (ticker TM, CIK
    # 1094517, form 6-K, as_of 2026-12-01). Selection is the
    # most recent 6-Ks *with a press-release exhibit* (see
    # fetch_earnings_guidance.py): the 2026-11-27 6-K carries
    # only the First Half Securities Report, so it is skipped
    # as a non-earnings filing.
    {"ticker": "TM", "cik": 1094517, "as_of": "2026-12-01",
     "fixture": ROOT / "examples" / "real-toyota-2026-12-01.json",
     "form": "6-K", "items": (), "finder": "toyota",
     "earnings": None},
    # Round 15.2: Microsoft, the fifth filer (ticker MSFT, CIK
    # 789019, form 8-K, as_of 2026-12-06). Its submissions
    # recording is the COMMITTED fixture
    # examples/real-msft-2026-12-06.json (fetched by 15.2);
    # selection is the most recent 8-Ks carrying Item 2.02.
    {"ticker": "MSFT", "cik": 789019, "as_of": "2026-12-06",
     "fixture": MSFT_SUBMISSIONS_FIXTURE,
     "form": "8-K", "items": ("2.02",), "finder": "msft",
     "earnings": None},
)

_QUARTER_ENDS = ((3, 31), (6, 30), (9, 30), (12, 31))


class _SkipCandidate(Exception):
    """This candidate is not an earnings filing; try the next
    candidate in the same quarter."""


class _QuarterUnknown(Exception):
    """This quarter's exhibit cannot be obtained; record
    UNKNOWN with this reason, never substitute an older
    filing."""


def _is_fetch_error(exc):
    """True when the exception is an EDGAR fetch failure
    (network / HTTP), as opposed to a discovery finding (no
    press-release exhibit on this filing)."""
    return str(exc).startswith("EDGAR request failed") or \
        str(exc).startswith("EDGAR network call failed")


def quarter_label(filed):
    """Calendar-quarter label of the earnings period a filing
    reports: the quarter of the most recent quarter-end (Mar
    31 / Jun 30 / Sep 30 / Dec 31) on or before the filing
    date. A filing on 2026-11-02 reports Q3 2026; on
    2026-01-29, Q4 2025. Pure, no network."""
    year, month, day = (int(part) for part in filed.split("-"))
    for q_month, q_day in reversed(_QUARTER_ENDS):
        if (month, day) >= (q_month, q_day):
            quarter = {3: 1, 6: 2, 9: 3, 12: 4}[q_month]
            return f"Q{quarter} {year}"
    return f"Q4 {year - 1}"


def _passes_earnings_test(filer, document, filing_text=None):
    """Pure earnings test for one candidate filing (no network).

    ``document`` is the filing's primary document from the
    submissions recording; ``filing_text`` is the filing's
    normalised plain text when the test needs it (SAP). ASML:
    the primary document must be the quarterly-filings form.
    SAP: the filing text must contain "Quarterly Statement".
    Every other filer passes (AAPL/MSFT: Item 2.02 already
    selected earnings filings; TM: the "results of
    operations" item test runs in _discover_exhibit). See the
    module docstring for why the test exists.
    """
    earnings = filer.get("earnings")
    if earnings is None:
        return True
    kind, wanted = earnings
    if kind == "primary_document":
        return document == wanted
    if kind == "filing_text":
        return filing_text is not None and wanted in filing_text
    return True  # pragma: no cover - FILERS is fixed above.


def _find_msft_exhibit(user_agent, cik, accession):
    """Exhibit 99.1 document name for Microsoft, from the
    accession index: the 8-K links its exhibit 99.1 but with
    empty anchor text, so the link text carries nothing to
    match on — the index document named ex99_1 (or ex991) is
    the 99.1 exhibit. Exactly one must match.
    """
    index_url = feg._archive_url(cik, accession, "index.json")
    index = edgar._get_json(index_url, user_agent=user_agent)
    names = [item.get("name", "") for item in
             (index.get("directory") or {}).get("item", [])]
    pattern = re.compile(r"ex99.?1\.htm$", re.IGNORECASE)
    exhibits = [name for name in names if pattern.search(name)]
    if len(exhibits) != 1:
        raise RuntimeError(
            f"MSFT accession index has {len(exhibits)} exhibit "
            f"99.1 documents, expected exactly 1: {exhibits}")
    return exhibits[0]


def _find_asml_exhibit(user_agent, cik, accession):
    """Exhibit 99.1 document name for ASML, from the accession
    index (the 6-K names its exhibits but links none of them).

    Returns the press-release document name. Raises
    _SkipCandidate when the index carries no press-release
    document (not an earnings filing) and _QuarterUnknown when
    it carries more than one (an earnings filing whose exhibit
    cannot be identified) or the index cannot be fetched.
    """
    index_url = feg._archive_url(cik, accession, "index.json")
    try:
        index = edgar._get_json(index_url, user_agent=user_agent)
    except RuntimeError as exc:
        raise _QuarterUnknown(
            f"exhibit discovery fetch failed: {exc}") from exc
    names = [item.get("name", "") for item in
             (index.get("directory") or {}).get("item", [])]
    press = [name for name in names
             if "pressrelease" in name.lower()
             and name.lower().endswith(".htm")]
    if not press:
        raise _SkipCandidate(
            "ASML accession index has no press-release document")
    if len(press) != 1:
        raise _QuarterUnknown(
            f"ASML accession index has {len(press)} press-release "
            f"documents, expected exactly 1: {press}")
    return press[0]


def _discover_exhibit(filer, accession, document, user_agent):
    """Exhibit discovery for one candidate filing.

    Returns (exhibit_document, exhibit_label). Raises
    _SkipCandidate when the candidate is not an earnings
    filing (a 6-K failing the earnings test — SAP: no
    Quarterly Statement; TM: no "results of operations"
    item; ASML: no press-release document in the index),
    and _QuarterUnknown when the quarter's exhibit cannot be
    obtained (fetch failure, or an 8-K Item 2.02 filing with
    no press-release exhibit).
    """
    finder = filer["finder"]
    cik = filer["cik"]
    filing_url = feg._archive_url(cik, accession, document)
    try:
        if finder in ("aapl", "sap", "toyota"):
            filing_html = edgar._get_text(filing_url,
                                          user_agent=user_agent)
        elif finder == "asml":
            return (_find_asml_exhibit(user_agent, cik, accession),
                    "99.1")
        elif finder == "msft":
            return (_find_msft_exhibit(user_agent, cik, accession),
                    "99.1")
        else:  # pragma: no cover - FILERS is fixed above.
            raise ValueError(f"unknown finder {finder!r}")
    except (_SkipCandidate, _QuarterUnknown):
        raise
    except RuntimeError as exc:
        if _is_fetch_error(exc):
            raise _QuarterUnknown(
                f"exhibit discovery fetch failed: {exc}") from exc
        raise _QuarterUnknown(str(exc)) from exc
    if finder == "aapl":
        try:
            return feg._find_aapl_exhibit(filing_html), "99.1"
        except RuntimeError as exc:
            # An Item 2.02 8-K IS the quarter's earnings filing:
            # no press-release link means the quarter is UNKNOWN.
            raise _QuarterUnknown(str(exc)) from exc
    if finder == "sap":
        # The earnings test (see the module docstring): the 6-K
        # itself must furnish a Quarterly Statement. An AGM or
        # annual-report 6-K links an exhibit 99.1 too, but it
        # furnishes no Quarterly Statement — skip it.
        filing_text = guidance_mod.normalize_text(
            guidance_mod.html_to_text(filing_html))
        if not _passes_earnings_test(filer, document, filing_text):
            raise _SkipCandidate(
                "SAP 6-K furnishes no Quarterly Statement")
        try:
            return feg._find_sap_exhibit(filing_html), "99.1"
        except RuntimeError as exc:
            # A Quarterly-Statement 6-K with no exhibit 99.1
            # link is an earnings filing whose exhibit cannot be
            # found: the quarter is UNKNOWN, not skipped.
            raise _QuarterUnknown(str(exc)) from exc
    # Toyota: the filing itself names the earnings exhibit.
    try:
        return feg._find_toyota_exhibit(
            user_agent, cik, accession, filing_html)
    except RuntimeError as exc:
        if _is_fetch_error(exc):
            raise _QuarterUnknown(
                f"exhibit discovery fetch failed: {exc}") from exc
        number = feg._toyota_earnings_exhibit_number(filing_html)
        if number is None:
            # No "results of operations" item: not an earnings
            # filing (the 2026-11-27 6-K names only the First
            # Half Securities Report).
            raise _SkipCandidate(str(exc)) from exc
        raise _QuarterUnknown(str(exc)) from exc


def _fetch_exhibit_text(filer, accession, exhibit_doc, user_agent):
    """Normalised plain text of one press-release exhibit (the
    13.3 normalisation: html_to_text + redact_contact_emails +
    normalize_text). Raises _QuarterUnknown on a fetch failure.
    """
    exhibit_url = feg._archive_url(filer["cik"], accession,
                                   exhibit_doc)
    try:
        exhibit_html = edgar._get_text(exhibit_url,
                                       user_agent=user_agent)
    except RuntimeError as exc:
        raise _QuarterUnknown(
            f"exhibit fetch failed: {exc}") from exc
    return guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(exhibit_html))), exhibit_url


def _fetch_quarter(filer, quarter, user_agent):
    """One (filer, quarter) record: the most recent earnings
    filing in that quarter, its press-release exhibit title,
    or UNKNOWN with the exact reason."""
    candidates = feg._filing_candidates(
        filer["fixture"], filer["form"], filer["items"],
        filer["as_of"])
    in_quarter = [(filed, accession, document)
                  for filed, accession, document in candidates
                  if quarter_label(filed) == quarter]
    if not in_quarter:
        return {
            "ticker": filer["ticker"], "quarter": quarter,
            "title": None, "span_start": None, "span_end": None,
            "status": "UNKNOWN",
            "reason": f"no {filer['form']} filing in {quarter} "
                      f"in the submissions recording",
            "filing": None,
        }
    for filed, accession, document in in_quarter:
        # The earnings test on the recording alone (see the
        # module docstring): an ASML 6-K is an earnings filing
        # only on the quarterly-filings form. An AGM or
        # annual-report 6-K also carries a press-release exhibit
        # but is not an earnings filing — skip it.
        #
        # 17.3 CORRECTION to the 15.2 call site (the helpers
        # themselves are reused unchanged): only the
        # primary_document kind (ASML) can be decided from the
        # recording alone. The SAP filing_text test needs the
        # filing text, which is fetched inside
        # _discover_exhibit — calling it here with no text
        # rejects EVERY SAP candidate. Proved live 2026-12-07:
        # the 15.2 script as committed returns UNKNOWN ("no 6-K
        # with a press-release exhibit found") for SAP Q3 2026,
        # although the frozen 20-title fixture carries an
        # extracted SAP Q3 2026 title and the 2025-10-27 6-K
        # furnishes a Quarterly Statement with exhibit 99.1
        # tm2529346d1_ex99-1.htm. The SAP test therefore runs
        # only in _discover_exhibit, where its input exists.
        # The 15.2 script itself is left untouched (frozen
        # round); this correction lives in the 17.3 script only.
        earnings = filer.get("earnings")
        if earnings is not None \
                and earnings[0] == "primary_document" \
                and not _passes_earnings_test(filer, document):
            continue
        try:
            exhibit_doc, exhibit_number = _discover_exhibit(
                filer, accession, document, user_agent)
        except _SkipCandidate:
            continue
        except _QuarterUnknown as exc:
            return {
                "ticker": filer["ticker"], "quarter": quarter,
                "title": None, "span_start": None,
                "span_end": None, "status": "UNKNOWN",
                "reason": str(exc), "filing": {
                    "form": filer["form"], "exhibit": None,
                    "filed": filed,
                    "accession_number": accession,
                    "document": None, "url": None,
                    "filing_document": document,
                    "filing_url": feg._archive_url(
                        filer["cik"], accession, document),
                },
            }
        exhibit_label = f"99.{exhibit_number}" \
            if isinstance(exhibit_number, int) else exhibit_number
        try:
            exhibit_text, exhibit_url = _fetch_exhibit_text(
                filer, accession, exhibit_doc, user_agent)
        except _QuarterUnknown as exc:
            return {
                "ticker": filer["ticker"], "quarter": quarter,
                "title": None, "span_start": None,
                "span_end": None, "status": "UNKNOWN",
                "reason": str(exc), "filing": {
                    "form": filer["form"],
                    "exhibit": exhibit_label,
                    "filed": filed,
                    "accession_number": accession,
                    "document": exhibit_doc, "url": exhibit_url,
                    "filing_document": document,
                    "filing_url": feg._archive_url(
                        filer["cik"], accession, document),
                },
            }
        extracted = titles_mod.extract_exhibit_title(exhibit_text)
        filing = {
            "form": filer["form"],
            "exhibit": exhibit_label,
            "filed": filed,
            "accession_number": accession,
            "document": exhibit_doc,
            "url": exhibit_url,
            "filing_document": document,
            "filing_url": feg._archive_url(
                filer["cik"], accession, document),
        }
        if extracted["status"] == "extracted":
            # Span containment, verified at fetch time before
            # the exhibit text is discarded: the recorded title
            # is exactly the slice.
            assert exhibit_text[extracted["span_start"]:
                                extracted["span_end"]] == \
                extracted["title"]
        return {
            "ticker": filer["ticker"], "quarter": quarter,
            "title": extracted["title"],
            "span_start": extracted["span_start"],
            "span_end": extracted["span_end"],
            "status": extracted["status"],
            "reason": extracted["reason"],
            "filing": filing,
        }
    return {
        "ticker": filer["ticker"], "quarter": quarter,
        "title": None, "span_start": None, "span_end": None,
        "status": "UNKNOWN",
        "reason": f"no {filer['form']} with a press-release "
                  f"exhibit found in {quarter}",
        "filing": None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    args = parser.parse_args(argv)
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    output = Path(args.output) if args.output else DEFAULT_OUTPUT
    filers = list(FILERS)

    # The frozen 20-title fixture, copied verbatim — the 17.3
    # output carries all 30 titles (20 frozen + 10 new).
    previous = json.loads(
        PREVIOUS_FIXTURE.read_text(encoding="utf-8"))["filers"]
    if len(previous) != 20:
        print(f"FAIL: {PREVIOUS_FIXTURE} carries "
              f"{len(previous)} titles, expected 20 — refusing "
              f"to build the 30-title fixture from it")
        return 1

    records = []
    for filer in filers:
        for quarter in TARGET_QUARTERS:
            record = _fetch_quarter(filer, quarter, user_agent)
            records.append(record)
            if record["status"] == "extracted":
                print(f"{record['ticker']} {quarter}: "
                      f"[{record['span_start']}:"
                      f"{record['span_end']}] "
                      f"{record['title']!r}")
            else:
                print(f"{record['ticker']} {quarter}: UNKNOWN — "
                      f"{record['reason']}")

    n_extracted = sum(1 for r in records
                      if r["status"] == "extracted")
    print(f"new cells extracted: {n_extracted}/10 "
          f"(win condition: at least 8, or the shortfall is "
          f"published with the exact reasons)")

    # Combine: frozen 20 first, then the 10 new cells, ordered
    # per filer newest quarter first (Q3 2026 .. Q2 2025).
    combined = list(previous) + records
    order = {q: i for i, q in enumerate(ALL_QUARTERS)}
    combined.sort(key=lambda r: (
        [f["ticker"] for f in filers].index(r["ticker"]),
        order[r["quarter"]]))
    if len(combined) != 30:
        print(f"FAIL: combined fixture carries {len(combined)} "
              f"titles, expected 30")
        return 1

    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload = {
        "as_of_by_ticker": {f["ticker"]: f["as_of"]
                            for f in filers},
        "fetched": fetched,
        "source": "EDGAR Archives (www.sec.gov), fetched "
                  f"{fetched}; exhibit plain text via "
                  "toolkit.guidance.html_to_text + normalize_text; "
                  "contact email addresses redacted at record time "
                  "([email redacted] — the secrets gate forbids "
                  "email addresses in the tree); spans are offsets "
                  "into the fetched exhibit text, verified at "
                  "fetch time (title == "
                  "exhibit_text[span_start:span_end])",
        "rule": "protocol §17.3 (same selection and earnings "
                "test as §15.2): the 20 titles from "
                "exhibit-titles-2026-12-06.json are copied verbatim "
                "and the 10 new (filer, quarter) cells for Q3 2025 "
                "and Q2 2025 are fetched the same way. "
                "protocol §15.2: strip the EDGAR header (drop "
                "everything up to and including the last '99.N' "
                "within the first 250 characters); the title runs "
                "to the first ' - ' within the next 600 characters, "
                "or the first 600 characters when no ' - ' occurs; "
                "leading/trailing whitespace stripped, span "
                "narrowed to the stripped title",
        "filers": combined,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                      + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
