# Round 29 protocol — pre-registered 2026-12-13

Status: PRE-REGISTERED before any Round 29 implementation, measurement,
filing inspection, or result. Amendments, if any, are dated and appended;
the original text is never rewritten.

Base: toolkit main `f5a178cb97a8b3ae5bfa7e0b4852caf4b74a2581`
(Round 28 complete: PR #120 merged `f89ca4d`, PR #121 merged
`e342d7b` plus workflow seed commit `7ff0772`, PR #122 merged
`f5a178c`; `status.json` 2312/2312 fast tests, 2321 collected, 92%
coverage). Builders verify check state through the API, never from a
PR page timer.

Mandate: a proper research investment ecosystem — finance analyst
agents, investment analyst agents, all top notch — built under the
unchanged honesty gates: research only, no live trading or execution,
no brokerage orders, no algorithmic/RL auto-trading, no Pelosi/13F
copying, no edge claimed before forward proof, failures and negative
results published, numbers from scripts and never typed, no network in
tests, no new core dependencies, maximum three PRs, PRs only, and no
touching track-record files or logged calls.

## Audit corrections recorded before implementation

1. **Zero persisted run summaries exist yet.** PR #121 (28.2) merged
   2026-12-12T21:26Z and the workflow seed edit landed as `7ff0772`
   at 21:27Z. The most recent daily track-record run at audit time is
   48970127378 (2026-12-12T11:43Z, head `8492af1`) — before the
   merge. `run-summaries.jsonl` does not exist on `data/track-record`
   at audit time (API 404). §29.2's census therefore starts from zero
   rows; the first persisted rows land during this round, and the
   item is scoped to census-then-fix-only-on-evidence, never to a
   blocker assumed in advance.
2. **The live log is unchanged since the Round 28 audit.** 23 calls,
   16 settled, 7 open (13 `sma50_trend`, 7 `mom20_sign`, 3
   `knn15_5d` logged 2026-12-11 for SPY/AAPL/VT, bar date
   2026-12-10, all open). Fold-history 0/100, P(up) raw. The three
   model calls' 5-day horizon puts their earliest settlements around
   2026-12-16–18; no forward edge is claimed.
3. **The guard watch threshold is live from day one.** §28.3's
   amendment set the revisit trigger at a single in-qa coverage run
   over 1200s local uncontended; the measured single coverage run
   was 1528.55s on a slow local day. Post-REUSE CI quality measured
   1513s against 1806–2790s before, and the duplicated-run timeout
   mode is gone — but the suite grew 2255 → 2312 fast tests during
   Round 28, and REUSE removed the duplicate, not the growth. §29.3
   is therefore suite-speed work under a live watch, not a guard
   raise.
4. **HMC's and ASML's §28.1 R3 measurements are public before this
   protocol.** HMC's end candidate: first block after the label 45
   words / 1 terminator against the pre-registered 50 / 2 minimum,
   following blocks 190 and 171 words. ASML: 5 words / 0 terminators
   (start candidate), 2 words / 0 (end candidate). §29.1's windowed
   rule is motivated by the shape distinction those measurements
   exposed — a subsection may open with a short lead sentence before
   its first narrative paragraph — but its thresholds below are
   derived from the existing narrative-block definition and fixed
   here, before any re-inspection. The rule must separate a
   synthetic corpus first and must keep ASML unfrozen; if it cannot,
   it is not encoded and the Sony fallback runs. Fitting thresholds
   to HMC's published numbers after re-judgement fails the item.

## §29.1 — Windowed R3 for the heading-plus-label rule

§28.1 encoded R1–R6 and re-judged ASML and HMC: both UNKNOWN,
rejected by R3 alone. R3 as registered measures only the block
immediately after the label. HMC's Item 6 section plainly exists —
its label is followed by a 45-word, one-terminator lead block and
then 190- and 171-word narrative blocks — but R3 cannot see past
the lead block. ASML's candidates are a back-index listing (5 and 2
words, no terminators). The question this item pre-registers: can
"narrative follows" be measured over the label's subsection head —
a small bounded window — without letting an index listing through?

### Pre-registered rule (R3W replaces R3 on the heading-plus-label path only)

R1, R2, R4, R5, and R6 are unchanged. The flattened classifier is
unchanged. On the heading-plus-label path, R3 is replaced by R3W:

- **Window:** the blocks after the label block, in document order,
  at most **3 blocks**, stopping early at any block that is a
  heading candidate, a marker occurrence, or a subsection-label-
  shaped block (`^[A-Z]\.\s`). The window never crosses into the
  next subsection.
- **R3W passes iff all of:**
  - (i) at least one block in the window is narrative prose by the
    existing definition: at least 50 whitespace-separated words, at
    least two sentence terminators (`.` `!` `?`), does not begin
    with a digit, and is not itself a label or a marker occurrence;
  - (ii) every block before that first narrative block is an opening
    fragment: at least 5 words, not digit-led, not a label, marker,
    or heading. A short lead sentence is an opening fragment; a
    link stub (under 5 words) is not;
  - (iii) the window's total word count is at least 100 (two
    narrative blocks' worth of prose mass at the subsection head).
- Measured values recorded for every candidate: window size, each
  block's word/terminator counts, position of the first narrative
  block, fragment verdicts, window total.

Justification, fixed here: R3's purpose is "narrative follows the
label". A subsection head may legitimately open with a one-sentence
lead before its first full paragraph; a 3-block window tests the
head without reaching into the body. The 50/2 narrative definition
is the existing constant, reused unchanged. The 5-word fragment
floor excludes link stubs. The 100-word window total requires prose
mass, not accumulated fragments. R4 (`verify_frozen_span`,
no-second-heading) and R5 (span at least 5000 flattened characters,
at least 20 narrative blocks) still guard the frozen span, per the
JPM lessons.

### Pre-registered procedure

1. Encode R3W with synthetic tests first. The corpus must include:
   genuine label + narrative block immediately (accept, R3 parity);
   label + short lead fragment (≥5 words, 1 terminator) + narrative
   block (accept); label + two fragments + narrative block at
   position 3 (accept); three fragments totalling ≥100 words with
   no narrative block (reject — prose mass without narrative);
   narrative block at position 4 (reject — outside window); a
   fragment under 5 words before the narrative block (reject —
   link stub); digit-led narrative block (reject); narrative only
   after a `B.` label block (reject — window stops); back-index
   shape with 5- and 2-word blocks and no narrative block (reject —
   the ASML shape); narrative block inside the window but frozen
   span under 5000 chars (reject by R5). If the corpus shows R3W
   cannot separate the genuine shape from the index shape, the rule
   is **not encoded**: the PR records the documented decision with
   the failing shapes, and the fallback below runs instead. A
   documented decision not to encode is a valid outcome.
2. If encoded, re-fetch the recorded ASML and HMC filings (same
   accessions: ASML `0001628280-26-011378`, HMC
   `0001193125-26-274991`) and apply the full freeze procedure
   (flattened first, HTML second, heading-plus-label path with R3W
   third). No filer substitution; no other filing is inspected
   under this item. **Negative control: ASML must not freeze.** If
   ASML freezes under R3W, the window has failed to separate index
   from section; the rule is withdrawn, the failure is published
   with measured values, and the fallback runs. ASML's R3W measured
   values are published either way.
3. Regression gate: every previously published freeze reproduces
   exactly — survey re-runs for 20.1, 21.1, 23.2, 24.2, 26.2, 27.2,
   and 28.1 scopes with 0 mismatches, and the frozen re-evaluation
   (22.3/23.2/24.2/26.2 scopes) with 0 mismatches. R3W may change
   only ASML's and HMC's outcomes.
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
   mechanical reason under R3W (window measurements, which condition
   rejected) in its fixture. The EDGAR contact email appears in no
   committed file.
6. Eval JSON is regenerated by re-running the evaluation script,
   never hand-merged or hand-edited. Filer counts are restated from
   the outcome (15 in scope including Toyota; surveyed and UNKNOWN
   stated separately).

### Fallback (only if R3W is not encoded, or ASML freezes under it)

**Named filer, before any inspection: Sony Group Corporation
(SONY)**, as named in §28.1's fallback, still uninspected. Resolve
ticker, CIK, and form from the EDGAR submissions index only; freeze
by the established markers and existing classifiers (R3 as
registered in §28.1, no window); survey with the unchanged detector
and Toyota control; body-read and re-evaluation gates as in step 4.
No substitute filer may be chosen after inspection. If the fallback
runs, the scope becomes 16 filers including Toyota, stated with
surveyed and UNKNOWN counts separately.

Win condition: R3W separates the synthetic corpus, ASML does not
freeze under it, HMC is converted or rejected with published window
measurements, and no previously published score moves — or R3W is
documented as not safely encodable (or withdrawn on the negative
control) and the Sony fallback is attempted under the existing
rules. Tuning any R3W constant (3 blocks, 5 words, 100 words, 50/2)
after seeing ASML/HMC outcomes fails the item; the constants are
fixed above, before re-inspection.

## §29.2 — First blocker census from persisted run summaries

28.2 made every run summary durable; at protocol time none exists
yet (audit correction 1). This item produces the first blocker
census from those records as they land, and fixes the top observed
code-side blocker **only if the evidence names one**. It changes no
logging behaviour in advance of evidence.

### Pre-registered procedure

1. At build time, fetch `run-summaries.jsonl` from
   `data/track-record` through the API (read-only) and record: row
   count, run dates, and the `forward_clock_rollup.py` output over
   exactly those rows (script output quoted, never reconstructed).
   If the file still does not exist or holds zero rows, the item
   records that plainly and proceeds only when rows exist; it does
   not invent a census.
2. Classify every observed diagnostic reason in the census into
   exactly one class, with the classification recorded per reason:
   - **code-side blocker:** runner logic (not model rules) prevents
     a slot outcome the design intends; observed in at least one
     persisted run whose session is a US trading day;
   - **by-design abstention:** the diagnostics name an intended
     gate — explicitly including `zero_entry_bar_volume` for
     EURUSD=X (price-rule fallback by design) and
     `open_counting_call_blocking` while model calls are open (slot
     discipline by design);
   - **market-calendar:** weekend/holiday/stale-bar shapes explained
     by the session calendar;
   - **insufficient evidence:** observed only in non-trading-day
     runs, or too few rows to classify.
3. Fix rule: at most one blocker is fixed — the most frequent
   code-side blocker in the census. A fix must be runner-side only:
   no change to `toolkit/knn15_5d_call.py` rules, no slot-discipline
   change, no settlement change, no call-log or fold-history schema
   change, no logged-call content change. Synthetic tests first
   (no network) reproducing the blocker shape from the census row
   that evidenced it (anonymised to the diagnostic fields; no live
   data in tests). If no reason classifies as a code-side blocker,
   **no code fix is made**: the item's substance is the published
   census and classification, and that is a valid outcome.
4. Update the forward model card from script output: live log
   counts at build time, census summary (rows, dates, per-symbol
   top reasons), the classification table, and — if a fix landed —
   what it changes and what it deliberately does not. State plainly
   that no forward edge is claimed and the headline remains
   withheld below 100 settled calls. If the three 2026-12-11 model
   calls have settled by build time, their outcomes are reported
   from the log as-is; settlement logic is not touched.
5. `toolkit/knn15_5d_call.py` is not modified unless step 3's
   evidence names a blocker inside it — in which case the item
   stops at the census and records the blocker for a future
   pre-registered item, because changing model rules mid-clock
   would move `model_code_hash()` under open calls. The hash does
   not move in this round.

Win condition: a census reproduced from persisted records alone,
every observed reason classified under the rules above, and either
one evidence-named runner-side fix with synthetic tests or a
published no-fix outcome. Fixing a blocker not observed in a
persisted trading-day run, or touching model rules, slot discipline,
settlement, or schemas, fails the item.

## §29.3 — Suite speed under the live watch threshold

The single coverage run measured 1528.55s local on a slow day
(§28.3 amendment), past the 1200s watch trigger; CI quality
post-REUSE measured 1513s. A bare guard raise is excluded in
advance, as in §28.3. This item profiles where suite time goes and
takes a measured speed decision.

### Pre-registered procedure

1. Profile on the Round 28 main base, local, sequential,
   uncontended (no other builder's suite or coverage run in
   parallel during measurement windows): fast-suite wall time with
   `--durations=50`, per-test-file wall-time aggregation from the
   same run's output (script-aggregated, never typed), and one
   coverage-run wall time. Record all numbers from script output in
   a dated amendment to this protocol **before** any implementation
   commit; the amendment is its own commit.
2. Decide by the rule below, recorded in the same amendment.
3. Implement exactly the recorded decision; pin the resulting
   structure with tests; `status.json` numbers from scripts in
   every mode.

### Pre-registered decision rule

- **PARTITION** (coverage split): partition the coverage run into
  two disjoint test-file sets with coverage data combined
  (`coverage combine`), each partition a separate subprocess. All
  required: (a) single coverage run exceeds 1200s local
  uncontended in step 1 (the watch trigger); (b) each partition
  measures at or below 720s local uncontended on the base; (c)
  combined coverage equals the single-run coverage on the base —
  same total percent and same per-file rows. Under PARTITION, no
  guard value changes: each partition subprocess stays bounded by
  the existing guards, and standalone `generate_status.py`
  behaviour outside the partitioned mode is unchanged or the
  partitioned mode is the standalone behaviour with identical
  outputs, proven by (c).
- **OPTIMISE** (slowest tests): all required: (a) the top-10
  slowest tests account for at least 40% of fast-suite wall time in
  step 1; (b) each optimised test keeps its assertions and its
  coverage contribution — proven by unchanged coverage total and
  per-file rows for the touched modules, and by the full fast
  suite passing with the same test count; (c) optimisation removes
  redundant work only (shared fixture construction, repeated
  subprocess spawns, redundant I/O) — no test is skipped, xfailed,
  weakened, or deleted, and no assertion is loosened. Any test
  whose speed comes from assertion strength is left alone and the
  fact recorded.
- PARTITION and OPTIMISE may both apply if both condition sets
  hold; the amendment records each verdict separately.
- **LEAVE** only if neither condition set holds: the PR publishes
  the profile, pins the unchanged structure, and records the watch
  state. LEAVE may not raise any guard value.
- `pytest-xdist` and any other new dependency are excluded by
  name: parallelism, if any, is subprocess partitioning with
  stdlib tooling only. The outer 1800s guard, `STATUS_PART_TIMEOUT`
  (1200s), and workflow files are unchanged; any workflow need is
  handed to the parent as an exact file and diff.

Win condition: a decision taken by the rule above on recorded
measurements, implemented exactly, with coverage equality proven
where the rule requires it and no guard value raised. Adopting
PARTITION or OPTIMISE without its conditions verified on the base,
or weakening any test to gain speed, fails the item.

## Round rules

- Maximum three PRs: 29.1, 29.2, 29.3. Merge order 29.1, then 29.2,
  then 29.3, rebasing each onto the new main and diffing every file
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
  `pytest tests -q` completion is claimed. §29.3 measurements run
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

### 2026-12-13 — §29.3: suite-speed profile and decision

**Profile (step 1).** Measured on the protocol-commit tree (base
`f5a178c` + protocol `73c6d77`), local, sequential, uncontended —
no other suite or coverage run executed in parallel during the
measurement windows (load average 0.44 at the start of the fast
run). Wall times from the measuring scripts' `time.monotonic`
output; per-test and per-file times script-aggregated from the
same fast run's `--durations` output (logs `profile_293.log`,
`partition_293.log`). Conditions, stated plainly: this was again a
slow local day — the fast run measured 646.31s against §28.3's
556.52s (+16%) and the coverage run 1761.46s against §28.3's
1528.55s (+15%) on a 4-CPU machine under memory pressure from
unrelated processes (390MB of 8GB available at measurement start).
A slow-day measurement is still a measurement; the decision rule's
local thresholds are applied to these numbers as recorded.

- Fast suite (`pytest tests/ -q -m "not slow" --durations=0`):
  wall 646.31s; 2312 passed, 1 skipped, 8 deselected. Durations
  sum 635.69s across the 623 tests at or above 0.005s (6315
  durations below 0.005s hidden by pytest).
- Top-10 slowest tests: 179.71s combined = 27.81% of fast-suite
  wall time (28.27% of the durations sum). The slowest are
  `test_dossier_refresh.py` publish-path tests (26.85s, 26.71s,
  23.50s, 23.15s), `test_personas_team_eval.py::
  test_eval_summary_reproducible` (22.23s), then a band of ~11s
  tests that each re-run the full personas-team evaluation
  in-process to check one round's verdict.
- Per-file aggregation (98 of 135 test files carry durations at or
  above 0.005s): `test_dossier_refresh.py` 124.00s,
  `test_personas_team_eval.py` 44.31s,
  `test_direction_channel_26_3.py` 39.28s,
  `test_direction_models_5d_calibrated.py` 25.79s,
  `test_direction_models.py` 22.73s,
  `test_personas_team_eval_14_2.py` 22.17s,
  `test_direction_models_5d_v2.py` 21.83s; the remaining 91 files
  are each at or below 15.19s.
- Single coverage run (`coverage run -m pytest tests/ -q -m
  "not slow"`): wall 1761.46s; coverage report 1.49s; TOTAL 13488
  statements, 1080 missed, 92%. The run exceeds the 1200s watch
  trigger by 561.46s and sits 38.54s inside the 1800s outer guard
  locally.
- CI reference (API check-runs on `f5a178c`): quality job
  01:58:38Z→02:24:39Z = 1561s, success — the CI machine runs the
  whole quality job faster than this machine runs the single
  coverage run; per-gate durations inside the job are not
  separable through the API (the §28.3 method limit stands).

**PARTITION base measurement.** Two disjoint test-file partitions
balanced greedily by the per-file durations above (partition 1: 49
files, plain-durations sum 317.85s; partition 2: 86 files,
317.84s; union = all 135 test files, intersection empty), each run
as `coverage run --data-file=.coverage.pN -m pytest <files> -q -m
"not slow"`, then `coverage combine`:

- partition 1: 724.10s (851 passed, 3 deselected)
- partition 2: 1055.42s (1461 passed, 1 skipped, 5 deselected)
- combine: 0.17s; combined report TOTAL 13488 statements, 1080
  missed, 92% — every per-file row identical to the single-run
  report (script-compared, zero differing rows).

The plain-balanced split is not coverage-balanced: coverage cost
tracks executed toolkit lines and test count (1461 tests in
partition 2 against 851), not plain wall time. More decisively,
the two partition walls sum to 1779.52s — the single run's work
plus one extra collection — so no disjoint 2-partition of this
suite can put both partitions at or below 720s uncontended on
this base: both at or below 720s would require a sum at or below
1440s, 339.52s less work than the suite contains. Rebalancing
moves seconds between the partitions; it cannot remove them.

Decision: **LEAVE**, per the pre-registered rule. No guard value
changes: `STATUS_PART_TIMEOUT` stays 1200s, the outer `_run`
guard stays 1800s, and the workflow files are untouched.

Condition verification:

- PARTITION (a) holds: single coverage run 1761.46s > 1200s local
  uncontended.
- PARTITION (b) fails: partitions measure 724.10s and 1055.42s,
  both above 720s, and the sum argument above shows no 2-way
  disjoint split of this base can satisfy (b) — the condition is
  unavailable, not merely unmet by this split.
- PARTITION (c) holds: combined coverage equals the single run —
  same TOTAL (13488 / 1080 / 92%) and identical per-file rows.
  (c) without (b) does not adopt PARTITION; the rule requires all
  three.
- OPTIMISE (a) fails: top-10 slowest tests are 27.81% of
  fast-suite wall time, below the 40% threshold. Suite time is
  spread across many mid-size tests (the ~11s eval re-runs and
  the dossier publish paths), not concentrated in ten tests.
  OPTIMISE (b)/(c) are therefore not evaluated, and no test is
  touched for speed.
- LEAVE applies: neither condition set holds. The PR publishes
  this profile, pins the unchanged structure with tests, and
  records the watch state below.

**Watch state (recorded, live):** both local watch conditions
from the §28.3 amendment are tripped on this base — the single
in-qa coverage run exceeds 1200s local uncontended (1761.46s) and
its local margin to the 1800s outer guard is 38.54s, below the
120s margin condition. CI is not the binding constraint today
(quality 1561s on `f5a178c`, no post-REUSE timeout), but the local
margin is nearly exhausted: at the suite's current growth, a
slower local day crosses the 1800s outer guard. The structural
options this round's rule excluded or could not adopt — a 3-way
partition (each third ≈ 590s at today's work, inside 720s) and
removing the repeated full-eval re-runs the profile exposes
(~11s × every round's eval test) — are recorded here as
candidates for a future pre-registered item, not adopted under
this one: the §29.3 rule fixed 2 partitions and a 40% top-10
threshold before measurement, and re-deciding either after seeing
the numbers would fail the item. No guard value is raised to
force headroom.
