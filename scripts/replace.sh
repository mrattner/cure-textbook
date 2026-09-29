#!/usr/bin/env sh

set -euo pipefail

for F in OrganicJapanese-en/*.tex; do
  sed -i '' 's/---/ --- /g' $F
done
