# Round 28 protocol — pre-registered 2026-12-12

Status: PRE-REGISTERED before any Round 28 implementation, measurement,
filing inspection, or result. Amendments, if any, are dated and appended;
the original text is never rewritten.

Base: toolkit main `8492af1a778200915708e0c521db78f2f31167f3`
(Round 27 complete: PR #117 merged `edc5380`, PR #118 merged
`cc8d111`, PR #119 merged `8492af1`; `status.json` 2255/2255 fast
tests, 2264 collected, 92% coverage). Builders verify check state
through the API, never from a PR page timer.

Mandate: a proper research investment ecosystem — finance analyst
agents, investment analyst agents, all top notch — built under the
unchanged honesty gates: research only, no live trading or execution,
no brokerage orders, no algorithmic/RL auto-trading, no Pelosi/13F
copying, no edge claimed before forward proof, failures and negative
results published, numbers from scripts and never typed, no network in
tests, no new core dependencies, maximum three PRs, PRs only, and no
touching track-record files or logged calls.

## Audit corrections recorded before implementation

1. **The forward clock has started; the handoff wording was stale.**
   Round 27 material states 20 calls logged (13 settled, 7 open), 0
   `knn15_5d`. The live log on `data/track-record` at audit time
   (read through the API before this protocol was written) contains
   23 call rows and 16 settlement rows: 16 settled, 7 open, rule
   counts 13 `sma50_trend`, 7 `mom20_sign`, **3 `knn15_5d`** — the
   first model calls, logged 2026-12-11 for SPY, AAPL, and VT by
   scheduled run 48772886398 on pre-27.3 code (`59d819f`). All three
   are open; the fold-history store still holds 0 rows because no
   `knn15_5d` call has settled. Round 28 states the corrected
   counts, records the correction, and does not rewrite earlier
   round records. Because those calls predate the 27.3 diagnostics,
   why those three slots produced model calls is not retrospectively
   diagnosable; that limit is stated, not papered over.
2. **No diagnosed daily run exists yet.** PR #119 (27.3 diagnostics)
   merged 2026-12-12 07:57 UTC. The daily track-record workflow runs
   at 22:00 UTC; its most recent run at audit time is 2026-12-11
   11:25 UTC on pre-27.3 code. No run summary carrying
   `forward_clock_diagnostics` exists anywhere at protocol time.
   §28.2 is therefore scoped to making the first diagnosed runs
   inspectable, not to fixing blockers nobody has observed.
3. **Run summaries are ephemeral.** `scripts/track_record_daily.py`
   prints the run summary as JSON to stdout and `publish()` commits
   only the calls log, the rendered page, `missed_days.jsonl`, and
   `fold-history.jsonl` to the data branch. The summary — including
   the new diagnostics — survives only in Actions job logs. Any
   blocker analysis built on job logs alone is not reproducible from
   the repository.
4. **The quality gate runs every suite twice.** `gate_tests` runs the
   plain fast suite and the coverage suite; the two split status
   gates then re-run the same plain suite (counts half, plus a
   slow collect-only) and the same coverage suite (coverage half)
   inside `generate_status.py`. One `qa.py` invocation therefore
   executes two plain runs and two coverage runs. The two CI
   `readme-claim-coverage` timeouts at exactly 1200s this round
   (27.2 PR attempt 1, 27.3 push run) both occurred in the duplicated
   second coverage run; re-runs passed with quality jobs of 32–35
   minutes. The guard question is structural, not a matter of the
   guard's numeric value.

## §28.1 — Heading-plus-subsection-label freeze rule (ASML/HMC shape)

Guidance remains Toyota-only across 15 filers in scope including
Toyota: 9 annual MD&As surveyed, 5 UNKNOWN (ASML, JNJ, JPM, XOM,
HMC), and the Toyota control. ASML and HMC are UNKNOWN for the same
recorded mechanical reason: the Item 6 end heading (ASML: both Item 5
and Item 6 markers) is followed by an index subsection label
(`A.`), which both the flattened classifier
(`fetch_annual_mda_20_1._classify_after`) and the HTML-structure
reader (`fetch_annual_mda_24_2.classify_html_occurrence`) read as a
mention. The recorded shapes differ in a way the current rules
cannot see: HMC's end candidate is block `toc116494_21` (a `<p>`
carrying a table-of-contents anchor id, the sibling of the accepted
Item 5 heading block `toc116494_15`), while ASML's two candidates sit
~1000 flattened characters apart at offsets 1338202 and 1339205 —
a back-index cross-reference listing, not a section. The JPM lessons
bind as first-class checks: a candidate span containing a second
start heading is rejected (no-second-heading, `verify_frozen_span`),
and a candidate that is a subsection inside the MD&A's own scope is
not a section boundary (reads-as-narrative-proper, §25.2).

### Pre-registered rule (HTML-structure reader only)

The flattened classifier is unchanged. A new classification path in
`classify_html_occurrence` (or its successor in the 28.1 fetch
script) may return **heading** for a marker occurrence that ends its
block (or ends it with a bare heading terminator) and whose next
block begins with a subsection label, only when **all** of R1–R5
hold; R6 is recorded for every candidate and rejects when it
mismatches:

- **R1 (title line):** the occurrence is outside any `<a>` element
  and the marker ends its block, or ends it with only `.` or U+201D.
- **R2 (subsection label):** the next block's text matches
  `^A\.\s+\S`, is at most 160 characters, and contains no sentence-
  ending period after the label's own period (it is a label, not a
  paragraph). Only the `A.` label qualifies: a section's first
  subsection is `A.`; a `B.`-first sequence is an index fragment.
- **R3 (narrative follows):** the block after the label is narrative
  prose: at least 50 whitespace-separated words, at least two
  sentence terminators (`.` `!` `?`), does not begin with a digit,
  and is not itself a label or a marker occurrence.
- **R4 (no second heading):** the resulting frozen span passes the
  unchanged `verify_frozen_span` — no second heading occurrence of
  the start marker strictly inside the span.
- **R5 (reads as narrative proper):** the frozen span is at least
  5000 flattened characters and contains at least 20 narrative
  blocks (blocks of at least 50 words) between the chosen start and
  end headings. A span that is an index listing cannot satisfy
  this; a real MD&A exceeds it by an order of magnitude.
- **R6 (anchor-target consistency, recorded):** if any occurrence
  of the same marker in the document sits inside an `<a>` element
  with an `href` fragment, the candidate block's `id` must equal
  that fragment for the candidate to be accepted; if no such anchor
  occurrence exists, R6 is vacuous and the fact is recorded. A
  mismatch rejects the candidate.

### Pre-registered procedure

1. Encode R1–R6 with synthetic tests first: genuine heading + `A.`
   label + narrative (accept), back-index listing with label and no
   narrative (reject), label + narrative but span under 5000 chars
   (reject), label + narrative but a second start heading inside
   the span (reject), `B.`-first label (reject), in-anchor candidate
   (reject), anchor-target mismatch (reject), label block over 160
   chars or carrying a sentence (reject). If the synthetic corpus
   shows the checks cannot separate the genuine shape from the
   index shape, the rule is **not encoded**: the PR records the
   documented decision with the failing shapes, and the fallback
   below runs instead. A documented decision not to encode is a
   valid outcome.
2. If encoded, re-fetch the recorded ASML and HMC filings (same
   accessions as their fixtures: ASML `0001628280-26-011378`, HMC
   `0001193125-26-274991`) and apply the full freeze procedure
   (flattened first, HTML second, new path third). No filer
   substitution; no other filing is inspected under this item.
3. Regression gate: every previously published freeze must
   reproduce exactly — survey re-runs for 20.1, 21.1, 23.2, 24.2,
   26.2, and 27.2 scopes with 0 mismatches, and the frozen
   re-evaluation (22.3/23.2/24.2/26.2 scopes) with 0 mismatches. The
   new path may change only ASML's and HMC's outcomes.
4. For each filer the rule converts, survey with the unchanged
   detector and the Toyota control; extend the body read by its five
   chunks per converted filer (45 → 50 or 55) and report figure,
   combined, lexicon, and direction reads from script output. If
   the detector passes on a converted filer, guidance stops being
   Toyota-only for that filer: shape rules for parsing its table are
   committed first as a separate commit, and only then is the table
   parsed, with cross-checks recorded. A detector pass without the
   shape-rules commit before parsing fails the item.
5. For each filer that stays UNKNOWN, publish the complete
   mechanical reason under the new rule (which of R1–R6 rejected,
   with the measured values) in its fixture. The EDGAR contact
   email appears in no committed file.
6. Eval JSON is regenerated by re-running the evaluation script,
   never hand-merged or hand-edited. Filer counts are restated from
   the outcome (15 in scope including Toyota; surveyed and UNKNOWN
   stated separately).

### Fallback (only if the rule is not encoded)

**Named filer, before any inspection: Sony Group Corporation
(SONY)**, a Japanese annual filer expected to file Form 20-F, not
yet surveyed, in the same disclosure tradition as Toyota and HMC.
Resolve ticker, CIK, and form from the EDGAR submissions index only;
freeze by the established markers and the existing classifiers;
survey with the unchanged detector and Toyota control; body-read and
re-evaluation gates as in step 4. No substitute filer may be chosen
after inspection. If the fallback runs, the scope becomes 16 filers
including Toyota, stated with surveyed and UNKNOWN counts
separately.

Win condition: the rule is encoded and separates the synthetic
shapes, ASML and HMC are re-judged under it with every rejection or
conversion measured and published, and no previously published
score moves — or the rule is documented as not safely encodable and
the Sony fallback is attempted under the existing rules. Tuning any
threshold in R1–R6 after seeing ASML/HMC outcomes fails the item;
thresholds are fixed above, before inspection.

## §28.2 — First diagnosed runs: persist the run summary

No diagnosed run exists yet (audit correction 2), and when the first
one runs tonight its diagnostics will survive only in a job log
(audit correction 3). The genuine gap is durability: Round 29
cannot scope "whatever blocks `knn15_5d` slots" from evidence that
expires. This item makes every future run summary a durable,
append-only repository record and adds the read-only rollup that
turns those records into a blocker census. It changes no logging
behaviour: the three `knn15_5d` calls logged 2026-12-11 stand as
logged, and nothing about slots, settlement, or the fold-history
store changes.

### Pre-registered procedure

1. `run_day` gains an additive behaviour: after the summary dict is
   built, it is appended as one JSON line to `run-summaries.jsonl`
   beside the calls file (path injectable for tests, defaulting
   like the fold-history store). The append happens exactly once per
   completed run, after settlement and logging, and a refused run
   appends nothing. The summary dict itself is unchanged; the
   stdout print is unchanged.
2. `publish()` includes `run-summaries.jsonl` in its outputs. The
   existing append-only invariant already covers every `*.jsonl`
   output; the new file inherits it. Like `missed_days.jsonl`, a
   missing local file publishes as empty only when the remote has
   no rows either — the invariant refuses any push that would drop
   remote rows. `main()` passes the summaries path with the other
   outputs.
3. The workflow seed step must also seed `run-summaries.jsonl` from
   the data branch, or the invariant will (correctly) refuse the
   second publish. Workflow edits are a parent browser action; the
   PR body carries the exact workflow diff for the parent, and the
   code tolerates the file's absence (genesis) so merge order is
   safe either way. Until the seed step lands, the first publish
   creates the file and any later publish without seeding fails
   loudly rather than overwriting — that failure mode is stated in
   the PR body, not hidden.
4. Add `scripts/forward_clock_rollup.py`: read-only. It reads a
   `run-summaries.jsonl` (local path argument; no network), and
   reports per symbol: runs observed, counts by diagnostic reason
   and outcome, first/last run dates, and the count of
   `knn15_5d` model calls logged. Output is deterministic JSON plus
   a short human table. It never writes to the log, the summaries,
   or the data branch.
5. Synthetic tests only, no network: summary appended once per run
   with the exact summary content; refused run appends nothing;
   publish invariant refuses a summaries file that drops remote
   rows; genesis publish creates the file; rollup counts on a
   synthetic multi-run file including a zero-`knn15_5d` history and
   a history with model calls; rollup on a missing/empty file
   reports zero runs plainly. `toolkit/knn15_5d_call.py` is not
   modified; `model_code_hash()` does not move. No call-log schema
   change, no logged-call content change, no slot discipline
   change, no settlement change, no fold-history schema change.
6. Update the forward model card with the dated live state from
   script output: 23 calls, 16 settled, 7 open, 3 `knn15_5d` calls
   (all open, logged 2026-12-11, pre-diagnostics), fold rows 0/100,
   P(up) raw, headline withheld below 100 settled. State plainly
   that the model-call clock started on 2026-12-11 and that no
   forward edge is claimed: three open calls are not evidence.

Win condition: after merge and the parent's workflow seed edit,
every scheduled run leaves a durable summary record on the data
branch, the rollup reproduces a blocker census from those records
alone, and logging behaviour is otherwise byte-identical, pinned by
tests. Any change to logged calls, slot discipline, settlement, or
the fold-history schema fails the item. If a diagnosed run lands
before this PR merges, its summary is read from the job log through
the API and quoted in the PR body as the first diagnosed evidence —
recorded, never reconstructed.

## §28.3 — Guard structure: remove the duplicated suites

Fresh evidence: two CI `readme-claim-coverage` timeouts at exactly
1200s (27.2 PR attempt 1; 27.3 push run), each in the status
coverage half — the second coverage run of the invocation (audit
correction 4). Local coverage measured 1213.11s and 1229.22s in
Round 27. Re-runs passed at 32–35-minute quality jobs. A bare raise
is excluded in advance: it would bound nothing new and would leave
the duplication — the actual cost — in place.

### Pre-registered procedure

1. Verify the duplication from the code on the base before any
   measurement: the exact commands `gate_tests` runs, the exact
   commands each `generate_status.py` half runs, and the overlap.
2. Measure on the Round 27 main base, local, sequential, and
   uncontended (no other suite or coverage run in parallel): the
   counts half, the coverage half, and the `gate_tests` plain and
   coverage runs. Record wall times from the measuring script's
   output, never typed from memory.
3. Verify recent CI quality-job durations and the two 1200s timeout
   events through the API; state the method and its limits.
4. Write a dated amendment to this protocol recording the
   measurements, the CI evidence, and the decision **before** any
   implementation commit. The amendment is its own commit.
5. Implement exactly the recorded decision, pin the resulting gate
   structure with tests, and update any stale guard comments the
   decision makes false.

### Pre-registered decision rule

- **REUSE** (preferred if its conditions hold): within one `qa.py`
  invocation, the split status gates consume the `gate_tests` runs
  instead of re-running the suites. `gate_tests` records its plain
  run's counts (passed, total, skipped, slow-deselected) and its
  coverage total to a run artifact under a temp directory;
  `generate_status.py` gains a mode that writes `status.json` from
  that artifact without re-running pytest. Conditions, all
  required: (a) measurement confirms the status halves re-run the
  same suites `gate_tests` already ran; (b) on the base, the
  artifact-driven `status.json` is byte-identical to the
  suite-driven one except `generated_at`; (c) standalone
  `generate_status.py` (no artifact) behaves exactly as today, so
  the readme gate's regeneration path outside `qa.py` is unchanged;
  (d) the artifact is written only by `gate_tests` in the same
  invocation and is never committed. Under REUSE, one `qa.py`
  invocation runs one plain suite and one coverage suite;
  `STATUS_PART_TIMEOUT` (1200s) and the outer 1800s guard are
  unchanged and now bound only the standalone halves and the
  single in-qa runs respectively.
- **SPLIT** (only if REUSE's conditions fail): partition the
  coverage half into two subprocess runs over disjoint test-file
  sets with coverage data combined (`coverage combine`), each half
  guarded separately at 1200s. Conditions: each partition measures
  at or below 720s local uncontended on the base, and the combined
  coverage equals the single-run coverage on the base (same total,
  same per-file rows). If either condition fails, SPLIT is recorded
  as unavailable with the reason.
- **LEAVE** the structure unchanged only if measurement shows the
  duplication does not exist or both REUSE and SPLIT fail their
  conditions; the PR then records the measurements, pins the
  unchanged structure, and corrects stale comments only. LEAVE may
  not raise any guard value.
- Whichever outcome: no guard value is raised to force a merge; the
  outer 1800s guard and the workflow file are unchanged. A workflow
  edit is never part of this PR; any such need is handed to the
  parent as an exact file and diff.
- New watch threshold, recorded in the amendment: revisit when a
  single in-qa coverage run exceeds 1200s local uncontended on a
  normal-speed day, when the CI slow-day estimate for a single
  coverage run exceeds 1200s, or when any single suite run's local
  margin to its guard falls below 120s.

Win condition: a decision taken by the rule above on recorded
measurements, implemented exactly, with `status.json` numbers
produced by scripts in every mode and the gate structure pinned by
tests. Changing a guard value, or adopting REUSE/SPLIT without its
conditions verified on the base, fails the item.

## Round rules

- Maximum three PRs: 28.1, 28.2, 28.3. Merge order 28.1, then 28.2,
  then 28.3, rebasing each onto the new main and diffing every file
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
  `pytest tests -q` completion is claimed. §28.3 measurements run
  alone: no other builder's suite or coverage run executes in
  parallel with them.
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

## Amendments

### 2026-12-12 — §28.3: guard-structure measurements and decision

**Duplication verified from code (step 1).** On the protocol-commit
tree (base `8492af1` + protocol `60c1702`):

- `gate_tests` (`scripts/qa.py`) runs, via `_run` (1800s per call):
  1. `pytest tests/ -q -m "not slow"` (binary on PATH, else
     `python -m pytest`; locally `python -m pytest`),
  2. `coverage run -m pytest tests/ -q -m "not slow"`,
  3. `coverage report`.
- `_status_part_gate("counts")` runs
  `generate_status.py --only counts`, whose `pytest_counts` runs
  `python -m pytest tests -q -m "not slow"` — the same plain suite —
  plus `slow_test_count`: `python -m pytest tests -m slow
  --collect-only -q` (collection only, no test executes).
- `_status_part_gate("coverage")` runs
  `generate_status.py --only coverage`, whose `_coverage_part` runs
  `python -m coverage run -m pytest tests -q -m "not slow"` plus
  `python -m coverage report` — the same coverage suite.

One `qa.py` invocation therefore executes two plain runs and two
coverage runs, as audit correction 4 recorded.

**Measurements (step 2).** Local, sequential, uncontended, on the
protocol-commit tree; wall times from the measuring script's
`time.monotonic` output (log `measure_283.log`):

- counts half (`--only counts`): 535.45s
- coverage half (`--only coverage`): 1524.28s
- `gate_tests` plain run: 556.52s (2255 passed, 1 skipped,
  8 deselected)
- `gate_tests` coverage run: 1528.55s; coverage report: 1.64s
  (TOTAL 92%, 13472 statements, 1080 missed — the same total the
  suite-driven status.json recorded)
- slow collect-only (the extra inside the counts half): 2.36s

The status halves (2059.73s combined) re-run the suites `gate_tests`
already ran (2086.71s combined). The coverage half exceeds the
1200s per-run guard locally by 324.28s on this slow local day,
while the single `gate_tests` coverage run (1528.55s) sits inside
the 1800s outer guard with 271.45s margin. A first measurement
pass was contaminated by a full 512MB tmpfs: 142 tests failed with
ENOSPC during the first gate-coverage measurement; the tmpfs was
cleared, TMPDIR pointed at disk, and the measurements above were
re-taken clean (the contaminated log is kept and the episode is
recorded here rather than silently discarded). A runtime restart
interrupted the clean re-measurement during the coverage half;
step (a) had completed clean and steps (b)–(e) were resumed
sequentially, each subprocess timed independently.

**CI evidence (step 3).** Method: GitHub Actions API, Tests
workflow (id 399375659); `GET /actions/runs/{id}/attempts/{n}/jobs`,
quality-job durations from `started_at`/`completed_at`; the
failing gate named from the quality job logs
(`GET /actions/jobs/{id}/logs`). Limits: the API exposes
step-level timestamps only and Actions log line timestamps cluster
at flush time, so per-gate durations inside the `qa.py` step are
not directly measurable from the API; the 1200s figure for the two
failures is the `TimeoutExpired` message in the job log itself.

| run | attempt | quality job | qa.py step | outcome |
|---|---|---|---|---|
| 48941191774 (27.3 push) | 1 | 3448s | 3436s | FAIL: readme-claim-coverage TimeoutExpired after 1200s |
| 48885619454 (27.2 PR) | 1 | 3395s | 3385s | FAIL: readme-claim-coverage TimeoutExpired after 1200s |
| 48885619454 | 2 | 2105s | 2096s | success |
| 48946650183 | 1 | 1961s | 1952s | success |
| 48936576467 | 1 | 2790s | 2776s | success |
| 48879911343 | 1 | 1806s | 1797s | success |
| 48872294538 | 1 | 2790s | 2775s | success |

In both failures every earlier gate passed, including `tests` (the
first coverage run) and `readme-claim-counts`; the failure is the
duplicated second coverage run hitting the 1200s per-run guard.
Successful quality jobs span 1806–2790s with the duplication in
place.

Decision: **REUSE**, per the pre-registered rule. No guard value
changes: `STATUS_PART_TIMEOUT` stays 1200s, the outer `_run` guard
stays 1800s, and the workflow file is untouched.

Condition verification:

- (a) Duplication confirmed: the code inspection above plus the
  measurements — the status halves re-run the same suites
  `gate_tests` already ran.
- (b) Byte-identity: the artifact-driven `status.json` is
  byte-identical to the suite-driven one except `generated_at`.
  Verified by the fake-repo pinning test
  (`test_artifact_status_byte_identical_to_suite_status`, same
  generate_status code paths both ways) and by the real-tree proof
  in this PR's local verification (suite-driven full
  `generate_status.py` run vs `qa.py --only tests` artifact +
  `--from-artifact` halves, diffed byte for byte).
- (c) Standalone `generate_status.py` unchanged: without
  `--from-artifact` every code path is the pre-28.3 one; the
  existing fake-repo split tests pass unchanged, and the
  suite-driven status.json above was produced by the standalone
  path on the implementation tree.
- (d) Artifact never committed: written only by `gate_tests`, only
  on a fully passing tests gate, under `tempfile.mkdtemp` outside
  the tree; the secrets gate scans tree + history and cannot see
  it, and the pinning test asserts the artifact path is outside
  the repo root.

Under REUSE one `qa.py` invocation runs one plain suite and one
coverage suite (plus the 2.36s slow collect-only the artifact
records); the split gates write status.json from the artifact, and
the 1200s guard now bounds only the standalone halves (no artifact
in the invocation, e.g. `--only readme-claim-coverage`, which
keeps today's suite-running behaviour). SPLIT was not needed and
was not evaluated further, per the rule's ordering.

**New watch threshold:** revisit when a single in-qa coverage run
exceeds 1200s local uncontended on a normal-speed day, when the CI
slow-day estimate for a single coverage run exceeds 1200s, or when
any single suite run's local margin to its guard falls below 120s.
