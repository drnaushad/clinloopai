#!/usr/bin/env bash
# Verify the committed final revision. No inference, network or clinical services.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
dir=publication/compact
(cd "$dir" && sha256sum -c --quiet SHA256SUMS)
grep '^[0-9a-f]\{64\}  ' "$dir/LOCK.md" | sha256sum -c --quiet -
python -B -m pytest -q -p no:cacheprovider "$dir"
for task in challenge stress check report; do
  case "$task" in
    challenge) result=mutations2 ;;
    stress) result=stress2 ;;
    check) result=verification2 ;;
    report) result=summary ;;
  esac
  python -B -m "publication.compact.$task" | cmp - "$dir/$result.json"
  echo "$result identical"
done
