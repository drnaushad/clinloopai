"""Synthetic adversarial T11 probes; no source or frozen acceptance edits."""
import importlib
import json
import pytest
from src.clinloop_engine.source_identity import SourceIdentity

SOURCE = SourceIdentity('t11.synthetic', 'adversarial')

class Model:
    def __init__(self, text, quote, action='mri', **transport):
        start = text.index(quote)
        self.item = {'category':'imaging_followup','quote':quote,'start':start,'end':start+len(quote),'action':action}
        self.transport = transport
    def __call__(self, *_):
        return {'text':json.dumps({'items':[self.item],'abstain':False}), 'model':'synthetic','done':True,'done_reason':'stop',**self.transport}

def read(text, quote, action='mri', **transport):
    api=importlib.import_module('src.clinloop_engine.research_second_reader')
    return api.read_instances(text,Model(text,quote,action,**transport),source=SOURCE,patient_id='p',report_id='r',version='1')

@pytest.mark.parametrize('text,quote',[
    ('MRI was completed, recommend chest CT.', 'MRI was completed'),
    ('Recommend review of the MRI report.', 'Recommend review of the MRI report'),
    ('MRI was recommended in 2020.', 'MRI was recommended in 2020'),
    ('MRI may be recommended after reassessment.', 'MRI may be recommended after reassessment'),
    ('Should MRI be recommended?', 'Should MRI be recommended'),
    ('Recommend MRI unless symptoms resolve.', 'Recommend MRI unless symptoms resolve'),
])
def test_ambiguous_or_unrelated_action_is_abstained(text,quote):
    out=read(text,quote)
    assert out['items']==[], 'An action keyword must not turn unrelated/uncertain advice into that task'
    assert out['abstentions']


def test_spanning_two_sentences_cannot_launder_historical_action():
    text='MRI was completed. Recommend CT.'
    out=read(text,text[:-1])
    assert out['items']==[]
    assert out['abstentions']

@pytest.mark.parametrize('done',[None,0,'false'])
def test_nonboolean_completion_marker_is_not_clean_read(done):
    out=read('Recommend MRI.','Recommend MRI',done=done)
    assert out['available'] is False
    assert out['items']==[]


def test_malformed_unicode_model_output_is_generic_unavailable():
    api=importlib.import_module('src.clinloop_engine.research_second_reader')
    def model(*_):
        return {'text':'\ud800','model':'synthetic','done':True,'done_reason':'stop'}
    out=api.read_instances('Recommend MRI.',model,source=SOURCE,patient_id='p',report_id='r',version='1')
    assert out['available'] is False
    assert out['items']==[]


def test_assertion_abstention_is_not_cached_as_clean_completion(tmp_path):
    from datetime import datetime, timezone
    from src.clinloop_engine.loop_store import LoopStore
    from src.clinloop_engine.instance_migration import migrate_copy
    from src.clinloop_engine.instance_store import ResearchInstanceStore
    from test_t11_store_independent import Model as StoreModel, packet
    api=importlib.import_module('src.clinloop_engine.research_second_reader')
    original=tmp_path/'original.db';destination=tmp_path/'research.db'
    legacy=LoopStore(str(original),source_identity=SOURCE);legacy._db.close()
    migrate_copy(str(original),str(destination),SOURCE)
    store=ResearchInstanceStore(str(destination),SOURCE)
    try:
        model=StoreModel('conditional_context')
        when=datetime(2026,12,2,tzinfo=timezone.utc)
        out=api.run_second_reader(store,packet(model),'p',model,as_of=when,expected_head=None)
        assert out['items']==[] and out['abstentions']
        assert not store._db.execute("SELECT 1 FROM second_reads WHERE status='read'").fetchone(), 'Assertion abstention is not clean completion'
        count=model.calls
        again=api.run_second_reader(store,packet(model),'p',model,as_of=when,expected_head=store.head('p'))
        assert again['cache_reused'] is False and model.calls>count
    finally:
        store.close()


@pytest.mark.parametrize('text',[
    'Recommend CT, MRI is normal.',
    'Recommend CT and review MRI.',
])
def test_action_association_does_not_cross_unrelated_clause(text):
    out=read(text,text[:-1])
    assert out['items']==[]
    assert out['abstentions']
