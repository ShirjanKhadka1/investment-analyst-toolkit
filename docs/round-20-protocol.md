# Round 20 protocol — pre-registered 2026-12-08, before any implementation

Round 20 attacks the measurement gap the Round 19 blunt section
names as the lag: guidance is still Toyota-only even after a
fresh-exhibit survey of Microsoft; the revision history is one
quarter deep and Table A only, with 8 of 15 rows UNKNOWN on a
shape limitation and a spacing-fragile FX read; and the 30-title
combined read still stands at 9/30 with 21 titles None, the
passage gain lexicon-only because the figure rule cannot see
"up 12 percent" spelled out. Max 3 PRs. No new core
dependencies. No release/tag. Never force-push main. Branches +
PRs only. PR #29 stays open, untouched. Do not break any
deployed workflow (dossier-refresh weekly, volatility ledger
daily, track-record daily, track-record freshness guard,
nightly slow tests, failure alert). Never touch track-record
files. Every report ends with a blunt "What still keeps this
from being the most advanced, and why." section.

User instruction 2026-12-03 ~22:27 NPT (STANDING LOOP): "after every
time you spot the lag, you fix it and work till its the most
powerful, strongest and the most advanced" — Round 20 starts on that
standing instruction, from the Round 19 blunt section, with no fresh
push needed.

## Honest prior (from Round 19)

- 19.1 fresh-exhibit survey NEGATIVE, published — MSFT's Q3 2026
  exhibit 99.1 (fetched live, frozen as
  `examples/msft-exhibit-2026-12-07.json`) carries no tabular
  forecast: 0 "Forecast" tokens, 0 "forecast" any case,
  1 "outlook" (the "Business Outlook" section defers guidance
  to the earnings call), 0 prose guidance figures; control
  passes on Toyota Table A. Eval verdict win with outcome
  negative. No shape-rules or parse commit exists, per the
  fixed selection rule (MSFT, one shot).
- 19.2 Toyota revision PARTIAL, published — Table A 5/5 measured
  (sales lowered 0.93% small; operating income / income before
  taxes / net income / EPS raised 8.53–14.71% medium);
  Supplemental 1 (5 rows) and Supplemental 2 flow parents
  (3 rows) UNKNOWN — the pre-registered 9-column sum checks
  fail on shape against the prior Q1 exhibit's 6-column tables
  (diagnostic: 6-column sums agree within ±1.0bn, evidence
  only, gate stands); FX (2 rows) UNKNOWN — "as premise: 160"
  spacing vs the fixed pattern. Prior exhibit 2026-08-04 6-K,
  exhibit 99.1 (the walk, not the date). Eval verdict win,
  outcome partial.
- 19.3 body-passage sentiment WIN — 1 previously-None title
  gains a read: AAPL Q3 2026, title None → passage +1.0
  (lexicon "record"; figure None, "up 12 percent" spelled
  out). ASML/SAP/TM passages add no new read; spans verified
  4/4; channel (b) not attempted on passages, recorded.
- Final state after Round 19: 1805 collected, 1796 fast passed,
  1 skipped, 8 slow, coverage 92%. Merges #95 9006467 (19.1),
  #96 0f3d355 (19.2), #97 033f463 (19.3).
- The 30-title combined read stands at 9/30 with 21 titles None
  under both components. The passage read reaches only the four
  frozen exhibits; the other 26 titles have no frozen body to
  read. AAPL's passage gain is lexicon-only.
- A time-forward edge test is STILL impossible: the direction
  fixture ends 2026-12-02 and no full quarter of post-fixture
  data exists yet. No attempt is made this round, and none is
  faked.
- Track record: 19 calls, 12 settled — the headline stays
  withheld below 100 settled calls. The volatility ledger is
  still far from 100 scored observations per symbol. No
  consensus-earnings source exists anywhere; none is invented.
- MSFT's guidance lives on the earnings call, not in the
  filing — the 19.1 survey proved it for the latest exhibit.
  A second filer needs a different exhibit type or a different
  source. Surveying the annual filings' MD&A outlook is 20.1's
  job.
- The revision history is one quarter deep and Table A only
  because the sum checks were written for 9-column tables and
  the FX pattern is spacing-fragile. Generalising both is
  20.2's job.
- The figure rule cannot see a spelled-out percentage.
  Widening its percentage-token matcher — as a deliberate,
  pre-registered rule with synthetic-first proof — is 20.3's
  job.

## 20.1 Annual-filing outlook survey: MD&A of the most recent 10-K / 20-F

### The gap, and what is already known (disclosed, not hidden)

Guidance is still Toyota-only: every forecast table read so
far lives in the one Toyota exhibit, and two surveys now
prove the quarterly exhibits carry none — 18.3 over the
three frozen non-Toyota exhibits, 19.1 over Microsoft's
fresh Q3 2026 exhibit. MSFT's guidance lives on the
earnings call, not in the filing. The quarterly-exhibit
well is dry. The next different exhibit type is the annual
filing: the Management's Discussion and Analysis (MD&A)
outlook section of each non-Toyota filer's most recent
10-K (AAPL, MSFT) or 20-F (ASML, SAP). This PR fetches
those four annual filings live, freezes each MD&A section,
and surveys it with the 18.3 detector. The survey is the
deliverable; parsing a second table is the outcome only if
one exists. A negative survey is a published result, not a
failure — the 14.3 (guidance NO EDGE), 16.2 (negation NO
CHANGE), 18.3 and 19.1 (survey NEGATIVE) precedent stands.

### Target filings (fixed selection rule — the walk, not the date)

For each of the four non-Toyota filers, the MOST RECENT
annual filing as of the build date: AAPL 10-K (CIK 320193),
MSFT 10-K (CIK 789019), ASML 20-F (CIK 937966), SAP 20-F
(CIK 1000184). Discovery is mechanical: the filer's
submissions index (`https://data.sec.gov/submissions/CIK{cik}.json`,
registered contact email in the User-Agent only — the
email goes nowhere in any file) gives the most recent
10-K / 20-F accession; the primary document is fetched
from the EDGAR Archives. No older annual filing is read if
the most recent fails, and no other filing type is
substituted.

### MD&A extraction (fixed, mechanical)

The surveyed text is the MD&A section ONLY — never the
whole annual filing (a whole 10-K/20-F is megabytes of
historical statements and is not frozen in the repo).
Markers are matched case-insensitively on the flattened
text (same flattening as 13.3: `toolkit.guidance.html_to_text`
+ `redact_contact_emails` + `normalize_text`, which maps
curly apostrophes to straight — match after that
normalisation), first occurrence:

- 10-K (AAPL, MSFT): start at "MANAGEMENT'S DISCUSSION AND
  ANALYSIS OF FINANCIAL CONDITION AND RESULTS OF OPERATIONS"
  (Item 7 heading); end at the first occurrence after the
  start of "QUANTITATIVE AND QUALITATIVE DISCLOSURES ABOUT
  MARKET RISK" (Item 7A heading).
- 20-F (ASML, SAP): start at "OPERATING AND FINANCIAL REVIEW
  AND PROSPECTS" (Item 5 heading); end at the first
  occurrence after the start of "DIRECTORS, SENIOR MANAGEMENT
  AND EMPLOYEES" (Item 6 heading).

If the start marker is absent, or the end marker is absent,
that filer is UNKNOWN with the exact reason and the survey
continues over the rest — no hand-fill, no wider search, no
whole-document fallback. The exact matched marker strings
are recorded per filer.

### Rules (fixed now, mechanical, no outcome tuning)

1. Fetch (live, EDGAR): fetch each target filing's primary
   document with the registered contact email in the
   User-Agent only, the same flattening as 13.3. Freeze
   each MD&A section as
   `examples/annual-mda-{ticker}-2026-12-08.json` with
   filing provenance (form, accession, document, filed,
   url, MD&A marker strings used). The frozen fixture is
   the surveyed text — the survey never re-fetches. If a
   live fetch fails at build time for a filer, that filer
   is UNKNOWN per the 17.3 precedent and the survey
   continues over the rest — do not substitute another
   filing or a cached copy from elsewhere. If ALL four
   filers are UNKNOWN, the PR is a documented failure.
2. Detector (fixed, reused, not rewritten): run the 18.3
   detector — import `survey_exhibit` from
   `scripts/survey_forecast_tables_18_3.py`, do not rewrite
   it. An MD&A section contains a tabular forecast when a
   region in its text contains BOTH (a) a column header
   token "Forecast" (case-sensitive, whole-word) and (b) at
   least TWO distinct row labels, each with a numeric value
   in that forecast column.
3. Control (fixed): the detector MUST pass on the frozen
   Toyota exhibit (`examples/earnings-guidance-toyota-2026-12-01.json`)
   — Table A carries a "Forecast" column with five rows.
   If the control fails, the detector is broken and the
   survey stops: fix the detector, do not proceed to a
   verdict.
4. Selection (fixed): the four filers are surveyed in the
   fixed order AAPL, MSFT, ASML, SAP. If a filer's MD&A
   passes the detector, it is the second filer. If none
   passes, the survey outcome is NEGATIVE and is published
   with evidence (what was searched, what was found — the
   same evidence columns as 18.3/19.1, PLUS an
   "outlook-header tables" column: any table with an
   "Outlook" column header that the detector does not
   count, recorded as evidence, not as a pass).
5. Second-stage pre-registration (fixed): IF a filer
   passes, the builder FIRST commits the shape rules for
   that table — locator, fixed row labels, forecast rule,
   units, cross-checks against the prose guidance figures
   in the SAME MD&A section where they exist — as a
   separate commit, and ONLY THEN parses the table. The
   shape rules are written from the table's structure,
   never tuned to force agreement with any prose figure.
   If the shape cannot be written mechanically (labels not
   exactly-once, no forecast column after all, ambiguous
   rows), the table is recorded as UNPARSEABLE with the
   exact reason and the survey outcome is NEGATIVE for
   that filer — the survey does NOT move on to another
   filer to hunt for a better one beyond the fixed order
   (the first passing filer is the one shot).

### Cross-checks (pre-registered, validation not targets)

For a parsed second table: every parsed forecast figure
that also appears as a prose guidance figure in the same
MD&A section must agree (same value, same unit) — or the
disagreement is published as a failure and the PR stops.
No rule is tuned to force agreement.

### Wiring

The survey result (and any parsed table) is reported in
the eval's new `round_20_1` section. `guidance_for_record`
is untouched. The 13.3/14.3/15.1/16.3/17.2/18.2/18.3/19.1
sections stay as the historical record; all guidance
fixtures stay frozen.

### Win condition

The survey is complete over at least one filer with the
Toyota control passing, evidence published per filer
(including any UNKNOWN filer with its reason), AND either
(a) a second filer's table is parsed with spans and all
cross-checks passing, OR (b) the negative is published
with evidence. An incomplete survey, a skipped control, a
verdict without evidence, or all four filers UNKNOWN is a
failure.

### Deliverables

- Fetch script + frozen MD&A fixtures (per filer) + survey
  evidence (per-filer evidence table, with the Toyota
  control and the outlook-header-tables column) + (a parsed
  second table with spans and cross-checks, OR the published
  negative) + eval `round_20_1` section + model-card update.

## 20.2 Column-count-agnostic sum checks + spacing-tolerant FX premise

### The gap, and what is already known (disclosed, not hidden)

The revision history is one quarter deep and Table A only:
Supplemental 1 (5 rows) and Supplemental 2 flow parents
(3 rows) are UNKNOWN because the pre-registered sum
cross-checks (17.2 (c)/(d), 18.2 (a)/(b)) were written for
the half-year exhibit's 9-column tables and fail on shape
against the prior Q1 exhibit's 6-column tables ("parent row
carries fewer than 9 period-column values"). The
diagnostic evidence (19.2) says the same sub-row sums over
the 6 available columns agree within ±1.0bn yen (max
|diff| 0.3 Supplemental 1, 0.4 Supplemental 2) — the sums
are right, the gate is shape-bound. The FX premise rows
(2) are UNKNOWN because the prior exhibit writes "as
premise: 160" with a space and the fixed reader pattern
needs the number immediately after the colon. This PR
generalises both gates — nothing else changes — and
recomputes the revision table. The revision read stays a
measurement, not a direction signal.

### Rules (fixed now, mechanical, no outcome tuning)

1. Sum checks, generalised (fixed): the Supplemental 1
   sum cross-checks (17.2 (c)/(d)) and Supplemental 2 sum
   cross-checks (18.2 (a)/(b)) run over WHATEVER number of
   period columns the parent row carries (N ≥ 2), comparing
   sub-row sums to parent totals on all N columns within
   the SAME ±1.0bn yen tolerance. The tolerance is
   unchanged; only the fixed column count is removed. A
   parent row carrying fewer than 2 period-column values
   is still UNKNOWN (no columns to check). The current
   9-column exhibit must still pass with IDENTICAL values
   under the generalised rule — a regression check, run
   before the prior exhibit.
2. FX premise pattern, spacing-tolerant (fixed): the FX
   premise reader tolerates optional whitespace between
   the colon and the number — "as premise:160" and "as
   premise: 160" both match. NOTHING else widens: no new
   label variants, no unit changes, no other whitespace
   positions. The exact current pattern is confirmed from
   the reader code at build time and the change is recorded
   as the single-character-class diff it is.
3. Readers otherwise UNCHANGED: no other reader is
   modified this round. The comparison rule (19.2 rule 3:
   raised/lowered/unchanged, 17.1 magnitude bands, previous
   0 → magnitude "undefined", UNKNOWN with reason, never
   filled) is unchanged. Current values are RE-DERIVED by
   running the readers on the frozen current exhibit —
   never copied from the eval-results JSON.
4. Synthetic-first: prove the generalisation on synthetic
   tables BEFORE the frozen run — sum checks passing and
   failing on 6-column, 9-column, and other column counts
   (e.g. 3 and 12 columns); a parent row with fewer than 2
   period values (UNKNOWN); the FX pattern matching with
   zero, one, and two spaces after the colon and NOT
   matching a space BEFORE the colon or a different label.
   The frozen exhibits are run only after the synthetic
   suite passes.

### Cross-checks (pre-registered, validation not targets)

The prior exhibit's Table A cross-checks (15.1's (a)/(b),
via the 19.2 structural analogue) must pass for the prior
Table A read to count; the generalised Supplemental 1/2
sum checks must pass for those regions. If a cross-check
fails, that region's revision is UNKNOWN with the mismatch
published — no rule tuning to force agreement.

### Wiring

The recomputed revision table (all 15 rows) is reported in
the eval's new `round_20_2` section, alongside the 19.2
table — the 19.2 section stays as the historical record.
`guidance_for_record` is untouched. Both Toyota fixtures
stay frozen.

### Win condition

The generalisation passes synthetic tests AND the revision
table is recomputed and published for all 15 in-scope rows
— each with old value, new value, direction, magnitude, or
UNKNOWN with reason. The outcome is whatever the
measurement says (PARTIAL, or fuller than 19.2's 5/15);
any row that flips from 19.2 is recorded with
before/after. A partial table with rows silently dropped
is a failure.

### Deliverables

- Generalised sum-check + FX-pattern code (minimal diff,
  recorded) + synthetic tests first + recomputed revision
  table (15 rows, with before/after vs 19.2) + eval
  `round_20_2` section + model-card update.

## 20.3 Spelled-out percentage figure rule

### The gap, and what is already known (disclosed, not hidden)

The 30-title combined read stands at 9/30 with 21 titles
None, and the one passage gain (19.3) is lexicon-only:
AAPL Q3 2026's passage figure is None because "up 12
percent" is spelled out, not a "%" token. The 17.1 figure
rule's channel (a) is defined on percentage + direction
word — and its percentage matcher only recognises the "%"
token. This PR widens ONLY that matcher, as a deliberate
pre-registered rule with synthetic-first proof: a number
followed by "percent" or "per cent" (spelled out) counts
as a percentage exactly as a number followed by "%" does.
Everything else about the figure rule is unchanged. The
lexicon is UNCHANGED. The tie-break is UNCHANGED. The
title scores stay the historical record; the re-score is
reported ALONGSIDE, per title and per passage, with
before/after.

### The rule (fixed now, mechanical, no outcome tuning)

In `toolkit/figure_sentiment.py`, the channel-(a)
percentage-token matcher gains ONE alternation: a
percentage is a number followed by "%" OR by the
whole-word token "percent" OR by the whole-word token
sequence "per cent" (case-insensitive). ONLY digits count
as the number — spelled-out number words ("twelve
percent") are NOT in scope. Everything else is the
unchanged 17.1 machinery: the SAME direction-word list,
the SAME magnitude bands, the SAME range guard (a range
construction such as "12 to 14 percent" is excluded by
the unchanged range guard), the SAME negation handling of
figure-direction (the unified rule's negation applies
identically), the SAME nearest-noun figure attachment.
No other token, no other channel, no other rule changes.

### Rules (fixed now, mechanical, no outcome tuning)

1. Synthetic-first: prove the widened matcher on synthetic
   titles BEFORE the frozen run — "up 12 percent" (+1.0,
   medium); "down 3 percent" (−1.0, small); "rose 8 per
   cent" (+1.0, medium); a negated spelled-out percentage
   ("did not rise 12 percent" — negated, per the unified
   rule); a spelled-out range ("12 to 14 percent" —
   excluded by the range guard); a bare spelled-out
   percentage with no direction word (None); a "%" title
   scoring IDENTICALLY to before the change (regression:
   the widening adds matches, it does not move existing
   ones). The frozen feed is run only after the synthetic
   suite passes.
2. Re-score (fixed): the 30 titles (17.3 combined read)
   AND the 4 passages (19.3) are re-scored with the
   widened rule, combined by the SAME 18.1 tie-break. The
   re-score table records per title and per passage: old
   combined, new combined, and the component scores, with
   every change explained by the rule (spelled-out
   percentage now read). Zero unexplained changes.
3. The 16.1/17.1 sections' figure lists WILL move as a
   consequence of this pre-registered change (the eval
   recomputes every section from the same scorer) — that
   movement is recorded in the `round_20_3` section with
   before/after counts, and is NOT "fixed back" at rebase
   time. The 14.3 live-WIN reading stays as recorded
   (15.1 live-flip consequence).

### Wiring

The re-score table is reported in the eval's new
`round_20_3` section. The 15.3/16.1/16.2/17.1/17.3/18.1/
19.3 sections stay as the historical record; all fixtures
stay frozen.

### Win condition

The widened matcher passes synthetic-first AND the
re-score table is published for all 30 titles and all 4
passages with 0 unexplained changes — AND either (a) ≥1
previously-None title or passage gains a figure score →
WIN, or (b) none does → NO CHANGE, published with the
re-score evidence. The verdict is the table, not a target
count.

### Deliverables

- Widened percentage matcher (minimal diff, recorded) +
  synthetic tests first + re-score table (30 titles + 4
  passages, before/after) + eval `round_20_3` section +
  model-card update.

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
- 20.1 surveys the four annual MD&A sections only — no
  other filing, no other section, no earnings-call
  transcript (not a filing, no EDGAR source). 20.2
  generalises the two named gates only — no other reader
  changes. 20.3 widens the percentage-token matcher only —
  no spelled-out number words, no new direction words, no
  sequential comparison on passages (still not attempted:
  no previous-quarter passage exists in the frozen record).

## Merge order

20.1 first (it carries the protocol), then 20.2, then 20.3.
All three touch `docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md` and
`scripts/evaluate_personas_team.py` — at rebase time keep ALL
`round_20_*` sections, in order. Re-run the full fast suite
and confirm all earlier verdicts still report before pushing.
Do NOT "fix" the 16.1 section's figure lists back — the range
guard (17.1) means ASML Q3 shows sales + income only; that
is the 17.1 consequence, not a regression.
