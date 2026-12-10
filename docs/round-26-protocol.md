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

None yet. Any amendment after the first 26.x implementation commit
must be dated, written here, and must not rewrite a pre-registered
win condition after the fact. The §26.1 M3 amendment (the tests-gate
decision, decided by measurement) is EXPECTED before the 26.1
implementation commit and is recorded here when written.
