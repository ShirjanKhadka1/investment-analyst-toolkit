"""Tests for the headline feed + lexicon sentiment (Round 11, PR 11.1).

The feed is the filer's own EDGAR filings (8-K/6-K) from the
submissions index; sentiment is the pre-registered lexicon rule
``(positive - negative) / total counted words`` over the
in-window headlines, with the word lists read from the committed
lexicon fixture. No network anywhere: every test reads the
committed fixtures.
"""

import json
from pathlib import Path

import pytest

from toolkit import headlines

ROOT = Path(__file__).resolve().parent.parent
AAPL_FIXTURE = ROOT / "examples" / "real-aapl-2026-11-27.json"
HEADLINES_FIXTURE = ROOT / "examples" / "headlines-aapl-2026-11-27.json"
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# --- Feed: filings -> headlines ---------------------------------------------

def test_filings_to_headlines_aapl_in_window():
    aapl = _load(AAPL_FIXTURE)
    found = headlines.filings_to_headlines(aapl["submissions"], "2026-11-27")
    assert len(found) == 2
    assert [h["date"] for h in found] == ["2026-11-02", "2026-11-09"]
    assert all(h["form"] == "8-K" for h in found)
    assert all(h["source"] == headlines.SOURCE_EDGAR for h in found)
    first = found[0]
    assert first["items"] == ["2.02", "9.01"]
    assert first["text"] == (
        "Form 8-K - Item 2.02 Results of Operations and Financial "
        "Condition; Item 9.01 Financial Statements and Exhibits")
    assert first["accession_number"] == "0000320193-26-000024"
    assert first["url"] == (
        "https://www.sec.gov/Archives/edgar/data/320193/"
        "000032019326000024/aapl-20261102.htm")
    second = found[1]
    assert second["items"] == ["8.01", "9.01"]
    assert "Item 8.01 Other Events" in second["text"]


def test_filings_to_headlines_excludes_out_of_window_and_other_forms():
    aapl = _load(AAPL_FIXTURE)
    found = headlines.filings_to_headlines(aapl["submissions"], "2026-11-27")
    # The 2026-07-30 8-K and the 2026-11-03 10-K are both outside
    # the feed: one out of window, one the wrong form.
    assert all(h["date"] >= "2026-10-28" for h in found)
    assert all(h["form"] in ("8-K", "6-K") for h in found)
    assert not any(h["date"] == "2026-07-30" for h in found)
    assert not any(h["form"] == "10-K" for h in found)


def test_filings_to_headlines_rejects_bad_as_of():
    aapl = _load(AAPL_FIXTURE)
    with pytest.raises(ValueError):
        headlines.filings_to_headlines(aapl["submissions"], "not-a-date")


def test_headlines_fixture_matches_derivation():
    """The committed recording is exactly what the feed derives."""
    aapl = _load(AAPL_FIXTURE)
    recorded = _load(HEADLINES_FIXTURE)
    assert recorded["as_of"] == "2026-11-27"
    assert recorded["ticker"] == "AAPL"
    assert recorded["freshness_days"] == headlines.FRESHNESS_DAYS
    assert recorded["headlines"] == headlines.filings_to_headlines(
        aapl["submissions"], "2026-11-27")


def test_in_window_keeps_only_last_30_days():
    rows = [{"date": "2026-10-27"}, {"date": "2026-10-28"},
            {"date": "2026-11-27"}, {"date": "2026-11-28"}]
    kept = headlines.in_window(rows, "2026-11-27")
    assert [r["date"] for r in kept] == ["2026-10-28", "2026-11-27"]


def test_headline_text_unknown_item_has_no_title():
    assert headlines._headline_text("8-K", ["2.02", "9.99"]) == (
        "Form 8-K - Item 2.02 Results of Operations and Financial "
        "Condition; Item 9.99")
    assert headlines._headline_text("6-K", []) == (
        "Form 6-K - Report of foreign private issuer")


# --- Lexicon -----------------------------------------------------------------

def test_load_lexicon_matches_rules_mode_lists():
    """The fixture is the programme's pre-existing lexicon, plus
    the Round 13.3 expansion (protocol §13.3b): the 11.1 lists
    verbatim from rules_mode, followed by exactly the words
    documented in docs/headline-sentiment-lexicon-13-3.md."""
    from tests.test_headlines_lexicon_13_3 import ADDED_NEGATIVE_EN, ADDED_POSITIVE_EN
    from toolkit import rules_mode

    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    assert lexicon["positive"] == (list(rules_mode._POSITIVE_EN)
                                   + ADDED_POSITIVE_EN
                                   + list(rules_mode._POSITIVE_NE))
    assert lexicon["negative"] == (list(rules_mode._NEGATIVE_EN)
                                   + ADDED_NEGATIVE_EN
                                   + list(rules_mode._NEGATIVE_NE))


def test_load_lexicon_rejects_truncated_fixture(tmp_path):
    bad = tmp_path / "lexicon.json"
    bad.write_text(json.dumps({"positive_en": ["growth"]}),
                   encoding="utf-8")
    with pytest.raises(ValueError):
        headlines.load_lexicon(bad)


# --- Sentiment: the pre-registered rule --------------------------------------

def test_lexicon_sentiment_scores_by_the_rule():
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    rows = [
        {"text": "record profit growth", "date": "2026-11-02",
         "source": "EDGAR submissions (data.sec.gov)"},
        {"text": "loss and decline", "date": "2026-11-09",
         "source": "EDGAR submissions (data.sec.gov)"},
        {"text": "quarterly update", "date": "2026-11-09",
         "source": "EDGAR submissions (data.sec.gov)"},
    ]
    out = headlines.lexicon_sentiment(rows, lexicon)
    # "record profit growth": 3 positive hits; "loss and decline":
    # 2 negative hits; "quarterly update": none. Score =
    # (3 - 2) / 5 = 0.2. A word counts once per headline even when
    # it appears twice (same convention as rules_mode).
    assert out["label"] == "LOW-CONFIDENCE"
    assert out["positive"] == 3
    assert out["negative"] == 2
    assert out["total_counted"] == 5
    assert out["score"] == pytest.approx(0.2)
    assert out["headline_count"] == 3
    assert out["sources"] == ["EDGAR submissions (data.sec.gov)"]
    assert [i["stance"] for i in out["items"]] == [
        "positive", "negative", "unclassified"]


def test_lexicon_sentiment_zero_matches_is_none_not_forced():
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    recorded = _load(HEADLINES_FIXTURE)
    out = headlines.lexicon_sentiment(recorded["headlines"], lexicon)
    # The two filed 8-K headlines carry no lexicon word: the
    # score is None with 0 counted words — an honest zero, never
    # a forced BULLISH/BEARISH read.
    assert out["label"] == "LOW-CONFIDENCE"
    assert out["headline_count"] == 2
    assert out["positive"] == 0
    assert out["negative"] == 0
    assert out["total_counted"] == 0
    assert out["score"] is None
    assert [i["stance"] for i in out["items"]] == [
        "unclassified", "unclassified"]


def test_lexicon_sentiment_no_headlines():
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    out = headlines.lexicon_sentiment([], lexicon)
    assert out["label"] == "NO HEADLINES"
    assert out["score"] is None
    assert out["headline_count"] == 0
    assert out["total_counted"] == 0
