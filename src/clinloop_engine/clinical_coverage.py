"""Inactive T07 explainable target/milestone matching, never clinical closure.

SUPPORTED is conditional on the fixed research profile and supplied snapshot. It
is not clinical truth, source authentication, an equivalence policy or approval.
"""
from __future__ import annotations
from dataclasses import dataclass,field
from datetime import datetime,timezone
from typing import Literal
from .clinical_identity import EvidenceSpan,_require,_instant,ContractError,source_instant
from .obligation_instances import ObligationInstance,CompletionEvidence,ContractRegistry
from .coverage_context import (CoverageContext,CoverageIssue,SourceFact,refs,codes,target_refs,owner,fail,canonical_json,digest)

CoverageStatus=Literal['supported','partial','unresolved','rejected','conflicting','unsupported']
MILESTONES={'followup_recommended','order_placed','appointment_scheduled','sampling_performed','final_result_available','pathology_result_available','result_reviewed','patient_informed','care_plan_documented'}

@dataclass(frozen=True)
class CandidateDecision:
    obligation_id: str
    candidate_id: str
    status: CoverageStatus
    covered_mentions: tuple[str,...]
    reasons: tuple[str,...]
    source_namespace: str
    patient_id: str
    candidate_namespace: str
    candidate_patient_id: str
    required_action: str
    required_milestone: str
    candidate_reference: str
    supporting_evidence: tuple[EvidenceSpan,...]
    facts: tuple[SourceFact,...] = ()
    relationships: tuple[str,...] = ()
    @property
    def authorizes_closure(self):return False

@dataclass(frozen=True)
class CoverageAssessment:
    obligation: ObligationInstance
    decisions: tuple[CandidateDecision,...]
    status: CoverageStatus
    covered_mentions: tuple[str,...]
    missing_mentions: tuple[str,...]
    reasons: tuple[str,...]
    context_id: str
    as_of: datetime
    authorizes_closure: bool = field(default=False,init=False)
    def to_dict(self):
        def span(s):return {'revision_id':s.revision.id,'document':s.revision.document.reference.reference,'version':s.revision.version,'start':s.start,'end':s.end,'quote':s.quote}
        return {'schema':'clinloop.research.coverage.v1','obligation_id':self.obligation.id,'status':self.status,'source_namespace':self.obligation.patient.namespace,'patient_id':self.obligation.patient.local_id,
            'required_action':self.obligation.action,'required_milestone':self.obligation.milestone,'recommendation':span(self.obligation.recommendation),
            'deadline':self.obligation.deadline.due_at.isoformat() if self.obligation.deadline.due_at else None,'deadline_basis':self.obligation.deadline.basis,
            'covered_mentions':list(self.covered_mentions),'missing_mentions':list(self.missing_mentions),'reasons':list(self.reasons),'context_id':self.context_id,'as_of':self.as_of.isoformat(),
            'decisions':[{'candidate_id':d.candidate_id,'status':d.status,'source_namespace':d.source_namespace,'patient_id':d.patient_id,'candidate_namespace':d.candidate_namespace,'candidate_patient_id':d.candidate_patient_id,'required_action':d.required_action,'required_milestone':d.required_milestone,'candidate_reference':d.candidate_reference,'covered_mentions':list(d.covered_mentions),'reasons':list(d.reasons),'supporting_evidence':[span(s) for s in d.supporting_evidence],'relationships':list(d.relationships),'facts':[{'reference':f.reference.reference,'pointer':f.pointer,'value_json':f.value_json,'resource_sha256':f.resource_sha256} for f in d.facts]} for d in self.decisions],
            'clinical_use_authorized':False,'authorizes_closure':False,'whole_care_pathway_complete':False}


def _source_check(o,c,ctx):
    trusted=(ctx.source.institution,ctx.source.source)
    if any((p.source.institution,p.source.source)!=trusted for p in (o.patient,c.reference.patient)):
        fail('rejected','source_namespace_mismatch')


def _patient_check(o,c,ctx):
    if c.reference.patient.local_id!=o.patient.local_id:fail('rejected','patient_mismatch')
    # Resource ownership is established separately from the caller's reference.
    for ref in (c.reference.reference,c.evidence.revision.document.reference.reference):
        r=ctx.resolve(ref)
        if owner(r) is None:fail('unresolved','patient_relationship_unknown')
        if owner(r)!='Patient/'+o.patient.local_id:fail('rejected','patient_mismatch')


def _time(value):
    try:return source_instant(value)
    except ContractError:fail('unresolved','temporal_relationship_unknown')


def _event_time(r):
    kind=r['resourceType']
    if kind=='Procedure':
        fields={'performedDateTime','performedPeriod','performedString','performedAge','performedRange'}
        if len(fields.intersection(r))>1:fail('conflicting','multiple_performed_time_fields')
        if 'performedDateTime' in r:return _time(r['performedDateTime'])
        period=r.get('performedPeriod')
        if not isinstance(period,dict):fail('unresolved','temporal_relationship_unknown')
        end=_time(period.get('end'))
        if 'start' in period and _time(period['start'])>end:fail('conflicting','procedure_interval_conflict')
        return end
    if kind=='DiagnosticReport':return _time(r.get('issued'))
    if kind=='Task':
        period=r.get('executionPeriod')
        if not isinstance(period,dict):fail('unresolved','temporal_relationship_unknown')
        end=_time(period.get('end'))
        if 'start' in period and _time(period['start'])>end:fail('conflicting','task_interval_conflict')
        return end
    if kind=='Communication':return _time(r.get('sent'))
    fail('unsupported','resource_milestone_unavailable')


def _temporal_check(original,event,document,as_of):
    issued=_time(original.get('issued'));completed=_event_time(event)
    if completed<issued or completed>as_of:fail('rejected','temporal_invalidity')
    if event['resourceType']=='Communication':
        received=_time(event.get('received'))
        if received<completed or received>as_of:fail('rejected','receipt_temporal_invalidity')
        completed=received
    if document.get('issued') and _time(document['issued'])>as_of:fail('rejected','evidence_not_yet_available')
    if event['resourceType']=='Procedure' and document['resourceType']=='DiagnosticReport':
        if _time(document.get('issued'))<completed:fail('conflicting','report_predates_sampling')
    return completed


def _action_check(o,event):
    actual=codes(event,'action')
    if not actual:fail('unresolved','required_action_unknown')
    if len(actual)>1:fail('conflicting','contradictory_action')
    if actual!={o.action}:fail('rejected','required_action_mismatch')
    # Raw source semantics can only veto an already exact research code.
    # No translation, display or NLP result can supply a missing coded action.
    if 'code' in event:
        from .breast_semantics import concept_action, completion_veto
        raw,state=concept_action(event['code'])
        if state=='conflicting':fail('conflicting','source_action_semantics_conflict')
        if state!='known':fail('unresolved','source_action_semantics_unknown')
        if raw!=o.action:fail('conflicting','source_action_semantics_conflict')
        from .fhir_ingest import _concept_text
        if completion_veto(_concept_text(event['code'])):fail('conflicting','source_action_assertion_conflict')



def _milestone_check(o,c,event,ctx):
    required=o.milestone;kind=event['resourceType'];status=event.get('status')
    if required not in MILESTONES:fail('unsupported','unsupported_milestone')
    if c.milestone!=required:fail('rejected','wrong_milestone')
    if required=='sampling_performed':
        if kind!='Procedure':fail('rejected','wrong_milestone_resource')
        if status is None:fail('unresolved','procedure_status_unavailable')
        if status!='completed':fail('rejected','procedure_not_performed')
    elif required in {'final_result_available','pathology_result_available'}:
        if kind!='DiagnosticReport':fail('rejected','wrong_milestone_resource')
        if status not in {'final','amended','corrected','appended'}:fail('rejected','result_not_final')
        if codes(event,'milestone')!={required}:fail('unresolved','result_milestone_unverified')
    else:
        if kind not in {'Task','Communication'}:fail('rejected','wrong_milestone_resource')
        if status!='completed':fail('rejected','milestone_not_completed')
        if codes(event,'milestone')!={required}:fail('rejected','wrong_milestone')
        if kind=='Communication' and required!='patient_informed':fail('unsupported','unsupported_communication_milestone')
        if kind=='Communication':
            # A group-level receipt cannot attest delivery to this individual.
            recipients=event.get('recipient')
            if recipients!=[{'reference':'Patient/'+o.patient.local_id}]:
                fail('unresolved','patient_recipient_unverified')


def _orders(r,ctx,patient):
    visited=set()
    def visit(reference,path):
        logical=reference.split('/_history/')[0]
        if logical in path:fail('conflicting','cyclic_order_pathway')
        if logical in visited:return
        if len(visited)>=32 or len(path)>=32:fail('unresolved','pathway_traversal_limit')
        if not reference.startswith('ServiceRequest/'):fail('unresolved','unsupported_pathway_reference')
        order=ctx.require(reference,patient)
        for parent in refs(order.get('basedOn')):visit(parent,path|{logical})
        visited.add(logical)
    for reference in refs(r.get('basedOn')):visit(reference,set())
    return visited


def _episodes(r,ctx,patient):
    encounters=refs(r.get('encounter'));episodes=set()
    if len(encounters)>1:fail('conflicting','contradictory_encounter')
    for reference in encounters:
        encounter=ctx.require(reference,patient)
        for ep in refs(encounter.get('episodeOfCare')):
            ctx.require(ep,patient);episodes.add(ep.split('/_history/')[0])
    return {x.split('/_history/')[0] for x in encounters},episodes


def _episode_check(o,original,event,ctx):
    want_enc,want_ep=_episodes(original,ctx,o.patient);got_enc,got_ep=_episodes(event,ctx,o.patient)
    links = [o.episode, *(link for mention in o.coverage.required_mentions
                          for link in mention.links if link.kind=='episode')]
    for link in links:
        if link.status=='conflicting':fail('conflicting','obligation_episode_conflict')
        if link.status=='unresolved' and link.evidence is not None:
            fail('unresolved','explicit_episode_requires_review')
        for reference in link.references:
            if reference.logical_reference not in want_enc|want_ep:
                fail('conflicting','obligation_episode_source_conflict')
            ctx.require(reference.reference,o.patient)
            if reference.resource_type=='EpisodeOfCare' and reference.logical_reference not in got_ep:
                fail('conflicting' if got_ep else 'unresolved','required_episode_not_established')
    orders=_orders(original,ctx,o.patient)&_orders(event,ctx,o.patient)
    if want_ep and got_ep and not want_ep&got_ep:
        fail('conflicting' if orders else 'rejected','episode_relationship_mismatch')
    if want_enc&got_enc:return ('same_encounter_with_separate_target_check',)
    if want_ep&got_ep:return ('explicit_shared_episode',)
    if orders:return ('explicit_order_pathway',)
    fail('unresolved','episode_relationship_unknown')


def _pathway_facts(original,event,ctx,patient):
    resources={}
    for r in (original,event):
        for reference in refs(r.get('encounter')):
            encounter=ctx.require(reference,patient);resources[reference]=encounter
            for ep in refs(encounter.get('episodeOfCare')):resources[ep]=ctx.require(ep,patient)
        for reference in _orders(r,ctx,patient):resources[reference]=ctx.require(reference,patient)
    return [ctx.fact(r,'',patient) for reference,r in sorted(resources.items())]


def _candidate_targets(event,ctx,patient):
    targets=target_refs(event)
    if not targets:fail('unresolved','target_relationship_unknown')
    for reference in targets:ctx.require(reference,patient)
    return {r.split('/_history/')[0] for r in targets}


def _anatomy(event):
    side=codes(event,'laterality')
    if len(side)>1:fail('conflicting','contradictory_laterality')
    if side not in ({'left'},{'right'}):fail('unresolved','laterality_unknown')
    # Supplied raw anatomy may contradict a research annotation, never replace it.
    from .fhir_ingest import _concept_text, biopsy_regions
    from .breast_extraction import _laterality
    from .report_text import NormalizedView
    sites=event.get('bodySite',[])
    if not isinstance(sites,list) or any(not isinstance(b,dict) for b in sites):fail('unresolved','invalid_anatomy')
    raw_anatomy=NormalizedView(_concept_text(event.get('code'))+' '+' '.join(_concept_text(b) for b in sites)).text
    raw_side=_laterality(raw_anatomy)
    if raw_side!='unknown' and side!={raw_side}:fail('conflicting','source_anatomy_conflict')
    regions=set(biopsy_regions(raw_anatomy))
    if regions and regions!={'breast'}:fail('conflicting','source_anatomy_conflict')
    return side


def _target_check(o,event,ctx,bindings):
    actual=_candidate_targets(event,ctx,o.patient);side=_anatomy(event)
    matching={id for id,(ref,mention) in bindings.items() if ref in actual}
    if not matching:fail('rejected','target_mismatch')
    for id in matching:
        expected=bindings[id][1].anatomy.laterality
        if side!={expected}:fail('rejected','laterality_mismatch')
    for reference in actual:
        if codes(ctx.require(reference,o.patient),'laterality')!=side:fail('conflicting','candidate_target_anatomy_conflict')
    return matching,actual


def _contradiction_check(event,ctx,patient,targets):
    if event['resourceType']!='Procedure':return []
    from .breast_semantics import completion_veto, procedure_notes_veto
    if procedure_notes_veto(event):fail('conflicting','procedure_annotation_requires_review')
    facts=[]
    event_encounters,event_episodes=_episodes(event,ctx,patient)
    for reference in refs(event.get('report')):
        report=ctx.require(reference,patient);reported=target_refs(report)
        for target in reported:ctx.require(target,patient)
        if reported and not {x.split('/_history/')[0] for x in reported}.issubset(targets):fail('conflicting','procedure_report_target_conflict')
        for name in ('laterality','action'):
            values=codes(report,name)
            if values and values!=codes(event,name):fail('conflicting','procedure_report_code_conflict')
        if report['resourceType']=='DiagnosticReport':
            text=report.get('conclusion','')
            if not isinstance(text,str):fail('unresolved','sampling_report_text_unavailable')
            if completion_veto(text):fail('conflicting','linked_report_assertion_conflict')
            encounters,episodes=_episodes(report,ctx,patient)
            if episodes and event_episodes and episodes.isdisjoint(event_episodes):
                fail('conflicting','procedure_report_episode_conflict')
            if encounters and event_encounters and encounters!=event_encounters and not episodes & event_episodes:
                fail('unresolved','procedure_report_relationship_unknown')
        facts.append(ctx.fact(report,'',patient))
    return facts


def _specimen_check(result,ctx,o,as_of):
    references=refs(result.get('specimen'))
    if not references:fail('unresolved','specimen_relationship_unknown')
    _episode_check(o,ctx.document(o.recommendation.revision,o.patient),result,ctx)
    declared=target_refs(result);collected=set();facts=[]
    linked=[r for r in ctx.resources() if r['resourceType']=='Procedure' and result['resourceType']+'/'+result['id'] in {x.split('/_history/')[0] for x in refs(r.get('report'))}]
    if not linked:fail('unresolved','specimen_procedure_relationship_unknown')
    eligible=[]
    for raw in linked:
        p=ctx.require('Procedure/'+raw['id'],o.patient)
        if p.get('status')!='completed':fail('conflicting','final_result_procedure_not_performed')
        original=ctx.document(o.recommendation.revision,o.patient)
        if _event_time(p)<_time(original.get('issued')):fail('rejected','specimen_from_prior_obligation')
        if _event_time(p)>_event_time(result) or _event_time(p)>as_of:fail('conflicting','specimen_temporal_conflict')
        _episode_check(o,ctx.document(o.recommendation.revision,o.patient),p,ctx)
        _action_check(o,p)
        if _anatomy(p)!=codes(result,'laterality'):fail('conflicting','pathology_anatomy_conflict')
        facts+=_contradiction_check(p,ctx,o.patient,_candidate_targets(p,ctx,o.patient))
        eligible.append(p)
        facts.append(ctx.fact(p,'',o.patient))
        facts+=_pathway_facts(original,p,ctx,o.patient)
    for reference in references:
        specimen=ctx.require(reference,o.patient);targets=target_refs(specimen)
        if specimen['resourceType']!='Specimen':fail('rejected','wrong_specimen_resource')
        if specimen.get('status')!='available':fail('unresolved','specimen_quality_unverified')
        if codes(specimen,'laterality') and codes(specimen,'laterality')!=codes(result,'laterality'):
            fail('conflicting','specimen_anatomy_conflict')
        if not targets:fail('unresolved','specimen_target_relationship_unknown')
        for target in targets:ctx.require(target,o.patient)
        if not targets.issubset(declared):fail('conflicting','contradictory_target_specimen_evidence')
        requests=refs(specimen.get('request'))
        for request in requests:ctx.require(request,o.patient)
        related=[p for p in eligible if targets.issubset(target_refs(p)) and
                 {x.split('/_history/')[0] for x in requests}&_orders(p,ctx,o.patient)]
        if not related:fail('conflicting','contradictory_target_specimen_evidence')
        collection=specimen.get('collection',{})
        if not isinstance(collection,dict):fail('unresolved','invalid_collection')
        if 'bodySite' in collection:
            _anatomy({'extension':result.get('extension',[]),'bodySite':[collection['bodySite']]})
        value=collection.get('collectedDateTime')
        if 'collectedPeriod' in collection:
            if 'collectedDateTime' in collection:fail('conflicting','multiple_collection_time_fields')
            if not isinstance(collection['collectedPeriod'],dict):fail('unresolved','invalid_collection')
            period=collection['collectedPeriod'];value=period.get('end')
            if 'start' in period and _time(period['start'])>_time(value):fail('conflicting','collection_interval_conflict')
        if 'collectedPeriod' in collection or 'collectedDateTime' in collection:
            collected_time=_time(value)
            if collected_time>_event_time(result) or collected_time>as_of or not any(collected_time<=_event_time(p) for p in related):fail('conflicting','specimen_collection_temporal_conflict')
            if collected_time<_time(ctx.document(o.recommendation.revision,o.patient).get('issued')):fail('rejected','specimen_from_prior_obligation')
        collected.update(x.split('/_history/')[0] for x in targets);facts.append(ctx.fact(specimen,'',o.patient))
    if not {x.split('/_history/')[0] for x in declared}.issubset(collected):fail('unresolved','specimen_group_coverage_partial')
    return facts


def _additional_milestone(o,event,ctx,as_of):
    required=o.milestone;facts=[]
    if required in {'final_result_available','pathology_result_available'}:return _specimen_check(event,ctx,o,as_of)
    if required in {'result_reviewed','patient_informed','care_plan_documented'}:
        references=refs(event.get('focus') if event['resourceType']=='Task' else event.get('about'))
        if len(references)!=1:fail('unresolved','result_relationship_unknown')
        result=ctx.require(references[0],o.patient)
        if result['resourceType']!='DiagnosticReport' or result.get('status') not in {'final','amended','corrected','appended'}:fail('rejected','review_result_not_final')
        if _event_time(result)>_event_time(event):fail('conflicting','review_before_final_result')
        if target_refs(event)!=target_refs(result):fail('conflicting','milestone_result_target_conflict')
        if codes(result,'milestone') not in ({'final_result_available'},{'pathology_result_available'}):
            fail('unresolved','result_milestone_unverified')
        _action_check(o,result)
        if _anatomy(result)!=codes(event,'laterality'):fail('conflicting','result_anatomy_conflict')
        facts+=_specimen_check(result,ctx,o,as_of);facts.append(ctx.fact(result,'',o.patient))
        if required=='result_reviewed':
            responsible=set()
            for reference in _orders(event,ctx,o.patient):responsible.update(refs(ctx.require(reference,o.patient).get('requester')))
            if not responsible or not set(refs(event.get('owner')))&responsible:fail('unresolved','responsible_reviewer_unverified')
            for actor in set(refs(event.get('owner')))&responsible:
                facts.append(ctx.fact(ctx.require(actor,o.patient),'',o.patient))
    if required in {'order_placed','appointment_scheduled','followup_recommended'}:
        values=refs(event.get('focus'))
        if len(values)!=1:fail('unresolved','milestone_focus_unavailable')
        focus=ctx.require(values[0],o.patient)
        expected={'order_placed':'ServiceRequest','appointment_scheduled':'Appointment','followup_recommended':'DiagnosticReport'}[required]
        if focus['resourceType']!=expected:fail('rejected','wrong_milestone_focus')
        allowed={'ServiceRequest':{'active','completed'},'Appointment':{'booked','arrived','fulfilled'},'DiagnosticReport':{'final','amended','corrected'}}
        if focus.get('status') not in allowed[expected]:fail('rejected','milestone_focus_not_established')
        if target_refs(focus) and _candidate_targets(focus,ctx,o.patient)!=_candidate_targets(event,ctx,o.patient):
            fail('conflicting','milestone_focus_target_conflict')
        for field in ('laterality','action'):
            if codes(focus,field) and codes(focus,field)!=codes(event,field):
                fail('conflicting','milestone_focus_code_conflict')
        if focus.get('encounter'):_episode_check(o,ctx.document(o.recommendation.revision,o.patient),focus,ctx)
        for field in ('issued','authoredOn','created'):
            if field in focus and _time(focus[field])>_event_time(event):
                fail('conflicting','milestone_before_focus')
        facts.append(ctx.fact(focus,'',o.patient))
    return facts


def _document_relation(c,event,document,ctx,patient):
    logical=document['resourceType']+'/'+document['id']
    if event['resourceType']+'/'+event['id']==logical:return
    references=list(refs(event.get('report')))+list(refs(event.get('focus')))+list(refs(event.get('about')))
    if c.milestone in {'result_reviewed','patient_informed','care_plan_documented'}:
        references=refs(event.get('focus') if event['resourceType']=='Task' else event.get('about'))
    else:
        outputs=event.get('output',[])
        if not isinstance(outputs,list) or any(not isinstance(x,dict) for x in outputs):fail('unresolved','invalid_output')
        for output in outputs:references+=list(refs(output.get('valueReference')))
    linked=[reference for reference in references if reference.split('/_history/')[0]==logical]
    if not linked:fail('unresolved','candidate_document_relationship_unknown')
    for reference in linked:
        linked_document=ctx.require(reference,patient)
        if linked_document.get('meta',{}).get('versionId')!=c.evidence.revision.version:fail('unresolved','document_relationship_version_unknown')


def match_obligation(obligation,candidates,context,*,as_of):
    """Recompute research coverage; never mutate an obligation or its deadline."""
    _require(isinstance(obligation,ObligationInstance) and isinstance(context,CoverageContext))
    _require(type(candidates) is tuple and len(candidates)<=1000 and all(isinstance(c,CompletionEvidence) for c in candidates))
    as_of=_instant(as_of);o=obligation;required=o.coverage.required_mentions;bindings={};binding_facts=[];scope_issue=None
    try:
        registry=ContractRegistry();registry.add(o)
        for c in candidates:
            if c.reference.patient.namespace==o.patient.namespace and c.reference.patient.local_id==o.patient.local_id:registry.add(c)
        if not required:fail('unresolved','unknown_or_unresolved_group_cardinality')
        original=context.document(o.recommendation.revision,o.patient)
        for mention in required:
            if mention.assertion!='present' or mention.anatomy.laterality not in {'left','right'}:fail('unresolved','finding_identity_unresolved')
            reference,facts=context.binding(mention);bindings[mention.id]=(reference,mention);binding_facts.extend(facts)
        if len({ref for ref,m in bindings.values()})!=len(required):fail('conflicting','distinct_mentions_share_target_identity')
    except CoverageIssue as issue:scope_issue=issue
    except ContractError:scope_issue=CoverageIssue('conflicting','contract_identity_or_replay_conflict')
    decisions=[];seen=set()
    for c in sorted(candidates,key=lambda x:(x.id,x.reference.reference)):
        if c.id in seen:continue
        seen.add(c.id);covered=set();facts=[];relationships=();status='unresolved';reasons=()
        try:
            _source_check(o,c,context);_patient_check(o,c,context)
            if scope_issue:raise scope_issue
            event=context.require(c.reference.reference,o.patient);document=context.document(c.evidence.revision,o.patient)
            facts=list(binding_facts)+[context.fact(event,'',o.patient),context.fact(document,'',o.patient),context.fact(original,'',o.patient)]
            _document_relation(c,event,document,context,o.patient)
            _milestone_check(o,c,event,context);_action_check(o,event);_temporal_check(original,event,document,as_of)
            relationships=_episode_check(o,original,event,context)
            covered,actual=_target_check(o,event,context,bindings)
            if o.milestone=='sampling_performed':
                from .breast_semantics import completion_veto
                if document['resourceType']=='DiagnosticReport' and document.get('status') not in {'final','amended','corrected','appended'}:
                    fail('unresolved','sampling_report_not_final')
                if completion_veto(c.evidence.quote):fail('conflicting','source_sampling_assertion_conflict')
                # A clipped span cannot hide a negation or correction. Broader
                # narrative is only a veto, never positive evidence of sampling.
                original_text=c.evidence.revision.original_text
                if c.evidence.quote!=original_text and completion_veto(original_text):
                    fail('unresolved','sampling_context_requires_review')
            facts+=_contradiction_check(event,context,o.patient,actual)
            facts+=_pathway_facts(original,event,context,o.patient)
            facts+=_additional_milestone(o,event,context,as_of)
            # Explicit source specimen requirements stay applicable to sampling
            # too; an unverified caller ReferenceLink cannot establish them.
            wanted={r.logical_reference for m in required for link in m.links if link.kind=='specimen' for r in link.references}
            if wanted:
                source_observations=[context.require(ref,o.patient) for ref in refs(original.get('result'))]
                verified={x.split('/_history/')[0] for a in source_observations for x in refs(a.get('specimen'))}
                actual_specimens={x.split('/_history/')[0] for x in refs(event.get('specimen'))}
                if not wanted.issubset(verified):fail('unresolved','required_specimen_unverified')
                if not wanted.issubset(actual_specimens):fail('unresolved','required_specimen_relationship_unknown')
            status='supported' if len(covered)==len(required) else 'partial';reasons=('all_required_targets_supported' if status=='supported' else 'known_group_partially_covered',)
        except CoverageIssue as issue:status=issue.status;reasons=(issue.code,);covered=set()
        unique={canonical_json([f.reference.reference,f.pointer,f.value_json,f.resource_sha256]):f for f in facts}
        decisions.append(CandidateDecision(o.id,c.id,status,tuple(sorted(covered)),reasons,o.patient.namespace,o.patient.local_id,c.reference.patient.namespace,c.reference.patient.local_id,o.action,o.milestone,c.reference.reference,(o.recommendation,c.evidence),tuple(unique[k] for k in sorted(unique)),tuple(relationships)))
    covered=tuple(sorted({m for d in decisions if d.status in {'supported','partial'} for m in d.covered_mentions}));missing=tuple(sorted(m.id for m in required if m.id not in covered))
    if scope_issue:status=scope_issue.status;reasons=(scope_issue.code,);covered=()
    elif any(d.status=='conflicting' for d in decisions):status='conflicting';reasons=('contradictory_evidence_requires_review',);covered=()
    elif covered and not missing:status='supported';reasons=('all_required_targets_supported',)
    elif covered:status='partial';reasons=('known_group_partially_covered',)
    elif any(d.status=='unresolved' for d in decisions):status='unresolved';reasons=('required_relationship_unestablished',)
    elif decisions and any(d.status=='rejected' for d in decisions):status='rejected';reasons=('no_qualifying_candidate',)
    else:status='unsupported';reasons=('evidence_unavailable_or_unsupported',)
    if not covered:missing=tuple(sorted(m.id for m in required))
    return CoverageAssessment(o,tuple(decisions),status,covered,missing,reasons,context.id,as_of)
