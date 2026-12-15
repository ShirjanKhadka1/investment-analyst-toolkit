# Round 30 protocol — pre-registered 2026-12-14

Status: PRE-REGISTERED before any Round 30 implementation, measurement,
filing inspection, or result. Amendments, if any, are dated and appended;
the original text is never rewritten.

Base: toolkit main `2b6b5961fdeff4a264f71569bf10ded83e563b5c`
(Round 29 complete: PR #123 merged `8db455b`, PR #124 merged
`47cf2ec`, PR #125 merged `2b6b596`; `status.json` 2392/2392 fast
tests, 2401 collected, 92% coverage). Builders verify check state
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

1. **The guard watch is tripped and the local margin is nearly
   gone.** §29.3 measured the single coverage run at 1761.46s local
   uncontended — 38.54s inside the 1800s outer guard — and recorded
   LEAVE because the pre-registered 2-partition condition (b) was
   arithmetically unavailable (partition sum 1779.52s > 1440s) and
   the OPTIMISE top-10 share measured 27.81% against a 40%
   threshold. On 2026-12-14 a standalone coverage subprocess ran
   ~2090s wall locally (standalone mode carries no guard; the CI
   quality job passed at 1799s). The §29.3 amendment named the two
   structural candidates this round pre-registers: a 3-way partition
   and removal of the repeated full-eval re-runs. Neither was adopted
   under §29.3 because its rule fixed 2 partitions and the 40%
   threshold before measurement; §30.1 fixes its own thresholds
   below, before any Round 30 measurement.
2. **The forward clock has one persisted row and no trading-day
   census yet.** §29.2's census covers exactly one row (run date
   2026-12-13, a Sunday session; every slot blocked by design, no
   code fix). The live log at Round 29 close: 23 calls, 16 settled,
   7 open (3 `knn15_5d` logged 2026-12-11, bar 2026-12-10, all
   open), fold-history 0/100, P(up) raw. US-trading-day persisted
   rows arrive with daily runs from 2026-12-14 onward; the three
   model calls' earliest settlements fall ~2026-12-16–18, after this
   protocol's date. §30.2 therefore censuses what exists at build
   time and says plainly what does not yet exist; settlements are
   reported from the log as-is if they have landed, never forced,
   and settlement logic is not touched.
3. **The freeze rule converts; the filers are the bottleneck.**
   §29.1's R3W converted HMC (ASML negative control holds) and HMC
   surveyed NEGATIVE — no tabular forecast — so guidance remains
   Toyota-only across 10 surveyed filers, body read 50 chunks
   (figure 4/50, combined 42/50, lexicon 43/50, direction 21/50),
   4 UNKNOWN (ASML, JNJ, JPM, XOM). Sony Group Corporation (SONY)
   was named in §28.1's fallback and again in §29.1's, and remains
   uninspected: no Sony filing has been fetched, frozen, or surveyed
   under any round. §30.3 attempts Sony under the now-established
   rules including R3W. Figure-channel work on the 50-chunk read is
   a different item type requiring its own pre-registration; it is
   recorded as a Round 31 candidate if Sony does not convert, not
   substituted mid-item.

## §30.1 — Suite-speed follow-through: 3-way partition and eval re-run removal

§29.3's profile exposed two structural facts: the suite's coverage
work (~1779s of partition-sum on that base) cannot fit two 720s
partitions but fits three (≈590s per third at that work), and a band
of ~11s tests each re-runs the full personas-team evaluation
in-process to check one round's verdict (`test_personas_team_eval.py`
44.31s per file on that base). This item measures both on the Round
29 main base and takes each decision by the rule below. A bare guard
raise is excluded in advance, as in §28.3 and §29.3.

### Pre-registered procedure

1. Profile on the Round 29 main base, local, sequential,
   uncontended (no other builder's suite or coverage run in
   parallel during measurement windows): fast-suite wall time with
   `--durations=0`, per-test-file aggregation from the same run's
   output (script-aggregated, never typed), one single coverage-run
   wall time, and the aggregate duration of the eval re-run tests
   identified in step 2. Record all numbers from script output in a
   dated amendment to this protocol **before** any implementation
   commit; the amendment is its own commit.
2. Identify the eval re-run tests by code inspection of the test
   tree (tests that invoke the full personas-team evaluation entry
   point in-process), listed by node id in the amendment. The list
   is fixed by the inspection rule — invocation of the full
   evaluation — not by duration cherry-picking.
3. Measure the 3-way partition on the base: three disjoint
   test-file sets balanced greedily by the step-1 per-file
   durations, each a separate `coverage run --data-file` subprocess,
   then `coverage combine`; record each partition wall, the combine
   wall, and the combined-vs-single comparison (TOTAL and every
   per-file row, script-compared).
4. Decide each sub-decision by the rule below, recorded in the same
   amendment. Implement exactly the recorded decisions; pin the
   resulting structure with tests; `status.json` numbers from
   scripts in every mode.

### Pre-registered decision rule

- **PARTITION3** (3-way coverage split): all required:
  (a) single coverage run exceeds 1200s local uncontended in step 1
  (the watch trigger, re-measured on this base);
  (b) each of the three partitions measures at or below **720s**
  local uncontended on the base (the same per-partition bound
  §29.3 fixed, so each partition subprocess keeps the same guard
  headroom logic);
  (c) combined coverage equals the single-run coverage on the base
  — same total percent and same per-file rows, zero differing rows
  script-compared;
  (d) the partitioned coverage path produces a `status.json`
  byte-identical to the single-run path except `generated_at`,
  proven on the base tree (the §28.3 REUSE proof standard).
  Under PARTITION3, every coverage execution in the gate and status
  paths runs partitioned (the qa tests-gate coverage run and the
  `generate_status.py` coverage half), each partition subprocess
  bounded by the existing guards; `--from-artifact` behaviour is
  unchanged. No guard value changes.
- **EVAL-DEDUP** (remove repeated full-eval re-runs): all required:
  (a) the step-2 eval re-run tests' aggregate duration in step 1 is
  at least **60s** local (materiality floor fixed here);
  (b) the replacement computes the full evaluation **once per
  pytest process** (session-scoped shared fixture or equivalent
  stdlib mechanism) and every affected test keeps its assertions
  and verdict checks byte-for-byte in substance — proven by the
  same fast-suite test count, all tests passing, and unchanged
  coverage TOTAL and per-file rows for the touched modules;
  (c) no test is skipped, xfailed, weakened, or deleted, and no
  assertion is loosened; the committed eval JSON remains
  regenerated by re-running the evaluation script, never by the
  fixture. Any test whose speed would come from assertion strength
  is left alone and the fact recorded.
- PARTITION3 and EVAL-DEDUP may both apply if both condition sets
  hold; the amendment records each verdict separately. Note the
  interaction honestly: EVAL-DEDUP reduces the work PARTITION3
  splits, so condition (b) is judged on the base measurement as
  recorded, and if both adopt, the implementation re-measures the
  adopted combination once and records it — the re-measurement
  verifies, it does not re-decide.
- **LEAVE** only if neither condition set holds: the PR publishes
  the profile and partition measurement, pins the unchanged
  structure, and records the watch state. LEAVE may not raise any
  guard value.
- `pytest-xdist` and any other new dependency are excluded by
  name: parallelism, if any, is subprocess partitioning with
  stdlib tooling only. The outer 1800s guard, `STATUS_PART_TIMEOUT`
  (1200s), and workflow files are unchanged; any workflow need is
  handed to the parent as an exact file and diff.

Win condition: each sub-decision taken by the rule above on
recorded measurements, implemented exactly, with coverage equality
and status byte-identity proven where the rule requires them and
no guard value raised. Adopting PARTITION3 or EVAL-DEDUP without
its conditions verified on the base, weakening any test to gain
speed, or re-deciding a threshold after seeing the numbers fails
the item.

## §30.2 — Trading-day blocker census and first settlements

§29.2's census proved the durability chain on one Sunday row. This
item produces the first trading-day census from persisted rows with
run dates from 2026-12-14 onward, reports the first `knn15_5d`
settlements if they have landed, and fixes the top observed
code-side blocker **only if the evidence names one**. It changes no
logging behaviour in advance of evidence.

### Pre-registered procedure

1. At build time, fetch `run-summaries.jsonl` from
   `data/track-record` through the API (read-only) and record: total
   row count, the rows with run dates on or after 2026-12-14, and
   the `forward_clock_rollup.py` / `blocker_census.py` output over
   exactly the fetched rows (script output quoted, never
   reconstructed). State plainly how many of those rows fall on US
   trading days. If no trading-day row exists yet, the item records
   that plainly and publishes the census as far as evidence goes;
   it does not invent a census.
2. Classify every observed diagnostic reason in the trading-day
   rows under the §29.2 rules, unchanged: **code-side blocker**
   (runner logic, not model rules, prevents a slot outcome the
   design intends; observed in at least one persisted US-trading-day
   run, field-provable), **by-design abstention** (explicitly
   including `zero_entry_bar_volume` for EURUSD=X and
   `open_counting_call_blocking` while model calls are open),
   **market-calendar**, **insufficient evidence** (shapes the
   persisted fields cannot separate stay insufficient evidence,
   never a guessed blocker). The classification is recorded per
   reason in the census artifact.
3. Fix rule: at most one blocker is fixed — the most frequent
   code-side blocker in the trading-day census. A fix must be
   runner-side only: no change to `toolkit/knn15_5d_call.py` rules,
   no slot-discipline change, no settlement change, no call-log or
   fold-history schema change, no logged-call content change.
   Synthetic tests first (no network) reproducing the blocker shape
   from the census row that evidenced it (anonymised to the
   diagnostic fields; no live data in tests). If no reason
   classifies as a code-side blocker, **no code fix is made**: the
   published census and classification are the item's substance,
   the valid no-fix outcome.
4. Report the forward clock from script output: live log counts at
   build time (calls logged / settled / open per rule), and — if
   any of the three 2026-12-11 `knn15_5d` calls have settled —
   their outcomes exactly as the log records them and the
   fold-history store's resulting count. Settlement logic is not
   touched; the log is read-only. If none has settled, say so with
   the expected window (~2026-12-16–18) and claim nothing.
5. Update the forward model card from script output: census
   summary (rows, dates, trading-day rows, per-symbol top reasons),
   the classification table, settlement state, and — if a fix
   landed — what it changes and what it deliberately does not.
   State plainly that no forward edge is claimed and the headline
   remains withheld below 100 settled calls. If the freshness guard
   requires it, re-render the derived track-record page via
   `scripts/check_track_record_fresh.py --write` and report the
   script's n; never touch the log.
6. `toolkit/knn15_5d_call.py` is not modified unless step 3's
   evidence names a blocker inside it — in which case the item
   stops at the census and records the blocker for a future
   pre-registered item, because changing model rules mid-clock
   would move `model_code_hash()` under open calls. The hash does
   not move in this round.

Win condition: a trading-day census reproduced from persisted
records alone with counts stated honestly (including zero, if that
is what exists), every observed reason classified under the rules
above, settlements reported exactly as logged or their absence
stated, and either one evidence-named runner-side fix with
synthetic tests or a published no-fix outcome. Fixing a blocker
not observed in a persisted trading-day run, or touching model
rules, slot discipline, settlement, or schemas, fails the item.

## §30.3 — Next guidance exhibit: Sony (SONY)

Named filer, before any inspection: **Sony Group Corporation
(SONY)**, named in §28.1's fallback and §29.1's fallback, still
uninspected. The freeze machinery now converts (R3W, §29.1); the
open question is whether a second filer carries a tabular forecast
the detector can read. Sony, a foreign private issuer filing on
Form 20-F, is the pre-named candidate. No substitute filer may be
chosen after inspection.

### Pre-registered procedure

1. Resolve ticker, CIK, and form from the EDGAR submissions index
   only. Fetch Sony's most recent annual filing (Form 20-F) from
   EDGAR; record the accession number. If no EDGAR annual filing
   can be resolved for Sony, the item records the documented
   non-attempt with the resolution evidence and stops — no
   substitute filer, no figure-channel substitution under this
   item.
2. Freeze the MD&A-equivalent section (Item 5, Operating and
   Financial Review and Prospects) by the established procedure:
   flattened classifier first, HTML structure second,
   heading-plus-label path with R3W third (R1/R2/R4/R5/R6 and the
   R3W constants 3 blocks / 5 words / 100 words / 50–2 exactly as
   registered in §29.1; nothing re-tuned for Sony). Every
   candidate's measured values are recorded. If the freeze fails,
   Sony is UNKNOWN with the complete mechanical reason published
   in its fixture (which rule rejected, with measurements) — a
   valid documented outcome. No Item 8 or financial-statements
   substitution.
3. If frozen, survey with the unchanged detector and the Toyota
   control. If the detector passes, guidance stops being
   Toyota-only for Sony: shape rules for parsing its table are
   committed first as a separate commit, and only then is the
   table parsed, with cross-checks recorded. A detector pass
   without the shape-rules commit before parsing fails the item.
   If the detector does not pass, the outcome is NEGATIVE,
   published with evidence (token counts, table shapes), and no
   shape-rules or parse commits exist.
4. Extend the body read by Sony's five chunks if frozen (50 → 55)
   and report figure, combined, lexicon, and direction reads from
   script output. Regression gate: every previously published
   freeze reproduces exactly — survey re-runs for the 20.1, 21.1,
   23.2, 24.2, 26.2, 27.2, 28.1, and 29.1 scopes with 0 mismatches,
   and the frozen re-evaluation scopes with 0 mismatches; this
   item may change only Sony's outcome.
5. Filer counts restated from the outcome: scope becomes 16 filers
   including Toyota once Sony is attempted, with surveyed and
   UNKNOWN counts stated separately. Eval JSON is regenerated by
   re-running the evaluation script, never hand-merged or
   hand-edited. The EDGAR contact email appears in no committed
   file.

Win condition: Sony attempted under the established rules with
every measurement published — converted and surveyed (POSITIVE
with shape-rules-first parsing, or NEGATIVE with evidence),
UNKNOWN with the mechanical reason, or a documented non-attempt if
no filing resolves — and no previously published score moves.
Tuning any freeze constant for Sony, substituting another filer
after inspection, or parsing a detector-passing table without the
prior shape-rules commit fails the item.

## Round rules

- Maximum three PRs: 30.1, 30.2, 30.3. Merge order 30.1, then 30.2,
  then 30.3, rebasing each onto the new main and diffing every file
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
  `pytest tests -q` completion is claimed. §30.1 measurements run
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

(Appended, dated; the original text above is never rewritten.)

### 2026-12-14 — §30.1: profile, partition measurement, and the PARTITION3 / EVAL-DEDUP decisions

Measurements below were taken on the Round 29 main base
(`2b6b5961fdeff4a264f71569bf10ded83e563b5c`), local, sequential,
uncontended: the §30.2 and §30.3 builders were paused by the
coordinator for the whole measurement window, so no other suite
or coverage run executed in parallel. It was a slow local day by
the suite's own yardstick (fast suite 762.38s against §29.3's
646.31s on the Round 28 base, +18%); every number is recorded as
measured and every verdict is taken on these numbers, not on a
faster day's. Long measurements ran as background subprocesses
with wall times recorded by script; no measurement was killed or
re-run.

**Step 1 — profile.** Fast suite
`pytest tests -q -m "not slow" --durations=0`: **762.38s** wall,
2392 passed, 1 skipped, 8 deselected (pytest-reported 761.52s).
Per-test-file aggregation was script-derived from the same run's
durations output (call/setup/teardown phases summed per file;
6529 sub-0.005s phases are hidden by pytest, so the per-file sum
is 751.06s against the 762.38s wall). Heaviest files:
`test_dossier_refresh.py` 149.29s, `test_personas_team_eval.py`
54.08s, `test_direction_channel_26_3.py` 46.76s,
`test_personas_team_eval_14_2.py` 27.12s,
`test_direction_models_5d_calibrated.py` 26.34s. Single coverage
run `coverage run -m pytest tests -q -m "not slow"`: **2078.05s**
wall, 2392 passed; report TOTAL 13492 statements, 1080 missed,
92% (report itself 1.56s). The single run exceeds the 1200s
watch trigger by 878.05s and the 1800s outer hang guard by
278.05s: at today's local speed a single in-qa coverage run
would be killed by its own guard, which is the condition §29.3's
watch was set to catch.

**Step 2 — eval re-run tests (by invocation rule).** Code
inspection for in-process invocations of the full personas-team
evaluation entry point (`scripts/evaluate_personas_team.py`
`main()`, direct or via a same-file `_run_eval` helper) finds
exactly 27 node ids:

- `tests/test_annual_mda_survey_20_1.py::test_eval_round_20_1_verdict_and_earlier_verdicts` (13.57s)
- `tests/test_annual_mda_survey_21_1.py::test_eval_round_21_1_verdict_and_earlier_verdicts` (13.71s)
- `tests/test_annual_mda_survey_23_2.py::test_eval_round_23_2_verdict_and_earlier_verdicts` (13.74s)
- `tests/test_annual_mda_survey_24_2.py::test_eval_round_24_2_verdict_and_earlier_verdicts` (13.45s)
- `tests/test_annual_mda_survey_26_2.py::test_eval_round_26_2_verdict_and_earlier_verdicts` (13.49s)
- `tests/test_annual_mda_survey_27_2.py::test_eval_round_27_2_verdict_and_earlier_verdicts` (13.56s)
- `tests/test_annual_mda_survey_28_1.py::test_eval_round_28_1_verdict_and_earlier_verdicts` (13.48s)
- `tests/test_annual_mda_survey_29_1.py::test_eval_round_29_1_verdict_and_earlier_verdicts` (13.60s)
- `tests/test_direction_channel_26_3.py::test_eval_round_26_3_verdict_and_earlier_verdicts` (13.49s)
- `tests/test_direction_channel_26_3.py::test_round_26_3_printed_strings_are_cp1252_encodable` (13.56s)
- `tests/test_forecast_table_survey_18_3.py::test_eval_round_18_3_verdict_and_earlier_verdicts` (13.44s)
- `tests/test_forecast_table_survey_19_1.py::test_eval_round_19_1_verdict_and_earlier_verdicts` (13.51s)
- `tests/test_guidance_toyota_14_3.py::test_eval_round_14_3_now_grounded_and_13_3_unchanged` (13.45s)
- `tests/test_jpm_mrm_25_2.py::test_eval_round_25_2_verdict_and_earlier_verdicts` (13.48s)
- `tests/test_mda_body_read_22_3.py::test_eval_round_22_3_verdict_and_earlier_verdicts` (14.14s)
- `tests/test_mda_figure_nonread_diagnostic_23_3.py::test_eval_round_23_3_verdict_and_earlier_verdicts` (13.48s)
- `tests/test_mda_figure_nonread_diagnostic_25_1.py::test_eval_round_25_1_verdict_and_earlier_verdicts` (13.54s)
- `tests/test_personas_team_eval.py::test_eval_exits_zero_and_writes_summary` (13.66s)
- `tests/test_personas_team_eval.py::test_eval_summary_reproducible` (26.97s — two runs)
- `tests/test_personas_team_eval.py::test_eval_exits_nonzero_when_no_agreement_rate` (13.45s)
- `tests/test_personas_team_eval_14_2.py::test_eval_reports_round_14_2_win_and_exits_zero` (13.58s)
- `tests/test_personas_team_eval_14_2.py::test_eval_14_2_changes_nothing_else` (13.54s)
- `tests/test_table_guidance_15_1.py::test_eval_round_15_1_verdict_and_earlier_verdicts` (13.75s)
- `tests/test_table_guidance_16_3.py::test_eval_round_16_3_verdict_and_earlier_verdicts` (13.65s)
- `tests/test_table_subrows_17_2.py::test_eval_round_17_2_verdict_and_earlier_verdicts` (13.55s)
- `tests/test_table_supplemental_2_18_2.py::test_eval_round_18_2_verdict_and_earlier_verdicts` (13.58s)
- `tests/test_wave2_passage_sentiment_21_2.py::test_eval_round_21_2_verdict_and_earlier_verdicts` (13.51s)

Aggregate duration of the 27: **379.93s**. Excluded by the
in-process rule: `test_direction_channel_26_3.py::test_eval_script_exits_zero_under_cp1252_stdout`
(13.82s) runs the eval script as a real subprocess by design and
is not an in-process re-run. Two of the 27 are recorded dedup
exceptions, left on their own runs under condition (c):
`test_eval_summary_reproducible` asserts that two independent
runs agree byte for byte, so a shared result would make its
assertion vacuous; `test_eval_exits_nonzero_when_no_agreement_rate`
patches `run_personas_team`, so its evaluation is a different
one. The remaining 25 are the rewired set. Inspection also
verified the rewiring is substance-preserving: `run_date` reaches
only `summary["date"]` and the printed headers in `main()`, and
no rewired test reads `summary["date"]`, mutates the summary, or
compares the whole summary (script-checked), so one computation
serves tests that previously passed different `--date` values
without changing any asserted field.

**Step 3 — 3-way partition measurement.** Three disjoint
test-file sets balanced greedily by the step-1 per-file
durations (heaviest file first, each to the currently lightest
partition; union = all 138 test files): fast-duration loads
250.36s / 250.35s / 250.35s (30 / 74 / 34 files). Coverage walls:
**P1 439.54s** (477 passed, 2 deselected), **P2 856.00s** (1213
passed, 3 deselected), **P3 805.40s** (702 passed, 1 skipped, 3
deselected); partition sum 2100.94s; `coverage combine` 0.29s.
Combined-vs-single comparison, script-compared over all 74
report rows: **0 differing rows**, TOTAL identical (13492
statements, 1080 missed, 92%). Partition test counts sum to the
single run's (2392 passed, 1 skipped, 8 deselected). The walls
diverge from the equal fast loads because coverage overhead
concentrates in the eval-heavy files: wall/fast-load inflation
is 1.76× for P1 (which holds the subprocess-heavy
`test_dossier_refresh.py`), 3.42× for P2 and 3.22× for P3
(which hold 10 and 11 files of ≥13s fast duration, mostly
full-eval re-runs). The heavy-file placement is identical under
every greedy tie-break (script-checked), so the divergence is a
property of the pre-registered fast-duration balance basis on
this base, not of a split choice.

**Decisions.**

- PARTITION3 (a) holds: single coverage run 2078.05s exceeds
  the 1200s watch trigger (and the 1800s outer guard).
- PARTITION3 (b) fails: P2 measures 856.00s and P3 805.40s,
  above the 720s per-partition bound (by 136.00s and 85.40s).
  The partition sum 2100.94s is below 3×720s = 2160s, so three
  sub-720s partitions of this base exist arithmetically — but
  not under the pre-registered balance basis: greedy balance by
  fast-suite durations equalises fast load, and coverage walls
  then diverge by file type as measured above. Re-balancing on
  coverage-measured durations after seeing these walls would
  re-decide the method post-hoc, so it is not done under §30.1.
- PARTITION3 (c) holds: combined coverage identical to the
  single-run coverage, 0 differing rows of 74, same TOTAL.
- PARTITION3 (d) is not reached: the condition set fails at
  (b), so no partitioned path is implemented and no
  byte-identity proof is owed or claimed.

  Decision: **PARTITION3 not adopted.** The single-run coverage
  structure is unchanged; the partition measurement above is
  published and pinned, and the watch state below records the
  two honest future candidates: balance by coverage-measured
  per-file durations under a new pre-registered item, and
  re-measurement after EVAL-DEDUP (which removes most of the
  eval-heavy coverage work that inflates P2/P3).

- EVAL-DEDUP (a) holds: the 27 in-process eval re-runs
  aggregate 379.93s, above the 60s materiality floor.
- EVAL-DEDUP (b) is proven during implementation: a
  session-scoped fixture in `tests/conftest.py` computes the
  full evaluation once per pytest process for the 25 rewired
  tests, and the implementation records the same fast-suite
  test count, all tests passing, and coverage TOTAL plus every
  per-file row unchanged against the step-1 single-run report
  above, script-compared.
- EVAL-DEDUP (c) holds by construction and is pinned by test:
  no test is skipped, xfailed, weakened, or deleted; every
  rewired assertion is unchanged (only the run block becomes
  the shared fixture); the two recorded exceptions and the
  subprocess test keep their own runs; the committed eval JSON
  remains regenerated by re-running the evaluation script,
  never by the fixture.

  Decision: **EVAL-DEDUP** adopted.

Interaction, recorded honestly: EVAL-DEDUP removes 24 of the 25
rewired full-eval runs per process (~325s of fast-suite work at
today's speed, and roughly three times that under coverage),
which is most of the work that pushed P2/P3 over 720s. PARTITION3
(b) is nevertheless judged on the base measurement as recorded
above, per the pre-registered rule, and is not re-decided on
post-dedup numbers. The implementation re-measures the adopted
combination once (fast wall and single coverage wall after
dedup) and records it in the implementation commit; the
re-measurement verifies, it does not re-decide.

**Watch state (recorded, live).** No guard value is raised:
`STATUS_PART_TIMEOUT` stays 1200s and the outer guard stays
1800s. After EVAL-DEDUP the single coverage run is expected back
inside the outer guard (verified by the implementation
re-measurement); the watch re-arms on the post-dedup numbers:
revisit partitioning under a new pre-registered item when the
post-dedup single coverage run exceeds 1200s local uncontended
on a normal-speed day, when its margin to the 1800s outer guard
falls below 120s, or when the CI slow-day estimate for a single
coverage run exceeds 1200s — with balance by coverage-measured
per-file durations as the recorded candidate method, since
fast-duration balance is now measured to mis-predict coverage
walls by file type.
