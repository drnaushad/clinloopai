import json
from collections import Counter
import pytest
from . import trial, extension, run
from .cases import generate
from .compare import Tables, sql, rebuild


def stored(name):
    return json.loads((run.ROOT / (name + ".json")).read_text())


def test_external():
    out = run.external()
    assert out == stored("result")["external"]
    assert out["choice"] == [[0, 0]] * 5


def test_replay():
    assert run.audit() == stored("result")["audit"]
    assert not stored("result")["audit"]["failures"]
    assert extension.verify() == stored("secondary")["verification"]


def test_temporal_reversal():
    c, rows, _, _ = generate(26)
    for day in (c["start"], c["start"] + 6, c["cutoff"]):
        tc = dict(c, cutoff=day)
        graph = extension.Cached(tc)
        tables = Tables(tc)
        for row in rows[::-1] * 2:
            graph.add(row)
            tables.add(row)
        assert graph.result() == tables.result() == sql(tc, rows) == rebuild(tc, rows)


def test_dry_run():
    data = trial.rehearse()
    assert data == stored("design")["artificial_tests_only"]
    assert data["null"]["artificial_bounds"] == [0, 0]
    # One of six incomplete scenarios is altered, each equally represented across arms.
    assert data["inject_gain"]["artificial_bounds"] == [-1 / 6, -1 / 6]
    assert data["inject_harm"]["artificial_bounds"] == [1 / 6, 1 / 6]
    assert data["missing"]["artificial_bounds"] == [0, 1 / 6]
    assert data["abstain"]["artificial_bounds"] == [-1, 1]
    assert not data["abstain"]["all_observed"]
    assert data["always_withhold"]["artificial_counts"]["evidence"]["recognized"] == 0
    assert all(x["status"]["clinical_effect"] is None for x in data.values())


def test_allocation():
    rows = trial.design()
    counts = Counter(
        (language, case, period, arm) for language, _, period, arm, case in rows
    )
    assert len(counts) == 216 and set(counts.values()) == {2}
    with pytest.raises(ValueError):
        trial.validate(rows[:-1])
    with pytest.raises(ValueError):
        trial.analyze(rows, [(rows[0], "support")] * 2)
    with pytest.raises(ValueError):
        trial.analyze(rows, [(rows[0], "fake")])


def test_original_fragments_replay():
    from .excerpts import evaluate

    assert evaluate() == stored("excerpts")
