from publication.frontier import test_frontier as prior
from publication.frontier.engine import FrontierGraph
from publication.nature.reference import build
from .engine import CompactGraph
from . import challenge


def test_historical(monkeypatch):
    monkeypatch.setattr(prior, "FrontierGraph", CompactGraph)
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
    old, new = [cls(s["context"]) for cls in (FrontierGraph, CompactGraph)]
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


def test_version_load():
    from .stress import stress

    assert stress()["compact_checks"] <= 1536


def test_revision_index_mutants(monkeypatch):
    from pathlib import Path
    from . import stress, engine
    import pytest

    source = Path(engine.__file__).read_text()
    for before, after in [
        ('prior["parent"][1]: current', "version: current"),
        ('children.get(r["v"])', "children.get(1)"),
    ]:
        assert source.count(before) == 1
        ns = {}
        exec(compile(source.replace(before, after), "fictional-only", "exec"), ns)
        monkeypatch.setattr(stress, "arms", [*stress.arms[:2], ns["CompactGraph"]])
        with pytest.raises(ValueError):
            stress.stress()
