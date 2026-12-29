#!/usr/bin/env bash
set -euo pipefail
d=publication/paired
raw=${1:-ledgers}
manifest="$PWD/$d/evidence/LEDGERS.sha256"
for component in paired priority branches fragments mixed front bounds joint lineage reconcile scoped revision reissue confirmation; do
    (cd "publication/$component" && sha256sum --quiet -c SHA256SUMS)
done
(cd "$raw" && sha256sum --quiet -c "$manifest")
cmp "$raw/summary.json" "$d/evidence/summary.json"
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.paired.historical "$raw/historical.csv" |cmp - "$d/evidence/historical.json"
python -B -m publication.paired.mutate |cmp - "$d/evidence/mutations.json"
python -B -m publication.paired.recount "$raw/fresh.jsonl" |cmp - "$raw/summary.json"
python -B -m publication.paired.conflicts "$raw/fresh.jsonl" |cmp - "$d/evidence/conflicts.csv"
scratch=$(mktemp -d)
python -B -m publication.paired.audit "$raw" "$scratch/holds.csv" |cmp - "$d/evidence/audit.json"
cmp "$scratch/holds.csv" "$raw/holds.csv"
echo 'Ledger verified. Superiority gate FAILED on withheld paths.'
if [[ ${2:-} == --replay ]]; then
    status=0
    python -B -m publication.paired.batch "$scratch/replay" || status=$?
    cmp "$scratch/replay/fresh.jsonl" "$raw/fresh.jsonl"
    echo 'Decision ledger identical. Returning original acceptance status.'
    exit "$status"
fi
