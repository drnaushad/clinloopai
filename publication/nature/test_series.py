from copy import deepcopy
import hashlib, json
import pytest
from . import reference, graph_eval, mutations, simulation, score
from .infer import ROOT


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


def test_graph():
    result = graph_eval.run()
    assert result == read("graph")
    assert result["checks"]["trajectories"] == 2000
    assert result["metrics"]["graph"] == result["metrics"]["join"]
    assert result["metrics"]["graph"]["wrong_target_sets"] == 0
    h = hashlib.sha256()
    for s in reference.stream():
        h.update((json.dumps(s, sort_keys=True) + "\n").encode())
    assert h.hexdigest() == (ROOT / "reference.sha256").read_text().split()[0]


def test_interventions():
    assert mutations.run(False) == read("first_mutations")
    results = mutations.run()
    assert results == read("mutations")
    assert len(results) == 11 and all(r["detected"] for r in results.values())


def test_schedule():
    rows = simulation.schedule()
    assert read("schedule") == dict(summary=simulation.validate(rows), design=rows)
    for k in ("scenario", "slot", "arm", "language"):
        bad = deepcopy(rows)
        bad[0][k] = next(r[k] for r in rows if r[k] != bad[0][k])
        with pytest.raises(ValueError):
            simulation.validate(bad)


def test_replay():
    actual = score.run()
    assert actual == read("outcomes")
    assert actual["clinical_use"] is False
    for arm in actual["metrics"].values():
        assert arm["all"]["docs"] == 24 and arm["all"]["tp"] + arm["all"]["fn"] == 12
