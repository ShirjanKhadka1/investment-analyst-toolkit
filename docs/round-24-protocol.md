# Round 24 protocol — PRE-REGISTERED before any 24.x implementation is tuned

> DRAFT — written 2026-12-10 by the Round 24 coordinator. To be committed
> as `docs/round-24-protocol.md` on branch `round-24-protocol`. Nothing in
> this file may be tuned after the first 24.x implementation commit without
> a dated, written amendment recorded here.

Base: toolkit main at `868caf5` (PR #108 merge, Round 23 complete).
Final Round 23 state (verified via API, `status.json` on main, 2026-12-10):
**2034 collected, 2025 fast passed, 1 skipped, 8 slow, 92% coverage.**

Agents-repo base: finance-research-agents main at
`d4d016970c8e7efe86d9f79d827213150e6c89ec` (PR #7 merge, Round 23
complete). 41 agents + 1 guide, 12 runbooks (verified via API,
2026-12-10).

Live track-record state (last verified via API, `calls-v2.jsonl` on
`data/track-record`, 2026-12-10): **20 calls, 13 settled, 7 open**
(13 sma50_trend, 7 mom20_sign). The knn15_5d forward clock started at
Round 21 M3; no 24.x PR touches the log or fixes the page by hand.
The fold-history store starts empty by design (22.2); no 24.x PR
backfills it.

Volatility-ledger state (verified via API, 2026-12-10): the
`daily-volatility-ledger` workflow IS deployed and ACTIVE; the ledger
holds 126 rows as of 9 Dec 2026 (66 forecasts + 60 scores). The 22.1
fix (2y fetch + last-complete-bar fallback) is merged; live
confirmation that all seven symbols now supply data comes from the
deployed workflow's subsequent runs, not from any 24.x PR. No 24.x PR
re-deploys the workflow.

## Audit corrections carried into this round (verified via API, 2026-12-10)

1. **The 600s quality guard fails on main itself — systematic
   marginality, not a flake.** M3 (`248b1e1`) post-merge CI finished
   16/17 with `quality` the only failure; 23.2 and 23.3 both hit the
   same gate on their heads (12/13 each) and passed only on re-run.
   The M2 (`868caf5`) post-merge run was still in progress at Round 23
   close with 0 failures so far — the guard's fate on M2 is NOT yet
   known and the §24.1 builder records it before deciding. The
   binding constraint is `scripts/qa_readme.py` `run()`
   (`timeout=600`) around `generate_status.py`, which runs the suite
   twice (plain + under coverage, slow tests excluded). The outer
   layer is `scripts/qa.py` `_run()` (`timeout=900` per gate). The
   deployed `.github/workflows/test.yml` quality job carries NO
   `timeout-minutes` (verified in the staged file — the builder
   verifies the deployed file on main via the API before deciding);
   it runs `python scripts/qa.py` only. Both timeout layers are
   scripts, pushable via the API — no workflow-file change is in
   scope for this round. The guard is NOT changed to force a merge;
   §24.1 decides with evidence, pre-registered below.
2. **The 23.3 diagnostic runs on the 22.3 scope by design.** Its
   re-run over the rebased tree covered 30 chunks with 0 new, not
   the 35 the Round 23 runbook expected — `run_mda_body_read` is
   called with the 22.3 defaults (docstring: defaults "reproduce
   the published 22.3 result exactly"); the 23.2 scope is passed
   only by the 23.2 extension, so PG is not in scope. The 23.3
   tests themselves assert `n_chunks == 30` and
   `gate["n_new_chunks"] == 0`. This is tested behaviour, not a
   failure — no 24.x PR "fixes" it to 35 during a rebase.
3. **The agents-repo description is still wrong** ("36 agents, 12
   runbooks ... World: 18 market-agnostic agents ..."). Correct:
   "41 agents, 12 runbooks. NEPSE: 18 agents (9-agent team + 8
   sector agents + Nepal Market Researcher). World: 23
   market-agnostic agents + a global rules team in the companion
   toolkit." The fix stays a parent browser action, not a code PR.
4. **The local agents-repo snapshot is stale and is not a git repo.**
   `~/workspace/github-repos/finance-research-agents` holds 19 agent
   files (an old snapshot); the live repo holds 42. The §24.3
   builder works from a FRESH CLONE of the live repo and verifies
   every count against the API, never against the stale snapshot.

Binding rules (Rounds 20–23 runbooks, unchanged): max 3 PRs, PRs
only, pre-register first, never touch track-record files or logged
calls, never force-push main, never touch PR #29, no new core
dependencies, no network in tests, numbers from scripts never typed,
publish failures, never claim an edge before it is proven forward,
research only, no live trading or order execution.

Cross-repo note: this protocol is committed in the TOOLKIT repo on
branch `round-24-protocol` only. The toolkit branches (24.1, 24.2)
contain this protocol commit as their first commit, as in prior
rounds. The agents-repo branch (24.3) cannot contain a toolkit
commit; it cites this protocol's SHA in its PR body instead, and
the runbook records the deviation. Pre-registration is still
provable: this commit predates every 24.x implementation commit.

Merge order: 24.1, then 24.2, then 24.3. 24.1 merges first so the
guard fix is in place before 24.2's CI runs (24.2's head would
otherwise hit the same 600s timeout). 24.3 is in a different repo
and does not move the toolkit base; it can merge any time after
24.1 but is sequenced last by convention. All three are built in
parallel in separate worktrees/clones.

## §24.1 — Quality-guard decision: raise or split, with evidence (toolkit)

The guard in question: `scripts/qa_readme.py` `run()`
(`timeout=600`, comment: "600s hang guard. generate_status.py runs
the suite twice (plain + under coverage) ... the Round E raise to
1500s is reverted, not raised") around `generate_status.py`, inside
the `readme-claim` gate — the LAST gate in `scripts/qa.py`'s GATES
list. Outer layer: `scripts/qa.py` `_run()` (`timeout=900` per
gate; comment notes the Round E raise to 1800s is reverted).

Measurement (recorded BEFORE any change, on the M2 base, timed
with the wall clock, numbers from the runs themselves):
- M1: timed `python scripts/generate_status.py` wall time on M2.
- M2: timed plain `pytest tests/ -m "not slow"` wall time and timed
  coverage `pytest` wall time separately (the two runs
  `generate_status.py` performs).
- M3: the M2 post-merge `quality` job outcome (in progress at
  protocol time — record whether it passed or timed out on the
  same gate once it completes).
- M4: recent quality-job durations from CI (23.2 re-run 18m06s
  total, 23.3 quality passed first time — read the durations, do
  not guess them) and the local `qa.py` total runtime.
- M5: audit of ALL timeout layers that can bind the gate
  (qa_readme.py 600s, qa.py 900s outer, deployed test.yml quality
  job — verify via the API that it carries no timeout-minutes).

Decision criteria (the decision itself is the result — it is NOT
pre-decided here):
- SPLIT is preferred if the two pytest runs inside
  `generate_status.py` are the dominant cost AND each run
  individually fits a guard with margin — i.e. the timeout binds
  only because the two runs share one 600s budget. A split must
  keep every assertion the gate currently performs (status
  regeneration, README-claim check, counts check) and must not
  skip or weaken any of them.
- RAISE is preferred if a single run approaches or exceeds the
  guard on its own, or if splitting would not remove the binding
  constraint. The new value(s) must be justified by the measured
  runtime plus a stated margin (record the measurement and the
  margin in the PR body), must keep the inner guard BELOW the
  outer `qa.py` 900s guard (or raise both consistently, each
  justified the same way), and must keep the guard a HANG guard:
  finite, documented as such, and still able to catch a genuine
  hang (a test that never returns must still fail within the
  guard). No value is chosen before the measurements are taken.
- Either way: the change is confined to `scripts/` (guard values
  and, if splitting, gate structure). No workflow-file change. If
  the audit finds a workflow timeout that binds, STOP and report
  — that is a browser-route change, not a 24.1 edit.

Win conditions:
- The `quality` gate passes on the PR head (CI 13/13) WITHOUT a
  re-run, and the post-merge run on main is then observed green
  by the parent.
- Every assertion gate still enforced: no gate skipped, no
  assertion weakened, `check_numbers.py` PASS, Ruff clean, mypy
  clean, fast suite counts unchanged by the change itself (the
  change is to guard values/structure, not to tests — new tests
  cover only the guard behaviour itself, e.g. the guard values
  are as documented and the split gates each run).
- The PR body records the measurements (M1–M5), the decision,
  and the margin arithmetic — never a bare new number.

## §24.2 — HTML-structure fix for JPM/MSFT (toolkit)

The 23.2 diagnosis (recorded live 2026-12-10, before that fix):
the flattened text has ZERO newlines in all three filings
(`html_to_text` collapses every whitespace run to one space), so
no line-break rule can work. JPM's "start heading" was an Item 1
cross-reference false positive (span 243110–243195); the real MD&A
heading is ABSENT from the flattened text — the body opens on page
46 with running header "46 JPMorgan Chase & Co./2025 Form 10-K"
followed directly by "EXECUTIVE OVERVIEW". MSFT's real Item 7A
heading is letter-spaced at 226962 in the flattened text
("QUANTITAT IVE"). JPM is doubly UNKNOWN (no start heading AND no
end marker after the true MD&A start — all 3 end occurrences
precede ~438k); the fixed rule's JPM freeze attempt (243110–
397253) is rejected by `verify_frozen_span` (second heading
@396856 inside the span).

Approach (pre-registered): read the HTML STRUCTURE of the EDGAR
filings — not the flattened prose. JPM accession
`0001628280-26-008131` (filed 2026-02-13); MSFT accession
`0001193125-26-323660` (filed 2026-07-29). Both filings are already
frozen as 23.2 fixtures (dated 2026-12-10); the builder works from
those fixtures and the live EDGAR HTML, and records the diagnosis
(before the fix) of where the headings live in the HTML: which
tags/structure carry JPM's MD&A heading and MSFT's Item 7A
heading, and how the HTML positions map to flattened-text offsets
(or to a new frozen span). Implementation is stdlib-only
(`html.parser` or the parsing the codebase already uses — no new
core dependencies) and lives beside the existing classifier; the
flattened-text classifier is NOT weakened or re-tuned to fit these
two filings.

Scope (fixed):
- Locate the headings in HTML structure for JPM and MSFT; freeze
  a span ONLY if `verify_frozen_span` passes for it. A span the
  verifier rejects is NOT frozen — the filer stays UNKNOWN with
  the corrected reason recorded.
- No-regression verification over all 13 surveyed filers (12 live
  + PG): no previously-surveyed filer's span changes
  (AAPL/SAP/NVDA/AMZN/GOOGL/META/PG identical); Toyota control
  passes (4 Forecast tokens, 5 Table A rows); JNJ/XOM/ASML
  UNKNOWN reasons unchanged unless the HTML reader genuinely
  converts one of them (record it if it does — a conversion is a
  win, not a regression).
- Re-run the survey for any filer that converts; re-run the body
  read over every frozen exhibit present (35 chunks if nothing
  converts; +5 per converted filer) and report the new counts.
  The 23.3 diagnostic is NOT re-run in this PR (it runs on the
  22.3 scope by design — see audit correction 2).

Win conditions:
- PARTIAL win accepted: JPM and/or MSFT converts from UNKNOWN to
  surveyed (NEGATIVE survey outcome, as for every other filer) —
  record which converts and which stays UNKNOWN with its corrected
  reason. A full win is both converting; a partial win is one.
- Eval verdict for `round_24_2` is "partial" (one converts) or
  "win" (both convert); earlier verdicts intact (19.3/20.1/21.1/
  21.2/22.3/23.2/23.3 all still report).
- No previously-published score moves. No frozen fixture is
  re-written except by the new HTML reader's own freeze (new
  fixtures dated 2026-12-10/11; all existing fixtures untouched).

## §24.3 — LLM flexibility for the nine + Falsifier for research-orchestrator (finance-research-agents)

The 23.1 retrofit covered the ten original agents; the Round 23
blunt section records what remains: nine agents still lack an
`## LLM flexibility` section and research-orchestrator still lacks
a Falsifier. The builder AUDITS FIRST (live, against a FRESH CLONE
of the repo + the API — never the stale local snapshot): count,
per agent, which of the eleven structural sections
(`REQUIRED_SECTIONS` in `tests/test_global_personas.py`,
`tests/test_nepse_team.py`, `tests/test_nepse_sector_agents.py` —
Identity, Mission, Core rules, Workflow, Deliverable format,
Example prompt, Inputs, Outputs, Success metrics, Falsifier, LLM
flexibility — asserted as literal `## ` substrings plus
`---\nname: <slug>\n` frontmatter) each agent carries, and name
the nine that lack LLM flexibility and confirm
research-orchestrator lacks Falsifier. If the audit finds a
different count than nine, the builder records the true count and
does NOT "fix" it back to nine — the win condition is the audited
gap closed, whatever its size.

Scope (fixed):
- Add `## LLM flexibility` to each of the audited nine, written
  honestly per agent from that agent's own file: state whether the
  agent runs with any model, with no model (rules mode), or
  requires an LLM — never claim rules-mode works where the agent's
  workflow is LLM-only. The "requires an LLM" claim is verified
  against the companion toolkit's `toolkit/rules_mode.py` (its
  rules mode covers only the NEPSE team and the five global
  personas; no rules-mode function exists for any of the nine
  unless the audit proves otherwise).
- Add `## Falsifier` to research-orchestrator, written from its
  own existing content (what would prove its output wrong).
- Extend the structural test (new test file or extension of the
  23.1 test file) so the standard is enforced for these agents
  too — the same substring + frontmatter assertions as 23.1.
- `agents.json`, README, repo description and workflows
  untouched. If the contract (`runbooks/agent-execution-
  contract.md` §8 or elsewhere) needs a dated amendment to record
  this completion, add one dated 2026-12-10/11; otherwise no
  contract change.

Win conditions:
- All audited agents pass the structural test for all eleven
  sections; research-orchestrator carries a non-empty Falsifier.
- Full agents suite passes with zero regressions (base: the
  post-23.1 suite — record the base counts from the fresh clone
  before building).
- check_roster, generate_counts, check_numbers PASS;
  `qa.py --offline` all gates PASS. CI green on the head.

## Deferred to Round 25 (recorded, not dropped)

The figure-rule widening (15 (c) direction-without-figure cases +
3 window near-misses from the 23.3 diagnostic) is NOT a 24.x PR.
It needs its own pre-registration and a frozen re-eval proving no
previously-published score moves except the intended conversions —
and its baseline shifts if §24.2 freezes new JPM/MSFT bodies
(35 chunks → up to 45). It is evaluated in Round 25 against the
post-HTML-fix baseline. The evidence base (23.3 diagnostic
counts: (a) 8, (b) 0, (c) 15, (d) 3 window) is preserved in the
published `round_23_3` record.

## Amendments

None yet. Any amendment after the first 24.x implementation commit
must be dated, written here, and must not rewrite a pre-registered
win condition after the fact.
