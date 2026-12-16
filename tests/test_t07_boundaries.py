"""Synthetic boundary expectations added before their corresponding corrections."""
import importlib.util
from pathlib import Path
from dataclasses import replace
import pytest
from src.clinloop_engine.coverage_context import CoverageContext,PREFIX
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.clinical_identity import ReferenceLink,SourceReference
spec=importlib.util.spec_from_file_location('t07_boundary_cases',Path(__file__).with_name('t07_cases.py'));s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)

def resource(b,kind,id):return next(x['resource'] for x in b['entry'] if x['resource']['resourceType']==kind and x['resource']['id']==id)
def run(o,c,b):return match_obligation(o,c,CoverageContext.from_fhir(b,s.SOURCE),as_of=s.AS_OF)

def test_review_of_only_a_final_result_cannot_establish_review_of_b():
    o,c,b,_=s.make_case('review_supported','result_reviewed');f=resource(b,'DiagnosticReport','pathology');p=resource(b,'Procedure','p1')
    for r in (f,p):r['extension']=[x for x in r['extension'] if x.get('valueReference',{}).get('reference')!='BodyStructure/B']
    f['specimen']=[s.ref('Specimen/sA')]
    assert run(o,c,b).status=='conflicting'

def test_missing_responsible_actor_resource_is_unresolved():
    o,c,b,_=s.make_case('review_supported','result_reviewed');b['entry']=[x for x in b['entry'] if x['resource']['resourceType']!='PractitionerRole']
    assert run(o,c,b).status=='unresolved'

def test_source_conflicting_target_links_are_not_overwritten_by_an_annotation():
    o,c,b,labels=s.make_case();a=labels['A'];link=ReferenceLink(a.patient,'target','source_asserted',(SourceReference(a.patient,'BodyStructure/C'),),a.evidence)
    a=replace(a,links=(link,));group=replace(o.coverage.scope,members=(a,labels['B']));o=replace(o,coverage=replace(o.coverage,scope=group))
    assert run(o,c,b).status=='conflicting'


def test_source_resource_version_is_required_for_each_linked_target():
    o,c,b,_=s.make_case();resource(b,'BodyStructure','A').pop('meta')
    assert run(o,c,b).status=='unresolved'


def test_candidate_target_set_cannot_hide_anatomy_conflict_in_an_extra_target():
    o,c,b,_=s.make_case();resource(b,'Procedure','p1')['extension'].append(s.ext('target','BodyStructure/C'))
    resource(b,'BodyStructure','C')['extension']=[s.code('laterality','right')]
    assert run(o,c,b).status=='conflicting'

@pytest.mark.parametrize('milestone',['followup_recommended','order_placed','appointment_scheduled','patient_informed','care_plan_documented'])
def test_remaining_milestones_have_positive_controls_but_do_not_close_pathway(milestone):
    from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,EvidenceSpan
    from src.clinloop_engine.obligation_instances import CompletionEvidence
    o,_,b,_=s.make_case('final_supported',milestone);note=resource(b,'DiagnosticReport','pathology')
    focus={'followup_recommended':'DiagnosticReport/original','order_placed':'ServiceRequest/o1','appointment_scheduled':'Appointment/app','patient_informed':'DiagnosticReport/pathology','care_plan_documented':'DiagnosticReport/pathology'}[milestone]
    task=s.resource('Task','stage',status='completed',focus=s.ref(focus),basedOn=[s.ref('ServiceRequest/o1')],encounter=s.ref('Encounter/e1'),executionPeriod={'end':'2026-11-15T00:00:00Z'},output=[{'valueReference':s.ref('DiagnosticReport/pathology/_history/1')}],extension=[s.ext('target','BodyStructure/A'),s.ext('target','BodyStructure/B'),s.code('action','biopsy_unspecified'),s.code('laterality','left'),s.code('milestone',milestone)])
    if milestone=='appointment_scheduled':b['entry'].append({'resource':{'resourceType':'Appointment','id':'app','meta':{'versionId':'1'},'status':'booked','participant':[{'actor':s.ref('Patient/p'),'status':'accepted'}]}})
    b['entry'].append({'resource':task});d=DocumentRevision(DocumentIdentity(SourceReference(o.patient,'DiagnosticReport/pathology')),'1',note['conclusion']);c=(CompletionEvidence(SourceReference(o.patient,'Task/stage/_history/1'),EvidenceSpan(d,0,len(d.original_text),d.original_text),milestone),)
    r=run(o,c,b);assert r.status=='supported',r.to_dict();assert not r.authorizes_closure


def test_obligation_and_source_deadline_are_immutable_across_partial_and_rejected_decisions():
    o,c,b,_=s.make_case('only_a');before=o.id;deadline=o.deadline
    r=run(o,c,b);assert r.status=='partial' and o.id==before and o.deadline==deadline

def test_sampling_source_report_target_contradiction_is_not_ignored():
    o,c,b,_=s.make_case('only_a');resource(b,'DiagnosticReport','notep1')['extension']=[s.ext('target','BodyStructure/B'),s.code('action','biopsy_unspecified'),s.code('laterality','left')]
    assert run(o,c,b).status=='conflicting'


def test_version_qualified_order_cycle_abstains_without_unbounded_traversal():
    o,c,b,_=s.make_case();resource(b,'ServiceRequest','o0')['basedOn']=[s.ref('ServiceRequest/o1/_history/1')];resource(b,'ServiceRequest','o1')['basedOn']=[s.ref('ServiceRequest/o0/_history/1')]
    assert run(o,c,b).status=='conflicting'

def test_rejected_planned_evidence_retains_versioned_source_status_fact():
    o,c,b,_=s.make_case('planned');r=run(o,c,b)
    assert r.status=='rejected'
    assert any(f.reference.logical_reference=='Procedure/p1' and 'preparation' in f.value_json for f in r.decisions[0].facts)


def test_foreign_absolute_reference_and_duplicate_alias_are_refused_before_matching():
    o,c,b,_=s.make_case();resource(b,'Procedure','p1')['basedOn']=[s.ref('https://foreign.synthetic.invalid/fhir/ServiceRequest/o0')]
    with pytest.raises(ValueError):CoverageContext.from_fhir(b,s.SOURCE)
    o,c,b,_=s.make_case();b['entry'][0]['fullUrl']='urn:uuid:duplicate';b['entry'][1]['fullUrl']='urn:uuid:duplicate'
    with pytest.raises(ValueError):CoverageContext.from_fhir(b,s.SOURCE)


def test_reassessment_of_invalidated_result_does_not_reuse_previous_supported_decision():
    o,c,b,_=s.make_case('final_supported','final_result_available');before=run(o,c,b)
    resource(b,'DiagnosticReport','pathology')['status']='entered-in-error';after=run(o,c,b)
    assert before.status=='supported' and after.status=='rejected'
    assert before.context_id!=after.context_id and before.obligation==after.obligation
    assert before.obligation.deadline==after.obligation.deadline

def test_separate_findings_with_same_rule_do_not_inherit_each_others_coverage():
    from src.clinloop_engine.obligation_instances import CoverageRequirement
    o,c,b,labels=s.make_case('only_a');a=replace(o,coverage=CoverageRequirement(labels['A'],'all_explicit'));other=replace(o,coverage=CoverageRequirement(labels['B'],'all_explicit'))
    assert a.id!=other.id and a.rule_id==other.rule_id
    assert run(a,c,b).status=='supported' and run(other,c,b).status=='rejected'
