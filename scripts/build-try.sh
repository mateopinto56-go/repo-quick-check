#!/usr/bin/env bash
# Adds the page where people try the tool in the browser to _site/try. scripts/build-pages.sh runs it last.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir _site/try
cp try/* _site/try/
# no import may be left that a browser cannot resolve
if grep -rnE "^[^/]*(from|import) ?['\"][^.'\"]" --include='*.js' _site/try; then echo 'An import that the browser cannot load'; exit 1; fi
