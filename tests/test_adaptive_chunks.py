"""Public synthetic byte/Unicode coverage regressions frozen before implementation."""
from dataclasses import replace
import importlib,json,hashlib
import pytest
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.document_sources import page_record,summary

def make(text):
 p=PatientIdentity(SourceIdentity('synthetic-adaptive','chunks'),'demo')
 r=DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/demo')),'v1',text)
 raw=text.encode();pages=[page_record(1,text,None,method='utf8-text')]
 env=SourceEnvelope.from_extraction(raw,{'kind':'text','text':text,'pages':pages,'page_count':1,'sha256':hashlib.sha256(raw).hexdigest(),**summary(pages)},p.source,synthetic_only=True,patient=p)
 return env,r

def api():return importlib.import_module('src.clinloop_engine.adaptive_chunks')

def test_complete_long_unicode_source_no_truncation():
 text='검사 원문을 보존합니다.\n'*180+'Left breast mass Q 9 mm.\nCore needle biopsy of mass Q is recommended; Encounter/demo.'
 env,r=make(text);p=api().plan_requests(env,r,'medgemma2:26b')
 assert p['coverage']['complete'] and p['coverage']['total_codepoints']==len(text)
 assert len(p['requests'])>1 and p['revision_id']==r.id
 previous=0
 for row in p['requests']:
  assert row['start']==previous;previous=row['end']
  assert row['original_window']==text[row['start']:row['end']]
  if row['status']=='planned':
   assert row['input_byte_bound']<=8192
   assert row['payload']['options']['num_ctx']==8192
 assert previous==len(text) and p['authorizes_closure'] is False

def test_chunk_manifest_or_window_tampering_rejected():
 env,r=make('Left breast mass Q 9 mm. Core needle biopsy of mass Q is recommended; Encounter/demo.')
 p=api().plan_requests(env,r,'medgemma2:26b');c=p['requests'][0]
 bad=json.loads(json.dumps(p));bad['requests'][0]['original_window']='altered'
 with pytest.raises(ValueError):api().verify_chunk(env,r,bad,c['id'],'{"items":[],"abstain":false}')
 checked=api().verify_chunk(env,r,p,c['id'],'{"items":[],"abstain":false}')
 assert checked['selection']['candidate_ids']==[]

def test_incomplete_source_and_excessive_chunk_count_fail_closed():
 env,r=make('Untrusted synthetic text.\n'*100)
 with pytest.raises(ValueError):api().plan_requests(env,replace(r,text_status='incomplete'),'medgemma2:26b')
 with pytest.raises(ValueError):api().plan_requests(env,r,'medgemma2:26b',budget_bytes=1,max_chunks=1)

def test_unsplittable_source_clause_explicit_refusal_not_truncation():
 env,r=make('원'*6000+'.')
 p=api().plan_requests(env,r,'medgemma2:26b')
 assert any(c['status']=='refused' for c in p['requests'])
 assert p['coverage']['complete'] is True
 assert p['inference_complete'] is False
 assert p['original_source_bytes']==len(r.original_text.encode())
