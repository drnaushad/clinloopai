"""Synthetic supplementary lifecycle, resource and cache challenges."""
import copy,json,time
import pytest
from tests.test_t16_independent_long_document import make
from src.clinloop_engine.long_document import process_document,plan_document
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.clinical_identity import DocumentRevision

class Empty:
    def checkpoint_identity(self):return {'model':'synthetic-mock','digest':'a'*64}
    def __call__(self,chunk):return {'done':True,'done_reason':'stop','items':[],'abstain':False}


def test_idempotent_cache_replay_and_payload_tampering_fail_closed():
    env,rev=make(('SYNTHETIC source.\n'*600)+'Left breast mass A 8 mm. Biopsy of mass A is recommended.')
    cache={};a=process_document(env,rev,runner=Empty(),cache=cache).to_dict();assert a['status']=='complete' and cache
    b=process_document(env,rev,runner=Empty(),cache=cache).to_dict();assert b['status']=='complete' and b['inference']['calls']==0
    assert a['result_id']==b['result_id']
    assert all(r['cache_hit'] for r in b['chunk_receipts'])
    before=copy.deepcopy(cache);key=next(iter(cache));cache[key]['payload']='{}'
    out=process_document(env,rev,runner=Empty(),cache=cache).to_dict();assert out['status']!='complete'
    assert any(r['status']=='failed' for r in out['chunk_receipts']);assert before[key]!=cache[key]


def test_rehashed_cache_cannot_cross_chunk_identity():
    from src.clinloop_engine.source_envelope import sha
    env,rev=make('SYNTHETIC source.\n'*600);cache={};process_document(env,rev,runner=Empty(),cache=cache)
    key=next(iter(cache));bound=json.loads(cache[key]['payload']);bound['cache_key']='wrong';raw=json.dumps(bound)
    cache[key]={'payload':raw,'sha256':sha(raw.encode())}
    assert process_document(env,rev,runner=Empty(),cache=cache).to_dict()['status']!='complete'


def test_partial_failure_and_bounded_real_timeout_leave_exhaustive_receipts():
    env,rev=make('SYNTHETIC source.\n'*600)
    def runner(chunk):
        if chunk['start']==0:time.sleep(1)
        return Empty()(chunk)
    start=time.monotonic();result=process_document(env,rev,runner=runner,timeout_seconds=.02,max_retries=1).to_dict()
    assert time.monotonic()-start<2
    assert result['status']=='incomplete' and 0<result['processed_coverage']['rate']<1
    assert result['chunk_receipts'][0]['attempts']==2 and len(result['chunk_receipts'])==len(plan_document(env,rev).to_dict()['chunks'])


@pytest.mark.parametrize('kwargs',[{'max_retries':True},{'max_retries':2},{'timeout_seconds':True},{'timeout_seconds':float('nan')}])
def test_lifecycle_resource_parameters_are_strict(kwargs):
    env,rev=make('SYNTHETIC text.')
    with pytest.raises(ValueError):process_document(env,rev,**kwargs)


def test_other_revision_plan_is_rejected_and_restart_replays_same_plan():
    env,rev=make('SYNTHETIC text.');p=plan_document(env,rev)
    assert p.id==plan_document(env,rev).id
    other=DocumentRevision(rev.document,'2',rev.original_text)
    with pytest.raises(ValueError):process_document(env,other,plan=p)


def test_tiny_chunk_amplification_is_refused_without_truncation():
    env,rev=make('SYNTHETIC '*500)
    with pytest.raises(ValueError):plan_document(env,rev,budget_bytes=1)


def test_forged_completeness_cannot_hide_page_gap():
    env,rev=make('Page 1 of 2\nSYNTHETIC text.');m=env.manifest()
    m['completeness'].update(text_review_allowed=True,requires_representation_review=False,source_document_complete='unknown')
    forged=SourceEnvelope._make(m,dict(env._blobs))
    with pytest.raises(ValueError):plan_document(forged,rev)


def test_model_proposals_retain_actual_global_revision_and_do_not_replace_rules():
    text='Left breast mass A 8 mm.\n'+('SYNTHETIC history.\n'*500)+'Biopsy of mass A is recommended.'
    env,rev=make(text);quote='Biopsy of mass A is recommended.'
    def runner(chunk):
        at=chunk['text'].find(quote)
        return {'done':True,'done_reason':'stop','abstain':False,'items':[] if at<0 else [{'start':at,'end':at+len(quote),'quote':quote,'action':'biopsy','category':'biopsy_or_workup'}]}
    result=process_document(env,rev,runner=runner);p=result.to_dict()['second_reader_proposals'][0]
    assert p['revision_id']==rev.id and p['start']==text.index(quote)
    assert result.second_reader_instances[0].recommendation.revision==rev
    assert result.second_reader_instances[0].rule_id=='R058' and result.second_reader_instances[0].milestone=='review_requested'
    assert result.extraction.obligations[0].rule_id=='R018'


def test_identifier_preflight_blocks_runner_before_any_source_is_sent(tmp_path):
    env,rev=make('Patient: Synthetic Fictional Name\nLeft breast mass A 8 mm.')
    marker=tmp_path/'synthetic-runner-was-called'
    def runner(chunk):
        marker.write_text('SYNTHETIC')
        return Empty()(chunk)
    result=process_document(env,rev,runner=runner).to_dict()
    assert not marker.exists()
    assert result['status']=='abstained' and result['inference']['calls']==0
    assert result['processed_coverage']['rate']==0 and result['extraction']['original_text']==rev.original_text
