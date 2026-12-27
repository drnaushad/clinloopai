#!/usr/bin/env bash
# From the local research checkout. No network or inference.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
dir=publication/edges
for folder in compact frontier indexed witness factored edges; do
    (cd "publication/$folder" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m pytest -q -p no:cacheprovider "$dir"
python -B -m publication.edges.faults | cmp - "$dir/faults.json"
python -B -m publication.edges.block_faults | cmp - "$dir/block_faults.json"
for task in challenge check report; do
    case "$task" in
        challenge) result=mutations ;;
        check) result=checks ;;
        report) result=summary ;;
    esac
    python -B -m "publication.edges.$task" | cmp - "$dir/$result.json"
    echo "$result identical"
done
