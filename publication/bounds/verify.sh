#!/usr/bin/env bash
set -euo pipefail
d=publication/bounds
for dir in "$d" publication/joint publication/lineage publication/reconcile publication/scoped publication/revision publication/reissue publication/confirmation; do
   (cd "$dir" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m publication.bounds.ledger
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.bounds.recount
for name in mutations twins; do
   python -B -m publication.bounds."$name" | cmp - "$d/evidence/$name.json"
done
scratch=$(mktemp -d)
python -B -m publication.bounds.batch "$scratch/run"
for f in historical.jsonl summary.json; do
   cmp "$scratch/run/$f" "$d/evidence/$f"
done
gzip -cd "$d/evidence/fresh.jsonl.gz" | cmp - "$scratch/run/fresh.jsonl"
