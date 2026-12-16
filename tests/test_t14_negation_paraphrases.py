"""Independent final-review common negation counterexamples; synthetic only."""
from dataclasses import replace
import pytest
import t07_cases as support
from src.clinloop_engine.clinical_identity import DocumentRevision,EvidenceSpan
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.breast_semantics import assertion,completion_veto

@pytest.mark.parametrize('text',[
    'Breast biopsy has not been performed.',
    'Breast biopsy not yet performed.',
    'Breast biopsy could not be performed.',
    '유방 생검 시행되지 않았음.',
])
def test_standard_negated_performance_paraphrases_veto_research_support(text):
    assert assertion(text) in {'negated','uncertain'}
    assert completion_veto(text) is True
    o,c,b,_=support.make_case('one_procedure_both')
    note=next(e['resource'] for e in b['entry'] if e['resource']['resourceType']=='DiagnosticReport' and e['resource']['id']=='notep1');note['conclusion']=text
    revision=DocumentRevision(c[0].evidence.revision.document,c[0].evidence.revision.version,text)
    candidate=replace(c[0],evidence=EvidenceSpan(revision,0,len(text),text))
    result=match_obligation(o,(candidate,),CoverageContext.from_fhir(b,support.SOURCE),as_of=support.AS_OF)
    assert result.status!='supported' and result.authorizes_closure is False

def test_negation_of_complications_does_not_deny_completed_sampling():
    text='Breast biopsy was performed without complications.'
    assert assertion(text)=='completed' and completion_veto(text) is False

@pytest.mark.parametrize('fields',[
    {'code':{'text':'Right breast biopsy'}},
    {'code':{'text':'Breast biopsy'},'bodySite':[{'text':'Right breast'}]},
    {'code':{'text':'Left breast biopsy'},'bodySite':[{'text':'Right breast'}]},
])
def test_supplied_raw_anatomy_contradiction_vetoes_left_research_target(fields):
    o,c,b,_=support.make_case('one_procedure_both')
    procedure=next(e['resource'] for e in b['entry'] if e['resource']['resourceType']=='Procedure');procedure.update(fields)
    result=match_obligation(o,c,CoverageContext.from_fhir(b,support.SOURCE),as_of=support.AS_OF)
    assert result.status=='conflicting' and result.authorizes_closure is False
