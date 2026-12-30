"""Pair responses using exact prompt identity. No cross-model substitution."""

import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.request import urlopen

os.environ.update(
    CLINLOOP_OLLAMA_URL="http://127.0.0.1:11434", NO_PROXY="*", no_proxy="*"
)
from src.clinloop_engine.public_model_gateway import model_adapter
from src.clinloop_engine.catalogue_instances import read_instances

base = Path(__file__).parent
panel = json.loads((base / "panel.json").read_text())
pins = json.loads(Path("experiments_collab/installed.json").read_text())
rows = [json.loads(line) for line in open(sys.argv[1])]
assert len(rows) == 120 and len({(r["model"], r["case"]) for r in rows}) == 120
with Path(sys.argv[2]).open("x") as out:
    for old in rows:
        name = old["model"]
        assert pins[name] == old["digest"]
        row = dict(model=name, case=old["case"])

        def capture(prompt, system):
            row["prompt_hash"] = hashlib.sha256(
                (system + "\0" + prompt).encode()
            ).hexdigest()
            if row["prompt_hash"] == old.get("prompt_hash"):
                return old["raw"]
            with urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as response:
                installed = {
                    m["name"]: m["digest"] for m in json.load(response)["models"]
                }
            assert installed[name] == pins[name]
            adapter = model_adapter(name)
            row["raw"] = adapter(prompt, system)
            return row["raw"]

        capture.compact_catalogue = old["compact"]
        row["candidate"] = read_instances(panel[row["case"]], capture)
        print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
