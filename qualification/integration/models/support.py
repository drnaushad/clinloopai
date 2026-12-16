"""Offline serialization/schema/scoring adapters; evaluation inputs loaded lazily."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[3];Q=Path(__file__).resolve().parent;REF=Q.parent/'reference'
sys.path.insert(0,str(R))
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.span_selection import build_manifest,ACTIONS
from src.clinloop_engine.model_json import strict_object

def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def cases(kind):
 assert kind in {'development','evaluation'}
 rows=json.loads((REF/('development-cases.json' if kind=='development' else 'reference-packet-independent.json')).read_text())['cases']
 return [c for c in rows if c['split']==kind]
def source(c):return SourceIdentity(*c['source'],())
def revision(c):
 d=c['documents'][0];p=PatientIdentity(source(c),c['patient'])
 return DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/'+d['local_id'])),d['version'],d['text'],d['text_status'])
def item(c,id,label,episode,action,deadline=None):
 rev=revision(c)
 return dict(id=id,rule='continuous-documentary-instance',source=rev.patient.namespace,patient=rev.patient.local_id,finding=rev.id+':authored-label:'+label if label is not None else None,action=action,episode=episode,milestone='sampling_performed',grounded=True,coverage='unresolved',closed=False,deadline=deadline,workflow=None)
def parsed_schema(rev,raw):
 """Exactly the generation JSON schema, without semantic filtering or tuning."""
 out=strict_object(raw);m=build_manifest(rev);ids={s['id'] for s in m['spans']}
 assert type(out) is dict and set(out)=={'items','abstain'} and type(out['items']) is list and len(out['items'])<=30 and type(out['abstain']) is bool
 for x in out['items']:
  assert type(x) is dict and set(x)=={'action_span_id','target_span_ids','action'}
  assert type(x['action_span_id']) is str and x['action_span_id'] in ids and type(x['action']) is str and x['action'] in ACTIONS
  assert type(x['target_span_ids']) is list and len(x['target_span_ids'])<=200 and all(type(t) is str and t in ids for t in x['target_span_ids'])
 return out
