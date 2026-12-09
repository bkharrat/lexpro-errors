#!/usr/bin/env bash
# Downloads Lexifina's published fault list (CC0) into data/.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data
base="https://raw.githubusercontent.com/lexifina/lean-us-law/main/results"
for f in faults.csv logical.csv SCHEMA.md README.md; do
  echo "Downloading $f"
  curl -fsSL "$base/$f" -o "data/$f"
done
echo "Done. Files are in data/."
