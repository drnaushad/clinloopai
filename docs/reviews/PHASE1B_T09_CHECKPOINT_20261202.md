# Phase 1B T09 checkpoint: reversible instance persistence

2 December 2026, Asia/Seoul. **Bounded inactive engineering acceptance complete. Pause before T10.**

## Plain-language result

Two findings under the same clinical rule now retain separate saved task histories in the research database. Replay and restart preserve them. A revised report keeps its old evidence and history without borrowing completion from another lesion. Backup and rollback create new files and preserve the originals. Nothing here changes the live website, active worklist or clinical decision engine.

This is synthetic software evidence, not proof of clinical accuracy or permission to use real patient records. Three exact-source review entries remain pending, including the two new clinical persistence modules. Clinician/source-profile, database/operations and site validation must precede any later clinical activation.

## Exact baseline and containment

- Verified T08 checkpoint: `d7b2417ad3ee00c6414daba47c6486db50714b9f`; T08 implementation: `767dfd3dc54ded2a22a873218bb65101618aadac`.
- T09 implementation: `010a01e8e8d7991b37d5f0275271090b9956ceed`; branch `feature/phase1b-t09-instance-store-20261202`.
- Isolated workspace: `$WORKSPACE/clinloopai-phase1b-t09-20261202`. Final documentation commit is recorded externally in [checkpoint-receipt.json]($WORKSPACE/phase1b-t09-20261202-evidence/checkpoint-receipt.json), avoiding a self-referential commit hash.
- Tested source digest: `f96c4f65217ba9cee2029034f7bcd45fd574fec44edc5c85f6a30c124840c5ad`. Reference SHA-256: `8fbdb4aaa73043386bbff0eebd6f186abde4acdd142f82728b0a50cd347aae3d`.
- Eleven previous workspaces, 6,602 tracked fingerprints (including 5,929 historical fingerprints), 111 indexed T08 evidence artifacts and all 104 baseline source files remain unchanged. Dependency locks and engine manifest preserved.
- Source, patient partitioning, R018 containment and T04–T08 semantics remain unchanged. No production import of either new module exists.

## Scientific and architectural result

The unit of workflow persistence is `(T05 patient identity, obligation identity)`, within one exact T04 source compartment. Immutable T08 snapshots retain the complete typed graph, findings, target memberships, milestones, deadlines, T07 coverage assessments, source evidence and revision history. Patient-local content-addressed JSON DAG nodes remove repeated subtrees; relational indexes retain small projections and refer to immutable content.

Snapshot-head and workflow-version compare-and-swap prevent stale writers. LoopStore atomic transactions cover DAG content, indexes, head and audit together, including nested caller transactions. Consistent read transactions validate a single committed snapshot. Source resource/version payload claims and resource ownership cannot be silently reassigned. Replaying any exact historical snapshot is idempotent and cannot rewind the head, grow content or reset workflow.

### M04: amendment and unaffected targets

Legacy `loop_store.py` uses a patient/rule/trigger key (line334), and same-rule supersession uses `.fetchone()` then carries state (around line1161). T09 leaves those active paths untouched and never invokes them. It persists every T05 obligation separately. A whole-report change produces new revision-anchored IDs under the authoritative T05 contract, even for textually unchanged targets. Therefore old target B retains its old workflow and provenance; new B starts new. There is no unsupported inferred mapping. Versioned source assertions can link an explicit old/new pair as amends/supersedes/unchanged_target, but cannot transfer state, retire tasks, resolve coverage or declare biological equivalence. Unresolved legacy and cross-revision relationships remain reviewable. T10 must not hide these historical unresolved instances behind a head-only UI projection.

### C09: corrected or removed supporting evidence

Actual T06→T05→T07→T08 round trips provide fresh coverage after a supporting procedure is cancelled or revised. T09 stores the new assessment and retains the original immutable witness. It never invents a second clinical assessment engine. Administrative workflow remains independent; closed/resolved states are explicitly prohibited. Same declared source/version with changed payload is rejected atomically; fresh source corrections must identify a new version. Conflicting versions remain represented without an invented latest-version winner. Known exclusively obsolete revisions cannot reactivate prior support.

### Reversible migration and recovery

`instance_migration.py:73` verifies a pre-existing T04 binding, exclusively creates a preimage and destination copy, pins one SQLite read snapshot, hashes its serialization and backs up the same connection. Additive schema and migration audit are one transaction. Unbound legacy rows cannot acquire an invented source; bound legacy keys get unresolved target links.

`instance_migration.py:102` validates the research archive and exact pinned preimage before copying rollback state into a new destination. Archive and audit remain retained. Backup/restore capture committed WAL using SQLite backup. Existing destinations are refused. Migration DDL failure, outer transaction failure, concurrent writes, abrupt subprocess exit, changed preimages and broken audit chains all have regression tests.

## Independent verification and root-cause corrections

The 28-family independent reference and initial missing-module RED were frozen before implementation. [Requirement-to-test traceability]($WORKSPACE/phase1b-t09-20261202-evidence/requirement-test-traceability.json) maps every family, M04/C09 and the migration acceptance criteria to concrete test nodes. Existing clinical references were not weakened. Version metadata was supplied only for genuinely changed synthetic resources; original T07 fixtures and expectations remain unchanged.

Independent adversarial review initially reproduced 12 failing assertions: incomplete projection/workflow integrity checks, head rewind acceptance, inconsistent reads during a valid concurrent commit, and unsafe rollback validation/copy binding. Replay-based projection/audit checks, consistent read transactions and pinned backup verification corrected the root causes. A further migration preimage race was reproduced and fixed by capturing the hash before forking and backing up the same pinned connection. Review logs preserve RED, intermediate and GREEN evidence. Three additional focused boundary tests and independent hostile-input probes approved the final source delta with no remaining contract-violating findings. This is an engineering review, not human clinical approval.

The first storage workload above the standalone reader limit exposed a pre-existing T08 discrepancy: its outer reader advertises a larger bound but inherited strict JSON parsing limits input to 512,000 bytes. T09 now validates actual typed snapshots through unchanged T08 graph validation with its own 20 MB cap; dictionaries and strings remain untrusted and refused by ingest. Loaded CAS dictionaries are data-only. T08 external JSON limits and source remain unchanged. A large-snapshot RED/GREEN regression and narrow independent review cover this separation. The initial full run and failed benchmark are retained under pre-boundary evidence; the legitimate code/test delta required the final full locked run below.

## Final automated acceptance

| Check | Final result |
|---|---:|
| New T09 test cases | 52 passed |
| Locked full suite | 2,083 main tests +211 subtests passed |
| Locked skips | 102; 101 exact Git/Node cases passed on host |
| Combined distinct main cases | 2,184 passed |
| Locked dependency matches | 102; zero mismatches |
| Optional unexecuted test | One imaging dependency/weights case; no downloads |
| Targeted source mutations | 8/8 detected by assertion failures; zero harness errors |
| Historical benchmark | 300 seeded cases, 207 train/93 holdout, exit0 |
| Storage workloads | 4 sizes ×3 repeats ×3 accepted snapshots |
| Restart/backup/rollback | Every measured reconstruction exact; replay object growth zero |

Three full-suite warnings remain recorded in the log. Distinct counts exclude repeated focused, review and mutation runs. The XML reports subtests in its aggregate total; [verification-summary.json]($WORKSPACE/phase1b-t09-20261202-evidence/verification-summary.json) reconciles main cases and subtests explicitly. The historical benchmark is a legacy synthetic regression and does not establish instance-level clinical accuracy.

## Bounded storage and performance

Host Python3.11.7, SQLite3.41.2, Linux x86_64; locked tests Python3.12.15. Twelve isolated runs, three snapshots per run; times include validation. Table values are medians of three run medians. SQLite bytes include legacy/index storage but exclude the separately retained preimage; raw bytes sum all three full snapshots. No production throughput/capacity claim.

| Tasks | Raw snapshots bytes | CAS payload bytes | SQLite bytes | Write ms | Read ms | Restart+read ms | Backup recovery ms | Rollback ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 531603 | 296836 | 765952 | 24.4 | 15.6 | 65.6 | 49.3 | 68.3 |
| 2 | 1185351 | 591885 | 1142784 | 49.4 | 31.0 | 131.7 | 98.2 | 112.7 |
| 4 | 2927457 | 1233541 | 2019328 | 126.8 | 66.7 | 285.5 | 224.2 | 212.9 |
| 8 | 8150109 | 2714601 | 4026368 | 299.6 | 156.9 | 678.7 | 502.2 | 526.0 |

At eight tasks, CAS payload is 33.3% of the repeated raw snapshot bytes; total SQLite storage is 49.4%. Full history is retained. Startup validation grows with retained history; this small workload cannot establish hospital scaling.

## Changed paths and evidence

New source: `src/clinloop_engine/instance_store.py` (typed intake, immutable DAG, workflow, revisions, integrity) and `instance_migration.py` (schema, backup, migration, rollback). Existing changes: two clinical-review classifier entries, their two parameter cases and generated non-authorizing safety release status. New tests: independent reference, independent/adversarial/migration/recovery tests. Documentation: ADR, API/schema guide, schema JSON, pending exact-source review packet and this checkpoint. Exact changed paths/hashes are in the external inventory.

- [ADR]($WORKSPACE/clinloopai-phase1b-t09-20261202/docs/ADR_T09_INSTANCE_PERSISTENCE.md), [schema/API and recovery guide]($WORKSPACE/clinloopai-phase1b-t09-20261202/docs/INSTANCE_PERSISTENCE.md), [SQL schema]($WORKSPACE/clinloopai-phase1b-t09-20261202/docs/examples/t09-schema-v1.json).
- [Final acceptance receipt]($WORKSPACE/phase1b-t09-20261202-evidence/checkpoint-receipt.json), [verification summary]($WORKSPACE/phase1b-t09-20261202-evidence/verification-summary.json), [commands]($WORKSPACE/phase1b-t09-20261202-evidence/verification-commands.json), [test inventory]($WORKSPACE/phase1b-t09-20261202-evidence/test-inventory.json).
- [Frozen traceability]($WORKSPACE/phase1b-t09-20261202-evidence/requirement-test-traceability.json), [adversarial review]($WORKSPACE/phase1b-t09-20261202-evidence/adversarial-review-final.json), [final boundary review]($WORKSPACE/phase1b-t09-20261202-evidence/adversarial-boundary-delta-review.json), [mutations]($WORKSPACE/phase1b-t09-20261202-evidence/mutation-summary.json).
- [Storage measurements]($WORKSPACE/phase1b-t09-20261202-evidence/storage-benchmark.json), [preservation]($WORKSPACE/phase1b-t09-20261202-evidence/preservation-check.json), [exact changed-file hashes]($WORKSPACE/phase1b-t09-20261202-evidence/changed-file-inventory.json), [synthetic DB hashes]($WORKSPACE/phase1b-t09-20261202-evidence/synthetic-database-manifest.json), [evidence index]($WORKSPACE/phase1b-t09-20261202-evidence/evidence-sha256.json).
- [Pending exact-source human review]($WORKSPACE/clinloopai-phase1b-t09-20261202/docs/reviews/phase1b-t09-20261202.json): three entries, two clinician-required, zero approvals. No runtime rule signoff created.

## Limitations, human reviews and next task

No unresolved blocker remains against the frozen bounded T09 engineering contract. Clinical source qualification, biological identity adjudication, patient/care-team authorization, original-document/OCR completeness, clinical performance evaluation and hospital/site readiness remain pending. Versions are opaque assertions; T17 must define authenticated lifecycle rules. New rejected input remains caller-owned rather than an ingested quarantine record. Internal audit hashes cannot prevent a complete database/audit rewrite without an external trusted anchor. Rollback requires the exact preserved preimage at its recorded path and the retained archive. Python3.10/other SQLite builds are unqualified because serialize availability was verified only on3.11/3.12. No retention/GC policy or long-history capacity qualification exists.

**Pause before T10.** Next separately approved task: per-instance API/UI/worklist evidence projection, explicitly accounting for historical unresolved IDs and the existing wire-reader size boundary. T03 and later T12/T17/T18/T19/T21 gates remain pending. No push, merge, deployment, shared database migration, service restart, real-record access, credentials, paid calls or downloads occurred.
