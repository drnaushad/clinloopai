"""Real process death and nested SQLite transaction boundaries, synthetic only."""
import os,sys,sqlite3,subprocess,json
from pathlib import Path
from copy import deepcopy
import pytest
from test_t09_independent import SOURCE,AS_OF,legacy,snapshot,two_targets,ids
from src.clinloop_engine.instance_migration import migrate_copy,backup_copy,rollback_copy,restore_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore


def create_store(tmp_path):
    base=legacy(tmp_path/'base.db');path=tmp_path/'research.db';migrate_copy(base,path,SOURCE)
    return path,ResearchInstanceStore(str(path),SOURCE)


def test_outer_transaction_rollback_includes_objects_head_workflow_audit(tmp_path):
    path,store=create_store(tmp_path);value=snapshot();before=store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    with pytest.raises(RuntimeError):
        with store._legacy.atomic():
            store.ingest(value,expected_head=None)
            raise RuntimeError('synthetic transaction interruption')
    assert store.head('p') is None
    assert store._db.execute('SELECT count(*) FROM t09_objects').fetchone()[0]==0
    assert store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]==before
    assert store.verify_integrity();store.close()


def test_killed_process_rolls_back_uncommitted_ingest_and_recovers(tmp_path):
    path,store=create_store(tmp_path);first=snapshot(two_targets());sid=store.ingest(first,expected_head=None);store.close()
    script='''import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'tests'))
from test_t09_independent import SOURCE,snapshot
from src.clinloop_engine.instance_store import ResearchInstanceStore
s=ResearchInstanceStore(sys.argv[1],SOURCE)
with s._legacy.atomic():
 s.ingest(snapshot(),expected_head=s.head('p'))
 # Exit without Python finally/SQLite close; transaction intentionally uncommitted.
 os._exit(23)
'''
    result=subprocess.run([sys.executable,'-B','-c',script,str(path)],cwd=Path(__file__).resolve().parents[1],env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=30)
    assert result.returncode==23,result.stderr.decode()
    recovered=ResearchInstanceStore(str(path),SOURCE)
    assert recovered.head('p')==sid and recovered.load('p')==first.to_dict()
    assert len(recovered.history('p'))==1 and recovered.verify_integrity();recovered.close()


def test_replay_deduplicates_objects_and_backup_captures_committed_wal(tmp_path):
    path,store=create_store(tmp_path);value=snapshot();store.ingest(value,expected_head=None)
    count=store._db.execute('SELECT count(*),sum(length(payload)) FROM t09_objects').fetchone()
    audit=store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    for _ in range(3):store.ingest(value,expected_head=value.to_dict()['snapshot_id'])
    assert tuple(store._db.execute('SELECT count(*),sum(length(payload)) FROM t09_objects').fetchone())==tuple(count)
    assert store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]==audit
    clone=tmp_path/'backup.db';backup_copy(path,clone)
    restored=ResearchInstanceStore(str(clone),SOURCE);assert restored.load('p')==value.to_dict();assert restored.verify_integrity();restored.close();store.close()


def test_stale_document_revision_cannot_reactivate_prior_support(tmp_path):
    from datetime import timedelta
    path,store=create_store(tmp_path);data=two_targets();first=snapshot(data);sid=store.ingest(first,expected_head=None)
    changed=deepcopy(data);changed['entry'][1]['resource']['meta']['versionId']='2';changed['entry'][1]['resource']['conclusion']+=' Updated source revision.'
    second=snapshot(changed,as_of=AS_OF+timedelta(days=1));latest=store.ingest(second,expected_head=sid)
    stale=snapshot(data,as_of=AS_OF+timedelta(days=2))
    with pytest.raises(ValueError):store.ingest(stale,expected_head=latest)
    assert store.head('p')==latest and store.load('p',sid)==first.to_dict();store.close()


def test_rollback_retains_archive_and_requires_exact_preimage(tmp_path):
    path,store=create_store(tmp_path);value=snapshot();store.ingest(value,expected_head=None);store.close()
    rollback_copy(path,tmp_path/'rolled.db')
    with sqlite3.connect(tmp_path/'rolled.db') as db:assert not db.execute("SELECT name FROM sqlite_master WHERE name GLOB 't09_*'").fetchall()
    archive=ResearchInstanceStore(str(path),SOURCE);assert archive.load('p')==value.to_dict();archive.close()
    preimage=Path(str(path)+'.pre-t09.sqlite');preimage.write_bytes(b'invalid synthetic backup')
    with pytest.raises(ValueError):rollback_copy(path,tmp_path/'bad-restore')
    assert not (tmp_path/'bad-restore').exists()


def test_wrong_source_on_empty_store_cannot_be_masked_by_stale_head(tmp_path):
    from test_t09_independent import OTHER
    path,store=create_store(tmp_path)
    with pytest.raises(ValueError):store.ingest(snapshot(source=OTHER),expected_head=None)
    assert store.head('p') is None and not store.history('p');store.close()


def test_valid_but_changed_preimage_is_not_a_rollback_source(tmp_path):
    path,store=create_store(tmp_path);store.close()
    with sqlite3.connect(str(path)+'.pre-t09.sqlite') as db:db.execute('CREATE TABLE changed_backup(value TEXT)')
    with pytest.raises(ValueError):rollback_copy(path,tmp_path/'wrong-preimage.db')
    assert not (tmp_path/'wrong-preimage.db').exists()


def test_large_typed_snapshot_roundtrip_preserves_existing_json_reader_bound(tmp_path):
    from t07_cases import make_case
    from src.clinloop_engine.research_pipeline import analyse_snapshot
    from src.clinloop_engine.research_graph import read_snapshot
    # Actual T08 pipeline: four separate reports under one patient, not a forged
    # enlarged wire payload. Reference keys/spans remain genuine T05/T06 data.
    base=make_case()[2]
    def rewrite(v,index):
        if isinstance(v,list):return [rewrite(x,index) for x in v]
        if isinstance(v,dict):
            out={k:rewrite(x,index) for k,x in v.items()}
            if 'reference' in out and not out['reference'].startswith('Patient/'):out['reference']=out['reference'].split('/')[0]+'/'+str(index)+'-'+out['reference'].split('/',1)[1]
            if 'resourceType' in out and out['resourceType']!='Patient':out['id']=str(index)+'-'+out['id']
            return out
        return v
    bundle={'resourceType':'Bundle','type':'collection','entry':[rewrite(e,i) for i in range(4) for e in base['entry'] if i==0 or e['resource']['resourceType']!='Patient']}
    value=analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF)
    assert len(value.dumps().encode())>512000
    with pytest.raises(ValueError):read_snapshot(value.dumps())
    path,store=create_store(tmp_path);sid=store.ingest(value,expected_head=None)
    assert store.load('p',sid)==value.to_dict() and store.verify_integrity()
    store.close();restarted=ResearchInstanceStore(str(path),SOURCE)
    assert restarted.load('p')==value.to_dict();restarted.close()
