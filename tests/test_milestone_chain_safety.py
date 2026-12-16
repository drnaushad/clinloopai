"""Synthetic checks of independent clinical milestones. Never close a pathway."""
from dataclasses import replace
import pytest
from test_t07_boundaries import s, resource, run


@pytest.mark.parametrize('defect', ['unavailable', 'wrong_type', 'bad_collection',
    'bad_period', 'wrong_side', 'wrong_episode', 'wrong_output', 'unrelated_order',
    'wrong_procedure_anatomy', 'wrong_procedure_target_version'])
def test_review_requires_the_same_pathology_chain(defect):
    o,c,b,_ = s.make_case('review_supported','result_reviewed')
    assert run(o,c,b).status == 'supported'
    specimen = resource(b,'Specimen','sA')
    review = resource(b,'Task','review')
    result = resource(b,'DiagnosticReport','pathology')
    procedure = resource(b,'Procedure','p1')
    if defect == 'unavailable':
        specimen['status'] = 'entered-in-error'
    elif defect == 'wrong_type':
        specimen['resourceType'] = 'Observation'
        result['specimen'][0] = s.ref('Observation/sA')
    elif defect == 'bad_collection':
        specimen['collection'] = 'unknown'
    elif defect == 'bad_period':
        specimen['collection'] = {'collectedPeriod': []}
    elif defect == 'wrong_side':
        specimen['extension'].append(s.code('laterality','right'))
    elif defect == 'wrong_episode':
        result['encounter'] = s.ref('Encounter/old')
    elif defect == 'wrong_output':
        review['output'] = [{'valueReference':s.ref('DiagnosticReport/notep1')}]
        c = (replace(c[0],evidence=s.make_case()[1][0].evidence),)
    elif defect == 'unrelated_order':
        result['basedOn'] = [s.ref('ServiceRequest/absent')]
    elif defect == 'wrong_procedure_anatomy':
        procedure['bodySite'] = [{'text':'Right breast'}]
    elif defect == 'wrong_procedure_target_version':
        procedure['extension'][0] = s.ext('target','BodyStructure/A/_history/99')
    decision = run(o,c,b)
    assert decision.status not in {'partial','supported'}
    assert not decision.covered_mentions and not decision.authorizes_closure


@pytest.mark.parametrize('recipient', ['Patient/p','Patient/q',None])
def test_notification_requires_patient_recipient(recipient):
    o,c,b,_ = s.make_case('review_supported','result_reviewed')
    task = resource(b,'Task','review')
    task.update(resourceType='Communication',subject=task.pop('for'),about=[task.pop('focus')],
                sent=task.pop('executionPeriod')['end'])
    if recipient:
        task['recipient'] = [s.ref(recipient)]
    task['extension'][-1] = s.code('milestone','patient_informed')
    o = replace(o,milestone='patient_informed')
    c = (replace(c[0],milestone=o.milestone,
                 reference=s.SourceReference(o.patient,'Communication/review/_history/1')),)
    result = run(o,c,b)
    assert (result.status == 'supported') == (recipient == 'Patient/p')
    assert not result.authorizes_closure
