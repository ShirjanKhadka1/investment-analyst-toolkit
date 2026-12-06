"""Figure-reading sentiment — Round 16, PR 16.1, protocol §16.1.

The word-boundary lexicon (15.3) still cannot read a bare
reported figure: ASML's titles report a figure every quarter
("ASML reports €11.7 billion total net sales and €5.0 billion
net income in Q3 2026") and score None, and Microsoft's clean
one-line headlines score None. This module implements the
figure-reading rule pre-registered in
``docs/round-16-protocol.md`` §16.1 — written structurally,
from what counts as a figure and what counts as direction —
and proven on synthetic headlines BEFORE it is run on the
frozen 20-title fixture
(``examples/exhibit-titles-2026-12-06.json``, unchanged).
No word is added to the lexicon. The lexicon is UNCHANGED.

Rule (fixed in the protocol, mechanical, no outcome tuning):

1. Figure extraction. A figure is a currency token (currency
   symbol €/$/¥ or code EUR/USD/JPY) + a number (commas and
   decimals allowed) + an optional magnitude word (billion,
   million, trillion). A figure is attached to a metric only
   when a metric noun from the FIXED vocabulary {sales,
   revenue, income, profit, backlog, earnings, EPS, margin}
   occurs within 4 tokens on either side of the figure
   (distance measured in token positions to the nearest token
   of the figure); the figure attaches to the NEAREST such
   noun. A figure with no metric noun within the window is
   unattributed and ignored for scoring (recorded separately
   so the ignore is auditable). Every attached figure is
   recorded (metric, value, currency, unit, span into the
   title text); the comparison below uses the FIRST attached
   figure in title order (leftmost) — a fixed choice, never
   cherry-picked.
2. Direction evidence, in this priority order:
   (a) Same-title explicit change. A percentage token in the
   title accompanied by a direction word from the FIXED list
   {up, down, rise, fall, increase, decrease, grew, declined,
   higher, lower} within 3 tokens of the percentage: the
   direction word's sign is the score. A percentage with no
   direction word in range is not evidence. Per the protocol
   text, channel (a) is defined on the percentage + direction
   word alone — it does not require an attached figure — so
   a title that states its change as a percentage ("backlog
   up 22%") scores even when no currency figure is attached;
   the evidence (percentage token, direction word, spans) is
   recorded on every (a) score so the read is auditable.
   (b) Sequential comparison. Same filer, same metric
   (nearest-noun match), same period type, previous quarter's
   title in the frozen fixture. Period type: a title
   containing a "Q{1-4} YYYY" token is quarterly; a title
   with a bare "in YYYY" year and no quarter token is
   full-year. Compare ONLY when both titles are the same
   period type; a quarterly figure is never compared with a
   full-year figure. Values are normalised to a common unit
   (billion = 1000 x million, trillion = 1000 x billion)
   before comparison; the direction is the sign of
   (current − previous). Equal values are no direction
   (None). The earliest quarter in the fixture (Q4 2025) has
   no previous quarter to compare with, so it can only score
   via channel (a).
3. Score. +1.0 when the direction evidence is positive, −1.0
   when negative, None when there is no direction evidence.
   A bare figure is never scored on magnitude alone.
4. Combination (fixed, applied by the eval, not here). A
   title's reading reports the lexicon score (word-boundary,
   15.3) and the figure score separately. A title counts as
   "read" (non-None) when EITHER component is non-None.

Implementation-defined tie-breaks (the protocol fixes the
rule but not these; neither affects any score on the frozen
fixture — the comparison uses the FIRST attached figure
only, and every fixture title's first figure is unambiguous):
- When two metric nouns are equally near a figure, the noun
  AFTER the figure wins (a currency figure conventionally
  precedes its noun phrase: "€5.0 billion net income").
- When several percentage tokens carry a direction word,
  the FIRST such percentage in title order decides; when
  several direction words sit within range of that
  percentage, the NEAREST decides (ties: earliest in title
  order).
- For channel (b), the previous title's figure for the
  metric is its FIRST attached figure with that metric; when
  the previous title carries no figure with the metric,
  there is no comparison.

Stdlib only. No network anywhere: every input is a title
string (or a fixture record), never a fetch.
"""

from __future__ import annotations

import re

__all__ = [
    "DIRECTION_WINDOW",
    "DIRECTION_WORDS",
    "FIGURE_WINDOW",
    "METRIC_NOUNS",
    "extract_figures",
    "period_type",
    "score_title",
    "score_titles",
]

# Fixed vocabulary (protocol §16.1): metric nouns a figure may
# attach to, matched as whole tokens, case-insensitive.
METRIC_NOUNS = frozenset(
    ("sales", "revenue", "income", "profit", "backlog", "earnings", "eps", "margin")
)

# Fixed direction words (protocol §16.1) with their sign,
# matched as whole tokens, case-insensitive.
DIRECTION_WORDS = {
    "up": 1,
    "rise": 1,
    "increase": 1,
    "grew": 1,
    "higher": 1,
    "down": -1,
    "fall": -1,
    "decrease": -1,
    "declined": -1,
    "lower": -1,
}

# Magnitude words (protocol §16.1) and their value in millions,
# the common unit for the sequential comparison.
MAGNITUDE_TO_MILLIONS = {
    "million": 1.0,
    "billion": 1000.0,
    "trillion": 1000000.0,
}

# Currency tokens (protocol §16.1): symbols and codes, mapped
# to the recorded currency label.
CURRENCY_TOKENS = {
    "€": "EUR",
    "$": "USD",
    "¥": "JPY",
    "EUR": "EUR",
    "USD": "USD",
    "JPY": "JPY",
}

FIGURE_WINDOW = 4
DIRECTION_WINDOW = 3

_TOKEN_RE = re.compile(r"€|\$|¥|\d[\d,]*(?:\.\d+)?%|\d[\d,]*(?:\.\d+)?|[A-Za-z]+")
_QUARTER_RE = re.compile(r"\bQ[1-4]\s+\d{4}\b")
_FULL_YEAR_RE = re.compile(r"\bin\s+\d{4}\b")
_QUARTER_LABEL_RE = re.compile(r"^Q([1-4])\s+(\d{4})$")


class _Token:
    """One token of a title: text plus its char span."""

    __slots__ = ("end", "start", "text")

    def __init__(self, text, start, end):
        self.text = text
        self.start = start
        self.end = end

    def __repr__(self):  # pragma: no cover - debugging aid
        return f"_Token({self.text!r}, {self.start}, {self.end})"


def _tokenize(title):
    """Split a title into tokens with char spans.

    A token is a currency symbol, a percentage (``28%``), a
    number (commas and decimals allowed), or a word. Punctuation
    and whitespace are separators, never tokens — so "€11.7"
    tokenises as ["€", "11.7"] and "Full-year" as
    ["Full", "year"]."""
    return [
        _Token(m.group(0), m.start(), m.end()) for m in _TOKEN_RE.finditer(title or "")
    ]


def _token_kind(token):
    """Classify a token: currency / percent / number / word."""
    text = token.text
    if text in ("€", "$", "¥") or text.upper() in ("EUR", "USD", "JPY"):
        return "currency"
    if text.endswith("%"):
        return "percent"
    if text[0].isdigit():
        return "number"
    return "word"


def _parse_number(text):
    """A number token's value (commas stripped, decimals kept)."""
    return float(text.replace(",", ""))


def extract_figures(title):
    """Extract and attach the figures in one title.

    Returns ``(attached, unattributed)``: each figure is a dict
    with ``metric`` (attached only), ``value``, ``currency``,
    ``unit`` (``"billion"`` / ``"million"`` / ``"trillion"`` /
    None), ``span_start``, ``span_end`` and ``span_text`` into
    the title text. A figure is a currency token + a number +
    an optional magnitude word; it attaches to the NEAREST
    metric noun within ``FIGURE_WINDOW`` tokens on either side
    (ties: the noun after the figure wins). A figure with no
    metric noun in the window is unattributed. Both lists are
    in title order; the comparison uses the FIRST attached
    figure.
    """
    tokens = _tokenize(title)
    kinds = [_token_kind(t) for t in tokens]
    attached = []
    unattributed = []
    i = 0
    while i < len(tokens):
        if kinds[i] != "currency":
            i += 1
            continue
        if i + 1 >= len(tokens) or kinds[i + 1] != "number":
            # A currency token with no number after it is not a
            # figure (e.g. a bare "€" in prose).
            i += 1
            continue
        value = _parse_number(tokens[i + 1].text)
        unit = None
        end_idx = i + 1
        if (
            i + 2 < len(tokens)
            and kinds[i + 2] == "word"
            and tokens[i + 2].text.lower() in MAGNITUDE_TO_MILLIONS
        ):
            unit = tokens[i + 2].text.lower()
            end_idx = i + 2
        figure = {
            "value": value,
            "currency": CURRENCY_TOKENS.get(
                tokens[i].text.upper(), CURRENCY_TOKENS[tokens[i].text]
            ),
            "unit": unit,
            "span_start": tokens[i].start,
            "span_end": tokens[end_idx].end,
            "span_text": title[tokens[i].start : tokens[end_idx].end],
        }
        # Nearest metric noun within the window. Distance is
        # measured in token positions to the nearest token of
        # the figure; ties go to the noun after the figure.
        best = None
        for j, token in enumerate(tokens):
            if kinds[j] != "word":
                continue
            if token.text.lower() not in METRIC_NOUNS:
                continue
            distance = min(abs(j - k) for k in range(i, end_idx + 1))
            if distance > FIGURE_WINDOW:
                continue
            key = (distance, 0 if j > end_idx else 1, j)
            if best is None or key < best[0]:
                best = (key, token.text.lower())
        if best is None:
            unattributed.append(figure)
        else:
            figure = {"metric": best[1], **figure}
            attached.append(figure)
        i = end_idx + 1
    return attached, unattributed


def period_type(title):
    """A title's period type (protocol §16.1): "quarterly" when
    it contains a "Q{1-4} YYYY" token, "full-year" when it
    carries a bare "in YYYY" year and no quarter token, None
    when neither pattern occurs (e.g. "First Quarter Results"
    with no quarter token, or a header blob)."""
    if _QUARTER_RE.search(title or ""):
        return "quarterly"
    if _FULL_YEAR_RE.search(title or ""):
        return "full-year"
    return None


def _to_millions(value, unit):
    """Normalise a figure value to millions (protocol §16.1:
    billion = 1000 x million, trillion = 1000 x billion). A
    figure with no magnitude word is a bare currency amount,
    i.e. value / 1,000,000 millions."""
    if unit is None:
        return value / 1000000.0
    return value * MAGNITUDE_TO_MILLIONS[unit]


def _same_title_change(tokens, kinds):
    """Channel (a): the first percentage token in title order
    that carries a direction word within ``DIRECTION_WINDOW``
    tokens. Returns ``(sign, evidence)`` or ``(None, None)``.
    The evidence records the percentage token, the direction
    word and both spans, so the read is auditable."""
    for i, token in enumerate(tokens):
        if kinds[i] != "percent":
            continue
        candidates = []
        for j, other in enumerate(tokens):
            if kinds[j] != "word":
                continue
            sign = DIRECTION_WORDS.get(other.text.lower())
            if sign is None:
                continue
            distance = abs(j - i)
            if distance > DIRECTION_WINDOW or distance == 0:
                continue
            candidates.append((distance, j, other.text.lower(), sign))
        if not candidates:
            continue
        candidates.sort()
        _, j, word, sign = candidates[0]
        return sign, {
            "percent_token": token.text,
            "percent_span_start": token.start,
            "percent_span_end": token.end,
            "direction_word": word,
            "direction_span_start": tokens[j].start,
            "direction_span_end": tokens[j].end,
        }
    return None, None


def score_title(title, previous_title=None):
    """Score one title by the §16.1 figure rule.

    ``previous_title`` is the previous quarter's title for the
    same filer, already checked to be the same period type by
    the caller (``score_titles`` does that check); pass None
    when there is no previous quarter (the earliest quarter in
    the fixture can only score via channel (a)). Returns a
    dict with ``score`` (+1.0 / -1.0 / None), ``channel``
    (``"same_title_change"`` / ``"sequential"`` / None),
    ``figures`` (attached, in title order), ``figures``' span
    text is always exactly ``title[span_start:span_end]``,
    ``unattributed_figures``, ``period_type``, ``evidence``
    and ``reason``.
    """
    title = title or ""
    tokens = _tokenize(title)
    kinds = [_token_kind(t) for t in tokens]
    attached, unattributed = extract_figures(title)
    result = {
        "score": None,
        "channel": None,
        "figures": attached,
        "unattributed_figures": unattributed,
        "period_type": period_type(title),
        "evidence": None,
        "reason": None,
    }
    # Channel (a): same-title explicit change — first, by
    # priority. Defined on the percentage + direction word
    # alone (see the module docstring); no figure required.
    sign, evidence = _same_title_change(tokens, kinds)
    if sign is not None:
        result["score"] = float(sign)
        result["channel"] = "same_title_change"
        result["evidence"] = evidence
        return result
    # Channel (b): sequential comparison on the FIRST attached
    # figure. Needs a previous title, a figure in this title,
    # and a figure with the same metric in the previous title.
    if previous_title is None:
        result["reason"] = (
            "no direction evidence: no same-title "
            "percentage change and no previous "
            "quarter title to compare with"
        )
        return result
    if not attached:
        result["reason"] = (
            "no direction evidence: no same-title "
            "percentage change and no attached "
            "figure to compare"
        )
        return result
    first = attached[0]
    prev_attached, _ = extract_figures(previous_title)
    prev_figure = next(
        (f for f in prev_attached if f["metric"] == first["metric"]), None
    )
    if prev_figure is None:
        result["reason"] = (
            "no direction evidence: no same-title percentage "
            f"change and no {first['metric']!r} figure in the "
            "previous quarter title to compare with"
        )
        return result
    current_value = _to_millions(first["value"], first["unit"])
    previous_value = _to_millions(prev_figure["value"], prev_figure["unit"])
    if current_value == previous_value:
        result["reason"] = (
            "no direction evidence: no same-title percentage "
            "change and the first figure is equal to the "
            "previous quarter "
            f"({first['metric']} {current_value} million "
            "in both quarters)"
        )
        return result
    sign = 1 if current_value > previous_value else -1
    result["score"] = float(sign)
    result["channel"] = "sequential"
    result["evidence"] = {
        "metric": first["metric"],
        "current": first,
        "current_millions": current_value,
        "previous": prev_figure,
        "previous_millions": previous_value,
    }
    return result


def _quarter_key(record):
    """(year, quarter) for a fixture record, from its "quarter"
    field ("Q3 2026") or, failing that, from a "Qn YYYY"
    token in its title. None when neither yields a quarter."""
    label = record.get("quarter") or ""
    match = _QUARTER_LABEL_RE.match(str(label).strip())
    if match:
        return (int(match.group(2)), int(match.group(1)))
    found = _QUARTER_RE.search(record.get("title") or "")
    if found:
        text = found.group(0)
        return (int(text[-4:]), int(text[1]))
    return None


def _previous_quarter_key(key):
    """The quarter immediately before ``(year, quarter)``."""
    year, quarter = key
    if quarter > 1:
        return (year, quarter - 1)
    return (year - 1, 4)


def score_titles(records):
    """Score every title in a fixture by the §16.1 rule.

    ``records`` is a list of ``{"ticker", "quarter", "title"}``
    dicts (the frozen 20-title fixture's "filers" list). Each
    title is scored with its previous quarter's title for the
    same filer — but ONLY when that previous quarter exists in
    the fixture AND both titles are the same period type (a
    quarterly figure is never compared with a full-year
    figure). Returns one result per record, in input order,
    each carrying ``ticker``, ``quarter``, ``title`` plus the
    ``score_title`` result.
    """
    by_key = {}
    for record in records:
        key = _quarter_key(record)
        if key is not None:
            by_key[(record.get("ticker"), key)] = record
    results = []
    for record in records:
        title = record.get("title") or ""
        key = _quarter_key(record)
        previous_title = None
        previous_quarter = None
        if key is not None:
            prev_key = _previous_quarter_key(key)
            prev_record = by_key.get((record.get("ticker"), prev_key))
            if prev_record is not None:
                prev_title = prev_record.get("title") or ""
                if period_type(title) is not None and period_type(title) == period_type(
                    prev_title
                ):
                    previous_title = prev_title
                    previous_quarter = prev_record.get("quarter")
        scored = score_title(title, previous_title=previous_title)
        results.append(
            {
                "ticker": record.get("ticker"),
                "quarter": record.get("quarter"),
                "title": title,
                "previous_quarter": previous_quarter,
                **scored,
            }
        )
    return results
