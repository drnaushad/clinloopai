"""S03 inactive evidence-catalog selection. Documentary targets, never clinical closure.

T06/T14 supply anatomy, measurements, procedure and assertions. This opt-in
profile removes proximity binding and permits only explicit authored arguments.
Model output selects revision-bound candidates; it never supplies evidence or links.
"""
from __future__ import annotations
from dataclasses import dataclass,replace
from datetime import date
from pathlib import Path
import hashlib,json,re
from . import breast_extraction as base
from .report_text import NormalizedView
from .clinical_identity import DocumentRevision,EvidenceSpan,ReferenceLink,SourceReference,Cardinality,source_instant
from .obligation_instances import TargetGroup,CoverageRequirement,ObligationInstance,Deadline
from .coverage_context import canonical_json

VERSION='target-catalog-draft.v1'
ERROR='Target evidence requires reconciliation'
ATOM=r'(?:[A-Z]|[0-9]{1,4}|[가-힣])(?![A-Za-z0-9가-힣]|\s*(?:mm|cm)\b)'
NOUN=r'(?:\bmass(?:es)?|\blesions?|종괴|병변)'
LABEL=re.compile(NOUN+r'\s+('+ATOM+')',re.I)
CHAIN=ATOM+r'(?:\s*(?:and|&|,|및|와|과)\s*(?:'+NOUN+r'\s+)?'+ATOM+r')*'
ARG=re.compile(r'(?:(?:'+base._ACTION+r')\s+(?:of|for|on)\s+(?:the\s+)?'+NOUN+r'\s+('+CHAIN+r')|'+NOUN+r'\s+('+CHAIN+r')\s*(?:에\s*대한|에\s*대해|의|:)?\s*(?='+base._ACTION+r'))',re.I)
S04_ATOM=r'(?:[A-Z]|[0-9]{1,4}|[가-힣])(?=$|[^A-Za-z0-9가-힣]|(?:의|와|과|는|은|로|으로|에)(?:\s|$))(?!\s*(?:mm|cm)\b)'
S04_LABEL=re.compile(NOUN+r'\s+('+S04_ATOM+')',re.I)
S04_CHAIN=S04_ATOM+r'(?:\s*(?:and|&|,|및|와|과)\s*(?:'+NOUN+r'\s+)?'+S04_ATOM+r')*'
S04_ARG=re.compile(r'(?:(?:'+base._ACTION+r')\s+(?:of|for|on)\s+(?:the\s+)?'+NOUN+r'\s+('+S04_CHAIN+r')|'+NOUN+r'\s+('+S04_CHAIN+r')\s*(?:에\s*대한|에\s*대해|의|:)?\s*(?='+base._ACTION+r'))',re.I)
REF=re.compile(r'(?:https?://[^\s,;]+/)?(?:Specimen|BodyStructure|ServiceRequest|Encounter|EpisodeOfCare)/[^\s,;]+',re.I)

_EXACT_TIME=r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})'
_DEADLINE_CUE=r'(?:\b(?:due\s+by|by|due\s+at)\s+|\bdeadline\s*[:：]\s*|기한\s*[:：]?\s*)'
_DEADLINE_PHRASE=r'(?:'+_DEADLINE_CUE+_EXACT_TIME+r'|'+_EXACT_TIME+r'[ \t]*까지)'

def require(value):
    if not value:raise ValueError(ERROR)

def contract_digest():
    names=('target_intelligence.py','breast_extraction.py','breast_semantics.py','report_text.py','clinical_identity.py','obligation_instances.py','coverage_context.py','source_identity.py')
    return hashlib.sha256(b''.join((Path(__file__).with_name(n)).read_bytes() for n in names)+VERSION.encode()).hexdigest()

def span(revision,a,b):return EvidenceSpan(revision,a,b,revision.original_text[a:b])
def label(value):return value.upper() if value.isascii() else value

@dataclass(frozen=True)
class Candidate:
    id: str
    action_evidence: EvidenceSpan
    finding_ids: tuple[str,...]
    relation_evidence: EvidenceSpan
    episode: ReferenceLink
    action: str

@dataclass(frozen=True)
class Catalog:
    id: str
    revision_id: str
    candidates: tuple[Candidate,...]
    _report: base.ReportExtraction
    def to_dict(self):
        report=self._report.to_dict();evidence={}
        def put(ev):
            evidence[ev.id]={'revision_id':ev.revision.id,'start':ev.start,'end':ev.end,'quote':ev.quote};return ev.id
        findings=[]
        for f in self._report.findings:
            findings.append({'finding_id':f.mention.id,'span_id':put(f.mention.evidence),'label':f.label,'anatomy':f.mention.anatomy.site,'laterality':f.mention.anatomy.laterality,'assertion':f.mention.assertion,
                'measurements':[{'value':m.value,'unit':m.unit,'span_id':put(m.evidence)} for m in f.mention.measurements],
                'links':[{'kind':link.kind,'status':link.status,'references':[r.reference for r in link.references],'span_id':put(link.evidence) if link.evidence else None} for link in f.mention.links]})
        actions=[]
        for a in self._report.actions:
            times=[]
            for m in re.finditer(r'\b\d{4}-\d{2}-\d{2}\b',a.evidence.quote):
                try:date.fromisoformat(m[0])
                except ValueError:continue
                times.append(put(span(a.evidence.revision,a.evidence.start+m.start(),a.evidence.start+m.end())))
            actions.append({'span_id':put(a.evidence),'action':a.action,'assertion':a.assertion,'finding_ids':list(a.finding_ids),'explicit_date_span_ids':times})
        candidates=[{'id':c.id,'action_span_id':put(c.action_evidence),'relation_span_id':put(c.relation_evidence),'finding_ids':list(c.finding_ids),'action':c.action,'episode_status':c.episode.status,'episode_refs':[r.reference for r in c.episode.references],'episode_span_id':put(c.episode.evidence) if c.episode.evidence else None} for c in self.candidates]
        return {'schema':'clinloop.target-catalog.v1','id':self.id,'revision_id':self.revision_id,'profile':VERSION,'evidence':evidence,'findings':findings,'actions':actions,'candidates':candidates,'issues':report['issues'],'source_completeness':'not_established','clinical_use_authorized':False,'authorizes_closure':False}

@dataclass(frozen=True)
class Extraction(base.ReportExtraction):
    catalog_id: str=''
    selection_state: str='rules-only'
    extraction_profile: str='s03'
    def to_dict(self):return {**super().to_dict(),'profile':VERSION+('.s04' if self.extraction_profile=='s04' else ''),'catalog_id':self.catalog_id,'selection_state':self.selection_state,'clinical_use_authorized':False}

def _references(revision,ev,kind,*,labelled_episode=False):
    allowed={'episode':{'Encounter','EpisodeOfCare'},'target':{'BodyStructure'},'specimen':{'Specimen'}}[kind]
    rows=[];invalid=False
    for m in REF.finditer(ev.quote):
        raw=m[0].rstrip('.')
        if not any(re.search(r'(?:^|/)'+k+'/',raw) for k in allowed):continue
        if re.search(r'\b(?:not|no|without|if|possible|perhaps|uncertain)\b|아니|아님|않|없|경우|가능|불확실',NormalizedView(ev.quote).text,re.I):
            invalid=True;continue
        if kind=='episode' and re.search(base._ACTION,NormalizedView(ev.quote).text,re.I):
            before=ev.quote[:m.start()].rstrip();tail=ev.quote[m.end():];after=tail.strip(' .;)')
            if labelled_episode and re.fullmatch(r'[ \t]*;[ \t]*'+_DEADLINE_PHRASE+r'[ \t.]*',tail,re.I):after=''
            labelled=labelled_episode and re.search(r'[,;(]\s*(?:episode|진료에피소드)\s*[:：]\s*$',NormalizedView(before).text,re.I)
            if not (before.endswith((',', ';', '(')) or labelled) or after:
                invalid=True;continue
        try:ref=SourceReference(revision.patient,raw)
        except ValueError:invalid=True;continue
        if ref.resource_type in allowed:rows.append((ref,span(revision,ev.start+m.start(),ev.start+m.start()+len(raw))))
    if invalid:return ReferenceLink(revision.patient,kind,'unresolved',evidence=ev,reason='Invalid or non-positive explicit reference; no identity inferred')
    unique={r.reference:r for r,_ in rows}
    if not unique:return ReferenceLink(revision.patient,kind,'unresolved',reason='No explicit action-local reference')
    combined=span(revision,min(e.start for _,e in rows),max(e.end for _,e in rows))
    return ReferenceLink(revision.patient,kind,'source_asserted' if len(unique)==1 else 'conflicting',tuple(unique[k] for k in sorted(unique)),combined)

def _equivalent_authored_mentions(matches):
    # Same-revision source-asserted referent only; biological equivalence is never inferred.
    if not matches:return []
    keys=[];measurements=set()
    for finding in matches:
        link=next(x for x in finding.mention.links if x.kind=='target')
        if link.status!='source_asserted' or len(link.references)!=1 or finding.mention.assertion!='present':return []
        keys.append((link.references[0].reference,finding.mention.anatomy,tuple(sorted((x.kind,x.status,tuple(sorted(r.reference for r in x.references))) for x in finding.mention.links))))
        values=tuple(sorted((m.value,m.unit) for m in finding.mention.measurements))
        if values:measurements.add(values)
    if any(key!=keys[0] for key in keys) or len(measurements)>1:return []
    return [min(matches,key=lambda f:f.mention.evidence.start)]


def _prepare(revision,profile='s03'):
    require(profile in {'s03','s04'})
    label_pattern,argument_pattern,atom=(S04_LABEL,S04_ARG,S04_ATOM) if profile=='s04' else (LABEL,ARG,ATOM)
    require(type(revision) is DocumentRevision and revision.text_status!='incomplete' and len(revision.original_text.encode('utf8'))<=120000)
    parsed=base.extract_report(revision,join_wrapped_actions=True)
    require(len(parsed.findings)<=200 and len(parsed.actions)<=200)
    findings=[]
    source_findings=[]
    for f in parsed.findings:
        view=NormalizedView(f.mention.evidence.quote);names=list(label_pattern.finditer(view.text))
        if profile=='s04' and not f.mention.measurements and len(names)>1 and re.search(r'and|및|와|과',view.text,re.I) and len({label(m[1]) for m in names})==len(names):
            for m in names:
                a,b=view.interval(m.start(),m.end());ev=span(revision,f.mention.evidence.start+a,f.mention.evidence.start+b)
                source_findings.append(replace(f,mention=replace(f.mention,evidence=ev,interpretation_version=VERSION+'.s04'),label=label(m[1])))
        else:source_findings.append(f)
    for f in source_findings:
        view=NormalizedView(f.mention.evidence.quote);names=list(label_pattern.finditer(view.text));name=label(names[0][1]) if len(names)==1 else None
        links=tuple(_references(revision,f.mention.evidence,k,labelled_episode=profile=='s04') for k in ['target','specimen','episode'])
        findings.append(replace(f,label=name,mention=replace(f.mention,links=links,interpretation_version=VERSION)))
    # Non-finding explicit references may enrich only their unique authored label.
    for a,b in base._clauses(revision.original_text):
        ev=span(revision,a,b);view=NormalizedView(ev.quote);names=list(label_pattern.finditer(view.text))
        if not REF.search(ev.quote) or re.search(base._ACTION,view.text,re.I) or len(names)!=1:continue
        selected=[i for i,f in enumerate(findings) if f.label==label(names[0][1])]
        if len(selected)!=1:continue
        i=selected[0];old=findings[i];links=[]
        for k in ['target','specimen','episode']:
            new=_references(revision,ev,k,labelled_episode=profile=='s04');prev=next(x for x in old.mention.links if x.kind==k)
            refs={r.reference:r for link in (prev,new) for r in link.references}
            evidence=[link.evidence for link in (prev,new) if link.evidence]
            if any(link.status=='unresolved' and link.evidence is not None for link in (prev,new)):
                links.append(ReferenceLink(revision.patient,k,'unresolved',evidence=span(revision,min(x.start for x in evidence),max(x.end for x in evidence)),reason='Explicit identity evidence requires reconciliation'));continue
            links.append(ReferenceLink(revision.patient,k,'source_asserted' if len(refs)==1 else 'conflicting',tuple(refs.values()),span(revision,min(x.start for x in evidence),max(x.end for x in evidence))) if refs else prev)
        findings[i]=replace(old,mention=replace(old.mention,links=tuple(links)))
    actions=[];candidates=[];issues=list(parsed.issues)
    for action in parsed.actions:
        ev=action.evidence
        if profile=='s04':
            # Stay on this line and retain the whole sentence continuation so
            # a later negation or conflicting episode cannot be silently dropped.
            has_episode=any(re.search(r'(?:^|/)'+kind+'/',m[0]) for m in REF.finditer(ev.quote) for kind in ('Encounter','EpisodeOfCare'))
            prefix=r'[ \t]*;[ \t]*'
            if not has_episode:prefix+=r'(?:(?:episode|진료에피소드)[ \t]*[:：][ \t]*)?(?:Encounter|EpisodeOfCare)/'
            suffix_view=NormalizedView(revision.original_text[ev.end:])
            suffix=re.match(prefix+r'[^\n]*?(?=\.(?:\s|$)|$|\n)',suffix_view.text)
            if suffix:
                _,end=suffix_view.interval(suffix.start(),suffix.end())
                ev=span(revision,ev.start,ev.end+end);action=replace(action,evidence=ev)
        view=NormalizedView(ev.quote);arguments=list(argument_pattern.finditer(view.text));targets=[];relation=None;episode=_references(revision,ev,'episode',labelled_episode=profile=='s04')
        if len(arguments)==1 and not re.search(r'\bor\b|또는|혹은|not\s+(?:mass|lesion)|명시하지|구분하지',view.text,re.I):
            m=arguments[0];chain=m[1] or m[2];names=re.findall(r'(?<![A-Za-z0-9가-힣])('+atom+r')',chain,re.I);labels=[label(n) for n in names if n.casefold() not in {'and','및','와','과'}]
            a,b=view.interval(m.start(),m.end());relation=span(revision,ev.start+a,ev.start+b)
            for name in labels:
                matches=[f for f in findings if f.label==name]
                if profile=='s04' and len(matches)>1:matches=_equivalent_authored_mentions(matches)
                if len(matches)!=1:targets=[];break
                finding=matches[0];side=base._laterality(view.text)
                incompatible=False
                for kind in ['target','specimen','episode']:
                    left=_references(revision,ev,kind,labelled_episode=profile=='s04');right=next(x for x in finding.mention.links if x.kind==kind)
                    if any(link.status=='unresolved' and link.evidence is not None for link in (left,right)) or left.status=='conflicting' or right.status=='conflicting' or left.references and right.references and left.references!=right.references:incompatible=True
                if (finding.mention.assertion in {'absent','historical','conflicting'} or side=='conflicting' or side!='unknown' and finding.mention.anatomy.laterality!=side
                    or incompatible):targets=[];break
                targets.append(finding.mention)
            if len(set(labels))!=len(labels):targets=[]
        actions.append(replace(action,finding_ids=tuple(f.id for f in targets),group_id=None))
        if action.assertion=='recommended' and action.action!='specialist_review':
            for finding in targets:
                key=[VERSION,profile,contract_digest(),revision.id,ev.id,finding.id,relation.id,episode.id,action.action]
                candidates.append(Candidate('s03:'+hashlib.sha256(canonical_json(key).encode()).hexdigest(),ev,(finding.id,),relation,episode,action.action))
            if not targets:issues.append('S03 action requires explicit unambiguous target reconciliation.')
    report=Extraction(revision,tuple(findings),tuple(actions),(),(),parsed.report_assessments,tuple(dict.fromkeys(issues)))
    return replace(report,extraction_profile=profile),tuple(candidates)

def build_catalog(revision,*,profile='s03'):
    report,candidates=_prepare(revision,profile)
    key=[VERSION,profile,contract_digest(),revision.id,[c.id for c in candidates]]
    catalog=Catalog('s03-catalog:'+hashlib.sha256(canonical_json(key).encode()).hexdigest(),revision.id,candidates,report)
    require(len(canonical_json(catalog.to_dict()).encode('utf8'))<=512000)
    return catalog

def reconcile(revision,catalog_id,selection=None,*,profile='s03'):
    catalog=build_catalog(revision,profile=profile);require(type(catalog_id) is str and catalog_id==catalog.id)
    if selection is None:chosen={c.id for c in catalog.candidates};state='rules-only'
    else:
        require(type(selection) is dict and set(selection)=={'candidate_ids','abstain'} and type(selection['candidate_ids']) is list and type(selection['abstain']) is bool)
        ids=selection['candidate_ids'];require(all(type(i) is str for i in ids) and len(ids)==len(set(ids)) and set(ids)<={c.id for c in catalog.candidates} and not(selection['abstain'] and ids))
        chosen=set(ids);state='model-abstained' if selection['abstain'] else 'constrained-selection'
    report=catalog._report;findings={f.mention.id:f.mention for f in report.findings};groups=[];obligations=[];issues=list(report.issues)
    for action in report.actions:
        if action.assertion!='recommended' or action.action=='specialist_review':continue
        candidates=[c for c in catalog.candidates if c.action_evidence==action.evidence and c.action==action.action]
        if not candidates:
            group=TargetGroup(action.evidence,Cardinality(),interpretation_version=VERSION);groups.append(group)
            scopes=[(CoverageRequirement(group,'unresolved_group'),ReferenceLink(revision.patient,'episode','unresolved',reason='Target relationship unresolved'))]
        else:
            scopes=[]
            for c in candidates:
                finding=findings[c.finding_ids[0]]
                if c.id in chosen:coverage=CoverageRequirement(finding,'all_explicit')
                else:
                    group=TargetGroup(finding.evidence,Cardinality(exact=1),(finding,),interpretation_version=VERSION+'.unselected');groups.append(group);coverage=CoverageRequirement(group,'unresolved_group');issues.append('Candidate not selected; independent rule result remains available.')
                scopes.append((coverage,c.episode))
        for coverage,episode in scopes:
            obligations.append(ObligationInstance(coverage,'R018',VERSION+('.s04' if profile=='s04' else ''),action.action,'sampling_performed',action.evidence,episode,_deadline(action.evidence) if profile=='s04' else Deadline(None,'unresolved',None,reason='No deadline inferred'),('Inactive documentary relationship; biological identity and clinical review pending.',)))
    return replace(report,groups=tuple(groups),obligations=tuple(obligations),issues=tuple(dict.fromkeys(issues)),catalog_id=catalog.id,selection_state=state)


def _deadline(evidence):
    # Expanded episode suffixes are veto context, not positive temporal evidence.
    # Semicolon-separated recommendations cannot donate their deadlines.
    local=evidence.quote.split(';',1)[0]
    # Only a complete single-episode / explicit-deadline metadata suffix can
    # supply positive time. Arbitrary later recommendations remain veto context.
    suffix=r'[ \t]*;[ \t]*(?:(?:episode|진료에피소드)[ \t]*[:：][ \t]*)?(?:Encounter|EpisodeOfCare)/[^ \t;\n]+[ \t]*;[ \t]*'+_DEADLINE_PHRASE+r'[ \t.]*'
    if ';' in evidence.quote and re.fullmatch(suffix,evidence.quote[evidence.quote.index(';'):],re.I):local=evidence.quote
    pattern=r'(?:'+_DEADLINE_CUE+r'('+_EXACT_TIME+r')|('+_EXACT_TIME+r')[ \t]*까지)(?=$|[\s,;.)])'
    matches=list(re.finditer(pattern,local,re.I))
    # Ambiguous alternatives and non-positive deadline language cannot supply an instant.
    nonpositive=re.search(r'\b(?:not|no|possibly|probably|possible|perhaps|uncertain|unconfirmed|unclear|unknown|or)\b|아니|않|없|가능|불확실|미확정|또는|혹은',evidence.quote,re.I)
    timestamps=re.findall(r'\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})',evidence.quote)
    episodes=[m for m in REF.finditer(evidence.quote) if re.search(r'(?:^|/)(?:Encounter|EpisodeOfCare)/',m[0])]
    if len(matches)==1 and len(timestamps)==1 and len(episodes)<=1 and not nonpositive:
        m=matches[0]
        try:
            due=source_instant(m[1] or m[2])
            return Deadline(due,'source_recommendation',span(evidence.revision,evidence.start+m.start(),evidence.start+m.end()))
        except ValueError:pass
    return Deadline(None,'unresolved',None,reason='No unique explicitly associated timezone-qualified deadline')
