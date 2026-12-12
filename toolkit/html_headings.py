"""HTML-structure heading reader — Round 24, PR 24.2
(protocol §24.2).

The flattened-text classifier (``scripts/fetch_annual_mda_20_1.py``,
finding 7 in Round 23.2) cannot see two real section headings,
because the flattening (``toolkit.guidance.html_to_text``) destroys
exactly the structure that carries them:

- MSFT's Item 7A heading is split across two ``<span>`` elements
  ("ITEM 7A. QUANTITATIVE AND QUALITAT" + "IVE DISCLOSURES ABOUT
  MARKET RISK"). ``html_to_text`` replaces every tag with a space,
  so the flattened text reads "QUALITAT IVE" and the fixed end
  marker never matches the heading.
- JPM's MD&A heading is not the Item 7 marker at all: the body
  carries the short-form bold title "Management's discussion and
  analysis" (a ``<div>`` holding a 12pt bold ``<span>``), and the
  full Item 7 marker occurs only as a Table of Contents entry, an
  Item 1 cross-reference, and the Part II Item 7 pointer.

This module reads the HTML STRUCTURE instead of the flattened
prose, stdlib-only (``html.parser`` — no new core dependency).
It parses a filing into blocks — ``<p>``, ``<div>``, table cells
and the other block-level tags — joining each block's inline
content (``<span>``, ``<a>``, ``<b>`` ...) with NO separator, so
a word split across spans is recovered whole. A block's text is
the whitespace-collapsed joined text; every character remembers
whether it sat inside an ``<a>`` element, so a Table of Contents
link is distinguishable from the section heading it points at.
``find_marker_occurrences`` locates a marker in the joined block
texts (case-insensitive, curly apostrophes mapped for search —
the same mapping as ``fetch_annual_mda_20_1._search_text``,
for SEARCH ONLY). ``flatten_with_provenance`` replays the
flattening (``toolkit.guidance.html_to_text`` +
``redact_contact_emails`` + ``normalize_text``) while tracking,
for every flattened character, the HTML offset it came from —
so ``block_flat_span`` maps a block's HTML position to its
flattened-text span exactly, even when the block's text recurs
(MSFT's Item 7A block text also matches the Table of Contents
entry; JPM's title text recurs as the running header on every
MD&A page — text alone cannot locate either). A mapped slice
is accepted ONLY when its whitespace-insensitive form equals
the block's text, and the provenance flattening must be
byte-identical to the standard pipeline — otherwise the
mapping is refused, never guessed.

The classifier itself is NOT in this module and is NOT changed:
the caller (``scripts/fetch_annual_mda_24_2.py``) classifies the
occurrences this module finds with the existing
``fetch_annual_mda_20_1._classify_after`` rules, plus the two
HTML-specific rules (inside an ``<a>`` is a mention; a marker
that ends its block, outside an ``<a>``, is a title line —
unless the NEXT block is not body prose, e.g. an index
subsection label, which is the back index, not a section
heading).

Diagnosis (recorded live 2026-12-10, before the fix was
written — from the filings re-fetched live that day):

- MSFT (accession 0001193125-26-323660, filed 2026-07-29,
  msft-20260630.htm): the real Item 7A heading is
  ``<p id="item_7a_quantitative_qualitative_disclos">`` at
  HTML offset 1661456 (block 1301 of 5420), two child
  ``<span>`` elements, joined text "ITEM 7A. QUANTITATIVE AND
  QUALITATIVE DISCLOSURES ABOUT MARKET RISK" — the end marker
  recovered whole. It maps to flattened-text span (226962,
  227030); the marker proper is (226971, 227030). The block
  text alone cannot locate it — it also matches the Table of
  Contents entry ("Item 7A. Quantitative and Qualitative
  Disclosures About Market Risk 49") — so the mapping is by
  HTML position (provenance), verified against the block
  text. The Table of
  Contents occurrence is ``<a
  href="#item_7a_quantitative_qualitative_disclos">`` — the
  link POINTS at this element, which is the structural
  confirmation that the ``<p>`` is the section heading and
  the link text is the TOC entry. The Item 7 heading is the
  sibling ``<p
  id="item_7_managements_discussion_analysis_f">`` (block
  683) mapping to flattened (175704, 175797); the flattened
  classifier already found the start at (175712, 175797).
- JPM (accession 0001628280-26-008131, filed 2026-02-13,
  jpm-20251231.htm): the real MD&A heading is the short-form
  bold title ``<div><div><span style="... font-size:12pt;
  font-weight:700 ...">Management's discussion and
  analysis</span></div></div>`` at HTML offset 2059314
  (block 1911 of 26657); the previous block is the page
  number "45" and the next block is the intro paragraph "The
  following is Management's discussion and analysis of the
  financial condition and results of operations ... of
  JPMorganChase for the year ended December 31, 2025."
  It maps to flattened span (434084, 434120) by HTML position
  (provenance) — text alone cannot locate it (the title text
  recurs as the running header on every MD&A page: 50
  flattened occurrences). The full Item 7
  marker never occurs as a body heading. The end marker is
  absent after the true MD&A start in EVERY representation:
  a whitespace-insensitive search over the whole flattened
  filing finds the end marker only at 239254, 397253,
  397434 — all before 434084 — and the only raw-HTML
  "Quantitative" occurrences after the title block are body
  prose ("Quantitative and qualitative risks are assessed
  ...") and an XBRL tag name. Item 7A is satisfied by the
  MARKET RISK MANAGEMENT subsection inside the MD&A
  (flattened 715343), so JPM has no end boundary under the
  fixed markers and stays UNKNOWN with the corrected reason.
  No Item 8 substitution is made: it is not pre-registered,
  and it would be tuning the extraction to force a
  conversion.

Pure functions, stdlib only. No network anywhere: every
function reads passed-in text.
"""

from __future__ import annotations

import html as _html
import re
from html.parser import HTMLParser

# Block-level tags: a new block starts (and the previous one
# ends) at each of these. Inline tags (span, a, b, i, em,
# strong, font, u, sup, sub, small, ...) never break a block
# — their text is joined with NO separator, which is the
# whole point: a word split across <span> elements is
# recovered whole, where html_to_text inserts a space.
BLOCK_TAGS = frozenset({
    "p", "div", "td", "tr", "table", "li", "ul", "ol",
    "h1", "h2", "h3", "h4", "h5", "h6", "section",
    "article", "header", "footer", "blockquote", "pre",
    "thead", "tbody", "tfoot", "hr",
})


def _search_text(text):
    """Text as searched for markers: curly apostrophes mapped
    to straight (mirrors
    ``scripts/fetch_annual_mda_20_1._search_text`` for SEARCH
    ONLY — the mapping is duplicated here because this module
    must not import a script). Same length as ``text``, so
    search offsets are offsets into the searched text."""
    return text.replace("\u2019", "'").replace("\u2018", "'")


def _collapse(parts):
    """Join a block's (text, in_anchor, href) parts with NO
    separator and collapse every whitespace run to one
    space, stripped.

    Returns (text, anchor_flags, raw_index, anchor_hrefs)
    where ``anchor_flags[i]`` says whether collapsed
    character ``i`` sat inside an ``<a>`` element,
    ``raw_index[i]`` is its index in the raw joined text,
    and ``anchor_hrefs[i]`` is the ``href`` of the ``<a>``
    element it sat inside (None outside one; Round 28.1
    additive extension — the heading-plus-subsection-label
    rule's anchor-target consistency check needs the link
    target, not just the fact of a link). A collapsed space
    carries the anchor flag and href of the whitespace
    run's first character (a space is never part of a
    marker, so neither ever decides a classification).
    Parts given as (text, in_anchor) pairs are accepted
    with href None."""
    raw = "".join(part[0] for part in parts)
    flags = []
    hrefs = []
    for part in parts:
        flags.extend([part[1]] * len(part[0]))
        hrefs.extend(
            [part[2] if len(part) > 2 else None] * len(part[0]))
    out = []
    mapping = []
    i = 0
    n = len(raw)
    while i < n:
        if raw[i].isspace():
            j = i
            while j < n and raw[j].isspace():
                j += 1
            if out:
                out.append(" ")
                mapping.append(i)
            i = j
        else:
            out.append(raw[i])
            mapping.append(i)
            i += 1
    if out and out[-1] == " ":
        out.pop()
        mapping.pop()
    return ("".join(out), [flags[m] for m in mapping], mapping,
            [hrefs[m] for m in mapping])


class _BlockParser(HTMLParser):
    """Collect block-level elements with their joined inline
    text, anchor flags, and HTML offsets."""

    def __init__(self, line_offsets):
        super().__init__(convert_charrefs=True)
        self._line_offsets = line_offsets
        self._open = []
        # Stack of open <a> hrefs (Round 28.1): the current
        # link target for anchor-target consistency checks.
        self._anchors = []
        self._current = None
        self.blocks = []

    def _anchor_href(self):
        return self._anchors[-1] if self._anchors else None

    def _pos(self):
        lineno, col = self.getpos()
        return self._line_offsets[lineno - 1] + col

    def _flush(self):
        if self._current is None:
            return
        text, flags, mapping, hrefs = _collapse(
            self._current["parts"])
        if text:
            self.blocks.append({
                "tag": self._current["tag"],
                "attrs": self._current["attrs"],
                "text": text,
                "html_start": self._current["html_start"],
                "html_end": self._pos(),
                "anchor_flags": flags,
                "anchor_hrefs": hrefs,
                "raw_mapping": mapping,
                "parts": self._current["parts"],
            })
        self._current = None

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK_TAGS:
            self._flush()
            self._current = {
                "tag": tag,
                "attrs": dict(attrs),
                "html_start": self._pos(),
                "parts": [],
            }
        elif tag == "br":
            if self._current is not None:
                self._current["parts"].append(
                    (" ", "a" in self._open, self._anchor_href()))
        if tag == "a":
            self._anchors.append(dict(attrs).get("href"))
        self._open.append(tag)

    def handle_endtag(self, tag):
        if tag in BLOCK_TAGS:
            self._flush()
        if tag == "a" and self._anchors:
            self._anchors.pop()
        if tag in self._open:
            self._open.remove(tag)

    def handle_data(self, data):
        if self._current is not None:
            self._current["parts"].append(
                (data, "a" in self._open, self._anchor_href()))


def parse_html_blocks(html_text):
    """Parse ``html_text`` into blocks.

    Returns one dict per non-empty block, in document order:
    ``tag`` (the block tag), ``attrs`` (the block tag's
    attributes, so a heading's ``id`` is visible), ``text``
    (the block's inline content joined with NO separator,
    whitespace collapsed), ``html_start`` / ``html_end``
    (offsets into ``html_text``), ``anchor_flags`` (per
    character of ``text``: inside an ``<a>`` element or not),
    ``anchor_hrefs`` (per character: the ``href`` of the
    ``<a>`` element it sat inside, or None — Round 28.1),
    and ``parts`` (the raw (text, in_anchor, href) pieces,
    kept for audit). Text outside any block-level element is ignored
    (a filing's inline-XBRL header carries no headings).
    """
    line_offsets = [0]
    for match in re.finditer("\n", html_text):
        line_offsets.append(match.start() + 1)
    parser = _BlockParser(line_offsets)
    parser.feed(html_text)
    parser.close()
    parser._flush()
    return parser.blocks


def find_marker_occurrences(blocks, marker):
    """Every occurrence of ``marker`` in the blocks' joined
    texts (case-insensitive, curly apostrophes mapped for
    search).

    Returns one dict per occurrence: ``block_index`` (index
    into ``blocks``), ``span_start`` / ``span_end`` (offsets
    into the block's ``text``), ``matched`` (the exact block
    text matched), ``in_anchor`` (True when every
    non-space character of the matched text sat inside an
    ``<a>`` element — a Table of Contents link or a
    cross-reference link, never a section heading), and
    ``anchor_href`` (Round 28.1 additive: the single
    ``href`` every non-space character of an in-anchor
    match sat inside, or None when the match is not
    in-anchor or spans more than one link target). No
    classification is done here: the caller classifies with
    the existing flattened-text rules plus the two
    HTML-specific rules (in-anchor is a mention; a marker
    that ends its block, outside an ``<a>``, is a title
    line)."""
    hay_needle = _search_text(marker).lower()
    found = []
    for index, block in enumerate(blocks):
        hay = _search_text(block["text"]).lower()
        start = hay.find(hay_needle)
        while start != -1:
            end = start + len(hay_needle)
            raw = block["raw_mapping"][start:end]
            flags = block["anchor_flags"][start:end]
            in_anchor = all(
                flag for flag, ch in zip(flags, block["text"][start:end])
                if not ch.isspace()) if raw else False
            hrefs = block.get("anchor_hrefs") or []
            distinct = {
                hrefs[i]
                for i in range(start, min(end, len(hrefs)))
                if not block["text"][i].isspace()
                and hrefs[i] is not None}
            anchor_href = (
                distinct.pop()
                if in_anchor and len(distinct) == 1 else None)
            found.append({
                "block_index": index,
                "span_start": start,
                "span_end": end,
                "matched": block["text"][start:end],
                "in_anchor": in_anchor,
                "anchor_href": anchor_href,
            })
            start = hay.find(hay_needle, end)
    return found


def _despaced(text):
    """Whitespace-insensitive form of ``text`` (curly
    apostrophes mapped, lower-cased), plus the position
    table mapping each de-spaced index back to an index in
    ``text``."""
    mapped = _search_text(text).lower()
    nospace = []
    pos = []
    for i, ch in enumerate(mapped):
        if not ch.isspace():
            nospace.append(ch)
            pos.append(i)
    return "".join(nospace), pos


def despaced_flat_spans(needle_text, flat_text):
    """All flattened-text spans matching ``needle_text``
    ignoring whitespace (case-insensitive, curly apostrophes
    mapped).

    A word split across ``<span>`` elements lands in the
    flattened text with a spurious space inside it ("QUALITAT
    IVE"), so an exact search misses it and a
    whitespace-insensitive search is the mapping. Returns the
    list of (span_start, span_end) in ``flat_text`` — empty
    when the text is absent in every representation, several
    when it recurs (a running header). The caller decides
    what a non-unique result means; this function never
    guesses."""
    key, _ = _despaced(needle_text)
    hay, pos = _despaced(flat_text)
    spans = []
    start = hay.find(key)
    while start != -1:
        spans.append((pos[start],
                      pos[start + len(key) - 1] + 1))
        start = hay.find(key, start + 1)
    return spans


def despaced_flat_span(needle_text, flat_text):
    """The unique flattened-text span matching
    ``needle_text`` ignoring whitespace, or (None, reason).

    Returns (span, None) when exactly one match exists, and
    (None, reason) when there are zero matches ("absent from
    the flattened text in every representation") or more than
    one ("N matches in the flattened text — ambiguous, text
    alone cannot locate it"). A span this function rejects is
    NOT located — the caller records the reason instead of
    freezing on a guessed offset."""
    spans = despaced_flat_spans(needle_text, flat_text)
    if len(spans) == 1:
        return spans[0], None
    if not spans:
        return None, ("absent from the flattened text in every "
                      "representation (no whitespace-insensitive "
                      "match)")
    return None, (f"{len(spans)} matches in the flattened text "
                  "— ambiguous, text alone cannot locate it")


# --- Provenance flattening --------------------------------------
# ``flatten_with_provenance`` replays the standard flattening
# (``toolkit.guidance.html_to_text`` + ``redact_contact_emails``
# + ``normalize_text``) while tracking, for every flattened
# character, the HTML offset it came from — so a block maps
# to its flattened span by POSITION, even when its text
# recurs. The replay must be byte-identical to the standard
# pipeline: the caller verifies that before trusting any
# span it produces. Entity handling uses ``html.unescape``
# itself as the oracle on each candidate, so no entity form
# is reimplemented by hand.

_TAG_RE = re.compile(r"<[^>]+>")
_ENTITY_RE = re.compile(
    r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]{0,31});?")
_WHITESPACE_RE = re.compile(r"\s+")
# The same shape as the secrets gate's email pattern
# (``toolkit.guidance._EMAIL_RE``): any address in a recorded
# exhibit would fail the gate, so redaction here must match
# ``redact_contact_emails`` exactly.
_EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _collapse_runs(text, prov):
    """Collapse every whitespace run in ``text`` to one
    space and strip the ends — exactly ``re.sub(r"\\s+",
    " ", text).strip()`` — carrying the parallel provenance
    list along (a collapsed space takes the provenance of
    its run's first character)."""
    out_text = []
    out_prov = []
    pos = 0
    for match in _WHITESPACE_RE.finditer(text):
        out_text.append(text[pos:match.start()])
        out_prov.extend(prov[pos:match.start()])
        out_text.append(" ")
        out_prov.append(prov[match.start()])
        pos = match.end()
    out_text.append(text[pos:])
    out_prov.extend(prov[pos:])
    text = "".join(out_text)
    prov = out_prov
    if text.startswith(" "):
        text = text[1:]
        prov = prov[1:]
    if text.endswith(" "):
        text = text[:-1]
        prov = prov[:-1]
    return text, prov


def flatten_with_provenance(html_text):
    """Replay the standard flattening with provenance.

    Returns (text, provenance) where ``text`` is byte-identical
    to ``normalize_text(redact_contact_emails(html_to_text
    (html_text)))`` and ``provenance[i]`` is the HTML offset
    the ``i``-th character of ``text`` came from (a tag
    replacement space takes its tag's offset; an entity
    replacement takes its entity's offset; a redaction
    replacement takes the email's offset; a collapsed space
    takes its whitespace run's first offset). The caller
    MUST verify the byte-identity against the standard
    pipeline before trusting any span from ``provenance``.
    """
    # Step 1: tags -> one space (``html_to_text``'s
    # ``re.sub(r"<[^>]+>", " ", html_text)``).
    text = []
    prov = []
    pos = 0
    for match in _TAG_RE.finditer(html_text):
        text.append(html_text[pos:match.start()])
        prov.extend(range(pos, match.start()))
        text.append(" ")
        prov.append(match.start())
        pos = match.end()
    text.append(html_text[pos:])
    prov.extend(range(pos, len(html_text)))
    text = "".join(text)
    # Step 2: unescape (``html.unescape``), one candidate at
    # a time, with ``html.unescape`` itself as the oracle:
    # a candidate it leaves unchanged is not an entity and
    # is emitted literally.
    out_text = []
    out_prov = []
    pos = 0
    for match in _ENTITY_RE.finditer(text):
        out_text.append(text[pos:match.start()])
        out_prov.extend(prov[pos:match.start()])
        replacement = _html.unescape(match.group(0))
        if replacement == match.group(0):
            out_text.append(match.group(0))
            out_prov.extend(prov[match.start():match.end()])
        else:
            out_text.append(replacement)
            out_prov.extend(
                [prov[match.start()]] * len(replacement))
        pos = match.end()
    out_text.append(text[pos:])
    out_prov.extend(prov[pos:])
    text = "".join(out_text)
    prov = out_prov
    # Step 3: collapse whitespace runs, strip
    # (``re.sub(r"\\s+", " ", ...).strip()``).
    text, prov = _collapse_runs(text, prov)
    # Step 4: redact contact emails (``redact_contact_emails``).
    out_text = []
    out_prov = []
    pos = 0
    for match in _EMAIL_RE.finditer(text):
        out_text.append(text[pos:match.start()])
        out_prov.extend(prov[pos:match.start()])
        out_text.append("[email redacted]")
        out_prov.extend(
            [prov[match.start()]] * len("[email redacted]"))
        pos = match.end()
    out_text.append(text[pos:])
    out_prov.extend(prov[pos:])
    text = "".join(out_text)
    prov = out_prov
    # Step 5: normalise (``normalize_text``): nbsp -> space
    # and en/em dash -> hyphen are 1:1, then collapse
    # whitespace runs and strip.
    text = text.replace("\u00a0", " ")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text, prov = _collapse_runs(text, prov)
    return text, prov


def block_flat_span(blocks, index, flat_text, provenance,
                    html_len):
    """The flattened-text span of one block, by HTML position.

    The block's flattened characters are the ones whose
    provenance lies in [this block's ``html_start``, the next
    block's ``html_start``) (or the end of the HTML for the
    last block), trimmed of leading/trailing whitespace. The
    span is accepted ONLY when its whitespace-insensitive
    form equals the block's text — a slice that does not
    match the block is refused, never returned. Returns
    (span, None) or (None, reason)."""
    start_html = blocks[index]["html_start"]
    end_html = (blocks[index + 1]["html_start"]
                if index + 1 < len(blocks) else html_len)
    indices = [i for i, offset in enumerate(provenance)
               if start_html <= offset < end_html]
    if not indices:
        return None, ("no flattened text maps to this block "
                      "(empty provenance range)")
    start, end = indices[0], indices[-1] + 1
    while start < end and flat_text[start].isspace():
        start += 1
    while end > start and flat_text[end - 1].isspace():
        end -= 1
    if start >= end:
        return None, ("block maps to whitespace only in the "
                      "flattened text")
    block_key, _ = _despaced(blocks[index]["text"])
    slice_key, _ = _despaced(flat_text[start:end])
    if block_key != slice_key:
        return None, ("mapped flattened slice does not match "
                      "the block text (whitespace-insensitive)")
    return (start, end), None
