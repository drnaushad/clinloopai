"""Synthetic containment regressions, not clinical validation or FHIR target-link proof."""
from copy import deepcopy
from datetime import datetime

import pytest

from src.clinloop_engine.closure_scope import tissue_scope_matches
from src.clinloop_engine.fhir_ingest import bundle_to_events
from src.clinloop_engine.loop_detector import hospital_detector
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.temporal_hypergraph import DynamicTemporalHypergraph

NOW = datetime(2026, 2, 20)
PID = "SYNTHETIC-R018"
REPORTS = [
    "Two distinct left breast masses, BI-RADS 4. Recommend biopsy of both left breast masses.",
    "좌측 유방에 서로 다른 두 개의 종괴, BI-RADS 4. 두 종괴 모두 조직검사 권고.",
    "좌측 유방 two distinct masses, BI-RADS 4. 두 종괴 모두 biopsy 권고.",
]


def bundle(report=REPORTS[0], procedures=1, status="completed", patient=PID):
    resources = [{"resourceType": "Patient", "id": PID}, {
        "resourceType": "DiagnosticReport", "id": "mammo", "status": "final",
        "subject": {"reference": f"Patient/{PID}"}, "effectiveDateTime": "2026-01-01T09:00:00Z",
        "category": [{"coding": [{"code": "RAD"}]}], "code": {"text": "Mammography"},
        "conclusion": report,
    }]
    for index in range(procedures):
        resources.append({
            "resourceType": "Procedure", "id": f"biopsy-{index}", "status": status,
            "subject": {"reference": f"Patient/{patient}"},
            "performedDateTime": "2026-01-10T09:00:00Z",
            "code": {"text": "left breast core needle biopsy"}, "bodySite": [{"text": "left breast"}],
        })
    return {"resourceType": "Bundle", "type": "collection",
            "entry": [{"resource": row} for row in resources]}


def process(data, rule="R018"):
    events, warnings = bundle_to_events(data, evaluation_time=NOW)
    detections = hospital_detector(NOW).process_patient("synthetic", PID, events[PID])
    matches = [row for row in detections if row.rule_id == rule]
    assert len(matches) >= 1, (rule, warnings)
    return events, detections, matches


@pytest.mark.parametrize("report", REPORTS, ids=["english", "korean", "mixed"])
@pytest.mark.parametrize("procedures", [0, 1, 2])
def test_generic_procedure_count_never_proves_both_targets_complete(report, procedures):
    data = bundle(report, procedures)
    original = deepcopy(data)
    _, initial, before = process(bundle(report, 0))
    events, detections, rows = process(data)
    store = LoopStore()  # SQLite memory only; no patient files or services.
    store.upsert_detections(initial)
    store.upsert_detections(detections)
    assert data == original
    assert any(event["details"].get("conclusion") == report for event in events[PID])
    assert sum(event["event_type"] == "breast_biopsy" for event in events[PID]) == procedures
    assert all(row.deadline == before[0].deadline for row in rows)
    assert all(report in " ".join(row.basis + row.evidence_chain) for row in rows)
    assert all(row.loop_status in {"open", "needs_human_review"} for row in rows)
    assert any(row["rule_id"] == "R018" for row in store.worklist())
    assert store.verify_audit_chain()


def test_duplicate_and_reordered_replay_cannot_resolve_or_move_deadline():
    data = bundle(procedures=2)
    data["entry"].append(deepcopy(data["entry"][-1]))
    _, initial, before = process(bundle(procedures=0))
    store = LoopStore()
    store.upsert_detections(initial)
    for entries in (data["entry"], list(reversed(data["entry"]))):
        _, detections, rows = process({**data, "entry": entries})
        counts = store.upsert_detections(detections)
        assert all(row.deadline == before[0].deadline for row in rows)
        assert counts["resolved_by_engine"] == 0
        assert all(row.loop_status in {"open", "needs_human_review"} for row in rows)
    assert len([row for row in store.worklist() if row["rule_id"] == "R018"]) == 1


@pytest.mark.parametrize("status,patient", [("not-done", PID), ("in-progress", PID),
                                           ("completed", "SYNTHETIC-OTHER")])
def test_noncompletion_or_another_patients_biopsy_cannot_close(status, patient):
    _, _, rows = process(bundle(status=status, patient=patient))
    assert all(row.loop_status in {"open", "needs_human_review"} for row in rows)


@pytest.mark.parametrize("covered,side,complete", [
    (["BodyStructure/a", "BodyStructure/b"], "left", True),
    (["BodyStructure/a"], "left", False),
    (["BodyStructure/a", "BodyStructure/c"], "left", False),
    (["BodyStructure/a", "BodyStructure/b"], "right", False),
])
def test_internal_explicit_target_coverage_one_event_control(covered, side, complete):
    # Supplied internal scope consistency only: not proof that a FHIR source can
    # establish these links. One event may cover two explicitly verified targets.
    expected = {"laterality": ["left"], "lesion_refs": ["BodyStructure/a", "BodyStructure/b"]}
    actual = {"laterality": [side], "lesion_refs": covered}
    assert tissue_scope_matches({"closure_scope": expected}, {"closure_scope": actual}, "R018") is complete
    events = [
        {"event_id": "trigger", "patient_id": PID, "event_type": "radiology_report",
         "timestamp": "2026-01-01T09:00:00Z", "status": "completed",
         "details": {"birads": "4", "closure_scope": expected}},
        {"event_id": "sampling", "patient_id": PID, "event_type": "breast_biopsy",
         "timestamp": "2026-01-10T09:00:00Z", "status": "completed",
         "details": {"closure_scope": actual}},
    ]
    graph = DynamicTemporalHypergraph(NOW)
    graph.build_from_patient_trajectory(events)
    edge = next(row for row in graph.get_all_loops() if row.obligation_rule.rule_id == "R018")
    assert edge.is_complete is complete


def test_non_r018_completed_colonoscopy_still_resolves_positive_fit():
    resources = [{"resourceType": "Patient", "id": PID}, {
        "resourceType": "Observation", "id": "fit", "status": "final",
        "subject": {"reference": f"Patient/{PID}"}, "effectiveDateTime": "2026-01-01T09:00:00Z",
        "code": {"text": "FIT"}, "valueCodeableConcept": {"text": "positive"},
    }, {
        "resourceType": "Procedure", "id": "colonoscopy", "status": "completed",
        "subject": {"reference": f"Patient/{PID}"}, "performedDateTime": "2026-01-10T09:00:00Z",
        "code": {"text": "colonoscopy"},
    }]
    data = {"resourceType": "Bundle", "type": "collection",
            "entry": [{"resource": row} for row in resources]}
    _, detections, rows = process(data, "R017")
    assert rows[0].loop_status == "closed"
    store = LoopStore()
    store.upsert_detections(detections)
    assert not any(row["rule_id"] == "R017" for row in store.worklist())
