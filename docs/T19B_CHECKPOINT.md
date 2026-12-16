# T19-B — scoped authorization completion checkpoint

**Bounded engineering implementation is verified. Full T19 release acceptance remains pending eleven scope/exclusion decisions and accountable human reviews.** No proposed exclusion is labelled approved.

Baseline `d84955b8cddc243f4db63eef9fde7b045580e05f`. Implementation `d4dbad9401a59433fd5776a16a4df6769fd27a45`; traceability fix `0601a9b6f33b78a9d129e3190f5765a6c7b75bcd`. Branch `feature/phase1b-t19b-completion-20261204`.

## Simple explanation

An explicitly authorized service can upload bounded synthetic text/HTML/RTF or one patient's supported FHIR records. A separately authorized reviewer can retrieve unchanged original evidence and prepare local context. Nothing is sent to a model or hospital. Patient counts use the authoritative backend. Queued work rechecks owner, credential, permissions, policy revision and job version before processing. Queued cancellation has one winner against execution; running cancellation is not claimed.

## Verification

- **2,970 locked +116 exact host =3,086 passing main tests**, **334** subtests. **36** new T19B cases. One optional imaging capability unavailable;102 pinned dependency versions match.
- Independent frozen25-case semantic packet; final independent run54passed, plus additive traceability-delta checks. **8/8** targeted copied-source mutations killed on exact backend hashes. Root actual source grammar/restart/failure tests4passed. No mocked inference is reported as actual inference.
- Actual fresh-profile Chrome/CDP: service file upload→copied store→human evidence/context, wrong-identity denial, source/patient/token switching, no persisted credentials, three viewport sizes and no runtime errors. Deferred-fetch race simulation is labelled separately. Model inference count **zero**.
- First full run retained2968passes+one stale regulatory reference failure. Corrected SR20/CYBERSECURITY to the active same-origin response boundary, added browser-access regression; final full suite passed. No test assertion/reference label was weakened.
- Historical300 synthetic cases (207development/93holdout): all non-provenance metrics equal T19. The final traceability delta changes docs/tests only; benchmark runtime sources are unchanged. No clinical accuracy claim.
- **24 protected workspaces /17,862 tracked fingerprints**,179 prior public T17,77 T18 and81 T19 evidence files unchanged. Available saved heads/statuses checked; older manifests provide content fingerprints only.
- Bounded actual workload:10uploads+10local contexts, median upload27.49ms,360-byte upload response; FHIR ingest191.39ms. Copied SQLite/WAL3,131,512bytes;20source blob rows/10journal rows, demonstrating original-text/hash deduplication. Peak process RSS1,683,996KiB includes host/import environment; no hospital SLA, load or memory optimization claim.

[Architecture and contracts](ADR_T19B_AUTHORIZED_SOURCES.md) · [complete dispositions/policy/test matrix](T19B_AUTHORIZATION_MATRIX.json) · [machine receipt](../qualification/t19b/t19b-acceptance-receipt.json) · [independent findings](../qualification/t19b/independent-final-security-review.md) · [browser evidence](../qualification/t19b/browser-runtime.json) · [reproducible commands](../qualification/t19b/COMMANDS.md).

## Findings and source changes

The119decorators/36name candidates were not a complete sensitive-entrypoint inventory. Independent review added25primitive/runtime families and mapped every candidate to implementation or an explicit pending proposal. All119historical route case tuples remain identical; legacy source moved byte-for-byte to a test-only file. The27 earlier import adaptations preserve assertions, with a documented source-read path adjustment. Fresh supported runtime imports no old auth/clinical/FHIR composition; tests explicitly reconstruct only their frozen fixture.

Global source-journal validation initially read extraction text across partitions. Review caught this before executable disproof; source records now live in immutable patient-scoped blobs and global journal scans read references/metadata only. New UTF8 originals have an explicit format/method; a RED test proved an invented extracted view could otherwise be paired with different bytes, and exact UTF8 equality is enforced. FHIR allowed-path disproof caught missing supported episode/shared-actor records; the narrow validated profile was repaired without relaxing identity. Generic failed-job outcomes prevent unsupported processing being falsely labelled queued/completed; all partial source mutations roll back.

Two additive tables in copied research stores hold immutable blobs and append-only journal references. Exact schema/sequence/hash/head/blob metadata are bound into existing T18 receipts. Ordinary journal-tail deletion, blob loss and content tampering fail closed. Coordinated whole-database rollback requires external anchoring. Every previous clinical rule/closure barrier remains in place; uploaded bindings remain explicit source claims, and manual FHIR acquisition is incomplete rather than authoritative closure evidence.

## Limits and pending decisions

Supported uploads are UTF8 text and bounded inert HTML/RTF. Native/scanned PDF, DOCX, OCR, images/DICOM and other ownership profiles remain disabled pending qualification. Context preparation is **not inference**. T18 ingestion remains service-only; no human role gains implicit service powers. Queued jobs are local/manual, with no automatically scheduled worker or external side effects. Known incomplete/conflicting extraction can be retained as evidence but cannot be treated as usable model context. Source identity/completeness is not invented.

The eleven proposal groups cover legacy contracts, closure/outreach, external transports, inference/imaging/OCR, global cohorts/pilot, administration, separate synthetic applications, legacy utility/static contracts, other source formats, old graph contracts and asynchronous schedulers/running cancellation. Public fixed synthetic applications remain usable and unchanged outside the authorized app; their factory/import status is not permission to accept patient data. All proposals remain `pending_user_release_decision`. The broader all-legacy-families positive-path criterion is not falsely checked off.

Institutional/security/privacy/clinical reviews, real provider lifecycle, external anchoring and penetration/load/proxy reviews remain pending. No real records, credentials, paid/model calls, downloads, push, deploy, shared migration/restart or clinical activation. **Paused before T20.**
