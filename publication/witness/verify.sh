#!/usr/bin/env bash
# From the local research checkout. No network or inference.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
dir=publication/witness
for folder in compact frontier indexed witness; do
    (cd "publication/$folder" && sha256sum --quiet -c SHA256SUMS)
done
python -B -m pytest -q -p no:cacheprovider "$dir"
for task in challenge check report; do
    case "$task" in
        challenge) result=mutations ;;
        check) result=checks ;;
        report) result=summary ;;
    esac
    python -B -m "publication.witness.$task" | cmp - "$dir/$result.json"
    echo "$result identical"
done
