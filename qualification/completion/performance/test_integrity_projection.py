"""Preimplementation completion acceptance, synthetic copied SQLite only."""
import importlib.util
from pathlib import Path
import json
import pytest
s=importlib.util.spec_from_file_location('completion_previous_perf',Path(__file__).with_name('test_frozen_previous.py'));t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
store=t.store
copied=t.copied

def test_integrity_only_walk_matches_get_for_all_stored_objects(store):
 t.seed(store,t.many(5))
 for partition,key in store._db.execute('SELECT partition,digest FROM t09_objects').fetchall():
  store._get(partition,key)
  assert store._verify_object(partition,key) is None

@pytest.mark.parametrize('method',['summary','history'])
def test_offpage_descendant_corruption_refused_on_every_request(store,method):
 t.seed(store,t.many(4))
 if method=='history':t.seed(store,t.many(4),day=1)
 w=t.ResearchWorklist(store);page=w.summary('p',limit=1);oid=page['items'][0]['obligation_id']
 if method=='summary':
  payload=store._db.execute('SELECT payload FROM t09_assessments WHERE obligation_id<>? ORDER BY obligation_id DESC',(oid,)).fetchone()[0]
  call=lambda:w.summary('p',limit=1)
 else:
  payload=store._db.execute('SELECT payload FROM t09_assessments WHERE obligation_id=? ORDER BY rowid DESC',(oid,)).fetchone()[0]
  call=lambda:w.history('p',oid,view_id=page['view_id'],limit=1)
 row=json.loads(store._db.execute('SELECT payload FROM t09_objects WHERE digest=?',(payload,)).fetchone()[0])
 descendants=[v[1] for k,v in row['value'] if v[0]=='r'];assert descendants
 child=descendants[0];call()
 store._db.execute("UPDATE t09_objects SET payload='{}' WHERE digest=?",(child,))
 with pytest.raises(ValueError):call()

def test_atomic_rollback_preserves_cursor_and_projection(store):
 t.seed(store,t.h.two_targets());w=t.ResearchWorklist(store);first=w.summary('p',limit=1)
 expected=w.summary('p',limit=1,cursor=first['next_cursor'])
 with pytest.raises(RuntimeError):
  with store._legacy.atomic():
   w.action('p',first['items'][0]['obligation_id'],view_id=first['view_id'],expected_version=0,state='deferred',actor='synthetic',reason='rollback')
   raise RuntimeError('synthetic')
 assert w.summary('p',limit=1,cursor=first['next_cursor'])==expected
