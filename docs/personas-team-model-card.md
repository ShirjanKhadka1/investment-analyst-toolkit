# Personas team model card — Round 11, PR 11.1 + PR 11.2; Round 12, PR 12.2; Round 13, PR 13.2 + PR 13.3; Round 14, PR 14.2 + PR 14.3; Round 15, PR 15.2 + PR 15.3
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

Round 11.2 runs the same team, unchanged rubric, on the second
real filer (ASML Holding N.V., 20-F, EUR, SIC 3559) — see
"Second filer: ASML" below.

Round 12.2 runs the same team, unchanged rubric, on the third
real filer (SAP SE, 20-F, IFRS, EUR, SIC 7372) — see
"Third filer: SAP" below. SAP is the first filer whose
companyfacts carry `ifrs-full` only (zero `us-gaap`); its
fundamentals metrics are read through the `ifrs-full`
candidates added in this round.

Round 13.2 runs the same team, unchanged rubric, on the fourth
real filer (Toyota Motor Corporation, 20-F, IFRS, JPY, SIC
3711) — see "Fourth filer: Toyota" below. Toyota is the first
foreign filer with in-window headlines (three 6-Ks) and the
first filer on which the free-cash-flow margin is not sourced
(the same-period guard refuses its stale FY2020 capex).
Round 13.3 fills one of the two persistent UNKNOWNs and
publishes the failure of the other — see "Round 13.3:
guidance + sentiment" below. Guidance: the earnings press
releases are now parsed (`toolkit/guidance.py`), so the
earnings persona carries company guidance with exhibit spans
on ASML and SAP, and stays UNKNOWN with a reason on AAPL
(its exhibit gives no forward guidance figures). Sentiment:
the lexicon is expanded from the pre-registered fixed source
(SEC 8-K item titles + the filers' own filing language) and
still scores None on all three filers — the published
failure, with the exact reason.
Round 14.2 reads the sentiment the 13.3 failure missed: the
press-release titles inside the same exhibits, extracted by
the mechanical rule in `docs/round-14-protocol.md` §14.2
(`toolkit/exhibit_titles.py`) and scored with the 13.3
lexicon UNCHANGED — see "Round 14.2: sentiment from exhibit
press-release titles" below. The score is non-None on 2 of
3 filers.

Round 14.3 takes guidance to the fourth filer, Toyota — see
"Round 14.3: guidance for Toyota" below. The parser is
extended with ¥ / JPY (same pattern as € / $), the Toyota
earnings exhibit is recorded, and the verdict is a published
failure: the exhibit states its FY2027 forecast as a table
in millions of yen, so the fixed parser returns no figure.

Round 15.2 widens the 14.2 title feed from one title per
filer to four quarters per filer, and adds a fifth filer,
Microsoft — see "Round 15.2: sentiment on a wider headline
feed" below. The title rule changes in exactly one way (the
header marker becomes any exhibit number 99.N); the lexicon
is UNCHANGED. The verdict is the coverage itself: 4 of 4
quarters extracted for every filer.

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
- **Lexicon fixture (11.1, expanded 13.3):**
  `examples/headline-sentiment-lexicon.json` — the word lists
  copied verbatim from `toolkit/rules_mode.py` (the programme's
  pre-existing lexicon) and committed as a fixture before any
  11.1 sentiment was computed from it. Round 13.3 adds 5
  positive + 12 negative finance terms drawn ONLY from the
  pre-registered fixed source (SEC 8-K item titles + the
  filers' own filing language), documented word-by-word in
  `docs/headline-sentiment-lexicon-13-3.md` and frozen before
  the 13.3 sentiment re-run; no 11.1 word was removed or
  changed.
- **Guidance fixture (13.3):**
  `examples/earnings-guidance-2026-11-27.json` (recorded by
  `scripts/fetch_earnings_guidance.py`): the normalised plain
  text of each filer's most recent earnings press-release
  exhibit filed by as_of — AAPL 8-K exhibit 99.1 (2026-11-02),
  ASML 6-K exhibit 99.1 (2026-10-14), SAP 6-K exhibit 99.1
  (2026-10-26) — plus the guidance figures parsed from it
  with source spans.
- **Guidance fixture, Toyota (14.3):**
  `examples/earnings-guidance-toyota-2026-12-01.json`
  (recorded by `scripts/fetch_earnings_guidance.py --ticker
  TM`): the normalised plain text of Toyota's earnings 6-K
  exhibit 99.2, filed 2026-11-05 (accession
  0001193125-26-448368, document d87505dex992.htm, FY2027
  Semi-Annual Financial Summary, 47,138 chars) — plus the
  parsed guidance, which is UNKNOWN with the exact reason
  (see "Round 14.3" below). The 13.3 fixture stays frozen.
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
  consensus surprise. Guidance stays UNKNOWN on AAPL (13.3):
  the earnings press release is now parsed — 8-K exhibit 99.1,
  filed 2026-11-02 — and it carries no forward guidance figure
  at all: its forward-looking statements cover only the
  quarterly dividend and future business plans, with no
  revenue/EPS range and no margin point. The UNKNOWN is the
  exhibit's, published with that reason, not a parse failure.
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
- **Sentiment (11.1, lexicon expanded 13.3):** a lexicon score over the in-window
  headlines — (positive − negative) / total counted words —
  read from the committed lexicon fixture, labelled
  LOW-CONFIDENCE in every output that carries it. The two
  filed headlines carry **no lexicon word at all**: positive
  0, negative 0, total counted 0, so the score is **None** —
  an honest zero, never a forced BULLISH/BEARISH read. The
  13.3 expansion (5 positive + 12 negative terms from SEC 8-K
  item titles and the filers' own filing language, frozen
  before the re-run) changes nothing here: the headline words
  are *results, operations, financial, condition, statements,
  exhibits, other, events*, and none of them is
  sentiment-bearing under the fixed source — `results` is
  direction-neutral by design (see
  `docs/headline-sentiment-lexicon-13-3.md`). The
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

## Second filer: ASML (Round 11.2)

- **Filer:** ASML Holding N.V. (ASML), CIK 937966, SIC 3559
  Special Industry Machinery, NEC. **as_of 2026-11-27** (last
  close $1,325.82 USD, Nasdaq).
- **ASML fixture:** `examples/real-asml-2026-11-27.json` (the
  11.2 recording: EDGAR companyfacts subset, submissions, Yahoo
  closes, SIC peers, peer multiples — fetched once by
  `scripts/fetch_real_asml_dossier.py`).
- **Market-context fixture:** the same 10.3 recording as the
  AAPL run (`examples/personas-team-inputs-2026-11-27.json`) —
  the market-wide series SPY / EURUSD=X / BTC-USD are shared
  because both filers share as_of 2026-11-27.
- **Headline fixture (11.2):**
  `examples/headlines-asml-2026-11-27.json` (recorded by
  `scripts/fetch_headlines_asml.py` from the committed 11.2
  EDGAR submissions recording): the filer's 6-K filings dated
  within 30 days before as_of — **none**. The most recent 6-K
  is 2026-10-14, 44 days before as_of, outside the 30-day
  window; the most recent filing of any form is the 2026-10-15
  S-8 POS. The empty set is the finding, recorded, not a
  missing fetch.
- **Run id:** `personas-team-asml-2026-11-27` (fixed; no
  wall-clock anywhere, so the same fixtures re-run
  byte-identically — asserted by a test).

### How the ASML inputs are built

`toolkit/personas_team.build_personas_team_inputs` with the
ASML parameters (`prior_as_of="2025-12-31"`,
`quarter_end=None`): nothing is typed, fetched, or guessed. A
metric that cannot be derived is omitted, so the persona's
check reports it UNKNOWN.

- **Closes:** the 250 ASML Yahoo closes from the 11.2 fixture.
- **Fundamentals metrics** (from the EDGAR facts, point-in-time
  as_of): revenue growth +15.58% (FY2025 EUR 32,667,300,000 vs
  FY2024 EUR 28,262,900,000, read at the FY2025 year-end before
  the FY2025 20-F was filed), net margin 29.42%, free-cash-flow
  margin 33.93% (FCF EUR 11,084,900,000 / revenue), debt/equity
  1.58 (total liabilities EUR 30,954,400,000 / equity EUR
  19,612,200,000). Interest coverage and return on invested
  capital are NOT derivable: interest expense and income-tax
  expense are not in the 11.2 recording (it subsets to the
  dossier's concept map), so those two stay UNKNOWN.
- **ETF metrics:** SPY 1y return +6.57% (same window as the
  AAPL run). **FX inputs:** EUR/USD, 1y change −5.43% (same
  window). **Crypto metrics:** BTC price $59,866.37, all-time
  high $96,929.33, 200-day mean $71,810.93, 30-day realised
  volatility 2.41% (same window).
- **Earnings event: guidance-only (13.3).** ASML files no 10-Q and its 6-K
  filings carry no XBRL in the companyfacts record, so no
  quarterly earnings event is derivable — not even the
  prior-year fallback, which needs the same quarterly
  year-to-date figures. The earnings persona stays UNKNOWN on
  score and stance on this filer, honestly. But the 6-K press
  release itself is now an event: the 2026-10-14 6-K exhibit
  99.1 carries grounded company guidance (6 figures, see
  "Round 13.3" below), wired into the earnings persona as
  `guidance` on a guidance-only event dated 2026-10-14, with
  reported values absent. The dossier's Earnings section is
  likewise absent (no derived quarter supplied).
- **Headlines: none in-window** (see above). Sentiment stays
  NO HEADLINES: label NO HEADLINES, score None, 0 counted
  words, 0 headlines, no sources.

### Per-persona scores and stances (ASML)

Same fixed rubric as 10.3 plus the 11.1 fallback — no rule was
chosen after seeing the outputs.

| Persona | Score | Sourced values | Stance | Stance reason |
|---|---|---|---|---|
| us_large_cap_fundamentals | sourced | debt_to_equity, free_cash_flow_margin_pct, net_margin_pct, revenue_growth_pct | **constructive** | 4 healthy vs 0 flagged of the sourced checks |
| etf_index | sourced | index_return_1y_pct | **constructive** | SPY 1y return +6.57% — rising |
| fx_macro | sourced | pair_change_1y_pct | **cautious** | EUR/USD 1y change −5.43% — the fixed rule reads a rising EUR/USD as constructive and a falling one as cautious; the rule was calibrated for a USD-reporting filer (AAPL) and is applied unchanged to ASML |
| crypto | sourced | price_usd, all_time_high_usd, mean_200d_usd, realised_vol_30d_daily_pct, drawdown_from_ath_pct, price_vs_mean_200d_pct | **cautious** | BTC price vs 200-day mean −16.63% — below the mean is a risk-off read |
| earnings | UNKNOWN | — | **UNKNOWN** | most recent event carries no computable surprise and no derivable prior-year values (guidance-only event, 13.3) |

**4/5 personas sourced** (vs 5/5 on AAPL — the gap is the
earnings persona, which has no quarterly XBRL to derive from
on this filer).

### Agreement, measured (ASML)

Pairwise agreement among the 4 non-UNKNOWN stances (6 pairs):

| Pair | Stances | Match |
|---|---|---|
| crypto vs etf_index | cautious vs constructive | no |
| crypto vs fx_macro | cautious vs cautious | **yes** |
| crypto vs us_large_cap_fundamentals | cautious vs constructive | no |
| etf_index vs fx_macro | constructive vs cautious | no |
| etf_index vs us_large_cap_fundamentals | constructive vs constructive | **yes** |
| fx_macro vs us_large_cap_fundamentals | cautious vs constructive | no |

**Agreement rate: 2/6 = 0.3333. Chance baseline (3 stances):
0.3333.** The rate sits exactly at chance — a measurement,
not a failure and not a pass threshold. The same split as
AAPL: the company-level reads (fundamentals, ETF/index) are
constructive while the regime reads (FX/dollar, crypto risk)
are cautious; the earnings read is absent on this filer. The
technical section (momentum 20d −20.88%, price vs 20d mean
−7.37%, RSI(14) 44.60, daily volatility 3.15%, 250 bars) is
reported alongside but is not a persona stance and does not
enter the agreement rate. Sentiment: NO HEADLINES, 0
headlines — never part of the agreement rate.

### Verdict: WIN (Round 11.2 rule)

The team runs on the second filer and is measured:
`scripts/evaluate_personas_team.py` exits 0 with the ASML run
at 4/5 sourced and an agreement rate computed (2/6). The
headline and earnings halves are findings, not thresholds, on
this filer: 0 in-window headlines (most recent 6-K 44 days
before as_of) and an UNKNOWN earnings persona (no quarterly
XBRL). The win is that the team runs and is measured on a
second, structurally different filer — not that it scores
higher than on AAPL (it does not: 4/5 vs 5/5, agreement at
chance vs above chance). The win is for ASML as of 2026-11-27
only — two real filers are a second proof, not a general
claim.

## Third filer: SAP (Round 12.2)

- **Filer:** SAP SE (SAP), CIK 1000184, SIC 7372
  Services-Prepackaged Software. **as_of 2026-11-27** (last
  close $213.65 USD, NYSE).
- **SAP fixture:** `examples/real-sap-2026-11-27.json` (the
  12.2 recording: EDGAR companyfacts subset, submissions, Yahoo
  closes, SIC peers, peer multiples — fetched once by
  `scripts/fetch_real_sap_dossier.py`).
- **Market-context fixture:** the same 10.3 recording as the
  AAPL and ASML runs (`examples/personas-team-inputs-2026-11-27.json`) —
  the market-wide series SPY / EURUSD=X / BTC-USD are shared
  because all three filers share as_of 2026-11-27.
- **Headline fixture (12.2):**
  `examples/headlines-sap-2026-11-27.json` (recorded by
  `scripts/fetch_headlines_sap.py` from the committed 12.2
  EDGAR submissions recording): the filer's 6-K filings dated
  within 30 days before as_of — **none**. The most recent 6-K
  is 2026-10-26, 32 days before as_of, outside the 30-day
  window; the most recent filing of any form is that same 6-K.
  The empty set is the finding, recorded, not a missing fetch.
- **Run id:** `personas-team-sap-2026-11-27` (fixed; no
  wall-clock anywhere, so the same fixtures re-run
  byte-identically — asserted by a test).

### How the SAP inputs are built

`toolkit/personas_team.build_personas_team_inputs` with the
SAP parameters (`prior_as_of="2025-12-31"`,
`quarter_end=None`): nothing is typed, fetched, or guessed. A
metric that cannot be derived is omitted, so the persona's
check reports it UNKNOWN.

- **Closes:** the 249 SAP Yahoo closes from the 12.2 fixture.
- **Fundamentals metrics** (from the EDGAR facts, point-in-time
  as_of — read through the `ifrs-full` candidates, the first
  filer to exercise them): revenue growth +7.68% (FY2025 EUR
  36,800,000,000 vs FY2024 EUR 34,176,000,000, read at the
  FY2025 year-end before the FY2025 20-F was filed), net margin
  19.91%, free-cash-flow margin 22.87% (FCF EUR 8,417,000,000 /
  revenue — FCF subtracts PPE + intangible purchases on this
  filer, see the dossier model card), debt/equity 0.56 (total
  liabilities EUR 25,288,000,000 / equity EUR 45,073,000,000).
  Interest coverage and return on invested capital are NOT
  derivable: interest expense and income-tax expense are not in
  the 12.2 recording (it subsets to the dossier's concept map),
  so those two stay UNKNOWN.
- **ETF metrics:** SPY 1y return +6.57% (same window as the
  AAPL/ASML runs). **FX inputs:** EUR/USD, 1y change −5.43%
  (same window). **Crypto metrics:** BTC price $59,866.37,
  all-time high $96,929.33, 200-day mean $71,810.93, 30-day
  realised volatility 2.41% (same window).
- **Earnings event: guidance-only (13.3).** SAP files no 10-Q and its 6-K
  filings carry no XBRL in the companyfacts record, so no
  quarterly earnings event is derivable — not even the
  prior-year fallback, which needs the same quarterly
  year-to-date figures. The earnings persona stays UNKNOWN on
  score and stance on this filer, honestly. But the 6-K press
  release itself is now an event: the 2026-10-26 6-K exhibit
  99.1 (Quarterly Statement Q3 2026) carries grounded company
  guidance (6 figures, see "Round 13.3" below), wired into
  the earnings persona as `guidance` on a guidance-only event
  dated 2026-10-26, with reported values absent. The dossier's
  Earnings section is likewise absent (no derived quarter
  supplied).
- **Headlines: none in-window** (see above). Sentiment stays
  NO HEADLINES: label NO HEADLINES, score None, 0 counted
  words, 0 headlines, no sources.

### Per-persona scores and stances (SAP)

Same fixed rubric as 10.3 plus the 11.1 fallback — no rule was
chosen after seeing the outputs.

| Persona | Score | Sourced values | Stance | Stance reason |
|---|---|---|---|---|
| us_large_cap_fundamentals | sourced | debt_to_equity, free_cash_flow_margin_pct, net_margin_pct, revenue_growth_pct | **constructive** | 4 healthy vs 0 flagged of the sourced checks |
| etf_index | sourced | index_return_1y_pct | **constructive** | SPY 1y return +6.57% — rising |
| fx_macro | sourced | pair_change_1y_pct | **cautious** | EUR/USD 1y change −5.43% — the fixed rule reads a rising EUR/USD as constructive and a falling one as cautious; the rule was calibrated for a USD-reporting filer (AAPL) and is applied unchanged to SAP |
| crypto | sourced | price_usd, all_time_high_usd, mean_200d_usd, realised_vol_30d_daily_pct, drawdown_from_ath_pct, price_vs_mean_200d_pct | **cautious** | BTC price vs 200-day mean −16.63% — below the mean is a risk-off read |
| earnings | UNKNOWN | — | **UNKNOWN** | most recent event carries no computable surprise and no derivable prior-year values (guidance-only event, 13.3) |

**4/5 personas sourced** (vs 5/5 on AAPL and 4/5 on ASML —
the gap is the earnings persona, which has no quarterly XBRL
to derive from on this filer, as on ASML).

### Agreement, measured (SAP)

Pairwise agreement among the 4 non-UNKNOWN stances (6 pairs):

| Pair | Stances | Match |
|---|---|---|
| crypto vs etf_index | cautious vs constructive | no |
| crypto vs fx_macro | cautious vs cautious | **yes** |
| crypto vs us_large_cap_fundamentals | cautious vs constructive | no |
| etf_index vs fx_macro | constructive vs cautious | no |
| etf_index vs us_large_cap_fundamentals | constructive vs constructive | **yes** |
| fx_macro vs us_large_cap_fundamentals | cautious vs constructive | no |

**Agreement rate: 2/6 = 0.3333. Chance baseline (3 stances):
0.3333.** The rate sits exactly at chance — a measurement,
not a failure and not a pass threshold. The same split as
AAPL and ASML: the company-level reads (fundamentals,
ETF/index) are constructive while the regime reads (FX/dollar,
crypto risk) are cautious; the earnings read is absent on this
filer. The technical section (momentum 20d −8.72%, price vs
20d mean −4.93%, RSI(14) 57.43, daily volatility 2.51%, 249
bars) is reported alongside but is not a persona stance and
does not enter the agreement rate. Sentiment: NO HEADLINES, 0
headlines — never part of the agreement rate.

### Verdict: WIN (Round 12.2 rule)

The team runs on the third filer and is measured:
`scripts/evaluate_personas_team.py` exits 0 with the SAP run
at 4/5 sourced and an agreement rate computed (2/6). The
headline and earnings halves are findings, not thresholds, on
this filer: 0 in-window headlines (most recent 6-K 32 days
before as_of) and an UNKNOWN earnings persona (no quarterly
XBRL). The win is that the team runs and is measured on a
third, structurally different filer — the first on the IFRS
path — not that it scores higher than on AAPL or ASML (it
does not: 4/5 vs 5/5 and 4/5, agreement at chance on all
three). The win is for SAP as of 2026-11-27 only — three real
filers are a third proof, not a general claim.

**Refresh-loop note.** SAP is not part of the weekly
dossier-refresh loop (which re-fetches AAPL + ASML only). The
personas eval therefore runs the SAP row against the market
context whose as_of matches SAP's own as_of — the committed
market fixture when the caller's market fixture is a refresh
recording for a different date. The dossier eval needs no such
rule: its SAP row reads only the committed SAP recording.

## Fourth filer: Toyota (Round 13.2)

- **Filer:** Toyota Motor Corporation (TM), CIK 1094517, SIC
  3711 Motor Vehicles & Passenger Car Bodies. **as_of
  2026-12-01** (last close $213.65 USD, NYSE).
- **Toyota fixture:** `examples/real-toyota-2026-12-01.json`
  (the 13.2 recording: EDGAR companyfacts subset, submissions,
  Yahoo closes, SIC peers, peer multiples — fetched once by
  `scripts/fetch_real_toyota_dossier.py`).
- **Market-context fixture:** `examples/personas-team-inputs-2026-12-01.json`
  (re-fetched as of 2026-12-01 by
  `scripts/fetch_personas_team_inputs.py --as-of 2026-12-01` —
  the input builder's guard requires market as_of == filer
  as_of, and the 10.3 market recording ends 2026-11-27, so a
  fresh market recording was needed; the series are SPY 250
  bars, EURUSD=X 258 bars, BTC-USD 364 bars, all ending
  2026-12-01).
- **Headline fixture (13.2):**
  `examples/headlines-toyota-2026-12-01.json` (recorded by
  `scripts/fetch_headlines_toyota.py` from the committed 13.2
  EDGAR submissions recording): the filer's 6-K filings dated
  within 30 days before as_of — **three**: 2026-11-04,
  2026-11-05 and 2026-11-27. The most recent 6-K is
  2026-11-27, 4 days before as_of, inside the 30-day window.
  Toyota is the first foreign filer in this programme with
  in-window headlines. All three carry no items in the
  submissions index, so each headline reads the generic
  "Form 6-K - Report of foreign private issuer" text.
- **Run id:** `personas-team-toyota-2026-12-01` (fixed; no
  wall-clock anywhere, so the same fixtures re-run
  byte-identically — asserted by a test).

### How the Toyota inputs are built

`toolkit/personas_team.build_personas_team_inputs` with the
Toyota parameters (`prior_as_of="2025-03-31"`,
`quarter_end=None`): nothing is typed, fetched, or guessed. A
metric that cannot be derived is omitted, so the persona's
check reports it UNKNOWN.

- **Closes:** the 250 Toyota Yahoo closes from the 13.2 fixture.
- **Fundamentals metrics** (from the EDGAR facts, point-in-time
  as_of — read through the `ifrs-full` candidates): revenue
  growth +6.52% (FY2025 JPY 48,036,704,000,000 vs FY2024 JPY
  45,095,325,000,000, read at the FY2025 year-end 2025-03-31,
  before the FY2025 20-F was filed), net margin 9.97%,
  debt/equity 1.54 (total liabilities JPY 56,722,437,000,000 /
  equity JPY 36,878,913,000,000). The free-cash-flow margin is
  NOT derivable on this filer: the same-period guard refuses
  FY2025 operating cash flow minus the stale FY2020 capex (see
  the dossier model card), so the fundamentals persona carries
  three metrics, not four — the first filer where that happens.
  Interest coverage and return on invested capital are NOT
  derivable: interest expense and income-tax expense are not in
  the 13.2 recording (it subsets to the dossier's concept map),
  so those two stay UNKNOWN.
- **ETF metrics:** SPY 1y return +8.07% (the 2026-12-01
  window, not the 2026-11-27 window of the AAPL/ASML/SAP
  runs). **FX inputs:** EUR/USD, 1y change −6.41% (same
  window). **Crypto metrics:** BTC price $59,621.58,
  all-time high $96,929.33, 200-day mean $71,403.76, 30-day
  realised volatility 2.33% (same window).
- **Earnings event: guidance-only (14.3).** Toyota files no
  10-Q and its 6-K filings carry no XBRL in the companyfacts
  record, so no quarterly earnings event is derivable — not
  even the prior-year fallback, which needs the same quarterly
  year-to-date figures. But the 6-K press release IS an
  earnings event: the guidance-only event dated 2026-11-05
  carries the 14.3 guidance verdict — UNKNOWN, with the exact
  reason (see "Round 14.3" below) — and reports no values.
  The earnings persona stays UNKNOWN on this filer, honestly.
  The dossier's Earnings section is likewise absent (no
  earnings events supplied).
- **Headlines: three in-window** (see above). Sentiment stays
  LOW-CONFIDENCE with a None score: label LOW-CONFIDENCE,
  score None, 0 counted words, 3 headlines, one source. The
  lexicon matched no words on the generic 6-K headline text —
  the same labelled honest zero as on AAPL, now on three
  headlines instead of two.

### Per-persona scores and stances (Toyota)

Same fixed rubric as 10.3 plus the 11.1 fallback — no rule was
chosen after seeing the outputs.

| Persona | Score | Sourced values | Stance | Stance reason |
|---|---|---|---|---|
| us_large_cap_fundamentals | sourced | debt_to_equity, net_margin_pct, revenue_growth_pct | **constructive** | 3 healthy vs 0 flagged of the sourced checks |
| etf_index | sourced | index_return_1y_pct | **constructive** | SPY 1y return +8.07% — rising |
| fx_macro | sourced | pair_change_1y_pct | **cautious** | EUR/USD 1y change −6.41% — the fixed rule reads a rising EUR/USD as constructive and a falling one as cautious; the rule was calibrated for a USD-reporting filer (AAPL) and is applied unchanged to TM |
| crypto | sourced | price_usd, all_time_high_usd, mean_200d_usd, realised_vol_30d_daily_pct, drawdown_from_ath_pct, price_vs_mean_200d_pct | **cautious** | BTC price vs 200-day mean −16.50% — below the mean is a risk-off read |
| earnings | UNKNOWN | — | **UNKNOWN** | most recent event carries no computable surprise (no consensus expectation in any public source this programme uses) and no derivable prior-year same-quarter values (guidance-only event, 14.3) |

**4/5 personas sourced** (vs 5/5 on AAPL and 4/5 on ASML and
SAP — the gap is the earnings persona, which has no quarterly
XBRL to derive from on this filer, as on ASML and SAP; the
fundamentals persona is also thinner here, three metrics
instead of four, because the free-cash-flow margin is not
derivable).

### Agreement, measured (Toyota)

Pairwise agreement among the 4 non-UNKNOWN stances (6 pairs):

| Pair | Stances | Match |
|---|---|---|
| crypto vs etf_index | cautious vs constructive | no |
| crypto vs fx_macro | cautious vs cautious | **yes** |
| crypto vs us_large_cap_fundamentals | cautious vs constructive | no |
| etf_index vs fx_macro | constructive vs cautious | no |
| etf_index vs us_large_cap_fundamentals | constructive vs constructive | **yes** |
| fx_macro vs us_large_cap_fundamentals | cautious vs constructive | no |

**Agreement rate: 2/6 = 0.3333. Chance baseline (3 stances):
0.3333.** The rate sits exactly at chance — a measurement,
not a failure and not a pass threshold. The same split as
AAPL, ASML and SAP: the company-level reads (fundamentals,
ETF/index) are constructive while the regime reads (FX/dollar,
crypto risk) are cautious; the earnings read is absent on this
filer. The technical section (momentum 20d +9.10%, price vs
20d mean +1.02%, RSI(14) 87.66, daily volatility 1.74%, 250
bars) is reported alongside but is not a persona stance and
does not enter the agreement rate. Sentiment: LOW-CONFIDENCE
with a None score on 3 headlines — never part of the
agreement rate.

### Verdict: WIN (Round 13.2 rule)

The team runs on the fourth filer and is measured:
`scripts/evaluate_personas_team.py` exits 0 with the Toyota
run at 4/5 sourced and an agreement rate computed (2/6). The
headline and earnings halves are findings, not thresholds, on
this filer: 3 in-window headlines (the first foreign filer
with any — all generic 6-K text, so the sentiment stays a
labelled zero) and an UNKNOWN earnings persona (no quarterly
XBRL). The win is that the team runs and is measured on a
fourth, structurally different filer — the first on the JPY
path, the first with in-window foreign headlines, and the
first where the free-cash-flow margin is not derivable — not
that it scores higher than on AAPL, ASML or SAP (it does not:
4/5 vs 5/5, 4/5 and 4/5, agreement at chance on all four).
The win is for Toyota as of 2026-12-01 only — four real
filers are a fourth proof, not a general claim.

**Refresh-loop note.** Toyota is not part of the weekly
dossier-refresh loop (which re-fetches AAPL + ASML only). The
personas eval therefore runs the Toyota row against the market
context whose as_of matches Toyota's own as_of — the committed
2026-12-01 market fixture when the caller's market fixture is
a refresh recording for a different date. The dossier eval
needs no such rule: its Toyota row reads only the committed
Toyota recording.
## Round 13.3: guidance + sentiment

Protocol §13.3 (pre-registered in `docs/round-13-protocol.md`
before any implementation). One PR, two halves, both
published honestly. Full results in
`docs/personas-team-eval-results.json` under `round_13_3`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule —
neither 13.3 verdict changes the exit code.

### (a) Company guidance, grounded in the exhibit — WIN

The parser is `toolkit/guidance.py` (stdlib only). It reads
the normalised plain text of the most recent earnings
press-release exhibit filed by as_of and extracts forward
guidance figures — revenue / net-sales / operating-profit
ranges and gross-margin points, with horizon — only inside a
guidance context (the word "expect" within a fixed window
before the figure, or an "outlook range of" phrase). Every
figure carries its source span (offsets into the stored
exhibit text); a figure that cannot be traced to a span is
never emitted. The exhibit fixture is
`examples/earnings-guidance-2026-11-27.json`, recorded by
`scripts/fetch_earnings_guidance.py`. The guidance is wired
into the personas team earnings persona as `guidance` on the
earnings event (`toolkit/personas_team.py`): grounded figures
with spans, or "UNKNOWN" with a `guidance_reason`. It is
company guidance, labelled as such in every output — never
called consensus, never an expectation, never a prediction.
The scoring rule is unchanged: only computed comparisons
source the earnings section, so guidance alone never flips a
section to sourced and never sets a stance.

| Filer | Exhibit | Result |
|---|---|---|
| AAPL | 8-K exhibit 99.1, filed 2026-11-02 (accession 0000320193-26-000024) | **UNKNOWN** — the exhibit carries no forward guidance figure at all: its forward-looking statements cover only the quarterly dividend and future business plans. The UNKNOWN is the exhibit's, not a parse failure. The derived Q4 event still carries its PRIOR-YEAR stance. |
| ASML | 6-K exhibit 99.1 (press release), filed 2026-10-14 (accession 0001628280-26-065813) | **GROUNDED, 6 figures**, on a guidance-only event dated 2026-10-14: Q4 2026 total net sales €14.2–15.2bn; Q4 2026 gross margin ~57%; FY2026 total net sales €44–45bn; FY2026 gross margin ~56%; Q4 2026 R&D costs ~€1.2bn; Q4 2026 SG&A costs ~€0.4bn. |
| SAP | 6-K exhibit 99.1 (Quarterly Statement Q3 2026), filed 2026-10-26 (accession 0001104659-26-118617) | **GROUNDED, 6 figures**, on a guidance-only event dated 2026-10-26: FY2026 cloud revenue €25.8–26.2bn (towards the upper end); FY2026 cloud revenue growth 23–25%; FY2026 cloud and software revenue €36.3–36.8bn (towards the upper end); FY2026 cloud and software revenue growth 12–13%; FY2026 operating profit (non-IFRS) €11.8–12.2bn; FY2026 operating profit growth 13–17%. All at constant currencies, as stated in the exhibit. |

Win condition (grounded for at least one filer): **met** —
grounded for 2 of 3 filers. Cross-check: the AAPL exhibit's
own reported Q4 revenue ($114.5bn) matches the derived Q4
revenue in the earnings event ($114,477,000,000) — the
exhibit text and the XBRL derivation agree.

### (b) Sentiment that actually reads — NO EDGE (published failure)

The lexicon is expanded from the pre-registered fixed source
only: SEC 8-K item titles and the filers' own filing
language — 5 positive + 12 negative terms, every word and
its source in `docs/headline-sentiment-lexicon-13-3.md`, the
list frozen before the re-run, no word added or removed
after seeing the outcome. The expanded words are the ones a
filing-item headline can carry: `bankruptcy`,
`receivership`, `termination`, `impairment`, `delisting`,
`failure`, `violation`, `suspension`, `non-reliance`,
`triggering`, `costs`, `exit`, `acquisition`,
`completion` — plus `momentum`, `outstanding`, `best` from
the exhibits themselves. The words deliberately not added
are documented too (`results` is direction-neutral;
`accelerate` has opposite signs in the two halves of the
fixed source).

Result on the three headline sets: **score None on all
three filers — 0 of 3 non-None, win condition (≥2) not met.**

| Filer | In-window headlines | Matched words | Score |
|---|---|---|---|
| AAPL | 2 | none | None (0 counted) |
| ASML | 0 | — | None (NO HEADLINES) |
| SAP | 0 | — | None (NO HEADLINES) |

The failure is structural, not a tuning gap, and no word
was left out to make it so: the two AAPL headlines carry
only the words *results, operations, financial, condition,
statements, exhibits, other, events* — none
sentiment-bearing under the fixed source — and ASML/SAP have
no in-window headlines at all (most recent 6-K 44 and 32
days before as_of, outside the 30-day window), so no lexicon
could score them. The expanded words will only ever match a
future headline whose item title carries one — an Item 1.03
bankruptcy or an Item 2.01 acquisition filing. The sentiment
stays a labelled reading, never a prediction, and never
enters the agreement rate.

### What did not change

Scores, stances and agreement rates are identical to the
pre-13.3 runs on all three filers (AAPL 5/5 sourced,
agreement 2/6; ASML 4/5, 2/6; SAP 4/5, 2/6): guidance does
not source a section or set a stance, and sentiment never
enters the agreement rate. The only changes in the eval
output are the `round_13_3` verdicts, the guidance carried
on the earnings events, and the matched-words lists on the
sentiment items.

## Round 14.2: sentiment from exhibit press-release titles

Protocol §14.2 (pre-registered in `docs/round-14-protocol.md`
before any implementation). The 13.3 sentiment failure was
structural — filing-item headline text is sentiment-free by
construction — but the earnings press-release exhibits
already recorded in 13.3 carry real headlines, the release
titles, which the sentiment step had never read. This round
reads them, by a mechanical rule fixed before any title was
seen: strip the EDGAR header (drop everything up to and
including the last "99.1" within the first 250 characters),
take the text up to the first " - " (the dateline separator)
within the next 600 characters, or the first 600 characters
when no " - " occurs. The extractor is
`toolkit/exhibit_titles.py` (stdlib only); the titles plus
their span offsets into `exhibit_text` are recorded in
`examples/exhibit-titles-2026-11-27.json`, generated from the
FROZEN 13.3 fixture by `scripts/extract_exhibit_titles.py`
(the exhibit texts were not re-fetched and not
re-normalised). Every title satisfies
`exhibit_text[span_start:span_end] == title`. The titles are
scored with the 13.3 lexicon UNCHANGED (no word added,
removed or changed) via `toolkit/headlines.py`, in
`scripts/evaluate_personas_team.py`, which reports the 14.2
verdict in `docs/personas-team-eval-results.json` under
`round_14_2`. The exit-code rule is unchanged: neither the
13.3 nor the 14.2 verdict changes it.

| Filer | Exhibit title (exact, with span) | Matched words | Score |
|---|---|---|---|
| AAPL | "Apple reports fourth quarter results September quarter records for total company revenue, iPhone revenue, and EPS Services revenue reaches new all-time high CUPERTINO, CALIFORNIA" [68:246], filed 2026-11-02 | record | 1.0 |
| ASML | "ASML reports €11.7 billion total net sales and €5.0 billion net income in Q3 2026 Full-year 2026 total net sales expected to be between €44 billion and €45 billion, with a gross margin around 56% VELDHOVEN, the Netherlands, October 14, 2026" [71:311], filed 2026-10-14 | none | None (0 counted) |
| SAP | "Quarterly Statement Q3 2026 Current cloud backlog of €24.1 billion, up 28% and up 26% at constant currencies Cloud revenue up 26% and up 25% at constant currencies Cloud ERP Suite revenue up 29% and up 28% at constant currencies Total revenue up 13% and up 12% at constant currencies IFRS operating profit up 18%, non-IFRS operating profit up 18%, both at nominal and constant currencies SAP updates its 2026 cloud revenue and cloud and software revenue outlook Christian Klein, CEO: Q3 was an outstanding quarter, with current cloud backlog up 26% at constant currencies. Our Autonomous Enterprise" [59:657], filed 2026-10-26 | profit, rise, outstanding | 1.0 |

Win condition (score non-None on the exhibit titles for at
least 2 of the 3 filers): **met — 2 of 3** (AAPL and SAP;
ASML stays None).

Read the win honestly, because it is thin. AAPL's 1.0 rests
on a single word, "record" (matched as a substring of
"records"); SAP's 1.0 rests on three words, and one of them
is a substring artefact of the fixed convention — "rise"
matches inside "Enterprise" ("Our Autonomous Enterprise"),
the same substring-presence convention as
`toolkit.rules_mode.sentiment_score`, reported here so the
reader can see exactly what the lexicon read. SAP's "title"
is also not a clean headline: the exhibit carries no early
dateline dash, so the rule takes the first 600 characters
after the header and the text runs through the results
summary, the outlook sentence and into the CEO quote — its
three matched words come from that swept-in summary, not
from a headline proper. ASML's title reports €11.7 billion
of net sales and still scores None: the lexicon has no word
for a bare reported figure, so a good quarter stated as
numbers alone reads as nothing. Every score is 1.0 only
because no negative word matched — a one-to-three-word read,
labelled LOW-CONFIDENCE in every output that carries it,
never a prediction, and never entering the agreement rate.

## Round 14.3: guidance for Toyota — NO EDGE (published failure)

Protocol §14.3 (pre-registered in `docs/round-14-protocol.md`
before any implementation). One PR, one filer, one verdict —
and the verdict is a failure, published with the exact reason.
Full results in `docs/personas-team-eval-results.json` under
`round_14_3`; the eval script still exits 0 on the
11.1/11.2/12.2 win rule — the 14.3 verdict does not change
the exit code.

### The gate finding (verified before any implementation commit)

The most recent 6-K filed on or before as_of 2026-12-01 is
2026-11-27 (accession 0001193125-26-479077, document
d85142d6k.htm) — but its sole exhibit 99.1
(d85142dex991.htm) is the Japanese-language First Half
Securities Report, not a press release: its "Material
Contained" list names only unaudited condensed consolidated
financial statements, and the exhibit carries no forecast or
outlook language at all (its only "expect" hits are
accounting phrases — "expected cash flows", "expected credit
losses" — in a fair-value note). The protocol's
gate qualifier governs the selection, so the Toyota entry
takes the most recent 6-K *with a press-release exhibit*:
filed **2026-11-05**, accession **0001193125-26-448368**,
whose "Material Contained" item II is the registrant's
results of operations for the second quarter of FY2027. The
6-K carries no links (as for ASML in 13.3), so the exhibit
number comes from the filing's own item numeral (II → 99.2)
and the accession index supplies the document
**d87505dex992.htm** — the FY2027 Semi-Annual Financial
Summary, 47,138 chars of normalised plain text, no email
addresses in it. The deviation from the literal "most
recent 6-K" is recorded here and in the fetcher docstring so
the merge reviewer can judge it: the literal most-recent
6-K carries no press-release exhibit at all, and the gate
itself is defined as "a 6-K with a press-release exhibit".

### The ¥ / JPY extension (specified before the exhibit was parsed)

`toolkit/guidance.py` now knows ¥ / JPY in exactly the same
pattern as € / $: currency tokens in the range regexes, "¥"
→ "JPY" in the currency map, unit strings "JPY billion" /
"JPY trillion" where stated ("trillion" joins the unit
alternation). No other parser change: no new metric
keywords, no new horizon phrases, no window changes.
Synthetic tests prove the extension works for prose-style
yen guidance — "We expect full-year 2026 total net sales
between ¥14.2 trillion and ¥15.2 trillion" parses to
14.2–15.2 JPY trillion, and so do the JPY-token, range-of,
around-money and range-then-metric shapes. The extension is
real; the Toyota exhibit is simply not written in that shape.

### Why the exhibit returns no figure

| Cause | Evidence in the recorded exhibit |
|---|---|
| The forecast is a table, not prose ranges | "3. Forecast of Consolidated Results for FY2027 (April 1, 2026 through March 31, 2027)": Full-year sales revenues 53,500,000; operating income 3,900,000; income before income taxes 4,960,000; net income attributable to Toyota Motor Corporation 3,570,000 — all in **Million yen**, as bare table numbers with no "between", no "range of", no "around", no ¥ symbol next to a figure |
| No "expect" anywhere near a figure | The only 2 "expect" hits in 47,138 chars are the cautionary boilerplate ("plans and expectations") in the forward-looking-statements paragraph |
| The horizon is FY2027 throughout | "FY2027" appears 73 times; "for 2026" appears 0 times — and the parser's fixed horizon vocabulary is 2026-only, which the protocol forbids extending |

The result is **UNKNOWN, 0 figures**, with the reason
"the earnings press-release exhibit carries no forward
guidance figure parseable by toolkit.guidance (no
revenue/EPS range or margin point in an 'expect' context)".
The win condition (at least one figure with spans) is **not
met**. No figure was invented, no horizon phrase was added
after seeing the exhibit, and the neighbouring presentation
(exhibit 99.3, which states operating income of 3.9 trillion
yen for FY2027 as a single slide value) was not
cherry-picked in — it is a different exhibit, a single value
rather than a range, and the fixed parser has no
single-value money pattern.

### What did not change

Scores, stances and agreement rates are identical to the
pre-14.2 runs on all four filers (AAPL 5/5 sourced,
agreement 2/6; ASML 4/5, 2/6; SAP 4/5, 2/6; Toyota 4/5,
2/6), and the 13.3 verdicts are unchanged (guidance grounded
for ASML + SAP, UNKNOWN for AAPL; filing-item sentiment
still None on all three filers). The only changes in the eval
output are the `round_14_2` and `round_14_3` sections, the guidance carried on Toyota's earnings event
(now a guidance-only event dated 2026-11-05 instead of no
event — the stance reason reads "most recent event carries
no computable surprise …" exactly as on ASML/SAP), and a
regen side-effect the re-run corrected: the Toyota sentiment
items now carry their matched-words lists (`pos_words` /
`neg_words`, both empty), which the committed file had been
missing since 13.3 although the code already emitted them
(verified against a pristine-HEAD re-run). The lexicon fixture is
byte-unchanged from 13.3, and the 13.3 guidance fixture is
untouched. Guidance does not source a section or set a stance.

### What still keeps this from being the most advanced, and why

The sentiment now reads, but on one title per filer, with a
lexicon that cannot see numbers and no negation handling.
The substring convention that could match inside an
unrelated word — SAP's "rise" inside "Enterprise" is the
proof — was the 14.2 artefact, and Round 15.3 fixed it with
whole-word matching: under the corrected rule the 14.2 set
reads 1 of 3 non-None, not 2 of 3, because AAPL's whole 1.0
was "record" inside "records". What remains thin is the feed
itself: a single release title per filer is the thinnest
possible feed — one title, one quarter, no comparison across
quarters and no second source. The next step is a wider
headline feed (more filings per filer, more filers) scored
the same honest way, not a wider lexicon tuned to these
three titles — that wider feed is Round 15.2's job, and its
titles are re-scored under the whole-word rule at rebase
time.

Guidance now reaches 3 of 4 filers and fails on Toyota for a
structural reason — Toyota states its forecast as a table in
millions of yen for FY2027, while the parser only reads
prose ranges with an "expect" verb and a 2026 horizon.
Closing that gap needs a table reader and a 2027 horizon,
both of which are parser changes the pre-registered protocol
forbade after seeing the exhibit — so they belong to a
future round, pre-registered before any Toyota table is
parsed, not to this PR.

## Round 15.1: guidance for Toyota — the table reader + FY2027 horizon — WIN

Protocol §15.1 (pre-registered in `docs/round-15-protocol.md`
before any implementation). One PR, one filer, one verdict —
and this time the verdict is a win: Toyota guidance is now
grounded with spans. Full results in
`docs/personas-team-eval-results.json` under `round_15_1`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule —
the 15.1 verdict does not change the exit code.

### The table reader (proven on synthetics before Toyota)

`toolkit/table_guidance.py` (stdlib only) reads the forecast
table structurally, from its layout, never its values: the
section regex `Forecast of Consolidated Results for FY(\d{4})`
to the next `(Note)` marker; the five fixed header labels in
order, each occurring exactly once in the header area; the
units line ("Million yen" per metric, "Yen" for EPS); the
"Full-year" row consumed as (value, %change) pairs for the
first four metrics plus a single EPS value, the %change kept
as a qualifier ("5.6% vs FY2026"); every figure carrying the
span of its value token. The reader was proven on synthetic
tables before the Toyota fixture was run through it — a
different fiscal year (FY2030) with different figures, a
"Billion yen" unit table (units recorded as "JPY billion",
never hardcoded to "Million"), a table with one metric's
whole column missing (that metric UNKNOWN, the other four
still parse), a table with no "Full-year" row (whole table
UNKNOWN), a table with a duplicated label (whole table
UNKNOWN — column attribution would be ambiguous, so the
reader refuses rather than risk a figure under the wrong
metric), and text with no forecast section at all.

### The Toyota result

The frozen 14.3 fixture (unchanged: 47,138 chars, exhibit
99.2 of the 2026-11-05 6-K) now yields **5 figures, all with
spans, all `"source": "table"`**, horizon FY2027:

| Metric | Value | Unit | Qualifier |
|---|---|---|---|
| Sales revenues | 53,500,000 | JPY million | 5.6% vs FY2026 |
| Operating income | 3,900,000 | JPY million | 3.6% vs FY2026 |
| Income before income taxes | 4,960,000 | JPY million | -3.7% vs FY2026 |
| Net income attributable to Toyota Motor Corporation | 3,570,000 | JPY million | -7.2% vs FY2026 |
| Earnings per share attributable to Toyota Motor Corporation - Basic | 299.95 | JPY | — |

Both pre-registered cross-checks pass: (a) sales revenues
53,500,000 and operating income 3,900,000 equal the two
figures already published in the 14.3 PR body; (b) the
supplementary table's "Sales Revenues (billions of yen)" row
ends 53,500.0, and 53,500.0 x 1000 equals the Table A
sales-revenues value. No rule was tuned to force agreement —
the cross-checks were fixed in the protocol before the reader
was written, and a mismatch would have been published as a
failure.

### The FY2027 horizon (prose parser, generic)

`HORIZON_PHRASES` in `toolkit/guidance.py` gains the exact
2026 pattern shifted by one year (the 8 pairs in the
protocol). No other prose-parser change. The re-run was
verified, not assumed: the prose parser still returns 0
figures for AAPL, 6 for ASML and 6 for SAP, with the exact
same (metric, horizon, low, high, value, unit, qualifier)
tuples as the pre-change run — including SAP's two
"towards the upper end" qualifiers — and still 0 for Toyota
(the exhibit carries no "expect" near a figure even with the
2027 horizon added). `guidance_for_record` falls back to the
table reader only when the prose parser returns no figures,
so ASML/SAP keep their prose figures and AAPL stays UNKNOWN
with the same reason substring.

### What did not change

Scores, stances and agreement rates are identical on all
four filers (AAPL 5/5 sourced, agreement 2/6; ASML 4/5, 2/6;
SAP 4/5, 2/6; Toyota 4/5, 2/6) — guidance alone never
sources a section or sets a stance — and the 13.3 and 14.2
verdicts are unchanged (guidance grounded for ASML + SAP,
UNKNOWN for AAPL; filing-item sentiment still None on all
three filers; exhibit-title sentiment still win on 2 of 3).
The only changes in the eval output are the new `round_15_1`
section and the live `round_14_3` section, which now also
reads grounded: that section is a live re-computation of the
same question ("Toyota guidance grounded?"), not a frozen
historical record, so 15.1's answer replaces 14.3's UNKNOWN
there. The 14.3 round's own published failure — the prose
parser returning UNKNOWN — stays recorded in this card and
in `docs/round-14-protocol.md`; the three 14.3 tests that
asserted the UNKNOWN outcome are updated with a 15.1 note,
while the prose-cause assertions (2 "expect" hits, 73
"FY2027", no "for 2026") are untouched. The 14.3 fixture is
byte-unchanged, and the 14.3 PR body figures stand as
cross-check (a), now confirmed by the reader.

### What still keeps this from being the most advanced, and why

Guidance now reaches all 4 filers, but only as point values
from a single table: no ranges, no revision history, no
comparison against the prior forecast, and no second source.
The sentiment gaps from 14.3 stand unchanged — one title per
filer, a substring convention that matches "rise" inside
"Enterprise", no cross-quarter comparison. The next steps
are the ones the protocol already pre-registers: a wider
headline feed (15.2) and whole-word sentiment matching
(15.3), not a wider guidance vocabulary tuned to this one
table.
## Round 15.2: sentiment on a wider headline feed — WIN (coverage)

Protocol §15.2 (pre-registered in `docs/round-15-protocol.md`
before any implementation). The 14.2 win was thin: one title
per filer, one quarter, no comparison across quarters, no
second source. This round reads four earnings quarters per
filer — Q3 2026 (already recorded), Q2 2026, Q1 2026, Q4
2025 — and adds a fifth filer, Microsoft (MSFT, CIK 789019;
new submissions recording
`examples/real-msft-2026-12-06.json`). The fetcher is
`scripts/fetch_exhibit_titles_multi.py`; the titles plus
their span offsets and filing provenance are recorded in
`examples/exhibit-titles-2026-12-06.json`. The titles are
scored with the 13.3 lexicon UNCHANGED (no word added,
removed or changed) via `toolkit/headlines.py`, under the
substring convention in force at 15.2 (15.3 changes the
matching later), in `scripts/evaluate_personas_team.py`,
which reports the 15.2 verdict in
`docs/personas-team-eval-results.json` under `round_15_2`.
The exit-code rule is unchanged: the 15.2 verdict does not
change it.

The title rule changes in exactly one way from 14.2: the
header marker becomes any exhibit number `99.N` (regex
`99\.\d+`, last occurrence within the first 250 characters)
instead of the literal "99.1" — because 6-K exhibits are
99.2 and other numbers. All other constants are unchanged:
250-character header window, 600-character title window,
" - " dateline separator, whitespace-strip normalisation
with the span narrowed to the stripped text. The 14.2
fixture stays frozen, and its titles re-extract
byte-identically under the new rule (titles and spans
unchanged — proven in `tests/test_exhibit_titles_15_2.py`).

### The earnings test (a documented deviation)

The literal §15.2 selection rule — "the most recent 6-Ks
with a press-release exhibit" — selects non-earnings filings
for three quarters, because an AGM or annual-report 6-K also
carries a press-release exhibit. The first run of the
fetcher proved it: ASML Q4 2025 took the 2026-03-11 AGM 6-K
(its exhibit is the AGM agenda announcement), SAP Q1 2026
took the 2026-05-08 AGM voting-results 6-K, and SAP Q4 2025
took the 2026-03-06 Integrated Report 2025 6-K. Those three
titles are listed here so nothing is hidden; none of them is
in the committed fixture. A 6-K is therefore required to be
an earnings filing by the filing's own form, before its
exhibit is read — the same category of refinement as the
14.3 gate, which the literal "most recent 6-K" rule forced
when the 2026-11-27 Toyota 6-K turned out to carry only a
securities report:

- ASML: the primary document must be the quarterly-filings
  form (`form6-kquarterlyfilings.htm`). The Q4 2025 earnings
  6-K is 2026-01-28 on that form.
- SAP: the 6-K itself must furnish a Quarterly Statement
  (the filing text contains "Quarterly Statement"). The
  earnings 6-Ks are 2026-04-28 (Q1 2026) and 2026-02-03
  (Q4 2025).
- TM: unchanged — the "results of operations" item test
  (14.3) already is an earnings test.

The test is structural (the filing's own form and
description), never the title or the score: it cannot see
whether a title will extract or what it will score. The Q3
2026 selections are unaffected by it. The merge reviewer can
judge the refinement against the literal rule's outcome
above.

### Coverage and scores

| Filer | Quarter | Filed | Span | Score | Matched words |
|---|---|---|---|---|---|
| AAPL | Q3 2026 | 2026-11-02 | [68:246] | 1.0 | record |
| AAPL | Q2 2026 | 2026-07-30 | [68:242] | 1.0 | record |
| AAPL | Q1 2026 | 2026-04-30 | [68:242] | 1.0 | record |
| AAPL | Q4 2025 | 2026-01-29 | [68:229] | 1.0 | record |
| ASML | Q3 2026 | 2026-10-14 | [71:311] | None | none |
| ASML | Q2 2026 | 2026-07-15 | [71:330] | None | none |
| ASML | Q1 2026 | 2026-04-15 | [71:315] | None | none |
| ASML | Q4 2025 | 2026-01-28 | [71:311] | None | none |
| SAP | Q3 2026 | 2026-10-26 | [59:657] | 1.0 | outstanding, profit, rise |
| SAP | Q2 2026 | 2026-07-28 | [59:658] | 1.0 | acquisition, growth, profit, strong |
| SAP | Q1 2026 | 2026-04-28 | [59:657] | 1.0 | momentum, profit, strong |
| SAP | Q4 2025 | 2026-02-03 | [58:657] | 1.0 | profit |
| TM | Q3 2026 | 2026-11-05 | [8:607] | None | none |
| TM | Q2 2026 | 2026-08-04 | [8:607] | None | none |
| TM | Q1 2026 | 2026-05-08 | [8:607] | None | none |
| TM | Q4 2025 | 2026-02-06 | [8:607] | None | none |
| MSFT | Q3 2026 | 2026-10-28 | [55:111] | None | none |
| MSFT | Q2 2026 | 2026-07-29 | [55:130] | None | none |
| MSFT | Q1 2026 | 2026-04-29 | [55:129] | None | none |
| MSFT | Q4 2025 | 2026-01-28 | [55:131] | None | none |

Per-filer non-None rates across quarters: AAPL 4/4, ASML
0/4, SAP 4/4, TM 0/4, MSFT 0/4.

The titles themselves, by shape. AAPL's four are one-line
headlines ("Apple reports fourth quarter results September
quarter records for total company revenue, iPhone revenue,
and EPS Services revenue reaches new all-time high
CUPERTINO, CALIFORNIA" for Q3 2026; the Q2, Q1 and Q4 2025
titles follow the same pattern for the June, March and
December quarters). MSFT's four are one-line headlines too
("Microsoft Announces First Quarter Results REDMOND, Wash."
for Q3 2026; "Microsoft Cloud and AI Strength Fuels Fourth
Quarter Results", "... Third Quarter Results" and "...
Drives Second Quarter Results" for Q2 2026, Q1 2026 and Q4
2025). ASML's four run through the results sentence and the
outlook sentence ("ASML reports €11.7 billion total net
sales and €5.0 billion net income in Q3 2026 Full-year 2026
total net sales expected to be between €44 billion and €45
billion, with a gross margin around 56% VELDHOVEN, the
Netherlands, October 14, 2026" for Q3 2026; Q4 2025 reports
€32.7 billion total net sales and €9.6 billion net income
in 2025). SAP's four are 600-character sweeps through the
Quarterly Statement summary and into the CEO quote, as in
14.2. Toyota's four are not headlines at all: the exhibit
carries no dateline dash, so the rule takes the first 600
characters after the header, and the exhibit opens with its
own table of contents — "3 d87505dex992.htm FY2027
SEMI-ANNUAL FINANCIAL SUMMARY FY2027 SEMI-ANNUAL FINANCIAL
SUMMARY Table of Contents FINANCIAL SUMMARY ..." for Q3
2026, and the same shape (First Quarter, FY2026, Third
Quarter summaries) for the other three. Every title
satisfies `exhibit_text[span_start:span_end] == title` —
verified at fetch time, before the exhibit text was
discarded.

Win condition (titles extracted for at least 3 of the 4
quarters for EACH of AAPL/ASML/SAP/TM, MSFT added with at
least 3 quarters): **met — 4 of 4 for every filer**,
including MSFT.

Read the win honestly, because the coverage is the result
and the sentiment signal is still thin. AAPL's 4/4 non-None
rate is one word, "record", repeated in all four quarters —
and it is the same substring artefact as in 14.2 ("record"
matches inside "records" in every title). SAP's 4/4 rests on
real words (profit in all four quarters, plus outstanding,
growth, strong, momentum, acquisition), but its titles are
600-character sweeps through the results summary, not clean
headlines — the matched words come from that swept-in
summary. ASML is 0/4 across all four quarters: four quarters
of reported figures, and the lexicon has no word for a bare
reported figure, so a good quarter stated as numbers alone
reads as nothing — the same blindness as in 14.2, now proven
across a year of releases rather than one. Toyota is 0/4
because its "titles" are header blobs carrying no lexicon
word. Microsoft is 0/4 on the cleanest headlines in the
feed: "Microsoft Announces First Quarter Results" carries no
lexicon word at all — the lexicon has no word for a bare
results announcement. Every score is 1.0 only because no
negative word matched — a one-to-four-word read, labelled
LOW-CONFIDENCE in every output that carries it, never a
prediction, and never entering the agreement rate. The next
round (15.3) re-scores every title under whole-word
matching, which will change AAPL's read (the "record" /
"records" artefact) and SAP's (the "rise" inside
"Enterprise" artefact) — the 15.2 scores above are the
substring-convention record, kept as the historical
comparison.

## Round 15.3: sentiment matching — whole words, not substrings

Protocol §15.3 (pre-registered in `docs/round-15-protocol.md`
before any implementation). The 14.2 win above rests partly
on substring artefacts, and this PR hardens the convention
and reports honestly what changes. The rule, fixed in the
protocol and mechanical: a lexicon word matches only when it
appears as a WHOLE WORD — bounded on both sides by a
non-word character (or string start/end), case-insensitive
for English, raw for Nepali. The lexicon is UNCHANGED (no
word added, removed or changed). Implemented in
`toolkit/headlines.py` as `lexicon_sentiment(...,
word_boundary=True)`, with `(?<!\w)` / `(?!\w)` regex
lookarounds, so a hyphen, space, punctuation mark or string
edge counts as a boundary but a letter, digit or underscore
does not. The default stays substring, so the 13.3 and 14.2
sections in `docs/personas-team-eval-results.json` remain the
historical record under the convention they were computed
with; the new `round_15_3` section reports the re-score.
The rule is proven on synthetic headlines first
(`tests/test_headlines_word_boundary_15_3.py`): "rise" does
not match inside "sunrise", "record" does not match inside
"recording", "growth" does not match inside "outgrowth",
while a bare "record", a sentence-initial "Record" and a
hyphen-adjacent word do match. The real titles are the
application, never the test.

Re-score of the 14.2 titles (old substring vs new
word-boundary, computed by the scorer in both modes):

| Filer | Substring score | Word-boundary score | What changed |
|---|---|---|---|
| AAPL | 1.0 (record) | None (0 counted) | "record" was inside "records" — the whole 1.0 was the artefact |
| ASML | None (0 counted) | None (0 counted) | no change |
| SAP | 1.0 (profit, rise, outstanding) | 1.0 (profit, outstanding) | "rise" inside "Enterprise" drops; the other two words are whole words |

Non-None count: 2 of 3 under the substring convention, 1 of
3 under whole words. The verdict change, stated plainly: the
14.2 WIN (2 of 3) becomes 1 of 3 under the corrected rule —
the AAPL point was entirely the "records" artefact, and the
SAP point survives on two genuine whole-word matches. The
14.2 section above stays as the historical record; the 15.3
verdict IS the method correction itself, reported in
`docs/personas-team-eval-results.json` under `round_15_3`,
not folded into the exit code.

The 13.3 filing-item headlines were re-run under the new
rule and are still None on all three filers (AAPL 2
headlines, ASML and SAP none in-window, 0 counted words in
both modes) — verified, not assumed — so the 13.3 verdict
stays NO EDGE. The 15.2 multi-quarter re-score was filled in at rebase time (this branch was built before 15.2 merged, so the fixture did not exist at build time; the merge-phase rebase re-ran the eval): across the 20 titles, non-None falls from 8 of 20 under the substring convention to 4 of 20 under whole words — AAPL 4/4 -> 0/4 (every "record" was inside "records"), SAP 4/4 -> 4/4, ASML, Toyota and Microsoft 0/4 in both modes. Nothing about the 15.2 set is invented here.

## Round 16.1: sentiment that reads a bare reported figure

Protocol §16.1 (pre-registered in `docs/round-16-protocol.md`
before any implementation). The 15.3 lexicon still cannot see
numbers: ASML's titles report a figure every quarter and score
None, and Microsoft's clean one-line headlines score None. The
rule below is written structurally — from what counts as a
figure and what counts as direction — and is proven on
synthetic headlines BEFORE it is run on the frozen 20-title
fixture. No word is added to the lexicon. A bare figure with
no direction evidence stays None: magnitude alone is never a
score.

The rule, fixed in the protocol and mechanical, implemented
in `toolkit/figure_sentiment.py` (stdlib only): a figure is a
currency token (€/$/¥ or EUR/USD/JPY) + a number (commas and
decimals allowed) + an optional magnitude word (billion,
million, trillion), attached to the NEAREST metric noun from
the fixed vocabulary {sales, revenue, income, profit, backlog,
earnings, EPS, margin} within 4 tokens on either side; a
figure with no metric noun in the window is unattributed and
ignored. Direction, in priority order: (a) a same-title
explicit change — a percentage token with a direction word
from {up, down, rise, fall, increase, decrease, grew,
declined, higher, lower} within 3 tokens; (b) a sequential
comparison — same filer, same metric, same period type,
previous quarter's title in the frozen fixture, values
normalised to a common unit (billion = 1000 x million).
Quarterly means the title contains a "Q{1-4} YYYY" token;
full-year means a bare "in YYYY" year with no quarter token;
the two period types are never compared. The comparison uses
the FIRST attached figure in title order. The lexicon is
UNCHANGED. The rule is proven on synthetic headlines first
(`tests/test_figure_sentiment_16_1.py`): same-title change up
and down, sequential rise and fall, full-year vs quarterly
non-comparison, equal values -> None, a guidance-range figure
("expected to be between $12 billion and $13 billion") not
taken as the reported figure, a figure with no nearby metric
noun ignored, unit normalisation across million/billion, and
the 4-token window boundary. The real titles are the
application, never the test.

Per-title old (lexicon, word-boundary 15.3) vs new (figure)
scores, computed by the scorers — the full table, with
figures, spans and evidence, is in
`docs/personas-team-eval-results.json` under `round_16_1`:

| Filer | Quarter | Lexicon (15.3) | Figure (16.1) | Channel |
|---|---|---|---|---|
| AAPL | Q3 2026 | None | None | — |
| AAPL | Q2 2026 | None | None | — |
| AAPL | Q1 2026 | None | None | — |
| AAPL | Q4 2025 | None | None | — |
| ASML | Q3 2026 | None | +1.0 | sequential (sales €11.7bn vs €9.3bn) |
| ASML | Q2 2026 | None | +1.0 | sequential (sales €9.3bn vs €8.8bn) |
| ASML | Q1 2026 | None | None | previous quarter is full-year, never compared |
| ASML | Q4 2025 | None | None | no previous quarter; no stated change |
| SAP | Q3 2026 | 1.0 | +1.0 | same-title change ("up 28%") |
| SAP | Q2 2026 | 1.0 | +1.0 | same-title change ("up 27%") |
| SAP | Q1 2026 | 1.0 | +1.0 | same-title change ("up 20%") |
| SAP | Q4 2025 | 1.0 | +1.0 | same-title change ("up 22%"), no figure attached |
| TM | Q3 2026 | None | None | — |
| TM | Q2 2026 | None | None | — |
| TM | Q1 2026 | None | None | — |
| TM | Q4 2025 | None | None | — |
| MSFT | Q3 2026 | None | None | — |
| MSFT | Q2 2026 | None | None | — |
| MSFT | Q1 2026 | None | None | — |
| MSFT | Q4 2025 | None | None | — |

Win condition (§16.1): the figure rule scores non-None on at
least 2 of the 16 titles that are None under the 15.3
word-boundary re-score. It reads exactly 2 — ASML Q2 and Q3
2026, both on the sequential sales comparison — so the verdict
is WIN, at the threshold, not above it. Combined (EITHER
component non-None), 6 of 20 titles read: AAPL 0/4, ASML 2/4,
SAP 4/4, TM 0/4, MSFT 0/4. The 15.3 sections stay as the
historical record; the verdict is reported in
`docs/personas-team-eval-results.json` under `round_16_1`,
not folded into the exit code.

Two mechanical outcomes are recorded plainly because a later
reader will trip over them. First, in the ASML Q3 2026 title
the €45 billion guidance figure attaches to "margin" under
the nearest-noun rule (4 tokens away) while the €44 billion
figure is unattributed (5 tokens from "sales"); neither is
used — the comparison uses the FIRST attached figure, the
reported €11.7 billion sales — but the attachment is what the
rule as written produces, and it is carried in the eval
output rather than silently dropped. Second, channel (a) is
defined in the protocol on the percentage + direction word
alone, with no attached-figure requirement, so SAP Q4 2025
scores +1.0 on "backlog up 22%" although it carries no
currency figure at all; its evidence (percentage token,
direction word, spans) is recorded on the score. Both are
candidates for a future-round rule refinement, not silent
fixes here — the protocol forbids tuning the rule to the
fixture.

What still does not read: AAPL's titles carry no currency
figure and no percentage change, Toyota's titles are header
blobs with neither, and Microsoft's one-line headlines carry
neither — 12 of 20 titles stay None under both components.
The figure rule reads levels and stated changes only; it has
no negation handling (the figure-direction tokens are NOT
negated — that is Round 16.2's job, and the gap is recorded
in `docs/round-16-protocol.md` §16.2).
## Round 16.2: negation handling for the sentiment scorer

Protocol §16.2 (pre-registered in `docs/round-16-protocol.md`
before any implementation). The lexicon scorer counted a
word wherever it appeared, with no regard for negation: "no
growth", "profit did not rise", "never a record quarter"
would all score as if the positive word stood alone. The
rule, fixed in the protocol and mechanical: negation is
handled inside `toolkit/headlines.py` as a new optional
parameter, `lexicon_sentiment(..., negation=True)`, default
off, so the 13.3/14.2/15.3 sections remain the historical
record. The negation tokens are the FIXED list {not, no,
never, without, fails, failed, did not, does not, do not,
cannot, unable, misses, missed}, matched as whole words
(multi-word tokens as phrases, longest phrase first so
"did not" counts once and is not also counted as a bare
"not"), case-insensitive for English. A lexicon match is
negated when a negation token occurs within 3 words BEFORE
the matched word in the same title — the negation token's
last word is one of the three words immediately preceding
the matched word (word-distance 1..3, i.e. 0..2 words
strictly between). A match before the negation token is
unaffected. A negated match FLIPS polarity — a positive word
counts as a negative hit, a negative word as a positive hit
— and is reported separately in the item record as
`negated_words`, so the flip is auditable per title. Two
negation tokens inside the window cancel: the match is NOT
flipped (the count in the window must be odd). A flip moves
a hit from one side to the other; the total counted words
do not change. The lexicon is UNCHANGED (no word added,
removed or changed). The rule is proven on synthetic
headlines first (`tests/test_headlines_negation_16_2.py`):
"no growth", "did not achieve growth", "never record
revenue" and "profit without growth" flip their positives;
"no loss", "did not fall" and "never weak" flip their
negatives; a negation more than 3 words before the match
does not flip (and the boundary is pinned: 3 words before
flips, 4 does not); "not without growth" does not flip
(double negation cancels); a match before the negation
token is unaffected; whole-word matching only ("not" inside
"knot" is not a negation). The real titles are the
application, never the test.

Re-score of the 14.2 titles (old word-boundary, the 15.3
record, vs new word-boundary + negation, computed by the
scorer in both modes):

| Filer | Word-boundary score | Negation score | What changed |
|---|---|---|---|
| AAPL | None (0 counted) | None (0 counted) | no change |
| ASML | None (0 counted) | None (0 counted) | no change |
| SAP | 1.0 (profit, outstanding) | 1.0 (profit, outstanding) | no change |

Non-None count: 1 of 3 in both modes, 0 titles affected.
The 15.2 multi-quarter re-score is the same story across
all 20 titles: non-None 4 of 20 in both modes (SAP 4/4,
AAPL, ASML, Toyota and Microsoft 0/4), 0 titles affected.
The 13.3 filing-item headlines were re-run under the new
rule and are still None on all three filers (AAPL 2
headlines, ASML and SAP none in-window, 0 counted words in
both modes) — verified, not assumed — so the 13.3 verdict
stays NO EDGE. The honest outcome, stated plainly: NO
CHANGE — no title in the frozen fixtures contains a
negation token (0 titles affected out of 23). That is the
published result, not a failure to find one: the protocol
pre-registered exactly this possibility, and the method is
proven on the synthetic headlines where negation does
occur. The 15.3 section above stays as the historical
record; the 16.2 verdict IS the method itself, reported in
`docs/personas-team-eval-results.json` under `round_16_2`,
not folded into the exit code. Negation applies to lexicon
matches only; the figure-direction tokens of 16.1 are NOT
negated in this round — recorded as a future gap.
## Round 16.3: guidance for Toyota — the column-oriented supplementary table — WIN

Protocol §16.3 (pre-registered in `docs/round-16-protocol.md`
before any implementation). The 15.1 table reader parses
exactly one section shape: the row-wise "Forecast of
Consolidated Results" table (Table A), where the "Full-year"
row carries (value, %change) pairs. The same frozen Toyota
exhibit carries a second, differently-shaped table: the
supplementary material table (Table B), which is
COLUMN-oriented — columns are periods (FY2026 1Q/2Q/First
Half/3Q/4Q/12 months; FY2027 1Q/2Q/First Half/Forecast 12
months) and rows are metrics. This PR generalises the reader
structurally — orientation as a parameter — via the
parameterised entry point `toolkit.table_guidance.parse_table(text, shape)`,
where `"table_a"` is the 15.1 rule, UNCHANGED (its
regression tests pass), and `"table_b"` is the new rule.
Full results in `docs/personas-team-eval-results.json` under
`round_16_3`; the eval script still exits 0 on the
11.1/11.2/12.2 win rule — the 16.3 verdict does not change
the exit code.

### The Table B rule (proven on synthetics before Toyota)

`toolkit/table_guidance.py` (stdlib only) reads Table B from
its layout, never its values: the section regex
`Supplemental Material for Financial Results for FY(\d{4})`
(the captured year is the horizon, FY2027) to the next
"Table of Contents" marker; the column-header area (between
the table header and the first metric row) must contain the
token "Forecast"; the two fixed metric rows, "Sales Revenues
(billions of yen)" and "Operating Income (billions of yen)",
each occurring exactly once in the region — a duplicated
label refuses the whole table (the same ambiguity guard as
Table A), a missing row is UNKNOWN for that metric; the
forecast value is the LAST numeric token in the row segment
(the final, Forecast 12 months, column), and a row with
fewer than 2 numbers is UNKNOWN for that metric; units come
from the label's parenthetical via the fixed map
("(billions of yen)" -> "JPY billion", "(millions of yen)"
-> "JPY million", bare "(yen)" -> "JPY"); every figure
carries the span of its value token, `"source": "table"` and
`"table": "table_b"`. All other rows (FX rates, geographic
and business-segment sub-rows, the operating-income ratio
row) are NOT parsed this round — out of scope, recorded in
the protocol.

Two readings in the rule are documented, not hidden. First,
the label stem ("Sales Revenues", "Operating Income") is the
fixed part of each metric label; the parenthetical is read
from the table via the fixed units map — the map lists
"(millions of yen)" and bare "(yen)" as well as "(billions
of yen)", and the synthetic-first list requires a "millions
of yen" table, so a reader matching only the literal
"(billions of yen)" string could never parse it and the map
would be unreachable. A figure's `metric` is the full label
as it occurs in the exhibit. Second, "locate the
supplementary table" is read structurally: the section regex
also matches the contents-page reference ("Supplemental
Material for Financial Results for FY2027 First Half -1-
Table of Contents", whose region to the next marker is 70
characters with no metric row) and the other supplementary
pages (vehicle production; R&D and depreciation), none of
which carries either fixed metric label — so the reader
takes the first match whose region contains at least one of
the two fixed labels. The scan never inspects a value; the
literal first-match reading would select a contents-page
line, which is not a table.

The reader was proven on synthetic column-oriented tables
before the Toyota fixture was run through it — a different
fiscal year (FY2030) with different figures, a "millions of
yen" unit table (units recorded as "JPY million", never
hardcoded to "billions"), a table with one metric row missing
(that metric UNKNOWN, the other still parses), a row with a
single number (that metric UNKNOWN), a table with a
duplicated label (whole table UNKNOWN), a table with no
"Forecast" token (whole table UNKNOWN), text with no
supplementary table at all, and text where the section regex
first matches a contents-page reference and a
vehicle-production page before the real table (the locator
skips both).

### The Toyota result

The frozen 14.3 fixture (unchanged: 47,138 chars, exhibit
99.2 of the 2026-11-05 6-K) now yields **2 Table B figures,
both with spans, both `"source": "table"`, `"table": "table_b"`**,
horizon FY2027:

| Metric | Value | Unit |
|---|---|---|
| Sales Revenues (billions of yen) | 53,500.0 | JPY billion |
| Operating Income (billions of yen) | 3,900.0 | JPY billion |

Both pre-registered cross-checks pass: (a) Table B
sales-revenues forecast 53,500.0 x 1000 equals the Table A
sales-revenues value 53,500,000 (JPY million); (b) Table B
operating-income forecast 3,900.0 x 1000 equals the Table A
operating-income value 3,900,000 (JPY million). No rule was
tuned to force agreement — the cross-checks were fixed in
the protocol before the reader was written, and a mismatch
would have been published as a failure. The 15.1 cross-check
(b) helper still returns the same sales figure the Table B
parse now produces (53,500.0), and the Table A reader still
grounds the same 5 figures with the same values and units.
`guidance_for_record` is unchanged — it still falls back to
the Table A reader when the prose parser returns no figures;
Table B figures are reported alongside Table A in the eval's
`round_16_3` section, not merged into the fallback.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — guidance alone never sources a section or sets
a stance — and the 13.3, 14.2, 14.3, 15.1, 15.2 and 15.3
verdicts are unchanged (the 15.1 cross-checks still pass).
The only changes in the eval output are the new `round_16_3`
section and the frozen 14.3 fixture, which is byte-unchanged.

### What still keeps this from being the most advanced, and why

Guidance now reaches Toyota from two tables that agree, but
both tables are one filer and one exhibit: the SAP and ASML
exhibits in the frozen 13.3 fixture state their outlooks as
prose, not tables, so no second filer has a forecast table
in the frozen fixtures — a second filer's table is a future
round. Table B still parses only its two fixed rows; the FX
rates, geographic and business-segment sub-rows and the
operating-income ratio row in the same table are unparsed,
and the reader has no revision history and no comparison
against the prior forecast. The sentiment gaps from 15.3
stand unchanged — the lexicon still cannot see numbers
(16.1) and has no negation handling (16.2) — those are the
parallel Round 16 PRs, not this one.

## Round 17.1: unified sentiment rule — direction, negation and magnitude in one rule — WIN

Protocol §17.1 (pre-registered in `docs/round-17-protocol.md`
before any implementation). The sentiment read was three
components that never met: the lexicon flips on negation
(16.2) but a figure-direction token did not — "sales did not
rise 5%" would still read as a rise via the direction word;
the figure rule had no magnitude — a 0.5% move and a 28% move
scored the same ±1.0; and the nearest-noun rule misattributed
a guidance-range figure (ASML Q3 2026: €45bn attached to
"margin"). The unified rule, fixed in the protocol and
mechanical, in `toolkit/figure_sentiment.py` plus one thin
public helper in `toolkit/headlines.py`:

1. Range/guidance guard. A figure is a RANGE figure when it
occurs inside a guidance-range construction: the word
"between" followed within 12 tokens by TWO currency figures
joined by "and" or "to" — both figures are range figures.
Range figures are EXCLUDED from attachment entirely
(recorded separately in `range_figures`, with spans); they
never attach to a metric and never enter the first-figure
choice for the sequential comparison. A "between" with only
one currency figure in range, or two figures not joined by
"and"/"to", is NOT a range construction — the figures attach
normally. The guard runs BEFORE attachment.
2. Direction evidence, in priority order: (a) same-title
explicit change — a percentage token with a direction word
from the FIXED list {up, down, rise, fall, fell, increase,
decrease, grew, declined, higher, lower} within 3 tokens;
the direction word's sign is the evidence — FLIPPED when the
16.2 negation machinery says the direction word is negated
(`toolkit.headlines.direction_word_negated`, the exact 16.2
rule: an odd number of negation tokens from the FIXED 16.2
list ending within 3 words before it; two cancel). The
negation evidence (negated or not, the tokens found) is
recorded on the score. (b) Sequential comparison — UNCHANGED
from 16.1; negation never applies to a numeric comparison.
3. Magnitude. Every direction evidence carries a relative
change: channel (a) — the percentage value itself; channel
(b) — |current − previous| / previous × 100. When the
previous value is 0, the magnitude is "undefined" and the
score still follows the sign. Fixed bands (structural
thresholds, not derived from the fixture): |Δ| < 1% → noise
→ the evidence is NO direction (score None); 1% ≤ |Δ| < 5%
→ "small"; 5% ≤ |Δ| < 15% → "medium"; |Δ| ≥ 15% → "large".
The score stays ±1.0 when direction exists — magnitude is a
reported band, never a score weight. A bare figure with no
direction evidence stays None: magnitude alone is never a
score. The lexicon is UNCHANGED.

The rule is proven on synthetic headlines first
(`tests/test_unified_sentiment_17_1.py`): negated direction
words ("sales did not rise 5%" → −1.0, "sales never fell 3%"
→ +1.0, double negation no flip, negation outside the 3-word
window no flip, direction word before the negation token no
flip); range figures ("expected to be between €44 billion
and €45 billion" — both range, neither attaches; a reported
figure before a range still attaches and still compares;
"between" with one figure only — attaches normally; two
figures not joined by "and"/"to" — not a range); magnitude
bands (0.5% → None; 1.0% → small; 4.9% → small; 5.0% →
medium; 15.0% → large; 15.1% → large; negative mirrors;
previous value 0 → magnitude "undefined", sign kept). The
frozen fixture was run only after the synthetic suite passed.

Two protocol-text notes, recorded plainly rather than
silently resolved. First, the §17.1 direction-word list as
printed omits "fell", but the protocol's own fixed-semantics
example requires it ("sales never fell 5%" scores +1.0, and
§17.1 rule 6 repeats "sales never fell 3%" → +1.0) — so the
implementation adds "fell" (−1) to the fixed list; no fixture
title contains "fell", so this is not fixture tuning. Second,
the task summary for this PR lists "15.0% → medium", but the
pre-registered protocol §17.1 rule 4 states the bands as
5% ≤ |Δ| < 15% → "medium" and |Δ| ≥ 15% → "large" — under
those inequalities 15.0% is "large", and the protocol (not
the summary) fixes the rule, so 15.0% asserts "large" in the
tests. No fixture title sits at exactly 15.0%, so the
discrepancy touches no fixture outcome. One
implementation-defined combination (the protocol does not
specify it): a sub-1% channel (a) percentage yields no
direction from (a) and the title falls through to channel (b)
like any title with no (a) evidence; no fixture title is
affected (every fixture direction is ≥5%).

Per-title old (figure, 16.1) vs new (unified figure, 17.1)
scores, computed by the scorers — the full table, with
figures, range figures, spans, evidence and magnitude bands,
is in `docs/personas-team-eval-results.json` under
`round_17_1`:

| Filer | Quarter | Figure (16.1) | Figure (17.1) | Channel | Magnitude | Relative change |
|---|---|---|---|---|---|---|
| AAPL | Q3 2026 | None | None | — | — | — |
| AAPL | Q2 2026 | None | None | — | — | — |
| AAPL | Q1 2026 | None | None | — | — | — |
| AAPL | Q4 2025 | None | None | — | — | — |
| ASML | Q3 2026 | +1.0 | +1.0 | sequential (sales €11.7bn vs €9.3bn) | large | 25.8% |
| ASML | Q2 2026 | +1.0 | +1.0 | sequential (sales €9.3bn vs €8.8bn) | medium | 5.7% |
| ASML | Q1 2026 | None | None | — | — | — |
| ASML | Q4 2025 | None | None | — | — | — |
| SAP | Q3 2026 | +1.0 | +1.0 | same-title change ("up 28%") | large | 28.0% |
| SAP | Q2 2026 | +1.0 | +1.0 | same-title change ("up 27%") | large | 27.0% |
| SAP | Q1 2026 | +1.0 | +1.0 | same-title change ("up 20%") | large | 20.0% |
| SAP | Q4 2025 | +1.0 | +1.0 | same-title change ("up 22%"), no figure attached | large | 22.0% |
| TM | Q3 2026 | None | None | — | — | — |
| TM | Q2 2026 | None | None | — | — | — |
| TM | Q1 2026 | None | None | — | — | — |
| TM | Q4 2025 | None | None | — | — | — |
| MSFT | Q3 2026 | None | None | — | — | — |
| MSFT | Q2 2026 | None | None | — | — | — |
| MSFT | Q1 2026 | None | None | — | — | — |
| MSFT | Q4 2025 | None | None | — | — | — |

Win condition (§17.1): (i) the unified rule reads the same 6
of 20 titles with the same signs as the 16.1 combined read —
0 sign changes; (ii) magnitude bands recorded on all 6 scored
titles (5 large, 1 medium); (iii) the ASML Q3 2026 €44bn/€45bn
figures recorded as range figures attached to NO metric (the
16.1 "€45bn attaches to margin" outcome is superseded by the
range guard — see the note below); (iv) negation of
figure-direction proven on synthetic headlines. The verdict is
WIN. No fixture title negates its direction word — the frozen
feed contains no negation to handle, the same honest outcome
as 16.2. The 16.1 and 16.2 sections stay as the historical
record; the verdict is reported in
`docs/personas-team-eval-results.json` under `round_17_1`,
not folded into the exit code.

Note on the 16.1 section: the eval recomputes every section
from the same unified scorer each run, so the 16.1 section's
figure lists now reflect the range guard (ASML Q3 2026 shows
attached metrics sales + income only, and the €44bn/€45bn
figures sit in the 17.1 section's `range_figures`, not in the
16.1 `unattributed_figures`); its scores, counts and verdict
are unchanged — 6 of 20 combined non-None, WIN. The 16.1
model-card text above still describes what the 16.1 rule
produced at the time; the 17.1 rule supersedes the attachment,
not the score.

What still does not read: the same 12 of 20 titles stay None
under both components — AAPL's titles carry no currency
figure and no percentage change, Toyota's are header blobs,
Microsoft's one-line headlines carry neither. The unified
rule reads figures where direction evidence exists; these
titles carry none. Widening the feed itself is Round 17.3's
job.
## Round 17.2: guidance for Toyota — Table B sub-rows, more parent rows, FX rates — WIN

Protocol §17.2 (pre-registered in `docs/round-17-protocol.md`
before any implementation). The 16.3 reader parses exactly
two rows of the supplementary table (Table B) in the frozen
Toyota exhibit. The same table region carries more: three
more parent rows with forecasts, geographic and
business-segment sub-rows under Sales Revenues and under
Operating Income, and FX-rate rows with "as premise"
forecast assumptions. This PR parses them structurally — the
same row machinery as 16.3, scoped by parent section — via
a third shape of the parameterised entry point,
`toolkit.table_guidance.parse_table(text, "table_b_subrows")`
(`parse_supplementary_table_extended`). The 16.3 reader is
UNCHANGED: `parse_supplementary_table` still returns exactly
its two rows (its regression tests pass), the Table A rule is
unchanged, and `guidance_for_record` is untouched — the new
rows are reported in the eval's new `round_17_2` section
alongside Table A and Table B, not merged into the fallback.
Full results in `docs/personas-team-eval-results.json` under
`round_17_2`; the eval script still exits 0 on the
11.1/11.2/12.2 win rule — the 17.2 verdict does not change
the exit code.

### The extended rule (proven on synthetics before Toyota)

`toolkit/table_guidance.py` (stdlib only) reads from the
FIRST table region only — the "Supplemental Material for
Financial Results for FY2027" match whose region contains a
fixed label, i.e. Supplemental 1; Supplemental 2 is a
separate match and is NOT parsed this round. The three
additional parent rows — "Share of Profit (Loss) of
Investments Accounted for Using the Equity Method (billions
of yen)", "Income before Income Taxes (billions of yen)",
"Net Income Attributable to Toyota Motor Corporation
(billions of yen)" — parse under the same rule as 16.3:
each label exactly once in the region (else that metric
UNKNOWN; more than once refuses the whole table), forecast
the LAST numeric token in the row segment, fewer than 2
numbers UNKNOWN, units from the parenthetical via the fixed
map. Sub-rows parse within a parent metric's block (text
from the end of the parent's row to the start of the next
parent label): the "Geographic Information" and "Business
Segment" headers delimit sub-groups; the fixed labels
(geography: Japan, North America, Europe, Asia, Other,
Elimination; segment: Automotive, Financial Services, All
Other, Elimination) are matched as whole-word phrases at
the start of a row segment, longest-first so "All Other"
wins over "Other"; each label exactly once WITHIN its
sub-group (else that sub-row UNKNOWN). A sub-row with 10
numbers carries a forecast (last token); a sub-row with 9
numbers has NO forecast column — its last token is the
first-half actual and the forecast is recorded UNKNOWN,
never guessed. A leading "-" is a negative value. The FX
rows — "Yen to US Dollar Rate" and "Yen to Euro Rate", each
exactly once in the region — parse as the plain numbers
following the label, with the forecast assumption the number
after the literal token "as premise:" when present (else
forecast UNKNOWN); units are none, recorded as `"unit":
"rate"`. Every figure carries the span of its value token,
`"source": "table"` and `"table": "table_b"`; sub-rows
additionally carry `"parent"` (the parent metric) and
`"group"` ("geographic" | "segment"). Ratio rows, the
"Number of Employees" row, dividend rows and
share-repurchase rows are NOT parsed this round.

The reader was proven on synthetic Supplemental-1-shaped
tables before the Toyota fixture was run through it — all
five parent rows, both sub-groups, FX rows with and without
"as premise:", a 10-number sub-row (forecast parses) beside
9-number sub-rows (forecast UNKNOWN), a duplicated sub-row
label within a sub-group (that sub-row UNKNOWN, the others
and the same label in the other parent's block unaffected),
a missing parent row (that metric UNKNOWN), a sub-row label
occurring in two different parents' blocks (each scoped
correctly, with its own values), and a duplicated parent
label (whole table refused).

### The Toyota result

The frozen 14.3 fixture (unchanged: 47,138 chars, exhibit
99.2 of the 2026-11-05 6-K) now yields **5 Table B parent
figures, all with spans, all `"source": "table"`,
`"table": "table_b"`**, horizon FY2027:

| Metric | Value | Unit |
|---|---|---|
| Sales Revenues (billions of yen) | 53,500.0 | JPY billion |
| Operating Income (billions of yen) | 3,900.0 | JPY billion |
| Share of Profit (Loss) of Investments Accounted for Using the Equity Method (billions of yen) | 600.0 | JPY billion |
| Income before Income Taxes (billions of yen) | 4,960.0 | JPY billion |
| Net Income Attributable to Toyota Motor Corporation (billions of yen) | 3,570.0 | JPY billion |

**All 20 sub-rows parse** (6 geographic + 4 segment under
each of Sales Revenues and Operating Income; the other
three parents carry no sub-group headers, so no sub-rows).
Every fixture sub-row has 9 numbers — no forecast column —
so every sub-row forecast is UNKNOWN, never guessed; the
9 period values parse with spans, including negatives
(Operating Income, North America: -21.1, -46.7, -67.8,
162.8, -287.5, -192.5, 185.4, -19.2, 166.1). **Both FX rows
parse with their premise values**: Yen to US Dollar Rate
145, 147, 146, 154, 157, 151, 160, 159, 159, premise
forecast 157; Yen to Euro Rate 164, 172, 168, 179, 184,
175, 185, 183, 184, premise forecast 182.

All six pre-registered cross-checks pass: (a) Table B
income-before-income-taxes forecast 4,960.0 x 1000 equals
the Table A value 4,960,000 (JPY million); (b) Table B
net-income forecast 3,570.0 x 1000 equals the Table A value
3,570,000 (JPY million); (c) geographic sub-rows +
Elimination sum to the parent total within ±1.0 billion yen
on all 9 period columns, for both parents (largest absolute
column mismatch 0.3 for Sales Revenues, 0.3 for Operating
Income); (d) the same for business-segment sub-rows +
Elimination (largest absolute mismatch 0.1 for Sales
Revenues, 0.2 for Operating Income). The remaining
differences are rounding: each value is rounded to one
decimal. No rule was tuned to force agreement — the
cross-checks were fixed in the protocol before the reader
was written, and a mismatch would have been published as a
failure. Share of Profit has no Table A counterpart and is
reported without a cross-check. The 16.3 two-row result is
unchanged, and the Table A reader still grounds the same 5
figures with the same values and units.
## Round 17.3: wider headline feed — two more quarters, five filers — WIN

Protocol §17.3 (pre-registered in
`docs/round-17-protocol.md` before any implementation). 12
of 20 titles stay None under both sentiment components —
AAPL's titles carry no currency figure and no percentage
change, Toyota's are header blobs, Microsoft's one-line
headlines carry neither — and no new reading rule can
honestly reach them: the 17.1 rule reads figures where
direction evidence exists, and these titles carry none. The
feed itself is the gap: four quarters per filer is a thin
sample for a sentiment read. This PR widens the feed
STRUCTURALLY — two earlier quarters, same five filers,
same extraction rule — and re-scores all 30 titles under
every component. The new script is
`scripts/fetch_exhibit_titles_17_3.py` (same selection and
earnings test as `scripts/fetch_exhibit_titles_multi.py`,
§15.2, from the COMMITTED submissions recordings, never a
fresh list); the new fixture is
`examples/exhibit-titles-2026-12-07.json` (30 titles); the
20-title fixture stays FROZEN and is copied verbatim into
the new fixture. Full results in
`docs/personas-team-eval-results.json` under `round_17_3`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule
— the 17.3 verdict does not change the exit code.

### The fetch — 10 of 10 new cells extracted

All 10 new (filer, quarter) cells extracted, meeting the
protocol win condition (at least 8 of 10):

| Filer | Q3 2025 | Q2 2025 |
|---|---|---|
| AAPL | 2025-10-30 | 2025-07-31 |
| ASML | 2025-10-15 | 2025-07-16 |
| SAP | 2025-10-27 | 2025-07-25 |
| TM | 2025-11-05 | 2025-08-07 |
| MSFT | 2025-10-29 | 2025-07-30 |

No quarter is UNKNOWN, so no substitution was needed and
none was made. The EDGAR contact email went into the SEC
User-Agent only and appears in no file (the test
`test_no_email_addresses_in_new_fixture` pins this).

### A bug the wider feed exposed — and the correction

The first 17.3 run extracted only 8/10: both SAP cells came
back UNKNOWN for the reason "no 6-K with a press-release
exhibit found". That reason was false. The 15.2 script as
committed cannot select ANY SAP filing: its `_fetch_quarter`
pre-check calls the SAP filing_text earnings test with no
filing text, which always fails, so every SAP candidate is
skipped before discovery. Proved live 2026-12-07: the 15.2
script returns UNKNOWN for SAP Q3 2026, although the frozen
20-title fixture carries an extracted SAP Q3 2026 title,
and the 2025-10-27 6-K furnishes a Quarterly Statement
with exhibit 99.1 `tm2529346d1_ex99-1.htm`. The 17.3 script
reuses the 15.2 helpers unchanged but applies the
recording-only pre-check only to the primary_document kind
(ASML); the SAP filing-text test runs in `_discover_exhibit`,
where its input exists. After the correction the run
extracted 10/10. The 15.2 script itself is left untouched
(frozen round); the bug, the proof and the fix are recorded
in the fetch script's docstring, in the eval's `round_17_3`
section (`fetch_correction_15_2_sap`), and in
`tests/test_wider_feed_17_3.py` (mocked-network tests pin
both the correction and the UNKNOWN recording). The
selection and earnings test themselves are unchanged — the
SAP test still requires the filing to furnish a Quarterly
Statement; only its call site was corrected, so it now runs
where its input exists.

### The re-score — combined non-None 6/20 -> 10/30

Every title in the 30-title fixture is scored under all
three components — lexicon word-boundary (15.3), lexicon +
negation (16.2), figure (unified rule 17.1). The unified
re-score happened at rebase time, after 17.1 landed: the
figure scores in this section ARE the 17.1 unified rule,
and the eval's `round_17_3.unified_rule_17_1` record
carries the per-filer old (16.1, frozen branch record)
vs new (17.1, this run) counts — 0 sign changes. The
protocol states no expected new rate; the feed produces
what it produces:

| Filer | Combined old (20-title) | Combined new (30-title) |
|---|---|---|
| AAPL | 0/4 | 0/6 |
| ASML | 2/4 | 4/6 |
| SAP | 4/4 | 6/6 |
| TM | 0/4 | 0/6 |
| MSFT | 0/4 | 0/6 |
| **Total** | **6/20** | **10/30** |

Unified re-score of the figure component (16.1 vs 17.1,
same 30 titles):

| Filer | Figure old (16.1) | Figure new (17.1 unified) |
|---|---|---|
| AAPL | 0/6 | 0/6 |
| ASML | 3/6 | 3/6 |
| SAP | 6/6 | 6/6 |
| TM | 0/6 | 0/6 |
| MSFT | 0/6 | 0/6 |
| **Total** | **9/30** | **9/30** |

Component totals on the 30 titles: lexicon word-boundary
8/30 non-None (SAP 6, ASML Q3/Q2 2025 2 — "growth of
around 15%"); lexicon + negation 8/30, 0 titles affected
(no title contains a negation token — the same NO CHANGE
story as 16.2); figure unified 17.1 9/30 (ASML 3, SAP 6 — all six
SAP titles read via the same-title percentage channel).
The two new ASML quarters are the only movement: Q3 2025
reads on both components and Q2 2025 on the lexicon. One
title where the components disagree, published plainly:
ASML Q3 2025 reads +1.0 on the lexicon ("growth of around
15%") but −1.0 on the figure rule (sequential: €7.5bn total
net sales vs €7.7bn in Q2 2025); combined counts it as
read, and neither component is tuned to agree. AAPL, TM
and MSFT stay unread on all six quarters: the wider feed
adds titles, not direction evidence, for them.

### README delta-chain reconciliation (17.3)

The cumulative "+ N new" chain in the README summed 40 tests
short of the header (1,579 vs 1,619 collected at the 16.3
merge; pre-existing since 13.2). Reconciled from git-counted
test numbers 2026-12-07: for every merge from Round 10.2
through 16.3, the number of `def test_` functions added in
the merge diff (minus any removed) equals the chain entry
exactly — 10.2: 16, 10.3: 12, 11.1: 15, 11.2: 18, 11.3: 25
(chain: 23 for 11.3 plus 2 for the CRLF fix inside the same
PR #73 merge), 12.1: 23, 12.2: 18 net (19 added, 1 removed),
12.3: 13, 13.1: 17, 13.2: 19, 13.3: 26, 14.1: 8, 14.2: 17,
14.3: 17, 15.1: 18 net (21 added, 3 removed), 15.2: 20,
15.3: 9, 16.1: 24, 16.2: 16, 16.3: 17. The collected totals
confirm the same story once two stale READMEs are accounted
for: the tree at the PR #67 merge collects 1,271 tests
(README said 1,270) and at the 10.3 merge's parent 1,299
(README said 1,298). So NO entry from 10.2 onward was
changed — the whole 40-test gap sits before PR #67, where
this repo has no git history at all (the PR #67 merge commit
`add11dc` is a root commit), so no earlier entry can be
verified from git and none was corrected. The gap is recorded
here, not hidden: chain 1,579 + 40 unverifiable pre-10.2 =
1,619 header. The 17.3 entry (+17) is appended to the chain
and the header is regenerated from the live run.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — guidance alone never sources a section or sets
a stance — and the 13.3, 14.2, 14.3, 15.1, 15.2, 15.3,
16.1, 16.2 and 16.3 verdicts are unchanged. The only
changes in the eval output are the new `round_17_2` section
and the frozen 14.3 fixture, which is byte-unchanged.

### What still keeps this from being the most advanced, and why

Table B is now fully read for its forecast-bearing rows,
but Supplemental 2 in the same exhibit — R&D, depreciation,
capital expenditures, liquid assets, total assets,
shareholders' equity — is still unparsed, and the reader
has no revision history and no comparison against the prior
forecast. Both tables are still one filer and one exhibit:
the SAP and ASML exhibits in the frozen 13.3 fixture state
their outlooks as prose, not tables, so no second filer has
a forecast table in the frozen fixtures — a second filer's
table is a future round. The sentiment gaps from 15.3 stand
unchanged — the lexicon still cannot see numbers (16.1) and
has no negation handling (16.2) — those are the parallel
Round 16 PRs, and the unified sentiment rule is the
parallel Round 17 PR 17.1, not this one.

### What did not change

four filers, and the 13.3, 14.2, 14.3, 15.1, 15.2, 15.3,
16.1, 16.2 and 16.3 verdicts are unchanged. The only
changes in the eval output are the new `round_17_3` section
and the run date. The 20-title fixture is byte-unchanged;
the lexicon is UNCHANGED.

### What still keeps this from being the most advanced, and why

The feed is wider but the read is no deeper: 20 of 30
titles still stay None under both components, and the
three filers that were unread (AAPL, TM, MSFT) are unread
on six quarters, not four — width alone cannot manufacture
direction evidence where a title carries no figure and no
percentage change. The figure scores here are now the
unified rule (17.1), re-scored at merge time: figure 9/30
under both the old 16.1 record and the new unified rule
(0 sign changes), combined 10/30 — and the components can
now contradict each other with no tie-break rule (ASML Q3
2025: lexicon +1.0 vs figure −1.0). And the 15.2 script still carries the SAP
call-site bug in the tree — corrected only in the 17.3
script — so any future re-run of the 15.2 script would
still return UNKNOWN for every SAP quarter.

## Round 18.1: tie-break rule — component disagreement abstains — WIN

Protocol §18.1 (pre-registered in
`docs/round-18-protocol.md` before any implementation). The
sentiment read had two live components — the negation-aware
lexicon (16.2) and the unified figure score (17.1) — but no
rule for what the combined score is when they point
opposite ways: the 17.3 "combined" was only a non-None count
("either component non-None"), so the one disagreement in
the feed stood unresolved in the record. The two components
measure different horizons — the lexicon reads a stated
expectation (ASML Q3 2025: "growth of around 15%" is a
forward-looking full-year expectation vs the prior year),
while the figure rule reads a sequential reported change
(€7.5bn vs €7.7bn in Q2 2025) — so both readings are honest
and choosing one by fiat would manufacture a signal. This
PR resolves the disagreement STRUCTURALLY: the combination
rule (`toolkit.figure_sentiment.combine_scores`, pure,
stdlib-only) is fixed in the protocol and proven on
synthetic headlines BEFORE the frozen 30-title fixture is
run — invented disagreements in BOTH directions, agreements
in both signs, each component alone, both None, and a
negated-lexicon disagreement (lexicon flipped by negation
vs figure). The lexicon is UNCHANGED. The figure rule is
UNCHANGED — only the combination layer changes. The
word-boundary lexicon score (15.3) stays as the historical
record and is NOT part of the pair. Full results in
`docs/personas-team-eval-results.json` under `round_18_1`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule
— the 18.1 verdict does not change the exit code.

### The rule

A title's combined score is defined from the LIVE pair —
the negation-aware lexicon score (`score_lexicon_negation`,
16.2) and the unified figure score (`score_figure`, 17.1):

1. Both components None → combined None.
2. Exactly one component non-None → combined is that
   component's sign.
3. Both non-None and the signs AGREE → combined is that
   sign.
4. Both non-None and the signs DISAGREE → combined None
   (conflict → abstain), recorded with
   `component_disagreement: true`, both component scores,
   both magnitudes, and `combined_reason:
   "component_disagreement"`. The disagreement is preserved
   in the record, not hidden: the information survives, the
   invented sign does not.

### The re-score — combined non-None 10/30 -> 9/30

All 30 titles re-scored old-vs-new (old = 17.3 combined,
new = tie-break combined), per filer. The win condition is
structural: the tie-break changes NO title's combined score
except titles where the two live components disagree in
sign, which abstain with the disagreement recorded. That
condition holds exactly:

| Filer | Combined old (17.3) | Combined new (18.1) | Disagreements | Changed |
|---|---|---|---|---|
| AAPL | 0/6 | 0/6 | 0 | 0 |
| ASML | 4/6 | 3/6 | 1 | 1 |
| SAP | 6/6 | 6/6 | 0 | 0 |
| TM | 0/6 | 0/6 | 0 | 0 |
| MSFT | 0/6 | 0/6 | 0 | 0 |
| **Total** | **10/30** | **9/30** | **1** | **1** |

The single change is the single disagreement, ASML Q3 2025:
lexicon +1.0 ("growth of around 15%") vs figure −1.0
(sequential: €7.5bn total net sales vs €7.7bn in Q2 2025,
small magnitude, −2.6%), combined None with
`component_disagreement: true`, both scores, both
magnitudes, `combined_reason: "component_disagreement"`.
Every agreeing and single-component title keeps its
combined score — 9 of 9. The 20 titles that stay None under
both components are untouched: no new reading rule is
attempted on them this round, and widening the word list to
fit them is forbidden. The 16.1 section's figure lists are
NOT "fixed" back — the range guard (17.1) means ASML Q3
shows sales + income only; that is the 17.1 consequence,
not a regression.

### README delta-chain reconciliation (18.1)

The 18.1 entry (+18) is appended to the chain and the
header is regenerated from the live run. No earlier entry
is changed — the whole 40-test gap sits before PR #67
(root commit, no earlier git history), recorded as
unverifiable (see the 17.3 reconciliation above).
## Round 18.2: guidance for Toyota — Supplemental 2: R&D, depreciation, capex, balance-sheet rows — WIN

Protocol §18.2 (pre-registered in
`docs/round-18-protocol.md` before any implementation). The
16.3/17.2 reader parses Supplemental 1 of the frozen Toyota
exhibit; the same exhibit carries a second table region,
Supplemental 2, still unread. This PR parses it
structurally — the same row machinery as 16.3/17.2, scoped
by region — via a fourth shape of the parameterised entry
point, `toolkit.table_guidance.parse_table(text,
"table_b_supplemental_2")` (`parse_supplemental_2_table`).
The Table A rule, the 16.3 two rows and the 17.2 rows are
UNCHANGED (their regression tests pass), and
`guidance_for_record` is untouched — the new rows are
reported in the eval's new `round_18_2` section alongside
Table A, Table B (Supplemental 1) and the 17.2 rows, not
merged into the fallback. Full results in
`docs/personas-team-eval-results.json` under `round_18_2`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule
— the 18.2 verdict does not change the exit code.

### The Supplemental 2 rule (proven on synthetics before Toyota)

`toolkit/table_guidance.py` (stdlib only) reads the
"Supplemental 2" region — from the "Supplemental 2" marker
to the next "Supplemental \d" marker (Supplemental 3) or
the end of the text — taking the FIRST marker whose region
contains at least one fixed Supplemental-2 label. The
contents-page reference to Supplemental 2 carries no fixed
label and is skipped, the same locator pattern as 16.3. The
column-header area between the region start and the first
parent row must contain the token "Forecast", else the whole
region is UNKNOWN. Six parent rows parse under the same
rule as 16.3/17.2 — each label exactly once in the region
(else that metric UNKNOWN, recorded in the per-stem detail;
a duplicated label does not refuse the other rows),
forecast the LAST numeric token in the row segment, fewer
than 2 numbers UNKNOWN, units from the parenthetical via
the fixed map: the flow rows "R&D Expenses (billions of
yen)", "Depreciation Expenses (billions of yen)" and
"Capital Expenditures (billions of yen)" (10 numbers — the
last token is the forecast) and the balance-sheet rows
"Total Liquid Assets (billions of yen)", "Total Assets
(billions of yen)" and "Toyota Motor Corporation
Shareholders' Equity (billions of yen)" (9 numbers — NO
forecast column — forecast UNKNOWN, never guessed). A
trailing "(Note N)" after a row's numbers is NOT a value —
the numeric run ends at the non-numeric "(" token.
Geographic sub-rows parse within a parent metric's block,
delimited by the "Geographic Information" header: the fixed
labels Japan, North America, Europe, Asia, Other — NO
Elimination sub-row and NO business-segment sub-group in
Supplemental 2 — each exactly once WITHIN its sub-group
(else that sub-row UNKNOWN); a leading "-" is a negative
value; every fixture sub-row has 9 numbers, so every
sub-row forecast is UNKNOWN. Every figure carries a span,
`"source": "table"`, `"table": "table_b"` and `"region":
"supplemental_2"`; sub-rows additionally carry `"parent"`
and `"group": "geographic"`. Ratio rows ("Return on Equity
(%)", "Return on Asset (%)") and the subsidiary counts are
NOT parsed this round.

One normalisation the fixture forced, structurally: the
balance-sheet label reads "Shareholders' Equity" with a
typographic apostrophe (U+2019) in the stored exhibit text,
while the fixed label stem is the ASCII form. The reader's
`_normalize` now maps U+2018/U+2019 to the ASCII apostrophe
(one character for one character, so spans — offsets into
the stored text — are preserved), the same way it already
normalised dashes. No value was inspected to make this
change: the label is the table's own fixed label, and the
normalisation applies to the whole text before any label
matching. The Table A, 16.3 and 17.2 readers carry no
apostrophe in any label, so their outputs are unchanged —
their regression tests pass.

The reader was proven on synthetic Supplemental-2-shaped
tables before the Toyota fixture was run through it — all
six parent rows, geo sub-rows under two parents (including
a negative value), a 9-number balance-sheet row (forecast
UNKNOWN), a duplicated sub-row label within a sub-group
(that sub-row UNKNOWN, the same label in the other
parent's block unaffected), a missing parent row (that
metric UNKNOWN), a duplicated parent row (that metric
UNKNOWN, the others unaffected), a "(Note N)" reference
after a forecast value (not read as a value — including a
"(Note 12)" after a 9-number row, which still has exactly
9 numbers), a contents-page reference to Supplemental 2
before the real table (skipped by the locator), and a table
with no "Forecast" header token (whole region UNKNOWN).

### The Toyota result

The frozen 14.3 fixture (unchanged: 47,138 chars, exhibit
99.2 of the 2026-11-05 6-K) now yields **3 Supplemental 2
flow-parent figures, all with spans, all `"source":
"table"`, `"table": "table_b"`, `"region":
"supplemental_2"`**, horizon FY2027:

| Metric | Value | Unit |
|---|---|---|
| R&D Expenses (billions of yen) | 1,600.0 | JPY billion |
| Depreciation Expenses (billions of yen) | 1,650.0 | JPY billion |
| Capital Expenditures (billions of yen) | 2,300.0 | JPY billion |

**All three balance-sheet parents parse with forecast
UNKNOWN** (9 numbers each, never guessed): Total Liquid
Assets 17,016.3, 17,709.5, 17,709.5, 18,005.8, 17,418.0,
17,418.0, 14,727.6, 15,171.5, 15,171.5; Total Assets
93,468.1, 97,574.8, 97,574.8, 102,344.5, 105,522.3,
105,522.3, 102,635.1, 101,980.7, 101,980.7; Toyota Motor
Corporation Shareholders' Equity 36,040.2, 37,492.1,
37,492.1, 38,974.6, 39,918.8, 39,918.8, 37,308.8, 37,447.0,
37,447.0 (JPY billion).

**All 10 geo sub-rows parse** (5 under each of Depreciation
Expenses and Capital Expenditures; R&D and the three
balance-sheet parents carry no sub-group header, so no
sub-rows). Every fixture sub-row has 9 numbers — no
forecast column — so every sub-row forecast is UNKNOWN,
never guessed; the 9 period values parse with spans.

Both pre-registered sum cross-checks pass: (a) the five
Depreciation geographic sub-rows sum to the parent total
within ±1.0 billion yen on all 9 period columns (largest
absolute column mismatch 0.3); (b) the same for Capital
Expenditures (largest absolute mismatch 0.4). There is no
Elimination row in Supplemental 2 — the five regions sum
directly to the parent. The remaining differences are
rounding: each value is rounded to one decimal. No rule was
tuned to force agreement — the cross-checks were fixed in
the protocol before the reader was written, and a mismatch
would have been published as a failure. The three flow
parents have no Table A counterpart (Table A carries no
R&D, depreciation or capex row) and are reported without a
Table A cross-check. The 16.3 two-row result and the 17.2
five-parent result are unchanged, and the Table A reader
still grounds the same 5 figures with the same values and
units.

### README delta-chain reconciliation (18.2)

The 18.2 entry (+17) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.
## Round 18.3: second-filer forecast-table survey — WIN (the survey is complete; the negative is published)

Protocol §18.3 (pre-registered in
`docs/round-18-protocol.md` before any implementation).
Guidance is still Toyota-only: every forecast table read so
far lives in the one Toyota exhibit, and the 17.2 blunt
section named a second filer's forecast table as the gap.
This PR SURVEYS the three frozen non-Toyota exhibits for a
tabular forecast — it does not go looking for a better filer
than the fixed selection rule allows. The new script is
`scripts/survey_forecast_tables_18_3.py` (pure, frozen text
only — NO network; the EDGAR contact email goes nowhere in
it, pinned by `test_no_email_address_in_survey_result`).
Full results in `docs/personas-team-eval-results.json` under
`round_18_3`; the eval script still exits 0 on the
11.1/11.2/12.2 win rule — the 18.3 verdict does not change
the exit code. `guidance_for_record` is untouched; both
guidance fixtures stay frozen.

### The detector — fixed, mechanical, proven on the control first

An exhibit contains a tabular forecast when a region in its
text contains BOTH (a) a column header token "Forecast" and
(b) at least TWO distinct row labels, each with a numeric
value in that forecast column. The operationalisation is
fixed in the script before the survey runs: "Forecast" is
matched case-sensitively as a whole word (a lowercase
"forecast" in prose is not a header); a region runs from one
"Forecast" token to the next "Supplemental \d" or "Table of
Contents" marker, capped at 10,000 characters; row labels
come from a fixed lexicon of generic financial-statement
labels (the five Table A labels, the Table B parent labels,
and the prose guidance metrics already grounded in 13.3) —
a label counts when it occurs in the region AND a numeric
token follows it within the region, which excludes the
year/date numbers in the section header that precede the
labels. A label that is a substring of another counted label
("revenues" inside "sales revenues") is the same row, not a
second one. The detector is proven on synthetic texts before
the frozen fixtures are asserted on: a two-label "Forecast"
table passes; prose outlook only, a historical table only, a
one-label table, labels with no numbers, and a lowercase
"forecast" all fail.

The control PASSES: the Toyota exhibit carries 4 "Forecast"
tokens, and the Table A region counts exactly its five rows
— Sales revenues, Operating income, Income before income
taxes, Net income attributable to Toyota Motor Corporation,
Earnings per share attributable to Toyota Motor Corporation
- Basic — each with a numeric value. Had the control failed,
the detector would have been broken and the survey would
have stopped with no verdict.

### The survey — NEGATIVE, with per-filer evidence

Survey order, fixed: ASML, then SAP, then AAPL. No frozen
exhibit carries a "Forecast" column header at all:

| Filer | "Forecast" tokens | "forecast" any case | "outlook" | Historical tables | Prose guidance figures | Finding |
|---|---|---|---|---|---|---|
| ASML | 0 | 3 | 9 | 5 Consolidated Statements | 6 | prose outlook only; historical tables only |
| SAP | 0 | 1 | 10 | 4 Consolidated Statements | 6 | prose outlook only; historical tables only |
| AAPL | 0 | 0 | 0 | 2 Condensed Consolidated Statements | 0 | historical tables only; no guidance at all |

ASML's three lowercase "forecast" hits are prose, not a
header: "equipment demand forecasts", "demand forecasts" in
the forward-looking-statement list, and "forecast" in the
forward-looking-statement boilerplate ("estimate",
"forecast", "guide" ...). Its guidance lives in a prose
outlook — "CEO statement and outlook", total net sales
expected between €44 billion and €45 billion for FY2026,
gross margin around 56% — with 6 grounded prose figures.
SAP's one lowercase hit is the same boilerplate ("based on
current expectations, forecasts, and assumptions"); its
guidance lives in a prose outlook — "SAP updates its 2026
cloud revenue and cloud and software revenue outlook",
cloud revenue towards the upper end of €25.8–26.2 billion —
with 6 grounded prose figures. AAPL's exhibit contains no
"forecast", no "outlook", no "expects", no guidance figure
at all: only the historical Condensed Consolidated
Statements of Operations and of Cash Flows, with period
columns ("Three Months Ended", "Twelve Months Ended").
MSFT was NOT surveyed: no frozen MSFT exhibit exists in the
guidance fixtures, and fetching a new exhibit live is out of
scope this round — the absence is recorded in the eval's
`round_18_3.msft`, not filled.

No second filer is selected, so there is no second-stage
shape-rules commit and no parse commit this round — the
selection rule is fixed (first passing filer, one shot),
and there is no passing filer to shape. The win condition
is the completed survey: control passing, all three frozen
exhibits surveyed, the negative published with per-filer
evidence. That is the win recorded here — the survey, not a
found table. Guidance stays Toyota-only, and the next gap
is unchanged: a second filer's forecast table can only come
from a new exhibit, not from re-reading these three.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — guidance alone never sources a section or sets
a stance — and the 13.3, 14.2, 14.3, 15.1, 15.2, 15.3,
16.1, 16.2, 16.3, 17.1, 17.2 and 17.3 verdicts are
unchanged. The only changes in the eval output are the new
`round_18_1`, `round_18_2` and `round_18_3` sections and the run date.
The 30-title fixture is byte-unchanged; the frozen 14.3
fixture is byte-unchanged; both guidance fixtures are
byte-unchanged; the lexicon is UNCHANGED; the figure rule is
UNCHANGED. The 16.1 section's figure lists are NOT "fixed"
back: the range guard (17.1) means ASML Q3 shows sales +
income only — that is the 17.1 consequence, not a
regression.

## Round 19.1: fresh-exhibit second-filer survey: MSFT — WIN (the survey is complete; the negative is published)

Protocol §19.1 (pre-registered in
`docs/round-19-protocol.md` before any implementation).
Guidance is still Toyota-only, and the 18.3 survey could not
reach the one filer it had not surveyed — MSFT, for which no
frozen exhibit existed. This PR fetches that exhibit live,
freezes it, and surveys it with the 18.3 detector. The new
fetch script is `scripts/fetch_msft_exhibit_19_1.py` (live
EDGAR fetch, contact email in the User-Agent only, same 13.3
flattening) and the survey script is
`scripts/survey_forecast_tables_19_1.py` (pure, frozen text
only — NO network; the detector is imported from
`scripts/survey_forecast_tables_18_3.py`, not rewritten; the
EDGAR contact email goes nowhere in it, pinned by
`test_no_email_address_in_survey_result_19_1`). Full results
in `docs/personas-team-eval-results.json` under `round_19_1`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule
— the 19.1 verdict does not change the exit code.
`guidance_for_record` is untouched; the 13.3/14.3/15.1/16.3/
17.2/18.2/18.3 sections stay as the historical record; all
guidance fixtures stay frozen.

### The exhibit — fetched live, frozen, provenance pinned

MSFT's Q3 2026 earnings exhibit 99.1 — the exhibit behind
its Q3 2026 title in the frozen 30-title fixture — filed
2026-10-28, accession 0001193125-26-436122, document
msft-ex99_1.htm, 8-K, frozen as
`examples/msft-exhibit-2026-12-07.json` (19,701 characters of
plain text). The 13.3 prose parse on it is UNKNOWN with 0
figures: the exhibit reports results (revenue $92.3 billion,
up 19%; operating income $45.9 billion, up 21%) and carries
no forward guidance figure parseable by `toolkit.guidance`.

### The survey — NEGATIVE, with evidence

The control PASSES: the Toyota exhibit carries 4 "Forecast"
tokens, and the Table A region counts exactly its five rows
— Sales revenues, Operating income, Income before income
taxes, Net income attributable to Toyota Motor Corporation,
Earnings per share attributable to Toyota Motor Corporation
- Basic — each with a numeric value. Had the control failed,
the detector would have been broken and the survey would
have stopped with no verdict.

MSFT does NOT pass. The fresh exhibit carries no "Forecast"
column header at all:

| Filer | "Forecast" tokens | "forecast" any case | "outlook" | Historical tables | Prose guidance figures | Finding |
|---|---|---|---|---|---|---|
| MSFT | 0 | 0 | 1 | Income Statements ×2, Comprehensive Income Statements, Balance Sheets, Cash Flows Statements | 0 | prose outlook only; historical tables only; no guidance figure in the exhibit |

The one "outlook" token is the "Business Outlook" section,
which defers guidance to the earnings conference call:
"Microsoft will provide forward-looking guidance in
connection with this quarterly earnings announcement on its
earnings conference call and webcast" — so there is no
guidance figure in the exhibit to cross-check, and no prose
outlook to tabulate. The only tables are historical
statements with period columns ("Three Months Ended
September 30, 2026"). MSFT's headings are not even the
"Consolidated Statements" the 18.3 detector counts (0) —
they are Income Statements, Comprehensive Income Statements,
Balance Sheets and Cash Flows Statements.

No second filer is selected, so there is no second-stage
shape-rules commit and no parse commit this round — the
selection rule is fixed (MSFT, one shot), and there is no
passing filer to shape. The win condition is the completed
survey: control passing, the fresh MSFT exhibit surveyed,
the negative published with evidence. That is the win
recorded here — the survey, not a found table. Guidance
stays Toyota-only across all four surveyed filers now
(ASML, SAP, AAPL prose-or-nothing; MSFT call-deferred), and
the next gap is unchanged: a second filer's forecast table
can only come from a new exhibit, not from re-reading these
four.
## Round 19.2: forecast revision — Toyota FY2027, prior quarter vs current — WIN (the revision table is published; the outcome is partial)

Protocol §19.2 (pre-registered in
`docs/round-19-protocol.md` before any implementation). The
reader parses the current Toyota exhibit's forecasts but has
no revision history and no comparison against the prior
forecast. This PR fetches the prior exhibit, freezes it,
runs the EXISTING readers on it, and publishes the revision
table: 15 rows, each with old value, new value, direction
and magnitude — or UNKNOWN with the exact reason. The
revision read is a measurement of what changed, not a
direction signal: no sentiment score, no edge claim, and no
trade call is made from it. Full results in
`docs/personas-team-eval-results.json` under `round_19_2`;
the eval script still exits 0 on the 11.1/11.2/12.2 win rule
— the 19.2 verdict does not change the exit code.

### The prior exhibit — the walk, not the date

The selection is mechanical: the most recent Toyota 6-K
filed BEFORE 2026-11-05 that passes the §14.3 TM earnings
test (the filing's "results of operations" item numeral
gives the exhibit number; the accession index supplies the
document), walking back from 2026-11-05, first passing
filing wins. The walk, recorded in the frozen fixture's
`discovery` block:

| Filed | Accession | Result |
|---|---|---|
| 2026-11-04 | 0001193125-26-446018 | FAIL — no "results of operations" item |
| 2026-10-05 | 0001193125-26-413029 | FAIL — no "results of operations" item |
| 2026-09-03 | 0001193125-26-380869 | FAIL — no "results of operations" item |
| 2026-08-07 | 0001193125-26-339003 | FAIL — no "results of operations" item |
| 2026-08-04 | 0001193125-26-331392 | PASS — exhibit 99.1 |

The prior exhibit is therefore the **2026-08-04 6-K,
exhibit 99.1** (d258414dex991.htm, 44,418 chars), NOT the
expected 2026-08-07 6-K: that filing is a treasury-stock
disposal notice ("Notice Concerning Determination of
Disposal Price, etc. for Disposition of Treasury Stock
under the Share-Based Compensation Plan for Employees") and
names no "results of operations" item, so it correctly fails
the gate. The selection is the walk, not the date — and the
difference is recorded here, not hidden. The fetch script
is `scripts/fetch_toyota_prior_guidance_19_2.py` (live EDGAR,
contact email in the User-Agent only, same flattening as
13.3); the frozen fixture is
`examples/earnings-guidance-toyota-prior-2026-12-07.json`
with filing provenance and the walk. The fixture carries no
email address.

### The comparison rule (proven on synthetics before the frozen run)

`scripts/revision_toyota_19_2.py` (pure, frozen text only —
NO network) compares each in-scope row: raised if new >
old, lowered if new < old, unchanged if exactly equal after
unit normalisation via the fixed map (JPY million ↔ JPY
billion ↔ JPY, FX rates unscaled); magnitude = |new − old|
/ |old| × 100, reported with the 17.1 bands (small <5%,
medium 5–15%, large ≥15%), never a score weight; previous
value 0 → magnitude "undefined", direction still follows
the sign. Rows UNKNOWN in either exhibit are recorded
UNKNOWN with the reason — never filled, never carried
forward. The comparison was proven on synthetic old/new
pairs before the frozen run (raised, lowered, unchanged,
magnitude bands including the 5% and 15% boundaries,
undefined magnitude on previous 0, UNKNOWN on a missing
row, unit normalisation million → billion). Current values
are RE-DERIVED by running the same readers on the frozen
current exhibit — never copied from the eval-results JSON.
No reader is modified this round.

### The Toyota result — 5 measured, 10 UNKNOWN, none dropped

| Table | Metric | Old | New | Direction | Magnitude |
|---|---|---|---|---|---|
| Table A | Sales revenues | 54,000,000 JPY million | 53,500,000 JPY million | lowered | 0.93% small |
| Table A | Operating income | 3,400,000 JPY million | 3,900,000 JPY million | raised | 14.71% medium |
| Table A | Income before income taxes | 4,570,000 JPY million | 4,960,000 JPY million | raised | 8.53% medium |
| Table A | Net income attributable to Toyota Motor Corporation | 3,250,000 JPY million | 3,570,000 JPY million | raised | 9.85% medium |
| Table A | Earnings per share attributable to Toyota Motor Corporation — Basic | 272.17 JPY | 299.95 JPY | raised | 10.21% medium |

The Table A read counts: the prior exhibit's cross-checks
pass — 15.1 (b) literally (Table B sales 54,000 × 1000 ==
Table A sales 54,000,000) and 15.1 (a) by its structural
analogue (Table A sales / operating income == Supplemental
1 sales / operating income × 1000), plus the 17.2 (a)/(b)
-style agreement (income before taxes 4,570 × 1000 and net
income 3,250 × 1000 == Table A). The (a) analogue is
recorded as such, not as the literal check: the literal
15.1 (a) names the CURRENT exhibit's published anchors
(53,500,000 / 3,900,000), which cannot validate the prior
exhibit — the prior forecast differs by construction, and
applying the current anchors to it would fail by design.
Every measured row carries its old/new source spans.

The other 10 rows are UNKNOWN with the exact reason, and
their reader-derived old/new values are recorded alongside
as evidence (the direction is never invented):

- **Supplemental 1 (5 rows) — UNKNOWN.** The pre-registered
  sum cross-checks 17.2 (c)/(d) fail: the prior Q1 exhibit's
  Supplemental 1 carries 6 period columns, and the checks
  require 9 ("parent row carries fewer than 9
  period-column values"). This is a shape failure, not a
  numeric disagreement: the same sub-row sums over the 6
  available columns agree within ±1.0 billion yen (largest
  absolute column mismatch 0.3), published as diagnostic
  evidence in the eval JSON — the gate outcome stands, and
  no rule was tuned to force agreement. The parent
  forecasts themselves parse and agree with Table A × 1000
  (54,000 / 3,400 / 580 / 4,570 / 3,250), but agreement does
  not override the pre-registered gate.
- **Supplemental 2 (3 rows) — UNKNOWN.** The same shape
  failure on the 18.2 (a)/(b) sum checks (largest 6-column
  diagnostic mismatch 0.4). The flow forecasts parse
  unchanged from the prior quarter (R&D 1,600.0,
  Depreciation 1,650.0, Capex 2,300.0 JPY billion — the same
  values as the current exhibit), but an unchanged reading
  is not a measured revision while the gate fails, so the
  direction is UNKNOWN, not "unchanged".
- **FX premise rows (2 rows) — UNKNOWN.** The prior
  exhibit's FX rows carry no forecast under the fixed "as
  premise:" pattern: the reader's premise regex needs the
  number immediately after the colon, and the prior exhibit
  writes "as premise: 160" with a space (current: "as
  premise:157", no space). The reader is UNCHANGED — the
  spacing difference is not tuned to — so the prior FX
  forecasts are UNKNOWN. The raw values are visible in the
  text (160 USD / 181 EUR after the spaced token) but are
  NOT recorded as forecasts: never guessed, never carried
  forward.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — guidance alone never sources a section or sets
a stance, and a revision measurement never sources a section
or sets a stance — and the 13.3, 14.2, 14.3, 15.1, 15.2,
15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2 and
18.3 verdicts are unchanged. The only changes in the eval
output are the new `round_19_1` and `round_19_2` sections
and the run date. The 30-title fixture is byte-unchanged;
the frozen 14.3 fixture is byte-unchanged; all guidance
fixtures are byte-unchanged; the lexicon is UNCHANGED; the
figure rule is UNCHANGED; no reader is modified. The 16.1
section's figure lists are NOT "fixed" back: the range
guard (17.1) means ASML Q3 shows sales + income only — that
is the 17.1 consequence, not a regression.

### What still keeps this from being the most advanced, and why

The survey is now complete over every filer the fixtures
can reach — four exhibits surveyed, none with a second
forecast table — but the read is no deeper: 20 of 30 titles
still stay None under both components (AAPL, TM and MSFT
unread on six quarters), and the reader still has no
revision history and no comparison against the prior
forecast. Guidance is still Toyota-only, now proven across
a fourth filer: MSFT does not even put its outlook in the
exhibit — it defers it to the call, which this reader never
hears. A second table needs a new exhibit from a filer
whose earnings release actually tabulates its outlook, and
a revision history needs the prior Toyota exhibit — both
are the next rounds' work, not this one's.

The reader now has a revision history, but only one quarter
deep and only on Table A: the pre-registered sum checks
were written for the half-year exhibit's 9-column tables
and cannot run on a Q1 exhibit's 6-column tables, so 8 of
15 rows stay UNKNOWN on a shape limitation the protocol
foresaw but did not pre-register a variant for — a future
round would need a column-count-aware sum check, written
before the exhibit is run through it, not after. The FX
premise read is spacing-fragile: one space after a colon
is enough to lose the forecast under the fixed pattern.
And the revision is still Toyota-only and one step deep:
no second filer has a forecast table to revise, and there
is no chain of three forecasts to show a revision trend.
The revision is a measurement, not a signal — nothing in
this round says whether a raised forecast is good news, and
no trade call is made from it.

### README delta-chain reconciliation (19.1)

The 19.1 entry (+11) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

### README delta-chain reconciliation (19.2)

The 19.2 entry (+20) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 19.3: body-passage sentiment on the four frozen exhibits — WIN (one previously-None title gains a score from its passage)

Protocol §19.3 (pre-registered in
`docs/round-19-protocol.md` before any implementation).
21 of 30 titles stay None under both live components — no
honest reading rule reaches them from the title alone. But
the title is not the whole record: the four frozen exhibit
texts (AAPL, ASML, SAP Q3 2026 in
`examples/earnings-guidance-2026-11-27.json`; TM Nov 2026
in `examples/earnings-guidance-toyota-2026-12-01.json`)
carry the bodies behind four of the 30 titles. This PR
reads a FIXED passage behind each title — the 600
characters immediately following the title span
(`exhibit_text[span_end : span_end+600]`, the established
600-char sweep width from 15.2), matched to its exhibit by
accession number, span verified FIRST (4/4 verify) — with
the SAME live scorers: the negation-aware lexicon (16.2)
and the unified figure rule (17.1) with
`previous_title=None`, i.e. channel (a) only, combined via
the SAME 18.1 `combine_scores`. The new module is
`toolkit/passage_sentiment.py` (pure, frozen text only —
no network); the scorers are proven on synthetic passages
first in `tests/test_passage_sentiment_19_3.py` (the six
pre-registered cases: percentage + direction word, negated
direction word flipping, bare figure with no percentage,
range construction excluded, no direction evidence, and
lexicon/figure disagreement abstaining). Full results in
`docs/personas-team-eval-results.json` under `round_19_3`;
the eval script still exits 0 on the 11.1/11.2/12.2 win
rule — the 19.3 verdict does not change the exit code.
The 15.3/16.1/16.2/17.1/17.3/18.1 sections stay as the
historical record; all fixtures stay frozen.

### The re-score table — title combined vs passage combined

| Filer | Quarter | Title combined (lexicon / figure) | Passage combined (lexicon / figure) | Gained? |
|---|---|---|---|---|
| AAPL | Q3 2026 | None (None / None) | +1.0, lexicon_only (+1.0 / None) | Yes |
| ASML | Q3 2026 | +1.0 (None / +1.0 sequential) | None (None / None) | No |
| SAP | Q3 2026 | +1.0 (+1.0 / +1.0) | +1.0, lexicon_only (+1.0 / None) | No — title already scored |
| TM | Q3 2026 | None (None / None) | None (None / None) | No |

The verdict is the table: one previously-None title gains
a combined score from its passage, so this is a WIN under
the pre-registered rule — not a target count, the table
itself.

AAPL's passage is the one gain. It opens " - Apple ®
today announced financial results for its fiscal 2026
fourth quarter ended September 26, 2026. The Company
posted quarterly revenue of $114.5 billion, up 12 percent
year over year" and the lexicon matches "record" ("a
September quarter revenue record") for +1.0. The figure
score is None — and the reason is the UNCHANGED rule, not
a miss in the passage: "up 12 percent" is spelled out,
not a "%" token, and the 17.1 channel (a) only recognises
percentage tokens ending in "%". The passage score comes
from the lexicon alone; widening the figure rule to read
spelled-out "percent" is out of scope this round, and the
pinned test records the rule as-is.

ASML's passage carries its outlook as ranges — "ASML
expects Q4 2026 total net sales between €14.2 billion
and €15.2 billion" and "Full-year 2026 total net sales
expected to be between €44 billion and €45 billion" —
and the UNCHANGED 17.1 range guard excludes all four
range figures; "gross margin of 57.5%" carries no
direction word and the lexicon matches nothing. Its title
already scores +1.0 (the sequential figure read against
Q2 2026), so the passage adds nothing either way.

SAP's passage matches two lexicon words ("profit",
"momentum") for +1.0, lexicon_only — its figures are
bare ("crossed €10 billion in total quarterly revenue
and €3 billion of non-IFRS operating profit", no
percentage + direction word) so the figure score is
None. Its title already scores +1.0 (lexicon +1.0,
figure +1.0 via "up 28%"), so this is not a gain.

TM's passage is the filing header blob — company name,
stock exchanges, code number 7203, filing and dividend
dates — with no direction evidence under either component.
Its title stays None, and so does its passage.

The sequential comparison (channel (b)) is NOT attempted
on passages: no previous-quarter passage exists in the
frozen record, and a cross-filer comparison would be
meaningless — recorded in the eval's
`round_19_3.sequential_note`, not hidden. No passage
carries a sequential channel.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — the passage read never feeds a stance — and
the 13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2 and 18.3 verdicts are
unchanged. The only changes in the eval output are the new
`round_19_3` section and the run date. The title combined
counts are unchanged (9/30 non-None): the passage score
is reported ALONGSIDE the title score, never merged into
it. The 30-title fixture is byte-unchanged; both guidance
fixtures are byte-unchanged; the lexicon is UNCHANGED; the
figure rule is UNCHANGED.

### What still keeps this from being the most advanced, and why

The disagreement is now resolved structurally instead of
standing unresolved, and the body behind the title has now
been read — but the read is still shallow: 21 of 30 titles
stay None under both title components (AAPL, TM and MSFT
unread on six quarters), and the fixed 600-char passage
recovers exactly one of them — AAPL Q3 2026, via the
lexicon word "record" — so 20 titles stay unread even
after reading the bodies, and 17 of the 21 None titles
have no frozen exhibit body to read at all (only four
exhibits are frozen; MSFT has none). The abstention is
honest, not a signal — the feed still carries exactly one
title where the components disagree, so the tie-break has
been exercised once, on one title, in one direction.
Supplemental 2 is now read, but Supplemental 3 is a
trailing marker with no table content and the reader still
has no revision history and no comparison against the prior
forecast. Guidance is still Toyota-only: the survey proves
rather than assumes that no second filer has a forecast
table in the frozen fixtures — the three frozen non-Toyota
exhibits state their outlooks as prose (ASML, SAP) or carry
no guidance at all (AAPL). A second table needs a new
exhibit (a later filing, or a filer whose earnings release
actually tabulates its outlook), which is outside the
frozen-fixture discipline of this round.

## Round 20.1: annual-filing outlook survey: MD&A of the most recent 10-K / 20-F — WIN (the survey is complete; the negative is published)

Protocol §20.1 (pre-registered in
`docs/round-20-protocol.md` before any implementation).
Guidance is still Toyota-only, and the quarterly-exhibit
well is dry: 18.3 proved none of the three frozen
non-Toyota exhibits carries a tabular forecast, and 19.1
proved the same for Microsoft's fresh Q3 2026 exhibit —
MSFT's guidance lives on the earnings call, not in the
filing. The next different exhibit type is the annual
filing. This PR fetches the most recent 10-K (AAPL, MSFT)
or 20-F (ASML, SAP) live from EDGAR — most recent per the
submissions index — freezes each filer's MD&A section, and
surveys it with the 18.3 detector. The new fetch script is
`scripts/fetch_annual_mda_20_1.py` (live EDGAR fetch,
contact email in the User-Agent only, same 13.3
flattening, mechanical discovery from the submissions
index) and the survey script is
`scripts/survey_forecast_tables_20_1.py` (pure, frozen
text only — NO network; the detector is imported from
`scripts/survey_forecast_tables_18_3.py`, not rewritten;
the EDGAR contact email goes nowhere in it, pinned by
`test_no_email_address_in_survey_result_20_1`). Full
results in `docs/personas-team-eval-results.json` under
`round_20_1`; the eval script still exits 0 on the
11.1/11.2/12.2 win rule — the 20.1 verdict does not
change the exit code. `guidance_for_record` is untouched;
the 13.3/14.3/15.1/16.3/17.2/18.2/18.3/19.1 sections stay
as the historical record; all guidance fixtures stay
frozen.

### The filings — fetched live, MD&A frozen, provenance pinned

| Filer | Form | Filed | Accession | Document | MD&A |
|---|---|---|---|---|---|
| AAPL | 10-K | 2026-11-03 | 0000320193-26-000026 | aapl-20260926.htm | frozen, 17,631 chars |
| MSFT | 10-K | 2026-07-29 | 0001193125-26-323660 | msft-20260630.htm | UNKNOWN — end marker never a section heading |
| ASML | 20-F | 2026-02-25 | 0001628280-26-011378 | asml-20251231.htm | UNKNOWN — start marker once, in the back index |
| SAP | 20-F | 2026-02-26 | 0001104659-26-020058 | sap-20251231x20f.htm | frozen, 86,338 chars |

Each fixture is `examples/annual-mda-{ticker}-2026-12-08.json`
with filing provenance (form, accession, document, filed,
url), the MD&A marker strings used, and the 13.3 prose
guidance parse on the MD&A text (UNKNOWN with 0 figures
for both frozen sections — neither MD&A states a forward
guidance figure in an "expect" context parseable by
`toolkit.guidance`). The surveyed text is the MD&A section
only — never the whole annual filing.

### The extraction — two build-time findings about the protocol's wording

The protocol says the markers are matched "first
occurrence", written as if each marker were unique in the
filing. It is not. In the real filings each marker occurs
1–8 times — table-of-contents entries, in-text
cross-references ("see Part II, Item 7, \u201cManagement\u2019s
Discussion ...\u201d"), and for ASML a back-of-document
index — and the literal first occurrence is the table of
contents for both 10-Ks and for SAP, and the back index
for ASML. A table-of-contents slice is not the MD&A
section, which the protocol's governing rule requires
("the surveyed text is the MD&A section ONLY"), so the
extraction takes the SECTION-HEADING occurrence: the
marker occurrence whose following text begins with body
prose — not a page number (table of contents), not a
closing quote, comma, period or dash (cross-reference),
not a single capital letter followed by "." (index
subsection label, e.g. "A. Operating Results"). The end
is the first heading occurrence of the end marker after
the chosen start. Every occurrence and its classification
is recorded in the fixture, so the choice is auditable,
and the rule looks only at the text around the marker,
never at the survey outcome.

| Filer | Start-marker occurrences (headings) | End-marker occurrences (headings) |
|---|---|---|
| AAPL | 5 (1) | 2 (1) |
| MSFT | 6 (1) | 2 (0) |
| ASML | 1 (0) | 1 (0) |
| SAP | 8 (1) | 7 (1) |

The protocol also says the markers are matched "after
that normalisation", parenthetically claiming
`normalize_text` "maps curly apostrophes to straight".
It does not — verified at build time,
`normalize_text("MANAGEMENT\u2019S")` keeps the curly
apostrophe, and the flattened 10-K text carries the Item 7
heading as "MANAGEMENT\u2019S". So the matcher maps
U+2019/U+2018 to a straight apostrophe on both the marker
and the text for SEARCH ONLY. The frozen text is the
unmodified 13.3 flattening, spans are offsets into that
stored text, and the recorded matched strings are exact
substrings of it (AAPL's is "Management\u2019s Discussion
and Analysis of Financial Condition and Results of
Operations", curly apostrophe kept).

The two UNKNOWNs follow from the same mechanics, with
the exact reasons in their fixtures. MSFT's Item 7
heading exists (all caps, at offset 175712) but its Item
7A heading is letter-spaced in the flattened text —
"ITEM 7A. QUANTITATIVE AND QUALITAT IVE DISCLOSURES ABOUT
MARKET RISK" — so the fixed end marker matches only the
table-of-contents line and a cross-reference, never the
heading, and no end exists after the section start.
ASML's Item 5 title occurs exactly once in the whole
1.37M-character filing, in the back index ("5 Operating
and Financial Review and Prospects A. Operating Results
..."), so no section-heading occurrence exists at all —
the body section is organised under sub-headings
("Operating results of 2025 compared to 2024") without
repeating the Item 5 title. Neither filer is hand-filled,
widened, or replaced with another filing.

### The survey — NEGATIVE, with evidence

The control PASSES: the Toyota exhibit carries 4
"Forecast" tokens, and the Table A region counts exactly
its five rows — Sales revenues, Operating income, Income
before income taxes, Net income attributable to Toyota
Motor Corporation, Earnings per share attributable to
Toyota Motor Corporation - Basic — each with a numeric
value. Had the control failed, the detector would have
been broken and the survey would have stopped with no
verdict.

Neither frozen MD&A passes. The evidence, with the same
columns as 18.3/19.1 plus the new "outlook-header
tables" column:

| Filer | MD&A chars | "Forecast" tokens | "forecast" any case | "outlook" | Outlook-header tables | Historical tables | Prose guidance figures | Finding |
|---|---|---|---|---|---|---|---|---|
| AAPL | 17,631 | 0 | 0 | 0 | 0 | Consolidated Statements ×1 | 0 | no guidance at all; historical tables only |
| MSFT | — | — | — | — | — | — | — | UNKNOWN — end marker never a section heading |
| ASML | — | — | — | — | — | — | — | UNKNOWN — start marker once, in the back index |
| SAP | 86,338 | 1 | 6 | 23 | 5 | Consolidated Statements ×4 | 0 | 1 "Forecast" token is an IDC report title; 5 outlook-header tables (evidence, not passes) |

AAPL's MD&A carries no outlook section at all — 0
"Forecast", 0 "forecast", 0 "outlook" — and its only
tables are historical Consolidated Statements with period
columns. SAP's single "Forecast" token is a footnote
citation ("IDC Worldwide Enterprise Resource Planning
Applications Software Forecast, 2025-2029"), whose region
carries 0 row labels; its other 5 case-insensitive
"forecast" hits are "forecasted" hedging prose ("our
forecasted exposure hedging strategy ... on the
forecasted Free Cash Flow (FCF) of a calendar year").

### The SAP outlook tables — evidence, not passes

SAP's MD&A carries two genuine outlook tables, both
headed "Outlook", never "Forecast" — so the fixed
detector does not count either, and the outcome stays
NEGATIVE. They are recorded here as evidence, because
they are the closest thing to a second table the survey
has found anywhere.

The forward "Outlook for 2026" table, under "Financial
Targets and Prospects" (MD&A offsets ~80700–82600),
columns "Results for 2025" | "Outlook for 2026":

| KPI | Results for 2025 | Outlook for 2026 |
|---|---|---|
| Cloud revenue | €21.02 billion | €25.8 billion to €26.2 billion |
| Cloud and software revenue | €32.54 billion | €36.3 billion to €36.8 billion |
| Operating profit (non-IFRS) | €10.42 billion | €11.9 billion to €12.3 billion |
| Free cash flow | €8.24 billion | Approximately €10 billion |
| Cloud CSAT | 75% | 75% to 76% |
| Business Health Culture Index | 81% | 80% to 82% |
| Employee Engagement Index | 76% | 74% to 78% |

(Total revenue growth "To accelerate through 2027",
current cloud backlog growth "To slightly decelerate",
and gross greenhouse gas emissions "To steadily decrease
..." are forward rows with no numeric target. The MD&A
adds prose: an effective tax rate (non-IFRS) of
approximately 29% for 2026, against 30.5% in 2025.)

The backward "Performance Against Our Outlook for 2025"
table (MD&A offsets ~9600–10900) compares the published
outlook against actuals — cloud revenue outlook €21.6–21.9
billion against €21.66 billion actual; cloud and software
revenue outlook €33.1–33.6 billion against €33.44 billion;
operating profit (non-IFRS) outlook €10.3–10.6 billion
against €10.66 billion; free cash flow outlook €8.0–8.2
billion against €8.24 billion. The survey's five
outlook-header regions (token offsets 9155, 9700, 9727
over the 2025 table; 80702, 81102 over the 2026 table)
are the mechanical trace of these two tables.

No second filer is selected, so there is no second-stage
shape-rules commit and no parse commit this round — the
selection rule is fixed (first passing filer in AAPL,
MSFT, ASML, SAP order), and there is no passing filer to
shape. The win condition is the completed survey: control
passing, two MD&A sections surveyed, two UNKNOWN with
exact reasons, the negative published with evidence. That
is the win recorded here — the survey, not a found table.
Guidance stays Toyota-only under the fixed detector, but
the survey has now shown exactly where the next second
table lives in substance: SAP's "Outlook for 2026"
table, under a header the detector does not count.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — the survey never feeds a stance — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2 and 19.3
verdicts are unchanged. The only changes in the eval
output are the new `round_20_1` section and the run date.
The four annual-MD&A fixtures are new; both guidance
fixtures are byte-unchanged; the lexicon is UNCHANGED;
the detector is UNCHANGED (imported from 18.3, not
rewritten); no rule was widened to make SAP's outlook
tables pass — the "Outlook" header is recorded as
evidence, and widening the detector to count it is a
protocol decision for a future round, not a change made
here.

### What still keeps this from being the most advanced, and why

Guidance is still Toyota-only under the fixed detector —
but the survey has now proved the constraint is the
detector's own "Forecast"-header requirement, not the
absence of forward tables: SAP publishes a forward
outlook table in its MD&A (cloud revenue €25.8–26.2
billion, cloud and software revenue €36.3–36.8 billion,
operating profit €11.9–12.3 billion for 2026) that the
detector cannot see because its column is headed
"Outlook", not "Forecast". Whether an "Outlook"-header
table counts as a tabular forecast is a protocol
decision, not a measurement — this round records the
table as evidence and leaves the detector unchanged, so
the next round must decide it explicitly instead of
quietly widening the rule. Two of the four filers are
still UNKNOWN on marker mechanics, not on substance:
MSFT's Item 7A heading is letter-spaced in the flattened
text ("QUALITAT IVE") and ASML's Item 5 title never
appears as a section heading at all, so half the survey
never reached the detector — the extraction rule, not the
filings, is the binding constraint there, and any future
annual-filing survey inherits the same heading-occurrence
repair unless the protocol is rewritten to name it. The
30-title combined read still stands at 9/30 with 21
titles None, the revision history is still one quarter
deep and Table A only (20.2's job), and the figure rule
still cannot see "up 12 percent" spelled out (20.3's
job). The quarterly-exhibit well is now dry in three
surveys (18.3, 19.1, 20.1) and the annual-filings well
has produced one table in substance and zero under the
detector's letter — the next second table needs either a
protocol decision on "Outlook" headers or a new exhibit
type, not another re-read of these four filings.

## Round 21.1: annual-filing outlook survey, wave 2: MD&A of the most recent 10-K — WIN (the survey is complete; the negative is published)

Protocol §21.1 (pre-registered in
`docs/round-21-protocol.md` before any implementation).
Guidance is still Toyota-only, and the quarterly-exhibit
well is dry: 18.3 proved none of the three frozen
non-Toyota exhibits carries a tabular forecast, 19.1 proved
the same for Microsoft's fresh Q3 2026 exhibit, and 20.1
proved the same for the most recent 10-K / 20-F MD&A of
AAPL and SAP (MSFT and ASML UNKNOWN on marker mechanics).
Wave 2 asks whether that holds across eight more large
caps. This PR fetches the most recent 10-K (NVDA, AMZN,
GOOGL, META, JPM, JNJ, XOM, PG) live from EDGAR — most
recent per the submissions index — freezes each filer's
MD&A section, and surveys it with the 18.3 detector. The
new fetch script is
`scripts/fetch_annual_mda_21_1.py` (live EDGAR fetch,
contact email in the User-Agent only, same 13.3
flattening, mechanical discovery from the submissions
index; the extraction is imported from 20.1, not rewritten,
plus a mechanical frozen-span verification) and the survey
script is
`scripts/survey_forecast_tables_21_1.py` (pure, frozen
text only — NO network; the detector is imported from
`scripts/survey_forecast_tables_18_3.py`, not rewritten;
the outlook-header evidence is imported from 20.1, not
rewritten; the EDGAR contact email goes nowhere in it,
pinned by
`test_no_email_address_in_survey_result_21_1`). Full
results in `docs/personas-team-eval-results.json` under
`round_21_1`; the eval script still exits 0 on the
11.1/11.2/12.2 win rule — the 21.1 verdict does not
change the exit code. `guidance_for_record` is untouched;
the 13.3/14.3/15.1/16.3/17.2/18.2/18.3/19.1/20.1 sections
stay as the historical record; all guidance fixtures stay
frozen.

### The filings — fetched live, MD&A frozen, provenance pinned

| Filer | Form | Filed | Accession | Document | MD&A |
|---|---|---|---|---|---|
| NVDA | 10-K | 2026-02-25 | 0001045810-26-000021 | nvda-20260125.htm | frozen, 34,156 chars |
| AMZN | 10-K | 2026-02-06 | 0001018724-26-000004 | amzn-20251231.htm | frozen, 46,350 chars |
| GOOGL | 10-K | 2026-02-05 | 0001652044-26-000018 | goog-20251231.htm | frozen, 17,531 chars |
| META | 10-K | 2026-01-29 | 0001628280-26-003942 | meta-20251231.htm | frozen, 60,627 chars |
| JPM | 10-K | 2026-02-13 | 0001628280-26-008131 | jpm-20251231.htm | UNKNOWN — end marker never a section heading |
| JNJ | 10-K | 2026-02-11 | 0000200406-26-000016 | jnj-20251228.htm | UNKNOWN — start marker absent from the whole filing |
| XOM | 10-K | 2026-02-18 | 0000034088-26-000045 | xom-20251231.htm | UNKNOWN — frozen span rejected, holds no MD&A |
| PG | 10-K | 2026-08-04 | 0000080424-26-000103 | pg-20260630.htm | UNKNOWN — start marker never a section heading |

Each fixture is `examples/annual-mda-{ticker}-2026-12-09.json`
with filing provenance (form, accession, document, filed,
url), the MD&A marker strings used, and the 13.3 prose
guidance parse on the MD&A text (UNKNOWN with 0 figures
for all four frozen sections — no MD&A states a forward
guidance figure in an "expect" context parseable by
`toolkit.guidance`). The surveyed text is the MD&A section
only — never the whole annual filing.

### The extraction — four build-time findings about the protocol's wording

The 20.1 findings carry over unchanged (curly apostrophes
are mapped at search time only; "first occurrence" is not
the section — each marker occurs 2-38 times here, table of
contents and cross-references — so the frozen section runs
from the first SECTION-HEADING occurrence of the start
marker to the first section-heading occurrence of the end
marker after it). Four new findings, all documented in the
fetch script, the fixtures, the eval and here — never
silently fixed:

1. **The XOM CIK.** The SEC tickers table maps ticker XOM
to CIK 2115436 ("ExxonMobil Holdings Corp"), but that CIK
files NO 10-K at all — its submissions index holds only
Form 4s, a 10-Q, 8-Ks and offering documents. The 10-K
filer for XOM is CIK 34088 (EXXON MOBIL CORP; most recent
10-K filed 2026-02-18, accession 0000034088-26-000045),
verified live before the fetch. A mechanical
`ticker_to_cik` lookup would have made XOM UNKNOWN on a
filing that exists. (JNJ's tickers-table CIK is 200406,
not the 200090 a stale memory would give — CIK 200090 has
no submissions index at all.)
2. **JNJ's Item 7 title.** JNJ does not use the standard
Item 7 title at all. Its heading reads "Management's
discussion and analysis of results of operations and
financial condition" (different word order, sentence
case) — so the fixed start marker is absent from the whole
519,748-character filing (0 occurrences) and JNJ is
UNKNOWN with that exact reason. The MD&A section exists
under a title the fixed markers do not name; the protocol
names the standard title, so the filer is not hand-filled
under a rewritten marker.
3. **The "." classifier vs punctuated headings.** The 20.1
classifier reads a marker occurrence followed by "." as a
cross-reference mention. PG and JPM both punctuate the
real section heading with a period — PG's Item 7 heading
is followed by ". Forward-Looking Statements" (the first
subsection title) and JPM's Item 7A heading by ". Refer to
the Market Risk Management section ..." — so the fixed
rule reads both real headings as mentions and both filers
land UNKNOWN. The rule is NOT widened: a "."-followed
occurrence is genuinely a cross-reference in the TOC and
in in-text mentions, and distinguishing a punctuated
heading from a punctuated mention needs a rule the
protocol does not fix.
4. **XOM: the frozen span is not the MD&A.** The fixed
rule's first "heading" occurrence for XOM is an Item 1
cross-reference at offset 64769 — "Operating data ... are
contained in the Financial Section ... under the
following: 'Management's Discussion and Analysis of
Financial Condition and Results of Operations: Business
Results'" — classified as a heading because ":" is not in
the fixed non-heading set, so the frozen span runs
64769-150740 and ends at the Part II Item 7A heading. But
XOM's real MD&A lives in the Financial Section, which
starts at offset 159394 — AFTER the frozen end — and the
whole filing carries only two occurrences of the end
marker (the TOC line and the Part II Item 7A heading), so
no end marker exists after the true MD&A start at all.
The frozen span therefore contains no MD&A whatsoever:
it is Item 1 (Business) through Item 7's
incorporation-by-reference line, and surveying it would
survey the wrong text. The freeze is REJECTED by the
mechanical verification in
`fetch_annual_mda_21_1.verify_frozen_span`: a frozen span
that contains a second heading occurrence of the start
marker strictly inside it has swallowed later document
structure (the first such occurrence here is at 67943,
another Item 1 cross-reference; the span also swallows
the Part II Item 7 incorporation line at 150472), which
proves the start was not the section heading. XOM is
therefore UNKNOWN with that exact reason, not surveyed;
widening the classifier (e.g. adding ":") would not
rescue it either, since no end marker exists after the
true start. The rejected spans stay in the fixture as the
audit trail.

### The survey — NEGATIVE, with evidence

The control PASSES: the Toyota exhibit carries 4
"Forecast" tokens, and the Table A region counts exactly
its five rows — Sales revenues, Operating income, Income
before income taxes, Net income attributable to Toyota
Motor Corporation, Earnings per share attributable to
Toyota Motor Corporation - Basic — each with a numeric
value. Had the control failed, the detector would have
been broken and the survey would have stopped with no
verdict.

No frozen MD&A passes. The evidence, with the same
columns as 18.3/19.1/20.1 plus the new "revision-table
presence" column:

| Filer | MD&A chars | "Forecast" tokens | "forecast" any case | "outlook" | Outlook-header tables | Historical tables | Prose guidance figures | Revision table | Finding |
|---|---|---|---|---|---|---|---|---|---|
| NVDA | 34,156 | 0 | 1 | 0 | 0 | Consolidated Statements ×1 | 0 | no | no guidance at all; historical tables only |
| AMZN | 46,350 | 0 | 4 | 0 | 0 | Consolidated Statements ×2 | 0 | no | no guidance at all; historical tables only |
| GOOGL | 17,531 | 0 | 0 | 0 | 0 | 0 | 0 | no | no guidance at all |
| META | 60,627 | 0 | 1 | 1 | 0 | Consolidated Statements ×3 | 0 | no | prose outlook only; historical tables only |
| JPM | — | — | — | — | — | — | — | — | UNKNOWN — end marker never a section heading |
| JNJ | — | — | — | — | — | — | — | — | UNKNOWN — start marker absent from the whole filing |
| XOM | — | — | — | — | — | — | — | — | UNKNOWN — frozen span rejected, holds no MD&A |
| PG | — | — | — | — | — | — | — | — | UNKNOWN — start marker never a section heading |

All four surveyed MD&A sections carry ZERO "Forecast"
tokens — not one token in 158,664 surveyed characters —
so there is no region for the detector to pass on and no
region for the revision-table field to anchor on. The
case-insensitive "forecast" hits are demand and tax prose:
NVDA's single hit is "forecasts of future customer
demand" (inventory and capacity purchase commitments);
AMZN's four are "forecasted customer demand", "forecasted
earnings" and "forecasts of income and loss"; META's
single hit is "forecasted income (loss) before
provision". META's single "outlook" is "business outlook"
in an impairment-assessment sentence ("the investee's
financial condition and business outlook"), not a
guidance outlook. GOOGL and XOM's non-surveyed sections
aside, GOOGL carries no "forecast", no "outlook", no
"Forecast" and no Consolidated Statements mention at all
in its 17,531-character MD&A.

### The revision-table field — measured, trivially "no" everywhere

The new per-filer field asks whether the MD&A contains a
table comparing a prior forecast with the current forecast
(a "Prior/Previous Forecast" header token plus at least
two distinct row labels with numeric values in the
detector's region — survey field only, no revision is
parsed). In wave 2 the answer is "no" for all four
surveyed filers, trivially: with 0 "Forecast" tokens there
are 0 "Prior/Previous Forecast" tokens and 0 regions to
test. The field is proven on synthetic text instead
(`test_revision_table_present_on_prior_forecast_header`,
`test_revision_table_absent_without_prior_header_or_labels`):
a "Prior Forecast" header with two labelled rows counts,
a "Forecast" column without a prior header does not, and
a prior header with fewer than two labelled rows does not.
Its limitation is fixed in the survey script: only the
literal "Prior/Previous Forecast" header shape counts — a
"Forecast" column next to a "Prior year" actuals column,
or a revision described in prose, is NOT counted.

No second filer is selected, so there is no second-stage
shape-rules commit and no parse commit this round — the
selection rule is fixed (first passing filer in NVDA, AMZN,
GOOGL, META, JPM, JNJ, XOM, PG order), and there is no
passing filer to shape. The win condition is the completed
survey: control passing, four MD&A sections surveyed, four
UNKNOWN with exact reasons, the negative published with
evidence. That is the win recorded here — the survey, not
a found table. Guidance stays Toyota-only under the fixed
detector, and the negative now stands across 12 filers: the
4 from 20.1 (AAPL, SAP surveyed; MSFT, ASML UNKNOWN) and
the 8 from wave 2 (NVDA, AMZN, GOOGL, META surveyed; JPM,
JNJ, XOM, PG UNKNOWN) — 6 MD&A sections surveyed, 6
UNKNOWN, 0 forecast tables.

### What did not change

Scores, stances and agreement rates are identical on all
eight filers — the survey never feeds a stance — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3 and
20.1 verdicts are unchanged. The only changes in the eval
output are the new `round_21_1` section and the run date.
The eight wave-2 annual-MD&A fixtures are new; both
guidance fixtures are byte-unchanged; the lexicon is
UNCHANGED; the detector is UNCHANGED (imported from 18.3,
not rewritten); the extraction is UNCHANGED (imported from
20.1, not rewritten) apart from the added frozen-span
verification, which rejects a span rather than widening
any rule; no rule was widened to make any filer pass.

### What still keeps this from being the most advanced, and why

Guidance is still Toyota-only under the fixed detector —
and wave 2 makes the constraint sharper, not weaker: four
more of the largest US filers carry no "Forecast" token at
all in their MD&A, so the detector has nothing to read.
But half the wave-2 survey never reached the detector:
four of eight filers are UNKNOWN on marker mechanics, not
on substance — JPM and PG on a punctuated heading the
classifier reads as a mention, JNJ on a differently-worded
Item 7 title, XOM on an incorporation-by-reference
structure the fixed markers cannot express at all. The
extraction rule, not the filings, is now the binding
constraint on the annual-filing survey: the negative
stands over 6 surveyed MD&A sections, but 6 of 12 filers
were never surveyed, and any future wave inherits the same
heading-occurrence repair unless the protocol is rewritten
to name it. The 30-title combined read still stands at
9/30 with 21 titles None, the revision history is still
one quarter deep and Table A only (20.2's job, now done),
and the figure rule now reads "up 12 percent" spelled out
(20.3's job, now done) — the next second table needs
either a protocol decision on "Outlook" headers, a new
exhibit type, or a rewritten extraction rule, not another
re-read of these twelve filings.

## Round 21.2: sentiment figure rule on wave-2 MD&A passages + EDGAR item-title diagnostic — WIN (the measurement is published; the diagnostic reads 0/16)

Protocol §21.2 (pre-registered in
`docs/round-21-protocol.md`): the UNCHANGED 17.1 figure
rule (+20.3 spelled-out rule) is measured on the 8 frozen
wave-2 MD&A passages from 21.1, alongside the 4-exhibit
19.3 baseline, and — as a pre-registered diagnostic — on
frozen EDGAR item titles from the 11.1 headline feed. The
rule is frozen: no widening, no lexicon change, no
threshold change. The scorers are the SAME live ones as
19.3 (negation-aware lexicon 16.2 + unified figure rule
17.1, channel (a) only, combined via 18.1); the lexicon is
UNCHANGED; the figure rule is UNCHANGED.

### The passages — 4 scored, 4 UNKNOWN, none gains a score

The passage is the first 600 characters of the frozen
MD&A section. The protocol names the passages but not
their anchor: the 19.3 passage is 600 characters after
the title span, and the MD&A exhibits carry no title span,
so the fixed anchor is the start of the frozen section
and the width is unchanged. A whole-section scan was NOT
used: channel (a) returns the FIRST percentage-plus
direction-word in the text, so over a 34,000–60,000
character section the result would be whichever mention
comes first in document order, not a passage read.

| Filer | Passage figure | Passage combined | Reason |
|---|---|---|---|
| NVDA | None | None | both_none |
| AMZN | None | None | both_none |
| GOOGL | None | None | both_none |
| META | None | None | both_none |
| JPM | — | — | UNKNOWN (no frozen MD&A passage) |
| JNJ | — | — | UNKNOWN (no frozen MD&A passage) |
| XOM | — | — | UNKNOWN (no frozen MD&A passage) |
| PG | — | — | UNKNOWN (no frozen MD&A passage) |

All four scored passages read None on both components:
their openings are the section heading plus the standard
"read in conjunction with" preamble — no figure, no
direction word, no lexicon word. The passage read goes
4 -> 8 scored exhibits, not 12: only 4 of the 8 wave-2
filers have a frozen passage, and the other four are
UNKNOWN with 21.1's exact reasons. The 19.3 baseline
sits alongside, recomputed with the live scorers: 4
exhibits, 4 scored, 1 gained (AAPL Q3 2026, whose
passage gained a figure score in 20.3).

### The diagnostic — 0/16 on figure, combined and lexicon alike

The diagnostic freezes the 11.1 feed's in-window 8-K/6-K
headlines for every filer the programme tracks (13
filers, 30-day window, as_of 2026-12-09) and runs the
same unchanged rule over them. The read rate is 0/16 on
figure, combined and lexicon alike: every frozen title is
a filed-form item title ("Form 8-K - Item 8.01 Other
Events; Item 9.01 Financial Statements and Exhibits",
"Form 6-K - Report of foreign private issuer") carrying
no figure, no direction word and no lexicon word at all.
That is the published finding, not a failure: the 11.1
feed cannot feed the title read at any volume, because
its titles are not news headlines.

Two protocol defects are documented, never silently
fixed. First, the pre-registered 60 frozen titles are
not reachable: the feed yields 16 in-window headlines
across all 13 tracked filers at the build-date as_of,
and 24 even at the earnings-season as_of (2026-11-27, 41
items) — no 30-day window over the tracked universe
reaches 60, and the filer set was not widened to hit
it. Second, only 4 of the 8 wave-2 filers have a frozen
passage (defect 2 above).

### What did not change

Scores, stances and agreement rates are identical — the
passage scores are reported alongside the title read,
never merged into it — and the 13.3, 14.2, 14.3, 15.1,
15.2, 15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1,
18.2, 18.3, 19.1, 19.2, 19.3, 20.1, 20.2, 20.3 and 21.1
verdicts are unchanged. The only changes in the eval
output are the new `round_21_2` section and the run date.
The eight wave-2 MD&A fixtures are byte-unchanged; the
new item-titles fixture carries 16 frozen headlines; the
lexicon is UNCHANGED; the figure rule is UNCHANGED. The
19.3 baseline is recomputed, not re-typed, and its
numbers move only as the live rule already moved them
in 20.3.

### What still keeps this from being the most advanced, and why

The passage read now reaches 8 exhibits, but all four
new ones are boilerplate openings — the MD&A body
behind the heading was never read, because the fixed
600-char window at the section start lands on the
preamble every time. The title read still stands at
9/30 on the frozen fixture, and the diagnostic has now
closed the one feed that might have fed it: the 11.1
headlines are filed-form item titles, not news
headlines, and there is no other title source in the
programme. The next title gain needs either a real
headline source (none exists in the programme) or a
passage anchor inside the MD&A body (a protocol
decision, not a re-read) — not another run of the same
rule over the same openings.

### README delta-chain reconciliation (21.2)

The 21.2 entry (+12) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 22.3: MD&A body read — WIN (the measurement is published; the body reads 4/30 on figure, 24/30 combined)

Protocol §22.3 (pre-registered in
`docs/round-22-protocol.md`): the UNCHANGED 17.1 figure
rule (+20.3 spelled-out rule) is measured over the MD&A
body — fixed 2,000-character chunks 1–5 after the 600-char
preamble the 21.2 passage already read (chars 600–10,600)
— for the 8 surveyed frozen MD&A exhibits (4 from 20.1,
4 from 21.1). The rule is frozen: no widening, no lexicon
change, no threshold change. The scorers are the SAME live
ones as 19.3/21.2 (negation-aware lexicon 16.2 + unified
figure rule 17.1, channel (a) only, combined via 18.1);
the lexicon is UNCHANGED; the figure rule is UNCHANGED.
Body scores are reported ALONGSIDE the passage read, never
merged into it.

### The body read — 6 scored exhibits, 30 chunks, 4 figure reads

Chunking is required, not a whole-section scan: channel
(a) returns the FIRST percentage-plus-direction-word in
the text, so a whole-section scan over a
17,000–86,000-character section would report whichever
mention comes first in document order, not a body read.
The pre-registered 40 chunk reads assume 8 frozen
exhibits, but only 6 have frozen MD&A — MSFT and ASML
are UNKNOWN in 20.1 (no frozen `mda_text`) — so the
mechanical read is 30 chunks, recorded in the eval
result, never repaired by hand-filling text. All 6 scored
exhibits carry more than 10,600 characters, so every one
of the 30 chunks is a full 2,000 characters.

| Exhibit | Chunk [chars] | Figure | Combined | Reason |
|---|---|---|---|---|
| AAPL | 1 [600:2600] | None | -1.0 | lexicon_only |
| AAPL | 2 [2600:4600] | None | 1.0 | lexicon_only |
| AAPL | 3 [4600:6600] | None | None | both_none |
| AAPL | 4 [6600:8600] | None | -1.0 | lexicon_only |
| AAPL | 5 [8600:10600] | None | -1.0 | lexicon_only |
| MSFT | — | — | — | UNKNOWN (no frozen MD&A body) |
| SAP | 1 [600:2600] | None | 1.0 | lexicon_only |
| SAP | 2 [2600:4600] | None | 1.0 | lexicon_only |
| SAP | 3 [4600:6600] | None | 1.0 | lexicon_only |
| SAP | 4 [6600:8600] | None | 1.0 | lexicon_only |
| SAP | 5 [8600:10600] | None | 1.0 | lexicon_only |
| ASML | — | — | — | UNKNOWN (no frozen MD&A body) |
| NVDA | 1 [600:2600] | None | 1.0 | lexicon_only |
| NVDA | 2 [2600:4600] | None | 0.0 | lexicon_only |
| NVDA | 3 [4600:6600] | None | -1.0 | lexicon_only |
| NVDA | 4 [6600:8600] | 1.0 | 1.0 | agreement |
| NVDA | 5 [8600:10600] | 1.0 | None | component_disagreement |
| AMZN | 1 [600:2600] | None | 1.0 | lexicon_only |
| AMZN | 2 [2600:4600] | None | 0.0 | lexicon_only |
| AMZN | 3 [4600:6600] | None | 1.0 | lexicon_only |
| AMZN | 4 [6600:8600] | None | 1.0 | lexicon_only |
| AMZN | 5 [8600:10600] | None | 1.0 | lexicon_only |
| GOOGL | 1 [600:2600] | None | 1.0 | lexicon_only |
| GOOGL | 2 [2600:4600] | None | -1.0 | lexicon_only |
| GOOGL | 3 [4600:6600] | None | 1.0 | lexicon_only |
| GOOGL | 4 [6600:8600] | None | -1.0 | lexicon_only |
| GOOGL | 5 [8600:10600] | None | -1.0 | lexicon_only |
| META | 1 [600:2600] | None | None | both_none |
| META | 2 [2600:4600] | 1.0 | None | component_disagreement |
| META | 3 [4600:6600] | 1.0 | 1.0 | agreement |
| META | 4 [6600:8600] | None | None | both_none |
| META | 5 [8600:10600] | None | None | both_none |

The body carries direction evidence the 600-char preamble
never did. The four figure reads are NVDA chunk 4 ("up
65%", large), NVDA chunk 5 ("up 41%", large), META chunk 2
("increase 22%", large) and META chunk 3 ("increase 6%",
medium) — each the first percentage-plus-direction-word
in its chunk, exactly as channel (a) defines it. Two of
the four abstain on the 18.1 tie-break: NVDA chunk 5
(lexicon 0.0 vs figure +1.0) and META chunk 2 (lexicon
−1.0 vs figure +1.0) — the disagreement is preserved in
the record, not hidden. The 0.0 combined scores (NVDA
chunk 2, AMZN chunk 2) are the live lexicon's
equal-pos-neg vote, not missing scores. Read rates over
the 30 chunks: figure 4/30, combined 24/30, lexicon
26/30. There is no pass/fail on the rate — the published
measurement is the win.

### What did not change

Scores, stances and agreement rates are identical — the
body scores are reported alongside the passage read, never
merged into it — and the 13.3, 14.2, 14.3, 15.1, 15.2,
15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2,
18.3, 19.1, 19.2, 19.3, 20.1, 20.2, 20.3, 21.1 and 21.2
verdicts are unchanged. The only changes in the eval
output are the new `round_22_3` section and the run date.
The eight MD&A fixtures are byte-unchanged; the lexicon
is UNCHANGED; the figure rule is UNCHANGED.

### What still keeps this from being the most advanced, and why

The body read reaches 30 chunks, but only 4 of them carry
a figure — the rule still reads the MD&A body through a
single percentage-plus-direction-word per 2,000
characters, and 26 of 30 chunks score on the lexicon
alone, which is a bag-of-words vote over prose that was
written to be unquotable. The figure rule's blindness is
now measured, not assumed: the body behind the heading
does contain figures ("up 65%"), but channel (a) only
fires when a percentage sits within 3 tokens of a
direction word, and most MD&A percentages sit next to
nouns, not direction words. The next gain needs either a
new channel the protocol has not pre-registered (a
protocol decision, not a re-read) or a different text
source altogether — not another run of the same rule over
the same chunks.

### README delta-chain reconciliation (22.3)

The 22.3 entry (+15) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 23.2: PG/JPM punctuated-heading classifier fix — PARTIAL (PG converts and is surveyed; JPM stays UNKNOWN with the corrected reason)

Protocol §23.2 (pre-registered in
`docs/round-23-protocol.md`): the 21.1 survey left JPM and
PG UNKNOWN for the same mechanical defect — the real
section heading is punctuated with a period, which the
20.1 classifier reads as a cross-reference mention. This
round fixes the classifier in
`scripts/fetch_annual_mda_20_1.py` only (finding 7), re-
freezes JPM + PG from the SAME filings (accessions
verified against the 21.1 fixtures: JPM
0001628280-26-008131, PG 0000080424-26-000103), re-runs
the 21.1 survey over the re-frozen fixtures, and extends
the 22.3 body read to the two new exhibits. The 18.3
detector is untouched, the figure/lexicon scorers are
untouched, no frozen fixture is changed (only the two new
2026-12-10 fixtures are added), and `guidance_for_record`
is untouched.

### The diagnosis (Step 1, before any fix was written)

The pre-registered decision rule (§23.2) says a punctuated
occurrence counts as a heading iff the punctuation is
immediately followed by a line break and the next
non-blank line is body prose belonging to that section.
That condition can never fire on the frozen text: the
flattening (`toolkit.guidance.html_to_text`) collapses
every whitespace run to one space, so the flattened text
carries NO line breaks at all — verified live 2026-12-10:
0 newline characters in the JPM (1,410,406 chars), PG
(342,715 chars) and MSFT (357,668 chars) filings. The
implemented rule is the rule's faithful flattened-text
equivalent: look past the heading-terminating punctuation
("." or the closing quote U+201D) and the whitespace after
it, and classify by what follows — a digit is a TOC page
number, a parenthesised citation or a lower-case
continuation is a cross-reference, an index subsection
label is a label, and a capital-letter sentence is body
prose. A comma, opening paren or dash after a marker is a
mid-sentence continuation, never a heading terminator, so
only "." and U+201D are looked past. The rule is applied
mechanically to every occurrence of every filer, never
tuned per filer to force a conversion.

Inspected text — the exact characters following the
punctuation, from the filings re-fetched live 2026-12-10:

- PG Item 7 heading (span 112688–112773): `. Forward-
  Looking Statements Certain statements in this report,
  other than purely historical information, including
  estimates, projections, ...` — genuine heading: the
  first MD&A subsection title plus its body prose
  (preceded by `Item 6. Intentionally Omitted. Item 7. `).
- PG Item 7A entry (span 204568–204626): `. The
  information required by this item is incorporated by
  reference to the section entitled Other Information in
  the MD&A and Note 9 to the Consolidated Financial
  Statements. 34 The Procter & Gamble Company Item 8. ...`
  — the genuine Item 7A boundary, bounding the MD&A's end.
- JPM Item 7A entry (span 397253–397311): `. Refer to the
  Market Risk Management section of Management's
  discussion and analysis on pages 133-142 for a
  discussion of quantitative and qualitative disclosures
  about market risk. 33 Parts II and III Item 8. ...`
- JPM Item 7 listing entry (span 396856–396941): `.
  Management's discussion and analysis of financial
  condition and results of operations, entitled
  "Management's discussion and analysis," appears on
  pages 46-160. ...`
- MSFT end-marker occurrence (span 41140–41198): `”
  (Part II, Item 7A of this Form 10-K). Readers are
  cautioned not to place undue reliance on
  forward-looking statements, ...` — a citation, not a
  heading. Its real Item 7A heading is letter-spaced
  (`ITEM 7A. QUANTITATIVE AND QUALITAT IVE DISCLOSURES
  ABOUT MARKET RISK`) at offset 226962, followed by
  `RISKS We are exposed to ...` body prose.

### PG converts; JPM does not

PG freezes 112688–204568 (91,880 chars, 0 prose guidance
figures) and is surveyed: 0 "Forecast" tokens, 0
"forecast" any case, 1 "outlook", 0 outlook-header
tables, revision table no — no tabular forecast, and the
survey outcome stays NEGATIVE (expected).

JPM does NOT convert, and the diagnosis found why the
protocol's premise was wrong: JPM's supposed start
heading (span 243110–243195, read as a heading by the
20.1 rule) is an Item 1 cross-reference sentence —
`... is provided in the Management's discussion and
analysis of financial condition and results of operations
section of this Form 10-K ("Management's discussion and
analysis" or "MD&A") under the heading "Business Segment
& Corporate Results," which begins on page 46, and in
Note 32. Competition JPMorganChase ...` — and the real
MD&A heading is ABSENT from the flattened text: the MD&A
body opens on page 46 with the running header `46
JPMorgan Chase & Co./2025 Form 10-K` followed directly by
`EXECUTIVE OVERVIEW`, no Item 7 title line printed there.
So no end-marker occurrence exists after the true MD&A
start either (all three precede it). The fixed rule's
freeze attempt (243110–397253) is rejected by the 21.1
mechanical verification — a second heading occurrence of
the start marker, at 396856, strictly inside the span —
so JPM stays UNKNOWN with that corrected reason. JPM is
UNKNOWN on two independent counts; rescuing it needs a
different extraction (e.g. Item 8 as the end marker), a
Round 24 protocol item, not a §23.2 tweak. Forcing JPM
would survey non-MD&A text — the 21.1 finding-6 failure
mode — so it is not forced.

MSFT stays UNKNOWN: the decision rule, applied to its
end-marker occurrence followed by "”", does not convert
it (a citation follows), and its real heading is
letter-spaced, which the fixed markers do not match. JNJ
and XOM stay UNKNOWN with their reasons unchanged. ASML
stays UNKNOWN (20-F markers, a different defect, out of
scope).

### No-regression verification

Verified live over all 12 filings before the fix was
committed: the fixed classifier changes NO
previously-surveyed filer's span — AAPL, SAP, NVDA, AMZN,
GOOGL, META freeze with identical start/end spans — and
MSFT, ASML, JNJ and XOM keep their verdicts. The only
classification changes in all 12 filings are the four
punctuated-heading occurrences: PG start 112688 + PG end
204568 (mention → heading) and JPM listing entry 396856 +
JPM Item 7A entry 397253 (mention → heading, which is
what lets the verification reject JPM's span). The Toyota
control still passes (4 "Forecast" tokens, 5 Table A
rows).

### The survey re-run — 5 surveyed, outcome NEGATIVE

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Revision table | Verdict |
|---|---|---|---|---|---|---|---|
| NVDA | 34,156 | 0 | 1 | 0 | 0 | no | no tabular forecast |
| AMZN | 46,350 | 0 | 4 | 0 | 0 | no | no tabular forecast |
| GOOGL | 17,531 | 0 | 0 | 0 | 0 | no | no tabular forecast |
| META | 60,627 | 0 | 1 | 1 | 0 | no | no tabular forecast |
| PG | 91,880 | 0 | 0 | 1 | 0 | no | no tabular forecast |
| JPM | — | — | — | — | — | — | UNKNOWN (frozen span rejected) |
| JNJ | — | — | — | — | — | — | UNKNOWN (start marker absent) |
| XOM | — | — | — | — | — | — | UNKNOWN (frozen span rejected) |

### The body read extends to PG — 35 chunks, figure 4/35

The protocol pre-registers 40 chunk reads "if both
land" — the expected SCORED count (8 scored exhibits ×
5). Only PG landed, so the mechanical read is 35 chunks
(7 scored × 5), not 40; the shortfall is JPM, recorded
not repaired. The 22.3 rates over the same 30 chunks are
unchanged (figure 4/30, combined 24/30, lexicon 26/30).

| Exhibit | Chunk [chars] | Figure | Combined | Reason |
|---|---|---|---|---|
| PG | 1 [600:2600] | None | 1.0 | lexicon_only |
| PG | 2 [2600:4600] | None | -1.0 | lexicon_only |
| PG | 3 [4600:6600] | None | 1.0 | lexicon_only |
| PG | 4 [6600:8600] | None | 1.0 | lexicon_only |
| PG | 5 [8600:10600] | None | None | both_none |
| JPM | — | — | — | UNKNOWN (frozen span rejected) |

PG's 5 chunks read figure 0/5, combined 4/5, lexicon
4/5 (chunks 1–4 lexicon-only, chunk 5 both None) — PG's
MD&A body carries no percentage-plus-direction-word in
the 600–10,600 window. Read rates over the 35 chunks:
figure 4/35, combined 28/35, lexicon 30/35. There is no
pass/fail on the rate — the published measurement is the
win, and the verdict is PARTIAL because the
pre-registered win condition (JPM and PG surveyed) is met
for PG only.

### What did not change

Scores, stances and agreement rates are identical — the
re-run and the extended body read are reported alongside
the 21.1/22.3 results, never merged into them — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3,
20.1, 20.2, 20.3, 21.1, 21.2 and 22.3 verdicts are
unchanged. The only changes in the eval output are the
new `round_23_2` section and the run date. The ten older
MD&A fixtures are byte-unchanged; the lexicon is
UNCHANGED; the figure rule is UNCHANGED; the 18.3
detector is UNCHANGED.

### What still keeps this from being the most advanced, and why

Two things, both now measured rather than assumed. First,
JPM is still unsurveyed — and the blocker is not the
punctuation the protocol named, but the heading itself:
the Item 7 title is never printed over JPM's MD&A body in
the flattened text, and the classifier's "followed by
body prose" rule still misreads an Item 1
cross-reference as a heading (span 243110). Any fix that
only looks at what FOLLOWS a marker cannot see that the
marker sits inside a sentence; the next gain needs a rule
that looks at what PRECEDES it, or a different section
boundary altogether — a protocol decision, not a
re-read. Second, the figure rule still reads the MD&A
body through a single percentage-plus-direction-word per
2,000 characters: PG's five new chunks add zero figure
reads, and the 35-chunk figure rate (4/35) is lower than
the 30-chunk rate (4/30) because the new exhibit carries
no figures at all in the window. The diagnostic for why
26 of 30 chunks did not read is Round 23.3's job, not
this round's.

### README delta-chain reconciliation (23.2)

The 23.2 entry (+22) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 23.3: figure-rule non-read diagnostic — WIN (the measurement is published; all 26 non-reading chunks classified)

Protocol §23.3 (pre-registered in
`docs/round-23-protocol.md`): the 22.3 body read measured
figure 4/30, combined 24/30, lexicon 26/30 over 30 chunks
(6 exhibits × 5). The figure rule is the strictest of the
three, and this round answers, with evidence, why 26 of 30
chunks do not read. It does NOT change the rule: the
diagnostic re-chunks the frozen MD&A exactly as 22.3
(chars 600–10,600, fixed 2,000-character chunks 1–5),
re-runs the FROZEN scorers (negation-aware lexicon 16.2 +
unified figure rule 17.1 + 20.3 spelled-out rule, channel
(a) only, combined via 18.1), and classifies every
non-reading chunk by cause. The sanity gate runs FIRST:
the fresh body read must reproduce the published 22.3
reads exactly — chunk text plus all three scores per
chunk, the read-rate totals, the same four figure reads —
before any classification is published. It does: 0
per-chunk mismatches over the 30 published chunks.

### The classification — 26 non-reading chunks, 4 causes

| Exhibit | Chunk [chars] | Cause | Evidence |
|---|---|---|---|
| AAPL | 1 [600:2600] | (a) | no percentage token, no direction word |
| AAPL | 2 [2600:4600] | (c) | direction: down |
| AAPL | 3 [4600:6600] | (c) | direction: higher ×5 |
| AAPL | 4 [6600:8600] | (c) | direction: higher ×7 |
| AAPL | 5 [8600:10600] | (c) | direction: higher ×3, increase |
| MSFT | — | — | UNKNOWN (no frozen MD&A body) |
| SAP | 1 [600:2600] | (c) | direction: grew, higher |
| SAP | 2 [2600:4600] | (d) window | 44%, 22%; direction: grew; nearest 176 tokens |
| SAP | 3 [4600:6600] | (c) | direction: rise |
| SAP | 4 [6600:8600] | (c) | direction: rise |
| SAP | 5 [8600:10600] | (d) window | 10%, 11%, 29%, 25%; direction: lower; nearest 30 tokens |
| ASML | — | — | UNKNOWN (no frozen MD&A body) |
| NVDA | 1 [600:2600] | (a) | no percentage token, no direction word |
| NVDA | 2 [2600:4600] | (d) window | 25%; direction: higher, rise; nearest 10 tokens |
| NVDA | 3 [4600:6600] | (c) | direction: increase |
| NVDA | 4 [6600:8600] | — (reads) | figure 1.0 ("up 65%", large) |
| NVDA | 5 [8600:10600] | — (reads) | figure 1.0 ("up 41%", large) |
| AMZN | 1 [600:2600] | (c) | direction: rise |
| AMZN | 2 [2600:4600] | (c) | direction: increase ×2 |
| AMZN | 3 [4600:6600] | (c) | direction: decrease, lower, increase ×2 |
| AMZN | 4 [6600:8600] | (c) | direction: increase ×2 |
| AMZN | 5 [8600:10600] | (c) | direction: higher, lower |
| GOOGL | 1 [600:2600] | (a) | no percentage token, no direction word |
| GOOGL | 2 [2600:4600] | (c) | direction: higher, lower, increase ×3 |
| GOOGL | 3 [4600:6600] | (c) | direction: increase |
| GOOGL | 4 [6600:8600] | (a) | no percentage token, no direction word |
| GOOGL | 5 [8600:10600] | (a) | no percentage token, no direction word |
| META | 1 [600:2600] | (a) | no percentage token, no direction word |
| META | 2 [2600:4600] | — (reads) | figure 1.0 ("increase 22%", large) |
| META | 3 [4600:6600] | — (reads) | figure 1.0 ("increase 6%", medium) |
| META | 4 [6600:8600] | (a) | no percentage token, no direction word |
| META | 5 [8600:10600] | (a) | no percentage token, no direction word |

Cause counts over the 26 non-reading chunks: (a) 8 — no
percentage token and no direction word; (b) 0 — no chunk
carries a percentage token without a direction word
anywhere in it; (c) 15 — direction word(s) present, no
percentage token; (d) 3 — both present but the rule
returns None. Cause (a) is the neither-present cell: the
protocol's (c) names the direction-present / no-percentage
cell, so (a) and (c) partition the no-percentage chunks
between them.

### Why the three (d) chunks do not read

All three (d) chunks fail on the window, not the
magnitude band: no direction word sits within 3 tokens
of any percentage token. The miss is measured, not
asserted — the nearest direction word is 10 tokens away
in NVDA chunk 2 ("25%" vs "higher"/"rise"), 176 tokens
away in SAP chunk 2 ("44%", "22%" vs "grew"), and 30
tokens away in SAP chunk 5 ("10%", "11%", "29%", "25%"
vs "lower"). No chunk fails on the magnitude band: no
direction-carrying percentage in the 30 chunks is below
the 1% noise band (the noise-band branch is proven on a
synthetic chunk only, as is cause (b), which never occurs
in the frozen run). The range guard cannot cause a
channel-(a) non-read by construction: it excludes
currency figures from metric attachment, and channel (a)
is defined on the percentage + direction word alone and
requires no figure at all — so it never appears as a
sub-cause. The "other" sub-cause is a defensive branch
only and counts 0 on the frozen run: the window and the
noise band are the exhaustive None paths for channel (a)
with no previous-quarter title.

The finding that matters for any future widening: the
figure rule's blindness is now a shape, not a suspicion.
Fifteen chunks carry direction words with nothing to
attach them to — the prose says "higher" or "increase"
with no percentage in the same 2,000 characters — and
three more carry percentages whose direction words sit
10–176 tokens away, far outside the 3-token window.
Eight chunks carry neither token kind at all. A widening
would have to reach one of those three shapes (a wider
window, a percentage-free direction read, or a
direction-free percentage read), and each would move
previously-published scores — which is why a widening,
if the diagnostic justifies one, is a Round 24 PR with
its own pre-registration and a frozen re-eval, not an
edit here.

### What did not change

Scores, stances and agreement rates are identical — the
diagnostic classifies the 22.3 reads, it does not
re-score them — and the 13.3, 14.2, 14.3, 15.1, 15.2,
15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2,
18.3, 19.1, 19.2, 19.3, 20.1, 20.2, 20.3, 21.1, 21.2
and 22.3 verdicts are unchanged. The only change in the
eval output is the new `round_23_3` section; the run date
is unchanged (2026-12-10). The eight MD&A fixtures are
byte-unchanged; the lexicon is UNCHANGED; the figure rule
is UNCHANGED. The published 22.3 section is the
reproduction target, not an input to edit — the eval
output's `round_22_3` is identical to the published
record.

### What still keeps this from being the most advanced, and why

The diagnostic names the blindness but does not cure
it: 26 of 30 chunks still score on the lexicon alone or
not at all, and the rule still reads the MD&A body
through a single percentage-plus-direction-word per
2,000 characters. The next gain is now a protocol
decision with three named shapes and their costs — a
wider window risks attaching a percentage to a direction
word from a different sentence, a percentage-free
direction read risks scoring prose that states no
magnitude, and a direction-free percentage read risks
scoring a bare number with no sign — and none of them
can be taken without a pre-registered Round 24 re-eval
proving no previously-published score moves except the
intended conversions.

### README delta-chain reconciliation (23.3)

The 23.3 entry (+15) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 24.2: HTML-structure fix for JPM/MSFT — PARTIAL (MSFT converts and is surveyed; JPM stays UNKNOWN with the corrected reason)

Protocol §24.2 (pre-registered in
`docs/round-24-protocol.md`): the 20.1 flattened-text
classifier leaves JPM and MSFT UNKNOWN for defects the
flattening itself causes — MSFT's real Item 7A heading is
letter-spaced in the flattened text, and JPM's real MD&A
heading is not the Item 7 marker at all. This round reads
the HTML STRUCTURE beside the classifier — which is NOT
weakened or re-tuned — in a new stdlib-only module
(`toolkit/html_headings.py`, `html.parser` only, no new
core dependency), re-freezes JPM + MSFT from the SAME
filings (accessions verified against the 23.2/20.1
fixtures: JPM 0001628280-26-008131, MSFT
0001193125-26-323660), re-runs the 20.1 and 21.1 surveys
over the re-frozen fixtures, and extends the 22.3 body
read to the two new exhibits. The 18.3 detector is
untouched, the figure/lexicon scorers are untouched, no
frozen fixture is changed (only the two new 2026-12-11
fixtures are added), and `guidance_for_record` is
untouched.

### The diagnosis (Step 1, before any fix was written)

The flattened text destroys exactly the structure that
carries the two headings: `toolkit.guidance.html_to_text`
collapses every whitespace run to one space, so the
flattened text carries NO line breaks at all — verified
live 2026-12-10: 0 newline characters in the JPM, PG and
MSFT filings — and the HTML parser that flattens the
filing joins inline elements with no separator, so a word
split across two `<span>` elements comes out split in
the flattened text. No line-break rule and no
whitespace-insensitive search of the flattened text can
locate either heading: MSFT's block text also matches the
Table of Contents entry, and JPM's title text recurs as
the running header on every MD&A page (50 flattened
occurrences). So the mapping is by HTML position
(provenance): each block's flattened span is found by
replaying the standard pipeline
(`html_to_text` + `redact_contact_emails` +
`normalize_text`) while tracking, per character, the
HTML offset it came from, and a mapping is accepted only
when the whitespace-insensitive form of the mapped slice
equals the block text. The provenance replay is
byte-identical to the standard pipeline on all 12 live
filings.

Inspected HTML — the exact structure, from the filings
re-fetched live 2026-12-10:

- MSFT Item 7A heading: `<p
  id="item_7a_quantitative_qualitative_disclos">` at HTML
  offset 1661456 (block 1301 of 5420), two child
  `<span>` elements — `ITEM 7A. QUANTITATIVE AND
  QUALITAT` + `IVE DISCLOSURES ABOUT MARKET RISK` —
  joined without a separator the end marker is recovered
  whole, mapping to flattened span (226962, 227030); the
  marker proper is (226971, 227030). The Table of
  Contents occurrence is `<a
  href="#item_7a_quantitative_qualitative_disclos">`
  pointing at this element — the link confirms the
  heading structurally. Item 7's heading is the sibling
  `<p id="item_7_managements_discussion_analysis_f">`
  (block 683), flattened (175704, 175797); the flattened
  classifier already found the start there
  (175712–175797).
- JPM MD&A heading: `<div><div><span style="...
  font-size:12pt; font-weight:700 ...">Management's
  discussion and analysis</span></div></div>` at HTML
  offset 2059314 (block 1911 of 26657); previous block the
  page number `45`, next block the intro paragraph `The
  following is Management's discussion and analysis of
  the financial condition and results of operations
  ("MD&A") of JPMorganChase for the year ended December
  31, 2025. ...`, mapping to flattened span
  (434084, 434120). The full Item 7 marker never occurs
  as a body heading — only the Table of Contents entry
  (239155), the Item 1 cross-reference (243110), the Part
  II pointer (396856) and the incorporation line
  (396943).

### MSFT converts; JPM does not

MSFT freezes 175712–226971 (51,259 chars, 0 prose
guidance figures) and is surveyed: 0 "Forecast" tokens, 1
"forecast" any case, 1 "outlook", 0 outlook-header
tables — no tabular forecast, and the 20.1 survey outcome
stays NEGATIVE (expected). The frozen text starts with
the Item 7 heading and ends `...48 PART II Item 7A ITEM
7A. ` — the same tail shape as the PG/AAPL/META frozen
texts, which also end `Item 7A. ` — and contains no
`Quantitative and Qualitative`, so no non-MD&A text is
surveyed.

JPM does NOT convert, and the diagnosis found why the
protocol's premise was wrong in a second way: the MD&A
heading IS located in the HTML structure — the
short-form bold title block, flat 434084–434120 — but no
Item 7A end boundary exists after the true MD&A start in
ANY representation: a whitespace-insensitive search over
the whole flattened filing finds the end marker only at
239254, 397253 and 397434, all before 434084, and the
only raw-HTML "Quantitative" occurrences after the title
block are body prose (`Quantitative and qualitative
risks are assessed...`) and an XBRL tag name. Item 7A is
satisfied by the MARKET RISK MANAGEMENT subsection
inside the MD&A (flattened 715343). So no end boundary
exists for a frozen span — no span is frozen and no
Item 8 substitution is made (not pre-registered; that
would be tuning the extraction to force a conversion).
JPM stays UNKNOWN with that corrected reason. Forcing
JPM would survey non-MD&A text — the 21.1 finding-6
failure mode — so it is not forced.

### No-regression verification

Verified live over all 12 filings before the fix was
committed: the HTML reader agrees with every
previously-surveyed filer's frozen span — AAPL, SAP,
NVDA, AMZN, GOOGL, META and PG freeze with identical
start/end spans (PG's punctuated headings are found in
HTML structure too: the heading block ends `...
Operations.` and the next block is the subsection title,
which the flattened rule reads as body prose) — and
MSFT, ASML, JNJ and XOM keep their verdicts except for
the intended MSFT conversion. ASML's back-index entries
read as mentions (the next block is the index subsection
label); JNJ's start marker is absent (0 occurrences);
XOM carries 33 heading-shaped start blocks (running
headers) with no unique true start; GOOGL carries a
second Item 7A title block at flat 221271, after its
frozen MD&A end, which does not move its span. The live
flattened runs reproduce the latest fixture per filer
exactly, 12/12. The Toyota control still passes (4
"Forecast" tokens, 5 Table A rows).

### The survey re-runs — MSFT surveyed, outcome NEGATIVE

20.1 re-run (3 surveyed, ASML UNKNOWN):

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Revision table | Verdict |
|---|---|---|---|---|---|---|---|
| AAPL | 17,631 | 0 | 0 | 0 | 0 | no | no tabular forecast |
| MSFT | 51,259 | 0 | 1 | 1 | 0 | no | no tabular forecast |
| SAP | 86,338 | 1 | 6 | 23 | 5 | no | no tabular forecast |
| ASML | — | — | — | — | — | — | UNKNOWN (MD&A heading absent) |

21.1 re-run (5 surveyed, JNJ/JPM/XOM UNKNOWN):

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Revision table | Verdict |
|---|---|---|---|---|---|---|---|
| NVDA | 34,156 | 0 | 1 | 0 | 0 | no | no tabular forecast |
| AMZN | 46,350 | 0 | 4 | 0 | 0 | no | no tabular forecast |
| GOOGL | 17,531 | 0 | 0 | 0 | 0 | no | no tabular forecast |
| META | 60,627 | 0 | 1 | 1 | 0 | no | no tabular forecast |
| PG | 91,880 | 0 | 0 | 1 | 0 | no | no tabular forecast |
| JNJ | — | — | — | — | — | — | UNKNOWN (start marker absent) |
| JPM | — | — | — | — | — | — | UNKNOWN (no end boundary after true MD&A start) |
| XOM | — | — | — | — | — | — | UNKNOWN (frozen span rejected) |

The default 20.1 and 21.1 runs are unchanged — the
published results never move; only the re-runs read the
2026-12-11 fixtures.

### The body read extends to MSFT — 40 chunks, figure 4/40

The protocol pre-registers 40 chunk reads "if both
land" — the expected SCORED count (8 scored exhibits ×
5). Only MSFT landed, so the mechanical read is 40
chunks (8 scored × 5), not 50; the shortfall is ASML
and JPM, recorded not repaired. The 22.3 rates over the
same 30 chunks are unchanged (figure 4/30, combined
24/30, lexicon 26/30); the 23.2 rates over the same 35
chunks are unchanged (figure 4/35, combined 28/35,
lexicon 30/35).

| Exhibit | Chunk [chars] | Figure | Combined | Reason |
|---|---|---|---|---|
| MSFT | 1 [600:2600] | None | 0.0 | lexicon_only |
| MSFT | 2 [2600:4600] | None | -1.0 | lexicon_only |
| MSFT | 3 [4600:6600] | None | None | both_none |
| MSFT | 4 [6600:8600] | None | 1.0 | lexicon_only |
| MSFT | 5 [8600:10600] | None | 1.0 | lexicon_only |
| JPM | — | — | — | UNKNOWN (no end boundary after true MD&A start) |

MSFT's 5 chunks read figure 0/5, combined 4/5, lexicon
4/5 (chunks 1–2 and 4–5 lexicon-only, chunk 3 both
None) — MSFT's MD&A body carries no percentage-plus-
direction-word in the 600–10,600 window. Read rates
over the 40 chunks: figure 4/40, combined 32/40,
lexicon 34/40. There is no pass/fail on the rate — the
published measurement is the win, and the verdict is
PARTIAL because the pre-registered win condition (JPM
and MSFT surveyed) is met for MSFT only.

### What did not change

Scores, stances and agreement rates are identical — the
re-runs and the extended body read are reported
alongside the 20.1/21.1/22.3 results, never merged into
them — and the 13.3, 14.2, 14.3, 15.1, 15.2, 15.3,
16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2, 18.3,
19.1, 19.2, 19.3, 20.1, 20.2, 20.3, 21.1, 21.2, 22.3,
23.2 and 23.3 verdicts are unchanged. The only changes
in the eval output are the new `round_24_2` section and
the run date. The twelve older MD&A fixtures are
byte-unchanged; the lexicon is UNCHANGED; the figure
rule is UNCHANGED; the 18.3 detector is UNCHANGED; the
flattened-text classifier is UNCHANGED (the HTML reader
sits beside it, never inside it).

### What still keeps this from being the most advanced, and why

Two things, both now measured rather than assumed.
First, JPM is still unsurveyed — and the blocker is
now proven to be the END boundary, not the start: the
start heading is located, but Item 7A has no heading
after it in any representation, because JPM satisfies
Item 7A with a subsection inside the MD&A rather than a
standalone Item 7A section. Any fix needs a different
end rule for JPM-shaped filings (e.g. the next Part II
item, or Item 8) — a protocol decision, not a re-read,
and it must be proven not to swallow non-MD&A text the
way the 21.1 finding-6 failure did. Second, the figure
rule still reads the MD&A body through a single
percentage-plus-direction-word per 2,000 characters:
MSFT's first chunk alone carries seven `increased N%`
lines (`Microsoft Cloud revenue increased 27% to $214.4
billion`, `Azure ... increased 41%`, `LinkedIn revenue
increased 11%` ...) and still reads figure None —
`no direction evidence: no same-title percentage change
and no previous quarter title to compare with`. The
diagnostic for why 36 of 40 chunks did not read is a
later round's job, not this round's.

### README delta-chain reconciliation (24.2)

The 24.2 entry (+27) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 25.1: figure-rule widening, against the 40-chunk baseline — WIN (documented negative result: no widening is justified)

Protocol §25.1 (pre-registered in
`docs/round-25-protocol.md`): the 24.2 body read measured
figure 4/40, combined 32/40, lexicon 34/40 over 40 chunks
(8 exhibits × 5). This round re-classifies every
non-reading chunk in the 40-chunk set with the 23.3
classifier — PG's and MSFT's chunks for the first time —
and decides, by measurement, whether any widening of the
figure rule is justified. It is not, and the rule is
UNCHANGED: the M3 amendment (dated 2026-12-10, written
into `docs/round-25-protocol.md` before the record
commit) records the decision and its evidence. A
documented negative result is a win per the §25.1 win
conditions; an unjustified widening is not.

Procedure, in order (M1–M5, no shortcuts). M1: the frozen
re-eval over the 40-chunk post-HTML-fix baseline
reproduces the published round_24_2 body exactly —
figure 4/40, combined 32/40, lexicon 34/40, 0 per-chunk
mismatches over all 40 published chunks, the same four
figure reads. M2: the re-classification below. M3: the
amendment. M4: no scorer change — the diagnostic only
gains the optional 24.2 scope, its 23.3 defaults
unchanged (the default call still reproduces the
published 23.3 diagnostic exactly: 30 chunks, (a) 8 /
(b) 0 / (c) 15 / (d) 3). M5: the frozen re-eval
reproduces the 22.3 rates over the same 30 chunks, the
23.2 rates over the same 35, and the 24.2 rates over the
same 40, chunk-by-chunk with 0 mismatches in each scope
— no previously-published score moves, and no intended
conversions exist to move one.

### The classification — 36 non-reading chunks, 4 causes

| Exhibit | Chunk [chars] | Cause | Evidence |
|---|---|---|---|
| AAPL | 1 [600:2600] | (a) | no percentage token, no direction word |
| AAPL | 2 [2600:4600] | (c) | direction: down |
| AAPL | 3 [4600:6600] | (c) | direction: higher ×5 |
| AAPL | 4 [6600:8600] | (c) | direction: higher ×7 |
| AAPL | 5 [8600:10600] | (c) | direction: higher ×3, increase |
| MSFT | 1 [600:2600] | (b) | 27%, 84%, 17%, 28%, 11%, 18%, 41%, 5%, 12%; no direction word |
| MSFT | 2 [2600:4600] | (c) | direction: increase, decrease, increase |
| MSFT | 3 [4600:6600] | (a) | no percentage token, no direction word |
| MSFT | 4 [6600:8600] | (c) | direction: higher ×2 |
| MSFT | 5 [8600:10600] | (a) | no percentage token, no direction word |
| SAP | 1 [600:2600] | (c) | direction: grew, higher |
| SAP | 2 [2600:4600] | (d) window | 44%, 22%; direction: grew; nearest 176 tokens |
| SAP | 3 [4600:6600] | (c) | direction: rise |
| SAP | 4 [6600:8600] | (c) | direction: rise |
| SAP | 5 [8600:10600] | (d) window | 10%, 11%, 29%, 25%; direction: lower; nearest 30 tokens |
| ASML | — | — | UNKNOWN (no frozen MD&A body) |
| NVDA | 1 [600:2600] | (a) | no percentage token, no direction word |
| NVDA | 2 [2600:4600] | (d) window | 25%; direction: higher, rise; nearest 10 tokens |
| NVDA | 3 [4600:6600] | (c) | direction: increase |
| NVDA | 4 [6600:8600] | — (reads) | figure 1.0 ("up 65%", large) |
| NVDA | 5 [8600:10600] | — (reads) | figure 1.0 ("up 41%", large) |
| AMZN | 1 [600:2600] | (c) | direction: rise |
| AMZN | 2 [2600:4600] | (c) | direction: increase ×2 |
| AMZN | 3 [4600:6600] | (c) | direction: decrease, lower, increase ×2 |
| AMZN | 4 [6600:8600] | (c) | direction: increase ×2 |
| AMZN | 5 [8600:10600] | (c) | direction: higher, lower |
| GOOGL | 1 [600:2600] | (a) | no percentage token, no direction word |
| GOOGL | 2 [2600:4600] | (c) | direction: higher, lower, increase ×3 |
| GOOGL | 3 [4600:6600] | (c) | direction: increase |
| GOOGL | 4 [6600:8600] | (a) | no percentage token, no direction word |
| GOOGL | 5 [8600:10600] | (a) | no percentage token, no direction word |
| META | 1 [600:2600] | (a) | no percentage token, no direction word |
| META | 2 [2600:4600] | — (reads) | figure 1.0 ("increase 22%", large) |
| META | 3 [4600:6600] | — (reads) | figure 1.0 ("increase 6%", medium) |
| META | 4 [6600:8600] | (a) | no percentage token, no direction word |
| META | 5 [8600:10600] | (a) | no percentage token, no direction word |
| JPM | — | — | UNKNOWN (no frozen MD&A body) |
| PG | 1 [600:2600] | (a) | no percentage token, no direction word |
| PG | 2 [2600:4600] | (a) | no percentage token, no direction word |
| PG | 3 [4600:6600] | (a) | no percentage token, no direction word |
| PG | 4 [6600:8600] | (a) | no percentage token, no direction word |
| PG | 5 [8600:10600] | (a) | no percentage token, no direction word |

Cause counts over the 36 non-reading chunks: (a) 15 — no
percentage token and no direction word; (b) 1 — MSFT
chunk 1 carries 9 percentage tokens and no direction word
anywhere in it; (c) 17 — direction word(s) present, no
percentage token; (d) 3 — both present but the rule
returns None, all three window. PG's chunks are
classified for the first time — all 5 are (a): PG's MD&A
body carries no percentage token and no direction word in
any of its 5 chunks. MSFT's chunks are classified for the
first time — (a) 2, (b) 1, (c) 2. No chunk fails on the
magnitude band: no direction-carrying percentage in the
40 chunks is below the 1% noise band.

### Why no window widening

The distance distribution is 10 / 30 / 176 tokens: no
cluster, no natural break, so any threshold (10 or 30)
would be chosen from the desired count, which §25.1
forbids. And the nearest case is a false pairing, not a
near-miss: NVDA chunk 2's "25%" is a tariff rate
("subject to a 25% tariff upon importation into the
United States") and the "rise" 10 tokens away belongs to
a different sentence ("The recent rise in high-quality
open-source foundation models ..."). Widening the window
to 10 would score a tariff rate as a +25% change — a
wrong read, not a recovered one. SAP chunk 5 (30 tokens)
pairs outlook-table growth figures ("Total revenue growth
10%", "Current cloud backlog growth 29%") with "Toward
the lower end" of a different range statement; SAP chunk
2 (176 tokens) pairs a survey statistic ("44% of
organizations plan to invest in AI powered ERP
applications") with "grew" describing China's economic
activity. In all three chunks the percentage token and
the direction word describe different things, so no
window value is adopted and `DIRECTION_WINDOW` stays 3.
A sentence-level pairing would not save the 10-token
case either: the tariff and the "rise" are in different
sentences already.

### Why no direction-without-figure channel

The rule scores sign × magnitude band of a percentage
change; a direction word with no percentage has no
magnitude, so any score (±1.0, ±0.5, first word,
majority) is invented. Four of the 17 (c) chunks carry
conflicting direction words — both +1 and −1 in the same
chunk (MSFT chunk 2: increase, decrease, increase; AMZN
chunk 3: decrease, lower, increase, increase; AMZN chunk
5: higher, lower; GOOGL chunk 2: higher, lower, increase
×3) — so even the sign is undefined without inventing
an aggregation rule. And 16 of the 17 (c) chunks already
read via the combined (lexicon) channel; the channel
would add exactly one new combined read (AAPL chunk 3,
"higher" ×5, no magnitude) — an invented score. No
direction-only channel is added. The direction-free
percentage read is rejected on the same ground: the
single (b) chunk, MSFT chunk 1, carries 9 percentage
tokens and no direction word anywhere in the chunk — a
percentage with no direction word has no sign, and any
sign is invented.

### What did not change

Scores, stances and agreement rates are identical — the
diagnostic classifies the 24.2 reads, it does not
re-score them — and the 13.3, 14.2, 14.3, 15.1, 15.2,
15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2,
18.3, 19.1, 19.2, 19.3, 20.1, 20.2, 20.3, 21.1, 21.2,
22.3, 23.2, 23.3 and 24.2 verdicts are unchanged. The
only change in the eval output is the new `round_25_1`
section; the run date is unchanged (2026-12-10). The
ten MD&A fixtures are byte-unchanged; the lexicon is
UNCHANGED; the figure rule is UNCHANGED. The published
24.2 body is the reproduction target, not an input to
edit — the eval output's `round_24_2` is identical to
the published record, as are `round_22_3`,
`round_23_2` and `round_23_3`.

### What still keeps this from being the most advanced, and why

The figure rule's marginal value on this corpus is now
nearly exhausted, and the diagnostic proves it rather
than asserting it: 15 of 40 chunks carry neither token
kind, 1 carries percentages with no direction, 17 carry
direction with no percentage, and the 3 that carry both
carry them about different things. The lexicon already
reads 16 of the 17 direction-only chunks, so the figure
channel's remaining headroom on these 40 chunks is one
invented score and three false pairings — nothing honest
is left to widen toward. What would actually move the
figure read rate is not a wider rule but a different
signal: the MD&A body would have to be read at a finer
grain than fixed 2,000-character chunks (so a table row
and its prose do not land in the same chunk with their
tokens scrambled), or the exhibit set would have to grow
past the 8 scored filers — JPM is still UNKNOWN (§25.2's
job) and ASML likewise. Until one of those happens, the
figure rule reads 4/40 and that is the honest number.

### README delta-chain reconciliation (25.1)

The 25.1 entry (+11) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 25.2: JPM's end-boundary idea, or documented acceptance — ACCEPTED-UNKNOWN (the candidate idea is rejected with the complete evidence trail; JPM stays UNKNOWN)

Protocol §25.2 (pre-registered in
`docs/round-25-protocol.md`): the proof is complete — JPM's
MD&A heading IS located in HTML (flat 434084–434120) but no
Item 7A end boundary exists after the true MD&A start in any
representation. This round investigates the ONE different
end-boundary idea the protocol pre-registers — end the MD&A
span at the MARKET RISK MANAGEMENT subsection heading (flat
715343), on the premise that the MD&A narrative proper ends
where the risk-management subsection begins — and freezes a
span ONLY if the verifier accepts it AND the span contains
no second heading AND the frozen text reads as the MD&A
narrative proper. The diagnosis
(`scripts/diagnose_jpm_mrm_25_2.py`, stdlib only, no new
core dependency) is recorded live 2026-12-10, before any
freeze attempt, against the SAME filing (accession
0001628280-26-008131, verified live). The idea is REJECTED:
no span is frozen, no fixture is re-written, and JPM stays
UNKNOWN with the acceptance documented here and in the eval
record (`round_25_2`, verdict `accepted-unknown` — never
`win`). The 20.1/21.1 survey re-runs read the SAME fixtures
as 24.2 (MSFT 2026-12-11, JPM 2026-12-11, PG 2026-12-10)
and the body read reuses the 24.2 scope (40 chunks) — both
reproduce the 24.2 rates exactly, which IS the
no-regression verification.

### The diagnosis (before any freeze attempt)

The MARKET RISK MANAGEMENT heading is the all-caps block
`<td>MARKET RISK MANAGEMENT</td>` (block 9347 of 26657,
HTML offset 4789529), mapping by provenance to flattened
span (715343, 715365); the previous block is the running
header `JPMorgan Chase & Co./2025 Form 10-K` and the next
block is body prose (`Market risk is the risk associated
with the effect of changes in market factors such as
interest and foreign exchange rates, equity and commodity
prices, credit spreads or implied volatilities, on the
value of assets and liabilities held for both the short and
long term.`). The Table of Contents entry is the title-case
`Market Risk Management` inside an `<a>` (block 1542, page
133, flat 426479–426501) — a link, not the heading. The
MD&A title is the short-form bold title block (block 1911,
flat 434084–434120), as in 24.2.

### What the subsection IS

A subsection of the MD&A, not a sibling section that ends
it. The MD&A's own contents listing (Table of Contents
entries pp. 46–160) lists 24 subsections, and Market Risk
Management is the 18th — 17 before it (Introduction p. 46,
Executive Overview p. 47, Consolidated Results of
Operations p. 51, Consolidated Balance Sheets and Cash
Flows Analysis p. 55, Explanation and Reconciliation of
the Firm's Use of Non-GAAP Financial Measures p. 59,
Business Segment & Corporate Results p. 62, Firmwide Risk
Management p. 83, Strategic Risk Management p. 88, Capital
Risk Management p. 89, Liquidity Risk Management p. 100,
Reputation Risk Management p. 108, Credit and Investment
Risk Management p. 109, Credit Portfolio p. 111, Consumer
Credit Portfolio p. 112, Wholesale Credit Portfolio
p. 118, Allowance for Credit Losses p. 129, Investment
Portfolio Risk Management p. 132) and 6 after it (Country
Risk Management p. 143, Climate Risk Management p. 145,
Operational Risk Management p. 146, Critical Accounting
Estimates Used by the Firm p. 154, Accounting and Reporting
Developments p. 158, Forward-Looking Statements p. 160).
The MD&A runs pp. 45–160 (407,411 flattened chars,
434084–841495); the audited financial statements begin
p. 161. The subsection itself runs 715343–751082 (35,739
chars, to the Country Risk Management heading).

It is also part of Item 7A's OWN scope: Item 7A's body is
a cross-reference (block 1201, flat 397313–397493) —
`Refer to the Market Risk Management section of
Management's discussion and analysis on pages 133-142 for
a discussion of quantitative and qualitative disclosures
about market risk.` — so Item 7A is satisfied BY the
MARKET RISK MANAGEMENT subsection inside the MD&A. Ending
the MD&A at that subsection's heading would cut the MD&A
off before its own Item 7A disclosure, not after it.

### The freeze conditions — one passes, two fail

The candidate span is 434084–715343 (281,259 chars):

1. `verify_frozen_span` PASSES mechanically — no second
   start-marker heading occurs inside the span. The
   mechanical verifier alone does NOT catch this; that is
   exactly why the protocol's other two conditions exist.
2. FAILS — the span contains a second heading: 17
   TOC-listed MD&A subsections lie strictly inside it (and
   42 all-caps blocks in total, including table labels
   such as `ROE 32%` and `U.S.`).
3. FAILS — the frozen text does not read as the MD&A
   narrative proper: it ends mid-MD&A at p. 133, its last
   text the tail of the Investment Portfolio Risk
   Management subsection plus a page footer (`... other
   risk events. 132 JPMorgan Chase & Co./2025 Form 10-K
   `), and 126,152 chars of MD&A narrative follow it (to
   the first financial-statement heading, `Consolidated
   statements of income`, flat 841495).

No span is frozen. The synthetic-first tests prove the
evaluation is not hard-coded to reject: when a span
contains no subsection, ends at the MD&A's end, and the
mechanical verifier passes, all three conditions pass.

### Rejected ideas (complete list)

1. The Item 7A end marker via the flattened classifier
   (20.1/21.1) — no heading occurrence after the true MD&A
   start; the only occurrences (239254, 397253, 397434)
   precede 434084 (proof complete, 24.2).
2. The Item 7A end marker via HTML structure (24.2) — the
   only heading occurrence is block 1200 at flat
   397253–397311, before the true MD&A start, none after.
3. Item 8 substitution — not pre-registered in 24.2 or
   25.2; that would be tuning the extraction to force a
   conversion.
4. The MARKET RISK MANAGEMENT subsection heading as the
   end boundary (25.2, the only pre-registered candidate)
   — REJECTED by the diagnosis above: the subsection is
   inside the MD&A (18th of 24) and part of Item 7A's own
   scope, and the candidate span fails freeze conditions
   (2) and (3).

No other end-boundary idea was attempted — none was
pre-registered.

### The survey re-runs — unchanged, outcome NEGATIVE

20.1 re-run (3 surveyed, ASML UNKNOWN):

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Revision table | Verdict |
|---|---|---|---|---|---|---|---|
| AAPL | 17,631 | 0 | 0 | 0 | 0 | no | no tabular forecast |
| MSFT | 51,259 | 0 | 1 | 1 | 0 | no | no tabular forecast |
| SAP | 86,338 | 1 | 6 | 23 | 5 | no | no tabular forecast |
| ASML | — | — | — | — | — | — | UNKNOWN (MD&A heading absent) |

21.1 re-run (5 surveyed, JNJ/JPM/XOM UNKNOWN):

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Revision table | Verdict |
|---|---|---|---|---|---|---|---|
| NVDA | 34,156 | 0 | 1 | 0 | 0 | no | no tabular forecast |
| AMZN | 46,350 | 0 | 4 | 0 | 0 | no | no tabular forecast |
| GOOGL | 17,531 | 0 | 0 | 0 | 0 | no | no tabular forecast |
| META | 60,627 | 0 | 1 | 1 | 0 | no | no tabular forecast |
| PG | 91,880 | 0 | 0 | 1 | 0 | no | no tabular forecast |
| JNJ | — | — | — | — | — | — | UNKNOWN (start marker absent) |
| JPM | — | — | — | — | — | — | UNKNOWN (no end boundary after true MD&A start) |
| XOM | — | — | — | — | — | — | UNKNOWN (frozen span rejected) |

The default 20.1 and 21.1 runs are unchanged — the
published results never move; the re-runs read the same
2026-12-11/2026-12-10 fixtures as 24.2. The Toyota control
passes in both (4 "Forecast" tokens, 5 Table A rows).

### The body read — still 40 chunks, figure 4/40

JPM does not convert, so the body read stays at 40 chunks
(8 scored × 5), not the protocol's 45: the shortfall is
ASML and JPM, recorded not repaired. The rates reproduce
24.2 chunk by chunk — figure 4/40, combined 32/40, lexicon
34/40. The 22.3 rates over the same 30 chunks are unchanged
(figure 4/30, combined 24/30, lexicon 26/30); the 23.2
rates over the same 35 chunks are unchanged (figure 4/35,
combined 28/35, lexicon 30/35).

### What did not change

Scores, stances and agreement rates are identical — the
re-runs and the body read are reported alongside the
20.1/21.1/22.3 results, never merged into them — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3,
20.1, 20.2, 20.3, 21.1, 21.2, 22.3, 23.2, 23.3 and 24.2
verdicts are unchanged. The only changes in the eval output
are the new `round_25_2` section and the run date. No frozen
fixture is re-written and no new fixture is added; the
lexicon is UNCHANGED; the figure rule is UNCHANGED; the
18.3 detector is UNCHANGED; the flattened-text classifier
is UNCHANGED.

### What still keeps this from being the most advanced, and why

JPM is now closed as a question, not open as a hope: the
MD&A heading is located, the Item 7A end marker has no
heading after it, the one different end-boundary idea
fails on the structure itself, and Item 8 substitution was
never on the table. Any future JPM conversion needs a new
pre-registered end rule — and the lesson of this round is
that the mechanical verifier alone cannot be trusted to
judge one: it passed on a 281,259-char span that holds 17
section headings and ends mid-MD&A, so any future rule
needs the no-second-heading and reads-as-narrative-proper
conditions as first-class checks, not prose. The figure
rule still reads only 4 of 40 body chunks, and guidance
stays Toyota-only across 14 surveyed filers.

### README delta-chain reconciliation (25.2)

The 25.2 entry (+12) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 26.2: new exhibit — Netflix (NFLX) MD&A — WIN (NFLX converts and is surveyed NEGATIVE; body read 40 → 45 chunks)

Protocol §26.2 (pre-registered in
`docs/round-26-protocol.md`): the figure channel's honest
headroom on the 40-chunk baseline is exhausted (25.1), so
the next gain is a NEW exhibit, not a new chunk count and
not a wider rule. The filer is named in the protocol BEFORE
any inspection of its MD&A content: Netflix, Inc. (NFLX) —
a large-cap filer with a single-segment narrative MD&A, not
yet surveyed. The freeze
(`scripts/fetch_annual_mda_26_2.py`, stdlib only, no new
core dependency) follows the 24.2 procedure: the flattened
classifier first; if it fails, the HTML reader (provenance
method); if both fail, NFLX is UNKNOWN with the reason
recorded. No Item 8 substitution, no filer substitution
after the fact. NFLX converts — the flattened classifier
freezes it first try, so the HTML reader was not needed.
The survey (`scripts/survey_forecast_tables_26_2.py`, the
20.1 pattern) is NEGATIVE as expected, and the Toyota
control passes. The 20.1/21.1 surveys re-run and reproduce
the published round_24_2 record exactly (0 mismatches in
both reproduction gates). The body read extends to the
26.2 scope: 40 → 45 chunks, figure 4/45, combined 36/45,
lexicon 38/45. The frozen re-eval reproduces the 22.3 rates
over the same 30 chunks, the 23.2 rates over the same 35,
and the 24.2 rates over the same 40, chunk-by-chunk with 0
mismatches. The verdict is recorded in the eval record
(`round_26_2`, verdict `win`).

### The freeze diagnosis (before the survey and the body read)

The most recent 10-K per the EDGAR submissions index at
build time, filed 2026-01-23 (accession
0001065280-26-000034, document `nflx-20251231.htm`). The
flattened classifier freezes the MD&A first try: the Item
7 heading is the single heading occurrence of the start
marker (flat 138680–138765, 1 of 5 occurrences) and the
Item 7A heading the single heading occurrence of the end
marker (flat 176191–176249, 1 of 2 occurrences); the frozen
span is 138680–176191 (37,511 chars) and
`verify_frozen_span` passes (no second start heading
inside it). The frozen text starts with the Item 7 heading
and ends `Item 7A. `. The frozen fixture
(`examples/annual-mda-nflx-2026-12-11.json`) carries
`freeze_method` `flattened classifier` and no `html`
diagnosis — the HTML reader was not invoked. The
synthetic-first tests prove the fallback is not hard-coded
to fail: a split Item 7A heading (the MSFT shape) and a
split Item 7 heading both freeze via the HTML reader, a
filing with no end boundary anywhere stays UNKNOWN with
the reason recorded, and an end heading that precedes the
start heading is refused.

### The survey — NFLX, outcome NEGATIVE

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Verdict |
|---|---|---|---|---|---|---|
| NFLX | 37,511 | 0 | 1 | 0 | 0 | no tabular forecast |

The single `forecast` is prose, not a table header:
`... our forecast of future earnings and future taxable
income, and prudent and feasible tax planning strategies
...` (deferred-tax-asset realisability). Guidance stays
Toyota-only across 15 surveyed filers. The Toyota control
passes (4 "Forecast" tokens, 5 Table A rows).

### The survey re-runs — reproduce 24.2 exactly

| Survey | Surveyed | UNKNOWN | Outcome | Mismatches vs published 24.2 |
|---|---|---|---|---|
| 20.1 re-run | AAPL, MSFT, SAP | ASML | NEGATIVE | 0 |
| 21.1 re-run | AMZN, GOOGL, META, NVDA, PG | JNJ, JPM, XOM | NEGATIVE | 0 |

Same fixtures as 24.2 (MSFT 2026-12-11, JPM 2026-12-11,
PG 2026-12-10). Per-filer spans and evidence reproduce
exactly (MSFT 51,259 chars, SAP 1 "Forecast" token with 5
outlook-header tables, PG 91,880 chars); the Toyota
control passes in both (4 "Forecast" tokens, 5 Table A
rows). The default 20.1 and 21.1 runs are unchanged — the
published results never move.

### The body read — 40 → 45 chunks, figure 4/45

NFLX contributes 5 chunks (all full 2,000 characters), so
the mechanical read is 45 chunks (9 scored × 5), not the
protocol's 55: the shortfall is ASML and JPM, recorded not
repaired.

| Exhibit | Figure | Combined | Lexicon |
|---|---|---|---|
| NFLX chunk 1 | None | 1.0 | 1.0 |
| NFLX chunk 2 | None | 1.0 | 1.0 |
| NFLX chunk 3 | None | None | None |
| NFLX chunk 4 | None | 0.0 | 0.0 |
| NFLX chunk 5 | None | 0.0 | 0.0 |

NFLX's 5 chunks read figure 0/5, combined 4/5, lexicon
4/5 — its MD&A body carries no percentage-plus-direction
word in the 600–10,600 window, so the figure rate does not
move: figure 4/45, combined 36/45, lexicon 38/45. The 4
new combined reads and the 4 new lexicon reads are exactly
NFLX's: the 24.2 rates over the same 40 chunks are
unchanged (figure 4/40, combined 32/40, lexicon 34/40),
the 22.3 rates over the same 30 chunks are unchanged
(figure 4/30, combined 24/30, lexicon 26/30), and the
23.2 rates over the same 35 chunks are unchanged (figure
4/35, combined 28/35, lexicon 30/35).

### What did not change

Scores, stances and agreement rates are identical — the
survey and the body read are reported alongside the
20.1/21.1/22.3 results, never merged into them — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3,
20.1, 20.2, 20.3, 21.1, 21.2, 22.3, 23.2, 23.3, 24.2,
25.1 and 25.2 verdicts are unchanged. The only changes in
the eval output are the new `round_26_2` section and the
run date. No frozen fixture is re-written — only the new
2026-12-11 NFLX fixture is added; the lexicon is
UNCHANGED; the figure rule is UNCHANGED; the 18.3 detector
is UNCHANGED; the flattened-text classifier is UNCHANGED.

### What still keeps this from being the most advanced, and why

The new exhibit lands and adds five chunks — but it adds
no figure read: NFLX's MD&A body, like MSFT's, carries no
percentage-plus-direction word in the 600–10,600 window,
so the figure rule still reads only 4 of 45 body chunks.
The exhibit proves the pipeline can absorb a new filer
cleanly (flattened freeze first try, survey negative,
reproduction gates at zero) without moving a single
published score — and it also proves that more exhibits
alone do not move the figure rate. Guidance stays
Toyota-only across 15 surveyed filers; the next figure
read needs the direction the prose already states (26.3),
not another exhibit.

### README delta-chain reconciliation (26.2)

The 26.2 entry (+19) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 26.3: direction channel — hear what the prose states — WIN (sign-only direction column; combined 32/40 → 33/40 on exactly one conversion)

Protocol §26.3 (pre-registered in
`docs/round-26-protocol.md`): the 25.1 evidence leaves
one honest channel unbuilt — the direction words the
prose already states. This round adds it as a SIGN-ONLY
column and folds it into combined as a third fallback.
It does NOT widen the figure rule (25.1 is closed) and
does NOT score magnitudes: `DIRECTION_WORDS` is the
fixed 12-word list, `DIRECTION_WINDOW` stays 3, and no
direction word without a percentage gains a magnitude —
because there is none to report, and none is invented.

Rule (pre-registered, mechanical): `score_direction`
collects every direction word in a chunk, flips negated
ones by the exact 16.2 machinery (`direction_word_negated`,
a negated direction word flips its sign, exactly as
channel (a) does), reads the sign when they all agree,
and returns None with `direction_mixed` True when they
conflict — never forced; no direction words means None.
`combine_scores` gains the optional third component
`direction_score`: the triple is combined by first
combining (lexicon, figure) per 18.1, and ONLY if that
result is None AND there is no component disagreement
does the direction sign supply the score (reason
`"direction_only"`). The direction channel NEVER
overrides a component disagreement.

### The direction column — 24 chunks carry direction words, 18 read

| Exhibit | Chunk | Direction sign | Direction words |
|---|---|---|---|
| AAPL | 2 | -1 | down |
| AAPL | 3 | +1 | higher ×5 |
| AAPL | 4 | +1 | higher ×7 |
| AAPL | 5 | +1 | higher ×3, increase |
| MSFT | 2 | — (mixed) | increase ×2, decrease |
| MSFT | 4 | +1 | higher ×2 |
| SAP | 1 | +1 | grew, higher |
| SAP | 2 | +1 | grew |
| SAP | 3 | +1 | rise |
| SAP | 4 | +1 | rise |
| SAP | 5 | -1 | lower |
| NVDA | 2 | +1 | higher, rise |
| NVDA | 3 | +1 | increase |
| NVDA | 4 | — (mixed) | up ×10, decrease |
| NVDA | 5 | — (mixed) | up, higher, down, lower |
| AMZN | 1 | +1 | rise |
| AMZN | 2 | +1 | increase ×2 |
| AMZN | 3 | — (mixed) | decrease, lower, increase ×2 |
| AMZN | 4 | +1 | increase ×2 |
| AMZN | 5 | — (mixed) | higher, lower |
| GOOGL | 2 | — (mixed) | higher, lower, increase ×3 |
| GOOGL | 3 | +1 | increase |
| META | 2 | +1 | increase ×6 |
| META | 3 | +1 | increase ×2 |

The other 16 chunks carry no direction word (AAPL 1;
MSFT 1, 3, 5; NVDA 1; GOOGL 1, 4, 5; META 1, 4, 5; all
5 PG chunks). No direction word is negated anywhere in
the 40 chunks — the 16.2 check runs per word and flips
nothing — so AAPL chunk 3's "higher" ×5 are all
un-negated and its sign is +1.0 as pre-registered.

### The measured rate is 18/40, not the pre-registered 20/40 — and why

The pre-registered expectation was 20/40: 24 chunks
carry direction words, 4 mixed-sign → undefined. The
run finds 18/40 — 6 mixed, not 4. The pre-registration
counted mixed only among the (c) chunks (MSFT 2, AMZN 3,
AMZN 5, GOOGL 2) and missed that NVDA chunks 4 and 5,
two of the four figure-reading chunks, are mixed-sign
too: NVDA 4 carries "Up" ×10 plus "The gross margin
decrease was also impacted by a $4.5 billion ...";
NVDA 5 carries "up" and "higher" against "down" (in
"write-down") and "lower" (in "lower of cost"). Both
already read via combined, so the combined rate is
unaffected. The rate is reported from the run, not
typed, and the discrepancy is recorded here rather than
patched over: the expectation miscounted, the mechanism
is exactly as pre-registered.

### The combined extension — exactly one conversion, and the guard holds

Combined 32/40 → 33/40 on exactly one conversion: AAPL
chunk 3, None → +1.0, reason `"direction_only"`. Every
other combined-None chunk does not move: MSFT 3, META 1,
META 4, META 5 and PG 5 carry no direction words, and
the disagreement guard holds — NVDA 5 (figure +1.0 vs
lexicon 0.0) and META 2 (figure +1.0 vs lexicon −1.0)
stay None, and META 2 carries direction +1, which does
not override its disagreement.

### Frozen re-eval — figure and lexicon reproduce, combined moves only on AAPL 3

Figure 4/40 and lexicon 34/40 reproduce chunk-by-chunk
in all three scopes (22.3 over the same 30, 23.2 over
the same 35, 24.2 over the same 40), with zero
unintended moves; the four figure reads still match
exactly. Combined moves only on AAPL chunk 3 in every
scope (22.3: 24/30 → 25/30; 23.2: 28/35 → 29/35; 24.2:
32/40 → 33/40). The gate is
`check_reproduction_with_allowed_conversions`: the one
pre-registered allowed conversion is recorded with the
rerun value taken from the run, never typed, and any
other mismatch — or a missing conversion — fails it.

### What did not change

Scores, stances and agreement rates are otherwise
identical — the direction column is a separate addition
to the body-read record, recorded in the `round_26_3`
eval section — and the 13.3, 14.2, 14.3, 15.1, 15.2,
15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2,
18.3, 19.1, 19.2, 19.3, 20.1, 20.2, 20.3, 21.1, 21.2,
22.3, 23.2, 23.3, 24.2, 25.1 and 25.2 verdicts are
unchanged. The only changes in the eval output are the
new `round_26_3` section and the run date. No frozen
fixture is re-written; the lexicon is UNCHANGED; the
figure rule is UNCHANGED; the 23.3 diagnostic's
(a)–(d) classification is unchanged — it classifies the
figure rule, which does not move.

### What still keeps this from being the most advanced, and why

The sentiment read now hears the direction the prose
already states — but only its sign, and only where the
prose agrees with itself: 6 of 24 direction-carrying
chunks are mixed-sign and stay undefined, 16 carry no
direction word at all, and the figure rule still reads
only 4 of 40 body chunks. The one conversion the
channel adds was already read by the lexicon in every
other (c) chunk, so the honest gain from the whole
direction vocabulary on this corpus is a single chunk.
What would actually move the read rates is still a new
exhibit (§26.2's job) or finer chunking, not a wider
rule — and the direction column proves it rather than
assuming it: the prose states a direction in 24 chunks
and a usable one in 18. Guidance stays Toyota-only
across 14 surveyed filers.

### README delta-chain reconciliation (26.3)

The 26.3 entry (+47) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

CI fix (2026-12-11, after the first push): the 26.3 print
block put a U+2192 arrow in the printed reason and notes.
On Linux/macOS stdout is UTF-8 and that prints fine; on
the Windows runners stdout is cp1252, where U+2192 is
unrepresentable, so the eval script crashed with
UnicodeEncodeError (exit 1) when the dossier-refresh
runner spawned it — CI on the pushed head failed only the
five dossier-refresh tests on windows-3.11, while M3's
windows-3.11 job had passed. The fix replaces the arrow
with ASCII "->" (the 20.3 convention) in the 26.3 reason
and notes, and adds two regression tests: the printed
strings are cp1252-encodable, and the eval script run as
a subprocess under a cp1252 stdout exits 0.

## Round 27.2: guidance beyond Toyota — Honda Motor (HMC) annual exhibit — WIN (HMC UNKNOWN with the complete mechanical reason; body read stays at 45 chunks)

Protocol §27.2 (pre-registered in
`docs/round-27-protocol.md`): guidance remains
Toyota-only, and the next gain is a new exhibit named
before inspection. The filer is named in the protocol
BEFORE any inspection of its MD&A content: Honda Motor
Co., Ltd. (HMC) — a Japanese annual filer in the same
disclosure tradition as Toyota, not yet surveyed, whose
annual filing is expected to be a Form 20-F. No claim was
made that its MD&A contains a forecast table; that is
what the survey tests. No substitute filer may be chosen
after inspection for any reason. The freeze
(`scripts/fetch_annual_mda_27_2.py`, stdlib only, no new
core dependency) follows the established procedure: the
flattened classifier first; if it fails, the HTML reader
(provenance method); if both fail, HMC is UNKNOWN with
the exact reason recorded. No Item 8 substitution. HMC
does not convert — both methods fail on the same
structure, the ASML shape — and the acceptance is
documented with the complete reason, which is the
protocol's win condition for this outcome. The survey
(`scripts/survey_forecast_tables_27_2.py`) records HMC
UNKNOWN and the Toyota control passes. The 20.1/21.1/26.2
surveys re-run and reproduce the published records
exactly (0 mismatches in all three reproduction gates).
The body read stays at 45 chunks: figure 4/45, combined
37/45 with the direction fallback (36/45 under the 18.1
combined; the one extra read is AAPL chunk 3's
`direction_only` conversion, already published in 26.3),
lexicon 38/45, direction 20/45. The frozen re-eval
reproduces the 22.3 (30), 23.2 (35), 24.2 (40) and 26.2
(45) scopes chunk-by-chunk with 0 mismatches. The
verdict is recorded in the eval record (`round_27_2`,
verdict `win`, outcome `all_unknown`,
`accepted_unknown` true).

### Audit correction — the surveyed-filer count

Round 26 material says guidance is Toyota-only across 15
surveyed filers. The fixture and eval record does not
support 15. Before NFLX there were 12 annual MD&A
exhibits attempted (AAPL, MSFT, ASML, SAP, NVDA, AMZN,
GOOGL, META, JPM, JNJ, XOM, PG) plus the Toyota control:
13 filers in scope. Round 25 material introduced 14 with
no new filer, Round 26 inherited it, and NFLX then made
the published figure 15. The correct count after NFLX is
14 filers in scope including Toyota: 9 annual MD&As
actually surveyed (AAPL, MSFT, SAP, AMZN, GOOGL, META,
NVDA, PG, NFLX), 4 annual exhibits UNKNOWN (ASML, JNJ,
JPM, XOM), and the Toyota control. With HMC attempted,
the scope is 15 filers in scope including Toyota and
HMC: 9 surveyed, 5 UNKNOWN (ASML, JNJ, JPM, XOM, HMC),
and the Toyota control — surveyed and UNKNOWN counts
stated separately, never collapsed into "15 surveyed".
Earlier round records are not rewritten.

### The freeze diagnosis (before the survey and the body read)

Ticker, CIK and form were resolved from the EDGAR
submissions index only, without inspecting MD&A content:
HMC is CIK 715153 (HONDA MOTOR CO LTD) and the most
recent annual filing is Form 20-F, filed 2026-06-18
(accession 0001193125-26-274991, document
`d116494d20f.htm`), as expected. The flattened
classifier locates the Item 5 start heading (flat
326237–326281, 1 heading of 7 occurrences; the other 6
are a table-of-contents entry and cross-reference
mentions) but the Item 6 end marker occurs only twice:
a table-of-contents entry at flat 139445 and the section
heading at flat 431577–431619 followed by an index
subsection label ('A.'), which the established
classifier reads as a mention, not a heading. The
HTML-structure reader locates the same start heading
(block `toc116494_15`, "Item 5. Operating and Financial
Review and Prospects") and likewise finds no Item 6
section-heading occurrence: the end block
`toc116494_21` ends its block, but what follows across
the block boundary is the 'A.' subsection label, not
body prose. No end boundary exists for a frozen span in
either representation, so no span is frozen,
`verify_frozen_span` has no span to pass, no Item 8
substitution is made, and the frozen fixture
(`examples/annual-mda-hmc-2026-12-11.json`) carries
`freeze_method` `unknown`, `mda_chars` 0 and the
complete reason. This is the ASML shape: ASML's Item 6
heading is likewise followed by 'A.'. The
synthetic-first tests prove the procedure is not
hard-coded to fail: a synthetic filing whose Item 6
heading is followed by body prose freezes flattened
first try, a split Item 6 heading and a split Item 5
heading both freeze via the HTML reader, the exact
inspected 'A.' shape stays UNKNOWN under both methods,
a filing with no end boundary anywhere stays UNKNOWN,
and an end heading that precedes the start heading is
refused. No new end rule is invented after inspection;
any future HMC/ASML conversion needs a new
pre-registered rule for a heading followed by a
subsection label, judged with the no-second-heading and
reads-as-narrative-proper conditions the JPM round
recorded.

### The survey — HMC UNKNOWN, control passes

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Verdict |
|---|---|---|---|---|---|---|
| HMC | — (UNKNOWN) | — | — | — | — | no frozen MD&A to survey |

There are no evidence columns for HMC and no parse
commit exists: the detector never sees a frozen MD&A.
The Toyota control passes (4 "Forecast" tokens, 5 Table
A rows), so the detector is proven working and the
UNKNOWN is a freeze outcome, not a detector failure.
Guidance stays Toyota-only: 9 surveyed, 5 UNKNOWN,
Toyota control, 15 in scope including Toyota and HMC.

### The survey re-runs — reproduce the published records exactly

| Survey | Surveyed | UNKNOWN | Outcome | Mismatches vs published |
|---|---|---|---|---|
| 20.1 re-run | AAPL, MSFT, SAP | ASML | NEGATIVE | 0 |
| 21.1 re-run | AMZN, GOOGL, META, NVDA, PG | JNJ, JPM, XOM | NEGATIVE | 0 |
| 26.2 re-run | NFLX | — | NEGATIVE | 0 |

Same fixtures as 24.2/26.2 (MSFT 2026-12-11, JPM
2026-12-11, PG 2026-12-10, NFLX 2026-12-11). Per-filer
spans and evidence reproduce exactly (MSFT 51,259
chars, SAP 1 "Forecast" token with 5 outlook-header
tables, PG 91,880 chars, NFLX 37,511 chars); the Toyota
control passes in all three (4 "Forecast" tokens, 5
Table A rows). The default 20.1, 21.1 and 26.2 runs are
unchanged — the published results never move.

### The body read — stays at 45 chunks, figure 4/45

HMC contributes no chunks, so the mechanical read stays
at 45 chunks (9 scored × 5), not the 27.2 scope's 60:
the shortfall is ASML, JPM and HMC, recorded not
repaired.

| Exhibit | Figure | Combined | Lexicon | Direction |
|---|---|---|---|---|
| HMC | — (UNKNOWN) | — | — | — |
| 27.2 scope (45 chunks) | 4/45 | 37/45 | 38/45 | 20/45 |

Combined is 37/45 with the direction fallback and
36/45 under the 18.1 combined; the one extra read is
AAPL chunk 3's `direction_only` conversion, already
published in 26.3, not an HMC chunk. Direction reads
20/45 on this scope (18/40 on the 24.2 scope in 26.3;
NFLX contributes 2 direction reads, chunks 1 and 5).
The 26.2 rates over the same 45 chunks are unchanged
(figure 4/45, combined 36/45, lexicon 38/45), the 24.2
rates over the same 40 are unchanged (figure 4/40,
combined 32/40, lexicon 34/40), the 23.2 rates over the
same 35 are unchanged (figure 4/35, combined 28/35,
lexicon 30/35), and the 22.3 rates over the same 30 are
unchanged (figure 4/30, combined 24/30, lexicon 26/30).
The 23.3 diagnostic stays on the 22.3 scope by design.

### What did not change

Scores, stances and agreement rates are identical — the
survey and the body read are reported alongside the
earlier results, never merged into them — and the 13.3,
14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3, 17.1,
17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3, 20.1,
20.2, 20.3, 21.1, 21.2, 22.3, 23.2, 23.3, 24.2, 25.1,
25.2, 26.2 and 26.3 verdicts are unchanged. The only
changes in the eval output are the new `round_27_2`
section and the run date. No frozen fixture is
re-written — only the new 2026-12-11 HMC fixture is
added; the lexicon is UNCHANGED; the figure rule and
`DIRECTION_WINDOW` are UNCHANGED; the 18.3 detector is
UNCHANGED; the flattened-text classifier is UNCHANGED.
No parse commit exists, because the detector did not
pass on a frozen HMC MD&A — there is none.

### What still keeps this from being the most advanced, and why

The named exhibit does not land: Honda's Item 6 heading
is followed by its 'A.' subsection, exactly the
structure that keeps ASML UNKNOWN, so two of the three
20-F exhibits attempted in this programme (ASML, HMC)
fail on the same mechanical rule and only SAP converts.
That is now a measured pattern, not an anecdote — a
heading followed by a subsection label is the normal
20-F shape, and the classifier's index-label rule,
written to reject table-of-contents and index mentions,
rejects the real heading with them. The honest next
step is a pre-registered rule for that shape, proven
synthetic-first and judged with the JPM round's
conditions, not a quiet widening after inspection; this
round deliberately does not take it. Guidance stays
Toyota-only (9 surveyed, 5 UNKNOWN, Toyota control, 15
in scope including Toyota and HMC), the figure rule
still reads only 4 of 45 body chunks, and the body read
gains no chunks from a Japanese filer in Toyota's own
disclosure tradition — the exhibit that was supposed to
test whether Toyota's forecast table is a tradition or
an exception cannot be frozen by the current machinery,
so the question stays open and is recorded as open.

### README delta-chain reconciliation (27.2)

The 27.2 entry (+23) is appended to the chain and the
header is regenerated from the live run. No earlier
entry was changed — the 40-test gap before PR #67 stays
recorded as unverifiable, exactly as 17.3 recorded it.

## Round 28.1: heading-plus-subsection-label freeze rule — ASML/HMC re-judged — WIN (rule encoded and separates the synthetic shapes; both filers UNKNOWN with measured R3 rejections; body read stays at 45 chunks)

Protocol §28.1 (pre-registered in
`docs/round-28-protocol.md`): guidance remains
Toyota-only across 15 filers in scope including Toyota
(9 surveyed, 5 UNKNOWN — ASML, JNJ, JPM, XOM, HMC — and
the Toyota control). ASML and HMC are UNKNOWN for the
same recorded mechanical reason: the Item 6 end heading
(ASML: both Item 5 and Item 6 markers) is followed by an
index subsection label ('A.'), read as a mention by both
the flattened classifier and the HTML-structure reader.
The recorded shapes differ in a way the current rules
cannot see: HMC's end candidate is block
`toc116494_21` (a `<p>` carrying a table-of-contents
anchor id, the sibling of the accepted Item 5 heading
block `toc116494_15`), while ASML's two candidates sit
~1000 flattened characters apart at offsets 1338202 and
1339205 — a back-index cross-reference listing, not a
section. This round pre-registers a rule for that shape
(R1–R6, thresholds fixed before any Round 28
inspection), proves it synthetic-first, and re-judges
the two recorded filings under it. The rule is encoded
as a successor classifier in
`scripts/fetch_annual_mda_28_1.py` (stdlib only, no new
core dependency): the existing classification runs
first, and only an occurrence that is a mention solely
because a subsection label follows is re-judged under
R1–R3 and R6; the freeze then applies R4 (the unchanged
`verify_frozen_span`) and R5 span checks. The flattened
classifier is unchanged. R6's anchor hrefs come from an
additive `toolkit/html_headings.py` extension
(`anchor_hrefs` per block character, `anchor_href` per
occurrence) that changes no existing field. The
synthetic corpus separates the genuine shape from the
index shapes, so the rule is encoded and the Sony
(SONY) fallback does not run. Neither filer converts:
ASML's candidates are rejected by R3 (5 and 2 words, 0
sentence terminators after the labels — the back-index
listing), and HMC's end candidate passes R1, R2 and R6
but is rejected by R3 (45 words, 1 sentence terminator,
below the pre-registered 50 words and two terminators).
The thresholds are not tuned after inspection. The
survey (`scripts/survey_forecast_tables_28_1.py`)
records both UNKNOWN with the measured reasons and the
Toyota control passes. The regression gate re-runs the
20.1, 21.1, 23.2, 24.2, 26.2 and 27.2 survey scopes and
the frozen re-evaluation (22.3/23.2/24.2/26.2 scopes)
with 0 mismatches. The body read stays at 45 chunks:
figure 4/45, combined 37/45 with the direction fallback
(36/45 under the 18.1 combined), lexicon 38/45,
direction 20/45. The verdict is recorded in the eval
record (`round_28_1`, verdict `win`, outcome
`all_unknown`, `accepted_unknown` true).

### The rule (R1–R6, fixed before inspection)

A new classification path may return **heading** for a
marker occurrence that ends its block (or ends it with a
bare heading terminator) and whose next block begins
with a subsection label, only when **all** of R1–R5
hold; R6 is recorded for every candidate and rejects
when it mismatches:

- **R1 (title line):** the occurrence is outside any
  `<a>` element and the marker ends its block, or ends
  it with only `.` or U+201D.
- **R2 (subsection label):** the next block's text
  matches `^A\.\s+\S`, is at most 160 characters, and
  contains no sentence-ending period after the label's
  own period. Only the `A.` label qualifies; a
  `B.`-first sequence is an index fragment.
- **R3 (narrative follows):** the block after the label
  is narrative prose: at least 50 whitespace-separated
  words, at least two sentence terminators (`.` `!`
  `?`), does not begin with a digit, and is not itself
  a label or a marker occurrence.
- **R4 (no second heading):** the resulting frozen span
  passes the unchanged `verify_frozen_span`.
- **R5 (reads as narrative proper):** the frozen span
  is at least 5000 flattened characters and contains at
  least 20 narrative blocks (blocks of at least 50
  words) between the chosen start and end headings.
- **R6 (anchor-target consistency, recorded):** if any
  occurrence of the same marker in the document sits
  inside an `<a>` element with an `href` fragment, the
  candidate block's `id` must equal that fragment; if
  no such anchor occurrence exists, R6 is vacuous and
  the fact is recorded. A mismatch rejects.

The synthetic corpus (`tests/test_annual_mda_survey_28_1.py`,
33 tests) proves the checks separate the shapes before
any live filing is re-judged: the genuine shape
(heading + `A.` label + narrative, 25 narrative blocks,
anchor-consistent) is accepted by R1–R3/R6 and freezes
through the new path with R4 and R5 passing; the
back-index listing is rejected by R3; label + narrative
with a span under 5000 chars is rejected by R5; a
second start heading inside the span is rejected by R4;
the `B.`-first label, the over-160-char label and the
sentence-carrying label are rejected by R2; the
in-anchor candidate is rejected by R1 (and by the
existing in-anchor rule before it); the anchor-target
mismatch is rejected by R6; a label inside the heading
block itself is rejected by R1. Existing headings and
non-label mentions keep their existing classifications
with no label-rule record, and the flattened classifier
still reads a label-followed occurrence as a mention —
the new path is HTML-only and can change only
label-mention outcomes.

### The re-judgement (recorded live 2026-12-12)

The recorded filings were re-fetched live from EDGAR
and verified against their frozen accessions before
any fixture was written (ASML 0001628280-26-011378,
`asml-20251231.htm`, filed 2026-02-25; HMC
0001193125-26-274991, `d116494d20f.htm`, filed
2026-06-18), then judged flattened first, HTML second,
new path third. No filer substitution; no other filing
was inspected.

| Filer | Candidate | R1 | R2 | R3 | R6 | Verdict |
|---|---|---|---|---|---|---|
| ASML | start, block 36543 (no id) | pass | pass ('A. Operating Results', 20 chars, 0 periods) | **reject** (5 words, 0 terminators) | vacuous | mention |
| ASML | end, block 36590 (no id) | pass | pass ('A. Directors and Senior Management', 34 chars, 0 periods) | **reject** (2 words, 0 terminators) | vacuous | mention |
| HMC | end, block 2698 (`toc116494_21`) | pass | pass ('A. Directors and Senior Management', 34 chars, 0 periods) | **reject** (45 words, 1 terminator) | pass (fragment `toc116494_21` = candidate id) | mention |

ASML is the clean separation the rule was written for:
both candidates are title lines followed by proper
`A.` labels, and both die on R3 because what follows
the label is index matter (5 and 2 words, no sentence
terminators) — the back-index cross-reference listing,
read mechanically. R6 is vacuous for both ASML markers
(no in-anchor occurrence carries an href fragment) and
the fact is recorded in the fixture. HMC is the harder
case and is recorded plainly: its Item 6 section
plainly exists — the blocks after the 45-word
paragraph carry 190 and 171 words of governance prose,
the table of contents link points at the candidate
block, and every check except R3 passes — but R3 as
pre-registered measures the block immediately after
the label, and that block (a 45-word paragraph with a
single sentence terminator) does not meet the
50-word / two-terminator minimum. Tuning R3 after
seeing that outcome would fail the item; the threshold
stands, HMC stays UNKNOWN with the complete measured
reason, and a future conversion would need a newly
pre-registered R3, not a tuned one. Neither filer
reaches R4 or R5 — no span is built — and no Item 8
substitution is made. The new fixtures
(`examples/annual-mda-asml-2026-12-12.json`,
`examples/annual-mda-hmc-2026-12-12.json`) ADD to the
tree; the published 2026-12-08 ASML and 2026-12-11 HMC
fixtures are untouched.

### The survey — both UNKNOWN, control passes

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Verdict |
|---|---|---|---|---|---|---|
| ASML | — (UNKNOWN) | — | — | — | — | no frozen MD&A to survey |
| HMC | — (UNKNOWN) | — | — | — | — | no frozen MD&A to survey |

No filer converts, so there are no evidence columns
and no parse commit exists: the detector never sees a
frozen ASML or HMC MD&A. The Toyota control passes (4
"Forecast" tokens, 5 Table A rows), so the detector is
proven working and the UNKNOWNs are freeze outcomes,
not detector failures. Guidance stays Toyota-only: 15
filers in scope including Toyota, 9 surveyed, 5 UNKNOWN
(ASML, JNJ, JPM, XOM, HMC), Toyota control — restated
from the outcome, unchanged.

### The regression gate — 0 mismatches in every scope

| Survey scope | Surveyed | UNKNOWN | Outcome | Mismatches vs published |
|---|---|---|---|---|
| 20.1 re-run | AAPL, MSFT, SAP | ASML | NEGATIVE | 0 |
| 21.1 re-run | AMZN, GOOGL, META, NVDA, PG | JNJ, JPM, XOM | NEGATIVE | 0 |
| 23.2 scope | AMZN, GOOGL, META, NVDA, PG | JNJ, JPM, XOM | NEGATIVE | 0 |
| 24.2 scope | (20.1 + 21.1 re-runs vs the 24.2 record) | | NEGATIVE | 0 |
| 26.2 re-run | NFLX | — | NEGATIVE | 0 |
| 27.2 re-run | — | HMC | ALL_UNKNOWN | 0 |

The frozen re-evaluation reproduces the 22.3 (30
chunks), 23.2 (35), 24.2 (40) and 26.2 (45) scopes
chunk-by-chunk with 0 mismatches, and the 28.1 default
read against the published 26.2 body passes with 0 new
chunks. The new path changed only ASML's and HMC's
fixtures; no previously published freeze, survey or
score moved.

### The body read — stays at 45 chunks, figure 4/45

Neither re-judged filer contributes chunks, so the
mechanical read stays at 45 chunks (9 scored × 5), not
the 28.1 scope's 60: the shortfall is ASML, JPM and
HMC, recorded not repaired.

| Exhibit | Figure | Combined | Lexicon | Direction |
|---|---|---|---|---|
| ASML | — (UNKNOWN) | — | — | — |
| HMC | — (UNKNOWN) | — | — | — |
| 28.1 scope (45 chunks) | 4/45 | 37/45 | 38/45 | 20/45 |

Combined is 37/45 with the direction fallback and
36/45 under the 18.1 combined, unchanged from the
27.2 scope over the same 45 chunks. The 23.3
diagnostic stays on the 22.3 scope by design.

### What did not change

Scores, stances and agreement rates are identical —
the survey and the body read are reported alongside
the earlier results, never merged into them — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3,
20.1, 20.2, 20.3, 21.1, 21.2, 22.3, 23.2, 23.3, 24.2,
25.1, 25.2, 26.2, 26.3 and 27.2 verdicts are unchanged
(the only eval-output changes are the new `round_28_1`
section and the run date). No published fixture is
re-written — only the two new 2026-12-12 fixtures are
added; the lexicon is UNCHANGED; the figure rule and
`DIRECTION_WINDOW` are UNCHANGED; the 18.3 detector is
UNCHANGED; the flattened-text classifier is UNCHANGED;
the 24.2 classifier is UNCHANGED (the successor calls
it first). No parse commit exists, because no filer
converted.

### What still keeps this from being the most advanced, and why

The rule works as a separator and still converts
nobody. ASML is settled — its candidates are an index
listing and the rule now says so mechanically, with
measurements, instead of by the absence of a heading.
HMC is the open wound: a real Item 6 section, an
anchor-consistent heading, a proper `A.` label, and a
45-word first narrative paragraph that fails a
50-word threshold fixed in advance. The pre-registration
did its job — nobody tuned the number to land the
filer — but the cost is recorded too: R3 measures one
block, and real 20-F prose sometimes opens a subsection
with a short lead paragraph before the long ones. A
future round could pre-register an R3 that reads the
first two blocks after the label, or counts words
across the label's subsection opening, and judge HMC
again under it; this round deliberately does not.
Guidance stays Toyota-only (15 in scope including
Toyota, 9 surveyed, 5 UNKNOWN), the figure rule still
reads only 4 of 45 body chunks, and whether Toyota's
forecast table is a Japanese disclosure tradition or
an exception stays untested — Honda's MD&A is now
provably one pre-registered threshold away from being
freezable, and that distance is measured, not guessed.

### README delta-chain reconciliation (28.1)

The 28.1 entry (+33) is appended to the chain and the
header is regenerated from the live run. No earlier
entry was changed — the 40-test gap before PR #67 stays
recorded as unverifiable, exactly as 17.3 recorded it.

## Round 29.1: windowed R3 for the heading-plus-label rule — ASML/HMC re-judged — WIN (R3W separates the synthetic corpus, ASML does not freeze, HMC converts and is surveyed NEGATIVE; body read grows to 50 chunks)

Protocol §29.1 (pre-registered in
`docs/round-29-protocol.md`): §28.1 encoded R1–R6 and
re-judged ASML and HMC — both UNKNOWN, rejected by R3
alone. R3 as registered measures only the block
immediately after the label. HMC's Item 6 section
plainly exists — its label is followed by a 45-word,
one-terminator lead block and then 190- and 171-word
narrative blocks — but R3 cannot see past the lead
block. ASML's candidates are a back-index listing (5
and 2 words, no terminators). This round pre-registers
the question the 28.1 record left open: can "narrative
follows" be measured over the label's subsection head —
a small bounded window — without letting an index
listing through? The answer is encoded as R3W in
`scripts/fetch_annual_mda_29_1.py` (stdlib only, no new
core dependency), replacing R3 on the
heading-plus-label path only: R1, R2, R4, R5, and R6
are unchanged (R1, R2, and R6 reuse the §28.1
implementation verbatim), the flattened classifier is
unchanged, and the successor applies the existing
classification first, re-judging only mentions solely
because a subsection label follows. The synthetic
corpus separates the genuine subsection-head shape from
the index shapes, so the rule is encoded and the Sony
(SONY) fallback does not run. Re-judged live under it,
HMC converts and ASML does not — the negative control
holds. HMC's end candidate's window holds the 45-word
lead block as an opening fragment, then narrative
blocks of 190 and 171 words (first narrative at
position 2, window total 406), and the span passes R4
and R5 (105,340 chars, 103 narrative blocks), so HMC's
MD&A freezes and is surveyed: no tabular forecast (0
"Forecast" tokens), outcome NEGATIVE. ASML's
candidates' windows hold only short stubs and 1-word
digit-led page numbers before the next subsection's
label stops the window (window totals 6 and 3 words, no
narrative block). The constants were not tuned after
inspection. The regression gate re-runs the 20.1,
21.1, 23.2, 24.2, 26.2, 27.2 and 28.1 survey scopes
and the frozen re-evaluation (22.3/23.2/24.2/26.2
scopes) with 0 mismatches; R3W changes only HMC's
outcome. The body read grows by HMC's five chunks to
50: figure 4/50, combined 42/50 with the direction
fallback (41/50 under the 18.1 combined), lexicon
43/50, direction 21/50. The verdict is recorded in the
eval record (`round_29_1`, verdict `win`, outcome
`negative`).

### The rule (R3W replaces R3 on the heading-plus-label path only)

R1, R2, R4, R5, and R6 are unchanged from §28.1. On
the heading-plus-label path, R3 is replaced by R3W:

- **Window:** the blocks after the label block, in
  document order, at most **3 blocks**, stopping early
  at any block that is a heading candidate (an
  `h1`–`h6` block, or a block carrying a marker
  occurrence the existing classification reads as a
  heading), a marker occurrence, or a
  subsection-label-shaped block (`^[A-Z]\.\s`). The
  window never crosses into the next subsection.
- **R3W passes iff all of:**
  - (i) at least one block in the window is narrative
    prose by the existing definition: at least 50
    whitespace-separated words, at least two sentence
    terminators (`.` `!` `?`), does not begin with a
    digit, and is not itself a label or a marker
    occurrence;
  - (ii) every block before that first narrative block
    is an opening fragment: at least 5 words, not
    digit-led, not a label, marker, or heading. A
    short lead sentence is an opening fragment; a link
    stub (under 5 words) is not;
  - (iii) the window's total word count is at least
    100 (two narrative blocks' worth of prose mass at
    the subsection head).
- Measured values are recorded for every candidate:
  window size, each examined block's word/terminator
  counts and stopper/narrative/fragment verdicts, the
  position of the first narrative block, the three
  condition verdicts, and the window total. The §28.1
  R3 measurement is recorded alongside as a
  non-deciding reference.

Justification, fixed in the protocol: R3's purpose is
"narrative follows the label". A subsection head may
legitimately open with a one-sentence lead before its
first full paragraph; a 3-block window tests the head
without reaching into the body. The 50/2 narrative
definition is the existing constant, reused unchanged.
The 5-word fragment floor excludes link stubs. The
100-word window total requires prose mass, not
accumulated fragments. R4 (`verify_frozen_span`,
no-second-heading) and R5 (span at least 5000 flattened
characters, at least 20 narrative blocks) still guard
the frozen span, per the JPM lessons.

The synthetic corpus
(`tests/test_annual_mda_survey_29_1.py`, 43 tests)
proves the separation before any live filing is
re-judged: genuine label + narrative immediately
accepts (R3 parity — the §28.1 R3 reference also
passes); label + 45-word lead fragment + narrative
accepts at position 2 (the R3 reference rejects it);
label + two fragments + narrative at position 3
accepts; three fragments totalling 120 words with no
narrative block reject on condition (i); narrative at
position 4 rejects outside the window; a 3-word stub
and a digit-led block reject on condition (ii);
narrative only after a `B.` label rejects because the
window stops; the ASML back-index shape (5- and 2-word
blocks) rejects; heading-candidate and
marker-occurrence stoppers reject; the 100-word total
boundary is pinned (100 accepts, 99 rejects on (iii)
alone, and a single narrative block before a `B.`
label rejects on (iii)); the narrative boundaries
(50/2 exact, 49 words, 50 words/1 terminator) and the
fragment boundaries (5 words/0 terminators accepts as
a fragment, 4 words rejects) are pinned; a
narrative-in-window span under 5000 chars rejects by
R5 and a second start heading by R4; R1/R2/R6 parity
shapes (B.-first, in-anchor, anchor mismatch, long
and sentence-carrying labels) reject as in 28.1.
Existing headings and non-label mentions keep their
existing classifications with no label-rule record,
and the flattened classifier still reads a
label-followed occurrence as a mention — the new path
is HTML-only and can change only label-mention
outcomes.

### The re-judgement (recorded live 2026-12-13)

The recorded filings were re-fetched live from EDGAR
and verified against their frozen accessions before
any fixture was written (ASML 0001628280-26-011378,
`asml-20251231.htm`, filed 2026-02-25; HMC
0001193125-26-274991, `d116494d20f.htm`, filed
2026-06-18), then judged flattened first, HTML second,
heading-plus-label path with R3W third. No filer
substitution; no other filing was inspected.

| Filer | Candidate | R1 | R2 | R3W | R6 | Verdict |
|---|---|---|---|---|---|---|
| ASML | start, block 36543 (no id) | pass | pass ('A. Operating Results', 20 chars) | **reject** (window: 5-word stub + 1-word page number '54', stopper 'B. Liquidity and Capital Resources'; total 6, no narrative) | vacuous | mention |
| ASML | end, block 36590 (no id) | pass | pass ('A. Directors and Senior Management', 34 chars) | **reject** (window: 2-word stub + 1-word page number '77', stopper 'B. Compensation'; total 3, no narrative) | vacuous | mention |
| HMC | end, block 2698 (`toc116494_21`) | pass | pass ('A. Directors and Senior Management', 34 chars) | **pass** (window: 45-word/1-terminator lead fragment, 190-word/7 narrative, 171-word/8 narrative; first narrative at position 2, total 406) | pass (fragment `toc116494_21` = candidate id) | heading via label rule |

HMC converts. Its Item 5 start heading is located by
the existing HTML path (block 1900, id
`toc116494_15`, flat 326237–326281 — the same heading
28.1 located), and the end heading via the label rule
(flat 431577–431619). The span passes R4 (the
unchanged `verify_frozen_span`: no second start
heading inside it) and R5 (105,340 flattened chars,
103 narrative blocks among 797 blocks between the
headings), so the MD&A freezes at 105,340 chars
(`html_structure_29_1_label_rule`). The window is what
changed, not a threshold: the fixture records the
§28.1 R3 reference measurement (45 words, 1
terminator) alongside, and it still rejects under the
old rule. ASML is the negative control, and it holds
with room to spare: both windows stop at the next
subsection's `B.` label with totals of 6 and 3 words —
the back-index listing's stubs and page numbers, two
orders of magnitude under the 100-word prose-mass
floor, with no narrative block anywhere the window is
allowed to look. ASML stays UNKNOWN with the complete
R3W measurements in its fixture; no Item 8
substitution is made. The new fixtures
(`examples/annual-mda-asml-2026-12-13.json`,
`examples/annual-mda-hmc-2026-12-13.json`) ADD to the
tree; every earlier ASML/HMC fixture is untouched.

### The survey — HMC surveyed, NEGATIVE; ASML UNKNOWN

| Filer | MD&A chars | "Forecast" | "forecast" | "outlook" | Outlook-header tables | Verdict |
|---|---|---|---|---|---|---|
| ASML | — (UNKNOWN) | — | — | — | — | no frozen MD&A to survey |
| HMC | 105,340 | 0 | 0 | 0 | 0 | no tabular forecast |

HMC's frozen MD&A carries no tabular forecast: 0
"Forecast" tokens, 0 "forecast" any case, 0 "outlook",
0 outlook-header tables, 2 Consolidated Statements
mentions (historical tables with period columns only),
0 prose guidance figures. The Toyota control passes (4
"Forecast" tokens, 5 Table A rows), so the detector is
proven working and the NEGATIVE is a property of
HMC's MD&A, not a detector failure. No detector pass
occurred, so no shape-rules or parse commits exist.
Guidance stays Toyota-only: 15 filers in scope
including Toyota, 10 surveyed, 4 UNKNOWN (ASML, JNJ,
JPM, XOM), Toyota control — restated from the
outcome; HMC's conversion moves it from UNKNOWN to
surveyed. The Japanese-disclosure-tradition question
is now tested on the second Japanese 20-F filer in
scope: Honda's MD&A, unlike Toyota's earnings exhibit,
carries no forecast table at all.

### The regression gate — 0 mismatches in every scope

| Survey scope | Surveyed | UNKNOWN | Outcome | Mismatches vs published |
|---|---|---|---|---|
| 20.1 re-run | AAPL, MSFT, SAP | ASML | NEGATIVE | 0 |
| 21.1 re-run | AMZN, GOOGL, META, NVDA, PG | JNJ, JPM, XOM | NEGATIVE | 0 |
| 23.2 scope | AMZN, GOOGL, META, NVDA, PG | JNJ, JPM, XOM | NEGATIVE | 0 |
| 24.2 scope | (20.1 + 21.1 re-runs vs the 24.2 record) | | NEGATIVE | 0 |
| 26.2 re-run | NFLX | — | NEGATIVE | 0 |
| 27.2 re-run | — | HMC | ALL_UNKNOWN | 0 |
| 28.1 re-run | — | ASML, HMC | ALL_UNKNOWN | 0 |

The frozen re-evaluation reproduces the 22.3 (30
chunks), 23.2 (35), 24.2 (40) and 26.2 (45) scopes
chunk-by-chunk with 0 mismatches, and the 29.1 default
read against the published 26.2 body passes with 0
mismatches and exactly HMC's 5 new chunks. R3W changed
only HMC's outcome (UNKNOWN → frozen and surveyed);
ASML's outcome did not move, and no previously
published freeze, survey or score moved.

### The body read — grows to 50 chunks, figure 4/50

HMC contributes its five chunks, so the mechanical
read grows to 50 chunks (10 scored × 5), not the 29.1
scope's 60: the shortfall is ASML and JPM, recorded
not repaired.

| Exhibit | Figure | Combined | Lexicon | Direction |
|---|---|---|---|---|
| ASML | — (UNKNOWN) | — | — | — |
| HMC (5 chunks) | 0/5 | 5/5 | 5/5 | 1/5 |
| 29.1 scope (50 chunks) | 4/50 | 42/50 | 43/50 | 21/50 |

Combined is 42/50 with the direction fallback and
41/50 under the 18.1 combined: the +5 combined and
lexicon and +1 direction over the 28.1 scope are
exactly HMC's chunks (figure None on all five,
lexicon non-None on all five). The 23.3 diagnostic
stays on the 22.3 scope by design.

### What did not change

Scores, stances and agreement rates are identical —
the survey and the body read are reported alongside
the earlier results, never merged into them — and the
13.3, 14.2, 14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3,
17.1, 17.2, 17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3,
20.1, 20.2, 20.3, 21.1, 21.2, 22.3, 23.2, 23.3, 24.2,
25.1, 25.2, 26.2, 26.3, 27.2 and 28.1 verdicts are
unchanged (the only eval-output changes are the new
`round_29_1` section and the run date). No published
fixture is re-written — only the two new 2026-12-13
fixtures are added; the lexicon is UNCHANGED; the
figure rule and `DIRECTION_WINDOW` are UNCHANGED; the
18.3 detector is UNCHANGED; the flattened-text
classifier is UNCHANGED; the 24.2 and 28.1 classifiers
are UNCHANGED (the successor calls the 24.2 classifier
first and reuses the 28.1 R1/R2/R6 implementation).
No parse commit exists, because the detector did not
pass on the converted filer.

### What still keeps this from being the most advanced, and why

The window did the job the single-block rule could
not: it converted a real section whose head opens with
a short lead, and it kept the index listing out by two
orders of magnitude of prose mass, with the separation
proven on synthetic shapes before the live re-judgement
and the negative control holding on the real filing.
What it did not do is find a second guidance filer.
Honda's MD&A is now frozen, surveyed, and read — and
it carries no forecast table, no "Forecast" token, no
outlook header: the second Japanese 20-F filer in
scope does not disclose guidance the way Toyota's
earnings exhibit does, so guidance remains Toyota-only
(15 in scope including Toyota, 10 surveyed, 4
UNKNOWN) and the figure rule still reads only 4 of 50
body chunks. ASML's UNKNOWN is now measured three
ways (flattened absence, R3 rejection, R3W window
totals of 6 and 3) and looks structural: its Item 5/6
markers occur only in the back-index listing this
extraction can see, so converting ASML would need a
different pre-registered extraction idea, not a wider
window — widening the window toward the index's
neighbouring matter is exactly what the stopper and
the 100-word floor exist to refuse. The remaining
UNKNOWNs (ASML, JNJ, JPM, XOM) each need their own
pre-registered mechanical idea; none is assumed here.

### README delta-chain reconciliation (29.1)

The 29.1 entry (+43) is appended to the chain and the
header is regenerated from the live run. No earlier
entry was changed — the 40-test gap before PR #67 stays
recorded as unverifiable, exactly as 17.3 recorded it.

## Round 30.3: next guidance exhibit — Sony (SONY) — WIN (Sony attempted under the established rules and UNKNOWN with the complete mechanical reason; body read stays at 50 chunks)

Protocol §30.3 (pre-registered in
`docs/round-30-protocol.md`): Sony Group Corporation
(SONY) was named in §28.1's fallback and again in
§29.1's, and remained uninspected — no Sony filing had
been fetched, frozen, or surveyed under any round.
§29.1's R3W converted HMC (the ASML negative control
holds) and HMC surveyed NEGATIVE, so guidance remains
Toyota-only across 10 surveyed filers with 4 UNKNOWN
(ASML, JNJ, JPM, XOM). This round attempts Sony — a
foreign private issuer filing on Form 20-F — under the
now-established rules, unchanged: ticker, CIK and form
resolved from the EDGAR ticker table and submissions
index only; the Item 5 section (Operating and
Financial Review and Prospects) frozen by the
flattened classifier first, HTML structure second, the
heading-plus-subsection-label path with R3W third
(R1/R2/R4/R5/R6 and the R3W constants 3 blocks / 5
words / 100 words / 50–2 exactly as registered in
§29.1; nothing re-tuned for Sony). No substitute filer
may be chosen after inspection. Sony does not freeze:
the Item 5 start heading is located (block 1098, flat
342865–342909) but the Item 6 end candidate (block
1634, no id) is rejected by R2, R3W and R6 with every
measurement published, so Sony is UNKNOWN — a valid
documented outcome; no Item 8 or financial-statements
substitution is made. The survey records SONY UNKNOWN
(outcome `all_unknown`) with the Toyota control
passing, and no shape-rules or parse commits exist.
The regression gate re-runs the 20.1, 21.1, 23.2,
24.2, 26.2, 27.2, 28.1 and 29.1 survey scopes and the
frozen re-evaluation (22.3/23.2/24.2/26.2 scopes) with
0 mismatches; this item changes only Sony's outcome
(newly attempted). The body read extends to 13
exhibits and stays at 50 chunks (Sony contributes
none): figure 4/50, combined 42/50 with the direction
fallback (41/50 under the 18.1 combined), lexicon
43/50, direction 21/50. The verdict is recorded in the
eval record (`round_30_3`, verdict `win`, outcome
`all_unknown`).

### Resolution and the freeze attempt

Resolution (EDGAR only): the ticker table maps SONY
to CIK 313838 (Sony Group Corp, tickers SONY/SNEJF)
and the submissions index names the most recent Form
20-F, accession 0001193125-26-274893
(`d28719d20f.htm`, filed 2026-06-18). The resolution
evidence is recorded in the fixture
(`examples/annual-mda-sony-2026-12-14.json`); no
substitute filer was chosen and no other filing was
inspected under this item.

The freeze runs in `scripts/fetch_annual_mda_30_3.py`
(stdlib only, no new core dependency), reusing the
§29.1 machinery verbatim — the successor classifier,
R3W, the label-rule evaluation and the heading
locator — with R4 (the unchanged `verify_frozen_span`)
and the unchanged R5 span constants, so no constant
can drift. Measured on the live filing (14,938 HTML
blocks, provenance flattening identical to the
pipeline):

- **Item 5 start:** 5 occurrences; block 1098 is a
  section heading by the existing HTML path (the
  marker ends its block and body prose follows), flat
  342865–342909. The start boundary exists.
- **Item 6 end:** 8 occurrences, none a section
  heading after the start. The one label-rule
  candidate is block 1634 (no id) — the filing's Item
  6 heading position, read as a mention solely
  because a subsection label follows. R1 passes (the
  marker ends its block, outside any anchor). **R2
  rejects:** the next block is a bare `A.` (2 chars)
  and the label text ("Directors and Senior
  Management") sits in the following block, so the
  registered one-block label shape (`^A\.\s+\S`) does
  not match — Sony's HTML splits the label across two
  blocks. **R3W rejects:** the window after the label
  holds the 4-word label text (not an opening
  fragment — under the 5-word floor), a 59-word lead
  block with 1 sentence terminator (an opening
  fragment, but not narrative prose under the
  unchanged 50/2 definition), and a 3-word "Board of
  Directors" block — no narrative block (condition
  (i) fails), window total 66 words (condition (iii)
  fails), no stopper. **R6 rejects:** the table of
  contents link's fragment `txa28719_20` does not
  equal the candidate block's id (None). The §28.1 R3
  reference (4 words, 0 terminators) also rejects,
  recorded as a non-deciding reference.

With no end boundary, no span is frozen and R4/R5 are
never reached (recorded as null in the fixture). The
flattened classifier's reason agrees mechanically:
the end marker occurs 8 times but never as a section
heading after the MD&A start. No constant was tuned
for Sony: the split label, the one-terminator lead,
and the missing anchor id are read by the established
rules exactly as registered — each rejection is a
different rule reading a different measured fact, and
the candidate would need all three to change shape
before it could freeze.

The synthetic corpus
(`tests/test_annual_mda_survey_30_3.py`, 19 tests)
pins the shapes before the fixture is judged: the
Sony shape (split label + 59-word one-terminator lead
+ anchor mismatch) rejects by R2, R3W and R6 with the
measured window (4/59/3 words, total 66) and stays
UNKNOWN through the full freeze; the split label alone
rejects by R2 even with narrative prose after it; a
59-word one-terminator lead with a one-block label
accepts at position 2 (the HMC shape — the lead alone
is not the rejection); the genuine shape freezes via
the 30.3 recording with R4/R5 passing; the stubbed
fetch resolves and records the accession, freezes the
genuine shape, stays UNKNOWN on the Sony shape, and
records a documented non-attempt when no 20-F
resolves. The frozen fixture pins every measured
value above; the survey, regression re-runs, body
read and eval record are pinned from script output;
no test touches the network, and the EDGAR contact
email appears in no committed file (pinned by
`test_no_email_address_in_fixture` and
`test_no_email_address_in_results`).

### Survey, regression gate, and body read

The survey (`scripts/survey_forecast_tables_30_3.py`)
runs the unchanged 18.3 detector with the Toyota
control: the control passes (4 "Forecast" tokens, 5
Table A rows), SONY is UNKNOWN with the fixture's
measured reason, outcome `all_unknown` — no MD&A is
surveyed, so no detector pass can occur and no
shape-rules or parse commits exist. Guidance stays
Toyota-only: 16 filers in scope including Toyota, 10
surveyed, 5 UNKNOWN (ASML, JNJ, JPM, XOM, SONY),
Toyota control — restated from the outcome; Sony's
attempt moves it into scope as UNKNOWN.

The regression gate (protocol §30.3 step 4) re-runs
the 20.1, 21.1, 23.2, 24.2, 26.2, 27.2, 28.1 and 29.1
survey scopes against their published records — 0
mismatches in all eight scopes — and the frozen
re-evaluation reproduces the 22.3 (30 chunks), 23.2
(35), 24.2 (40) and 26.2 (45) scopes chunk-by-chunk
with 0 mismatches, the 30.3 default read against the
published 26.2 body passing at 0 mismatches with 5
new chunks (HMC's, carried from 29.1). Only Sony's
outcome changed; no previously published freeze moved.

The body read extends to the 30.3 scope (13 exhibits:
the 29.1 twelve plus SONY, UNKNOWN) and stays at 50
chunks — protocol §30.3 step 4 extends the read by
five chunks only if frozen. The numbers are the 29.1
numbers unchanged:

| scope | figure | combined | lexicon | direction |
|---|---|---|---|---|
| 30.3 scope (50 chunks) | 4/50 | 42/50 | 43/50 | 21/50 |

(18.1 combined 41/50 without the direction fallback;
expected 65 chunks, shortfall 15 — ASML, JPM and SONY
UNKNOWN.) The 22.3, 23.2, 24.2, 26.2, 27.2, 28.1 and
29.1 scopes are unchanged by this extension, and
their published results never move. The survey and
the body read are reported alongside the earlier
results, never merged into them — and the 13.3, 14.2,
14.3, 15.1, 15.2, 15.3, 16.1, 16.2, 16.3, 17.1, 17.2,
17.3, 18.1, 18.2, 18.3, 19.1, 19.2, 19.3, 20.1, 20.2,
20.3, 21.1, 21.2, 22.3, 23.2, 23.3, 24.2, 25.1, 25.2,
26.2, 26.3, 27.2, 28.1 and 29.1 verdicts are
unchanged (the only eval-output changes are the new
`round_30_3` section and the run date). No published
fixture is re-written — only the new 2026-12-14 Sony
fixture is added; the lexicon is UNCHANGED; the
figure rule and `DIRECTION_WINDOW` are UNCHANGED; the
18.3 detector is UNCHANGED; the flattened-text
classifier is UNCHANGED; the 24.2, 28.1 and 29.1
classifiers are UNCHANGED (the 30.3 fetch reuses the
29.1 successor machinery verbatim). No parse commit
exists, because Sony did not freeze.

### What still keeps this from being the most advanced, and why

Sony was the last named, uninspected candidate, and
the established rules read it cleanly — which is
itself the finding: the freeze machinery now converts
or rejects on measured facts that are easy to state,
and Sony fails on three independent ones. Its Item 6
heading is real and its Item 5 start is located; what
blocks the freeze is presentation, not absence: the
`A.` label is split across two HTML blocks, the
subsection head's lead sentence carries one terminator
in 59 words with no second narrative block inside the
3-block window, and the heading block carries no id
for the contents link to match. Any one of those
shapes, alone, the rules already handle (a
one-terminator lead converted HMC; a missing id is
vacuous when no contents link exists); together they
leave no end boundary the registered rules can use.
Converting Sony would need a new pre-registered
mechanical idea — for example a split-label rule
joining a bare `A.` block to its following text block
— judged against the ASML negative control before
adoption, exactly as R3W was; tuning R2, R3W or R6
after seeing Sony's measurements is what this round
refuses to do. Guidance therefore remains Toyota-only
across 16 filers in scope (10 surveyed, 5 UNKNOWN),
and the figure rule still reads only 4 of 50 body
chunks. The remaining UNKNOWNs (ASML, JNJ, JPM, XOM,
SONY) each need their own pre-registered mechanical
idea; none is assumed here, and figure-channel work
on the 50-chunk read remains the Round 31 candidate
the §30.3 audit named.

### README delta-chain reconciliation (30.3)

The 30.3 entry (+19) is appended to the chain and the
header is regenerated from the live run. No earlier
entry was changed — the 40-test gap before PR #67 stays
recorded as unverifiable, exactly as 17.3 recorded it.

## Round 20.2: column-count-agnostic sum checks + spacing-tolerant FX premise — WIN (the revision table is recomputed; the outcome is complete)

Protocol §20.2 (pre-registered in
`docs/round-20-protocol.md` before any implementation).
The 19.2 revision history was one quarter deep and Table A
only: Supplemental 1 (5 rows) and Supplemental 2 flow
parents (3 rows) were UNKNOWN because the pre-registered
sum cross-checks (17.2 (c)/(d), 18.2 (a)/(b)) were written
for the half-year exhibit's 9-column tables and failed on
shape against the prior Q1 exhibit's 6-column tables, and
the FX premise rows (2) were UNKNOWN because the fixed
reader pattern needed the number immediately after the
colon while the prior exhibit writes "as premise: 160"
with a space. This PR generalises those two gates —
nothing else changes — and recomputes the revision table.
The revision read stays a measurement, not a direction
signal: no sentiment score, no edge claim, and no trade
call is made from it. Full results in
`docs/personas-team-eval-results.json` under `round_20_2`;
the eval script still exits 0 on the 11.1/11.2/12.2 win
rule — the 20.2 verdict does not change the exit code.

### The two generalisations (recorded as the diffs they are)

1. **Sum checks, generalised.** The Supplemental 1 sum
   cross-checks (17.2 (c)/(d)) and Supplemental 2 sum
   cross-checks (18.2 (a)/(b)) run over WHATEVER number of
   period columns the parent row carries (N ≥ 2, N =
   len(parent values) − 1, the last token being the forecast
   column), comparing sub-row sums to parent totals on all
   N columns within the SAME ±1.0 billion yen tolerance.
   The tolerance is unchanged; only the fixed column count
   is removed. A parent row carrying fewer than 2
   period-column values is still UNKNOWN (no columns to
   check). Each check now records the N it ran at
   (`n_period_columns`).
2. **FX premise pattern, spacing-tolerant.** The reader
   tolerates optional whitespace between the colon and the
   number — "as premise:160" and "as premise: 160" both
   match. The single diff is a `\s*` added after the colon
   in `toolkit/table_guidance.py` (`_TABLE_B_PREMISE_RE`):
   `as premise:(-?[\d,]+(?:\.\d+)?)` →
   `as premise:\s*(-?[\d,]+(?:\.\d+)?)`. NOTHING else
   widens: no new label variants, no unit changes, no other
   whitespace positions.

The generalisation was proven on synthetic tables BEFORE
the frozen run, in `tests/test_revision_toyota_20_2.py`:
sum checks passing and failing on 6-column, 9-column,
3-column and 12-column tables (including the ±1.0
tolerance boundary: a 1.0 mismatch passes, a 1.0001
mismatch fails), a parent row with fewer than 2 period
values (UNKNOWN, with the N = 2 boundary passing), a
missing sub-row (UNKNOWN with the label named); the FX
pattern matching with zero, one and two spaces after the
colon and NOT matching a space BEFORE the colon or a
different label. The frozen exhibits were run only after
the synthetic suite passed. The current 9-column exhibit
still passes with IDENTICAL values under the generalised
rule — a regression check, run before the prior exhibit
and recorded in the eval JSON as
`round_20_2.current_exhibit_regression` (identical diffs,
generalised checks pass, N = 9 on every check).

The 19.2 section stays as the historical record: the
19.2 module pins its fixed rules explicitly
(`SUM_PERIOD_COLUMNS_19_2 = 9`,
`PREMISE_RE_19_2 = as premise:(-?[\d,]+(?:\.\d+)?)`),
so the published 19.2 table recomputes identically — the
eval's `round_19_2` section is byte-identical after this
round — and the before/after flips below are derived by
diffing that pinned re-derivation against this
recomputation (re-derived from the frozen fixtures, never
copied from the eval-results JSON). The comparison rule
(19.2 rule 3), the sub-row forecast rule and every other
reader are unchanged; both Toyota fixtures stay frozen.

### The recomputed revision table — 15 measured, 0 UNKNOWN

| Table | Metric | Old | New | Direction | Magnitude |
|---|---|---|---|---|---|
| Table A | Sales revenues | 54,000,000 JPY million | 53,500,000 JPY million | lowered | 0.93% small |
| Table A | Operating income | 3,400,000 JPY million | 3,900,000 JPY million | raised | 14.71% medium |
| Table A | Income before income taxes | 4,570,000 JPY million | 4,960,000 JPY million | raised | 8.53% medium |
| Table A | Net income attributable to Toyota Motor Corporation | 3,250,000 JPY million | 3,570,000 JPY million | raised | 9.85% medium |
| Table A | Earnings per share attributable to Toyota Motor Corporation — Basic | 272.17 JPY | 299.95 JPY | raised | 10.21% medium |
| Supplemental 1 | Sales Revenues | 54,000 JPY billion | 53,500 JPY billion | lowered | 0.93% small |
| Supplemental 1 | Operating Income | 3,400 JPY billion | 3,900 JPY billion | raised | 14.71% medium |
| Supplemental 1 | Share of Profit (Loss) of Investments Accounted for Using the Equity Method | 580 JPY billion | 600 JPY billion | raised | 3.45% small |
| Supplemental 1 | Income before Income Taxes | 4,570 JPY billion | 4,960 JPY billion | raised | 8.53% medium |
| Supplemental 1 | Net Income Attributable to Toyota Motor Corporation | 3,250 JPY billion | 3,570 JPY billion | raised | 9.85% medium |
| Supplemental 2 | R&D Expenses | 1,600 JPY billion | 1,600 JPY billion | unchanged | 0.00% small |
| Supplemental 2 | Depreciation Expenses | 1,650 JPY billion | 1,650 JPY billion | unchanged | 0.00% small |
| Supplemental 2 | Capital Expenditures | 2,300 JPY billion | 2,300 JPY billion | unchanged | 0.00% small |
| FX | Yen to US Dollar Rate | 160 rate | 157 rate | lowered | 1.88% small |
| FX | Yen to Euro Rate | 181 rate | 182 rate | raised | 0.55% small |

10 rows flip from 19.2, all UNKNOWN → measured: the 5
Supplemental 1 rows, the 3 Supplemental 2 flow parents,
and both FX rows. Table A is unchanged — same values,
same directions, same magnitudes as 19.2. The prior
exhibit's generalised sum checks pass at N = 6 (largest
absolute column mismatch 0.3 Supplemental 1, 0.4
Supplemental 2 — the same numbers the 19.2 diagnostic
reported as evidence only, now the gate itself). The prior
FX forecasts now read 160 (USD) and 181 (EUR) from the
spaced premise tokens; the current exhibit's unspaced
tokens (157 / 182) read identically to before. Every
measured row carries its old/new source spans. The
outcome is COMPLETE — fuller than 19.2's 5/15 — and the
verdict is the table, not a target count.

### What did not change

Scores, stances and agreement rates are identical on all
four filers — a revision measurement never sources a
section or sets a stance — and the 13.3, 14.2, 14.3, 15.1,
15.2, 15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1,
18.2, 18.3, 19.1 and 19.3 verdicts are unchanged. The
19.2 section is byte-identical (pinned re-derivation,
above). The only movement in any earlier section is
additive evidence: the 17.2 and 18.2 sum checks each gain
the `n_period_columns: 9` key recording the column count
they ran at — no verdict, value, diff or pass/fail changed
there. The only changes in the eval output are the new
`round_20_2` section, those six added keys, and the run
date. Both guidance fixtures are byte-unchanged; the
lexicon is UNCHANGED; the figure rule is UNCHANGED. The
16.1 section's figure lists are NOT "fixed" back: the
range guard (17.1) means ASML Q3 shows sales + income
only — that is the 17.1 consequence, not a regression.

### What still keeps this from being the most advanced, and why

The revision history is now complete for the one quarter
it covers — 15/15 measured, Table A through FX — but it is
still one quarter deep and Toyota-only: the sum checks and
the premise reader are no longer the lag, the depth is.
There is no chain of three forecasts to show a revision
trend, no second filer has a forecast table to revise, and
the 30-title combined read still stands at 9/30 with 21
titles None — the passage gain is still lexicon-only
because the figure rule cannot see "up 12 percent"
spelled out. The generalisation is column-count-agnostic
but shape-bound in the other direction: a parent row with
fewer than 2 period values is still UNKNOWN, and a future
exhibit whose sub-rows disagree with the parent by more
than ±1.0 billion yen on any column will fail the gate by
design — the tolerance was not tuned to the data, and
must not be. The revision is a measurement, not a signal
— nothing in this round says whether a raised forecast is
good news, and no trade call is made from it.

### README delta-chain reconciliation (20.2)

The 20.2 entry (+34) is appended to the chain and the
header is regenerated from the live run. No earlier entry
was changed — the 40-test gap before PR #67 stays recorded
as unverifiable, exactly as 17.3 recorded it.

## Round 20.3: spelled-out percentage figure rule — WIN (one previously-None passage gains a figure score)

Protocol §20.3 (pre-registered in
`docs/round-20-protocol.md` before any implementation).
The 30-title combined read stands at 9/30 with 21 titles
None, and the one passage gain (19.3) is lexicon-only:
AAPL Q3 2026's passage figure is None because "up 12
percent" is spelled out, not a "%" token. The 17.1 figure
rule's channel (a) is defined on percentage + direction
word — and its percentage matcher only recognises the "%"
token. This PR widens ONLY that matcher, as a deliberate
pre-registered rule with synthetic-first proof: in
`toolkit/figure_sentiment.py`, a percentage is a number
followed by "%" OR by the whole-word token "percent" OR by
the whole-word token sequence "per cent"
(case-insensitive). ONLY digits count as the number —
spelled-out number words ("twelve percent") are NOT in
scope. Everything else is the unchanged 17.1 machinery:
the SAME direction-word list, the SAME magnitude bands,
the SAME range guard, the SAME negation handling of
figure-direction, the SAME nearest-noun figure attachment.
No other token, no other channel, no other rule changes.
The lexicon is UNCHANGED. The tie-break is UNCHANGED.
The widened matcher is proven on synthetic titles first
in `tests/test_spelled_out_percent_20_3.py` (the seven
pre-registered cases — "up 12 percent" +1.0 medium,
"down 3 percent" −1.0 small, "rose 8 per cent" +1.0
medium, negated "did not rise 12 percent" flipping to
−1.0, spelled-out range "12 to 14 percent" excluded,
bare spelled-out percentage with no direction word None,
and a "%" title scoring identically to before the change
— plus the rule's boundaries: "percentage" does not
match, "twelve percent" is out of scope,
case-insensitivity, decimals and commas). Full results in
`docs/personas-team-eval-results.json` under `round_20_3`;
the eval script still exits 0 on the 11.1/11.2/12.2 win
rule — the 20.3 verdict does not change the exit code.
The 15.3/16.1/16.2/17.1/17.3/18.1/19.3 sections stay as
the historical record; all fixtures stay frozen. The old
side of the re-score table is the frozen baseline in
`examples/round-20-3-baseline-2026-12-08.json`,
extracted by script from the committed eval-results JSON
at main tip 033f463 — never the live output, never typed.

### The re-score table — old vs new, all 30 titles and all 4 passages

No title changes. Zero of the 30 frozen titles contains
a spelled-out percentage — every percentage in the titles
is a "%" token — so the title re-score is identical
under the widened rule (figure non-None 9/30, combined
non-None 9/30, before and after), which is itself the
regression proof: the widening adds matches, it does not
move existing ones. One passage changes:

| Filer | Quarter | Passage figure old → new | Passage combined old → new | Gained? |
|---|---|---|---|---|
| AAPL | Q3 2026 | None → +1.0, medium ("12 percent" + "up") | +1.0, lexicon_only → +1.0, agreement | Yes — figure score gained |
| ASML | Q3 2026 | None → None | None → None | No |
| SAP | Q3 2026 | None → None | +1.0, lexicon_only → +1.0, lexicon_only | No |
| TM | Q3 2026 | None → None | None → None | No |

The verdict is the table: one previously-None passage
gains a figure score, so this is a WIN under the
pre-registered rule — not a target count, the table
itself. Zero unexplained changes: the single change is
explained by the rule (spelled-out percentage now read),
and the eval records any other kind of change as
unexplained (a lexicon movement under an UNCHANGED
lexicon, a combined movement with no figure movement
under an UNCHANGED tie-break, or a figure movement on a
"%" token) — there are none.

AAPL's passage now reads "up 12 percent" as a figure:
the first percentage token in the passage is "12
percent" with direction word "up" one token away, 12%
is the medium band, and the lexicon's +1.0 ("record")
agrees, so the passage combined stays +1.0 but is now
an agreement of the two components rather than
lexicon-only. (Its "up 14 percent" later in the passage
is the same read on the second percentage; channel (a)
takes the first.) The 19.3 gain itself is unchanged —
AAPL's title is still None and its passage is still
+1.0 — so `round_19_3` still reports WIN with
`n_gained` 1 and outcome "gained"; only the passage's
figure component and combined reason moved, and the
stale 19.3 note claiming the figure rule finds no
percentage in the passage no longer applies (the note
is conditional on the figure being None, so the live
recomputation drops it).

ASML's passage is unchanged: its outlooks are currency
ranges ("between €14.2 billion and €15.2 billion",
"between €44 billion and €45 billion"), excluded by
the UNCHANGED range guard, and "gross margin of 57.5%"
carries no direction word. SAP's passage is unchanged:
"In percentage points" is not a match ("percent" must
be a whole word), and its figures are bare. TM's
passage is unchanged: the filing header blob carries no
direction evidence under either component.

### The 16.1/17.1 consequence — recorded, not fixed

The 16.1 and 17.1 sections are recomputed in the same
eval run from the same widened scorer, so their figure
lists move with it — and here they do not move at all:
16.1 figure non-None 6/20 → 6/20, combined 6/20 →
6/20; 17.1 figure non-None 6/20 → 6/20, combined 6/20
→ 6/20. The reason is the same as the title table's:
no title in the 20-title fixture contains a spelled-out
percentage. The before/after counts are recorded in the
eval's `round_20_3.consequence_16_1_17_1`; nothing was
fixed back, at rebase time or anywhere else. (The
19.3 section's `figure_rule` field still reads
"UNCHANGED (toolkit.figure_sentiment, unified rule
17.1)" — that label is the historical record, as the
16.1 section's rule field still describes the 16.1
rule while the section recomputes under the unified
scorer; the widening itself is recorded in
`round_20_3`.)

### One word the protocol's own example required

The §20.3 synthetic case "rose 8 per cent" is
pre-registered at +1.0, medium — but "rose" is not in
the 17.1 direction-word list as printed, and "rise"
alone cannot read it. This is the exact situation
17.1 faced with "fell" ("sales never fell 5%" → +1.0),
and it is resolved the same way: "rose" is added to
`DIRECTION_WORDS` with the justification recorded in
the code comment. "rose" occurs in no frozen title or
passage (verified by whole-word grep over both title
fixtures and all frozen exhibit texts), so it moves no
frozen score; it makes the printed list match the
protocol's stated semantics. The list is otherwise
unchanged from 17.1.

### What did not change

Scores, stances and agreement rates are identical on
all four filers, and the 13.3, 14.2, 14.3, 15.1, 15.2,
15.3, 16.1, 16.2, 16.3, 17.1, 17.2, 17.3, 18.1, 18.2,
18.3, 19.1 and 19.2 verdicts are unchanged. The only
changes in the eval output are the new `round_20_3`
section, the AAPL passage's figure component and
combined reason inside `round_19_3`, and the run date.
The 30-title fixture is byte-unchanged; both guidance
fixtures and the MSFT exhibit are byte-unchanged; the
lexicon is UNCHANGED; the tie-break is UNCHANGED.

### What still keeps this from being the most advanced, and why

The spelled-out percentage is now read — and the read
is still shallow: 21 of 30 titles stay None under both
title components, and the passage gain is still a
single exhibit (AAPL Q3 2026), now with both
components agreeing instead of one. The widening found
exactly one spelled-out percentage in the whole frozen
record, because the frozen record barely contains any:
no title spells a percentage out, and only one passage
does. The measurement gap is no longer the matcher —
it is the feed itself: 17 of the 21 None titles have
no frozen exhibit body to read at all, and the four
frozen bodies are 600 characters each. A deeper read
needs a wider frozen record (more exhibits, longer
passages), not a wider matcher — and the next matcher
widening on the list, spelled-out number words
("twelve percent"), is explicitly out of scope and
would find nothing in this record either. Guidance is
still Toyota-only, the revision history is still one
quarter deep and Table A only, and the annual MD&A
survey and the column-agnostic revision are the
parallel Round 20 PRs, not this one.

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

- **Four real filers on the team run.** The win is AAPL, ASML and SAP as of
  2026-11-27 plus Toyota as of 2026-12-01. Microsoft is a
  fifth filer for the exhibit-title feed only (Round 15.2:
  four quarters of titles, scored with the lexicon
  unchanged) — no full personas-team run has been done on
  it, so a filer with restatements, non-USD units, or an
  uncovered concept tag could break the input builder (it would
  report UNKNOWN, not fill in). The ASML, SAP and Toyota runs
  already show the pattern: the earnings persona goes UNKNOWN
  on a filer with no quarterly XBRL, and the headline feed goes
  empty on a filer whose latest 6-K predates the 30-day window
  — Toyota is the first foreign filer where it does not go
  empty. The Toyota run also shows the free-cash-flow margin
  going UNKNOWN on a filer whose capex tag is stale. Since
  13.3 the no-XBRL filers at least carry grounded company
  guidance on a guidance-only event — the score/stance gap
  itself is unchanged.
- **The FX stance rule is calibrated for a USD reporter.**
  On ASML and SAP (EUR reporters with large USD revenues) the
  fixed sign rule reads a falling EUR/USD as cautious, while the
  translation read for a EUR reporter runs the other way (a
  stronger dollar lifts EUR-translated overseas earnings).
  The rule is applied unchanged on all four filers — the stance
  is the same sign rule either way — and the reason text says
  so, but the stance itself is not re-derived for the filer's
  reporting currency. A currency-aware FX rule is future work,
  not this PR. (On Toyota, a JPY reporter, the same caveat
  applies: the EUR/USD read is a dollar-regime read, not a
  yen read.)
- **No consensus-estimates source exists in the programme.**
  Eight sources were checked (Yahoo earningsTrend, Zacks,
  Nasdaq.com, MarketBeat, TipRanks, FMP, Alpha Vantage, SEC
  filing guidance — see `docs/earnings-estimates-sources.md`);
  none qualifies. The earnings stance is therefore a
  prior-year comparison, not a consensus surprise, on every
  filer until a source qualifies. Round 13.3 parses filing
  guidance, but that is company guidance, not consensus — it
  is labelled as such and never presented as an expectation.
- **The sentiment lexicon matched zero words.** Filing-item
  text ("Item 2.02 Results of Operations…") carries no
  lexicon word, so the score is None on this fixture. The
  lexicon was committed before any sentiment was computed and
  was not tuned to the headlines; widening it to match filing
  language would be tuning after seeing the result and is not
  done here. Round 13.3 did widen it — from the pre-registered
  fixed source only (SEC 8-K item titles + the filers' own
  filing language), frozen before the re-run — and the score
  is still None on all three filers: the AAPL headline words
  are not sentiment-bearing under that source, and ASML/SAP
  have no in-window headlines. The failure is published in
  the Round 13.3 section above, with the exact reason. A
  richer headline text (press-release titles from 8-K
  exhibits) is what Round 14.2 reads: the titles score
  non-None on 2 of 3 filers with the lexicon unchanged, but
  the read is thin — one title per filer, a lexicon blind to
  bare numbers, and a substring match ("rise" inside
  "Enterprise") in the SAP title — see the Round 14.2
  section above. Round 15.2 widens that feed to four
  quarters per filer plus Microsoft, and the pattern holds
  across the year: AAPL 4/4 on the single word "record"
  (the "records" substring artefact, every quarter), SAP 4/4
  on real words from its swept-in summaries, ASML 0/4 on
  bare reported figures, Toyota 0/4 on header blobs,
  Microsoft 0/4 on clean one-line headlines — see the
  Round 15.2 section above. Round 15.3 corrects that last defect with
  whole-word matching: the 14.2 set re-scores to 1 of 3
  non-None (AAPL's 1.0 was "record" inside "records"), and
  the 13.3 filing-item headlines stay None under the new rule
  — see the Round 15.3 section above. Round 16.1 reads the
  bare figures the lexicon cannot: ASML Q2 and Q3 2026 score
  +1.0 on the sequential sales comparison, SAP 4/4 on the
  stated "up N%" change, for a combined 6 of 20 titles read —
  but AAPL, Toyota and Microsoft still read None on every
  quarter (no figure, no stated change in their titles), so
  the read stays thin — see the Round 16.1 section above. Round 16.2 adds
  negation handling to the scorer (fixed token list, 3-word
  window, polarity flip, double negation cancels), proven on
  synthetic headlines — but no title in the frozen fixtures
  contains a negation token, so the re-score is NO CHANGE (0
  of 23 titles affected); the figure-direction tokens of
  16.1 are not negated in this round, a future gap.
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
