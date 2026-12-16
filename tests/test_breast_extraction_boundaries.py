"""Extra source/assertion boundaries before expanding the bounded extractor."""
import pytest
from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.breast_extraction import extract_report

def extract(text):
    p=PatientIdentity(SourceIdentity('synthetic-parent','text'),'p')
    return extract_report(DocumentRevision(DocumentIdentity(SourceReference(p,'Report/r')),'1',text))

@pytest.mark.parametrize('text',[
 'Left breast mass A 12 mm, biopsy of mass A is recommended.',
 '좌측 유방 종괴 A 12 mm, 종괴 A 생검을 권고합니다.',
])
def test_same_clause_explicit_description_and_action_retained(text):
    r=extract(text);assert len(r.findings)==1 and len(r.actions)==1
    assert r.actions[0].finding_ids==(r.findings[0].mention.id,)

@pytest.mark.parametrize('text',[
 'Left breast mass A 12 mm and right breast mass B 8 mm. Biopsy of both masses is recommended.',
 '좌측 유방 종괴 A 12 mm 및 우측 유방 종괴 B 8 mm. 두 종괴 모두 생검을 권고합니다.',
])
def test_explicit_coordinated_anatomical_targets_are_distinct_mentions(text):
    r=extract(text);assert len(r.findings)==2
    assert {f.mention.anatomy.laterality for f in r.findings}=={'left','right'}
    assert len(r.actions[0].finding_ids)==2

def test_unspecified_recommendation_after_multiple_contiguous_findings_is_unresolved():
    r=extract('Left breast mass A 12 mm. Right breast mass B 8 mm. Biopsy is recommended.')
    assert len(r.findings)==2 and not r.actions[0].finding_ids
    assert r.obligations[0].coverage.mode=='unresolved_group'

@pytest.mark.parametrize('text',[
 'Left breast mass A 12 mm. Biopsy of mass A is not completed.',
 '좌측 유방 종괴 A 12 mm. 종괴 A 생검을 완료하지 않았습니다.',
])
def test_negated_completion_is_not_a_completed_action(text):
    r=extract(text);assert r.actions[0].assertion=='negated' and not r.obligations

def test_question_and_unknown_action_do_not_make_unconditional_obligation():
    r=extract('Left breast mass A 12 mm. Biopsy of mass A is recommended?')
    assert r.actions[0].assertion=='uncertain' and not r.obligations

def test_repeated_same_label_does_not_create_explicit_two_target_group():
    r=extract('Findings: Left breast mass A 12 mm. Impression: Left breast mass A 12 mm. Biopsy of both masses is recommended.')
    assert len(r.findings)==2
    assert not r.actions[0].finding_ids
    assert all(g.assignment=='unresolved' for g in r.groups)

@pytest.mark.parametrize('text',[
 'Left breast mass A measures 12 x 9 x 8 mm.',
 '좌측 유방 종괴 A 12 × 9 × 8 mm.',
])
def test_explicit_multidimensional_shared_unit_is_preserved_without_conversion(text):
    r=extract(text)
    assert {(m.value,m.unit) for m in r.findings[0].mention.measurements}=={('12','mm'),('9','mm'),('8','mm')}
    for m in r.findings[0].mention.measurements:
        assert m.evidence.quote==text[m.evidence.start:m.evidence.end]

def test_long_original_source_can_be_exported_without_repeating_it_inside_every_record():
    r=extract('Left breast mass A 10 mm. Biopsy of mass A is recommended.\n'+'Source padding. '*6000)
    assert r.to_dict()['original_text']==r.revision.original_text

def test_conflicting_finding_label_can_identify_the_mention_without_establishing_target_coverage():
    r=extract('Left breast mass A 10 mm, right side also stated. Biopsy of mass A is recommended.')
    assert r.findings[0].mention.assertion=='conflicting'
    assert r.actions[0].finding_ids==(r.findings[0].mention.id,)
    assert r.obligations[0].coverage.mode=='unresolved_group'


def test_shared_left_and_right_descriptor_is_not_truncated_into_right_only():
    r=extract('Left and right breast mass A 10 mm. Biopsy of mass A is recommended.')
    assert r.findings[0].mention.anatomy.laterality=='conflicting'
    assert r.findings[0].mention.evidence.quote.startswith('Left and right')

def test_conflicting_reference_evidence_covers_both_source_assertions():
    r=extract('Left breast mass A 10 mm. Specimen/a is recorded for mass A. Specimen/b is recorded for mass A.')
    link=r.findings[0].mention.links[0]
    assert link.status=='conflicting'
    assert 'Specimen/a' in link.evidence.quote and 'Specimen/b' in link.evidence.quote
