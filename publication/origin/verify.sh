#!/usr/bin/env bash
set -euo pipefail
dir=publication/origin
(cd "$dir" && sha256sum --quiet -c SHA256SUMS)
scratch=$(mktemp -d)
python -B -m publication.origin.run "$scratch/results"
for f in audit.json summary.json decisions.jsonl; do
    cmp "$scratch/results/$f" "$dir/evidence/$f"
done
python -B -m publication.origin.continuity_run | cmp - "$dir/evidence/continuity.json"
python -B -m publication.origin.boundary | cmp - "$dir/evidence/boundary.json"
python -B -m pytest -q -p no:cacheprovider "$dir"
