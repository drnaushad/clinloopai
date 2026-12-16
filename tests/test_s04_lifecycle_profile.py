"""S04 profile reaches actual T07/T08/T09/T17 without replacing legacy contracts."""
from datetime import timedelta
from copy import deepcopy
import pytest
from test_t09_independent import legacy,SOURCE,AS_OF
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.source_lifecycle import reconcile_sources,verify_lifecycle_integrity,LifecycleWorklist


def feed_text(text,version='v1'):
 return [{'resourceType':'Patient','id':'p','meta':{'versionId':'v1'}},{'resourceType':'DiagnosticReport','id':'report','meta':{'versionId':version},'status':'final','subject':{'reference':'Patient/p'},'issued':'2026-11-01T00:00:00Z','conclusion':text}]


def test_s04_profile_separate_obligations_revisions_replay_and_restart(tmp_path):
 path=tmp_path/'s04.db';migrate_copy(legacy(tmp_path/'old.db'),path,SOURCE);store=ResearchInstanceStore(str(path),SOURCE)
 text='Left breast mass A and mass B. Core biopsy of mass A and mass B recommended; Encounter/current.'
 resources=feed_text(text)
 reconcile_sources(store,resources,expected_heads={'p':None},as_of=AS_OF,complete=True,extraction_profile='s04')
 first=store.head('p');rows=LifecycleWorklist(store).summary('p')['items'];assert len(rows)==2
 a,b=[r['obligation_id'] for r in rows];store.set_workflow('p',a,'acknowledged',expected_version=0,actor='synthetic',reason='review')
 assert store.workflow('p',b)['state']=='new'
 replay=reconcile_sources(store,resources,expected_heads={'p':first},as_of=AS_OF,complete=True,extraction_profile='s04');assert replay['replayed']
 changed=feed_text(text.replace('current','other'),'v2')
 reconcile_sources(store,changed,expected_heads={'p':first},as_of=AS_OF+timedelta(days=1),complete=True,extraction_profile='s04')
 assert verify_lifecycle_integrity(store) and len(store.history('p'))==2
 assert all(r['coverage_status']=='unresolved' for r in LifecycleWorklist(store).summary('p')['items'])
 store.close();store=ResearchInstanceStore(str(path),SOURCE)
 assert verify_lifecycle_integrity(store) and store.workflow('p',a)['state']=='acknowledged'
 assert store.load('p',first)['snapshot_id']==first
 store.close()


def test_profile_cannot_switch_under_existing_journal(tmp_path):
 path=tmp_path/'s04.db';migrate_copy(legacy(tmp_path/'old.db'),path,SOURCE);store=ResearchInstanceStore(str(path),SOURCE);r=feed_text('Left breast mass A. Core biopsy of mass A recommended.')
 reconcile_sources(store,r,expected_heads={'p':None},as_of=AS_OF,complete=True,extraction_profile='s04')
 with pytest.raises(ValueError):reconcile_sources(store,r,expected_heads={'p':store.head('p')},as_of=AS_OF+timedelta(days=1),complete=True)
 assert verify_lifecycle_integrity(store);store.close()
