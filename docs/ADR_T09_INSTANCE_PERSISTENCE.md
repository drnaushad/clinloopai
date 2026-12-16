# ADR T09: Reversible research instance persistence

Status: implemented for inactive synthetic engineering evaluation; human clinical/source-profile review pending. Baseline: `d7b2417ad3ee00c6414daba47c6486db50714b9f`.

## Problem and decision

Legacy workflow keys and same-rule supersession cannot safely distinguish multiple lesions. Keep all existing keys, tables, audit events and active code unchanged. Add a separate, explicitly constructed research adapter with version-1 `t09_` tables in an exclusively created **copy** of a T04 source-bound synthetic database. No service, endpoint, worklist or clinical completion path calls the adapter.

Persist actual T08 typed snapshots without recomputing clinical coverage. Reuse T05 identity, T07 assessments, T08 graph validation, and LoopStore transactions/audit. Partition by the exact T04 source and T05 patient identity; key workflow by obligation identity, never patient/rule alone. Retain all accepted snapshots and immutable original evidence. Content-addressed patient-local JSON DAG records share identical subtrees; relational indexes expose instances, assessments and revisions without duplicating complete witness bodies.

Compare-and-swap guards both the accepted snapshot head and independently versioned administrative workflow. Exact replay is a no-op, including replay of older accepted snapshots. A transaction atomically updates content, indexes, head and hash-chained audit. Consistent read transactions prevent a concurrent legitimate commit from looking like corruption.

## Amendments and ambiguity

Same source resource/version with different content is rejected. Source versions are opaque; no numeric or arbitrary latest-version policy is invented. A known exclusively obsolete document revision cannot become the current head again. New assessments come exclusively from T07. Historical witnesses remain immutable.

T05 identities include whole-report revision provenance: an amendment can therefore create new IDs even for textually unchanged findings. Preserve old workflow on old IDs; new IDs start new. Explicit `amends`, `supersedes` and `unchanged_target` relations require versioned evidence, remain `source_asserted`, and never transfer workflow, infer biological identity, retire an instance or confer completion. Legacy mappings remain unresolved. This deliberately avoids legacy `.fetchone()` same-rule carryover and leaves cross-revision clinical reconciliation for qualified later work.

## Reversibility

Pin a consistent SQLite preimage read transaction, capture its serialized hash, and back up that same connection before applying additive DDL in one transaction. Keep the preimage and migrated archive. Backup/restore/rollback use exclusive new destinations, never overwrite or migrate a shared database. Rollback first validates the archive, pins and verifies the exact preimage bytes, then copies that same connection. It returns the legacy pre-migration state in a new file while retaining the full research archive and audit history.

## Alternatives and consequences

Rejected active LoopStore/schema/worklist migration, mapping by patient/rule, automatic workflow carryover, clinical resolved states, JSON-as-trusted-input, whole repeated witness blobs, and deletion-based downgrade. This adds indexed metadata and full-history verification cost. Patient-local sharing intentionally forgoes cross-patient deduplication. There is no garbage collection or retention policy. Internal hashes are consistency checks, not an external authenticated anti-rewrite anchor.

The standalone T08 JSON reader still has an effective 512,000-byte limit inherited from model_json. T09 accepts only actual in-process ResearchSnapshot objects, validates their data with unchanged T08 graph validation and a separate 20 MB cap, and reconstructs verified data dictionaries from its CAS. It does not broaden the untrusted JSON reader or promote loaded data to a clinical object. Python 3.11/3.12 and available sqlite3.serialize were verified; Python 3.10/other SQLite builds are unqualified.

## Evidence and deferred work

See INSTANCE_PERSISTENCE.md, the frozen 28-family reference, T09 tests, exact-source pending review packet and external checkpoint receipt. T10 UI/API projection must explicitly handle unresolved historical IDs and the wire-reader size boundary; T12 evaluation, T17 source lifecycle, T18/T19 authorization and independent clinical/site approval remain pending. No clinical approval or accuracy claim follows from this ADR.
