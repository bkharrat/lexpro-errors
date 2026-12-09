#!/usr/bin/env bash
# Downloads the structure, references and rules layers of lexifina/lean-us-law
# (about 1.1 GB of Lean files) at the same pinned commit as fetch-data.sh, and
# checks every file against its git hash. scripts/build_web.py reads them.
# Needs git, curl and xargs. Output goes to ../ext/raw (outside the repo).
set -euo pipefail
cd "$(dirname "$0")/.."
COMMIT="715f0c4dc28b577fc60adf6a6a27e456bdeb356d"
DEST="${LEAN_US_LAW:-$(cd .. && pwd)/ext/raw}"
TREE="$(mktemp -d)"
git clone -q --filter=blob:none --no-checkout https://github.com/lexifina/lean-us-law "$TREE"
git -C "$TREE" ls-tree -r "$COMMIT" \
  | awk -F'\t' '$2 ~ /^UsLaw\/(Usc|Cfr|Const|Stat|Pres|Guid|Scotus|Rules)(\/|\.lean)/ {split($1,a," "); print a[3]"\t"$2}' > "$TREE/want.tsv"
echo "Downloading $(wc -l < "$TREE/want.tsv") files to $DEST"
cut -f2 "$TREE/want.tsv" | xargs -P 16 -I{} sh -c '
  out="$0/{}"; [ -s "$out" ] && exit 0; mkdir -p "$(dirname "$out")"
  curl -fsS --retry 3 "https://raw.githubusercontent.com/lexifina/lean-us-law/$1/{}" -o "$out"' "$DEST" "$COMMIT"
bad=$(cd "$DEST" && cut -f2 "$TREE/want.tsv" | git hash-object --stdin-paths | paste "$TREE/want.tsv" - | awk -F'\t' '$1!=$3' | wc -l)
rm -rf "$TREE"
[ "$bad" -eq 0 ] || { echo "$bad files do not match their git hash; rerun to fetch them again"; exit 1; }
echo "All files match commit $COMMIT. Run: LEAN_US_LAW=$DEST python3 scripts/build_web.py"
