# Round 25 protocol — PRE-REGISTERED before any 25.x implementation is tuned

> DRAFT — written 2026-12-10 by the Round 25 coordinator. To be committed
> as `docs/round-25-protocol.md` on branch `round-25-protocol`. Nothing in
> this file may be tuned after the first 25.x implementation commit without
> a dated, written amendment recorded here.

Base: toolkit main at `8471475` (PR #110 merge, Round 24 complete).
Final Round 24 state (verified via API, `status.json` on main, 2026-12-10):
**2073 collected, 2064 fast passed, 1 skipped, 8 slow, 92% coverage.**

Agents-repo base: finance-research-agents main at
`c5e73bd2e86a48a9a960cdee7bf6abb43cff7c6a` (PR #8 merge, Round 24
complete). 41 agents + 1 guide, 12 runbooks (verified via API,
2026-12-10). All 41 agents now carry the eleven structural sections.

Live track-record state (verified via API, `calls-v2.jsonl` on
`data/track-record`, 2026-12-10): **20 calls, 13 settled, 7 open**
(20 `call` records, 13 `settlement` records). The knn15_5d forward
clock started at Round 21 M3; no 25.x PR touches the log or fixes the
page by hand. The fold-history store starts empty by design (22.2);
no 25.x PR backfills it.

Volatility-ledger state (last verified via API, 2026-12-10): the
`daily-volatility-ledger` workflow IS deployed and ACTIVE; the ledger
held 126 rows as of 9 Dec 2026 (66 forecasts + 60 scores). The 22.1
fix (2y fetch + last-complete-bar fallback) is merged; live
confirmation that all seven symbols now supply data comes from the
deployed workflow's subsequent runs, not from any 25.x PR. No 25.x PR
re-deploys the workflow.

## Audit corrections carried into this round (verified via API, 2026-12-10)

1. **The 24.1 split works on main.** M2 (`8471475`) post-merge CI
   finished 15 success, 0 failure, 2 macOS cancellations (3.11,
   3.12, runner capacity) — the `quality` gate passed on main
   without a re-run for the first time since M3. The 24.2 PR checks
   went 29/29 with no quality timeout. The split (two `qa.py`
   gates, one pytest run each, each under its own 900s hang guard;
   outer per-gate guard 1200s) is the settled fix; no 25.x PR
   re-litigates it. The next binding point is the tests gate itself
   (slow-day ~660s under a 1200s guard) — measured in §25.4, not
   edited in this round.
2. **The 40-chunk baseline is the frozen post-HTML-fix baseline.**
   Body read is 40 chunks (8 scored, 2 unknown — ASML, JPM):
   figure 4/40, combined 32/40, lexicon 34/40 (round_24_2,
   verdict "partial"). MSFT contributes 5 chunks (figure 0/5,
   combined 4/5, lexicon 4/5); PG contributes 5 (figure 0/5).
   The 22.3 rates over the same 30 chunks are unchanged (4/30,
   24/30, 26/30); the 23.2 rates over the same 35 unchanged
   (4/35, 28/35, 30/35). The 23.3 diagnostic runs on the 22.3
   scope by design (30 chunks, 0 new) — the 25.1 builder
   classifies the 40-chunk set with the 24.2 extension pattern,
   and does NOT rewrite the diagnostic's defaults to force 35 or
   40.
3. **JPM's no-end-boundary proof is complete and is NOT re-proven.**
   JPM's MD&A heading IS located in HTML (flat 434084–434120) but
   no Item 7A end boundary exists after the true MD&A start in
   any representation (whitespace-insensitive search finds it only
   at 239254, 397253, 397434, all before 434084). Item 7A is
   satisfied by the MARKET RISK MANAGEMENT subsection inside the
   MD&A (flat 715343). §25.2 investigates a DIFFERENT
   end-boundary idea (see below); it does not re-run the
   no-boundary proof, does not substitute Item 8 (not
   pre-registered), and does not freeze a span the verifier
   rejects.
4. **The local agents-repo snapshot is stale and is not a git repo.**
   `~/workspace/github-repos/finance-research-agents` holds 19
   agent files (an old snapshot); the live repo holds 42. Any
   25.x builder that needs an agent file works from a FRESH CLONE
   of the live repo and verifies every count against the API,
   never against the stale snapshot.
5. **The agents-repo description is still wrong** ("36 agents, 12
   runbooks ... World: 18 market-agnostic agents ..."). Correct:
   "41 agents, 12 runbooks. NEPSE: 18 agents (9-agent team + 8
   sector agents + Nepal Market Researcher). World: 23
   market-agnostic agents + a global rules team in the companion
   toolkit." The fix stays a parent browser action, not a code PR.

Binding rules (Rounds 20–24 runbooks, unchanged): max 3 PRs, PRs
only, pre-register first, never touch track-record files or logged
calls, never force-push main, never touch PR #29, no new core
dependencies, no network in tests, numbers from scripts never typed,
publish failures, never claim an edge before it is proven forward,
research only, no live trading or order execution.

Cross-repo note: this protocol is committed in the TOOLKIT repo on
branch `round-25-protocol` only. All three 25.x PRs are toolkit
PRs, and each contains this protocol commit as its first commit, as
in prior rounds. Pre-registration is provable: this commit predates
every 25.x implementation commit.

Merge order: 25.1, then 25.2, then 25.3. 25.1 and 25.2 both edit
the eval pipeline (`scripts/evaluate_personas_team.py`,
`docs/personas-team-eval-results.json`,
`docs/personas-team-model-card.md`, README, `status.json`), so
25.2 rebases onto 25.1's merge (M1) and re-runs the fast suite +
confirms the 25.1 verdict still reports; 25.3 does NOT touch the
eval pipeline (see §25.3) and rebases onto 25.2's merge (M2) with
README + `status.json` the only expected conflicts. All three are
built in parallel in separate worktrees.

## §25.1 — Figure-rule widening, against the 40-chunk baseline (toolkit)

The evidence base (23.3 diagnostic, published `round_23_3`,
over the 30-chunk 22.3 scope): 26 non-reading chunks classified
(a) 8 — no percentage token and no direction word; (b) 0 —
percentage token without any direction word; (c) 15 — direction
word(s) present, no percentage token; (d) 3 — both present but the
rule returns `None`, all three the window sub-cause (nearest
direction word 10 / 30 / 176 tokens away; `DIRECTION_WINDOW = 3`
in `toolkit/figure_sentiment.py`). The rule only counts
percentage-plus-direction pairs, so direction stated without a
figure is invisible to it by design.

Procedure (pre-registered — the widening itself is NOT
pre-decided here; it is decided by the measurements, recorded as
a dated amendment, and only then implemented):
- M1: frozen re-eval over the 40-chunk post-HTML-fix baseline,
  reproducing the published round_24_2 rates (figure 4/40,
  combined 32/40, lexicon 34/40) with zero mismatches over the
  published record. The re-eval uses the 24.2 extension pattern
  (the 23.3 diagnostic's defaults reproduce the 22.3 result
  exactly and are NOT rewritten).
- M2: re-classify every non-reading chunk in the 40-chunk set
  with the 23.3 classifier (`toolkit/
  mda_figure_nonread_diagnostic.py`, causes (a)–(d) with
  sub-causes). Record the counts per cause and per (d)
  sub-cause, with the nearest-direction distances for the
  window cases. PG's and MSFT's chunks are classified for the
  first time here.
- M3: dated protocol amendment, written BEFORE the
  implementation commit, specifying the widening EXACTLY, one
  entry per change: the rule change (e.g. window value, new
  channel for direction-without-figure), the intended
  conversions (which chunks, by ID, are expected to convert
  and to what score), and the chunks expected NOT to move.
  A direction-without-figure channel, if proposed, must state
  its scoring precisely — the current rule scores
  percentage-plus-direction pairs only, so a (c) conversion
  changes the rule's semantics and the amendment must say what
  a direction word with no figure scores and why that score is
  not invented. A window widening, if proposed, must be
  justified per near-miss distance (a window that reaches 176
  tokens is not a window — record the distance distribution
  and choose from it, never from the desired count).
- M4: implementation, confined to the figure rule and its
  tests. No other scorer, fixture, workflow, or rule changes.
- M5: frozen re-eval proving no previously-published score
  moves except the intended conversions: the 22.3 rates over
  the same 30 chunks, the 23.2 rates over the same 35, and the
  24.2 rates over the same 40 must be reproduced chunk-by-chunk
  except for the amended intended conversions, each of which
  must match its amended expectation exactly. Any other move is
  a regression and the widening is narrowed or reverted, not
  re-registered after the fact.

Win conditions:
- The frozen re-eval (M5) passes: zero unintended moves, every
  intended conversion as amended. The new `round_25_1` verdict
  records the new rates and the conversion list.
- Earlier verdicts intact (19.3/20.1/21.1/21.2/22.3/23.2/23.3/
  24.1/24.2 all still report).
- If the evidence does NOT justify a widening (M2 shows the
  (c) cases carry no scorable signal under any honest rule, or
  the window distances admit no principled value), the PR
  reports that with the evidence instead of widening anyway:
  the 40-chunk classification + the negative result, published
  as the `round_25_1` record. A documented negative result is
  a win; an unjustified widening is not.

## §25.2 — JPM's end-boundary idea, or documented acceptance (toolkit)

The proof is complete (§25 audit correction 3). The builder
investigates ONE different end-boundary idea, pre-registered
here, and freezes a span ONLY if the verifier accepts it.

Candidate idea (pre-registered): end the MD&A span at the
MARKET RISK MANAGEMENT subsection heading (flat 715343) — the
MD&A narrative proper ends where the risk-management subsection
begins. The builder first records the diagnosis, from the HTML
structure, of what that subsection IS: whether it is a sibling
section that ends the MD&A narrative, or part of Item 7A's own
scope, and how its heading maps to flattened-text offsets (the
24.2 provenance method). A span from the MD&A heading (flat
434084) to that subsection start is frozen ONLY if
`verify_frozen_span` passes for it AND the frozen span contains
no second heading AND the frozen text reads as the MD&A narrative
proper (starts with the MD&A heading, ends at the subsection
heading).

Explicitly OUT: Item 8 substitution (not pre-registered in 24.2
and not pre-registered here); re-running the no-boundary proof;
freezing a span the verifier rejects; widening the filer set or
the chunk count to compensate.

Scope (fixed):
- Diagnose the MARKET RISK MANAGEMENT subsection in HTML
  structure first; record the diagnosis before any freeze
  attempt.
- If the idea freezes: new fixture dated 2026-12-10/11, re-run
  the 20.1/21.1 surveys for JPM, re-run the body read (40 → 45
  chunks if JPM contributes 5), report the new rates. JPM's
  survey outcome is expected NEGATIVE, as for every other
  filer.
- If the idea does NOT freeze: JPM stays UNKNOWN and the PR
  documents the acceptance — the complete rejected-ideas list
  with reasons, the diagnosis, and the acceptance recorded in
  the eval record (`round_25_2` verdict "accepted-unknown" or
  equivalent, never "win") and the model card. The acceptance
  is a real result, not a failed PR.
- No-regression verification over all surveyed filers: no
  previously-surveyed filer's span changes; Toyota control
  passes; ASML/XOM/JNJ UNKNOWN reasons unchanged unless the
  HTML reader genuinely converts one (record it if it does).

Win conditions:
- Either JPM converts (frozen span, surveyed NEGATIVE, body
  read 40 → 45 chunks, rates reported) or the acceptance is
  documented with the complete evidence trail.
- Eval verdict for `round_25_2` records the outcome honestly;
  earlier verdicts intact.
- No previously-published score moves. No frozen fixture is
  re-written except by the new freeze (new fixture dated
  2026-12-10/11; all existing fixtures untouched).

## §25.3 — Debate + risk-stance personas executable in the toolkit (toolkit)

The agents side is structurally complete (all 41 agents carry
the eleven sections), but the debate-analyst and
risk-stance-analyst personas are still prose files, not
executable in the toolkit. Their agent files state "Requires an
LLM" — and that claim STAYS TRUE: an adversarial debate and
three break paths with observable triggers are judgement, not a
lookup. This PR does NOT reproduce the judgement. It implements
the MECHANICAL rules the two agents state, as deterministic
toolkit components (stdlib only, no new core dependencies),
so a debate record and a risk-stance record can be built,
checked, and gated by code.

Pre-registered executable scope (from the agent files
themselves, fresh clone + API):
- Debate record (`agents/debate-analyst.md`): Bull case and Bear
  case, each argument carrying sources + periods (an uncited
  argument loses, automatically); each side's answer to the
  other's strongest point, or the argument marked unanswered;
  the Risk Manager's veto with specific, sourced reasons (a
  vague veto is not a veto); the losing side's best argument
  preserved in the report, not deleted; the verdict never
  "buy" or "sell" — it is a thesis with a falsifier, and the
  Risk Veto verdict is publish / publish with stated limits /
  hold. Every number in the record comes from the toolkit.
- Risk-stance record (`agents/risk-stance-analyst.md`): three
  scenarios — Risky, Safe, Neutral — each in the fixed shape
  (stance and its assumptions; break path chain; sourced
  numbers or UNKNOWN labels; observable trigger; what it does
  NOT prove). A scenario with no chain is a worry, not a
  scenario; a scenario with no observable trigger is not a
  scenario (rewritten or cut); no scenario ends in a
  recommendation or a size; Nepal frictions (CGT, fees,
  circuit band, T+2) are checked where Nepal figures are
  involved; a scenario whose trigger already happened and the
  thesis survived is retired, with the resilience recorded.
- The falsifier conditions are enforced by the components:
  a debate where one side has no sourced argument, or where
  the veto rests on an unsourced number, sends the report back,
  not out.

Scope (fixed):
- New toolkit module(s) beside `toolkit/rules_mode.py`
  (which covers only the NEPSE team + five global personas);
  the debate and risk-stance components are deterministic
  record builders / validators / veto gates, with synthetic
  fixtures first for every rule and every falsifier condition.
- The agent files themselves are NOT edited (agents repo
  untouched; no "Requires an LLM" claim is rewritten — the
  components implement the mechanical rules only, and the PR
  body states that distinction plainly).
- This PR does NOT touch the personas-team eval pipeline
  (`scripts/evaluate_personas_team.py`,
  `docs/personas-team-eval-results.json`, the model card's eval
  sections). README / `status.json` counts come from the
  `generate_status.py` run at build time, as usual.

Win conditions:
- Both components implemented and tested: every mechanical
  rule above has a passing test, including the falsifier
  conditions (unsourced side → sent back; trigger-less
  scenario → cut; recommendation/size in a scenario → rejected).
- Full suite passes with zero regressions; `check_numbers`
  PASS; Ruff clean; mypy clean; CI green on the head.
- The PR body states the honest boundary: the toolkit runs the
  structure and the gates; the judgement stays LLM-side.

## §25.4 — Tests-gate measurement, no PR (coordinator)

The next binding point is the tests gate itself (slow-day ~660s
under a 1200s guard). No 25.x PR edits a guard. The coordinator
measures, after the builders' heavy work settles (parallel
full-suite runs contend — see 24.1 M2): timed plain pytest, timed
coverage pytest, timed `generate_status.py` wall, and recent
quality-job durations from CI. The measurements and the margin
to the 1200s guard are recorded in the runbook. A decision
(raise / split / leave) is a Round 26 protocol-level item unless
the measurement shows the guard is about to bind, in which case
it is recorded as the Round 26 lead with the evidence attached.
No guard value is changed in this round to force anything.

## Deferred (recorded, not dropped)

- No consensus-earnings source exists in the programme. None is
  invented in Round 25.
- The fold-history store stays empty by design (0/100 forward
  rows); P(up) stays raw until the pre-registered switch bar is
  met (≥100 settled forward rows + calibrated-vs-raw Brier
  95% CI entirely below zero).
- Guidance stays Toyota-only across 14 surveyed filers unless a
  25.x PR genuinely converts a filer (25.2 JPM only). The filer
  set is NOT widened to chase a chunk count.
- Title read stays 9/30; revision history stays one quarter deep;
  the README 40-test hole is uncloseable — none of these is
  repaired by invention in Round 25.

## Amendments

### 2026-12-10 — §25.1 M3: the figure-rule widening is NOT adopted (negative result, decided by measurement)

M1 and M2 are complete, measured before this amendment
was written. M1: the frozen re-eval over the 40-chunk
post-HTML-fix baseline reproduces the published
round_24_2 rates exactly — figure 4/40, combined 32/40,
lexicon 34/40, 0 per-chunk mismatches over all 40
published chunks, the same four figure reads. M2: the 36
non-reading chunks classify (a) 15, (b) 1, (c) 17, (d) 3,
all three (d) window (nearest direction word 10 / 30 /
176 tokens away). PG's chunks are classified for the
first time — all 5 are (a); MSFT's chunks are classified
for the first time — (a) 2, (b) 1, (c) 2.

Two candidate widenings were considered against that
evidence, and both are REJECTED — no rule change is made
in this round:

1. **Window widening — rejected.** The distance
   distribution is 10 / 30 / 176 tokens: no cluster, no
   natural break, so any threshold (10 or 30) would be
   chosen from the desired count, which §25.1 forbids.
   Worse, the nearest case is a false pairing, not a
   near-miss: NVDA chunk 2's "25%" is a tariff rate
   ("subject to a 25% tariff upon importation into the
   United States") and the "rise" 10 tokens away belongs
   to a different sentence ("The recent rise in
   high-quality open-source foundation models ..."). Widening
   the window to 10 would score a tariff rate as a +25%
   change — a wrong read, not a recovered one. SAP chunk
   5 (30 tokens) pairs outlook-table growth figures
   ("Total revenue growth 10%", "Current cloud backlog
   growth 29%") with "Toward the lower end" of a
   different range statement; SAP chunk 2 (176 tokens)
   pairs a survey statistic ("44% of organizations plan
   to invest in AI powered ERP applications") with
   "grew" describing China's economic activity. In all
   three chunks the percentage token and the direction
   word describe different things. No window value is
   adopted; `DIRECTION_WINDOW` stays 3.
2. **Direction-without-figure channel — rejected.** The
   rule scores sign × magnitude band of a percentage
   change; a direction word with no percentage has no
   magnitude, so any score (±1.0, ±0.5, first word,
   majority) is invented. Four of the 17 (c) chunks carry
   conflicting direction words — both +1 and −1 in the
   same chunk (MSFT chunk 2: increase, decrease,
   increase; AMZN chunk 3: decrease, lower, increase,
   increase; AMZN chunk 5: higher, lower; GOOGL chunk
   2: higher, lower, increase ×3) — so even the sign is
   undefined without inventing an aggregation rule. And
   16 of the 17 (c) chunks already read via the combined
   (lexicon) channel; the channel would add exactly one
   new combined read (AAPL chunk 3, "higher" ×5, no
   magnitude) — an invented score. No direction-only
   channel is added.
3. **Direction-free percentage read — rejected** (the
   third shape, for the single (b) chunk, MSFT chunk 1:
   9 percentage tokens, no direction word anywhere in
   the chunk). A percentage with no direction word has
   no sign; any sign is invented.

Decision: **no widening.** Intended conversions: none.
Chunks expected NOT to move: all 40 — the M5 frozen
re-eval must reproduce the 22.3 rates over the same 30
chunks, the 23.2 rates over the same 35, and the 24.2
rates over the same 40, chunk-by-chunk, with zero
mismatches. The round_25_1 record publishes the
40-chunk classification and this negative result. A
documented negative result is a win per the §25.1 win
conditions; an unjustified widening is not.

Any further amendment after the first 25.x implementation
commit must be dated, written here, and must not rewrite
a pre-registered win condition after the fact.
