"""Negation handling for the sentiment scorer (Round 16, PR 16.2,
protocol §16.2).

The lexicon scorer counts a word wherever it appears, with no
regard for negation: "no growth", "profit did not rise",
"never a record quarter" would all score as if the positive
word stood alone. The rule (fixed in the protocol,
mechanical): negation is handled inside
``toolkit.headlines.lexicon_sentiment`` as a new optional
parameter (default off, so the 13.3/14.2/15.3 sections remain
the historical record). The negation tokens are the FIXED
list {not, no, never, without, fails, failed, did not, does
not, do not, cannot, unable, misses, missed}, matched as
whole words (multi-word tokens as phrases), case-insensitive
for English. A lexicon match is negated when a negation token
occurs within 3 words BEFORE the matched word in the same
title — the negation token's last word is one of the three
words immediately preceding the matched word (word-distance
1..3, i.e. 0..2 words strictly between). A match before the
negation token is unaffected. A negated match FLIPS polarity
(a positive word counts as a negative hit, a negative word
as a positive hit) and is reported separately in the item
record as ``negated_words``. Two negation tokens inside the
window cancel — the match is NOT flipped. The lexicon is
UNCHANGED. The rule is proven here on SYNTHETIC headlines
first, with words that are not the real cases; the real
titles are the application, never the test. No network
anywhere: every test reads the committed fixtures.
"""

import json
from pathlib import Path

from toolkit import exhibit_titles as titles_mod
from toolkit import headlines

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-11-27.json"
TITLES_MULTI_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-06.json"
HEADLINES_AAPL_FIXTURE = ROOT / "examples" / "headlines-aapl-2026-11-27.json"
HEADLINES_ASML_FIXTURE = ROOT / "examples" / "headlines-asml-2026-11-27.json"
HEADLINES_SAP_FIXTURE = ROOT / "examples" / "headlines-sap-2026-11-27.json"


def _score(text, negation=True, word_boundary=True):
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    result = headlines.lexicon_sentiment(
        [{"text": text, "date": "2026-12-06", "source": "synthetic"}],
        lexicon, word_boundary=word_boundary, negation=negation)
    item = result["items"][0]
    return (result["score"], item["pos_words"], item["neg_words"],
            item["negated_words"])


# --- Synthetic-first: the rule on invented headlines -------------------------

def test_negated_positives_flip_to_negative():
    # Protocol §16.2, verbatim cases: a negated positive word
    # counts as a negative hit.
    assert _score("no growth") == (-1.0, [], ["growth"], ["growth"])
    assert _score("did not achieve growth") == (
        -1.0, [], ["growth"], ["growth"])
    assert _score("never record revenue") == (
        -1.0, [], ["record"], ["record"])
    assert _score("profit without growth") == (
        0.0, ["profit"], ["growth"], ["growth"])


def test_negated_negatives_flip_to_positive():
    # Protocol §16.2, verbatim cases: a negated negative word
    # counts as a positive hit.
    assert _score("no loss") == (1.0, ["loss"], [], ["loss"])
    assert _score("did not fall") == (1.0, ["fall"], [], ["fall"])
    assert _score("never weak") == (1.0, ["weak"], [], ["weak"])


def test_negation_outside_the_window_does_not_flip():
    # The negation token is more than 3 words before the
    # matched word: "no" is 6 words before "growth".
    assert _score("no change in the outlook for growth") == (
        1.0, ["growth"], [], [])


def test_window_boundary_three_words_before_flips():
    # The boundary, pinned: the negation token's last word is
    # exactly 3 words before the match ("no" ... "growth" with
    # two words between) — inside the window, so it flips;
    # one word further out ("no change in the growth", three
    # words between) is outside it and does not flip.
    assert _score("no change in growth") == (
        -1.0, [], ["growth"], ["growth"])
    assert _score("no change in the growth") == (
        1.0, ["growth"], [], [])


def test_double_negation_cancels():
    # Protocol §16.2, verbatim case: two negation tokens
    # inside the window cancel — the match is NOT flipped.
    assert _score("not without growth") == (1.0, ["growth"], [], [])
    assert _score("NOT WITHOUT GROWTH") == (1.0, ["growth"], [], [])


def test_match_before_the_negation_token_is_unaffected():
    # Protocol §16.2: a match before the negation token is
    # unaffected — the window only looks backwards. "record"
    # sits before "no" and stays positive; "dividend" sits
    # after it and flips, which is exactly the contrast the
    # rule draws.
    assert _score("growth did not continue") == (
        1.0, ["growth"], [], [])
    assert _score("record revenue, no dividend") == (
        0.0, ["record"], ["dividend"], ["dividend"])


def test_multiword_phrases_count_once_not_twice():
    # "did not" is ONE negation token, not "did not" plus a
    # bare "not" — otherwise the two would cancel and the
    # protocol's own "did not achieve growth" case would not
    # flip. The other multi-word tokens behave the same way.
    assert _score("does not expect growth") == (
        -1.0, [], ["growth"], ["growth"])
    assert _score("do not see a loss") == (
        1.0, ["loss"], [], ["loss"])
    assert _score("cannot sustain growth") == (
        -1.0, [], ["growth"], ["growth"])
    assert _score("unable to deliver growth") == (
        -1.0, [], ["growth"], ["growth"])


def test_negation_tokens_match_whole_words_only():
    # "not" inside "knot" is not a negation token, and "no"
    # inside "north" is not one either.
    assert _score("knot growth") == (1.0, ["growth"], [], [])
    assert _score("north growth") == (1.0, ["growth"], [], [])


def test_negation_is_case_insensitive():
    assert _score("No Growth") == (-1.0, [], ["growth"], ["growth"])
    assert _score("NEVER RECORD REVENUE") == (
        -1.0, [], ["record"], ["record"])


def test_more_negation_tokens():
    assert _score("growth fails to materialise") == (
        1.0, ["growth"], [], [])
    assert _score("failed to grow, no profit") == (
        -1.0, [], ["profit"], ["profit"])
    assert _score("misses profit target") == (
        -1.0, [], ["profit"], ["profit"])
    assert _score("missed the record quarter") == (
        -1.0, [], ["record"], ["record"])


def test_default_mode_is_still_off():
    # The default keeps the historical convention: negation
    # off, so the 13.3/14.2/15.3 eval sections stay the record
    # they were computed with.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    result = headlines.lexicon_sentiment(
        [{"text": "no growth", "date": "2026-12-06",
          "source": "synthetic"}], lexicon, word_boundary=True)
    assert result["score"] == 1.0
    assert result["items"][0]["pos_words"] == ["growth"]
    assert result["items"][0]["negated_words"] == []


def test_negation_also_works_under_the_substring_convention():
    # Negation is orthogonal to the matching convention: it
    # applies to whatever the scorer matched, substring or
    # whole-word.
    assert _score("no growth", word_boundary=False) == (
        -1.0, [], ["growth"], ["growth"])


def test_negated_words_reported_and_total_counted_unchanged():
    # A flip moves a hit from one side to the other — the
    # total counted words do not change.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    old = headlines.lexicon_sentiment(
        [{"text": "profit without growth", "date": "2026-12-06",
          "source": "synthetic"}], lexicon, word_boundary=True)
    new = headlines.lexicon_sentiment(
        [{"text": "profit without growth", "date": "2026-12-06",
          "source": "synthetic"}], lexicon, word_boundary=True,
        negation=True)
    assert old["total_counted"] == new["total_counted"] == 2
    assert old["score"] == 1.0
    assert new["score"] == 0.0


# --- Application: the 14.2 titles re-scored ----------------------------------

def test_rescore_14_2_titles_old_vs_new():
    # Old (word-boundary, the 15.3 record) vs new
    # (word-boundary + negation), computed by the scorer in
    # both modes — never typed. No 14.2 title contains a
    # negation token, so the honest outcome is NO CHANGE: the
    # scores, the matched words and the non-None count are
    # identical under the new rule, with 0 titles affected.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    titles = titles_mod.load_exhibit_titles_fixture(TITLES_FIXTURE)
    n_affected = 0
    for ticker in ("AAPL", "ASML", "SAP"):
        record = titles[ticker]
        assert record["status"] == "extracted"
        row = [{"text": record["title"],
                "date": record["filing"]["filed"],
                "source": "EDGAR exhibit 99.1 press release"}]
        old = headlines.lexicon_sentiment(
            row, lexicon, word_boundary=True)
        new = headlines.lexicon_sentiment(
            row, lexicon, word_boundary=True, negation=True)
        assert old["score"] == new["score"], ticker
        assert old["items"][0]["pos_words"] == \
            new["items"][0]["pos_words"], ticker
        assert old["items"][0]["neg_words"] == \
            new["items"][0]["neg_words"], ticker
        assert new["items"][0]["negated_words"] == [], ticker
        if old["score"] != new["score"]:
            n_affected += 1
    assert n_affected == 0


# --- Application: the 15.2 multi-quarter titles re-scored ---------------------

def test_rescore_15_2_titles_old_vs_new():
    # All 20 titles of the frozen 15.2 fixture, old vs new.
    # No title contains a negation token: 0 of 20 affected,
    # non-None 4 of 20 in both modes — NO CHANGE, published
    # with the exact count, not a failure to find one.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    data = json.loads(
        Path(TITLES_MULTI_FIXTURE).read_text(encoding="utf-8"))
    records = data["filers"]
    assert len(records) == 20
    n_old = n_new = n_affected = 0
    for record in records:
        assert record["status"] == "extracted"
        row = [{"text": record["title"],
                "date": record["filing"]["filed"],
                "source": "EDGAR exhibit press release"}]
        old = headlines.lexicon_sentiment(
            row, lexicon, word_boundary=True)
        new = headlines.lexicon_sentiment(
            row, lexicon, word_boundary=True, negation=True)
        assert old["score"] == new["score"], (
            record["ticker"], record["quarter"])
        assert new["items"][0]["negated_words"] == [], (
            record["ticker"], record["quarter"])
        if old["score"] is not None:
            n_old += 1
        if new["score"] is not None:
            n_new += 1
        if old["score"] != new["score"]:
            n_affected += 1
    assert (n_old, n_new, n_affected) == (4, 4, 0)


# --- Application: the 13.3 filing-item headlines re-run -----------------------

def test_rescore_13_3_filing_item_headlines_still_none():
    # Protocol §16.2: re-run the 13.3 filing-item headlines
    # under the new rule — expected still None on all three
    # filers, verified here, not assumed. The 13.3 verdict
    # stays NO EDGE.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    for path in (HEADLINES_AAPL_FIXTURE, HEADLINES_ASML_FIXTURE,
                 HEADLINES_SAP_FIXTURE):
        recorded = json.loads(Path(path).read_text(encoding="utf-8"))
        result = headlines.lexicon_sentiment(
            recorded["headlines"], lexicon, word_boundary=True,
            negation=True)
        assert result["score"] is None
        assert result["total_counted"] == 0
        assert all(item["negated_words"] == []
                   for item in result["items"])
