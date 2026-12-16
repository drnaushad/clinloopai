# Source compartments — Phase 1B T04 draft

Clinical use is not authorized. Patient identity isolation is not patient/team access authorization, clinical validation or proof that a source assertion is true.

## Deployment contract

One clinical application instance and its SQLite database belong to **one institution and one source namespace**. Source identity comes from institution-controlled server configuration, never from patient names, dates of birth, filenames, `meta.source`, report text or a request-supplied URL. Different institutions/sources need separate instances/databases at this checkpoint. A future multi-tenant database/router needs its own migration and authorization design.

Required configuration for an environment-created clinical store or FHIR connector:

- `CLINLOOP_INSTITUTION_ID`: stable institution code, not a patient identifier.
- `CLINLOOP_SOURCE_ID`: stable source-system code within that institution.
- `CLINLOOP_SOURCE_ENDPOINTS`: comma-separated, institution-verified FHIR endpoint bases and any explicitly approved same-source job/storage endpoint paths. May be empty for a source with no remote endpoints. Unknown absolute references are then refused.

These configuration values and aliases require institutional ownership/approval before a clinical deployment. Software does not certify that two configured aliases really represent the same institution/source. No such human approval is asserted by these tests. Endpoint origins and paths both matter. HTTPS is required except explicitly configured local loopback HTTP test servers. Existing redirect, download-origin, token-forwarding and FHIR identifier guards remain in force.

Namespace identity is a deterministic SHA-256 of the institution/source tuple. It is an identifier, not a password, authorization token or cryptographic attestation. Approved aliases do not change it. A patient's effective identity is `(namespace, local Patient id)`; a resource's identity adds resource type/logical id, with version retained separately. Local IDs, patient URL fragments and loop keys remain unchanged *within that instance*; comparing those bare values across instances is unsafe.

## Processing contract

Validate source/reference context before aliases are reduced to local references. Refuse mixed/unknown authorities, disguised prefixes, contradictory patient fields and known cross-patient result/order/specimen/episode links. Never fetch a report-supplied reference to discover its patient. Unknown referents do not acquire a patient from their parent. Mappers stamp namespace and supplied resource version metadata; graphs refuse mixed namespaces, and stores refuse detections belonging to another namespace.

The persistent namespace binding cannot be reassigned. An ownership ledger refuses movement of a source resource type/id to another patient, including corrected records. Parsed original resource objects, fullUrls, supplied version IDs and canonical JSON hashes are archived idempotently. This is not preservation of original HTTP bytes, PDF/image files or page-level OCR evidence; T03 remains pending. Retaining a version does not establish its clinical authority or adjudicate all corrections/retractions.

Sync clients and stores must have the same configured namespace. Cursors and second-reader cache keys include namespace; second-reader context also includes supplied source version. New audit/access records include source context. Old audit records are not rewritten. Worklist and patient-graph responses carry namespace metadata. This does not add patient/team entitlements.

## Conservative boundaries

Outside-report filing, imported clinical-note attachments and unverified imaging/AI/PACS imports are held in a source-bound clinical instance until verified source/patient linkage exists. A matching bare DICOM PatientID or demographic similarity is insufficient. Authored note text remains an explicit authenticated-operator assertion in the selected source/patient context; it is not automatic demographic matching or independently verified clinical truth. Read-only extraction does not establish filing permission or identity correctness.

The browser, local report-model gateway, MIMIC/OMOP evaluation and legacy unbound library wiring remain research workflows. They do not establish trusted institutional provenance. The browser refuses mixed absolute source authorities before preprocessing; relative-only bundles from different origins cannot reveal their origin by themselves and must never be presented as verified clinical imports.

## Legacy data and recovery

No destructive migration is implemented or authorized. Only a new clinical database can acquire a namespace binding. A legacy database, even an empty initialized schema, is refused because an unscoped connection or unknown historical provenance may exist. Synthetic legacy databases remain readable with the existing unbound research library; they cannot be promoted by guessing a source or changing a URL. Do not wire an unbound `LoopStore` into a clinical service. `set_store` and direct constructors remain trusted in-process integration/testing interfaces, not remote tenant selectors.

An actual legacy transition needs independent source/identity evidence and an explicitly approved, reversible migration on a copy. Old worklists, loop IDs, snapshots, cursors and audit evidence must remain available. Fresh scoped stores have no inherited clinical approvals or cursor history. Backup/recovery must preserve the namespace header and must be reopened with the same institution/source configuration. Endpoint alias changes require institutional verification; a namespace must never be reused for another source.

Remaining clinical gates include target/lesion/specimen/episode qualification, missing-referent reconciliation, complete version/retraction semantics, patient/team authorization, independent clinical evaluation and institutional privacy/security/ethics/regulatory review in Korea and the US.
