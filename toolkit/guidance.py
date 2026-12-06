"""Company guidance from earnings press releases — Round 13, PR 13.3.

The earnings persona stayed UNKNOWN on guidance because the
earnings press release is an 8-K exhibit (US filers, exhibit
99.1) or a 6-K press-release attachment (foreign filers), and
neither was parsed. This module parses the plain text of those
exhibits for forward guidance figures — revenue / net-sales /
operating-profit ranges and gross-margin points, with their
horizon — and every figure carries its source span (offsets
into the stored exhibit text). A figure that cannot be traced
to a span is never emitted: the record stays UNKNOWN with a
reason instead.

Rules (fixed before any exhibit was parsed):
- Only figures inside a guidance context count: the word
  "expect" (expects / expected) within a fixed window before
  the figure, or the figure sitting in an "outlook range of"
  phrase. Reported results, balance-sheet tables and
  risk-factor text never match, because they carry no "expect"
  in the window.
- The metric and the horizon are read from the words before
  the figure, from fixed vocabularies below — never guessed.
  A figure with no metric in its window is skipped, not
  labelled with a made-up metric.
- The same figure stated twice (headline summary + body) is
  deduplicated on (metric, horizon, low, high, value, unit);
  the earliest span is kept.
- The output is company guidance, labelled as such. It is
  never called consensus, never an expectation, and never a
  prediction: it is what the company said it expects.

Round 14, PR 14.3 (Toyota, the fourth filer): the currency
handling below also knows ¥ / JPY and the "trillion" unit, in
exactly the same pattern as the existing € / $ handling —
currency tokens in the range regexes, "¥" -> "JPY" in the
currency map, unit strings "JPY billion" / "JPY trillion"
where stated. No other parser change: no new metric keywords,
no new horizon phrases, no window changes.

Round 15, PR 15.1: the horizon vocabulary gains the exact
2026 pattern shifted to 2027, and ``guidance_for_record``
falls back to ``toolkit.table_guidance`` when the prose
parser returns no figures — Toyota's forecast is a table, so
the table reader grounds it with spans while the prose
parser still returns no figure for that exhibit. Table
figures carry ``"source": "table"``.
"""

from __future__ import annotations

import html as _html
import re

from toolkit import table_guidance as _table_guidance

__all__ = [
    "guidance_for_record",
    "html_to_text",
    "load_guidance_fixture",
    "normalize_text",
    "parse_guidance",
    "redact_contact_emails",
]

# Metric phrases the parser recognises, longest first. A figure
# is labelled with the nearest of these ending before it; ties
# on end position go to the longest phrase.
METRIC_KEYWORDS = (
    "cloud and software revenue",
    "total net sales",
    "cloud revenue",
    "operating profit",
    "total revenue",
    "net sales",
    "revenue",
)

# Horizon phrases, mapped to the normalised horizon label.
# Bare years are deliberately NOT in this table: a bare "2026"
# would also match prior-year references ("2025: ...") and
# quarter labels ("Q3 2026"), which are results, not guidance.
HORIZON_PHRASES = (
    ("fourth-quarter 2026", "Q4 2026"),
    ("fourth quarter 2026", "Q4 2026"),
    ("full-year 2026", "FY2026"),
    ("full year 2026", "FY2026"),
    ("Q4 2026", "Q4 2026"),
    ("for 2026", "FY2026"),
    ("in 2026", "FY2026"),
    ("FY2026", "FY2026"),
    # Round 15, PR 15.1: the exact 2026 pattern shifted by one
    # year (protocol §15.1). No other prose parser change: no
    # new metric keywords, no new window changes.
    ("fourth-quarter 2027", "Q4 2027"),
    ("fourth quarter 2027", "Q4 2027"),
    ("full-year 2027", "FY2027"),
    ("full year 2027", "FY2027"),
    ("Q4 2027", "Q4 2027"),
    ("for 2027", "FY2027"),
    ("in 2027", "FY2027"),
    ("FY2027", "FY2027"),
)

# How far back the parser looks for a metric / horizon /
# "expect" before a figure, in characters of normalised text.
_METRIC_WINDOW = 200
_HORIZON_WINDOW = 800
_EXPECT_WINDOW = 200
_EXPECT_WINDOW_GROWTH = 400
_EXPECT_WINDOW_AROUND = 300

_NUMBER = r"[\d,]+(?:\.\d+)?"

# Currency tokens the range regexes accept (14.3: ¥ / JPY join
# the existing € / $), and the money units (14.3: "trillion"
# joins "billion" / "million" — Toyota states guidance in
# trillions of yen). Both are the currency extension only: no
# new metric keywords, no new horizon phrases, no window
# changes.
_CUR = r"€|\$|¥|JPY"
_UNIT = r"billion|million|trillion"

_BETWEEN_RE = re.compile(
    r"between\s+(?P<cur1>" + _CUR + r")?\s*(?P<low>" + _NUMBER + r")\s*"
    r"(?P<unit1>" + _UNIT + r")\s+and\s+"
    r"(?P<cur2>" + _CUR + r")?\s*(?P<high>" + _NUMBER + r")\s*"
    r"(?P<unit2>" + _UNIT + r")", re.IGNORECASE)
_RANGE_OF_RE = re.compile(
    r"(?:outlook\s+)?range of\s+(?P<cur>" + _CUR + r")?\s*"
    r"(?P<low>" + _NUMBER + r")\s*-\s*"
    r"(?P<cur2>" + _CUR + r")?\s*(?P<high>" + _NUMBER + r")\s*"
    r"(?P<unit>" + _UNIT + r")", re.IGNORECASE)
_MARGIN_RE = re.compile(
    r"(?P<metric>gross margin)[^.;]{0,80}?around\s+"
    r"(?P<value>" + _NUMBER + r")\s*%", re.IGNORECASE)
_AROUND_MONEY_RE = re.compile(
    r"(?P<metric>R&D costs|SG&A costs)[^.;]{0,80}?around\s+"
    r"(?P<cur>" + _CUR + r")?\s*(?P<value>" + _NUMBER + r")\s*"
    r"(?P<unit>" + _UNIT + r")", re.IGNORECASE)
_RANGE_THEN_METRIC_RE = re.compile(
    r"(?P<cur>" + _CUR + r")\s*(?P<low>" + _NUMBER + r")\s*-\s*"
    r"(?P<cur2>" + _CUR + r")?\s*(?P<high>" + _NUMBER + r")\s*"
    r"(?P<unit>" + _UNIT + r")\s+"
    r"(?P<metric>operating profit(?:\s*\(non-IFRS\))?)",
    re.IGNORECASE)
_GROWTH_RE = re.compile(
    r"up\s+(?P<low>" + _NUMBER + r")%\s*to\s+"
    r"(?P<high>" + _NUMBER + r")%", re.IGNORECASE)

_CURRENCY = {"€": "EUR", "$": "USD", "¥": "JPY", "JPY": "JPY"}


def _currency(raw):
    """'€' -> 'EUR', '$' -> 'USD', '¥' / 'JPY' -> 'JPY',
    anything else -> None. The lookup is case-insensitive so
    a lowercase 'jpy' token still maps (the regexes run with
    IGNORECASE)."""
    return _CURRENCY.get((raw or "").upper())


# The same shape as the secrets gate's email pattern
# (scripts/qa_secrets.py): any address in a recorded exhibit
# would fail the gate.
_EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def redact_contact_emails(text):
    """Replace email addresses with "[email redacted]".

    Earnings exhibits carry press / investor-relations contact
    addresses (public, published in the filing — not secrets),
    but the secrets gate forbids email addresses in the tree,
    so they are redacted at record time, before parsing: the
    stored exhibit text — and therefore every guidance span,
    which is an offset into the stored text — is the redacted
    text. The contact block carries no guidance figure, so the
    parse is unaffected.
    """
    return _EMAIL_RE.sub("[email redacted]", text)


def _money_unit(raw_currency, unit):
    """'EUR billion' when a currency is stated, else 'billion'."""
    currency = _currency(raw_currency)
    return f"{currency} {unit}" if currency else unit


def html_to_text(html_text):
    """Deterministic HTML -> plain text: strip tags, unescape
    entities, collapse every whitespace run to one space.

    The same function runs at fetch time (when the exhibit
    fixture is recorded) and in tests, so the stored exhibit
    text and the parsed spans agree byte for byte.
    """
    no_tags = re.sub(r"<[^>]+>", " ", html_text)
    unescaped = _html.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def normalize_text(text):
    """Collapse whitespace and normalise dashes in exhibit text.

    The fixture stores text already normalised by this function,
    so every span ``parse_guidance`` returns is an offset into
    the stored text. Idempotent on already-normalised text.
    """
    text = text.replace("\u00a0", " ")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", text).strip()


def _number(raw):
    return float(raw.replace(",", ""))


def _nearest_keyword(text, end, window, keywords):
    """Nearest keyword ending at or before ``end`` (within the
    window). The search is case-insensitive (filing text
    capitalises sentence starts: "For 2026", "Full-year 2026");
    the returned offsets are into ``text`` unchanged. Returns
    (keyword, start, end) or None. Ties on end position go to
    the longest keyword.
    """
    start = max(0, end - window)
    haystack = text[start:end].lower()
    best = None
    for keyword in keywords:
        # Search lowercased (the haystack is lowered above) but
        # return the keyword as given, so callers that map it
        # (e.g. horizon phrases -> labels) keep working.
        needle = keyword.lower()
        idx = haystack.rfind(needle)
        while idx != -1:
            key_end = start + idx + len(needle)
            cand = (keyword, start + idx, key_end)
            if best is None or (key_end, len(keyword)) > (
                    best[2], len(best[0])):
                best = cand
            idx = haystack.rfind(needle, 0, idx)
    return best


def _nearest_horizon(text, end):
    """Nearest horizon phrase ending at or before ``end``."""
    found = _nearest_keyword(
        text, end, _HORIZON_WINDOW,
        tuple(phrase for phrase, _label in HORIZON_PHRASES))
    if found is None:
        return None
    label = dict(HORIZON_PHRASES)[found[0]]
    return label


def _has_expect(text, start, window=_EXPECT_WINDOW):
    """True when "expect" appears in the window before ``start``."""
    return "expect" in text[max(0, start - window):start].lower()


def _figure(metric, horizon, span, span_text, low=None, high=None,
            value=None, unit=None, currency=None, qualifier=None):
    figure = {
        "metric": metric,
        "horizon": horizon,
        "span_start": span[0],
        "span_end": span[1],
        "span_text": span_text,
    }
    if low is not None:
        figure["low"] = low
    if high is not None:
        figure["high"] = high
    if value is not None:
        figure["value"] = value
    if unit is not None:
        figure["unit"] = unit
    if currency is not None:
        figure["currency"] = currency
    if qualifier is not None:
        figure["qualifier"] = qualifier
    return figure


def _dedup(figures):
    """Drop repeat statements of the same figure, keeping the
    earliest span (the headline summary usually comes first)."""
    seen = set()
    kept = []
    for figure in sorted(figures, key=lambda f: f["span_start"]):
        key = (figure["metric"], figure["horizon"],
               figure.get("low"), figure.get("high"),
               figure.get("value"), figure.get("unit"))
        if key in seen:
            continue
        seen.add(key)
        kept.append(figure)
    return kept


def parse_guidance(text):
    """Parse forward guidance figures from normalised exhibit text.

    Returns a list of figure dicts, each with ``metric``,
    ``horizon``, the numeric figure (``low``/``high`` or
    ``value``), ``unit``, ``currency`` where stated, an optional
    ``qualifier`` ("around", "towards the upper end"), and the
    source span (``span_start``, ``span_end``, ``span_text``)
    into ``text``. The span text always contains the figure's
    numbers. An empty list means the exhibit carries no
    parseable guidance figure — never a guessed one.
    """
    text = normalize_text(text)
    figures = []

    for match in _BETWEEN_RE.finditer(text):
        if match.group("unit1") != match.group("unit2"):
            continue
        if not _has_expect(text, match.start()):
            continue
        metric = _nearest_keyword(
            text, match.start(), _METRIC_WINDOW, METRIC_KEYWORDS)
        horizon = _nearest_horizon(text, match.start())
        if metric is None or horizon is None:
            continue
        span = (metric[1], match.end())
        figures.append(_figure(
            metric[0], horizon, span, text[span[0]:span[1]],
            low=_number(match.group("low")),
            high=_number(match.group("high")),
            unit=_money_unit(match.group("cur1")
                             or match.group("cur2"),
                             match.group("unit1")),
            currency=_currency(match.group("cur1")
                               or match.group("cur2"))))

    for match in _RANGE_OF_RE.finditer(text):
        # Gate: "expect" within the window before the range, or
        # the range is itself phrased as an "outlook range" —
        # that phrasing only occurs in outlook sections. The
        # window is wider than for "between" ranges because an
        # outlook list ("expects: ... bullet 1 ... bullet 2")
        # puts the second bullet's range ~280 chars after the
        # verb (SAP: the €36.3 - 36.8bn bullet).
        if not (_has_expect(text, match.start(), 400)
                or match.group(0).lower().startswith("outlook")):
            continue
        metric = _nearest_keyword(
            text, match.start(), _METRIC_WINDOW, METRIC_KEYWORDS)
        horizon = _nearest_horizon(text, match.start())
        if metric is None or horizon is None:
            continue
        qualifier = None
        if "towards the upper end" in text[
                max(0, match.start() - 100):match.start()]:
            qualifier = "towards the upper end"
        span = (metric[1], match.end())
        figures.append(_figure(
            metric[0], horizon, span, text[span[0]:span[1]],
            low=_number(match.group("low")),
            high=_number(match.group("high")),
            unit=_money_unit(match.group("cur")
                             or match.group("cur2"),
                             match.group("unit")),
            currency=_currency(match.group("cur")
                               or match.group("cur2")),
            qualifier=qualifier))

    for match in _MARGIN_RE.finditer(text):
        if not _has_expect(text, match.start(), _EXPECT_WINDOW_AROUND):
            continue
        horizon = _nearest_horizon(text, match.start())
        if horizon is None:
            continue
        span = (match.start(), match.end())
        figures.append(_figure(
            "gross margin", horizon, span, text[span[0]:span[1]],
            value=_number(match.group("value")),
            unit="percent", qualifier="around"))

    for match in _AROUND_MONEY_RE.finditer(text):
        if not _has_expect(text, match.start(), _EXPECT_WINDOW_AROUND):
            continue
        horizon = _nearest_horizon(text, match.start())
        if horizon is None:
            continue
        span = (match.start(), match.end())
        figures.append(_figure(
            match.group("metric"), horizon, span,
            text[span[0]:span[1]],
            value=_number(match.group("value")),
            unit=_money_unit(match.group("cur"),
                             match.group("unit")),
            currency=_currency(match.group("cur")),
            qualifier="around"))

    for match in _RANGE_THEN_METRIC_RE.finditer(text):
        if not _has_expect(text, match.start()):
            continue
        horizon = _nearest_horizon(text, match.start())
        if horizon is None:
            continue
        span = (match.start(), match.end())
        figures.append(_figure(
            match.group("metric"), horizon, span,
            text[span[0]:span[1]],
            low=_number(match.group("low")),
            high=_number(match.group("high")),
            unit=_money_unit(match.group("cur")
                             or match.group("cur2"),
                             match.group("unit")),
            currency=_currency(match.group("cur")
                               or match.group("cur2"))))

    for match in _GROWTH_RE.finditer(text):
        if not _has_expect(text, match.start(), _EXPECT_WINDOW_GROWTH):
            continue
        metric = _nearest_keyword(
            text, match.start(), _METRIC_WINDOW, METRIC_KEYWORDS)
        horizon = _nearest_horizon(text, match.start())
        if metric is None or horizon is None:
            continue
        span = (metric[1], match.end())
        figures.append(_figure(
            metric[0] + " growth", horizon, span,
            text[span[0]:span[1]],
            low=_number(match.group("low")),
            high=_number(match.group("high")),
            unit="percent"))

    return _dedup(figures)


def guidance_for_record(record):
    """Guidance for one fixture record (one filer's exhibit).

    ``record`` carries ``exhibit_text`` (normalised plain text
    of the earnings press release) and ``filing`` provenance.
    Returns ``{"status": "grounded", "figures": [...],
    "source": {...}}`` when at least one figure parses, else
    ``{"status": "UNKNOWN", "reason": ...}``. The reason names
    what is missing: no exhibit text, or no guidance figure in
    the exhibit — never a filled-in number.
    """
    text = (record or {}).get("exhibit_text") or ""
    filing = (record or {}).get("filing") or {}
    if not text.strip():
        return {"status": "UNKNOWN",
                "reason": "no exhibit text recorded for this filer"}
    figures = parse_guidance(text)
    if figures:
        return {
            "status": "grounded",
            "figures": figures,
            "source": {
                "form": filing.get("form"),
                "exhibit": filing.get("exhibit"),
                "filed": filing.get("filed"),
                "accession_number": filing.get("accession_number"),
                "document": filing.get("document"),
                "url": filing.get("url"),
            },
        }
    # Round 15, PR 15.1: fall back to the forecast-table reader
    # when the prose parser returns no figures. Table figures
    # carry "source": "table" on each figure dict. The prose
    # reason below is kept verbatim (AAPL still reports it),
    # with the table attempt appended.
    table = _table_guidance.parse_forecast_table(text)
    if table["status"] == "grounded":
        return {
            "status": "grounded",
            "figures": table["figures"],
            "source": {
                "form": filing.get("form"),
                "exhibit": filing.get("exhibit"),
                "filed": filing.get("filed"),
                "accession_number": filing.get("accession_number"),
                "document": filing.get("document"),
                "url": filing.get("url"),
            },
        }
    return {
        "status": "UNKNOWN",
        "reason": ("the earnings press-release exhibit carries "
                   "no forward guidance figure parseable by "
                   "toolkit.guidance (no revenue/EPS range or "
                   "margin point in an 'expect' context), and "
                   "no forecast table parseable by "
                   "toolkit.table_guidance "
                   f"({table['reason']})"),
    }


def load_guidance_fixture(path):
    """Load the guidance fixture: ticker -> record dict."""
    import json
    from pathlib import Path

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {row["ticker"]: row for row in data.get("filers", [])}
