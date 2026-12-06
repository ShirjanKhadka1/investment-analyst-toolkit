"""Word-boundary sentiment matching (Round 15, PR 15.3, protocol §15.3).

The 14.2 win rests partly on substring artefacts: SAP's "rise"
matches inside "Enterprise", and AAPL's "record" matches inside
"records". The rule (fixed in the protocol, mechanical): a lexicon
word matches only when it appears as a WHOLE WORD — bounded on
both sides by a non-word character (or string start/end),
case-insensitive for English, raw for Nepali. The lexicon is
UNCHANGED. The rule is proven here on SYNTHETIC headlines first,
with words that are not the real cases; the real titles are the
application, never the test. No network anywhere: every test reads
the committed fixtures.
"""

import json
from pathlib import Path

from toolkit import exhibit_titles as titles_mod
from toolkit import headlines

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-11-27.json"
HEADLINES_AAPL_FIXTURE = ROOT / "examples" / "headlines-aapl-2026-11-27.json"
HEADLINES_ASML_FIXTURE = ROOT / "examples" / "headlines-asml-2026-11-27.json"
HEADLINES_SAP_FIXTURE = ROOT / "examples" / "headlines-sap-2026-11-27.json"


def _score(text, word_boundary):
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    result = headlines.lexicon_sentiment(
        [{"text": text, "date": "2026-12-06", "source": "synthetic"}],
        lexicon, word_boundary=word_boundary)
    item = result["items"][0]
    return result["score"], item["pos_words"], item["neg_words"]


# --- Synthetic-first: the rule on invented headlines -------------------------

def test_substring_artefacts_do_not_match_under_word_boundary():
    # Protocol §15.3, verbatim cases: "rise" inside "sunrise",
    # "record" inside "recording", "growth" inside "outgrowth".
    assert _score("sunrise over the market", True) == (None, [], [])
    assert _score("the recording ended", True) == (None, [], [])
    assert _score("outgrowth of the division", True) == (None, [], [])


def test_substring_convention_still_matches_the_artefacts():
    # The old convention is the control: it DOES match inside the
    # same words, so the new rule — not the lexicon — is what
    # changes the scores.
    assert _score("sunrise over the market", False) == (
        1.0, ["rise"], [])
    assert _score("the recording ended", False) == (
        1.0, ["record"], [])
    assert _score("outgrowth of the division", False) == (
        1.0, ["growth"], [])


def test_bare_word_sentence_initial_and_hyphen_adjacent_match():
    # Protocol §15.3: a bare "record", a sentence-initial
    # "Record", and a hyphen-adjacent word MUST match.
    assert _score("record", True) == (1.0, ["record"], [])
    assert _score("Record revenue", True) == (1.0, ["record"], [])
    assert _score("record-breaking quarter", True) == (
        1.0, ["record"], [])
    assert _score("pre-record levels", True) == (1.0, ["record"], [])


def test_plural_and_enterprise_shapes_do_not_match():
    # The real-case shapes, on synthetic text: "records" is not
    # "record", and "Enterprise" does not contain "rise" as a
    # whole word.
    assert _score("records for the quarter", True) == (None, [], [])
    assert _score("Our Autonomous Enterprise", True) == (None, [], [])


def test_nepali_words_match_raw_and_whole_word_only():
    # Nepali matches against the raw text: standalone words
    # match, but "नाफा" inside "नाफामा" does not — the trailing
    # Devanagari letter is a word character, so it is not a
    # boundary.
    assert _score("नाफा बढ्यो", True) == (1.0, ["नाफा", "बढ्यो"], [])
    assert _score("नाफामा वृद्धि", True) == (1.0, ["वृद्धि"], [])


def test_negative_words_and_boundaries():
    assert _score("loss and decline", True) == (
        -1.0, [], ["loss", "decline"])
    assert _score("losses mounted", True) == (None, [], [])
    assert _score("the fall-out continues", True) == (
        -1.0, [], ["fall"])


def test_default_mode_is_still_substring():
    # The default keeps the historical convention: the 13.3 and
    # 14.2 eval sections stay the record they were computed with.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    result = headlines.lexicon_sentiment(
        [{"text": "sunrise over the market", "date": "2026-12-06",
          "source": "synthetic"}], lexicon)
    assert result["items"][0]["pos_words"] == ["rise"]


# --- Application: the 14.2 titles re-scored ----------------------------------

def test_rescore_14_2_titles_old_vs_new():
    # Old (substring) vs new (word-boundary), computed by the
    # scorer in both modes — never typed. AAPL's only match was
    # "record" inside "records", so it drops to None; SAP keeps
    # 1.0 on "profit" + "outstanding" but loses the "rise"
    # inside "Enterprise"; ASML stays None.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    titles = titles_mod.load_exhibit_titles_fixture(TITLES_FIXTURE)
    expected = {
        "AAPL": (1.0, ["record"], None, []),
        "ASML": (None, [], None, []),
        "SAP": (1.0, ["profit", "rise", "outstanding"],
                1.0, ["profit", "outstanding"]),
    }
    n_old = n_new = 0
    for ticker, (old_score, old_pos, new_score, new_pos) in (
            expected.items()):
        record = titles[ticker]
        assert record["status"] == "extracted"
        row = [{"text": record["title"],
                "date": record["filing"]["filed"],
                "source": "EDGAR exhibit 99.1 press release"}]
        old = headlines.lexicon_sentiment(row, lexicon)
        new = headlines.lexicon_sentiment(
            row, lexicon, word_boundary=True)
        assert old["score"] == old_score
        assert old["items"][0]["pos_words"] == old_pos
        assert old["items"][0]["neg_words"] == []
        assert new["score"] == new_score
        assert new["items"][0]["pos_words"] == new_pos
        assert new["items"][0]["neg_words"] == []
        if old_score is not None:
            n_old += 1
        if new_score is not None:
            n_new += 1
    # The verdict change, stated as counts: 2 of 3 non-None under
    # the substring convention, 1 of 3 under whole words.
    assert (n_old, n_new) == (2, 1)


# --- Application: the 13.3 filing-item headlines re-run -----------------------

def test_rescore_13_3_filing_item_headlines_still_none():
    # Protocol §15.3: re-run the 13.3 filing-item headlines under
    # the new rule — expected still None on all three filers,
    # verified here, not assumed. The 13.3 verdict stays NO EDGE.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    for path in (HEADLINES_AAPL_FIXTURE, HEADLINES_ASML_FIXTURE,
                 HEADLINES_SAP_FIXTURE):
        recorded = json.loads(Path(path).read_text(encoding="utf-8"))
        result = headlines.lexicon_sentiment(
            recorded["headlines"], lexicon, word_boundary=True)
        assert result["score"] is None
        assert result["total_counted"] == 0
