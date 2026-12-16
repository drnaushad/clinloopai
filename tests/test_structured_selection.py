"""Synthetic research-only structured generation contract."""
import json
import pytest
from src.clinloop_engine.structured_selection import selection_request,verify_generated_selection
from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.span_selection import build_manifest

def revision(text='Left breast mass A 8 mm. Core biopsy of mass A recommended; Encounter/e.'):
 p=PatientIdentity(SourceIdentity('synthetic-structured','offline'),'p')
 return DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/r')),'1',text)

def test_constrained_schema_revision_ids_and_original_are_exact():
 r=revision();m=build_manifest(r);req=selection_request(r,'synthetic-model')
 assert req['manifest_id']==m['id'] and req['payload']['format']['additionalProperties'] is False
 assert req['payload']['format']['required']==['items','abstain']
 ids=[s['id'] for s in m['spans']]
 assert req['payload']['format']['properties']['items']['items']['properties']['action_span_id']['enum']==ids
 assert json.loads(req['payload']['prompt'])['original_text']==r.original_text
 assert 'candidate_ids' not in req['payload']['prompt']
 assert req['clinical_use_authorized'] is False

def test_plain_format_ablation_keeps_identical_prompt_and_parameters():
 r=revision();a=selection_request(r,'m');b=selection_request(r,'m',structured=False)
 x=dict(a['payload']);x['format']='json';assert x==b['payload']

@pytest.mark.parametrize('raw',['{"items":[],"abstain":false,"extra":1}','{"items":[],"items":[],"abstain":false}','{"items":[],"abstain":1}','{"items":[],"abstain":true} prose'])
def test_structured_format_never_substitutes_for_strict_verification(raw):
 r=revision()
 with pytest.raises(ValueError):verify_generated_selection(r,build_manifest(r)['id'],raw)

def test_explicit_abstention_stays_review_only():
 r=revision();v=verify_generated_selection(r,build_manifest(r)['id'],'{"items":[],"abstain":true}')
 assert v['selection']=={'candidate_ids':[],'abstain':True} and not v['authorizes_closure']

def test_budget_failure_never_truncates_source():
 r=revision('Left breast mass A 8 mm.\n'+('Source evidence preserved.\n'*400))
 with pytest.raises(ValueError):selection_request(r,'m',context_tokens=1024)
 assert r.original_text.endswith('Source evidence preserved.\n')
