"""In-memory controls for the new record representation and binary search."""

import json
from pathlib import Path
from publication.nature.reference import build
from .engine import FactoredGraph
from publication.witness.engine import WitnessGraph


def run():
    source = Path(__file__).with_name("engine.py").read_text()
    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    faults = {
        "drop_neighbour": (
            "and paths[i] == proof",
            "",
            [
                a,
                b,
                dict(d, key="a"),
                dict(d, key="z"),
                dict(d, key="m", chain="different"),
                dict(d, key="m", v=2, valid=False),
            ],
        ),
        "invalid_context": (
            "len(r) <= 7",
            "len(r) <= 10",
            [a, b, dict(d, episode="elsewhere")],
        ),
        "lost_delay": (
            "elif day != known:",
            "elif False:",
            [a, dict(b, known=d["day"] + 1), d],
        ),
        "lost_revision": (
            "if report and report[V] == old[PARENT][1]:",
            "if False:",
            [a, b, d, dict(d, v=2, valid=False)],
        ),
    }
    result = {}
    for name, (before, after, rows) in faults.items():
        if source.count(before) != 1:
            raise ValueError(name)
        ns = {}
        exec(compile(source.replace(before, after), "synthetic-test", "exec"), ns)
        old, new, mutant = [
            cls(s["context"])
            for cls in (WitnessGraph, FactoredGraph, ns["FactoredGraph"])
        ]
        for row in rows:
            for obj in (old, new, mutant):
                obj.add(row)
            if old.paths != new.paths or old.history() != new.history():
                raise ValueError("baseline")
        if old.paths == mutant.paths:
            raise ValueError(name)
        result[name] = dict(expected=old.paths, mutant=mutant.paths, detected=True)
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
