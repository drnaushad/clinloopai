"""Retain identical first-pass generations. Invoke local model only on residual targets."""

import hashlib
import json
import os
import sys
from urllib.request import urlopen

from publication.target_recheck.run import ROOT, PANEL, PINS, schedule
from publication.distinct_selection.score import read_rows, distinct_counts
from src.clinloop_engine.catalogue_instances import read_distinct_instances


def cases():
    for key, row in zip(schedule(), read_rows(ROOT / "baseline.jsonl"), strict=True):
        assert key == (row["model"], row["case"])
        yield "fresh", PANEL[row["case"]], row
    previous = ROOT.parent / "distinct_selection"
    cases = {
        row["id"]: row for row in json.loads((previous / "panel.json").read_text())
    }
    for row in read_rows(previous / "candidate.jsonl"):
        case = cases[row["case"]]
        if distinct_counts(case, row["reading"], row.get("raw")).get("groups_missed"):
            yield "development", case, row


def digest(prompt, system):
    return hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()


def run():
    os.environ.update(
        CLINLOOP_OLLAMA_URL="http://127.0.0.1:11434", NO_PROXY="*", no_proxy="*"
    )
    from src.clinloop_engine.public_model_gateway import model_adapter

    with open(sys.argv[1], "x") as out:
        for cohort, case, old in cases():
            name = old["model"]
            assert old["digest"] == PINS[name]
            row = dict(
                cohort=cohort,
                case=case["id"],
                model=name,
                digest=old["digest"],
                hashes=[],
            )

            def capture(prompt, system):
                row["hashes"].append(digest(prompt, system))
                if len(row["hashes"]) == 1:
                    return old["raw"]
                if len(row["hashes"]) != 2:
                    raise ValueError("Call limit")
                with urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as response:
                    installed = {
                        m["name"]: m["digest"] for m in json.load(response)["models"]
                    }
                assert installed[name] == PINS[name]
                row["extra"] = model_adapter(name)(prompt, system)
                return row["extra"]

            capture.compact_catalogue = name == "medllama2:latest"
            row["reading"] = read_distinct_instances(
                case["text"], capture, recheck=True
            )
            assert row["hashes"][0] == old["prompt_sha256"]
            assert len(row["hashes"]) == 1 + int("extra" in row)
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            if "extra" in row:
                print(cohort, name, case["id"], row["reading"]["recheck"], flush=True)


if __name__ == "__main__":
    run()
