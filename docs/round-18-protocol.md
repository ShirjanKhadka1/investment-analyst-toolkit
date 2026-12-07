# Round 18 protocol — pre-registered 2026-12-07, before any implementation

Round 18 attacks the measurement gap the Round 17 blunt section
names as the lag: the sentiment components can now contradict
each other with no tie-break rule (ASML Q3 2025 reads +1.0 on
the lexicon and −1.0 on the figure rule); Supplemental 2 (R&D,
depreciation, capital expenditures, liquid assets, total
assets, shareholders' equity) is still unread; and no second
filer has a forecast table in the frozen fixtures. Max 3 PRs.
No new core dependencies. No release/tag. Never force-push
main. Branches + PRs only. PR #29 stays open, untouched. Do
not break any deployed workflow (dossier-refresh weekly,
volatility ledger daily, track-record daily, track-record
freshness guard, nightly slow tests, failure alert). Never
touch track-record files. Every report ends with a blunt "What
still keeps this from being the most advanced, and why."
section.

User instruction 2026-12-03 ~22:27 NPT (STANDING LOOP): "after every
time you spot the lag, you fix it and work till its the most
powerful, strongest and the most advanced" — Round 18 starts on that
standing instruction, from the Round 17 blunt section, with no fresh
push needed.

## Honest prior (from Round 17)

- 17.1 unified sentiment WIN — one rule (direction +
  negation + magnitude): same 6/20 with the same signs as
  the 16.1 combined read; magnitude bands on all 6 (5 large,
  1 medium); ASML Q3 2026 €44bn/€45bn recorded as range
  figures attached to NO metric; negation of figure-direction
  proven on synthetic headlines (no fixture title negates
  one). Two protocol-text discrepancies resolved and recorded
  ("fell" added; 15.0% → "large" per the protocol's
  inequalities). Lexicon unchanged.
- 17.2 Table B sub-rows WIN — three more parent rows parse
  with spans and forecasts (Share of Profit 600.0, Income
  before Income Taxes 4,960.0, Net Income Attributable
  3,570.0 JPY billion); all 20 sub-rows parse (9 numbers
  each, forecast UNKNOWN — never guessed); both FX rows parse
  with premise forecasts (USD 157, EUR 182); all four
  cross-checks pass (Table A (a)/(b); sums (c)/(d) max
  |diff| 0.3/0.1). Table A rule and 16.3 rows unchanged.
- 17.3 wider feed WIN — 10/10 new cells extract (Q3 + Q2
  2025, same five filers); combined read 10/30 (was 6/20);
  ASML 4/6, SAP 6/6, AAPL/TM/MSFT 0/6. The 15.2 script's SAP
  call-site bug exposed, proved and recorded (15.2 script
  left untouched). README chain: no entry changed — the whole
  40-test gap sits before PR #67 (root commit, no earlier git
  history), recorded as unverifiable. Unified-rule re-score
  of the 30 titles filled in at the Step 4 rebase: figure
  9/30 under both the 16.1 rule and the 17.1 unified rule,
  0 sign changes.
- The 30-title feed carries exactly ONE component
  disagreement: ASML Q3 2025 reads +1.0 lexicon ("growth of
  around 15%") vs −1.0 figure (sequential €7.5bn vs €7.7bn).
  Every other title either agrees or has at most one
  component non-None. The current `combined_non_none` is
  only a count — "either component non-None" — there is NO
  single combined score, so the disagreement stands
  unresolved in the record. That is the 18.1 gap.
- 20 of 30 titles stay None under both components (AAPL,
  TM, MSFT unread on six quarters, not four). No honest
  reading rule reaches them: AAPL's titles carry no currency
  figure and no percentage change, Toyota's are header
  blobs, Microsoft's one-line headlines carry neither. No
  new rule is attempted on them this round — width alone
  cannot manufacture direction evidence, and widening the
  word list to fit these titles is forbidden.
- A time-forward edge test is STILL impossible: the
  direction fixture ends 2026-12-02 and no full quarter of
  post-fixture data exists yet. No attempt is made this
  round, and none is faked.
- Track record: 19 calls, 12 settled — the headline stays
  withheld below 100 settled calls. The volatility ledger is
  still far from 100 scored observations per symbol. No
  consensus-earnings source exists anywhere; none is invented.

## 18.1 Tie-break rule — when the sentiment components disagree

### The gap, and what is already known (disclosed, not hidden)

The sentiment read is one unified rule (17.1) with two live
components — the negation-aware lexicon (16.2 machinery) and
the unified figure score (17.1) — but there is no rule for
what the combined score is when they point opposite ways.
The two components measure different horizons: the lexicon
reads a stated expectation (ASML Q3 2025: "growth of around
15%" is a forward-looking full-year expectation vs the prior
year), while the figure rule reads a sequential reported
change (€7.5bn vs €7.7bn in Q2 2025). Both readings are
honest; a single ±1.0 score cannot represent both, and
choosing one by fiat would manufacture a signal. The rule
below resolves the disagreement STRUCTURALLY — it applies
identically to any future disagreement in either direction —
and is proven on synthetic headlines BEFORE it is run on the
frozen 30-title fixture
(`examples/exhibit-titles-2026-12-07.json`, unchanged). The
lexicon is UNCHANGED. The figure rule is UNCHANGED — only
the combination layer changes.

### Combination rule (fixed now, mechanical, no outcome tuning)

A title's combined score is defined from the LIVE pair —
the negation-aware lexicon score (`score_lexicon_negation`,
16.2) and the unified figure score (`score_figure`, 17.1).
The word-boundary lexicon score (`score_lexicon_word_boundary`,
15.3) stays as the historical record and is NOT part of the
pair:

1. Both components None → combined score None.
2. Exactly one component non-None → combined score is that
   component's sign.
3. Both non-None and the signs AGREE → combined score is
   that sign.
4. Both non-None and the signs DISAGREE → combined score is
   None (conflict → abstain). The title is recorded with
   `component_disagreement: true`, both component scores,
   both magnitudes, and `combined_reason:
   "component_disagreement"`. The disagreement is preserved
   in the record, not hidden: the information survives, the
   invented sign does not.
5. The combined non-None rate is the count of titles whose
   combined score is not None. The per-title record keeps
   both component scores alongside the combined score, so
   any reader can see exactly what abstained and why.
6. Synthetic-first: the rule is proven on synthetic
   headlines BEFORE the real titles — invented disagreements
   in BOTH directions (lexicon +1.0 / figure −1.0 AND lexicon
   −1.0 / figure +1.0), agreements in both signs, each
   component alone, both None, and a negated-lexicon
   disagreement (lexicon flipped by negation vs figure).
   The frozen fixture is run only after the synthetic suite
   passes.

### Win condition

The tie-break changes NO title's combined score except
titles where the two live components disagree in sign,
which abstain with the disagreement recorded — or the
change is published with the exact reason. The verdict is
the re-score table (old combined vs new combined, per
filer, all 30 titles), not a target count. If any
agreeing or single-component title changes its combined
score, publish the change with the exact reason — do not
tune the rule to restore it.

### Deliverables

- Tie-break combination + tests (synthetic headlines first,
  then the 30-title fixture, old-vs-new table per filer,
  disagreement records) + eval `round_18_1` section +
  model-card update. Lexicon UNCHANGED. Figure rule
  UNCHANGED. The 15.3/16.1/16.2/17.1/17.3 sections stay as
  the historical record; the 30-title fixture stays frozen.

## 18.2 Supplemental 2: R&D, depreciation, capex, balance-sheet rows

### The gap, and what is already known (disclosed, not hidden)

The table reader parses Supplemental 1 of the frozen Toyota
exhibit (`examples/earnings-guidance-toyota-2026-12-01.json`,
unchanged) — five parent rows, twenty sub-rows, two FX
rates. The same exhibit carries a second table region,
Supplemental 2, still unread: R&D Expenses, Depreciation
Expenses and Capital Expenditures (flow rows with a Forecast
column), Total Liquid Assets, Total Assets and Toyota Motor
Corporation Shareholders' Equity (balance-sheet rows with NO
forecast column), and geographic sub-rows under Depreciation
and under Capital Expenditures. The rule below parses them
STRUCTURALLY — the same row machinery as 16.3/17.2, scoped
by region — and is proven on synthetic tables BEFORE it is
run on the Toyota fixture. Supplemental 3 is a trailing
marker with no table content and is OUT OF SCOPE.

### Rules (fixed now, mechanical, no outcome tuning)

In `toolkit/table_guidance.py`, the Table B reader gains a
fourth shape via the parameterised entry point. The Table A
rule, the 16.3 two rows and the 17.2 rows are UNCHANGED
(their regression tests must pass):

1. Region (fixed): the "Supplemental 2" region — from the
   "Supplemental 2" marker to the next "Supplemental \d"
   marker (Supplemental 3) or the end of the text. The
   region is taken as the FIRST "Supplemental 2" marker
   whose region (to the next "Supplemental \d" marker)
   contains at least one fixed Supplemental-2 label — the
   contents-page reference to Supplemental 2 carries no
   fixed label and is skipped, the same locator pattern as
   16.3. The column header area must contain the token
   "Forecast" (else the whole region is UNKNOWN — no
   forecast column).
2. Parent rows (fixed labels, same rule as 16.3/17.2 — each
   must occur exactly once in the region, else that metric
   UNKNOWN; the forecast value is the LAST numeric token in
   the row segment; a row with fewer than 2 numbers is
   UNKNOWN for that metric; units from the label's
   parenthetical via the fixed map ("(billions of yen)" →
   JPY billion, "(millions of yen)" → JPY million, bare
   "(yen)" → JPY); every figure carries a span, `"source":
   "table"`, `"table": "table_b"`, `"region":
   "supplemental_2"`):
   - Flow rows (10 numbers — the last token is the forecast):
     "R&D Expenses (billions of yen)", "Depreciation
     Expenses (billions of yen)", "Capital Expenditures
     (billions of yen)".
   - Balance-sheet rows (9 numbers — NO forecast column):
     "Total Liquid Assets (billions of yen)", "Total Assets
     (billions of yen)", "Toyota Motor Corporation
     Shareholders' Equity (billions of yen)". Their forecast
     is recorded UNKNOWN (never guessed): a 9-number row has
     no forecast column, the same rule as the 17.2 sub-rows.
3. Sub-rows (fixed). Within a parent metric's block — the
   text from the end of the parent's row to the start of the
   next parent label — the sub-group header "Geographic
   Information" delimits the sub-group. Sub-row labels
   (fixed, matched as whole-word phrases at the start of a
   row segment, longest-first): geography {Japan, North
   America, Europe, Asia, Other}. Each label must occur
   exactly once WITHIN its sub-group (else that sub-row
   UNKNOWN). Sub-row values are the numbers following the
   label up to the next non-numeric label token; a leading
   "-" is a negative value. Every fixture sub-row has 9
   numbers — no forecast column — so every sub-row forecast
   is recorded UNKNOWN (never guessed). Sub-rows carry
   spans, `"source": "table"`, `"table": "table_b"`,
   `"region": "supplemental_2"`, `"parent"`: the parent
   metric, `"group"`: "geographic". There is NO Elimination
   sub-row and NO business-segment sub-group in
   Supplemental 2 — do not invent either. R&D Expenses and
   the three balance-sheet parents carry no sub-group header,
   so no sub-rows. Ratio rows ("Return on Equity (%)",
   "Return on Asset (%)"), the "Number of Consolidated
   Subsidiaries" row and the "Number of Associates and Joint
   Ventures" row are NOT parsed this round.
4. Note references: a trailing "(Note N)" after a row's
   numbers is NOT a value — the row's numeric run ends at
   the non-numeric "(" token, and the forecast is the last
   numeric token of the run. Required synthetic case (rule 5).
5. Synthetic-first: proven on synthetic column-oriented
   tables BEFORE the Toyota run — a synthetic Supplemental-2-
   shaped table with all six parent rows, geo sub-rows under
   two parents, a 9-number balance-sheet row (forecast
   UNKNOWN), a duplicated sub-row label within a sub-group
   (that sub-row UNKNOWN), a missing parent row (that metric
   UNKNOWN), a "(Note N)" reference after a forecast value
   (not read as a value), and a contents-page reference to
   Supplemental 2 before the real table (skipped by the
   locator). The Toyota fixture is run only after the
   synthetic suite passes.

### Cross-checks (pre-registered, validation not targets)

(a) For each of the 9 period columns (the forecast column
has no sub-row values and is excluded), the geographic
sub-rows under Depreciation Expenses must sum to the parent
total within ±1.0 billion yen (rounding tolerance: each
value is rounded to one decimal). (b) The same sum check
for the geographic sub-rows under Capital Expenditures.
There is no Elimination row in Supplemental 2 — the five
regions sum directly to the parent. (c) The three flow
parents have no Table A counterpart (Table A carries no
R&D, depreciation or capex row) and are reported without a
Table A cross-check. If any cross-check fails, the PR
publishes the mismatch as a failure and stops — no rule
tuning to force agreement.

### Wiring

`guidance_for_record` is untouched — the new rows are
reported in the eval's new `round_18_2` section alongside
Table A, Table B (Supplemental 1) and the 17.2 rows, not
merged into the fallback. The 15.1/16.3/17.2 sections stay
as the historical record; the 14.3 fixture stays frozen.

### Win condition

All three flow parent rows parse with spans and forecasts
AND all three balance-sheet parent rows parse with forecast
UNKNOWN AND all geo sub-rows parse AND both sum
cross-checks (a)/(b) pass — or the failure is published
with the exact reason.

### Deliverables

- Supplemental-2 parsing + tests (synthetic tables first,
  then the frozen Toyota fixture, span containment, all
  cross-checks, Table A/B/Supplemental-1 regression) + eval
  `round_18_2` section + model-card update.

## 18.3 Second filer forecast table: survey the frozen exhibits

### The gap, and what is already known (disclosed, not hidden)

Guidance is still Toyota-only: every forecast table read so
far lives in the one Toyota exhibit. The frozen guidance
fixture (`examples/earnings-guidance-2026-11-27.json`)
carries exhibit texts for three other filers — AAPL, ASML,
SAP — from the 13.3 guidance eval (ASML and SAP grounded 6
figures each from prose; AAPL UNKNOWN, its exhibit carries
no guidance figure). No frozen MSFT exhibit exists in the
guidance fixtures. This PR SURVEYS the three frozen
non-Toyota exhibits for a tabular forecast, with the Toyota
exhibit as a control that proves the detector works. The
survey is the deliverable; parsing a second table is the
outcome only if one exists. A negative survey is a
published result, not a failure — the 14.3 (guidance NO
EDGE) and 16.2 (negation NO CHANGE) precedent stands.

### Survey rule (fixed now, mechanical, no outcome tuning)

New script `scripts/survey_forecast_tables_18_3.py` (pure,
frozen text only — NO network; the EDGAR contact email
goes nowhere in this PR):

1. Detector (fixed): an exhibit contains a tabular forecast
   when a region in its text contains BOTH (a) a column
   header token "Forecast" and (b) at least TWO distinct row
   labels, each with a numeric value in that forecast
   column. A prose outlook ("expects ... to be between €34
   billion and €39 billion") has no "Forecast" column header
   and does NOT pass. A historical financial-statement table
   has period columns and no "Forecast" header and does NOT
   pass. The detector is run on the full exhibit text of
   each filer.
2. Control (fixed): the detector MUST pass on the Toyota
   exhibit (`examples/earnings-guidance-toyota-2026-12-01.json`)
   — Table A carries a "Forecast" column with five rows. If
   the control fails, the detector is broken and the survey
   stops: fix the detector, do not proceed to a verdict.
3. Survey order (fixed): ASML, then SAP, then AAPL. MSFT is
   NOT surveyed — no frozen MSFT exhibit exists in the
   guidance fixtures, and fetching a new exhibit live is OUT
   OF SCOPE this round; the absence is recorded, not filled.
4. Selection (fixed): the FIRST filer in the survey order
   whose exhibit passes the detector is the second filer.
   If none passes, the survey outcome is NEGATIVE and is
   published with per-filer evidence (what was searched, what
   was found — e.g. prose outlook only, historical tables
   only, no guidance at all).
5. Second-stage pre-registration (fixed): IF a second filer
   passes, the builder FIRST commits the shape rules for
   that table — locator, fixed row labels, forecast rule,
   units, cross-checks against the prose guidance figures in
   the SAME exhibit where they exist — as a separate commit,
   and ONLY THEN parses the table. The shape rules are
   written from the table's structure, never tuned to force
   agreement with any prose figure. If the shape cannot be
   written mechanically (labels not exactly-once, no
   forecast column after all, ambiguous rows), the table is
   recorded as UNPARSEABLE with the exact reason and the
   survey outcome is NEGATIVE for that filer — the survey
   does NOT move on to the next filer to hunt for a better
   one (the selection rule is fixed: first passing filer,
   one shot).

### Cross-checks (pre-registered, validation not targets)

For a parsed second table: every parsed forecast figure
that also appears as a prose guidance figure in the same
exhibit must agree (same value, same unit) — or the
disagreement is published as a failure and the PR stops.
No rule is tuned to force agreement.

### Wiring

The survey result (and any parsed table) is reported in
the eval's new `round_18_3` section. `guidance_for_record`
is untouched. The 13.3/14.3/15.1/16.3/17.2 sections stay as
the historical record; both guidance fixtures stay frozen.

### Win condition

The survey is complete over all three frozen exhibits
(ASML, SAP, AAPL) with the Toyota control passing, AND
either (a) a second filer's table is parsed with spans and
all cross-checks passing, OR (b) the negative is published
with per-filer survey evidence. An incomplete survey, a
skipped control, or a verdict without evidence is a failure.

### Deliverables

- Forecast-table survey script + survey evidence (per
  filer, with the Toyota control) + (a parsed second table
  with spans and cross-checks, OR the published negative) +
  eval `round_18_3` section + model-card update.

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
- The 20 of 30 titles that stay None under both components:
  no new reading rule is attempted on them this round.
  AAPL's titles carry no currency figure and no percentage
  change, Toyota's are header blobs, Microsoft's one-line
  headlines carry neither — width alone cannot manufacture
  direction evidence, and widening the word list to fit
  these titles is forbidden. Recorded as the next gap.
- Negation of a numeric sequential comparison: numbers are
  not negated (protocol §17.1 rule 3(b)).
- Supplemental 3: a trailing marker with no table content;
  out of scope.
- README delta chain: the 40-test gap before PR #67 is
  recorded as unverifiable (root commit, no earlier git
  history) — do not "fix" it by inventing history; leave it
  recorded as-is.
- The 15.2 fetch script is left untouched (frozen round);
  the SAP call-site bug stays recorded where 17.3 recorded
  it.

## Merge order

18.1 first (it carries the protocol), then 18.2, then 18.3.
All three touch `docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md` and
`scripts/evaluate_personas_team.py` — at rebase time keep ALL
`round_18_*` sections, in order. Re-run the full fast suite
and confirm all earlier verdicts still report before pushing.
Do NOT "fix" the 16.1 section's figure lists back — the range
guard (17.1) means ASML Q3 shows sales + income only; that
is the 17.1 consequence, not a regression.
