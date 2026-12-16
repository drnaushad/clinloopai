"""Independent owned-session lifetime and privacy checks; synthetic markers only."""
import json
import multiprocessing
from tests.test_t16_independent_long_document import make
from src.clinloop_engine.long_document import process_document


def test_one_worker_per_document_never_reused_across_documents_and_always_reaped(tmp_path):
    marker=tmp_path/'synthetic-worker-calls.jsonl'
    def runner(chunk):
        import os,json
        with marker.open('a') as handle:handle.write(json.dumps({'pid':os.getpid(),'source':chunk['text'][0]})+'\n')
        return {'done':True,'done_reason':'stop','items':[],'abstain':False}
    outputs=[]
    for tag in ('A','B'):
        env,rev=make((tag+' archive.\n')*800)
        outputs.append(process_document(env,rev,runner=runner).to_dict())
    assert all(o['status']=='complete' for o in outputs)
    rows=[json.loads(line) for line in marker.read_text().splitlines()]
    groups={tag:{x['pid'] for x in rows if x['source']==tag} for tag in ('A','B')}
    assert all(len(pids)==1 for pids in groups.values())
    assert groups['A'].isdisjoint(groups['B'])
    for tag,out in zip(('A','B'),outputs):assert sum(x['source']==tag for x in rows)==len(out['chunk_receipts'])>1
    live={child.pid for child in multiprocessing.active_children()}
    assert not live.intersection(groups['A']|groups['B'])


def test_identifier_preflight_never_starts_runner_on_any_chunk(tmp_path):
    marker=tmp_path/'synthetic-runner-must-not-execute'
    def runner(chunk):
        marker.write_text('SYNTHETIC forbidden execution')
        return {'done':True,'done_reason':'stop','items':[],'abstain':False}
    text='SYNTHETIC archive.\n'*600+'Patient: Synthetic Person\nLeft breast mass A 11 mm.'
    env,rev=make(text);cache={};result=process_document(env,rev,runner=runner,cache=cache).to_dict()
    assert result['status']=='abstained' and not marker.exists() and not cache
    assert result['inference']['calls']==0 and result['processed_coverage']['rate']==0
    assert all(c['status']=='abstained' and c['attempts']==0 for c in result['chunk_receipts'])
    assert result['extraction']['original_text']==text and result['authorizes_closure'] is False
