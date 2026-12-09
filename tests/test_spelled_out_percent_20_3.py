"""Spelled-out percentage figure rule — Round 20, PR 20.3,
protocol §20.3.

The 17.1 figure rule's channel (a) only recognises a
percentage token ending in "%", so "up 12 percent" scores
None. This round widens ONLY the percentage-token matcher:
a percentage is a number followed by "%" OR by the
whole-word token "percent" OR by the whole-word token
sequence "per cent" (case-insensitive). ONLY digits count
as the number — spelled-out number words ("twelve
percent") are NOT in scope. Everything else is the
unchanged 17.1 machinery: the SAME direction-word list,
the SAME magnitude bands, the SAME range guard, the SAME
negation handling of figure-direction, the SAME nearest-noun
figure attachment. The lexicon is UNCHANGED. The tie-break
is UNCHANGED.

Synthetic-first: the seven pre-registered cases in the
protocol are proven here BEFORE the frozen feed is run —
"up 12 percent" (+1.0, medium); "down 3 percent" (-1.0,
small); "rose 8 per cent" (+1.0, medium); a negated
spelled-out percentage ("did not rise 12 percent" —
negated, per the unified rule); a spelled-out range
("12 to 14 percent" — excluded, no direction word);
a bare spelled-out percentage with no direction word
(None); a "%" title scoring IDENTICALLY to before the
change (regression: the widening adds matches, it does
not move existing ones).

Boundary cases the rule fixes: "percentage" is NOT a
match (the token must be the whole word "percent");
"twelve percent" is NOT a match (only digits count);
the match is case-insensitive ("12 PERCENT",
"8 Per Cent").
"""

from toolkit import figure_sentiment as figure_mod


def test_up_12_percent_scores_plus_one_medium():
    result = figure_mod.score_title("up 12 percent")
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["magnitude"] == "medium"
    assert result["relative_change_pct"] == 12.0
    assert result["evidence"]["percent_token"] == "12 percent"
    assert result["evidence"]["direction_word"] == "up"
    assert result["evidence"]["negated"] is False


def test_down_3_percent_scores_minus_one_small():
    result = figure_mod.score_title("down 3 percent")
    assert result["score"] == -1.0
    assert result["channel"] == "same_title_change"
    assert result["magnitude"] == "small"
    assert result["relative_change_pct"] == 3.0
    assert result["evidence"]["percent_token"] == "3 percent"
    assert result["evidence"]["direction_word"] == "down"


def test_rose_8_per_cent_scores_plus_one_medium():
    result = figure_mod.score_title("rose 8 per cent")
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["magnitude"] == "medium"
    assert result["relative_change_pct"] == 8.0
    assert result["evidence"]["percent_token"] == "8 per cent"
    assert result["evidence"]["direction_word"] == "rose"


def test_negated_spelled_out_percentage_flips():
    # "did not rise 12 percent": the direction word "rise"
    # is negated by the UNCHANGED 16.2 machinery, so the
    # +1.0 flips to -1.0 — the unified rule applies
    # identically to a spelled-out percentage.
    result = figure_mod.score_title("did not rise 12 percent")
    assert result["score"] == -1.0
    assert result["channel"] == "same_title_change"
    assert result["magnitude"] == "medium"
    assert result["relative_change_pct"] == 12.0
    assert result["evidence"]["direction_word"] == "rise"
    assert result["evidence"]["negated"] is True
    assert result["evidence"]["negation_tokens"]


def test_spelled_out_range_is_excluded():
    # "12 to 14 percent": a range construction with no
    # direction word — no channel (a) evidence, so None.
    # (The UNCHANGED range guard covers "between X and/to Y"
    # currency-figure constructions; this bare range has no
    # direction word in range of either percentage, so it
    # scores None under the unchanged machinery either way.)
    result = figure_mod.score_title("12 to 14 percent")
    assert result["score"] is None
    assert result["channel"] is None


def test_bare_spelled_out_percentage_with_no_direction_word_is_none():
    result = figure_mod.score_title("gross margin was 12 percent")
    assert result["score"] is None
    assert result["channel"] is None
    result = figure_mod.score_title("revenue was 47.9 percent")
    assert result["score"] is None
    assert result["channel"] is None


def test_percent_sign_title_scores_identically_to_before():
    # Regression: the widening adds matches, it does not
    # move existing ones. These "%" titles carry the
    # pre-change expectations (16.1/17.1 record).
    backlog = figure_mod.score_title("backlog up 22%")
    assert backlog["score"] == 1.0
    assert backlog["channel"] == "same_title_change"
    assert backlog["magnitude"] == "large"
    assert backlog["relative_change_pct"] == 22.0
    assert backlog["evidence"]["percent_token"] == "22%"
    revenue_down = figure_mod.score_title("revenue down 5%")
    assert revenue_down["score"] == -1.0
    assert revenue_down["magnitude"] == "medium"
    assert revenue_down["relative_change_pct"] == 5.0
    noise = figure_mod.score_title("sales up 0.5%")
    assert noise["score"] is None
    assert noise["channel"] is None
    no_direction = figure_mod.score_title(
        "growth of around 15%")
    assert no_direction["score"] is None
    assert no_direction["channel"] is None


def test_percentage_points_is_not_a_percentage_token():
    # "percent" must be a WHOLE word: "12 percentage
    # points" carries no percentage token, so no channel
    # (a) evidence.
    result = figure_mod.score_title("up 12 percentage points")
    assert result["score"] is None
    assert result["channel"] is None


def test_spelled_out_number_word_is_not_in_scope():
    # ONLY digits count as the number: "twelve percent"
    # is NOT in scope.
    result = figure_mod.score_title("up twelve percent")
    assert result["score"] is None
    assert result["channel"] is None


def test_spelled_out_percentage_match_is_case_insensitive():
    upper = figure_mod.score_title("UP 12 PERCENT")
    assert upper["score"] == 1.0
    assert upper["magnitude"] == "medium"
    assert upper["relative_change_pct"] == 12.0
    mixed = figure_mod.score_title("rose 8 Per Cent")
    assert mixed["score"] == 1.0
    assert mixed["magnitude"] == "medium"
    assert mixed["relative_change_pct"] == 8.0
    assert mixed["evidence"]["percent_token"] == "8 Per Cent"


def test_spelled_out_percentage_with_decimal_and_comma():
    decimal = figure_mod.score_title("revenue up 12.5 percent")
    assert decimal["score"] == 1.0
    assert decimal["magnitude"] == "medium"
    assert decimal["relative_change_pct"] == 12.5
    comma = figure_mod.score_title("sales up 1,200 percent")
    assert comma["score"] == 1.0
    assert comma["magnitude"] == "large"
    assert comma["relative_change_pct"] == 1200.0


def test_spelled_out_percentage_needs_no_attached_figure():
    # Channel (a) is defined on the percentage + direction
    # word alone — as with "%", no currency figure is
    # required.
    result = figure_mod.score_title("backlog up 22 percent")
    assert result["score"] == 1.0
    assert result["channel"] == "same_title_change"
    assert result["figures"] == []
    assert result["magnitude"] == "large"
