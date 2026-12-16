"""Frozen engineering cohort conversion. Does not import extraction predictions."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity
from src.validation.reference_integrity import digest,freeze_reference
SOURCE=SourceIdentity('independent-s04-s06','research',())
CASES=json.loads((Q/'independent-reference-packet.json').read_text())['cases']
# Source-authored labels, actions and episode identities, specified before inference.
LABELS={'D01':['A'],'D02':['가'],'D03':[None],'D04':[None],'D05':['A'],'D06':['가','나'],'E01':['다'],'E02':[None],'E03':['가'],'E04':['A','B'],'E05':['A'],'E06':['가']}
EPISODES={'D01':'Encounter/ep-a','D02':'Encounter/ep-ga','D03':None,'D04':None,'D05':'Encounter/ep-a','D06':'Encounter/ep-g','E01':'EpisodeOfCare/episode-d','E02':None,'E03':'Encounter/ep-g','E04':'Encounter/ep-ab','E05':'Encounter/ep-a','E06':'Encounter/ep-g'}
save=lambda p,x:p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def revision(c):
 d=c['documents'][0];p=PatientIdentity(SOURCE,c['patient']);return DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/'+d['local_id'])),d['version'],d['text'],d['text_status'])
def item(c,id,label,episode,action='core_needle_biopsy',deadline=None):
 r=revision(c)
 return dict(id=id,rule='s05-documentary-instance',source=r.patient.namespace,patient=r.patient.local_id,finding=r.id+':authored-label:'+label if label else None,action=action,episode=episode,milestone='sampling_performed',grounded=True,coverage='unresolved',closed=False,deadline=deadline,workflow=None)
def freeze():
 docs=[];cases=[]
 for c in CASES:
  id=c['id'];r=revision(c);instances=[item(c,id+'-'+str(i),l,EPISODES[id],action='biopsy_unspecified' if id=='D03' else 'core_needle_biopsy',deadline='2026-12-10T00:00:00Z' if id=='D05' else None) for i,l in enumerate(LABELS[id])];ref=dict(id=id,patient_group=c['patient'],language=c['language'],instances=instances);h=digest(ref)
  # Whole original text is a fixed independent anchor; specific source claims are in the preserved packet.
  evidence={i['id']:[dict(document_id=id,start=0,end=len(r.original_text),quote=r.original_text)] for i in instances}
  docs.append(dict(id=id,site='synthetic-'+c['split'],source=r.patient.namespace,patient=r.patient.local_id,document_group=c['documents'][0]['local_id'],version=r.version,text=r.original_text,sha256=hashlib.sha256(r.original_text.encode()).hexdigest(),language=c['language'],completeness='complete'))
  cases.append(dict(id=id,partition=c['split'],patient_group=c['patient'],template_family=id,document_ids=[id],reference=ref,evidence=evidence,annotations=[dict(reviewer_id='simulated-protocol-'+str(i),origin='synthetic_engineering',reference_sha256=h,independent=True) for i in [1,2]],adjudication=dict(state='resolved_synthetic',reviewer_id='simulated-protocol-adjudication',reference_sha256=h,rationale='Declared engineering simulation of independently authored expectations, not clinician adjudication or biological identity proof.')))
 packet=dict(schema_version=1,synthetic_only=True,dataset_id='s05-fresh-documentary-source-identities',version='1',purpose='sealed_simulation',partition_axes=['patient','document','site'],governance=dict(human_qualification='pending',study_authorization='pending',clinical_use_authorized=False),documents=docs,cases=cases)
 save(Q/'reference-packet.json',packet);save(Q/'reference-manifest.json',freeze_reference(packet))
if __name__=='__main__':freeze()
