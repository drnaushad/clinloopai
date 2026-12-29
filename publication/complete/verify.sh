#!/usr/bin/env bash
set -euo pipefail
d=publication/complete
raw=${1:-ledgers}
manifest="$PWD/$d/evidence/LEDGERS.sha256"
for component in complete paired priority branches fragments mixed front bounds joint lineage reconcile scoped revision reissue confirmation; do
    (cd "publication/$component" && sha256sum --quiet -c SHA256SUMS)
done
(cd "$raw" && sha256sum --quiet -c "$manifest")
cmp "$raw/summary.json" "$d/evidence/summary.json"
node publication/complete/recount-model.cjs |cmp - "$d/evidence/medllama-counts.json"
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.complete.historical "$raw/historical.csv" |cmp - "$d/evidence/historical.json"
python -B -m publication.complete.mutate |cmp - "$d/evidence/mutations.json"
scratch=$(mktemp -d)
python -B -m publication.complete.audit "$raw" "$scratch/holds.csv" |cmp - "$d/evidence/audit.json"
cmp "$scratch/holds.csv" "$raw/holds.csv"
if [[ ${2:-} == --replay ]]; then
    python -B -m publication.complete.batch "$scratch/replay"
    cmp "$scratch/replay/summary.json" "$raw/summary.json"
    cmp "$scratch/replay/fresh.jsonl" "$raw/fresh.jsonl"
fi
echo "Ledger verified"
