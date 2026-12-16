"""Self-adversarial numeric overflow regression, authored during A review."""
from pathlib import Path
import importlib.util
import json
import pytest
s=importlib.util.spec_from_file_location('completion_overflow_reference',Path(__file__).with_name('test_frozen_previous.py'));t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
store=t.store
copied=t.copied

def test_offpage_overflow_number_rejected_like_materializer(store):
 from src.clinloop_engine.instance_store import object_hash
 t.seed(store,t.h.two_targets());w=t.ResearchWorklist(store);page=w.summary('p',limit=1)
 oid=store._db.execute('SELECT obligation_id FROM t09_assessments WHERE obligation_id<>?',(page['items'][0]['obligation_id'],)).fetchone()[0]
 key=store._db.execute('SELECT payload FROM t09_assessments WHERE obligation_id=?',(oid,)).fetchone()[0]
 payload=json.loads(store._db.execute('SELECT payload FROM t09_objects WHERE digest=?',(key,)).fetchone()[0])
 for field in payload['value']:
  if field[0]=='deadline':field[1]=['v','OVERFLOW_SENTINEL']
 raw=json.dumps(payload).replace('"OVERFLOW_SENTINEL"','1e999');bad=object_hash(raw)
 store._db.execute('INSERT INTO t09_objects VALUES(?,?,?)',(store._partition('p'),bad,raw))
 store._db.execute('UPDATE t09_assessments SET payload=? WHERE obligation_id=?',(bad,oid))
 with pytest.raises(ValueError):store._get(store._partition('p'),bad)
 with pytest.raises(ValueError):w.summary('p',limit=1)
