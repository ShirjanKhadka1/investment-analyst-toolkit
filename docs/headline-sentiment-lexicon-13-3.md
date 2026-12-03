# Headline sentiment lexicon — Round 13.3 expansion

## The fixed source (pre-registered, protocol §13.3)

The 11.1 lexicon matched 0 words on the AAPL headlines, so
sentiment was a labelled zero. The expansion draws ONLY from
the pre-registered fixed source:

1. **SEC Form 8-K item titles** — the standard titles in
   `toolkit/headlines.py` `ITEM_TITLES` (SEC Form 8-K
   instructions). Headline text is the filed form plus these
   titles, so these are the only words a headline can ever
   carry beyond the form name itself.
2. **The filers' own filing language** — the earnings press
   releases recorded in `examples/earnings-guidance-2026-11-27.json`
   (AAPL 8-K exhibit 99.1, ASML 6-K exhibit 99.1, SAP 6-K
   exhibit 99.1).

## Words added (13.3) and their source

### Positive — from 8-K item titles

| Word | Source item |
|---|---|
| `acquisition` | 2.01 "Completion of Acquisition or Disposition of Assets" |
| `completion` | 2.01 "Completion of Acquisition or Disposition of Assets" |

### Positive — from the filers' own filing language

| Word | Source |
|---|---|
| `momentum` | ASML exhibit 99.1: "order book momentum that continues to increase" |
| `outstanding` | SAP exhibit 99.1: "Q3 was an outstanding quarter" |
| `best` | AAPL exhibit 99.1: "capping off our best fiscal year ever" |

### Negative — from 8-K item titles

| Word | Source item |
|---|---|
| `bankruptcy` | 1.03 "Bankruptcy or Receivership" |
| `receivership` | 1.03 "Bankruptcy or Receivership" |
| `termination` | 1.02 "Termination of a Material Definitive Agreement" |
| `impairment` | 2.06 "Material Impairments" (substring match covers "impairments") |
| `delisting` | 3.01 "Notice of Delisting or Failure to Satisfy a Continued Listing Rule or Standard; Transfer of Listing" |
| `failure` | 3.01 (same title) |
| `violation` | 1.04 "Mine Safety - Reporting of Shutdowns and Patterns of Violations" (substring match covers "violations") |
| `suspension` | 5.04 "Temporary Suspension of Trading Under Registrant's Employee Benefit Plans" |
| `non-reliance` | 4.02 "Non-Reliance on Previously Issued Financial Statements or a Related Audit Report or Completed Interim Review" |
| `triggering` | 2.04 "Triggering Events That Accelerate or Increase a Direct Financial Obligation or an Obligation under an Off-Balance Sheet Arrangement" |
| `costs` | 2.05 "Costs Associated with Exit or Disposal Activities" |
| `exit` | 2.05 (same title) |

No Nepali list changed: the 11.1 Nepali lists are untouched,
and no word was removed from any 11.1 list.

## Words deliberately NOT added

| Word | Why not |
|---|---|
| `results` | Item 2.02 "Results of Operations and Financial Condition" — direction-neutral; results can be good or bad. Adding it as positive would force a read on every earnings 8-K. |
| `agreement` | Item 1.01 "Entry into a Material Definitive Agreement" — neutral; entering an agreement is not itself good news. |
| `disposal`, `disposition` | Items 2.01 / 2.05 — a disposal can be a sale (positive) or an exit (negative); the sign is not in the word. |
| `accelerate` | Opposite signs inside the fixed source itself: Item 2.04 negative ("Accelerate ... a Direct Financial Obligation") but SAP filing language positive ("to accelerate in 2027"). A word that means both cannot be in either list. |
| `growth`, `record`, `strong` | Already positive since 11.1. |

## Freeze

This list was frozen **before** the 13.3 sentiment re-run on
the AAPL/ASML/SAP headline sets. No word was added or removed
after seeing the eval outcome. The re-run result is recorded
in `docs/personas-team-eval-results.json` and
`docs/personas-team-model-card.md` (Round 13.3 section).

## Why the expansion cannot score the current headline sets

The headline texts are the filed form plus item titles only.
The two AAPL in-window headlines carry the words *results,
operations, financial, condition, statements, exhibits, other,
events* — none of which is sentiment-bearing under the fixed
source (see `results` above). ASML and SAP have no in-window
headlines at all (most recent 6-K 44 and 32 days before
as_of, outside the 30-day window). The expanded words will
only ever match a future headline whose item title carries
one — e.g. an Item 1.03 bankruptcy or an Item 2.01
acquisition filing. The 13.3 sentiment outcome is therefore
a published failure on these fixtures, not a tuning problem:
no word from the fixed source was left out to make it so,
and no word outside the fixed source was brought in to
change it.
