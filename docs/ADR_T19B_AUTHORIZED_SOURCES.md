# T19B — authorized local source and queue completion

Status: bounded synthetic engineering candidate; **exclusion proposals and release scope await human decision**. Baseline `d84955b8cddc243f4db63eef9fde7b045580e05f`. No clinical or production activation.

## Boundaries and source changes

T19's coarse legacy contracts remain unavailable, with explicit per-candidate dispositions. New operations use its existing exact-source/patient gate, committed preaudit, all-action transactional revalidation, safe access recording, final disclosure gate and unchanged512000-byte wire limit. T18 roles remain authoritative: ingestion is service-only; a clinician role is not an ingestion or administrative bypass. Model+evidence grants permit local context preparation only. No credentials, provider calls, model inference or hospital transport are enabled.

Supported runtime `api.py` now only constructs the secure app. Legacy code moves byte-for-byte into `tests/legacy_api_handlers.py`. The explicit regression fixture executes only this frozen repository code in the historical module namespace to preserve old patch targets/data paths, reconstructs old routes without workers, and restores the secure app. Production never imports this fixture. Fresh subprocess tests reject legacy auth/clinical/FHIR composition. All119 historical route case tuples remain; the27 earlier test import adaptations preserve assertions, with one source-read path retargeted to the identical moved file. This is test-only compatibility, not permission to mount legacy routers in a release.

## New scoped operations

All paths retain `/api/v2/sources/{namespace}/patients/{local_id}/{operation}`.

| Operation | Method | Required T18 actions | Behavior |
|---|---|---|---|
| document-upload | POST | ingest | Bounded UTF8 .txt, inert HTML, RTF; immutable original and extraction views |
| document-evidence | GET | evidence | Scoped manifest or exact hashed blob chunks; no external attachment fetch |
| model-context | GET | model AND evidence | Exact local text/provenance; rejects known incomplete/conflicting views; inference false |
| fhir-ingest | POST | ingest | Whole-input patient/source validation, actual T05–T09 pipeline and expected-head CAS |
| analytics | GET | list AND count | This patient's authoritative instance/coverage counts only |
| job-enqueue/status/run/cancel | POST/GET/POST/POST | ingest | Owner+credential-bound local jobs; current authority, revision and version checks |

Upload body `{filename,content_base64}` is authorized before decoding/extraction. Decoded input≤256000bytes; extracted representations retain the existing120000-byte budget. UTF8 has an explicit T15 `text` kind, `utf8-text` method and text/plain MIME; original bytes must decode exactly to its one native representation, without invented OCR. Source-document completeness remains unknown. Existing bounded inert HTML/RTF grammars preserve originals, mapping and unsupported/incomplete states. Native/scanned PDFs, DOCX, images, DICOM and OCR are **excluded proposals**, not silently accepted or relabelled.

An authorized uploader's patient binding is a claim, not clinical identity verification. It is labelled in persisted evidence/context, never inferred from a name or filename, and never automatically creates clinical closure. New bytes create a new immutable envelope; filename reuse does not overwrite or imply supersession. Context is assembled from exact hash-checked source representations, not a summary. Unsupported/incomplete evidence remains retrievable as original evidence while context preparation refuses known incompleteness/conflict.

FHIR body `{bundle,expected_head,as_of}` is processed only after an ingest grant. The full resolved resource set is inspected before T08 filtering: no other Patient, contradictory patient-bearing owner, foreign patient reference, unsupported unowned resource or unreferenced shared actor is silently discarded. The explicit supported research resource profile includes Patient, DiagnosticReport, DocumentReference, Observation, Procedure, ServiceRequest, Encounter, EpisodeOfCare, Condition, ImagingStudy, CarePlan, Specimen, BodyStructure and directly referenced Practitioner/PractitionerRole/Organization. Existing T04 identity resolution remains authoritative; namespaces or identifiers are not truncated. Binary/Provenance and other unsupported ownership profiles are excluded pending profile qualification. Actual T09 CAS/history/revision safeguards apply. Manual upload cannot attest source-acquisition completeness: `source_complete=False` suppresses unsupported coverage/closure, even when syntax is valid. No Epic sync is executed or qualified.

## Additive copied-store persistence

Two research-only tables use existing LoopStore transactions: immutable patient-partitioned content-addressed blobs and an append-only journal of content hashes. Exact schema, journal links/sequence, blob metadata root and head are bound into existing T18 hash-chained receipts; no shared migration or new authority table. Journal entries contain only references/metadata, not clinical text. Global integrity scans never fetch report text across patient partitions; scoped content is loaded only after the patient's grant and checked against its digest. Ordinary journal-tail deletion, missing blobs and altered content fail closed. Coordinated whole-database rollback still needs external anchoring.

Original content and representation blobs deduplicate by patient+hash. Record metadata/queued payloads are also immutable blobs. The original raw bytes are stored once per patient digest, not copied into each job state. Each patient has a1000-journal-entry bound; payload/record blobs≤512000bytes. Oversized manifests/results refuse rather than truncate. All previous T09 records, evidence, workspaces, audit chains and contracts remain intact. Source initialization occurs only on an explicitly supplied T18 copied research store, atomically; wiped prior tables cannot be reinitialized over existing receipts.

## Queue semantics and failures

The queue is local and manually advanced over scoped API calls. No worker starts automatically. The only job kinds are document and FHIR, with exact schemas; no arbitrary callback, model or transport name. Requests are stored without JWTs/private keys. Jobs bind patient, owner, credential digest and policy root at enqueue. Status discloses only bounded metadata/result. Run requires a fresh grant, the same owner/credential and unchanged policy root plus expected job version. Any policy change conservatively invalidates execution until an explicit new job is enqueued. Token expiry/revocation denies before processing; restart requires authentication, not restoration of an opaque handle.

Queued cancellation is version checked and serialized against execution. Run/cancel races have one winner. This is **not running/asynchronous cancellation**; that remains a proposal exclusion. Nested transaction rollback prevents failed parsing/ingestion publishing partial source data. Authorized parser failures become a terminal generic failed job; audit/integrity/expiry failures abort the outer operation and cannot be disguised as success. Completed/cancelled/failed records are never reset by idempotent enqueue. No summaries become original evidence or proof of source identity.

## Verification and release scope

Independently frozen references challenge service separation, patient/source/credential isolation, context permissions, actual FHIR/store/CAS, queued revocation/cancellation/concurrency, expiry, audit rollback and immutable evidence tampering. Actual HTML/RTF/text extraction tests are distinguished from model mocks (none executed). Fresh-profile Chrome/CDP exercises actual upload→store→evidence→context and denies an ungranted identity; delayed UI response testing is explicitly a controlled fetch simulation. Token/source/patient changes clear original IDs, files and output; credentials stay out of persistent browser storage.

The independently challenged119-route/36-name inventory was not a complete sensitive primitive inventory. The disposition matrix adds25 omitted primitive/runtime families and11 named exclusion proposals with owners, prerequisites, tests and `pending_user_release_decision`. Every candidate is mapped, but a proposal is **not** an approved release exclusion. No broad/full T19 or clinical acceptance is claimed until the scope/exclusion decisions and human reviews are resolved. Full provider lifecycle, external audit anchoring, proxy/APM logging, independent penetration/load tests and clinical/site review remain pending.

Pause before T20. No real records, credentials, paid calls, downloads, EHR writes, deployment, push, shared migration/restart or clinical activation.

The [FHIR R4 reference specification](https://hl7.org/fhir/R4/references.html) states that subject context is not inherited through a relationship. [FHIR R4 security guidance](https://hl7.org/fhir/R4/security.html) separates authentication, access decisions and audit. The implementation therefore does not use FHIR references as grants or infer patient ownership through generic links. These sources do not establish regulatory compliance or clinical approval.
