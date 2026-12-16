# S04–S06: explicit-source reasoning and lifecycle authority

Status: inactive synthetic engineering candidate; human clinical/security review pending.
Baseline: `fab2bc1f2f55cca5254a6e2663a13525b43642a5`.

## Decisions

1. Extend the existing evidence catalog with opt-in S04 extraction. The legacy pipeline remains default. Same-revision mention aliases require identical positive explicit target identity, anatomy, all target/specimen/episode link signatures, and consistent measurements. Original mentions remain immutable. This is documentary identity, not proof that two biological lesions are equivalent. No cross-report equivalence is inferred.
2. Preserve independent obligations for explicit enumerated targets. Unresolved, negative, conditional and contradictory references cannot become positive identity support. Parse the whole identifier/timestamp token; valid prefixes of invalid evidence cannot be accepted. Deadline support requires an absolute timezone-qualified timestamp inside the recommendation evidence. Unassociated standalone deadlines remain unknown.
3. T07 remains the only clinical coverage assessor. T08 graph, T09 persistence and T10 UI project those assessments. No model, graph connectivity or administrative action creates clinical completion. Source status changes remain conservatively invalidating under T17; opaque version IDs do not establish order.
4. T17 replay identity includes normalized reassessment time and extraction profile. Same facts at a later time are assessed again; exact same-time requests replay idempotently. Profile cannot switch beneath an existing journal. Existing journal formats remain verifiable. Direct T19B ingest refuses patients with T17 journal heads to prevent two unsynchronized write paths.
5. All authorized worklist/analytics reads use LifecycleWorklist. Withdrawn support is masked as unresolved while exact historical evidence remains available under authorization. Reopening is based on persisted prior support, not the latest row alone. No clinical closure or inferred retirement is added.
6. Models select immutable evidence-span IDs and action types from original source, without candidate answer edges. S06 V1 requires the existing S04 catalog to support every semantic edge. Short aliases change identifiers only; both model profiles see identical original text and ordered quotes. Preserve rejected and accepted raw proposals as detached immutable snapshots.
7. Prospective S06 alignment only connects a complete original clause to its unique same-occurrence typed action with an explicit appended semicolon episode suffix. Source, patient, revision, exact quotes and semantic gates remain mandatory. Canonical derived duplicate proposals share one relation while original proposals and their indices remain recorded. This adapter is separate from frozen S05 V1 scoring, and is not activated in production.
8. Authentication registry uses a reentrant mutex: a real weakref cleanup callback may run during JSON allocation inside registration. Cross-thread serialization and original digest/configuration checks remain intact. A subprocess regression forces this exact garbage-collection re-entry.

## Storage/API consequences

No schema migration, shared database change, new clinical decision engine, production route or UI recomputation. Extraction profile is a trusted constructor setting, never an HTTP-supplied claim. Existing patient/source-qualified policy gates and atomic store contracts remain authoritative. Integration uses copied synthetic stores and supplied FHIR resources; source assertions do not authenticate a hospital. Upload→FHIR conversion in the integration fixture is explicitly manually authored.

## Known limits

Conservative unresolved identity may reduce recall. Standalone unlabelled BodyStructure references, separately stated deadlines, unknown revision ordering and unsupported report families require further qualified evidence. Full paginated reading at 100 synthetic obligations is slow; no cross-request cache or integrity/authorization bypass is introduced to hide this. The prospective adapter needs fresh actual-model requalification. No externally sealed clinical labels or clinical approval are available.
