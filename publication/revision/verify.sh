#!/usr/bin/env bash
set -euo pipefail
d=publication/revision
for dir in "$d" publication/reissue publication/confirmation; do
   (cd "$dir" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m pytest -q -p no:cacheprovider "$d"
python -B -m publication.revision.recount
for name in mutations twins; do
   python -B -m publication.revision."$name" | cmp - "$d/evidence/$name.json"
done
scratch=$(mktemp -d)
python -B -m publication.revision.run "$scratch/run"
for f in historical.jsonl fresh.jsonl summary.json; do
   cmp "$scratch/run/$f" "$d/evidence/$f"
done
