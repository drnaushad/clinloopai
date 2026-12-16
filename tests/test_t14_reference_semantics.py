"""Independently specified synthetic development expectations, frozen before T14 fixes."""
import json
from pathlib import Path
import pytest
from src.clinloop_engine.breast_extraction import extract_report
from src.clinloop_engine.clinical_identity import DocumentIdentity,DocumentRevision,PatientIdentity,SourceReference
from src.clinloop_engine.source_identity import SourceIdentity

PACKET=json.loads((Path(__file__).parent/'fixtures/t14_bilingual_development.json').read_text())
SOURCE=SourceIdentity('synthetic-t14-reference','text')
def extract(text):
    patient=PatientIdentity(SOURCE,'p')
    return extract_report(DocumentRevision(DocumentIdentity(SourceReference(patient,'Report/r')),'1',text))

@pytest.mark.parametrize('case',PACKET['cases'],ids=lambda c:c['id'])
def test_hand_specified_bilingual_action_and_assertion(case):
    result=extract(case['text'])
    assert len(result.actions)==1
    action=result.actions[0]
    assert (action.action,action.assertion)==(case['action'],case['assertion'])
    assert len(result.obligations)==case['obligations']
    assert len(result.findings)==1 and result.findings[0].label=='A'
    assert action.finding_ids==(result.findings[0].mention.id,)
    assert not result.authorizes_closure
    assert result.revision.original_text==case['text']
    assert action.evidence.quote==case['text'][action.evidence.start:action.evidence.end]
    assert all(o.milestone=='sampling_performed' and not o.authorizes_closure for o in result.obligations)

@pytest.mark.parametrize('text',[
 '🩺 e\u0301 소견: 좌측 유방 종괴 A 10 mm. 종괴 A 총생검 시행함.',
 '🩺 e\u0301 Findings: Left breast mass A 10 mm. Core needle biopsy of mass A was performed.',
])
def test_original_unicode_codepoints_survive_extraction(text):
    result=extract(text)
    assert len(result.actions)==1 and result.actions[0].assertion=='completed'
    assert result.revision.original_text==text
    for fact in [result.actions[0].evidence,*[f.mention.evidence for f in result.findings]]:
        assert text[fact.start:fact.end]==fact.quote
        assert fact.revision.original_text==text

@pytest.mark.parametrize('text',[
 'Left breast mass A 10 mm. Left breast mass B 12 mm. Core needle biopsy is recommended.',
 '좌측 유방 종괴 A 10 mm. 좌측 유방 종괴 B 12 mm. 총생검을 권고합니다.',
 'Left breast mass A 10 mm. Left breast mass B 12 mm. Core needle biopsy of mass A or mass B is recommended.',
 '좌측 유방 종괴 A 10 mm. 좌측 유방 종괴 B 12 mm. 종괴 A 또는 종괴 B 총생검 권고.',
])
def test_ambiguous_target_never_inherits_both_findings(text):
    result=extract(text)
    assert len(result.findings)==2 and len(result.obligations)==1
    assert not result.actions[0].finding_ids
    assert result.obligations[0].coverage.mode=='unresolved_group'
    assert not result.authorizes_closure

@pytest.mark.parametrize('text',[
 'Left breast mass A 10 mm. Photon wand of mass A performed.',
 '좌측 유방 종괴 A 10 mm. 종괴 A 광자봉 시행함.',
])
def test_unfamiliar_procedure_does_not_invent_sampling(text):
    result=extract(text)
    assert not result.actions and not result.obligations

@pytest.mark.parametrize('text,expected',[
 ('유방 중심부 바늘 생검 시행함','core_needle_biopsy'),
 ('유방 세침흡인검사 시행함','fine_needle_aspiration'),
 ('유방 조직검사 시행함','biopsy_unspecified'),
 ('유방 진공보조생검 시행함','vacuum_assisted_biopsy'),
 ('유방 절제생검 시행함','excisional_biopsy'),
 ('Breast core needle biopsy performed','core_needle_biopsy'),
])
def test_fhir_completed_breast_sampling_recognized_without_method_conflation(text,expected):
    from src.clinloop_engine.fhir_ingest import _map_procedure
    resource={'resourceType':'Procedure','id':'x','status':'completed','subject':{'reference':'Patient/p'},
              'performedDateTime':'2026-11-01T12:00:00Z','code':{'text':text}}
    result=_map_procedure(resource)
    assert len(result)==1 and result[0][0]=='breast_biopsy'
    assert result[0][2]['sampling_action']==expected
    assert result[0][2]['procedure']==text
    assert 'breast' in result[0][2]['body_regions']
