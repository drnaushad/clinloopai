#!/usr/bin/env bash
set -euo pipefail
d=publication/reissue
(cd "$d" && sha256sum --quiet -c SHA256SUMS)
(cd publication/confirmation && sha256sum --quiet -c SHA256SUMS)
python -B -m publication.reissue.check_counts
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.reissue.mutations | cmp - "$d/evidence/mutations.json"
scratch=$(mktemp -d)
python -B -m publication.reissue.run "$scratch/run"
for f in historical.jsonl fresh.jsonl summary.json; do
    cmp "$scratch/run/$f" "$d/evidence/$f"
done
