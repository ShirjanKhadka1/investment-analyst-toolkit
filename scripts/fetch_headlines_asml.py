"""Record the in-window EDGAR headlines for the ASML personas team run.

Round 11, PR 11.2. Derives the headline recording from the
committed 11.2 ASML fixture (``examples/real-asml-2026-11-27.json``)
and writes ``examples/headlines-asml-2026-11-27.json``. The
underlying data was fetched once by
``scripts/fetch_real_asml_dossier.py`` (EDGAR ``fetch_submissions``
with a declared User-Agent); the submissions index for dates <=
as_of is append-only, so deriving from the committed recording
gives the identical in-window set a live re-fetch would — with no
network, no contact email, and a byte-identical re-run. Tests read
the recording, never the network.

What is recorded: the filer's 6-K filings (8-K for US filers)
dated within 30 days before as_of 2026-11-27, as headline text +
filed date + source, via ``toolkit.headlines.filings_to_headlines``.
No summary is written by the builder: the text is the filed form
and its standard SEC item titles.

What the recording shows: ASML's most recent filing before as_of
is the 2026-10-15 S-8 POS, and its most recent 6-K is 2026-10-14
— 44 days before as_of, outside the 30-day window — so the
in-window set is EMPTY. That is the honest finding, recorded
here, not a missing fetch: a foreign filer that reports by 6-K
can go a whole 30-day window with no headline, and the sentiment
stays NO HEADLINES on this run.

Usage:
  python3 scripts/fetch_headlines_asml.py [--output PATH]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-11-27"
ASML_FIXTURE = ROOT / "examples" / "real-asml-2026-11-27.json"
DEFAULT_OUTPUT = ROOT / "examples" / "headlines-asml-2026-11-27.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    args = parser.parse_args(argv)
    output = Path(args.output) if args.output else DEFAULT_OUTPUT

    asml = json.loads(ASML_FIXTURE.read_text(encoding="utf-8"))
    if asml["as_of"] != AS_OF:
        raise RuntimeError(
            f"ASML fixture as_of {asml['as_of']} != {AS_OF}")
    found = headlines_mod.filings_to_headlines(
        asml["submissions"], AS_OF)

    fixture = {
        "as_of": AS_OF,
        "cik": asml["cik"],
        "company_name": asml["company_name"],
        "ticker": asml["ticker"],
        "derived_from": (
            "examples/real-asml-2026-11-27.json (11.2 EDGAR "
            "submissions recording, fetched by "
            "scripts/fetch_real_asml_dossier.py; the submissions "
            "index for dates <= as_of is append-only, so this "
            "recording holds the identical in-window set a live "
            "re-fetch would)"),
        "freshness_days": headlines_mod.FRESHNESS_DAYS,
        "forms": list(headlines_mod.HEADLINE_FORMS),
        "source": headlines_mod.SOURCE_EDGAR,
        "headlines": found,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(fixture, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"headlines — as_of {AS_OF}, "
          f"in-window {headlines_mod.FRESHNESS_DAYS} days")
    if not found:
        print("  (none: most recent 6-K 2026-10-14 is 44 days "
              "before as_of, outside the 30-day window)")
    for head in found:
        print(f"  {head['date']} {head['text']} "
              f"[{head['source']}]")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
