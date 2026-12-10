"""Fetch the most recent annual filing per non-Toyota filer live
from EDGAR and freeze each MD&A section — Round 20, PR 20.1
(protocol §20.1).

Targets (fixed selection rule — the walk, not the date): the MOST
RECENT annual filing as of the build date for each of AAPL 10-K
(CIK 320193), MSFT 10-K (CIK 789019), ASML 20-F (CIK 937966),
SAP 20-F (CIK 1000184). Discovery is mechanical: the filer's
submissions index (``https://data.sec.gov/submissions/CIK{cik}.json``)
gives the most recent 10-K / 20-F accession; the primary document
is fetched from the EDGAR Archives. No older annual filing is read
if the most recent fails, and no other filing type is substituted.
If a live fetch fails at build time for a filer, that filer is
UNKNOWN per the 17.3 precedent and the survey continues over the
rest — no substitute filing, no cached copy from elsewhere. The
frozen fixture is the surveyed text — the survey never re-fetches.

MD&A extraction (fixed, mechanical — with two build-time findings
recorded here, because the protocol's wording assumes facts the
real filings do not have):

1. Curly apostrophes. The protocol says the markers are matched
   "after that normalisation", parenthetically claiming
   ``normalize_text`` "maps curly apostrophes to straight". It
   does not: verified at build time,
   ``normalize_text("MANAGEMENT\\u2019S")`` keeps the curly
   apostrophe, and the flattened 10-K text carries the Item 7
   heading as "MANAGEMENT\\u2019S". So the matcher maps U+2019 /
   U+2018 to a straight apostrophe on BOTH the marker and the
   text for SEARCH ONLY. The frozen text is the unmodified 13.3
   flattening (``html_to_text`` + ``redact_contact_emails`` +
   ``normalize_text``), spans are offsets into that stored text,
   and the recorded matched strings are exact substrings of it.
2. "First occurrence" is not the section. The protocol says the
   markers are matched "first occurrence", written as if each
   marker were unique in the filing. It is not: in the real
   filings each marker occurs 1-8 times — Table of Contents
   entries, in-text cross-references ("see Part II, Item 7,
   \\u201cManagement\\u2019s Discussion ...\\u201d"), and for
   ASML a back-of-document index. The literal first occurrence
   is the Table of Contents for both 10-Ks and for SAP, and the
   back index for ASML — a TOC/index slice is NOT the MD&A
   section, which the protocol's governing rule requires ("the
   surveyed text is the MD&A section ONLY"). So the extraction
   takes the SECTION-HEADING occurrence: the marker occurrence
   whose following text begins with body prose. Mechanically,
   after the marker, strip whitespace (and U+200B, which SAP's
   filing carries): the occurrence is a heading unless the next
   character is a digit (TOC page number, e.g. "24 Item 7A"),
   a closing quote / paren / comma / period / dash (a
   cross-reference, e.g. "\\u201d" or " - Operating Results"),
   or a single capital letter followed by "." (an index
   subsection label, e.g. "A. Operating Results"). The end is
   the first heading occurrence of the end marker AFTER the
   chosen start. Every occurrence and its classification is
   recorded in the fixture, so the choice is auditable — the
   rule looks only at the text around the marker, never at the
   survey outcome. If no heading occurrence of the start exists,
   or none of the end after the start, that filer is UNKNOWN
   with the exact reason (the protocol's own fallback: "If the
   start marker is absent, or the end marker is absent, that
   filer is UNKNOWN") — "absent" here means absent as a section
   heading, which is what the marker denotes. Two filers land
   there at build time, with the exact reasons in their
   fixtures: MSFT's real Item 7A heading is letter-spaced in
   the flattened text ("QUANTITAT IVE"), so the fixed end marker
   matches only the TOC line and a cross-reference, never the
   heading; ASML's Item 5 title occurs exactly once in the
   whole filing, in the back index, so no section-heading
   occurrence exists at all.

3. Punctuated headings (finding 7, Round 23.2, protocol
   §23.2). The 21.1 survey left JPM and PG UNKNOWN for the
   same mechanical defect: the real section heading is
   punctuated with a period, which finding 2's rule reads as
   a cross-reference mention. The pre-registered decision
   rule (§23.2) says a punctuated occurrence counts as a
   heading iff the punctuation is immediately followed by a
   line break and the next non-blank line is body prose
   belonging to that section. That condition can never fire
   on the frozen text: ``html_to_text`` collapses every
   whitespace run to one space, so the flattened text
   carries NO line breaks at all (verified live 2026-12-10:
   0 "\\n" in the JPM, PG and MSFT filings). The rule
   implemented here (``_classify_after_terminator``) is its
   faithful flattened-text equivalent: look past the
   heading-terminating punctuation ("." or the closing quote
   U+201D) and the whitespace after it, and classify by what
   follows — a digit is a TOC page number, a parenthesised
   citation or a lower-case continuation is a cross-reference,
   an index subsection label is a label, and a capital-letter
   sentence is body prose. A comma, opening paren or dash
   after a marker is a mid-sentence continuation, never a
   heading terminator, so only "." and U+201D are looked
   past. Diagnosis, recorded live 2026-12-10 before the fix
   was written (exact characters following the punctuation,
   from the re-fetched filings): PG's Item 7 heading is
   followed by ". Forward-Looking Statements Certain
   statements in this report, ..." (genuine heading: the
   first MD&A subsection title + its body prose) and PG's
   Item 7A entry by ". The information required by this item
   is incorporated by reference to the section entitled
   Other Information in the MD&A ..." (the genuine Item 7A
   boundary); JPM's Item 7A entry is followed by ". Refer
   to the Market Risk Management section ..." and JPM's Item
   7 listing entry by ". Management's discussion and
   analysis ..., entitled ... , appears on pages 46-160.";
   MSFT's end-marker occurrence is followed by "\\u201d
   (Part II, Item 7A of this Form 10-K)" — a citation, not
   a heading (its real Item 7A heading is letter-spaced,
   "QUANTITAT IVE", at offset 226962). Two consequences the
   diagnosis forced, recorded not repaired: (a) JPM's
   supposed start heading (span 243110-243195, read as a
   heading by finding 2's rule) is an Item 1 cross-reference
   sentence ("... is provided in the Management's discussion
   and analysis ... section of this Form 10-K ... under the
   heading "Business Segment & Corporate Results," which
   begins on page 46 ..."), and the real MD&A heading is
   ABSENT from the flattened text — the MD&A body opens on
   page 46 with the running header "46 JPMorgan Chase &
   Co./2025 Form 10-K" followed directly by "EXECUTIVE
   OVERVIEW", no Item 7 title line printed there — so no
   end-marker occurrence exists after the true MD&A start
   either (all three precede it); the fixed rule attempts a
   JPM freeze (243110-397253) and the 21.1 mechanical
   verification rejects it (a second heading occurrence of
   the start marker, at 396856, strictly inside the span),
   so JPM stays UNKNOWN with the corrected reason — the
   §23.2 win condition is met for PG only, not for JPM, and
   forcing JPM would survey non-MD&A text (the finding-6
   failure mode). (b) The rule is applied mechanically to
   every occurrence of every filer, never tuned per filer:
   verified live over all 12 filings, no previously-surveyed
   filer's span changes (AAPL, SAP, NVDA, AMZN, GOOGL, META
   identical spans) and MSFT/ASML/JNJ/XOM keep their
   verdicts.

Flattening is the same as 13.3. The frozen fixture carries
filing provenance (form, accession, document, filed, url), the
MD&A marker strings used, every marker occurrence with its
classification, and the 13.3 prose guidance parse on the MD&A
text (``guidance_for_record`` — carried as context for the
survey's prose-figures evidence column, never a detector
input; its reason wording is the 13.3 earnings-exhibit template
carried verbatim).

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_20_1.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if any live fetch fails (fixtures for
the filers that did fetch are still written); exit 0 otherwise.
A filer UNKNOWN by markers still gets its fixture written.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-08"

# Fixed targets (protocol §20.1): most recent annual filing as of
# the build date, per filer. The form is fixed; the accession /
# filed date / document come from the submissions index at run
# time (mechanical discovery, no substitution).
TARGETS = (
    {"ticker": "AAPL", "cik": 320193, "form": "10-K"},
    {"ticker": "MSFT", "cik": 789019, "form": "10-K"},
    {"ticker": "ASML", "cik": 937966, "form": "20-F"},
    {"ticker": "SAP", "cik": 1000184, "form": "20-F"},
)

# Fixed MD&A markers (protocol §20.1), as written in the
# protocol (straight apostrophe in the 10-K start marker).
MARKERS = {
    "10-K": (
        ("MANAGEMENT'S DISCUSSION AND ANALYSIS OF FINANCIAL "
         "CONDITION AND RESULTS OF OPERATIONS"),
        "QUANTITATIVE AND QUALITATIVE DISCLOSURES ABOUT MARKET RISK",
    ),
    "20-F": (
        "OPERATING AND FINANCIAL REVIEW AND PROSPECTS",
        "DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES",
    ),
}

# Characters that, immediately after a marker (whitespace
# stripped), mark the occurrence as a non-heading mention:
# a digit is a TOC page number; a closing quote / paren /
# comma / period / dash is a cross-reference continuation.
_NON_HEADING_FIRST_CHARS = set("0123456789\u201d\"')]},.,-"
                              "\u2013\u2014(")
_INDEX_LABEL_RE = re.compile(r"^[A-Z]\.")

# Punctuation that can TERMINATE a section heading instead of
# continuing a cross-reference (finding 7, Round 23.2): a
# period — PG and JPM punctuate the real section heading with
# one — and the closing curly quote that ends a quoted title
# (MSFT's end-marker occurrence, protocol §23.2). A comma, an
# opening paren or a dash after a marker is a mid-sentence
# continuation, never a heading terminator, so only these two
# are looked past; every other punctuation first-character
# keeps the immediate-mention behaviour above.
_HEADING_TERMINATORS = (".", "\u201d")


def _search_text(text):
    """Text as searched for markers: curly apostrophes mapped to
    straight (see module docstring, finding 1). Same length as
    ``text``, so search offsets are offsets into the stored
    text."""
    return text.replace("\u2019", "'").replace("\u2018", "'")


def _classify_after(text, end):
    """Classify a marker occurrence by what follows it.

    Returns (is_heading, reason). The occurrence is a section
    heading unless the text after it (whitespace and U+200B
    stripped) begins with a TOC page number, a cross-reference
    continuation, or an index subsection label (see module
    docstring, finding 2). A heading-terminating punctuation
    mark (finding 7: "." or the closing quote U+201D) is
    looked past: the occurrence is a heading iff what follows
    the punctuation is body prose — a capital-letter sentence
    — and a mention iff what follows is a page number, a
    parenthesised citation, a lower-case continuation, or an
    index subsection label.
    """
    rest = text[end:].lstrip(" \t\r\n\u200b")
    if not rest:
        return False, "marker at end of text, nothing follows it"
    first = rest[0]
    if first in _NON_HEADING_FIRST_CHARS:
        if first.isdigit():
            return False, ("followed by a page number "
                           "(table-of-contents entry)")
        if first in _HEADING_TERMINATORS:
            return _classify_after_terminator(rest, first)
        return False, ("followed by "
                       f"{first!r} (cross-reference mention)")
    if _INDEX_LABEL_RE.match(rest):
        return False, ("followed by an index subsection label "
                       f"({rest[:2]!r})")
    return True, "followed by body prose"


def _classify_after_terminator(rest, first):
    """Classify a marker occurrence whose first following
    character is a heading-terminating punctuation mark
    (finding 7): look past the punctuation and the whitespace
    after it, and classify by what follows. ``rest`` is the
    text after the marker with leading whitespace stripped;
    ``first`` is ``rest[0]`` ("." or U+201D)."""
    after = rest[1:].lstrip(" \t\r\n\u200b")
    if not after:
        return False, (f"followed by {first!r} and nothing else "
                       "(cross-reference mention)")
    nxt = after[0]
    if nxt.isdigit():
        return False, (f"followed by {first!r} and a page number "
                       "(table-of-contents entry)")
    if _INDEX_LABEL_RE.match(after):
        return False, (f"followed by {first!r} and an index "
                       f"subsection label ({after[:2]!r})")
    if nxt == "(":
        return False, (f"followed by {first!r} and a "
                       "parenthesised citation "
                       "(cross-reference mention)")
    if nxt.islower():
        return False, (f"followed by {first!r} and a lower-case "
                       "continuation (cross-reference mention)")
    if nxt.isupper():
        return True, (f"followed by {first!r} and body prose")
    return False, (f"followed by {first!r} and {nxt!r} "
                   "(cross-reference mention)")


def _occurrences(text, marker):
    """Every occurrence of ``marker`` (case-insensitive, curly
    apostrophes mapped for search) with its classification."""
    hay = _search_text(text).lower()
    needle = _search_text(marker).lower()
    found = []
    start = hay.find(needle)
    while start != -1:
        end = start + len(needle)
        is_heading, reason = _classify_after(text, end)
        found.append({
            "span_start": start,
            "span_end": end,
            "matched": text[start:end],
            "classification": "heading" if is_heading else "mention",
            "reason": reason,
        })
        start = hay.find(needle, end)
    return found


def extract_mda(text, form):
    """Extract the MD&A section from flattened filing ``text``.

    Returns (mda_text_or_None, mda_record). The section runs
    from the first heading occurrence of the start marker to the
    first heading occurrence of the end marker after it. If no
    heading occurrence of the start exists, or none of the end
    after the start, the filer is UNKNOWN with the exact reason.
    """
    start_marker, end_marker = MARKERS[form]
    start_occs = _occurrences(text, start_marker)
    end_occs = _occurrences(text, end_marker)
    start_headings = [o for o in start_occs
                      if o["classification"] == "heading"]
    record = {
        "start_marker": start_marker,
        "end_marker": end_marker,
        "start_occurrences": start_occs,
        "end_occurrences": end_occs,
        "start_span": None,
        "end_span": None,
        "start_marker_matched": None,
        "end_marker_matched": None,
    }
    if not start_headings:
        if not start_occs:
            reason = (f"start marker {start_marker!r} absent from "
                      "the flattened filing text")
        else:
            reason = (f"start marker {start_marker!r} occurs "
                      f"{len(start_occs)} time(s) but never as a "
                      "section heading (every occurrence is a "
                      "table-of-contents / index / cross-reference "
                      "mention); the MD&A section heading is "
                      "absent in the flattened text")
        record.update({"status": "unknown", "reason": reason,
                       "mda_chars": 0})
        return None, record
    start = start_headings[0]
    end_headings = [o for o in end_occs
                    if o["classification"] == "heading"
                    and o["span_start"] > start["span_start"]]
    if not end_headings:
        if not end_occs:
            reason = (f"end marker {end_marker!r} absent from the "
                      "flattened filing text")
        else:
            reason = (f"end marker {end_marker!r} occurs "
                      f"{len(end_occs)} time(s) but never as a "
                      "section heading after the MD&A start "
                      "(every occurrence is a table-of-contents / "
                      "cross-reference mention); the next section's "
                      "heading is absent in the flattened text")
        record.update({"status": "unknown", "reason": reason,
                       "mda_chars": 0,
                       "start_span": [start["span_start"],
                                      start["span_end"]],
                       "start_marker_matched": start["matched"]})
        return None, record
    end = end_headings[0]
    mda_text = text[start["span_start"]:end["span_start"]]
    record.update({
        "status": "frozen",
        "reason": (f"MD&A section frozen: from the Item "
                   f"{'7' if form == '10-K' else '5'} heading to "
                   f"the Item "
                   f"{'7A' if form == '10-K' else '6'} heading"),
        "start_span": [start["span_start"], start["span_end"]],
        "end_span": [end["span_start"], end["span_end"]],
        "start_marker_matched": start["matched"],
        "end_marker_matched": end["matched"],
        "mda_chars": len(mda_text),
    })
    return mda_text, record


def _most_recent(submissions, form):
    """Most recent filing of ``form`` in a submissions index
    (the recent arrays are newest-first)."""
    recent = submissions["filings"]["recent"]
    for i, f in enumerate(recent["form"]):
        if f == form:
            return {
                "accession_number": recent["accessionNumber"][i],
                "filed": recent["filingDate"][i],
                "document": recent["primaryDocument"][i],
            }
    return None


def fetch_filer(target, user_agent):
    """Fetch one filer's most recent annual filing and extract
    its MD&A. Returns (record, error_or_None)."""
    ticker, cik, form = (target["ticker"], target["cik"],
                         target["form"])
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    filing = _most_recent(submissions, form)
    if filing is None:
        return None, (f"{ticker}: no {form} in the submissions "
                      "index")
    accession_nodash = filing["accession_number"].replace("-", "")
    url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
           f"{accession_nodash}/{filing['document']}")
    html = edgar._get_text(url, user_agent=user_agent)
    text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))
    mda_text, mda_record = extract_mda(text, form)
    filing_record = {
        "form": form,
        "accession_number": filing["accession_number"],
        "document": filing["document"],
        "filed": filing["filed"],
        "url": url,
    }
    record = {
        "ticker": ticker,
        "as_of": AS_OF,
        "filing": filing_record,
        "mda": mda_record,
        "mda_text": mda_text,
        "guidance": (guidance_mod.guidance_for_record(
            {"exhibit_text": mda_text, "filing": filing_record})
            if mda_text is not None else None),
    }
    return record, None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=None,
                        help="directory for the frozen fixtures "
                        "(default: examples/)")
    args = parser.parse_args(argv)
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    out_dir = (Path(args.output_dir) if args.output_dir
               else ROOT / "examples")
    out_dir.mkdir(parents=True, exist_ok=True)
    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    failures = []
    for target in TARGETS:
        ticker = target["ticker"]
        try:
            record, error = fetch_filer(target, user_agent)
        except Exception as exc:  # noqa: BLE001 — fetch failure
            # is the documented-failure path: UNKNOWN, no
            # substitute, survey continues over the rest.
            print(f"FAIL: live fetch for {ticker} failed: {exc}")
            failures.append(ticker)
            continue
        if error is not None:
            print(f"FAIL: {error}")
            failures.append(ticker)
            continue
        output = (out_dir / f"annual-mda-{ticker.lower()}-"
                  f"{AS_OF}.json")
        payload = {
            "as_of": AS_OF,
            "source": ("EDGAR Archives (www.sec.gov), fetched "
                       f"{fetched}; most recent "
                       f"{target['form']} per the submissions "
                       "index; MD&A section only, plain text via "
                       "toolkit.guidance.html_to_text + "
                       "redact_contact_emails + normalize_text; "
                       "contact email addresses redacted at record "
                       "time ([email redacted] — the secrets gate "
                       "forbids email addresses in the tree); spans "
                       "are offsets into the stored mda_text"),
            "filers": [record],
        }
        output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                          + "\n", encoding="utf-8")
        mda = record["mda"]
        if mda["status"] == "frozen":
            print(f"{ticker}: {target['form']} "
                  f"{record['filing']['filed']} "
                  f"({record['filing']['accession_number']}, "
                  f"{record['filing']['document']}) -> MD&A frozen, "
                  f"{mda['mda_chars']} chars, "
                  f"{len(record['guidance'].get('figures', []))} "
                  f"prose guidance figure(s)")
        else:
            print(f"{ticker}: {target['form']} "
                  f"{record['filing']['filed']} "
                  f"({record['filing']['accession_number']}, "
                  f"{record['filing']['document']}) -> UNKNOWN: "
                  f"{mda['reason']}")
        print(f"  wrote {output}")
    if failures:
        print(f"FAIL: live fetch failed for: "
              f"{', '.join(failures)} (no fixture written for "
              "those filers; the survey records them UNKNOWN)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
