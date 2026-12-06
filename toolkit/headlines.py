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
with; the 15.3 re-score uses the word-boundary mode. The word
lists live in ``examples/headline-sentiment-lexicon.json`` —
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
    "filings_to_headlines",
    "in_window",
    "lexicon_sentiment",
    "load_lexicon",
]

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


def lexicon_sentiment(headlines, lexicon, word_boundary=False):
    """Lexicon sentiment over headlines, by the pre-registered rule.

    Score = (positive - negative) / total counted words, where a
    word counts at most once per headline (substring presence;
    English matched case-insensitively, Nepali against the raw
    text — the ``rules_mode.sentiment_score`` convention). With
    ``word_boundary=True`` (Round 15.3, protocol §15.3) the
    matching hardens to whole words only — see
    ``_word_present`` — and the lexicon is unchanged. The
    label is LOW-CONFIDENCE whenever headlines are present and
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
            pos_words = [w for w in positive_words
                         if _word_present(w, text)]
            neg_words = [w for w in negative_words
                         if _word_present(w, text)]
        else:
            pos_words = [w for w in positive_words
                         if w in lowered or w in text]
            neg_words = [w for w in negative_words
                         if w in lowered or w in text]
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
                      "pos_words": pos_words, "neg_words": neg_words})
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
