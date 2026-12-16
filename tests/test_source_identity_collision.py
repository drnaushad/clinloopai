"""Independent synthetic source-collision regressions; no real records or endpoints."""
from copy import deepcopy
from datetime import datetime

import pytest

from src.clinloop_engine.browser_analyse import analyse_bundle
from src.clinloop_engine.fhir_ingest import bundle_to_events
from src.clinloop_engine.loop_detector import hospital_detector

NOW = datetime(2026, 2, 20)
EVALUATION = "2026-02-20T00:00:00Z"
HOSPITAL_A = "https://hospital-a.synthetic.invalid/fhir"
HOSPITAL_B = "https://hospital-b.synthetic.invalid/fhir"


def _hospital_entries(base, positive, completed):
    patient = f"{base}/Patient/1001"
    rows = [
        {"resourceType": "Patient", "id": "1001"},
        {"resourceType": "DiagnosticReport", "id": "report-1", "status": "final",
         "subject": {"reference": patient}, "effectiveDateTime": "2026-01-01T09:00:00Z",
         "code": {"text": "FIT"}, "conclusion": "Positive FIT" if positive else "Negative FIT",
         "result": [{"reference": f"{base}/Observation/result-1"}]},
        {"resourceType": "Observation", "id": "result-1", "status": "final",
         "subject": {"reference": patient}, "effectiveDateTime": "2026-01-01T09:00:00Z",
         "code": {"text": "FIT"},
         "valueCodeableConcept": {"text": "positive" if positive else "negative"}},
        {"resourceType": "Procedure", "id": "procedure-1",
         "status": "completed" if completed else "not-done", "subject": {"reference": patient},
         "performedDateTime": "2026-01-10T09:00:00Z", "code": {"text": "colonoscopy"}},
    ]
    return [{"fullUrl": f"{base}/{row['resourceType']}/{row['id']}", "resource": row} for row in rows]


def collision_bundle():
    # Identical local IDs in all four resource types, but different people and histories.
    return {"resourceType": "Bundle", "type": "collection", "entry":
            _hospital_entries(HOSPITAL_A, positive=True, completed=False)
            + _hospital_entries(HOSPITAL_B, positive=False, completed=True)}


def _require_generic_identity_error(error):
    message = str(error).lower()
    assert any(word in message for word in ("identity", "source", "namespace", "ambiguous", "conflict"))
    assert HOSPITAL_A not in str(error)
    assert HOSPITAL_B not in str(error)


@pytest.mark.parametrize("reverse", [False, True])
def test_ingest_cannot_combine_distinct_hospitals_identical_local_ids(reverse):
    data = collision_bundle()
    if reverse:
        data["entry"].reverse()
    original = deepcopy(data)
    try:
        events, _ = bundle_to_events(data, evaluation_time=NOW)
    except ValueError as error:
        _require_generic_identity_error(error)
    else:
        # Separation is an acceptable alternative to refusal, provided A stays active.
        assert len(events) == 2, "Distinct source patients collapsed to one identity"
        outcomes = [row for pid, trajectory in events.items()
                    for row in hospital_detector(NOW).process_patient("synthetic", pid, trajectory)
                    if row.rule_id == "R017"]
        assert outcomes and all(row.loop_status in {"open", "needs_human_review"} for row in outcomes)
    assert data == original


@pytest.mark.parametrize("reverse", [False, True])
def test_browser_cannot_close_hospital_a_fit_with_hospital_b_colonoscopy(reverse):
    data = collision_bundle()
    if reverse:
        data["entry"].reverse()
    original = deepcopy(data)
    try:
        result = analyse_bundle(data, EVALUATION)
    except ValueError as error:
        _require_generic_identity_error(error)
    else:
        rows = [row for row in result["detections"] if row["rule_id"] == "R017"]
        assert rows and all(row["status"] in {"open", "needs_human_review"} for row in rows), \
            "Another hospital's procedure incorrectly closed positive FIT follow-up"
    assert data == original


@pytest.mark.parametrize("absolute", [False, True])
def test_same_source_same_patient_completed_colonoscopy_positive_control(absolute):
    entries = _hospital_entries(HOSPITAL_A, positive=True, completed=True)
    if not absolute:
        for entry in entries:
            entry.pop("fullUrl")
            row = entry["resource"]
            if "subject" in row:
                row["subject"]["reference"] = "Patient/1001"
            if "result" in row:
                row["result"][0]["reference"] = "Observation/result-1"
    result = analyse_bundle({"resourceType": "Bundle", "type": "collection", "entry": entries}, EVALUATION)
    rows = [row for row in result["detections"] if row["rule_id"] == "R017"]
    assert rows and all(row["status"] == "closed" for row in rows)


def test_missing_patient_reference_never_inherits_single_present_patient():
    entries = _hospital_entries(HOSPITAL_A, positive=True, completed=True)
    entries[-1]["resource"].pop("subject")
    data = {"resourceType": "Bundle", "type": "collection", "entry": entries}
    try:
        result = analyse_bundle(data, EVALUATION)
    except ValueError as error:
        _require_generic_identity_error(error)
    else:
        rows = [row for row in result["detections"] if row["rule_id"] == "R017"]
        assert rows and all(row["status"] in {"open", "needs_human_review"} for row in rows)
        assert not any(row["status"] == "closed" for row in rows)


@pytest.mark.parametrize("path", ["ingest", "browser"])
def test_partial_cross_source_export_cannot_false_close_positive_fit(path):
    # Real feeds can export only newly changed records. No conflicting duplicate
    # event is available to accidentally trigger the graph's duplicate-ID guard.
    a = _hospital_entries(HOSPITAL_A, positive=True, completed=False)
    b = _hospital_entries(HOSPITAL_B, positive=False, completed=True)
    data = {"resourceType": "Bundle", "type": "collection", "entry": [a[0], a[2], b[0], b[3]]}
    try:
        if path == "browser":
            result = analyse_bundle(data, EVALUATION)
            rows = [row["status"] for row in result["detections"] if row["rule_id"] == "R017"]
        else:
            events, _ = bundle_to_events(data, evaluation_time=NOW)
            rows = [row.loop_status for pid, trajectory in events.items()
                    for row in hospital_detector(NOW).process_patient("synthetic", pid, trajectory)
                    if row.rule_id == "R017"]
    except ValueError as error:
        _require_generic_identity_error(error)
    else:
        assert rows and all(status in {"open", "needs_human_review"} for status in rows), \
            "Another source's colonoscopy falsely closed the patient's FIT obligation"
