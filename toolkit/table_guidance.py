"""Forecast-table reader for company guidance — Round 15, PR 15.1.

The Toyota earnings 6-K exhibit states its FY2027 forecast as a
table in millions of yen, not as prose ranges, so the prose
parser in ``toolkit.guidance`` returns no figure for it (the
14.3 published failure). This module reads that one table
structurally — from its layout, never its values — and every
figure it emits carries its source span (offsets into the
exhibit text), the same span discipline as the prose parser. A
figure with no span is never emitted.

Rule (pre-registered in ``docs/round-15-protocol.md`` §15.1,
fixed before the Toyota fixture was run through it):
1. Locate the section: regex ``Forecast of Consolidated Results
   for FY(\\d{4})``. The captured year is the horizon label
   (``FY{YYYY}``). The section runs from that match to the next
   ``(Note)`` marker.
2. Metric labels (fixed vocabulary — the table's own header
   labels, in the order they appear in the header): "Sales
   revenues", "Operating income", "Income before income taxes",
   "Net income attributable to Toyota Motor Corporation",
   "Earnings per share attributable to Toyota Motor Corporation
   - Basic". Each label must occur exactly once in the header
   area (between the section header and the units line); a
   label that does not occur means that metric is UNKNOWN, not
   guessed. A label occurring more than once makes column
   attribution ambiguous, so the reader refuses the whole
   table rather than risk a figure under the wrong metric.
3. Units line: after the last label, the tokens "Million yen"
   (each followed by "%") for the first four metrics and "Yen"
   for EPS. Recorded per metric: first four "JPY million", EPS
   "JPY" per share. A unit token the rule does not recognise
   ("Billion yen", for example) is handled by the same pattern
   — the magnitude word accompanying the currency word is
   recorded (lowercased, as in the prose parser's "JPY
   trillion") — never hardcoded to "Million yen".
4. Data row: the row starting with "Full-year". The numbers
   after it are consumed in order as (value, %change) pairs
   for the first four metrics, then a single value for EPS.
   The %change is the change from the prior fiscal year stated
   in the section header ("(% of change from FY2026)"); it is
   recorded as a qualifier on the figure, not a second figure.
5. Every figure carries a span: the offsets of its value token
   in the exhibit text (``span_start``, ``span_end``,
   ``exhibit_text[span_start:span_end] == value token``).

The reader is proven on synthetic tables BEFORE the Toyota run
— different fiscal year, different figures, a "Billion yen"
unit table, a table with one metric missing (that metric
UNKNOWN), and a table with no "Full-year" row (whole table
UNKNOWN). See ``tests/test_table_guidance_15_1.py``.

Cross-check (b) helper: ``table_b_sales_revenues_billions``
locates the supplementary table's "Sales Revenues (billions of
yen)" row and returns its final numeric token — the Table B
forecast, in billions of yen. Agreement with Table A means
Table A sales-revenues value == Table B value x 1000. The
helper is a fixed locator (literal row label, final token
before the next row label); it never tunes the reader.

Round 16, PR 16.3 (protocol §16.3) generalises the reader with
a second shape, the column-oriented supplementary table
(Table B), via the parameterised entry point ``parse_table``:
``parse_forecast_table`` is Table A, unchanged;
``parse_supplementary_table`` is Table B. The Table B rule,
fixed in the protocol before the Toyota fixture was run
through it:

1. Locate the supplementary table: regex ``Supplemental
   Material for Financial Results for FY(\\d{4})``. The
   captured year is the horizon label (``FY{YYYY}``). The
   table runs from that match to the next "Table of Contents"
   marker, or the end of the exhibit text.
2. Forecast column (fixed): the column-header area — between
   the table header and the first metric row — must contain
   the token "Forecast". If not, UNKNOWN with that reason.
3. Metric rows (fixed labels): "Sales Revenues (billions of
   yen)" and "Operating Income (billions of yen)". Each label
   must occur exactly once in the table region (else that
   metric is UNKNOWN); more than once refuses the whole
   table (the same ambiguity guard as Table A). All other
   rows are NOT parsed this round — out of scope. The label
   stem ("Sales Revenues", "Operating Income") is the fixed
   part; the parenthetical is read from the table via the
   fixed units map of step 5 — the map lists "(millions of
   yen)" and bare "(yen)" as well as "(billions of yen)",
   and the synthetic-first list requires a "millions of yen"
   table, so a reader matching only the literal "(billions
   of yen)" string could never parse it and the map would be
   unreachable. A figure's ``metric`` is the full label as
   it occurs in the exhibit.
4. Row values: the numbers following a metric label up to
   the next non-numeric label token belong to that row. The
   forecast value is the LAST numeric token in the row
   segment. A row with fewer than 2 numbers is UNKNOWN for
   that metric.
5. Units from the label's parenthetical — "(billions of
   yen)" -> "JPY billion", "(millions of yen)" -> "JPY
   million", bare "(yen)" -> "JPY". Fixed units map.
6. Every figure carries a span; a figure with no span is
   never emitted. Figures carry ``"source": "table"`` and
   the table identifier (``"table_b"``).

One documented interpretation of step 1: the regex matches
more than the table in the frozen Toyota exhibit — it also
matches the contents-page reference ("Supplemental Material
for Financial Results for FY2027 First Half -1- Table of
Contents", whose region to the next marker is 70 characters
with no metric row) and the other supplementary pages
(vehicle production; R&D and depreciation), none of which
carries either fixed metric label. "Locate the supplementary
table" is therefore read structurally: the reader takes the
first match whose region (to the next "Table of Contents"
marker) contains at least one of the two fixed metric
labels. The scan never inspects a value — only the presence
of the fixed labels — and the literal first-match reading
would select a contents-page line, which is not a table.
If no match's region carries a label, the result is UNKNOWN
with that reason.
"""

from __future__ import annotations

import re

__all__ = [
    "METRIC_LABELS",
    "TABLE_B_LABELS",
    "parse_forecast_table",
    "parse_supplementary_table",
    "parse_table",
    "table_b_sales_revenues_billions",
]

# The table's own header labels, in the order they appear in
# the header. The last label is EPS: it takes a single value
# (no %change pair) and its unit is a bare currency word.
METRIC_LABELS = (
    "Sales revenues",
    "Operating income",
    "Income before income taxes",
    "Net income attributable to Toyota Motor Corporation",
    ("Earnings per share attributable to Toyota Motor Corporation"
     " - Basic"),
)

_EPS_LABEL = METRIC_LABELS[-1]

_SECTION_RE = re.compile(
    r"Forecast of Consolidated Results for FY(\d{4})")
_PRIOR_YEAR_RE = re.compile(r"\(% of change from FY(\d{4})\)")
_NOTE_RE = re.compile(r"\(Note\)")
# A magnitude word plus the currency word ("Million yen",
# "Billion yen"), or a bare currency word ("Yen" for EPS).
_UNIT_TOKEN_RE = re.compile(r"([A-Za-z]+)?\s*yen\b", re.IGNORECASE)
_NUMBER_RE = re.compile(r"-?[\d,]+(?:\.\d+)?")
_FULL_YEAR_RE = re.compile(r"Full-year\b")

_TABLE_B_LABEL = "Sales Revenues (billions of yen)"
_TABLE_B_NEXT_LABEL = "Geographic Information"

# Table B (Round 16, PR 16.3): the column-oriented
# supplementary table. Fixed metric labels, fixed units map
# (from the label's parenthetical, never hardcoded to one
# magnitude), fixed section regex and region bound. The label
# stem is the fixed part of each metric label; the
# parenthetical is read from the table and mapped below.
_TABLE_B_SECTION_RE = re.compile(
    r"Supplemental Material for Financial Results for FY(\d{4})")
_TABLE_B_TOC_RE = re.compile(r"Table of Contents")
_TABLE_B_FORECAST_RE = re.compile(r"Forecast\b")
TABLE_B_LABELS = (
    "Sales Revenues (billions of yen)",
    "Operating Income (billions of yen)",
)
_TABLE_B_LABEL_STEMS = ("Sales Revenues", "Operating Income")
_TABLE_B_STEM_RES = {
    stem: re.compile(re.escape(stem) + r" \(([^)]*)\)")
    for stem in _TABLE_B_LABEL_STEMS
}
_TABLE_B_UNITS = {
    "billions of yen": "JPY billion",
    "millions of yen": "JPY million",
    "yen": "JPY",
}
_TOKEN_RE = re.compile(r"\S+")


def _normalize(text):
    """Collapse whitespace and normalise dashes, exactly as
    ``toolkit.guidance.normalize_text`` — the fixture stores
    text already normalised by it, so spans are offsets into
    the stored text. Idempotent on already-normalised text."""
    text = text.replace("\u00a0", " ")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", text).strip()


def _number(raw):
    return float(raw.replace(",", ""))


def _count_occurrences(haystack, needle):
    """Case-insensitive count of ``needle`` in ``haystack``."""
    return len(re.findall(re.escape(needle), haystack,
                          flags=re.IGNORECASE))


def _unit_for_token(match):
    """Unit string for one units-line token: "JPY million" for
    a magnitude + yen token, "JPY" for a bare "Yen" token. The
    magnitude word is recorded (lowercased, as in the prose
    parser's "JPY trillion"), never hardcoded to "million"."""
    magnitude = match.group(1)
    if magnitude is None:
        return "JPY"
    return f"JPY {magnitude.lower()}"


def parse_forecast_table(text):
    """Parse one forecast table from normalised exhibit text.

    Returns ``{"status": "grounded", "horizon": "FY{YYYY}",
    "figures": [...], "reason": None}`` when at least one
    figure parses with a span, else ``{"status": "UNKNOWN",
    "horizon": ... or None, "figures": [], "reason": ...}``
    naming what is missing (no forecast section, no
    "Full-year" row, no metric label found, or no figures).
    Each figure carries ``metric``, ``horizon``, ``value``,
    ``unit``, ``currency``, ``qualifier`` (the %change from
    the prior fiscal year, or None for EPS), the source span
    (``span_start``, ``span_end``, ``span_text``), and
    ``"source": "table"``.
    """
    text = _normalize(text)
    section = _SECTION_RE.search(text)
    if section is None:
        return {"status": "UNKNOWN", "horizon": None,
                "figures": [],
                "reason": "no forecast table section "
                          "('Forecast of Consolidated Results "
                          "for FY{YYYY}') in the exhibit text"}
    year = section.group(1)
    horizon = f"FY{year}"
    note = _NOTE_RE.search(text, section.end())
    section_end = note.start() if note is not None else len(text)
    section_text = text[section.end():section_end]

    # The units line starts at the first yen token after the
    # section header; the header area is everything before it.
    first_unit = _UNIT_TOKEN_RE.search(section_text)
    if first_unit is None:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "forecast table section carries no "
                          "units line (no 'yen' token after the "
                          "section header)"}
    header_area = section_text[:first_unit.start()]

    # Each label must occur exactly once in the header area.
    # A label that does not occur means that metric is UNKNOWN
    # (its column is absent from the table, so the remaining
    # metrics still consume positionally). A label occurring
    # more than once makes column attribution ambiguous — the
    # reader refuses the whole table rather than risk emitting
    # a figure under the wrong metric.
    present = []
    for label in METRIC_LABELS:
        count = _count_occurrences(header_area, label)
        if count > 1:
            return {"status": "UNKNOWN", "horizon": horizon,
                    "figures": [],
                    "reason": "forecast table metric label "
                              f"{label!r} occurs {count} times "
                              "in the section header area "
                              "(expected exactly once)"}
        if count == 1:
            present.append(label)
    if not present:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "no forecast-table metric label occurs "
                          "exactly once in the section header area"}

    # Units, positionally: token i belongs to present metric i.
    units_area_end = section_end
    full_year = _FULL_YEAR_RE.search(text, section.end(),
                                     section_end)
    if full_year is not None:
        units_area_end = full_year.start()
    units_area = text[section.end() + first_unit.start():units_area_end]
    tokens = list(_UNIT_TOKEN_RE.finditer(units_area))
    units = {}
    for label, token in zip(present, tokens):
        units[label] = _unit_for_token(token)

    # The %change qualifier names the prior fiscal year from
    # the section header ("(% of change from FY2026)").
    prior = _PRIOR_YEAR_RE.search(section_text)
    prior_year = prior.group(1) if prior is not None else None

    if full_year is None:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": 'forecast table section carries no '
                          '"Full-year" data row'}
    # Number matches are found in the row substring, so their
    # offsets are relative to it: shift them onto the exhibit
    # text (the span discipline — a figure with no true span
    # is never emitted).
    row_start = full_year.end()
    row_text = text[row_start:section_end]
    numbers = list(_NUMBER_RE.finditer(row_text))

    figures = []
    index = 0
    for label in present:
        # Numbers are positional by column: consume this
        # metric's numbers even when it has no unit token (a
        # malformed units line must not shift every later
        # metric onto the wrong column); only emit a figure
        # when the unit is known.
        if index >= len(numbers):
            break
        value_match = numbers[index]
        index += 1
        if label == _EPS_LABEL:
            pct = None
        else:
            if index >= len(numbers):
                break
            pct = numbers[index].group(0)
            index += 1
        if label not in units:
            continue
        figure = {
            "metric": label,
            "horizon": horizon,
            "value": _number(value_match.group(0)),
            "unit": units[label],
            "currency": "JPY",
            "span_start": row_start + value_match.start(),
            "span_end": row_start + value_match.end(),
            "span_text": value_match.group(0),
            "source": "table",
        }
        if pct is None:
            figure["qualifier"] = None
        elif prior_year is not None:
            figure["qualifier"] = f"{pct}% vs FY{prior_year}"
        else:
            figure["qualifier"] = f"{pct}%"
        figures.append(figure)

    if not figures:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "forecast table 'Full-year' row carries "
                          "no consumable figure"}
    return {"status": "grounded", "horizon": horizon,
            "figures": figures, "reason": None}


def table_b_sales_revenues_billions(text):
    """Final numeric token of the supplementary table's "Sales
    Revenues (billions of yen)" row, in billions of yen — the
    Table B forecast (pre-registered cross-check (b): Table A
    sales-revenues value == Table B value x 1000). Returns
    None when the row is not found or carries no number."""
    text = _normalize(text)
    start = text.find(_TABLE_B_LABEL)
    if start < 0:
        return None
    end = text.find(_TABLE_B_NEXT_LABEL, start)
    row = text[start:len(text) if end < 0 else end]
    numbers = _NUMBER_RE.findall(row)
    if not numbers:
        return None
    return _number(numbers[-1])


def _table_b_locate(text):
    """Locate the supplementary table (protocol §16.3 step 1).

    Returns ``(match, region_start, region_end)`` for the
    first section-regex match whose region — from the match
    to the next "Table of Contents" marker, or the end of
    the exhibit text — contains at least one fixed Table B
    metric label (label stem plus parenthetical), or
    ``(None, None, None)`` when no match exists or no
    match's region carries a label. The scan never inspects
    a value.
    """
    matches = list(_TABLE_B_SECTION_RE.finditer(text))
    if not matches:
        return None, None, None
    for match in matches:
        toc = _TABLE_B_TOC_RE.search(text, match.end())
        region_end = toc.start() if toc is not None else len(text)
        region = text[match.start():region_end]
        if any(_TABLE_B_STEM_RES[stem].search(region) is not None
               for stem in _TABLE_B_LABEL_STEMS):
            return match, match.start(), region_end
    return None, None, None


def _table_b_row_numbers(text, label_end, region_end):
    r"""The number tokens following a metric label, in order,
    up to the next non-numeric label token: whitespace-delimited
    tokens from the label end, consumed while each token is a
    bare number (``-?[\d,]+(?:\\.\\d+)?`` full match — a
    parenthesised "(9.5" or a word token ends the run). Each
    entry is the (span_start, span_end, raw token) triple, in
    exhibit-text offsets."""
    segment = text[label_end:region_end]
    numbers = []
    for token in _TOKEN_RE.finditer(segment):
        if _NUMBER_RE.fullmatch(token.group(0)) is None:
            break
        numbers.append((label_end + token.start(),
                        label_end + token.end(),
                        token.group(0)))
    return numbers


def parse_supplementary_table(text):
    """Parse the column-oriented supplementary table (Table B)
    from normalised exhibit text (protocol §16.3).

    Returns ``{"status": "grounded", "horizon": "FY{YYYY}",
    "figures": [...], "reason": None, "table": "table_b",
    "metrics": {...}}`` when at least one metric row parses
    with a span, else ``{"status": "UNKNOWN", "horizon": ...
    or None, "figures": [], "reason": ...}`` naming what is
    missing (no supplementary table, no forecast column, a
    duplicated label refusing the whole table, or no row
    parsing). Each figure carries ``metric`` (the full label
    as it occurs in the exhibit), ``horizon``, ``value``,
    ``unit``, ``currency``, ``qualifier`` (None — Table B
    states no %change), the source span (``span_start``,
    ``span_end``, ``span_text``), ``"source": "table"`` and
    ``"table": "table_b"``. The per-stem ``metrics`` detail
    records each metric's own status, reason and number
    count, so a missing row is UNKNOWN for that metric, not
    guessed and not silent.
    """
    text = _normalize(text)
    match, region_start, region_end = _table_b_locate(text)
    if match is None:
        if not _TABLE_B_SECTION_RE.search(text):
            return {"status": "UNKNOWN", "horizon": None,
                    "figures": [],
                    "reason": "no supplementary table section "
                              "('Supplemental Material for "
                              "Financial Results for FY{YYYY}') "
                              "in the exhibit text",
                    "table": "table_b", "metrics": {}}
        return {"status": "UNKNOWN", "horizon": None,
                "figures": [],
                "reason": "no supplementary-table region carries "
                          "a Table B metric row ('Sales Revenues "
                          "(billions of yen)' or 'Operating Income "
                          "(billions of yen)')",
                "table": "table_b", "metrics": {}}
    year = match.group(1)
    horizon = f"FY{year}"
    region = text[region_start:region_end]

    # Each label stem must occur exactly once in the table
    # region. More than once makes attribution ambiguous —
    # refuse the whole table (the same guard as Table A). A
    # stem that does not occur means that metric is UNKNOWN,
    # recorded in the per-stem detail below.
    found = {stem: list(_TABLE_B_STEM_RES[stem].finditer(region))
             for stem in _TABLE_B_LABEL_STEMS}
    for stem in _TABLE_B_LABEL_STEMS:
        if len(found[stem]) > 1:
            return {"status": "UNKNOWN", "horizon": horizon,
                    "figures": [],
                    "reason": "supplementary table metric label "
                              f"{stem!r} occurs {len(found[stem])} "
                              "times in the table region "
                              "(expected exactly once)",
                    "table": "table_b", "metrics": {}}

    # Forecast column: the column-header area — between the
    # table header and the first metric row — must contain
    # the token "Forecast".
    first_row = min(
        found[stem][0].start()
        for stem in _TABLE_B_LABEL_STEMS if found[stem])
    header_area = text[match.end():region_start + first_row]
    if _TABLE_B_FORECAST_RE.search(header_area) is None:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "supplementary table carries no "
                          "'Forecast' token in the column-header "
                          "area (between the table header and the "
                          "first metric row)",
                "table": "table_b", "metrics": {}}

    figures = []
    metrics = {}
    for stem in _TABLE_B_LABEL_STEMS:
        if not found[stem]:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label does not occur in the "
                          "table region",
                "n_numbers": None, "value": None}
            continue
        label_match = found[stem][0]
        label = label_match.group(0)
        label_end = region_start + label_match.end()
        numbers = _table_b_row_numbers(text, label_end, region_end)
        if len(numbers) < 2:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric row carries fewer than 2 "
                          f"numbers ({len(numbers)})",
                "n_numbers": len(numbers), "value": None}
            continue
        unit = _TABLE_B_UNITS.get(
            label_match.group(1).strip().lower())
        if unit is None:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label parenthetical "
                          f"{label_match.group(1)!r} is not in "
                          "the fixed units map",
                "n_numbers": len(numbers), "value": None}
            continue
        # The forecast value is the LAST numeric token in the
        # row segment — the final (Forecast 12 months) column.
        span_start, span_end, raw = numbers[-1]
        value = _number(raw)
        figures.append({
            "metric": label,
            "horizon": horizon,
            "value": value,
            "unit": unit,
            "currency": "JPY",
            "qualifier": None,
            "span_start": span_start,
            "span_end": span_end,
            "span_text": raw,
            "source": "table",
            "table": "table_b",
        })
        metrics[stem] = {
            "status": "grounded",
            "reason": None,
            "n_numbers": len(numbers), "value": value}

    if not figures:
        reasons = "; ".join(
            f"{stem}: {detail['reason']}"
            for stem, detail in metrics.items())
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "supplementary table carries no "
                          f"parsable metric row ({reasons})",
                "table": "table_b", "metrics": metrics}
    return {"status": "grounded", "horizon": horizon,
            "figures": figures, "reason": None,
            "table": "table_b", "metrics": metrics}


def parse_table(text, shape):
    """Parameterised entry point (protocol §16.3): ``shape``
    is ``"table_a"`` (the row-wise forecast table, 15.1) or
    ``"table_b"`` (the column-oriented supplementary table).
    Anything else raises ``ValueError``."""
    if shape == "table_a":
        return parse_forecast_table(text)
    if shape == "table_b":
        return parse_supplementary_table(text)
    raise ValueError(
        f"unknown table shape {shape!r} "
        "(expected 'table_a' or 'table_b')")
