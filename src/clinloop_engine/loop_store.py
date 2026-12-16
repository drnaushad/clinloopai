"""
loop_store.py — Persistent loop registry, clinical workflow and audit log

The detection engine is stateless: it re-derives every loop from the record
on each run. Clinical work is not stateless. This module remembers, per
loop, who owns it, what was done about it and why, and escalates loops
nobody is acting on.

Workflow states:
    new → acknowledged → closed_by_clinician
        ↘ deferred (coded reason, optional until-date; resurfaces when it expires)
    any active state → resolved_by_engine (the record now shows the follow-up)

Principles:
  * Closure needs evidence. A clinician closing a loop must say what closed
    it; a click is not closure.
  * Deferral needs a coded reason, so clinical judgment is documented and
    the reasons can refine the rules.
  * Every action is written to an append-only audit log whose entries are
    SHA-256 hash-chained, so tampering with history is detectable.

Uses only the Python standard library (sqlite3).
"""

import hashlib
import json
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from .clinical_ontology import LoopStatus
from .safety_clock import normalize_timestamp, utc_now

# Engine statuses that count as a missed loop for the quality measure
ACTIVE_ENGINE_STATUSES = (LoopStatus.OPEN.value, LoopStatus.DELAYED.value, LoopStatus.ABSTAIN.value)
# Engine statuses that need someone to act. A DELAYED loop's follow-up did
# happen, only late: it counts as a miss, but it is not a task any more.
ACTION_NEEDED_STATUSES = (LoopStatus.OPEN.value, LoopStatus.ABSTAIN.value)
FOLLOWUP_FOUND_STATUSES = (LoopStatus.CLOSED.value, LoopStatus.DELAYED.value)
ACTIVE_WORKFLOW_STATES = ("new", "acknowledged")
# A preliminary report opened this loop and the final report no longer carries the finding
REPORT_REVISED_STEP = "Final report differs from the preliminary: finding no longer reported"
REPORT_REVISED_ACTION = ("Confirm the change with radiology and check whether anything was already done on the "
                         "preliminary report (treatment, referral, patient told); then close with that evidence.")
# The same for a lab result whose final value no longer carries the obligation (e.g. no longer abnormal)
RESULT_REVISED_STEP = "Final result differs from the preliminary: no longer flagged"
RESULT_REVISED_ACTION = ("Confirm the change with the laboratory and check whether anything was already done on the "
                         "preliminary result (treatment, repeat test, patient told); then close with that evidence.")

DEFER_REASONS = {
    "patient_declined": "Patient informed and declined (informed refusal documented)",
    "completed_elsewhere": "Follow-up completed at another institution",
    "not_clinically_indicated": "Clinician judges follow-up not indicated",
    "hospice_or_comfort_care": "Patient in hospice or comfort-focused care",
    "patient_deceased": "Patient deceased",
    "duplicate": "Duplicate of another loop",
    "other": "Other (note required)",
}
REASONS_REQUIRING_NOTE = {"not_clinically_indicated", "other"}
MAX_DEFER_DAYS = 366      # a deferral resurfaces within a year at most

# Escalation chain. A loop past its deadline that nobody has acknowledged
# climbs one level each time its grace period passes again.
ESCALATION_CHAIN = ["owner", "department_lead", "patient_safety_officer"]
ESCALATION_GRACE = {"critical": timedelta(hours=1), "high": timedelta(hours=24),
                    "moderate": timedelta(hours=72), "low": timedelta(days=7)}

SCHEMA = """
CREATE TABLE IF NOT EXISTS loops (
    loop_key TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    rule_name TEXT,
    severity TEXT,
    trigger_event TEXT,
    trigger_time TEXT,
    deadline TEXT,
    engine_status TEXT,
    workflow_state TEXT NOT NULL DEFAULT 'new',
    risk_score REAL,
    clock_state TEXT,
    missing_step TEXT,
    recommended_action TEXT,
    explanation TEXT,
    evidence_chain TEXT,
    basis TEXT,                       -- plain-language reasons a clinician can check (basis.py), JSON list
    basis_ko TEXT,                    -- the same in Korean
    owner TEXT NOT NULL DEFAULT 'unassigned',
    escalation_level INTEGER NOT NULL DEFAULT 0,
    last_escalated_at TEXT,
    defer_reason TEXT,
    defer_note TEXT,
    defer_until TEXT,
    closure_evidence TEXT,
    ruleset_version TEXT,             -- governance.ruleset_version() of the logic that last evaluated the loop
    strata TEXT,
    first_seen TEXT,
    last_seen TEXT,
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_loops_patient ON loops(patient_id);
CREATE INDEX IF NOT EXISTS idx_loops_owner ON loops(owner);
CREATE TABLE IF NOT EXISTS cds_replay_tokens (
    digest TEXT PRIMARY KEY,
    expires_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cds_replay_expiry ON cds_replay_tokens(expires_at);
CREATE TABLE IF NOT EXISTS ingest_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    source TEXT NOT NULL,
    actor TEXT,
    ok INTEGER NOT NULL,
    patients INTEGER DEFAULT 0,
    events INTEGER DEFAULT 0,
    warnings INTEGER DEFAULT 0,
    error TEXT,
    coverage TEXT
);
CREATE TABLE IF NOT EXISTS outreach_messages (
    id TEXT PRIMARY KEY,
    loop_key TEXT NOT NULL,
    patient_id TEXT NOT NULL,
    language TEXT,
    channel TEXT,
    draft_text TEXT,
    final_text TEXT,
    status TEXT NOT NULL,            -- draft | sent | rejected | failed
    safety_flags TEXT,
    drafted_by TEXT,
    drafted_at TEXT,
    decided_by TEXT,
    decided_at TEXT,
    provider TEXT,
    provider_ref TEXT,
    note TEXT
);
CREATE INDEX IF NOT EXISTS idx_outreach_loop ON outreach_messages(loop_key);
-- A patient's choice not to receive ClinLoop messages. Drafting and approval are refused while it stands.
CREATE TABLE IF NOT EXISTS outreach_preferences (
    patient_id TEXT PRIMARY KEY,
    opted_out INTEGER NOT NULL,
    reason TEXT,                     -- how the patient said so (e.g. "phone call 2026-10-01, told navigator")
    recorded_by TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);
-- Who saw or processed which patients' data, when and from where (PIPA access records).
-- Hash-chained like audit_log. Repeated identical views (the worklist refreshes itself) are
-- recorded once per ACCESS_REPEAT_SECONDS.
CREATE TABLE IF NOT EXISTS access_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    role TEXT,
    action TEXT NOT NULL,            -- view_worklist | view_loop | view_patient_graph | ingest | ...
    patients TEXT NOT NULL,          -- JSON list of the patient ids whose data was shown or processed
    client TEXT,                     -- client address as the server saw it
    detail TEXT,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_access_ts ON access_log(ts);
CREATE INDEX IF NOT EXISTS idx_access_actor ON access_log(actor, action, ts);
-- Rule monitoring (rule_monitor.py): a rule whose alert volume jumps or whose alerts clinicians mostly
-- dismiss is paused (back to shadow mode) or, for critical rules, flagged for review. One row per rule.
CREATE TABLE IF NOT EXISTS rule_monitor (
    rule_id TEXT PRIMARY KEY,
    state TEXT NOT NULL,              -- ok | paused | flagged
    reason TEXT,
    metrics TEXT,
    changed_at TEXT NOT NULL,
    changed_by TEXT NOT NULL,
    cooldown_until TEXT               -- after a resume, no automatic pause before this time
);
-- Silent run (pilot.py, docs/PILOT_RUNBOOK.md): patients monitored (denominator), weekly samples of
-- overdue loops, and the review team's answers to the protocol's questions
CREATE TABLE IF NOT EXISTS monitored_patients (
    patient_id TEXT PRIMARY KEY,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pilot_samples (
    loop_key TEXT PRIMARY KEY,
    week TEXT NOT NULL,               -- ISO week the sample was drawn for, e.g. 2026-W42
    week_candidates INTEGER NOT NULL, -- overdue loops eligible that week (for weighting)
    rule_id TEXT NOT NULL,
    sampled_at TEXT NOT NULL,
    sampled_by TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pilot_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    loop_key TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    truly_open TEXT NOT NULL,         -- yes | no | unclear  (protocol question a)
    usual_care TEXT NOT NULL,         -- would usual care have caught it: yes | no | unknown  (b)
    important TEXT NOT NULL,          -- clinically important: yes | no | unclear  (c)
    urgent INTEGER NOT NULL DEFAULT 0,
    safety_referral TEXT,             -- for an urgent, truly open loop: who was told, when, how
    note TEXT,
    ruleset_version TEXT,
    reviewed_at TEXT NOT NULL,
    UNIQUE (loop_key, reviewer)
);
-- Staff who signed in through the hospital's identity provider (oidc.py): offered when assigning loops
CREATE TABLE IF NOT EXISTS sso_users (
    name TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sync_state (
    source TEXT PRIMARY KEY,
    cursor TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS rule_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT NOT NULL,
    rule_hash TEXT NOT NULL,          -- fingerprint of the rule definition reviewed
    decision TEXT NOT NULL,           -- approve | reject | request_changes
    reviewer TEXT NOT NULL,
    role TEXT,
    specialty TEXT,
    note TEXT,
    decided_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rule_reviews_rule ON rule_reviews(rule_id);
CREATE TABLE IF NOT EXISTS config_approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,               -- e.g. critical_findings
    content_hash TEXT NOT NULL,
    approver TEXT NOT NULL,
    role TEXT,
    title TEXT,
    note TEXT,
    decided_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS patient_snapshots (
    patient_id TEXT PRIMARY KEY,      -- resources from the last manual FHIR upload (no FHIR server configured)
    resources TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
-- Local copy of the hospital's records, kept up to date by Bulk FHIR export (bulk_fhir.py). Only used
-- when the FHIR server serves population data through $export instead of searches (e.g. Epic).
CREATE TABLE IF NOT EXISTS fhir_mirror (
    resource_key TEXT PRIMARY KEY,    -- Type/id
    patient_id TEXT,
    resource_type TEXT NOT NULL,
    resource TEXT NOT NULL,           -- FHIR JSON as exported
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mirror_patient ON fhir_mirror(patient_id);
CREATE TABLE IF NOT EXISTS external_resources (
    id TEXT PRIMARY KEY,              -- FHIR resource id
    patient_id TEXT NOT NULL,
    kind TEXT NOT NULL,               -- outside-report | dicom-study | imaging-ai
    resource TEXT NOT NULL,           -- FHIR JSON (never the uploaded file or pixel data)
    source_sha256 TEXT,               -- hash of the uploaded file, for traceability
    summary TEXT,
    created_by TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_external_patient ON external_resources(patient_id);
-- Automatic image scanning (imaging_scanner.py): one row per PACS study. No pixel data, no PACS PatientID.
CREATE TABLE IF NOT EXISTS image_scan_studies (
    study_uid TEXT PRIMARY KEY,
    patient_id TEXT,                  -- FHIR patient id once matched
    status TEXT NOT NULL,             -- pending | scanned | no_model | unmatched | refused | failed | abandoned
    models TEXT,                      -- JSON: model names that ran
    findings INTEGER DEFAULT 0,
    detail TEXT,
    attempts INTEGER DEFAULT 0,       -- failures of THIS study (outages of the PACS/FHIR/vendor are not counted)
    instances INTEGER,                -- images in the study when last seen: more images later re-opens it
    first_seen TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
-- Model-based second reader (second_reader.py): one row per report read. No report text is stored.
CREATE TABLE IF NOT EXISTS second_reads (
    report_key TEXT PRIMARY KEY,      -- patient id | DiagnosticReport id
    patient_id TEXT NOT NULL,
    text_hash TEXT NOT NULL,          -- re-read only if the report text changes
    status TEXT NOT NULL,             -- read | failed
    items INTEGER DEFAULT 0,          -- actionable items the model quoted
    flags INTEGER DEFAULT 0,          -- of those, items no rule tracked (R058)
    model TEXT,
    detail TEXT,
    updated_at TEXT NOT NULL
);
-- Second reader in silent mode: suggestions for the quality team only, never part of the patient record.
-- A real miss judged urgent cannot be saved without a safety referral (fail toward a human).
CREATE TABLE IF NOT EXISTS second_reader_suggestions (
    id TEXT PRIMARY KEY,              -- hash of patient | report | category: one suggestion each
    patient_id TEXT NOT NULL,
    report_ref TEXT NOT NULL,
    report_kind TEXT,                 -- radiology | pathology
    report_date TEXT,
    category TEXT NOT NULL,
    quote TEXT NOT NULL,              -- the report's own words, checked to occur in it
    reason TEXT,
    model TEXT,
    created_at TEXT NOT NULL,
    verdict TEXT,                     -- real_miss | already_handled | not_needed | wrong_quote
    urgent INTEGER DEFAULT 0,
    safety_referral TEXT,
    note TEXT,
    reviewer TEXT,
    reviewed_at TEXT
);
CREATE TABLE IF NOT EXISTS image_scan_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    ok INTEGER NOT NULL,
    found INTEGER DEFAULT 0,
    scanned INTEGER DEFAULT 0,
    findings INTEGER DEFAULT 0,
    error TEXT
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    role TEXT,
    action TEXT NOT NULL,
    loop_key TEXT,
    detail TEXT,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);
"""


class WorkflowError(ValueError):
    """Raised when a workflow action is not allowed in the loop's current state."""


def loop_key(patient_id: str, rule_id: str, trigger_event_id: str) -> str:
    return f"{patient_id}|{rule_id}|{trigger_event_id}"


class LoopStore:
    def __init__(self, path: str = ":memory:", source_identity=None):
        self._lock = threading.RLock()
        self._savepoint_counter = 0
        self._db = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self._db.row_factory = sqlite3.Row
        self._source_identity = source_identity
        # Refuse source reassignment before DDL/WAL changes to a legacy database.
        from .source_identity import SourceIdentity, ERROR
        try:
            if source_identity is not None and not isinstance(source_identity, SourceIdentity):
                raise ValueError(ERROR)
            self._db.execute('BEGIN IMMEDIATE')
            tables = {r[0] for r in self._db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            bound = self._db.execute('SELECT namespace FROM source_compartment').fetchone() if 'source_compartment' in tables else None
            if bound:
                if source_identity is None or bound[0] != source_identity.key:
                    raise ValueError(ERROR)
            elif source_identity is not None:
                # Unknown historical provenance is never assigned retroactively.
                if tables - {'sqlite_sequence'}:
                    # Even an empty legacy schema may have an unscoped live
                    # connection. Only a new database can acquire this binding.
                    raise ValueError('Legacy source provenance requires independent reconciliation')
                self._db.execute('CREATE TABLE IF NOT EXISTS source_compartment (singleton INTEGER PRIMARY KEY CHECK(singleton=1), namespace TEXT NOT NULL, institution TEXT NOT NULL, source TEXT NOT NULL)')
                self._db.execute('INSERT INTO source_compartment VALUES (1,?,?,?)',
                                 (source_identity.key, source_identity.institution, source_identity.source))
            self._db.commit()
        except BaseException:
            self._db.rollback()
            self._db.close()
            raise
        with self._lock:
            # Many users at once: within this server, the lock serialises writes. WAL lets a second
            # process (a command-line ingest, a backup) read while the server writes, and the busy
            # timeout makes it wait its turn instead of failing with "database is locked".
            if path != ":memory:":
                self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.executescript(SCHEMA)
            # Databases created before a column existed
            cols = {r["name"] for r in self._db.execute("PRAGMA table_info(image_scan_studies)")}
            if "instances" not in cols:
                self._db.execute("ALTER TABLE image_scan_studies ADD COLUMN instances INTEGER")
            ingest_cols = {r["name"] for r in self._db.execute("PRAGMA table_info(ingest_runs)")}
            if "coverage" not in ingest_cols:
                self._db.execute("ALTER TABLE ingest_runs ADD COLUMN coverage TEXT")
            loop_cols = {r["name"] for r in self._db.execute("PRAGMA table_info(loops)")}
            if "ruleset_version" not in loop_cols:
                self._db.execute("ALTER TABLE loops ADD COLUMN ruleset_version TEXT")
            for col in ("basis", "basis_ko"):
                if col not in loop_cols:
                    self._db.execute(f"ALTER TABLE loops ADD COLUMN {col} TEXT")
            bound = self._db.execute('SELECT namespace FROM source_compartment WHERE singleton=1').fetchone() if self._db.execute("SELECT 1 FROM sqlite_master WHERE name='source_compartment'").fetchone() else None
            expected = source_identity.key if source_identity else None
            if (bound[0] if bound else None) != expected:
                self._db.rollback()
                self._db.close()
                raise ValueError('Source compartment changed during initialization')
            self._db.execute("CREATE TABLE IF NOT EXISTS source_originals (resource_type TEXT NOT NULL, logical_id TEXT NOT NULL, version_id TEXT NOT NULL, content_hash TEXT NOT NULL, full_url TEXT NOT NULL, resource TEXT NOT NULL, PRIMARY KEY(resource_type,logical_id,version_id,content_hash,full_url))")
            self._db.execute('CREATE TABLE IF NOT EXISTS source_resource_owners (resource_type TEXT NOT NULL, logical_id TEXT NOT NULL, patient_id TEXT NOT NULL, PRIMARY KEY(resource_type,logical_id))')
            self._db.commit()

    @property
    def source_identity(self):
        return self._source_identity

    def assert_source(self, identity):
        from .source_identity import ERROR
        if ((self.source_identity is None) != (identity is None) or
                (identity is not None and self.source_identity.key != identity.key)):
            raise ValueError(ERROR)

    def validate_resources(self, resources, patient_id=None):
        from .source_identity import validate_source_scope, ERROR
        validate_source_scope(resources, self.source_identity)
        if patient_id is not None:
            from .fhir_ingest import _resources, _patient_id, MAPPERS
            for r in _resources(resources):
                pid = r.get('id') if r.get('resourceType') == 'Patient' else _patient_id(r)
                if pid != patient_id and (pid or (self.source_identity is not None and r.get('resourceType') in MAPPERS)):
                    raise ValueError(ERROR)
        if self.source_identity is not None:
            from .source_identity import clinical_references
            from .fhir_ingest import resolved_resources, _patient_id
            for r in resolved_resources(resources, source_identity=self.source_identity):
                owner = r['id'] if r['resourceType'] == 'Patient' else _patient_id(r)
                if not owner:
                    continue
                for ref in clinical_references(r):
                    target = ref.split('/_history/')[0].split('/')
                    if len(target) != 2:
                        continue
                    with self._lock:
                        row = self._db.execute('SELECT patient_id FROM source_resource_owners WHERE resource_type=? AND logical_id=?', target).fetchone()
                    if row and row[0] != owner:
                        raise ValueError(ERROR)

    def _record_resource_owners(self, resources):
        if self.source_identity is None:
            return
        from .fhir_ingest import resolved_resources, _patient_id
        self.validate_resources(resources)  # Recheck persisted ownership under the write transaction.
        for resource in resolved_resources(resources, source_identity=self.source_identity):
            rtype, rid = resource['resourceType'], resource['id']
            pid = rid if rtype == 'Patient' else _patient_id(resource)
            if not pid:
                continue  # Never inherit ownership from a referring resource.
            existing = self._db.execute('SELECT patient_id FROM source_resource_owners WHERE resource_type=? AND logical_id=?', (rtype, rid)).fetchone()
            if existing and existing[0] != pid:
                raise ValueError('FHIR resource patient reassignment requires reconciliation')
            self._db.execute('INSERT OR IGNORE INTO source_resource_owners VALUES (?,?,?)', (rtype, rid, pid))

    def record_source_resources(self, resources):
        """Retain exact input resource objects/fullUrls; no clinical approval implied."""
        from .source_identity import entries, ERROR
        if self.source_identity is None:
            raise ValueError(ERROR)
        self.validate_resources(resources)
        with self._writing():
            self._record_resource_owners(resources)
            for e in entries(resources):
                r = e['resource']
                if not isinstance(r.get('id'), str) or not isinstance(r.get('resourceType'), str):
                    raise ValueError(ERROR)
                meta = r.get('meta') or {}
                if not isinstance(meta, dict):
                    raise ValueError(ERROR)
                version = meta.get('versionId') or ''
                if not isinstance(version, str):
                    raise ValueError(ERROR)
                content = json.dumps(r, ensure_ascii=False, sort_keys=True)
                digest = hashlib.sha256(content.encode()).hexdigest()
                self._db.execute('INSERT OR IGNORE INTO source_originals VALUES (?,?,?,?,?,?)',
                                 (r['resourceType'], r['id'], version, digest, e.get('fullUrl') or '', content))

    def source_resources(self):
        with self._lock:
            rows = self._db.execute('SELECT * FROM source_originals ORDER BY resource_type,logical_id,version_id,content_hash,full_url').fetchall()
        return [{**dict(r), 'resource': json.loads(r['resource']), 'source_namespace': self.source_identity.key if self.source_identity else None} for r in rows]

    # ── audit ────────────────────────────────────────────────────────────────
    @contextmanager
    def atomic(self):
        """Commit all local writes together, or roll them back, including nested writers.

        This is local SQLite atomicity only; external reads/inference cannot be
        rolled back. Callers must not send messages or write to an EHR here.
        The store lock and SQLite write lock are held until this scope exits.
        """
        with self._writing():
            yield self

    def staging_token(self) -> Tuple[int, int]:
        """Conservative concurrency guard, compared on this same connection.

        data_version detects commits from other connections; total_changes
        detects local writes (including a rolled-back attempt). Any intervening
        write requires restaging rather than overwriting newer clinical evidence.
        """
        with self._lock:
            return (self._db.execute("PRAGMA data_version").fetchone()[0], self._db.total_changes)

    @contextmanager
    def _writing(self):
        """A write transaction, with savepoints for nested operation isolation.

        BEGIN IMMEDIATE takes SQLite's write lock before reads that determine a
        write. Inner methods release their savepoint without committing their
        caller's transaction; a caught inner failure rolls back only that scope.
        """
        with self._lock:
            if self.source_identity is not None:
                row = self._db.execute('SELECT namespace FROM source_compartment WHERE singleton=1').fetchone()
                if not row or row[0] != self.source_identity.key:
                    raise ValueError('Source compartment is inconsistent')
            outer = not self._db.in_transaction
            savepoint = None
            if outer:
                self._db.execute("BEGIN IMMEDIATE")
            else:
                self._savepoint_counter += 1
                savepoint = f"clinloop_write_{self._savepoint_counter}"
                self._db.execute(f"SAVEPOINT {savepoint}")
            try:
                yield
                if outer:
                    self._db.commit()
                else:
                    self._db.execute(f"RELEASE SAVEPOINT {savepoint}")
            except BaseException:
                if outer:
                    self._db.rollback()
                else:
                    self._db.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                    self._db.execute(f"RELEASE SAVEPOINT {savepoint}")
                raise

    def _audit(self, actor: str, role: str, action: str, key: Optional[str], detail: Dict,
               at: Optional[datetime] = None) -> None:
        if not self._db.in_transaction:            # take the write lock before reading the chain head
            self._db.execute("BEGIN IMMEDIATE")
        row = self._db.execute("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1").fetchone()
        prev = row["hash"] if row else "GENESIS"
        ts = (at or utc_now()).isoformat()
        if self.source_identity is not None:
            detail = {**detail, 'source_identity': self.source_identity.descriptor()}
        body = json.dumps({"ts": ts, "actor": actor, "role": role, "action": action,
                           "loop_key": key, "detail": detail, "prev": prev},
                          sort_keys=True, ensure_ascii=False, default=str)
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
        self._db.execute(
            "INSERT INTO audit_log (ts, actor, role, action, loop_key, detail, prev_hash, hash) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (ts, actor, role, action, key, json.dumps(detail, ensure_ascii=False, default=str), prev, digest))

    def record_audit(self, actor: str, role: str, action: str, key: Optional[str], detail: Dict) -> None:
        """Add one entry to the hash-chained audit log (for events outside the loop workflow)."""
        with self._writing():
            self._audit(actor, role, action, key, detail)

    def claim_cds_token(self, issuer: str, nonce: str, expires_at: float, now: float) -> bool:
        """Atomically consume a verified CDS nonce across workers sharing this DB.

        Store a digest only, never a bearer token or raw nonce. Independent server
        databases need a shared replay store; process-local caches are insufficient.
        """
        digest = hashlib.sha256(json.dumps([issuer, nonce], separators=(",", ":")).encode()).hexdigest()
        with self._writing():
            self._db.execute("DELETE FROM cds_replay_tokens WHERE expires_at < ?", (now,))
            cursor = self._db.execute("INSERT OR IGNORE INTO cds_replay_tokens (digest, expires_at) VALUES (?,?)",
                                      (digest, expires_at))
            return cursor.rowcount == 1

    # ── access log: reads of patient data ────────────────────────────────────
    ACCESS_REPEAT_SECONDS = 600

    @staticmethod
    def _access_body(r: Dict, prev: str) -> str:
        return json.dumps({"ts": r["ts"], "actor": r["actor"], "role": r["role"], "action": r["action"],
                           "patients": json.loads(r["patients"]), "client": r["client"],
                           "detail": json.loads(r["detail"] or "{}"), "prev": prev},
                          sort_keys=True, ensure_ascii=False, default=str)

    def record_access(self, actor: str, role: str, action: str, patients: Iterable[str],
                      client: Optional[str] = None, detail: Optional[Dict] = None,
                      now: Optional[datetime] = None) -> bool:
        """Record that `actor` saw or processed these patients' data. Returns False when the same
        view by the same person from the same place was already recorded in the last
        ACCESS_REPEAT_SECONDS (the worklist refreshes itself, and each loop's messages, every 30 seconds)."""
        now = now or utc_now()
        if self.source_identity is not None:
            detail = {**(detail or {}), 'source_identity': self.source_identity.descriptor()}
        row = {"ts": now.isoformat(), "actor": actor, "role": role, "action": action,
               "patients": json.dumps(sorted({str(p) for p in patients if p}), ensure_ascii=False),
               "client": client, "detail": json.dumps(detail or {}, ensure_ascii=False, default=str)}
        with self._writing():
            since = (now - timedelta(seconds=self.ACCESS_REPEAT_SECONDS)).isoformat()
            if self._db.execute(
                    "SELECT 1 FROM access_log WHERE actor=? AND action=? AND patients=? AND client IS ? AND detail=? "
                    "AND ts>? LIMIT 1", (actor, action, row["patients"], client, row["detail"], since)).fetchone():
                return False
            head = self._db.execute("SELECT hash FROM access_log ORDER BY id DESC LIMIT 1").fetchone()
            prev = head["hash"] if head else "GENESIS"
            digest = hashlib.sha256(self._access_body(row, prev).encode("utf-8")).hexdigest()
            self._db.execute(
                "INSERT INTO access_log (ts, actor, role, action, patients, client, detail, prev_hash, hash) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (row["ts"], actor, role, action, row["patients"], client, row["detail"], prev, digest))
        return True

    def access_log(self, patient_id: Optional[str] = None, actor: Optional[str] = None,
                   since: Optional[str] = None, limit: int = 500, with_hash: bool = False) -> List[Dict]:
        """Access records, newest first: by patient (whose data was seen), by person, or since a time.
        ``with_hash`` adds each entry's chain hashes (for the AuditEvent export)."""
        sql, args = "SELECT * FROM access_log WHERE 1=1", []
        if patient_id:
            sql += " AND patients LIKE ? ESCAPE '\\'"
            args.append('%"' + patient_id.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + '"%')
        if actor:
            sql += " AND actor=?"
            args.append(actor)
        if since:
            sql += " AND ts>=?"
            args.append(since)
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        with self._lock:
            rows = self._db.execute(sql, args).fetchall()
        keys = ("id", "ts", "actor", "role", "action", "client") + (("prev_hash", "hash") if with_hash else ())
        return [{**{k: r[k] for k in keys},
                 "patients": json.loads(r["patients"]), "detail": json.loads(r["detail"] or "{}")} for r in rows]

    def verify_access_chain(self) -> bool:
        """Recompute stored links; unreadable or altered records fail verification.

        Without an external trusted anchor, deletion of the tail or a complete
        rewrite/re-hash cannot be detected by this local chain alone.
        """
        with self._lock:
            try:
                prev = "GENESIS"
                for r in self._db.execute("SELECT * FROM access_log ORDER BY id"):
                    if r["prev_hash"] != prev or \
                            hashlib.sha256(self._access_body(dict(r), prev).encode("utf-8")).hexdigest() != r["hash"]:
                        return False
                    prev = r["hash"]
                return True
            except (sqlite3.DatabaseError, ValueError, TypeError, UnicodeError):
                return False

    def audit_trail(self, key: Optional[str] = None, limit: int = 200) -> List[Dict]:
        with self._lock:
            if key:
                rows = self._db.execute("SELECT * FROM audit_log WHERE loop_key=? ORDER BY id", (key,))
            else:
                rows = self._db.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))
            return [{**dict(r), "detail": json.loads(r["detail"] or "{}")} for r in rows]

    def verify_audit_chain(self) -> bool:
        """Recompute stored links; fail closed on unreadable records.

        This is tamper evidence, not immutable storage. An external trusted
        anchor is needed to detect tail truncation or a complete re-hash.
        """
        with self._lock:
            try:
                prev = "GENESIS"
                for r in self._db.execute("SELECT * FROM audit_log ORDER BY id"):
                    body = json.dumps({"ts": r["ts"], "actor": r["actor"], "role": r["role"],
                                       "action": r["action"], "loop_key": r["loop_key"],
                                       "detail": json.loads(r["detail"] or "{}"), "prev": prev},
                                      sort_keys=True, ensure_ascii=False, default=str)
                    if r["prev_hash"] != prev or hashlib.sha256(body.encode("utf-8")).hexdigest() != r["hash"]:
                        return False
                    prev = r["hash"]
                return True
            except (sqlite3.DatabaseError, ValueError, TypeError, UnicodeError):
                return False

    # ── governance: rule sign-off and configuration approval ─────────────────
    REVIEW_DECISIONS = ("approve", "reject", "request_changes")

    def add_rule_review(self, rule_id: str, rule_hash: str, decision: str, reviewer: str, role: str,
                        specialty: str, note: str = "") -> Dict:
        if decision not in self.REVIEW_DECISIONS:
            raise WorkflowError(f"decision must be one of {', '.join(self.REVIEW_DECISIONS)}")
        if not specialty.strip():
            raise WorkflowError("The reviewer's specialty is required")
        if decision != "approve" and len(note.strip()) < 5:
            raise WorkflowError("Explain a rejection or change request (at least 5 characters)")
        now = utc_now().isoformat()
        with self._writing():
            cur = self._db.execute(
                "INSERT INTO rule_reviews (rule_id, rule_hash, decision, reviewer, role, specialty, note, decided_at) "
                "VALUES (?,?,?,?,?,?,?,?)", (rule_id, rule_hash, decision, reviewer, role, specialty.strip(), note, now))
            self._audit(reviewer, role, f"rule_review:{decision}", None,
                        {"rule_id": rule_id, "rule_hash": rule_hash, "specialty": specialty.strip(), "note": note})
            return dict(self._db.execute("SELECT * FROM rule_reviews WHERE id=?", (cur.lastrowid,)).fetchone())

    def rule_reviews(self, rule_id: Optional[str] = None) -> List[Dict]:
        with self._lock:
            if rule_id:
                rows = self._db.execute("SELECT * FROM rule_reviews WHERE rule_id=? ORDER BY id", (rule_id,))
            else:
                rows = self._db.execute("SELECT * FROM rule_reviews ORDER BY id")
            return [dict(r) for r in rows]

    def add_config_approval(self, kind: str, content_hash: str, approver: str, role: str,
                            title: str, note: str = "") -> Dict:
        if not title.strip():
            raise WorkflowError("The approver's title (e.g. Chair of Radiology) is required")
        now = utc_now().isoformat()
        with self._writing():
            cur = self._db.execute(
                "INSERT INTO config_approvals (kind, content_hash, approver, role, title, note, decided_at) "
                "VALUES (?,?,?,?,?,?,?)", (kind, content_hash, approver, role, title.strip(), note, now))
            self._audit(approver, role, f"config_approval:{kind}", None,
                        {"content_hash": content_hash, "title": title.strip(), "note": note})
            return dict(self._db.execute("SELECT * FROM config_approvals WHERE id=?", (cur.lastrowid,)).fetchone())

    def latest_config_approval(self, kind: str) -> Optional[Dict]:
        with self._lock:
            r = self._db.execute("SELECT * FROM config_approvals WHERE kind=? ORDER BY id DESC LIMIT 1",
                                 (kind,)).fetchone()
        return dict(r) if r else None

    # ── resources added outside the FHIR feed (uploads, imaging AI) ──────────
    def add_external_resource(self, resource: Dict, kind: str, actor: str, role: str,
                              source_sha256: Optional[str] = None, summary: str = "") -> None:
        if self.source_identity is not None and kind not in {'second-reader', 'clinical-note'}:
            raise WorkflowError('External source/patient linkage requires human reconciliation')
        self.validate_resources([resource])
        ref = str((resource.get("subject") or {}).get("reference", ""))
        if not ref.startswith("Patient/") or ref.count("/") != 1 or not resource.get("id"):
            raise WorkflowError("External resource needs an id and a subject of the form Patient/<id>")
        pid = ref.split("/", 1)[1]
        # Keyed by patient AND resource id: a vendor or file id reused for another patient never
        # overwrites or moves this patient's record
        row_id = f"{pid}|{resource['resourceType']}/{resource['id']}"
        now = utc_now().isoformat()
        with self._writing():
            self._record_resource_owners([resource])
            self._db.execute(
                "INSERT INTO external_resources (id, patient_id, kind, resource, source_sha256, summary, created_by, created_at) "
                "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET resource=excluded.resource, "
                "summary=excluded.summary, created_by=excluded.created_by, created_at=excluded.created_at",
                (row_id, pid, kind, json.dumps(resource, ensure_ascii=False), source_sha256, summary, actor, now))
            self._audit(actor, role, f"external_resource:{kind}", None,
                        {"patient_id": pid, "resource": f"{resource.get('resourceType')}/{resource['id']}",
                         "source_sha256": source_sha256, "summary": summary})

    def external_resources(self, patient_id: str) -> List[Dict]:
        with self._lock:
            rows = self._db.execute("SELECT resource FROM external_resources WHERE patient_id=? ORDER BY created_at",
                                    (patient_id,)).fetchall()
        return [json.loads(r["resource"]) for r in rows]

    def external_resource_list(self, patient_id: str) -> List[Dict]:
        with self._lock:
            rows = self._db.execute("SELECT id, patient_id, kind, source_sha256, summary, created_by, created_at "
                                    "FROM external_resources WHERE patient_id=? ORDER BY created_at DESC", (patient_id,))
            return [dict(r) for r in rows]

    def save_snapshot(self, patient_id: str, resources: List[Dict]) -> None:
        self.validate_resources(resources, patient_id)
        with self._writing():
            self._record_resource_owners(resources)
            self._db.execute("INSERT INTO patient_snapshots (patient_id, resources, updated_at) VALUES (?,?,?) "
                             "ON CONFLICT(patient_id) DO UPDATE SET resources=excluded.resources, updated_at=excluded.updated_at",
                             (patient_id, json.dumps(resources, ensure_ascii=False), utc_now().isoformat()))

    def snapshot(self, patient_id: str) -> List[Dict]:
        with self._lock:
            r = self._db.execute("SELECT resources FROM patient_snapshots WHERE patient_id=?", (patient_id,)).fetchone()
        return json.loads(r["resources"]) if r else []

    # ── rule monitoring ──────────────────────────────────────────────────────
    def monitor_state(self) -> Dict[str, Dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM rule_monitor").fetchall()
        return {r["rule_id"]: {**dict(r), "metrics": json.loads(r["metrics"] or "{}")} for r in rows}

    def paused_rules(self) -> set:
        with self._lock:
            return {r[0] for r in self._db.execute("SELECT rule_id FROM rule_monitor WHERE state='paused'")}

    def set_monitor_state(self, rule_id: str, state: str, reason: str, metrics: Dict, actor: str, role: str = "system",
                          cooldown_until: Optional[str] = None, note: str = "") -> Dict:
        if state not in ("ok", "paused", "flagged"):
            raise WorkflowError("Monitor state must be ok, paused or flagged")
        now = utc_now().isoformat()
        with self._writing():
            self._db.execute(
                "INSERT INTO rule_monitor (rule_id, state, reason, metrics, changed_at, changed_by, cooldown_until) "
                "VALUES (?,?,?,?,?,?,?) ON CONFLICT(rule_id) DO UPDATE SET state=excluded.state, reason=excluded.reason, "
                "metrics=excluded.metrics, changed_at=excluded.changed_at, changed_by=excluded.changed_by, "
                "cooldown_until=excluded.cooldown_until",
                (rule_id, state, reason, json.dumps(metrics, ensure_ascii=False), now, actor, cooldown_until))
            self._audit(actor, role, {"paused": "rule_paused", "flagged": "rule_flagged", "ok": "rule_resumed"}[state],
                        None, {"rule_id": rule_id, "reason": reason, "metrics": metrics, "note": note})
        return self.monitor_state()[rule_id]

    def rule_activity(self, since: str) -> List[Dict]:
        """Loop openings and clinicians' decisions since `since`, for rule monitoring: rule, action, time,
        defer reason. Read from the audit log, so the figures match the record."""
        with self._lock:
            rows = self._db.execute(
                "SELECT ts, action, loop_key, detail FROM audit_log WHERE ts>=? AND action IN "
                "('loop_opened','defer','close') AND loop_key IS NOT NULL", (since,)).fetchall()
        out = []
        for r in rows:
            parts = r["loop_key"].split("|")
            if len(parts) < 3:
                continue
            detail = json.loads(r["detail"] or "{}")
            out.append({"rule_id": parts[1], "action": r["action"], "ts": r["ts"], "reason": detail.get("reason")})
        return out

    def loop_audit_events(self, actions: Sequence[str]) -> List[Dict]:
        """Audit entries of the given actions that concern a loop, oldest first (for outcome measures)."""
        marks = ",".join("?" * len(actions))
        with self._lock:
            rows = self._db.execute(f"SELECT ts, role, action, loop_key, detail FROM audit_log WHERE action IN ({marks}) "
                                    "AND loop_key IS NOT NULL ORDER BY id", tuple(actions)).fetchall()
        return [{"ts": r["ts"], "role": r["role"], "action": r["action"], "loop_key": r["loop_key"],
                 "detail": json.loads(r["detail"] or "{}")} for r in rows]

    def first_loop_opened(self) -> Dict[str, str]:
        """{rule id: time its first loop opened}: how much history the monitor has for each rule."""
        out: Dict[str, str] = {}
        with self._lock:
            for r in self._db.execute("SELECT loop_key, MIN(ts) AS first FROM audit_log WHERE action='loop_opened' "
                                      "AND loop_key IS NOT NULL GROUP BY loop_key"):
                parts = r["loop_key"].split("|")
                if len(parts) >= 3 and (parts[1] not in out or r["first"] < out[parts[1]]):
                    out[parts[1]] = r["first"]   # loop key: patient | rule | trigger (FHIR ids hold no "|")
        return out

    # ── silent run (pilot) ───────────────────────────────────────────────────
    def note_patients(self, patient_ids: Iterable[str]) -> None:
        """Patients the engine evaluated: the denominator for rates per 1,000 patients."""
        now = utc_now().isoformat()
        ids = [p for p in set(patient_ids) if p]
        if not ids:
            return
        with self._writing():
            self._db.executemany("INSERT INTO monitored_patients (patient_id, first_seen, last_seen) VALUES (?,?,?) "
                                 "ON CONFLICT(patient_id) DO UPDATE SET last_seen=excluded.last_seen",
                                 [(p, now, now) for p in ids])

    def monitored_patient_count(self) -> int:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM monitored_patients").fetchone()[0]

    def pilot_samples(self) -> List[Dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute("SELECT * FROM pilot_samples ORDER BY sampled_at, loop_key")]

    def add_pilot_samples(self, rows: List[Dict], actor: str) -> int:
        now = utc_now().isoformat()
        with self._writing():
            for r in rows:
                self._db.execute("INSERT OR IGNORE INTO pilot_samples (loop_key, week, week_candidates, rule_id, "
                                 "sampled_at, sampled_by) VALUES (?,?,?,?,?,?)",
                                 (r["loop_key"], r["week"], r["week_candidates"], r["rule_id"], now, actor))
            if rows:
                self._audit(actor, "admin", "pilot_sampled", None,
                            {"week": rows[0]["week"], "loops": len(rows), "candidates": rows[0]["week_candidates"]})
        return len(rows)

    def pilot_reviews(self, loop_key: Optional[str] = None) -> List[Dict]:
        with self._lock:
            if loop_key:
                rows = self._db.execute("SELECT * FROM pilot_reviews WHERE loop_key=? ORDER BY id", (loop_key,))
            else:
                rows = self._db.execute("SELECT * FROM pilot_reviews ORDER BY id")
            return [dict(r) for r in rows]

    def add_pilot_review(self, row: Dict, actor: str, role: str) -> Dict:
        with self._writing():
            if not self._db.execute("SELECT 1 FROM pilot_samples WHERE loop_key=?", (row["loop_key"],)).fetchone():
                raise WorkflowError("This loop is not in the pilot sample")
            try:
                self._db.execute(
                    "INSERT INTO pilot_reviews (loop_key, reviewer, truly_open, usual_care, important, urgent, "
                    "safety_referral, note, ruleset_version, reviewed_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (row["loop_key"], actor, row["truly_open"], row["usual_care"], row["important"], int(row["urgent"]),
                     row.get("safety_referral") or None, row.get("note") or None, row.get("ruleset_version"),
                     utc_now().isoformat()))
            except sqlite3.IntegrityError:
                raise WorkflowError("You have already reviewed this loop") from None
            self._audit(actor, role, "pilot_reviewed", row["loop_key"],
                        {"truly_open": row["truly_open"], "usual_care": row["usual_care"],
                         "important": row["important"], "urgent": bool(row["urgent"])})
            if row.get("safety_referral"):
                self._audit(actor, role, "safety_referral", row["loop_key"], {"referral": row["safety_referral"]})
        return self.pilot_reviews(row["loop_key"])[-1]

    # ── single sign-on users ─────────────────────────────────────────────────
    def remember_sso_user(self, name: str, role: str) -> None:
        with self._writing():
            self._db.execute("INSERT INTO sso_users (name, role, last_seen) VALUES (?,?,?) ON CONFLICT(name) "
                             "DO UPDATE SET role=excluded.role, last_seen=excluded.last_seen",
                             (name, role, utc_now().isoformat()))

    def sso_users(self, active_days: int = 180) -> Dict[str, str]:
        """{name: role} of people who signed in through the identity provider recently. Their role is the
        one from their last sign-in; someone who left stops appearing after `active_days`."""
        since = (utc_now() - timedelta(days=active_days)).isoformat()
        with self._lock:
            return {r["name"]: r["role"] for r in
                    self._db.execute("SELECT name, role FROM sso_users WHERE last_seen>=?", (since,))}

    # ── Bulk FHIR mirror ─────────────────────────────────────────────────────
    def mirror_upsert(self, rows: Iterable[Tuple[str, Optional[str], str, Dict]]) -> int:
        """Store exported resources: (resource type, patient id, resource id, resource). Later exports
        replace earlier versions of the same resource."""
        now = utc_now().isoformat()
        n = 0
        with self._writing():
            for rtype, pid, rid, resource in rows:
                self.validate_resources([resource], pid)
                self._record_resource_owners([resource])
                prior = self._db.execute("SELECT patient_id FROM fhir_mirror WHERE resource_key=?",
                                         (f"{rtype}/{rid}",)).fetchone()
                if prior is not None and prior["patient_id"] != pid:
                    # A reassignment can invalidate previously recorded follow-up evidence.
                    # Do not silently migrate it until clinical reconciliation is supported.
                    raise ValueError("FHIR resource patient reassignment requires reconciliation")
                self._db.execute(
                    "INSERT INTO fhir_mirror (resource_key, patient_id, resource_type, resource, updated_at) "
                    "VALUES (?,?,?,?,?) ON CONFLICT(resource_key) DO UPDATE SET patient_id=excluded.patient_id, "
                    "resource=excluded.resource, updated_at=excluded.updated_at",
                    (f"{rtype}/{rid}", pid, rtype, json.dumps(resource, ensure_ascii=False), now))
                n += 1
        return n

    def mirror_history(self, patient_id: str) -> List[Dict]:
        with self._lock:
            rows = self._db.execute("SELECT resource FROM fhir_mirror WHERE patient_id=? ORDER BY resource_key",
                                    (patient_id,)).fetchall()
        return [json.loads(r["resource"]) for r in rows]

    def mirror_size(self) -> int:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM fhir_mirror").fetchone()[0]

    def external_patients(self) -> List[str]:
        with self._lock:
            return [r[0] for r in self._db.execute("SELECT DISTINCT patient_id FROM external_resources")]

    # ── ingest detections ────────────────────────────────────────────────────
    def upsert_detections(self, detections: Iterable[Any],
                          strata: Optional[Dict[str, Dict]] = None, actor: str = "engine",
                          default_owner: str = "unassigned") -> Dict[str, int]:
        """
        Record the engine's view of each loop. A loop's key is
        patient | rule | trigger event, so it is stable across runs.
        `strata` maps patient_id → equity attributes (age group, insurance,
        language) used to stratify the open-loop rate.
        Returns counts of new / updated / resolved loops.
        """
        counts = {"new": 0, "updated": 0, "resolved_by_engine": 0}
        now = utc_now().isoformat()
        strata = strata or {}
        from .governance import ruleset_version
        ruleset = ruleset_version()
        with self._writing():
            for d in detections:
                namespace = getattr(d, 'source_namespace', None)
                expected = self.source_identity.key if self.source_identity else None
                if namespace != expected:
                    raise ValueError('Detection source namespace is unresolved or mismatched')
                key = loop_key(d.patient_id, d.rule_id, d.trigger_event_id or d.trigger_time)
                existing = self._db.execute("SELECT * FROM loops WHERE loop_key=?", (key,)).fetchone()
                fields = {
                    "rule_name": d.rule_name, "severity": d.severity, "trigger_event": d.trigger_event,
                    "trigger_time": d.trigger_time, "deadline": d.deadline, "engine_status": d.loop_status,
                    "risk_score": d.risk_score, "clock_state": d.clock_state, "missing_step": d.missing_step,
                    "recommended_action": d.recommended_action,
                    "explanation": json.dumps(d.explanation, ensure_ascii=False),
                    "evidence_chain": json.dumps(d.evidence_chain, ensure_ascii=False),
                    "basis": json.dumps(getattr(d, "basis", []) or [], ensure_ascii=False),
                    "basis_ko": json.dumps(getattr(d, "basis_ko", []) or [], ensure_ascii=False),
                    "last_seen": now, "updated_at": now, "ruleset_version": ruleset,
                }
                if existing is None:
                    workflow = "new" if d.loop_status in ACTION_NEEDED_STATUSES else "resolved_by_engine"
                    self._db.execute(
                        f"INSERT INTO loops (loop_key, patient_id, rule_id, workflow_state, owner, strata, first_seen, "
                        f"{', '.join(fields)}) VALUES (?,?,?,?,?,?,?,{', '.join('?' * len(fields))})",
                        (key, d.patient_id, d.rule_id, workflow, default_owner,
                         json.dumps(strata.get(d.patient_id, {}), ensure_ascii=False), now, *fields.values()))
                    if workflow == "new":
                        counts["new"] += 1
                        self._audit(actor, "system", "loop_opened", key,
                                    {"rule_id": d.rule_id, "engine_status": d.loop_status, "deadline": d.deadline,
                                     "ruleset": ruleset})
                    continue

                if (d.loop_status in FOLLOWUP_FOUND_STATUSES
                        and existing["workflow_state"] in ACTIVE_WORKFLOW_STATES + ("deferred",)):
                    fields["workflow_state"] = "resolved_by_engine"
                    counts["resolved_by_engine"] += 1
                    self._audit(actor, "system", "loop_resolved_by_record", key,
                                {"evidence": "required follow-up found in the record",
                                 "on_time": d.loop_status == LoopStatus.CLOSED.value, "ruleset": ruleset})
                    self._withdraw_drafts(key, actor, "required follow-up found in the record")
                elif (d.loop_status in ACTION_NEEDED_STATUSES
                      and existing["workflow_state"] == "resolved_by_engine"):
                    # The record changed (e.g. a follow-up was cancelled): reopen
                    fields["workflow_state"] = "new"
                    # A newly active episode needs a fresh escalation path.
                    # Never revive an old message based on superseded evidence.
                    fields.update(escalation_level=0, last_escalated_at=None,
                                  defer_reason=None, defer_note=None, defer_until=None)
                    self._withdraw_drafts(key, actor, "loop reopened after record changed")
                    self._audit(actor, "system", "loop_reopened", key,
                                {"engine_status": d.loop_status, "ruleset": ruleset})
                counts["updated"] += 1
                self._db.execute(
                    f"UPDATE loops SET {', '.join(f'{k}=?' for k in fields)} WHERE loop_key=?",
                    (*fields.values(), key))
        return counts

    # ── read ─────────────────────────────────────────────────────────────────
    def _row(self, r: sqlite3.Row) -> Dict:
        d = dict(r)
        if self.source_identity is not None:
            d['source_namespace'] = self.source_identity.key
        for k in ("explanation", "evidence_chain", "basis", "basis_ko", "strata"):
            d[k] = json.loads(d[k]) if d.get(k) else ([] if k != "strata" else {})
        d["escalated_to"] = ESCALATION_CHAIN[min(d["escalation_level"], len(ESCALATION_CHAIN) - 1)]
        return d

    def get(self, key: str) -> Dict:
        with self._lock:
            r = self._db.execute("SELECT * FROM loops WHERE loop_key=?", (key,)).fetchone()
        if r is None:
            raise KeyError(key)
        return self._row(r)

    def worklist(self, owner: Optional[str] = None, include_inactive: bool = False,
                 now: Optional[datetime] = None, patient_id: Optional[str] = None) -> List[Dict]:
        """
        Active loops, most dangerous first: severity, then overdue, then risk.
        Deferred loops come back once their until-date passes.
        """
        now_iso = (now or utc_now()).isoformat()
        with self._lock:
            if patient_id is not None:
                cursor = self._db.execute("SELECT * FROM loops WHERE patient_id=?", (patient_id,))
            else:
                cursor = self._db.execute("SELECT * FROM loops")
            rows = [self._row(r) for r in cursor]
        out = []
        for r in rows:
            expired_deferral = (r["workflow_state"] == "deferred" and r["defer_until"]
                                and r["defer_until"] <= now_iso)
            active = r["workflow_state"] in ACTIVE_WORKFLOW_STATES or expired_deferral
            if not include_inactive and not active:
                continue
            if owner and r["owner"] != owner:
                continue
            r["deferral_expired"] = bool(expired_deferral)
            out.append(r)
        sev_rank = {"critical": 0, "high": 1, "moderate": 2, "low": 3}
        out.sort(key=lambda r: (
            r["workflow_state"] not in ACTIVE_WORKFLOW_STATES and not r["deferral_expired"],
            sev_rank.get(r["severity"], 4),
            r["clock_state"] != "BLACK",
            -(r["risk_score"] or 0),
        ))
        return out

    # ── clinician actions ────────────────────────────────────────────────────
    def _transition(self, key: str, actor: str, role: str, action: str,
                    allowed_from: Iterable[str], updates: Dict, detail: Dict,
                    extra: Optional[Callable[[Dict], Dict]] = None, also: Optional[Callable[[], None]] = None) -> Dict:
        """``extra(loop)`` adds updates that depend on the loop's current row, read under the same lock;
        ``also()`` runs further statements in the same transaction."""
        with self._writing():
            loop = self.get(key)
            if loop["workflow_state"] not in allowed_from:
                raise WorkflowError(f"Cannot {action} a loop in state '{loop['workflow_state']}'")
            if extra:
                more = extra(loop)
                updates, detail = {**updates, **more}, {**detail, **more}
            updates = {**updates, "updated_at": utc_now().isoformat()}
            self._db.execute(f"UPDATE loops SET {', '.join(f'{k}=?' for k in updates)} WHERE loop_key=?",
                             (*updates.values(), key))
            self._audit(actor, role, action, key, detail)
            if also:
                also()
            return self.get(key)

    def acknowledge(self, key: str, actor: str, role: str = "clinician") -> Dict:
        """Take the next step: an unassigned loop becomes the acknowledger's (an assigned one keeps its owner)."""
        return self._transition(key, actor, role, "acknowledge", ("new", "deferred"),
                                {"workflow_state": "acknowledged"}, {},
                                extra=lambda loop: {"owner": actor} if loop["owner"] == "unassigned" else {})

    def assign(self, key: str, owner: str, actor: str, role: str = "admin") -> Dict:
        return self._transition(key, actor, role, "assign", ACTIVE_WORKFLOW_STATES + ("deferred",),
                                {"owner": owner, "escalation_level": 0}, {"owner": owner})

    def defer(self, key: str, actor: str, reason_code: str, note: str = "",
              until: Optional[str] = None, role: str = "clinician") -> Dict:
        if reason_code not in DEFER_REASONS:
            raise WorkflowError(f"Unknown reason '{reason_code}'. Use one of: {', '.join(DEFER_REASONS)}")
        if reason_code in REASONS_REQUIRING_NOTE and not note.strip():
            raise WorkflowError(f"A note is required for reason '{reason_code}'")
        if until:
            # Stored as ISO and compared as text: anything else ("zzzz") would hide the loop for ever
            try:
                when = normalize_timestamp(until)
            except (ValueError, TypeError):
                raise WorkflowError(f"Resurface date '{str(until)[:40]}' is not a date")
            if when > utc_now() + timedelta(days=MAX_DEFER_DAYS):     # a past date simply resurfaces at once
                raise WorkflowError(f"Resurface date must be within {MAX_DEFER_DAYS} days")
            until = when.isoformat()
        return self._transition(key, actor, role, "defer", ACTIVE_WORKFLOW_STATES,
                                {"workflow_state": "deferred", "defer_reason": reason_code,
                                 "defer_note": note, "defer_until": until},
                                {"reason": reason_code, "note": note, "until": until},
                                also=lambda: self._withdraw_drafts(key, actor, "loop deferred"))

    def close(self, key: str, actor: str, evidence: str, role: str = "clinician") -> Dict:
        if not evidence or len(evidence.strip()) < 5:
            raise WorkflowError("Closure requires evidence of the completed follow-up (e.g. order or visit reference)")
        return self._transition(key, actor, role, "close", ACTIVE_WORKFLOW_STATES + ("deferred",),
                                {"workflow_state": "closed_by_clinician", "closure_evidence": evidence},
                                {"evidence": evidence},
                                also=lambda: self._withdraw_drafts(key, actor, "loop closed"))

    def supersede_sources(self, superseded: Dict[str, str], actor: str = "engine") -> int:
        """
        Retire loops opened by a draft report that a released version now replaces
        (fhir_ingest.superseded_reports: {old source: new source}). The released version's loop for
        the same rule takes over what clinicians already did: owner, acknowledgement, deferral,
        escalation level. When the released version no longer carries the obligation, the old loop
        stays on the worklist for a clinician to confirm the change (see REPORT_REVISED_STEP).
        Returns the number of loops retired.
        """
        retired = 0
        carried = ("owner", "workflow_state", "defer_reason", "defer_note", "defer_until",
                   "escalation_level", "last_escalated_at")

        def like(source: str) -> str:
            return "%|" + source.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + ":%"
        with self._writing():
            for old_src, new_src in superseded.items():
                old_rows = self._db.execute(
                    "SELECT * FROM loops WHERE loop_key LIKE ? ESCAPE '\\' AND workflow_state IN (?,?,?)",
                    (like(old_src), *ACTIVE_WORKFLOW_STATES, "deferred")).fetchall()
                for old in old_rows:
                    new = self._db.execute(
                        "SELECT * FROM loops WHERE patient_id=? AND rule_id=? AND loop_key LIKE ? ESCAPE '\\'",
                        (old["patient_id"], old["rule_id"], like(new_src))).fetchone()
                    now = utc_now().isoformat()
                    if new is None:
                        # The released report no longer carries this obligation. A finding that changed between
                        # the preliminary and the final read is itself a safety event (the patient may already
                        # have been treated on the preliminary): a clinician confirms it before the loop closes.
                        step, action = ((RESULT_REVISED_STEP, RESULT_REVISED_ACTION) if old_src.startswith("Observation/")
                                        else (REPORT_REVISED_STEP, REPORT_REVISED_ACTION))
                        if old["missing_step"] == step:
                            continue
                        self._db.execute(
                            "UPDATE loops SET engine_status=?, missing_step=?, recommended_action=?, updated_at=? "
                            "WHERE loop_key=?",
                            (LoopStatus.ABSTAIN.value, step, action, now, old["loop_key"]))
                        self._audit(actor, "system", "report_revised", old["loop_key"],
                                    {"released_report": new_src,
                                     "note": "the released version no longer carries this obligation"})
                        continue
                    if new["workflow_state"] == "new" and old["workflow_state"] != "new":
                        take = {k: old[k] for k in carried}
                        take["escalation_level"] = max(old["escalation_level"] or 0, new["escalation_level"] or 0)
                        self._db.execute(f"UPDATE loops SET {', '.join(f'{k}=?' for k in take)}, updated_at=? "
                                         "WHERE loop_key=?", (*take.values(), now, new["loop_key"]))
                        self._audit(actor, "system", "loop_carried_over", new["loop_key"],
                                    {"from": old["loop_key"], "workflow_state": old["workflow_state"],
                                     "owner": old["owner"]})
                    elif new["owner"] == "unassigned" and old["owner"] != "unassigned":
                        self._db.execute("UPDATE loops SET owner=?, updated_at=? WHERE loop_key=?",
                                         (old["owner"], now, new["loop_key"]))
                    self._db.execute("UPDATE loops SET workflow_state='superseded', updated_at=? WHERE loop_key=?",
                                     (now, old["loop_key"]))
                    self._audit(actor, "system", "loop_superseded", old["loop_key"],
                                {"replaced_by_report": new_src, "continued_as": new["loop_key"]})
                    self._withdraw_drafts(old["loop_key"], actor, "report replaced by a released version")
                    retired += 1
        return retired

    def _withdraw_drafts(self, key: str, actor: str, why: str) -> None:
        """Patient messages still awaiting approval are withdrawn when their loop stops being active."""
        n = self._db.execute("UPDATE outreach_messages SET status='withdrawn', note=? WHERE loop_key=? AND status='draft'",
                             (why, key)).rowcount
        if n:
            self._audit(actor, "system", "outreach_withdrawn", key, {"messages": n, "reason": why})

    # ── escalation ───────────────────────────────────────────────────────────
    def escalate_overdue(self, now: Optional[datetime] = None, actor: str = "watchdog",
                         rule_ids: Optional[set] = None) -> List[Dict]:
        """
        Climb the escalation chain for loops past their deadline that nobody
        has acknowledged. Each level waits one severity-specific grace period.
        ``rule_ids`` limits escalation to live rules (shadow-mode loops never page anyone).
        """
        now = now or utc_now()
        escalated = []
        with self._writing():
            for loop in self.worklist(now=now):
                if rule_ids is not None and loop["rule_id"] not in rule_ids:
                    continue
                if loop["workflow_state"] != "new" or loop["clock_state"] != "BLACK":
                    continue
                if loop["escalation_level"] >= len(ESCALATION_CHAIN) - 1:
                    continue
                grace = ESCALATION_GRACE.get(loop["severity"], timedelta(hours=24))
                since = loop["last_escalated_at"] or loop["deadline"]
                if since and datetime.fromisoformat(since) + grace > now:
                    continue
                level = loop["escalation_level"] + 1
                self._db.execute("UPDATE loops SET escalation_level=?, last_escalated_at=?, updated_at=? "
                                 "WHERE loop_key=?",
                                 (level, now.isoformat(), now.isoformat(), loop["loop_key"]))
                self._audit(actor, "system", "escalate", loop["loop_key"],
                            {"level": level, "to": ESCALATION_CHAIN[level], "severity": loop["severity"]})
                escalated.append({"loop_key": loop["loop_key"], "level": level, "to": ESCALATION_CHAIN[level]})
        return escalated

    # ── patient outreach (draft → clinician approval → send) ─────────────────
    def outreach_messages(self, key: str) -> List[Dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM outreach_messages WHERE loop_key=? ORDER BY drafted_at", (key,))
            return [{**dict(r), "safety_flags": json.loads(r["safety_flags"] or "[]")} for r in rows]

    def get_outreach(self, msg_id: str) -> Dict:
        with self._lock:
            return self._outreach(msg_id)

    def _outreach(self, msg_id: str) -> Dict:
        r = self._db.execute("SELECT * FROM outreach_messages WHERE id=?", (msg_id,)).fetchone()
        if r is None:
            raise KeyError(msg_id)
        return {**dict(r), "safety_flags": json.loads(r["safety_flags"] or "[]")}

    # ── patient outreach preference ──────────────────────────────────────────
    def outreach_preference(self, patient_id: str) -> Dict:
        with self._lock:
            r = self._db.execute("SELECT * FROM outreach_preferences WHERE patient_id=?", (patient_id,)).fetchone()
        return {"patient_id": patient_id, "opted_out": False} if r is None else {**dict(r), "opted_out": bool(r["opted_out"])}

    def set_outreach_preference(self, patient_id: str, opted_out: bool, actor: str, role: str, reason: str = "") -> Dict:
        """Record that a patient opted out of (or back into) messages. Opting out withdraws unsent drafts."""
        if opted_out and len(reason.strip()) < 3:
            raise WorkflowError("Say how the patient asked not to be messaged (e.g. 'by phone to the navigator')")
        with self._writing():
            self._db.execute(
                "INSERT INTO outreach_preferences (patient_id, opted_out, reason, recorded_by, recorded_at) "
                "VALUES (?,?,?,?,?) ON CONFLICT(patient_id) DO UPDATE SET opted_out=excluded.opted_out, "
                "reason=excluded.reason, recorded_by=excluded.recorded_by, recorded_at=excluded.recorded_at",
                (patient_id, int(opted_out), reason.strip(), actor, utc_now().isoformat()))
            self._audit(actor, role, "outreach_opt_out" if opted_out else "outreach_opt_in", None,
                        {"patient_id": patient_id, "reason": reason.strip()})
            if opted_out:
                for (key,) in self._db.execute("SELECT loop_key FROM loops WHERE patient_id=?", (patient_id,)).fetchall():
                    self._withdraw_drafts(key, actor, "patient opted out of messages")
        return self.outreach_preference(patient_id)

    def _refuse_if_opted_out(self, patient_id: str) -> None:
        r = self._db.execute("SELECT opted_out FROM outreach_preferences WHERE patient_id=?", (patient_id,)).fetchone()
        if r is not None and r["opted_out"]:
            raise WorkflowError("This patient asked not to be messaged: contact them another way")

    def add_outreach_draft(self, key: str, actor: str, role: str, text: str, language: str,
                           channel: str, safety_flags: List[str]) -> Dict:
        with self._writing():
            loop = self.get(key)
            if loop["workflow_state"] not in ACTIVE_WORKFLOW_STATES:
                raise WorkflowError(f"Cannot message a patient about a loop in state '{loop['workflow_state']}'")
            self._refuse_if_opted_out(loop["patient_id"])
            msg_id = f"MSG-{hashlib.sha256(f'{key}|{utc_now().isoformat()}'.encode()).hexdigest()[:12]}"
            self._db.execute(
                "INSERT INTO outreach_messages (id, loop_key, patient_id, language, channel, draft_text, status, "
                "safety_flags, drafted_by, drafted_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (msg_id, key, loop["patient_id"], language, channel, text, "draft",
                 json.dumps(safety_flags), actor, utc_now().isoformat()))
            self._audit(actor, role, "outreach_drafted", key, {"message_id": msg_id, "language": language})
            return self._outreach(msg_id)

    def decide_outreach(self, msg_id: str, actor: str, role: str, approve: bool,
                        final_text: Optional[str] = None, provider=None, note: str = "") -> Dict:
        """Approve (and send through `provider`) or reject a draft. Exactly one decision per draft.
        The message is claimed ('sending') under the lock and sent outside it: a slow messaging
        provider must not hold every other user's request."""
        with self._lock:
            if approve and self._db.in_transaction:
                raise WorkflowError("Cannot send outreach inside an active transaction; decide after commit")
        with self._writing():
            msg = self._outreach(msg_id)
            if msg["status"] != "draft":
                raise WorkflowError(f"Message {msg_id} is already '{msg['status']}'")
            now = utc_now().isoformat()
            if not approve:
                self._db.execute("UPDATE outreach_messages SET status='rejected', decided_by=?, decided_at=?, note=? "
                                 "WHERE id=?", (actor, now, note, msg_id))
                self._audit(actor, role, "outreach_rejected", msg["loop_key"], {"message_id": msg_id, "note": note})
                return self._outreach(msg_id)
            loop = self.get(msg["loop_key"])
            if loop["workflow_state"] not in ACTIVE_WORKFLOW_STATES:
                raise WorkflowError(f"The loop is now '{loop['workflow_state']}': this message is no longer needed")
            self._refuse_if_opted_out(loop["patient_id"])
            text = (final_text or msg["draft_text"]).strip()
            self._db.execute("UPDATE outreach_messages SET status='sending', final_text=?, decided_by=?, decided_at=? "
                             "WHERE id=?", (text, actor, now, msg_id))
        payload = {"message_id": msg_id, "patient_id": msg["patient_id"], "channel": msg["channel"],
                   "language": msg["language"], "text": text}
        try:
            ref, status, err = provider.send(payload), "sent", None
        except Exception as e:  # delivery failure is recorded, never silent
            # Provider exceptions can include request bodies, signed URLs or patient identifiers.
            ref, status, err = None, "failed", f"Delivery failed ({type(e).__name__})"
        with self._writing():
            self._db.execute(
                "UPDATE outreach_messages SET status=?, provider=?, provider_ref=?, note=? WHERE id=?",
                (status, getattr(provider, "name", "unknown"), ref, err or note, msg_id))
            self._audit(actor, role, f"outreach_{status}", msg["loop_key"],
                        {"message_id": msg_id, "edited": text != msg["draft_text"].strip(),
                         "provider_ref": ref, "error": err})
            # Contacting the patient means someone is acting on the loop; it is not closure
            loop = self.get(msg["loop_key"])
            if status == "sent" and loop["workflow_state"] == "new":
                self._db.execute("UPDATE loops SET workflow_state='acknowledged', updated_at=? WHERE loop_key=?",
                                 (utc_now().isoformat(), msg["loop_key"]))
                self._audit(actor, role, "acknowledge", msg["loop_key"], {"via": "patient message sent"})
            return self._outreach(msg_id)

    # ── data feed: ingest runs, sync cursor, silence alarm ───────────────────
    def record_ingest(self, source: str, actor: str, ok: bool, patients: int = 0, events: int = 0,
                      warnings: int = 0, error: Optional[str] = None, now: Optional[datetime] = None,
                      coverage: Optional[Dict] = None) -> None:
        from .fhir_coverage import safe_coverage
        coverage_json = json.dumps(safe_coverage(coverage), sort_keys=True) if coverage is not None else None
        with self._writing():
            self._db.execute(
                "INSERT INTO ingest_runs (ts, source, actor, ok, patients, events, warnings, error, coverage) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                ((now or utc_now()).isoformat(), source, actor, int(ok), patients, events, warnings, error, coverage_json))
            if coverage is not None:
                self._audit(actor, "system", "ingest_coverage", None,
                            {"source": source, "patients": patients, "coverage": json.loads(coverage_json)})
            if not ok:
                self._audit(actor, "system", "ingest_failed", None, {"source": source, "error": error})

    # ── automatic image scanning ─────────────────────────────────────────────
    def scan_study(self, study_uid: str) -> Optional[Dict]:
        with self._lock:
            r = self._db.execute("SELECT * FROM image_scan_studies WHERE study_uid=?", (study_uid,)).fetchone()
        return dict(r) if r else None

    def set_scan_study(self, study_uid: str, status: str, patient_id: Optional[str] = None,
                       models: Optional[List[str]] = None, findings: int = 0, detail: str = "",
                       now: Optional[datetime] = None, count_attempt: bool = False,
                       instances: Optional[int] = None, reset_attempts: bool = False) -> int:
        """Record a study's state; returns its attempt count (failures of this study, not outages)."""
        ts = (now or utc_now()).isoformat()
        inc = 1 if count_attempt else 0
        with self._writing():
            self._db.execute(
                "INSERT INTO image_scan_studies (study_uid, patient_id, status, models, findings, detail, attempts, "
                "instances, first_seen, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(study_uid) DO UPDATE SET "
                "patient_id=COALESCE(excluded.patient_id, patient_id), status=excluded.status, models=excluded.models, "
                "findings=excluded.findings, detail=excluded.detail, "
                f"attempts={'0' if reset_attempts else 'attempts'}+{inc}, "
                "instances=COALESCE(excluded.instances, instances), updated_at=excluded.updated_at",
                (study_uid, patient_id, status, json.dumps(models or []), findings, detail[:500], inc, instances, ts, ts))
            n = self._db.execute("SELECT attempts FROM image_scan_studies WHERE study_uid=?", (study_uid,)).fetchone()
        return n["attempts"] if n else 0

    def second_read(self, report_key: str) -> Optional[Dict]:
        with self._lock:
            r = self._db.execute("SELECT * FROM second_reads WHERE report_key=?", (report_key,)).fetchone()
        return dict(r) if r else None

    def set_second_read(self, report_key: str, patient_id: str, text_hash: str, status: str, items: int = 0,
                        flags: int = 0, model: str = "", detail: str = "", now: Optional[datetime] = None) -> None:
        with self._writing():
            self._db.execute(
                "INSERT INTO second_reads (report_key, patient_id, text_hash, status, items, flags, model, detail, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(report_key) DO UPDATE SET text_hash=excluded.text_hash, "
                "status=excluded.status, items=excluded.items, flags=excluded.flags, model=excluded.model, "
                "detail=excluded.detail, updated_at=excluded.updated_at",
                (report_key, patient_id, text_hash, status, items, flags, model, detail[:300], (now or utc_now()).isoformat()))

    def second_read_counts(self) -> Dict[str, Any]:
        with self._lock:
            row = self._db.execute("SELECT COUNT(*) AS reports, COALESCE(SUM(items),0) AS items, COALESCE(SUM(flags),0) AS flags, "
                                   "COALESCE(SUM(status='failed'),0) AS failed, MAX(updated_at) AS last FROM second_reads").fetchone()
        return {"reports_read": row["reports"], "items_found": row["items"], "flags_raised": row["flags"],
                "failed": row["failed"], "last_read": row["last"]}

    # ------------------------------------------------------------------ second reader, silent mode
    SUGGESTION_VERDICTS = ("real_miss", "already_handled", "not_needed", "wrong_quote")

    def add_second_reader_suggestion(self, patient_id: str, report_ref: str, report_kind: str,
                                     report_date: Optional[str], category: str, quote: str, reason: str,
                                     model: str, now: Optional[datetime] = None, *, instance_id: Optional[str] = None) -> bool:
        """Preserve legacy keys; opt-in typed research instances remain distinct."""
        sid = hashlib.sha256(f"{patient_id}|{report_ref}|{category}".encode()).hexdigest()[:32]
        if instance_id is not None:
            if self.source_identity is None or not isinstance(instance_id, str) or not re.fullmatch(r"ObligationInstance-v1-[a-f0-9]{64}", instance_id):
                raise ValueError("Research instance requires review")
            sid = hashlib.sha256(f"{self.source_identity.key}|{patient_id}|{report_ref}|{category}|{instance_id}".encode()).hexdigest()[:32]
        ts = (now or utc_now()).isoformat()
        with self._writing():
            cur = self._db.execute(
                "INSERT OR IGNORE INTO second_reader_suggestions (id, patient_id, report_ref, report_kind, "
                "report_date, category, quote, reason, model, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (sid, patient_id, report_ref, report_kind, report_date, category, quote if instance_id is not None else quote[:300], reason[:200],
                 model[:100], ts))
            if cur.rowcount == 1:
                self._audit("second-reader", "system", "second_reader_suggestion", None,
                            {"suggestion": sid, "category": category, "model": model[:100]}, at=now)
        return cur.rowcount == 1

    def second_reader_suggestions(self, pending_only: bool = False, limit: int = 200) -> List[Dict]:
        sql = "SELECT * FROM second_reader_suggestions"
        if pending_only:
            sql += " WHERE verdict IS NULL"
        sql += " ORDER BY verdict IS NOT NULL, created_at DESC LIMIT ?"
        with self._lock:
            rows = self._db.execute(sql, (int(limit),)).fetchall()
        return [dict(r) for r in rows]

    def review_second_reader_suggestion(self, sid: str, verdict: str, actor: str, role: str,
                                        urgent: bool = False, safety_referral: str = "", note: str = "",
                                        now: Optional[datetime] = None) -> Dict:
        """The quality team's judgement of one suggestion. An urgent real miss needs a safety referral:
        the silent log must never be where an urgent open loop is found and left (fail toward a human)."""
        if verdict not in self.SUGGESTION_VERDICTS:
            raise WorkflowError(f"verdict must be one of {', '.join(self.SUGGESTION_VERDICTS)}")
        urgent = bool(urgent) and verdict == "real_miss"
        if urgent and not (safety_referral or "").strip():
            raise WorkflowError("An urgent real miss needs a safety referral: who on the treating team was told, and how")
        ts = (now or utc_now()).isoformat()
        with self._writing():
            row = self._db.execute("SELECT verdict FROM second_reader_suggestions WHERE id=?", (sid,)).fetchone()
            if row is None:
                raise WorkflowError("No such suggestion")
            self._db.execute(
                "UPDATE second_reader_suggestions SET verdict=?, urgent=?, safety_referral=?, note=?, reviewer=?, "
                "reviewed_at=? WHERE id=?",
                (verdict, int(urgent), (safety_referral or "").strip()[:500] or None, (note or "").strip()[:500] or None,
                 actor, ts, sid))
            self._audit(actor, role, "second_reader_review", None,
                        {"suggestion": sid, "verdict": verdict, "urgent": urgent, "previous": row["verdict"]}, at=now)
            if urgent:
                self._audit(actor, role, "safety_referral", None, {"suggestion": sid, "referral": safety_referral.strip()[:500]},
                            at=now)
            out = self._db.execute("SELECT * FROM second_reader_suggestions WHERE id=?", (sid,)).fetchone()
        return dict(out)

    def second_reader_suggestion_counts(self) -> Dict[str, Dict[str, int]]:
        """Per category: suggestions, reviewed, and each verdict (counts only)."""
        with self._lock:
            rows = self._db.execute(
                "SELECT category, COUNT(*) AS n, COALESCE(SUM(verdict IS NOT NULL),0) AS reviewed, "
                "COALESCE(SUM(verdict='real_miss'),0) AS real_miss, COALESCE(SUM(verdict='already_handled'),0) AS already_handled, "
                "COALESCE(SUM(verdict='not_needed'),0) AS not_needed, COALESCE(SUM(verdict='wrong_quote'),0) AS wrong_quote, "
                "COALESCE(SUM(urgent),0) AS urgent FROM second_reader_suggestions GROUP BY category").fetchall()
        return {r["category"]: {k: r[k] for k in r.keys() if k != "category"} for r in rows}

    def acquire_lease(self, name: str, owner: str, ttl_minutes: float = 60.0, now: Optional[datetime] = None) -> bool:
        """A lease across processes (API workers, the CLI, cron): only one holder until it ends or expires."""
        now = now or utc_now()
        key = f"lease:{name}"
        with self._writing():
            self._db.execute("INSERT OR IGNORE INTO sync_state (source, cursor, updated_at) VALUES (?,?,?)",
                             (key, owner, now.isoformat()))
            cur = self._db.execute(
                "UPDATE sync_state SET cursor=?, updated_at=? WHERE source=? AND (cursor=? OR cursor='' OR updated_at < ?)",
                (owner, now.isoformat(), key, owner, (now - timedelta(minutes=ttl_minutes)).isoformat()))
            got = cur.rowcount == 1
        return got

    def release_lease(self, name: str, owner: str) -> None:
        with self._writing():
            self._db.execute("UPDATE sync_state SET cursor='' WHERE source=? AND cursor=?", (f"lease:{name}", owner))

    def record_scan_run(self, ok: bool, found: int = 0, scanned: int = 0, findings: int = 0,
                        error: Optional[str] = None, now: Optional[datetime] = None) -> None:
        with self._writing():
            self._db.execute("INSERT INTO image_scan_runs (ts, ok, found, scanned, findings, error) VALUES (?,?,?,?,?,?)",
                             ((now or utc_now()).isoformat(), int(ok), found, scanned, findings, error))
            if not ok:
                self._audit("image-scan", "system", "image_scan_failed", None, {"error": error})

    def scan_status(self, max_silence_hours: float = 2.0, now: Optional[datetime] = None) -> Dict:
        """Is the image scanner running? Kept apart from feed_status: a working scanner must never
        make a dead FHIR feed look healthy."""
        now = now or utc_now()
        with self._lock:
            last_ok = self._db.execute("SELECT ts FROM image_scan_runs WHERE ok=1 ORDER BY id DESC LIMIT 1").fetchone()
            recent = [dict(r) for r in self._db.execute("SELECT * FROM image_scan_runs ORDER BY id DESC LIMIT 5")]
            counts = {r["status"]: r["n"] for r in self._db.execute(
                "SELECT status, COUNT(*) AS n FROM image_scan_studies GROUP BY status")}
            problems = [dict(r) for r in self._db.execute(
                "SELECT study_uid, status, detail, attempts, updated_at FROM image_scan_studies "
                "WHERE status IN ('abandoned','failed','refused','unmatched') "
                "ORDER BY status='abandoned' DESC, updated_at DESC LIMIT 20")]
        hours = round((now - datetime.fromisoformat(last_ok["ts"])).total_seconds() / 3600, 2) if last_ok else None
        if not recent:
            status = "NEVER"
        elif len(recent) >= 3 and not any(r["ok"] for r in recent[:3]):
            status = "FAILING"
        elif hours is None or hours > max_silence_hours:
            status = "STALE"
        elif counts.get("abandoned") or (recent and recent[0]["ok"] and recent[0]["error"]):
            status = "ATTENTION"     # studies given up on, or the last run's study list was cut short
        else:
            status = "OK"
        return {"status": status, "last_success": last_ok["ts"] if last_ok else None, "hours_since_success": hours,
                "studies": counts, "recent_runs": recent, "problems": problems}

    def get_cursor(self, source: str) -> Optional[str]:
        with self._lock:
            r = self._db.execute("SELECT cursor FROM sync_state WHERE source=?", (source,)).fetchone()
        return r["cursor"] if r else None

    def set_cursor(self, source: str, cursor: str) -> None:
        with self._writing():
            self._db.execute("INSERT INTO sync_state (source, cursor, updated_at) VALUES (?,?,?) "
                             "ON CONFLICT(source) DO UPDATE SET cursor=excluded.cursor, updated_at=excluded.updated_at",
                             (source, cursor, utc_now().isoformat()))

    def feed_status(self, max_silence_hours: float = 24.0, now: Optional[datetime] = None) -> Dict:
        """
        Is data still arriving? A safety net fed by a dead interface shows an
        empty, reassuring worklist, which is worse than no safety net.
          NEVER    no data has ever been ingested
          FAILING  the last 3 ingest attempts all failed
          STALE    no successful ingest within max_silence_hours
          OK       otherwise
        """
        now = now or utc_now()
        with self._lock:
            last_ok = self._db.execute("SELECT * FROM ingest_runs WHERE ok=1 ORDER BY id DESC LIMIT 1").fetchone()
            recent = [dict(r) for r in self._db.execute("SELECT * FROM ingest_runs ORDER BY id DESC LIMIT 3")]
        for run in recent:
            raw = run.pop("coverage", None)
            run["coverage"] = json.loads(raw) if raw else None
        hours = None
        if last_ok:
            hours = round((now - datetime.fromisoformat(last_ok["ts"])).total_seconds() / 3600, 2)
        if not recent:
            status = "NEVER"
        elif len(recent) == 3 and not any(r["ok"] for r in recent):
            status = "FAILING"
        elif hours is None or hours > max_silence_hours:
            status = "STALE"
        else:
            status = "OK"
        return {
            "status": status,
            "last_success": last_ok["ts"] if last_ok else None,
            "hours_since_success": hours,
            "max_silence_hours": max_silence_hours,
            "recent_runs": recent,
        }

    def check_feed(self, max_silence_hours: float = 24.0, now: Optional[datetime] = None) -> Optional[Dict]:
        """Raise (audit) a feed alarm when the feed is stale or failing; at most once per silence window."""
        now = now or utc_now()
        status = self.feed_status(max_silence_hours, now)
        if status["status"] not in ("STALE", "FAILING"):
            return None
        with self._writing():
            last = self._db.execute("SELECT ts FROM audit_log WHERE action='feed_alarm' ORDER BY id DESC LIMIT 1").fetchone()
            if last and now - datetime.fromisoformat(last["ts"]) < timedelta(hours=max_silence_hours):
                return None
            detail = {"status": status["status"], "last_success": status["last_success"],
                      "hours_since_success": status["hours_since_success"]}
            self._audit("watchdog", "system", "feed_alarm", None, detail, at=now)
        return detail

    # ── quality measure ──────────────────────────────────────────────────────
    def breakdowns(self, now: Optional[datetime] = None) -> Dict:
        """
        Where follow-up breaks, hospital-wide (process view, not people ranking):
          * per rule: active, overdue, closed on time, closed late, closed by a clinician, deferred,
            on-time rate among loops whose deadline has passed, and the follow-up step most often missing;
          * per owner: active and overdue load, escalations (to balance work, not to blame);
          * per equity stratum (age group, language, sex): overdue rate, so a gap affecting one group shows;
          * bottlenecks: rules ranked by overdue loops weighted by severity.
        """
        now_iso = (now or utc_now()).isoformat()
        sev_w = {"critical": 4, "high": 3, "moderate": 2, "low": 1}
        with self._lock:
            # A loop retired because a released report replaced its draft is counted once, as its successor
            rows = [self._row(r) for r in self._db.execute("SELECT * FROM loops WHERE workflow_state != 'superseded'")]
        rules: Dict[str, Dict] = {}
        owners: Dict[str, Dict] = {}
        strata: Dict[str, Dict[str, Dict[str, int]]] = {}
        for r in rows:
            active = r["engine_status"] in ACTIVE_ENGINE_STATUSES and r["workflow_state"] in ACTIVE_WORKFLOW_STATES
            due_passed = bool(r["deadline"]) and r["deadline"] <= now_iso
            overdue = active and due_passed
            g = rules.setdefault(r["rule_id"], {
                "rule_id": r["rule_id"], "rule_name": r["rule_name"], "severity": r["severity"], "total": 0,
                "active": 0, "overdue": 0, "closed_on_time": 0, "closed_late": 0, "closed_by_clinician": 0,
                "deferred": 0, "due_passed": 0, "missing": {}})
            g["total"] += 1
            g["active"] += int(active)
            g["overdue"] += int(overdue)
            if r["workflow_state"] == "closed_by_clinician":
                g["closed_by_clinician"] += 1
            elif r["workflow_state"] == "deferred":
                g["deferred"] += 1
            elif r["engine_status"] == "closed":
                g["closed_on_time"] += 1
            elif r["engine_status"] == "delayed" and not active:
                g["closed_late"] += 1
            if due_passed and r["workflow_state"] != "deferred":
                g["due_passed"] += 1
            if active and r.get("missing_step"):
                step = re.sub(r"\s+within\s+.*$", "", re.sub(r"^Missing:\s*", "", r["missing_step"])).strip()
                g["missing"][step] = g["missing"].get(step, 0) + 1
            if active:
                o = owners.setdefault(r["owner"], {"owner": r["owner"], "active": 0, "overdue": 0, "escalated": 0})
                o["active"] += 1
                o["overdue"] += int(overdue)
                o["escalated"] += int((r.get("escalation_level") or 0) > 0)
            if due_passed and r["workflow_state"] != "deferred":
                for key in ("age_group", "language", "sex"):
                    val = str((r.get("strata") or {}).get(key, "unknown"))
                    cell = strata.setdefault(key, {}).setdefault(val, {"due_passed": 0, "missed": 0})
                    cell["due_passed"] += 1
                    cell["missed"] += int(r["engine_status"] in ACTIVE_ENGINE_STATUSES
                                          and r["workflow_state"] != "closed_by_clinician")
        for g in rules.values():
            missed = g["overdue"] + g["closed_late"]
            g["on_time_rate"] = round(1 - missed / g["due_passed"], 3) if g["due_passed"] else None
            g["top_missing"] = max(g["missing"], key=g["missing"].get) if g["missing"] else None
            g["bottleneck_score"] = g["overdue"] * sev_w.get(g["severity"], 1)
        for groups in strata.values():
            for cell in groups.values():
                cell["missed_rate"] = round(cell["missed"] / cell["due_passed"], 3) if cell["due_passed"] else None
        ranked = sorted(rules.values(), key=lambda g: (-g["bottleneck_score"], -g["active"], g["rule_id"]))
        return {
            "as_of": now_iso, "loops": len(rows),
            "rules": ranked,
            "bottlenecks": [{"rule_id": g["rule_id"], "rule_name": g["rule_name"], "overdue": g["overdue"],
                             "severity": g["severity"], "top_missing": g["top_missing"]}
                            for g in ranked if g["overdue"]][:5],
            "owners": sorted(owners.values(), key=lambda o: (-o["overdue"], -o["active"], o["owner"])),
            "strata": strata,
            "note": "A process view: where follow-up breaks and for whom. Not a ranking of clinicians.",
        }

    def open_loop_rate(self, now: Optional[datetime] = None, stratify_by: Optional[str] = None) -> Dict:
        """
        Open-loop rate (docs/LIFE_SAVING_ROADMAP.md §3.2), per 1,000 loops
        whose deadline has passed:
          numerator   = loops not closed on time (still open, or closed late)
          denominator = all loops whose deadline has passed
        Loops deferred with a documented reason are excluded from both.
        """
        now_iso = (now or utc_now()).isoformat()
        with self._lock:
            # A loop retired because a released report replaced its draft is counted once, as its successor
            rows = [self._row(r) for r in self._db.execute("SELECT * FROM loops WHERE workflow_state != 'superseded'")]
        groups: Dict[str, Dict[str, int]] = {}
        for r in rows:
            if not r["deadline"] or r["deadline"] > now_iso or r["workflow_state"] == "deferred":
                continue
            if stratify_by == "rule":
                g = r["rule_id"]
            elif stratify_by:
                g = str(r["strata"].get(stratify_by, "unknown"))
            else:
                g = "all"
            missed = r["engine_status"] in ACTIVE_ENGINE_STATUSES and r["workflow_state"] != "closed_by_clinician"
            groups.setdefault(g, {"eligible": 0, "missed": 0})
            groups[g]["eligible"] += 1
            groups[g]["missed"] += int(missed)
        return {
            "definition": "Loops not closed within their guideline window per 1,000 loops whose deadline has passed",
            "stratified_by": stratify_by,
            "groups": {g: {**v, "rate_per_1000": round(1000 * v["missed"] / v["eligible"], 1)}
                       for g, v in sorted(groups.items())},
        }
