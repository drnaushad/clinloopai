#!/usr/bin/env bash
set -euo pipefail
dir=publication/upstream
(cd "$dir" && sha256sum --quiet -c SHA256SUMS)
python -B -m publication.upstream.run | cmp - "$dir/totals.json"
python -B -m publication.upstream.study | cmp - "$dir/practice.md"
node "$dir/replicate.mjs"
python -B -m pytest -p no:cacheprovider -q "$dir"
