"""Short regressions for the fictional projection. Full matrix via verify.sh."""

from itertools import permutations
import json
from pathlib import Path
from . import stress
from .engine import IndexedGraph, FastTables
from publication.nature.graph import EvidenceGraph
from publication.nature.reference import build
from publication.validation.cases import generate

ROOT = Path(__file__).parent


def test_mutations():
    for ordered, filename in ((False, "first-mutations"), (True, "mutations")):
        assert stress.run(ordered) == json.loads(
            (ROOT / (filename + ".json")).read_text()
        )
    assert all(v["detected"] for v in stress.run().values())


def test_correction_order():
    s = build(0, "intact", 0)
    review = next(x for x in s["events"] if x["key"] == "B2")
    variants = [
        review,
        dict(review, valid=False),
        dict(review, v=2),
        dict(review, v=2, valid=False),
        dict(review, v=3),
    ]
    # A higher version may resolve a conflict. Unordered evidence still poisons the key.
    for arrival in permutations(variants):
        g = IndexedGraph(s["context"])
        old = EvidenceGraph(s["context"])
        for record in [r for r in s["events"] if r["key"] != "B2"] + list(arrival):
            old.add(record)
            g.add(record)
            assert old.snapshot() == g.snapshot()
        assert g.result() == ["A", "B"]
        g.add(dict(review, v=None))
        assert g.result() == ["A"]


def test_persistent_replay_and_arbitrary_masks():
    for seed in range(90000, 90040):
        c, rows, gold, _ = generate(seed)
        g = IndexedGraph(c)
        baseline = EvidenceGraph(c)
        for r in rows:
            g.add(r)
            baseline.add(r)
        restored = IndexedGraph(c)
        for r in json.loads(json.dumps(g.history())):
            restored.add(r)
        assert restored.result() == gold and restored.paths == baseline.paths
        for skip in (2, 3, 5, 7):
            mask = {(r["key"], r["v"]) for r in rows[::skip]}
            assert (
                restored.snapshot(mask) == baseline.snapshot(mask) == g.snapshot(mask)
            )
        assert g.result() == gold


def test_shared_root_and_sibling_branches():
    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    g = IndexedGraph(s["context"])
    tables = FastTables(s["context"])
    for x in range(50):
        for r in [
            dict(d, key=f"review{x}", parent=[f"result{x}", 1]),
            dict(b, key=f"result{x}"),
        ]:
            g.add(r)
            tables.add(r)
    assert g.result() == tables.result() == []
    for r in [a, dict(a, v=2, valid=False)]:
        g.add(r)
        tables.add(r)
        assert g.result() == tables.result() == (["A"] if r["valid"] else [])
        assert len(g.paths["A"]) == (50 if r["valid"] else 0)
