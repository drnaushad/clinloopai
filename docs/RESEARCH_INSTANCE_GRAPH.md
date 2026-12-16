# T08 research graph and output contract v1

Inactive engineering draft. Public offline function: `research_pipeline.analyse_snapshot(bundle, trusted_source, patient_id, as_of=aware_datetime)`. No production caller, endpoint, toggle, JavaScript render path, persistent worklist or database migration is added. T07 is the only research coverage authority. The active legacy engine and its response semantics are preserved.

## Pipeline and identities

```mermaid
flowchart LR
  A[Supplied synthetic snapshot plus trusted source] --> V[T04 full-source and ownership validation]
  V --> P[Explicit patient partition]
  P --> X[Actual T06 text and FHIR extraction]
  X --> I[Unchanged T05 identities and collision registry]
  P --> C[Immutable T07 source context]
  I --> M[Actual T07 target and milestone matcher]
  C --> M
  M --> G[T08 immutable graph candidate]
  G --> K[Validate typed records, evidence and graph invariants]
  K --> D[Same instance rows for research detector and browser]
  K --> S[Per-consumer generation-checked atomic publication]
```

`ResearchSnapshot.to_dict()` returns a fresh mutable data copy; `.dumps()` returns canonical Unicode JSON; `.query_obligation(id)` uses an immutable instance index and returns a fresh row or None. `read_snapshot(payload)` strictly reads bounded JSON and validates its structural/evidence consistency. It returns a dictionary, never a publishable ResearchSnapshot or an authenticated assessment. A caller cannot supply coverage flags or override obligations/assessments to `analyse_snapshot`. `_project` is an internal typed boundary for the pipeline and explicit contract tests; it must not be exposed as a clinical input API.

All T05 records keep their existing deterministic IDs. Their flattened graph fields use `{record_id: ...}` references and exact original scalar values. The static T05 type constructors reconstruct and validate records when reading an artifact; no dynamic import/eval is used. `ContractRegistry` catches conflicting full content, declared report versions and ownership. Context-free Anatomy/Cardinality and unresolved Deadline values can share a T05 value ID across separate artifacts. Every graph node is additionally scoped by source_namespace + patient_identity; node IDs alone are never cross-patient join keys.

Graph-only IDs hash patient identity's unhashed key, kind and canonical key using a `t08:` prefix. Builder dictionaries compare the full candidate node/edge on duplicate identity; differing content is refused. Resource identities include source/patient/type/local ID/version; different report content under the same declared version is refused upstream. Relationship identities include role-labelled participants, state and provenance. Snapshot checksum binds complete output, context and assessment time. It is an integrity checksum, not cryptographic authentication of a hospital.

## Entity and relationship schema

Nodes have `id`, `kind`, `source_namespace`, `patient_identity`, `data`. The allowlist is explicit in `research_graph.FIELDS`, `RESOURCE_TYPES`, `KINDS`. It contains T05 patient/source reference/document/revision/span/finding/group/coverage/obligation/deadline/episode assertion/value records; actual supplied resource types (including BodyStructure, Encounter/EpisodeOfCare, order, procedure, specimen, report/result and supported actors); source namespace, actual extracted action mentions, rule+version, action, required milestone, assessment, candidate decision, source fact and unresolved source relationship claims. No unavailable episode/target/specimen is manufactured. Clinical-event subtype and all source timestamps remain in the resource node. A DiagnosticReport node does not imply final availability or review; status and T07 evidence qualification remain separate.

Each hyperedge contains `id`, `kind`, `status`, `participants:[{role,node_id}]`, `provenance`. Direction is expressed by named roles, independent of participant array order. Duplicate role/node pairs are forbidden. Counts below are per relationship; zero-or-many roles do not imply clinical existence.

| Relationship | Required roles and types | Cardinality / meaning |
|---|---|---|
| namespace | source:Source, patient:PatientIdentity | 1 each; configured compartment, not authenticated feed |
| record_field | parent:static T05 type, child:allowed type for named field | 1 each; exact T05 field correspondence, not clinical proof |
| source_assertion | origin:resource, claim:SourceRelationship, target:resource | 1 each; exact supplied JSON pointer/reference, unique supplied referent; source_asserted only |
| extracted_action | action_mention:ActionMention, evidence:EvidenceSpan, finding:FindingMention, group:TargetGroup | 1 action + 1 evidence; 0..n findings, 0..1 group; exact actual T06 extraction; no invented obligation |
| target_binding | mention:FindingMention, target:BodyStructure, witness:SourceFact | 1 mention + 1 target + ≥1 witnesses; conditional snapshot verification under custom T07 annotation profile |
| task_definition | obligation:ObligationInstance, rule:Rule, action:Action, milestone:Milestone | 1 each; individual task, never rule-keyed task identity |
| milestone_coverage | assessment:Assessment, obligation:ObligationInstance, required/covered/missing:FindingMention, decision:Decision | 1 assessment + 1 obligation; 0..n membership and decisions; exact T07 status and membership; unknown group can have no known members |
| candidate_witness | decision:Decision, witness:SourceFact | 1 decision + 0..n available facts; all T07 decisions retained, including rejected/conflicting/unsupported |

```mermaid
erDiagram
  SOURCE ||--o{ PATIENT : compartment
  PATIENT ||--o{ DOCUMENT : source_local
  DOCUMENT ||--o{ REVISION : versions
  REVISION ||--o{ EVIDENCE_SPAN : anchors
  EVIDENCE_SPAN ||--o{ FINDING_MENTION : derived
  TARGET_GROUP }o--o{ FINDING_MENTION : explicit_members_only
  OBLIGATION }o--|| RULE_VERSION : categorizes
  OBLIGATION }o--|| REQUIRED_MILESTONE : requests
  OBLIGATION }o--|| ACTION : requests
  OBLIGATION ||--o{ ASSESSMENT : snapshot_bound
  ASSESSMENT }o--o{ FINDING_MENTION : required_covered_missing
  ASSESSMENT ||--o{ CANDIDATE_DECISION : consumes_T07
  CANDIDATE_DECISION }o--o{ SOURCE_FACT : witnesses
  FINDING_MENTION }o--o{ BODY_STRUCTURE : conditional_profile_binding
  PROCEDURE }o--o{ RESULT : source_assertion_only
  RESULT }o--o{ SPECIMEN : source_assertion_only
  PROCEDURE }o--o{ ORDER : source_assertion_only
  ORDER }o--o{ EPISODE : source_assertion_only
```

The diagram lists entity capabilities, not fabricated entities or proof paths. Actual entities/edges appear only when supplied/extracted. Connectivity, shared side, event counts, code similarity and model confidence cannot establish coverage. SourceRelationship nodes retain unavailable/ambiguous referents without dangling accepted edges. SourceFact retains version-qualified reference, JSON pointer, exact canonical value and source resource SHA256; reader checks these against the retained resource. Original canonical supplied resources are separate from normalized resources. No HTTP/PDF/OCR-byte completeness claim is made.

## Research detector/browser rows

Envelope schema is `clinloop.research.snapshot.v1`; detector `clinloop.research.detector.v1`; browser `clinloop.research.browser.v1`. Both surfaces contain equal `rows` from the same projection. Each row preserves obligation ID, required finding IDs, rule/version, source namespace/local patient and typed patient ID, report revision ID, required action and milestone, full original T05 deadline/provenance, required/covered/missing mention IDs, status, reasons, complete T07 assessment/candidate decisions/source witnesses, `quality_state`, `clinical_state='inactive_research'`, `authorizes_closure=false`. Context/as-of and graph snapshot ID remain at the shared envelope, avoiding a self-referential hash in each row.

Six states are preserved: supported, partial, unresolved, rejected, conflicting, unsupported. Supported refers only to the requested research milestone. All envelope/assessment flags deny clinical use, clinical closure and whole-care completion. No completed-care badge is emitted. Candidate claims lacking a documentary source span or milestone profile remain explicit issue codes; missing/unowned/version-ambiguous evidence cannot be manufactured into qualifying candidates. All supplied scoped source resources remain accessible even when candidate construction is unavailable.

## Time, replay and atomicity

Clinical occurrence, performedDateTime/performedPeriod start/end, result issued, authoredOn, source meta.versionId, original document text, assessment as-of and explicit deadline remain distinct. Partial/unknown authored strings are kept verbatim, never assigned invented midnight precision. No ingestion clock is supplied; no timestamp is fabricated. Input ordering does not establish clinical chronology. T07 handles late/future/inverted/unknown evidence and conflicting revisions. New snapshots recompute assessments; they do not inherit earlier support or pick a latest version. Persistent lifecycle reconciliation is deferred to T09/T17.

C10 contract testing supplies an explicitly dated T05 deadline to the private projector and actual T07 matcher; T06 itself creates unresolved deadlines. `supported_late` is an inactive quality observation only when supported qualifying candidate witness times are known and all later than that deadline; otherwise timeliness is unresolved/not assessed. It never alters coverage, deadlines, outreach or escalation.

`ResearchSession.begin(source, patient)` reserves a monotonic generation ticket before computation. Switching patients clears visible prior data immediately. A failed candidate retains the last valid snapshot for the same patient. `publish(ticket,snapshot)` fully validates before assigning one immutable pointer under a per-session lock; wrong source/patient, session or stale generation cannot replace current data. Same-patient overlapping requests are protected. No global mutable patient graph exists. These are local synchronous publication contracts; real browser rendering, persistence and multi-process coordination are not implemented or claimed.

## Scope limits

This remains the narrow T06 breast-text/supplied-resource + custom `urn:clinloop:research:t07:*` synthetic research profile. No universal report extraction, authenticated Epic/FHIR source profile, biological equivalence, access restrictions, regulatory approval, clinician approval or hospital readiness. The legacy/browser runtime remains unchanged. T03 completeness/OCR, T09 persistence, T10 worklist UI, T11 second reader, T12 formal instance evaluation, T14 broader bilingual interpretation, T17 source profiles and T18–T21 authorization/independent clinical validation remain pending. Graph serialization repeats complete decisions in three data views for auditable consistency; size and inherited T07 scan costs are measured and remain limitations.
