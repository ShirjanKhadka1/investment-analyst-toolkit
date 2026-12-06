# Round 16 protocol — pre-registered 2026-12-06, before any implementation

Round 16 attacks the measurement gap the Round 15 blunt section
names as the lag: the lexicon cannot read a bare reported figure
(ASML's €11.7 billion of net sales and Microsoft's clean headlines
score None), it has no negation handling, and the table reader is
specific to one section shape. Max 3 PRs. No new core dependencies.
No release/tag. Never force-push main. Branches + PRs only. PR #29
stays open, untouched. Do not break any deployed workflow
(dossier-refresh weekly, volatility ledger daily, track-record
daily, track-record freshness guard, nightly slow tests, failure
alert). Never touch track-record files. Every report ends with a
blunt "What still keeps this from being the most advanced, and
why." section.

User instruction 2026-12-03 ~22:27 NPT (STANDING LOOP): "after every
time you spot the lag, you fix it and work till its the most
powerful, strongest and the most advanced" — Round 16 starts on that
standing instruction, from the Round 15 blunt section, with no fresh
push needed.

## Honest prior (from Round 15)

- 15.1 guidance WIN — Toyota grounded via the table reader, 5
  figures with spans, horizon FY2027, both cross-checks pass. The
  live `round_14_3` section now reads WIN as a consequence of the
  fallback wiring; the 14.3 prose failure stays recorded in the
  model card and protocol.
- 15.2 coverage WIN — titles 4/4 quarters for all five filers
  (20 titles), Microsoft added. Non-None rates (word-boundary,
  15.3): AAPL 0/4, SAP 4/4, ASML 0/4, TM 0/4, MSFT 0/4.
  Documented deviation: the 6-K selection requires an earnings
  filing by its own form (the literal rule picked three AGM
  filings).
- 15.3 method correction — word-boundary matching: 14.2 titles
  2/3 -> 1/3 non-None (AAPL's whole 1.0 was "record" inside
  "records"; SAP keeps 1.0 on profit + outstanding); 20-title
  re-score 8/20 -> 4/20. Lexicon unchanged. 13.3 filing-item
  headlines still None.
- The lexicon still cannot see numbers: ASML's titles report a
  figure every quarter and score None; Microsoft's clean
  one-line headlines score None. Three of five filers read None
  on every quarter.
- A time-forward edge test is STILL impossible: the direction
  fixture ends 2026-12-02 and no full quarter of post-fixture
  data exists yet. No attempt is made this round, and none is
  faked.
- Track record: 19 calls, 12 settled — the headline stays
  withheld below 100 settled calls. The volatility ledger is
  still far from 100 scored observations per symbol. No
  consensus-earnings source exists anywhere; none is invented.

## 16.1 Sentiment that reads a bare reported figure

### The gap, and what is already known (disclosed, not hidden)

Under the 15.3 word-boundary lexicon, 16 of the 20 frozen titles
score None: AAPL 4/4, ASML 4/4, TM 4/4, MSFT 4/4. ASML's titles
report a figure every quarter ("ASML reports €11.7 billion
total net sales and €5.0 billion net income in Q3 2026") and the
lexicon has no word for a bare reported figure. The rule below
is therefore written STRUCTURALLY — from what counts as a figure
and what counts as direction — and is proven on synthetic
headlines with different figures, metrics, and quarters BEFORE
it is run on the frozen 20-title fixture. No word is added to
the lexicon. A bare figure with no direction evidence stays
None: magnitude alone is never a score.

### Figure-reading rule (fixed now, mechanical, no outcome tuning)

New module `toolkit/figure_sentiment.py` (stdlib only). It reads
figures from titles in the frozen 20-title fixture
(`examples/exhibit-titles-2026-12-06.json`, unchanged):

1. Figure extraction. A figure is a currency token (currency
   symbol €/$/¥ or code EUR/USD/JPY) + a number (commas and
   decimals allowed) + an optional magnitude word (billion,
   million, trillion). A figure is attached to a metric only
   when a metric noun from the FIXED vocabulary {sales,
   revenue, income, profit, backlog, earnings, EPS, margin}
   occurs within 4 tokens on either side of the figure token;
   the figure attaches to the NEAREST such noun. A figure with
   no metric noun within the window is unattributed and
   ignored. Every attached figure is recorded (metric, value,
   currency, unit, span into the title text); the comparison
   below uses the FIRST attached figure in title order
   (leftmost) — a fixed choice, never cherry-picked.
2. Direction evidence, in this priority order:
   (a) Same-title explicit change. A percentage token in the
   title accompanied by a direction word from the FIXED list
   {up, down, rise, fall, increase, decrease, grew, declined,
   higher, lower} within 3 tokens of the percentage: the
   direction word's sign is the score. A percentage with no
   direction word in range is not evidence.
   (b) Sequential comparison. Same filer, same metric
   (nearest-noun match), same period type, previous quarter's
   title in the frozen fixture. Period type: a title
   containing a "Q{1-4} YYYY" token is quarterly; a title with
   a bare "in YYYY" year and no quarter token is full-year.
   Compare ONLY when both titles are the same period type; a
   quarterly figure is never compared with a full-year figure.
   Values are normalised to a common unit (billion = 1000 x
   million, trillion = 1000 x billion) before comparison; the
   direction is the sign of (current − previous). Equal values
   are no direction (None). The earliest quarter in the
   fixture (Q4 2025) has no previous quarter to compare with,
   so it can only score via channel (a).
3. Score. +1.0 when the direction evidence is positive, −1.0
   when negative, None when there is no direction evidence. A
   bare figure is never scored on magnitude alone.
4. Combination (fixed). A title's reading reports the lexicon
   score (word-boundary, 15.3) and the figure score separately.
   A title counts as "read" (non-None) when EITHER component
   is non-None. The 15.3 lexicon sections stay as the
   historical record; the new `round_16_1` section carries
   figure scores, per-title old-vs-new, and the combined
   non-None rates.
5. Synthetic-first: the rule is proven on synthetic headlines
   BEFORE the real titles — invented figures, metrics, and
   quarters (never the real cases): same-title change up and
   down; sequential rise and fall; full-year vs quarterly
   non-comparison; equal values -> None; a guidance-range
   figure ("expected to be between €44 billion and €45
   billion") must NOT be taken as the reported figure (it sits
   outside the 4-token window of its metric noun); a figure
   with no nearby metric noun is ignored. The frozen fixture
   is run only after the synthetic suite passes.

### Win condition

The figure rule scores non-None on at least 2 of the 16 titles
that are None under the 15.3 word-boundary re-score (AAPL 4,
ASML 4, TM 4, MSFT 4) — or the failure is published with the
exact reason (no direction evidence in any None title, or
another cause). The verdict is the count, not a target filer:
the builder reports which titles the rule reads and which stay
None.

### Deliverables

- Figure-reading module + tests (synthetic headlines first,
  then the 20-title fixture, old-vs-new table, span
  containment) + eval `round_16_1` section + model-card
  update. Lexicon UNCHANGED. The 15.2 fixture stays frozen.

## 16.2 Negation handling for the sentiment scorer

### The gap

The lexicon scorer counts a word wherever it appears, with no
regard for negation: "no growth", "profit did not rise",
"never a record quarter" would all score as if the positive
word stood alone. No title in the frozen fixtures is known to
contain a negation — this PR implements the handling and
reports honestly what changes, including NO CHANGE if nothing
does.

### Rule (fixed now, mechanical)

Negation is handled inside `toolkit/headlines.lexicon_sentiment`
as a new optional parameter (default off, so the 13.3/14.2/15.3
sections remain the historical record):

1. Negation tokens (FIXED list, matched as whole words,
   case-insensitive for English, raw for Nepali): {not, no,
   never, without, fails, failed, did not, does not, do not,
   cannot, unable, misses, missed}. Multi-word tokens ("did
   not", "does not", "do not") match as phrases.
2. Window (fixed): a lexicon match is negated when a negation
   token occurs within 3 words BEFORE the matched word in the
   same title. A match before the negation token is
   unaffected.
3. Effect (fixed): a negated match FLIPS polarity — a positive
   word counts as a negative hit, a negative word counts as a
   positive hit. Negated matches are reported separately in
   the item record (negated_words), so the flip is auditable
   per title.
4. Double negation (fixed): two negation tokens inside the
   window cancel — the match is NOT flipped.
5. Synthetic-first: proven on synthetic headlines BEFORE the
   real titles — negated positives ("no growth", "did not
   achieve growth", "never record revenue", "profit without
   growth"), negated negatives ("no loss", "did not fall",
   "never weak"), negation outside the window (no flip),
   double negation ("not without growth", no flip), a match
   before the negation token (no flip). The real titles are
   the application, never the test.

### Re-score (fixed now)

Re-score every title in the 14.2 fixture AND the 15.2
multi-quarter fixture (20 titles) under the new rule, and
re-run the 13.3 filing-item headlines under it. Report old
(no negation handling) vs new score per title. The protocol
does NOT state the expected new verdict — the builder reports
what the rule produces. If no title in the frozen fixtures
contains a negation token, publish NO CHANGE with the exact
count (0 titles affected) — that is the honest outcome, not a
failure to find one.

### Win condition

The negation rule is implemented, proven on synthetic
headlines, and every title is re-scored with old-vs-new
reported. The verdict IS the method. The 15.3 section stays as
the historical record; the new `round_16_2` section carries
the re-score.

### Deliverables

- Negation handling + tests (synthetic headlines first, then
  the full re-score, old-vs-new table) + eval `round_16_2`
  section + model-card update. Lexicon UNCHANGED. Negation
  applies to lexicon matches only; the figure-direction tokens
  of 16.1 are NOT negated in this round (recorded as a future
  gap).

## 16.3 Table-reader generalisation: the column-oriented supplementary table

### The gap, and what is already known (disclosed, not hidden)

The 15.1 table reader parses exactly one section shape: the
row-wise "Forecast of Consolidated Results" table (Table A),
where the "Full-year" row carries (value, %change) pairs. The
same frozen Toyota exhibit
(`examples/earnings-guidance-toyota-2026-12-01.json`,
unchanged) carries a second, differently-shaped table: the
supplementary material table (Table B), which is
COLUMN-oriented — columns are periods (FY2026 1Q/2Q/First
Half/3Q/4Q/12 months; FY2027 1Q/2Q/First Half/Forecast 12
months) and rows are metrics. The 15.1 cross-check (b) already
located one of its rows informally (the "Sales Revenues
(billions of yen)" row, final token 53,500.0). The rule below
generalises the reader STRUCTURALLY — orientation as a
parameter — and is proven on synthetic tables BEFORE it is run
on the Toyota fixture. The SAP and ASML exhibits in the frozen
13.3 fixture state their outlooks as prose, not tables, so no
second filer has a forecast table in the frozen fixtures; a
second filer's table is a future round.

### Table B rule (fixed now, mechanical, no outcome tuning)

The reader in `toolkit/table_guidance.py` gains a second shape
via a parameterised entry point. The Table A rule is UNCHANGED
(no edits to its behaviour; its regression tests must pass):

1. Locate the supplementary table: regex `Supplemental
   Material for Financial Results for FY(\d{4})`. The captured
   year is the horizon label (`FY{YYYY}`). The table runs from
   that match to the next "Table of Contents" marker, or the
   end of the exhibit text.
2. Forecast column (fixed): the column-header area — between
   the table header and the first metric row — must contain
   the token "Forecast" (the header's final column is the
   "Forecast 12 months" column). If no "Forecast" token
   exists there, the table carries no forecast column and the
   result is UNKNOWN with that reason.
3. Metric rows (fixed labels): "Sales Revenues (billions of
   yen)" and "Operating Income (billions of yen)". Each label
   must occur exactly once in the table region (else that
   metric is UNKNOWN, not guessed); a label occurring more
   than once makes attribution ambiguous, so the reader
   refuses the whole table (the same guard as Table A). Rows
   other than these two (foreign-exchange rates, geographic
   and business-segment sub-rows, the operating-income ratio
   row) are NOT parsed in this round — recorded as out of
   scope.
4. Row values: the numbers following a metric label up to the
   next non-numeric label token belong to that row. The
   forecast value is the LAST numeric token in the row
   segment. A row with fewer than 2 numbers is UNKNOWN for
   that metric.
5. Units: from the label's parenthetical — "(billions of yen)"
   -> "JPY billion", "(millions of yen)" -> "JPY million",
   bare "(yen)" -> "JPY". Fixed units map, never hardcoded to
   one magnitude.
6. Every figure carries a span (offsets into the exhibit
   text); a figure with no span is never emitted. Figures
   carry `"source": "table"` and the table identifier
   ("table_b").
7. Synthetic-first: proven on synthetic column-oriented tables
   BEFORE the Toyota run — different fiscal year, different
   figures, a "millions of yen" unit table, a table with one
   metric row missing (that metric UNKNOWN), a duplicated
   metric label (whole table refused), a table with no
   "Forecast" token (UNKNOWN). The Toyota fixture is run only
   after the synthetic suite passes.

### Cross-checks (pre-registered, validation not targets)

(a) Table B sales-revenues forecast x 1000 must equal the
Table A sales-revenues value (53,500,000, JPY million). (b)
Table B operating-income forecast x 1000 must equal the Table
A operating-income value (3,900,000, JPY million). If either
cross-check fails, the PR publishes the mismatch as a failure
and stops — no rule tuning to force agreement. (The 15.1
cross-check (b) already validated the sales figure
informally; this PR makes Table B a first-class parse and
validates both metrics.)

### Wiring

`guidance_for_record` continues to fall back to the table
reader when the prose parser returns no figures; Table B
figures are reported alongside Table A in the eval's
`round_16_3` section (both tables' figures, spans, and the
two cross-checks). The 15.1 section stays as the historical
record; the 14.3 fixture stays frozen.

### Win condition

Both Table B metric rows parse with spans AND both
cross-checks pass — or the failure is published with the exact
reason (no supplementary table, no forecast column, missing
row, cross-check mismatch, or another cause).

### Deliverables

- Parameterised table reader + Table B parse + tests
  (synthetic tables first, then the frozen Toyota fixture,
  span containment, both cross-checks, Table A regression) +
  eval `round_16_3` section + model-card update.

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
- Negation of figure-direction tokens (16.1): out of scope
  this round; recorded as a future gap.

## Merge order

16.1 first (it carries the protocol), then 16.2, then 16.3.
All three touch `docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md` and
`scripts/evaluate_personas_team.py` — at rebase time keep ALL
`round_16_*` sections, in order. Re-run the full fast suite
and confirm all earlier verdicts still report before pushing.
The README history-line arithmetic gap (~40 tests,
pre-existing since 13.2; totals correct, check_numbers
passes) is flagged, not a blocker.
