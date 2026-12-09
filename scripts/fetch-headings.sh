#!/usr/bin/env bash
# Downloads the sources of the section headings, in the versions Lexifina's build read
# (lean-us-law REPRODUCE.md), to ../ext/headings (outside the repo), then builds
# data/headings.json. About 1.4 GB. Needs curl and python3 (with lxml for the check).
#   U.S. Code   release point 119-149, Office of the Law Revision Counsel (hash-checked)
#   CFR         eCFR full XML and structure JSON at 2026-12-03
#   Statutes    public laws of the 119th Congress, govinfo bulk data (the file grows as
#               laws are enacted; the headings of laws already in it do not change)
#   Names cut at 120 characters in Lexifina's Lean files: Federal Register API titles
# Then: python3 scripts/build_web.py and python3 scripts/build_data.py carry the
# headings into site-data/, and scripts/verify_headings.py checks them.
set -euo pipefail
cd "$(dirname "$0")/.."
DEST="${HEADINGS_SRC:-$(cd .. && pwd)/ext/headings}"
RAW="${LEAN_US_LAW:-$(cd .. && pwd)/ext/raw}"
mkdir -p "$DEST/ecfr/full" "$DEST/ecfr/struct"
USC="$DEST/xml_uscAll@119-149.zip"
[ -s "$USC" ] || curl -fsS --retry 3 -o "$USC" "https://uscode.house.gov/download/releasepoints/us/pl/119/149/xml_uscAll@119-149.zip"
echo "7ead045c77299322311192edd8c93d282af0ba1634f9721600d81128e6e7d0b0  $USC" | sha256sum -c -
PL="$DEST/PLAW-119-public.zip"
[ -s "$PL" ] || curl -fsS --retry 3 -o "$PL" "https://www.govinfo.gov/bulkdata/PLAW/119/public/PLAW-119-public.zip"
python3 scripts/fetch_ecfr.py "$DEST/ecfr/full" 40
for t in $(seq 1 50); do
  f="$DEST/ecfr/struct/title-$t.json"
  [ -s "$f" ] || curl -fsS --compressed --retry 3 -o "$f" "https://www.ecfr.gov/api/versioner/v1/structure/2026-12-03/title-$t.json" || rm -f "$f"
done
python3 scripts/fetch_fr_titles.py "$RAW" data/fr_titles.json
python3 scripts/build_headings.py "$USC" "$DEST/ecfr/full" "$PL" "$RAW" data/fr_titles.json data/headings.json
echo "Wrote data/headings.json. Next: LEAN_US_LAW=$RAW python3 scripts/build_web.py; python3 scripts/build_data.py"
