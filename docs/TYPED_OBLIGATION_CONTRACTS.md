# Typed findings and obligation instances — T05 draft contract v1

These immutable contracts are an **inactive data foundation**. No current extractor, detector, graph, API, database, worklist, browser or second reader uses them for decisions. They do not establish diagnoses, identity equivalence, completion, clinical approval or authorization. The one configured institution/source per instance/database contract in `SOURCE_IDENTITY.md` remains in force.

## Explanation for clinicians

A report, a sentence in that report, a physical lesion and a follow-up task are different things. Two left-breast masses must be representable as two findings with two biopsy obligations. If one mass needs biopsy and specialist review, it needs two tasks. If the report only says “several masses,” the software must keep one unresolved group instead of inventing individual lesions.

These contracts keep exact original evidence alongside derived descriptions. A new report version creates new mention/task identities. An asserted connection to an earlier lesion or report can be recorded, but it does not merge identities or carry forward a completed status. Every record's `authorizes_closure` property is false.

## Identity boundaries

| Identity | Representation and meaning |
|---|---|
| Patient in trusted source | `PatientIdentity(SourceIdentity, local_id)`; namespace derived from server-controlled institution/source, with strict local ID syntax. Names/DOB are not keys. |
| Logical document | `DocumentIdentity(SourceReference)`; type/local ID in the trusted source and patient context, without a version. An approved URL alias yields the same logical reference. |
| Document revision | `DocumentRevision(document, version, original_text, text_status)`; supplied version (or explicit `None`) plus exact text content hash. A content change cannot silently be the same revision. |
| Finding mention | `FindingMention`; exact revision/span anchor plus declared interpretation version. A mention identifies a source assertion, **not a biological lesion**. |
| Biological target | An optional `ReferenceLink(kind='target')` can retain a supplied `BodyStructure` reference and assertion state. There is no manufactured `lesion_id`, global biological key or automatic longitudinal equivalence. |
| Clinical episode | `ReferenceLink(kind='episode')` retains an explicit Encounter/EpisodeOfCare assertion, candidates/conflicts, or an unresolved reason. It is not inferred from time or anatomy. |
| Obligation instance | `ObligationInstance`; source-anchored scope, rule/version, action, milestone, recommendation and episode assertion. Rule ID alone is not task identity. |
| Completion evidence | `CompletionEvidence`; supplied resource/version, exact documentary evidence, milestone and asserted targets. It is not a completion decision. |

FHIR references remain source-scoped assertions. These constructors do not query the source, confirm resource ownership, attest endpoint aliases, or reconcile a cross-hospital identity. Future clinical adapters must first pass T04 source/ownership/reference validation. In particular, constructing patient-scoped references alone does not prove that a source resource really belongs to that patient.

```mermaid
erDiagram
  PATIENT_IDENTITY ||--o{ DOCUMENT_IDENTITY : scopes
  DOCUMENT_IDENTITY ||--o{ DOCUMENT_REVISION : has
  DOCUMENT_REVISION ||--o{ EVIDENCE_SPAN : anchors
  EVIDENCE_SPAN ||--o{ FINDING_MENTION : supports
  EVIDENCE_SPAN ||--o{ TARGET_GROUP : anchors
  FINDING_MENTION }o--o{ TARGET_GROUP : declared_members
  FINDING_MENTION ||--o{ COVERAGE_REQUIREMENT : scope
  TARGET_GROUP ||--o{ COVERAGE_REQUIREMENT : scope
  COVERAGE_REQUIREMENT ||--o{ OBLIGATION_INSTANCE : defines_scope
  OBLIGATION_INSTANCE }o--|| REFERENCE_LINK : episode_assertion
  OBLIGATION_INSTANCE }o--|| DEADLINE : provenance
  COMPLETION_EVIDENCE }o--o{ FINDING_MENTION : source_asserted_targets
  IDENTITY_RELATION }o--o{ DOCUMENT_REVISION : may_supersede
```

These are data relationships, not activated graph edges or closure criteria.

## Public types

Modules: `src.clinloop_engine.clinical_identity` contains identity/evidence/value types; `obligation_instances` contains clinical records and exports `ContractRegistry`, `dumps`, `loads`; `clinical_contract_codec` implements the static bounded codec. No dependency was added.

- `PatientIdentity(source, local_id)` uses trusted `SourceIdentity`; serialized namespace never constructs source configuration. Approved aliases with the same institution/source tuple retain the same identity.
- `SourceReference(patient, reference)` accepts syntactically valid relative or explicitly approved absolute `Type/id[/_history/version]`, canonicalizes the base, retains version, and refuses a conflicting Patient reference. `DocumentIdentity(reference)` requires an unversioned document reference. A caller must separate version information explicitly; it is never silently discarded.
- `DocumentRevision(document, version, original_text, text_status='unknown')` retains original UTF-8 text unchanged, capped at 128,000 bytes; status is complete/incomplete/unknown as an **assertion**, not measured completeness. Unknown version remains `None`. It does not preserve PDF/HTTP/image bytes; T03 is separate.
- `EvidenceSpan(revision, start, end, quote)` uses zero-based half-open **Unicode code-point** indices, not UTF-8 byte or grapheme offsets. Quote must equal the exact nonempty slice. No normalization, translation or whitespace cleanup is applied. Repeated identical words at different offsets remain distinct.
- `Anatomy(site=None, laterality='unknown', conflicts=())` preserves supplied normalized site/laterality and conflicting descriptions. Conflicting laterality requires at least two distinct descriptions; it cannot hide conflicts under “left.” No anatomy extraction/ontology equivalence is performed.
- `Measurement(value, unit, evidence)` accepts a bounded finite decimal string and explicit unit, retaining original quote separately. Canonical decimal text does not round significant digits or convert units. Unit semantic correctness/UCUM mapping and numeric extraction are not proven by this contract.
- `Cardinality(exact=None, minimum=None)` accepts one positive integer count or an unknown count. `minimum=2` represents plural unknown cardinality; it never creates two target objects. Booleans, nonpositive values and simultaneous exact/minimum assertions are refused.
- `ReferenceLink(patient, kind, status, references=(), evidence=None, reason='')`: target→BodyStructure, specimen→Specimen, episode→Encounter/EpisodeOfCare. `source_asserted` needs one reference and evidence; `conflicting` needs at least two and evidence; `unresolved` needs a reason and may retain candidates. All contexts must agree. “Source asserted” does not mean independently verified.
- `FindingMention(evidence, anatomy, cardinality, assertion='unknown', uncertainty=(), measurements=(), links=(), derived_text=None, interpretation_version='manual.v1')`: assertion can be present/absent/uncertain/conditional/historical/unknown/conflicting. Uncertain/conflicting assertions need reasons. Measurements/links must be same patient and revision. Original evidence and derived text are separate.
- `TargetGroup(evidence, cardinality, members=(), assignment='unresolved', interpretation_version='manual.v1')`: each known member must be a distinct single-target mention from the same patient/revision. Known exact count bounds even partial membership. Two interpretation versions of one source anchor cannot count as two members. Explicit complete membership requires exact count equal to member count. No expansion of plural prose into invented members.
- `CoverageRequirement(scope, mode)` takes a single mention or group. `all_explicit` means the *declared membership list* is complete: exact one mention, or an explicitly enumerated group. It does **not** mean care occurred. `unresolved_group` retains unknown/partial scope; `required_mentions` then returns no invented individual assignments.
- `Deadline(due_at, basis, evidence, policy_ref=None, reason='')`: known source recommendation or rule-policy deadline needs a timezone-aware instant and source evidence; rule policy also needs an explicit policy reference (use a versioned institutional reference). Unknown deadline requires `due_at=None` and reason. Instants canonicalize to UTC. This records declared provenance, not deadline calculation or clinical appropriateness.
- `ObligationInstance(coverage, rule_id, rule_version, action, milestone, recommendation, episode, deadline, uncertainty=())`: evidence anchors must share patient/revision. Action and milestone are explicit bounded codes, not synonyms inferred by the schema. Multiple targets/rules/actions/milestones remain distinct. No clinical status, closure flag or inherited completed time exists.
- `CompletionEvidence(reference, evidence, milestone, asserted_targets=())`: patient contexts must agree; earlier target revisions may be referenced. One procedure may assert coverage of multiple mentions, without proving any match or closing any obligation. Resource status/milestone semantics remain future T07 qualification.
- `IdentityRelation(left, right, kind, status, evidence, reason)` represents `supersedes` or `biological_equivalence_assertion` with source_asserted/unresolved/conflicting status. Supersession links same-kind revisions/mentions/groups/obligations; biological assertions link mention pairs or BodyStructure-reference pairs. It does not merge IDs, establish transitive equivalence, select an active revision, or transfer clinical state. Direction for `supersedes` is **left supersedes right**; source ordering is not inferred.
- `LegacyObligation(patient, original_key, rule_id, historical_status, trigger_reference=None)` preserves coarse historical identity/status with resolution fixed to `unresolved_legacy_scope`. It has no individual target mapping. Trusted source provenance must already be established; unknown legacy databases cannot be promoted or relabelled with this class.

The default `manual.v1` is a derivation-version label, not a clinical rule approval. Applications introducing another interpretation must supply a new explicit version and reconcile rather than count it twice. Constructors check structural consistency, not the medical truth of asserted values or text meanings.

## Stable keys, revisions and collision policy

IDs are domain-separated, versioned full SHA-256 identifiers, never list counters or rule/category/laterality/wording-only keys. Source text is not Unicode-normalized. Explicitly unordered collections canonicalize after rejecting duplicates; source text order and offsets remain meaningful. Top-level packet order and approved base aliases do not affect serialization. Equivalent aware instants serialize in canonical UTC. Naive timestamps are refused.

A mention ID is its revision/span anchor plus interpretation version; changing extracted anatomy at the same identity is conflicting replay, not last-write-wins. Obligation identity binds scope, rule/version, action, milestone, recommendation and episode assertion; changed deadline facts at the same key are conflicting replay. New document version/content gives a new revision, mention and obligation identity. Explicit relation records can describe supersession/equivalence assertions without automatic inheritance. An absent source version cannot be invented from arrival order or timestamps.

`ContractRegistry.add(record)` recursively compares **unhashed canonical identity keys and complete content**, not just IDs. It rejects collisions, conflicting facts at one ID and two texts claiming the same document/nonmissing source version. It rejects mixed source namespaces even across separate root records, and conflicting patient-ownership assertions for the supported patient-owned logical resource types across versions. An actual source lookup is still required before clinical use. Additions are atomic: failure preserves previous state. Identical duplicate replay is idempotent. Registry is local in-memory draft validation, not a database, persistent collision ledger or authorization boundary; callers must retain/use it when collecting records.

`dumps(tuple_of_records)` and `loads(payload, trusted_source)` use a strict static type allowlist and recompute/check every ID. Unknown schema/types/fields, added closure/status fields, foreign namespace, duplicate JSON keys, nonfinite values and malformed/deep inputs are refused with a generic error. Envelope is `schema='clinloop.contract.v1'`, `clinical_use_authorized=false`, and records. All metadata and full original text are explicit in this synthetic artifact; real-data privacy/storage policy is outside T05. Reuse of existing strict JSON imposes **512,000 UTF-8 bytes**, a depth limit of 32, and bounded collections. Oversize input is refused; nothing is silently truncated.

## Compatibility and next adapters

No existing event/loop IDs, status, rule configuration, database schema or API payload changed. The R018 containment and T04 safeguards remain the active behavior. No old record automatically becomes an individual lesion or an activated instance. Clinical activation requires separately approved T06 extraction, T07 linkage/closure qualification, T08 detector/graph/browser migration, T09 persistence, T10 UI and T11/T12 reader/evaluation work. T18/T19 patient/team authorization and independent clinical validation remain separate requirements.

This v1 text-span representation is not a PDF/OCR/image-coordinate system, a longitudinal lesion crosswalk, a FHIR profile validator, a semantic fact checker, a correction/retraction resolver or a matching algorithm. Distinct mentions may still describe the same biological target; source-asserted membership is not proof otherwise. Multiple independently enumerated findings sharing one indivisible span need better source anchors or an unresolved group, not fabricated offsets. Clinical target reconciliation and operating thresholds are unfinished.

Synthetic executable examples: `docs/examples/t05_contract_examples.json`. They demonstrate representability and serialization only. No clinician approval or measured patient accuracy follows from them.
