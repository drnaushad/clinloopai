"""Independent adversarial CAS grammar probes; synthetic SQLite only."""
from pathlib import Path
import importlib.util
import json
import pytest

path=Path(__file__).resolve().parents[1]/'performance'/'test_frozen_previous.py'
spec=importlib.util.spec_from_file_location('independent_perf_helpers',path)
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
store=h.store
copied=h.copied

@pytest.mark.parametrize('key',[7,None])
def test_offpage_mixed_object_keys_refused_like_materializer(store,key):
    from src.clinloop_engine.instance_store import object_hash
    h.seed(store,h.h.two_targets())
    worklist=h.ResearchWorklist(store)
    page=worklist.summary('p',limit=1)
    selected=page['items'][0]['obligation_id']
    oid,payload=store._db.execute('SELECT obligation_id,payload FROM t09_assessments WHERE obligation_id<>?',(selected,)).fetchone()
    raw=store._db.execute('SELECT payload FROM t09_objects WHERE digest=?',(payload,)).fetchone()[0]
    value=json.loads(raw)
    value['value'].append([key,['v','synthetic-extra-key']])
    raw=json.dumps(value)
    digest=object_hash(raw)
    store._db.execute('INSERT INTO t09_objects VALUES(?,?,?)',(store._partition('p'),digest,raw))
    store._db.execute('UPDATE t09_assessments SET payload=? WHERE obligation_id=?',(digest,oid))
    with pytest.raises((TypeError,ValueError)):
        store._get(store._partition('p'),digest)
    with pytest.raises((TypeError,ValueError)):
        h.baseline.ResearchWorklist(store).summary('p',limit=1)
    with pytest.raises((TypeError,ValueError)):
        worklist.summary('p',limit=1)
