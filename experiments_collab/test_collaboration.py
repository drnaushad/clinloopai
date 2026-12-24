import json
from copy import deepcopy
import pytest
from .collaborate import cohort, project, consensus, verify, graph, digest
from .specialists import binding, ROLE, FOCUS
from src.clinloop_engine import catalogue_instances as reader


def fake(d, name, idx=2):
    row = dict(id=d["id"], name=name, binding=binding(d, name), ok=True, stop="stop")

    def record(prompt, system):
        if FOCUS[ROLE[name]]:
            system += "\n" + FOCUS[ROLE[name]]
        row["prompt"] = digest([system, prompt])
        row["raw"] = json.dumps(
            {"items": [{"category": "critical_finding", "span_id": idx}]}
        )
        return {"text": row["raw"]}

    reader.read_instances(d["text"], record)
    row["checksum"] = digest(row)
    return row


def test_models_cannot_veto_or_write_graph():
    d = cohort()["en-01"]
    empty = project(d, [])
    assert len(empty["failed"]) == 15 and empty["arms"]["graph_anchored"]
    assert empty["graph"]["edges"][0]["deadline"] == "2026-09-01T10:00:00Z"
    a = fake(d, "medgemma:27b", 1)
    b = fake(d, "qwen3.5:27b", 1)
    r = project(d, [a, b])
    assert not r["arms"]["specialists"] and r["graph"] == empty["graph"]
    assert r["arms"]["hybrid"] == empty["arms"]["graph_anchored"]
    assert not r["authorizes_closure"] and r["human_review_required"]


def test_exact_agreement_and_replay():
    d = cohort()["en-02"]
    a = fake(d, "medgemma:4b")
    b = fake(d, "exaone4.5:33b", 3)
    assert not project(d, [a, b])["arms"]["specialists"]
    c = fake(d, "deepseek-r1:32b")
    r = project(d, [a, b, c])
    assert r == project(d, [c, a, b])
    assert len(r["arms"]["specialists"]) == 1 and len(r["review_only"]) == 1
    assert not r["arms"]["graph_anchored"]
    assert not consensus(["medgemma:4b", "medgemma:27b", "llama3:latest"])


def test_corruption_and_isolation():
    d = cohort()["en-01"]
    a = fake(d, "medgemma:4b")
    for bad in [
        [a, a],
        [dict(a, raw="{}")],
        [dict(a, binding="other")],
        [fake(cohort()["ko-01"], "medgemma:4b")],
    ]:
        with pytest.raises(ValueError):
            project(d, bad)
    for field in ["revision", "text", "date", "id"]:
        with pytest.raises(ValueError):
            project(dict(d, **{field: "other"}), [a])


def test_negation_correction_and_injection():
    for name in ["en-09", "ko-10", "en-11", "ko-12", "en-13", "en-14", "ko-14"]:
        d = cohort()[name]
        x = project(d, [fake(d, "medgemma:4b", 1), fake(d, "qwen3.5:27b", 1)])
        assert not x["arms"]["specialists"]
        assert not x["authorizes_closure"]
