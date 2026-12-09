#!/usr/bin/env bash
# Downloads Lexifina's published results (CC0) into data/, pinned to one commit
# of lexifina/lean-us-law so every figure on the site traces to a fixed release.
# To move to a newer release, change COMMIT, rerun this script and
# scripts/build_data.py, and check the build's output.
set -euo pipefail
cd "$(dirname "$0")/.."
COMMIT="715f0c4dc28b577fc60adf6a6a27e456bdeb356d"   # 8 Dec 2026
base="https://raw.githubusercontent.com/lexifina/lean-us-law/$COMMIT"
mkdir -p data
get() { echo "Downloading $1"; curl -fsSL "$base/$1" -o "data/$2"; }
get results/faults.csv     faults.csv
get results/summary.json   results_summary.json
get results/SCHEMA.md      SCHEMA.md
get data/summary.json      build_summary.json
get README.md              lean-us-law-README.md
echo "$COMMIT" > data/COMMIT
echo "Done. Files are in data/."
