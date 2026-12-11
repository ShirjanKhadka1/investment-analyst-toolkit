"""Figure-reading sentiment — Round 17, PR 17.1, protocol §17.1
(unified sentiment rule: direction + negation + magnitude in
one rule), built on the Round 16.1 figure rule (protocol
§16.1).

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

Round 17.1 unifies the three components that never met: the
figure rule gains (i) a range/guidance guard — figures inside
a "between X and/to Y" construction are range figures,
recorded separately, never attached; (ii) negation of the
channel (a) direction word via the exact 16.2 machinery
(``toolkit.headlines.direction_word_negated``) — a negated
direction word FLIPS the channel (a) sign; (iii) a magnitude
band on every direction evidence, from fixed structural
thresholds. Channel (b) is unchanged from 16.1 except for
the magnitude band; negation never applies to a numeric
comparison. The lexicon is UNCHANGED.

Round 20.3 widens ONLY the channel-(a) percentage-token
matcher (protocol §20.3, pre-registered): a percentage is a
number followed by "%" OR by the whole-word token "percent"
OR by the whole-word token sequence "per cent"
(case-insensitive). ONLY digits count as the number —
spelled-out number words ("twelve percent") are NOT in
scope. Everything else is the unchanged 17.1 machinery: the
SAME direction-word list (plus "rose", which §20.3's own
synthetic case requires — see the DIRECTION_WORDS comment,
the 17.1 "fell" precedent), the SAME magnitude bands, the SAME
range guard, the SAME negation handling of figure-direction,
the SAME nearest-noun figure attachment. No other token, no
other channel, no other rule changes. The lexicon is
UNCHANGED. The tie-break is UNCHANGED. "percentage" does
not match ("percent" must be a whole word); a number token
followed by "percent" is one percentage token, never a
separate number token (so "€12 percent" is no longer a
currency figure — a nonsense construction that occurs in no
frozen fixture).

Round 26.3 adds a SIGN-ONLY direction read
(``score_direction``, protocol §26.3, pre-registered):
every direction word from the FIXED list in a text,
negated words flipped by the exact 16.2 machinery — a
sign when they agree, None with ``direction_mixed``
True when they conflict, None when there are none. No
magnitude, no new words, no window change: the figure
rule is CLOSED (25.1) and this read does not widen it.
``combine_scores`` gains the optional third component
``direction_score``: 18.1 first, and only when both
components are None and there is no disagreement does
the direction sign supply the score (reason
``"direction_only"``). A component disagreement is
never overridden.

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
2. Range/guidance guard (17.1, fixed). A figure is a RANGE
   figure when it occurs inside a guidance-range
   construction: the word "between" followed within 12 tokens
   by TWO currency figures joined by "and" or "to" — both
   figures are range figures. Range figures are EXCLUDED from
   attachment entirely (recorded separately in
   ``range_figures``, with spans); they never attach to a
   metric and never enter the first-figure choice for the
   sequential comparison. A "between" with only one currency
   figure in range, or two figures not joined by "and"/"to",
   is NOT a range construction — the figures attach normally.
   The guard runs BEFORE attachment, so a range figure can no
   longer misattach to a nearby metric noun.
3. Direction evidence, in this priority order:
   (a) Same-title explicit change. A percentage token in the
   title accompanied by a direction word from the FIXED list
   {up, down, rise, fall, fell, increase, decrease, grew,
   declined, higher, lower} within 3 tokens of the percentage:
   the direction word's sign is the score — FLIPPED when the
   16.2 negation machinery says the direction word is
   negated (an odd number of negation tokens from the FIXED
   16.2 list ending within 3 words before it; two cancel).
   The negation evidence (negated or not, the tokens found)
   is recorded on the score. A percentage with no direction
   word in range is not evidence. Per the protocol text,
   channel (a) is defined on the percentage + direction word
   alone — it does not require an attached figure — so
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
   via channel (a). Negation does NOT apply to a numeric
   comparison: numbers are not negated. The comparison uses
   the FIRST attached figure in title order (range figures
   excluded by rule 2).
4. Magnitude (17.1, fixed). Every direction evidence carries
   a relative change: channel (a) — the percentage value
   itself; channel (b) — |current − previous| / previous ×
   100. When the previous value is 0, the magnitude is
   "undefined" and the score still follows the sign. Fixed
   bands (structural thresholds, not derived from the
   fixture): |Δ| < 1% → noise → the evidence is NO direction
   (score None); 1% ≤ |Δ| < 5% → "small"; 5% ≤ |Δ| < 15% →
   "medium"; |Δ| ≥ 15% → "large". The score stays ±1.0 when
   direction exists — magnitude is a reported band, never a
   score weight. The band and the relative change are
   recorded on every scored title.
5. Score. +1.0 when the direction evidence is positive, −1.0
   when negative, None when there is no direction evidence.
   A bare figure is never scored on magnitude alone.
6. Combination (fixed, protocol §18.1, applied by the eval
   via ``combine_scores`` below). A title's combined score
   is defined from the LIVE pair — the negation-aware
   lexicon score (``score_lexicon_negation``, 16.2) and the
   unified figure score (``score_figure``, this module) —
   never the word-boundary lexicon score, which stays as the
   historical record only. Both None → combined None.
   Exactly one non-None → that component's sign. Both
   non-None and agreeing → that sign. Both non-None and
   DISAGREEING in sign → combined None (conflict → abstain),
   recorded with ``component_disagreement: true``, both
   component scores, both magnitudes, and ``combined_reason:
   "component_disagreement"``. The disagreement is preserved
   in the record, not hidden: the information survives, the
   invented sign does not.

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
- A channel (a) percentage below the 1% noise band yields no
  direction from (a), and the title then falls through to
  channel (b) like any title with no (a) evidence; the noise
  evidence stays recorded on the result when (b) also yields
  nothing. The protocol does not specify this combination;
  the fall-through is the natural priority order (a) then
  (b), and no fixture title is affected (every fixture
  direction is ≥5%).

Stdlib only. No network anywhere: every input is a title
string (or a fixture record), never a fetch.
"""

from __future__ import annotations

import re

from toolkit.headlines import direction_word_negated

__all__ = [
    "DIRECTION_WINDOW",
    "DIRECTION_WORDS",
    "FIGURE_WINDOW",
    "METRIC_NOUNS",
    "RANGE_WINDOW",
    "combine_scores",
    "extract_figures",
    "magnitude_band",
    "period_type",
    "score_direction",
    "score_title",
    "score_titles",
]

# Fixed vocabulary (protocol §16.1): metric nouns a figure may
# attach to, matched as whole tokens, case-insensitive.
METRIC_NOUNS = frozenset(
    ("sales", "revenue", "income", "profit", "backlog", "earnings", "eps", "margin")
)

# Fixed direction words (protocol §16.1) with their sign,
# matched as whole tokens, case-insensitive. Round 17.1 adds
# "fell": the §17.1 list as printed omits it, but the
# protocol's own fixed-semantics example requires it —
# "sales never fell 5%" scores +1.0 (and §17.1 rule 6
# repeats "sales never fell 3%" → +1.0) — and "fall" alone
# cannot read it. No fixture title contains "fell", so this
# is not fixture tuning; it makes the printed list match the
# protocol's stated semantics. Round 20.3 adds "rose" on
# the same precedent: the §20.3 synthetic case "rose 8 per
# cent" is pre-registered at +1.0, medium, and "rise" alone
# cannot read it. No frozen title or passage contains
# "rose" (verified by whole-word grep over both title
# fixtures and all frozen exhibit texts), so it moves no
# frozen score; it makes the printed list match the
# protocol's stated semantics. The list is otherwise
# unchanged from 17.1.
DIRECTION_WORDS = {
    "up": 1,
    "rise": 1,
    "rose": 1,
    "increase": 1,
    "grew": 1,
    "higher": 1,
    "down": -1,
    "fall": -1,
    "fell": -1,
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

# Range/guidance guard (protocol §17.1 rule 2): a "between"
# followed within this many tokens by two currency figures
# joined by "and" or "to" is a guidance-range construction.
RANGE_WINDOW = 12
RANGE_JOINERS = frozenset(("and", "to"))

# Fixed magnitude bands (protocol §17.1 rule 4): structural
# thresholds on |Δ| in percent, not derived from the fixture.
# |Δ| < 1% is noise (no direction); 1% ≤ |Δ| < 5% "small";
# 5% ≤ |Δ| < 15% "medium"; |Δ| ≥ 15% "large".
MAGNITUDE_SMALL_MIN = 1.0
MAGNITUDE_MEDIUM_MIN = 5.0
MAGNITUDE_LARGE_MIN = 15.0
MAGNITUDE_UNDEFINED = "undefined"

_TOKEN_RE = re.compile(
    r"€|\$|¥|\d[\d,]*(?:\.\d+)?%|"
    r"\d[\d,]*(?:\.\d+)?(?:\s+percent\b|\s+per\s+cent\b)|"
    r"\d[\d,]*(?:\.\d+)?|[A-Za-z]+",
    re.IGNORECASE,
)
# A spelled-out percentage token ("12 percent", "8 per cent"):
# digits followed by the whole-word token "percent" or the
# whole-word token sequence "per cent" (case-insensitive).
# The trailing \b keeps "percentage" out: "12 percentage"
# is a number token followed by a word token, not a
# percentage token. The spelled-out alternative MUST precede
# the plain-number alternative in _TOKEN_RE, or "12" would
# match first and "percent" would tokenise as a word.
_SPELLED_OUT_PERCENT_RE = re.compile(
    r"^\d[\d,]*(?:\.\d+)?\s+(?:percent|per\s+cent)$", re.IGNORECASE
)
# The leading number of a percentage token ("28%" -> "28",
# "12 percent" -> "12", "8 per cent" -> "8").
_PERCENT_VALUE_RE = re.compile(r"^(\d[\d,]*(?:\.\d+)?)")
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

    A token is a currency symbol, a percentage (``28%``,
    ``12 percent``, ``8 per cent``), a number (commas and
    decimals allowed), or a word. Punctuation and whitespace
    are separators, never tokens — so "€11.7"
    tokenises as ["€", "11.7"] and "Full-year" as
    ["Full", "year"]. A spelled-out percentage is ONE token
    ("12 percent", span covering both words)."""
    return [
        _Token(m.group(0), m.start(), m.end()) for m in _TOKEN_RE.finditer(title or "")
    ]


def _token_kind(token):
    """Classify a token: currency / percent / number / word.

    A spelled-out percentage token ("12 percent", "8 per
    cent") is a percent token, exactly like "28%"."""
    text = token.text
    if text in ("€", "$", "¥") or text.upper() in ("EUR", "USD", "JPY"):
        return "currency"
    if text.endswith("%") or _SPELLED_OUT_PERCENT_RE.match(text):
        return "percent"
    if text[0].isdigit():
        return "number"
    return "word"


def _percent_value(text):
    """A percentage token's value: the leading number
    ("28%" -> 28.0, "12 percent" -> 12.0, "8 per cent" ->
    8.0). Commas stripped, decimals kept."""
    return float(_PERCENT_VALUE_RE.match(text).group(1).replace(",", ""))


def _parse_number(text):
    """A number token's value (commas stripped, decimals kept)."""
    return float(text.replace(",", ""))


def _figure_occurrences(tokens, kinds, title):
    """All figure occurrences in title order.

    Each occurrence is a dict with ``start_idx`` / ``end_idx``
    (token positions of the currency token and of the last
    figure token) and the figure fields (``value``,
    ``currency``, ``unit``, ``span_start``, ``span_end``,
    ``span_text``) — no metric attached yet. A currency token
    with no number after it is not a figure (e.g. a bare "€"
    in prose)."""
    occurrences = []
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
        occurrences.append(
            {
                "start_idx": i,
                "end_idx": end_idx,
                "value": value,
                "currency": CURRENCY_TOKENS.get(
                    tokens[i].text.upper(), CURRENCY_TOKENS[tokens[i].text]
                ),
                "unit": unit,
                "span_start": tokens[i].start,
                "span_end": tokens[end_idx].end,
                "span_text": title[tokens[i].start : tokens[end_idx].end],
            }
        )
        i = end_idx + 1
    return occurrences


def _range_figure_starts(tokens, kinds, occurrences):
    """Token start indices of the RANGE figures in a title
    (protocol §17.1 rule 2).

    A figure is a range figure when it occurs inside a
    guidance-range construction: the word "between" followed
    within ``RANGE_WINDOW`` tokens by TWO currency figures
    joined by "and" or "to" — the joiner must sit immediately
    after the first figure and the second figure must start
    immediately after the joiner, with its currency token
    still within the window of "between". Both figures are
    range figures. A "between" with only one currency figure
    in range, or two figures not joined by "and"/"to", is NOT
    a range construction. Percentage ranges ("between 54% and
    56%") carry no currency figure and never trigger the
    guard."""
    range_starts = set()
    figure_by_start = {occ["start_idx"]: occ for occ in occurrences}
    for b, token in enumerate(tokens):
        if kinds[b] != "word" or token.text.lower() != "between":
            continue
        first = next(
            (occ for occ in occurrences if b < occ["start_idx"] <= b + RANGE_WINDOW),
            None,
        )
        if first is None:
            continue
        join_idx = first["end_idx"] + 1
        if (
            join_idx >= len(tokens)
            or kinds[join_idx] != "word"
            or tokens[join_idx].text.lower() not in RANGE_JOINERS
        ):
            continue
        second = figure_by_start.get(join_idx + 1)
        if second is None or second["start_idx"] > b + RANGE_WINDOW:
            continue
        range_starts.add(first["start_idx"])
        range_starts.add(second["start_idx"])
    return range_starts


def extract_figures(title):
    """Extract and attach the figures in one title.

    Returns ``(attached, unattributed, range_figures)``: each
    figure is a dict with ``metric`` (attached only),
    ``value``, ``currency``, ``unit`` (``"billion"`` /
    ``"million"`` / ``"trillion"`` / None), ``span_start``,
    ``span_end`` and ``span_text`` into the title text. A
    figure is a currency token + a number + an optional
    magnitude word; it attaches to the NEAREST metric noun
    within ``FIGURE_WINDOW`` tokens on either side (ties: the
    noun after the figure wins). A figure with no metric noun
    in the window is unattributed. Range figures (protocol
    §17.1 rule 2 — inside a "between X and/to Y"
    construction) are EXCLUDED from attachment entirely: they
    appear only in ``range_figures``, never in ``attached``
    or ``unattributed``. All three lists are in title order;
    the comparison uses the FIRST attached figure.
    """
    tokens = _tokenize(title)
    kinds = [_token_kind(t) for t in tokens]
    occurrences = _figure_occurrences(tokens, kinds, title)
    range_starts = _range_figure_starts(tokens, kinds, occurrences)
    attached = []
    unattributed = []
    range_figures = []
    for occ in occurrences:
        figure = {k: v for k, v in occ.items() if k not in ("start_idx", "end_idx")}
        if occ["start_idx"] in range_starts:
            range_figures.append(figure)
            continue
        # Nearest metric noun within the window. Distance is
        # measured in token positions to the nearest token of
        # the figure; ties go to the noun after the figure.
        best = None
        for j, token in enumerate(tokens):
            if kinds[j] != "word":
                continue
            if token.text.lower() not in METRIC_NOUNS:
                continue
            distance = min(
                abs(j - k) for k in range(occ["start_idx"], occ["end_idx"] + 1)
            )
            if distance > FIGURE_WINDOW:
                continue
            key = (distance, 0 if j > occ["end_idx"] else 1, j)
            if best is None or key < best[0]:
                best = (key, token.text.lower())
        if best is None:
            unattributed.append(figure)
        else:
            figure = {"metric": best[1], **figure}
            attached.append(figure)
    return attached, unattributed, range_figures


def magnitude_band(relative_change_pct):
    """Magnitude band for a relative change in percent
    (protocol §17.1 rule 4): None when |Δ| < 1% (noise — no
    direction), else "small" / "medium" / "large". The bands
    are fixed structural thresholds, not derived from the
    fixture. ``relative_change_pct`` must be a number; the
    "undefined" case (previous value 0 in a sequential
    comparison) is recorded by the caller as
    ``MAGNITUDE_UNDEFINED``, never passed here."""
    change = abs(relative_change_pct)
    if change < MAGNITUDE_SMALL_MIN:
        return None
    if change < MAGNITUDE_MEDIUM_MIN:
        return "small"
    if change < MAGNITUDE_LARGE_MIN:
        return "medium"
    return "large"


def score_direction(text):
    """The sign-only direction read (Round 26, PR 26.3,
    protocol §26.3).

    Collects every direction word in ``text`` from the
    FIXED list (``DIRECTION_WORDS``, 12 words — NO new
    words). Negation uses the exact 16.2 machinery
    (``direction_word_negated``): a negated direction word
    FLIPS its sign, exactly as channel (a) does. If all
    surviving signs agree, that sign is the read; if they
    conflict, the sign is None with ``direction_mixed``
    True recorded — never forced; if no direction word
    occurs, the sign is None with ``direction_mixed``
    False. No magnitude: a direction word with no
    percentage has none to report, and none is invented
    (25.1 — the figure rule is CLOSED, ``DIRECTION_WINDOW``
    stays 3, this function does not widen it).

    Returns a dict with ``direction_sign`` (+1.0 / -1.0 /
    None), ``direction_words`` (the direction words found,
    lowercased, in text order, duplicates kept), ``direction_mixed``
    (bool) and ``direction_evidence`` (one entry per word:
    word, sign after negation, negated, negation tokens,
    char span — so the read is auditable). Pure function,
    stdlib only.
    """
    text = text or ""
    tokens = _tokenize(text)
    kinds = [_token_kind(token) for token in tokens]
    evidence = []
    for token, kind in zip(tokens, kinds):
        if kind != "word":
            continue
        word = token.text.lower()
        sign = DIRECTION_WORDS.get(word)
        if sign is None:
            continue
        negated, negation_tokens = direction_word_negated(
            text, token.start)
        if negated:
            sign = -sign
        evidence.append({
            "word": word,
            "sign": float(sign),
            "negated": negated,
            "negation_tokens": negation_tokens,
            "span_start": token.start,
            "span_end": token.end,
        })
    words = [entry["word"] for entry in evidence]
    signs = {entry["sign"] for entry in evidence}
    mixed = len(signs) > 1
    if not evidence or mixed:
        direction_sign = None
    else:
        direction_sign = next(iter(signs))
    return {
        "direction_sign": direction_sign,
        "direction_words": words,
        "direction_mixed": mixed,
        "direction_evidence": evidence,
    }


def combine_scores(lexicon_score, figure_score,
                     lexicon_magnitude=None, figure_magnitude=None,
                     direction_score=None):
    """Combine the LIVE sentiment pair into one score
    (protocol §18.1, Round 18.1 — the tie-break rule).

    The pair is the negation-aware lexicon score
    (``score_lexicon_negation``, 16.2) and the unified figure
    score (``score_figure``, §17.1); the word-boundary
    lexicon score is NOT part of the pair. The rule is
    mechanical, no outcome tuning:

    1. Both None → combined None (``"both_none"``).
    2. Exactly one non-None → combined is that sign
       (``"lexicon_only"`` / ``"figure_only"``).
    3. Both non-None and the signs AGREE → combined is that
       sign (``"agreement"``).
    4. Both non-None and the signs DISAGREE → combined None
       (conflict → abstain), recorded with
       ``component_disagreement: True``, both component
       scores, both magnitudes, and ``combined_reason:
       "component_disagreement"``.

    Round 26.3 (protocol §26.3) adds an OPTIONAL third
    component, ``direction_score`` — the sign-only
    direction read (``score_direction``). The triple is
    combined by first combining (lexicon, figure) per 18.1
    above, and ONLY if that result is None AND there is no
    component disagreement does the direction sign supply
    the score (``combined_reason: "direction_only"``). The
    direction channel NEVER overrides a component
    disagreement: a disagreement stays None whatever the
    direction sign says. When ``direction_score`` is None
    (the default) the combination is exactly 18.1 — no
    existing caller changes behaviour.

    Scores are ±1.0 or None from both scorers; a 0.0 score
    (never produced by either scorer) has sign 0 and agrees
    only with another 0.0. The lexicon carries no magnitude,
    so ``lexicon_magnitude`` is None unless the caller
    supplies one; the figure magnitude is the band
    (``"small"`` / ``"medium"`` / ``"large"`` /
    ``"undefined"``) or None. Returns a dict with the two
    component scores and magnitudes, ``direction_score``,
    ``combined_score`` (+1.0 / -1.0 / None),
    ``component_disagreement`` (bool) and
    ``combined_reason``. Pure function, stdlib only.
    """
    def _sign(score):
        if score is None:
            return None
        if score > 0:
            return 1.0
        if score < 0:
            return -1.0
        return 0.0

    record = {
        "lexicon_score": lexicon_score,
        "figure_score": figure_score,
        "lexicon_magnitude": lexicon_magnitude,
        "figure_magnitude": figure_magnitude,
        "direction_score": direction_score,
        "combined_score": None,
        "component_disagreement": False,
        "combined_reason": "both_none",
    }
    if lexicon_score is None and figure_score is None:
        if direction_score is not None:
            # Round 26.3: both components are None, so no
            # disagreement exists to override — the
            # direction sign supplies the score.
            record["combined_score"] = _sign(direction_score)
            record["combined_reason"] = "direction_only"
        return record
    if lexicon_score is None:
        record["combined_score"] = _sign(figure_score)
        record["combined_reason"] = "figure_only"
        return record
    if figure_score is None:
        record["combined_score"] = _sign(lexicon_score)
        record["combined_reason"] = "lexicon_only"
        return record
    if _sign(lexicon_score) == _sign(figure_score):
        record["combined_score"] = _sign(lexicon_score)
        record["combined_reason"] = "agreement"
        return record
    record["component_disagreement"] = True
    record["combined_reason"] = "component_disagreement"
    return record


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


def _same_title_change(tokens, kinds, title):
    """Channel (a): the first percentage token in title order
    that carries a direction word within ``DIRECTION_WINDOW``
    tokens. Returns ``(sign, evidence)`` or ``(None, None)``.
    The direction word's sign is the evidence — FLIPPED when
    the 16.2 negation machinery says the direction word is
    negated (``direction_word_negated`` on the word's char
    offset); the evidence records the negation (negated or
    not, the tokens found) so the flip is auditable. The
    evidence also carries the magnitude: the percentage value
    itself is the relative change, and its band
    (``magnitude_band``). A percentage below the 1% noise band
    is NO direction: ``(None, evidence)`` with the noise
    recorded, so the caller can fall through to channel (b).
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
        negated, negation_tokens = direction_word_negated(title, tokens[j].start)
        if negated:
            sign = -sign
        percent_value = _percent_value(token.text)
        band = magnitude_band(percent_value)
        evidence = {
            "percent_token": token.text,
            "percent_span_start": token.start,
            "percent_span_end": token.end,
            "direction_word": word,
            "direction_span_start": tokens[j].start,
            "direction_span_end": tokens[j].end,
            "negated": negated,
            "negation_tokens": negation_tokens,
            "relative_change_pct": percent_value,
            "magnitude": band,
        }
        if band is None:
            # Below the 1% noise band: no direction from (a).
            return None, evidence
        return sign, evidence
    return None, None


def score_title(title, previous_title=None):
    """Score one title by the §17.1 unified figure rule.

    ``previous_title`` is the previous quarter's title for the
    same filer, already checked to be the same period type by
    the caller (``score_titles`` does that check); pass None
    when there is no previous quarter (the earliest quarter in
    the fixture can only score via channel (a)). Returns a
    dict with ``score`` (+1.0 / -1.0 / None), ``channel``
    (``"same_title_change"`` / ``"sequential"`` / None),
    ``figures`` (attached, in title order), ``figures``' span
    text is always exactly ``title[span_start:span_end]``,
    ``unattributed_figures``, ``range_figures`` (protocol
    §17.1 rule 2 — guidance-range figures, attached to NO
    metric), ``period_type``, ``evidence``, ``reason``,
    ``magnitude`` (``"small"`` / ``"medium"`` / ``"large"``
    when direction exists, ``"undefined"`` when a sequential
    comparison's previous value is 0, else None) and
    ``relative_change_pct`` (the percentage value for channel
    (a), |current − previous| / previous × 100 for channel
    (b), None when the magnitude is undefined or no direction
    evidence was evaluated).
    """
    title = title or ""
    tokens = _tokenize(title)
    kinds = [_token_kind(t) for t in tokens]
    attached, unattributed, range_figures = extract_figures(title)
    result = {
        "score": None,
        "channel": None,
        "figures": attached,
        "unattributed_figures": unattributed,
        "range_figures": range_figures,
        "period_type": period_type(title),
        "evidence": None,
        "reason": None,
        "magnitude": None,
        "relative_change_pct": None,
    }
    # Channel (a): same-title explicit change — first, by
    # priority. Defined on the percentage + direction word
    # alone (see the module docstring); no figure required.
    # The direction word's sign is FLIPPED when the 16.2
    # negation machinery says it is negated; a percentage
    # below the 1% noise band is no direction from (a) and
    # the title falls through to channel (b).
    sign, evidence = _same_title_change(tokens, kinds, title)
    if sign is not None:
        result["score"] = float(sign)
        result["channel"] = "same_title_change"
        result["evidence"] = evidence
        result["magnitude"] = evidence["magnitude"]
        result["relative_change_pct"] = evidence["relative_change_pct"]
        return result
    # (a) yielded no direction: either no percentage carried
    # a direction word (evidence None) or the one that did
    # was below the noise band (evidence recorded, magnitude
    # None). Keep the noise evidence for the record when (b)
    # also yields nothing.
    noise_evidence = evidence

    def _no_direction(reason, relative_change_pct=None):
        if noise_evidence is not None:
            result["evidence"] = noise_evidence
            result["relative_change_pct"] = noise_evidence["relative_change_pct"]
            reason = (
                reason + "; the same-title percentage change "
                f"({noise_evidence['percent_token']}) is below "
                "the 1% noise band"
            )
        elif relative_change_pct is not None:
            result["relative_change_pct"] = relative_change_pct
        result["reason"] = reason
        return result

    # Channel (b): sequential comparison on the FIRST attached
    # figure. Needs a previous title, a figure in this title,
    # and a figure with the same metric in the previous title.
    # Negation never applies to a numeric comparison.
    if previous_title is None:
        return _no_direction(
            "no direction evidence: no same-title "
            "percentage change and no previous "
            "quarter title to compare with"
        )
    if not attached:
        return _no_direction(
            "no direction evidence: no same-title "
            "percentage change and no attached "
            "figure to compare"
        )
    first = attached[0]
    prev_attached, _, _ = extract_figures(previous_title)
    prev_figure = next(
        (f for f in prev_attached if f["metric"] == first["metric"]), None
    )
    if prev_figure is None:
        return _no_direction(
            "no direction evidence: no same-title percentage "
            f"change and no {first['metric']!r} figure in the "
            "previous quarter title to compare with"
        )
    current_value = _to_millions(first["value"], first["unit"])
    previous_value = _to_millions(prev_figure["value"], prev_figure["unit"])
    if current_value == previous_value:
        return _no_direction(
            "no direction evidence: no same-title percentage "
            "change and the first figure is equal to the "
            "previous quarter "
            f"({first['metric']} {current_value} million "
            "in both quarters)",
            relative_change_pct=0.0,
        )
    sign = 1 if current_value > previous_value else -1
    if previous_value == 0:
        # Magnitude "undefined"; the score still follows the
        # sign (protocol §17.1 rule 4).
        relative_change_pct = None
        band = MAGNITUDE_UNDEFINED
    else:
        relative_change_pct = (
            abs(current_value - previous_value) / previous_value * 100.0
        )
        band = magnitude_band(relative_change_pct)
    if band is None:
        # Below the 1% noise band: no direction.
        return _no_direction(
            "no direction evidence: no same-title percentage "
            "change and the sequential relative change "
            f"({relative_change_pct:.2f}%) is below the 1% "
            "noise band",
            relative_change_pct=relative_change_pct,
        )
    result["score"] = float(sign)
    result["channel"] = "sequential"
    result["magnitude"] = band
    result["relative_change_pct"] = relative_change_pct
    result["evidence"] = {
        "metric": first["metric"],
        "current": first,
        "current_millions": current_value,
        "previous": prev_figure,
        "previous_millions": previous_value,
        "relative_change_pct": relative_change_pct,
        "magnitude": band,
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
    """Score every title in a fixture by the §17.1 unified rule.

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
