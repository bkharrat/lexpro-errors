#!/usr/bin/env bash
# Build step for Cloudflare Pages: copies only the files the site serves into dist/,
# so the build scripts, notes and README stay in the repo but off the website.
# Cloudflare Pages settings: build command "bash scripts/cf-build.sh", output directory "dist".
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist && mkdir dist
cp -R index.html 404.html _headers js fonts site-data dist/
echo "dist: $(find dist -type f | wc -l) files, $(du -sh dist | cut -f1)"
