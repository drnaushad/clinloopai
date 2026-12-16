"""Development-only network-free qualification harness checks."""
from pathlib import Path
import sys,json,tempfile
from copy import deepcopy
from unittest.mock import patch
import pytest
Q=Path(__file__).resolve().parent;sys.path.insert(0,str(Q))
import support,inference,evaluate
from bounded_process import execute
from src.clinloop_engine.span_selection import build_manifest
from src.validation.instance_accuracy import evaluate as score_instances

def dev():return support.cases('development')
def test_paired_format_changes_only_format_and_16_fixed_plan():
 d=dev();evaluation=[]
 for i in range(12):
  c=deepcopy(d[0 if i<6 else 2]);c['id']=f'FAKE-E{i:02d}';c['split']='evaluation';evaluation.append(c)
 with patch.object(inference,'cases',side_effect=lambda split:d if split=='development' else evaluation):cells=inference.prepare_cells()
 assert len(cells)==16 and len([x for x in cells if x['purpose']=='primary'])==12 and len([x for x in cells if x['repeat']])==2
 for model in inference.MODELS:
  a,b=[x for x in cells if x['model']==model and x['split']=='development'];payload=dict(a['request']['payload']);payload['format']=b['request']['payload']['format'];assert payload==b['request']['payload']
 assert all(len([x for x in cells if x['model']==m])==16 for m in inference.MODELS)
def test_budget_refusal_retained_without_truncation():
 d=dev();long=deepcopy(d[0]);long['documents'][0]['text']+='\nSource bytes preserved.'*1000
 fake=[]
 for i in range(12):c=deepcopy(long);c['id']=f'FAKE-L{i}';c['language']='en' if i<6 else 'ko';fake.append(c)
 with patch.object(inference,'cases',side_effect=lambda split:d if split=='development' else fake):cells=inference.prepare_cells()
 assert len(cells)==16 and all(c.get('preflight_refused') and 'request' not in c for c in cells if c['split']=='evaluation')
 assert long['documents'][0]['text'].endswith('Source bytes preserved.')
def test_raw_schema_valid_unsupported_proposal_remains_false_positive():
 c=dev()[0];rev=support.revision(c);manifest=build_manifest(rev)
 # Using a finding as an action satisfies the serialization grammar but is
 # unsupported semantically. Keep it in raw output even on semantic failure.
 first=manifest['spans'][0]['id'];parsed={'items':[{'action_span_id':first,'target_span_ids':[first],'action':'core_needle_biopsy'}],'abstain':False}
 assert support.parsed_schema(rev,json.dumps(parsed))==parsed
 record={'status':'semantic_rejected','schema_valid':True,'semantic_verified':False,'parsed':parsed}
 arms,meta,graph=evaluate.build_case_arms(c,record)
 assert len(arms['raw-llm-only']['instances'])==1 and arms['raw-llm-only']['status']=='accepted'
 assert arms['raw-llm-only']['instances'][0]['grounded'] is False
 reference=[{'id':c['id'],'patient_group':c['patient'],'language':c['language'],'instances':[]}]
 raw=arms['raw-llm-only'];pred={c['id']:{'status':raw['status'],'instances':raw['instances']}}
 scores=score_instances(reference,pred,eligible_case_ids=[c['id']],reference_scope='synthetic',reps=5,seed=1)
 assert scores['metrics']['fp']==1 and scores['metrics']['tp']==0
 assert arms['gated-hybrid']['status']=='review_required' and not arms['gated-hybrid']['instances']
 assert arms['rules-with-optional-verified-llm']==arms['rules-only'] and meta['optional_fallback_used'] and not meta['llm_complete'] and meta['rules_policy_complete'] and not meta['combined_inference_complete']
def test_owned_timeout_marks_server_unknown_and_stop_all(tmp_path):
 r=execute([sys.executable,'-c','import time;time.sleep(2)'],timeout=.05,stdout_path=tmp_path/'out',stderr_path=tmp_path/'err')
 assert r['timed_out'] and r['server_execution_unknown'] and r['stop_all_remaining_requests']


def test_mixed_valid_and_rejected_keeps_graph_subset_but_not_hybrid_complete():
 c=dev()[0];rev=support.revision(c);manifest=build_manifest(rev);catalog=evaluate.target.build_catalog(rev,profile='s04');candidate=catalog.candidates[0]
 ids={s['source_span_id']:s['id'] for s in manifest['spans']}
 findings={f.mention.id:f.mention.evidence.id for f in catalog._report.findings}
 valid={'action_span_id':ids[candidate.action_evidence.id],'target_span_ids':[ids[findings[f]] for f in candidate.finding_ids],'action':candidate.action}
 first=manifest['spans'][0]['id'];invalid={'action_span_id':first,'target_span_ids':[first],'action':'core_needle_biopsy'}
 parsed={'items':[valid,invalid],'abstain':False};checked=evaluate.verify_generated_selection(rev,manifest['id'],json.dumps(parsed))
 assert checked['rejections'] and checked['selection']['candidate_ids']
 record={'status':'partially_rejected','schema_valid':True,'semantic_verified':True,'parsed':parsed,'verified':checked}
 arms,meta,graph=evaluate.build_case_arms(c,record)
 assert len(arms['raw-llm-only']['instances'])==2 and graph is not None and arms['verified-graph']['instances']
 assert arms['gated-hybrid']['status']=='review_required' and not arms['gated-hybrid']['instances']
 assert not meta['llm_complete'] and not meta['combined_inference_complete'] and not meta['gated_hybrid_complete']
 assert meta['rules_policy_complete'] and meta['optional_fallback_used'] and arms['rules-with-optional-verified-llm']==arms['rules-only']


def test_input_serializer_filters_partition_before_planning(tmp_path):
 d=dev();rows=deepcopy(d);fake=deepcopy(d[0]);fake['id']='FAKE-E';fake['split']='evaluation';rows.append(fake)
 (tmp_path/'reference-packet-independent.json').write_text(json.dumps({'cases':rows}))
 with patch.object(support,'REF',tmp_path):loaded=support.cases('evaluation')
 assert [c['id'] for c in loaded]==['FAKE-E']


def test_single_installed_medgemma2_only():
 assert inference.MODELS=={'medgemma2:26b':'7c9577954411d13ae9d9f489699b5b4fd516c767277222f25a1a57445feea42e'}
