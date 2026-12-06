"""Headline feed + lexicon sentiment — Round 11, PR 11.1.

The feed is the filer's own EDGAR filings: 8-K for US filers,
6-K for foreign filers, taken from the submissions index the
programme already records (``fetch_submissions``,
``data.sec.gov``). No new host, no new allowlist entry. An item
carries headline text + filed date + source; the text is the
filed form and its standard SEC item titles, never a summary
written by the builder.

Freshness rule (pre-registered): a headline is in-window only
if dated within 30 days before ``as_of`` (``as_of - 30 days``
<= date <= ``as_of``).

Sentiment rule (pre-registered): a lexicon score over the
in-window headlines, ``(positive - negative) / total counted
words``, where a word counts at most once per headline
(substring presence, the same convention as
``toolkit.rules_mode.sentiment_score``). Round 15.3 adds the
whole-word convention as an opt-in: ``lexicon_sentiment(...,
word_boundary=True)`` counts a word only when bounded on both
sides by a non-word character (or string start/end),
case-insensitive for English, raw for Nepali. The default
stays substring, so the 13.3 and 14.2 eval sections remain the
historical record under the convention they were computed
with; the 15.3 re-score uses the word-boundary mode. Round
16.2 adds negation handling as an opt-in:
``lexicon_sentiment(..., negation=True)`` flips the polarity
of a lexicon match when a negation token occurs within the
3-word window before it (see ``NEGATION_TOKENS`` and
``_negated``), with negated matches reported separately in
the item record as ``negated_words``. The default stays off,
so the 13.3/14.2/15.3 sections remain the historical record.
Round 17.1 reuses the same machinery for figure-direction
words via the public helper ``direction_word_negated`` — the
16.2 machinery itself is unchanged, only exposed so the
unified figure rule can ask whether a direction word is
negated. The word lists live in ``examples/headline-sentiment-lexicon.json`` —
committed as a fixture before any 11.1 sentiment was computed
— and are read from that file, never from code. The score is
labelled LOW-CONFIDENCE in every output that carries it, is
never presented as a validated signal, and never enters the
agreement rate. When no lexicon word matches, the score is
None (0 counted words) — an honest zero, not a forced read.
"""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

__all__ = [
    "FRESHNESS_DAYS",
    "ITEM_TITLES",
    "NEGATION_TOKENS",
    "direction_word_negated",
    "filings_to_headlines",
    "in_window",
    "lexicon_sentiment",
    "load_lexicon",
]

# Negation tokens (Round 16.2, protocol §16.2 — FIXED list).
# Matched as whole words (multi-word tokens as phrases),
# case-insensitive for English. A lexicon match is negated
# when a negation token occurs within 3 words BEFORE the
# matched word in the same title: the negation token's last
# word must be one of the three words immediately preceding
# the matched word (word-distance 1..3, i.e. 0..2 words
# strictly between the negation token and the match). A match
# before the negation token is unaffected. Two negation
# tokens inside the window cancel — the match is NOT flipped
# (the count of negation tokens in the window must be odd
# for a flip). Negation applies to lexicon matches only; the
# figure-direction tokens of 16.1 are NOT negated in this
# round.
NEGATION_TOKENS = (
    "not", "no", "never", "without", "fails", "failed",
    "did not", "does not", "do not", "cannot", "unable",
    "misses", "missed",
)

# Negation phrases by word count, longest first, so a
# multi-word token ("did not") is counted once as a phrase
# and its component word ("not") is not also counted.
_NEGATION_PHRASES = sorted(
    (tuple(tok.split()) for tok in NEGATION_TOKENS),
    key=len, reverse=True)
_NEGATION_WINDOW = 3

FRESHNESS_DAYS = 30

# Forms that carry filer headlines. 8-K is the US current report;
# 6-K is the foreign private issuer's current report.
HEADLINE_FORMS = ("8-K", "6-K")

# Standard Form 8-K item titles (SEC Form 8-K instructions).
# Only items in this table get a title; an unlisted item renders
# as "Item X.XX" with no title — titles are never guessed.
ITEM_TITLES = {
    "1.01": "Entry into a Material Definitive Agreement",
    "1.02": "Termination of a Material Definitive Agreement",
    "1.03": "Bankruptcy or Receivership",
    "1.04": "Mine Safety - Reporting of Shutdowns and Patterns "
            "of Violations",
    "2.01": "Completion of Acquisition or Disposition of Assets",
    "2.02": "Results of Operations and Financial Condition",
    "2.03": "Creation of a Direct Financial Obligation or an "
            "Obligation under an Off-Balance Sheet Arrangement "
            "of a Registrant",
    "2.04": "Triggering Events That Accelerate or Increase a "
            "Direct Financial Obligation or an Obligation under "
            "an Off-Balance Sheet Arrangement",
    "2.05": "Costs Associated with Exit or Disposal Activities",
    "2.06": "Material Impairments",
    "3.01": "Notice of Delisting or Failure to Satisfy a "
            "Continued Listing Rule or Standard; Transfer of "
            "Listing",
    "3.02": "Unregistered Sales of Equity Securities",
    "3.03": "Material Modification to Rights of Security Holders",
    "4.01": "Changes in Registrant's Certifying Accountant",
    "4.02": "Non-Reliance on Previously Issued Financial "
            "Statements or a Related Audit Report or Completed "
            "Interim Review",
    "5.01": "Changes in Control of Registrant",
    "5.02": "Departure of Directors or Certain Officers; "
            "Election of Directors; Appointment of Certain "
            "Officers; Compensatory Arrangements of Certain "
            "Officers",
    "5.03": "Amendments to Articles of Incorporation or Bylaws; "
            "Change in Fiscal Year",
    "5.04": "Temporary Suspension of Trading Under Registrant's "
            "Employee Benefit Plans",
    "5.05": "Amendments to the Registrant's Code of Ethics, or "
            "Waiver of a Provision of the Code of Ethics",
    "5.06": "Change in Shell Company Status",
    "5.07": "Submission of Matters to a Vote of Security Holders",
    "5.08": "Shareholder Director Nominations",
    "7.01": "Regulation FD Disclosure",
    "8.01": "Other Events",
    "9.01": "Financial Statements and Exhibits",
}

SOURCE_EDGAR = "EDGAR submissions (data.sec.gov)"

_LEXICON_KEYS = ("positive_en", "negative_en",
                 "positive_ne", "negative_ne")


def _parse_date(value):
    """ISO date string -> datetime.date, or None when unparsable."""
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _headline_text(form, items):
    """Filed text for one filing: form + standard item titles."""
    if form == "6-K":
        return "Form 6-K - Report of foreign private issuer"
    parts = []
    for item in items:
        title = ITEM_TITLES.get(item)
        if title:
            parts.append(f"Item {item} {title}")
        else:
            parts.append(f"Item {item}")
    if parts:
        return f"Form {form} - " + "; ".join(parts)
    return f"Form {form}"


def filings_to_headlines(submissions, as_of, days=FRESHNESS_DAYS,
                         forms=HEADLINE_FORMS):
    """In-window 8-K/6-K headlines from an EDGAR submissions dict.

    ``submissions`` is the dict ``edgar.fetch_submissions`` returns
    (the same recording the 10.2 fixture carries). Only filings
    with a form in ``forms`` and a filing date in-window are
    returned, oldest first. Each headline carries its text, its
    filed date, its source, and the accession/document needed to
    audit it back to the filing. No text is written by the
    builder: the text is the filed form and item titles.
    """
    as_of_date = _parse_date(as_of)
    if as_of_date is None:
        raise ValueError(f"bad as_of date: {as_of!r}")
    earliest = as_of_date - timedelta(days=days)
    filings = (submissions.get("filings") or {}).get("recent") or {}
    cik = submissions.get("cik")
    n = len(filings.get("form") or [])
    headlines = []
    for i in range(n):
        form = (filings.get("form") or [""])[i]
        if form not in forms:
            continue
        filed = ((filings.get("filingDate") or [""])[i]) or ""
        filed_date = _parse_date(filed)
        if filed_date is None:
            continue
        if not (earliest <= filed_date <= as_of_date):
            continue
        items_raw = ((filings.get("items") or [""])[i]) or ""
        items = [p.strip() for p in str(items_raw).split(",")
                 if p.strip()]
        accession = ((filings.get("accessionNumber") or [""])[i]) or ""
        document = ((filings.get("primaryDocument") or [""])[i]) or ""
        url = None
        if cik is not None and accession and document:
            url = ("https://www.sec.gov/Archives/edgar/data/"
                   f"{int(cik)}/{accession.replace('-', '')}/{document}")
        headlines.append({
            "text": _headline_text(form, items),
            "date": filed,
            "source": SOURCE_EDGAR,
            "form": form,
            "items": items,
            "accession_number": accession,
            "document": document,
            "url": url,
        })
    headlines.sort(key=lambda h: (h["date"], h["accession_number"]))
    return headlines


def in_window(headlines, as_of, days=FRESHNESS_DAYS):
    """Keep only headlines dated within ``days`` before ``as_of``."""
    as_of_date = _parse_date(as_of)
    if as_of_date is None:
        raise ValueError(f"bad as_of date: {as_of!r}")
    earliest = as_of_date - timedelta(days=days)
    kept = []
    for head in headlines or []:
        filed_date = _parse_date(head.get("date", ""))
        if filed_date is not None and earliest <= filed_date <= as_of_date:
            kept.append(head)
    return kept


def load_lexicon(path):
    """Load the sentiment word lists from the lexicon fixture.

    Returns ``{"positive": [...], "negative": [...]}`` — the
    English and Nepali lists combined. Raises ValueError when a
    list is missing or empty, so a truncated fixture can never
    silently score zero.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    words = {}
    for key in _LEXICON_KEYS:
        values = data.get(key)
        if (not isinstance(values, list) or not values
                or not all(isinstance(w, str) and w for w in values)):
            raise ValueError(
                f"lexicon fixture {path} has no usable {key!r} list")
        words[key] = values
    return {
        "positive": words["positive_en"] + words["positive_ne"],
        "negative": words["negative_en"] + words["negative_ne"],
    }


def _word_present(word, text):
    """Whole-word presence (Round 15.3, protocol §15.3): the word
    matches only when bounded on both sides by a non-word
    character (or string start/end) — ``(?<!\\w)`` / ``(?!\\w)``
    lookarounds, so a hyphen, space, punctuation mark or string
    edge counts as a boundary, but a letter, digit or underscore
    does not. English words match case-insensitively; Nepali
    words match against the raw text. ``\\w`` is Unicode-aware,
    so a Devanagari letter is a word character on both sides of
    a Nepali match."""
    flags = re.IGNORECASE if word.isascii() else 0
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)",
                     text, flags) is not None


def _word_match(word, text):
    """First whole-word match of ``word`` in ``text``, or None
    (same convention as ``_word_present``, but the match object
    is returned so the caller can locate the matched word)."""
    flags = re.IGNORECASE if word.isascii() else 0
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)",
                     text, flags)


def _substring_start(word, text):
    """Start offset of the first substring occurrence of ``word``
    in ``text``, or None (same convention as the default branch
    of ``lexicon_sentiment``: case-insensitive for English via
    the lowered text, raw for Nepali)."""
    if word.isascii():
        idx = text.lower().find(word.lower())
    else:
        idx = text.find(word)
    if idx == -1:
        idx = text.find(word)
    return idx if idx != -1 else None


def _word_tokens(text):
    """``\\w+`` tokens of ``text`` with spans: a list of
    ``(lowered_word, start, end)`` in title order. Hyphenated
    words split at the hyphen, matching the ``_word_present``
    boundary convention (a hyphen is a boundary)."""
    return [(m.group(0).lower(), m.start(), m.end())
            for m in re.finditer(r"\w+", text)]


def _negation_occurrences(text):
    """(end word-index, token text) of each negation occurrence
    in ``text``.

    The token stream is scanned left to right; at each
    position the longest negation phrase starting there wins
    (so "did not" is one occurrence ending at the index of
    "not", never also counted as a bare "not"). Each
    occurrence contributes the index of its LAST word and the
    token text as listed in ``NEGATION_TOKENS``. A token
    matches as a whole word only — "not" inside "knot" is not
    an occurrence, because the scan runs over ``\\w+``
    tokens, not substrings."""
    tokens = _word_tokens(text)
    occurrences = []
    i = 0
    while i < len(tokens):
        matched = False
        for phrase in _NEGATION_PHRASES:
            n = len(phrase)
            if i + n <= len(tokens) and tuple(
                    t[0] for t in tokens[i:i + n]) == phrase:
                occurrences.append((i + n - 1, " ".join(phrase)))
                i += n
                matched = True
                break
        if not matched:
            i += 1
    return occurrences


def _negation_end_indices(text):
    """End word-indices of the negation tokens in ``text``
    (see ``_negation_occurrences``)."""
    return [end for end, _ in _negation_occurrences(text)]


def _is_negated(match_word_index, negation_ends):
    """True when a lexicon match at word index
    ``match_word_index`` is negated: the number of negation
    tokens ending within the window before it (word-distance
    1..``_NEGATION_WINDOW``) is ODD. Zero or two (double
    negation cancels) in the window means NOT negated."""
    in_window = sum(
        1 for j in negation_ends
        if 1 <= match_word_index - j <= _NEGATION_WINDOW)
    return in_window % 2 == 1


def direction_word_negated(text, start):
    """Whether the word at char offset ``start`` in ``text``
    is negated (Round 17.1, protocol §17.1 rule 3(a)).

    The offset maps to its word index in the title's ``\\w+``
    token stream (``_match_word_index``) and the flip follows
    the exact 16.2 machinery (``_is_negated``): an ODD number
    of negation tokens from the FIXED ``NEGATION_TOKENS``
    list ending within 3 words before it; two cancel. Returns
    ``(negated, negation_tokens)`` — the negation token texts
    found ending in the window, so a caller can record the
    evidence (an empty list when nothing is found). An offset
    that lands on no word token is not negated.
    """
    tokens = _word_tokens(text)
    idx = _match_word_index(start, tokens)
    if idx is None:
        return False, []
    occurrences = _negation_occurrences(text)
    found = [tok for end, tok in occurrences if 1 <= idx - end <= _NEGATION_WINDOW]
    return _is_negated(idx, [end for end, _ in occurrences]), found


def _match_word_index(start, tokens):
    """Word index of the token containing offset ``start``, or
    None when no token contains it (cannot happen for a real
    lexicon match, which is made of word characters)."""
    for i, (_, tok_start, tok_end) in enumerate(tokens):
        if tok_start <= start < tok_end:
            return i
    return None


def lexicon_sentiment(headlines, lexicon, word_boundary=False,
                      negation=False):
    """Lexicon sentiment over headlines, by the pre-registered rule.

    Score = (positive - negative) / total counted words, where a
    word counts at most once per headline (substring presence;
    English matched case-insensitively, Nepali against the raw
    text — the ``rules_mode.sentiment_score`` convention). With
    ``word_boundary=True`` (Round 15.3, protocol §15.3) the
    matching hardens to whole words only — see
    ``_word_present`` — and the lexicon is unchanged. With
    ``negation=True`` (Round 16.2, protocol §16.2) a matched
    word is FLIPPED when a negation token from the fixed
    ``NEGATION_TOKENS`` list occurs within 3 words before it
    in the same title (an odd number of such tokens in the
    window; two cancel — see ``_is_negated``): a negated
    positive word counts as a negative hit, a negated negative
    word as a positive hit. The flip is per matched word's
    FIRST occurrence in the title (a word counts at most once
    per headline), and every negated word is listed in the
    item record as ``negated_words``. The label is
    LOW-CONFIDENCE whenever headlines are present and
    NO HEADLINES when none are. With headlines but no lexicon
    match the score is None (0 counted words).
    """
    positive_words = lexicon["positive"]
    negative_words = lexicon["negative"]
    items = []
    total_pos = 0
    total_neg = 0
    for head in headlines or []:
        text = str(head.get("text", ""))
        lowered = text.lower()
        # Round 13.3: keep the matched words, not just the counts,
        # so the eval can list exactly what the lexicon read.
        if word_boundary:
            pos_matches = [(w, _word_match(w, text))
                           for w in positive_words]
            neg_matches = [(w, _word_match(w, text))
                           for w in negative_words]
            pos_words = [w for w, m in pos_matches if m is not None]
            neg_words = [w for w, m in neg_matches if m is not None]
            match_start = {w: m.start()
                           for w, m in pos_matches + neg_matches
                           if m is not None}
        else:
            pos_words = [w for w in positive_words
                         if w in lowered or w in text]
            neg_words = [w for w in negative_words
                         if w in lowered or w in text]
            match_start = {}
            for w in pos_words + neg_words:
                start = _substring_start(w, text)
                if start is not None:
                    match_start[w] = start
        # Round 16.2: negation flips the polarity of a matched
        # word whose first occurrence has an odd number of
        # negation tokens in the 3-word window before it. The
        # total counted words do not change — a flip moves a
        # hit from one side to the other.
        negated_words = []
        if negation:
            tokens = _word_tokens(text)
            negation_ends = _negation_end_indices(text)
            for w in pos_words + neg_words:
                idx = _match_word_index(match_start[w], tokens)
                if (idx is not None
                        and _is_negated(idx, negation_ends)):
                    negated_words.append(w)
            # A flip moves a hit from one side to the other:
            # negated positives count as negative hits,
            # negated negatives as positive hits. Each list
            # keeps its origin lexicon's order, flipped words
            # appended after the unflipped ones.
            negated = set(negated_words)
            pos_set = set(pos_words)
            neg_set = set(neg_words)
            pos_words = (
                [w for w in positive_words
                 if w in pos_set and w not in negated]
                + [w for w in negative_words
                   if w in neg_set and w in negated])
            neg_words = (
                [w for w in negative_words
                 if w in neg_set and w not in negated]
                + [w for w in positive_words
                   if w in pos_set and w in negated])
        pos = len(pos_words)
        neg = len(neg_words)
        total_pos += pos
        total_neg += neg
        if pos > neg:
            stance = "positive"
        elif neg > pos:
            stance = "negative"
        else:
            stance = "unclassified"
        items.append({"text": text, "date": head.get("date", "UNKNOWN"),
                      "source": head.get("source", "UNKNOWN"),
                      "stance": stance, "pos_hits": pos, "neg_hits": neg,
                      "pos_words": pos_words, "neg_words": neg_words,
                      "negated_words": sorted(negated_words)})
    total_counted = total_pos + total_neg
    score = ((total_pos - total_neg) / total_counted
             if total_counted else None)
    sources = sorted({item["source"] for item in items})
    if not items:
        label = "NO HEADLINES"
    else:
        label = "LOW-CONFIDENCE"
    return {
        "label": label,
        "score": score,
        "positive": total_pos,
        "negative": total_neg,
        "total_counted": total_counted,
        "headline_count": len(items),
        "sources": sources,
        "items": items,
        "note": "lexicon keyword count only - not evidence about "
                "fundamentals and not a signal; LOW-CONFIDENCE in "
                "every output that carries it",
    }
