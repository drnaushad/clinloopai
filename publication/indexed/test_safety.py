"""Fictional-only adversarial controls frozen before the candidate."""

from copy import deepcopy
import pytest
from .engine import IndexedGraph, FastTables
from publication.nature.reference import build, EXPECT


@pytest.mark.parametrize("case", EXPECT)
def test_independent_cases(case):
    s = build(0, case, 2)
    for engine in IndexedGraph, FastTables:
        g = engine(s["context"])
        for r in s["events"] * 2:
            g.add(r)
        assert g.result() == s["gold"]


def test_shared_parent_and_moved_revision():
    s = build(0, "intact", 0)
    g = IndexedGraph(s["context"])
    rows = s["events"]
    a, b, d = (next(r for r in rows if r["key"] == "B" + str(i)) for i in range(3))
    for r in rows:
        g.add(r)
    g.add(dict(d, key="copy"))
    assert len(g.paths["B"]) == 2
    assert g.snapshot({("copy", 1)})["supported"] == ["A", "B"]
    assert g.snapshot({("B1", 1)})["supported"] == ["A"]
    assert g.minimum_mask("B") == {("B0", 1)}
    g.add(dict(b, target="A", v=2))
    assert g.result() == ["A"] and not g.paths["B"]
    g.add(dict(b, v=3))
    assert g.result() == ["A"]
    g.add(dict(d, v=2, parent=["B1", 3]))
    assert g.result() == ["A", "B"] and len(g.paths["B"]) == 1
    g.add(dict(a, valid=False))
    assert g.snapshot()["unresolved_keys"] == ["B0"]
    assert g.result() == ["A"]
    g.add(dict(a, v=2))
    assert not g.snapshot()["unresolved_keys"] and g.result() == ["A"]
    g.add(dict(a, v=None))
    g.add(dict(a, v=3))
    assert g.snapshot()["unresolved_keys"] == ["B0"]


def test_isolation():
    s = build(0, "intact", 0)
    g = IndexedGraph(s["context"])
    for r in s["events"]:
        g.add(r)
    before = g.snapshot()
    assert before["clinical_use"] is False
    review = next(r for r in s["events"] if r["kind"] == "reviewed")
    for other in ({"site": 77}, {"patient": "outside"}, {"known": 999999}):
        g.add(dict(review, valid=False, v=2, **other))
    for bad in (
        {"v": True},
        {"parent": ["id", False]},
        {"target": []},
        {"known": -1},
        {"extra": 0},
        {"valid": 1},
    ):
        with pytest.raises(ValueError):
            g.add(dict(review, **bad))
    h = deepcopy(g.history())
    review["parent"][0] = "changed"
    s["context"]["targets"].clear()
    g.result().clear()
    g.paths.clear()
    g.history().clear()
    assert g.snapshot() == before and g.history() == h
    assert not g.snapshot({("A2", 1), ("B2", 1)})["supported"]
