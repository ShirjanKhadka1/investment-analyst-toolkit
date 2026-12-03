# Dossier model card — Round 9, PR 9.3; real filer Round 10, PR 10.2; second real filer Round 11, PR 11.2; third real filer Round 12, PR 12.2; fourth real filer Round 13, PR 13.2

Company dossier pipeline: one ticker in, one dossier out (EDGAR
fundamentals, prices, peers, valuation, risks, monitoring
checklist). Every number sourced or UNKNOWN. The pipeline executes
the `company-deep-dive` runbook order (Investment Researcher ->
Forensic -> Financial -> Valuation -> Reality Checker) from
injected data. No live fetch in tests; no LLM anywhere in the
pipeline — the memo is code-generated from the evidence table.

## Fixture inventory

| Fixture | What it is | Why it exists |
| --- | --- | --- |
| Synthetic EDGAR facts (`examples/dossier/synthetic-edgar-facts.json`) | DEMO Corporation, fixed CIK, 10-K FY2025 filed 2026-02-14 + 10-Q Q1 2026 filed 2026-05-10, known concept values | Point-in-time discipline: the 10-Q must never leak into a dossier as of 2026-03-31; the stale `Revenues` 2024 tag tests freshest-tag choice |
| Demo CSVs (`examples/research-demo-fundamentals.csv`, `examples/research-demo-peers.csv`) | Synthetic NEPSE-style company, NPR millions, FY 2081 | No prices, no DCF inputs, one sourceless value (NPL), one sourceless peer row — the partial-data path |
| BNT runbook baseline (`examples/dossier/bnt-runbook-baseline.json`) | Bottlers Nepal worked example, counted by `toolkit.groundedness.extract_numbers` | The manual runbook's section coverage and unsourced-number count to beat |
| Real AAPL recording (`examples/real-aapl-2026-11-27.json`) | Apple Inc., CIK 320193, as of 2026-11-27: companyfacts subset (exactly the tags the dossier reads), full submissions, 251 Yahoo closes to 2026-11-27, SIC peer discovery and per-peer P/E multiples | The first real filer (Round 10, PR 10.2): the eval re-runs from this recording, never the network |
| Real ASML recording (`examples/real-asml-2026-11-27.json`) | ASML Holding N.V., CIK 937966, as of 2026-11-27: companyfacts subset (exactly the tags the dossier reads), full submissions, 250 Yahoo NASDAQ closes to 2026-11-27, SIC peer discovery and per-peer P/E multiples | The second real filer (Round 11, PR 11.2): a 20-F filer reporting in EUR, SIC 3559 — the eval re-runs from this recording, never the network |
| Real SAP recording (`examples/real-sap-2026-11-27.json`) | SAP SE, CIK 1000184, as of 2026-11-27: companyfacts subset (exactly the tags the dossier reads), full submissions, 249 Yahoo NYSE closes to 2026-11-27, SIC peer discovery and per-peer P/E multiples | The third real filer (Round 12, PR 12.2): a 20-F filer reporting in EUR whose companyfacts carry `ifrs-full` ONLY (zero `us-gaap`), SIC 7372 — the eval re-runs from this recording, never the network |
| Real Toyota recording (`examples/real-toyota-2026-12-01.json`) | Toyota Motor Corporation, CIK 1094517, as of 2026-12-01: companyfacts subset (exactly the tags the dossier reads), full submissions, 250 Yahoo NYSE closes to 2026-12-01, SIC peer discovery and per-peer P/E multiples | The fourth real filer (Round 13, PR 13.2): a 20-F filer reporting in JPY whose companyfacts carry `ifrs-full` AND stale `us-gaap` tags, SIC 3711 — the eval re-runs from this recording, never the network |
| SIC 3711 page recordings (`tests/fixtures/sic-3711-browse-edgar-page1.html`, `...-page2.html`) | The browse-edgar CGI table for SIC 3711, both pages (100 + 55 rows), recorded 2026-12-03 | The peer parser's fixture for the fourth filer: `parse_sic_browse_page` is tested against these pages, not the live CGI |
| SIC 7372 page recordings (`tests/fixtures/sic-7372-browse-edgar-page1.html` … `...-page18.html`) | The browse-edgar CGI table for SIC 7372, all 18 pages (100 x 17 + 92 rows), recorded 2026-12-02 | The peer parser's fixture for the third filer: `parse_sic_browse_page` is tested against these pages, not the live CGI |
| SIC 3559 page recordings (`tests/fixtures/sic-3559-browse-edgar-page1.html`, `...-page2.html`) | The browse-edgar CGI table for SIC 3559, both pages (100 + 18 rows), recorded 2026-11-30 | The peer parser's fixture for the second filer: `parse_sic_browse_page` is tested against these pages, not the live CGI |
| SIC 3571 page recordings (`tests/fixtures/sic-3571-browse-edgar-page1.html`, `...-page2.html`) | The browse-edgar CGI table for SIC 3571, both pages (100 + 14 rows), recorded 2026-11-28 | The peer parser's fixture: `parse_sic_browse_page` is tested against these pages, not the live CGI |

## Per-fixture results (eval 2026-12-03, `scripts/evaluate_dossier.py`)

| Fixture | Status | Reality Checker | Checker | Unsourced | Unparseable | Numbers | Sourced dossier vs rules | Sections | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| synthetic-edgar | complete | Pass | PASS | 0 | 0 | 58/58 | 23 vs 4 | 10/10 | **win** |
| demo-csvs | complete | Pass | PASS | 0 | 0 | 22/22 | 9 vs 1 | 10/10 | **win** |
| real-aapl | complete | Pass | PASS | 0 | 0 | 61/61 | 23 vs 4 | 10/10 | **win** |
| real-asml | complete | Pass | PASS | 0 | 0 | 62/62 | 23 vs 4 | 10/10 | **win** |
| real-sap | complete | Pass | PASS | 0 | 0 | 149/149 | 23 vs 4 | 10/10 | **win** |
| real-toyota | complete | Pass | PASS | 0 | 0 | 41/41 | 20 vs 3 | 10/10 | **win** |

## Real filer: Apple Inc. (AAPL), as of 2026-11-27

**Filer.** Apple Inc. (AAPL, Nasdaq), CIK 320193, SIC 3571
Electronic Computers. Last close 358.54 on 2026-11-27 (Yahoo,
251 bars from 2025-11-28). Next event watched: Q1 FY 2027 10-Q
filing, due 2027-02-04 (the 40-day deadline after the quarter
ending 2026-12-26 — a derived due date, not a filed fact).

**Per-concept filed values.** All eleven concepts are filed,
all from the FY 2026 10-K (period end 2026-09-26, filed
2026-11-03, accession 0000320193-26-000026). No concept is
UNKNOWN on this filer.

| Concept | Value | Tag used |
| --- | --- | --- |
| revenue | 478,834,000,000 | RevenueFromContractWithCustomerExcludingAssessedTax |
| net_income | 132,175,000,000 | NetIncomeLoss |
| gross_profit | 233,602,000,000 | GrossProfit |
| operating_income | 158,063,000,000 | OperatingIncomeLoss |
| total_assets | 404,548,000,000 | Assets |
| total_liabilities | 292,455,000,000 | Liabilities |
| equity | 112,093,000,000 | StockholdersEquity |
| cash | 36,305,000,000 | CashAndCashEquivalentsAtCarryingValue |
| operating_cash_flow | 145,097,000,000 | NetCashProvidedByUsedInOperatingActivities |
| capex | 9,041,000,000 | PaymentsToAcquirePropertyPlantAndEquipment |
| shares_outstanding | 14,532,259,000 | CommonStockSharesOutstanding |

Derived: net margin 27.60%; free cash flow 136,056,000,000
(operating cash flow minus capex); EPS 9.10; net debt
256,150,000,000; liabilities 72.29% of assets. Forensic: no
cash-vs-profit flag (operating cash flow covers net income).

**The live-fetch fix.** `fetch_dossier_inputs` was broken in two
ways and had never run. (1) It flattened
`DOSSIER_EDGAR_CONCEPTS` into one tag list and passed it to
`edgar.get_fundamentals_as_of`, which raises `ValueError` on the
first tag the filer does not carry — Apple has no
`StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest`,
so the fetch crashed. It now calls `edgar.ticker_to_cik` then
`edgar.fetch_company_facts` and returns the raw companyfacts
dict as `edgar_facts`; `build_dossier` reads each concept with
its per-concept fallback, so a missing tag is UNKNOWN, never a
crash. (2) It returned `fundamentals.get("facts")`, a key
`get_fundamentals_as_of` never sets (it returns `"values"`), so
the dossier would have received `edgar_facts=None`. The wrapper
now also returns the filer's submissions (name, SIC, SIC
description, exchange), Yahoo prices, and the SIC peer
discovery result. Peer discovery is best-effort: when it fails
the wrapper still returns the base inputs and the dossier's
peers section is UNKNOWN with the failure reason.

**An XBRL quirk the real filer exposed.** Apple files operating
cash flow under `NetCashProvidedByUsedInOperatingActivities`
and carries no `NetCashProvidedByOperatingActivities` tag at
all. The concept map now carries both tags for
`operating_cash_flow` (freshest wins) — without it, free cash
flow and the DCF would have been UNKNOWN on this filer. The
same label-variant pattern already existed for revenue (three
tags) and equity (two tags).

**SIC peer lookup.** `edgar.get_sic_peers` pages the
browse-edgar CGI for SIC 3571 (the protocol's "100 rows" was
the first page only — the full SIC is 114 rows in 2 pages) and
maps CIK to ticker via the SEC bulk
`company_tickers_exchange.json`. 105 of the 114 rows have no
current ticker (defunct companies, and individuals who filed as
owners) and are not peers. 9 rows map to a ticker; excluding
Apple itself, 8 peers: DELL, OMCL, OSS, OURA, SCKT, SMCI,
XNDU, ZEPP. One CIK carries two tickers (Super Micro: SMCI +
SMCIP); the lookup picks the shortest ticker (the common stock
— preferred classes carry a suffix), so the peer is SMCI, and
the full ticker list is recorded per peer. EDGAR's full-text
search (efts.sec.gov) was not used: it has no structured SIC
filter.

**Peer multiples (comps input).** Each discovered peer's P/E is
its Yahoo last close on 2026-11-27 divided by its EPS (latest
annual net income / shares outstanding filed by 2026-11-27).

| Peer | Price | EPS | P/E | Net income (filed) |
| --- | --- | --- | --- | --- |
| DELL | 316.96 | 9.1043 | 34.81x | 5,936,000,000 (2026-03-16) |
| OMCL | 35.57 | 0.0456 | 780.51x | 2,052,000 (2026-02-26) |
| OSS | 4.48 | 0.2070 | 21.65x | 5,087,694 (2026-03-18) |
| SMCI | 23.76 | 3.3955 | 7.00x | 2,230,453,000 (2026-08-31) |

Median P/E 28.23x (median of 4 peer values). Excluded, with
reasons, never given a made-up multiple: OURA (no Yahoo price —
404, unlisted), SCKT (EPS −1.8025, no meaningful P/E), XNDU
(EPS −0.0691), ZEPP (shares outstanding is 0 in the latest
filing). OMCL's 780.51x is real (price 35.57 on EPS 0.0456)
and is kept — the median is robust to it, and dropping a valid
peer for having a high multiple would be cherry-picking.

## Real filer: ASML Holding N.V. (ASML), as of 2026-11-27

**Filer.** ASML Holding N.V. (ASML, Nasdaq), CIK 937966, SIC 3559
Special Industry Machinery, NEC. Last close 1,325.82 USD on
2026-11-27 (Yahoo, 250 bars from 2025-12-01). Next event watched:
FY 2026 20-F filing, due 2027-04-30 (the 4-month 20-F deadline
after the year ending 2026-12-31 — a derived due date, not a
filed fact; ASML filed its FY2025 20-F early, on 2026-02-25).

**Per-concept filed values.** All eleven concepts are filed,
all from the FY 2025 20-F (period end 2025-12-31, filed
2026-02-25, accession 0001628280-26-011378). No concept is
UNKNOWN on this filer — sourced concepts 11/11, the same as
AAPL's 11/11, so the thin-dossier outcome did not happen. Every
money value is in EUR (the 20-F's reporting currency); the
only non-EUR figure is the last close, in USD.

| Concept | Value | Tag used |
| --- | --- | --- |
| revenue | 32,667,300,000 EUR | RevenueFromContractWithCustomerExcludingAssessedTax |
| net_income | 9,609,400,000 EUR | NetIncomeLoss |
| gross_profit | 17,258,000,000 EUR | GrossProfit |
| operating_income | 11,301,400,000 EUR | OperatingIncomeLoss |
| total_assets | 50,566,600,000 EUR | Assets |
| total_liabilities | 30,954,400,000 EUR | Liabilities |
| equity | 19,612,200,000 EUR | StockholdersEquity |
| cash | 12,916,000,000 EUR | CashAndCashEquivalentsAtCarryingValue |
| operating_cash_flow | 12,658,500,000 EUR | NetCashProvidedByUsedInOperatingActivities |
| capex | 1,573,600,000 EUR | PaymentsToAcquirePropertyPlantAndEquipment |
| shares_outstanding | 385,417,665 | CommonStockSharesOutstanding |

Derived: net margin 29.42%; free cash flow 11,084,900,000 EUR
(operating cash flow minus capex); EPS 24.93 EUR; net debt
18,038,400,000 EUR; liabilities 61.22% of assets. Forensic: no
cash-vs-profit flag (operating cash flow covers net income).

**The IFRS finding.** ASML files Form 20-F on IFRS, and the
11.2 scope expected the concept map to need `ifrs-full`
candidate tags. It does not: ASML's companyfacts record carries
only the `dei` and `us-gaap` taxonomies — there is NO
`ifrs-full` taxonomy in it. The SEC maps the IFRS 20-F's figures
onto `us-gaap` tags (units EUR), so the existing us-gaap concept
map reads all eleven concepts with no tag added. No new concept
was added in this PR and no value was converted or re-based: EUR
values stay EUR. The `annual_value_as_of` 10-K preference falls
back to the most recent entry of any form when no 10-K exists,
so the 20-F is read without a special case — the same fallback
that already existed for AAPL's tag variants.

**Currency in the memo.** The dossier now records the XBRL unit
of every filed value (`edgar.annual_value_as_of` returns it) and
states the currency on every money figure in the memo
("32,667,300,000 EUR"). The price close carries its own
currency (USD for the Nasdaq close). Because the DCF per-share
value is in EUR and the last close in USD, the memo says the
two are not directly comparable and drops the "close below the
DCF value" trigger — it never compares them as if they were one
currency. With both currencies equal (AAPL: USD/USD) or either
unknown (the synthetic fixtures) the old comparison stands.

**SIC peer lookup.** `edgar.get_sic_peers` pages the
browse-edgar CGI for SIC 3559 (118 rows in 2 pages) and maps CIK
to ticker via the SEC bulk `company_tickers_exchange.json`. 103
of the 118 rows have no current ticker and are not peers. 14
rows map to a ticker; excluding ASML itself, 14 peers: ACMR,
ASYS, ACLS, AZTA, CRCT, CVV, ERII, NANO, GLGI, LRCX, SOTK, TRT,
VECO, VELO. One CIK carries two tickers (Forge Nano: NANO +
NANOW); the lookup picks the shortest ticker (the common stock),
so the peer is NANO, and the full ticker list is recorded per
peer.

**Peer multiples (comps input).** Each discovered peer's P/E is
its Yahoo last close on 2026-11-27 divided by its EPS (latest
annual net income / shares outstanding filed by 2026-11-27).
The multiples are dimensionless, so the EUR/USD split does not
touch them; the comps implied price is in EUR because ASML's
EPS is in EUR.

| Peer | Price | EPS | P/E | Net income (filed) |
| --- | --- | --- | --- | --- |
| ACLS | 103.00 | 3.9144 | 26.31x | 120,238,000 (2026-02-26) |
| CRCT | 8.98 | 0.3630 | 24.74x | 76,705,000 (2026-03-04) |
| ERII | 6.95 | 0.4348 | 15.98x | 22,962,000 (2026-02-25) |
| LRCX | 192.69 | 5.8064 | 33.19x | 7,265,396,000 (2026-08-07) |
| SOTK | 4.39 | 0.0705 | 62.28x | 1,107,462 (2026-10-14) |
| VECO | 38.20 | 0.5860 | 65.18x | 35,390,000 (2026-02-25) |

Median P/E 29.75x (median of 6 peer values). Excluded, with
reasons, never given a made-up multiple: ACMR (no
CommonStockSharesOutstanding filed by as_of), ASYS (EPS
−2.1126, no meaningful P/E), AZTA (EPS −3.9990), CVV (EPS
−0.2285), NANO (EPS −1,005,599.04, no meaningful P/E), GLGI (EPS −0.3020), TRT (EPS −0.0033),
VELO (EPS −2.9000).

## Real filer: SAP SE (SAP), as of 2026-11-27

**Filer.** SAP SE (SAP, NYSE), CIK 1000184, SIC 7372
Services-Prepackaged Software. Last close 213.65 USD on
2026-11-27 (Yahoo, 249 bars from 2025-12-02). Next event watched:
FY 2026 20-F filing, due 2027-04-30 (the 4-month 20-F deadline
after the year ending 2026-12-31 — a derived due date, not a
filed fact; SAP filed its FY2025 20-F early, on 2026-02-26).

**Per-concept filed values.** All eleven concepts are filed,
all from the FY 2025 20-F (period end 2025-12-31, filed
2026-02-26, accession 0001104659-26-020058). No concept is
UNKNOWN on this filer — sourced concepts 11/11, the same as
AAPL's and ASML's 11/11, so the thin-dossier outcome did not
happen. Every money value is in EUR (the 20-F's reporting
currency); the only non-EUR figure is the last close, in USD.

| Concept | Value | Tag used |
| --- | --- | --- |
| revenue | 36,800,000,000 EUR | ifrs-full Revenue |
| net_income | 7,326,000,000 EUR | ifrs-full ProfitLoss |
| gross_profit | 26,814,000,000 EUR | ifrs-full GrossProfit |
| operating_income | 9,617,000,000 EUR | ifrs-full ProfitLossFromOperatingActivities |
| total_assets | 70,362,000,000 EUR | ifrs-full Assets |
| total_liabilities | 25,288,000,000 EUR | ifrs-full Liabilities |
| equity | 45,073,000,000 EUR | ifrs-full Equity |
| cash | 8,220,000,000 EUR | ifrs-full CashAndCashEquivalents |
| operating_cash_flow | 9,156,000,000 EUR | ifrs-full CashFlowsFromUsedInOperatingActivities |
| capex | 739,000,000 EUR | ifrs-full PurchaseOfPropertyPlantAndEquipmentIntangibleAssetsOtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets |
| shares_outstanding | 1,228,504,232 | dei EntityCommonStockSharesOutstanding |

Derived: net margin 19.91%; free cash flow 8,417,000,000 EUR
(operating cash flow minus capex); EPS 5.96 EUR; net debt
17,068,000,000 EUR; liabilities 35.94% of assets. Forensic: no
cash-vs-profit flag (operating cash flow covers net income).

**The IFRS finding.** SAP files Form 20-F on IFRS, and unlike
ASML its companyfacts record carries the `ifrs-full` taxonomy
— and nothing else except `dei` and `ffd`: there is NO
`us-gaap` taxonomy in it (368 `ifrs-full` tags, zero
`us-gaap`). The 12.2 work adds one `ifrs-full` candidate tag
per concept to `DOSSIER_EDGAR_CONCEPTS`, each verified live in
SAP's companyfacts before it was added; the freshest-value
lookup skips the absent `us-gaap` tags and falls through to
`ifrs-full`, never failing the dossier on a missing taxonomy.
No value was converted or re-based: EUR values stay EUR. The
stale USD units on several tags (FY2017 values, e.g. Revenue
28,205,000,000 USD filed 2018-02-28) never win over the fresh
EUR units (FY2025): the freshest lookup picks by (end, filed),
so EUR FY2025 wins on every concept.

**Capex scope, stated plainly.** SAP reports no PPE-only
cash-flow tag. Its capex line is the purchase of property,
plant and equipment AND intangible assets (739,000,000 EUR),
so the derived free cash flow subtracts PPE + intangible
purchases on this filer — a broader cash outflow than the
PPE-only capex on AAPL/ASML. The tag name states the scope and
the model card records it; the balance-sheet additions tag
(`AdditionsOtherThanThroughBusinessCombinationsPropertyPlantAndEquipment`)
was NOT used (it stops at FY2023 and is a movement, not a cash
outflow).

**Shares outstanding, stated plainly.** The count is the `dei`
cover-page outstanding figure (1,228,504,232 shares), not the
`ifrs-full` issued count (1,229,000,000): issued shares are
before treasury shares. `dei` is listed first in the
candidates so it wins the freshest tie (same end and filed
date); `NumberOfSharesIssued` is the fallback.

**Currency in the memo.** As on ASML: the dossier records the
XBRL unit of every filed value and states the currency on
every money figure ("36,800,000,000 EUR"); the price close
carries its own currency (USD for the NYSE close). Because the
DCF per-share value is in EUR and the last close in USD, the
memo says the two are not directly comparable and drops the
"close below the DCF value" trigger.

**SIC peer lookup.** `edgar.get_sic_peers` pages the
browse-edgar CGI for SIC 7372 (1,792 rows in 18 pages) and
maps CIK to ticker via the SEC bulk
`company_tickers_exchange.json`. 1,506 of the 1,792 rows have
no current ticker and are not peers. 285 rows map to a ticker;
excluding SAP itself, 285 peers — the largest SIC in the
programme so far (ASML's 3559 had 14). The fetch records all
18 pages as fixtures and computes a multiple for every peer,
so the run took ~12 minutes of live fetching; the eval
re-runs from the recording, never the network.

**Peer multiples (comps input).** Each discovered peer's P/E is
its Yahoo last close on 2026-11-27 divided by its EPS (latest
annual net income / shares outstanding filed by 2026-11-27),
read through the dossier's own concept candidates so an IFRS
peer resolves through `ifrs-full` exactly as SAP does. The
multiples are dimensionless, so the EUR/USD split does not
touch them; the comps implied price is in EUR because SAP's
EPS is in EUR. Median P/E 29.39x (median of 93 peer values),
range 0.02x (FMTOF) to 3,368.71x (APPN) — the extremes are
real (tiny EPS) and are kept; the median is robust to them,
and dropping a valid peer for having an extreme multiple would
be cherry-picking. Named large peers: MSFT 27.36x, ORCL 18.06x,
CRM 24.53x, ADBE 13.52x, INTU 15.92x, NOW 55.53x, PLTR 253.34x.
Excluded, with reasons, never given a made-up multiple (192):
133 non-positive EPS (incl. SNOW −3.7781, CRWD −0.1577), 31 no
shares outstanding filed (incl. ZETA), 10 no Yahoo price
(incl. ZENO, 404), 9 no net income filed, 7 shares outstanding
is 0 in the latest filing (incl. SHOP), 2 no EDGAR facts. The
full 93-multiple / 192-exclusion lists are in the recording
(`examples/real-sap-2026-11-27.json`); the memo's Peers line
lists every peer's multiple, which is why this dossier's
checker count is 149 numbers, not 62 as on ASML (62 + 93 − 6).

## Real filer: Toyota Motor Corporation (TM), as of 2026-12-01

**Filer.** Toyota Motor Corporation (TM, NYSE), CIK 1094517,
SIC 3711 Motor Vehicles & Passenger Car Bodies. Last close
213.65 USD on 2026-12-01 (Yahoo, 250 bars from 2025-12-03).
Next event watched: FY 2027 20-F filing, due 2027-07-31 (the
4-month 20-F deadline after the year ending 2027-03-31 — a
derived due date, not a filed fact; Toyota filed its FY2026
20-F early, on 2026-06-10).

**Per-concept filed values.** Ten of the eleven concepts are
filed. Eight come from the FY 2025 20-F (period end
2025-03-31, filed 2025-06-18, accession
0001193125-25-142326); capex is the stale FY 2020 value (see
below); shares are the FY 2026 count (see below). Gross
profit is UNKNOWN — no tag exists on this filer. Sourced
concepts 10/11. Every money value is in JPY (the 20-F's
reporting currency); the only non-JPY figure is the last
close, in USD.

| Concept | Value | Tag used |
| --- | --- | --- |
| revenue | 48,036,704,000,000 JPY | ifrs-full Revenue |
| net_income | 4,789,755,000,000 JPY | ifrs-full ProfitLoss |
| gross_profit | UNKNOWN (no filing by 2026-12-01 for gross_profit) | — |
| operating_income | 4,795,586,000,000 JPY | ifrs-full ProfitLossFromOperatingActivities |
| total_assets | 93,601,350,000,000 JPY | ifrs-full Assets |
| total_liabilities | 56,722,437,000,000 JPY | ifrs-full Liabilities |
| equity | 36,878,913,000,000 JPY | ifrs-full Equity |
| cash | 8,982,404,000,000 JPY | ifrs-full CashAndCashEquivalents |
| operating_cash_flow | 3,696,934,000,000 JPY | ifrs-full CashFlowsFromUsedInOperatingActivities |
| capex | 1,407,832,000,000 JPY | us-gaap PaymentsToAcquirePropertyPlantAndEquipment (FY 2020 — stale, see below) |
| shares_outstanding | 13,033,931,974 | dei EntityCommonStockSharesOutstanding (FY 2026 — see below) |

Derived: net margin 9.97%; free cash flow UNKNOWN (the
same-period guard refuses FY 2025 operating cash flow minus
FY 2020 capex); EPS 367.48 JPY; net debt 47,740,033,000,000
JPY; liabilities 60.60% of assets. Forensic: operating cash
flow below net income — ask why profit is not converting to
cash — and liabilities are 60.60% of assets.

**The JPY / mixed-taxonomy finding.** Toyota files Form 20-F
on IFRS, and unlike SAP its companyfacts record carries a
`us-gaap` taxonomy as well as `dei` and `ifrs-full`: stale
tags from its pre-IFRS filings (its last US-GAAP filing was
the FY 2020 20-F, filed 2020-06-24). The freshest-value
lookup picks by (end, filed), so the fresh `ifrs-full` FY 2025
values win over the stale `us-gaap` ones on every concept
that has an `ifrs-full` tag. No value was converted or
re-based: JPY values stay JPY. Two concepts have no
`ifrs-full` tag at all, and the lookup's behaviour on them is
the finding of this round:
- Gross profit: neither `us-gaap` nor `ifrs-full` GrossProfit
  exists (both 404 on companyconcept), and no CostOfSales tag
  exists either — Toyota's income statement presents no
  gross-profit subtotal (net revenues, then costs and
  expenses, then operating income), so the concept stays
  UNKNOWN with the reason stated.
- Capex: no `ifrs-full` cash-outflow capex tag exists (the
  SAP tag, `PurchaseOfPropertyPlantAndEquipment` and
  `PaymentsToAcquirePropertyPlantAndEquipment` are all 404 on
  companyconcept; the tag-discovery print in
  `scripts/fetch_real_toyota_dossier.py` lists every matching
  tag in the live record — the only purchase tag is
  `PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities`).
  The lookup therefore returns the stale FY 2020 `us-gaap`
  value (1,407,832,000,000 JPY). That value is recorded as
  filed (it is filed — in FY 2020), but it is never
  subtracted from FY 2025 operating cash flow: the
  same-period guard in `toolkit/dossier.py` (`_derived_values`)
  requires both legs to carry the same period, and the eval's
  `real_toyota_inputs` only supplies a DCF when they do. Free
  cash flow stays UNKNOWN and no DCF is built on this filer.

**Shares outstanding, stated plainly.** The count is the
`dei` cover-page outstanding figure — and on Toyota it is the
FY 2026 count (13,033,931,974 shares, filed 2026-06-10), one
year newer than the FY 2025 financials. A FY 2026 20-F was
filed 2026-06-10 (accession 0001193125-26-264811) and its
`dei` share count is in companyfacts — but NONE of its
`ifrs-full` financial-statement facts are (Revenue,
ProfitLoss, Assets and every other `ifrs-full` tag stop at the
FY 2025 20-F filed 2025-06-18). The freshest lookup as of
2026-12-01 therefore reads FY 2025 financials with the
FY 2026 share count. EPS (367.48 JPY) divides FY 2025 net
income by that FY 2026 count; the mixed-year read is stated
here, never hidden. No `ifrs-full` NumberOfSharesIssued tag
exists (404), so `dei` is the only shares source.

**Currency in the memo.** As on ASML and SAP: the dossier
records the XBRL unit of every filed value and states the
currency on every money figure ("48,036,704,000,000 JPY");
the price close carries its own currency (USD for the NYSE
close). With no DCF per-share value there is no close-vs-DCF
comparison at all — the memo says "Last close 213.65 USD; no
DCF per-share value." instead of comparing a USD close
against a JPY value.

**SIC peer lookup.** `edgar.get_sic_peers` pages the
browse-edgar CGI for SIC 3711 (155 rows in 2 pages) and maps
CIK to ticker via the SEC bulk
`company_tickers_exchange.json`. 119 of the 155 rows have no
current ticker and are not peers. 35 rows map to a ticker;
excluding Toyota itself, 35 peers. The fetch records both
pages as fixtures and computes a multiple for every peer; the
eval re-runs from the recording, never the network.

**Peer multiples (comps input).** Each discovered peer's P/E is
its Yahoo last close on 2026-12-01 divided by its EPS (latest
annual net income / shares outstanding filed by 2026-12-01),
read through the dossier's own concept candidates so an IFRS
peer resolves through `ifrs-full` exactly as Toyota does. The
comps implied price is in JPY because Toyota's EPS is in JPY.
Median P/E 29.02x (median of 8 peer values), range 0.20x
(HMC) to 419.81x (TSLA). The 0.20x is a currency artifact,
not a real multiple: Honda's EPS is 171.03 JPY against a USD
ADR price, so the division mixes currencies; it is kept (the
stated rule excludes only no-price / no-filing /
non-positive-EPS peers, and the median is unaffected by it)
and flagged here, never presented as Honda trading at 0.2x.
Named peers: F 7.78x, GM 28.70x, RACE 45.80x, PCAR 24.50x,
FSS 29.35x, OSK 38.91x. Excluded, with reasons, never given a
made-up multiple (27): 18 non-positive EPS (incl. RIVN
−0.6483, LCID −8.2337, STLA −7.7074), 3 no Yahoo price (EUEV,
NYO, SWA), 3 no shares outstanding filed (PSNY, AIIO, XPEV),
2 no EDGAR facts (MBGAF, RECX), 1 no net income filed (NIO).
The full 8-multiple / 27-exclusion lists are in the recording
(`examples/real-toyota-2026-12-01.json`); the memo's Peers
line lists every peer's multiple, which is why this dossier's
checker count is 41 numbers.

## Valuation inputs, stated in full

**Real AAPL (as of 2026-11-27).** DCF: free cash flows
136,056,000,000 flat for 5 years (the filed FY 2026 free cash
flow, no growth assumed in the forecast period — an assumption,
not a filing); discount rate 9.00%; terminal growth 2.50%;
terminal-year free cash flow 139,457,400,000 (filed FCF x 1.025).
Enterprise value 1,923,637,181,695.24; per-share value 114.74
(equity value 1,667,487,181,695.24 less net debt 256,150,000,000,
divided by 14,532,259,000 shares). Downside case (terminal
growth 0.00%): enterprise value 1,511,733,333,333.33. Comps: P/E
implied price 256.89 (EPS 9.10 x peer-median multiple 28.23x,
median of 4 peer pe_ratio values). Last close 358.54 — above
both the DCF per-share value and the comps implied price; the
dossier reports that, it does not recommend anything.

**Real ASML (as of 2026-11-27).** DCF: free cash flows
11,084,900,000 EUR flat for 5 years (the filed FY 2025 free cash
flow, no growth assumed in the forecast period — an assumption,
not a filing); discount rate 9.00%; terminal growth 2.50%;
terminal-year free cash flow 11,362,022,500 EUR (filed FCF x 1.025).
Enterprise value 156,724,626,590.33 EUR; per-share value 359.83 EUR
(equity value 138,686,226,590.33 EUR less net debt 18,038,400,000 EUR,
divided by 385,417,665 shares). Downside case (terminal
growth 0.00%): enterprise value 123,165,555,555.56 EUR. Comps: P/E
implied price 741.67 EUR (EPS 24.93 EUR x peer-median multiple
29.75x, median of 6 peer pe_ratio values). Last close 1,325.82 USD —
in a different currency from the DCF and comps values, so the
dossier reports the figures side by side and states they are not
directly comparable; it does not recommend anything.

**Real SAP (as of 2026-11-27).** DCF: free cash flows
8,417,000,000 EUR flat for 5 years (the filed FY 2025 free cash
flow — operating cash flow 9,156,000,000 EUR less capex
739,000,000 EUR of PPE + intangible purchases, no growth assumed
in the forecast period — an assumption, not a filing); discount
rate 9.00%; terminal growth 2.50%; terminal-year free cash flow
8,627,425,000 EUR (filed FCF x 1.025). Enterprise value
119,004,337,613.40 EUR; per-share value 82.98 EUR (equity value
101,936,337,613.40 EUR less net debt 17,068,000,000 EUR, divided
by 1,228,504,232 shares). Downside case (terminal growth 0.00%):
enterprise value 93,522,222,222.22 EUR. Comps: P/E implied price
175.16 EUR (EPS 5.96 EUR x peer-median multiple 29.39x, median of
93 peer pe_ratio values). Last close 213.65 USD — in a different
currency from the DCF and comps values, so the dossier reports
the figures side by side and states they are not directly
comparable; it does not recommend anything.

**Real Toyota (as of 2026-12-01).** DCF not built: no
same-year free cash flow exists on this filer (operating cash
flow FY 2025, capex FY 2020 — the stale `us-gaap` tag), so no
free-cash-flow inputs are supplied and the valuation section
records "DCF not built: no free-cash-flow inputs supplied."
The DCF assumptions recorded in the fixture (flat forecast, 5
years, 9.00% discount, 2.50% terminal growth) are therefore
unused on this filer. Comps: P/E implied price 10,664.27 JPY
(EPS 367.48 JPY x peer-median multiple 29.02x, median of 8
peer pe_ratio values). Last close 213.65 USD — in a different
currency from the comps value, and with no DCF per-share value
there is no close-vs-DCF comparison at all; the dossier
reports the figures side by side and states they are not
directly comparable; it does not recommend anything.

**Synthetic EDGAR (DEMO, NYSE, as of 2026-03-31).** DCF:
free cash flows 110,000,000; 115,000,000; 120,000,000; 125,000,000;
130,000,000; discount rate 9.00%; terminal growth 2.50%;
terminal-year free cash flow 133,250,000. Enterprise value
1,795,776,221.54; per-share value 29.52 (equity value
1,475,776,221.54 less net debt 320,000,000, divided by 50,000,000
shares). Downside case (terminal growth 0.00%): enterprise value
1,402,206,659.84. Comps: P/E implied price 20.86 (EPS 1.94 x
peer-median multiple 10.75x, median of 2 peer pe_ratio values).
Last close 131.50 (Yahoo chart, 2026-03-31).

**Demo CSVs (DEMO, NEPSE, as of 2026-03-31).** DCF not built: no
free-cash-flow inputs supplied. Comps: P/B implied price 336
(book value per share 240 NPR x peer-median multiple 1.40x,
median of 1 peer price_to_book value). No prices supplied, so no
last close. NPL is UNKNOWN (no source in the fixture).

## Baselines

- **Rules-mode team** (`run_global_rules_team` over the same
  inputs): dossier sourced counts 23 vs 4 (EDGAR), 9 vs 1
  (demo CSVs), 23 vs 4 (real AAPL), 23 vs 4 (real ASML),
  23 vs 4 (real SAP) and 20 vs 3 (real Toyota) — strictly more
  sourced content on all six runs, with 0 unsourced numbers
  either way.
- **BNT runbook baseline**: the worked example carries 202 numeric
  claims with no event log to trace against (170 further tokens
  unparseable under the checker grammar — the note predates the
  grammar) and names 7 of the 10 comparable sections as headings
  (Business, Industry and What-would-change-my-mind are embedded in
  its thesis and risk text, not separate sections). The dossier
  covers all 10 comparable sections and carries 0 unsourced
  numbers. The note's debate, risk veto and accuracy audit are
  separate agents' outputs, not dossier sections, and are out of
  scope here.

## Verdict per fixture

All six runs: **win** under the pre-registered rule (0 unsourced
numbers, Reality Checker Pass, all protocol tests passing,
strictly more sourced content than the rules-mode baseline). The
real-filer wins are for AAPL, ASML and SAP as of 2026-11-27 and
Toyota as of 2026-12-01 only (Round 10 protocol §10.2, Round 11
protocol §11.2, Round 12 protocol §12.2, Round 13 protocol
§13.2): four real filers are a fourth proof, not a general
claim. No fixture is "no edge".

## Known gaps

- **Four real filers.** The win is on two synthetic fixtures
  plus four real filers (AAPL, ASML and SAP as of 2026-11-27,
  Toyota as of 2026-12-01). No other real filer's dossier has
  been built or validated; a filer with restatements or a SIC
  whose peers are mostly unlisted has not been tried. The
  `ifrs-full` gap is now closed on the read side — SAP's facts
  carry `ifrs-full` only and all eleven concepts resolve
  through it — and the MIXED-taxonomy case has now been tried:
  Toyota carries stale `us-gaap` tags alongside `ifrs-full`,
  and the freshest lookup handled them except for the capex
  trap, which the same-period guard now catches (a filer whose
  stale tag is FRESHER than its current tag on some concept
  has not been tried). The currency split is handled only by
  labelling: the dossier performs no currency conversion, so a
  JPY comps implied price and a USD close can never be
  compared inside it.
- **Peer sources.** The peer set is discovered from EDGAR's SIC
  search, but the comps multiple still needs a per-peer price
  and filing: 4 of the 8 discovered peers produced a P/E and 4
  were excluded with reasons on AAPL; 6 of the 14 produced a P/E
  and 8 were excluded with reasons on ASML; 93 of the 285
  produced a P/E and 192 were excluded with reasons on SAP
  (133 of them loss-making); 8 of the 35 produced a P/E and 27
  were excluded with reasons on Toyota (18 of them
  loss-making). A SIC whose ticker-mapped peers are all
  loss-making or unpriced yields no comps at all, and the
  dossier then says so.
- **Value-matching, not truth.** The groundedness checker verifies
  a number appears in the run's tool outputs, not that the tool
  output was right, the label is right, or the reasoning is sound
  — a dossier can pass with every number sourced and still be
  wrong. The Reality Checker's claim and logic audits re-check
  arithmetic and cut-offs, not judgement.
- **Caller-supplied prose.** Risk text, triggers, industry and
  company name are the caller's words. A bare number in them
  blocks the dossier (fail-closed, by design) — triggers must be
  written against filed values, not numeric thresholds.
- **Earnings.** The earnings-review template maps only when
  earnings events are supplied; neither fixture supplies them, so
  no Earnings section is exercised end-to-end beyond a unit test.
- **DCF assumptions are assumptions.** The real AAPL DCF grows
  nothing: the forecast is the filed FY2026 free cash flow held
  flat for 5 years at a stated 9.00% discount rate and 2.50%
  terminal growth. Those rates are caller-supplied, not filings;
  a different discount rate or growth assumption moves the
  per-share value materially, and the dossier states the inputs
  so the reader can re-run it.
- **The live-fetch wrapper does not compute peer multiples.**
  `fetch_dossier_inputs` returns the discovered peers (CIK /
  name / ticker) but no multiples; the per-peer price + filing
  fetch lives in `scripts/fetch_real_aapl_dossier.py`. A caller
  using the wrapper directly gets an UNKNOWN peers section until
  that step runs.
