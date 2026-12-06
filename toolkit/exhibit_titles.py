"""Press-release titles from earnings exhibits — Round 14, PR 14.2.

Round 13.3 published a structural sentiment failure: filing-item
headline text (8-K item titles) is sentiment-free by construction,
so the expanded lexicon scored None on all three filers. The
earnings press-release exhibits already recorded in 13.3 carry
real headlines — the release titles — which the sentiment step
has never read. This module extracts those titles by the
mechanical rule pre-registered in ``docs/round-14-protocol.md``
§14.2 (fixed before any title was read, no outcome tuning):

1. Take ``exhibit_text`` per filer from the FROZEN 13.3 fixture
   (``examples/earnings-guidance-2026-11-27.json`` — unchanged,
   not re-fetched, not re-normalised).
2. Strip the EDGAR header: drop everything up to and including
   the last occurrence of any exhibit number ``99.N`` (regex
   ``99\\.\\d+``) within the first 250 characters of the text.
   Round 15, PR 15.2 generalises the 14.2 rule in exactly this
   one way (the 14.2 rule named the literal "99.1"); every
   other constant is unchanged.
3. The title is the text from that point up to the first
   ``" - "`` (space-dash-space, the dateline separator)
   occurring within the next 600 characters; if no ``" - "``
   occurs within those 600 characters, the title is the first
   600 characters after the header.
4. A title that cannot be extracted by this rule is recorded as
   UNKNOWN with the reason, never hand-filled.

One mechanical normalisation, not a tuning choice: the raw
slice is stripped of leading/trailing whitespace and the span
is narrowed to the stripped text, so the recorded title is
always exactly ``exhibit_text[span_start:span_end]``. The
strip removes only the single space after the header marker
and any trailing space at the 600-character cut; no word is
ever added, removed, or reordered.

Scoring is NOT done here: the extracted titles are scored by
the 13.3 lexicon UNCHANGED (``toolkit.headlines.lexicon_sentiment``)
in ``scripts/evaluate_personas_team.py``, which reports the
14.2 verdict. The score is a labelled reading, never a
prediction.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

__all__ = [
    "DATELINE_SEPARATOR",
    "HEADER_MARKER_RE",
    "HEADER_WINDOW",
    "TITLE_WINDOW",
    "extract_exhibit_title",
    "extract_titles_from_guidance_fixture",
    "load_exhibit_titles_fixture",
]

# The EDGAR header marker: any exhibit number 99.N in the filing
# header ("EX-99.1 ... Exhibit 99.1", "EX-99.2 ... Exhibit 99.2").
# Round 15, PR 15.2 generalises the 14.2 rule in exactly this one
# way — the literal "99.1" becomes the regex 99\.\d+ — because
# 6-K exhibits are 99.2 and other numbers. The rule looks for its
# last occurrence within the first HEADER_WINDOW characters.
HEADER_MARKER_RE = re.compile(r"99\.\d+")
HEADER_WINDOW = 250

# The dateline separator: the release title ends where the
# dateline begins ("CUPERTINO, CALIFORNIA - Apple ...").
DATELINE_SEPARATOR = " - "

# How far past the header the title may run when no dateline
# separator occurs (the SAP exhibit carries no early dateline).
TITLE_WINDOW = 600


def extract_exhibit_title(exhibit_text):
    """Extract the press-release title from one exhibit text.

    Applies the §14.2 rule as generalised by §15.2 (the header
    marker is any exhibit number ``99.N``) exactly. Returns a
    dict with ``status`` ``"extracted"`` and the ``title`` plus
    its ``span_start`` / ``span_end`` offsets into
    ``exhibit_text`` (so ``exhibit_text[span_start:span_end]
    == title``), or ``status`` ``"UNKNOWN"`` with a ``reason``
    and ``title`` None when the rule cannot extract one. The
    input text is never modified.
    """
    text = exhibit_text if isinstance(exhibit_text, str) else ""
    matches = list(HEADER_MARKER_RE.finditer(text[:HEADER_WINDOW]))
    if not matches:
        return {
            "title": None,
            "span_start": None,
            "span_end": None,
            "status": "UNKNOWN",
            "reason": "no '99.N' header marker within the first "
                      f"{HEADER_WINDOW} characters of the exhibit text",
        }
    marker_at = matches[-1].end()
    raw_start = marker_at
    window = text[raw_start:raw_start + TITLE_WINDOW]
    dash_at = window.find(DATELINE_SEPARATOR)
    if dash_at == -1:
        raw_end = raw_start + len(window)
    else:
        raw_end = raw_start + dash_at
    raw_title = text[raw_start:raw_end]
    leading = len(raw_title) - len(raw_title.lstrip())
    trailing = len(raw_title) - len(raw_title.rstrip())
    title = raw_title.strip()
    if not title:
        return {
            "title": None,
            "span_start": None,
            "span_end": None,
            "status": "UNKNOWN",
            "reason": "title empty after the header strip",
        }
    return {
        "title": title,
        "span_start": raw_start + leading,
        "span_end": raw_end - trailing,
        "status": "extracted",
        "reason": None,
    }


def extract_titles_from_guidance_fixture(guidance_fixture):
    """Extract titles for every filer in a guidance fixture dict.

    ``guidance_fixture`` is the parsed 13.3 fixture
    (``examples/earnings-guidance-2026-11-27.json``). Returns
    the per-filer records: ticker, title, span offsets, status,
    reason, and the filing the exhibit came from, so the title
    is auditable back to the filed exhibit.
    """
    records = []
    for filer in guidance_fixture.get("filers", []):
        extracted = extract_exhibit_title(
            filer.get("exhibit_text", ""))
        records.append({
            "ticker": filer.get("ticker"),
            "title": extracted["title"],
            "span_start": extracted["span_start"],
            "span_end": extracted["span_end"],
            "status": extracted["status"],
            "reason": extracted["reason"],
            "filing": filer.get("filing"),
        })
    return records


def load_exhibit_titles_fixture(path):
    """Load the exhibit-titles fixture: ticker -> record dict."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {row["ticker"]: row for row in data.get("filers", [])}
