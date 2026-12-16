"""Inactive T07 immutable supplied-source snapshot, not clinical authentication.

The fixed urn:clinloop:research:t07:* extensions are an offline research profile,
not standard FHIR target fields, vendor mappings, or reviewed clinical policy.
A trusted caller must provide source configuration and the supplied snapshot.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,json,re
from .source_identity import SourceIdentity,entries,validate_source_scope,canonical_reference,ERROR
from .clinical_identity import DocumentRevision,PatientIdentity,SourceReference

PREFIX='urn:clinloop:research:t07:'
PATIENT_TYPES={'DiagnosticReport','DocumentReference','Observation','BodyStructure','Procedure','Specimen','Encounter','EpisodeOfCare','ServiceRequest','Task','Communication','Appointment','CarePlan'}

class CoverageIssue(ValueError):
    """Controlled, non-source-bearing abstention/rejection reason."""
    def __init__(self,status,code):
        super().__init__('Clinical evidence relationship requires reconciliation')
        self.status=status;self.code=code


def canonical_json(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256(value.encode('utf-8')).hexdigest()
def fail(status,code):raise CoverageIssue(status,code)
def refs(value):
    if value is None:return ()
    nodes=value if isinstance(value,list) else [value]
    if any(not isinstance(n,dict) or not isinstance(n.get('reference'),str) for n in nodes):fail('unresolved','malformed_reference')
    return tuple(sorted(set(n['reference'] for n in nodes)))
def extension_values(r,name,field):
    values=[]
    for x in r.get('extension',[]):
        if x.get('url')==PREFIX+name:
            if field not in x:fail('unresolved','profile_field_unavailable')
            values.append(x[field])
    return values

def codes(r,name):
    values=extension_values(r,name,'valueCode')
    if any(not isinstance(v,str) for v in values):fail('unresolved','profile_code_unavailable')
    return set(values)
def target_refs(r):
    result=set()
    for item in extension_values(r,'target','valueReference'):result.update(refs(item))
    if any(not re.fullmatch(r'BodyStructure/[A-Za-z0-9.-]{1,64}(?:/_history/[A-Za-z0-9.-]{1,64})?',v) for v in result):fail('unresolved','unsupported_target_reference')
    return result

def owner(r):
    values=set()
    for f in ('subject','patient','for'):
        node=r.get(f)
        if isinstance(node,dict) and isinstance(node.get('reference'),str) and node['reference'].startswith('Patient/'):
            values.add(node['reference'].split('/_history/')[0])
    if r.get('resourceType')=='Appointment':
        for item in r.get('participant',[]):
            node=item.get('actor',{})
            if str(node.get('reference','')).startswith('Patient/'):values.add(node['reference'].split('/_history/')[0])
    if len(values)>1:fail('conflicting','contradictory_patient_ownership')
    return next(iter(values),None)

@dataclass(frozen=True)
class SourceFact:
    reference: SourceReference
    pointer: str
    value_json: str
    resource_sha256: str
    @property
    def authorizes_closure(self):return False

@dataclass(frozen=True,init=False)
class CoverageContext:
    source: SourceIdentity
    _canonical: tuple[str,...]
    original_resources: tuple[str,...]
    @classmethod
    def from_fhir(cls,data,source):
        if not isinstance(source,SourceIdentity):raise ValueError(ERROR)
        rows=entries(data)
        if not rows or len(rows)>1000:raise ValueError(ERROR)
        try:raw=tuple(sorted(canonical_json(e['resource']) for e in rows))
        except (TypeError,ValueError,RecursionError):raise ValueError(ERROR) from None
        if sum(len(x.encode('utf-8')) for x in raw)>2000000:raise ValueError(ERROR)
        aliases={}
        for row in rows:
            r=row['resource'];typ=r.get('resourceType');id=r.get('id');version=r.get('meta',{}).get('versionId')
            if not isinstance(typ,str) or not re.fullmatch(r'[A-Z][A-Za-z0-9]*',typ) or not isinstance(id,str) or not re.fullmatch(r'[A-Za-z0-9.-]{1,64}',id):raise ValueError(ERROR)
            if version is not None and (not isinstance(version,str) or not re.fullmatch(r'[A-Za-z0-9.-]{1,64}',version)):raise ValueError(ERROR)
            url=row.get('fullUrl')
            if url:
                logical=typ+'/'+id
                if url in aliases and aliases[url]!=logical:raise ValueError(ERROR)
                aliases[url]=logical
        validate_source_scope(data,source)
        def normalize(v):
            if isinstance(v,dict):return {k:canonical_reference(x,aliases) if k=='reference' else normalize(x) for k,x in v.items()}
            if isinstance(v,list):return [normalize(x) for x in v]
            return v
        ledger={};owners={}
        for row in rows:
            r=normalize(row['resource']);key=(r['resourceType']+'/'+r['id'],r.get('meta',{}).get('versionId'));value=canonical_json(r)
            if key in ledger and ledger[key]!=value:raise ValueError(ERROR)
            person=owner(r)
            if person:
                if key[0] in owners and owners[key[0]]!=person:raise ValueError(ERROR)
                owners[key[0]]=person
            ledger[key]=value
        # T04's validated relationships plus research extension links must never
        # move ownership through unknown parents. Validate all known references.
        def walk(v):
            if isinstance(v,dict):
                if 'reference' in v:yield v['reference']
                for x in v.values():yield from walk(x)
            elif isinstance(v,list):
                for x in v:yield from walk(x)
        for value in ledger.values():
            r=json.loads(value);person=owner(r)
            for reference in walk(r):
                if person and isinstance(reference,str) and owners.get(reference.split('/_history/')[0],person)!=person:raise ValueError(ERROR)
        instance=object.__new__(cls);object.__setattr__(instance,'source',source);object.__setattr__(instance,'_canonical',tuple(sorted(ledger.values())));object.__setattr__(instance,'original_resources',raw)
        return instance
    @property
    def id(self):return digest(canonical_json([self.source.key,self._canonical]))
    def resources(self):return tuple(json.loads(s) for s in self._canonical)
    def resolve(self,reference):
        logical=reference.split('/_history/')[0];version=reference.split('/_history/')[1] if '/_history/' in reference else None
        found=[r for r in self.resources() if r['resourceType']+'/'+r['id']==logical]
        if len(found)>1:fail('conflicting','resource_revision_authority_unresolved')
        if not found:fail('unresolved','referent_unavailable')
        r=found[0]
        if version and r.get('meta',{}).get('versionId')!=version:fail('unresolved','revision_equivalence_unknown')
        return r
    def require(self,reference,patient):
        r=self.resolve(reference)
        if r.get('resourceType') in PATIENT_TYPES:
            person=owner(r)
            if person is None:fail('unresolved','patient_relationship_unknown')
            if person!='Patient/'+patient.local_id:fail('rejected','patient_mismatch')
        if 'status' in r and not isinstance(r['status'],str):fail('unresolved','invalid_resource_status')
        if r.get('status') in {'entered-in-error','cancelled','canceled','revoked','retracted','superseded'}:fail('rejected','invalidated_supporting_version')
        return r
    def document(self,revision,patient):
        if revision.text_status=='incomplete':fail('unresolved','incomplete_document_evidence')
        r=self.require(revision.document.reference.reference,patient)
        if revision.version is None or r.get('meta',{}).get('versionId') is None:fail('unresolved','document_version_unavailable')
        if r['meta']['versionId']!=revision.version:fail('unresolved','revision_equivalence_unknown')
        field={'DiagnosticReport':'conclusion','DocumentReference':'description','Observation':'valueString'}.get(r['resourceType'])
        if field is None or r.get(field)!=revision.original_text:fail('rejected','document_provenance_mismatch')
        return r
    def fact(self,r,pointer,patient):
        value=r
        for part in pointer.strip('/').split('/') if pointer else []:
            value=value[int(part)] if isinstance(value,list) else value[part.replace('~1','/').replace('~0','~')]
        ref=r['resourceType']+'/'+r['id'];version=r.get('meta',{}).get('versionId')
        if not version:fail('unresolved','resource_version_unavailable')
        return SourceFact(SourceReference(patient,ref+'/_history/'+version),pointer,canonical_json(value),digest(canonical_json(r)))
    def binding(self,mention):
        patient=mention.patient;report=self.document(mention.evidence.revision,patient)
        if report['resourceType']!='DiagnosticReport':fail('unsupported','unsupported_recommendation_profile')
        expected={'start':mention.evidence.start,'end':mention.evidence.end,'text-sha256':digest(mention.evidence.revision.original_text)}
        matched=[];facts=[]
        for reference in refs(report.get('result')):
            annotation=self.require(reference,patient)
            if annotation['resourceType']!='Observation':continue
            for anchor in annotation.get('extension',[]):
                if anchor.get('url')!=PREFIX+'mention':continue
                values={}
                for child in anchor.get('extension',[]):
                    key=child.get('url')
                    if key in values:fail('conflicting','duplicate_mention_annotation')
                    value=child.get('valueInteger') if key in {'start','end'} else child.get('valueString')
                    if key in {'start','end'} and type(value) is not int:fail('unresolved','invalid_mention_coordinates')
                    values[key]=value
                if values!=expected:continue
                if annotation.get('status')!='final':fail('unresolved','mention_annotation_not_final')
                wanted=report['resourceType']+'/'+report['id']+'/_history/'+mention.evidence.revision.version
                if refs(annotation.get('derivedFrom'))!=(wanted,):fail('unresolved','revision_equivalence_unknown')
                targets=refs(annotation.get('focus'))
                if len(targets)!=1 or not targets[0].startswith('BodyStructure/'):fail('unresolved','target_annotation_ambiguous')
                target=self.require(targets[0],patient)
                if codes(target,'laterality')!={mention.anatomy.laterality}:fail('conflicting','target_annotation_anatomy_conflict')
                matched.append(targets[0].split('/_history/')[0]);facts.extend([self.fact(annotation,'',patient),self.fact(target,'',patient)])
        if not matched:fail('unresolved','target_reference_unverified')
        if len(matched)!=1:fail('conflicting','multiple_mention_target_bindings')
        for link in mention.links:
            if link.status=='conflicting':fail('conflicting','conflicting_mention_reference')
            if link.kind=='target' and link.references and {r.logical_reference for r in link.references}!={matched[0]}:
                fail('conflicting','mention_target_source_conflict')
        return matched[0],tuple(facts)
