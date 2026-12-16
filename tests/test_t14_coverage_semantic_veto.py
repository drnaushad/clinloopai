"""Independently frozen T14 development safety counterexamples, synthetic only.

Research profile remains authoritative: supplied raw semantics can veto, never
promote an unknown action, change a subtype, establish identity, or close care.
"""
from dataclasses import replace
import pytest
import t07_cases as support
from src.clinloop_engine.clinical_identity import DocumentRevision,EvidenceSpan
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.clinical_coverage import match_obligation

def evaluate(obligation,candidates,bundle):
    result=match_obligation(obligation,candidates,CoverageContext.from_fhir(bundle,support.SOURCE),as_of=support.AS_OF)
    assert result.authorizes_closure is False
    return result

def procedure(bundle):
    return next(e['resource'] for e in bundle['entry'] if e['resource']['resourceType']=='Procedure')

def test_competing_supplied_procedure_types_veto_singleton_research_action():
    o,c,b,_=support.make_case('one_procedure_both')
    procedure(b)['code']={'text':'Breast core needle biopsy','coding':[{'system':'http://example.invalid/unknown','code':'synthetic-unknown','display':'Fine needle aspiration'}]}
    assert evaluate(o,c,b).status=='conflicting'

@pytest.mark.parametrize('concept',[
    {'coding':[{'system':'http://example.invalid/unknown','code':'synthetic-unknown'}]},
    {'coding':[{'system':'http://example.invalid/unknown','code':'synthetic-unknown','display':'Breast biopsy'}]},
    {'text':'uninterpretable synthetic procedure'},
])
def test_supplied_unknown_raw_code_cannot_borrow_authority_from_display(concept):
    o,c,b,_=support.make_case('one_procedure_both');procedure(b)['code']=concept
    assert evaluate(o,c,b).status=='unresolved'

def test_recognized_raw_core_cannot_promote_generic_profile_action_to_core():
    o,c,b,_=support.make_case('one_procedure_both');o=replace(o,action='core_needle_biopsy')
    procedure(b)['code']={'text':'Breast core needle biopsy'}
    assert evaluate(o,c,b).status!='supported'

def test_raw_same_action_cannot_promote_wrong_milestone():
    o,c,b,_=support.make_case('one_procedure_both');o=replace(o,milestone='pathology_result_available')
    procedure(b)['code']={'text':'Breast biopsy'}
    assert evaluate(o,c,b).status!='supported'

@pytest.mark.parametrize('text',[
    'Breast biopsy was not performed.',
    'Breast biopsy is planned.',
    '유방 생검 취소됨.',
    '유방 조직검사 시행 여부 불확실.',
])
def test_contradictory_candidate_source_assertions_veto_performed_status(text):
    o,c,b,_=support.make_case('one_procedure_both')
    note=next(e['resource'] for e in b['entry'] if e['resource']['resourceType']=='DiagnosticReport' and e['resource']['id']=='notep1')
    note['conclusion']=text
    revision=DocumentRevision(c[0].evidence.revision.document,c[0].evidence.revision.version,text)
    candidate=replace(c[0],evidence=EvidenceSpan(revision,0,len(text),text))
    assert evaluate(o,(candidate,),b).status!='supported'
