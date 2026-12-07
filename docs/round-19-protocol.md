# Round 19 protocol — pre-registered 2026-12-07, before any implementation

Round 19 attacks the measurement gap the Round 18 blunt section
names as the lag: guidance is Toyota-only and shape-specific,
with the 18.3 survey proving no second filer has a forecast
table in the frozen fixtures; the reader has no revision
history and no comparison against the prior forecast; and 21
of 30 sentiment titles stay None under both components. Max 3
PRs. No new core dependencies. No release/tag. Never
force-push main. Branches + PRs only. PR #29 stays open,
untouched. Do not break any deployed workflow
(dossier-refresh weekly, volatility ledger daily, track-record
daily, track-record freshness guard, nightly slow tests,
failure alert). Never touch track-record files. Every report
ends with a blunt "What still keeps this from being the most
advanced, and why." section.

User instruction 2026-12-03 ~22:27 NPT (STANDING LOOP): "after every
time you spot the lag, you fix it and work till its the most
powerful, strongest and the most advanced" — Round 19 starts on that
standing instruction, from the Round 18 blunt section, with no fresh
push needed.

## Honest prior (from Round 18)

- 18.1 tie-break WIN — one rule (abstain on disagreement): the
  single disagreement in the feed (ASML Q3 2025, lexicon +1.0 vs
  figure −1.0) abstains with both scores recorded; combined
  10/30 → 9/30; no other title changes. Synthetic-first in both
  directions, including a negated-lexicon disagreement. Lexicon
  and figure rule unchanged.
- 18.2 Supplemental 2 WIN — three flow parents parse with spans
  and forecasts (R&D 1,600.0, Depreciation 1,650.0, Capex
  2,300.0 JPY billion); three balance-sheet parents parse with
  forecast UNKNOWN (9 numbers, no forecast column); all 10 geo
  sub-rows parse (9 numbers, forecast UNKNOWN); both sum
  cross-checks pass (max |diff| 0.3/0.4). Two judgement calls
  recorded (curly-apostrophe normalisation; duplicated parent →
  that metric UNKNOWN per protocol rule 2).
- 18.3 second-filer survey NEGATIVE, published with evidence —
  no frozen non-Toyota exhibit carries a tabular forecast
  (detector control passes on Toyota Table A); ASML and SAP
  have prose outlook only (0 "Forecast" tokens each), AAPL has
  no guidance at all; MSFT not surveyed (no frozen exhibit).
  Eval verdict win with outcome negative. No parse commit
  exists, per the fixed selection rule.
- Final state after Round 18: 1756 collected, 1747 fast passed,
  1 skipped, 8 slow, coverage 92%. Merges #92 b30acc8 (18.1),
  #93 7a20ada (18.2), #94 30515e9 (18.3).
- The 30-title feed carries exactly ONE component
  disagreement, now abstaining with the disagreement recorded.
  21 of 30 titles stay None under both components (AAPL, TM,
  MSFT unread on six quarters). No honest reading rule reaches
  them from the title alone.
- A time-forward edge test is STILL impossible: the direction
  fixture ends 2026-12-02 and no full quarter of post-fixture
  data exists yet. No attempt is made this round, and none is
  faked.
- Track record: 19 calls, 12 settled — the headline stays
  withheld below 100 settled calls. The volatility ledger is
  still far from 100 scored observations per symbol. No
  consensus-earnings source exists anywhere; none is invented.
- MSFT was NOT surveyed in 18.3 — no frozen MSFT exhibit
  exists in the guidance fixtures, and fetching a new exhibit
  live was out of scope that round. Fetching it live is 19.1's
  job.
- The prior Toyota exhibit was never read — the reader has no
  revision history and no comparison against the prior
  forecast. Reading it is 19.2's job.
- The bodies behind the titles were never read — the four
  frozen exhibit texts carry the bodies behind four of the 30
  titles. Reading a fixed passage behind each title is 19.3's
  job.

## 19.1 Fresh-exhibit second-filer survey: MSFT

### The gap, and what is already known (disclosed, not hidden)

Guidance is still Toyota-only: every forecast table read so
far lives in the one Toyota exhibit, and the 18.3 survey
proved none of the three frozen non-Toyota exhibits carries
one. The one filer the survey could not reach is MSFT — no
frozen MSFT exhibit exists in the guidance fixtures. The
frozen 30-title fixture DOES record MSFT's latest earnings
exhibit: its Q3 2026 exhibit 99.1, filed 2026-10-28. This PR
fetches that exhibit live, freezes it, and surveys it with
the 18.3 detector. The survey is the deliverable; parsing a
second table is the outcome only if one exists. A negative
survey is a published result, not a failure — the 14.3
(guidance NO EDGE) and 16.2 (negation NO CHANGE) precedent
stands, and 18.3 itself was a published negative.

### Target exhibit (fixed, no substitution)

MSFT's Q3 2026 earnings exhibit 99.1 — the exhibit behind
its Q3 2026 title in the frozen 30-title fixture
(`examples/exhibit-titles-2026-12-07.json`): filing
accession 0001193125-26-436122, document msft-ex99_1.htm,
filed 2026-10-28, URL
https://www.sec.gov/Archives/edgar/data/789019/000119312526436122/msft-ex99_1.htm.
No other exhibit is substituted, and no older MSFT exhibit
is read if this one fails.

### Rules (fixed now, mechanical, no outcome tuning)

1. Fetch (live, EDGAR): fetch the target exhibit with the
   registered contact email in the User-Agent only (the
   email goes nowhere in any file), the same flattening as
   13.3 (`toolkit.guidance.html_to_text` +
   `redact_contact_emails` + `normalize_text`). Freeze the
   full plain text as `examples/msft-exhibit-2026-12-07.json`
   with filing provenance (accession, document, exhibit,
   filed, url). The frozen fixture is the surveyed text —
   the survey never re-fetches. EDGAR reachability was
   verified from this VM on 7 Dec 2026 (HTTP 200 on the
   target URL). If the live fetch fails at build time, the
   exhibit is UNKNOWN per the 17.3 precedent and the PR is
   a documented failure — do not substitute another exhibit
   or a cached copy from elsewhere.
2. Detector (fixed, reused, not rewritten): run the 18.3
   detector — import `survey_exhibit` from
   `scripts/survey_forecast_tables_18_3.py`, do not rewrite
   it. An exhibit contains a tabular forecast when a region
   in its text contains BOTH (a) a column header token
   "Forecast" (case-sensitive, whole-word) and (b) at least
   TWO distinct row labels, each with a numeric value in
   that forecast column.
3. Control (fixed): the detector MUST pass on the frozen
   Toyota exhibit (`examples/earnings-guidance-toyota-2026-12-01.json`)
   — Table A carries a "Forecast" column with five rows.
   If the control fails, the detector is broken and the
   survey stops: fix the detector, do not proceed to a
   verdict.
4. Selection (fixed): MSFT is the only filer surveyed this
   round. If its exhibit passes the detector, it is the
   second filer. If it does not pass, the survey outcome is
   NEGATIVE and is published with evidence (what was
   searched, what was found — the same evidence columns as
   18.3: "Forecast" tokens, "forecast" any case, "outlook",
   historical tables, prose guidance figures, finding).
5. Second-stage pre-registration (fixed): IF MSFT passes,
   the builder FIRST commits the shape rules for that table
   — locator, fixed row labels, forecast rule, units,
   cross-checks against the prose guidance figures in the
   SAME exhibit where they exist — as a separate commit,
   and ONLY THEN parses the table. The shape rules are
   written from the table's structure, never tuned to force
   agreement with any prose figure. If the shape cannot be
   written mechanically (labels not exactly-once, no
   forecast column after all, ambiguous rows), the table is
   recorded as UNPARSEABLE with the exact reason and the
   survey outcome is NEGATIVE for MSFT — the survey does
   NOT move on to another filer to hunt for a better one
   (the selection rule is fixed: MSFT, one shot).

### Cross-checks (pre-registered, validation not targets)

For a parsed second table: every parsed forecast figure
that also appears as a prose guidance figure in the same
exhibit must agree (same value, same unit) — or the
disagreement is published as a failure and the PR stops.
No rule is tuned to force agreement.

### Wiring

The survey result (and any parsed table) is reported in
the eval's new `round_19_1` section. `guidance_for_record`
is untouched. The 13.3/14.3/15.1/16.3/17.2/18.2/18.3
sections stay as the historical record; all guidance
fixtures stay frozen.

### Win condition

The survey is complete over the fresh MSFT exhibit with
the Toyota control passing, AND either (a) a second
filer's table is parsed with spans and all cross-checks
passing, OR (b) the negative is published with evidence.
An incomplete survey, a skipped control, or a verdict
without evidence is a failure.

### Deliverables

- Fetch script + frozen MSFT fixture + survey evidence
  (per-filer evidence table, with the Toyota control) +
  (a parsed second table with spans and cross-checks, OR
  the published negative) + eval `round_19_1` section +
  model-card update.

## 19.2 Forecast revision: Toyota FY2027, prior quarter vs current

### The gap, and what is already known (disclosed, not hidden)

The reader parses the current Toyota exhibit's forecasts —
Table A (15.1), Supplemental 1 parents (16.3/17.2),
Supplemental 2 flow parents (18.2), FX premise rows (17.2)
— but it has no revision history and no comparison against
the prior forecast: it cannot say whether any forecast was
raised, lowered, or left unchanged since the previous
quarter. The prior exhibit is the most recent Toyota 6-K
before 2026-11-05 that passes the TM earnings test. This
PR fetches it, freezes it, runs the EXISTING readers on it,
and publishes the revision table. The revision read is a
measurement of what changed, not a direction signal — no
sentiment score, no edge claim, and no trade call is made
from it.

### Prior exhibit (fixed selection, mechanical — not a named date)

The most recent 6-K filed BEFORE 2026-11-05 that passes
the TM earnings test (protocol §14.3 gate — the "results
of operations" item numeral gives the exhibit number; the
accession index supplies the document). Walk back from
2026-11-05; the FIRST passing 6-K is the prior exhibit.
(The 2026-08-07 6-K is the expected one — Q1 FY2027
results — but the selection is the walk, not the date: if
the walk lands elsewhere, that filing IS the prior exhibit
and the difference is recorded.) Fetch it live from EDGAR
and freeze it as
`examples/earnings-guidance-toyota-prior-2026-12-07.json`
with filing provenance, same flattening as 13.3. If no 6-K
before 2026-11-05 passes the earnings test, the revision
is UNKNOWN with the reason and the PR is a documented
failure — do not substitute another filing.

### Rows in scope (fixed)

Every forecast-bearing parent row the current exhibit
parses, plus the two FX premise rows — 15 rows total:

- Table A (5): Sales revenues, Operating income, Income
  before income taxes, Net income attributable to Toyota
  Motor Corporation, Earnings per share attributable to
  Toyota Motor Corporation — Basic.
- Supplemental 1 parents (5): Sales revenues, Operating
  income, Share of Profit, Income before Income Taxes, Net
  Income Attributable. (The reader's fixed labels govern —
  confirm the exact labels from the reader code, not from
  this paraphrase.)
- Supplemental 2 flow parents (3): R&D Expenses,
  Depreciation Expenses, Capital Expenditures.
- FX premise rows (2): USD, EUR.

Four metrics appear in both Table A and Supplemental 1 —
that is correct: the revision is reported per table, and
the two tables' revisions for the same metric are both
recorded (agreement between them is itself visible in the
table). Sub-rows carry no forecasts and are out of scope.
Balance-sheet parents carry no forecast column and are out
of scope.

### Rules (fixed now, mechanical, no outcome tuning)

1. Readers (fixed, UNCHANGED): run the EXISTING readers
   on the prior exhibit — `parse_table(text, "table_a")`
   for Table A, the Supplemental 1 entry points (16.3/17.2),
   the Supplemental 2 flow entry point (18.2), the FX rows
   (17.2). No reader is modified this round. If a reader
   fails on the prior exhibit, that region is UNKNOWN with
   the reason — do not tune the reader to the prior exhibit.
2. Current values (fixed): RE-DERIVED by running the same
   readers on the frozen current exhibit
   (`examples/earnings-guidance-toyota-2026-12-01.json`) —
   never copied from the eval-results JSON.
3. Comparison rule (fixed): for each in-scope row — raised
   if new > old, lowered if new < old, unchanged if exactly
   equal after unit normalisation via the fixed map
   (millions ↔ billions); magnitude = |new − old| / |old| ×
   100, reported with the 17.1 bands (small <5%, medium
   5–15%, large ≥15%), never a score weight; previous value
   0 → magnitude "undefined", direction still follows the
   sign. Rows UNKNOWN in either exhibit (missing region,
   failed parse, failed cross-check) are recorded UNKNOWN
   with the reason — never filled, never carried forward.
4. Synthetic-first: prove the comparison on synthetic
   old/new pairs BEFORE the frozen run — raised, lowered,
   unchanged, magnitude bands, undefined magnitude on
   previous 0, UNKNOWN on a missing row, unit normalisation
   million → billion. The frozen exhibits are run only
   after the synthetic suite passes.

### Cross-checks (pre-registered, validation not targets)

The prior exhibit's Table A cross-checks (15.1's (a)/(b))
must pass for the prior Table A read to count; the
Supplemental 1 sum cross-checks (17.2 (c)/(d)) and
Supplemental 2 sum cross-checks (18.2 (a)/(b)) must pass
for those regions. If a cross-check fails, that region's
revision is UNKNOWN with the mismatch published — no rule
tuning to force agreement.

### Wiring

The revision table is reported in the eval's new
`round_19_2` section. `guidance_for_record` is untouched.
The 15.1/16.3/17.2/18.2 sections stay as the historical
record; both Toyota fixtures stay frozen.

### Win condition

The revision table is published for all 15 in-scope rows,
each with old value, new value, direction, magnitude — or
the failure is published with the exact reason (e.g. the
prior exhibit has no Table A). A partial table with rows
silently dropped is a failure.

### Deliverables

- Discovery + fetch script + frozen prior-Toyota fixture
  + revision table (15 rows, old/new/direction/magnitude)
  + eval `round_19_2` section + model-card update.

## 19.3 Body-passage sentiment on the four frozen exhibits

### The gap, and what is already known (disclosed, not hidden)

21 of 30 titles stay None under both components — AAPL, TM
and MSFT unread on six quarters. No honest reading rule
reaches them from the title alone: AAPL's titles carry no
currency figure and no percentage change, Toyota's are
header blobs, Microsoft's one-line headlines carry neither.
But the title is not the whole record: the four frozen
exhibit texts (AAPL, ASML, SAP Q3 2026 in
`examples/earnings-guidance-2026-11-27.json`; TM Nov 2026
in `examples/earnings-guidance-toyota-2026-12-01.json`)
carry the bodies behind four of the 30 titles. The
question this PR answers is whether the body carries
direction evidence the title lacks. The passage is a fixed
window, the scorers are the live ones, and the title scores
stay the historical record — the passage score is reported
ALONGSIDE the title score, never merged into it.

### Passage (fixed, mechanical)

For each of the four frozen exhibits, the passage is the
600 characters immediately following the title span in the
frozen exhibit text — `exhibit_text[span_end :
span_end+600]`. The 600-char window is the established
sweep width (15.2: SAP's titles came from 600-char
sweeps). The title is matched to its frozen exhibit by
accession number (the 30-title fixture records the filing
accession per title; the guidance fixtures record theirs).

Span verification FIRST: `exhibit_text[span_start :
span_end]` must equal the title. If it does not verify
for an exhibit, that exhibit is UNKNOWN with the reason
and the survey continues over the rest — no hand-fill, no
re-spanning.

### Rules (fixed now, mechanical, no outcome tuning)

1. Scorers (fixed, UNCHANGED): the SAME live scorers run
   on the passage string — the negation-aware lexicon
   (16.2) and the unified figure rule (17.1) with
   `previous_title=None`, i.e. channel (a) only
   (percentage + direction word). The sequential comparison
   (channel (b)) is NOT attempted on passages: no
   previous-quarter passage exists in the frozen record,
   and a cross-filer comparison would be meaningless —
   recorded, not hidden. Combined via the SAME 18.1
   `combine_scores` (tie-break: disagreement abstains,
   recorded). The lexicon is UNCHANGED. The figure rule is
   UNCHANGED.
2. Synthetic-first: prove the passage scorers on synthetic
   passages BEFORE the frozen run — a passage with a
   percentage + direction word; a negated direction word
   (flips); a bare figure with no percentage (None); a
   range construction (range figures excluded); a passage
   with no direction evidence (None); a passage where
   lexicon and figure disagree (abstains, recorded). The
   frozen exhibits are run only after the synthetic suite
   passes.
3. No new lexicon words — widening the word list to fit
   these titles is forbidden (per the 18.3 non-goals).
   No sequential comparison on passages. The passage read
   does NOT replace the title read.

### Wiring

The re-score table (title combined vs passage combined,
per exhibit, both components recorded) is reported in the
eval's new `round_19_3` section. The 15.3/16.1/16.2/17.1/
17.3/18.1 sections stay as the historical record; all
fixtures stay frozen.

### Win condition

The re-score table is published for the four frozen
exhibits AND either (a) ≥1 previously-None title gains a
combined score from its passage → WIN, or (b) none does →
NO CHANGE, published with the passage evidence. The
verdict is the table, not a target count.

### Deliverables

- Passage-sentiment module + tests (synthetic passages
  first, then the 4 frozen exhibits, span verification) +
  eval `round_19_3` section + model-card update.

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
- The lexicon is UNCHANGED in all three PRs — no new words
  in any PR.
- The 15.2 fetch script is left untouched (frozen round);
  the SAP call-site bug stays recorded where 17.3 recorded
  it.
- Do NOT "fix" the 16.1 section's figure lists back — the
  range guard (17.1) means ASML Q3 shows sales + income
  only; that is the 17.1 consequence, not a regression.
- Do NOT "fix" the 14.3 section's live WIN reading — the
  documented 15.1 live-flip consequence.
- README delta chain: the 40-test gap before PR #67 is
  recorded as unverifiable (root commit, no earlier git
  history) — do not "fix" it by inventing history; leave it
  recorded as-is.
- Supplemental 3: a trailing marker with no table content;
  out of scope.
- Negation of a numeric sequential comparison: numbers are
  not negated (protocol §17.1 rule 3(b)).
- 19.1 surveys MSFT only — no other filer. 19.2 reads one
  prior Toyota exhibit only — no other exhibit. 19.3 reads
  only the fixed 600-char window behind the four frozen
  titles — no other passage, no other exhibit.

## Merge order

19.1 first (it carries the protocol), then 19.2, then 19.3.
All three touch `docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md` and
`scripts/evaluate_personas_team.py` — at rebase time keep ALL
`round_19_*` sections, in order. Re-run the full fast suite
and confirm all earlier verdicts still report before pushing.
Do NOT "fix" the 16.1 section's figure lists back — the range
guard (17.1) means ASML Q3 shows sales + income only; that
is the 17.1 consequence, not a regression.
