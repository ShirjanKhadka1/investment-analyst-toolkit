"""Record the in-window EDGAR headlines for the SAP personas team run.

Round 12, PR 12.2. Derives the headline recording from the
committed 12.2 SAP fixture (``examples/real-sap-2026-11-27.json``)
and writes ``examples/headlines-sap-2026-11-27.json``. The
underlying data was fetched once by
``scripts/fetch_real_sap_dossier.py`` (EDGAR ``fetch_submissions``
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

What the recording shows: SAP's most recent filing before as_of
is the 2026-10-26 6-K — 32 days before as_of, outside the 30-day
window — so the in-window set is EMPTY. That is the honest
finding, recorded here, not a missing fetch: a foreign filer that
reports by 6-K can go a whole 30-day window with no headline,
and the sentiment stays NO HEADLINES on this run.

Usage:
  python3 scripts/fetch_headlines_sap.py [--output PATH]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-11-27"
SAP_FIXTURE = ROOT / "examples" / "real-sap-2026-11-27.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    parser.add_argument("--as-of", default=None,
                        help="as-of date YYYY-MM-DD "
                        f"(default: {AS_OF})")
    parser.add_argument("--input", default=None,
                        help="SAP dossier recording path "
                        f"(default: {SAP_FIXTURE})")
    args = parser.parse_args(argv)
    as_of = args.as_of or AS_OF
    input_path = Path(args.input) if args.input else SAP_FIXTURE
    output = (Path(args.output) if args.output else
              ROOT / "examples" / f"headlines-sap-{as_of}.json")

    sap = json.loads(input_path.read_text(encoding="utf-8"))
    if sap["as_of"] != as_of:
        raise RuntimeError(
            f"SAP fixture as_of {sap['as_of']} != {as_of}")
    found = headlines_mod.filings_to_headlines(
        sap["submissions"], as_of)

    fixture = {
        "as_of": as_of,
        "cik": sap["cik"],
        "company_name": sap["company_name"],
        "ticker": sap["ticker"],
        "derived_from": (
            "examples/real-sap-2026-11-27.json (12.2 EDGAR "
            "submissions recording, fetched by "
            "scripts/fetch_real_sap_dossier.py; the submissions "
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

    print(f"headlines — as_of {as_of}, "
          f"in-window {headlines_mod.FRESHNESS_DAYS} days")
    if not found:
        print("  (none: most recent 6-K 2026-10-26 is 32 days "
              "before as_of, outside the 30-day window)")
    for head in found:
        print(f"  {head['date']} {head['text']} "
              f"[{head['source']}]")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
