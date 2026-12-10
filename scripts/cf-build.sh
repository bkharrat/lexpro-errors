#!/usr/bin/env bash
# Build step for Cloudflare Pages: copies only the files the site serves into dist/,
# so the build scripts, notes and README stay in the repo but off the website.
# Cloudflare Pages settings: build command "bash scripts/cf-build.sh", output directory "dist".
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist && mkdir dist
cp -R index.html 404.html _headers favicon.svg favicon.ico apple-touch-icon.png og.jpg js fonts site-data dist/
# the script's address carries its own hash, so no browser can run an old script with a new page
h=$(sha256sum js/app.js | cut -c1-12)
grep -q 'src="js/app.js"' dist/index.html
sed -i "s#src=\"js/app.js\"#src=\"js/app.js?v=$h\"#" dist/index.html
grep -q "js/app.js?v=$h" dist/index.html
echo "dist: $(find dist -type f | wc -l) files, $(du -sh dist | cut -f1)"
