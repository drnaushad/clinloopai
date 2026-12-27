from publication.frontier import test_frontier as prior
from publication.frontier.engine import FrontierGraph
from publication.nature.reference import build
from .engine import FactoredGraph
from . import challenge


def test_historical(monkeypatch):
    monkeypatch.setattr(prior, "FrontierGraph", FactoredGraph)
    prior.test_old_safety_suite(monkeypatch)
    for order in range(3):
        prior.test_multilevel_fanout(order)
    prior.test_replacement_same_key_stage_and_cycles()


def test_challenges():
    assert all(v["detected"] for v in challenge.run().values())


def test_mixed_versions_and_detached_proofs():
    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    old, new = [cls(s["context"]) for cls in (FrontierGraph, FactoredGraph)]
    rows = [
        a,
        b,
        d,
        dict(d, key="future", parent=["A1", 2]),
        dict(b, v=2),
        b,
        dict(b, v=2, valid=False),
        dict(b, v=3),
        dict(d, v=2, parent=["A1", 3]),
        dict(a, v=None),
        dict(a, v=4),
    ]
    for r in rows:
        for g in (old, new):
            g.add(r)
        assert old.snapshot() == new.snapshot() and old.paths == new.paths
        new.paths["A"].clear()
        assert old.paths == new.paths
    assert new.result() == []


def test_version_load(monkeypatch):
    from publication.compact import stress as mod

    monkeypatch.setattr(mod, "arms", [*mod.arms[:2], FactoredGraph])
    from publication.compact.stress import stress

    assert stress()["compact_checks"] <= 1536


def test_revision_index_mutants(monkeypatch):
    from pathlib import Path
    from publication.compact import stress
    from . import engine
    import pytest

    source = Path(engine.__file__).read_text()
    for before, after in [
        ("prior[PARENT][1]: current", "version: current"),
        ("children.get(r[V])", "children.get(1)"),
    ]:
        assert source.count(before) == 1
        ns = {}
        exec(compile(source.replace(before, after), "fictional-only", "exec"), ns)
        monkeypatch.setattr(stress, "arms", [*stress.arms[:2], ns["FactoredGraph"]])
        with pytest.raises(ValueError):
            stress.stress()


def test_detached_multi_and_revision_promotion():
    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    old, new = [cls(s["context"]) for cls in (FrontierGraph, FactoredGraph)]
    rows = [
        a,
        b,
        d,
        dict(d, key="sibling"),
        dict(d, key="third"),
        dict(d, v=2, valid=False),
        dict(d, v=2),
        dict(d, v=3),
        dict(b, v=None),
        dict(b, v=4),
    ]
    for r in rows:
        for obj in old, new:
            obj.add(r)
        view = new.paths
        view["A"].clear()
        new.history()[0]["site"] = -1
        assert (
            new.paths == old.paths
            and new.history() == old.history()
            and new.snapshot() == old.snapshot()
        )
    assert new.result() == []


def test_revision_permutations():
    from itertools import permutations
    from .engine import FactoredTables

    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    # Equal-version conflict, newer valid recovery, duplicates and poison
    # can occur in any order. Include late, older and changed-type events.
    for order in permutations(
        [
            b,
            dict(b, valid=False),
            dict(b, v=2),
            dict(b, v=3, kind="reviewed"),
            dict(b, v=None),
            dict(d, v=2, parent=["A1", 2]),
        ]
    ):
        graphs = [
            cls(s["context"]) for cls in (FrontierGraph, FactoredGraph, FactoredTables)
        ]
        old, new, tab = graphs
        for row in (a, d, *order):
            for obj in graphs:
                obj.add(row)
                obj.add(row)
            assert old.result() == new.result() == tab.result()
            assert old.snapshot() == new.snapshot() and old.paths == new.paths
        assert old.history() == new.history() == tab.history()
