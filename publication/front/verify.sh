#!/usr/bin/env bash
set -euo pipefail
d=publication/front
for dir in "$d" publication/bounds publication/joint publication/lineage publication/reconcile publication/scoped publication/revision publication/reissue publication/confirmation; do
   (cd "$dir" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m publication.bounds.ledger
python -B -m pytest -q -p no:cacheprovider "$d"
if [[ $# == 0 ]]; then
    scratch=$(mktemp -d)
    raw="$scratch/run"
    python -B -m publication.front.batch "$raw"
    cmp "$raw/summary.json" "$d/evidence/summary.json"
else
    raw=$1
fi
manifest="$PWD/$d/evidence/LEDGERS.sha256"
(cd "$raw" && sha256sum --quiet -c "$manifest")
python -B -m publication.front.recount "$raw"
python -B -m publication.front.compact "$raw" | cmp - "$d/evidence/paths.csv"
python -B -m publication.front.mutations | cmp - "$d/evidence/mutations.json"
python -B -m publication.front.twins "$raw" | cmp - "$d/evidence/twins.json"
