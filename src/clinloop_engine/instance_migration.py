"""T09 explicit offline copy-only migration. Never operate on a shared DB.

Only a trusted source-bound synthetic input is accepted. Destinations and the
preimage are exclusively created, never overwritten. Rollback creates another
copy of the verified preimage; research history remains in the migrated archive.
"""
from __future__ import annotations
import hashlib,json,sqlite3,os
from pathlib import Path
from contextlib import closing
from functools import wraps
from .source_identity import SourceIdentity
from .loop_store import LoopStore

VERSION=1
class PersistenceError(ValueError):
    """Controlled, non-patient-bearing persistence refusal."""
    def __init__(self):super().__init__('Research persistence requires reconciliation')

def require(ok):
    if not ok:raise PersistenceError()

def readonly(path):
    p=Path(path).resolve();require(p.is_file())
    return sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=30)

def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

SCHEMA=(
 'CREATE TABLE t09_meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),version INTEGER NOT NULL,namespace TEXT NOT NULL,institution TEXT NOT NULL,source TEXT NOT NULL,preimage TEXT NOT NULL,preimage_hash TEXT NOT NULL)',
 'CREATE TABLE t09_objects(partition TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(partition,digest))',
 'CREATE TABLE t09_snapshots(seq INTEGER PRIMARY KEY AUTOINCREMENT,partition TEXT NOT NULL,snapshot_id TEXT NOT NULL,as_of TEXT NOT NULL,parent_id TEXT,root TEXT NOT NULL,UNIQUE(partition,snapshot_id),FOREIGN KEY(partition,root) REFERENCES t09_objects(partition,digest))',
 'CREATE TABLE t09_heads(partition TEXT PRIMARY KEY,patient_id TEXT NOT NULL,snapshot_id TEXT NOT NULL,FOREIGN KEY(partition,snapshot_id) REFERENCES t09_snapshots(partition,snapshot_id))',
 'CREATE TABLE t09_instances(partition TEXT NOT NULL,obligation_id TEXT NOT NULL,rule_id TEXT NOT NULL,milestone TEXT NOT NULL,definition TEXT NOT NULL,PRIMARY KEY(partition,obligation_id),FOREIGN KEY(partition,definition) REFERENCES t09_objects(partition,digest))',
 'CREATE INDEX t09_instance_rule ON t09_instances(partition,rule_id,obligation_id)',
 'CREATE TABLE t09_assessments(partition TEXT NOT NULL,snapshot_id TEXT NOT NULL,obligation_id TEXT NOT NULL,status TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(partition,snapshot_id,obligation_id),FOREIGN KEY(partition,snapshot_id) REFERENCES t09_snapshots(partition,snapshot_id),FOREIGN KEY(partition,obligation_id) REFERENCES t09_instances(partition,obligation_id),FOREIGN KEY(partition,payload) REFERENCES t09_objects(partition,digest))',
 'CREATE TABLE t09_workflow(partition TEXT NOT NULL,obligation_id TEXT NOT NULL,state TEXT NOT NULL,version INTEGER NOT NULL,actor TEXT NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(partition,obligation_id),FOREIGN KEY(partition,obligation_id) REFERENCES t09_instances(partition,obligation_id))',
 'CREATE TABLE t09_revisions(partition TEXT NOT NULL,snapshot_id TEXT NOT NULL,document TEXT NOT NULL,revision_id TEXT NOT NULL,PRIMARY KEY(partition,snapshot_id,document,revision_id),FOREIGN KEY(partition,snapshot_id) REFERENCES t09_snapshots(partition,snapshot_id))',
 'CREATE INDEX t09_revision_lookup ON t09_revisions(partition,document,revision_id)',
 'CREATE TABLE t09_records(partition TEXT NOT NULL,record_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(partition,record_id),FOREIGN KEY(partition,payload) REFERENCES t09_objects(partition,digest))',
 'CREATE TABLE t09_resources(reference TEXT NOT NULL,version TEXT NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(reference,version))',
 'CREATE TABLE t09_owners(reference TEXT PRIMARY KEY,patient_id TEXT NOT NULL)',
 'CREATE TABLE t09_relations(partition TEXT NOT NULL,relation_id TEXT NOT NULL,old_id TEXT NOT NULL,new_id TEXT NOT NULL,kind TEXT NOT NULL,evidence_ref TEXT NOT NULL,actor TEXT NOT NULL,status TEXT NOT NULL,PRIMARY KEY(partition,relation_id),FOREIGN KEY(partition,old_id) REFERENCES t09_instances(partition,obligation_id),FOREIGN KEY(partition,new_id) REFERENCES t09_instances(partition,obligation_id))',
 'CREATE TABLE t09_legacy_links(legacy_key TEXT PRIMARY KEY,patient_id TEXT,obligation_id TEXT,status TEXT NOT NULL)',
)

def _controlled(function):
    @wraps(function)
    def run(*args,**kwargs):
        try:return function(*args,**kwargs)
        except sqlite3.DatabaseError:raise PersistenceError() from None
    return run

@_controlled
def backup_copy(source, destination):
    """SQLite online backup includes committed WAL data; no raw live-file copy."""
    borrowed=isinstance(source,sqlite3.Connection)
    origin=source if borrowed else readonly(source);destination=Path(destination).resolve()
    try:
        require(origin.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
        fd=os.open(destination,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        target=sqlite3.connect(str(destination))
        try:
            origin.backup(target);require(target.execute('PRAGMA integrity_check').fetchone()[0]=='ok');target.commit()
        finally:target.close()
    finally:
        if not borrowed:origin.close()
    return str(destination)

restore_copy=backup_copy

@_controlled
def migrate_copy(source,destination,identity: SourceIdentity):
    """Add version1 tables to a new copy; original and preimage stay intact."""
    require(type(identity) is SourceIdentity)
    with closing(readonly(source)) as db:
        require(db.execute("SELECT 1 FROM sqlite_master WHERE name='source_compartment'").fetchone() is not None)
        row=db.execute('SELECT namespace,institution,source FROM source_compartment WHERE singleton=1').fetchone()
        require(row==(identity.key,identity.institution,identity.source))
        require(db.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 't09_%'").fetchone() is None)
    destination=Path(destination).resolve();require(not destination.exists())
    preimage=Path(str(destination)+'.pre-t09.sqlite');backup_copy(source,preimage)
    # Hash and fork the SAME pinned read transaction. A later preimage change
    # invalidates rollback instead of being anchored as the original state.
    with closing(readonly(preimage)) as pinned:
        pinned.execute('BEGIN')
        preimage_hash=hashlib.sha256(pinned.serialize()).hexdigest()
        backup_copy(pinned,destination)
    legacy=LoopStore(str(destination),source_identity=identity)
    try:
        require(legacy.verify_audit_chain())
        with legacy.atomic():
            for statement in SCHEMA:legacy._db.execute(statement)
            legacy._db.execute('INSERT INTO t09_meta VALUES(1,?,?,?,?,?,?)',(VERSION,identity.key,identity.institution,identity.source,str(preimage),preimage_hash))
            legacy._db.execute("INSERT INTO t09_legacy_links SELECT loop_key,patient_id,NULL,'unresolved' FROM loops")
            legacy._audit('offline-migration','research','t09:migration',None,{'schema_version':VERSION,'preimage':str(preimage),'preimage_hash':preimage_hash,'legacy_links_hash':hashlib.sha256(json.dumps([tuple(r) for r in legacy._db.execute('SELECT legacy_key,patient_id,obligation_id,status FROM t09_legacy_links ORDER BY legacy_key')],ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'clinical_use_authorized':False})
    finally:legacy._db.close()
    return str(destination)


@_controlled
def rollback_copy(migrated,destination):
    """Restore a verified pinned preimage to a new path; retain full archive."""
    from .instance_store import ResearchInstanceStore
    with closing(readonly(migrated)) as db:
        row=db.execute('SELECT version,preimage,preimage_hash,institution,source FROM t09_meta WHERE singleton=1').fetchone()
        require(row is not None and row[0]==VERSION)
    archive=ResearchInstanceStore(str(migrated),SourceIdentity(row[3],row[4]))
    archive.close() # constructor validates complete archive, audit and source
    with closing(readonly(row[1])) as pinned:
        pinned.execute('BEGIN')
        require(pinned.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
        # Hash the actual pinned SQLite image, not a path reopened after checking.
        require(hashlib.sha256(pinned.serialize()).hexdigest()==row[2])
        destination=Path(destination).resolve()
        fd=os.open(destination,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with closing(sqlite3.connect(str(destination))) as target:
            pinned.backup(target);require(target.execute('PRAGMA integrity_check').fetchone()[0]=='ok');target.commit()
    return str(destination)
