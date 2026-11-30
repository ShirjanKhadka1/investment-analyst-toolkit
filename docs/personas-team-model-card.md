# Personas team model card — Round 11, PR 11.1

Run the five global personas as a team on a real company, score
each persona section, and measure cross-persona agreement. The
personas are the deterministic rules functions in
`toolkit/rules_mode.py` (`GLOBAL_TEAM`) — no LLM is involved, so
no LLM output is ever presented as a validated prediction.

Round 11.1 closes the two gaps the Round 10 card named
verbatim: the team now carries a headline feed (so sentiment is
no longer always NO HEADLINES) and an earnings stance (via the
prior-year fallback, since no consensus-estimates source
qualifies — see `docs/earnings-estimates-sources.md`).

## Inputs (fixed before the run)

- **Filer:** Apple Inc. (AAPL), CIK 320193, SIC 3571 Electronic
  Computers. **as_of 2026-11-27** (last close $358.54).
- **AAPL fixture:** `examples/real-aapl-2026-11-27.json` (the 10.2
  recording: EDGAR companyfacts subset, submissions, Yahoo
  closes, SIC peers, peer multiples).
- **Market-context fixture:**
  `examples/personas-team-inputs-2026-11-27.json` (the 10.3
  recording, fetched once by `scripts/fetch_personas_team_inputs.py`
  via the programme's Yahoo connector): SPY 251 bars
  (2025-11-28 → 2026-11-27), EURUSD=X 260 bars
  (2025-11-27 → 2026-11-27), BTC-USD 365 bars
  (2025-11-28 → 2026-11-27). All three series end on as_of.
- **Headline fixture (11.1):**
  `examples/headlines-aapl-2026-11-27.json` (recorded by
  `scripts/fetch_headlines.py` from the committed 10.2 EDGAR
  submissions recording): the filer's 8-K filings dated within
  30 days before as_of — 2 headlines, 2026-11-02 (Items 2.02,
  9.01) and 2026-11-09 (Items 8.01, 9.01).
- **Lexicon fixture (11.1):**
  `examples/headline-sentiment-lexicon.json` — the word lists
  copied verbatim from `toolkit/rules_mode.py` (the programme's
  pre-existing lexicon) and committed as a fixture before any
  11.1 sentiment was computed from it.
- **Run id:** `personas-team-aapl-2026-11-27` (fixed; no
  wall-clock anywhere, so the same fixtures re-run
  byte-identically — asserted by a test).

## How the inputs are built

`toolkit/personas_team.build_personas_team_inputs` derives the
team inputs from the fixtures; nothing is typed, fetched, or
guessed. A metric that cannot be derived is omitted, so the
persona's check reports it UNKNOWN.

- **Closes:** the 251 AAPL Yahoo closes from the 10.2 fixture.
- **Fundamentals metrics** (from the EDGAR facts, point-in-time
  as_of): revenue growth +15.06% (FY2026 $478,834,000,000 vs
  FY2025 $416,161,000,000, read at the FY2026 year-end before
  the FY2026 10-K was filed), net margin 27.60%, free-cash-flow
  margin 28.41% (FCF $136,056,000,000 / revenue), debt/equity
  2.61 (total liabilities $292,455,000,000 / equity
  $112,093,000,000 — the same liabilities/equity convention
  the 10.2 dossier's rules baseline uses). Interest coverage
  and return on invested capital are NOT derivable: interest
  expense and income-tax expense are not in the 10.2 recording
  (it subsets to the dossier's concept map), so those two stay
  UNKNOWN.
- **ETF metrics:** SPY 1y return +6.57% (return over the
  fetched window, base 2025-11-28 — the 1y-ago date,
  2025-11-27, was Thanksgiving, a US market holiday, so the
  first bar in the window is the base). ETF-specific metrics
  (expense ratio, tracking error, AUM, premium/discount) are
  not in the data and stay UNKNOWN.
- **FX inputs:** EUR/USD, 1y change −5.43% (base 2025-11-27).
  Policy rates and inflation are not in the data and stay
  UNKNOWN.
- **Crypto metrics:** BTC price $59,866.37, all-time high
  $96,929.33 (max close in the window), 200-day mean
  $71,810.93, 30-day realised volatility 2.41% (population std
  of the last 30 daily returns, same convention as
  `technical_read`). Market cap, 24h volume and supply are not
  in the Yahoo chart data and stay UNKNOWN.
- **Earnings event:** Q4 FY2026, dated 2026-11-03 (the 10-K
  filed date — the sourced date the Q4 results entered the
  filed record). Reported revenue $114,477,000,000 and reported
  EPS $2.11 are DERIVED: the FY2026 annual filing minus the
  9-month year-to-date figure from the Q3 10-Q (revenue YTD
  $364,357,000,000; net income YTD $101,464,000,000 — the YTD
  figure is the value with the earliest `start` date among
  values sharing the quarter end). EPS uses the dossier's
  convention (net income / shares outstanding). Expected EPS
  and revenue are absent: no consensus-estimate source exists
  in any public data this programme uses, so the surprises are
  UNKNOWN — never an invented expectation.
- **Earnings prior-year fallback (11.1):** the same derivation
  run for Q4 FY2025 (FY2025 annual minus Q3 FY2025 YTD):
  prior-year revenue $102,466,000,000 (FY2025
  $416,161,000,000 minus Q3 YTD $313,695,000,000) and
  prior-year EPS $1.86 (Q4 net income $27,466,000,000 /
  14,773,260,000 shares). Reported vs prior-year: EPS
  +13.44%, revenue +11.72% — a beat on both. The stance is
  labelled PRIOR-YEAR in every output and is never called a
  consensus surprise. Guidance stays UNKNOWN: no guidance
  figure is derivable from the companyfacts/submissions record
  this programme parses (the earnings press release is an 8-K
  exhibit, not parsed here).
- **Headlines (11.1):** the filer's own EDGAR filings — 8-K
  for US filers, 6-K for foreign filers — from the submissions
  index (`toolkit/headlines.py`, `FRESHNESS_DAYS = 30`). The
  headline text is the filed form and its standard SEC item
  titles, never a summary written by the builder. The two
  in-window headlines are the 2026-11-02 8-K (Item 2.02
  Results of Operations and Financial Condition; Item 9.01
  Financial Statements and Exhibits) and the 2026-11-09 8-K
  (Item 8.01 Other Events; Item 9.01 Financial Statements and
  Exhibits). Source: EDGAR submissions (data.sec.gov).
- **Sentiment (11.1):** a lexicon score over the in-window
  headlines — (positive − negative) / total counted words —
  read from the committed lexicon fixture, labelled
  LOW-CONFIDENCE in every output that carries it. The two
  filed headlines carry **no lexicon word at all**: positive
  0, negative 0, total counted 0, so the score is **None** —
  an honest zero, never a forced BULLISH/BEARISH read. The
  sentiment is never presented as a validated signal and never
  enters the agreement rate.
- **RSS feeds checked, none wired (11.1, live checks
  2026-11-30 from this VM):** Google News RSS returns 200
  with valid RSS but FAILS ToS-clean (unofficial endpoint, no
  licence for automated consumption) and is not wired; SEC
  press-releases RSS (`sec.gov/news/pressreleases.rss`, 200,
  valid RSS) is SEC announcements about the SEC itself, not
  filer news — wrong content for a filer headline feed; Yahoo
  Finance RSS is dead (404); EDGAR Atom
  (`browse-edgar … output=atom`, 200) duplicates the
  submissions index the feed already uses. Runner stability
  from a GitHub runner is not yet demonstrated for any of
  these — no workflow in this repo fetches them from a runner
  — and the 11.1 run reads the committed recording, so no live
  runner fetch is required for this verdict.

## Per-persona scores and stances

Scoring (fixed rubric, protocol §10.3): a section is **sourced**
when it carries at least one concrete value traced to an input
row or tool output; otherwise **UNKNOWN**. Stances are the fixed
rules in protocol §10.3 plus the Round 11.1 prior-year fallback
— no rule was chosen after seeing the outputs.

| Persona | Score | Sourced values | Stance | Stance reason |
|---|---|---|---|---|
| us_large_cap_fundamentals | sourced | debt_to_equity, free_cash_flow_margin_pct, net_margin_pct, revenue_growth_pct | **constructive** | 3 healthy vs 1 flagged of the sourced checks (debt/equity 2.61 flags above 2.0x) |
| etf_index | sourced | index_return_1y_pct | **constructive** | SPY 1y return +6.57% — rising |
| fx_macro | sourced | pair_change_1y_pct | **cautious** | EUR/USD 1y change −5.43% — a falling EUR/USD is a strengthening dollar, cautious for AAPL's overseas earnings |
| crypto | sourced | price_usd, all_time_high_usd, mean_200d_usd, realised_vol_30d_daily_pct, drawdown_from_ath_pct, price_vs_mean_200d_pct | **cautious** | BTC price vs 200-day mean −16.63% — below the mean is a risk-off read |
| earnings | sourced | 2026-11-03:eps_vs_prior_year_pct, 2026-11-03:revenue_vs_prior_year_pct | **constructive (PRIOR-YEAR)** | EPS +13.44% and revenue +11.72% vs Q4 FY2025 — beat on both; never a consensus surprise |

**5/5 personas sourced.** Baseline (10.3): 4/5 sourced, earnings
UNKNOWN, sentiment NO HEADLINES, agreement 2/6. The 11.1 run
carries strictly more sourced content with no more unsourced
numbers (0): headlines + a LOW-CONFIDENCE sentiment, and an
earnings stance from the documented fallback.

## Agreement, measured

Pairwise agreement among the 5 non-UNKNOWN stances (10 pairs):

| Pair | Stances | Match |
|---|---|---|
| crypto vs earnings | cautious vs constructive | no |
| crypto vs etf_index | cautious vs constructive | no |
| crypto vs fx_macro | cautious vs cautious | **yes** |
| crypto vs us_large_cap_fundamentals | cautious vs constructive | no |
| earnings vs etf_index | constructive vs constructive | **yes** |
| earnings vs fx_macro | constructive vs cautious | no |
| earnings vs us_large_cap_fundamentals | constructive vs constructive | **yes** |
| etf_index vs fx_macro | constructive vs cautious | no |
| etf_index vs us_large_cap_fundamentals | constructive vs constructive | **yes** |
| fx_macro vs us_large_cap_fundamentals | cautious vs constructive | no |

**Agreement rate: 4/10 = 0.4000. Chance baseline (3 stances):
0.3333.** The rate is above chance — a measurement, not a
failure and not a pass threshold. The split is informative:
the company-level reads (fundamentals, ETF/index, earnings)
are constructive while the regime reads (FX/dollar, crypto
risk) are cautious. The technical section (momentum 20d
+2.76%, price vs 20d mean +2.69%, RSI(14) 37.55, daily
volatility 1.57%, 251 bars) is reported alongside but is not a
persona stance and does not enter the agreement rate.
Sentiment: LOW-CONFIDENCE, 2 headlines, score None (0 counted
words) — never part of the agreement rate.

## Verdict: WIN (Round 11.1 rule)

Both halves win and `scripts/evaluate_personas_team.py` exits
0: the headline half carries 2 sourced in-window headlines
with a labelled LOW-CONFIDENCE sentiment, and the earnings
half produces a PRIOR-YEAR stance (no consensus source
qualifies — see `docs/earnings-estimates-sources.md`, published
with a verdict per source). The win is for AAPL as of
2026-11-27 only — one real filer is a first proof, not a
general claim.

Blunt caveat, stated in the same breath as the win: the
sentiment score is None. The lexicon matched zero words in
the two filed 8-K headlines, so the feed is proven to carry
headlines but the sentiment carries no signal on this fixture.
A headline feed over filing-item text is a thin sentiment
source; the win is the feed + the labelled honest zero, not a
sentiment signal.

## Known gaps

- **One real filer only.** The win is AAPL as of 2026-11-27.
  No second filer has been run; a filer with restatements,
  non-USD units, or an uncovered concept tag could break the
  input builder (it would report UNKNOWN, not fill in). 11.2
  runs ASML.
- **No consensus-estimates source exists in the programme.**
  Eight sources were checked (Yahoo earningsTrend, Zacks,
  Nasdaq.com, MarketBeat, TipRanks, FMP, Alpha Vantage, SEC
  filing guidance — see `docs/earnings-estimates-sources.md`);
  none qualifies. The earnings stance is therefore a
  prior-year comparison, not a consensus surprise, on every
  filer until a source qualifies.
- **The sentiment lexicon matched zero words.** Filing-item
  text ("Item 2.02 Results of Operations…") carries no
  lexicon word, so the score is None on this fixture. The
  lexicon was committed before any sentiment was computed and
  was not tuned to the headlines; widening it to match filing
  language would be tuning after seeing the result and is not
  done here. A richer headline text (press-release titles from
  8-K exhibits) is 11.2/11.3 work, not this PR.
- **The stance rules are a first, coarse reduction.** A
  persona's full section carries more than its stance: the
  fundamentals stance counts flagged vs healthy checks (a
  metric with no flag rule, e.g. free-cash-flow margin, is
  "healthy" when sourced — the flags are the assessment's only
  weak-side signal); the crypto stance is a trend proxy
  (price vs 200-day mean), not a full risk-regime model; the
  FX stance reads one pair (EUR/USD). The context personas
  (ETF, FX, crypto) assess the regime, not the company.
- **Agreement is a measurement, not a consensus.** The rate
  says how often the personas' coarse stances match; it is not
  a weighted consensus score and must never be presented as
  one (matrix row "Multi-master persona consensus" stays not
  planned — uncalibrated persona scores are not evidence).
- **No live re-fetch path.** The run is a recording frozen at
  2026-11-28 (headlines derived from the 10.2 recording); no
  workflow re-runs it on fresh data. The live loop is 11.3.
  EDGAR runner stability is not yet demonstrated by a workflow
  in this repo.
- **1y returns use the fetched window.** The SPY base is
  2025-11-28 (the 1y-ago date was a market holiday); the
  returns are over the fetched 1y window, with base dates
  recorded in the eval provenance.
