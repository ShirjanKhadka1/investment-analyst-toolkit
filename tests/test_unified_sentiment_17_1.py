"""Unified sentiment rule (Round 17, PR 17.1, protocol §17.1).

The sentiment read was three components that never met: the
lexicon flips on negation (16.2) but a figure-direction token
did not, the figure rule had no magnitude, and the
nearest-noun rule misattributed a guidance-range figure (ASML
Q3 2026: €45bn attached to "margin"). The unified rule,
fixed in the protocol and mechanical: (1) a range/guidance
guard — figures inside a "between X and/to Y" construction
are range figures, recorded separately, never attached; (2)
negation of the channel (a) direction word via the exact 16.2
machinery — a negated direction word FLIPS the channel (a)
sign; (3) a magnitude band on every direction evidence, from
fixed structural thresholds (|Δ| < 1% noise → no direction;
1% ≤ |Δ| < 5% "small"; 5% ≤ |Δ| < 15% "medium"; |Δ| ≥ 15%
"large"). The score stays ±1.0 when direction exists —
magnitude is a reported band, never a score weight. Channel
(b) is unchanged from 16.1 otherwise; negation never applies
to a numeric comparison. The lexicon is UNCHANGED.

The rule is proven here on SYNTHETIC headlines first, with
invented figures, metrics and quarters (never the real
cases); the frozen 20-title fixture is the application, never
the test. No network anywhere: every test reads the committed
fixtures.

Two protocol-text notes, recorded plainly rather than
silently resolved. First, the §17.1 direction-word list as
printed omits "fell", but the protocol's own fixed-semantics
example requires it ("sales never fell 5%" scores +1.0) and
§17.1 rule 6 repeats "sales never fell 3%" → +1.0 — so the
implementation adds "fell" (−1) to the fixed list; no fixture
title contains "fell", so this is not fixture tuning. Second,
the task summary for this PR lists "15.0% → medium", but the
pre-registered protocol §17.1 rule 4 states the bands as
5% ≤ |Δ| < 15% → "medium" and |Δ| ≥ 15% → "large" — under
those inequalities 15.0% is "large", and the protocol (not
the summary) fixes the rule, so 15.0% asserts "large" here.
No fixture title sits at exactly 15.0%, so the discrepancy
touches no fixture outcome.
"""

import json
from pathlib import Path

import pytest

from toolkit import figure_sentiment as fig
from toolkit import headlines
from toolkit.headlines import direction_word_negated

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-06.json"


def _score(title, previous_title=None):
    return fig.score_title(title, previous_title=previous_title)


def _titles(records):
    return fig.score_titles(records)


def _fixture_results():
    records = json.loads(TITLES_FIXTURE.read_text(encoding="utf-8"))["filers"]
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    figure_results = fig.score_titles(records)
    rows = []
    for record, figure_result in zip(records, figure_results):
        old = headlines.lexicon_sentiment(
            [
                {
                    "text": record["title"],
                    "date": record["filing"]["filed"],
                    "source": "EDGAR exhibit press release",
                }
            ],
            lexicon,
            word_boundary=True,
        )
        rows.append((record, figure_result, old["score"]))
    return rows


# --- Synthetic-first: the negation helper ------------------------------------


def test_direction_word_negated_helper():
    # The public helper maps a char offset to its word index in
    # the \w+ token stream and applies the exact 16.2 rule.
    text = "Acme sales did not rise 5% in Q2 2026"
    negated, tokens = direction_word_negated(text, text.index("rise"))
    assert negated is True
    assert tokens == ["did not"]
    # The helper answers the word asked about: the "5" of "5%"
    # sits 2 words after the end of "did not", so it is in the
    # window too.
    negated_pct, _ = direction_word_negated(text, text.index("5%"))
    assert negated_pct is True
    # An offset on no word token (a space) is not negated.
    assert direction_word_negated(text, text.index(" ")) == (False, [])


def test_direction_word_negated_double_negation_cancels():
    text = "Acme sales never did not rise 5% in Q2 2026"
    negated, tokens = direction_word_negated(text, text.index("rise"))
    assert negated is False
    assert tokens == ["never", "did not"]


# --- Synthetic-first: negated direction words (channel (a)) ------------------


def test_negated_direction_word_flips_up_to_down():
    # Protocol §17.1 rule 3(a), fixed semantics: "sales did
    # not rise 5%" scores −1.0.
    result = _score("Acme sales did not rise 5% in Q2 2026")
    assert result["score"] == -1.0
    assert result["channel"] == "same_title_change"
    assert result["evidence"]["direction_word"] == "rise"
    assert result["evidence"]["negated"] is True
    assert result["evidence"]["negation_tokens"] == ["did not"]
    assert result["magnitude"] == "medium"
    assert result["relative_change_pct"] == 5.0


def test_negated_direction_word_flips_down_to_up():
    # Protocol §17.1 rule 3(a), fixed semantics: "sales never
    # fell 3%" scores +1.0. ("fell" is the protocol example's
    # word; see the module note — the printed §17.1 list omits
    # it, the example requires it.)
    result = _score("Acme sales never fell 3% in Q2 2026")
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["evidence"]["direction_word"] == "fell"
    assert result["evidence"]["negated"] is True
    assert result["evidence"]["negation_tokens"] == ["never"]
    assert result["magnitude"] == "small"
    assert result["relative_change_pct"] == 3.0


def test_double_negation_does_not_flip():
    # Two negation tokens in the window cancel: "never did not
    # rise" reads as a rise.
    result = _score("Acme sales never did not rise 5% in Q2 2026")
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["evidence"]["negated"] is False
    assert result["evidence"]["negation_tokens"] == ["never", "did not"]


def test_negation_outside_the_window_does_not_flip():
    # "did not" ends 5 words before "rise" — outside the
    # 3-word window — so the rise stands.
    result = _score(
        "Acme sales did not, in the last quarter, rise 5% in Q2 2026"
    )
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["evidence"]["negated"] is False
    assert result["evidence"]["negation_tokens"] == []


def test_direction_word_before_the_negation_token_does_not_flip():
    # The direction word "up" sits BEFORE the negation token,
    # so it is unaffected (negation looks backwards only).
    result = _score("Acme sales up 5%, did not decline in Q2 2026")
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["evidence"]["direction_word"] == "up"
    assert result["evidence"]["negated"] is False
    assert result["evidence"]["negation_tokens"] == []


def test_protocol_double_negation_example_has_no_direction_word():
    # Protocol §17.1 rule 6 writes the double-negation example
    # as "sales not without rising 5%" — but "rising" is NOT in
    # the fixed direction-word list, so the literal string
    # carries no direction evidence at all (score None). The
    # double-negation machinery itself is proven by
    # test_double_negation_does_not_flip above, which uses the
    # listed direction word "rise".
    result = _score("Acme sales not without rising 5% in Q2 2026")
    assert result["score"] is None
    assert result["channel"] is None


def test_negation_never_applies_to_a_numeric_comparison():
    # Numbers are not negated (protocol §17.1 rule 3(b)): a
    # sequential rise still scores +1.0 even though the title
    # contains a negation token elsewhere.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.2 billion total net sales "
            "in Q2 2026, did not miss guidance",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["channel"] == "sequential"


# --- Synthetic-first: range/guidance guard ----------------------------------


def test_range_figures_are_recorded_and_never_attach():
    # Protocol §17.1 rule 2, fixed shape: "expected to be
    # between €44 billion and €45 billion" — both figures are
    # range figures, neither attaches to "sales".
    result = _score(
        "Acme expects 2026 total net sales to be between "
        "€44 billion and €45 billion in Q3 2026"
    )
    assert [f["value"] for f in result["range_figures"]] == [44.0, 45.0]
    assert result["figures"] == []
    assert result["unattributed_figures"] == []
    assert result["score"] is None


def test_range_figures_joined_by_to():
    result = _score(
        "Acme expects 2026 total net sales to be between "
        "€44 billion to €45 billion in Q3 2026"
    )
    assert [f["value"] for f in result["range_figures"]] == [44.0, 45.0]
    assert result["figures"] == []


def test_percentage_range_is_not_a_figure_range():
    # "between 54% and 56%" carries no currency figure, so the
    # guard never fires; the reported figure attaches normally.
    result = _score(
        "Acme reports $3.2 billion total net sales in Q2 2026, "
        "with a gross margin between 54% and 56%"
    )
    assert result["range_figures"] == []
    assert [(f["metric"], f["value"]) for f in result["figures"]] == [
        ("sales", 3.2)
    ]


def test_reported_figure_before_a_range_still_attaches_and_compares():
    # A reported figure before a range still attaches and still
    # compares; the range figures never enter the first-figure
    # choice.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.2 billion total net sales "
            "in Q2 2026 outlook for the full year is between "
            "$12 billion and $13 billion",
        },
    ]
    scored = _titles(records)
    current = scored[1]
    assert current["figures"][0]["metric"] == "sales"
    assert current["figures"][0]["value"] == 3.2
    assert [f["value"] for f in current["range_figures"]] == [12.0, 13.0]
    assert current["unattributed_figures"] == []
    assert current["score"] == 1.0
    assert current["channel"] == "sequential"
    assert current["magnitude"] == "medium"
    assert current["relative_change_pct"] == pytest.approx(
        (3.2 - 2.9) / 2.9 * 100.0
    )


def test_between_with_one_figure_only_attaches_normally():
    # A "between" with only one currency figure in range is NOT
    # a range construction — the figure attaches normally.
    result = _score(
        "Globex reports between $3.2 billion total net sales in Q2 2026"
    )
    assert result["range_figures"] == []
    assert [(f["metric"], f["value"]) for f in result["figures"]] == [
        ("sales", 3.2)
    ]


def test_two_figures_not_joined_by_and_or_to_are_not_a_range():
    # Two figures after "between" joined by "or" (not "and" /
    # "to") are NOT a range construction — they attach (or go
    # unattributed) normally and none is recorded as a range
    # figure.
    result = _score(
        "Globex reports $3.2 billion total net sales in Q2 2026; "
        "guidance between $4.0 billion or $4.5 billion"
    )
    assert result["range_figures"] == []
    assert [(f["metric"], f["value"]) for f in result["figures"]] == [
        ("sales", 3.2)
    ]
    assert [f["value"] for f in result["unattributed_figures"]] == [4.0, 4.5]


# --- Synthetic-first: magnitude bands ----------------------------------------


@pytest.mark.parametrize(
    "title,expected_score,expected_band",
    [
        ("Acme sales up 0.5% in Q2 2026", None, None),
        ("Acme sales up 1.0% in Q2 2026", 1.0, "small"),
        ("Acme sales up 4.9% in Q2 2026", 1.0, "small"),
        ("Acme sales up 5.0% in Q2 2026", 1.0, "medium"),
        ("Acme sales up 14.9% in Q2 2026", 1.0, "medium"),
        # 15.0% is "large" under the protocol's stated bands
        # (|Δ| ≥ 15% → "large"); see the module note on the
        # task summary's conflicting "15.0% → medium".
        ("Acme sales up 15.0% in Q2 2026", 1.0, "large"),
        ("Acme sales up 15.1% in Q2 2026", 1.0, "large"),
        ("Acme sales up 28.0% in Q2 2026", 1.0, "large"),
        ("Acme sales down 0.5% in Q2 2026", None, None),
        ("Acme sales down 1.0% in Q2 2026", -1.0, "small"),
        ("Acme sales down 5.0% in Q2 2026", -1.0, "medium"),
        ("Acme sales down 15.0% in Q2 2026", -1.0, "large"),
        ("Acme sales down 15.1% in Q2 2026", -1.0, "large"),
    ],
)
def test_magnitude_bands_channel_a(title, expected_score, expected_band):
    # Protocol §17.1 rule 4: channel (a) uses the percentage
    # value itself; |Δ| < 1% is noise → NO direction.
    result = _score(title)
    assert result["score"] == expected_score
    assert result["magnitude"] == expected_band
    if expected_score is not None:
        assert result["channel"] == "same_title_change"


def test_magnitude_noise_falls_through_to_channel_b():
    # Implementation-defined (the protocol does not specify
    # this combination): a sub-1% channel (a) percentage yields
    # no direction from (a), and the title falls through to
    # channel (b) like any title with no (a) evidence. The
    # noise evidence stays recorded when (b) also yields
    # nothing — see test_magnitude_noise_recorded_when_no_b.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.2 billion total net sales "
            "in Q2 2026, up 0.5%",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["channel"] == "sequential"
    assert scored[1]["magnitude"] == "medium"


def test_magnitude_noise_recorded_when_no_b():
    result = _score("Acme sales up 0.5% in Q2 2026")
    assert result["score"] is None
    assert result["channel"] is None
    assert result["magnitude"] is None
    assert result["relative_change_pct"] == 0.5
    assert result["evidence"]["percent_token"] == "0.5%"
    assert result["evidence"]["magnitude"] is None
    assert "noise band" in result["reason"]


@pytest.mark.parametrize(
    "previous_value,current_value,expected_score,expected_band,"
    "expected_relative",
    [
        (10.0, 10.05, None, None, 0.5),
        (10.0, 10.1, 1.0, "small", 1.0),
        (10.0, 10.49, 1.0, "small", 4.9),
        (10.0, 10.5, 1.0, "medium", 5.0),
        (10.0, 11.49, 1.0, "medium", 14.9),
        (10.0, 11.5, 1.0, "large", 15.0),
        (10.0, 11.51, 1.0, "large", 15.1),
        (10.0, 9.5, -1.0, "medium", 5.0),
        (10.0, 8.49, -1.0, "large", 15.1),
    ],
)
def test_magnitude_bands_channel_b(
    previous_value, current_value, expected_score, expected_band,
    expected_relative,
):
    # Protocol §17.1 rule 4: channel (b) uses
    # |current − previous| / previous × 100.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": f"Globex reports ${previous_value} billion "
            "total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": f"Globex reports ${current_value} billion "
            "total net sales in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == expected_score
    assert scored[1]["magnitude"] == expected_band
    assert scored[1]["relative_change_pct"] == pytest.approx(
        expected_relative
    )
    if expected_score is not None:
        assert scored[1]["channel"] == "sequential"
        assert scored[1]["evidence"]["magnitude"] == expected_band


def test_magnitude_undefined_when_previous_value_is_zero():
    # Protocol §17.1 rule 4: previous value 0 → magnitude
    # "undefined" and the score still follows the sign.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $0.0 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.2 billion total net sales in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["channel"] == "sequential"
    assert scored[1]["magnitude"] == "undefined"
    assert scored[1]["relative_change_pct"] is None
    assert scored[1]["evidence"]["magnitude"] == "undefined"


def test_magnitude_band_function_boundaries():
    assert fig.magnitude_band(0.0) is None
    assert fig.magnitude_band(0.99) is None
    assert fig.magnitude_band(1.0) == "small"
    assert fig.magnitude_band(4.99) == "small"
    assert fig.magnitude_band(5.0) == "medium"
    assert fig.magnitude_band(14.99) == "medium"
    assert fig.magnitude_band(15.0) == "large"
    assert fig.magnitude_band(-28.0) == "large"


# --- Fixture: the frozen 20-title re-score (application, never the test) ------


def test_fixture_old_vs_new_no_title_loses_its_sign():
    # Win condition (i): the unified rule reads the same 6 of
    # 20 titles with the same signs as the 16.1 combined read.
    # The "old" column is the 16.1 figure score as published
    # (tests/test_figure_sentiment_16_1.py expected table);
    # the "new" column is the unified rule, computed here.
    expected_16_1 = {
        ("AAPL", "Q3 2026"): None,
        ("AAPL", "Q2 2026"): None,
        ("AAPL", "Q1 2026"): None,
        ("AAPL", "Q4 2025"): None,
        ("ASML", "Q3 2026"): 1.0,
        ("ASML", "Q2 2026"): 1.0,
        ("ASML", "Q1 2026"): None,
        ("ASML", "Q4 2025"): None,
        ("SAP", "Q3 2026"): 1.0,
        ("SAP", "Q2 2026"): 1.0,
        ("SAP", "Q1 2026"): 1.0,
        ("SAP", "Q4 2025"): 1.0,
        ("TM", "Q3 2026"): None,
        ("TM", "Q2 2026"): None,
        ("TM", "Q1 2026"): None,
        ("TM", "Q4 2025"): None,
        ("MSFT", "Q3 2026"): None,
        ("MSFT", "Q2 2026"): None,
        ("MSFT", "Q1 2026"): None,
        ("MSFT", "Q4 2025"): None,
    }
    rows = _fixture_results()
    assert len(rows) == 20
    combined = 0
    for record, figure_result, lexicon_score in rows:
        key = (record["ticker"], record["quarter"])
        assert figure_result["score"] == expected_16_1[key], key
        if lexicon_score is not None or figure_result["score"] is not None:
            combined += 1
    assert combined == 6


def test_fixture_magnitude_bands_on_all_scored_titles():
    # Win condition (ii): magnitude bands on all 6 scored
    # titles. ASML Q2 is the only medium band (5.68%); the
    # other five are large.
    expected_bands = {
        ("ASML", "Q3 2026"): ("large", (11.7 - 9.3) / 9.3 * 100.0),
        ("ASML", "Q2 2026"): ("medium", (9.3 - 8.8) / 8.8 * 100.0),
        ("SAP", "Q3 2026"): ("large", 28.0),
        ("SAP", "Q2 2026"): ("large", 27.0),
        ("SAP", "Q1 2026"): ("large", 20.0),
        ("SAP", "Q4 2025"): ("large", 22.0),
    }
    rows = _fixture_results()
    scored = [
        (r, f) for r, f, _ in rows if f["score"] is not None
    ]
    assert len(scored) == 6
    for record, figure_result in scored:
        key = (record["ticker"], record["quarter"])
        band, relative = expected_bands[key]
        assert figure_result["magnitude"] == band, key
        assert figure_result["relative_change_pct"] == pytest.approx(
            relative
        ), key
        assert figure_result["evidence"]["magnitude"] == band, key


def test_fixture_asml_q3_range_figures_attached_to_no_metric():
    # Win condition (iii): the ASML Q3 2026 €44bn/€45bn
    # figures are range figures attached to NO metric. Under
    # 16.1 the €45bn figure attached to "margin" and the €44bn
    # figure was unattributed; under the unified rule both are
    # range figures and the attached list is sales + income
    # only. The score is unchanged (+1.0 sequential on the
    # reported €11.7bn sales vs €9.3bn).
    rows = _fixture_results()
    _, figure_result, _ = next(
        r for r in rows if r[0]["ticker"] == "ASML" and r[0]["quarter"] == "Q3 2026"
    )
    assert [f["value"] for f in figure_result["range_figures"]] == [44.0, 45.0]
    assert [f["metric"] for f in figure_result["figures"]] == [
        "sales",
        "income",
    ]
    assert figure_result["unattributed_figures"] == []
    assert figure_result["score"] == 1.0
    assert figure_result["channel"] == "sequential"
    assert figure_result["magnitude"] == "large"


def test_fixture_all_asml_range_figures():
    # Every ASML title carries a guidance range; all four are
    # now recorded as range figures, none attached.
    expected = {
        ("ASML", "Q3 2026"): [44.0, 45.0],
        ("ASML", "Q2 2026"): [43.0, 45.0],
        ("ASML", "Q1 2026"): [36.0, 40.0],
        ("ASML", "Q4 2025"): [34.0, 39.0],
    }
    rows = _fixture_results()
    for record, figure_result, _ in rows:
        if record["ticker"] != "ASML":
            continue
        key = (record["ticker"], record["quarter"])
        assert [f["value"] for f in figure_result["range_figures"]] == (
            expected[key]
        ), key


def test_fixture_span_containment():
    # Every attached, unattributed and range figure's span text
    # is exactly title[span_start:span_end].
    rows = _fixture_results()
    for record, figure_result, _ in rows:
        title = record["title"]
        for figure in (
            figure_result["figures"]
            + figure_result["unattributed_figures"]
            + figure_result["range_figures"]
        ):
            assert figure["span_text"] == title[
                figure["span_start"] : figure["span_end"]
            ]


def test_fixture_no_negation_in_any_scored_title():
    # No fixture title negates its direction word: every
    # channel (a) evidence records negated False with no
    # negation tokens found. (Negation of figure-direction is
    # proven on synthetic headlines above; the frozen feed
    # contains no negation to handle — same honest outcome as
    # 16.2.)
    rows = _fixture_results()
    for record, figure_result, _ in rows:
        if figure_result["channel"] != "same_title_change":
            continue
        assert figure_result["evidence"]["negated"] is False
        assert figure_result["evidence"]["negation_tokens"] == []
