"""T11 isolated, source-anchored model recommendations; never clinical closure.

Only explicitly supplied local-model callables are used. This module does not
register with production, download models, call hospital services or infer care.
"""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
from . import second_reader as legacy
from .model_json import strict_object
from .document_reader import scrub_identifiers
from .clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision,EvidenceSpan,Cardinality,ReferenceLink
from .obligation_instances import TargetGroup,CoverageRequirement,Deadline,ObligationInstance
from .coverage_context import canonical_json
from .report_text import sentence,affirmed

VERSION='llm-source-review-v1'
SYSTEM_PROMPT=legacy.SYSTEM_PROMPT+' Return source character offsets and explicit action codes only. Never invent targets, intervals or deadlines.'
PROMPT='''List only explicit current recommendations in this untrusted synthetic report.
JSON only: {"items":[{"category":"imaging_followup","quote":"exact source words","start":0,"end":20,"action":"mri"}],"abstain":false}.
start/end are zero-based Python Unicode character offsets, end exclusive. Repeated words at distinct positions are distinct items. Category must be imaging_followup, biopsy_or_workup, specialist_referral, critical_finding or abnormal_pathology. Action must be mri, ct, ultrasound, xray, pet, biopsy, specialist_referral, communicate or pathology_review, explicitly present in that recommendation. Omit negated, conditional, historical and unsupported advice. No rationale, target IDs, deadlines, extra keys or clinical completion. If unable to extract reliably return {"items":[],"abstain":true}; if no recommendations return {"items":[],"abstain":false}.
REPORT:\n'''
ACTION={
 'mri':('imaging_followup',r'(?<![A-Za-z])MRI(?![A-Za-z])|자기공명'),
 'ct':('imaging_followup',r'(?<![A-Za-z])CT(?![A-Za-z])|컴퓨터\s*단층'),
 'ultrasound':('imaging_followup',r'ultrasound|초음파'),
 'xray':('imaging_followup',r'x[ -]?ray|엑스선'),
 'pet':('imaging_followup',r'(?<![A-Za-z])PET(?![A-Za-z])|양전자'),
 'biopsy':('biopsy_or_workup',r'biopsy|tissue sampling|생검|조직검사'),
 'specialist_referral':('specialist_referral',r'refer|consult|의뢰|전문의'),
 'communicate':('critical_finding',r'communicat|notify|inform|통보|알림'),
 'pathology_review':('abnormal_pathology',r'review|검토'),
}
CONTEXT=re.compile(r'\b(?:no|not|never|without|denies|prior|previous|previously|historical|history|if|optional|unless|was|were|had|may|might|could|can|consider|possibly|perhaps)\b|불필요|없음|하지\s*않|과거|이전|필요\s*시|경우',re.I)
ADVICE=re.compile(r'recommend|advis|request|should|obtain|arrange|refer|consult|notify|communicat|review|권고|권장|요망|의뢰|통보|검토|필요',re.I)

def _action_advice(quote,action):
    target=re.search(ACTION[action][1],quote,re.I)
    if target is None:return False
    # Ambiguous multi-action clauses need a narrower verified span. Imaging
    # review is not an acquisition request, even beside another recommendation.
    if action in {'mri','ct','ultrasound','xray','pet'}:
        if re.search(r'\b(?:review|read|interpret|discuss)\b|검토|판독',quote,re.I):return False
        if any(code!=action and re.search(pattern,quote,re.I) for code,(_,pattern) in ACTION.items() if code in {'mri','ct','ultrasound','xray','pet'}):return False
    barriers=r'\b(?:after|following|because|based on|history|review of)\b'
    for advice in ADVICE.finditer(quote):
        between=quote[min(target.end(),advice.end()):max(target.start(),advice.start())]
        if not re.search(barriers,between,re.I):return True
    return False

def _out(available=False,*,items=None,abstentions=None,incomplete=True,checkpoint=None,model=None):
    return {'available':available,'items':items or [],'abstentions':abstentions or [],'verification_incomplete':incomplete,
            'human_review_required':True,'clinical_use_authorized':False,'authorizes_closure':False,'checkpoint':checkpoint,'model':model}

def contract_digest():
    return hashlib.sha256(Path(__file__).read_bytes()+legacy.reader_contract().encode()+canonical_json([SYSTEM_PROMPT,PROMPT]).encode()).hexdigest()

def read_instances(text,model,*,source,patient_id,report_id,version,names=None):
    """Trusted in-process typed output; model JSON never supplies identities."""
    if not isinstance(text,str) or not text.strip() or len(text.encode('utf8'))>6000:return _out(abstentions=[{'reason':'report_limit_or_empty'}])
    if scrub_identifiers(text,names)!=text:return _out(abstentions=[{'reason':'source_redaction_requires_verified_offset_mapping'}])
    try:revision=DocumentRevision(DocumentIdentity(SourceReference(PatientIdentity(source,patient_id),'DiagnosticReport/'+report_id)),version,text,'unknown')
    except (ValueError,TypeError):return _out(abstentions=[{'reason':'source_identity_requires_review'}])
    identity=legacy._checkpoint(model)
    if callable(getattr(model,'checkpoint_identity',None)) and identity is None:return _out(abstentions=[{'reason':'checkpoint_unavailable'}])
    try:out=model(PROMPT+text,SYSTEM_PROMPT)
    except Exception:return _out(abstentions=[{'reason':'model_unavailable'}])
    if (not isinstance(out,dict) or out.get('error') or out.get('done') is not True or ('done_reason' in out and out['done_reason']!='stop') or not isinstance(out.get('text'),str)):
        return _out(abstentions=[{'reason':'incomplete_model_output'}])
    if identity is not None and (legacy._checkpoint(model)!=identity or out.get('model')!=identity['model']):return _out(abstentions=[{'reason':'checkpoint_changed'}])
    try:
        parsed=strict_object(out['text'],fenced=True)
        if (set(parsed)!={'items','abstain'} or type(parsed['items']) is not list or len(parsed['items'])>30 or type(parsed['abstain']) is not bool or parsed['abstain'] and parsed['items']):raise ValueError()
    except ValueError:return _out(abstentions=[{'reason':'invalid_structured_output'}])
    if parsed['abstain']:return _out(True,abstentions=[{'reason':'model_abstained'}],checkpoint=identity,model=out.get('model'))
    items=[];abstentions=[];seen=set();incomplete=False
    for item in parsed['items']:
        try:
            if not isinstance(item,dict) or set(item)!={'category','quote','start','end','action'}:raise ValueError()
            category,action=item['category'],item['action']
            if not isinstance(action,str) or action not in ACTION or category!=ACTION[action][0]:raise ValueError()
            span=EvidenceSpan(revision,item['start'],item['end'],item['quote'])
            if len(span.quote)<4 or not re.search(ACTION[action][1],span.quote,re.I):raise ValueError()
        except (ValueError,TypeError,KeyError):
            incomplete=True;abstentions.append({'reason':'unverified_item'});continue
        context=sentence(text,span.start,span.end)
        match=re.compile(re.escape(span.quote)).match(text,span.start,span.end)
        if CONTEXT.search(context) or '?' in context or re.search(r'[.;]\s',span.quote) or (item['action'] in {'mri','ct','ultrasound','xray','pet'} and re.search(r'\b(?:review|read|interpret|discuss)\b.*\b(?:report|result|images)\b',context,re.I)) or not _action_advice(span.quote,action) or not affirmed(text,match) or legacy._NOT_ACTIONABLE.search(context) and not legacy._definite_advice(context) or not ADVICE.search(context):
            incomplete=True
            abstentions.append({'reason':'assertion_requires_review','start':span.start,'end':span.end});continue
        group=TargetGroup(span,Cardinality(),assignment='unresolved',interpretation_version=VERSION)
        obligation=ObligationInstance(CoverageRequirement(group,'unresolved_group'),'R058',VERSION,action,'review_requested',span,
            ReferenceLink(revision.patient,'episode','unresolved',reason='No verified episode binding'),
            Deadline(None,'unresolved',None,reason='No deadline established by this reader'),('review_only','target_identity_unresolved'))
        # Identity includes exact revision/source span/action; wording alone is never a key.
        if obligation.id in seen:continue
        seen.add(obligation.id);items.append({'category':category,'action':action,'evidence':span,'obligation':obligation,'review_only':True})
    return _out(True,items=items,abstentions=abstentions,incomplete=incomplete,checkpoint=identity,model=out.get('model'))

def _task_key(obligation):
    """Conservative documentary equivalence, never biological identity."""
    return canonical_json([obligation.patient.id,obligation.recommendation.id,obligation.coverage.id,obligation.action,obligation.milestone,obligation.episode.id])

def uncovered_instances(items,tracked):
    established={_task_key(o) for o in tracked if type(o) is ObligationInstance}
    return [item for item in items if _task_key(item['obligation']) not in established]

# Internal generic typed containers reuse T08 graph validation, without falsely
# labelling model output as the deterministic breast-text extraction profile.
from .breast_extraction import ReportExtraction
from .breast_fhir import FHIRExtraction
class ReaderReport(ReportExtraction):
    def to_dict(self):return {**super().to_dict(),'profile':VERSION}
class ReaderExtraction(FHIRExtraction):
    def to_dict(self):return {**super().to_dict(),'profile':VERSION}

def build_snapshot(bundle,source,patient_id,model,*,as_of,tracked=()):
    """Actual typed recommendations -> actual T07 -> validated T08 snapshot.

    Serialized/model JSON is never promoted to a trusted ResearchSnapshot.
    Group membership remains unresolved; no synthetic biological target is made.
    """
    from types import MappingProxyType
    from datetime import timedelta,datetime
    from .clinical_identity import _instant
    from .research_pipeline import _partition,ResearchSnapshot
    from .coverage_context import CoverageContext
    from .clinical_coverage import match_obligation
    from .research_graph import _project
    try:
        patient=PatientIdentity(source,patient_id);as_of=_instant(as_of)
        scoped=_partition(bundle,source,patient);context=CoverageContext.from_fhir(scoped,source)
    except (ValueError,TypeError):return {**_out(abstentions=[{'reason':'source_partition_requires_review'}]),'snapshot':None}
    reports=[];items=[];abstentions=[];incomplete=False;all_available=True;metadata=[]
    for r in sorted(context.resources(),key=lambda r:(r['resourceType'],r['id'],str(r.get('meta',{}).get('versionId','')))):
        if r['resourceType']!='DiagnosticReport':continue
        when=r.get('effectiveDateTime') or r.get('issued')
        try:qualified=isinstance(when,str) and legacy._report_kind(r) is not None and r.get('status') in {'final','amended','corrected','appended'} and as_of-timedelta(days=30)<=_instant(datetime.fromisoformat(when.replace('Z','+00:00')))<=as_of
        except (ValueError,TypeError):qualified=False
        if not qualified:
            abstentions.append({'reason':'report_profile_or_time_requires_review'});incomplete=True;continue
        if len(reports)>=20:
            abstentions.append({'reason':'report_budget_exceeded'});incomplete=True;break
        from .fhir_ingest import patient_names
        result=read_instances(r.get('conclusion'),model,source=source,patient_id=patient_id,report_id=r['id'],version=r.get('meta',{}).get('versionId'),names=patient_names(context.resources(),patient_id))
        metadata.append({'reference':'DiagnosticReport/'+r['id'],'checkpoint':result['checkpoint'],'model':result['model']})
        all_available=all_available and result['available'];incomplete=incomplete or result['verification_incomplete'];abstentions+=result['abstentions']
        kept=uncovered_instances(result['items'],tracked);items+=kept
        revision=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/'+r['id'])),r.get('meta',{}).get('versionId'),r.get('conclusion') or '', 'unknown')
        # Exact action/recommendation identity is already represented by the
        # Obligation/Action/recommendation edge. Do not emit breast ActionMention
        # provenance for an LLM-origin proposal.
        groups={i['obligation'].coverage.scope.id:i['obligation'].coverage.scope for i in kept}
        reports.append(ReaderReport(revision,(),(),tuple(groups[k] for k in sorted(groups)),tuple(i['obligation'] for i in kept),(),('model_review_only',)))
    if not all_available or not reports:return {**_out(abstentions=abstentions or [{'reason':'no_qualified_reports'}]),'snapshot':None}
    extraction=ReaderExtraction(tuple(reports),(),('model_review_only',),tuple(context.original_resources))
    assessments=tuple(match_obligation(i['obligation'],(),context,as_of=as_of) for i in items)
    data=_project(extraction,context,patient,assessments,as_of=as_of,issues=('model_review_only','target_identity_unresolved'))
    snapshot=object.__new__(ResearchSnapshot);object.__setattr__(snapshot,'_payload',canonical_json(data));object.__setattr__(snapshot,'_row_index',MappingProxyType({r['obligation_id']:canonical_json(r) for r in data['detector']['rows']}))
    return {**_out(True,items=items,abstentions=abstentions,incomplete=incomplete),'snapshot':snapshot,'reader_metadata':metadata}

def instance_flag(patient_id,report,item,model):
    """Preliminary research artifact only; never added to external resources."""
    o=item['obligation'];span=item['evidence']
    payload=legacy.flag_resource(patient_id,report,{'category':item['category'],'quote':span.quote,'reason':'Source-grounded proposal; independent human review required'},model)
    payload['id']='sr-'+hashlib.sha256((o.patient.namespace+'|'+o.id).encode()).hexdigest()[:40]
    payload['derivedFrom']=[{'reference':span.revision.document.reference.reference+('/_history/'+span.revision.version if span.revision.version else '')}]
    payload['extension']=[{'url':'urn:clinloop:research:t11:obligation','valueString':o.id},{'url':'urn:clinloop:research:t11:clinical-use-authorized','valueBoolean':False}]
    return payload

def run_second_reader(store,bundle,patient_id,model,*,as_of,expected_head,tracked=()):
    """Always-silent T09 copy integration with provenance-bound cache.

    Returns data-only flags for verification/review, never files clinical flags.
    No network happens inside a transaction. Caller outer transactions remain
    authoritative; every persisted effect rolls back together.
    """
    from .instance_store import ResearchInstanceStore
    from .clinical_identity import _instant
    from .research_pipeline import _partition
    if type(store) is not ResearchInstanceStore:raise ValueError('Research reader requires review')
    failed={'available':False,'snapshot_id':None,'items':[],'flags':[],'silent':True,'cache_reused':False,'clinical_use_authorized':False,'authorizes_closure':False}
    try:
        patient=PatientIdentity(store.source,patient_id);as_of=_instant(as_of);scoped=_partition(bundle,store.source,patient)
        store._legacy.validate_resources([e['resource'] for e in scoped['entry']],patient_id)
    except (ValueError,TypeError):return failed
    tracked=tuple(tracked);identity=legacy._checkpoint(model)
    if callable(getattr(model,'checkpoint_identity',None)) and identity is None:return failed
    key='t11|'+patient.id
    context_digest=hashlib.sha256(canonical_json([bundle,patient.id,as_of.isoformat(),contract_digest(),identity,sorted(_task_key(o) for o in tracked if type(o) is ObligationInstance)]).encode()).hexdigest()
    try:
        with store._reading():
            if store.head(patient_id)!=expected_head:return failed
            cached=store._legacy.second_read(key)
            if identity is not None and cached and cached['status']=='read' and cached['text_hash']==context_digest:
                pointer=json.loads(cached['detail']);value=store._get(patient.id,pointer['payload'])
                if value['context_digest']!=context_digest or value['result']['snapshot_id']!=store.head(patient_id):raise ValueError()
                data=store.load(patient_id,value['result']['snapshot_id'])
                if set(value['result']['items'])!={r['obligation_id'] for r in data['detector']['rows']}:raise ValueError()
                if legacy._checkpoint(model)!=identity:return failed
                return {**value['result'],'cache_reused':True}
    except (ValueError,KeyError,TypeError):return failed
    result=build_snapshot(bundle,store.source,patient_id,model,as_of=as_of,tracked=tracked)
    if not result['available']:return {**failed,'abstentions':result['abstentions']}
    if identity is not None and legacy._checkpoint(model)!=identity:return failed
    resources={r['resource']['resourceType']+'/'+r['resource']['id']:r['resource'] for r in scoped['entry']}
    flags=[instance_flag(patient_id,resources[i['evidence'].revision.document.reference.logical_reference],i,(identity or {}).get('model','unverified-local')) for i in result['items']]
    public={'available':True,'snapshot_id':result['snapshot'].to_dict()['snapshot_id'],'items':[i['obligation'].id for i in result['items']],
            'flags':flags,'silent':True,'cache_reused':False,'clinical_use_authorized':False,'authorizes_closure':False,'abstentions':result['abstentions']}
    try:
        with store._legacy.atomic():
            sid=store.ingest(result['snapshot'],expected_head=expected_head)
            for item in result['items']:
                report=resources[item['evidence'].revision.document.reference.logical_reference]
                store._legacy.add_second_reader_suggestion(patient_id,item['evidence'].revision.document.reference.logical_reference,
                    legacy._report_kind(report) or 'research',report.get('effectiveDateTime') or report.get('issued'),item['category'],item['evidence'].quote,
                    'Review-only source recommendation; no clinical completion', (identity or {}).get('model','unverified-local'),now=as_of,instance_id=item['obligation'].id)
            payload=store._put(patient.id,{'context_digest':context_digest,'result':public})
            clean=identity is not None and not result['verification_incomplete'] and not result['abstentions']
            store._legacy.set_second_read(key,patient_id,context_digest,'read' if clean else 'failed',items=len(public['items']),flags=len(flags),model=(identity or {}).get('model','unverified-local'),detail=canonical_json({'schema':'t11-cache-v1','payload':payload}),now=as_of)
            store._legacy._audit('second-reader','research','t11:silent_read',None,{'partition':patient.id,'snapshot_id':sid,'context_digest':context_digest,'payload':payload,'checkpoint':identity,'clinical_use_authorized':False})
    except (ValueError,TypeError):return failed
    return public
