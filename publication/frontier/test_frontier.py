import json
from pathlib import Path
import pytest
from . import challenge
from .engine import FrontierGraph, OrderedTables, IndexedGraph
from publication.nature.reference import build
from publication.indexed import test_safety as previous


def test_old_safety_suite(monkeypatch):
    monkeypatch.setattr(previous, "IndexedGraph", FrontierGraph)
    monkeypatch.setattr(previous, "FastTables", OrderedTables)
    for case in previous.EXPECT:
        previous.test_independent_cases(case)
    previous.test_shared_parent_and_moved_revision()
    previous.test_isolation()


def test_mutation():
    r = challenge.run()
    assert r == json.loads(Path(__file__).with_name("mutations.json").read_text())
    assert len(r) == 12 and all(v["detected"] for v in r.values())


@pytest.mark.parametrize("order", [0, 1, 2])
def test_multilevel_fanout(order):
    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    engines = [IndexedGraph(s["context"]), FrontierGraph(s["context"])]
    children = [dict(b, key=f"r{i}") for i in range(8)]
    reviews = [
        dict(d, key=f"d{i}-{k}", parent=[f"r{i}", 1])
        for i in range(8)
        for k in range(3)
    ]
    groups = [[a], children, reviews]
    changes = [dict(r, valid=False, v=2) for r in reviews if not r["key"].endswith("2")]
    changes += [dict(r, valid=False, v=2) for r in children[1:]]
    changes += [dict(a, v=2, valid=False)]
    for r in sum(groups[order:] + groups[:order], []) + changes:
        for g in engines:
            g.add(r)
        x, y = engines
        assert (
            x.paths == y.paths
            and x.snapshot() == y.snapshot()
            and x.result() == y.result()
        )
    assert engines[1].result() == []


def test_replacement_same_key_stage_and_cycles():
    s = build(0, "intact", 0)
    x, y = IndexedGraph(s["context"]), FrontierGraph(s["context"])
    a = next(r for r in s["events"] if r["key"] == "A0")
    for r in s["events"] + [
        dict(a, v=2, kind="reviewed", parent=["A0", 2]),
        dict(a, v=3, kind="reported", parent=["A0", 3]),
        dict(a, v=4),
    ]:
        for g in (x, y):
            g.add(r)
        assert x.snapshot() == y.snapshot() and x.paths == y.paths
    assert y.result() == ["B"]
