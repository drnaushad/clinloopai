"""Independent adversarial integrity/recovery checks on disposable synthetic DBs."""
from copy import deepcopy
from datetime import timedelta
import sqlite3

import pytest

from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine import instance_migration as migration
from t07_cases import SOURCE, AS_OF, make_case


def candidate(as_of=AS_OF):
    return analyse_snapshot(deepcopy(make_case('one_procedure_both')[2]), SOURCE, 'p', as_of=as_of)


@pytest.fixture
def seeded(tmp_path):
    original = tmp_path / 'original.db'
    legacy = LoopStore(str(original), source_identity=SOURCE)
    legacy._db.close()
    path = tmp_path / 'research.db'
    migration.migrate_copy(original, path, SOURCE)
    store = ResearchInstanceStore(str(path), SOURCE)
    first = candidate()
    sid = store.ingest(first, expected_head=None)
    yield path, store, first, sid
    store.close()


@pytest.mark.parametrize('sql', [
    'DELETE FROM t09_workflow',
    "UPDATE t09_resources SET digest='invented-content-hash'",
    'DELETE FROM t09_owners',
    'DELETE FROM t09_records',
    'DELETE FROM t09_revisions',
    "UPDATE t09_instances SET milestone='invented-milestone'",
    "UPDATE t09_snapshots SET as_of='1900-01-01T00:00:00+00:00'",
    "UPDATE t09_snapshots SET parent_id=snapshot_id",
])
def test_integrity_rejects_independent_loss_or_corruption_of_persisted_contract(seeded, sql):
    path, store, _, _ = seeded
    assert store.verify_integrity()
    with sqlite3.connect(path) as db:
        affected = db.execute(sql).rowcount
    assert affected > 0, 'test must actually alter persisted records'
    assert store.verify_integrity() is False


def test_integrity_rejects_head_rewind_without_audit_rewrite(seeded):
    path, store, _, old = seeded
    latest = store.ingest(candidate(AS_OF + timedelta(days=1)), expected_head=old)
    assert latest != old
    with sqlite3.connect(path) as db:
        db.execute('UPDATE t09_heads SET snapshot_id=?', (old,))
    assert store.verify_integrity() is False


def test_rollback_refuses_archive_with_broken_audit(seeded, tmp_path):
    path, _, _, _ = seeded
    with sqlite3.connect(path) as db:
        db.execute("UPDATE audit_log SET actor='tampered' WHERE id=(SELECT MAX(id) FROM audit_log)")
    destination = tmp_path / 'rollback.db'
    with pytest.raises(ValueError):
        migration.rollback_copy(path, destination)
    assert not destination.exists()


def test_rollback_binds_verified_preimage_to_bytes_copied(seeded, tmp_path, monkeypatch):
    path, _, _, _ = seeded
    with sqlite3.connect(path) as db:
        preimage = db.execute('SELECT preimage FROM t09_meta').fetchone()[0]
    genuine_backup = migration.backup_copy
    def change_after_hash_check(source, destination):
        # A concurrent valid SQLite writer changes the preimage after its hash
        # was accepted, immediately before the backup opens its own connection.
        with sqlite3.connect(preimage) as db:
            db.execute('CREATE TABLE unexpected_preimage_write(value TEXT)')
        return genuine_backup(source, destination)
    monkeypatch.setattr(migration, 'backup_copy', change_after_hash_check)
    destination = tmp_path / 'rollback.db'
    try:
        migration.rollback_copy(path, destination)
    except ValueError:
        return
    with sqlite3.connect(destination) as db:
        assert db.execute("SELECT 1 FROM sqlite_master WHERE name='unexpected_preimage_write'").fetchone() is None


def test_integrity_uses_one_committed_read_snapshot(seeded):
    path, store, first, _ = seeded
    writer = ResearchInstanceStore(str(path), SOURCE)
    oid = first.to_dict()['detector']['rows'][0]['obligation_id']
    observed = []
    def concurrent_commit(sql):
        if sql == 'SELECT * FROM t09_workflow' and not observed:
            observed.append(True)
            writer.set_workflow('p', oid, 'acknowledged', expected_version=0,
                                actor='reviewer', reason='valid concurrent commit')
    store._db.set_trace_callback(concurrent_commit)
    try:
        # An audit scan from before a valid commit and a workflow scan from
        # after it must not be mistaken for corruption in a valid database.
        assert store.verify_integrity() is True
        assert observed
    finally:
        store._db.set_trace_callback(None)
        writer.close()


def test_migration_preimage_hash_binds_the_actual_legacy_copy(tmp_path, monkeypatch):
    original = tmp_path / 'original.db'
    source = LoopStore(str(original), source_identity=SOURCE)
    source._db.close()
    path = tmp_path / 'research.db'
    genuine_backup = migration.backup_copy
    calls = []
    def change_preimage_after_destination_fork(origin, destination):
        result = genuine_backup(origin, destination)
        calls.append(str(destination))
        if len(calls) == 2:
            with sqlite3.connect(str(path) + '.pre-t09.sqlite') as db:
                db.execute('CREATE TABLE changed_after_fork(value TEXT)')
            db.close()  # Finish/checkpoint the valid writer before path hashing.
        return result
    monkeypatch.setattr(migration, 'backup_copy', change_preimage_after_destination_fork)
    try:
        migration.migrate_copy(original, path, SOURCE)
    except ValueError:
        return
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT 1 FROM sqlite_master WHERE name='changed_after_fork'").fetchone() is None
    rollback = tmp_path / 'rollback.db'
    try:
        migration.rollback_copy(path, rollback)
    except ValueError:
        return
    with sqlite3.connect(rollback) as db:
        assert db.execute("SELECT 1 FROM sqlite_master WHERE name='changed_after_fork'").fetchone() is None
