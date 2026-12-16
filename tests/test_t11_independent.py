"""Frozen independent synthetic T11 acceptance, authored before implementation."""
from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.clinical_identity import EvidenceSpan
from src.clinloop_engine.obligation_instances import ObligationInstance, TargetGroup

REFERENCE=Path(__file__).parent/'fixtures/t11_second_reader_reference.json'
FROZEN_SHA='16fc55bd7ceeda30d553ddb09da21b04c591c51f8fdf82cba546906daf473b70'
REF=json.loads(REFERENCE.read_text())
SOURCE=SourceIdentity('t11.synthetic','source-a')
OTHER=SourceIdentity('t11.synthetic','source-b')

class Model:
    def __init__(self,items=(),*,raw=None,abstain=False,**transport):
        self.payload=raw if raw is not None else json.dumps({'items':list(items),'abstain':abstain})
        self.transport=transport;self.calls=[]
    def __call__(self,prompt,system):
        self.calls.append((prompt,system))
        return {'text':self.payload,'model':'synthetic','done':True,'done_reason':'stop',**self.transport}

@pytest.fixture
def api():
    return importlib.import_module('src.clinloop_engine.research_second_reader')

def run(api,text,model,**kw):
    return api.read_instances(text,model,source=kw.pop('source',SOURCE),patient_id=kw.pop('patient_id','p'),report_id=kw.pop('report_id','r'),version=kw.pop('version','1'),**kw)

def case(key):return deepcopy(next(c for c in REF['cases'] if c['id']==key))
def positive(api,key='M01',**kw):
    c=case(key);return run(api,c['text'],Model(c['model_items']),**kw)


def test_reference_frozen():
    assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest()==FROZEN_SHA
    assert REF['clinical_use_authorized'] is False

@pytest.mark.parametrize('key',[c['id'] for c in REF['cases']])
def test_independent_source_cases(api,key):
    c=case(key);out=run(api,c['text'],Model(c['model_items']))
    assert out['available'] is True
    assert sorted(i['action'] for i in out['items'])==sorted(c['expected_actions'])
    assert out['human_review_required'] is True
    assert len({i['obligation'].id for i in out['items']})==len(out['items'])
    if not c['expected_actions']:
        assert out['abstentions']
    for i in out['items']:
        assert type(i['evidence']) is EvidenceSpan
        assert type(i['obligation']) is ObligationInstance
        assert i['review_only'] is True
        o=i['obligation'];e=i['evidence']
        assert o.action==i['action']
        assert e.quote==c['text'][e.start:e.end]
        assert o.recommendation==e
        assert o.authorizes_closure is False
        assert type(o.coverage.scope) is TargetGroup
        assert o.coverage.scope.cardinality.exact is None
        assert o.coverage.scope.members==()
        assert o.coverage.scope.assignment=='unresolved'
        assert o.deadline.basis=='unresolved' and o.deadline.due_at is None
        assert o.episode.status=='unresolved' and o.episode.references==()


def test_identity_partitioning_and_determinism(api):
    base=positive(api);ids=lambda r:{i['obligation'].id for i in r['items']}
    assert ids(base)==ids(positive(api))
    for override in ({'source':OTHER},{'patient_id':'q'},{'report_id':'s'},{'version':'2'}):
        assert ids(base).isdisjoint(ids(positive(api,**override)))


def test_M03_category_or_rule_never_suppresses(api):
    out=positive(api)
    for claimed in (set(),{'R003'},{'imaging_followup'}):
        assert api.uncovered_instances(out['items'],claimed)==out['items']
    a,b=out['items']
    assert api.uncovered_instances(out['items'],(a['obligation'],))==[b]
    assert api.uncovered_instances(out['items'],(b['obligation'],))==[a]


def test_M03_other_patient_or_revision_task_never_suppresses(api):
    out=positive(api)
    for other in (positive(api,patient_id='q'),positive(api,version='2'),positive(api,source=OTHER)):
        assert api.uncovered_instances(out['items'],tuple(i['obligation'] for i in other['items']))==out['items']

@pytest.mark.parametrize('mutation',[
    {'start':True},{'end':True},{'start':-1},{'end':9999},{'start':1},
    {'quote':'recommend pelvic MRI'},{'quote':'Recommend  pelvic MRI'},
    {'action':'invented'},{'category':'invented'},{'deadline':'tomorrow'},
])
def test_invalid_item_is_not_clean_cacheable_read(api,mutation):
    c=case('duplicate_output');item=c['model_items'][0];item.update(mutation)
    out=run(api,c['text'],Model([item]))
    assert out['items']==[]
    assert out['verification_incomplete'] is True
    assert out['abstentions']

@pytest.mark.parametrize('raw',[
    '{"items":[],"items":[],"abstain":false}',
    '{"items":[],"abstain":false,"extra":true}',
    '{"items":[]}', '{"items":{},"abstain":false}',
    '{"items":[],"abstain":"false"}', 'prefix {"items":[],"abstain":false}',
])
def test_strict_top_level_json(api,raw):
    out=run(api,'Recommend MRI.',Model(raw=raw))
    assert out['available'] is False and out['items']==[]

@pytest.mark.parametrize('transport',[{'done':False},{'done_reason':'length'},{'error':'failure'}])
def test_incomplete_transport_has_no_candidates(api,transport):
    c=case('M01');out=run(api,c['text'],Model(c['model_items'],**transport))
    assert out['available'] is False and out['items']==[]

@pytest.mark.parametrize('text',['','x'*6001,'한'*2001])
def test_empty_or_byte_oversized_rejected_before_call(api,text):
    model=Model();out=run(api,text,model)
    assert out['available'] is False and model.calls==[]


def test_redaction_changes_fail_without_inferred_original_offsets(api):
    model=Model();out=run(api,'Alice Example. Recommend MRI.',model,names=['Alice Example'])
    assert out['available'] is False and out['items']==[] and model.calls==[]


def test_invalid_declared_checkpoint_fails_before_call(api):
    model=Model();model.checkpoint_identity=lambda:{'model':'synthetic','digest':'bad'}
    out=run(api,'Recommend MRI.',model)
    assert out['available'] is False and model.calls==[]


def test_checkpoint_drift_and_returned_model_mismatch_fail(api):
    c=case('M01')
    for drift in (True,False):
        model=Model(c['model_items'],model='different' if not drift else 'synthetic')
        n=[0]
        def checkpoint():
            n[0]+=1
            return {'model':'synthetic','digest':('b' if drift and n[0]>1 else 'a')*64}
        model.checkpoint_identity=checkpoint
        out=run(api,c['text'],model)
        assert out['available'] is False and out['items']==[]


def test_model_exception_keeps_error_generic(api):
    def broken(*_):raise RuntimeError('SECRET-SYNTHETIC-REPORT')
    out=run(api,'Recommend MRI.',broken)
    assert out['available'] is False and out['items']==[]
    assert 'SECRET-SYNTHETIC-REPORT' not in str(out)
