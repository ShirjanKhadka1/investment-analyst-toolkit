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

Round 17, PR 17.2 (protocol section 17.2) adds a third shape
via the same entry point, ``parse_table(text,
"table_b_subrows")`` (``parse_supplementary_table_extended``):
the 16.3 Table B reader is UNCHANGED — ``parse_supplementary_table``
still returns exactly its two rows — and the extended reader
parses, from the same FIRST table region (Supplemental 1;
Supplemental 2 is NOT parsed), three more parent rows
("Share of Profit (Loss) of Investments Accounted for Using
the Equity Method", "Income before Income Taxes", "Net
Income Attributable to Toyota Motor Corporation", same
exactly-once / last-token-forecast / fewer-than-2-UNKNOWN /
units-map rule), the geographic and business-segment
sub-rows under the Sales Revenues and Operating Income
parents (scoped by parent block, delimited by the
"Geographic Information" and "Business Segment" headers;
each fixed label exactly once WITHIN its sub-group, else
that sub-row UNKNOWN; a 10-number sub-row carries a
forecast as its last token, a 9-number sub-row has NO
forecast column and its forecast is UNKNOWN, never
guessed), and the two FX rows ("Yen to US Dollar Rate",
"Yen to Euro Rate", forecast assumption the number after
the literal token "as premise:" when present, else UNKNOWN,
unit "rate"). Ratio rows, the "Number of Employees" row,
dividend rows and share-repurchase rows are NOT parsed.
``check_table_b_subrow_sums`` runs the pre-registered sum
cross-checks (c)/(d) over an extended parse: for each of
the 9 period columns, the geographic (resp. segment)
sub-rows plus Elimination sum to the parent total within
+/-1.0 billion yen, for both parents.

Round 18, PR 18.2 (protocol §18.2) adds a fourth shape via
the same entry point, ``parse_table(text,
"table_b_supplemental_2")`` (``parse_supplemental_2_table``):
the Supplemental 2 region of the same frozen Toyota exhibit
— the "Supplemental 2" marker to the next "Supplemental \\d"
marker (Supplemental 3) or the end of the text, taking the
FIRST "Supplemental 2" marker whose region contains at least
one fixed Supplemental-2 label (the contents-page reference
carries no fixed label and is skipped, the same locator
pattern as 16.3). Three flow parent rows ("R&D Expenses",
"Depreciation Expenses", "Capital Expenditures", each with a
Forecast column — forecast the LAST numeric token) and three
balance-sheet parent rows ("Total Liquid Assets", "Total
Assets", "Toyota Motor Corporation Shareholders' Equity",
9 numbers, NO forecast column — forecast UNKNOWN, never
guessed), each label exactly once in the region (else that
metric UNKNOWN), fewer than 2 numbers UNKNOWN, units from
the parenthetical via the fixed map, the column-header area
between the region start and the first parent row required
to contain "Forecast" (else the whole region UNKNOWN).
Geographic sub-rows (Japan, North America, Europe, Asia,
Other — NO Elimination, NO business-segment sub-group)
parse within a parent's block, delimited by the "Geographic
Information" header, each label exactly once WITHIN its
sub-group (else that sub-row UNKNOWN); every fixture sub-row
has 9 numbers, so every sub-row forecast is UNKNOWN. A
trailing "(Note N)" after a row's numbers is NOT a value —
the numeric run ends at the non-numeric "(" token. Ratio
rows and subsidiary counts are NOT parsed.
``check_supplemental_2_subrow_sums`` runs the pre-registered
sum cross-checks (a)/(b): for each of the 9 period columns,
the five geographic sub-rows sum to the parent total within
+/-1.0 billion yen, for Depreciation Expenses and for
Capital Expenditures (no Elimination row — the five regions
sum directly). The three flow parents have no Table A
counterpart and are reported without a Table A cross-check.

Round 20, PR 20.2 (protocol §20.2) generalises two gates
and nothing else. The sum cross-checks
(``check_table_b_subrow_sums`` (c)/(d) and
``check_supplemental_2_subrow_sums`` (a)/(b)) run over
whatever number of period columns the parent row carries
(N >= 2, N = len(parent values) - 1, the last token being
the forecast column) within the SAME +/-1.0 billion yen
tolerance; a parent row carrying fewer than 2 period-column
values is still UNKNOWN (no columns to check). The current
9-column exhibit still passes with IDENTICAL values under
the generalised rule (see the regression recorded by
``scripts/revision_toyota_20_2.py``). The FX premise
pattern tolerates optional whitespace between the colon
and the number (see ``_TABLE_B_PREMISE_RE``). Both
functions take an explicit override for the historical
record: ``period_columns`` pins a fixed column count (9
reproduces the 19.2-fixed checks) and ``premise_re`` pins
a fixed premise pattern — the 19.2 module passes both, so
the published 19.2 table recomputes identically and the
19.2 section stays the historical record. The comparison
rule, the sub-row forecast rule (``_TABLE_B_SUBROW_PERIOD_
COLUMNS`` still governs only whether a sub-row carries a
forecast column) and every other reader are unchanged.
"""

from __future__ import annotations

import re

__all__ = [
    "METRIC_LABELS",
    "TABLE_B_LABELS",
    "TABLE_B_PARENT_STEMS_17_2",
    "TABLE_B_PARENT_STEMS_18_2",
    "check_supplemental_2_subrow_sums",
    "check_table_b_subrow_sums",
    "parse_forecast_table",
    "parse_supplemental_2_table",
    "parse_supplementary_table",
    "parse_supplementary_table_extended",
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

# Table B, Round 17, PR 17.2 (protocol section 17.2): the
# three additional parent rows, the sub-row label sets and
# the FX rows. The parent stems extend the 16.3 two; the
# sub-row labels are fixed, matched as whole-word phrases
# at the start of a row segment, longest-first so "All
# Other" wins over "Other".
TABLE_B_PARENT_STEMS_17_2 = (
    "Sales Revenues",
    "Operating Income",
    ("Share of Profit (Loss) of Investments Accounted for "
    "Using the Equity Method"),
    "Income before Income Taxes",
    "Net Income Attributable to Toyota Motor Corporation",
)
_TABLE_B_STEMS_17_2_RES = {
    stem: re.compile(re.escape(stem) + r" \(([^)]*)\)")
    for stem in TABLE_B_PARENT_STEMS_17_2
}
_TABLE_B_GEO_LABELS = (
    "Japan", "North America", "Europe", "Asia", "Other",
    "Elimination",
)
_TABLE_B_SEG_LABELS = (
    "Automotive", "Financial Services", "All Other",
    "Elimination",
)
_TABLE_B_GEO_HEADER = "Geographic Information"
_TABLE_B_SEG_HEADER = "Business Segment"
_TABLE_B_FX_LABELS = (
    "Yen to US Dollar Rate",
    "Yen to Euro Rate",
)
# Round 20, PR 20.2 (protocol §20.2 rule 2): the premise
# pattern tolerates optional whitespace between the colon
# and the number — "as premise:160" and "as premise: 160"
# both match. The single diff is the ``\s*`` after the
# colon; nothing else widens (no new label variants, no
# unit changes, no other whitespace positions). The
# 19.2-fixed pattern (no whitespace tolerated) is pinned in
# ``scripts/revision_toyota_19_2.py`` as ``PREMISE_RE_19_2``
# so the 19.2 section stays the historical record.
_TABLE_B_PREMISE_RE = re.compile(
    r"as premise:\s*(-?[\d,]+(?:\.\d+)?)")
# A sub-row carries one value per period column (9) plus,
# when present, a forecast column (10th token). Fewer than
# 9 numbers still parses its values; only the forecast is
# affected (UNKNOWN unless at least 10 numbers are present).
_TABLE_B_SUBROW_PERIOD_COLUMNS = 9
_TABLE_B_SUM_TOLERANCE = 1.0

# Table B, Round 18, PR 18.2 (protocol section 18.2): the
# Supplemental 2 table. The parent stems are the six fixed
# row labels; the first three are flow rows (10 numbers, the
# last token is the forecast column) and the last three are
# balance-sheet rows (9 numbers, NO forecast column — their
# forecast is UNKNOWN, never guessed). The geographic
# sub-row labels are fixed and carry NO Elimination row and
# NO business-segment sub-group — do not invent either.
TABLE_B_PARENT_STEMS_18_2 = (
    "R&D Expenses",
    "Depreciation Expenses",
    "Capital Expenditures",
    "Total Liquid Assets",
    "Total Assets",
    "Toyota Motor Corporation Shareholders' Equity",
)
_TABLE_B_FLOW_STEMS_18_2 = (
    "R&D Expenses",
    "Depreciation Expenses",
    "Capital Expenditures",
)
_TABLE_B_BALANCE_STEMS_18_2 = (
    "Total Liquid Assets",
    "Total Assets",
    "Toyota Motor Corporation Shareholders' Equity",
)
_TABLE_B_STEMS_18_2_RES = {
    stem: re.compile(re.escape(stem) + r" \(([^)]*)\)")
    for stem in TABLE_B_PARENT_STEMS_18_2
}
_TABLE_B_GEO_LABELS_18_2 = (
    "Japan", "North America", "Europe", "Asia", "Other",
)
_SUPPLEMENTAL_2_RE = re.compile(r"Supplemental 2\b")
_SUPPLEMENTAL_N_RE = re.compile(r"Supplemental \d")


def _normalize(text):
    """Collapse whitespace and normalise dashes, exactly as
    ``toolkit.guidance.normalize_text`` — the fixture stores
    text already normalised by it, so spans are offsets into
    the stored text. Idempotent on already-normalised text.
    Additionally normalises typographic apostrophes (U+2018 /
    U+2019) to the ASCII apostrophe: the Supplemental 2
    balance-sheet label reads "Shareholders' Equity" with a
    curly apostrophe in the stored text, and the fixed label
    stem is the ASCII form. Each replacement is one
    character for one character, so offsets into the stored
    text are preserved."""
    text = text.replace("\u00a0", " ")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = text.replace("\u2018", "'").replace("\u2019", "'")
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


def _table_b_locate(text, stems=None):
    """Locate the supplementary table (protocol §16.3 step 1).

    Returns ``(match, region_start, region_end)`` for the
    first section-regex match whose region — from the match
    to the next "Table of Contents" marker, or the end of
    the exhibit text — contains at least one fixed Table B
    metric label (label stem plus parenthetical), or
    ``(None, None, None)`` when no match exists or no
    match's region carries a label. The scan never inspects
    a value. ``stems`` defaults to the 16.3 two; the 17.2
    extended reader passes all five parent stems.
    """
    if stems is None:
        stems = _TABLE_B_LABEL_STEMS
    stem_res = {
        stem: _TABLE_B_STEMS_17_2_RES.get(stem)
        or _TABLE_B_STEM_RES[stem]
        for stem in stems
    }
    matches = list(_TABLE_B_SECTION_RE.finditer(text))
    if not matches:
        return None, None, None
    for match in matches:
        toc = _TABLE_B_TOC_RE.search(text, match.end())
        region_end = toc.start() if toc is not None else len(text)
        region = text[match.start():region_end]
        if any(stem_res[stem].search(region) is not None
               for stem in stems):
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


def _table_b_17_2_scan_group(text, group_start, group_end,
                           labels):
    """Scan one sub-group's text for the fixed sub-row labels.

    Tokens are walked left to right; at each position the
    labels are tried longest-first (by word count, then
    length), so "All Other" wins over "Other" and "North
    America" is one label, not "North" plus a stray word.
    A label match consumes the numbers following it (bare
    number tokens only — a leading "-" is a negative value,
    a word or parenthesised token ends the run). Returns
    ``{label: [occurrence, ...]}`` where each occurrence is
    ``{"values": [float, ...], "spans": [{"span_start",
    "span_end", "span_text"}, ...]}`` in row order.
    """
    ordered = sorted(labels,
                     key=lambda lab: (-len(lab.split()),
                                      -len(lab)))
    label_words = {lab: lab.split() for lab in ordered}
    tokens = list(_TOKEN_RE.finditer(text[group_start:group_end]))
    occurrences = {lab: [] for lab in labels}
    index = 0
    while index < len(tokens):
        matched = None
        for lab in ordered:
            words = label_words[lab]
            if index + len(words) > len(tokens):
                continue
            if [t.group(0) for t in
                    tokens[index:index + len(words)]] == words:
                matched = lab
                break
        if matched is None:
            index += 1
            continue
        values = []
        spans = []
        cursor = index + len(label_words[matched])
        while cursor < len(tokens):
            token = tokens[cursor]
            if _NUMBER_RE.fullmatch(token.group(0)) is None:
                break
            values.append(_number(token.group(0)))
            spans.append({
                "span_start": group_start + token.start(),
                "span_end": group_start + token.end(),
                "span_text": token.group(0)})
            cursor += 1
        occurrences[matched].append(
            {"values": values, "spans": spans})
        index = cursor
    return occurrences


def _table_b_17_2_fx(text, region, region_start, bound_end,
                     premise_re=None):
    """Parse the two fixed FX rows in the table region.

    Each label must occur exactly once in the region; the
    values are the plain numbers following the label up to
    the next non-numeric label token; the forecast
    assumption is the number after the literal token "as
    premise:" when present in the row's run (bounded by the
    next FX label, the first parent row, or the region
    end), else the forecast is UNKNOWN. Units: none — a
    rate, not a currency amount — recorded as
    ``"unit": "rate"``. Returns ``{label: record}``.
    ``premise_re`` pins the premise pattern: ``None`` uses
    the module's spacing-tolerant ``_TABLE_B_PREMISE_RE``
    (protocol §20.2 rule 2); the 19.2 module passes its
    fixed pattern so the 19.2 table recomputes identically.
    """
    premise_pattern = (_TABLE_B_PREMISE_RE if premise_re is None
                       else premise_re)
    fx = {}
    parent_starts = [
        m.start() for stem in TABLE_B_PARENT_STEMS_17_2
        for m in _TABLE_B_STEMS_17_2_RES[stem].finditer(region)]
    for label in _TABLE_B_FX_LABELS:
        positions = [m.start() for m in re.finditer(
            re.escape(label), region)]
        record = {
            "label": label, "status": "UNKNOWN",
            "values": [], "n_numbers": None, "forecast": None,
            "forecast_span_start": None,
            "forecast_span_end": None,
            "forecast_span_text": None,
            "unit": "rate", "currency": None,
            "source": "table", "table": "table_b",
            "reason": None, "value_spans": []}
        if not positions:
            record["reason"] = (
                "FX label does not occur in the table region")
            fx[label] = record
            continue
        if len(positions) > 1:
            record["reason"] = (
                f"FX label occurs {len(positions)} times in the "
                "table region (expected exactly once)")
            fx[label] = record
            continue
        label_end = region_start + positions[0] + len(label)
        numbers = _table_b_row_numbers(
            text, label_end, region_start + bound_end)
        if not numbers:
            record["reason"] = (
                "FX row carries no numbers")
            fx[label] = record
            continue
        record["values"] = [_number(raw) for _, _, raw in numbers]
        record["n_numbers"] = len(numbers)
        record["value_spans"] = [
            {"span_start": s, "span_end": e, "span_text": raw}
            for s, e, raw in numbers]
        # The premise token follows the value run and
        # precedes the next FX label, the first parent row
        # or the region end — whichever comes first.
        later = [region_start + p for p in positions[1:]]
        later += [region_start + p for p in parent_starts
                  if region_start + p > label_end]
        premise_end = min(later) if later else \
            region_start + bound_end
        premise = premise_pattern.search(
            text, label_end, premise_end)
        if premise is None:
            record["status"] = "grounded"
            record["reason"] = (
                "no 'as premise:' forecast assumption in the "
                "row; forecast UNKNOWN")
        else:
            record["status"] = "grounded"
            record["forecast"] = _number(premise.group(1))
            record["forecast_span_start"] = premise.start(1)
            record["forecast_span_end"] = premise.end(1)
            record["forecast_span_text"] = premise.group(1)
        fx[label] = record
    return fx


def parse_supplementary_table_extended(text, premise_re=None):
    """Parse the supplementary table (Table B) with the
    Round 17, PR 17.2 extension (protocol §17.2).

    The FIRST table region only (Supplemental 1 — the
    16.3 locator, with all five parent stems). Besides the
    16.3 two parent rows, three more parent rows parse
    under the same rule (each label exactly once in the
    region, else that metric UNKNOWN; forecast the LAST
    numeric token; fewer than 2 numbers UNKNOWN; units
    from the parenthetical via the fixed map). Sub-rows
    parse within each parent metric's block (text from the
    end of the parent's row to the start of the next parent
    label): the "Geographic Information" and "Business
    Segment" headers delimit sub-groups, each fixed label
    exactly once WITHIN its sub-group (else that sub-row
    UNKNOWN); a sub-row with 10 numbers carries a forecast
    (last token), a sub-row with 9 numbers has NO forecast
    column — its last token is the first-half actual and
    the forecast is UNKNOWN, never guessed. FX rows parse
    per ``_table_b_17_2_fx``. Ratio rows, the "Number of
    Employees" row, dividend rows and share-repurchase rows
    are NOT parsed.

    Returns the 16.3 shape plus ``"sub_rows"`` (one record
    per fixed label of each sub-group that exists in a
    parent's block), ``"fx"`` (one record per fixed FX
    label) and per-stem ``"metrics"`` detail that also
    carries each parent row's full ``"values"`` list (the
    9 period columns plus the forecast token) for the sum
    cross-checks. ``"figures"`` is the five parent figures
    (or fewer, when a parent is UNKNOWN); the 16.3 two-row
    result is untouched — see ``parse_supplementary_table``.
    ``premise_re`` pins the FX premise pattern (``None`` uses
    the module's spacing-tolerant pattern, protocol §20.2
    rule 2; the 19.2 module passes its fixed pattern).
    """
    text = _normalize(text)
    match, region_start, region_end = _table_b_locate(
        text, stems=TABLE_B_PARENT_STEMS_17_2)
    if match is None:
        if not _TABLE_B_SECTION_RE.search(text):
            reason = ("no supplementary table section "
                      "('Supplemental Material for Financial "
                      "Results for FY{YYYY}') in the exhibit text")
        else:
            reason = ("no supplementary-table region carries "
                      "a Table B metric row")
        return {"status": "UNKNOWN", "horizon": None,
                "figures": [], "reason": reason,
                "table": "table_b", "metrics": {},
                "sub_rows": [], "fx": {}}
    year = match.group(1)
    horizon = f"FY{year}"
    region = text[region_start:region_end]

    # Each parent label stem must occur exactly once in the
    # table region. More than once refuses the whole table
    # (the same ambiguity guard as 16.3); absent means that
    # metric is UNKNOWN, recorded in the per-stem detail.
    found = {stem: list(_TABLE_B_STEMS_17_2_RES[stem].finditer(
        region)) for stem in TABLE_B_PARENT_STEMS_17_2}
    for stem in TABLE_B_PARENT_STEMS_17_2:
        if len(found[stem]) > 1:
            return {"status": "UNKNOWN", "horizon": horizon,
                    "figures": [],
                    "reason": "supplementary table metric label "
                              f"{stem!r} occurs {len(found[stem])} "
                              "times in the table region "
                              "(expected exactly once)",
                    "table": "table_b", "metrics": {},
                    "sub_rows": [], "fx": {}}

    # Forecast column: the column-header area — between the
    # table header and the first metric row — must contain
    # the token "Forecast".
    present_stems = [stem for stem in TABLE_B_PARENT_STEMS_17_2
                     if found[stem]]
    first_row = min(found[stem][0].start()
                    for stem in present_stems)
    header_area = text[match.end():region_start + first_row]
    if _TABLE_B_FORECAST_RE.search(header_area) is None:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "supplementary table carries no "
                          "'Forecast' token in the column-header "
                          "area (between the table header and the "
                          "first metric row)",
                "table": "table_b", "metrics": {},
                "sub_rows": [], "fx": {}}

    figures = []
    metrics = {}
    parents = []  # (stem, label, label_start, row_end, unit)
    for stem in TABLE_B_PARENT_STEMS_17_2:
        if not found[stem]:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label does not occur in the "
                          "table region",
                "n_numbers": None, "value": None, "values": []}
            continue
        label_match = found[stem][0]
        label = label_match.group(0)
        label_start = region_start + label_match.start()
        label_end = region_start + label_match.end()
        numbers = _table_b_row_numbers(text, label_end, region_end)
        unit = _TABLE_B_UNITS.get(
            label_match.group(1).strip().lower())
        if len(numbers) < 2:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric row carries fewer than 2 "
                          f"numbers ({len(numbers)})",
                "n_numbers": len(numbers), "value": None,
                "values": [_number(raw) for _, _, raw in numbers]}
            row_end = numbers[-1][1] if numbers else label_end
            parents.append((stem, label, label_start, row_end,
                            unit))
            continue
        if unit is None:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label parenthetical "
                          f"{label_match.group(1)!r} is not in "
                          "the fixed units map",
                "n_numbers": len(numbers), "value": None,
                "values": [_number(raw) for _, _, raw in numbers]}
            row_end = numbers[-1][1]
            parents.append((stem, label, label_start, row_end,
                            unit))
            continue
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
            "n_numbers": len(numbers), "value": value,
            "values": [_number(raw) for _, _, raw in numbers]}
        parents.append((stem, label, label_start, numbers[-1][1],
                        unit))

    # Sub-rows: within each parent's block — from the end of
    # the parent's row to the start of the next parent label
    # (or the region end) — the sub-group headers delimit
    # sub-groups. A parent whose block carries neither header
    # has no sub-rows. Ratio rows sit before the first header
    # and are never inside a sub-group.
    sub_rows = []
    parents_sorted = sorted(parents, key=lambda p: p[2])
    for index, (stem, label, label_start, row_end, unit) in \
            enumerate(parents_sorted):
        block_end = (parents_sorted[index + 1][2]
                     if index + 1 < len(parents_sorted)
                     else region_end)
        block = text[row_end:block_end]
        geo_at = block.find(_TABLE_B_GEO_HEADER)
        seg_at = block.find(_TABLE_B_SEG_HEADER)
        groups = []
        if geo_at >= 0:
            geo_start = row_end + geo_at + len(_TABLE_B_GEO_HEADER)
            geo_end = (row_end + seg_at
                       if seg_at > geo_at else block_end)
            groups.append(("geographic", _TABLE_B_GEO_LABELS,
                           geo_start, geo_end))
        if seg_at >= 0:
            seg_start = row_end + seg_at + len(_TABLE_B_SEG_HEADER)
            groups.append(("segment", _TABLE_B_SEG_LABELS,
                           seg_start, block_end))
        for group, group_labels, group_start, group_end in groups:
            occurrences = _table_b_17_2_scan_group(
                text, group_start, group_end, group_labels)
            for sub_label in group_labels:
                found_rows = occurrences[sub_label]
                record = {
                    "parent": label,
                    "parent_stem": stem,
                    "group": group,
                    "label": sub_label,
                    "status": "UNKNOWN",
                    "value": None,
                    "values": [],
                    "n_numbers": None,
                    "unit": unit,
                    "currency": "JPY",
                    "span_start": None,
                    "span_end": None,
                    "span_text": None,
                    "source": "table",
                    "table": "table_b",
                    "reason": None,
                    "spans": []}
                if not found_rows:
                    record["reason"] = (
                        "sub-row label does not occur in the "
                        f"{group} sub-group")
                elif len(found_rows) > 1:
                    record["reason"] = (
                        f"sub-row label occurs {len(found_rows)} "
                        f"times within the {group} sub-group "
                        "(expected exactly once)")
                elif len(found_rows[0]["values"]) < 2:
                    record["n_numbers"] = len(
                        found_rows[0]["values"])
                    record["values"] = found_rows[0]["values"]
                    record["spans"] = found_rows[0]["spans"]
                    record["reason"] = (
                        "sub-row carries fewer than 2 numbers "
                        f"({len(found_rows[0]['values'])})")
                else:
                    values = found_rows[0]["values"]
                    spans = found_rows[0]["spans"]
                    record["status"] = "grounded"
                    record["values"] = values
                    record["n_numbers"] = len(values)
                    record["spans"] = spans
                    if len(values) >= _TABLE_B_SUBROW_PERIOD_COLUMNS + 1:
                        record["value"] = values[-1]
                        record["span_start"] = spans[-1][
                            "span_start"]
                        record["span_end"] = spans[-1]["span_end"]
                        record["span_text"] = spans[-1][
                            "span_text"]
                    else:
                        record["reason"] = (
                            f"sub-row carries {len(values)} "
                            "numbers (no forecast column); "
                            "forecast UNKNOWN")
                sub_rows.append(record)

    fx = _table_b_17_2_fx(
        text, region, region_start, region_end - region_start,
        premise_re=premise_re)

    if not figures:
        reasons = "; ".join(
            f"{stem}: {detail['reason']}"
            for stem, detail in metrics.items()
            if detail["reason"])
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "supplementary table carries no "
                          f"parsable metric row ({reasons})",
                "table": "table_b", "metrics": metrics,
                "sub_rows": sub_rows, "fx": fx}
    return {"status": "grounded", "horizon": horizon,
            "figures": figures, "reason": None,
            "table": "table_b", "metrics": metrics,
            "sub_rows": sub_rows, "fx": fx}


def check_table_b_subrow_sums(parsed, period_columns=None):
    """Pre-registered cross-checks (c)/(d) over an extended
    Table B parse (protocol §17.2, generalised §20.2 rule
    1): for each period column the parent row carries (the
    forecast column has no sub-row values and is excluded),
    the geographic sub-rows plus Elimination must sum to
    the parent total within ±1.0 billion yen, for both the
    Sales Revenues and Operating Income parents (c); the
    same for the business-segment sub-rows plus Elimination,
    for both parents (d). ``period_columns=None`` (the
    §20.2 rule) derives N per parent row as len(parent
    values) - 1 — the last token is the forecast column —
    requiring N >= 2; a parent carrying fewer than 2
    period-column values is UNKNOWN. An explicit
    ``period_columns`` pins a fixed column count (9
    reproduces the 19.2-fixed checks — the 19.2 module
    passes it so the 19.2 section stays the historical
    record). The tolerance is unchanged; only the fixed
    column count is removed. Returns ``{check: {"passed":
    bool, "max_abs_diff": float or None, "diffs": [float,
    ...], "missing": [label, ...], "n_period_columns": int,
    "reason": str or None}}``. A check fails — it is never
    tuned — when a sub-row is missing/UNKNOWN, a parent
    total is missing, or any column differs by more than
    the tolerance.
    """
    metrics = parsed.get("metrics") or {}
    sub_rows = parsed.get("sub_rows") or []
    checks = {}
    for stem, stem_key in (("Sales Revenues", "sales"),
                           ("Operating Income",
                            "operating_income")):
        parent_values = (metrics.get(stem) or {}).get("values") or []
        for group, group_key, group_labels in (
                ("geographic", "geographic", _TABLE_B_GEO_LABELS),
                ("segment", "segment", _TABLE_B_SEG_LABELS)):
            key = (f"{'c' if group == 'geographic' else 'd'}_"
                   f"{group}_{stem_key}")
            by_label = {
                row["label"]: row for row in sub_rows
                if row.get("parent_stem") == stem
                and row.get("group") == group}
            if period_columns is None:
                n_period = len(parent_values) - 1
            else:
                n_period = period_columns
            missing = [
                lab for lab in group_labels
                if by_label.get(lab, {}).get("status") != "grounded"
                or len(by_label.get(lab, {}).get("values") or [])
                < n_period]
            if period_columns is None and n_period < 2:
                checks[key] = {
                    "passed": False, "max_abs_diff": None,
                    "diffs": [], "missing": missing,
                    "n_period_columns": n_period,
                    "reason": "parent row carries fewer than 2 "
                              "period-column values"}
                continue
            if len(parent_values) < n_period:
                checks[key] = {
                    "passed": False, "max_abs_diff": None,
                    "diffs": [], "missing": missing,
                    "n_period_columns": n_period,
                    "reason": "parent row carries fewer than "
                              f"{n_period} period-column values"}
                continue
            if missing:
                checks[key] = {
                    "passed": False, "max_abs_diff": None,
                    "diffs": [], "missing": missing,
                    "n_period_columns": n_period,
                    "reason": "sub-row(s) missing or UNKNOWN in "
                              f"the {group} sub-group: "
                              + ", ".join(missing)}
                continue
            diffs = [
                round(sum(by_label[lab]["values"][col]
                          for lab in group_labels)
                      - parent_values[col], 4)
                for col in range(n_period)]
            max_abs = max(abs(diff) for diff in diffs)
            checks[key] = {
                "passed": max_abs <= _TABLE_B_SUM_TOLERANCE,
                "max_abs_diff": max_abs,
                "diffs": diffs,
                "missing": [],
                "n_period_columns": n_period,
                "reason": None if max_abs <= _TABLE_B_SUM_TOLERANCE
                else f"largest column sum mismatch {max_abs} "
                     "exceeds ±1.0 billion yen"}
    return checks


def _supplemental_2_locate(text, stems=None):
    """Locate the Supplemental 2 region (protocol §18.2 rule
    1): from a "Supplemental 2" marker to the next
    "Supplemental \\d" marker (Supplemental 3) or the end of
    the text. Returns ``(match, region_start, region_end)``
    for the FIRST marker whose region contains at least one
    fixed Supplemental-2 label (label stem plus
    parenthetical), or ``(None, None, None)`` when no marker
    exists or no marker's region carries a label. The scan
    never inspects a value — the contents-page reference to
    Supplemental 2 carries no fixed label and is skipped,
    the same locator pattern as 16.3.
    """
    if stems is None:
        stems = TABLE_B_PARENT_STEMS_18_2
    stem_res = {stem: _TABLE_B_STEMS_18_2_RES[stem]
                for stem in stems}
    markers = list(_SUPPLEMENTAL_2_RE.finditer(text))
    if not markers:
        return None, None, None
    for marker in markers:
        nxt = _SUPPLEMENTAL_N_RE.search(text, marker.end())
        region_end = nxt.start() if nxt is not None else len(text)
        region = text[marker.start():region_end]
        if any(stem_res[stem].search(region) is not None
               for stem in stems):
            return marker, marker.start(), region_end
    return None, None, None


def parse_supplemental_2_table(text):
    """Parse the Supplemental 2 table (Table B, Round 18, PR
    18.2, protocol §18.2) from normalised exhibit text.

    The FIRST Supplemental 2 region only (see
    ``_supplemental_2_locate``). Three flow parent rows parse
    with spans and forecasts ("R&D Expenses", "Depreciation
    Expenses", "Capital Expenditures" — forecast the LAST
    numeric token; a trailing "(Note N)" after the numbers is
    NOT a value, the numeric run ends at the "(" token) and
    three balance-sheet parent rows parse with forecast
    UNKNOWN ("Total Liquid Assets", "Total Assets", "Toyota
    Motor Corporation Shareholders' Equity" — 9 numbers, no
    forecast column, never guessed). Each label exactly once
    in the region, else that metric UNKNOWN (recorded in the
    per-stem detail — a duplicated label does not refuse the
    other rows); fewer than 2 numbers UNKNOWN; units from
    the parenthetical via the fixed map. Geographic sub-rows
    (Japan, North America, Europe, Asia, Other) parse within
    a parent metric's block, delimited by the "Geographic
    Information" header; each label exactly once WITHIN its
    sub-group (else that sub-row UNKNOWN); a sub-row with 10
    numbers carries a forecast (last token), a sub-row with
    9 numbers has NO forecast column — forecast UNKNOWN,
    never guessed. R&D Expenses and the three balance-sheet
    parents carry no sub-group header, so no sub-rows. Ratio
    rows and subsidiary counts are NOT parsed.

    Returns the 16.3 shape plus ``"region":
    "supplemental_2"`` (top level, on every figure and on
    every sub-row), ``"sub_rows"`` (one record per fixed
    geographic label of each sub-group that exists in a
    parent's block) and per-stem ``"metrics"`` detail that
    also carries each parent row's full ``"values"`` list
    for the sum cross-checks. ``"figures"`` is the three
    flow-parent figures (or fewer, when a flow parent is
    UNKNOWN); the balance-sheet parents are reported in
    ``"metrics"`` with status grounded, their 9 values and
    ``"value": None``. The 16.3 two-row reader and the 17.2
    extended reader are untouched — see
    ``parse_supplementary_table`` and
    ``parse_supplementary_table_extended``.
    """
    text = _normalize(text)
    match, region_start, region_end = _supplemental_2_locate(text)
    if match is None:
        if not _SUPPLEMENTAL_2_RE.search(text):
            reason = ("no Supplemental 2 region "
                      "('Supplemental 2' marker) in the exhibit "
                      "text")
        else:
            reason = ("no Supplemental 2 region carries a "
                      "Supplemental-2 metric row")
        return {"status": "UNKNOWN", "horizon": None,
                "figures": [], "reason": reason,
                "table": "table_b", "region": "supplemental_2",
                "metrics": {}, "sub_rows": []}
    region = text[region_start:region_end]
    section = _TABLE_B_SECTION_RE.search(region)
    horizon = f"FY{section.group(1)}" if section is not None \
        else None

    # Each parent label stem must occur exactly once in the
    # region. A stem that does not occur — or occurs more
    # than once, which makes attribution ambiguous for that
    # row — means that metric is UNKNOWN, recorded in the
    # per-stem detail; the other rows still parse.
    found = {stem: list(_TABLE_B_STEMS_18_2_RES[stem].finditer(
        region)) for stem in TABLE_B_PARENT_STEMS_18_2}

    # Forecast column: the column-header area — between the
    # region start and the first parent row — must contain
    # the token "Forecast".
    present_stems = [stem for stem in TABLE_B_PARENT_STEMS_18_2
                     if found[stem]]
    if not present_stems:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "Supplemental 2 region carries no "
                          "Supplemental-2 metric row",
                "table": "table_b", "region": "supplemental_2",
                "metrics": {}, "sub_rows": []}
    first_row = min(found[stem][0].start()
                    for stem in present_stems)
    header_area = text[match.end():region_start + first_row]
    if _TABLE_B_FORECAST_RE.search(header_area) is None:
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "Supplemental 2 region carries no "
                          "'Forecast' token in the column-header "
                          "area (between the region start and the "
                          "first parent row)",
                "table": "table_b", "region": "supplemental_2",
                "metrics": {}, "sub_rows": []}

    figures = []
    metrics = {}
    parents = []  # (stem, label, label_start, row_end, unit)
    for stem in TABLE_B_PARENT_STEMS_18_2:
        if not found[stem]:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label does not occur in the "
                          "region",
                "n_numbers": None, "value": None, "values": [],
                "region": "supplemental_2"}
            continue
        if len(found[stem]) > 1:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label occurs "
                          f"{len(found[stem])} times in the "
                          "region (expected exactly once)",
                "n_numbers": None, "value": None, "values": [],
                "region": "supplemental_2"}
            continue
        label_match = found[stem][0]
        label = label_match.group(0)
        label_start = region_start + label_match.start()
        label_end = region_start + label_match.end()
        numbers = _table_b_row_numbers(text, label_end, region_end)
        unit = _TABLE_B_UNITS.get(
            label_match.group(1).strip().lower())
        values = [_number(raw) for _, _, raw in numbers]
        if len(numbers) < 2:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric row carries fewer than 2 "
                          f"numbers ({len(numbers)})",
                "n_numbers": len(numbers), "value": None,
                "values": values, "region": "supplemental_2"}
            row_end = numbers[-1][1] if numbers else label_end
            parents.append((stem, label, label_start, row_end,
                            unit))
            continue
        if unit is None:
            metrics[stem] = {
                "status": "UNKNOWN",
                "reason": "metric label parenthetical "
                          f"{label_match.group(1)!r} is not in "
                          "the fixed units map",
                "n_numbers": len(numbers), "value": None,
                "values": values, "region": "supplemental_2"}
            row_end = numbers[-1][1]
            parents.append((stem, label, label_start, row_end,
                            unit))
            continue
        if stem in _TABLE_B_BALANCE_STEMS_18_2:
            # Nine numbers, NO forecast column — the
            # forecast is recorded UNKNOWN, never guessed
            # (the same rule as the 17.2 sub-rows).
            metrics[stem] = {
                "status": "grounded",
                "reason": "parent row carries "
                          f"{len(numbers)} numbers (no forecast "
                          "column); forecast UNKNOWN",
                "n_numbers": len(numbers), "value": None,
                "values": values, "region": "supplemental_2"}
            parents.append((stem, label, label_start,
                            numbers[-1][1], unit))
            continue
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
            "region": "supplemental_2",
        })
        metrics[stem] = {
            "status": "grounded",
            "reason": None,
            "n_numbers": len(numbers), "value": value,
            "values": values, "region": "supplemental_2"}
        parents.append((stem, label, label_start, numbers[-1][1],
                        unit))

    # Sub-rows: within each parent's block — from the end of
    # the parent's row to the start of the next parent label
    # (or the region end) — the "Geographic Information"
    # header delimits the geographic sub-group. There is NO
    # business-segment sub-group and NO Elimination sub-row
    # in Supplemental 2. A parent whose block carries no
    # such header has no sub-rows.
    sub_rows = []
    parents_sorted = sorted(parents, key=lambda p: p[2])
    for index, (stem, label, label_start, row_end, unit) in \
            enumerate(parents_sorted):
        block_end = (parents_sorted[index + 1][2]
                     if index + 1 < len(parents_sorted)
                     else region_end)
        block = text[row_end:block_end]
        geo_at = block.find(_TABLE_B_GEO_HEADER)
        if geo_at < 0:
            continue
        geo_start = row_end + geo_at + len(_TABLE_B_GEO_HEADER)
        occurrences = _table_b_17_2_scan_group(
            text, geo_start, block_end, _TABLE_B_GEO_LABELS_18_2)
        for sub_label in _TABLE_B_GEO_LABELS_18_2:
            found_rows = occurrences[sub_label]
            record = {
                "parent": label,
                "parent_stem": stem,
                "group": "geographic",
                "label": sub_label,
                "status": "UNKNOWN",
                "value": None,
                "values": [],
                "n_numbers": None,
                "unit": unit,
                "currency": "JPY",
                "span_start": None,
                "span_end": None,
                "span_text": None,
                "source": "table",
                "table": "table_b",
                "region": "supplemental_2",
                "reason": None,
                "spans": []}
            if not found_rows:
                record["reason"] = (
                    "sub-row label does not occur in the "
                    "geographic sub-group")
            elif len(found_rows) > 1:
                record["reason"] = (
                    f"sub-row label occurs {len(found_rows)} "
                    "times within the geographic sub-group "
                    "(expected exactly once)")
            elif len(found_rows[0]["values"]) < 2:
                record["n_numbers"] = len(found_rows[0]["values"])
                record["values"] = found_rows[0]["values"]
                record["spans"] = found_rows[0]["spans"]
                record["reason"] = (
                    "sub-row carries fewer than 2 numbers "
                    f"({len(found_rows[0]['values'])})")
            else:
                values = found_rows[0]["values"]
                spans = found_rows[0]["spans"]
                record["status"] = "grounded"
                record["values"] = values
                record["n_numbers"] = len(values)
                record["spans"] = spans
                if len(values) >= _TABLE_B_SUBROW_PERIOD_COLUMNS + 1:
                    record["value"] = values[-1]
                    record["span_start"] = spans[-1]["span_start"]
                    record["span_end"] = spans[-1]["span_end"]
                    record["span_text"] = spans[-1]["span_text"]
                else:
                    record["reason"] = (
                        f"sub-row carries {len(values)} numbers "
                        "(no forecast column); forecast UNKNOWN")
            sub_rows.append(record)

    if not figures:
        reasons = "; ".join(
            f"{stem}: {detail['reason']}"
            for stem, detail in metrics.items()
            if detail["reason"])
        return {"status": "UNKNOWN", "horizon": horizon,
                "figures": [],
                "reason": "Supplemental 2 region carries no "
                          f"parsable flow parent row ({reasons})",
                "table": "table_b", "region": "supplemental_2",
                "metrics": metrics, "sub_rows": sub_rows}
    return {"status": "grounded", "horizon": horizon,
            "figures": figures, "reason": None,
            "table": "table_b", "region": "supplemental_2",
            "metrics": metrics, "sub_rows": sub_rows}


def check_supplemental_2_subrow_sums(parsed, period_columns=None):
    """Pre-registered cross-checks (a)/(b) over a
    Supplemental 2 parse (protocol §18.2, generalised
    §20.2 rule 1): for each period column the parent row
    carries (the forecast column has no sub-row values and
    is excluded), the five geographic sub-rows must sum to
    the parent total within ±1.0 billion yen —
    (a) Depreciation Expenses, (b) Capital Expenditures.
    There is no Elimination row in Supplemental 2 — the
    five regions sum directly to the parent.
    ``period_columns=None`` (the §20.2 rule) derives N per
    parent row as len(parent values) - 1, requiring N >= 2;
    an explicit ``period_columns`` pins a fixed column count
    (9 reproduces the 19.2-fixed checks). The tolerance is
    unchanged; only the fixed column count is removed.
    Returns ``{check: {"passed": bool, "max_abs_diff": float
    or None, "diffs": [float, ...], "missing": [label, ...],
    "n_period_columns": int, "reason": str or None}}``. A
    check fails — it is never tuned — when a sub-row is
    missing/UNKNOWN, a parent total is missing, or any
    column differs by more than the tolerance.
    """
    metrics = parsed.get("metrics") or {}
    sub_rows = parsed.get("sub_rows") or []
    checks = {}
    for stem, key in (
            ("Depreciation Expenses",
             "a_geographic_depreciation_expenses"),
            ("Capital Expenditures",
             "b_geographic_capital_expenditures")):
        parent_values = (metrics.get(stem) or {}).get("values") or []
        by_label = {
            row["label"]: row for row in sub_rows
            if row.get("parent_stem") == stem
            and row.get("group") == "geographic"}
        if period_columns is None:
            n_period = len(parent_values) - 1
        else:
            n_period = period_columns
        missing = [
            lab for lab in _TABLE_B_GEO_LABELS_18_2
            if by_label.get(lab, {}).get("status") != "grounded"
            or len(by_label.get(lab, {}).get("values") or [])
            < n_period]
        if period_columns is None and n_period < 2:
            checks[key] = {
                "passed": False, "max_abs_diff": None,
                "diffs": [], "missing": missing,
                "n_period_columns": n_period,
                "reason": "parent row carries fewer than 2 "
                          "period-column values"}
            continue
        if len(parent_values) < n_period:
            checks[key] = {
                "passed": False, "max_abs_diff": None,
                "diffs": [], "missing": missing,
                "n_period_columns": n_period,
                "reason": "parent row carries fewer than "
                          f"{n_period} period-column values"}
            continue
        if missing:
            checks[key] = {
                "passed": False, "max_abs_diff": None,
                "diffs": [], "missing": missing,
                "n_period_columns": n_period,
                "reason": "sub-row(s) missing or UNKNOWN in the "
                          "geographic sub-group: "
                          + ", ".join(missing)}
            continue
        diffs = [
            round(sum(by_label[lab]["values"][col]
                      for lab in _TABLE_B_GEO_LABELS_18_2)
                  - parent_values[col], 4)
            for col in range(n_period)]
        max_abs = max(abs(diff) for diff in diffs)
        checks[key] = {
            "passed": max_abs <= _TABLE_B_SUM_TOLERANCE,
            "max_abs_diff": max_abs,
            "diffs": diffs,
            "missing": [],
            "n_period_columns": n_period,
            "reason": None if max_abs <= _TABLE_B_SUM_TOLERANCE
            else f"largest column sum mismatch {max_abs} "
                 "exceeds ±1.0 billion yen"}
    return checks


def parse_table(text, shape, premise_re=None):
    """Parameterised entry point (protocol §16.3, extended
    §17.2 and §18.2): ``shape`` is ``"table_a"`` (the row-wise forecast
    table, 15.1), ``"table_b"`` (the column-oriented
    supplementary table, 16.3), ``"table_b_subrows"`` (the
    17.2 extension: five parent rows, sub-rows, FX rows) or
    ``"table_b_supplemental_2"`` (the 18.2 extension:
    Supplemental 2 — R&D, depreciation, capex, balance-sheet
    rows, geographic sub-rows). ``premise_re`` pins the FX
    premise pattern for ``"table_b_subrows"`` only (``None``
    uses the module's spacing-tolerant pattern, protocol
    §20.2 rule 2; the 19.2 module passes its fixed pattern
    so the 19.2 table recomputes identically). Anything else raises
    ``ValueError``."""
    if shape == "table_a":
        return parse_forecast_table(text)
    if shape == "table_b":
        return parse_supplementary_table(text)
    if shape == "table_b_subrows":
        return parse_supplementary_table_extended(
            text, premise_re=premise_re)
    if shape == "table_b_supplemental_2":
        return parse_supplemental_2_table(text)
    raise ValueError(
        f"unknown table shape {shape!r} "
        "(expected 'table_a', 'table_b', 'table_b_subrows' or "
        "'table_b_supplemental_2')")
