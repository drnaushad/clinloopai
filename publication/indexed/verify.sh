#!/usr/bin/env bash
# Run from the research checkout. Local replay only, no model or network access.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python -B publication/gate.py >/dev/null
for study in atlas nature validation; do
    (cd "publication/$study" && sha256sum -c --quiet SHA256SUMS)
done
compare_output() {
    python -B -m "publication.$1" "${@:3}" | cmp - "publication/$2"
    echo "$2 identical"
}
compare_output atlas.score atlas/bilingual.json large
compare_output atlas.score atlas/comparison.json compare
compare_output atlas.review atlas/review.json
compare_output atlas.transfer atlas/transfer.json
compare_output nature.score nature/outcomes.json
compare_output nature.graph_eval nature/graph.json
compare_output nature.mutations nature/mutations.json
compare_output nature.simulation nature/schedule.json
compare_output validation.trial validation/design.json
compare_output validation.excerpts validation/excerpts.json
compare_output indexed.check indexed/verification.json
compare_output indexed.stress indexed/mutations.json
python -B - <<'PY'
from publication.atlas.scale import run
from pathlib import Path
import json
new=run()
old=json.loads(Path("publication/atlas/scale.json").read_text())
if new['integrity']!='ok' or new['events']!=1000000 or not (old['first']['sha256']==new['first']['sha256']==new['reopen']['sha256']):
    raise ValueError('Scale history mismatch')
print("One million event replay and restart identical")
PY
