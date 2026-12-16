"""Synthetic bilingual development probes for cross-section context binding."""
from datetime import datetime, timezone

import pytest

from src.clinloop_engine.adaptive_hybrid import extract_rules
from src.clinloop_engine.clinical_identity import (
    DocumentIdentity, DocumentRevision, PatientIdentity, SourceReference,
)
from src.clinloop_engine.source_identity import SourceIdentity


EN = "Right breast mass G 13 mm.\nCore needle biopsy of mass G is recommended."
KO = "우측 유방 종괴 G는 13 mm입니다.\n종괴 G에 대한 중심부 바늘 생검을 권고합니다."
ROW = ("For core needle biopsy of mass G: episode Encounter/a1; "
       "deadline 2030-10-02T08:00:00+09:00.")
KROW = "종괴 G의 중심부 바늘 생검 메타데이터: 에피소드 Encounter/a1; 기한 2030-10-02T08:00:00+09:00."


def obligation(text):
    patient = PatientIdentity(SourceIdentity("synthetic-check", "metadata"), "test")
    doc = DocumentIdentity(SourceReference(patient, "DiagnosticReport/test"))
    report = extract_rules(DocumentRevision(doc, "1", text))
    assert report.authorizes_closure is False
    item, = report.obligations
    assert item.action == "core_needle_biopsy"
    assert item.coverage.mode == "all_explicit"
    return item


@pytest.mark.parametrize("body,heading,row", [
    (EN, "  History:  ", ROW),
    (EN, "Past medical history:", ROW),
    (EN, "Family history:", ROW),
    (EN, "Cancelled procedures:", ROW),
    (EN, "Unconfirmed:", ROW),
    (KO, "  과거력：  ", KROW),
    (KO, "가족력:", KROW),
    (KO, "취소된 시술:", KROW),
    (KO, "미확정:", KROW),
], ids=["indented-en", "past-medical", "family-en", "cancelled-en", "unconfirmed-en",
        "indented-ko", "family-ko", "cancelled-ko", "unconfirmed-ko"])
def test_noncurrent_metadata_cannot_supply_current_episode_or_time(body, heading, row):
    item = obligation("\r\n".join([body, heading, row]))
    assert item.episode.status != "source_asserted"
    assert item.deadline.due_at is None


@pytest.mark.parametrize("body,heading,row", [
    (EN, "History:\n  Recommendations: ", ROW),
    (KO, "과거력:\n  권고： ", KROW),
], ids=["en", "ko"])
def test_current_section_restores_metadata_with_exact_original_span(body, heading, row):
    text = "\n".join([body, heading, row])
    item = obligation(text)
    assert [ref.reference for ref in item.episode.references] == ["Encounter/a1"]
    assert item.deadline.due_at == datetime(2030, 10, 1, 23, tzinfo=timezone.utc)
    for evidence in (item.episode.evidence, item.deadline.evidence):
        assert text[evidence.start:evidence.end] == evidence.quote == row


@pytest.mark.parametrize("body,row", [(EN, ROW), (KO, KROW)], ids=["en", "ko"])
def test_finding_episode_conflicts_with_new_action_metadata(body, row):
    text = body.replace(".\n", ", Encounter/other.\n") + "\n" + row
    item = obligation(text)
    finding, = item.coverage.required_mentions
    episode = next(link for link in finding.links if link.kind == "episode")
    assert episode.references[0].reference == "Encounter/other"
    assert item.episode.status != "source_asserted"
    assert item.deadline.due_at is None


@pytest.mark.parametrize("body,local,row", [
    (EN, " by 2030-02-30T09:00:00Z", ROW),
    (EN, " by 2030-09-01T09:00:00", ROW),
    (EN, " due by 2030-11-19T08:00:00Z, due by 2030-12-05T08:00:00Z", ROW),
    (KO, " 기한 2030-02-30T09:00:00Z", KROW),
    (KO, " 기한 2030-09-01T09:00:00", KROW),
], ids=["calendar-en", "naive-en", "multiple-en", "calendar-ko", "naive-ko"])
def test_bad_or_conflicting_local_deadlines_are_not_overridden(body, local, row):
    item = obligation(body[:-1] + local + ".\n" + row)
    assert item.deadline.due_at is None


@pytest.mark.parametrize("text", [
    EN[:-1] + " by 2030-09-01T09:00:00+09:79.",
    KO[:-1] + " 기한 2030-09-01T09:00:00-01:65.",
    EN + "\n" + ROW.replace("+09:00", "+09:76"),
    KO + "\n" + KROW.replace("+09:00", "-01:60"),
], ids=["local-en", "local-ko", "metadata-en", "metadata-ko"])
def test_invalid_timezone_minutes_cannot_normalize_to_another_instant(text):
    assert obligation(text).deadline.due_at is None


def test_matching_episode_and_same_instant_in_different_offsets_are_preserved():
    body = EN.replace("13 mm", "13 mm, Encounter/a1")
    item = obligation(body[:-1] + " by 2030-10-01T23:00:00Z.\n" + ROW)
    assert item.episode.references[0].reference == "Encounter/a1"
    assert item.deadline.due_at == datetime(2030, 10, 1, 23, tzinfo=timezone.utc)
