# Round 31 protocol — pre-registered 2026-12-15

Status: PRE-REGISTERED before any Round 31 implementation, measurement,
filing inspection, or result. Amendments, if any, are dated and appended;
the original text is never rewritten.

Base: toolkit main `b8499c4c35e9d4586093a2216716c3a219dcd6da`
(Round 30 complete: PR #126 merged `865f433`, PR #127 merged
`90a7b0e`, PR #128 merged `b8499c4`; `status.json` 2438/2438 fast
tests, 2447 collected, 92% coverage; API-verified 2026-12-15).
Builders verify check state through the API, never from a PR page
timer.

Mandate: a proper research investment ecosystem — finance analyst
agents, investment analyst agents, all top notch — built under the
unchanged honesty gates: research only, no live trading or execution,
no brokerage orders, no algorithmic/RL auto-trading, no Pelosi/13F
copying, no edge claimed before forward proof, failures and negative
results published, numbers from scripts and never typed, no network in
tests, no new core dependencies, PRs only, and no touching
track-record files or logged calls. The EDGAR contact email appears
in no committed file. NEPSE and world-market statements stay separate.

Round 31 carries four items: §31.1 (the user-approved
dossier-refresh fix, decided 2026-12-14), §31.2 (first settlements
and fold-history start), §31.3 (the pre-registered split-label
freeze rule), and §31.4 (the coverage-watch measurement, with
partition work only if the watch has tripped). Merge order:
31.1, 31.2, 31.3, 31.4.

## Audit corrections recorded before implementation

1. **The dossier-refresh step fails runs it has already
   published.** Scheduled run 49261428585 and manual run
   49333640122 (2026-12-14) both published successfully to
   `data/dossier-refresh` (manual run commit `06051f7`) and then
   failed at the refresh step: `dossier_eval` exit 0 verdict
   "win", `personas_eval` exit 1 verdict "no edge", reason
   "personas team eval exit 1 (no edge)", then "published: Weekly
   dossier refresh: 2026-12-11" followed by exit 1. The user
   decided on 2026-12-14: "Fix it in Round 31 — a no-edge verdict
   should publish and pass, not fail the refresh." The mechanism
   is visible in `scripts/dossier_refresh.py` as it stands:
   `run_refresh` sets `win = dossier_code == 0 and
   personas_code == 0` and records any non-zero eval exit as
   action `failed`; `main` maps `failed` to exit 1 after
   publishing. Both eval scripts return 0 for WIN and 1 for
   NO EDGE (`evaluate_dossier.py`, `evaluate_personas_team.py`),
   so the refresh currently treats a legitimate NO EDGE verdict
   — a measurement result — as a refresh failure. §31.1
   pre-registers the verdict-vs-fault distinction before any
   implementation.
2. **The three model calls have not settled yet, and the
   persisted diary is unchanged since §30.2.** API fetch
   2026-12-15 (data tip
   `2321365e32a50f2e26028ca1e517a7f0697f9611`, the same tip §30.2
   fetched): `run-summaries.jsonl` holds 2 rows (2026-12-13
   Sunday, 2026-12-14 Monday), `calls-v2.jsonl` holds 23 calls /
   16 settlements / 7 open. The three 2026-12-11 `knn15_5d`
   calls (SPY `c9ea78db`, AAPL `3b75a018`, VT `58c1b093`, bar
   2026-12-10, 5-day horizon) reach their horizon
   ~2026-12-16–18, after this protocol's date. §31.2 therefore
   censuses persisted rows as-is at build time, extends the
   blocker census over the settlement window, and is designed so
   settlements landing mid-round are reported from the log as-is
   under a single pre-registered re-fetch rule — never forced,
   and settlement logic untouched.
3. **Sony measured a third freeze shape, and the join alone
   cannot convert it.** §30.3 recorded Sony UNKNOWN, rejected by
   R2, R3W and R6: the block after the Item 6 candidate (block
   1634) is a bare `A.` (block 1635, 2 chars), the label text
   "Directors and Senior Management" sits in block 1636, and the
   R3W window (blocks 1636–1638: 4 / 59 / 3 words, total 66)
   fails all three conditions; R6 fails independently
   (contents fragment `txa28719_20` against an id-less candidate
   block). A split-label join fixes R2's measurement and shifts
   the R3W window by one block, but it does not touch R6.
   §31.3 pre-registers the join with R1 and R6 unchanged, so a
   Sony conversion is not promised: the item's success is a
   safely-encoded join proven on a synthetic corpus plus Sony
   re-measured under it, with the outcome — converted or still
   UNKNOWN with its new measured reason — published either way.
   Tuning R6 after seeing Sony's fragment would be post-hoc and
   is excluded in advance; where the fragment target sits is
   recorded as a diagnostic only.
4. **The coverage watch re-armed on post-dedup numbers.**
   §30.1 adopted EVAL-DEDUP and measured the single coverage run
   at 1062.59s local (737.41s inside the 1800s outer guard,
   below the 1200s trigger), with PARTITION3 not adopted because
   the fast-duration greedy balance produced two partitions
   above 720s (856.00s / 805.40s) although the partition sum
   (2100.94s) fits three sub-720s parts in work terms. The watch
   re-arms: revisit if a single coverage run again exceeds
   1200s local uncontended or its margin to the outer guard
   falls below 120s. §31.4 measures first and does partition
   work only if the watch has tripped; the coverage-measured
   balance rule is fixed below before measurement, so a tripped
   watch needs no new protocol. No guard value is raised in any
   branch of this item.

## §31.1 — Dossier-refresh verdict-vs-fault fix (user-approved)

The refresh step must record the personas-eval verdict (including
no-edge) in its published output and exit 0 when the refresh and
publish succeeded; a genuine eval crash must still fail loudly.
The eval scripts' own exit-code semantics for standalone use are
unchanged by this item: run directly, each eval still exits 1 on
NO EDGE. The distinction lives at the refresh level, which
consumes verdicts and must not inherit eval exit codes as its
own success test.

### Pre-registered verdict-vs-fault distinction

An eval run is classified from three observables: its exit code,
its parsed VERDICT line, and its output file.

- **Verdict** (a measurement result, recorded and published):
  the output contains a VERDICT line parsing to `win` or
  `no edge`; the output JSON file the eval was asked to write
  exists and parses as JSON; and the exit code is consistent
  with the verdict under the evals' standing semantics
  (exit 0 with `win`, exit 1 with `no edge`).
- **Fault** (the eval did not produce a measurement): anything
  else — no VERDICT line, an unparseable verdict, a missing or
  unparseable output file, an exit code inconsistent with the
  verdict (including any exit code ≥ 2), or a crash traceback
  without a verdict. A fault is named with its measured detail
  (exit code, verdict parse, output-file state).

### Pre-registered refresh semantics

1. `run_refresh` records `recorded` when the recordings were
   recorded (or re-recorded) and **both** evals produced
   verdicts — win or no-edge each. The summary reason names
   both verdicts. The summary records each eval's exit code,
   verdict, and classification (`verdict` / `fault`).
2. `run_refresh` records `failed` when either eval faults, or
   on the existing fetch-failure paths (unchanged). On an eval
   fault, the faulting eval's output file from this run is not
   left in the dated directory as if it were a fresh result:
   if the file is missing or unparseable it stays absent; if a
   partial or inconsistent file was written, it is removed and
   the removal is recorded in the summary reason. The summary
   (recording the fault) is still written and published — the
   failure is recorded, not hidden — but no stale or partial
   eval result is silently published as current.
3. `main` exits 0 when the action is `recorded` or `no-op`
   (publish proceeds as today), 1 when `failed`, 2 when refused
   (unchanged). Publishing still happens for a `failed` summary,
   exactly as today, so the fault reaches the data branch.
4. The no-op path is unchanged: a previous `recorded` summary
   with identical fingerprints no-ops, including when its
   recorded verdicts are no-edge.
5. The existing test `test_eval_failure_is_published_with_reason`
   drives a broken AAPL recording (emptied `edgar_facts`). Its
   scenario is re-measured under the distinction above: if the
   broken recording yields a NO EDGE verdict with a parseable
   output file, it is a verdict case under this protocol and
   the test is re-pointed — the verdict case asserts `recorded`
   with the no-edge verdict in the summary and `main` exit 0,
   and a separate fault case (an eval that crashes: no verdict
   line, or a missing/unparseable output) asserts `failed`,
   `main` exit 1, and no eval-results file left as a fresh
   result. Whichever way the broken recording measures, the
   classification rule — not the old test's expectation —
   governs, and the measured outcome is recorded in the build
   log. No test is weakened to pass: the fault case must fail
   the refresh exactly as the old test required.
6. New tests pin, at minimum: the classifier's verdict cases
   (win/0, no-edge/1, each with parseable output); its fault
   cases (no verdict line; verdict with missing output;
   verdict with unparseable output; exit 2 with a verdict line;
   exit 0 with `no edge`; exit 1 with `win`); the refresh-level
   no-edge path (recorded, verdict in summary, `main` exit 0,
   publish carries the verdict); the refresh-level fault path
   (failed, `main` exit 1, fault named, no stale eval file);
   and the standalone eval exit semantics unchanged (each eval
   still exits 1 on NO EDGE when run directly — pinned by the
   existing eval tests, which must not be edited to weaken
   this).
7. The workflow file `dossier-refresh-weekly.yml` needs no
   change: it runs the refresh step and reads its exit code,
   which is the semantics this item fixes. If inspection shows
   the workflow itself treats a verdict as a failure by some
   other route, that is recorded as a finding and fixed only
   within this item's stated semantics.

## §31.2 — First settlements and fold-history start: census over the settlement window

### Pre-registered procedure

1. Fetch from `data/track-record` via the API at build time:
   `run-summaries.jsonl`, `calls-v2.jsonl`, and
   `fold-history.jsonl`. Record the fetch instant (UTC), the
   data-branch tip SHA, and each file's blob SHA in the build
   log and the census output's provenance. The log, the
   summaries, and the data branch are read-only throughout;
   nothing in this item writes to them.
2. Run `scripts/blocker_census.py` over exactly the fetched
   run-summary rows and publish the output as
   `docs/blocker-census-31-2.json`. A script re-run over the
   fetched rows must byte-match the committed JSON. The census
   extends §30.2's over the settlement window: every persisted
   row since the §30.2 fetch (2026-12-14T13:33:12Z, tip
   `2321365e`) is included, and the classification and fix rule
   are §29.2's, unchanged — a code-side blocker observed on a
   US trading day names at most one fix candidate; every slot
   blocked by design is the valid no-fix outcome.
3. Report the forward clock from the fetched log as-is, by
   script: calls logged / settled / open; the three
   2026-12-11 `knn15_5d` calls' state (open, or settled with
   each settled outcome — hit/miss and realised return —
   taken from the settlement rows, never recomputed); fold-
   history row count (n/100); P(up) calibration state as
   recorded. If none of the three has settled at fetch time,
   the item records that plainly, with the expected settlement
   window (~2026-12-16–18) restated from the horizon rule.
4. **Single re-fetch rule:** if settlements land after the
   build-time fetch but before this item's final status
   regeneration, re-fetch once, re-run the census and the
   forward-clock report over the new rows, and publish the
   re-fetched census (its provenance names the re-fetch). The
   item never re-fetches more than once, never waits for a
   settlement, and never settles a call itself. Whichever
   fetch the committed census names, a re-run over exactly
   those rows byte-matches it.
5. Freshness: run `scripts/check_track_record_fresh.py`; if
   the guard requires a re-render (settlements moved n), run
   it with `--write` — the only permitted track-record-adjacent
   write, to the derived page only. The log is never touched,
   no call is edited, `toolkit/knn15_5d_call.py` is not
   modified (its `model_code_hash()` must not move), and no
   edge is claimed: the headline stays withheld below 100
   settled calls whatever the three outcomes are.
6. Update `docs/direction-models-5d-forward-model-card.md`
   with the census and forward-clock state from script output,
   and pin the census with tests in the §30.2 style: census
   reproducibility over the fetched rows (fixtures committed
   from the fetch, no network in tests), classification of
   every observed reason, the synthetic negative control (a
   field-provable trading-day shape names a fix), forward-clock
   counts matching the fetched log, and the no-fix / fix
   decision following the §29.2 rule from the census output.

## §31.3 — Split-label freeze rule (join before R2/R3W), aimed at Sony

### Pre-registered rule J (split-label join)

Rule J applies only on the heading-plus-subsection-label path,
and only when the block immediately after the candidate heading
block — the block R2 measures — is a **bare label**: its text
matches `^[A-Z]\.$` exactly (one capital letter and a period,
nothing else). When it applies:

1. The **joined label text** is the bare label, one space, and
   the following block's text. R2 is measured on the joined
   text with every §28.1 constant unchanged: the text must
   match `^A\.\s+\S` (only an `A.` join can pass R2, exactly
   as only `A.` passes today), be at most 160 characters
   (joined length, including the joining space), and carry no
   period after the label's own period (counted on the joined
   text from position 2, as today).
2. The join **consumes two blocks** (the bare label and the
   following block). The R3W window is the blocks after the
   consumed pair, measured with every §29.1 constant unchanged
   (window up to 3 blocks; stoppers at heading-candidate /
   marker / label-shaped blocks; fragment minimum 5 words;
   narrative block ≥ 50 words and ≥ 2 terminators; window
   total ≥ 100 words; conditions (i)–(iii) as registered).
3. R1 and R6 are measured exactly as today, on the candidate
   heading block. R4 (frozen-span verification) and R5 (span
   constants: ≥ 5000 chars, ≥ 20 narrative blocks) are
   unchanged. No constant is re-tuned; the join changes only
   which text R2 reads and where the R3W window starts.
4. A bare label with no following block (document end) cannot
   join: R2 fails as it does today, recorded as such. A bare
   `B.`–`Z.` label joins for measurement recording but R2
   fails on the `A.`-only condition, exactly as a non-bare
   `B.` label fails today. A non-bare label block never joins:
   every previously measured candidate's R1/R2/R3W/R6 record
   is byte-identical under rule J (regression-gated below).

### Pre-registered safety gate (synthetic corpus, tests first)

Rule J is adopted only if a synthetic corpus, written as tests
before the Sony re-inspection, discriminates as follows:

- (a) **Genuine split-label section:** heading + bare `A.` +
  label text (≤ 160 joined chars, no later period) + narrative
  (≥ 50 words, ≥ 2 terminators) within the window → R1/R2/R3W
  pass (R6 vacuous or satisfied by construction).
- (b) **Split-label index shape:** heading + bare `A.` + a
  short index entry + further short entries, with a `B.` label
  block as stopper → rejected (R3W fails).
- (c) **Period in the joined text:** bare `A.` + label text
  containing a period after position 2 → R2 rejects.
- (d) **Over-long join:** joined text > 160 characters → R2
  rejects.
- (e) **Bare label at document end:** no following block → R2
  rejects, no crash.
- (f) **Non-bare regression:** the §28.1/§29.1 synthetic cases
  and every prior scope's recorded measurements reproduce
  unchanged (regression gate: 0 mismatches across all prior
  survey scopes and frozen scopes, as in §30.3).
- (g) **ASML control:** ASML's measured label window, replayed
  under rule J from its recorded blocks, remains rejected.
- (h) **Sony recorded-window control:** Sony's recorded blocks
  1634–1638 under rule J: R2 passes on the joined text
  "A. Directors and Senior Management"; the R3W window starts
  at block 1637. The window's outcome depends on blocks 1639+,
  which the §30.3 fixture did not record — the control pins
  R2 and the window start, not the window outcome.

**Decision rule:** if (a) accepts and (b)–(g) reject or hold
unchanged, rule J is adopted and Sony is re-attempted live
under it (same EDGAR-only resolution procedure as §30.3; the
accession is recorded as resolved, expected
`0001193125-26-274893`). Sony's outcome is published either
way: frozen and surveyed if R1/R2/R3W/R6 and R4/R5 all pass;
otherwise UNKNOWN with the new `rejected_by` and full
measurements. During the re-inspection, where the contents
fragment `txa28719_20`'s target sits (block index and id) is
recorded as a diagnostic only — R6 is not modified this round.
If the corpus cannot discriminate safely (any of (b)–(g)
accepts, or (a) cannot be made to accept without moving a
constant), rule J is **not** adopted, Sony is not
re-inspected, and the item falls back to figure-channel work
on the 50-chunk read (currently 4/50): diagnose the
figure-nonread chunks by cause with the existing diagnostic
machinery (`toolkit/mda_figure_nonread_diagnostic.py`), fix
the largest mechanical cause class that a pre-registered
constant-preserving change can reach, re-measure the 50-chunk
read by script, and publish the before/after counts with the
regression gate at 0 mismatches. The fallback decision is
taken by this rule, not post-hoc.

Whichever branch runs: the eval JSON is regenerated by
re-running `scripts/evaluate_personas_team.py` (never
hand-edited), filer counts are restated from script output,
guidance is claimed only for filers the detector actually
reads, and the EDGAR contact email appears in no committed
file (grep-verified over the branch diff).

## §31.4 — Coverage watch: measure first, partition only if tripped

### Pre-registered measurement

1. On the protocol-commit tree, local, sequential,
   uncontended (sibling builders hold all suite and coverage
   runs during the measurement window): one single coverage
   run by the §30.1 method (the coverage pytest run plus
   report, as `scripts/generate_status.py` runs it), wall
   time recorded by script. The day's local speed is recorded
   plainly, as in §30.1.
2. **Trigger:** the watch has tripped iff the single coverage
   run exceeds 1200s local uncontended, or its margin to the
   1800s outer guard is below 120s (run time above 1680s).
   The 1200s condition subsumes the margin condition; both are
   recorded.

### Pre-registered decision rule

- **Not tripped:** no partition work. The item publishes the
  measurement, pins the watch state in tests (guard values
  unchanged: `STATUS_PART_TIMEOUT` 1200s, outer guard 1800s;
  single-run structure unchanged), updates the §30.1 watch
  comment in `scripts/qa.py` with the new measurement, and
  closes as a measurement-only item. The watch re-arms on the
  new number.
- **Tripped:** coverage-measured 3-way partition balance,
  with the balance rule fixed here: per-file **coverage**
  durations from this round's measurement (per-file
  aggregation of the coverage run), greedy assignment to the
  currently-lightest partition (ties broken by file path
  order, recorded), three partitions. Adoption conditions,
  fixed here and mirroring §30.1's PARTITION3 conditions with
  the balance input changed: (a) the trigger holds; (b) every
  partition's coverage run ≤ 720s; (c) combined coverage
  report identical to the single run's (0 differing rows,
  same TOTAL); (d) the partition sum ≤ 2160s. All four hold →
  adopt the 3-way structure in `scripts/generate_status.py`
  (and `scripts/qa.py` if it drives the same run), guard
  values unchanged, workflow files untouched. Any condition
  fails → not adopted, measurements published, no post-hoc
  re-balancing (a different balance rule would be a future
  pre-registration). Tests pin the measurements, the balance
  arithmetic, the verdict, and — if adopted — combined-vs-
  single identity on synthetic coverage data.

## Round rules

- Branches: `round-31-protocol` (this protocol, committed
  before any implementation, measurement, or filing
  inspection), then `round-31-1-dossier-refresh`,
  `round-31-2-settlements-census`, `round-31-3-split-label`,
  `round-31-4-coverage-watch`. Each item branch starts from
  the protocol commit; implementation commits follow it.
- Numbers from scripts only: every count, timing, and verdict
  in a PR body or handoff comes from a script run (full
  `scripts/generate_status.py` runs for status), never typed.
- Fast suite green locally on every item branch before push;
  pushes via the Git Database API helpers with SHA assertions;
  push CI verified via the API. A cancelled
  `test (macos-latest, 3.12)` leg from hosted-runner capacity
  (no steps recorded) is not a test failure and is reported as
  such; any genuine test failure stops that item.
- No PRs are created and nothing is merged by the builders;
  the parent creates PRs and merges via the browser, in the
  order 31.1, 31.2, 31.3, 31.4, rebasing between merges
  (expected conflicts: `README.md` + `status.json` only, plus
  the eval JSON on 31.3 if it conflicts — regenerated by
  script, never hand-merged).
- Research only; no live trading/execution; no new core
  dependencies; no network in tests; no workflow edits except
  as §31.1 step 7 records; track-record files and logged
  calls never edited.

## Amendments

(Append dated amendments below. The original text above is
never rewritten.)
