# Round 15 protocol — pre-registered 2026-12-06, before any implementation

Round 15 attacks the two measurement gaps the Round 14 blunt section
names as the lag: guidance that stops at three filers because Toyota
states its forecast as a table, and sentiment that reads on one title
per filer with a substring convention that matches inside unrelated
words. Max 3 PRs. No new core dependencies. No release/tag. Never
force-push main. Branches + PRs only. PR #29 stays open, untouched.
Do not break any deployed workflow (dossier-refresh weekly, volatility
ledger daily, track-record daily, track-record freshness guard,
nightly slow tests, failure alert). Never touch track-record files.
Every report ends with a blunt "What still keeps this from being the
most advanced, and why." section.

User instruction 2026-12-03 ~22:27 NPT (STANDING LOOP): "after every
time you spot the lag, you fix it and work till its the most
powerful, strongest and the most advanced" — Round 15 starts on that
standing instruction, from the Round 14 blunt section, with no fresh
push needed.

## Honest prior (from Round 14)

- 14.1 EDGE CONFIRMED on six fresh symbols (knn15 0.2382,
  adaboost_stumps 0.2323 beat the coin flip 0.2500, pooled with CI
  excluding zero and on every symbol). Still a backtest: never run
  live, never logged a call, never scored forward in TIME.
- 14.2 sentiment WIN — exhibit titles score non-None on 2 of 3
  filers (AAPL 1.0 on "record", SAP 1.0 on profit/rise/outstanding,
  ASML None). Thin, and one matched word is a substring artefact:
  "rise" matches inside "Enterprise". One title per filer, one
  quarter, no comparison across quarters, no second source.
- 14.3 guidance NO EDGE, published failure — Toyota UNKNOWN, 0
  figures. The forecast is a table in millions of yen for FY2027;
  the parser reads prose ranges with an "expect" verb and a 2026
  horizon.
- A time-forward edge test is STILL impossible: the direction
  fixture ends 2026-12-02 and no full quarter of post-fixture data
  exists yet. No attempt is made this round, and none is faked.
- Track record: 19 calls, 12 settled — the headline stays withheld
  below 100 settled calls. The volatility ledger is still far from
  100 scored observations per symbol. No consensus-earnings source
  exists anywhere; none is invented.

## 15.1 Guidance for Toyota: the table reader + FY2027 horizon

### The gap, and what is already known (disclosed, not hidden)

The Toyota exhibit in the FROZEN 14.3 fixture
(`examples/earnings-guidance-toyota-2026-12-01.json`, unchanged)
states its forecast as a table, not prose. The exhibit text is
plain text (HTML stripped at fetch time by `toolkit.guidance.
html_to_text`); the forecast table is a whitespace-flattened text
table in the section headed "3. Forecast of Consolidated Results
for FY2027 (April 1, 2026 through March 31, 2027)". Two of its
figures were already published in the 14.3 PR body (full-year
sales revenues 53,500,000; operating income 3,900,000, millions
of yen). The rule below is therefore written STRUCTURALLY — from
the table's layout, not its values — and is proven on synthetic
tables with different figures, a different fiscal year, and
different units BEFORE it is run on the Toyota fixture. The two
published figures are validation cross-checks, never targets: if
the reader's output disagrees with either cross-check, the PR
publishes the mismatch as a failure and stops. No rule is tuned
to force agreement.

### Table-reader rule (fixed now, mechanical, no outcome tuning)

New module `toolkit/table_guidance.py` (stdlib only). It parses
one forecast table from normalised exhibit text:

1. Locate the section: regex `Forecast of Consolidated Results
   for FY(\d{4})`. The captured year is the horizon label
   (`FY{YYYY}`). The section runs from that match to the next
   `(Note)` marker.
2. Metric labels (fixed vocabulary — the table's own header
   labels, already visible in the frozen fixture, listed in the
   order they appear in the header): "Sales revenues",
   "Operating income", "Income before income taxes",
   "Net income attributable to Toyota Motor Corporation",
   "Earnings per share attributable to Toyota Motor Corporation
   - Basic". Each label must occur exactly once in the section
   header area (between the section header and the units line);
   a label that does not occur means that metric is UNKNOWN, not
   guessed.
3. Units line: after the last label, the tokens "Million yen"
   (each followed by "%") for the first four metrics and "Yen"
   for EPS. Recorded per metric: first four "JPY million", EPS
   "JPY" per share. A unit token the rule does not recognise
   ("Billion yen" in a synthetic table, for example) is handled
   by the same pattern — the unit word after the currency word
   is recorded verbatim — never hardcoded to "Million yen".
4. Data row: the row starting with "Full-year". The numbers after
   it are consumed in order as (value, %change) pairs for the
   first four metrics, then a single value for EPS. The %change
   is the change from the prior fiscal year stated in the section
   header ("(% of change from FY2026)"); it is recorded as a
   qualifier on the figure, not a second figure.
5. Every figure carries a span: the offsets of its value token
   in the exhibit text (`span_start`, `span_end`,
   `exhibit_text[span_start:span_end] == value token`), the
   same span discipline as the prose parser. A figure with no
   span is never emitted.
6. Synthetic-first: the reader is proven on synthetic tables
   BEFORE the Toyota run — different fiscal year, different
   figures, a "Billion yen" unit table, a table with one metric
   missing (that metric UNKNOWN), and a table with no
   "Full-year" row (whole table UNKNOWN). The Toyota fixture is
   run only after the synthetic suite passes.

### Cross-checks (pre-registered, not targets)

(a) The reader's sales-revenues value must equal 53,500,000 and
its operating-income value 3,900,000 (the two figures already
published in 14.3's PR body). (b) Table B agreement: the same
exhibit carries a supplementary table whose "Sales Revenues
(billions of yen)" row ends with a forecast column; the test
locates that row and takes its final numeric token as the Table
B forecast, and agreement means Table A value == Table B value
x 1000. If either cross-check fails, the PR publishes the
mismatch as a failure and stops — no rule tuning to force
agreement.

### FY2027 horizon (prose parser, generic, not Toyota-only)

Extend `HORIZON_PHRASES` in `toolkit/guidance.py` with the exact
2026 pattern shifted by one year: ("fourth-quarter 2027",
"Q4 2027"), ("fourth quarter 2027", "Q4 2027"),
("full-year 2027", "FY2027"), ("full year 2027", "FY2027"),
("Q4 2027", "Q4 2027"), ("for 2027", "FY2027"),
("in 2027", "FY2027"), ("FY2027", "FY2027"). No other prose
parser change: no new metric keywords, no new window changes.
Re-run the prose parser on all four filers' exhibits; any change
to the ASML/SAP/AAPL results is reported (expected: none — their
exhibits are 2026-horizon; verified, not assumed).

### Wiring

`guidance_for_record` falls back to the table reader when
`parse_guidance` returns no figures; table figures carry
`"source": "table"`. The eval reports the 15.1 verdict in a new
`round_15_1` section of `docs/personas-team-eval-results.json`;
the exit-code rule is unchanged. The 14.3 fixture stays frozen.

### Win condition

Toyota guidance grounded via the table reader with at least one
figure carrying a span AND both cross-checks passing — or the
failure published with the exact reason (no forecast section, no
"Full-year" row, cross-check mismatch, or another cause).

### Deliverables

- Table reader + FY2027 horizon extension + tests (synthetic
  tables first, then the Toyota fixture, span containment,
  cross-checks, prose re-run unchanged for AAPL/ASML/SAP) +
  Toyota eval re-run + model-card update.

## 15.2 Sentiment on a wider headline feed

### The gap

14.2 reads one title per filer, one quarter, no comparison across
quarters, no second source. The submissions recordings already
committed (`examples/real-aapl-2026-11-27.json`,
`real-asml-2026-11-27.json`, `real-sap-2026-11-27.json`,
`real-toyota-2026-12-01.json`) carry quarterly earnings filings
back years. This PR reads four quarters per filer, and adds a
fifth filer.

### Quarters and filers (fixed now)

- Quarters: the 4 most recent earnings quarters per filer on or
  before as_of — Q3 2026 (already recorded), Q2 2026, Q1 2026,
  Q4 2025. as_of is 2026-11-27 for AAPL/ASML/SAP and 2026-12-01
  for TM.
- Selection: the SAME rules as 13.3/14.3, from the committed
  submissions recordings, never a fresh list. AAPL: the most
  recent 8-Ks carrying Item 2.02. ASML/SAP/TM: the most recent
  6-Ks with a press-release exhibit, exhibit discovery from the
  filing itself. If a quarter's exhibit cannot be fetched or has
  no press-release exhibit, record UNKNOWN with the reason — no
  substitution, no hand-fill.
- Fifth filer: Microsoft (MSFT, CIK 789019). Fetch its
  submissions recording from EDGAR (new fixture
  `examples/real-msft-2026-12-06.json`), select its 4 most
  recent earnings 8-Ks (Item 2.02) on or before as_of
  2026-12-06, fetch their exhibit 99.1 texts. If MSFT cannot be
  fetched or has no usable exhibits, drop it with a recorded
  reason — the PR still stands on the four existing filers.

### Title rule (fixed now — one principled generalisation)

The 14.2 rule, with exactly one change: the header marker
becomes any exhibit number `99.N` (regex `99\.\d+`, last
occurrence within the first 250 characters) instead of the
literal "99.1" — because 6-K exhibits are 99.2 and other
numbers. All other constants unchanged: 250-character header
window, 600-character title window, " - " dateline separator,
whitespace-strip normalisation with the span narrowed to the
stripped text. New fixture
`examples/exhibit-titles-2026-12-06.json` (per filer per
quarter: ticker, quarter/filed date, accession, title, spans,
status, reason, filing). The 14.2 fixture stays frozen.

### Scoring (fixed now)

Score every extracted title with the 13.3 lexicon UNCHANGED
(`examples/headline-sentiment-lexicon.json` — no word added,
removed or changed) via `toolkit/headlines.lexicon_sentiment`,
under the substring convention in force at 15.2 (15.3 changes
the matching later; the 15.3 re-score is a separate section).
Report per-filer non-None rates across quarters plus the
per-quarter scores. The score is a labelled reading, never a
prediction, never entering the agreement rate.

### Win condition

Titles extracted for at least 3 of the 4 quarters for EACH of
AAPL/ASML/SAP/TM, with per-filer non-None rates reported for
every filer (MSFT reported separately: added with at least 3
quarters, or dropped with the recorded reason). The verdict is
the coverage itself — the feed's width is the result. If
coverage falls short, publish the shortfall with the exact
per-quarter reasons.

### Deliverables

- Multi-quarter fetcher + generalised title extractor + new
  titles fixture + sentiment re-run across quarters + eval
  `round_15_2` section + model-card update. The 13.3/14.3
  guidance fixtures stay frozen.

## 15.3 Sentiment matching: whole words, not substrings

### The gap

The 14.2 win rests partly on a substring artefact: SAP's "rise"
matches inside "Enterprise", and AAPL's "record" matches inside
"records". The lexicon scorer (`toolkit.headlines.
lexicon_sentiment`) counts a word by substring presence — the
same convention as `toolkit.rules_mode.sentiment_score`. This PR
hardens the convention and reports honestly what changes.

### Rule (fixed now, mechanical)

A lexicon word matches only when it appears as a WHOLE WORD —
bounded on both sides by a non-word character (or string
start/end), case-insensitive for English, raw for Nepali. The
lexicon is UNCHANGED (no word added, removed or changed).
Implementation is the builder's choice (regex lookarounds or
tokenisation), but the rule above is the contract. Tests prove
it on SYNTHETIC headlines first, with words that are not the
real cases: "rise" must NOT match inside "sunrise", "record"
must NOT match inside "recording", "growth" must NOT match
inside "outgrowth"; a bare "record", a sentence-initial
"Record", and a hyphen-adjacent word MUST match. The real
titles are the application, never the test.

### Re-score (fixed now)

Re-score every title in the 14.2 fixture AND the 15.2
multi-quarter fixture under the new rule, and re-run the 13.3
filing-item headlines under it (expected: still None on all
three filers — verified, not assumed). Report old (substring)
vs new (word-boundary) score per title, and the verdict change
for the 14.2 set. The protocol does NOT state the expected new
verdict — the builder reports what the rule produces. The 14.2
section in the eval results stays as the historical record
(substring convention); the 15.3 section reports the
new-convention scores plus the change. The 13.3 verdict stays
NO EDGE.

### Win condition

The word-boundary rule is implemented, proven on synthetic
headlines, and every title is re-scored with old-vs-new
reported. The verdict IS the method correction itself. If the
re-score produces no change at all, say so — that would mean
the substring artefacts affected no score, and it is reported,
not hidden.

### Deliverables

- Word-boundary matcher + tests (synthetic headlines first,
  then the full re-score, old-vs-new table) + eval
  `round_15_3` section + model-card update. No lexicon change.

### Sequencing note (for the merge phase)

15.3's branch is built on main + protocol, BEFORE 15.2 merges,
so at build time only the 14.2 titles exist to re-score. The
15.2 multi-quarter re-score is produced during the merge-phase
rebase onto M2, by re-running the eval — the rebase agent
verifies the `round_15_3` section then contains both sets
before pushing.

## Explicit non-goals this round

- Time-forward edge test: still impossible (fixture ends
  2026-12-02; no full quarter of post-fixture data exists).
  No attempt, no faking.
- Track-record headline: stays withheld below 100 settled
  calls (now 12 of 19). This round logs no new calls.
- Volatility ledger: still far from 100 scored observations
  per symbol; no claim is made from it this round.
- Consensus earnings: no source exists anywhere; none is
  invented.

## Merge order

15.1 first (it carries the protocol), then 15.2, then 15.3.
15.2 and 15.3 both touch `docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md` and
`scripts/evaluate_personas_team.py` — at rebase time keep BOTH
`round_15_2` and `round_15_3` sections, in order. Re-run the
full fast suite and confirm all earlier verdicts still report
before pushing. The README history-line arithmetic gap (~40
tests, pre-existing since 13.2; totals correct, check_numbers
passes) is flagged, not a blocker.
