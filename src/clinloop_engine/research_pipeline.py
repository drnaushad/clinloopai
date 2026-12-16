"""Offline T08 synthetic research integration; no active caller or endpoint.

Trust is conditional on the supplied research profile. No production FHIR
adapter, clinical authorization, persistence, model or network access exists.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import json
from threading import RLock
from types import MappingProxyType
from typing import Mapping
from .clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision,EvidenceSpan,_instant
from .obligation_instances import CompletionEvidence
from .source_identity import SourceIdentity,entries
from .coverage_context import CoverageContext,CoverageIssue,owner,refs,codes,canonical_json,PATIENT_TYPES
from .breast_fhir import extract_fhir
from .clinical_coverage import match_obligation,MILESTONES
from .research_graph import GraphError,require,_project,validate_graph

ACTORS={'Practitioner','PractitionerRole','Organization','Location','HealthcareService','Device'}

def _references(value):
    if isinstance(value,dict):
        if isinstance(value.get('reference'),str):yield value['reference']
        for child in value.values():yield from _references(child)
    elif isinstance(value,list):
        for child in value:yield from _references(child)


def _partition(data,source,patient):
    # Full validation before filtering prevents hidden cross-patient/source links.
    full=CoverageContext.from_fhir(data,source);resources=full.resources();selected=set();byref={}
    for r in resources:
        key=(r['resourceType']+'/'+r['id'],r.get('meta',{}).get('versionId'))
        byref.setdefault(key[0],[]).append(r)
        if owner(r)=='Patient/'+patient.local_id or r['resourceType']=='Patient' and r['id']==patient.local_id:selected.add(key)
    # Source actors may be shared; they are copied only when explicitly referenced.
    # Unowned event claims may be examined when they explicitly link a selected
    # document. Ownership is NOT inherited; T07 still abstains on missing owner.
    changed=True
    while changed:
        changed=False
        selected_refs={k[0] for k in selected}
        wanted=set()
        for r in resources:
            key=(r['resourceType']+'/'+r['id'],r.get('meta',{}).get('versionId'))
            links={x.split('/_history/')[0] for x in _references(r)}
            if key in selected:
                wanted.update(links)
            elif r['resourceType'] in PATIENT_TYPES and owner(r) is None and links&selected_refs and r['resourceType'] in {'Procedure','Task','Communication'}:
                selected.add(key);changed=True
        for reference in wanted:
            for r in byref.get(reference,()):
                key=(reference,r.get('meta',{}).get('versionId'))
                if r['resourceType'] in ACTORS and key not in selected:selected.add(key);changed=True
    rows=[];seen=set()
    for entry in entries(data):
        r=entry['resource'];key=(r['resourceType']+'/'+r['id'],r.get('meta',{}).get('versionId'))
        raw=canonical_json(entry)
        if key in selected and raw not in seen:rows.append(entry);seen.add(raw)
    require(bool(rows))
    return {'resourceType':'Bundle','type':'collection','entry':sorted(rows,key=canonical_json)}


def _candidates(context,patient):
    candidates={};issues=[]
    # Index documentary text once, including all versions. Ambiguous authority is
    # deliberately left for T07; no latest-version winner is selected here.
    documents={}
    for r in context.resources():
        if r.get('status') in {'cancelled','canceled','entered-in-error','not-done','retracted','superseded'} or r.get('docStatus')=='entered-in-error':
            issues.append('documentary_support_invalidated');continue
        field={'DiagnosticReport':'conclusion','DocumentReference':'description','Observation':'valueString'}.get(r['resourceType'])
        if field and isinstance(r.get(field),str) and r[field]:
            logical=r['resourceType']+'/'+r['id']
            revision=DocumentRevision(DocumentIdentity(SourceReference(patient,logical)),r.get('meta',{}).get('versionId'),r[field],'incomplete' if r['resourceType']=='DocumentReference' else 'unknown')
            documents.setdefault(logical,[]).append(revision)
    for event in context.resources():
        kind=event['resourceType'];logical=kind+'/'+event['id']
        if kind not in {'Procedure','DiagnosticReport','Task','Communication'}:continue
        try:
            if kind=='Procedure':milestones={'sampling_performed'}
            else:milestones=codes(event,'milestone')
            if not milestones:
                if kind in {'Task','Communication'}:issues.append('candidate_milestone_profile_unavailable')
                continue
            links=[logical] if kind=='DiagnosticReport' else list(refs(event.get('report')))+list(refs(event.get('focus')))+list(refs(event.get('about')))
            for output in event.get('output',[]):links.extend(refs(output.get('valueReference')))
            revisions={}
            for link in links:
                for revision in documents.get(link.split('/_history/')[0],()):
                    if '/_history/' not in link or revision.version==link.split('/_history/')[1]:revisions[revision.id]=revision
            if not revisions:issues.append('candidate_documentary_evidence_unavailable')
            for milestone in sorted(milestones):
                if milestone not in MILESTONES:issues.append('candidate_milestone_profile_unsupported');continue
                for revision in revisions.values():
                    span=EvidenceSpan(revision,0,len(revision.original_text),revision.original_text)
                    version=event.get('meta',{}).get('versionId')
                    candidate=CompletionEvidence(SourceReference(patient,logical+('/_history/'+version if version else '')),span,milestone)
                    require(candidate.id not in candidates or candidates[candidate.id]==candidate);candidates[candidate.id]=candidate
        except CoverageIssue as issue:issues.append(issue.code)
    return tuple(candidates[k] for k in sorted(candidates)),tuple(sorted(set(issues)))


@dataclass(frozen=True,init=False)
class ResearchSnapshot:
    """Immutable complete in-process result; wire artifacts cannot create one."""
    _payload: str
    _row_index: Mapping[str,str]
    def to_dict(self) -> dict:return json.loads(self._payload)
    def dumps(self) -> str:return self._payload
    def query_obligation(self,obligation_id: str) -> dict | None:
        """Indexed data-only query; never re-evaluate coverage."""
        payload=self._row_index.get(obligation_id)
        return json.loads(payload) if payload is not None else None


def analyse_snapshot(data: dict,source: SourceIdentity,patient_id: str,*,as_of: datetime,source_complete: bool=True,extraction_profile: str='legacy') -> ResearchSnapshot:
    """Run real T06 -> T05 -> T07 -> T08 on one supplied synthetic partition.

    No caller coverage flags or injected obligations/assessments are accepted.
    Original source facts remain research claims, never authenticated hospital
    truth. Unsupported profile information is not manufactured or translated.
    """
    require(type(source_complete) is bool and extraction_profile in {'legacy','s04'})
    patient=PatientIdentity(source,patient_id);as_of=_instant(as_of)
    scoped=_partition(data,source,patient);context=CoverageContext.from_fhir(scoped,source)
    extraction=extract_fhir(scoped,source,patient_id)
    if extraction_profile=='s04':
        from dataclasses import replace
        from .target_intelligence import build_catalog,reconcile
        reports=tuple(reconcile(r.revision,build_catalog(r.revision,profile='s04').id,profile='s04') for r in extraction.reports if r.revision.text_status!='incomplete')
        require(len(reports)==len(extraction.reports))
        extraction=replace(extraction,reports=reports)
    candidates,issues=_candidates(context,patient)
    if not source_complete:candidates=();issues=tuple(sorted(set(issues)|{'source_acquisition_incomplete'}))
    obligations={}
    for report in extraction.reports:
        for o in report.obligations:
            require(o.id not in obligations or obligations[o.id]==o);obligations[o.id]=o
    assessments=tuple(match_obligation(obligations[k],candidates,context,as_of=as_of) for k in sorted(obligations))
    data=_project(extraction,context,patient,assessments,as_of=as_of,issues=issues)
    snapshot=object.__new__(ResearchSnapshot);object.__setattr__(snapshot,'_payload',canonical_json(data))
    object.__setattr__(snapshot,'_row_index',MappingProxyType({r['obligation_id']:canonical_json(r) for r in data['detector']['rows']}))
    return snapshot


@dataclass(frozen=True)
class RequestTicket:
    source_namespace: str
    patient_identity: str
    generation: int
    _session: object

class ResearchSession:
    """Per-consumer in-memory atomic publication, not T09 persistent storage.

    Generation is reserved before work; compare-and-publish under the same lock.
    Failed builds leave the previous same-patient snapshot intact. Patient switch
    clears visible prior data immediately, even if the new build later fails.
    """
    def __init__(self):
        self._lock=RLock();self._generation=0;self._identity=None;self._current=None;self._session=object()
    @property
    def current(self):
        with self._lock:return self._current
    def begin(self,source: SourceIdentity,patient_id: str) -> RequestTicket:
        patient=PatientIdentity(source,patient_id)
        with self._lock:
            self._generation+=1
            if self._identity!=patient.id:self._current=None
            self._identity=patient.id
            return RequestTicket(patient.namespace,patient.id,self._generation,self._session)
    def publish(self,ticket: RequestTicket,snapshot: ResearchSnapshot) -> bool:
        require(type(ticket) is RequestTicket and type(snapshot) is ResearchSnapshot)
        data=snapshot.to_dict();validate_graph(data)
        with self._lock:
            if ticket._session is not self._session or ticket.generation!=self._generation or ticket.patient_identity!=self._identity:return False
            if data['patient_identity']!=ticket.patient_identity or data['source_namespace']!=ticket.source_namespace:return False
            self._current=snapshot
            return True
