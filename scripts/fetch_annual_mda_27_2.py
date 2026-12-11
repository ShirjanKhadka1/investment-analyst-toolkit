"""Freeze the Honda Motor (HMC) MD&A section — Round 27, PR 27.2
(protocol §27.2).

Guidance remains Toyota-only. With the Round 27 audit
correction, the scope before this exhibit is 14 filers
including Toyota: 9 annual MD&As surveyed (AAPL, MSFT, SAP,
AMZN, GOOGL, META, NVDA, PG, NFLX), 4 annual exhibits
UNKNOWN (ASML, JNJ, JPM, XOM), and the Toyota control — not
the 15 earlier Round 26 material stated. The next gain is a
new exhibit named before inspection. The filer is named in
the protocol BEFORE any inspection of its MD&A content:
Honda Motor Co., Ltd. (HMC) — a Japanese annual filer in the
same disclosure tradition as Toyota, not yet surveyed, whose
annual filing is expected to be a Form 20-F. No claim is made
that its MD&A contains a forecast table; that is what the
survey tests. No substitute filer may be chosen after
inspection for any reason, including an UNKNOWN freeze or a
negative survey. Pre-registration is provable: the protocol
commit predates this script.

Resolution (EDGAR submissions index only, no MD&A content
inspected): ticker HMC resolves to CIK 715153 (HONDA MOTOR
CO LTD); the most recent annual filing in the submissions
index at build time is Form 20-F, filed 2026-06-18,
accession 0001193125-26-274991, document d116494d20f.htm.
The fetch below re-derives the most recent annual filing
(Form 20-F or 10-K, the forms with established markers) from
the submissions index mechanically and records the form
found; it does not switch filer. No accession is pinned in
code — a different document appearing later is a new build's
problem, not this freeze's.

Freeze procedure (established, pre-registered): the
flattened classifier first; if it fails, the HTML reader
(provenance method, ``toolkit/html_headings.py`` via
``scripts/fetch_annual_mda_24_2.py``); if both fail, HMC is
UNKNOWN with the exact reason recorded. Established 20-F
markers are start ``OPERATING AND FINANCIAL REVIEW AND
PROSPECTS`` and end ``DIRECTORS, SENIOR MANAGEMENT AND
EMPLOYEES``; established 10-K markers are the standard Item 7
and Item 7A headings. No Item 8 substitution. A span is
frozen ONLY if ``verify_frozen_span`` passes for it. A span
the verifier rejects is NOT frozen — the filer stays UNKNOWN
with the reason recorded.

The diagnosis (start/end markers, offsets, which method
froze the span) is recorded in the fixture's ``mda`` field
BEFORE the freeze is used — the survey and the body read read
the frozen fixture, never the live filing.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_27_2.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if the live fetch fails; exit 0
otherwise. A filer UNKNOWN by markers still gets its fixture
written.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-11"

# Fixed target (protocol §27.2): Honda Motor Co., Ltd., named
# in the protocol before any inspection of its MD&A content.
# Ticker/CIK/form resolved from the EDGAR submissions index
# only (see module docstring): HMC, CIK 715153, Form 20-F
# expected and found.
TARGET = {"ticker": "HMC", "cik": 715153, "form": "20-F"}

# Annual forms with established MD&A markers, in the order
# they are recognised in the submissions index (the index
# itself is newest-first, so the first of these encountered
# is the most recent annual filing).
ANNUAL_FORMS = ("20-F", "10-K")

# Item labels per form, for the recorded reasons.
_ITEM_LABELS = {
    "20-F": ("Item 5", "Item 6"),
    "10-K": ("Item 7", "Item 7A"),
}


def _most_recent_annual(submissions):
    """Most recent annual filing (20-F or 10-K) in a
    submissions index (the recent arrays are newest-first).
    Returns the filing dict including the form found, or
    None."""
    recent = submissions["filings"]["recent"]
    for i, form in enumerate(recent["form"]):
        if form in ANNUAL_FORMS:
            return {
                "form": form,
                "accession_number": recent["accessionNumber"][i],
                "filed": recent["filingDate"][i],
                "document": recent["primaryDocument"][i],
            }
    return None


def _html_occurrence(text, heading, source_note):
    """An ``mda_record`` occurrence entry for an HTML-structure
    heading, in the flattened classifier's shape, so
    ``verify_frozen_span`` can check it."""
    flat_span = heading["flat_span"]
    return {
        "span_start": flat_span[0],
        "span_end": flat_span[1],
        "matched": text[flat_span[0]:flat_span[1]],
        "classification": "heading",
        "reason": source_note,
        "source": "html_structure",
        "html_block": {
            "tag": heading["block_tag"],
            "id": heading["block_id"],
            "block_index": heading["block_index"],
            "html_offset": heading["html_offset"],
            "block_text": heading["block_text"],
        },
    }


def freeze_from_html(text, mda_record, html, form="20-F"):
    """Complete HMC's freeze with the HTML-structure reader.

    The flattened classifier failed (no start heading, no end
    heading after the start, or the verifier rejected its
    span). The HTML reader locates BOTH markers in HTML
    structure (``fetch_24_2.locate_html_heading`` — provenance
    mapping, never text alone) and the span is built from
    them: the start heading's flat span to the end heading's
    flat span. Either marker missing in HTML leaves the filer
    UNKNOWN with the reason recorded; an end heading at or
    before the start does the same. A span is frozen ONLY if
    ``verify_frozen_span`` passes for it. Returns
    (mda_text_or_None, mda_record, html_diagnosis).
    """
    start_marker = fetch_20_1.MARKERS[form][0]
    end_marker = fetch_20_1.MARKERS[form][1]
    start_label, end_label = _ITEM_LABELS[form]
    start_heading, start_diagnosis = fetch_24_2.locate_html_heading(
        html, text, start_marker)
    end_heading, end_diagnosis = fetch_24_2.locate_html_heading(
        html, text, end_marker)
    html_diagnosis = {
        "start": {
            "source": "html_structure",
            "diagnosis": start_diagnosis,
            "heading": start_heading,
        },
        "end": {
            "source": "html_structure",
            "diagnosis": end_diagnosis,
            "heading": end_heading,
        },
    }
    flat_reason = mda_record.get("reason", "")
    if start_heading is None:
        mda_record["html"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"HTML structure: the {start_label} start marker "
                "has no section-heading occurrence in the HTML "
                "structure either (flattened classifier: "
                f"{flat_reason}); no span is frozen and no "
                "Item 8 substitution is made (not "
                "pre-registered); the filer stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    if end_heading is None:
        mda_record["html"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"HTML structure: the {start_label} start heading "
                "IS located in the HTML structure "
                f"(flat {start_heading['flat_span'][0]}-"
                f"{start_heading['flat_span'][1]}) but the "
                f"{end_label} end marker has no section-heading "
                "occurrence after it in any representation "
                f"(flattened classifier: {flat_reason}); no "
                "end boundary exists for a frozen span — no "
                "span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    start_span = start_heading["flat_span"]
    end_span = end_heading["flat_span"]
    if end_span[0] <= start_span[0]:
        mda_record["html"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"HTML structure: the {end_label} end heading "
                f"(flat {end_span[0]}-{end_span[1]}) lies at "
                f"or before the {start_label} start heading "
                f"(flat {start_span[0]}-{start_span[1]}), so "
                "no span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    start_note = (
        "HTML structure: "
        f"<{start_heading['block_tag']} id="
        f"\"{start_heading['block_id']}\"> heading block; "
        "flat span by HTML position (provenance), verified "
        "against the block text")
    end_note = (
        "HTML structure: "
        f"<{end_heading['block_tag']} id="
        f"\"{end_heading['block_id']}\"> heading block; "
        "flat span by HTML position (provenance), verified "
        "against the block text")
    mda_record["start_occurrences"].append(
        _html_occurrence(text, start_heading, start_note))
    mda_record["end_occurrences"].append(
        _html_occurrence(text, end_heading, end_note))
    mda_record.update({
        "status": "frozen",
        "reason": (f"MD&A section frozen: from the {start_label} "
                   "heading (HTML structure: "
                   f"<{start_heading['block_tag']} id="
                   f"\"{start_heading['block_id']}\">) to the "
                   f"{end_label} heading (HTML structure: "
                   f"<{end_heading['block_tag']} id="
                   f"\"{end_heading['block_id']}\">)"),
        "start_span": [start_span[0], start_span[1]],
        "end_span": [end_span[0], end_span[1]],
        "start_marker_matched": text[start_span[0]:start_span[1]],
        "end_marker_matched": text[end_span[0]:end_span[1]],
        "mda_chars": end_span[0] - start_span[0],
        "html": html_diagnosis,
    })
    mda_text = text[start_span[0]:end_span[0]]
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    return mda_text, mda_record, html_diagnosis


def fetch_filer(target, user_agent):
    """Fetch HMC's most recent annual filing and extract its
    MD&A with the flattened classifier first, then the
    HTML-structure reader. The form is the form found in the
    submissions index (20-F expected); the filer never
    switches. Returns (record, error_or_None)."""
    ticker, cik = target["ticker"], target["cik"]
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    filing = _most_recent_annual(submissions)
    if filing is None:
        return None, (f"{ticker}: no annual filing "
                      f"({'/'.join(ANNUAL_FORMS)}) in the "
                      "submissions index")
    form = filing["form"]
    accession_nodash = filing["accession_number"].replace("-", "")
    url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
           f"{accession_nodash}/{filing['document']}")
    html = edgar._get_text(url, user_agent=user_agent)
    text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))
    mda_text, mda_record = fetch_20_1.extract_mda(text, form)
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    method = "flattened classifier"
    if mda_record["status"] != "frozen":
        mda_text, mda_record, _ = freeze_from_html(
            text, mda_record, html, form=form)
        method = ("html_structure" if mda_record["status"]
                  == "frozen" else "unknown")
    mda_record["freeze_method"] = method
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
    try:
        record, error = fetch_filer(TARGET, user_agent)
    except Exception as exc:  # noqa: BLE001 — fetch failure
        # is the documented-failure path: UNKNOWN, no
        # substitute, survey continues over the rest.
        print(f"FAIL: live fetch for HMC failed: {exc}")
        return 1
    if error is not None:
        print(f"FAIL: {error}")
        return 1
    output = (out_dir / f"annual-mda-hmc-{AS_OF}.json")
    payload = {
        "as_of": AS_OF,
        "source": ("EDGAR Archives (www.sec.gov), fetched "
                   f"{fetched}; most recent annual filing "
                   f"({record['filing']['form']}) per the "
                   "submissions index; MD&A section only, "
                   "plain text via "
                   "toolkit.guidance.html_to_text + "
                   "redact_contact_emails + normalize_text; "
                   "headings located by the flattened "
                   "classifier first, then in HTML structure "
                   "via toolkit.html_headings (stdlib "
                   "html.parser; inline tags joined without "
                   "separator) and mapped to flattened-text "
                   "offsets by whitespace-insensitive search; "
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
        print(f"HMC: {record['filing']['form']} "
              f"{record['filing']['filed']} "
              f"({record['filing']['accession_number']}, "
              f"{record['filing']['document']}) -> MD&A frozen, "
              f"{mda['mda_chars']} chars, "
              f"{len(record['guidance'].get('figures', []))} "
              f"prose guidance figure(s), "
              f"method: {mda.get('freeze_method')}")
    else:
        print(f"HMC: {record['filing']['form']} "
              f"{record['filing']['filed']} "
              f"({record['filing']['accession_number']}, "
              f"{record['filing']['document']}) -> UNKNOWN: "
              f"{mda['reason']}")
    print(f"  wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
