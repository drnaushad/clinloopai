#!/usr/bin/env bash
set -euo pipefail
dir=publication/confirmation
(cd "$dir" && sha256sum --quiet -c SHA256SUMS)
scratch=$(mktemp -d)
python -B -m publication.confirmation.run "$scratch/results"
for f in audit.jsonl decisions.jsonl summary.json; do
    cmp "$scratch/results/$f" "$dir/evidence/$f"
done
python -B -m pytest -q -p no:cacheprovider "$dir"
python -B -m publication.confirmation.mutations | cmp - "$dir/evidence/mutations.json"
