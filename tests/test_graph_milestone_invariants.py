"""Synthetic T08 corruption checks at the serialized snapshot boundary."""
import copy

import pytest

from t07_cases import AS_OF, SOURCE, make_case
from src.clinloop_engine.clinical_identity import PatientIdentity
from src.clinloop_engine.coverage_context import canonical_json, digest
from src.clinloop_engine.research_graph import GraphError, _gid, read_snapshot
from src.clinloop_engine.research_pipeline import analyse_snapshot


@pytest.fixture(scope="module")
def partial_snapshot():
    _, _, bundle, _ = make_case("only_a")
    snapshot = analyse_snapshot(bundle, SOURCE, "p", as_of=AS_OF)
    assert read_snapshot(snapshot.dumps())["detector"]["rows"][0]["status"] == "partial"
    return snapshot


@pytest.fixture
def data(partial_snapshot) -> dict:
    return partial_snapshot.to_dict()


def edges(data: dict, kind: str) -> list:
    return [e for e in data["graph"]["relationships"] if e["kind"] == kind]


def rows(data: dict) -> list:
    return [data[k]["rows"][0] for k in ("browser", "detector")] + [
        n["data"]["row"] for n in data["graph"]["nodes"] if n["kind"] == "Assessment"
    ]


def reject(data: dict) -> None:
    """Refresh content IDs so stale hashes cannot mask a missing semantic check."""
    patient = PatientIdentity(SOURCE, "p")
    relationships = data["graph"]["relationships"]
    for edge in relationships:
        edge["participants"].sort(key=lambda p: (p["role"], p["node_id"]))
        body = {k: v for k, v in edge.items() if k != "id"}
        edge["id"] = _gid(patient, "relationship", body)
    relationships.sort(key=lambda e: e["id"])
    data["snapshot_id"] = digest(canonical_json({k: v for k, v in data.items() if k != "snapshot_id"}))
    with pytest.raises(GraphError):
        read_snapshot(canonical_json(data))


@pytest.mark.parametrize("kind", ["namespace", "target_binding"])
def test_missing_relationship(data, kind):
    data["graph"]["relationships"].remove(edges(data, kind)[0])
    reject(data)


@pytest.mark.parametrize("role", ["mention", "target", "witness"])
def test_extra_binding_with_another_findings_participant(data, role):
    first, second = edges(data, "target_binding")
    extra = copy.deepcopy(first)
    selected = next(p for p in extra["participants"] if p["role"] == role)
    selected["node_id"] = next(p["node_id"] for p in second["participants"] if p["role"] == role)
    data["graph"]["relationships"].append(extra)
    reject(data)


def test_swapped_target_bindings_even_with_correct_counts(data):
    first, second = [next(p for p in e["participants"] if p["role"] == "mention")
                     for e in edges(data, "target_binding")]
    first["node_id"], second["node_id"] = second["node_id"], first["node_id"]
    reject(data)


@pytest.mark.parametrize("kind,field,value", [
    ("candidate_witness", "context_id", "other-context"),
    ("milestone_coverage", "as_of", "2026-10-01T00:00:00+00:00"),
    ("milestone_coverage", "authority", "clinical_closure"),
])
def test_provenance_must_match_assessment(data, kind, field, value):
    edges(data, kind)[0]["provenance"][field] = value
    reject(data)


def test_task_milestone_must_match_typed_obligation(data):
    node = next(n for n in data["graph"]["nodes"] if n["kind"] == "Milestone")
    node["data"]["code"] = "patient_informed"
    node["id"] = _gid(PatientIdentity(SOURCE, "p"), "Milestone", node["data"]["code"])
    participant = next(p for p in edges(data, "task_definition")[0]["participants"] if p["role"] == "milestone")
    participant["node_id"] = node["id"]
    data["graph"]["nodes"].sort(key=lambda n: n["id"])
    reject(data)


@pytest.mark.parametrize("field,value", [
    ("candidate_reference", "Procedure/missing/_history/1"),
    ("candidate_patient_id", "q"),
    ("required_milestone", "patient_informed"),
    ("supporting_evidence", []),
    ("covered_mentions", []),
])
def test_consistent_decision_copies_still_need_valid_procedure_evidence(data, field, value):
    decisions = [r["assessment"]["decisions"][0] for r in rows(data)]
    decisions.extend(n["data"] for n in data["graph"]["nodes"] if n["kind"] == "Decision")
    for decision in decisions:
        decision[field] = value
    reject(data)


@pytest.mark.parametrize("defect", ["missing_finding", "wrong_recommendation", "invented_deadline"])
def test_extraction_must_agree_with_typed_records(data, defect):
    report = next(r for r in data["extraction"]["reports"] if r["obligations"])
    obligation = report["obligations"][0]
    if defect == "missing_finding":
        report["findings"].pop()
    elif defect == "wrong_recommendation":
        obligation["recommendation"] = report["findings"][0]["evidence"]
    else:
        obligation["due_at"] = "2026-11-05T00:00:00+00:00"
    reject(data)


def test_no_late_completion_without_deadline_or_full_coverage(data):
    for row in rows(data):
        assert row["deadline"]["due_at"] is None
        row["quality_state"] = "supported_late"
    reject(data)
