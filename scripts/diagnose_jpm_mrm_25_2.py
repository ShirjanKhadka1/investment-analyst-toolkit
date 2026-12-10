"""Diagnose JPM's MARKET RISK MANAGEMENT subsection as a candidate
MD&A end boundary — Round 25, PR 25.2 (protocol §25.2).

The proof is complete (§25 audit correction 3): JPM's MD&A
heading IS located in HTML (the short-form bold title block,
flat 434084-434120) but no Item 7A end boundary exists after
the true MD&A start in any representation. This script
investigates the ONE different end-boundary idea the protocol
pre-registers — end the MD&A span at the MARKET RISK
MANAGEMENT subsection heading (flat 715343) — and records
the diagnosis BEFORE any freeze attempt. It freezes NOTHING:
it evaluates the protocol's three freeze conditions and
prints the diagnosis, so the acceptance (or the freeze, if
the conditions held) is recorded with evidence, not asserted.

Diagnosis (recorded live 2026-12-10, before any freeze
attempt — the numbers below are what this script prints
when run against the live filing, accession
0001628280-26-008131, filed 2026-02-13):

- The MARKET RISK MANAGEMENT heading is the all-caps block
  ``<td>MARKET RISK MANAGEMENT</td>`` (block 9347 of 26657,
  HTML offset 4789529), mapping by provenance to flattened
  span (715343, 715365); the previous block is the running
  header ``JPMorgan Chase & Co./2025 Form 10-K`` and the
  next block is body prose (``Market risk is the risk
  associated with the effect of changes in market factors
  ...``). The Table of Contents entry is the title-case
  ``Market Risk Management`` inside an ``<a>`` (block 1542,
  flat 426479-426501, page 133) — a link, not the heading.
- The subsection IS a subsection of the MD&A, not a sibling
  section that ends it: the MD&A's own contents listing
  (the Table of Contents entries pp. 46-160) lists 24
  subsections, and Market Risk Management is the 18th —
  17 before it (Introduction p. 46 through Investment
  Portfolio Risk Management p. 132) and 6 after it
  (Country Risk Management p. 143, Climate Risk
  Management p. 145, Operational Risk Management p. 146,
  Critical Accounting Estimates Used by the Firm p. 154,
  Accounting and Reporting Developments p. 158,
  Forward-Looking Statements p. 160). The MD&A runs
  pp. 45-160; the audited financial statements begin
  p. 161.
- The subsection is part of Item 7A's OWN scope: Item 7A's
  body is a cross-reference — ``Refer to the Market Risk
  Management section of Management's discussion and
  analysis on pages 133-142 for a discussion of
  quantitative and qualitative disclosures about market
  risk.`` (block 1201, flat 397313-397493) — so Item 7A
  is satisfied BY the MARKET RISK MANAGEMENT subsection
  inside the MD&A. Ending the MD&A at that subsection's
  heading would cut the MD&A off before its own Item 7A
  disclosure, not after it.
- Freeze conditions (protocol §25.2): (1)
  ``verify_frozen_span`` PASSES mechanically on the
  candidate span 434084-715343 (281,259 chars) — no
  second start-marker heading occurs inside it, so the
  mechanical verifier alone does NOT catch this; (2)
  FAILS — the span contains a second heading: 17
  TOC-listed MD&A subsections lie strictly inside it
  (and 42 all-caps blocks in total, including table
  labels such as ``ROE 32%`` and ``U.S.``); (3) FAILS —
  the frozen text does not read as the MD&A narrative
  proper: it ends mid-MD&A at p. 133 of a pp. 45-160
  MD&A, its last text the tail of the Investment
  Portfolio Risk Management subsection plus a page
  footer (``... other risk events. 132 JPMorgan Chase &
  Co./2025 Form 10-K ``), and 126,152 chars of MD&A
  narrative follow it (to the first financial-statement
  heading, ``Consolidated statements of income``, flat
  841495) — the MD&A narrative proper runs
  434084-841495 (407,411 chars). The MARKET RISK
  MANAGEMENT subsection itself runs 715343-751082
  (35,739 chars, to the Country Risk Management
  heading).
- So the candidate idea is REJECTED and no span is
  frozen: JPM stays UNKNOWN and the PR documents the
  acceptance — this diagnosis, the complete
  rejected-ideas list, and the acceptance in the eval
  record (``round_25_2`` verdict ``accepted-unknown``)
  and the model card. No Item 8 substitution is made
  (not pre-registered); no other end-boundary idea was
  attempted (none was pre-registered).

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/diagnose_jpm_mrm_25_2.py
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if the live fetch fails, the
accession does not match the frozen fixture, or the provenance
flattening disagrees with the standard pipeline. Exit 0 when
the diagnosis is printed — the acceptance is the expected
outcome, so a rejected candidate is NOT a failure.
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from toolkit import edgar
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-10"

# Fixed target (protocol §25.2): the SAME filing the 24.2
# fixture froze — the accession number is verified live
# before any diagnosis is printed, and a different document
# STOPS the run (exit 1).
TARGET = {"ticker": "JPM", "cik": 19617, "form": "10-K",
          "accession_number": "0001628280-26-008131"}

MRM_HEADING = "MARKET RISK MANAGEMENT"
MRM_TITLE = "Market Risk Management"
MRM_TOC_FIRST = "Introduction"
MRM_TOC_LAST = "Forward-Looking Statements"
ITEM_7A_CROSS_REF_START = (
    "Refer to the Market Risk Management section of "
    "Management\u2019s discussion and analysis")
FINANCIAL_STATEMENTS_HEADING = "Consolidated Statements of Income"


def _blocks_and_provenance(html, flat_text):
    """Parse the HTML into blocks and replay the standard
    flattening with provenance. Returns (blocks, provenance)
    or (None, error): the provenance flattening must be
    byte-identical to the passed ``flat_text`` (the standard
    pipeline) or no HTML mapping is trusted at all."""
    blocks = html_mod.parse_html_blocks(html)
    prov_text, provenance = html_mod.flatten_with_provenance(html)
    if prov_text != flat_text:
        return None, ("provenance flattening disagrees with "
                      "the standard pipeline; no HTML mapping "
                      "trusted")
    return (blocks, provenance), None


def locate_mrm_heading(html, flat_text):
    """Locate the MARKET RISK MANAGEMENT section heading in
    HTML structure.

    Returns (heading_or_None, diagnosis). The heading is the
    block whose text is exactly ``MARKET RISK MANAGEMENT``
    (all caps), outside any ``<a>`` element, mapped to its
    flattened-text span by HTML POSITION (provenance) —
    verified against the block text. The Table of Contents
    entry is the title-case text inside an ``<a>`` and is
    recorded separately, never as the heading; body prose
    mentions (``Market Risk Management monitors ...``) are
    title-case and do not match the exact heading text.
    The diagnosis records every exact match and why the
    rest were not headings, so a non-location is auditable.
    """
    parsed, error = _blocks_and_provenance(html, flat_text)
    diagnosis = {
        "heading_text": MRM_HEADING,
        "n_blocks": None,
        "provenance_matches_pipeline": error is None,
        "matches": [],
        "toc_entry": None,
        "headings": [],
    }
    if error is not None:
        diagnosis["error"] = error
        return None, diagnosis
    blocks, provenance = parsed
    diagnosis["n_blocks"] = len(blocks)
    heading = None
    for index, block in enumerate(blocks):
        if block["text"] != MRM_HEADING:
            continue
        in_anchor = all(block["anchor_flags"])
        span, flat_error = html_mod.block_flat_span(
            blocks, index, flat_text, provenance, len(html))
        entry = {
            "block_index": index,
            "block_tag": block["tag"],
            "html_offset": block["html_start"],
            "in_anchor": in_anchor,
            "flat_span": list(span) if span else None,
            "flat_error": flat_error,
            "prev_block": (blocks[index - 1]["text"][:80]
                           if index > 0 else None),
            "next_block": (blocks[index + 1]["text"][:120]
                           if index + 1 < len(blocks) else None),
        }
        diagnosis["matches"].append(entry)
        if in_anchor or span is None:
            continue
        record = {
            "block_tag": block["tag"],
            "block_index": index,
            "html_offset": block["html_start"],
            "block_text": block["text"],
            "flat_span": list(span),
            "prev_block": entry["prev_block"],
            "next_block": entry["next_block"],
        }
        diagnosis["headings"].append(record)
        if heading is None:
            heading = record
    # The Table of Contents entry: the title-case text inside
    # an <a>, followed by a page number.
    occurrences = html_mod.find_marker_occurrences(
        blocks, MRM_TITLE)
    for occurrence in occurrences:
        if not occurrence["in_anchor"]:
            continue
        block = blocks[occurrence["block_index"]]
        nxt = (blocks[occurrence["block_index"] + 1]
               if occurrence["block_index"] + 1 < len(blocks)
               else None)
        if nxt is not None and nxt["text"].isdigit():
            span, _ = html_mod.block_flat_span(
                blocks, occurrence["block_index"], flat_text,
                provenance, len(html))
            diagnosis["toc_entry"] = {
                "block_index": occurrence["block_index"],
                "page": nxt["text"],
                "flat_span": list(span) if span else None,
            }
            break
    return heading, diagnosis


def toc_entries(blocks, flat_text, provenance, html_len):
    """Every Table of Contents entry: a block whose text sits
    entirely inside an ``<a>`` element and whose next block
    is a bare page number. Returns a list of dicts
    (block_index, title, page, flat_span) in document order.
    A title the provenance mapping refuses is recorded with
    flat_span None, never guessed."""
    entries = []
    for index, block in enumerate(blocks):
        text = block["text"]
        if not text or not all(block["anchor_flags"]):
            continue
        if index + 1 >= len(blocks):
            continue
        nxt = blocks[index + 1]
        if not nxt["text"].isdigit():
            continue
        span, _ = html_mod.block_flat_span(
            blocks, index, flat_text, provenance, html_len)
        entries.append({
            "block_index": index,
            "title": text,
            "page": nxt["text"],
            "flat_span": list(span) if span else None,
        })
    return entries


def mda_contents_entries(entries, first_title=MRM_TOC_FIRST,
                         last_title=MRM_TOC_LAST):
    """The MD&A's own contents listing, from the Table of
    Contents entries: the maximal strictly page-increasing
    run around the ``Market Risk Management`` entry,
    trimmed to run from ``first_title`` to ``last_title``.

    Returns (listing_or_None, diagnosis). The listing is a
    list of the entry dicts in order; the diagnosis records
    the listing's length and the MRM entry's position
    (1-based) in it. A listing whose endpoints do not match
    the expected titles, or whose pages do not strictly
    increase, is refused (None + reason) — the position of
    a subsection inside the MD&A is only meaningful
    against the MD&A's own listing."""
    diagnosis = {
        "first_title": first_title,
        "last_title": last_title,
        "n_entries": len(entries),
        "mrm_position": None,
        "n_before_mrm": None,
        "n_after_mrm": None,
    }
    mrm_at = next(
        (i for i, e in enumerate(entries)
         if e["title"] == MRM_TITLE), None)
    if mrm_at is None:
        diagnosis["error"] = ("no 'Market Risk Management' "
                              "entry in the Table of Contents")
        return None, diagnosis
    start = mrm_at
    while (start > 0
           and int(entries[start - 1]["page"])
           < int(entries[start]["page"])):
        start -= 1
    end = mrm_at
    while (end + 1 < len(entries)
           and int(entries[end + 1]["page"])
           > int(entries[end]["page"])):
        end += 1
    run = entries[start:end + 1]
    first_at = next(
        (i for i, e in enumerate(run)
         if e["title"] == first_title), None)
    last_at = next(
        (i for i, e in enumerate(run)
         if e["title"] == last_title), None)
    if first_at is None or last_at is None or last_at <= first_at:
        diagnosis["error"] = (
            "the page-increasing run around the Market Risk "
            "Management entry does not run from "
            f"'{first_title}' to '{last_title}'")
        return None, diagnosis
    listing = run[first_at:last_at + 1]
    mrm_pos = next(
        i for i, e in enumerate(listing)
        if e["title"] == MRM_TITLE)
    diagnosis["mrm_position"] = mrm_pos + 1
    diagnosis["n_before_mrm"] = mrm_pos
    diagnosis["n_after_mrm"] = len(listing) - mrm_pos - 1
    diagnosis["listing_length"] = len(listing)
    return listing, diagnosis


def item_7a_cross_reference(blocks, flat_text, provenance,
                            html_len):
    """Item 7A's body cross-reference to the MARKET RISK
    MANAGEMENT subsection: the block starting ``Refer to the
    Market Risk Management section of Management's discussion
    and analysis ...``. Returns (record_or_None, diagnosis).
    A cross-reference proves the subsection is part of Item
    7A's own scope — Item 7A is satisfied BY it, inside the
    MD&A — not a sibling section after the MD&A."""
    diagnosis = {"matches": []}
    for index, block in enumerate(blocks):
        if not block["text"].startswith(
                ITEM_7A_CROSS_REF_START):
            continue
        span, flat_error = html_mod.block_flat_span(
            blocks, index, flat_text, provenance, html_len)
        entry = {
            "block_index": index,
            "text": block["text"],
            "flat_span": list(span) if span else None,
            "flat_error": flat_error,
        }
        diagnosis["matches"].append(entry)
        if span is None:
            continue
        return entry, diagnosis
    return None, diagnosis


def section_headings_in_range(blocks, flat_text, provenance,
                              html_len, start_flat, end_flat):
    """All-caps blocks strictly inside a flattened-text
    range. Returns a list of (block_index, flat_span_or_None,
    text) in document order. This is an UPPER-bound count:
    table labels (``ROE 32%``, ``U.S.``, ``HQLA``) are
    all-caps too and are included — the Table of Contents
    count from ``mda_contents_entries`` is the authoritative
    section-heading count, and this list corroborates it
    from the body."""
    found = []
    for index, block in enumerate(blocks):
        text = block["text"]
        if not (text.isupper() and 3 < len(text) < 70
                and any(ch.isalpha() for ch in text)):
            continue
        span, _ = html_mod.block_flat_span(
            blocks, index, flat_text, provenance, html_len)
        if span is None:
            # Located only by neighbours: the block sits
            # between two mapped blocks, so its position is
            # bounded, never guessed as a span.
            prev_span = None
            for back in range(index - 1, max(0, index - 4), -1):
                prev_span, _ = html_mod.block_flat_span(
                    blocks, back, flat_text, provenance,
                    html_len)
                if prev_span is not None:
                    break
            if prev_span is None:
                continue
            if not (start_flat < prev_span[1] < end_flat):
                continue
            found.append((index, None, text))
            continue
        if start_flat < span[0] < end_flat:
            found.append((index, list(span), text))
    return found


def locate_financial_statements_start(blocks, flat_text,
                                      provenance, html_len):
    """The first financial-statement heading: the first block
    whose text is exactly ``Consolidated statements of
    income`` (case-insensitive — the body heading is
    title-case) and is NOT inside an ``<a>`` element (the
    Table of Contents entry is anchored; the body heading
    is not), mapped by provenance. The MD&A narrative
    proper ends before this heading. Returns
    (record_or_None, diagnosis)."""
    diagnosis = {"matches": []}
    for index, block in enumerate(blocks):
        if (block["text"].lower()
                != FINANCIAL_STATEMENTS_HEADING.lower()):
            continue
        if all(block["anchor_flags"]):
            continue
        span, flat_error = html_mod.block_flat_span(
            blocks, index, flat_text, provenance, html_len)
        entry = {
            "block_index": index,
            "flat_span": list(span) if span else None,
            "flat_error": flat_error,
        }
        diagnosis["matches"].append(entry)
        if span is None:
            continue
        return entry, diagnosis
    return None, diagnosis


def evaluate_freeze(title_flat_span, mrm_flat_span,
                    contents_before_mrm, contents_after_mrm,
                    all_caps_inside, mda_end_flat,
                    mda_record):
    """Evaluate the protocol's three freeze conditions for
    the candidate span (MD&A heading -> MARKET RISK
    MANAGEMENT heading). Returns a dict with the per-
    condition results and the overall freeze decision.

    (1) ``verify_frozen_span`` passes on the candidate
    record — mechanical: no second start-marker heading
    occurs inside the span. (2) The span contains no
    second heading — the TOC-listed MD&A subsections
    strictly inside it (``contents_before_mrm``) must be
    empty. (3) The frozen text reads as the MD&A narrative
    proper — it starts with the MD&A heading and ends at
    the MD&A's end (the first financial-statement
    heading), so no MD&A subsection and no MD&A narrative
    follows the candidate end. A span is frozen ONLY if
    all three pass; a span any condition rejects is NOT
    frozen — the filer stays UNKNOWN with the acceptance
    recorded."""
    start_span = list(title_flat_span)
    end_span = list(mrm_flat_span)
    candidate = {
        "status": "frozen",
        "start_span": start_span,
        "end_span": end_span,
        "start_occurrences": mda_record["start_occurrences"],
    }
    _, checked = fetch_21_1.verify_frozen_span(
        " " * (end_span[0] - start_span[0]), candidate)
    cond_1 = {
        "name": "verify_frozen_span passes",
        "passed": checked["status"] == "frozen",
        "reason": (checked.get("reason")
                   or "no second start-marker heading inside "
                   "the candidate span"),
    }
    cond_2 = {
        "name": "no second heading inside the span",
        "passed": len(contents_before_mrm) == 0,
        "reason": (
            f"{len(contents_before_mrm)} TOC-listed MD&A "
            "subsection(s) lie strictly inside the candidate "
            "span"
            + (f" ({len(all_caps_inside)} all-caps blocks in "
               "total, including table labels)"
               if all_caps_inside else "")
            if contents_before_mrm
            else "no TOC-listed MD&A subsection lies inside "
            "the candidate span"),
    }
    chars_after = mda_end_flat - end_span[0]
    cond_3 = {
        "name": "reads as the MD&A narrative proper",
        "passed": (end_span[0] == mda_end_flat
                   and len(contents_after_mrm) == 0),
        "reason": (
            f"the candidate end ({end_span[0]}) is the "
            f"MD&A's end ({mda_end_flat}): no MD&A "
            "subsection and no MD&A narrative follows it"
            if end_span[0] == mda_end_flat
            and not contents_after_mrm
            else f"the candidate end ({end_span[0]}) is not "
            f"the MD&A's end ({mda_end_flat}): "
            f"{len(contents_after_mrm)} TOC-listed MD&A "
            "subsection(s) and "
            f"{chars_after:,} chars of MD&A narrative "
            "follow it"),
    }
    conditions = [cond_1, cond_2, cond_3]
    return {
        "candidate_span": [start_span[0], end_span[0]],
        "candidate_chars": end_span[0] - start_span[0],
        "conditions": conditions,
        "freeze": all(c["passed"] for c in conditions),
    }


def diagnose_jpm(html, flat_text, mda_record):
    """Run the full §25.2 diagnosis on the live JPM filing.
    Returns (diagnosis_or_None, error_or_None). The
    diagnosis records the MD&A title, the MARKET RISK
    MANAGEMENT heading, the contents-listing position, the
    Item 7A cross-reference, the headings inside and after
    the candidate span, the MD&A end, and the three freeze
    conditions — everything the acceptance rests on."""
    title, title_diagnosis = fetch_24_2.locate_jpm_title(
        html, flat_text)
    if title is None:
        return None, ("MD&A title block could not be located "
                      "in the HTML structure")
    heading, heading_diagnosis = locate_mrm_heading(
        html, flat_text)
    if heading is None:
        return None, ("MARKET RISK MANAGEMENT heading could "
                      "not be located in the HTML structure")
    parsed, error = _blocks_and_provenance(html, flat_text)
    if error is not None:
        return None, error
    blocks, provenance = parsed
    entries = toc_entries(blocks, flat_text, provenance,
                          len(html))
    listing, listing_diagnosis = mda_contents_entries(entries)
    if listing is None:
        return None, listing_diagnosis["error"]
    cross_ref, cross_diagnosis = item_7a_cross_reference(
        blocks, flat_text, provenance, len(html))
    if cross_ref is None:
        return None, ("Item 7A cross-reference to the Market "
                      "Risk Management section could not be "
                      "located")
    title_span = title["flat_span"]
    mrm_span = heading["flat_span"]
    mrm_pos = listing_diagnosis["mrm_position"] - 1
    contents_before = listing[:mrm_pos]
    contents_after = listing[mrm_pos + 1:]
    all_caps_inside = section_headings_in_range(
        blocks, flat_text, provenance, len(html),
        title_span[0], mrm_span[0])
    statements, statements_diagnosis = (
        locate_financial_statements_start(
            blocks, flat_text, provenance, len(html)))
    if statements is None:
        return None, ("first financial-statement heading "
                      "could not be located")
    mda_end = statements["flat_span"][0]
    # The MARKET RISK MANAGEMENT subsection's extent: from its
    # heading to the NEXT subsection's body heading (the first
    # all-caps body block after it whose text is the next
    # TOC-listed subsection's title, upper-cased). The
    # contents listing carries TOC flat spans, not body
    # heading spans, so it cannot supply this.
    all_caps_after = section_headings_in_range(
        blocks, flat_text, provenance, len(html),
        mrm_span[0], mda_end)
    next_subsection_span = None
    if contents_after:
        want = contents_after[0]["title"].upper()
        for _, span, text in all_caps_after:
            if text == want and span is not None:
                next_subsection_span = span
                break
    freeze = evaluate_freeze(
        title_span, mrm_span, contents_before, contents_after,
        all_caps_inside, mda_end, mda_record)
    diagnosis = {
        "ticker": "JPM",
        "accession_number": TARGET["accession_number"],
        "title": title,
        "title_diagnosis": title_diagnosis,
        "mrm_heading": heading,
        "mrm_heading_diagnosis": heading_diagnosis,
        "contents_listing": listing,
        "contents_diagnosis": listing_diagnosis,
        "contents_before_mrm": [e["title"]
                                for e in contents_before],
        "contents_after_mrm": [e["title"]
                               for e in contents_after],
        "item_7a_cross_reference": cross_ref,
        "cross_reference_diagnosis": cross_diagnosis,
        "all_caps_inside_candidate_span": [
            {"block_index": i, "flat_span": s, "text": t}
            for i, s, t in all_caps_inside],
        "financial_statements_start": statements,
        "financial_statements_diagnosis": statements_diagnosis,
        "mda_narrative_chars": mda_end - title_span[0],
        "chars_after_candidate_end": mda_end - mrm_span[0],
        "mrm_subsection_chars": (
            next_subsection_span[0] - mrm_span[0]
            if next_subsection_span is not None else None),
        "mrm_subsection_end_flat": (
            next_subsection_span[0]
            if next_subsection_span is not None else None),
        "freeze": freeze,
    }
    return diagnosis, None


def fetch_and_diagnose(user_agent):
    """Fetch JPM's most recent 10-K and diagnose the MARKET
    RISK MANAGEMENT subsection. Returns (diagnosis, error).
    An accession mismatch is an error: a different document
    stops the run."""
    ticker, cik, form = (TARGET["ticker"], TARGET["cik"],
                         TARGET["form"])
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    filing = fetch_20_1._most_recent(submissions, form)
    if filing is None:
        return None, (f"{ticker}: no {form} in the submissions "
                      "index")
    if filing["accession_number"] != TARGET["accession_number"]:
        return None, (
            f"{ticker}: most recent {form} is "
            f"{filing['accession_number']}, not the frozen "
            f"fixture's {TARGET['accession_number']} — a "
            "different document appeared; STOP, no diagnosis "
            "printed")
    accession_nodash = filing["accession_number"].replace("-", "")
    url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
           f"{accession_nodash}/{filing['document']}")
    html = edgar._get_text(url, user_agent=user_agent)
    text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))
    _, mda_record = fetch_20_1.extract_mda(text, form)
    diagnosis, error = diagnose_jpm(html, text, mda_record)
    if error is not None:
        return None, f"{ticker}: {error}"
    diagnosis["filing"] = {
        "form": form,
        "accession_number": filing["accession_number"],
        "document": filing["document"],
        "filed": filing["filed"],
        "url": url,
    }
    return diagnosis, None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    diagnosis, error = fetch_and_diagnose(user_agent)
    if error is not None:
        print(f"FAIL: {error}")
        return 1
    title = diagnosis["title"]
    heading = diagnosis["mrm_heading"]
    listing = diagnosis["contents_diagnosis"]
    freeze = diagnosis["freeze"]
    print(f"JPM: {diagnosis['filing']['form']} "
          f"{diagnosis['filing']['filed']} "
          f"({diagnosis['filing']['accession_number']}, "
          f"{diagnosis['filing']['document']})")
    print(f"  MD&A title: block {title['block_index']}, "
          f"flat {title['flat_span']}")
    print(f"  MARKET RISK MANAGEMENT heading: "
          f"<{heading['block_tag']}> block "
          f"{heading['block_index']}, HTML offset "
          f"{heading['html_offset']}, flat {heading['flat_span']}; "
          f"prev block {heading['prev_block']!r}, next block "
          f"{heading['next_block'][:80]!r}")
    print(f"  TOC entry: block "
          f"{diagnosis['mrm_heading_diagnosis']['toc_entry']['block_index']}, "
          f"page "
          f"{diagnosis['mrm_heading_diagnosis']['toc_entry']['page']}")
    print(f"  MD&A contents listing: "
          f"{listing['listing_length']} subsections; MARKET RISK "
          f"MANAGEMENT is {listing['mrm_position']} of "
          f"{listing['listing_length']} "
          f"({listing['n_before_mrm']} before, "
          f"{listing['n_after_mrm']} after)")
    print(f"  after it: "
          f"{', '.join(diagnosis['contents_after_mrm'])}")
    print(f"  Item 7A cross-reference: block "
          f"{diagnosis['item_7a_cross_reference']['block_index']}, "
          f"flat "
          f"{diagnosis['item_7a_cross_reference']['flat_span']}")
    print(f"  MD&A narrative: {diagnosis['mda_narrative_chars']:,} "
          f"chars (title flat {title['flat_span'][0]} to first "
          f"financial-statement heading flat "
          f"{diagnosis['financial_statements_start']['flat_span'][0]})")
    print(f"  candidate span {freeze['candidate_span']}: "
          f"{freeze['candidate_chars']:,} chars; "
          f"{diagnosis['chars_after_candidate_end']:,} chars of "
          f"MD&A narrative follow it")
    for condition in freeze["conditions"]:
        print(f"  freeze condition [{condition['name']}]: "
              f"{'PASS' if condition['passed'] else 'FAIL'} — "
              f"{condition['reason']}")
    if freeze["freeze"]:
        print("  FREEZE: all three conditions pass — the span "
              "may be frozen")
    else:
        print("  ACCEPTANCE: the candidate idea is REJECTED — "
              "no span is frozen; JPM stays UNKNOWN with the "
              "acceptance documented in the eval record "
              "(round_25_2, verdict accepted-unknown) and the "
              "model card")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
