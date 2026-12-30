"""Capture one bounded stage at a time using the installed local adapter."""

import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.request import urlopen

from src.clinloop_engine.catalogue_instances import read_instances

ROOT = Path(__file__).parent
PANEL = {r["id"]: r for r in json.loads((ROOT / "panel.json").read_text())}
PINS = json.loads(Path("experiments_collab/installed.json").read_text())
MODELS = json.loads(Path("public-models.json").read_text())["models"]
POSITIVE = ["mirrored", "reordered", "subset", "spacing"]
CHALLENGE = ["measurement", "unlabelled", "episode", "distinct"]


def schedule():
    for i, name in enumerate(MODELS):
        for family in (POSITIVE[i % 4], CHALLENGE[(i + i // 4) % 4]):
            for lang in ("en", "ko"):
                yield name, f"{family}-{i//4}-{lang}"


def run():
    stage, path = sys.argv[1:]
    os.environ.update(
        CLINLOOP_OLLAMA_URL="http://127.0.0.1:11434", NO_PROXY="*", no_proxy="*"
    )
    from src.clinloop_engine.public_model_gateway import model_adapter

    if stage == "baseline":
        reader, past = read_instances, {}
    elif stage == "candidate":
        from src.clinloop_engine.catalogue_instances import read_section_instances

        reader = read_section_instances
        past = {
            (r["model"], r["case"]): r
            for r in map(json.loads, (ROOT / "baseline.jsonl").read_text().splitlines())
        }
        assert len(past) == 60
    else:
        raise ValueError("Unknown stage")

    with Path(path).open("x") as output:
        for name, case in schedule():
            old = past.get((name, case), {})
            row = dict(model=name, case=case, digest=PINS[name], reused=False)

            def capture(prompt, system):
                digest = hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()
                row["prompt_sha256"] = digest
                if digest == old.get("prompt_sha256"):
                    row["reused"] = True
                    return old["raw"]
                with urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as response:
                    installed = {
                        m["name"]: m["digest"] for m in json.load(response)["models"]
                    }
                assert installed[name] == PINS[name]
                row["raw"] = model_adapter(name)(prompt, system)
                return row["raw"]

            capture.compact_catalogue = name == "medllama2:latest"
            row["reading"] = reader(PANEL[case]["text"], capture)
            if "prompt_sha256" not in row or ("raw" not in row and not row["reused"]):
                row["call_error"] = True
            print(json.dumps(row, ensure_ascii=False), file=output, flush=True)
            print(name, case, row["reading"].get("available"), flush=True)


if __name__ == "__main__":
    run()
