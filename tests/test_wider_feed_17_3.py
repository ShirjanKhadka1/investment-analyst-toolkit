"""Tests for the Round 17.3 wider headline feed (protocol §17.3).

Two earlier earnings quarters (Q3 2025, Q2 2025) for the same
five filers, same selection and earnings test as 15.2, appended
to the frozen 20-title fixture to make the 30-title fixture
``examples/exhibit-titles-2026-12-07.json``. These tests read
the COMMITTED fixtures only — no network. The fetch script's
pure helpers (quarter labelling, earnings-test decisions,
UNKNOWN recording) are tested with a mocked network; the
30-title re-score pins the old-vs-new table under all three
components as implemented on main at the protocol base
(lexicon word-boundary 15.3, lexicon + negation 16.2, figure
16.1). The unified rule of 17.1 is a SEPARATE branch being
built in parallel: the unified-rule re-score of the 30 titles
happens at merge time when 17.1 has landed, and is recorded
as pending in the eval's round_17_3 section — not faked here.

17.3 correction (recorded, not hidden): the 15.2 script as
committed cannot select ANY SAP filing — its _fetch_quarter
pre-check calls the SAP filing_text earnings test with no
filing text, which always fails, so every SAP candidate is
skipped before discovery (proved live 2026-12-07: the 15.2
script returns UNKNOWN for SAP Q3 2026 although the frozen
20-title fixture carries an extracted SAP Q3 2026 title).
The 17.3 script reuses the helpers unchanged but applies the
recording-only pre-check only to the primary_document kind
(ASML); the SAP filing-text test runs in _discover_exhibit,
where its input exists. The 15.2 script itself is left
untouched (frozen round). The mocked SAP test below pins
that correction: a Quarterly-Statement 6-K is selected.
"""

import json
from pathlib import Path

from scripts import fetch_exhibit_titles_17_3 as mod_17_3
from toolkit import figure_sentiment as figure_mod
from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
TITLES_17_3_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-07.json"
TITLES_15_2_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-06.json"
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

TARGET_QUARTERS = ("Q3 2025", "Q2 2025")
ALL_QUARTERS = ("Q3 2026", "Q2 2026", "Q1 2026", "Q4 2025",
                "Q3 2025", "Q2 2025")
FILERS = ("AAPL", "ASML", "SAP", "TM", "MSFT")

# The selected earnings filing per filer per new quarter:
# (filed, accession_number, span_start, span_end). Pinned from
# the committed submissions recordings — the selection rules,
# not the titles, decide these.
EXPECTED_SELECTION = {
    ('AAPL', 'Q3 2025'): ('2025-10-30', '0000320193-25-000077', 68, 245),
    ('AAPL', 'Q2 2025'): ('2025-07-31', '0000320193-25-000071', 68, 239),
    ('ASML', 'Q3 2025'): ('2025-10-15', '0001628280-25-045043', 71, 286),
    ('ASML', 'Q2 2025'): ('2025-07-16', '0001628280-25-034992', 71, 283),
    ('SAP', 'Q3 2025'): ('2025-10-27', '0001104659-25-102307', 59, 619),
    ('SAP', 'Q2 2025'): ('2025-07-25', '0001104659-25-070485', 59, 588),
    ('TM', 'Q3 2025'): ('2025-11-05', '0001193125-25-265584', 8, 607),
    ('TM', 'Q2 2025'): ('2025-08-07', '0001193125-25-174896', 8, 606),
    ('MSFT', 'Q3 2025'): ('2025-10-29', '0001193125-25-256310', 55, 130),
    ('MSFT', 'Q2 2025'): ('2025-07-30', '0000950170-25-100226', 55, 130),
}

EXPECTED_PREFIXES = {
    ('AAPL', 'Q3 2025'): "Apple reports fourth quarter results",
    ('AAPL', 'Q2 2025'): "Apple reports third quarter results",
    ('ASML', 'Q3 2025'): "ASML reports €7.5 billion total net sales",
    ('ASML', 'Q2 2025'): "ASML reports €7.7 billion total net sales",
    ('SAP', 'Q3 2025'): "Quarterly Statement Q3 2025 Current cloud backlog of €18.8 billion, up 23%",
    ('SAP', 'Q2 2025'): "Quarterly Statement Q2 2025 Current cloud backlog of €18.1 billion, up 22%",
    ('TM', 'Q3 2025'): "2 d49168dex991.htm FY2026 SEMI-ANNUAL FINANCIAL SUMMARY",
    ('TM', 'Q2 2025'): "2 d95266dex991.htm FY2026 FIRST QUARTER FINANCIAL SUMMARY",
    ('MSFT', 'Q3 2025'): "Microsoft Cloud and AI Strength Drives First Quarter Results",
    ('MSFT', 'Q2 2025'): "Microsoft Cloud and AI Strength Fuels Fourth Quarter Results",
}

# Per-filer combined non-None counts (lexicon word-boundary OR
# figure 16.1) — old 20-title fixture vs new 30-title fixture.
# AAPL/TM/MSFT stay unread on both; ASML gains 2 (Q3 2025 reads
# on both components, Q2 2025 on the lexicon); SAP gains 2 (both
# new quarters read on both components).
EXPECTED_COMBINED = {
    "AAPL": (0, 4, 0, 6),
    "ASML": (2, 4, 4, 6),
    "SAP": (4, 4, 6, 6),
    "TM": (0, 4, 0, 6),
    "MSFT": (0, 4, 0, 6),
}


def _records(path=TITLES_17_3_FIXTURE):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {(row["ticker"], row["quarter"]): row
            for row in data["filers"]}


def _sap_filer():
    return next(f for f in mod_17_3.FILERS if f["ticker"] == "SAP")


def test_quarter_label_boundaries_2025():
    assert mod_17_3.quarter_label("2025-10-30") == "Q3 2025"
    assert mod_17_3.quarter_label("2025-10-15") == "Q3 2025"
    assert mod_17_3.quarter_label("2025-09-30") == "Q3 2025"
    assert mod_17_3.quarter_label("2025-07-31") == "Q2 2025"
    assert mod_17_3.quarter_label("2025-07-01") == "Q2 2025"
    assert mod_17_3.quarter_label("2025-06-30") == "Q2 2025"
    assert mod_17_3.quarter_label("2025-01-29") == "Q4 2024"


def test_earnings_test_sap_needs_filing_text():
    # The SAP test is a filing_text test: with no text it
    # fails — which is why the recording-only pre-check in
    # _fetch_quarter must NOT apply it (the 15.2 call-site
    # bug: every SAP candidate skipped). The test itself is
    # unchanged; only its call site is corrected in 17.3.
    filer = {"ticker": "SAP",
             "earnings": ("filing_text", "Quarterly Statement")}
    assert not mod_17_3._passes_earnings_test(
        filer, "tm2529346d1_6k.htm", None)
    assert mod_17_3._passes_earnings_test(
        filer, "tm2529346d1_6k.htm",
        "FORM 6-K ... Quarterly Statement Q3 2025")
    assert not mod_17_3._passes_earnings_test(
        filer, "tm2529346d1_6k.htm",
        "FORM 6-K ... Annual General Meeting Voting results")


def test_earnings_test_asml_primary_document():
    filer = {"ticker": "ASML",
             "earnings": ("primary_document",
                          "form6-kquarterlyfilings.htm")}
    assert mod_17_3._passes_earnings_test(
        filer, "form6-kquarterlyfilings.htm")
    assert not mod_17_3._passes_earnings_test(filer, "form6-kagm.htm")


def test_fetch_quarter_sap_selects_quarterly_statement(monkeypatch):
    # Mocked network: the SAP Q3 2025 6-K furnishes a Quarterly
    # Statement and links exhibit 99.1; the exhibit carries a
    # title. The 17.3 script must select it (the 15.2 script
    # as committed returns UNKNOWN here — see the module
    # docstring). No network is touched.
    filing_html = (
        '<html><body>FORM 6-K Quarterly Statement Q3 2025 '
        '<a HREF="tm2529346d1_ex99-1.htm">Exhibit 99.1</a>'
        '</body></html>')
    exhibit_html = (
        '<html><body>99.1 SAP Quarterly Statement Q3 2025 '
        '- Walldorf, Germany</body></html>')

    def fake_get_text(url, user_agent=None):
        if "tm2529346d1_ex99-1.htm" in url:
            return exhibit_html
        return filing_html

    monkeypatch.setattr(mod_17_3.edgar, "_get_text", fake_get_text)
    record = mod_17_3._fetch_quarter(_sap_filer(), "Q3 2025",
                                     "test-agent")
    assert record["status"] == "extracted"
    assert record["title"] == "SAP Quarterly Statement Q3 2025"
    assert record["filing"]["filed"] == "2025-10-27"
    assert record["filing"]["accession_number"] == \
        "0001104659-25-102307"
    assert record["span_end"] > record["span_start"]


def test_fetch_quarter_sap_non_earnings_is_unknown(monkeypatch):
    # Mocked network: the only Q3 2025 candidate furnishes no
    # Quarterly Statement, so it is skipped and the quarter is
    # recorded UNKNOWN — never substituted with an older filing.
    filing_html = (
        '<html><body>FORM 6-K Annual General Meeting Voting '
        'results <a HREF="tm2529346d1_ex99-1.htm">Exhibit 99.1'
        '</a></body></html>')
    monkeypatch.setattr(mod_17_3.edgar, "_get_text",
                        lambda url, user_agent=None: filing_html)
    record = mod_17_3._fetch_quarter(_sap_filer(), "Q3 2025",
                                     "test-agent")
    assert record["status"] == "UNKNOWN"
    assert record["title"] is None
    assert "no 6-K with a press-release exhibit found" in \
        record["reason"]
    assert record["filing"] is None


def test_fetch_quarter_network_failure_is_unknown(monkeypatch):
    # Mocked network: the exhibit-discovery fetch fails. The
    # quarter is UNKNOWN with the exact reason — never a silent
    # skip to an older filing.
    def failing_get_text(url, user_agent=None):
        raise RuntimeError("EDGAR request failed: 403 Forbidden")

    monkeypatch.setattr(mod_17_3.edgar, "_get_text",
                        failing_get_text)
    record = mod_17_3._fetch_quarter(_sap_filer(), "Q3 2025",
                                     "test-agent")
    assert record["status"] == "UNKNOWN"
    assert record["title"] is None
    assert "exhibit discovery fetch failed" in record["reason"]
    assert "EDGAR request failed: 403 Forbidden" in record["reason"]


def test_fetch_quarter_no_filing_in_quarter_is_unknown():
    # A quarter with no filing at all in the committed
    # recording is UNKNOWN with the exact reason (pure — no
    # network is touched: no candidate means no fetch).
    filer = {"ticker": "AAPL", "cik": 320193, "as_of": "2026-11-27",
             "fixture": ROOT / "examples" / "real-aapl-2026-11-27.json",
             "form": "8-K", "items": ("2.02",), "finder": "aapl",
             "earnings": None}
    record = mod_17_3._fetch_quarter(filer, "Q1 1990", "test-agent")
    assert record["status"] == "UNKNOWN"
    assert record["title"] is None
    assert "no 8-K filing in Q1 1990" in record["reason"]


def test_fixture_has_thirty_titles_six_quarters_per_filer():
    records = _records()
    assert len(records) == 30
    for ticker in FILERS:
        quarters = sorted(q for (t, q) in records if t == ticker)
        assert quarters == sorted(ALL_QUARTERS), ticker


def test_win_condition_all_ten_new_cells_extracted():
    # Protocol §17.3: at least 8 of the 10 new (filer, quarter)
    # cells extract. All 10 did.
    records = _records()
    n = sum(1 for quarter in TARGET_QUARTERS
            for ticker in FILERS
            if records[(ticker, quarter)]["status"] == "extracted")
    assert n == 10
    assert n >= 8


def test_frozen_twenty_copied_verbatim():
    # The 20-title fixture stays FROZEN: every old record in
    # the 30-title fixture is identical to the 15.2 fixture.
    new_records = _records()
    old_data = json.loads(
        TITLES_15_2_FIXTURE.read_text(encoding="utf-8"))
    assert len(old_data["filers"]) == 20
    for old in old_data["filers"]:
        key = (old["ticker"], old["quarter"])
        assert new_records[key] == old, key


def test_selection_pinned_per_filer_per_new_quarter():
    records = _records()
    for key, (filed, accession, start, end) in \
            EXPECTED_SELECTION.items():
        record = records[key]
        filing = record["filing"]
        assert filing["filed"] == filed, key
        assert filing["accession_number"] == accession, key
        assert record["span_start"] == start, key
        assert record["span_end"] == end, key


def test_titles_pinned_new_quarters():
    records = _records()
    for key, prefix in EXPECTED_PREFIXES.items():
        assert records[key]["title"].startswith(prefix), key


def test_span_length_equals_title_length():
    # The recorded span is narrowed to the stripped title, so
    # its length is the title length (span containment was
    # verified at fetch time, before the exhibit text was
    # discarded — the fixture carries titles and spans, not
    # the exhibit texts).
    records = _records()
    for key, record in records.items():
        if record["status"] != "extracted":
            continue
        assert record["span_end"] - record["span_start"] == \
            len(record["title"]), key


def test_no_email_addresses_in_new_fixture():
    # The secrets gate forbids email addresses in the tree;
    # the EDGAR contact email goes into the SEC User-Agent
    # only and must never be written into any file.
    assert "@" not in TITLES_17_3_FIXTURE.read_text(encoding="utf-8")


def _combined_counts(records_list):
    """Combined non-None counts (lexicon word-boundary OR
    figure 16.1) per filer over a list of fixture records."""
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    figure_results = figure_mod.score_titles(records_list)
    out = {}
    for record, figure_result in zip(records_list, figure_results):
        row = [{"text": record["title"],
                "date": record["filing"]["filed"],
                "source": "EDGAR exhibit press release"}]
        lexicon_score = headlines_mod.lexicon_sentiment(
            row, lexicon, word_boundary=True)["score"]
        combined = (lexicon_score is not None
                    or figure_result["score"] is not None)
        ticker = record["ticker"]
        out.setdefault(ticker, [0, 0])
        out[ticker][1] += 1
        if combined:
            out[ticker][0] += 1
    return out


def test_rescore_old_vs_new_per_filer():
    old_data = json.loads(
        TITLES_15_2_FIXTURE.read_text(encoding="utf-8"))["filers"]
    new_data = json.loads(
        TITLES_17_3_FIXTURE.read_text(encoding="utf-8"))["filers"]
    old_counts = _combined_counts(old_data)
    new_counts = _combined_counts(new_data)
    for ticker, (old_n, old_total, new_n, new_total) in \
            EXPECTED_COMBINED.items():
        assert old_counts[ticker] == [old_n, old_total], ticker
        assert new_counts[ticker] == [new_n, new_total], ticker
    assert sum(v[0] for v in old_counts.values()) == 6
    assert sum(v[0] for v in new_counts.values()) == 10


def test_rescore_all_three_components_scored():
    # Every title in the 30-title fixture is scored under all
    # three components as implemented on main: lexicon
    # word-boundary (15.3), lexicon + negation (16.2), figure
    # (16.1). The unified rule (17.1) is a separate branch;
    # its re-score is pending at merge time, not scored here.
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    new_data = json.loads(
        TITLES_17_3_FIXTURE.read_text(encoding="utf-8"))["filers"]
    figure_results = figure_mod.score_titles(new_data)
    assert len(figure_results) == 30
    n_lexicon = n_negation = n_figure = n_combined = 0
    for record, figure_result in zip(new_data, figure_results):
        row = [{"text": record["title"],
                "date": record["filing"]["filed"],
                "source": "EDGAR exhibit press release"}]
        lexicon_score = headlines_mod.lexicon_sentiment(
            row, lexicon, word_boundary=True)["score"]
        negation_score = headlines_mod.lexicon_sentiment(
            row, lexicon, word_boundary=True, negation=True)["score"]
        assert figure_result["score"] in (None, -1.0, 1.0)
        if lexicon_score is not None:
            n_lexicon += 1
        if negation_score is not None:
            n_negation += 1
        if figure_result["score"] is not None:
            n_figure += 1
        if lexicon_score is not None or \
                figure_result["score"] is not None:
            n_combined += 1
    # Lexicon reads 8/30 (SAP 6, ASML Q3/Q2 2025 2 — "growth of
    # around 15%"); negation changes nothing (no title contains
    # a negation token); figure reads 9/30 (ASML 3, SAP 6 — all
    # six SAP titles read via the same-title percentage
    # channel); combined 10/30, up from 6/20.
    assert n_lexicon == 8
    assert n_negation == 8
    assert n_figure == 9
    assert n_combined == 10


def test_asml_q3_2025_lexicon_figure_disagree():
    # The one title where the components disagree, published
    # plainly: the lexicon reads +1.0 ("growth of around 15%")
    # while the figure rule reads -1.0 (sequential: €7.5bn
    # total net sales vs €7.7bn in Q2 2025). Combined counts
    # it as read; neither component is tuned to agree.
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    records = _records()
    record = records[("ASML", "Q3 2025")]
    row = [{"text": record["title"],
            "date": record["filing"]["filed"],
            "source": "EDGAR exhibit press release"}]
    assert headlines_mod.lexicon_sentiment(
        row, lexicon, word_boundary=True)["score"] == 1.0
    figure_results = figure_mod.score_titles(
        json.loads(TITLES_17_3_FIXTURE.read_text(
            encoding="utf-8"))["filers"])
    result = next(r for r in figure_results
                  if r["ticker"] == "ASML"
                  and r["quarter"] == "Q3 2025")
    assert result["score"] == -1.0
    assert result["channel"] == "sequential"
    assert result["previous_quarter"] == "Q2 2025"
