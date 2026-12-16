"""Synthetic migration/rollback failure contracts, no shared DBs."""
import sqlite3
from pathlib import Path
import pytest
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine import instance_migration as migration
from t07_cases import SOURCE


def test_ddl_failure_is_atomic_and_original_unchanged(tmp_path,monkeypatch):
    source=tmp_path/'base';store=LoopStore(str(source),source_identity=SOURCE);store._db.close();original=source.read_bytes()
    monkeypatch.setattr(migration,'SCHEMA',migration.SCHEMA+('NOT VALID SQLITE',))
    with pytest.raises(ValueError):migration.migrate_copy(source,tmp_path/'failed',SOURCE)
    assert source.read_bytes()==original
    with sqlite3.connect(tmp_path/'failed') as db:
        assert not db.execute("SELECT name FROM sqlite_master WHERE name GLOB 't09_*'").fetchall()
        assert db.execute('SELECT count(*) FROM audit_log').fetchone()[0]==0


def test_wrong_source_refused_before_creating_destination(tmp_path):
    from t07_cases import OTHER
    source=tmp_path/'base';s=LoopStore(str(source),source_identity=SOURCE);s._db.close()
    with pytest.raises(ValueError):migration.migrate_copy(source,tmp_path/'wrong',OTHER)
    assert not (tmp_path/'wrong').exists()
