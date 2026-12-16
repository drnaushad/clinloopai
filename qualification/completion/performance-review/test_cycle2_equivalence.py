"""Fresh CAS acceptance and failed-page recovery probes, synthetic source only."""
import importlib.util
import json
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('cycle2_helpers',Path(__file__).resolve().parents[1]/'performance'/'test_frozen_previous.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
store=h.store
copied=h.copied

@pytest.mark.parametrize('payload',[
    {'type':'value','value':None},
    {'type':'value','value':{'x':[True,3,2.4]}},
    {'type':'object','value':[['x',['v',1]],['y',['v',None]]]},
    {'type':'object','value':[['x',['v',1]],['x',['v',2]]]},
    {'type':'object','value':[[3,['v',1]],['x',['v',2]]]},
    {'type':'object','value':[['x',['invalid',1]]]},
    {'type':'object','value':[['x',['r','absent-digest']]]},
    {'type':'array','value':[['v',1],['v',{'x':[2,3]}]]},
    {'type':'array','value':[['r','absent-digest']]},
    {'type':'unknown','value':3},
    {'type':'value','value':float('inf')},
    {'type':'value','value':float('nan')},
])
def test_integrity_only_and_materializer_have_same_acceptance(store,payload):
    from src.clinloop_engine.instance_store import object_hash
    raw=json.dumps(payload);key=object_hash(raw);partition=store._partition('p')
    store._db.execute('INSERT OR IGNORE INTO t09_objects VALUES(?,?,?)',(partition,key,raw))
    outcomes=[]
    for call in (lambda:store._get(partition,key),lambda:store._verify_object(partition,key)):
        try:call()
        except (ValueError,TypeError,KeyError):outcomes.append(False)
        else:outcomes.append(True)
    assert outcomes[0]==outcomes[1]


def test_failed_offpage_validation_does_not_poison_next_public_summary(store):
    h.seed(store,h.h.two_targets());w=h.ResearchWorklist(store);before=w.summary('p',limit=1)
    selected=before['items'][0]['obligation_id']
    oid,key=store._db.execute('SELECT obligation_id,payload FROM t09_assessments WHERE obligation_id<>?',(selected,)).fetchone()
    raw=store._db.execute('SELECT payload FROM t09_objects WHERE digest=?',(key,)).fetchone()[0]
    store._db.execute("UPDATE t09_objects SET payload='{}' WHERE digest=?",(key,))
    with pytest.raises(ValueError):w.summary('p',limit=1)
    store._db.execute('UPDATE t09_objects SET payload=? WHERE digest=?',(raw,key))
    assert w.summary('p',limit=1)==before
