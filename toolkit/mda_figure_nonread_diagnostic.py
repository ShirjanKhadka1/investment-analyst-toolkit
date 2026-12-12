"""Figure-rule non-read diagnostic — Round 23, PR 23.3, protocol §23.3.

The 22.3 body read measured figure 4/30, combined 24/30,
lexicon 26/30 over 30 chunks (6 exhibits x 5). The figure
rule is the strictest of the three, and this module answers,
with evidence, why 26 of 30 chunks do not read — it does NOT
change the rule.

Scope: re-chunk the frozen MD&A (``examples/annual-mda-*.json``,
``mda_text``) EXACTLY as 22.3 (chars 600-10,600, fixed
2,000-character chunks 1-5), re-run the FROZEN scorers
(negation-aware lexicon 16.2 + unified figure rule 17.1 +
20.3 spelled-out rule, channel (a) only, combined via 18.1),
and classify every non-reading chunk by cause:

(a) no percentage token and no direction word in the chunk;
(b) percentage token(s) present, no direction word;
(c) direction word(s) present, no percentage token;
(d) both present but the rule returns None, with the
    sub-cause stated.

Cause (a) is read as the neither-present cell: the
protocol's (c) names the direction-present / no-percentage
cell, so (a) and (c) partition the no-percentage chunks
between them — otherwise (c) would be a subset of (a) and
the counts would not partition.

Sanity gate, run FIRST: the diagnostic re-runs the 22.3
body read and compares it chunk by chunk against the
PUBLISHED 22.3 record (``docs/personas-team-eval-results.json``,
``round_22_3``) — chunk text plus all three scores per
chunk, the read-rate totals, and the four figure reads. If
the gate does not pass, the outcome is
``"reproduction_failed"`` and NO classification is
published — never classify from a divergent run.

The gate compares only the chunks the published record
covers (the intersection): at build time that is all 30
chunks; at rebase onto 23.2's merge, exhibits that land
after 22.3 (JPM, PG) add chunks the published record never
saw, and those are classified fresh (``n_new_chunks``) while
the gate still checks the 30 published chunks exactly.
Counts are reported per run, never copied from the
build-time run.

Round 25.1 extension (protocol §25.1): the same
diagnostic runs the 24.2 scope — ``run_figure_nonread_
diagnostic`` takes the optional body-read scope
(``body_order`` / ``exhibit_as_of`` / ``expected_chunks``
/ ``protocol`` / ``shortfall_note``) and the published
record to gate against (``published``, default the 22.3
record) with its label (``gate_label``, default "22.3").
The defaults are the 23.3 call above and are NOT
rewritten: the 25.1 run passes the 24.2 scope, the
published 24.2 body and gate label "24.2", and classifies
the 40-chunk post-HTML-fix baseline — PG's and MSFT's
chunks for the first time. The rule itself is untouched
in 25.1: the M3 amendment records the widening as NOT
adopted, so the diagnostic's output is a classification
plus a documented negative result, not a re-score.

The (d) sub-causes, named from the frozen rule's own
structure (``toolkit.figure_sentiment._same_title_change``,
channel (a) only — the sequential comparison never runs
with ``previous_title=None``). There are exactly two ways
channel (a) returns None when both token kinds are
present:

- "window": no direction word within ``DIRECTION_WINDOW``
  (3 tokens) of any percentage token — the rule scans
  percentage tokens in order and skips every one whose
  neighbourhood holds no direction word. The nearest
  direction-word distance is recorded, so the miss is
  measured, not asserted.
- "noise_band": the FIRST percentage token carrying a
  direction word is below the 1% noise band
  (``magnitude_band`` returns None), so the rule returns
  None at that token and never looks at a later one.

The protocol's other two candidates are answered, not
assumed:

- "range guard": structurally impossible for a channel-(a)
  non-read. The guard (17.1 rule 2) excludes currency
  figures from metric attachment; channel (a) is defined
  on the percentage + direction word alone and requires
  no figure at all — so no chunk can fail (a) because of
  it. It never appears as a sub-cause.
- "first-match is a non-figure token": no frozen chunk
  exhibits it as a distinct mechanism. Every percentage
  token IS a figure token for channel (a); the first
  percentage token in each (d) chunk simply has no
  direction word within 3 tokens — which is the window
  sub-cause above.

An "other" sub-cause exists as a defensive branch only:
it records the frozen rule's own ``figure_reason`` and is
counted separately. On the frozen run it must be 0 — the
two paths above are exhaustive for channel (a) — and the
tests pin that.

Round 26.3 extension (protocol §26.3):
``check_reproduction_with_allowed_conversions`` runs the
same gate as ``check_reproduction`` but with a
pre-registered list of allowed conversions — the one
intended combined move (AAPL chunk 3, None → the
direction sign as computed) is recorded, not counted as
a mismatch, and the published totals are adjusted by
exactly that move. Any other mismatch, a missing
allowed conversion, or a totals mismatch after the
adjustment fails the gate. The 23.3 classification
itself is UNCHANGED: it classifies the figure rule,
which does not move.

The matcher is the frozen rule's own: the percentage
tokens and direction words are found with
``toolkit.figure_sentiment``'s tokenizer, token kinds and
direction-word list (the 20.3 matcher: number + "%" /
"percent" / "per cent"; the 17.1 list plus "rose"). The
diagnostic imports those helpers rather than copying the
regex, so the classification can never drift from the rule
it diagnoses. The scorer files are UNTOUCHED — this module
only reads through them.

Pure functions, stdlib only (plus the live scorer
modules). No network anywhere: every function reads
passed-in text or committed fixtures.
"""

from __future__ import annotations

import json
from pathlib import Path

from toolkit import figure_sentiment as figure_mod
from toolkit import headlines as headlines_mod
from toolkit import mda_body_read as body_mod

# The four figure reads the 22.3 body read published
# (ticker, chunk, percent token, direction word, magnitude):
# the reproduction gate checks each one explicitly.
EXPECTED_FIGURE_READS = (
    ("NVDA", 4, "65%", "up", "large"),
    ("NVDA", 5, "41%", "up", "large"),
    ("META", 2, "22%", "increase", "large"),
    ("META", 3, "6%", "increase", "medium"),
)

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
EVAL_RESULTS = ROOT / "docs" / "personas-team-eval-results.json"

# Cause labels (protocol §23.3 (a)-(d)).
CAUSE_NO_TOKENS = "a"
CAUSE_PERCENT_ONLY = "b"
CAUSE_DIRECTION_ONLY = "c"
CAUSE_BOTH_PRESENT = "d"

# (d) sub-cause keys: "window" (no direction word within
# DIRECTION_WINDOW of any percentage token), "noise_band"
# (first direction-carrying percentage below the 1% noise
# band), "other" (defensive; must be 0 on the frozen run).
D_SUBCAUSE_WINDOW = "window"
D_SUBCAUSE_NOISE_BAND = "noise_band"
D_SUBCAUSE_OTHER = "other"


def analyse_chunk_text(chunk_text):
    """Token evidence for one chunk, from the frozen rule's
    own machinery: the 20.3 percentage-token matcher and
    the 17.1 direction-word list (plus "rose").

    Returns the percentage tokens (texts, in chunk order),
    the direction words (lowercased, in chunk order), the
    nearest token distance between any percentage token and
    any direction word (None when either list is empty),
    and the FIRST percentage token (in chunk order) carrying
    a direction word within ``DIRECTION_WINDOW`` tokens —
    the token the rule itself would decide on — with its
    value, its direction word and the distance (None when
    no percentage token carries one)."""
    tokens = figure_mod._tokenize(chunk_text or "")
    kinds = [figure_mod._token_kind(token) for token in tokens]
    percent_idx = [i for i, kind in enumerate(kinds)
                   if kind == "percent"]
    direction_idx = [
        i for i, token in enumerate(tokens)
        if kinds[i] == "word"
        and token.text.lower() in figure_mod.DIRECTION_WORDS]
    percent_tokens = [tokens[i].text for i in percent_idx]
    direction_words = [tokens[i].text.lower()
                       for i in direction_idx]
    nearest_distance = None
    if percent_idx and direction_idx:
        nearest_distance = min(
            abs(d - p) for p in percent_idx for d in direction_idx)
    first_carrying = None
    for p in percent_idx:
        near = [d for d in direction_idx
                if 0 < abs(d - p) <= figure_mod.DIRECTION_WINDOW]
        if not near:
            continue
        nearest = min(near, key=lambda d: (abs(d - p), d))
        first_carrying = {
            "percent_token": tokens[p].text,
            "value": figure_mod._percent_value(tokens[p].text),
            "direction_word": tokens[nearest].text.lower(),
            "distance": abs(nearest - p),
        }
        break
    return {
        "percent_tokens": percent_tokens,
        "direction_words": direction_words,
        "nearest_direction_distance": nearest_distance,
        "first_direction_carrying_percent": first_carrying,
    }


def classify_chunk(chunk_text, score_figure, figure_reason=None):
    """Classify one chunk by why the figure rule does (or
    does not) read it.

    ``score_figure`` is the FROZEN rule's score for the
    chunk (``None`` when it does not read). A chunk that
    reads is not classified: ``reads`` is True, ``cause``
    is None. A non-reading chunk gets cause (a), (b), (c)
    or (d) per the protocol, with the sub-cause stated —
    for (d), the ``d_subcause`` key ("window" /
    "noise_band" / "other") plus the human-readable
    ``sub_cause``. The token evidence from
    ``analyse_chunk_text`` is carried on every row so the
    classification is auditable from the row alone."""
    analysis = analyse_chunk_text(chunk_text)
    row = {
        "reads": score_figure is not None,
        "cause": None,
        "sub_cause": None,
        "d_subcause": None,
        "percent_tokens": analysis["percent_tokens"],
        "direction_words": analysis["direction_words"],
        "nearest_direction_distance": analysis[
            "nearest_direction_distance"],
        "first_direction_carrying_percent": analysis[
            "first_direction_carrying_percent"],
    }
    if score_figure is not None:
        return row
    percent_tokens = analysis["percent_tokens"]
    direction_words = analysis["direction_words"]
    if not percent_tokens and not direction_words:
        row["cause"] = CAUSE_NO_TOKENS
        row["sub_cause"] = (
            "no percentage token and no direction word "
            "in the chunk")
        return row
    if percent_tokens and not direction_words:
        row["cause"] = CAUSE_PERCENT_ONLY
        row["sub_cause"] = (
            "percentage token(s) present, no direction "
            "word in the chunk")
        return row
    if direction_words and not percent_tokens:
        row["cause"] = CAUSE_DIRECTION_ONLY
        row["sub_cause"] = (
            "direction word(s) present, no percentage "
            "token in the chunk")
        return row
    # Both present but the rule returns None.
    row["cause"] = CAUSE_BOTH_PRESENT
    carrying = analysis["first_direction_carrying_percent"]
    if carrying is None:
        row["d_subcause"] = D_SUBCAUSE_WINDOW
        row["sub_cause"] = (
            "no direction word within "
            f"{figure_mod.DIRECTION_WINDOW} tokens of any "
            "percentage token (nearest: "
            f"{analysis['nearest_direction_distance']} tokens)")
        return row
    if figure_mod.magnitude_band(carrying["value"]) is None:
        row["d_subcause"] = D_SUBCAUSE_NOISE_BAND
        row["sub_cause"] = (
            "first direction-carrying percentage below "
            "the 1% noise band "
            f"({carrying['percent_token']})")
        return row
    row["d_subcause"] = D_SUBCAUSE_OTHER
    row["sub_cause"] = (
        "both present and the rule returns None for an "
        f"unclassified reason: {figure_reason}")
    return row


def load_published_round_22_3(root=ROOT):
    """The published 22.3 record — the reproduction target,
    read, never edited."""
    data = json.loads(
        (Path(root) / "docs"
         / "personas-team-eval-results.json").read_text(
             encoding="utf-8"))
    return data["round_22_3"]


def load_published_round_23_2_body(root=ROOT):
    """The published 23.2 body record (35 chunks) — the
    frozen re-eval target for the 23.2 scope, read, never
    edited."""
    data = json.loads(
        (Path(root) / "docs"
         / "personas-team-eval-results.json").read_text(
             encoding="utf-8"))
    return data["round_23_2"]["body"]


def load_published_round_24_2_body(root=ROOT):
    """The published 24.2 body record (40 chunks, the
    post-HTML-fix baseline) — the reproduction target for
    the 25.1 scope, read, never edited."""
    data = json.loads(
        (Path(root) / "docs"
         / "personas-team-eval-results.json").read_text(
             encoding="utf-8"))
    return data["round_24_2"]["body"]


def load_published_round_26_2_body(root=ROOT):
    """The published 26.2 body record (45 chunks, the
    NFLX-extended baseline) — the frozen re-eval target for
    the 26.2 scope, read, never edited."""
    data = json.loads(
        (Path(root) / "docs"
         / "personas-team-eval-results.json").read_text(
             encoding="utf-8"))
    return data["round_26_2"]["body"]


def _published_chunk_map(published):
    """{(ticker, chunk): row} for every scored chunk in the
    published 22.3 record."""
    mapping = {}
    for exhibit in published.get("per_exhibit") or []:
        if exhibit.get("status") != "scored":
            continue
        for chunk in exhibit.get("chunks") or []:
            mapping[(exhibit["ticker"], chunk["chunk"])] = chunk
    return mapping


def _rerun_chunk_map(rerun):
    """{(ticker, chunk): row} for every scored chunk in a
    fresh body read."""
    mapping = {}
    for exhibit in rerun.get("per_exhibit") or []:
        if exhibit.get("status") != "scored":
            continue
        for chunk in exhibit.get("chunks") or []:
            mapping[(exhibit["ticker"], chunk["chunk"])] = chunk
    return mapping


def check_reproduction(rerun, published):
    """The sanity gate: does the fresh body read reproduce
    the published 22.3 reads EXACTLY?

    Compared, over the chunks the published record covers:
    chunk text plus all three scores per chunk; the
    read-rate totals over those chunks; and the four figure
    reads, explicitly (percent token, direction word,
    magnitude, score). Chunks in the fresh run that the
    published record never saw (exhibits landing after
    22.3) are reported as ``new_chunks`` — they are
    classified fresh, never gate-checked against a record
    that predates them. Returns the gate dict; ``passed``
    is True only when every check holds."""
    published_map = _published_chunk_map(published)
    rerun_map = _rerun_chunk_map(rerun)
    mismatches = []
    for key in sorted(published_map):
        rerun_chunk = rerun_map.get(key)
        if rerun_chunk is None:
            mismatches.append(
                {"ticker": key[0], "chunk": key[1],
                 "field": "chunk",
                 "published": "present",
                 "rerun": "missing"})
            continue
        published_chunk = published_map[key]
        for field in ("chunk_text", "score_lexicon_negation",
                      "score_figure", "combined_score"):
            if rerun_chunk[field] != published_chunk[field]:
                mismatches.append(
                    {"ticker": key[0], "chunk": key[1],
                     "field": field,
                     "published": published_chunk[field],
                     "rerun": rerun_chunk[field]})
    totals_match = True
    total_fields = []
    for field, published_total in (
            ("n_figure_non_none", published.get(
                "n_figure_non_none")),
            ("n_combined_non_none", published.get(
                "n_combined_non_none")),
            ("n_lexicon_non_none", published.get(
                "n_lexicon_non_none"))):
        score_field = {
            "n_figure_non_none": "score_figure",
            "n_combined_non_none": "combined_score",
            "n_lexicon_non_none": "score_lexicon_negation",
        }[field]
        rerun_total = sum(
            1 for key in published_map
            if key in rerun_map
            and rerun_map[key][score_field] is not None)
        total_fields.append(
            {"field": field, "published": published_total,
             "rerun": rerun_total,
             "match": rerun_total == published_total})
        if rerun_total != published_total:
            totals_match = False
    figure_reads = []
    figure_reads_match = True
    for ticker, chunk_no, token, word, magnitude in (
            EXPECTED_FIGURE_READS):
        chunk = rerun_map.get((ticker, chunk_no))
        evidence = (chunk or {}).get("figure_evidence") or {}
        match = (
            chunk is not None
            and chunk.get("score_figure") == 1.0
            and evidence.get("percent_token") == token
            and evidence.get("direction_word") == word
            and chunk.get("figure_magnitude") == magnitude)
        figure_reads.append(
            {"ticker": ticker, "chunk": chunk_no,
             "percent_token": token, "direction_word": word,
             "magnitude": magnitude, "match": match})
        if not match:
            figure_reads_match = False
    new_chunks = sorted(set(rerun_map) - set(published_map))
    passed = (not mismatches and totals_match
              and figure_reads_match)
    return {
        "passed": passed,
        "n_published_chunks": len(published_map),
        "n_checked": len(published_map),
        "n_mismatches": len(mismatches),
        "mismatches": mismatches,
        "totals": total_fields,
        "totals_match": totals_match,
        "figure_reads": figure_reads,
        "figure_reads_match": figure_reads_match,
        "n_new_chunks": len(new_chunks),
        "new_chunks": [
            {"ticker": ticker, "chunk": chunk_no}
            for ticker, chunk_no in new_chunks],
    }


def check_reproduction_with_allowed_conversions(
        rerun, published, allowed_conversions):
    """The frozen re-eval gate with pre-registered allowed
    conversions (Round 26, PR 26.3, protocol §26.3).

    ``allowed_conversions`` is a list of dicts, each naming
    one intended move: ``ticker``, ``chunk``, ``field``
    and the PUBLISHED value (``published``). A mismatch on
    exactly that chunk/field whose published value matches
    the entry is recorded as an allowed conversion — with
    the rerun value taken from the run, never typed — not
    a mismatch. Every other mismatch fails the gate, as
    does a missing allowed conversion (the intended move
    did not happen) or a totals mismatch after adjusting
    the published totals by the allowed conversions (a
    combined_score conversion from None to a score moves
    the combined total by exactly +1). The figure reads
    must still match exactly. Returns the gate dict;
    ``passed`` is True only when every check holds.
    """
    base = check_reproduction(rerun, published)
    allowed_by_key = {
        (entry["ticker"], entry["chunk"], entry["field"]): entry
        for entry in allowed_conversions}
    allowed_matched = []
    unexpected = []
    for mismatch in base["mismatches"]:
        key = (mismatch["ticker"], mismatch["chunk"],
               mismatch["field"])
        entry = allowed_by_key.get(key)
        if (entry is not None
                and mismatch["published"] == entry["published"]):
            allowed_matched.append({
                "ticker": mismatch["ticker"],
                "chunk": mismatch["chunk"],
                "field": mismatch["field"],
                "published": mismatch["published"],
                "rerun": mismatch["rerun"],
            })
        else:
            unexpected.append(mismatch)
    matched_keys = {
        (row["ticker"], row["chunk"], row["field"])
        for row in allowed_matched}
    missing = [
        {"ticker": entry["ticker"], "chunk": entry["chunk"],
         "field": entry["field"],
         "published": entry["published"]}
        for entry in allowed_conversions
        if (entry["ticker"], entry["chunk"], entry["field"])
        not in matched_keys]
    score_field = {
        "n_figure_non_none": "score_figure",
        "n_combined_non_none": "combined_score",
        "n_lexicon_non_none": "score_lexicon_negation",
    }
    totals = []
    totals_match = True
    for total in base["totals"]:
        field = score_field[total["field"]]
        delta = 0
        for row in allowed_matched:
            if row["field"] != field:
                continue
            if (row["published"] is None
                    and row["rerun"] is not None):
                delta += 1
            elif (row["published"] is not None
                    and row["rerun"] is None):
                delta -= 1
        expected = total["published"] + delta
        match = total["rerun"] == expected
        totals.append({
            "field": total["field"],
            "published": total["published"],
            "rerun": total["rerun"],
            "expected": expected,
            "match": match,
        })
        if not match:
            totals_match = False
    passed = (not unexpected and not missing and totals_match
              and base["figure_reads_match"])
    return {
        "passed": passed,
        "n_published_chunks": base["n_published_chunks"],
        "n_checked": base["n_checked"],
        "n_mismatches": len(unexpected),
        "mismatches": unexpected,
        "allowed_conversions": allowed_matched,
        "n_allowed_conversions": len(allowed_matched),
        "missing_conversions": missing,
        "totals": totals,
        "totals_match": totals_match,
        "figure_reads": base["figure_reads"],
        "figure_reads_match": base["figure_reads_match"],
        "n_new_chunks": base["n_new_chunks"],
        "new_chunks": base["new_chunks"],
    }


def run_figure_nonread_diagnostic(root=ROOT, lexicon=None,
                                  published=None, body_order=None,
                                  exhibit_as_of=None,
                                  expected_chunks=None, protocol=None,
                                  shortfall_note=None,
                                  gate_label=None):
    """Re-run the body read, gate it against the published
    record, and classify every non-reading chunk.

    ``lexicon`` is the loaded (UNCHANGED) lexicon; when
    None it is loaded from the frozen fixture.
    ``published`` is the published record the gate checks
    against; when None it is the published 22.3 record.
    ``body_order`` / ``exhibit_as_of`` /
    ``expected_chunks`` / ``protocol`` / ``shortfall_note``
    select the body-read scope and are passed through to
    ``run_mda_body_read``; they default to the 22.3 scope
    above, so the default call reproduces the published
    23.3 diagnostic exactly. ``gate_label`` names the
    published record in the reason strings (default
    "22.3"). The Round 25.1 scope passes the 24.2 scope
    (``BODY_ORDER_24_2`` / ``EXHIBIT_AS_OF_24_2`` /
    ``EXPECTED_CHUNKS_24_2`` / ``SHORTFALL_NOTE_24_2``)
    with ``published`` the published 24.2 body and
    ``gate_label`` "24.2" — the 40-chunk post-HTML-fix
    baseline; the 23.3 defaults are NOT rewritten to
    force 35 or 40.

    The gate runs FIRST: when it fails the outcome is
    ``"reproduction_failed"``, the classification is empty
    (no per-chunk rows at all), and the reason names the
    divergence — never classify from a divergent run.

    Returns the diagnostic result: the reproduction gate,
    the per-exhibit classification table (one row per
    chunk, reading chunks carried with ``reads`` True and
    no cause), the cause counts, the (d) sub-cause counts,
    and the outcome ``"classified"`` when the gate passed
    and every non-reading chunk is classified."""
    if lexicon is None:
        lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    if published is None:
        published = load_published_round_22_3(root)
    if protocol is None:
        protocol = "docs/round-23-protocol.md §23.3"
    if gate_label is None:
        gate_label = "22.3"
    resolved_order = body_order or body_mod.BODY_ORDER
    rerun = body_mod.run_mda_body_read(
        root, lexicon, body_order=body_order,
        exhibit_as_of=exhibit_as_of,
        expected_chunks=expected_chunks, protocol=protocol,
        shortfall_note=shortfall_note)
    gate = check_reproduction(rerun, published)
    base = {
        "protocol": protocol,
        "reproduction_gate": gate,
        "per_exhibit": [],
        "n_exhibits": 0,
        "n_scored": 0,
        "n_unknown": 0,
        "n_chunks": 0,
        "n_new_chunks": gate["n_new_chunks"],
        "n_reading": 0,
        "n_nonreading": 0,
        "cause_counts": {CAUSE_NO_TOKENS: 0,
                         CAUSE_PERCENT_ONLY: 0,
                         CAUSE_DIRECTION_ONLY: 0,
                         CAUSE_BOTH_PRESENT: 0},
        "d_subcause_counts": {D_SUBCAUSE_WINDOW: 0,
                              D_SUBCAUSE_NOISE_BAND: 0,
                              D_SUBCAUSE_OTHER: 0},
        "complete": False,
        "outcome": "reproduction_failed",
        "reason": "",
        "finding": "",
    }
    if not gate["passed"]:
        first = gate["mismatches"][0] if gate["mismatches"] else None
        detail = ""
        if first is not None:
            detail = (
                f"first mismatch: {first['ticker']} chunk "
                f"{first['chunk']} field {first['field']!r}: "
                f"published {first['published']!r}, rerun "
                f"{first['rerun']!r}")
        elif not gate["totals_match"]:
            bad = next(t for t in gate["totals"]
                       if not t["match"])
            detail = (
                f"read-rate total mismatch: "
                f"{bad['field']} published {bad['published']}, "
                f"rerun {bad['rerun']}")
        elif not gate["figure_reads_match"]:
            bad = next(r for r in gate["figure_reads"]
                       if not r["match"])
            detail = (
                f"figure read mismatch: {bad['ticker']} chunk "
                f"{bad['chunk']} expected "
                f"{bad['percent_token']!r} "
                f"{bad['direction_word']!r}")
        base["reason"] = (
            "reproduction gate FAILED: the fresh body read "
            f"does not reproduce the published {gate_label} "
            f"reads — "
            f"{gate['n_mismatches']} per-chunk mismatch(es) "
            f"over {gate['n_checked']} published chunks; "
            f"no classification published. {detail}")
        base["finding"] = base["reason"]
        return base
    per_exhibit = []
    n_reading = 0
    n_nonreading = 0
    cause_counts = {CAUSE_NO_TOKENS: 0, CAUSE_PERCENT_ONLY: 0,
                    CAUSE_DIRECTION_ONLY: 0, CAUSE_BOTH_PRESENT: 0}
    d_subcause_counts = {D_SUBCAUSE_WINDOW: 0,
                         D_SUBCAUSE_NOISE_BAND: 0,
                         D_SUBCAUSE_OTHER: 0}
    for exhibit in rerun["per_exhibit"]:
        zero_counts = {CAUSE_NO_TOKENS: 0, CAUSE_PERCENT_ONLY: 0,
                       CAUSE_DIRECTION_ONLY: 0,
                       CAUSE_BOTH_PRESENT: 0}
        base_row = {
            "ticker": exhibit["ticker"],
            "mda_status": exhibit["mda_status"],
            "status": exhibit["status"],
            "reason": exhibit["reason"],
            "chunks": None,
            "n_chunks": 0,
            "n_reading": 0,
            "n_nonreading": 0,
            "cause_counts": zero_counts,
        }
        if exhibit["status"] != "scored":
            per_exhibit.append(base_row)
            continue
        chunks = []
        row_counts = {CAUSE_NO_TOKENS: 0, CAUSE_PERCENT_ONLY: 0,
                      CAUSE_DIRECTION_ONLY: 0,
                      CAUSE_BOTH_PRESENT: 0}
        for chunk in exhibit["chunks"]:
            classified = classify_chunk(
                chunk["chunk_text"], chunk["score_figure"],
                figure_reason=chunk["figure_reason"])
            chunks.append({
                "ticker": exhibit["ticker"],
                "chunk": chunk["chunk"],
                "char_start": chunk["char_start"],
                "char_end": chunk["char_end"],
                "chunk_length": chunk["chunk_length"],
                "chunk_text": chunk["chunk_text"],
                "score_figure": chunk["score_figure"],
                "figure_reason": chunk["figure_reason"],
                **classified,
            })
            if classified["reads"]:
                n_reading += 1
                base_row["n_reading"] += 1
            else:
                n_nonreading += 1
                base_row["n_nonreading"] += 1
                cause_counts[classified["cause"]] += 1
                row_counts[classified["cause"]] += 1
                if classified["cause"] == CAUSE_BOTH_PRESENT:
                    d_subcause_counts[
                        classified["d_subcause"]] += 1
        base_row["chunks"] = chunks
        base_row["n_chunks"] = len(chunks)
        base_row["cause_counts"] = row_counts
        per_exhibit.append(base_row)
    n_chunks = sum(row["n_chunks"] for row in per_exhibit)
    n_scored = sum(1 for row in per_exhibit
                   if row["status"] == "scored")
    n_unknown = sum(1 for row in per_exhibit
                    if row["status"] == "unknown")
    complete = (
        len(per_exhibit) == len(resolved_order)
        and {row["ticker"] for row in per_exhibit}
        == set(resolved_order))
    base.update({
        "per_exhibit": per_exhibit,
        "n_exhibits": len(per_exhibit),
        "n_scored": n_scored,
        "n_unknown": n_unknown,
        "n_chunks": n_chunks,
        "n_reading": n_reading,
        "n_nonreading": n_nonreading,
        "cause_counts": cause_counts,
        "d_subcause_counts": d_subcause_counts,
        "complete": complete,
        "outcome": "classified",
        "reason": (
            f"figure-rule non-read diagnostic published for "
            f"all {len(per_exhibit)} surveyed exhibits "
            f"({n_scored} scored, {n_unknown} UNKNOWN with "
            f"20.1/21.1 reasons; {n_chunks} chunk reads, "
            f"{gate['n_new_chunks']} new since the published "
            f"{gate_label} record): {n_nonreading} non-reading "
            f"chunks classified — (a) "
            f"{cause_counts[CAUSE_NO_TOKENS]}, (b) "
            f"{cause_counts[CAUSE_PERCENT_ONLY]}, (c) "
            f"{cause_counts[CAUSE_DIRECTION_ONLY]}, (d) "
            f"{cause_counts[CAUSE_BOTH_PRESENT]}"),
        "finding": (
            f"over {n_chunks} chunks from {n_scored} scored "
            f"exhibits: figure reads {n_reading}, non-reading "
            f"{n_nonreading} — (a) no percentage token and "
            f"no direction word "
            f"{cause_counts[CAUSE_NO_TOKENS]}, (b) "
            f"percentage token(s) present, no direction word "
            f"{cause_counts[CAUSE_PERCENT_ONLY]}, (c) "
            f"direction word(s) present, no percentage "
            f"token "
            f"{cause_counts[CAUSE_DIRECTION_ONLY]}, (d) both "
            f"present but the rule returns None "
            f"{cause_counts[CAUSE_BOTH_PRESENT]} "
            f"(window "
            f"{d_subcause_counts[D_SUBCAUSE_WINDOW]}, noise "
            f"band "
            f"{d_subcause_counts[D_SUBCAUSE_NOISE_BAND]}, "
            f"other "
            f"{d_subcause_counts[D_SUBCAUSE_OTHER]})"),
    })
    return base
