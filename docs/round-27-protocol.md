# Round 27 protocol — pre-registered 2026-12-11

Status: PRE-REGISTERED before any Round 27 implementation, measurement,
filing inspection, or result. Amendments, if any, are dated and appended;
the original text is never rewritten.

Base: toolkit main `59d819fa0dd93bcb29897a531e6abb84c495eb34`
(Round 26 complete: PR #114 merged `e69d725f`, PR #115 merged
`d2665d75`, PR #116 merged `59d819fa`; `status.json` 2213/2213 fast
tests, 92% coverage). Post-merge CI on the base was still running when
Round 26 was verified; builders verify check state through the API,
never from a PR page timer.

Mandate: a proper research investment ecosystem — finance analyst
agents, investment analyst agents, all top notch — built under the
unchanged honesty gates: research only, no live trading or execution,
no brokerage orders, no algorithmic/RL auto-trading, no Pelosi/13F
copying, no edge claimed before forward proof, failures and negative
results published, numbers from scripts and never typed, no network in
tests, no new core dependencies, maximum three PRs, PRs only, and no
touching track-record files or logged calls.

## Audit corrections recorded before implementation

1. **Surveyed-filer count.** Round 26 material says guidance is
   Toyota-only across 15 surveyed filers. The fixture and eval record
   does not support 15. Before NFLX there were 12 annual MD&A exhibits
   attempted (AAPL, MSFT, ASML, SAP, NVDA, AMZN, GOOGL, META, JPM,
   JNJ, XOM, PG) plus the Toyota control: 13 filers in scope, as the
   Round 24 protocol correctly recorded. Round 25 material introduced
   14 with no new filer, Round 26 inherited it, and NFLX then made the
   published figure 15. The correct count after NFLX is 14 filers in
   scope including Toyota: 9 annual MD&As actually surveyed (AAPL,
   MSFT, SAP, AMZN, GOOGL, META, NVDA, PG, NFLX), 4 annual exhibits
   UNKNOWN (ASML, JNJ, JPM, XOM), and the Toyota control. Round 27
   uses the corrected count and records the correction; it does not
   rewrite earlier round records.
2. **Forward clock wording.** Earlier material says the `knn15_5d`
   forward clock started when the code path went live. The live log at
   audit time contains 20 calls (13 settled, 7 open), of which 0 are
   `knn15_5d`, and the fold-history store contains 0 rows. The code
   path is live; no model call has yet been logged. Round 27 states
   both facts separately and claims neither a started model-call clock
   nor any forward edge.
3. **Split-guard mechanism.** `STATUS_PART_TIMEOUT = 900` guards each
   of the two `generate_status.py --only ...` subprocesses separately
   (counts and coverage). There is no shared 900-second budget to
   split. The outer `_run` guard is 1800 seconds per subprocess call,
   `gate_tests` makes three separate `_run` calls, `main()` has no
   global timeout, and the deployed workflow carries no
   `timeout-minutes`. Any decision must be about the per-half guard
   values and structure as they actually are.

## §27.1 — Split-guard decision (`STATUS_PART_TIMEOUT`)

Question: does the 900-second split guard still clear the work it
guards, and if not, is the honest remedy to raise it, split further,
or leave it because the operative CI margin remains sufficient?

Known evidence entering the round (Round 26.1, prior base): plain
pytest 308.72s; coverage run 922s and 901s wall, local and
uncontended; CI slow-day coverage estimate about 650s; split counts
half about 309s; split coverage half about 901–922s, a local margin
of −1s to −22s against 900s; estimated CI coverage-half margin about
250–600s. The Round 26.1 watch threshold was to revisit when local
uncontended coverage exceeds 1200s, when the CI slow-day estimate
exceeds 900s, or when the split guard itself is revisited. This item
is that revisit. No guard is edited merely to force a merge.

### Pre-registered procedure

1. Verify the guard structure from the code on the base before any
   measurement: `STATUS_PART_TIMEOUT`, both `_status_part_gate`
   calls, the outer `_run` timeout, the three `gate_tests` calls, the
   absence of a global timeout in `main()`, and the absence of
   `timeout-minutes` in the deployed workflow file.
2. Measure the counts half and the coverage half separately on the
   Round 26 main base, local and uncontended. No other full-suite or
   coverage run may execute in parallel with these measurements.
   Record wall time for each half from the measuring script's output,
   never typed from memory.
3. Verify recent CI quality-job durations through the API and derive
   the CI slow-day estimate for the coverage half by the same method
   recorded in Round 26.1, stating the method and its limits. If the
   API evidence cannot support an estimate, record that plainly
   instead of inventing one.
4. Write a dated amendment to this protocol recording the
   measurements, the CI evidence, and the decision **before** any
   implementation commit. The amendment is its own commit.
5. Implement exactly the recorded decision, pin the resulting guard
   structure with tests, and update any stale guard comments the
   decision makes false. Existing tests that pin the old value are
   updated deliberately, with the reason in the test docstring.

### Pre-registered decision rule

- **RAISE** `STATUS_PART_TIMEOUT` from 900s to 1200s if either
  measured half exceeds 900s local uncontended on the base, or the CI
  slow-day estimate for either half exceeds 720s (80% of the guard).
  1200s is fixed in advance: it restores a measured margin above the
  Round 26.1 local coverage observations while staying finite and
  strictly below the 1800s outer guard. No other raise value may be
  substituted after measurement.
- **SPLIT FURTHER** only if measurement identifies a real,
  independently bounded component inside a half whose separate guard
  would bound distinct work. Splitting a single subprocess run that
  shares one budget is not a split. If no such component exists, this
  option is recorded as unavailable, with the reason.
- **LEAVE** 900s unchanged only if both halves measure at or below
  900s local uncontended **and** the CI slow-day estimate for both
  halves is at or below 720s. In that case the PR records the
  measurements, pins the unchanged structure, and corrects stale
  comments only.
- Whichever outcome: the outer 1800s guard, the three-call
  `gate_tests` structure, and the workflow file are unchanged. A
  workflow-file edit is never part of this PR; any such need is handed
  to the parent as an exact file and diff.
- New watch threshold, recorded in the amendment: revisit when local
  uncontended coverage exceeds 1200s, when the CI slow-day estimate
  exceeds the split guard then in force, or when either half's local
  margin falls below 120s.

Win condition: a decision taken by the rule above on recorded
measurements, implemented exactly, with the guard structure pinned by
tests. A LEAVE outcome on sufficient margins is a valid result, not a
failure. Changing a guard value without the amendment, or choosing a
value other than the pre-registered 1200s on a RAISE, fails the item.

## §27.2 — Guidance beyond Toyota: Honda Motor (HMC) annual exhibit

Guidance remains Toyota-only. With the audit correction above, the
scope is 14 filers including Toyota: 9 annual MD&As surveyed, 4
UNKNOWN, and the Toyota control. The figure-rule widening is closed
by measurement (Round 25) and the direction channel's ceiling is
measured (Round 26); neither is re-litigated. The next gain is a new
exhibit named before inspection.

**Named filer, before any inspection of its MD&A content: Honda Motor
Co., Ltd. (HMC).** Rationale recorded in advance: a Japanese annual
filer in the same disclosure tradition as Toyota, not yet surveyed,
whose annual filing is expected to be a Form 20-F. No claim is made
that its MD&A contains a forecast table; that is what the survey
tests. No substitute filer may be chosen after inspection for any
reason, including an UNKNOWN freeze or a negative survey.

### Pre-registered procedure

1. Resolve ticker, CIK, and form from EDGAR's submissions index only,
   without inspecting MD&A content, and record them in the fetch
   script. Fetch the most recent annual filing (Form 20-F expected;
   if the most recent annual filing is a different form, record the
   form found and freeze by that form's established markers — do not
   switch filer).
2. Freeze the MD&A mechanically by the established procedure:
   flattened-text classifier first, HTML-structure reader second,
   UNKNOWN with the exact reason if both fail. Established 20-F
   markers are start `OPERATING AND FINANCIAL REVIEW AND PROSPECTS`
   and end `DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES`; established
   10-K markers are the standard Item 7 and Item 7A headings. The
   frozen span must pass mechanical `verify_frozen_span`. No Item 8
   substitution. The EDGAR contact email appears in no committed
   file.
3. Survey the frozen MD&A with the unchanged detector and the Toyota
   control. The detector, figure rule, lexicon, and
   `DIRECTION_WINDOW` are unchanged. If the control fails, the survey
   stops and no verdict is produced.
4. If HMC converts, extend the body read by its five chunks (45 → 50)
   and report figure, combined, lexicon, and direction reads for the
   new scope from script output. If HMC is UNKNOWN, the body read
   stays at 45 chunks and the acceptance is documented with the
   complete reason.
5. Frozen re-evaluation must reproduce the 22.3 (30-chunk), 23.2
   (35-chunk), 24.2 (40-chunk), and 26.2 (45-chunk) scopes
   chunk-by-chunk with 0 mismatches. Only HMC's chunks may be added.
   No previously published score may move.
6. If the detector passes on HMC, guidance stops being Toyota-only.
   Shape rules for parsing that table are committed first as a
   separate commit, and only then is the table parsed, under those
   rules, with cross-checks recorded. If the detector does not pass,
   the negative survey is published with the established evidence
   columns and no parse commit exists.
7. Record the corrected surveyed-filer count (15 filers in scope
   including Toyota and HMC if HMC is attempted; surveyed and UNKNOWN
   counts stated separately) and the audit correction in the model
   card and eval notes. Earlier round records are not rewritten.
8. Eval JSON is regenerated by re-running the evaluation script,
   never hand-merged or hand-edited.

Win condition: HMC converts and is surveyed (positive or negative),
the body read extends by exactly its five chunks, and the frozen
re-evaluation passes with 0 mismatches — or HMC is UNKNOWN with the
complete mechanical reason documented and no substitution. Either
outcome is published as measured. A detector pass without the
second-stage shape-rules commit before parsing fails the item.

## §27.3 — Track record's next mile: forward-clock diagnostics

Live state at audit: 20 calls logged (13 settled, 7 open), rule counts
13 `sma50_trend`, 7 `mom20_sign`, 0 `knn15_5d`; fold-history store
empty (0/100); P(up) raw; headline withheld below 100 settled calls.
EURUSD=X never receives a model call because its entry-bar volume is
zero. Nothing is backfilled: the store starts empty by design and the
v2 folds were not retained.

The genuine gap is observability. `scripts/track_record_daily.py`
currently loses why a slot did not produce a `knn15_5d` call: the run
summary does not distinguish an open counting call blocking the slot,
a cooldown or not-yet-due slot, an already-logged day, stale bars, a
fetch failure, missing volumes, a missing entry-bar volume, a zero
entry-bar volume, fewer than 1008 bars, model abstention for another
reason, price-rule fallback, or the price rule itself abstaining.
Without that distinction, "the model has not called yet" cannot be
told apart from "the model cannot call", and the forward proof cannot
be advanced honestly.

### Pre-registered procedure

1. Add structured per-symbol forward-clock diagnostics to the daily
   runner's run summary only. Each watchlist symbol's diagnostic
   records, from the runner's own state, which of the pre-registered
   reasons above applied, or that a model call was made.
2. Change nothing else about behaviour: no call-log schema change, no
   logged-call content change, no rule definition change, no slot
   discipline change, no settlement logic change, no fold-history
   schema change, no workflow change, and no live data change. The PR
   logs no live call.
3. Do not modify `toolkit/knn15_5d_call.py` unless the diagnostics
   cannot be produced without it; any edit there changes
   `model_code_hash()` for future calls while the rule version stays
   1.1.0. Prefer a separate diagnostic classifier or a runner-side
   wrapper. If the file must change, the reason and the hash
   consequence are recorded in the PR body and model card before
   merge.
4. Preserve existing summary fields. A new diagnostics field is
   additive; any existing test asserting the exact summary dictionary
   is updated deliberately, with the reason recorded.
5. Cover the diagnostics with synthetic tests only — no network —
   for at least: model success, price-rule fallback, zero entry-bar
   volume (the EURUSD=X shape), missing volumes, insufficient bars,
   open-call blockage, already-logged idempotence, stale bars, and
   fetch failure.
6. Update the forward model card with the dated live state from
   script output: calls, settled, open, `knn15_5d` calls, fold rows,
   and P(up) still raw. State plainly that no model call has been
   logged and no forward edge is claimed.

Win condition: every watchlist symbol's slot outcome is diagnosable
from the run summary alone, behaviour is otherwise unchanged and
pinned by tests, and the live state is recorded without claiming a
started model-call clock or an edge. Any change to logged calls, slot
discipline, settlement, or the fold-history schema fails the item.

## Round rules

- Maximum three PRs: 27.1, 27.2, 27.3. Merge order 27.1, then 27.2,
  then 27.3, rebasing each onto the new main and diffing every file
  the branch touches against the new base.
- Each branch starts with this protocol commit as its first commit.
- PR bodies describe each PR's own delta against its base and stay as
  written after rebases, even when merged totals become higher.
- Eval JSON is regenerated by re-running the evaluation script, never
  hand-merged. If a rebase conflict's eval JSON does not parse, stage
  the base version as input first.
- The 23.3 diagnostic stays on the 22.3 scope (30 chunks) by design;
  do not "fix" it during a rebase.
- Builders verify the fast suite (`-m "not slow"`) plus CI. No bare
  `pytest tests -q` completion is claimed.
- Check state is verified through the API, never a PR page timer.
- Daily-bot commits may move main between merges; fetch and verify
  main at merge and rebase time. If the freshness guard fails,
  re-render the derived page and badge from the live log; never touch
  the log.
- Closed items are not re-raised: figure-rule widening, direction
  ceiling, JPM end-boundary proof, Fulda, Tesla BPP research,
  Innovative Infinity, Open Doors, Clipboard, SwiftLynk, Mahuli
  expired roles. No consensus-earnings source is invented. The
  fold-history store is not backfilled.
