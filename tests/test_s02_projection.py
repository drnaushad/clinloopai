"""Hand-computable output projection controls, no inference/reference-driven repair."""
import importlib.util
from pathlib import Path
import json

def api():
 spec=importlib.util.spec_from_file_location('s02_projection',Path(__file__).resolve().parents[1]/'qualification/s02/evaluate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def test_exact_documentary_anchor_never_becomes_strict_target_episode():
 m=api();doc={'id':'d','source':'s','patient':'p','text':'소견 🩺. Recommend MRI.'};a=doc['text'].index('Recommend');item={'start':a,'end':len(doc['text'])-1,'quote':'Recommend MRI','action':'mri'}
 common=m.prediction(doc,[item],'accepted','documentary');strict=m.prediction(doc,[item],'accepted','strict')
 assert common['instances'][0]['finding']=='document-action:d:'+str(doc['text'].index('MRI'))
 assert strict['instances'][0]['finding'] is None and strict['instances'][0]['episode'] is None
 assert common['evidence']==strict['evidence'] and strict['instances'][0]['closed'] is False

def test_failed_hybrid_preserves_rules_payload_without_complete_claim():
 m=api();doc={'id':'d','source':'s','patient':'p','text':'Recommend MRI'};item={'start':0,'end':13,'quote':'Recommend MRI','action':'mri'}
 out=m.prediction(doc,[item],'failed','documentary');assert out['status']=='failed' and len(out['instances'])==1

def test_invalid_evidence_not_repaired_or_grounded():
 m=api();doc={'id':'d','source':'s','patient':'p','text':'Recommend MRI'};out=m.prediction(doc,[{'start':0,'end':12,'quote':'Recommend MRI','action':'mri'}],'accepted','documentary')
 assert out['instances'][0]['grounded'] is False and out['evidence']=={}

def test_source_denominators_include_repeated_and_multiple_targets():
 root=Path(__file__).resolve().parents[1]/'qualification/s02/references'
 doc=json.loads((root/'documentary-packet.json').read_text());strict=json.loads((root/'strict-packet.json').read_text())
 counts=lambda p:{c['id']:len(c['reference']['instances']) for c in p['cases']}
 assert counts(doc)['eval-repeated']==2 and counts(strict)['eval-repeated']==2
 assert counts(doc)['eval-multitarget']==1 and counts(strict)['eval-multitarget']==2
 assert sum(v for k,v in counts(doc).items() if k.startswith('eval-'))==5
 assert sum(v for k,v in counts(strict).items() if k.startswith('eval-'))==6
