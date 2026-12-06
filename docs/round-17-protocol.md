# Round 17 protocol — pre-registered 2026-12-07, before any implementation

Round 17 attacks the measurement gap the Round 16 blunt section
names as the lag: the sentiment read is still three separate
components (lexicon, figure, negation) that never meet in one
rule — figure-direction tokens are not negatable, the
nearest-noun rule can misattribute a guidance-range figure,
and magnitude is nowhere in the rule; the table reader reads
two parent rows while the sub-rows, three more parent rows and
the FX rates in the same table stay unread; and 12 of 20
titles stay None under both components. Max 3 PRs. No new core
dependencies. No release/tag. Never force-push main. Branches
+ PRs only. PR #29 stays open, untouched. Do not break any
deployed workflow (dossier-refresh weekly, volatility ledger
daily, track-record daily, track-record freshness guard,
nightly slow tests, failure alert). Never touch track-record
files. Every report ends with a blunt "What still keeps this
from being the most advanced, and why." section.

User instruction 2026-12-03 ~22:27 NPT (STANDING LOOP): "after every
time you spot the lag, you fix it and work till its the most
powerful, strongest and the most advanced" — Round 17 starts on that
standing instruction, from the Round 16 blunt section, with no fresh
push needed.

## Honest prior (from Round 16)

- 16.1 figure-reading WIN — the figure rule reads 2 of the 16
  lexicon-None titles (ASML Q2, Q3 2026, sequential comparison
  of net sales), exactly at threshold; combined non-None 6/20
  (AAPL 0/4, ASML 2/4, SAP 4/4, TM 0/4, MSFT 0/4). Two
  mechanical outcomes recorded plainly: in ASML Q3 2026 the
  €45bn guidance figure attaches to "margin" under the
  nearest-noun rule (4 tokens away) while €44bn is
  unattributed — neither is used, since the comparison uses
  the first figure (€11.7bn sales); channel (a) is defined on
  percentage + direction word alone, so SAP Q4 2025 scores
  +1.0 on "backlog up 22%" with no currency figure attached.
  Lexicon unchanged.
- 16.2 negation handling, NO CHANGE — 0 of 23 titles affected
  (14.2: 1/3 -> 1/3; 15.2: 4/20 -> 4/20; 13.3 headlines still
  None on all three filers). The capability is proven on
  synthetic headlines; the frozen feed contains no negation to
  handle. Figure-direction tokens of 16.1 are NOT negated —
  recorded as a future gap, closed by 17.1 below.
- 16.3 Table B WIN — both supplementary-table rows parse with
  spans (sales 53,500.0, operating income 3,900.0 JPY billion)
  and both cross-checks pass against Table A (×1000). Table A
  rule unchanged. Sub-rows, three more parent rows and the FX
  rates in the same table stay unread.
- The lexicon still cannot see numbers in prose titles except
  where 16.1 finds direction evidence, and the edge is still a
  backtest, never run live.
- A time-forward edge test is STILL impossible: the direction
  fixture ends 2026-12-02 and no full quarter of post-fixture
  data exists yet. No attempt is made this round, and none is
  faked.
- Track record: 19 calls, 12 settled — the headline stays
  withheld below 100 settled calls. The volatility ledger is
  still far from 100 scored observations per symbol. No
  consensus-earnings source exists anywhere; none is invented.

## 17.1 Unified sentiment rule — direction, negation and magnitude in one rule

### The gap, and what is already known (disclosed, not hidden)

The sentiment read is three components that never meet. The
lexicon flips on negation (16.2) but a figure-direction token
does not: "sales did not rise 5%" would still read as a rise
via the direction word. The figure rule has no magnitude: a
0.5% move and a 28% move score the same ±1.0. And the
nearest-noun rule misattributes a guidance-range figure
(ASML Q3 2026: €45bn attaches to "margin"). The rule below
unifies the three — direction, negation, magnitude — in ONE
rule, written STRUCTURALLY and proven on synthetic headlines
BEFORE it is run on the frozen 20-title fixture
(`examples/exhibit-titles-2026-12-06.json`, unchanged). The
lexicon is UNCHANGED. A bare figure with no direction
evidence stays None: magnitude alone is never a score.

### Unified rule (fixed now, mechanical, no outcome tuning)

In `toolkit/figure_sentiment.py` (plus one thin public helper
in `toolkit/headlines.py`, see rule 3):

1. Figure extraction — UNCHANGED from 16.1, except the range
   guard (rule 2). A figure is a currency token (€/$/¥ or
   EUR/USD/JPY) + a number + an optional magnitude word
   (billion/million/trillion), attached to the NEAREST metric
   noun from the FIXED vocabulary {sales, revenue, income,
   profit, backlog, earnings, EPS, margin} within 4 tokens on
   either side (ties: the noun after the figure wins). A
   figure with no metric noun in range is unattributed and
   ignored for scoring.
2. Range/guidance guard (new, fixed). A figure is a RANGE
   figure when it occurs inside a guidance-range
   construction: the word "between" followed within 12 tokens
   by TWO currency figures joined by "and" or "to" — both
   figures are range figures. Range figures are EXCLUDED from
   attachment entirely (recorded separately in
   `range_figures`, with spans); they never attach to a metric
   and never enter the first-figure choice for the sequential
   comparison. A "between" with only one currency figure in
   range, or two figures not joined by "and"/"to", is NOT a
   range construction — the figures attach normally. The guard
   runs BEFORE attachment, so a range figure can no longer
   misattach to a nearby metric noun.
3. Direction evidence, in this priority order:
   (a) Same-title explicit change, as in 16.1, PLUS negation.
   A percentage token with a direction word from the FIXED
   list {up, down, rise, fall, increase, decrease, grew,
   declined, higher, lower} within 3 tokens: the direction
   word's sign is the evidence — FLIPPED when the 16.2
   negation machinery says the direction word is negated.
   The check reuses the exact 16.2 machinery:
   `toolkit/headlines.py` gains a public helper
   `direction_word_negated(text, start)` — the direction
   word's char offset maps to its word index in the title's
   `\w+` token stream, and the flip follows the 16.2 rule
   (an ODD number of negation tokens from the FIXED 16.2
   list ending within 3 words before it; two cancel). The
   negation evidence (negated or not, the tokens found) is
   recorded on the score so the flip is auditable. Examples
   of the fixed semantics (not fixtures): "sales did not
   rise 5%" scores −1.0; "sales never fell 5%" scores +1.0.
   (b) Sequential comparison — UNCHANGED from 16.1. Same
   filer, same metric, same period type, previous quarter's
   title in the frozen fixture; values normalised to a common
   unit; equal values are no direction. Negation does NOT
   apply to a numeric comparison: numbers are not negated.
   The comparison uses the FIRST attached figure in title
   order (range figures excluded by rule 2).
4. Magnitude (new, fixed). Every direction evidence carries
   a relative change: channel (a) — the percentage value
   itself; channel (b) — |current − previous| / previous ×
   100. When the previous value is 0, the magnitude is
   "undefined" and the score still follows the sign. Fixed
   bands (structural thresholds, not derived from the
   fixture): |Δ| < 1% → noise → the evidence is NO direction
   (score None); 1% ≤ |Δ| < 5% → "small"; 5% ≤ |Δ| < 15% →
   "medium"; |Δ| ≥ 15% → "large". The score stays ±1.0 when
   direction exists — magnitude is a reported band, never a
   score weight. The band and the relative change are
   recorded on every scored title.
5. Combination (fixed). A title's reading reports the lexicon
   score (word-boundary, 15.3, with negation per 16.2 where
   applicable — the lexicon component is unchanged) and the
   unified figure score separately. A title counts as "read"
   (non-None) when EITHER component is non-None. The 16.1
   and 16.2 sections stay as the historical record; the new
   `round_17_1` section carries unified scores, per-title
   old-vs-new, magnitude bands, and range-figure records.
6. Synthetic-first: the rule is proven on synthetic headlines
   BEFORE the real titles — invented figures, metrics, and
   quarters (never the real cases): negated direction words
   ("sales did not rise 5%" → −1.0, "sales never fell 3%" →
   +1.0, double negation "sales not without rising 5%" →
   no flip, negation outside the 3-word window → no flip, a
   direction word before the negation token → no flip);
   range figures ("expected to be between €44 billion and
   €45 billion" — both range, neither attaches; a reported
   figure before a range still attaches and still compares;
   "between" with one figure only — attaches normally);
   magnitude bands (0.5% → None; 1.0% → small; 4.9% →
   small; 5.0% → medium; 15.0% → medium; 15.1% → large;
   negative mirrors; previous value 0 → magnitude
   "undefined", sign kept). The frozen fixture is run only
   after the synthetic suite passes.

### Win condition

The unified rule (i) reads the same 6 of 20 titles with the
same signs as the 16.1 combined read — no previously-read
fixture title loses its sign (every fixture direction is
≥5%, so the noise band touches no fixture title); (ii)
records magnitude bands on all 6 scored titles; (iii)
records the ASML Q3 2026 €44bn/€45bn figures as range
figures attached to NO metric; (iv) negation of
figure-direction proven on synthetic headlines. The verdict
is the re-score table, not a target count. If any fixture
title loses its sign, publish the change with the exact
reason — do not tune the bands to restore it.

### Deliverables

- Unified figure rule + tests (synthetic headlines first,
  then the 20-title fixture, old-vs-new table, span
  containment, range-figure records, magnitude bands) + eval
  `round_17_1` section + model-card update. Lexicon
  UNCHANGED. The 15.2 fixture stays frozen.

## 17.2 Table B: sub-rows, more parent rows, FX rates

### The gap, and what is already known (disclosed, not hidden)

The 16.3 reader parses exactly two rows of the
supplementary table (Table B) in the frozen Toyota exhibit
(`examples/earnings-guidance-toyota-2026-12-01.json`,
unchanged). The same table region carries more: three more
parent rows with forecasts ("Share of Profit (Loss) of
Investments Accounted for Using the Equity Method",
"Income before Income Taxes", "Net Income Attributable to
Toyota Motor Corporation"), geographic and business-segment
sub-rows under Sales Revenues and under Operating Income, and
FX-rate rows with "as premise" forecast assumptions. The rule
below parses them STRUCTURALLY — the same row machinery as
16.3, scoped by parent section — and is proven on synthetic
tables BEFORE it is run on the Toyota fixture. Supplemental 2
(R&D, depreciation, capital expenditures, liquid assets,
total assets, shareholders' equity) is a separate table
region and is OUT OF SCOPE this round — recorded as the next
gap.

### Rules (fixed now, mechanical, no outcome tuning)

In `toolkit/table_guidance.py`, the Table B reader gains a
third shape via the parameterised entry point. The Table A
rule and the 16.3 two rows are UNCHANGED (their regression
tests must pass):

1. Region (fixed): the FIRST table region only — the
   "Supplemental Material for Financial Results for FY2027"
   match whose region contains a fixed label (the 16.3
   locator), i.e. Supplemental 1. Supplemental 2 is a
   separate match and is NOT parsed this round.
2. Additional parent rows (fixed labels, same rule as 16.3):
   "Share of Profit (Loss) of Investments Accounted for
   Using the Equity Method (billions of yen)", "Income
   before Income Taxes (billions of yen)", "Net Income
   Attributable to Toyota Motor Corporation (billions of
   yen)". Each label must occur exactly once in the region
   (else that metric UNKNOWN); the forecast value is the
   LAST numeric token in the row segment; a row with fewer
   than 2 numbers is UNKNOWN for that metric; units from the
   label's parenthetical via the fixed map ("(billions of
   yen)" → JPY billion, "(millions of yen)" → JPY million,
   bare "(yen)" → JPY). Every figure carries a span,
   `"source": "table"`, `"table": "table_b"`.
3. Sub-rows (fixed). Within a parent metric's block — the
   text from the end of the parent's row to the start of the
   next parent label — the sub-group headers "Geographic
   Information" and "Business Segment" delimit sub-groups.
   Sub-row labels (fixed, matched as whole-word phrases at
   the start of a row segment, longest-first so "All Other"
   wins over "Other"): geography {Japan, North America,
   Europe, Asia, Other, Elimination}; segment {Automotive,
   Financial Services, All Other, Elimination}. Each label
   must occur exactly once WITHIN its sub-group (else that
   sub-row UNKNOWN). Sub-row values are the numbers
   following the label up to the next non-numeric label
   token; a leading "-" is a negative value. A sub-row with
   10 numbers carries a forecast (last token); a sub-row
   with 9 numbers has NO forecast column — its last token is
   the FY2027 first-half actual and the forecast is recorded
   UNKNOWN (never guessed). Sub-rows carry spans,
   `"source": "table"`, `"table": "table_b"`,
   `"parent"`: the parent metric, `"group"`:
   "geographic" | "segment". Ratio rows ("(Operating Income
   Ratio) (%)" etc.), the "Number of Employees" row,
   dividend rows and share-repurchase rows are NOT parsed
   this round.
4. FX rows (fixed labels): "Yen to US Dollar Rate" and "Yen
   to Euro Rate". Each must occur exactly once in the
   region. Values are the plain numbers following the label
   up to the next non-numeric label token; the forecast
   assumption is the number after the literal token "as
   premise:" when present (else forecast UNKNOWN). Units:
   none — a rate, not a currency amount — recorded as
   `"unit": "rate"`. Spans required.
5. Synthetic-first: proven on synthetic column-oriented
   tables BEFORE the Toyota run — a synthetic Supplemental-1-
   shaped table with all parent rows, both sub-groups, FX
   rows with and without "as premise:", a 9-number sub-row
   (forecast UNKNOWN), a duplicated sub-row label within a
   sub-group (that sub-row UNKNOWN), a missing parent row
   (that metric UNKNOWN), a sub-row label occurring in two
   different parents' blocks (each scoped correctly). The
   Toyota fixture is run only after the synthetic suite
   passes.

### Cross-checks (pre-registered, validation not targets)

(a) Table B income-before-income-taxes forecast × 1000 must
equal the Table A income-before-income-taxes value
(4,960,000, JPY million). (b) Table B net-income forecast
× 1000 must equal the Table A net-income value (3,570,000,
JPY million). (c) For each of the 9 period columns (the
forecast column has no sub-row values and is excluded), the
geographic sub-rows plus Elimination must sum to the parent
total within ±1.0 billion yen (rounding tolerance: each
value is rounded to one decimal), for both the Sales
Revenues and Operating Income parents. (d) The same sum
check for the business-segment sub-rows plus Elimination,
for both parents. If any cross-check fails, the PR publishes
the mismatch as a failure and stops — no rule tuning to
force agreement. Share of Profit has no Table A counterpart
and is reported without a cross-check.

### Wiring

`guidance_for_record` is untouched — the new rows are
reported in the eval's new `round_17_2` section alongside
Table A and Table B, not merged into the fallback. The
15.1/16.3 sections stay as the historical record; the 14.3
fixture stays frozen.

### Win condition

All three additional parent rows parse with spans AND both
Table A cross-checks (a)/(b) pass AND all sub-rows parse
AND all sum cross-checks (c)/(d) pass AND both FX rows parse
with their premise values — or the failure is published with
the exact reason.

### Deliverables

- Sub-row + parent-row + FX parsing + tests (synthetic
  tables first, then the frozen Toyota fixture, span
  containment, all cross-checks, Table A/B regression) +
  eval `round_17_2` section + model-card update.

## 17.3 Wider headline feed: two more quarters, five filers

### The gap, and what is already known (disclosed, not hidden)

12 of 20 titles stay None under both sentiment components —
AAPL's titles carry no currency figure and no percentage
change, Toyota's are header blobs, Microsoft's one-line
headlines carry neither. No new reading rule can honestly
reach them: the 17.1 rule reads figures where direction
evidence exists, and these titles carry none. The feed itself
is the gap: four quarters per filer is a thin sample for a
sentiment read. This PR widens the feed STRUCTURALLY — two
earlier quarters, same five filers, same extraction rule —
and re-scores all 30 titles under every component.

### Rule (fixed now)

New script `scripts/fetch_exhibit_titles_17_3.py` (same
selection and earnings test as
`scripts/fetch_exhibit_titles_multi.py`, §15.2): the two
earlier earnings quarters Q3 2025 and Q2 2025 for the same
five filers (AAPL, ASML, SAP, TM, MSFT), from the COMMITTED
submissions recordings, never a fresh list. Output: new
fixture `examples/exhibit-titles-2026-12-07.json` (30
titles); the 20-title fixture stays frozen. A quarter that
cannot be fetched or has no press-release exhibit is
recorded UNKNOWN with the reason — no substitution, no
hand-fill. A network failure is UNKNOWN for the quarter,
never a silent skip to an older filing. The EDGAR contact
email goes into the SEC User-Agent only, never into any
file.

### Re-score (fixed now)

Every title in the 30-title fixture is scored under all
three components — lexicon word-boundary (15.3), figure
(16.1), unified (17.1) — and the combined non-None rate is
reported old (20-title) vs new (30-title), per filer. The
16.1/16.2/17.1 sections stay as the historical record; the
new `round_17_3` section carries the 30-title scores. The
protocol does NOT state the expected new rate — the builder
reports what the feed produces.

### Win condition

At least 8 of the 10 new (filer, quarter) cells extract —
or the shortfall is published with the exact reasons — AND
all 30 titles are scored under all three components with
old-vs-new reported.

### Deliverables

- Wider-feed fetch script + new 30-title fixture + re-score
  (all three components, old-vs-new table) + eval
  `round_17_3` section + model-card update.
- README delta-chain fix: the cumulative "+ N new" chain in
  the README sums ~40 tests short of the header
  (pre-existing since 13.2; the header itself matches the
  live run and check_numbers.py passes — it validates header
  vs status.json, not the chain). Reconcile the chain from
  git-counted test numbers per round and correct it honestly:
  correct an entry ONLY where the git-counted number proves
  it wrong, citing the counted number; if any entry cannot
  be verified from git, leave it and record the gap. Do not
  rewrite history in the README.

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
- Negation of a numeric sequential comparison: numbers are
  not negated (protocol §17.1 rule 3(b)).
- Supplemental 2 tables (R&D, depreciation, capital
  expenditures, liquid assets, total assets, shareholders'
  equity): out of scope this round; the next gap.

## Merge order

17.1 first (it carries the protocol), then 17.2, then 17.3.
All three touch `docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md` and
`scripts/evaluate_personas_team.py` — at rebase time keep ALL
`round_17_*` sections, in order. Re-run the full fast suite
and confirm all earlier verdicts still report before pushing.
