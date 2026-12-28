#!/usr/bin/env bash
set -euo pipefail
d=publication/fragments
raw=${1:-ledgers}
manifest="$PWD/$d/evidence/LEDGERS.sha256"
for component in fragments mixed front bounds joint lineage reconcile scoped revision reissue confirmation; do
    (cd "publication/$component" && sha256sum --quiet -c SHA256SUMS)
done
(cd "$raw" && sha256sum --quiet -c "$manifest")
cmp "$raw/summary.json" "$d/evidence/summary.json"
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.fragments.historical "$raw/historical.csv" |cmp - "$d/evidence/historical.json"
python -B -m publication.fragments.mutate |cmp - "$d/evidence/mutations.json"
scratch=$(mktemp -d)
python -B -m publication.fragments.audit "$raw" "$scratch/holds.csv" |cmp - "$d/evidence/audit.json"
cmp "$scratch/holds.csv" "$raw/holds.csv"
if [[ ${2:-} == --replay ]]; then
    python -B -m publication.fragments.batch "$scratch/replay"
    for name in fresh.jsonl summary.json; do cmp "$scratch/replay/$name" "$raw/$name"; done
fi
echo 'Fragment ledger and safety checks passed'
