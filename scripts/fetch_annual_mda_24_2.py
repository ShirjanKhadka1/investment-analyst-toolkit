"""Re-freeze the JPM and MSFT MD&A sections with the HTML-structure
heading reader — Round 24, PR 24.2 (protocol §24.2).

The 20.1 flattened-text classifier leaves JPM and MSFT UNKNOWN
for defects the flattening itself causes (finding 7's sequel,
recorded live 2026-12-10 — see ``toolkit/html_headings.py``):
MSFT's real Item 7A heading is split across two ``<span>``
elements, so the flattened text reads "QUALITAT IVE" and the
fixed end marker never matches the heading; JPM's real MD&A
heading is not the Item 7 marker at all — the body carries
the short-form bold title "Management's discussion and
analysis", and the full marker occurs only as a Table of
Contents entry, an Item 1 cross-reference, and the Part II
Item 7 pointer. This script reads the HTML STRUCTURE
(``toolkit/html_headings.py``, stdlib ``html.parser`` only —
no new core dependency) beside the existing classifier, which
is NOT weakened or re-tuned: the flattened classifier runs
first, unchanged, and the HTML reader only supplies a
heading the flattened text cannot see.

Diagnosis outcome (recorded live 2026-12-10, before the fix
was written — the numbers are from the filings re-fetched
live that day):

- MSFT converts. Its Item 7A heading is ``<p
  id="item_7a_quantitative_qualitative_disclos">`` at HTML
  offset 1661570 (block 1301 of 5420); joining its two child
  ``<span>`` elements without a separator recovers the end
  marker whole, and it maps to flattened span (226962,
  227030) — the marker proper (226971, 227030) — by HTML
  POSITION (provenance: the flattened characters whose HTML
  offsets fall in the ``<p>``'s range), verified against the
  block text — text alone cannot locate it (the block text
  also matches the Table of Contents entry, "Item 7A.
  Quantitative and Qualitative Disclosures About Market Risk
  49"). The Table of Contents occurrence is ``<a
  href="#item_7a_quantitative_qualitative_disclos">`` — the
  link points at this element. The flattened classifier
  already found MSFT's Item 7 start (175712-175797), so the
  frozen span is 175712-226971 (51,259 chars) and
  ``verify_frozen_span`` passes (no second start heading
  inside it). MSFT is surveyed; the survey re-run stays
  NEGATIVE.
- JPM does NOT convert. Its MD&A heading IS located in the
  HTML — the short-form bold title block at HTML offset
  2059314 (block 1911 of 26657), previous block the page
  number "45", next block the intro paragraph, mapping to
  flattened span (434084, 434120) by HTML position
  (provenance), verified against the block text (the title
  text recurs as the running header on every MD&A page, so
  text alone cannot locate it) — but the
  end marker is absent after the true MD&A start in EVERY
  representation: a whitespace-insensitive search over the
  whole flattened filing finds it only at 239254, 397253,
  397434, all before 434084. Item 7A is satisfied by the
  MARKET RISK MANAGEMENT subsection inside the MD&A, so JPM
  has no end boundary under the fixed markers and stays
  UNKNOWN with that corrected reason. No Item 8 substitution
  is made: it is not pre-registered, and it would be tuning
  the extraction to force a conversion.

Both filings are the SAME filings the 20.1/21.1 fixtures
froze — the accession numbers are verified here against
those fixtures before any file is written, and a different
document STOPS the run (exit 1, no fixture written for
that filer): JPM 0001628280-26-008131, MSFT
0001193125-26-323660. No other filer is re-frozen; the
existing fixtures are untouched — the new fixtures are
dated 2026-12-11 and ADD to the tree (2026-12-10 is taken
by the 23.2 JPM re-freeze).

A span is frozen ONLY if ``verify_frozen_span`` passes for
it. A span the verifier rejects is NOT frozen — the filer
stays UNKNOWN with the corrected reason recorded.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_24_2.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if a live fetch fails or an
accession does not match the frozen fixture (fixtures for the
filers that did freeze are still written); exit 0 otherwise.
A filer UNKNOWN by markers still gets its fixture written.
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
from toolkit import edgar
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-11"

# Fixed targets (protocol §24.2): the same two filers the
# flattened classifier leaves UNKNOWN on HTML-structure
# defects, and the SAME filings — the accession numbers below
# are the frozen fixtures' accessions, verified live before
# any fixture is written.
TARGETS = (
    {"ticker": "JPM", "cik": 19617, "form": "10-K",
     "accession_number": "0001628280-26-008131"},
    {"ticker": "MSFT", "cik": 789019, "form": "10-K",
     "accession_number": "0001193125-26-323660"},
)

# JPM's MD&A title in HTML structure: the short-form bold
# title block. The full Item 7 marker never occurs as a body
# heading, so the title is identified structurally: a block
# whose text is exactly this title AND whose next block is
# the MD&A intro paragraph (it starts "The following is "
# and carries '("MD&A")'). The running headers carry the
# same title text but are followed by section headings, so
# they never satisfy the second half.
JPM_TITLE = ("Management\u2019s discussion and analysis")
JPM_INTRO_START = "The following is "
JPM_INTRO_MARK = "(\u201cMD&A\u201d)"


def classify_html_occurrence(block, occurrence, next_block=None):
    """Classify one HTML-structure marker occurrence.

    Returns (is_heading, reason). An occurrence inside an
    ``<a>`` element is a Table of Contents link or a
    cross-reference link — a mention, whatever follows it.
    Otherwise the marker is classified by what follows it
    with the existing flattened-text rules
    (``fetch_20_1._classify_after``) — EXCEPT that a marker
    ending its block is a title line: a section heading IS
    its block (MSFT's Item 7A ``<p>`` holds nothing but the
    heading), where the flattened rule's "nothing follows
    it" is a mention because flattened text has no blocks.
    When the marker ends its block — or ends it with only a
    bare heading terminator ("." or U+201D, as in PG's
    heading blocks) — what follows it is the NEXT block's
    text: a next block starting with an index subsection
    label ("A. Operating Results") or a page number is the
    back index, not a section heading, while a next block of
    body prose ("Forward-Looking Statements ...") is a
    heading — in flattened text that following block IS what
    follows the marker, so the flattened rule sees it and
    this rule must too (ASML's back-index entries end their
    blocks and would otherwise read as headings).
    ``next_block`` is the following block dict, or None at
    the end of the document.
    """
    if occurrence["in_anchor"]:
        return False, ("inside an <a> element "
                       "(table-of-contents link / "
                       "cross-reference link)")
    text = block["text"]
    end = occurrence["span_end"]
    rest = text[end:].lstrip(" \t\r\n\u200b")
    # What follows the marker is the block remainder — and,
    # when the remainder is empty or a bare heading
    # terminator ("." or U+201D), the NEXT block's text:
    # flattened text joins blocks with a space, so that is
    # what follows the marker there too (PG's Item 7 heading
    # block ends "... Operations." and the next block is
    # "Forward-Looking Statements ...", which the flattened
    # rule reads as body prose; ASML's back-index entry ends
    # its block and the next block is the index subsection
    # label "A. Operating Results", which the flattened rule
    # reads as a label). A non-empty, non-terminator
    # remainder decides on its own first character, exactly
    # as the flattened rule does.
    if rest == "" or rest in fetch_20_1._HEADING_TERMINATORS:
        following = (next_block["text"] if next_block is not None
                     else "")
        probe = rest + " " + following
        is_heading, reason = fetch_20_1._classify_after(probe, 0)
        if is_heading:
            return True, ("marker ends its block (title line), "
                          "outside any <a> element, and what "
                          "follows across the block boundary is "
                          "body prose")
        return False, ("marker ends its block but what follows "
                       f"across the block boundary is not body "
                       f"prose ({reason})")
    return fetch_20_1._classify_after(text, end)


def locate_html_heading(html, flat_text, marker):
    """Locate a marker's section heading in HTML structure.

    Returns (heading_or_None, diagnosis). A heading is a
    dict with the block (tag, id, html offset, block text),
    the occurrence, the classification reason, and the
    marker's flattened-text span — mapped by HTML POSITION
    (provenance: the flattened character whose HTML offset
    falls in the block's range), never by text alone, because
    a heading's text recurs (MSFT's Item 7A block text also
    matches the Table of Contents entry). The provenance
    flattening must be byte-identical to the passed
    ``flat_text`` (the standard pipeline) or no mapping is
    trusted at all; and a mapped slice is accepted only when
    its whitespace-insensitive form equals the block's text.
    The diagnosis records every occurrence found and why the
    rest were not headings, so a non-location is auditable.
    """
    blocks = html_mod.parse_html_blocks(html)
    prov_text, provenance = html_mod.flatten_with_provenance(html)
    diagnosis = {
        "n_blocks": len(blocks),
        "n_occurrences": 0,
        "provenance_matches_pipeline": prov_text == flat_text,
        "occurrences": [],
        "headings": [],
    }
    if prov_text != flat_text:
        diagnosis["error"] = (
            "provenance flattening disagrees with the "
            "standard pipeline; no HTML mapping trusted")
        return None, diagnosis
    occurrences = html_mod.find_marker_occurrences(blocks, marker)
    diagnosis["n_occurrences"] = len(occurrences)
    heading = None
    for occurrence in occurrences:
        block = blocks[occurrence["block_index"]]
        next_block = (blocks[occurrence["block_index"] + 1]
                      if occurrence["block_index"] + 1 < len(blocks)
                      else None)
        is_heading, reason = classify_html_occurrence(
            block, occurrence, next_block)
        entry = {
            "block_index": occurrence["block_index"],
            "block_tag": block["tag"],
            "block_id": block["attrs"].get("id"),
            "html_offset": block["html_start"],
            "matched": occurrence["matched"],
            "in_anchor": occurrence["in_anchor"],
            "classification": ("heading" if is_heading
                               else "mention"),
            "reason": reason,
        }
        diagnosis["occurrences"].append(entry)
        if not is_heading:
            continue
        # Map the block by HTML position, then find the
        # marker inside the block's flattened slice (the
        # slice is short; the marker must occur exactly
        # once in it — a split word lands with a spurious
        # space inside it, so the search is
        # whitespace-insensitive).
        block_span, error = html_mod.block_flat_span(
            blocks, occurrence["block_index"], flat_text,
            provenance, len(html))
        entry["block_flat_span"] = (
            list(block_span) if block_span else None)
        entry["flat_error"] = error
        if block_span is None:
            continue
        block_flat = flat_text[block_span[0]:block_span[1]]
        rel_spans = html_mod.despaced_flat_spans(
            occurrence["matched"], block_flat)
        if len(rel_spans) != 1:
            entry["flat_error"] = (
                f"marker occurs {len(rel_spans)} time(s) "
                "inside the block's flattened text")
            continue
        flat_span = (block_span[0] + rel_spans[0][0],
                     block_span[0] + rel_spans[0][1])
        entry["flat_span"] = list(flat_span)
        entry["flat_error"] = None
        record = {
            "block_tag": block["tag"],
            "block_id": block["attrs"].get("id"),
            "block_index": occurrence["block_index"],
            "html_offset": block["html_start"],
            "block_text": block["text"],
            "matched": occurrence["matched"],
            "reason": reason,
            "block_flat_span": list(block_span),
            "flat_span": list(flat_span),
        }
        diagnosis["headings"].append(record)
        if heading is None:
            heading = record
    return heading, diagnosis


def locate_jpm_title(html, flat_text):
    """Locate JPM's MD&A title block in HTML structure.

    Returns (title_or_None, diagnosis). The title is the
    first block whose text is exactly the short-form title
    AND whose next block is the MD&A intro paragraph. Its
    flattened span is mapped by HTML POSITION (provenance)
    — text alone cannot locate it (50 occurrences: the
    running header on every MD&A page) — and accepted only
    when the mapped slice matches the block text. The
    provenance flattening must be byte-identical to the
    passed ``flat_text`` or no mapping is trusted."""
    blocks = html_mod.parse_html_blocks(html)
    prov_text, provenance = html_mod.flatten_with_provenance(html)
    diagnosis = {
        "n_blocks": len(blocks),
        "title": JPM_TITLE,
        "provenance_matches_pipeline": prov_text == flat_text,
        "candidates": [],
    }
    if prov_text != flat_text:
        diagnosis["error"] = (
            "provenance flattening disagrees with the "
            "standard pipeline; no HTML mapping trusted")
        return None, diagnosis
    for index, block in enumerate(blocks):
        if block["text"] != JPM_TITLE:
            continue
        nxt = (blocks[index + 1] if index + 1 < len(blocks)
               else None)
        is_intro = (nxt is not None
                    and nxt["text"].startswith(JPM_INTRO_START)
                    and JPM_INTRO_MARK in nxt["text"])
        entry = {
            "block_index": index,
            "html_offset": block["html_start"],
            "next_block": (nxt["text"][:120] if nxt else None),
            "next_is_intro": is_intro,
        }
        diagnosis["candidates"].append(entry)
        if not is_intro:
            continue
        title_span, error = html_mod.block_flat_span(
            blocks, index, flat_text, provenance, len(html))
        entry["title_flat_span"] = (
            list(title_span) if title_span else None)
        entry["title_flat_error"] = error
        if title_span is None:
            continue
        title = {
            "block_tag": block["tag"],
            "block_index": index,
            "html_offset": block["html_start"],
            "block_text": block["text"],
            "flat_span": list(title_span),
        }
        diagnosis["title"] = title
        return title, diagnosis
    return None, diagnosis


def freeze_msft_from_html(text, mda_record, html):
    """Complete MSFT's freeze with the HTML-structure end
    heading. The flattened classifier already found the Item
    7 start (175712-175797); only the end is missing. Returns
    (mda_text_or_None, mda_record, html_diagnosis). A span is
    frozen ONLY if ``verify_frozen_span`` passes for it."""
    end_marker = fetch_20_1.MARKERS["10-K"][1]
    heading, diagnosis = locate_html_heading(
        html, text, end_marker)
    html_diagnosis = {
        "start": {
            "source": "flattened classifier",
            "span": list(mda_record["start_span"]),
        },
        "end": diagnosis,
    }
    if heading is None:
        mda_record["html"] = html_diagnosis
        return None, mda_record, html_diagnosis
    end_span = heading["flat_span"]
    if end_span[0] <= mda_record["start_span"][0]:
        mda_record["html"] = html_diagnosis
        return None, mda_record, html_diagnosis
    occurrence = {
        "span_start": end_span[0],
        "span_end": end_span[1],
        "matched": text[end_span[0]:end_span[1]],
        "classification": "heading",
        "reason": (
            "HTML structure: <p id="
            f"\"{heading['block_id']}\"> heading block "
            "(inline <span> text joined without separator); "
            "the table-of-contents link points at this "
            "element; flat span by whitespace-insensitive "
            "match (unique)"),
        "source": "html_structure",
        "html_block": {
            "tag": heading["block_tag"],
            "id": heading["block_id"],
            "block_index": heading["block_index"],
            "html_offset": heading["html_offset"],
            "block_text": heading["block_text"],
        },
    }
    mda_record["end_occurrences"].append(occurrence)
    mda_record.update({
        "status": "frozen",
        "reason": ("MD&A section frozen: from the Item 7 "
                   "heading (flattened classifier) to the "
                   "Item 7A heading (HTML structure: <p id="
                   f"\"{heading['block_id']}\">)"),
        "end_span": [end_span[0], end_span[1]],
        "end_marker_matched": occurrence["matched"],
        "mda_chars": end_span[0] - mda_record["start_span"][0],
        "html": html_diagnosis,
    })
    mda_text = text[mda_record["start_span"][0]:end_span[0]]
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    return mda_text, mda_record, html_diagnosis


def diagnose_jpm_html(text, mda_record, html):
    """Record JPM's HTML diagnosis and the corrected UNKNOWN
    reason. The title block IS located in the HTML; the end
    marker has no heading occurrence after it in any
    representation, so no span is attempted — a span without
    an end boundary is not frozen, and no Item 8 substitution
    is made (not pre-registered). Returns (None, mda_record,
    html_diagnosis)."""
    end_marker = fetch_20_1.MARKERS["10-K"][1]
    title, title_diagnosis = locate_jpm_title(html, text)
    _, end_diagnosis = locate_html_heading(html, text, end_marker)
    end_after_title = []
    if title is not None:
        for entry in end_diagnosis["headings"]:
            if entry["flat_span"][0] > title["flat_span"][0]:
                end_after_title.append(entry)
    html_diagnosis = {
        "start": {
            "source": "html_structure",
            "title": title,
            "title_diagnosis": title_diagnosis,
        },
        "end": end_diagnosis,
        "end_headings_after_true_start": end_after_title,
    }
    if title is not None:
        start_note = (
            "the MD&A heading IS located in the HTML "
            "structure — the short-form bold title block "
            f"(flat {title['flat_span'][0]}-"
            f"{title['flat_span'][1]}) — but the full Item 7 "
            "marker never occurs as a body heading")
    else:
        start_note = ("the MD&A heading could not be located "
                      "in the HTML structure either")
    reason = (
        "HTML structure: " + start_note + "; the Item 7A end "
        "marker has no section-heading occurrence after the "
        "true MD&A start in any representation (every "
        "whitespace-insensitive occurrence precedes it; "
        "Item 7A is satisfied by the Market Risk Management "
        "subsection inside the MD&A), so no end boundary "
        "exists for a frozen span — no span is frozen and no "
        "Item 8 substitution is made (not pre-registered); "
        "the filer stays UNKNOWN")
    mda_record.update({
        "status": "unknown",
        "reason": reason,
        "mda_chars": 0,
        "html": html_diagnosis,
    })
    return None, mda_record, html_diagnosis


def fetch_filer(target, user_agent):
    """Fetch one filer's most recent 10-K and extract its
    MD&A with the flattened classifier plus the HTML-structure
    reader. Returns (record, error_or_None). An accession
    mismatch is an error: a different document stops the run
    for that filer."""
    ticker, cik, form = (target["ticker"], target["cik"],
                         target["form"])
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    filing = fetch_20_1._most_recent(submissions, form)
    if filing is None:
        return None, (f"{ticker}: no {form} in the submissions "
                      "index")
    if filing["accession_number"] != target["accession_number"]:
        return None, (
            f"{ticker}: most recent {form} is "
            f"{filing['accession_number']}, not the frozen "
            f"fixture's {target['accession_number']} — a "
            "different document appeared; STOP, no fixture "
            "written")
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
    if ticker == "MSFT" and mda_record["status"] == "unknown":
        mda_text, mda_record, _ = freeze_msft_from_html(
            text, mda_record, html)
    elif ticker == "JPM":
        mda_text, mda_record, _ = diagnose_jpm_html(
            text, mda_record, html)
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
                       "headings located in HTML structure via "
                       "toolkit.html_headings (stdlib "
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
