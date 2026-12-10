# Round 23 protocol — PRE-REGISTERED before any 23.x implementation is tuned

> DRAFT — written 2026-12-10 by the Round 23 coordinator. To be committed
> as `docs/round-23-protocol.md` on branch `round-23-protocol`. Nothing in
> this file may be tuned after the first 23.x implementation commit without
> a dated, written amendment recorded here.

Base: toolkit main at `248b1e1` (PR #106 merge, Round 22 complete).
Final Round 22 state (verified via API, `status.json` on main, 2026-12-10):
**1997 collected, 1988 fast passed, 1 skipped, 8 slow, 92% coverage.**

Agents-repo base: finance-research-agents main at
`85cb19e683c84c5b4790357ca55731fda90c4dcb` (daily health check,
2026-12-09). 41 agents + 1 guide, 12 runbooks (verified via API,
2026-12-10).

Live track-record state (verified via API, `calls-v2.jsonl` on
`data/track-record`, 2026-12-10): **20 calls, 13 settled, 7 open**
(13 sma50_trend, 7 mom20_sign). The knn15_5d forward clock started at
Round 21 M3; the first forward call had not landed as of 2026-12-10
~03:25 NPT and no 23.x PR touches the log or fixes the page by hand.
The fold-history store starts empty by design (22.2); no 23.x PR
backfills it.

Volatility-ledger state (verified via API, 2026-12-10): the
`daily-volatility-ledger` workflow IS deployed and ACTIVE; the ledger
holds 126 rows as of 9 Dec 2026 (66 forecasts + 60 scores). The 22.1
fix (2y fetch + last-complete-bar fallback) is merged; live
confirmation that all seven symbols now supply data comes from the
deployed workflow's subsequent runs, not from any 23.x PR. No 23.x PR
re-deploys the workflow.

## Audit corrections carried into this round (verified via API, 2026-12-10)

1. **The ten original agents DO carry Inputs/Outputs/Success metrics.**
   The Round 22 protocol deferred their retrofit to Round 23 on the
   strength of `runbooks/agent-execution-contract.md` §8 ("The ten
   original agents do not yet carry this contract's sections in their
   own files"). That note is stale: Phase 9 retrofitted
   Inputs/Outputs/Success/falsifier to the agents on 28 Oct 2026
   (e.g. commit `c9259e33`, "Phase 9: retrofit
   Inputs/Outputs/Success/falsifier to financial-analyst"), and a
   live audit of all 42 files in `agents.json` on 2026-12-10 shows
   every one of the 41 agents carries non-empty `## Inputs`,
   `## Outputs`, `## Success metrics` and `## Falsifier` sections.
   What the ten originals actually lack is the NEWER structural
   standard the later test files enforce, and any test enforcing it
   for them — see §23.1 for the exact, counted gap. The §8 note
   itself is corrected in §23.1; it is not re-quoted as current
   anywhere after this round.
2. **The agents-repo description is still wrong** ("36 agents, 12
   runbooks ... World: 18 market-agnostic agents ..."). Correct:
   "41 agents, 12 runbooks. NEPSE: 18 agents (9-agent team + 8
   sector agents + Nepal Market Researcher). World: 23
   market-agnostic agents + a global rules team in the companion
   toolkit." The fix stays a parent browser action, not a code PR.
3. **The local agents-repo snapshot is stale and is not a git repo.**
   `~/workspace/github-repos/finance-research-agents` holds 19 agent
   files (an old snapshot); the live repo holds 42. The §23.1
   builder works from a FRESH CLONE of the live repo and verifies
   every count against the API, never against the stale snapshot.

Binding rules (Rounds 20–22 runbooks, unchanged): max 3 PRs, PRs
only, pre-register first, never touch track-record files or logged
calls, never force-push main, never touch PR #29, no new core
dependencies, no network in tests, numbers from scripts never typed,
publish failures, never claim an edge before it is proven forward,
research only, no live trading or order execution.

Cross-repo note: this protocol is committed in the TOOLKIT repo on
branch `round-23-protocol` only. The toolkit branches (23.2, 23.3)
contain this protocol commit as their first commit, as in prior
rounds. The agents-repo branch (23.1) cannot contain a toolkit
commit; it cites this protocol's SHA in its PR body instead, and
the runbook records the deviation. Pre-registration is still
provable: this commit predates every 23.x implementation commit.

Merge order: 23.1, then 23.2, then 23.3. 23.1 is in a different repo
and does not move the toolkit base; 23.3 rebases onto 23.2's merge.
All three are built in parallel in separate worktrees/clones.

## §23.1 — Original-ten handoff-contract retrofit (finance-research-agents)

The ten original agents (the sixteen-agent roster at contract time
minus the six newest named in §8: fpa-analyst, data-scout,
statement-reconciler, research-orchestrator, news-sentiment-analyst,
use-case-generator) are: investment-researcher, forensic-analyst,
financial-analyst, valuation-analyst, nepal-market-researcher,
world-market-researcher, portfolio-forecast-analyst, debate-analyst,
accuracy-auditor, reality-checker.

The newer structural standard (the `REQUIRED_SECTIONS` list in
`tests/test_global_personas.py`, `tests/test_nepse_team.py` and
`tests/test_nepse_sector_agents.py` — Identity, Mission, Core rules,
Workflow, Deliverable format, Example prompt, Inputs, Outputs,
Success metrics, Falsifier, LLM flexibility — asserted as literal
`## ` substrings plus `---\nname: <slug>\n` frontmatter) is
enforced by tests for 22 of the 41 agents and for NONE of these ten.
Live audit 2026-12-10, counted per agent against that list:

- LLM flexibility missing in all 10.
- Workflow missing in 3: forensic-analyst, valuation-analyst,
  portfolio-forecast-analyst.
- Core rules missing in 2: debate-analyst, accuracy-auditor (both
  carry `## Rules` instead — same ruleset, wrong heading).
- Deliverable format missing in 2: debate-analyst, accuracy-auditor.
- Example prompt missing in 2: debate-analyst, accuracy-auditor.
- Inputs, Outputs, Success metrics, Falsifier: present and
  non-empty in all 10 (Phase 9). Identity, Mission: present in all
  10.

Scope (fixed):
- Add `## LLM flexibility` to all ten, written honestly per agent
  from that agent's own file: state whether the agent runs with any
  model, with no model (rules mode), or requires an LLM — never
  claim rules-mode works where the agent's workflow is LLM-only.
- Add the missing `## Workflow` sections to the three, the missing
  `## Deliverable format` and `## Example prompt` sections to the
  two, all written from the agent's own existing content (its
  workflow steps, its deliverable shape, its prompt patterns) —
  no invented capability.
- Rename `## Rules` to `## Core rules` in debate-analyst and
  accuracy-auditor, content preserved verbatim.
- Add `tests/test_original_agents.py` enforcing the same
  `REQUIRED_SECTIONS` + frontmatter for exactly these ten slugs.
- Correct the stale §8 scope note in
  `runbooks/agent-execution-contract.md` with a dated amendment
  recording the Phase 9 retrofit (28 Oct 2026) and this round's
  completion. No other change to the contract.
- Guardrails: no change to any agent's mission, rules or workflow
  content except the added sections and the two heading renames;
  no change to `agents.json` (still 41 agents + 1 guide), no
  change to the README roster numbers, no change to the repo
  description (parent action). No workflow-file change (the token
  lacks `workflow` scope — if one were needed it would go via the
  browser; none is expected).
- Win condition: the new test passes for all ten; the full agents
  test suite passes; CI green on the branch head.
- Expected: +~10 tests (one per slug, parametrised as in the
  existing files).

## §23.2 — PG/JPM punctuated-heading classifier fix (toolkit)

The 21.1 survey left four wave-2 filers UNKNOWN. Two of the four
are the same mechanical defect, read from the frozen fixtures
(`examples/annual-mda-{ticker}-2026-12-09.json`) on 2026-12-10:

- JPM: the start heading IS found (span 243110–243195), but the end
  marker (Item 7A heading) occurs 3× and every occurrence is
  classified `mention` with reason "followed by '.' (cross-reference
  mention)" — the real Item 7A heading is punctuated with a period,
  and the classifier treats trailing "." as a mention, never a
  heading. No end → UNKNOWN.
- PG: the start marker occurs 2×, both `mention` — one TOC (page
  number), one "followed by '.'" at span 112688–112773 — the real
  MD&A heading is punctuated with a period. No start → UNKNOWN.
- The classifier lives in `scripts/fetch_annual_mda_20_1.py` (the
  20.1 extraction, imported by the 21.1 fetcher, not rewritten).

Step 1 — diagnosis, reported BEFORE any fix is written: re-fetch
the JPM and PG filings live from EDGAR (most recent 10-K per the
submissions index, the same rule as 21.1) and inspect the flattened
text around the punctuated occurrences. Record, per filer, the exact
characters that follow the punctuation. The fix's decision rule,
pre-registered here: a punctuated occurrence counts as a heading
iff the punctuation is immediately followed by a line break and the
next non-blank line is body prose belonging to that section — not a
table-of-contents entry, cross-reference, or index label. The
builder records the inspected text for each converted filer in the
model card; the rule is applied mechanically after that, never
tuned per filer to force a conversion.

Step 2 — fix the classifier in-repo (the heading-occurrence
classification only), re-freeze JPM + PG MD&A (same filings —
verify the accession numbers match the 21.1 fixtures'
`0001628280-26-008131` (JPM) and `0000080424-26-000103` (PG);
if a different document appears, STOP and report), re-run the
21.1 survey, and extend the 22.3 body read to the two new
exhibits (40 chunks if both land).

- MSFT (20.1 UNKNOWN): the same decision rule is applied to its
  end-marker occurrence followed by '”' (span 41140–41198). Convert
  only if the rule proves it the genuine Item 7A heading; otherwise
  MSFT stays UNKNOWN with the reason recorded. MSFT is a bonus
  conversion, not a win-condition item.
- ASML stays UNKNOWN: its end marker is a 20-F marker
  ("DIRECTORS, SENIOR MANAGEMENT AND EMPLOYEES"), a different
  defect, out of scope here.
- JNJ and XOM stay UNKNOWN with their reasons unchanged (JNJ:
  start-marker wording; XOM: frozen span rejected by verification).
- Guardrails: no change to the 18.3 detector, no change to the
  figure/lexicon scorers, no change to any existing frozen fixture
  (only ADD the new JPM/PG fixtures, dated 2026-12-10), no change
  to `guidance_for_record`, no protocol amendment beyond this
  section.
- Win condition: JPM and PG surveyed (not UNKNOWN by markers);
  no previously-surveyed filer's span or verdict changes; the
  Toyota control still passes; the 21.1 survey outcome stays
  negative (expected — no "Forecast" tables; published with
  evidence, as in 21.1). The body read extends to the new exhibits
  with read rates reported per chunk.
- Expected: +~15 tests (classifier fixtures + re-freeze verification
  + survey/body-read extension).

## §23.3 — Figure-rule non-read diagnostic over the frozen body chunks (toolkit)

The 22.3 body read measured figure 4/30, combined 24/30, lexicon
26/30 over 30 chunks (6 exhibits × 5). The figure rule is the
strictest of the three and this PR answers, with evidence, why
26 of 30 chunks do not read — it does NOT change the rule.

- Scope: a diagnostic script that re-chunks the frozen MD&A
  (`examples/annual-mda-*.json`, `mda_text`) exactly as 22.3
  (chars 600–10,600, fixed 2,000-character chunks 1–5), re-runs
  the FROZEN scorers (negation-aware lexicon 16.2 + unified figure
  rule 17.1 + 20.3 spelled-out rule, channel (a) only, combined
  via 18.1), and classifies every non-reading chunk by cause:
  (a) no percentage token (20.3 matcher: number + "%" / "percent"
  / "per cent"); (b) percentage token(s) present, no direction
  word (17.1 list + "rose"); (c) direction word(s) present, no
  percentage token; (d) both present but the rule returns None,
  with the sub-cause stated (first-match is a non-figure token,
  magnitude band, range guard, or other — name it).
- Sanity gate, run first: the diagnostic must reproduce the 22.3
  reads exactly (figure 4/30, combined 24/30, lexicon 26/30, same
  four figure reads) before any classification is published. If
  it does not reproduce, STOP and report — do not classify from a
  divergent run.
- Publish the per-chunk classification in the eval results
  (`docs/personas-team-eval-results.json`, new `round_23_3`
  section) and the model card. Measurement only: NO rule change
  in this PR. A widening, if the diagnostic justifies one, is a
  Round 24 PR with its own pre-registration and a frozen re-eval
  proving no previously-published score moves except the intended
  conversions.
- Extension at rebase: after 23.2 merges, the diagnostic re-runs
  over every frozen exhibit present in the rebased tree (40 chunks
  if JPM + PG land, more if MSFT converts); counts are reported
  per run, never copied from the build-time run.
- Guardrails: no change to any scorer, no change to any frozen
  fixture, no change to the 22.3 published reads (they are the
  reproduction target, not an input to edit).
- Win condition: every non-reading chunk classified with its
  cause, counts published, reproduction gate passed.
- Expected: +~12 tests (chunk classification fixtures + reproduction
  gate).

## What this round does NOT do (carried, not dropped)

- No consensus-earnings source exists anywhere in the programme;
  none is built here (there is no free one, and a fake one would
  break the no-fake-numbers rule).
- The README 40-test hole before PR #67 is uncloseable; untouched.
- Guidance stays Toyota-only (the only remaining source is the
  earnings call, not a filing, and its transcripts are not
  public-domain text the programme can freeze). Revision history
  stays one quarter deep (the next Toyota exhibit does not exist
  until February 2027). The title read stays 9/30.
- The fold-history store stays empty by design (0/100 forward
  rows); P(up) stays raw v1.1.0 until the pre-registered bar is
  met (≥100 settled FORWARD rows + Brier CI entirely below zero).
  The knn15_5d edge stays a backtest with a live log attached
  until 100 settled calls. EURUSD=X never gets a model call (FX
  has no traded volume).
- The 600s quality guard is NOT changed (protocol-level decision —
  the 22.3 re-run passed; a timeout is a re-run, not an edit).
- The agents-repo description fix is a parent browser action.
- The remaining nine agents without an `## LLM flexibility`
  section (fpa-analyst, data-scout, statement-reconciler,
  research-orchestrator, news-sentiment-analyst, use-case-generator,
  ledger-controller, risk-stance-analyst, filings-analyst) and
  research-orchestrator's missing Falsifier are NOT in this round;
  they are the Round 24 continuation of §23.1.
- The debate and risk-stance personas are not made executable in
  the toolkit in this round: the toolkit's agent team already runs
  a debate step and a risk gate, but wiring the agents-repo
  debate-analyst / risk-stance-analyst files in as deterministic
  rules-mode personas is a design task, not a retrofit — it is a
  Round 24 candidate, with its own spec.
- PR #29 stays open and untouched. The volatility-ledger workflow
  stays as deployed (do NOT re-deploy).
