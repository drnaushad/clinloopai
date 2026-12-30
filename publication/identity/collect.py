"""Run from repository root. Write once to a new JSONL path."""
import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.request import urlopen

os.environ.update(CLINLOOP_OLLAMA_URL="http://127.0.0.1:11434", NO_PROXY="*", no_proxy="*")
from src.clinloop_engine.public_model_gateway import model_adapter
from src.clinloop_engine.catalogue_instances import read_instances

panel = json.loads(Path(__file__).with_name("panel.json").read_text())
pins = json.loads(Path("experiments_collab/installed.json").read_text())
models = json.loads(Path("public-models.json").read_text())["models"]
assert len(set(models)) == len(models) == 15
with Path(sys.argv[1]).open("x") as out:
    for name in models:
        with urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as response:
            installed = {r["name"]: r["digest"] for r in json.load(response)["models"]}
        assert installed[name] == pins[name]
        adapter = model_adapter(name)
        for case, text in panel.items():
            row = dict(model=name, digest=pins[name], case=case)
            def capture(prompt, system):
                row["prompt_hash"] = hashlib.sha256((system+"\0"+prompt).encode()).hexdigest()
                row["raw"] = adapter(prompt, system)
                return row["raw"]
            capture.compact_catalogue = adapter.compact_catalogue
            row["compact"] = adapter.compact_catalogue
            row["baseline"] = read_instances(text, capture)
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
        print(name, flush=True)
