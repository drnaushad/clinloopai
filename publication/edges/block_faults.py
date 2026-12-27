"""Detect lost, stale and unsorted proofs against a plain sorted set."""

from pathlib import Path
import json
import random
from .engine import _Blocks


def probe(cls):
    rng = random.Random(45131)
    items = [((f"a{x:04}", 1), ("report", 1), ("review", x + 1)) for x in range(1731)]
    rng.shuffle(items)
    expected = set(items[:512])
    index = cls(sorted(expected))
    for i, p in enumerate(items[512:]):
        expected.add(p)
        index.add(p)
        if i % 17 == 0 and index.copy() != sorted(expected):
            return "insert"
    rng.shuffle(items)
    for i, p in enumerate(items[:-47]):
        expected.remove(p)
        index.discard(p)
        if i % 17 == 0 and list(index) != sorted(expected):
            return "remove"
    return "matched" if index.copy() == sorted(expected) else "end"


def run():
    source = Path(__file__).with_name("engine.py").read_text()
    if probe(_Blocks) != "matched":
        raise ValueError("original")
    result = {}
    for name, old, new in [
        ("split_loss", "del run[:256]", "del run[:257]"),
        (
            "routing",
            "self.ends.insert(pos, left[-1])",
            "self.ends.insert(pos, left[0])",
        ),
        ("stale_proof", "run.pop(i)", "pass"),
        ("incomplete_export", "out.extend(run)", "out.extend(run[1:])"),
    ]:
        if source.count(old) != 1:
            raise ValueError(name)
        ns = {}
        exec(compile(source.replace(old, new), "fictional-block", "exec"), ns)
        stage = probe(ns["_Blocks"])
        if stage == "matched":
            raise ValueError(name)
        result[name] = stage
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
