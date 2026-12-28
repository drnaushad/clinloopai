#!/usr/bin/env bash
set -euo pipefail
d=publication/reconcile
for dir in "$d" publication/scoped publication/revision publication/reissue publication/confirmation; do
   (cd "$dir" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.reconcile.recount
for name in mutations twins; do
   python -B -m publication.reconcile."$name" | cmp - "$d/evidence/$name.json"
done
scratch=$(mktemp -d)
python -B -m publication.reconcile.batch "$scratch/run"
for f in historical.jsonl fresh.jsonl summary.json; do
   cmp "$scratch/run/$f" "$d/evidence/$f"
done
