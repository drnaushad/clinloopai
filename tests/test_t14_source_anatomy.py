"""Synthetic anatomy conflict regressions; typed target policy never replaced."""
import pytest
import t07_cases as support
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.clinical_coverage import match_obligation

@pytest.mark.parametrize('text',['Prostate biopsy','Lung biopsy','위 조직검사'])
def test_known_other_organ_cannot_inherit_breast_research_target(text):
    o,c,b,_=support.make_case('one_procedure_both')
    procedure=next(e['resource'] for e in b['entry'] if e['resource']['resourceType']=='Procedure')
    procedure['code']={'text':text}
    result=match_obligation(o,c,CoverageContext.from_fhir(b,support.SOURCE),as_of=support.AS_OF)
    assert result.status=='conflicting' and result.authorizes_closure is False

@pytest.mark.parametrize('text',['Left breast biopsy','좌측 유방 생검'])
def test_compatible_raw_anatomy_does_not_replace_other_coverage_gates(text):
    o,c,b,_=support.make_case('one_procedure_both')
    procedure=next(e['resource'] for e in b['entry'] if e['resource']['resourceType']=='Procedure')
    procedure['code']={'text':text}
    result=match_obligation(o,c,CoverageContext.from_fhir(b,support.SOURCE),as_of=support.AS_OF)
    assert result.status=='supported' and result.authorizes_closure is False
