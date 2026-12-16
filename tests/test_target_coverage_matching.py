"""Frozen expectations exercise the inactive matcher through real supplied FHIR."""
import importlib.util,json
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('t07_support',Path(__file__).with_name('t07_cases.py'));support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
REFERENCE=json.loads((Path(__file__).parent/'fixtures/t07_coverage_reference.json').read_text())

@pytest.mark.parametrize('case',REFERENCE['cases'],ids=lambda c:c['id']+'-'+c['variant'])
def test_independent_expected_coverage(case):
    from src.clinloop_engine.coverage_context import CoverageContext
    from src.clinloop_engine.clinical_coverage import match_obligation
    o,c,b,labels=support.make_case(case['variant'],case['required_milestone'])
    result=match_obligation(o,c,CoverageContext.from_fhir(b,support.SOURCE),as_of=support.AS_OF)
    assert result.status==case['expected_status'],result.to_dict()
    assert set(result.covered_mentions)=={labels[x].id for x in case['expected_covered_targets']}
    assert result.obligation==o and result.obligation.deadline==o.deadline
    assert result.authorizes_closure is False and result.to_dict()['clinical_use_authorized'] is False
    assert result.reasons and (result.decisions or not c)
    for decision in result.decisions:
        assert decision.obligation_id==o.id and decision.candidate_id in {x.id for x in c}
        assert decision.required_action==o.action and decision.required_milestone==o.milestone
        assert decision.reasons and decision.supporting_evidence


def test_resource_order_candidate_order_repeat_and_snapshot_mutation_are_stable():
    from src.clinloop_engine.coverage_context import CoverageContext
    from src.clinloop_engine.clinical_coverage import match_obligation
    o,c,b,_=support.make_case('two_procedures_ab');ctx=CoverageContext.from_fhir(b,support.SOURCE)
    first=match_obligation(o,c,ctx,as_of=support.AS_OF).to_dict()
    b['entry'].reverse();second=match_obligation(o,tuple(reversed(c)),CoverageContext.from_fhir(b,support.SOURCE),as_of=support.AS_OF).to_dict()
    assert first==second
    b['entry'].clear()
    assert match_obligation(o,c,ctx,as_of=support.AS_OF).to_dict()==first
