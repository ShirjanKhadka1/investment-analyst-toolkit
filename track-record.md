# Track record — public calls, scored after the fact

> Research only, not investment advice. Every call below was logged before its outcome was known and settled after its 5-trading-day horizon. Losses stay in the record.

- Calls settled (pooled): **13**
- Pooled hit rate: **withheld until 100 settled calls** (currently n=13). Wilson interval: [35.5%, 82.3%].
- Pooled naive baseline: n=13, 5 hits, 95% Wilson [17.7%, 64.5%]
- Pooled buy-and-hold baseline: n=13, 5 hits, 95% Wilson [17.7%, 64.5%]

**Tickers are correlated, so the pooled interval understates uncertainty:** seven tickers moving together are not seven independent trials. Read the pooled interval as a lower bound on the uncertainty, not as if the calls were independent.

## Per ticker

| Ticker | Model | Naive | Buy-and-hold |
|---|---|---|---|
| AAPL | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] | n=2, 0 hits, 95% Wilson [0.0%, 65.8%] | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] |
| BTC-USD | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] |
| EURUSD=X | n=4, 3 hits, 95% Wilson [30.1%, 95.4%] | n=4, 3 hits, 95% Wilson [30.1%, 95.4%] | n=4, 1 hits, 95% Wilson [4.6%, 69.9%] |
| ISF.L | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] |
| NIFTYBEES.NS | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] |
| SPY | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] | n=2, 0 hits, 95% Wilson [0.0%, 65.8%] | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] |
| VT | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] | n=2, 0 hits, 95% Wilson [0.0%, 65.8%] | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] |

Per-ticker rates are reported with n and Wilson intervals; a point-estimate percentage appears only in the pooled headline, once the 100-call minimum is met.

Scored from the decision log on the data branch (`data/track-record`) — never edited by hand.
