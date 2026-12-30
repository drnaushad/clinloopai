"""Recompute every candidate result with the pinned captured replies and no network."""

import hashlib
import json
from pathlib import Path
from src.clinloop_engine.catalogue_instances import read_instances

base = Path(__file__).parent
panel = json.loads((base / "panel.json").read_text())
pins = json.loads(Path("experiments_collab/installed.json").read_text())
expected = {
    (name, case)
    for name in json.loads(Path("public-models.json").read_text())["models"]
    for case in panel
}
for before, after in zip(
    (base / "results.jsonl").read_text().splitlines(),
    (base / "candidate.jsonl").read_text().splitlines(),
    strict=True,
):
    old, new = map(json.loads, (before, after))
    key = new["model"], new["case"]
    expected.remove(key)
    assert key == (old["model"], old["case"]) and old["digest"] == pins[key[0]]
    called = []

    def model(prompt, system):
        digest = hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()
        called.append(digest)
        return new.get("raw", old["raw"])

    model.compact_catalogue = old["compact"]
    result = read_instances(panel[key[1]], model)
    assert called == [new["prompt_hash"]]
    assert json.loads(json.dumps(result)) == new["candidate"], key
assert not expected
print("120 exact candidate replays")
