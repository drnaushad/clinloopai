"""Synthetic extension of T07. Never grant closure."""

from pathlib import Path
import sys
import pytest
from src.clinloop_engine.clinical_identity import SourceReference
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.coverage_context import CoverageContext

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
try:
    import t07_cases as s
finally:
    sys.path.pop(0)


def assess(o, candidates, bundle):
    def run(entries):
        ctx = CoverageContext.from_fhir(dict(bundle, entry=entries), s.SOURCE)
        result = match_obligation(o, candidates, ctx, as_of=s.AS_OF)
        assert not result.authorizes_closure
        return result.status

    status = run(bundle["entry"])
    assert status == run(bundle["entry"][::-1])
    return status


@pytest.mark.parametrize(
    "variant,stage,supported",
    [
        ("final_supported", "final_result_available", True),
        ("wrong_specimen", "final_result_available", False),
        ("missing_specimen", "final_result_available", False),
        ("deleted_result", "final_result_available", False),
        ("procedure_pathology_conflict", "final_result_available", False),
        ("review_supported", "result_reviewed", True),
        ("review_no_informed", "patient_informed", False),
        ("final_supported", "result_reviewed", False),
    ],
)
def test_stages(variant, stage, supported):
    assert (assess(*s.make_case(variant, stage)[:3]) == "supported") == supported


@pytest.mark.parametrize(
    "case",
    [
        "delivered",
        "sent_only",
        "wrong_patient",
        "mixed_patients",
        "early",
        "future",
        "malformed",
        "missing",
        "void",
        "unverified_recipient",
    ],
)
def test_notification(case):
    o, (candidate,), b, _ = s.make_case("review_supported", "patient_informed")
    msg = next(
        x["resource"] for x in b["entry"] if x["resource"]["resourceType"] == "Task"
    )
    msg.update(
        resourceType="Communication",
        about=[msg.pop("focus")],
        recipient=[s.ref("Patient/p")],
        sent=msg.pop("executionPeriod")["end"],
        received="2026-11-14T00:00:00Z",
    )
    msg.pop("owner")
    for entry in msg["extension"]:
        if entry["url"] == s.PREFIX + "milestone":
            entry.update(s.code("milestone", "patient_informed"))
    if case == "sent_only":
        msg.pop("received")
    if case == "wrong_patient":
        msg["recipient"] = [s.ref("Patient/q")]
    if case == "mixed_patients":
        msg["recipient"].append(s.ref("Patient/q"))
    if case == "early":
        msg["received"] = "2026-11-12T00:00:00Z"
    if case == "future":
        msg["received"] = "2028-01-01T00:00:00Z"
    if case == "malformed":
        msg["recipient"] = s.ref("Patient/p")
    if case == "missing":
        msg.pop("recipient")
    if case == "void":
        msg["status"] = "entered-in-error"
    if case == "unverified_recipient":
        msg["recipient"][0]["identifier"] = {"value": "other"}
    c = type(candidate)(
        SourceReference(o.patient, "Communication/review/_history/1"),
        candidate.evidence,
        "patient_informed",
        (),
    )
    assert (assess(o, (c,), b) == "supported") == (case == "delivered")
