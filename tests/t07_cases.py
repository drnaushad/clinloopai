"""Synthetic source packets constructed from frozen semantic variants, no matcher."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision,EvidenceSpan
from src.clinloop_engine.obligation_instances import CompletionEvidence,CoverageRequirement
from src.clinloop_engine.breast_extraction import extract_report
from src.clinloop_engine.source_identity import SourceIdentity

SOURCE=SourceIdentity('t07-synthetic-a','ehr',('https://a.synthetic.invalid/fhir','https://alias.synthetic.invalid/fhir'))
OTHER=SourceIdentity('t07-synthetic-b','ehr',('https://b.synthetic.invalid/fhir',))
AS_OF=datetime(2026,12,2,tzinfo=timezone.utc)
PREFIX='urn:clinloop:research:t07:'
TEXTS={x['id']:x['text'] for x in json.loads((Path(__file__).parent/'fixtures/r018_target_extraction_v1.json').read_text())['cases']}

def ref(value):return {'reference':value}
def ext(name,value):return {'url':PREFIX+name,'valueReference':ref(value)}
def code(name,value):return {'url':PREFIX+name,'valueCode':value}
def resource(typ,id,**fields):
    patient_field='patient' if typ in {'BodyStructure','EpisodeOfCare'} else 'for' if typ=='Task' else 'subject'
    return {'resourceType':typ,'id':id,'meta':{'versionId':'1'},patient_field:ref('Patient/p'),**fields}

def make_case(variant='one_procedure_both',milestone='sampling_performed'):
    language='ko' if variant=='korean' else 'en'
    text=TEXTS['p09_en'] if variant=='unknown_group' else TEXTS['p01_'+language]
    if variant=='mixed_language':text='Left breast mass A 12 mm. 좌측 유방 종괴 B 8 mm. 두 종괴 모두 생검을 권고합니다.'
    patient=PatientIdentity(SOURCE,'p');revision=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/original')),'1',text)
    extraction=extract_report(revision);obligation=replace(extraction.obligations[0],milestone=milestone)
    labels={f.label:f.mention for f in extraction.findings};o=resource('DiagnosticReport','original',status='final',issued='2026-11-01T00:00:00Z',conclusion=text,encounter=ref('Encounter/e0'),basedOn=[ref('ServiceRequest/o0')],result=[])
    data=[resource('Patient','p'),o,resource('EpisodeOfCare','ep1',status='active'),resource('EpisodeOfCare','ep2',status='active'),resource('Encounter','e0',status='finished',episodeOfCare=[ref('EpisodeOfCare/ep1')]),resource('Encounter','e1',status='finished',episodeOfCare=[ref('EpisodeOfCare/ep1')]),resource('Encounter','old',status='finished',episodeOfCare=[ref('EpisodeOfCare/ep2')]),resource('ServiceRequest','o0',status='active',intent='order',authoredOn='2026-11-01T00:00:00Z',requester=ref('PractitionerRole/lead')),resource('ServiceRequest','o1',status='active',intent='order',basedOn=[ref('ServiceRequest/o0')],requester=ref('PractitionerRole/lead')),{'resourceType':'PractitionerRole','id':'lead','meta':{'versionId':'1'}}]
    for label in ('A','B','C'):
        data.append(resource('BodyStructure',label,extension=[code('laterality','left')]))
        data.append(resource('Specimen','s'+label,status='available',extension=[ext('target','BodyStructure/'+label)],request=[ref('ServiceRequest/o1')]))
        if label in labels:
            m=labels[label];anchor={'url':PREFIX+'mention','extension':[{'url':'start','valueInteger':m.evidence.start},{'url':'end','valueInteger':m.evidence.end},{'url':'text-sha256','valueString':hashlib.sha256(text.encode()).hexdigest()}]}
            annotation=resource('Observation','bind'+label,status='final',focus=[ref('BodyStructure/'+label)],derivedFrom=[ref('DiagnosticReport/original/_history/1')],extension=[anchor])
            o['result'].append(ref('Observation/bind'+label));data.append(annotation)
    procedures=[]
    def procedure(id,targets):
        note=resource('DiagnosticReport','note'+id,status='final',conclusion=('조직검사 시행 근거.' if language=='ko' else 'Source sampling evidence.'),issued='2026-11-10T12:00:00Z',encounter=ref('Encounter/e1'),basedOn=[ref('ServiceRequest/o1')],extension=[ext('target','BodyStructure/'+t) for t in targets]+[code('action','biopsy_unspecified'),code('laterality','left')])
        p=resource('Procedure',id,status='completed',performedDateTime='2026-11-10T12:00:00Z',encounter=ref('Encounter/e1'),basedOn=[ref('ServiceRequest/o1')],report=[ref('DiagnosticReport/'+note['id'])],extension=[ext('target','BodyStructure/'+t) for t in targets]+[code('action','biopsy_unspecified'),code('laterality','left')])
        data.extend([note,p]);procedures.append(p);return p,note
    targets=['A'] if variant in {'only_a','known_partial','multiple_resources_a','two_procedures_a','single_target_a'} else ['C'] if variant=='wrong_target' else ['A','B']
    p,note=procedure('p1',targets)
    candidates_resources=[(p,note,'sampling_performed')]
    if variant in {'two_procedures_a','two_procedures_ab','two_generic'}:
        if variant=='two_procedures_ab':
            for r in (p,note):r['extension']=[x for x in r['extension'] if x['url']!=PREFIX+'target']+[ext('target','BodyStructure/A')]
        q,qnote=procedure('p2',['B'] if variant=='two_procedures_ab' else ['A']);candidates_resources.append((q,qnote,'sampling_performed'))
    if variant=='single_target_a':obligation=replace(obligation,coverage=CoverageRequirement(labels['A'],'all_explicit'))
    if variant=='fna_not_core':
        obligation=replace(obligation,action='core_needle_biopsy');p['extension']=[x for x in p['extension'] if x['url']!=PREFIX+'action']+[code('action','fine_needle_aspiration')]
    if variant in {'generic_biopsy','unverified_refs','same_encounter_no_target','two_generic'}:
        for pr in procedures:pr['extension']=[x for x in pr['extension'] if x['url']!=PREFIX+'target']
    if variant=='same_encounter_no_target':p['encounter']=ref('Encounter/e0')
    if variant=='wrong_side':p['extension']=[x for x in p['extension'] if x['url']!=PREFIX+'laterality']+[code('laterality','right')]
    if variant=='contradictory_side':p['extension'].append(code('laterality','right'))
    if variant=='missing_side':p['extension']=[x for x in p['extension'] if x['url']!=PREFIX+'laterality']
    if variant=='unknown_action':p['extension']=[x for x in p['extension'] if x['url']!=PREFIX+'action']
    if variant=='missing_patient':p.pop('subject')
    if variant=='missing_episode':p.pop('encounter');p.pop('basedOn')
    if variant in {'earlier_episode','new_finding_old_biopsy'}:
        p['performedDateTime']='2026-10-01T00:00:00Z';p['encounter']=ref('Encounter/old');p['basedOn']=[]
    if variant=='future_performed':p['performedDateTime']='2027-01-01T00:00:00Z'
    if variant=='missing_date':p.pop('performedDateTime')
    if variant in {'planned','scheduled','cancelled'}:p['status']={'planned':'preparation','scheduled':'preparation','cancelled':'not-done'}[variant]
    final_variants={'wrong_specimen','missing_specimen','procedure_pathology_conflict','final_no_review','final_supported','review_supported','review_no_informed','deleted_result'}
    if variant in final_variants:
        final=resource('DiagnosticReport','pathology',status='final',conclusion='Final synthetic pathology source.',issued='2026-11-12T00:00:00Z',encounter=ref('Encounter/e1'),basedOn=[ref('ServiceRequest/o1')],specimen=[ref('Specimen/sA'),ref('Specimen/sB')],extension=[ext('target','BodyStructure/A'),ext('target','BodyStructure/B'),code('action','biopsy_unspecified'),code('laterality','left'),code('milestone','final_result_available')])
        p['report'].append(ref('DiagnosticReport/pathology'));data.append(final)
        if variant=='missing_specimen':final['specimen']=[]
        if variant=='wrong_specimen':
            final['specimen']=[ref('Specimen/sC')];final['extension']=[x for x in final['extension'] if x['url']!=PREFIX+'target']+[ext('target','BodyStructure/C')]
            p['extension']=[x for x in p['extension'] if x['url']!=PREFIX+'target']+[ext('target','BodyStructure/C')]
        if variant=='procedure_pathology_conflict':
            next(r for r in data if r['resourceType']=='Specimen' and r['id']=='sA')['extension']=[ext('target','BodyStructure/C')]
        if variant=='deleted_result':final['status']='entered-in-error'
        candidates_resources=[(final,final,'final_result_available')]
        if variant in {'review_supported','review_no_informed'}:
            task=resource('Task','review',status='completed',focus=ref('DiagnosticReport/pathology'),basedOn=[ref('ServiceRequest/o1')],encounter=ref('Encounter/e1'),owner=ref('PractitionerRole/lead'),executionPeriod={'end':'2026-11-13T00:00:00Z'},extension=[ext('target','BodyStructure/A'),ext('target','BodyStructure/B'),code('action','biopsy_unspecified'),code('laterality','left'),code('milestone','result_reviewed')]);data.append(task);candidates_resources=[(task,final,'result_reviewed')]
    if variant=='amended_conflict':
        amendment=deepcopy(note);amendment['meta']['versionId']='2';amendment['status']='corrected';amendment['conclusion']='Prior target coverage is contradicted.';data.append(amendment)
    if variant=='revision_no_equivalence':
        obligation=replace(obligation,recommendation=obligation.recommendation) # retain contract; source annotation claims only superseded version
        for row in data:
            if row['resourceType']=='Observation':row['derivedFrom']=[ref('DiagnosticReport/original/_history/0')]
    candidate_source=OTHER if variant in {'wrong_source','conflicting_source'} else SOURCE
    candidate_patient=PatientIdentity(candidate_source,'q' if variant=='wrong_patient' else 'p')
    candidates=[]
    for event,doc,stage in candidates_resources:
        d=DocumentRevision(DocumentIdentity(SourceReference(candidate_patient,'DiagnosticReport/'+doc['id'])),doc['meta']['versionId'],doc['conclusion'])
        evidence=EvidenceSpan(d,0,len(d.original_text),d.original_text)
        candidates.append(CompletionEvidence(SourceReference(candidate_patient,event['resourceType']+'/'+event['id']+'/_history/'+event['meta']['versionId']),evidence,stage,tuple(labels.values()) if variant=='unverified_refs' else ()))
    if variant=='duplicate_import':candidates*=3;data+=deepcopy([p,note])
    if variant=='multiple_resources_a':
        # Same Procedure identity with separate documentary evidence is not B.
        extra=deepcopy(note);extra['id']='extra';data.append(extra);p['report'].append(ref('DiagnosticReport/extra'))
        d=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/extra')),'1',extra['conclusion']);candidates.append(CompletionEvidence(SourceReference(patient,'Procedure/p1/_history/1'),EvidenceSpan(d,0,len(d.original_text),d.original_text),'sampling_performed'))
    if variant=='no_candidates':candidates=[]
    if variant=='resource_reorder':data.reverse();candidates.reverse()
    return obligation,tuple(candidates),{'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in data]},labels
