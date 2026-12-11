# Round 26 protocol — PRE-REGISTERED before any 26.x implementation is tuned

> DRAFT — written 2026-12-11 by the Round 26 coordinator. To be committed
> as `docs/round-26-protocol.md` on branch `round-26-protocol`. Nothing in
> this file may be tuned after the first 26.x implementation commit without
> a dated, written amendment recorded here.

Base: toolkit main at `3649e35` (PR #113 merge, Round 25 complete).
Final Round 25 state (verified via API, `status.json` on main, 2026-12-11):
**2147 collected, 2138 fast passed, 1 skipped, 8 slow, 92% coverage.**

Agents-repo base: finance-research-agents main at
`c5e73bd2e86a48a9a960cdee7bf6abb43cff7c6a` (PR #8 merge, Round 24
complete). 41 agents + 1 guide, 12 runbooks (verified via API,
2026-12-10). All 41 agents now carry the eleven structural sections.
No 26.x PR touches the agents repo; all three 26.x PRs are toolkit
PRs.

Live track-record state (verified via API, `calls-v2.jsonl` on
`data/track-record`, 2026-12-11): **20 calls, 13 settled, 7 open**
(33 records: 13 `settlement` mentions; unchanged from the 25
protocol's 20/13). The knn15_5d forward clock started at Round 21
M3; no 26.x PR touches the log or fixes the page by hand. The
fold-history store starts empty by design (22.2); no 26.x PR
backfills it.

Volatility-ledger state (last verified via API, 2026-12-10): the
`daily-volatility-ledger` workflow IS deployed and ACTIVE; the ledger
held 126 rows as of 9 Dec 2026 (66 forecasts + 60 scores). The 22.1
fix (2y fetch + last-complete-bar fallback) is merged; live
confirmation that all seven symbols now supply data comes from the
deployed workflow's subsequent runs, not from any 26.x PR. No 26.x PR
re-deploys the workflow.

## Audit corrections carried into this round (verified via API, 2026-12-11)

1. **The guard structure, corrected — §25.4 misreads the
   mechanism.** §25.4 reports "tests gate total ≈972s local
   (margin ≈228s to the 1200s guard)". That framing is wrong:
   `scripts/qa.py` `_run` gives EVERY gate's subprocess call its
   own 1200s timeout (`subprocess.run(..., timeout=1200)`), and
   `gate_tests` calls `_run` three times (plain pytest, coverage
   run, coverage report) — each with its own 1200s. `main()` has
   no global timeout, and the deployed `.github/workflows/test.yml`
   carries zero `timeout-minutes` (verified in the Round 24.1
   audit by blob SHA against the API). The 1200s guard binds
   per subprocess call, not per gate. The operative margins,
   from the §25.4 measurements, are per-call: plain pytest run
   242s local / ~174s CI slow-day (margin ~958s / ~1026s);
   coverage run 730s local / ~480s CI slow-day (margin ~470s /
   ~720s); coverage report seconds. §26.1 verifies this
   structure from the code and decides on the per-call margins.
   The "gate total vs 1200s" comparison is retired, not
   re-argued.
2. **The 40-chunk baseline is the frozen post-HTML-fix baseline.**
   Body read is 40 chunks (8 scored, 2 unknown — ASML, JPM):
   figure 4/40, combined 32/40, lexicon 34/40 (round_24_2,
   verdict "partial"). The 22.3 rates over the same 30 chunks
   are unchanged (4/30, 24/30, 26/30); the 23.2 rates over the
   same 35 unchanged (4/35, 28/35, 30/35). The 23.3 diagnostic
   runs on the 22.3 scope by design (30 chunks, 0 new) — no
   26.x PR rewrites its defaults.
3. **The 25.1 classification, and what it leaves for §26.3.**
   40-chunk classification (36 non-reading): (a) 15, (b) 1,
   (c) 17, (d) 3 window (nearest 10 / 30 / 176 tokens).
   Direction-only evidence (`round_25_1`): 16 of 17 (c) chunks
   already read via combined; the only (c) chunk that is
   combined-None is AAPL chunk 3 ("higher" ×5); 4 (c) chunks
   carry conflicting direction words (MSFT 2, AMZN 3, AMZN 5,
   GOOGL 2), so even the sign is undefined there. The 8
   combined-None chunks are AAPL 3, MSFT 3, NVDA 5, META 1,
   META 2, META 4, META 5, PG 5 — NVDA 5 (figure +1.0 vs
   lexicon 0.0) and META 2 (figure +1.0 vs lexicon −1.0) are
   component disagreements, not unread prose; the direction
   channel must never override a disagreement (§26.3).
4. **JPM's no-end-boundary proof is complete twice over and is
   NOT re-proven.** 24.2 proved no Item 7A end boundary exists
   after the true MD&A start in any representation; 25.2 tested
   the one different idea (MRM subsection as end boundary) and
   rejected it with evidence (18th of 24 TOC-listed MD&A
   subsections, part of Item 7A's own scope). Acceptance is
   documented. No 26.x PR re-proves it, substitutes Item 8, or
   freezes a span the verifier rejects.
5. **The figure rule is CLOSED.** 25.1 measured the widening
   and rejected it; `DIRECTION_WINDOW` stays 3; no
   direction-without-figure channel that scores magnitudes, no
   window widening, no direction-free percentage read. §26.3
   adds a sign-only direction column and folds it into combined
   as a third fallback — it does NOT widen the figure rule, does
   NOT score magnitudes, and does NOT re-litigate 25.1.
6. **The local agents-repo snapshot is stale and is not a git
   repo.** `~/workspace/github-repos/finance-research-agents`
   holds 19 agent files (an old snapshot); the live repo holds
   42. Any 26.x builder that needs an agent file works from a
   FRESH CLONE of the live repo and verifies every count against
   the API, never against the stale snapshot. (No 26.x PR needs
   an agent file.)
7. **The agents-repo description is still wrong** ("36 agents, 12
   runbooks ... World: 18 market-agnostic agents ..."). Correct:
   "41 agents, 12 runbooks. NEPSE: 18 agents (9-agent team + 8
   sector agents + Nepal Market Researcher). World: 23
   market-agnostic agents + a global rules team in the companion
   toolkit." The fix stays a parent browser action, not a code PR.
8. **Post-merge CI on M3 was still running at verification**
   (2026-12-11 ~04:31 NPT: 17 check-runs, 5 success, 0 failure,
   12 in progress). No 26.x branch assumes M3's post-merge CI
   outcome; the builders verify it from the API before
   relying on it.

Binding rules (Rounds 20–25 runbooks, unchanged): max 3 PRs, PRs
only, pre-register first, never touch track-record files or logged
calls, never force-push main, never touch PR #29, no new core
dependencies, no network in tests, numbers from scripts never typed,
publish failures, never claim an edge before it is proven forward,
research only, no live trading or order execution.

Cross-repo note: this protocol is committed in the TOOLKIT repo on
branch `round-26-protocol` only. All three 26.x PRs are toolkit
PRs, and each contains this protocol commit as its first commit, as
in prior rounds. Pre-registration is provable: this commit predates
every 26.x implementation commit.

Merge order: 26.1, then 26.2, then 26.3. 26.1 does NOT touch the
personas-team eval pipeline (no changes to
`scripts/evaluate_personas_team.py`,
`docs/personas-team-eval-results.json`, or model-card eval
sections), so 26.2 rebases onto 26.1's merge (M1) with README +
`status.json` the only expected conflicts. 26.2 AND 26.3 both edit
the eval pipeline, so 26.3 rebases onto 26.2's merge (M2) and its
allowed-conflict set MUST list every file both PRs edit (README,
`status.json`, eval JSON, eval script, model card) — the 25.2
rebase stopped because the runbook's allowed set omitted
`scripts/evaluate_personas_team.py` even though the runbook's own
file lists showed both PRs editing it. All three are built in
parallel in separate worktrees.

## §26.1 — Tests-gate decision, on the per-call margins (toolkit)

The decision is pre-registered here as a PROCEDURE, not an
outcome — exactly as 25.1 pre-registered the widening decision.
The builder measures, writes a dated amendment recording the
decision, and only then implements it.

Procedure:
- M1: verify the guard structure FROM THE CODE (not from any
  runbook's framing): read `scripts/qa.py` `_run` (per-call
  timeout value), `gate_tests` (how many `_run` calls, and what
  each runs), `_status_part_gate` (`STATUS_PART_TIMEOUT`),
  `main()` (any global timeout), and the deployed
  `.github/workflows/test.yml` via the API (blob SHA check
  against the local file; record whether any `timeout-minutes`
  binds the quality job). Record the structure in the
  amendment. If the code contradicts audit correction 1 above
  (e.g. a global timeout exists that the coordinator missed),
  the amendment says so and the decision is re-derived from
  the true structure — the correction, not the assumption,
  governs.
- M2: measure on the M3 base, uncontended (no parallel
  full-suite run in another worktree — see 24.1 M2 and 25.4):
  timed plain pytest (`-m "not slow"`), timed coverage run,
  timed coverage report, timed full `generate_status.py` wall;
  plus recent quality-job durations from CI via the API
  (post-split main runs M1/M2/M3 and the 25.x PR runs).
  Compute the margin of EACH subprocess call to its guard
  (plain and coverage runs to 1200s; the split readme-claim
  halves to 900s), locally and on the CI slow-day estimate.
- M3: dated protocol amendment, written BEFORE the
  implementation commit, recording the decision:
  LEAVE unless a threshold below is crossed. Thresholds
  (pre-registered): coverage run >900s local uncontended, OR
  plain run >900s local uncontended, OR CI slow-day coverage
  estimate >900s. If a threshold is crossed: RAISE the
  per-call guard 1200s → 1800s, with the margin arithmetic
  recorded. A raise is justified here because each call
  already carries its own guard — there is no shared budget to
  split, unlike 24.1; splitting the tests gate into two gates
  would change gate names only, not the guards, so SPLIT is
  NOT an option in this round. If no threshold is crossed:
  LEAVE — no guard value changes, and the amendment records
  the corrected guard analysis, the measurements, and the
  watch threshold for Round 27 (revisit when the coverage run
  exceeds 900s local uncontended or the CI slow-day estimate
  exceeds 900s).
- M4: implementation, confined to the decision. LEAVE: pinning
  tests that assert the guard structure (per-call `_run`
  timeout, `STATUS_PART_TIMEOUT`, the tests gate's three
  `_run` calls, the split readme-claim gates, no
  `timeout-minutes` in the workflow file as read from the
  repo) + the decision recorded in the protocol amendment and
  a short docs note. RAISE: the `_run` timeout change +
  updated tests + margin arithmetic. No other gate, workflow,
  or rule changes. No guard value is changed to force a merge.
- M5: full local `qa.py --offline` passes; CI green on the
  head.

Win conditions:
- The decision follows the pre-registered procedure; the
  amendment records the measurements and the decision before
  the implementation commit.
- If LEAVE, the corrected guard analysis, the measurements,
  and the watch threshold are published. If RAISE, the margin
  arithmetic is recorded and the new guard is finite,
  documented, and still a hang guard.
- Earlier verdicts intact (19.3/20.1/21.1/21.2/22.3/23.2/23.3/
  24.1/24.2/25.1/25.2/25.3 all still report — `round_26_1`
  has no eval-results section by design, as `round_24_1` had
  none; its record is the decision + the pinning tests, which
  pass in CI).

## §26.2 — New exhibit: Netflix (NFLX) MD&A (toolkit)

The figure channel's honest headroom on these 40 chunks is
exhausted (25.1). The next gain is a NEW exhibit, not a new
chunk count and not a wider rule.

Filer (named here, before any inspection of its MD&A content):
Netflix, Inc. (NFLX) — a large-cap filer with a single-segment
narrative MD&A, not yet surveyed, whose 10-K is freely available
on EDGAR. The single-segment point is the methodological
reason: one continuous MD&A narrative, not split by segment.
The choice was made before inspection; pre-registration is
provable because this commit predates every 26.x implementation
commit.

Filing: the most recent 10-K per the EDGAR submissions index,
fetched at build time (same pattern as the NVDA fixture: the
source note records EDGAR Archives, the fetch date, and "most
recent 10-K per the submissions index").

Freeze procedure (same as 24.2, pre-registered): the flattened
classifier first; if it fails, the HTML reader (provenance
method); if both fail, NFLX is UNKNOWN with the reason
recorded. No Item 8 substitution. No filer substitution after
the fact — a substitution would be outcome-tuning.

Scope (fixed):
- Freeze the NFLX MD&A span; new fixture dated at build time
  (`examples/annual-mda-nflx-2026-12-11.json` or the build
  date); record the diagnosis (start/end markers, offsets,
  which method froze it) before the freeze is used.
- Survey NFLX under the 20.1 pattern (new exhibit survey);
  outcome expected NEGATIVE, as for every other filer. The
  20.1/21.1 surveys re-run and must reproduce exactly (Toyota
  control passes in both).
- Body read: 40 → 45 chunks if NFLX contributes 5. New rates
  reported; the new `round_26_2` verdict records them.
- Frozen re-eval: the 22.3 rates over the same 30 chunks, the
  23.2 rates over the same 35, and the 24.2 rates over the
  same 40 must reproduce chunk-by-chunk; only the 5 new NFLX
  chunks are new. Any other move is a regression.
- No frozen fixture is re-written; all existing fixtures
  untouched.

Win conditions:
- Either NFLX converts (frozen span, surveyed NEGATIVE, body
  read 40 → 45 chunks, rates reported) or the acceptance is
  documented (UNKNOWN with the complete reason, no
  substitution). Either outcome is a real result.
- Eval verdict for `round_26_2` records the outcome honestly;
  earlier verdicts intact.
- No previously-published score moves. No frozen fixture is
  re-written except by the new freeze.

## §26.3 — Direction channel: hear what the prose states (toolkit)

The 25.1 evidence leaves one honest channel unbuilt: the
direction words the prose already states. This PR adds it as a
SIGN-ONLY column — no magnitude, no invented sign — and folds
it into combined as a third fallback. It does NOT widen the
figure rule (25.1 is closed) and does NOT score magnitudes.

Pre-registered rule:
- New per-chunk `direction_sign` (+1.0 / −1.0 / None) +
  `direction_words` + `direction_mixed` flag, computed from
  the figure rule's FIXED direction-word list
  (`toolkit/figure_sentiment.py` `DIRECTION_WORDS`, 12 words:
  up, rise, rose, increase, grew, higher, down, fall, fell,
  decrease, declined, lower). NO new words. Negation uses the
  16.2 machinery (`toolkit.headlines.direction_word_negated`):
  a negated direction word flips its sign, exactly as channel
  (a) does.
- Sign rule: collect every direction word in the chunk; apply
  negation per word; if all surviving signs agree → that sign;
  if they conflict → `direction_sign` None with
  `direction_mixed` True recorded, never forced; if no
  direction words → None.
- The direction column is reported as a new rate
  (`direction_read_rate`). Expected 20/40: 24 chunks carry
  direction words (4 figure chunks + 17 (c) + 3 (d)); 4 are
  mixed-sign (MSFT 2, AMZN 3, AMZN 5, GOOGL 2) → undefined;
  16 carry none. The rate is reported from the run, not typed.
- Combined extends (18.1 + direction fallback):
  `combine_scores` gains an optional third component,
  `direction_score`. The triple is combined by first combining
  (lexicon, figure) per 18.1, and ONLY if that result is None
  AND there is no component disagreement does the direction
  sign supply the score (reason `"direction_only"`). The
  direction channel NEVER overrides a component disagreement
  (NVDA 5 and META 2 stay None).
- Intended conversion (pre-registered): exactly one — AAPL
  chunk 3, None → the direction sign as computed (expected
  +1, direction "higher" ×5, pending the negation check). If
  the negation check flips it, the builder reports that
  instead of forcing +1: the frozen re-eval is the arbiter,
  and a flipped result is a finding, not a failure to hide.
  Every other combined-None chunk is expected NOT to move:
  MSFT 3, META 1, META 4, META 5, PG 5 carry no direction
  words; NVDA 5 and META 2 are disagreements.
- Expected rates (40-chunk base): figure 4/40 unchanged,
  lexicon 34/40 unchanged, direction 20/40, combined 32/40 →
  33/40. The 26.3 builder works on the 40-chunk base; after
  the rebase onto 26.2's merge the rates are re-verified over
  the 45-chunk set (direction signs computed for the 5 new
  NFLX chunks too, combined via the same rule; any combined
  move on an NFLX chunk is reported, not hidden).

Scope (fixed):
- New direction column in the body-read record
  (`toolkit/mda_body_read.py` + `toolkit/figure_sentiment.py`
  `combine_scores`); synthetic-first tests for every rule
  (single-sign positive/negative, mixed-sign → undefined,
  negated direction flips, no-direction-words → None,
  disagreement guard holds, direction-only fallback fires
  only when both components are None).
- The 23.3 diagnostic's figure-rule classification (a)–(d)
  is UNCHANGED — it classifies the figure rule, which does
  not move. The direction column is a separate addition to
  the body-read record, recorded in the `round_26_3` eval
  section.
- Frozen re-eval: figure 4/40 and lexicon 34/40 reproduce
  chunk-by-chunk; combined moves only on AAPL chunk 3; the
  22.3 rates over the same 30 and the 23.2 rates over the
  same 35 reproduce. Any other move is a regression.

Win conditions:
- Direction column implemented and tested: every rule above
  has a passing test, including the falsifier conditions
  (mixed-sign → undefined, negated direction flips,
  disagreement guard holds).
- Frozen re-eval passes: zero unintended moves, the one
  intended conversion as computed.
- Eval verdict for `round_26_3` records the outcome honestly;
  earlier verdicts intact (19.3/20.1/21.1/21.2/22.3/23.2/23.3/
  24.1/24.2/25.1/25.2/25.3 all still report).

## Deferred (recorded, not dropped)

- Track record's next mile: the fold-history store stays empty
  by design (0/100 forward rows); P(up) stays raw until the
  pre-registered switch bar is met (≥100 settled forward rows +
  calibrated-vs-raw Brier 95% CI entirely below zero). Nothing
  is built in Round 26 to advance it — the forward clock is
  ticking and the store fills only as knn15_5d calls settle.
  No backfill, ever.
- No consensus-earnings source exists in the programme. None is
  invented in Round 26.
- Guidance stays Toyota-only across 14 surveyed filers unless
  §26.2 genuinely converts NFLX (then 15). The filer set is
  NOT widened beyond the one pre-registered exhibit to chase a
  chunk count.
- Title read stays 9/30; revision history stays one quarter deep;
  the README 40-test hole is uncloseable — none of these is
  repaired by invention in Round 26.

## Amendments

### 2026-12-11 — §26.1 M3: the tests-gate decision is RAISE (decided by measurement)

M1 and M2 are complete, measured before this amendment was written.
M1: the guard structure is verified from the code (see below); audit
correction 1 is CONFIRMED — the code contradicts it nowhere — so the
decision proceeds on the per-call margins. M2: the measurements are
below, with their contention state recorded honestly.

M1 — guard structure, verified FROM THE CODE (not from any runbook's
framing):

- `scripts/qa.py` `_run`: `subprocess.run(..., timeout=1200)` at the
  M3 base — EVERY gate's subprocess call carries its own 1200s hang
  guard. (Raised to 1800s by this decision; see below.)
- `gate_tests`: exactly three `_run` calls — (1) plain
  `pytest tests/ -q -m "not slow"`, (2) `coverage run -m pytest
  tests/ -q -m "not slow"`, (3) `coverage report` (seconds-scale,
  no test run).
- `_status_part_gate`: `STATUS_PART_TIMEOUT = 900`; each split
  readme-claim gate's only subprocess is capped at 900s, below the
  outer guard by construction. (Unchanged by this decision.)
- `main()`: no global timeout — the word "timeout" does not appear
  in its source. Gates run sequentially, fail-fast; only the
  per-call `_run` guard (and the split gates' own 900s guard) can
  time a gate out. There is no shared budget to split: each call
  already carries its own guard.
- Deployed `.github/workflows/test.yml` (API, main): blob SHA
  `3496c4218a0e3163caa3ddf8fc7fa0d71c7cb801` matches the local file
  exactly; ZERO `timeout-minutes` occurrences; the quality job runs
  only `python scripts/qa.py`. No workflow timeout binds any gate.
  (Side note, not a 26.1 change: the file's header comment still
  says "NOT DEPLOYED — STAGED FILE ONLY", but the blob SHA proves
  the deployed file IS this content. Same class as the stale
  "600s readme-claim gate" comment already listed as a parent
  browser action in Round 25.)

M2 — measurements on the M3 base (worktree at M3 + protocol commit).
Logs: `~/workspace/github-repos/round-10/logs/measure_261.log`
(the first attempt's log was lost to a runtime restart that cleared
/tmp mid-measurement; all re-runs write to the workspace, as 25.4
did after the same loss) and `measure_261_genstatus_only.log`.

- Plain pytest (`-m "not slow"`): **308.72s** pytest-internal
  (wall ~310s) — 2138 passed, 1 skipped, 8 deselected.
  UNCONTENDED: load 0.63 at start; the sibling builders' runs
  started 22:59:48 / 23:00:07 UTC, after this run ended 22:57:01.
  (25.4: 242s at 2064 tests. The suite grew to 2138 tests and the
  machine runs slower this round; the number stands as measured.)
- Coverage run: **two wall measurements, both over 900s** —
  attempt 2: wall **922s** (pytest-internal 920.43s); attempt 3:
  wall **901s** (pytest-internal 899.60s). Both: 2146 passed, 1
  failed (the amendment pin, which fails until this amendment is
  written — expected), 1 skipped, 8 deselected, coverage 92%.
  Contention state: attempt 1 DISCARDED (sibling full-suite runs
  started mid-run; killed at ~20% after ~13 min). Attempt 2 was
  uncontended except a single-file sibling run in the final ~1–2
  min (bounded impact, low tens of seconds at most). Attempt 3 was
  uncontended for its first ~9 min, then a transient sibling
  process, a single-file run, and a full sibling plain run in the
  tail. The guard enforces wall time, and both walls exceed 900s;
  the threshold is therefore crossed on the measurements as
  recorded. (25.4: 730s at 2064 tests — the run grew 26% in one
  round, tracking the plain run: coverage/plain ratio 2.98–3.02,
  stable against 25.4's 3.02.)
- Coverage report: **1s** wall (both attempts), TOTAL 92%
  (13379 statements, 1079 missed).
- Full default `generate_status.py` wall: **1177s** (post-restart
  re-run, started 01:05:45 UTC, ended 01:25:22; counts 2143/2147
  in that run are NOT the final counts — the builder's test edits
  landed mid-run, so three tests were collected under mixed
  versions; the wall stands, the counts do not. Parts cross-check:
  plain ~309s + coverage ~910s + report ~1s ≈ 1220s, measured
  1177s — consistent. 25.4: 960s.)
- CI quality-job durations (Tests workflow, recent): M3 main
  3649e35 — 1088s success (post-merge CI now ALL GREEN, 12/12
  jobs — audit correction 8 resolved: it was in-progress at
  protocol verification); M2 main 5baba8b — 1473s success; M1 main
  6a6b0d4 — 1559s success (run-level "failure" was a macOS job
  cancelled at 903s by runner capacity, quality itself success —
  the known macOS-capacity pattern, counterparts passed); 25.3
  push — 1473s success; 25.2 push — 1846s success (slowest);
  25.1 push — 1017s success; 24.1 PR — 1438s success.
- CI plain-run durations, read from the quality-job logs
  (pytest's own "passed in Xs" line): slowest 217.48s (25.2-push,
  2087 passed); 193.89s (M1 main); 188.70s (25.3-push, 2138
  passed); 188.24s (M2 main); 134.99s (25.1-push). Slow/fast
  ratio 217.48/134.99 = 1.61x (24.1: 1.57x — corroborated).
- CI slow-day coverage estimate: **~650s** — slowest CI plain
  217.48s × local coverage/plain ratio 2.98 (24.1's method with
  the new numbers; 25.4's ratio gives 656s). Cross-check: the
  slowest quality job (1846s) contains two coverage runs plus
  every other gate, which bounds each coverage run well below
  900s; 24.1's estimate was ~480s. NOT crossed.
- Freshness guard: PASS. Live track-record log (data/track-record
  branch) holds 20 distinct calls / 13 settled; docs/track-record.md
  and the README badge at main both read n=13 settled — page
  matches the log. 26.1 touches no track-record file.

Margins (per call, to the guard that binds it):

- Plain run 309s → 1200s: 891s; → 1800s: 1491s.
- Coverage run 922s (worst measured) → 1200s: 278s; → 1800s:
  878s. (901s → 1200s: 299s; → 1800s: 899s.)
- Coverage report 1s → margin ~1199s / ~1799s.
- Split readme-claim halves, to their 900s guard: counts half
  ~309s → margin ~591s; coverage half ~901–922s → margin −1s to
  −22s (AT / OVER the guard LOCALLY — see the finding below).
  In CI the coverage half is ~300–650s, margin ~250–600s.
- CI slow-day coverage estimate ~650s → 1200s: ~550s; → 1800s:
  ~1150s.

Decision: RAISE. The pre-registered threshold "coverage run >900s
local uncontended" is crossed: two wall measurements, 922s and
901s. The plain run (309s) and the CI slow-day coverage estimate
(~650s) are not crossed. The per-call guard is raised 1200s →
1800s. The raise is justified here because each call already
carries its own guard — there is no shared budget to split, unlike
24.1; splitting the tests gate into two gates would change gate
names only, not the guards, so SPLIT is NOT an option. The new
guard is finite (30 minutes) and still a hang guard: a
never-returning run still fails within 30 minutes.

Finding recorded (not fixed in this round — outside the
pre-registered RAISE scope, which covers the `_run` timeout only):
the 900s split guard no longer clears the LOCAL coverage run
(24.1 measured ~720s uncontended, margin 180s; it is now
~901–922s, margin −1s to −22s). In CI the split guard still holds
with ~250–600s margin, and the CI margin is the operative one
(the guard runs in CI). Locally, `qa.py --offline` is therefore
expected to fail at the readme-claim-coverage gate with a
TimeoutExpired; that outcome is measured and reported in M5, not
hidden, and STATUS_PART_TIMEOUT is a Round 27 item — not raised
here, because the pre-registered decision covers the outer
per-call guard only and no guard value is changed to force a
merge.

Watch threshold for Round 27: revisit when the coverage run
exceeds 1200s local uncontended, when the CI slow-day coverage
estimate exceeds 900s, or when the split 900s guard is revisited
(the local coverage run is already at it).

Any amendment after the first 26.x implementation commit
must be dated, written here, and must not rewrite a pre-registered
win condition after the fact. The §26.1 M3 amendment (the tests-gate
decision, decided by measurement) is EXPECTED before the 26.1
implementation commit and is recorded here when written.
