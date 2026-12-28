#!/usr/bin/env bash
set -euo pipefail
d=publication/mixed
for dir in "$d" publication/front publication/bounds publication/joint publication/lineage publication/reconcile publication/scoped publication/revision publication/reissue publication/confirmation; do
    (cd "$dir" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m publication.bounds.ledger
python -B -m pytest -q -p no:cacheprovider "$d"
raw=${1:-ledgers}
manifest="$PWD/$d/evidence/LEDGERS.sha256"
(cd "$raw" && sha256sum --quiet -c "$manifest")
python -B -m publication.mixed.recount "$raw"
python -B -m publication.mixed.compact "$raw" | cmp - "$d/evidence/paths.csv"
python -B -m publication.mixed.mutations | cmp - "$d/evidence/mutations.json"
work=$(mktemp -d)
python -B -m publication.mixed.audit "$raw/previous.jsonl" previous "$work/prior.csv" |cmp - "$d/evidence/historical.json"
cmp "$work/prior.csv" "$raw/previous-holds.csv"
python -B -m publication.mixed.audit "$raw/fresh.jsonl" fresh "$work/new.csv" |cmp - "$d/evidence/fresh-audit.json"
cmp "$work/new.csv" "$raw/fresh-holds.csv"
if [[ ${2:-} == --replay ]]; then
    python -B -m publication.mixed.batch "$work/run"
    cmp "$work/run/fresh.jsonl" "$raw/fresh.jsonl"
    cmp "$work/run/summary.json" "$d/evidence/summary.json"
fi
