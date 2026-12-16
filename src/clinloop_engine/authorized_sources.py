"""T19B bounded local source operations; no inference, remote fetch or workers.

Only called inside T19's durable preaudited, source/patient/action transaction.
Immutable blobs and append-only state journal are audit-bound in copied T09 DBs.
"""
import base64,hashlib,json,re
from datetime import datetime
from .source_envelope import SourceEnvelope,canonical,sha
from .document_sources import page_record,summary,require_reviewable
from .clinical_identity import PatientIdentity
from .research_pipeline import analyse_snapshot
from .research_worklist import ResearchWorklist
from .authorization import PolicyError
from .coverage_context import owner

SCHEMA=(
 'CREATE TABLE t19b_blobs(partition TEXT NOT NULL,digest TEXT NOT NULL,content BLOB NOT NULL,PRIMARY KEY(partition,digest))',
 'CREATE TABLE t19b_journal(seq INTEGER PRIMARY KEY,partition TEXT NOT NULL,kind TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,previous TEXT NOT NULL,digest TEXT NOT NULL)',
)
MAX_RAW=256000

def require(ok):
 if not ok:raise PolicyError()

class AuthorizedSources:
 def __init__(self,policy,*,extraction_profile='legacy'):
  require(extraction_profile in {'legacy','s04'});self.extraction_profile=extraction_profile
  self.policy,self.store=policy,policy.store
  with self.store._legacy.atomic():
   names={r[0] for r in self.store._db.execute("SELECT name FROM sqlite_master WHERE name GLOB 't19b_*'")}
   if not names:
    require(not any('t19b_head' in json.loads(r[0]) for r in self.store._db.execute("SELECT detail FROM audit_log WHERE action='t18:operation_completed'")))
    for sql in SCHEMA:self.store._db.execute(sql)
    self._anchor()
   self.verify()

 def _head(self):
  row=self.store._db.execute('SELECT seq,digest FROM t19b_journal ORDER BY seq DESC LIMIT 1').fetchone()
  blobs=[list(r) for r in self.store._db.execute('SELECT partition,digest,length(content) FROM t19b_blobs ORDER BY partition,digest')]
  return [list(row) if row else None,sha(canonical(blobs).encode())]

 def _anchor(self):
  state,root=self.policy._state();_,stamp=self.policy._time()
  self.policy._record('authorized-source-boundary','policy','t18:operation_completed',None,
    {'root':root,'revision':state['revision'],'observed_at':stamp,'t19b_head':self._head()})

 def verify(self):
  require(self.policy.verify_integrity())
  for sql in SCHEMA:
   name=sql.split('(')[0].split()[2];row=self.store._db.execute('SELECT sql FROM sqlite_master WHERE name=?',(name,)).fetchone();require(row is not None and row[0]==sql)
  prior='GENESIS';seq=0
  for r in self.store._db.execute('SELECT * FROM t19b_journal ORDER BY seq'):
   seq+=1;require(r['seq']==seq and r['previous']==prior and r['digest']==sha(canonical([r['partition'],r['kind'],r['key'],r['payload'],prior]).encode()));prior=r['digest']
  expected=None
  for raw, in self.store._db.execute("SELECT detail FROM audit_log WHERE action='t18:operation_completed' ORDER BY id"):
   detail=json.loads(raw)
   if 't19b_head' in detail:expected=detail['t19b_head']
  require(expected is not None and expected==self._head())

 def _blob(self,patient,raw):
  require(type(raw) is bytes and len(raw)<=MAX_RAW*2)
  partition=patient.id;key=sha(raw);row=self.store._db.execute('SELECT content FROM t19b_blobs WHERE partition=? AND digest=?',(partition,key)).fetchone()
  require(row is None or row[0]==raw)
  if row is None:self.store._db.execute('INSERT INTO t19b_blobs VALUES(?,?,?)',(partition,key,raw))
  return key

 def _read_blob(self,patient,key):
  require(type(key) is str and re.fullmatch('[0-9a-f]{64}',key))
  row=self.store._db.execute('SELECT content FROM t19b_blobs WHERE partition=? AND digest=?',(patient.id,key)).fetchone()
  require(row is not None and sha(row[0])==key);return row[0]

 def _latest(self,patient,kind,key):
  row=self.store._db.execute('SELECT payload FROM t19b_journal WHERE partition=? AND kind=? AND key=? ORDER BY seq DESC LIMIT 1',(patient.id,kind,key)).fetchone()
  require(row is not None);return json.loads(self._read_blob(patient,row[0]))

 def _append(self,patient,kind,key,value):
  require(self.store._db.execute('SELECT count(*) FROM t19b_journal WHERE partition=?',(patient.id,)).fetchone()[0]<1000)
  row=self.store._db.execute('SELECT seq,digest FROM t19b_journal ORDER BY seq DESC LIMIT 1').fetchone();seq,prior=(row[0]+1,row[1]) if row else (1,'GENESIS')
  raw=self._blob(patient,canonical(value).encode());digest=sha(canonical([patient.id,kind,key,raw,prior]).encode())
  self.store._db.execute('INSERT INTO t19b_journal VALUES(?,?,?,?,?,?,?)',(seq,patient.id,kind,key,raw,prior,digest));self._anchor()

 def upload(self,patient,body):
  self.verify();require(type(body) is dict and set(body)=={'filename','content_base64'})
  filename=body['filename'];encoded=body['content_base64'];require(type(filename) is str and len(filename)<=128 and type(encoded) is str)
  raw=base64.b64decode(encoded,validate=True);require(0<len(raw)<=MAX_RAW)
  suffix=filename.lower().rsplit('.',1)[-1]
  if suffix=='txt':
   value=raw.decode('utf8');pages=[page_record(1,value,None,method='utf8-text')]
   extraction={'kind':'text','sha256':sha(raw),'page_count':1,'pages':pages,**summary(pages)}
  elif suffix in {'html','htm','rtf'}:
   from .safe_clinical_text import extract_safe_clinical_text
   extraction=extract_safe_clinical_text(raw,'rtf' if suffix=='rtf' else 'html')
  else:raise PolicyError()
  envelope=SourceEnvelope.from_extraction(raw,extraction,self.store.source,patient=patient,synthetic_only=True)
  # Persist every original and representation, even if incomplete/conflicting.
  manifest=envelope.manifest()
  for _,data in envelope._blobs:self._blob(patient,data)
  existing=self.store._db.execute("SELECT payload FROM t19b_journal WHERE partition=? AND kind='document' AND key=?",(patient.id,envelope.id)).fetchone()
  record={'manifest':manifest,'extraction':{k:extraction[k] for k in ['text_review_allowed','requires_representation_review','extraction_complete','source_document_complete']},
   'selected_representations':[next(r['id'] for r in manifest['representations'] if r['page']==p['number'] and r['method']==p['method']) for p in extraction['pages']],
   'binding':'authorized-uploader-claim; not clinical identity verification'}
  if existing:require(json.loads(self._read_blob(patient,existing[0]))==record)
  else:self._append(patient,'document',envelope.id,record)
  return {'document_id':envelope.id,'original_sha256':sha(raw),'completeness':manifest['completeness'],'clinical_use_authorized':False}

 def evidence(self,patient,q):
  self.verify();key=q.get('document_id');record=self._latest(patient,'document',key);manifest=record['manifest']
  require(manifest['patient']==patient.id and manifest['source']==self.store.source.descriptor())
  if 'blob_sha256' not in q:return {'document_id':key,**record,'clinical_use_authorized':False}
  blob=q['blob_sha256'];require(blob in {manifest['original']['sha256'],*(r['blob_sha256'] for r in manifest['representations'])})
  raw=self._read_blob(patient,blob);offset=int(q.get('offset',0));limit=int(q.get('limit',48000))
  require(0<=offset<=len(raw) and 1<=limit<=65536);end=min(offset+limit,len(raw))
  return {'document_id':key,'blob_sha256':blob,'offset':offset,'total_bytes':len(raw),'next_offset':None if end==len(raw) else end,'data':base64.b64encode(raw[offset:end]).decode(),'clinical_use_authorized':False}

 def context(self,patient,q):
  self.verify();record=self._latest(patient,'document',q.get('document_id'));extraction=record['extraction'];require_reviewable(extraction)
  manifest=record['manifest'];require(manifest['patient']==patient.id and manifest['source']==self.store.source.descriptor())
  # Reconstruct source views from immutable blobs rather than any caller summary.
  for rep in manifest['representations']:self._read_blob(patient,rep['blob_sha256'])
  return {'document_id':q.get('document_id'),'source':manifest['source'],'patient_identity':patient.id,'original_sha256':manifest['original']['sha256'],
    'representations':manifest['representations'],'text':'\n'.join(self._read_blob(patient,next(r['blob_sha256'] for r in manifest['representations'] if r['id']==key)).decode('utf8') for key in record['selected_representations']),'completeness':manifest['completeness'],'binding':record['binding'],
    'inference_executed':False,'clinical_use_authorized':False,'authorizes_closure':False}

 def ingest(self,patient,body):
  self.verify();require(type(body) is dict and set(body)=={'bundle','expected_head','as_of'})
  if self.store._db.execute("SELECT 1 FROM sqlite_master WHERE name='t17_heads'").fetchone():
   require(self.store._db.execute('SELECT 1 FROM t17_heads WHERE patient=?',(patient.local_id,)).fetchone() is None)
  from .fhir_ingest import resolved_resources
  from .research_pipeline import _references
  bundle=body['bundle'];require(type(bundle) is dict and bundle.get('resourceType')=='Bundle')
  resources=resolved_resources(bundle,source_identity=self.store.source)
  require(0<len(resources)<=100 and any(r.get('resourceType')=='Patient' and r.get('id')==patient.local_id for r in resources))
  types={'Patient','DiagnosticReport','DocumentReference','Observation','Procedure','ServiceRequest','Encounter','Condition','ImagingStudy','CarePlan','Specimen','BodyStructure','EpisodeOfCare','PractitionerRole','Practitioner','Organization'}
  references={ref.split('/_history/')[0] for r in resources if owner(r)=='Patient/'+patient.local_id for ref in _references(r)}
  actors={'PractitionerRole','Practitioner','Organization'}
  for r in resources:
   require(r.get('resourceType') in types)
   require(r.get('id')==patient.local_id if r['resourceType']=='Patient' else (r['resourceType']+'/'+r['id'] in references and owner(r) is None) if r['resourceType'] in actors else owner(r)=='Patient/'+patient.local_id)
   require(all(not ref.startswith('Patient/') or ref.split('/_history/')[0]=='Patient/'+patient.local_id for ref in _references(r)))
  expected=body['expected_head'];require(expected is None or type(expected) is str and len(expected)<=512)
  require(self.store.head(patient.local_id)==expected)
  when=datetime.fromisoformat(body['as_of'].replace('Z','+00:00'))
  packet=analyse_snapshot(bundle,self.store.source,patient.local_id,as_of=when,source_complete=False,extraction_profile=self.extraction_profile)
  sid=self.store.ingest(packet,expected_head=expected)
  return {'snapshot_id':sid,'source_acquisition_complete':False,'clinical_use_authorized':False,'authorizes_closure':False}

 def analytics(self,patient):
  from .source_lifecycle import LifecycleWorklist
  self.verify();adapter=LifecycleWorklist(self.store);counts={};items=[];cursor=None
  while True:
   page=adapter.summary(patient.local_id,cursor=cursor,limit=100);items+=page['items'];cursor=page['next_cursor']
   require(len(items)<=1000)
   if cursor is None:break
  for row in items:counts[row['coverage_status']]=counts.get(row['coverage_status'],0)+1
  return {'patient_identity':patient.id,'source_namespace':self.store.source.key,'instance_count':len(items),'coverage_counts':counts,'clinical_use_authorized':False}

 def job(self,patient,principal,operation,body,q):
  self.verify()
  if operation=='job-enqueue':
   require(type(body) is dict and set(body)=={'kind','payload'} and body['kind'] in {'document','fhir'} and type(body['payload']) is dict)
   fields={'document':{'filename','content_base64'},'fhir':{'bundle','expected_head','as_of'}}
   require(set(body['payload'])==fields[body['kind']])
   state,root=self.policy._state();raw=canonical(body).encode();require(len(raw)<=MAX_RAW*2)
   row={'owner':principal.subject.id,'credential':principal.credential_digest,'policy_root':root,'payload':self._blob(patient,raw),'kind':body['kind'],'state':'queued','version':0,'result':None}
   key=sha(canonical([patient.id,row]).encode())
   old=self.store._db.execute("SELECT 1 FROM t19b_journal WHERE partition=? AND kind='job' AND key=?",(patient.id,key)).fetchone()
   if not old:self._append(patient,'job',key,row)
   row=self._latest(patient,'job',key)
  else:
   if operation=='job-status':key=q.get('job_id')
   else:require(type(body) is dict and set(body)=={'job_id','expected_version'});key=body['job_id']
   row=self._latest(patient,'job',key)
   require(row['owner']==principal.subject.id and row['credential']==principal.credential_digest)
   if operation!='job-status':
    require(type(body['expected_version']) is int and body['expected_version']==row['version'] and row['state']=='queued')
    if operation=='job-cancel':row['state']='cancelled'
    else:
     require(self.policy._state()[1]==row['policy_root'])
     request=json.loads(self._read_blob(patient,row['payload']))
     try:
      with self.store._legacy.atomic():
       row['result']=self.upload(patient,request['payload']) if row['kind']=='document' else self.ingest(patient,request['payload'])
      row['state']='completed'
     except Exception:
      self.verify()  # Corrupt authority/journal is unavailable, not a job outcome.
      row['state']='failed';row['result']={'error':'processing_unavailable'}
    row['version']+=1;self._append(patient,'job',key,row)
  return {'job_id':key,'state':row['state'],'version':row['version'],'result':row['result'],'clinical_use_authorized':False}
