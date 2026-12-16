"""Inactive T06 supplied-resource profile, not a FHIR server or coverage matcher.

Trusted source is out of band. No lookup, inheritance of missing subjects, model,
permission changes or network operations. Structured links stay resource-level;
matching a narrative mention to a BodyStructure is intentionally left to T07.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass, field
import json
from .source_identity import SourceIdentity, entries, validate_source_scope, canonical_reference, ERROR
from .clinical_identity import PatientIdentity, SourceReference, DocumentIdentity, DocumentRevision
from .breast_extraction import ReportExtraction, extract_report

_TYPES={'DiagnosticReport','Observation','BodyStructure','ServiceRequest','Procedure','Specimen','Encounter','DocumentReference'}
_FIELDS={'DiagnosticReport':('result','basedOn','specimen','encounter'),
    'Observation':('focus','derivedFrom','specimen','basedOn','encounter'),
    'BodyStructure':(), 'ServiceRequest':('basedOn','replaces','encounter','specimen'),
    'Procedure':('basedOn','partOf','report','encounter','focalDevice'),
    'Specimen':('request','parent'), 'Encounter':('partOf','basedOn'),
    'DocumentReference':('context',)}

@dataclass(frozen=True)
class FHIRRelationship:
    origin: SourceReference
    target: SourceReference
    pointer: str
    status: str
    reason: str = ''
    @property
    def authorizes_closure(self): return False

@dataclass(frozen=True)
class FHIRExtraction:
    reports: tuple[ReportExtraction,...]
    relationships: tuple[FHIRRelationship,...]
    issues: tuple[str,...]
    # Canonical JSON source copies remain separate from text spans. These are not
    # invented narrative quotations or proof of clinical completeness.
    original_resources: tuple[str,...]
    completeness: str = field(default='not_established',init=False)
    authorizes_closure: bool = field(default=False,init=False)
    def to_dict(self):
        return {'profile':'breast-fhir-supplied-draft.v1',
            'reports':[r.to_dict() for r in self.reports],
            'relationships':[{'origin':x.origin.reference,'target':x.target.reference,'pointer':x.pointer,'status':x.status,'reason':x.reason,'source_namespace':x.origin.patient.namespace,'patient_id':x.origin.patient.local_id} for x in self.relationships],
            'issues':list(self.issues),'completeness':self.completeness,'authorizes_closure':False}


def _refs(node,path):
    if isinstance(node,dict):
        if 'reference' in node:yield path+'/reference',node['reference']
        for k,v in sorted(node.items()):
            if k!='reference':yield from _refs(v,path+'/'+k.replace('~','~0').replace('/','~1'))
    elif isinstance(node,list):
        for n,v in enumerate(node):yield from _refs(v,path+'/'+str(n))


def extract_fhir(data, source: SourceIdentity, patient_id: str) -> FHIRExtraction:
    """Extract only supplied, explicitly owned resources from one source/patient.

    Supported text paths: DiagnosticReport.conclusion, Observation.valueString,
    DocumentReference.description (excerpt). Attachments/narrative HTML are not
    fetched, decoded, concatenated or mislabelled as a complete original report.
    """
    patient=PatientIdentity(source,patient_id)
    rows=deepcopy(entries(data))
    fullurls={}
    for entry in rows:
        if 'fullUrl' in entry:
            url=entry['fullUrl'];r=entry['resource']
            value=(r.get('resourceType'),r.get('id'),r.get('meta',{}).get('versionId'))
            if not isinstance(url,str) or (url in fullurls and fullurls[url]!=value):raise ValueError(ERROR)
            fullurls[url]=value
    validate_source_scope(data,source) # before authority/alias information lost
    if len(rows)>1000:raise ValueError(ERROR)
    aliases={e['fullUrl']:str(e['resource'].get('resourceType'))+'/'+str(e['resource'].get('id')) for e in rows if 'fullUrl' in e}
    ledger={};owners={};original=[];issues=['Supplied resources only; completeness and target equivalence are not established.']
    for e in rows:
        r=e['resource'];typ=r.get('resourceType')
        if typ not in _TYPES|{'Patient'}:
            issues.append('Unsupported supplied resource type retained without extraction.');continue
        ref=SourceReference(patient,str(typ)+'/'+str(r.get('id')))
        version=r.get('meta',{}).get('versionId');key=(ref.reference,version)
        raw=json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
        if len(raw.encode('utf-8'))>512000:raise ValueError(ERROR)
        if key in ledger and ledger[key][1]!=raw:raise ValueError(ERROR)
        subjects=[]
        for field in ('subject','patient','for'):
            node=r.get(field)
            if isinstance(node,dict) and isinstance(node.get('reference'),str):
                resolved=canonical_reference(node['reference'],aliases).split('/_history/')[0]
                if resolved.startswith('Patient/'):subjects.append(resolved)
        if typ=='Patient':subjects=['Patient/'+r['id']]
        if len(set(subjects))>1:raise ValueError(ERROR)
        owner=subjects[0] if subjects else None
        ledger[key]=(r,raw,owner);owners.setdefault(ref.reference,set()).add(owner)
    original=sorted(json.dumps(e['resource'],ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False) for e in rows)
    reports=[];relationships=[]
    for (ref,version),(r,raw,owner) in sorted(ledger.items(),key=lambda kv:(kv[0][0],kv[0][1] or '')):
        if owner!='Patient/'+patient_id:
            issues.append('Resource lacks the requested explicit subject; no patient identity inherited.');continue
        typ=r['resourceType'];origin=SourceReference(patient,ref+('/_history/'+version if version else ''))
        field={'DiagnosticReport':'conclusion','Observation':'valueString','DocumentReference':'description'}.get(typ)
        if field and r.get(field):
            text=r[field]
            if not isinstance(text,str):raise ValueError(ERROR)
            document=DocumentRevision(DocumentIdentity(SourceReference(patient,ref)),version,text,'incomplete' if typ=='DocumentReference' else 'unknown')
            reports.append(extract_report(document))
        if typ=='DocumentReference' or r.get('presentedForm') or r.get('text'):
            issues.append('Attached files, HTML narrative and document completeness are outside this profile; original resource retained.')
        for field in _FIELDS.get(typ,()):
            for pointer,value in _refs(r.get(field),'/'+field):
                canonical=canonical_reference(value,aliases)
                if not isinstance(canonical,str):raise ValueError(ERROR)
                if canonical.startswith(('#','urn:')):
                    issues.append('Contained or unresolved alias reference retained without target resolution.');continue
                target=SourceReference(patient,canonical)
                candidates=[v for (k,ver),v in ledger.items() if k==target.logical_reference and (not target.version or ver==target.version)]
                if any(v[2] and v[2]!=owner for v in candidates):raise ValueError(ERROR)
                if len(candidates)==1 and candidates[0][2]==owner:
                    status='source_asserted';reason=''
                else:
                    status='unresolved';reason='Missing, unowned or revision-ambiguous supplied referent.'
                relationships.append(FHIRRelationship(origin,target,pointer,status,reason))
    relationships.sort(key=lambda x:(x.origin.reference,x.pointer,x.target.reference))
    return FHIRExtraction(tuple(reports),tuple(relationships),tuple(sorted(set(issues))),tuple(original))
