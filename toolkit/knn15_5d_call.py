"""knn15_5d forward call rule (Round 21, PR 21.3; protocol §21.3).

The direction edge (knn15 on the 5-day target, F8 features) was found
in the v2 backtest (Round 13, PR 13.1) and confirmed on fresh symbols
(Round 14) — but it has never logged a call and never been scored
forward in time. This module is the forward rule that starts that
clock: one call per ticker per 5 trading days, logged by the deployed
daily runner after merge. This PR logs NO live calls itself — code +
tests + model card only.

Rule (pre-registered in ``docs/round-21-protocol.md`` §21.3 before
any 21.3 implementation was written):

- ``rule_id`` ``"knn15_5d"``, ``rule_version`` ``"1.1.0"``.
- Model: knn15 (k = 15) on the 5-day target, F8 feature set exactly
  as defined in ``docs/direction-models-5d-v2-model-card.md``
  (mom5, mom20, dist200, rsi14, vol30, mom60, dist50, vol_ratio),
  trained point-in-time on the trailing 1008 bars up to and
  including the entry bar. Fewer than 1008 bars visible -> the
  model abstains.
- Decision: P(up) > 0.5 -> up; P(up) < 0.5 -> down; P(up) == 0.5 ->
  abstain (the daily runner falls back to the price rule for that
  slot). With k = 15 (odd) P(up) is a multiple of 1/15, so 0.5
  cannot occur in practice; the branch is kept because the
  protocol fixes it.
- ``confidence`` is P(up), a measured probability — never the 0.5
  neutral prior the price rules record.

What P(up) is — raw, not calibrated (a deliberate, documented
choice, not a tuning decision made after seeing results): the v2
model card defines knn15's probability as the fraction of the 15
nearest neighbours that are up, and shows the edge is in the RAW
probabilities (raw Brier 0.2364 vs calibrated 0.2336; calibration
did NOT clear its own bar, diff -0.0028 with CI [-0.0071, +0.0014]
straddling zero). The Platt layer would also need an expanding
fold history the daily runner does not maintain. So the forward
rule issues the raw neighbour fraction. The forward test measures
exactly this rule; if it fails, it fails as the raw rule.

Volumes — a supply gate, NOT a feature. The F8 feature set is
closes-only by definition (vol30 / vol_ratio are return
volatility, computed from closes — not traded volume). The
protocol still requires the runner to supply per-bar traded
volumes via the BarsConnector path, and a symbol whose volumes
cannot be supplied gets NO model call — never a silent fallback
to a reduced feature set. The gate is: the fetched volumes
mapping must carry a POSITIVE volume for the entry-bar date.
First-check findings (live probe, 2026-12-09, before any call
logic was written — see the forward model card):

- SPY, AAPL, VT, NIFTYBEES.NS, ISF.L: Yahoo serves positive
  volumes on every bar. Model-eligible.
- EURUSD=X: Yahoo returns a volumes mapping, but every value is
  exactly 0.0 (FX has no traded volume) — NOT supplied. The model
  never issues for EURUSD=X; the price rule keeps the slot.
- BTC-USD: CoinGecko deterministically 404s for "BTC-USD"
  (its id map has "BTC" -> "bitcoin", not "BTC-USD"), so Yahoo
  serves with positive volumes. Model-eligible while Yahoo
  serves; if CoinGecko ever served, its series is volume-less
  (and only 90 bars), and the gate abstains — fail-closed.
- Bar depth: the default 1y Yahoo fetch returns only ~247-366
  bars, far below the 1008-bar window — the model would abstain
  for every symbol, always. The runner therefore fetches 5y
  (range="5y": 1235-1827 bars per symbol, live probe 2026-12-09);
  that fetch change is part of 21.3.

Implementation reuses the v2 machinery, it does not reimplement
it: ``feature_rows_5d`` / ``direction_features_5d`` /
``fit_knn`` / ``knn_proba`` from ``toolkit/direction_models_5d.py``.
``rule_code_hash`` here is the git blob hash of THIS file — the
model module — not of ``toolkit/direction_rules.py``: the old
price rules are untouched, and their hash is unchanged by this PR.

Original code for this toolkit. Research only.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from .direction_models_5d import (
    FEATURE_NAMES_5D_F8,
    KNN_K_5D,
    direction_features_5d,
    feature_rows_5d,
    fit_knn,
    knn_proba,
)

__all__ = [
    "CONFIDENCE_BASIS",
    "FEATURE_SET",
    "HORIZON_DAYS",
    "RULE_ID",
    "RULE_VERSION",
    "TRAINING_WINDOW_BARS",
    "decide_from_probability",
    "knn15_5d_call",
    "knn15_5d_probability",
    "model_code_hash",
]

RULE_ID = "knn15_5d"
RULE_VERSION = "1.1.0"
FEATURE_SET = "F8"
TRAINING_WINDOW_BARS = 1008
KNN_K = KNN_K_5D
HORIZON_DAYS = 5

# The feature names, in the order the model reads them. Copied from
# the v2 module's constant (not re-typed) so the set cannot drift.
FEATURE_NAMES = FEATURE_NAMES_5D_F8

CONFIDENCE_BASIS = (
    "measured probability — P(up) is the fraction of the 15 nearest "
    "neighbours that are up, from the raw (uncalibrated) knn15 model "
    "on the F8 feature set, trained point-in-time on the trailing "
    "1008 bars; not a neutral prior"
)


def model_code_hash():
    """Git blob hash of this file (``git hash-object`` format).

    Computed with hashlib, no git binary needed: sha1 of
    ``b"blob <len>\\0" + file bytes``. Any edit to the model
    changes the hash, so a logged call pins the exact model code
    it ran — the same pattern as ``direction_rules.rule_code_hash``,
    but for the model module.
    """
    data = Path(__file__).read_bytes()
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def decide_from_probability(p_up):
    """Direction for a P(up): "up" / "down" / None (abstain).

    P(up) > 0.5 -> up; P(up) < 0.5 -> down; exactly 0.5 -> abstain.
    None (no probability — the model abstained upstream) -> None.
    """
    if p_up is None:
        return None
    if p_up > 0.5:
        return "up"
    if p_up < 0.5:
        return "down"
    return None


def _predict(window):
    """(P(up), n_training_rows) for a window of closes.

    ``window`` is the trailing 1008 closes, entry bar last. The
    training rows are the F8 feature rows inside the window whose
    5-day-ahead label is known at the entry bar (``feature_rows_5d``
    only emits rows with a close at i + 5 — every label is visible
    point-in-time, no look-ahead). The entry row is the window's
    last feature row. Returns (None, 0) when the entry row does
    not exist — impossible with a full 1008-bar window (warm-up
    is 200 bars), kept as a guard.
    """
    X, y, _indices = feature_rows_5d(window, feature_set=FEATURE_SET)
    feats = direction_features_5d(window, feature_set=FEATURE_SET)
    entry = feats[-1]
    if entry is None:
        return None, 0
    row = [entry[name] for name in FEATURE_NAMES]
    params = fit_knn(X, y, k=KNN_K)
    return knn_proba(params, row), len(X)


def knn15_5d_probability(closes):
    """P(up) from raw knn15 on F8, or None when the model abstains.

    ``closes`` is a list of floats, oldest first, entry bar last,
    visible point-in-time only — the caller must have cut it at
    the decision date. Fewer than 1008 closes -> None (the model
    abstains; the runner falls back to the price rule).
    """
    closes = list(closes)
    if len(closes) < TRAINING_WINDOW_BARS:
        return None
    p_up, _n_rows = _predict(closes[-TRAINING_WINDOW_BARS:])
    return p_up


def knn15_5d_call(bars, volumes):
    """A model call for one ticker, or None when the model abstains.

    ``bars`` is [(ISO date, close)] oldest first, entry bar last
    (the point-in-time slice — never bars after the decision
    date). ``volumes`` is {ISO date: shares traded} from the
    BarsConnector fetch, or None when the serving source carries
    no volumes. Abstains (returns None) when:

    - fewer than 1008 bars are visible (training window not met);
    - no volumes mapping was supplied, the entry-bar date has no
      volume, or the entry-bar volume is not positive (a zero
      volume — Yahoo reports 0.0 for every FX bar — means the
      source reports no traded volume for this symbol);
    - P(up) == 0.5 exactly.

    On a direction, returns ``{"direction", "p_up",
    "n_training_bars", "n_training_rows", "entry_date", "thesis"}``.
    The thesis names the model, the feature set, P(up) and the
    training window, so the call record is self-describing.
    """
    if not bars:
        return None
    entry_date, _entry_close = bars[-1]
    if not isinstance(volumes, dict):
        return None
    entry_volume = volumes.get(entry_date)
    if (isinstance(entry_volume, bool)
            or not isinstance(entry_volume, (int, float))
            or entry_volume <= 0):
        return None
    closes = [float(close) for _date, close in bars]
    if len(closes) < TRAINING_WINDOW_BARS:
        return None
    p_up, n_rows = _predict(closes[-TRAINING_WINDOW_BARS:])
    if p_up is None:
        return None
    direction = decide_from_probability(p_up)
    if direction is None:
        return None
    features = ", ".join(FEATURE_NAMES)
    thesis = (
        f"{RULE_ID} v{RULE_VERSION}: knn15 (k=15) on F8 features "
        f"({features}), P(up)={p_up:.4f} from {n_rows} training rows "
        f"over the trailing {TRAINING_WINDOW_BARS} bars to entry bar "
        f"{entry_date} -> {direction.upper()}. Raw (uncalibrated) "
        f"knn15 probability."
    )
    return {"direction": direction, "p_up": p_up,
            "n_training_bars": TRAINING_WINDOW_BARS,
            "n_training_rows": n_rows, "entry_date": entry_date,
            "thesis": thesis}
