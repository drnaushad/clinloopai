# Phase 1B T04 checkpoint — cross-hospital patient identity safety

1 December 2026, Asia/Seoul. **Engineering checkpoint complete within the single-source deployment contract below. Draft pending accountable human clinical review. Paused before broader architecture. Clinical use is not authorized.** Only synthetic data were used.

## Results in simple language

Hospital A and Hospital B can both have a patient numbered `1001`. Those numbers do not identify the same person. Before this repair, the app could discard the hospital address and combine their histories. A synthetic positive stool test from Hospital A was incorrectly marked followed up using Hospital B's colonoscopy. This happened through both direct ingestion and the browser analysis pipeline.

The repaired paths refuse that mixed-source input and ask for reconciliation. Tests show that an ordinary same-source, same-patient colonoscopy still closes the corresponding synthetic obligation. The existing protection against a generic biopsy closing unresolved breast-target follow-up is preserved.

Each configured clinical installation/database now belongs to one institution and one source. A different hospital needs its own installation/database at this checkpoint. The app does not guess identity from a name, date of birth, bare local ID or a report-supplied URL. Uncertain imports are refused or held; their absence must not be interpreted as a normal report. This is a bounded engineering improvement, not proof of real-patient accuracy or complete hospital security.

## Exact baseline, result and preservation

- Baseline: `ab017088b0d085a7a006f0ab28aedcbd0d6622bf`, branch `fix/phase1b-r018-containment-20261201`, retained unchanged in `$WORKSPACE/clinloopai-phase1b-r018-20261201`.
- Implementation commit: **`5c8b842fe8c5a3518450af6c48bb1b5af35ea3b4`**, branch **`fix/phase1b-t04-source-identity-20261201`**.
- Isolated clone: `$WORKSPACE/clinloopai-phase1b-t04-20261201`. It has a private Git directory; it is not a checkout inside a protected worktree. No existing branch was reset or rewritten.
- Tested decision/build/test source digest: `67ba2ae8ccfd5dc7af4373ed7abf2d5b55d45c60b91b97a6b3e957d4fa995e38`. This digest includes code, tests, browser/build assets and dependency files selected by `scripts/safety_release_check.py`; it excludes this prose report and the self-referential release-status file.
- A subsequent documentation-only checkpoint commit records this report; its exact hash is in [checkpoint-receipt.json]($WORKSPACE/phase1b-t04-20261201-evidence/checkpoint-receipt.json). This avoids claiming a document contains its own future commit hash.
- Six protected workspaces have matching before/after HEAD, tree, status, branch and worktree inventories. All **2,539** historical tracked-source fingerprints from the original five-workspace manifest match. The R018 checkpoint's tracked working tree is clean.
- `closure_scope.py` and `tests/test_r018_containment.py` are byte-identical to the baseline, as are all three requirements files. Eighteen R018 regression cases pass. No approvals were copied forward.

Receipts: [baseline.json]($WORKSPACE/phase1b-t04-20261201-evidence/baseline.json), [preservation-check.json]($WORKSPACE/phase1b-t04-20261201-evidence/preservation-check.json), [protected-before.json]($WORKSPACE/phase1b-t04-20261201-evidence/protected-before.json), [protected-after.json]($WORKSPACE/phase1b-t04-20261201-evidence/protected-after.json), [changed-files.json]($WORKSPACE/phase1b-t04-20261201-evidence/changed-files.json).

No push, merge, deployment, shared-service restart, real-record access, credential access, paid inference or model download was performed. This report makes no new claim about the running public website or live Epic configuration. Earlier remote-main/PR observations remain historical; this slice did not update GitHub.

## Independently reproduced failure and root causes

An independent test author created the collision tests before the source repair. At the exact baseline they produced **4 failed / 5 passed**, confirmed by the parent run. Both resource orderings were exercised. The complete eight-resource fixture contains distinct hospital authorities with identical Patient, DiagnosticReport, Observation and Procedure IDs and different histories. It mapped two people to one patient group. Existing conflicting-event-content checks happened to stop downstream processing for that complete fixture; that incidental stop was not source isolation.

The smaller, clinically consequential four-resource fixture contains Hospital A's positive FIT and Hospital B's completed colonoscopy, with both patients locally called `1001`. Because it avoids conflicting duplicate event content, **R017 incorrectly became closed**. The repair rejects both complete and partial cross-source bundles before normalization. This is one synthetic clinical scenario exercised through two paths, not two independent patient cohorts.

| Cause in baseline | Exact baseline location | Repair and current location |
|---|---|---|
| Patient-reference suffix matching discarded server/path authority | `fhir_ingest.py:190` (`_ref_id`) | Strict absolute-reference parsing and pre-normalization checks: [src/clinloop_engine/fhir_ingest.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/fhir_ingest.py:190), [src/clinloop_engine/source_identity.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/source_identity.py:35) |
| FullUrl aliases from distinct servers became identical `Type/id` values | `fhir_ingest.py:1141` (`_full_url_map`), then resource resolution | Validate the raw Bundle before alias reduction; retain supplied original references separately: [src/clinloop_engine/fhir_ingest.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/fhir_ingest.py:1166) |
| Patient grouping and graph equality saw only the already-reduced local ID | `bundle_to_events`, browser preprocessing and graph build | Source-aware mapping stamps namespace; graph rejects mixed namespaces before atomic replacement: [src/clinloop_engine/fhir_ingest.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/fhir_ingest.py:1212), [src/clinloop_engine/temporal_hypergraph.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/temporal_hypergraph.py:186) |
| Snapshot/loop/mirror keys could not recover discarded institution context | `loop_store.py` local patient/type/id keys | Persistent one-source database binding plus resource-owner checks, before clinical writes: [src/clinloop_engine/loop_store.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/loop_store.py:343), [src/clinloop_engine/loop_store.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/loop_store.py:415) |
| Same-origin transport restrictions alone could permit another hospital's path on the same host | FHIR search/bulk request helpers | Approved source-path checks supplement existing origin/token/redirect guards: [src/clinloop_engine/source_identity.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine/source_identity.py:67) |
| Cache/cursor identity and unknown legacy provenance lacked a trusted source compartment | `second_reader.py`, sync cursor keys, database startup | Namespace-qualified cache/cursor context; reject unknown legacy promotion and mismatched restart configuration |

These are source-context defects upstream of clinical closure. Adding a hospital string only to a final worklist would be too late. Demographic matching and accepting arbitrary request URLs would introduce different unsafe identity assumptions.

FHIR's logical resource ID is scoped to its resource type and server, with version identity separate. This design preserves that distinction using configured source compartments; it is not a complete FHIR conformance validator. See [HL7 R4 resource identity](https://hl7.org/fhir/R4/resource.html#id) and [Bundle reference context](https://hl7.org/fhir/R4/bundle.html).

## Architecture and data flow

```mermaid
flowchart TD
  C[Institution-controlled source configuration] --> N[Stable institution/source namespace]
  N --> V[Validate raw references and endpoint paths]
  I[Synthetic FHIR Bundle, search, bulk or folder input] --> V
  V -->|unknown or conflicting| H[Refuse and reconcile; preserve prior state]
  V -->|validated same source| R[Resolve aliases; retain supplied versions]
  R --> G[Namespace-aware events and atomic graph]
  R --> O[Parsed resource archive and owner ledger]
  G --> D[One source-bound SQLite database]
  O --> D
  D --> W[Worklists, graph, audit and source-qualified cache/cursor]
  X[Patient and care-team authorization] -. separate unfinished requirement .-> W
```

The trusted root is `CLINLOOP_INSTITUTION_ID` + `CLINLOOP_SOURCE_ID`, set by institution-controlled server configuration. Their canonical tuple yields a stable SHA-256 namespace. It is an identifier, not a credential or cryptographic attestation. `CLINLOOP_SOURCE_ENDPOINTS` lists explicitly approved endpoint bases/paths for that source; aliases do not change namespace. HTTPS is required except configured local loopback HTTP synthetic fixtures. Payload text, filenames, `meta.source`, names and DOB do not configure the namespace.

Effective patient identity is `(namespace, local Patient ID)`. Effective resource identity adds resource type/logical ID; supplied version remains separate. One namespace per database preserves current local loop keys and URL fragments within the instance. Comparing those bare values between instances remains unsafe. Different sources require separate application instances/databases; this does not implement multi-tenant routing or a cross-hospital identity crosswalk.

Validation runs before context-losing normalization. Foreign authorities, deceptive path prefixes, contradictory patient fields and known cross-patient result/order/specimen/episode relationships are refused. Missing referenced resources are not fetched and never inherit the referring record's patient. A persistent owner ledger also rejects reassignment of a previously known resource to another patient across snapshots and corrections. Checks are repeated inside write transactions to avoid a validate/write race.

Original **parsed resource objects**, supplied fullUrls/version IDs and canonical JSON hashes are archived idempotently. This is not retention of original HTTP bytes, document files, page images or complete OCR evidence. Clinical correction, deletion and retraction semantics still need profile-specific qualification. T03 and T17 remain open.

The clinical API returns a generic controlled reconciliation refusal (HTTP 422) for invalid linkage or patient reassignment, with prior snapshots, loops and cursors preserved. Missing clinical source configuration or unknown legacy provenance makes the default store unavailable (503). Clinical loops are not silently marked normal after an import refusal.

Alternatives considered: (1) global composite keys and a multi-tenant router would require a much larger migration and authorization design; deferred, (2) infer source from URLs or demographics lacks trusted authority; rejected, (3) attach a namespace to an existing unproven database would manufacture provenance; rejected. The chosen minimum is the original T04 reject/containment approach, with an explicit operational boundary. Full deployment contract: [docs/SOURCE_IDENTITY.md]($WORKSPACE/clinloopai-phase1b-t04-20261201/docs/SOURCE_IDENTITY.md).

## Complete lifecycle trace and boundaries

The focused trace inspected producers, normalizers, persistence and consumers; it is not a claim of an every-line audit of the entire product. Exact AST-verified source locations and disposition for **20 lifecycle areas** are in [lifecycle-trace.json]($WORKSPACE/phase1b-t04-20261201-evidence/lifecycle-trace.json). Existing graphify output was used only for navigation; its older graph is not current-source or clinical evidence.

| Path | Action or explicit boundary |
|---|---|
| FHIR ingestion / resource normalization | Validate raw source before alias reduction; stamp namespace and supplied resource/version context. |
| SMART backend/search | Require source configuration before authentication; bind client/store source; validate each page entry and approved request path. No actual Epic login was attempted. |
| Bulk FHIR | Check source/job paths before authenticated reads; validate exported resources before patient extraction, spool/mirror commit and cursor advancement. Existing budgets and rollback remain. |
| Folder and single-file exports | Validate original envelope before dropping fullUrl; resolve explicit aliases; unknown UUID subject inference disabled in a bound source. A 510-resource late-failure test rolls back. |
| Manual documents / clinical notes | Imported outside reports and note attachments held in clinical source-bound mode without verified linkage. Authored note text remains an authenticated operator assertion for the selected patient, not independently verified identity truth. |
| Imaging / AI / PACS scanner | Unknown source filing/scanning held before patient merge; a bare DICOM PatientID is insufficient. Existing malformed timing validation order retained. |
| MIMIC / OMOP | Existing local-ID converters remain research adapters. Their outputs need an explicitly configured source adapter before clinical import; no inferred institutional identity or actual dataset access. |
| Persistence / loops / mirrors | Database header binds one source; store refuses foreign detections, conflicting owners and cross-patient known references. Local loop IDs preserved within compartment. |
| Temporal graph / clinical detector | Atomic namespace validation and additive detection metadata. Existing patient, status, time, duplicate-event and R018 checks remain. |
| Second reader | Validate source/subject before model; namespace qualifies cache key/context; supplied version contributes to digest. Models mocked; no clinical LLM performance claim. |
| Worklists / patient dashboard | Bound-store rows and graph responses include namespace; patient URL local fragments unchanged within installation. No new patient/team entitlement policy. |
| Clinical API / audit | Default configured store mandatory; invalid import rollback/refusal; new audit/access records retain source detail. Historical audit chain not rewritten. |
| Incremental sync / restart | Client/store binding before reads, namespaced cursor, same-namespace reopen succeeds; wrong/absent source refuses. |
| CDS Hooks | Supplied `fhirServer` must equal an approved configured base in a bound service. |
| Browser / SMART-HAPI browser sandbox / report-model gateway | Research only. Browser rejects mixed absolute authorities before preprocessing. Relative-only research input cannot reveal missing origin. Sandbox JS and independent gateway do not establish institutional provenance. |

Direct unbound `LoopStore` construction and `set_store` injection remain trusted in-process research/test compatibility APIs. They must not be exposed as an alternate clinical store or client-selectable tenant switch. Server configuration and deployment review must enforce this distinction. Source isolation is not patient authorization.

## Before and after: measured cases

| Synthetic case | Baseline | Repaired |
|---|---|---|
| Two full hospital histories, identical local Patient/report/Observation/Procedure IDs | Two people grouped as one; downstream conflicting-content guard refuses this particular full case | Refused before source identity is erased |
| A's positive FIT + B's completed colonoscopy, same local Patient ID | **R017 closed** in direct and browser paths | Both paths refused for unresolved/conflicting source |
| One source / same patient / completed colonoscopy | R017 closed | R017 closed |
| Approved relative references and two configured same-source absolute aliases | Existing valid reference behavior | All three positive controls close; namespace remains stable |
| Same-source resource correction tries moving to another patient | Previously no persistent source-owner ledger | Refused; original snapshot/loops retained; API returns controlled 422 |

Exact receipts: [before-behavior.json]($WORKSPACE/phase1b-t04-20261201-evidence/before-behavior.json), [after-behavior.json]($WORKSPACE/phase1b-t04-20261201-evidence/after-behavior.json), [t04-independent-red.txt]($WORKSPACE/phase1b-t04-20261201-evidence/t04-independent-red.txt), [t04-parent-red.txt]($WORKSPACE/phase1b-t04-20261201-evidence/t04-parent-red.txt). Current source digest in the probe is the `fhir_ingest.py` file hash, distinct from the full tested-source digest above.

No additional unresolved result appeared in the measured valid same-source closure controls. This small challenge set does not estimate a false-unresolved rate. Holding outside reports, unknown provenance and unverified PACS linkage will increase reconciliation work; its frequency, clinical consequences and operating thresholds have not been measured on a clinical cohort.

## All 16 required regression scenarios

Sixty new identity regression cases are split across `test_source_identity_collision.py` (9), `test_source_namespace_identity.py` (30), and `test_source_identity_integration.py` (21). One further parameter case verifies that source-identity changes require clinical review. File links: [tests/test_source_identity_collision.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/tests/test_source_identity_collision.py), [tests/test_source_namespace_identity.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/tests/test_source_namespace_identity.py), [tests/test_source_identity_integration.py]($WORKSPACE/clinloopai-phase1b-t04-20261201/tests/test_source_identity_integration.py).

| # | Required scenario | Demonstrated acceptance / limit |
|---|---|---|
| 1 | Two hospitals, same Patient ID | Mixed inputs refused; separate scoped databases keep histories distinct and reject cross-write. |
| 2 | Same report IDs | Full independent collision fixture retains different authorities until refusal. |
| 3 | Same Procedure IDs | Full fixture plus partial cross-source false-closure regression. |
| 4 | Two patients, one hospital | Valid histories remain independent; supplied/previously-known cross-patient result links refused. |
| 5 | Relative/absolute references | Relative and approved alias controls pass; history version preserved, deceptive prefixes refused. |
| 6 | Repeated imports | Version archive idempotence and same-source sync replay; no invented second patient. |
| 7 | Approved same-source endpoints | Explicit aliases preserve one namespace and valid closure; same-host unapproved path refused. |
| 8 | Unknown/contradictory source | Missing/partial config, wrong DB namespace, conflicting subject fields, unsafe URLs and multiple patient actors refused. |
| 9 | Missing patient reference | No inheritance from sole Patient entry; unknown folder UUID is not guessed to be a patient. |
| 10 | Corrected/amended records | Supplied v1/v2 retained; owner reassignment refused across snapshots and API. Full correction/retraction adjudication remains T17. |
| 11 | Incremental sync | Cursor/source checks plus a real synthetic loopback HTTP search feed; no external server accessed. |
| 12 | Restart/persistence | Same-source restart recovers state/cursor/audit; wrong or missing configured source refuses. |
| 13 | Cross-patient closure | Partial wrong-hospital procedure refuses through direct/browser paths; foreign detection cannot enter scoped store; valid same-source controls remain. |
| 14 | Cache isolation | Namespace in cache key/context and version in digest; invalid source prevents model call. Model result mocked. |
| 15 | Legacy synthetic DB | Existing data/audit remain readable through unbound research library; cannot promote unknown provenance, even an empty initialized schema. No live migration. |
| 16 | R018 preservation | Existing 18 containment cases pass and source/test bytes match baseline exactly. |

## Verification, failures and exclusions

Final locked container run: **1,615 main tests passed, 211 subtests passed, 88 main tests skipped, 3 existing deprecation warnings; zero failures/errors**, API import preflight passed. It used existing image `sha256:7ec614f9248949fc6d3ff7f87db429a7db1a13df4dee7d3c15234cf458cb348d`, Python 3.12.15, with **102 applicable lock entries matching installed versions**. Four pre-existing pinned test-tool wheels were installed only in the ephemeral container's `/tmp`; no new download or dependency-file change.

Container execution was network-disabled, read-only root/source, non-root, no capabilities/ports/shared-service mounts; only new evidence was writable. Test command: `python -B -m pytest tests/ src/tests/ -q -ra -p no:cacheprovider --basetemp=/tmp/phase1b-pytest --junitxml=/evidence/full-suite.xml`. Full reproducible runner: [offline_verify.py]($WORKSPACE/phase1b-t04-20261201-evidence/offline_verify.py).

The **87** skipped Git/Node main cases were selected by exact test IDs and rerun on the host: **87 passed, none skipped**. This is complementary evidence from Python 3.11/pytest 7.4 plus host Git/Node, not a claim that those tools ran inside the locked image. Combined: **1,702 distinct main cases passed**, plus **211 subtests**, with **one optional imaging case skipped** (`test_torchxrayvision_if_installed`, unavailable optional model/weights). No weights were downloaded. JUnit's container `tests=1914` includes subtests and skips; it must not be added to 1,615 as extra main tests.

A focused host subset passed 129 cases with two deselected because the API/real-HTTP fixtures were verified in the locked container. A first host TestClient attempt stalled and was interrupted; it is not recorded as a passing run. The container rerun covered the API cases successfully.

Final logs and counts: [full-suite.txt]($WORKSPACE/phase1b-t04-20261201-evidence/full-suite.txt), [full-suite.xml]($WORKSPACE/phase1b-t04-20261201-evidence/full-suite.xml), [host-supplement.txt]($WORKSPACE/phase1b-t04-20261201-evidence/host-supplement.txt), [host-supplement-command.json]($WORKSPACE/phase1b-t04-20261201-evidence/host-supplement-command.json), [verification-summary.json]($WORKSPACE/phase1b-t04-20261201-evidence/verification-summary.json), [container-dependencies.json]($WORKSPACE/phase1b-t04-20261201-evidence/container-dependencies.json). Three warnings concern existing Starlette/httpx, BioMCP transport and `datetime.utcnow` deprecations.

Earlier evidence is retained rather than overwritten: first full run **8 failed / 1,586 passed / 87 skipped**; second **1 failed / 1,603 passed / 88 skipped**; later green checkpoints **1,610**, **1,613**, **1,614**, then final **1,615** passing main cases as regressions were added. Initial failures identified required explicit source fixtures for connector auth, second-reader safe invalid-input return semantics, a minimal mirror-ID fixture, an invalid-DOB test that reused one Observation ID across two patients, and DICOM timing-validation order. Repairs retained source boundaries and the original test intent. A later ownership rollback worked but surfaced as HTTP 500; a failing regression preceded the controlled 422 repair. No failing safety case was skipped or deleted to obtain green.

Existing test changes are explicit: SMART/bulk selection fixtures now configure synthetic institution/source/endpoints; the invalid-DOB isolation fixture gives patient Q its own Observation ID; clinical-review classification gains the source module. No frozen clinical labels were changed. An exploratory generator-input graph test initially requested unsupported new behavior; it was corrected to verify the existing list-only contract and atomic rejection, not misreported as a production fix. The first host supplement had one stale-provenance failure; status was rebound to exact tested bytes, and all 87 cases passed. Latest source metadata was refreshed after the final API change and rechecked.

Mutation sensitivity in a disposable source copy bypassed source validation: the original **4 failing / 5 passing** independent result reappeared. No real workspace was mutated. The required seeded synthetic benchmark ran offline on **300 trajectories (207 train / 93 holdout)**, with all four comparators scoring 1.0 on that generator. This shows the benchmark still runs; it does not measure patient/source/lesion-instance accuracy, bilingual extraction or clinical effectiveness. It ran before the final API exception-to-422-only change; that later change is covered by the final full suite. Evidence: [mutation-receipt.json]($WORKSPACE/phase1b-t04-20261201-evidence/mutation-receipt.json), [synthetic-benchmark.txt]($WORKSPACE/phase1b-t04-20261201-evidence/synthetic-benchmark.txt).

## Exact changed files and decisions

The implementation commit changes 27 files; the documentation commit adds this report. Exact hashes are in [changed-files.json]($WORKSPACE/phase1b-t04-20261201-evidence/changed-files.json).

| File(s) | Modification |
|---|---|
| `src/clinloop_engine/source_identity.py` (new) | Central trusted namespace, endpoint/path/reference and supplied-owner validation. |
| `fhir_ingest.py` | Validate before normalization; strict absolute parsing, namespace/version metadata. |
| `loop_store.py` | Persistent compartment, owner ledger, parsed-original archive, atomic guarded writes, source-bearing audit/worklist metadata. |
| `loop_detector.py`, `temporal_hypergraph.py` | Additive detection namespace and atomic mixed-namespace refusal. |
| `fhir_sync.py`, `bulk_fhir.py`, `fhir_folder.py` | Connector/store source binding, request paths, raw-envelope validation, namespace cursor and archive handling. |
| `clinical_api.py` | Required configured default store; guarded source-aware ingestion and controlled 422 rollback. |
| `second_reader.py` | Pre-model validation and source/version-qualified cache context. |
| `patient_graph.py`, `cds_hooks.py` | Scoped graph mapping/output and configured FHIR-base checks. |
| `imaging_api.py`, `imaging_scanner.py` | Hold unverified external imports/PACS linkage; scoped reevaluation. |
| `governance.py`, `scripts/clinical_review_packet.py` | Source policy participates in rule fingerprints and pending clinical-review scope. |
| `tests/test_source_identity_collision.py`, `tests/test_source_namespace_identity.py`, `tests/test_source_identity_integration.py` (new) | 60 synthetic source/owner/transport/store/cache/API regressions. |
| `tests/test_bulk_fhir.py`, `tests/test_smart_auth.py`, `tests/test_fhir_input_boundaries.py`, `tests/test_clinical_review_packet.py` | Explicit fixture and review-classification changes described above. |
| `js/engine_manifest.json` | Refreshed packaged engine hashes, no integrity bypass. |
| `data/safety_release_status.json` | New candidate digest and test receipt; clinical authorization remains false. Historical checkpoint receipt retained separately. |
| `docs/SOURCE_IDENTITY.md` (new), `docs/reviews/phase1b-t04-20261201.json` (new) | Deployment/migration contract and exact-source pending review packet. |

Source root for bare filenames in this table: `$WORKSPACE/clinloopai-phase1b-t04-20261201/src/clinloop_engine`. [software-review.json]($WORKSPACE/phase1b-t04-20261201-evidence/software-review.json) records correctness, security, maintainability, regression and clinical-safety review, with explicit limits. The new human-review packet contains **16 pending source files, 15 requiring clinician review, zero approvals**. Software tests and AI review do not approve clinical use.

## Compatibility and migration findings

- **Clinical startup changes intentionally:** explicit institution/source configuration and a new scoped DB are required. Unknown existing DBs are refused; no automatic migration is attempted. Operational rollout needs its own approved plan.
- **Legacy research stays readable:** synthetic legacy data/loop IDs/worklists/cursors/audit remain available through existing unbound library wiring. That compatibility path does not confer trusted clinical provenance.
- **No existing DB is rekeyed or relabelled.** A future transition must use independently established source identity, explicit reconciliation and a reversible migration on a copy. Relative-only legacy objects cannot establish origin from their content.
- **Bound store reopen requires the same namespace.** Backups must preserve the source header; endpoint alias truth needs institution verification. A namespace must not be recycled for another hospital/source.
- **Loop IDs and patient URL fragments remain local.** Namespace is represented by the bound database and additive response metadata. A future shared database/router/export aggregator must use composite identity; this slice does not authorize one.
- **Old audit hashes and evaluation results are not rewritten.** New audit/access detail carries source; old results retain their original source/metric scope. New namespace tests are separate evidence, not retroactive validation.
- **Rejected source/owner changes are atomic.** Known invalid folder/API/sync inputs leave prior clinical state and cursor intact. Handling valid new evidence after a clinical amendment still needs T17 profile-specific rules.

## Remaining limits, next task and pause

T04's engineering acceptance is satisfied for the stated one-source-per-instance/database scope. Human acceptance and broader clinical/security requirements remain open:

1. Lesion/target/specimen/episode **obligation instances are not implemented**. Two breast masses are still not represented by a qualified independent-instance architecture. The preserved R018 barrier is conservative containment. T05–T10 remain essential.
2. Patient and care-team authorization is separate: existing roles are insufficient for hospital entitlements. **T18/T19** must define and enforce default-deny grants before patient access. Namespace metadata does not grant access.
3. Missing-reference qualification, ambiguous alias/version/profile conformance, deletions/retractions, out-of-order corrections and verified external-source crosswalks are incomplete (**T17**). The source validator does not claim all FHIR invariants.
4. Parsed-object retention is not complete original-document/page/OCR preservation (**T03**). Imported external reports and PACS remain held until trusted identity linkage exists; the reconciliation workflow and its clinical burden require design/evaluation.
5. Same-rule extraction multiplicity, second-reader instance identity (**T11**), bilingual medical extraction (**T14**), whole-report coverage and local/cloud model qualification remain pending. No real model was evaluated here.
6. Instance-level recall/precision and incorrect-closure metrics on independently adjudicated all-eligible cohorts (**T12/T13**), followed by a separately approved hospital silent pilot (**T21**), remain required. No real records were accessed.
7. Institution-controlled configuration, alias verification, SSO/access policy, encryption/backup/restore, security assessment and Korean/US site ethics/privacy/regulatory decisions need named human owners. This checkpoint supplies no regulatory approval.

**Recommended next implementation task after your checkpoint review: T05 — define typed finding and obligation-instance contracts**, using source namespace as an upstream invariant, with independent synthetic identity/cardinality tests before any graph/storage migration. T03 remains separately queued for original-source completeness. Patient/team authorization is T18/T19, not T17. Do not start the broader architecture automatically.

Original roadmap updated in place: [plan.md]($WORKSPACE/phase1-clinical-safety-20261201/tasks/plan.md) and [todo.md]($WORKSPACE/phase1-clinical-safety-20261201/tasks/todo.md). They retain the historical baseline and all 21 tasks; Checkpoint A and full Phase 1B are not marked complete. **Pause here for user review.**
