"""Independent pre-implementation T11 copied-store integration acceptance.

Synthetic only. Reader/reference freeze remains unchanged. Real T07/T08/T09/T10
paths must preserve recommendations without granting clinical authority.
"""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import importlib
import json
from pathlib import Path
import sqlite3
from unittest.mock import patch
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.research_pipeline import ResearchSnapshot
from src.clinloop_engine.research_worklist import ResearchWorklist

SOURCE=SourceIdentity('t11.synthetic','source-a')
OTHER=SourceIdentity('t11.synthetic','source-b')
AS_OF=datetime(2026,12,2,tzinfo=timezone.utc)
REF=json.loads((Path(__file__).parent/'fixtures/t11_second_reader_reference.json').read_text())

class Model:
    def __init__(self,key='M01',*,checkpoint=True):
        self.case=deepcopy(next(c for c in REF['cases'] if c['id']==key))
        self.calls=0;self.digest='a'*64
        if checkpoint:self.checkpoint_identity=lambda:{'model':'synthetic','digest':self.digest}
    def __call__(self,*_):
        self.calls+=1
        return {'text':json.dumps({'items':self.case['model_items'],'abstain':False}),'model':'synthetic','done':True,'done_reason':'stop'}

def packet(model=None,*,patient='p',version='1'):
    text=(model or Model()).case['text']
    return {'resourceType':'Bundle','type':'collection','entry':[
        {'resource':{'resourceType':'Patient','id':patient,'meta':{'versionId':'1'}}},
        {'resource':{'resourceType':'DiagnosticReport','id':'r' if patient=='p' else 'r-'+patient,'meta':{'versionId':version},
        'subject':{'reference':'Patient/'+patient},'status':'final','category':[{'text':'radiology'}],
        'issued':'2026-12-01T00:00:00Z','conclusion':text}}]}

@pytest.fixture
def api():return importlib.import_module('src.clinloop_engine.research_second_reader')

@pytest.fixture
def copied(tmp_path):
    original=tmp_path/'original.db';destination=tmp_path/'research.db'
    legacy=LoopStore(str(original),source_identity=SOURCE)
    legacy._db.close();before=original.read_bytes()
    migrate_copy(str(original),str(destination),SOURCE)
    yield original,destination,before
    assert original.read_bytes()==before

@pytest.fixture
def store(copied):
    s=ResearchInstanceStore(str(copied[1]),SOURCE)
    yield s
    s.close()

def invoke(api,store,model=None,**kw):
    model=model or Model()
    return api.run_second_reader(store,kw.pop('bundle',packet(model)),kw.pop('patient_id','p'),model,
        as_of=kw.pop('as_of',AS_OF),expected_head=kw.pop('expected_head',store.head('p')),**kw)

def snapshot_rows(out):return out['snapshot'].to_dict()['detector']['rows']

def tables(db):
    names=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    return {n:[tuple(r) for r in db.execute('SELECT * FROM '+n+' ORDER BY rowid')] for n in names}

@pytest.mark.parametrize('key,count',[('M01',2),('M02',2),('duplicate_output',1)])
def test_actual_graph_store_worklist_and_flags_preserve_instances(api,store,key,count):
    model=Model(key)
    built=api.build_snapshot(packet(model),SOURCE,'p',model,as_of=AS_OF)
    assert built['available'] is True and type(built['snapshot']) is ResearchSnapshot
    graph=built['snapshot'].to_dict()
    rows=snapshot_rows(built)
    assert len(rows)==count and len({r['obligation_id'] for r in rows})==count
    assert sorted(r['required_action'] for r in rows)==sorted(model.case['expected_actions'])
    assert graph['authorizes_closure'] is False and graph['clinical_use_authorized'] is False
    assert all(r['authorizes_closure'] is False and r['status']!='supported' for r in rows)
    assert not any(n['kind']=='ActionMention' for n in graph['graph']['nodes'])
    with patch.object(store._legacy,'add_external_resource',side_effect=AssertionError('clinical write forbidden')):
        out=invoke(api,store,model)
    assert out['available'] is True and out['silent'] is True
    assert len(out['items'])==count and len(set(out['items']))==count
    assert len(out['flags'])==count and len({r['id'] for r in out['flags']})==count
    assert all(r['resourceType']=='Observation' and r['status']=='preliminary' for r in out['flags'])
    assert len(store._legacy.second_reader_suggestions())==count
    assert len({r['id'] for r in store._legacy.second_reader_suggestions()})==count
    assert store._legacy.external_resources('p')==[]
    assert store._db.execute('SELECT COUNT(*) FROM loops').fetchone()[0]==0
    view=ResearchWorklist(store).summary('p')
    assert len(view['items'])==count
    assert sorted(r['required_action'] for r in view['items'])==sorted(model.case['expected_actions'])
    assert all(r['workflow']['state']=='new' for r in view['items'])
    assert store.verify_integrity() is True


def test_M03_exact_task_only_suppression_reaches_graph_store(api,store):
    model=Model();built=api.build_snapshot(packet(model),SOURCE,'p',model,as_of=AS_OF)
    task=built['items'][0]['obligation'];kept=built['items'][1]['obligation']
    filtered=api.build_snapshot(packet(model),SOURCE,'p',model,as_of=AS_OF,tracked=(task,))
    assert [r['obligation_id'] for r in snapshot_rows(filtered)]==[kept.id]
    for tracked in ({'R003'},{'imaging_followup'}):
        result=api.build_snapshot(packet(model),SOURCE,'p',model,as_of=AS_OF,tracked=tracked)
        assert len(snapshot_rows(result))==2
    out=invoke(api,store,model,tracked=(task,))
    assert out['items']==[kept.id] and len(out['flags'])==1
    assert len(store._legacy.second_reader_suggestions())==1


def test_verified_cache_replay_does_not_republish(api,store):
    model=Model();first=invoke(api,store,model)
    calls=model.calls;history=deepcopy(store.history('p'));before=tables(store._db)
    second=invoke(api,store,model)
    assert second['cache_reused'] is True and model.calls==calls
    for key in ('items','flags','snapshot_id'):assert second[key]==first[key]
    assert store.history('p')==history
    assert tables(store._db)==before


def test_unknown_checkpoint_never_reuses_cache(api,store):
    model=Model(checkpoint=False);invoke(api,store,model)
    calls=model.calls;out=invoke(api,store,model)
    assert out['cache_reused'] is False and model.calls>calls


def test_checkpoint_and_full_input_context_invalidate_cache(api,store):
    model=Model();invoke(api,store,model);calls=model.calls
    model.digest='b'*64
    out=invoke(api,store,model)
    assert out['cache_reused'] is False and model.calls>calls
    calls=model.calls
    data=packet(model,version='2');data['entry'][1]['resource']['code']={'text':'changed source metadata'}
    out=invoke(api,store,model,bundle=data,as_of=AS_OF+timedelta(seconds=1))
    assert out['cache_reused'] is False and model.calls>calls


def test_amendment_survives_restart_without_losing_prior_suggestions(api,copied):
    s=ResearchInstanceStore(str(copied[1]),SOURCE)
    try:
        first=invoke(api,s);old=deepcopy(s._legacy.second_reader_suggestions())
        second=invoke(api,s,bundle=packet(version='2'),as_of=AS_OF+timedelta(days=1))
        assert set(first['items']).isdisjoint(second['items'])
        assert len(s._legacy.second_reader_suggestions())==4
        assert s.load('p',first['snapshot_id'])['authorizes_closure'] is False
    finally:s.close()
    restarted=ResearchInstanceStore(str(copied[1]),SOURCE)
    try:
        assert len(restarted.history('p'))==2
        suggestions=restarted._legacy.second_reader_suggestions()
        assert all(row in suggestions for row in old)
        assert restarted.verify_integrity() is True
    finally:restarted.close()


def test_patient_partition_and_source_binding(api,store,copied):
    first=invoke(api,store)
    second=invoke(api,store,bundle=packet(patient='q'),patient_id='q',expected_head=None)
    assert set(first['items']).isdisjoint(second['items'])
    assert store.load('p')['patient_id']=='p' and store.load('q')['patient_id']=='q'
    with pytest.raises(ValueError):ResearchInstanceStore(str(copied[1]),OTHER)
    assert store.verify_integrity() is True


def test_outer_rollback_removes_all_t11_effects(api,store):
    before=tables(store._db)
    with pytest.raises(RuntimeError):
        with store._legacy.atomic():
            out=invoke(api,store)
            assert out['available'] is True
            raise RuntimeError('forced synthetic outer rollback')
    assert tables(store._db)==before
    assert store.head('p') is None


def test_partial_or_abstained_read_is_not_clean_cache_completion(api,store):
    model=Model('wrong_modality');out=invoke(api,store,model)
    assert out['items']==[] and out['flags']==[]
    assert not store._db.execute("SELECT 1 FROM second_reads WHERE status='read'").fetchone()
    calls=model.calls;again=invoke(api,store,model)
    assert again['cache_reused'] is False and model.calls>calls
    assert store._legacy.external_resources('p')==[]


def test_cross_patient_report_is_rejected_before_model_call(api,store):
    model=Model();data=packet(model)
    data['entry'][1]['resource']['subject']['reference']='Patient/q'
    out=invoke(api,store,model,bundle=data)
    assert out['available'] is False and out['items']==[] and model.calls==0
    assert store.head('p') is None
