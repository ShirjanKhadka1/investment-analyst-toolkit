"""Figure-reading sentiment (Round 16, PR 16.1, protocol §16.1).

The word-boundary lexicon (15.3) cannot read a bare reported
figure. The rule (fixed in the protocol, mechanical): a figure
is a currency token + a number + an optional magnitude word,
attached to the NEAREST metric noun from the fixed vocabulary
{sales, revenue, income, profit, backlog, earnings, EPS,
margin} within 4 tokens on either side; direction is (a) a
same-title percentage with a direction word within 3 tokens,
or (b) a sequential comparison with the previous quarter's
title for the same filer, same metric, same period type, with
units normalised; a bare figure is never scored on magnitude
alone. The rule is proven here on SYNTHETIC headlines first,
with invented figures, metrics and quarters (never the real
cases); the frozen 20-title fixture is the application, never
the test. No network anywhere: every test reads the committed
fixtures.
"""

import json
from pathlib import Path

from toolkit import figure_sentiment as fig
from toolkit import headlines

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-06.json"


def _score(title, previous_title=None):
    return fig.score_title(title, previous_title=previous_title)


def _titles(records):
    return fig.score_titles(records)


# --- Synthetic-first: the rule on invented headlines -------------------------


def test_same_title_change_up_and_down():
    # Protocol §16.1 (a): a percentage with a direction word
    # within 3 tokens is the score, up or down.
    up = _score("Acme reports $4.5 billion revenue, up 12% in Q2 2026")
    assert up["score"] == 1.0
    assert up["channel"] == "same_title_change"
    assert up["evidence"]["percent_token"] == "12%"
    assert up["evidence"]["direction_word"] == "up"
    down = _score("Acme reports $4.5 billion revenue, down 8% in Q2 2026")
    assert down["score"] == -1.0
    assert down["channel"] == "same_title_change"
    assert down["evidence"]["direction_word"] == "down"


def test_same_title_change_direction_word_variants():
    # The fixed direction list, both signs: "grew" is positive,
    # "declined" negative, "higher" positive.
    assert (
        _score("Acme reports $4.5 billion revenue grew 6% in Q2 2026")["score"] == 1.0
    )
    assert (
        _score("Acme reports $4.5 billion profit declined 4% in Q2 2026")["score"]
        == -1.0
    )
    assert (
        _score("Acme reports $4.5 billion margin higher 2% in Q2 2026")["score"] == 1.0
    )


def test_percentage_without_direction_word_is_not_evidence():
    # A bare figure is NEVER scored on magnitude alone: a
    # percentage with no direction word in range is not
    # evidence, and there is no previous quarter here.
    result = _score("Acme reports $4.5 billion revenue, 12% of sales in Q2 2026")
    assert result["score"] is None
    assert result["channel"] is None
    assert result["figures"][0]["metric"] == "revenue"


def test_direction_word_beyond_three_tokens_is_not_evidence():
    # "up" sits 4 tokens from "12%" — outside the 3-token
    # window — so the percentage is not evidence.
    result = _score(
        "Acme reports $4.5 billion revenue up sharply by about 12% in Q2 2026"
    )
    assert result["score"] is None
    assert result["channel"] is None


def test_increases_is_not_in_the_fixed_direction_list():
    # The fixed list has "increase", not "increases": a nearby
    # "increases" next to a percentage is not direction
    # evidence.
    result = _score(
        "Acme reports $4.0 billion revenue in Q2 2026 outlook increases, margin 55%"
    )
    assert result["score"] is None
    assert result["channel"] is None


def test_sequential_rise_and_fall():
    # Protocol §16.1 (b): same filer, same metric, same period
    # type, previous quarter's title — the sign of
    # (current − previous).
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.4 billion total net sales in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[0]["score"] is None  # earliest quarter: no previous
    assert scored[1]["score"] == 1.0
    assert scored[1]["channel"] == "sequential"
    assert scored[1]["evidence"]["current_millions"] == 3400.0
    assert scored[1]["evidence"]["previous_millions"] == 2900.0
    records[1]["title"] = "Globex reports $2.1 billion total net sales in Q2 2026"
    assert _titles(records)[1]["score"] == -1.0


def test_full_year_never_compared_with_quarterly():
    # Q1 2026 (quarterly) vs Q4 2025 (full-year, bare "in
    # 2025"): different period types, never compared — even
    # though the full-year figure is larger.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q4 2025",
            "title": "Globex reports $30.0 billion total net sales in 2025",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $7.1 billion total net sales in Q1 2026",
        },
    ]
    scored = _titles(records)
    assert scored[0]["period_type"] == "full-year"
    assert scored[1]["period_type"] == "quarterly"
    assert scored[1]["previous_quarter"] is None
    assert scored[0]["score"] is None
    assert scored[1]["score"] is None


def test_equal_values_are_no_direction():
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $3.0 billion revenue in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.0 billion revenue in Q2 2026",
        },
    ]
    assert _titles(records)[1]["score"] is None


def test_units_normalised_before_comparison():
    # Billion = 1000 x million: $1.2 billion beats $900
    # million; $800 million loses to $2.5 billion.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $900 million revenue in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $1.2 billion revenue in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["evidence"]["current_millions"] == 1200.0
    assert scored[1]["evidence"]["previous_millions"] == 900.0
    records[0]["title"] = "Globex reports $2.5 billion revenue in Q1 2026"
    records[1]["title"] = "Globex reports $800 million revenue in Q2 2026"
    assert _titles(records)[1]["score"] == -1.0


def test_comma_numbers_and_currency_codes():
    # Commas parse ("$1,250 million" = 1250 million) and a
    # currency CODE (EUR) starts a figure like a symbol; ¥ too.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $1.1 billion revenue in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $1,250 million revenue in Q2 2026",
        },
    ]
    assert _titles(records)[1]["score"] == 1.0
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports EUR 6.5 billion revenue in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports EUR 7.5 billion revenue in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["figures"][0]["currency"] == "EUR"
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports ¥400 billion revenue in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports ¥500 billion revenue in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["figures"][0]["currency"] == "JPY"


def test_guidance_range_is_not_the_reported_figure():
    # Protocol §16.1 synthetic case, verbatim shape: the
    # guidance range ("between $12 billion and $13 billion")
    # sits outside the 4-token window of its metric noun, so
    # the comparison uses the FIRST attached figure — the
    # reported $3.2 billion sales, up from $2.9 billion.
    # Under the §17.1 unified rule the two guidance figures
    # are RANGE figures (recorded separately, attached to NO
    # metric), not unattributed figures — the §16.1
    # expectation below is superseded by the range guard.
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
    assert current["figures"][0] == {
        "metric": "sales",
        "value": 3.2,
        "currency": "USD",
        "unit": "billion",
        "span_start": 15,
        "span_end": 27,
        "span_text": "$3.2 billion",
    }
    assert [f["value"] for f in current["range_figures"]] == [12.0, 13.0]
    assert current["unattributed_figures"] == []
    assert current["score"] == 1.0
    assert current["channel"] == "sequential"


def test_figure_with_no_nearby_metric_noun_is_ignored():
    # No metric noun anywhere near the figure: unattributed,
    # ignored, no score.
    result = _score("Globex paid $9.9 billion in cash in Q2 2026")
    assert result["figures"] == []
    assert len(result["unattributed_figures"]) == 1
    assert result["unattributed_figures"][0]["value"] == 9.9
    assert result["score"] is None


def test_metric_noun_window_boundary_four_tokens():
    # Exactly 4 tokens away attaches ("sales" is 4 tokens past
    # "billion"); 5 tokens away does not.
    attached = _score("Globex reports $3.0 billion in total net sales in Q2 2026")
    assert len(attached["figures"]) == 1
    assert attached["figures"][0]["metric"] == "sales"
    assert attached["unattributed_figures"] == []
    outside = _score("Globex reports $3.0 billion for the total net sales in Q2 2026")
    assert outside["figures"] == []
    assert len(outside["unattributed_figures"]) == 1


def test_tie_between_two_nouns_goes_to_the_following_noun():
    # The second figure sits exactly 2 tokens from "sales" on
    # its left and 2 from "income" on its right; the tie-break
    # (documented in the module) takes the following noun.
    result = _score(
        "Globex reports $2.0 billion total net sales and $3.0 "
        "billion net income in Q2 2026"
    )
    assert [f["metric"] for f in result["figures"]] == ["sales", "income"]


def test_comparison_uses_the_first_attached_figure():
    # Sales rise but income falls: the score follows the FIRST
    # attached figure (sales), never the cherry-picked one.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $4.0 billion total net sales and "
            "$2.0 billion net income in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $5.0 billion total net sales and "
            "$1.0 billion net income in Q2 2026",
        },
    ]
    assert _titles(records)[1]["score"] == 1.0


def test_earliest_quarter_scores_only_via_same_title_change():
    # Q4 2025 has no previous quarter in the fixture: a bare
    # figure stays None, but a stated change scores via (a).
    bare = _score("Globex reports $3.0 billion revenue in Q4 2025")
    assert bare["score"] is None
    changed = _score("Globex reports $3.0 billion revenue, up 10% in Q4 2025")
    assert changed["score"] == 1.0
    assert changed["channel"] == "same_title_change"


def test_span_containment_on_synthetic_titles():
    # Every figure's span text is exactly title[span_start:
    # span_end], attached and unattributed alike.
    title = (
        "Globex reports $3.2 billion total net sales in Q2 2026 "
        "outlook for the full year is between $12 billion and "
        "$13 billion"
    )
    result = _score(title)
    for figure in result["figures"] + result["unattributed_figures"]:
        assert figure["span_text"] == title[figure["span_start"] : figure["span_end"]]
        assert figure["span_text"][0] in ("$", "€", "¥", "E", "U", "J")


def test_same_title_change_beats_sequential():
    # Priority order: a same-title change decides even when the
    # sequential comparison would say the opposite.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $5.0 billion revenue in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $4.0 billion revenue, up 9% in Q2 2026",
        },
    ]
    scored = _titles(records)
    assert scored[1]["score"] == 1.0
    assert scored[1]["channel"] == "same_title_change"


# --- Application: the frozen 20-title fixture --------------------------------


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


def test_fixture_per_title_old_vs_new():
    # The 20-title old-vs-new table, computed by the scorers —
    # never typed. Lexicon is the 15.3 word-boundary re-score
    # (AAPL 0/4, SAP 4/4, ASML/TM/MSFT 0/4); figure is the
    # §16.1 rule. Expected figure scores, stated as the
    # assertion: ASML Q3/Q2 +1.0 sequential on sales, SAP
    # +1.0 on every quarter via the stated "up N%" change,
    # everything else None.
    expected_figure = {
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
    expected_channel = {
        ("ASML", "Q3 2026"): "sequential",
        ("ASML", "Q2 2026"): "sequential",
        ("SAP", "Q3 2026"): "same_title_change",
        ("SAP", "Q2 2026"): "same_title_change",
        ("SAP", "Q1 2026"): "same_title_change",
        ("SAP", "Q4 2025"): "same_title_change",
    }
    rows = _fixture_results()
    assert len(rows) == 20
    for record, figure_result, lexicon_score in rows:
        key = (record["ticker"], record["quarter"])
        assert figure_result["score"] == expected_figure[key], key
        assert figure_result["channel"] == expected_channel.get(key), key
        # Span containment on every figure in every title.
        for figure in figure_result["figures"] + figure_result["unattributed_figures"]:
            assert (
                figure["span_text"]
                == record["title"][figure["span_start"] : figure["span_end"]]
            ), key
        # The 15.3 lexicon record is unchanged: SAP 4/4, rest 0/4.
        if record["ticker"] == "SAP":
            assert lexicon_score == 1.0, key
        else:
            assert lexicon_score is None, key


def test_fixture_win_condition_two_of_sixteen_lexicon_none():
    # Win condition (§16.1): the figure rule scores non-None
    # on at least 2 of the 16 titles that are None under the
    # 15.3 word-boundary re-score (AAPL 4, ASML 4, TM 4,
    # MSFT 4). It reads exactly 2: ASML Q2 and Q3 2026.
    rows = _fixture_results()
    read = [
        (record["ticker"], record["quarter"])
        for record, figure_result, lexicon_score in rows
        if lexicon_score is None and figure_result["score"] is not None
    ]
    assert read == [("ASML", "Q3 2026"), ("ASML", "Q2 2026")]
    assert len(read) >= 2


def test_fixture_combined_non_none_rates():
    # Combined (EITHER component non-None): 6 of 20 titles
    # read — SAP 4/4 (lexicon and figure agree), ASML 2/4
    # (figure only, Q2/Q3), AAPL/TM/MSFT 0/4.
    rows = _fixture_results()
    per_filer = {}
    combined = 0
    for record, figure_result, lexicon_score in rows:
        read = lexicon_score is not None or figure_result["score"] is not None
        combined += 1 if read else 0
        per_filer[record["ticker"]] = per_filer.get(record["ticker"], 0) + (
            1 if read else 0
        )
    assert combined == 6
    assert per_filer == {"AAPL": 0, "ASML": 2, "SAP": 4, "TM": 0, "MSFT": 0}


def test_fixture_asml_q3_reported_figure_and_guidance_range():
    # The real ASML Q3 2026 title: the FIRST attached figure
    # is the reported €11.7 billion sales. Under the §17.1
    # unified rule the €44 billion and €45 billion guidance
    # figures are RANGE figures (recorded separately in
    # ``range_figures``, attached to NO metric) — the §16.1
    # behaviour (the €45 billion figure attaching to "margin"
    # under the mechanical nearest-noun rule, the €44 billion
    # figure unattributed) is superseded by the range guard.
    # Neither is used: the comparison uses the FIRST attached
    # figure only.
    rows = _fixture_results()
    _, figure_result, _ = next(
        r for r in rows if r[0]["ticker"] == "ASML" and r[0]["quarter"] == "Q3 2026"
    )
    assert figure_result["figures"][0] == {
        "metric": "sales",
        "value": 11.7,
        "currency": "EUR",
        "unit": "billion",
        "span_start": 13,
        "span_end": 26,
        "span_text": "€11.7 billion",
    }
    assert [f["metric"] for f in figure_result["figures"]] == [
        "sales",
        "income",
    ]
    assert [f["value"] for f in figure_result["range_figures"]] == [44.0, 45.0]
    assert figure_result["unattributed_figures"] == []
    assert figure_result["evidence"]["current_millions"] == 11700.0
    assert figure_result["evidence"]["previous_millions"] == 9300.0


def test_fixture_asml_q1_has_no_sequential_comparison():
    # ASML Q1 2026 is quarterly; its previous quarter (Q4
    # 2025) is full-year ("in 2025", no quarter token) — the
    # types differ, so no comparison is attempted, and with no
    # same-title change the score stays None.
    rows = _fixture_results()
    _, figure_result, _ = next(
        r for r in rows if r[0]["ticker"] == "ASML" and r[0]["quarter"] == "Q1 2026"
    )
    assert figure_result["period_type"] == "quarterly"
    assert figure_result["previous_quarter"] is None
    assert figure_result["score"] is None


def test_fixture_sap_q4_2025_scores_on_stated_change_without_figure():
    # SAP Q4 2025 carries no currency figure at all, but states
    # its change as percentages ("backlog up 22% ..."): channel
    # (a) is defined on the percentage + direction word alone
    # (protocol text), so it scores +1.0 with no attached
    # figures. The lexicon already reads this title (1.0), so
    # the combined read is unchanged — only the figure column
    # is new.
    rows = _fixture_results()
    _, figure_result, lexicon_score = next(
        r for r in rows if r[0]["ticker"] == "SAP" and r[0]["quarter"] == "Q4 2025"
    )
    assert figure_result["figures"] == []
    assert figure_result["score"] == 1.0
    assert figure_result["channel"] == "same_title_change"
    assert figure_result["evidence"]["direction_word"] == "up"
    assert lexicon_score == 1.0
