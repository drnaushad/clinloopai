"""Independent synthetic development contracts frozen before completion repair."""
from datetime import datetime, timezone
import pytest
from src.clinloop_engine.clinical_identity import DocumentIdentity, DocumentRevision, PatientIdentity, SourceReference
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.target_intelligence import build_catalog, reconcile


def parse(text):
    p = PatientIdentity(SourceIdentity('completion-development', 'research', ()), 'synthetic')
    r = DocumentRevision(DocumentIdentity(SourceReference(p, 'DiagnosticReport/dev')), 'opaque', text)
    c = build_catalog(r, profile='s04')
    return reconcile(r, c.id, profile='s04')


@pytest.mark.parametrize('finding,action,episode,cue', [
    ('Right breast lesion B measures 9 mm.', 'Core biopsy of lesion B recommended', 'Encounter/en', 'by 2027-02-11T08:00:00Z'),
    ('좌측 유방 종괴 다 8 mm.', '종괴 다의 중심부 바늘 생검 권고', 'EpisodeOfCare/ko', '2027-02-11T17:00:00+09:00까지'),
    ('Left breast mass C measures 7 mm.', 'Core biopsy of mass C recommended', 'episode: Encounter/labelled', 'deadline: 2027-02-11T08:00:00Z'),
])
def test_complete_episode_and_exact_deadline_suffix_remain_source_asserted(finding,action,episode,cue):
    result = parse(finding + ' ' + action + '; ' + episode + '; ' + cue + '.')
    o = result.obligations[0]
    assert o.coverage.mode == 'all_explicit'
    assert o.episode.status == 'source_asserted'
    assert o.deadline.due_at == datetime(2027, 2, 11, 8, tzinfo=timezone.utc)
    assert o.deadline.evidence.quote in result.revision.original_text
    assert not o.authorizes_closure


@pytest.mark.parametrize('tail', [
    '; specialist review recommended by 2027-02-11T08:00:00Z',
    '; follow-up visit recommended by 2027-02-11T08:00:00Z',
    '; by 2027-02-11', '; within two weeks',
    '; not by 2027-02-11T08:00:00Z',
    '; by 2027-02-11T08:00:00Z or 2027-02-12T08:00:00Z',
    '; 기한 아님 2027-02-11T08:00:00Z까지',
    '; 전문의 진료 권고; 2027-02-11T08:00:00Z까지',
])
def test_unsupported_suffix_cannot_supply_positive_deadline(tail):
    result = parse('Left breast mass C measures 7 mm. Core biopsy of mass C recommended; Encounter/current' + tail + '.')
    assert all(o.deadline.due_at is None for o in result.obligations)


@pytest.mark.parametrize('continuation', [
    '; deadline not by 2027-02-11T08:00:00Z',
    '; 기한 아님 2027-02-11T08:00:00Z까지',
    '; episode: Encounter/other',
])
def test_contrary_context_preserves_episode_and_deadline_veto(continuation):
    result = parse('Left breast mass C measures 7 mm. Core biopsy of mass C recommended by 2027-02-11T08:00:00Z; Encounter/current' + continuation + '.')
    assert all(o.episode.status != 'source_asserted' for o in result.obligations)
    assert all(o.deadline.due_at is None for o in result.obligations)


@pytest.mark.parametrize('suffix', [';\n\nEncounter/separate', '\n\n; Encounter/separate', '; episode:\n\nEncounter/separate'])
def test_paragraph_boundary_cannot_attach_episode(suffix):
    result = parse('Right breast lesion B 9 mm. Core biopsy of lesion B recommended' + suffix + '.')
    assert all(o.episode.status != 'source_asserted' for o in result.obligations)


def test_unlabelled_reference_and_opposite_side_cannot_create_target():
    result = parse('Left breast mass C 7 mm. BodyStructure/standalone. Right core biopsy of mass C recommended; Encounter/current; by 2027-02-11T08:00:00Z.')
    assert all(o.coverage.mode == 'unresolved_group' for o in result.obligations)
    assert all(not any(l.references for l in f.mention.links if l.kind == 'target') for f in result.findings)
