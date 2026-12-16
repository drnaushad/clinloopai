"""Actual synthetic upload→original→FHIR→S04→T07/08→T09→T18/19→reassessment."""
from copy import deepcopy
from datetime import timedelta
import base64,hashlib
from fastapi.testclient import TestClient
from test_t19b_independent import env,permit,endpoint,auth,upload_body,t18
from src.clinloop_engine.authorized_api import create_app,AuthorizationBoundary
from src.clinloop_engine.source_lifecycle import reconcile_sources,verify_lifecycle_integrity

TEXT='Left breast mass A 12 mm, BodyStructure/A. Left breast mass B 8 mm, BodyStructure/B. Biopsy of mass A recommended, Encounter/e. Biopsy of mass B recommended, Encounter/e.'
PREFIX='urn:clinloop:research:t07:'
def ref(s):return {'reference':s}
def ext(k,v):return {'url':PREFIX+k,'valueReference':ref(v)}
def code(k,v):return {'url':PREFIX+k,'valueCode':v}
def owned(typ,id,**kw):
 key='patient' if typ=='BodyStructure' else 'subject'
 return {'resourceType':typ,'id':id,'meta':{'versionId':'v1'},key:ref('Patient/p'),**kw}

def authored_bundle():
 original=owned('DiagnosticReport','s04',status='final',issued='2026-11-01T00:00:00Z',conclusion=TEXT,encounter=ref('Encounter/e'),result=[ref('Observation/bindA'),ref('Observation/bindB')])
 rows=[{'resourceType':'Patient','id':'p','meta':{'versionId':'v1'}},original,owned('Encounter','e',status='finished')]
 for target,size in [('A',12),('B',8)]:
  quote=f'Left breast mass {target} {size} mm, BodyStructure/{target}';start=TEXT.index(quote)
  anchor={'url':PREFIX+'mention','extension':[{'url':'start','valueInteger':start},{'url':'end','valueInteger':start+len(quote)},{'url':'text-sha256','valueString':hashlib.sha256(TEXT.encode()).hexdigest()}]}
  rows += [owned('BodyStructure',target,extension=[code('laterality','left')]),owned('Observation','bind'+target,status='final',focus=[ref('BodyStructure/'+target)],derivedFrom=[ref('DiagnosticReport/s04/_history/v1')],extension=[anchor])]
 note=owned('DiagnosticReport','sampling',status='final',issued='2026-11-10T00:00:00Z',conclusion='Exact synthetic sampling witness.',encounter=ref('Encounter/e'),extension=[ext('target','BodyStructure/A'),code('action','biopsy_unspecified'),code('laterality','left')])
 proc=owned('Procedure','sampleA',status='completed',performedDateTime='2026-11-10T00:00:00Z',encounter=ref('Encounter/e'),report=[ref('DiagnosticReport/sampling/_history/v1')],extension=[ext('target','BodyStructure/A'),code('action','biopsy_unspecified'),code('laterality','left')])
 rows += [note,proc]
 return {'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in rows]}


def test_authorized_document_graph_partial_coverage_retraction_and_replay(env):
 e=env;permit(e,['ingest']);permit(e,['list','count','read','evidence','model','workflow'],who='alice',role='clinician',id='clinical-review')
 app=create_app(e['policy'],e['verifier'],extraction_profile='s04');boundary=AuthorizationBoundary(e['policy'],e['verifier'])
 with TestClient(app) as client:
  raw=TEXT.encode();body=upload_body(TEXT)
  upload=client.post(endpoint(e,'document-upload'),json=body,headers=auth(e));assert upload.status_code==200,upload.text
  doc=upload.json()['document_id'];manifest=client.get(endpoint(e,'document-evidence'),params={'document_id':doc},headers=auth(e,'alice')).json()
  original=client.get(endpoint(e,'document-evidence'),params={'document_id':doc,'blob_sha256':manifest['manifest']['original']['sha256']},headers=auth(e,'alice')).json()
  assert base64.b64decode(original['data'])==raw
  context=client.get(endpoint(e,'model-context'),params={'document_id':doc},headers=auth(e,'alice')).json();assert context['text']==TEXT and not context['inference_executed']
  body={'bundle':authored_bundle(),'expected_head':None,'as_of':t18.t09.AS_OF.isoformat()}
  initial=client.post(endpoint(e,'fhir-ingest'),json=body,headers=auth(e));assert initial.status_code==200,initial.text
  page=client.get(endpoint(e,'summary'),headers=auth(e,'alice')).json();assert len(page['items'])==2
  assert all(r['coverage_status']!='supported' for r in page['items']), 'Transport incomplete cannot support care'
  resources=[r['resource'] for r in body['bundle']['entry']]
  def sync(rows,day):return boundary.run(e['principal']('robot'),e['patient'],('ingest',),lambda:reconcile_sources(e['research'],rows,expected_heads={'p':e['research'].head('p')},as_of=t18.t09.AS_OF+timedelta(days=day),complete=True,extraction_profile='s04'))
  sync(resources,1)
  page=client.get(endpoint(e,'summary'),headers=auth(e,'alice')).json();assert len(page['items'])==2
  assert sum(r['coverage_status']=='supported' for r in page['items'])==1,page
  assert sum(r['coverage_status']!='supported' for r in page['items'])==1
  old=next(r for r in page['items'] if r['coverage_status']=='supported');oid=old['obligation_id'];sid=old['latest_snapshot_id']
  retracted=deepcopy(resources);p=next(r for r in retracted if r['resourceType']=='Procedure');p['status']='entered-in-error';p['meta']['versionId']='v2'
  sync(retracted,2)
  page=client.get(endpoint(e,'summary'),headers=auth(e,'alice')).json();assert all(r['coverage_status']!='supported' for r in page['items'])
  assert any(r.get('reopened_for_review') for r in page['items'])
  # Old witness remains retrievable only through the authorized exact historical snapshot.
  evidence=client.get(endpoint(e,'evidence'),params={'obligation_id':oid,'snapshot_id':sid,'limit':100},headers=auth(e,'alice'));assert evidence.status_code==200,evidence.text
  sync(resources,3)
  page=client.get(endpoint(e,'summary'),headers=auth(e,'alice')).json();assert all(r['coverage_status']!='supported' for r in page['items'])
  assert verify_lifecycle_integrity(e['research']) and e['research'].verify_integrity()
  denied=client.get(endpoint(e,'summary',patient='other'),headers=auth(e,'alice'));assert denied.status_code==403
  # Immediate revocation blocks cached/evidence/summary disclosure.
  t18.apply(e,{'op':'revoke','kind':'grant','id':'clinical-review'})
  assert client.get(endpoint(e,'summary'),headers=auth(e,'alice')).status_code==403
  assert client.get(endpoint(e,'document-evidence'),params={'document_id':doc},headers=auth(e,'alice')).status_code==403
