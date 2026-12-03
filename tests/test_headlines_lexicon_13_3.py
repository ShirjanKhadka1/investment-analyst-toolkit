"""Tests for the Round 13.3 lexicon expansion (protocol §13.3b).

The expansion draws ONLY from the pre-registered fixed source
(SEC 8-K item titles + the filers' own filing language) and was
frozen BEFORE the 13.3 sentiment re-run — see
``docs/headline-sentiment-lexicon-13-3.md`` for the word-by-word
sources and the words deliberately not added. These tests pin
that: the 11.1 lists are unchanged, the new words are exactly
the documented ones, and the expanded lexicon still scores the
recorded AAPL headlines as an honest zero (no word from the
fixed source was left out, and none outside it was brought in).
"""

import json
from pathlib import Path

from toolkit import headlines

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
HEADLINES_FIXTURE = ROOT / "examples" / "headlines-aapl-2026-11-27.json"

# The 11.1 lists, verbatim — pinned so an expansion can never
# silently drop or alter a word the 11.1 eval ran on.
LEXICON_11_1 = {
    "positive_en": ["growth", "profit", "record", "surge", "gain",
                    "rise", "dividend", "bonus", "expansion",
                    "recovery", "strong"],
    "negative_en": ["loss", "fall", "drop", "decline", "fraud",
                    "default", "penalty", "probe", "crash", "slump",
                    "weak", "lawsuit"],
    "positive_ne": ["वृद्धि", "नाफा", "लाभ", "बढ्यो", "बढेको",
                    "सुधार", "badhyo", "nafa", "labh", "badheko"],
    "negative_ne": ["घाटा", "गिरावट", "घट्यो", "हानि", "ठगी",
                    "संकट", "ghata", "ghirawat", "ghatyo", "sankat"],
}

ADDED_POSITIVE_EN = ["acquisition", "completion", "momentum",
                     "outstanding", "best"]
ADDED_NEGATIVE_EN = ["bankruptcy", "receivership", "termination",
                     "impairment", "delisting", "failure",
                     "violation", "suspension", "non-reliance",
                     "triggering", "costs", "exit"]


def _load_lexicon_raw():
    return json.loads(LEXICON_FIXTURE.read_text(encoding="utf-8"))


def test_11_1_lists_unchanged():
    raw = _load_lexicon_raw()
    for key, words in LEXICON_11_1.items():
        assert raw[key][:len(words)] == words
        for word in words:
            assert word in raw[key]


def test_13_3_added_words_exactly_the_documented_ones():
    raw = _load_lexicon_raw()
    assert (sorted(set(raw["positive_en"])
                   - set(LEXICON_11_1["positive_en"]))
            == sorted(ADDED_POSITIVE_EN))
    assert (sorted(set(raw["negative_en"])
                   - set(LEXICON_11_1["negative_en"]))
            == sorted(ADDED_NEGATIVE_EN))
    assert raw["positive_ne"] == LEXICON_11_1["positive_ne"]
    assert raw["negative_ne"] == LEXICON_11_1["negative_ne"]


def test_expanded_words_score_synthetic_headlines():
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    rows = [
        {"text": "Form 8-K - Item 1.03 Bankruptcy or Receivership",
         "date": "2026-11-20", "source": "test"},
        {"text": "Form 8-K - Item 2.01 Completion of Acquisition "
                 "or Disposition of Assets",
         "date": "2026-11-21", "source": "test"},
    ]
    out = headlines.lexicon_sentiment(rows, lexicon)
    assert out["score"] is not None
    assert out["positive"] == 2  # completion, acquisition
    # Bankruptcy AND receivership: both words are in the 1.03 title.
    assert out["negative"] == 2
    assert out["total_counted"] == 4
    assert out["score"] == 0.0  # balanced, not a forced read
    assert out["items"][0]["neg_hits"] == 2
    assert out["items"][1]["pos_hits"] == 2


def test_expanded_lexicon_still_zero_on_recorded_aapl_headlines():
    # The honest zero stands: no word in the fixed source
    # matches the two recorded AAPL headline texts, so the
    # expanded lexicon scores them exactly as the 11.1 one did.
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    recorded = json.loads(
        HEADLINES_FIXTURE.read_text(encoding="utf-8"))
    out = headlines.lexicon_sentiment(recorded["headlines"], lexicon)
    assert out["score"] is None
    assert out["total_counted"] == 0
    assert out["label"] == "LOW-CONFIDENCE"
