"""Pre-inference public-development harness/scorer counterexamples only."""
from pathlib import Path
import sys,json
from copy import deepcopy
from unittest.mock import patch
Q=Path(__file__).resolve().parent;sys.path.insert(0,str(Q))
import experiment as ex
import score
from src.clinloop_engine.span_selection import build_manifest

def dev():return ex.load('development')
def test_fixed_all_case_plan_and_closed_source_requests():
 development=dev();fake=[]
 for i in range(12):
  c=deepcopy(development[i%len(development)]);c['id']=f'FAKE{i}';fake.append(c)
 with patch.object(ex,'load',side_effect=lambda split:development if split=='development' else fake):cells,plans=ex.prepare()
 assert len(cells)==26 and len([c for c in cells if c['arm']=='baseline'])==12
 assert len({c['case_id'] for c in cells if c['split']=='evaluation'})==12
 assert ex.MODEL=='medgemma2:26b'
 for c in cells:
  if 'request' in c:
   assert isinstance(c['request']['payload']['format'],dict)
   assert c['request']['payload']['options']['num_ctx']==8192

def record(c):
 r=ex.refs.revision(c);m=build_manifest(r);s=m['spans'][0]['id']
 return dict(id='mocked-public',arm='candidate',kind='chunk',chunk_id='unavailable',status='semantic_rejected',schema_valid=True,semantic_verified=False,actual_inference=False,
   parsed={'items':[{'action_span_id':s,'target_span_ids':[s],'action':'core_needle_biopsy'}],'abstain':False})

def test_raw_semantic_rejection_stays_fp_and_failed_llm_cannot_remove_rules():
 c=dev()[0];data,meta,graph=score.case_arms(c,[record(c)],None)
 assert len(data['llm-only']['instances'])==1 and data['llm-only']['status']=='accepted'
 assert data['hybrid']==data['rules-only'] and data['rules-only']['instances']
 assert meta['rules_complete'] and not meta['combined_inference_complete']
 assert meta['model_coverage_fraction']==0 and meta['incremental_instances']==0

def test_optional_graph_error_cannot_erase_valid_deterministic_results():
 c=dev()[0]
 with patch.object(score.old,'graph',side_effect=ValueError('mocked public graph failure')):
  data,meta,graph=score.case_arms(c,[record(c)],None)
 assert data['hybrid']==data['rules-only'] and data['rules-only']['instances']
 assert graph is None and meta['graph_verified'] is False

def test_rule_primary_enrichment_has_exact_original_evidence():
 c=dev()[0];data,meta,graph=score.case_arms(c,[],None)
 assert data['rules-only']['instances'][0]['episode']=='Encounter/adq'
 assert data['baseline-rules']['instances'][0]['episode'] is None
 assert data['hybrid']==data['rules-only'] and meta['source_document_complete']=='unknown'
