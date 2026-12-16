# Phase 1B T05 checkpoint — typed finding and obligation-instance contracts

1 December 2026, Asia/Seoul. **T05 engineering complete as an inactive data-contract foundation. Pending human source review; paused before T06. No clinical use, accuracy or hospital readiness is established.** Only synthetic data were used.

## Simple explanation

A report, a sentence in the report, a physical lesion and a follow-up task are different things. The new contracts can retain two left-breast masses as two mentions and two biopsy obligations under the same R018 rule. One finding can also have separate actions or milestones. A statement such as “several masses” can remain an unresolved group without invented lesions.

Original source text and its exact location stay separate from normalized descriptions. A new report revision gets new identities; it does not inherit a completed task or presumed biological equivalence. One procedure's source assertion about several targets can be recorded, but this schema cannot decide whether it actually completed their care.

**The current app still uses its existing conservative engine.** T05 did not activate the contracts, extract breast targets, replace closure logic, migrate databases or change pages. The same generic-biopsy challenge remains one coarse **open** R018 record, with the original deadline. This is expected until separately reviewed T06–T10 work.

## Baseline and exact local result

- Verified T04 documented checkpoint: **`bdfaef096ed637d9d15059908277b4ecd6aae3f4`** on `fix/phase1b-t04-source-identity-20261201`; parent implementation **`5c8b842fe8c5a3518450af6c48bb1b5af35ea3b4`**. These match both Git and the T04 checkpoint receipt.
- New independent clone: `$WORKSPACE/clinloopai-phase1b-t05-20261201`; branch **`feature/phase1b-t05-obligation-contracts-20261201`**. Separate private Git directory, no hard-linked checkout or protected worktree changes.
- T05 implementation commit: **`263307f7673913293232cc211e9daef5c61c5bb7`**. A documentation-only follow-up adds this checkpoint report; its exact resulting HEAD is in [checkpoint-receipt.json]($WORKSPACE/phase1b-t05-20261201-evidence/checkpoint-receipt.json).
- Tested source digest: `67c4c69b5ed5e6844ec80f65ab8bed7d514a379c72165aea165a6618b67be96b`, using the existing release-provenance algorithm. It includes source/tests/build/dependency inputs, excluding self-referential release status and prose docs. Report commit does not change tested source bytes.
- All **seven** protected Git inventories and **3,994** tracked-file fingerprints match. The **75** indexed T04 evidence files also retain their hashes. All **95 pre-existing `src/` files** remain byte-identical, including R018 containment, T04 source identity, source ownership/validation, transaction logic and clinical decision paths. Dependency locks and browser manifest are unchanged.

Receipts: [baseline.json]($WORKSPACE/phase1b-t05-20261201-evidence/baseline.json), [preservation-check.json]($WORKSPACE/phase1b-t05-20261201-evidence/preservation-check.json), [activation-boundary.json]($WORKSPACE/phase1b-t05-20261201-evidence/activation-boundary.json), [changed-files.json]($WORKSPACE/phase1b-t05-20261201-evidence/changed-files.json). The earlier T04/R018 reports and pending review records are preserved as historical evidence, not upgraded to clinical approvals by user engineering authorization.

No GitHub push, PR merge, deployment, shared-service restart, existing-database migration, real-record/credential/production-system access, model download or paid API call occurred. No new claim about the live website or Epic connectivity follows from this local checkpoint.

## Focused investigation of existing structures

The ten requested source files and their relevant producers/consumers were inspected before implementation. Current AST locations are recorded in [identity-structure-inspection.json]($WORKSPACE/phase1b-t05-20261201-evidence/identity-structure-inspection.json). Existing graphify output was queried only for navigation: older graph 2,099 nodes, traversal found 450 and displayed 28 under its budget. Its truncation and age are explicit in [graph-navigation.txt]($WORKSPACE/phase1b-t05-20261201-evidence/graph-navigation.txt); it is not current clinical evidence. No graph/model regeneration was performed.

| Existing representation | Location | Consequence and T05 decision |
|---|---|---|
| `ObligationRule` template, `EventType`, `LoopStatus` | `clinical_ontology.py:103` | Rule template is reusable vocabulary, not a patient/lesion instance. Leave catalog and status semantics unchanged. |
| `ClinicalNode`, `TemporalHyperedge`, one edge per trigger/rule | `temporal_hypergraph.py:95`, `:114`, `:433` | Events and rule edges do not express independent finding/action identity. No graph migration in T05. |
| `LoopDetection` and counter ID | `loop_detector.py:24`, `:93` | Detection output is not a stable obligation-instance contract. Preserve existing output and containment. |
| Dictionary-based target/specimen/laterality checks | `closure_scope.py:64` | Existing R018 barrier refuses unproven coverage; it is not typed extraction or biological equivalence. Preserve it byte-for-byte. |
| Trusted `SourceIdentity` and raw-reference guards | `source_identity.py:48`, `:131` | Reuse as upstream invariant; no tenant routing, inferred URL namespace or cross-hospital merge. |
| Source-aware event mapping and version heuristics | `fhir_ingest.py:1212`, `:1243` | Reuse source identity concepts; do not substitute the new contract for existing ingestion or revision handling. |
| Nodule/finding lists, then per-rule deadline/region dictionaries | `radiology.py:365`, `:1449`, `:1501` | Useful extraction facts already exist, but per-rule aggregation can compress multiplicity. Extraction/mapping remains T06. |
| `loop_key(patient, rule, trigger)` | `loop_store.py:338` | Coarse persisted identity is unchanged; T09 migration must be separately designed and approved. |
| Category deduplication, rule suppression and category-based flag IDs | `second_reader.py:252`, `:265`, `:274` | These are not instance-preserving; T11 remains pending. No reader/model change. |
| Rule-set and rule-status comparisons | `src/validation/accuracy_harness.py:37` | Existing harness counts rule IDs, not finding/action instances. No clinical evaluation migration or retroactive metric claim in T05; T12 remains pending. |

The repair is additive: three small contract/codec modules, existing strict JSON and source identity utilities, explicit review classification and tests. No second event engine, matching service or shadow database was introduced.

## Proposed and implemented architecture

The pre-implementation public specification is retained in [contract-spec-before-implementation.md]($WORKSPACE/phase1b-t05-20261201-evidence/contract-spec-before-implementation.md); independent corrections and dispositions are in [spec-review-addendum.md]($WORKSPACE/phase1b-t05-20261201-evidence/spec-review-addendum.md). Implemented reference: [docs/TYPED_OBLIGATION_CONTRACTS.md]($WORKSPACE/clinloopai-phase1b-t05-20261201/docs/TYPED_OBLIGATION_CONTRACTS.md). Its complete signatures, states, bounds, identity rules and limitations are authoritative for contract v1.

```mermaid
flowchart TD
  S[Trusted institution/source configuration] --> P[Source-local patient identity]
  P --> D[Logical document]
  D --> R[Exact document revision and original text]
  R --> E[Original evidence span]
  E --> F[Finding mention]
  E --> G[Unresolved or explicitly enumerated target group]
  F --> C[Coverage requirement: declared scope only]
  G --> C
  C --> O[Obligation instance: rule/version/action/milestone]
  E --> O
  L[Explicit or unresolved episode assertion] --> O
  T[Deadline and source/policy provenance] --> O
  X[Completion evidence and asserted target list] -. does not close .-> O
  Q[Supersession or biological-equivalence assertion] -. does not merge IDs .-> F
  O --> J[Bounded deterministic JSON and atomic conflict registry]
  B[Current clinical engine] -. no new-contract consumer .-> Z[Existing R018/T04 behavior preserved]
```

### Seven distinct identity concepts

1. **Document identity:** source-local logical resource/reference in declared patient context, canonical across approved endpoint aliases.
2. **Revision identity:** document + supplied version (or unknown) + exact text hash. A missing version is never invented; changed contents are distinct revisions.
3. **Finding mention identity:** revision/span anchor + declared interpretation version. Identical wording at different positions stays distinct. A changed interpretation of one span is not a new physical target.
4. **Biological lesion identity:** no fabricated biological key. Optional supplied BodyStructure links and biological-equivalence assertions preserve declared relationships and uncertainty; they do not prove equivalence.
5. **Episode identity:** explicit Encounter/EpisodeOfCare source assertion, conflicting candidates or unresolved reason. No temporal/anatomical guessing.
6. **Obligation identity:** source-anchored scope + rule/version + action/milestone + recommendation + episode assertion, independent of rule ID alone. Conflicting deadline facts at one identity cannot overwrite silently.
7. **Completion evidence identity:** source resource/version + documentary evidence + declared milestone/targets. Recording it never transfers or authorizes completion.

### Implemented validated contracts

| Contract family | Source | Important validated properties |
|---|---|---|
| `PatientIdentity`, `SourceReference`, `DocumentIdentity`, `DocumentRevision`, `EvidenceSpan` | [src/clinloop_engine/clinical_identity.py]($WORKSPACE/clinloopai-phase1b-t05-20261201/src/clinloop_engine/clinical_identity.py:97) | Trusted out-of-band namespace, approved reference aliases, strict local IDs, version separation, exact original text and half-open Unicode code-point spans. |
| `Anatomy`, `Measurement`, `Cardinality`, `ReferenceLink` | [src/clinloop_engine/clinical_identity.py]($WORKSPACE/clinloopai-phase1b-t05-20261201/src/clinloop_engine/clinical_identity.py:186) | Explicit unknown/conflicting states; bounded finite decimal values/units and source quotes; no invented count; typed target/specimen/episode references and patient consistency. |
| `FindingMention`, `TargetGroup`, `CoverageRequirement` | [src/clinloop_engine/obligation_instances.py]($WORKSPACE/clinloopai-phase1b-t05-20261201/src/clinloop_engine/obligation_instances.py:24) | Multiple mentions, original versus derived text, all-member patient/revision/count checks, no duplicate source-anchor targets, explicit versus unresolved membership. |
| `Deadline`, `ObligationInstance` | [src/clinloop_engine/obligation_instances.py]($WORKSPACE/clinloopai-phase1b-t05-20261201/src/clinloop_engine/obligation_instances.py:105) | Aware UTC instants, supplied source/policy provenance or explicit unknown; distinct actions/milestones; consistent patient/revision/episode context. |
| `CompletionEvidence`, `LegacyObligation`, `IdentityRelation` | [src/clinloop_engine/obligation_instances.py]($WORKSPACE/clinloopai-phase1b-t05-20261201/src/clinloop_engine/obligation_instances.py:156) | Multi-target source assertions without closure; historical coarse status remains unresolved compatibility data; explicit relationships do not merge IDs or inherit completion. |
| `ContractRegistry`, `dumps`, `loads` | [src/clinloop_engine/clinical_contract_codec.py]($WORKSPACE/clinloopai-phase1b-t05-20261201/src/clinloop_engine/clinical_contract_codec.py:45) | Atomic replay/conflict checks, supported source-resource owner consistency, one namespace per collection, static type allowlist, full ID recomputation and strict bounded JSON. |

All 17 data records are frozen typed dataclasses. `authorizes_closure` is a read-only false property; no mutable clinical status, completed time or matching operation is added. The new contracts have **no existing-source callers**. Runtime rule fingerprints were not changed to pretend inactive code is an enabled decision path; the overall candidate source digest and new human-review packet bind the added code. Future activation requires an explicit decision-dependency review.

## Determinism, collision and revision policy

Identity construction is domain-separated and versioned (`clinloop.contract.v1`, full SHA-256). It is not based on category, laterality, anatomical/wording similarity, rule ID or list position alone. Patient/revision consistency checks compare the underlying context, not just hashes. Registry compares unhashed canonical keys **and full content**, retaining previous state after any failure.

Repeated import, duplicate identical replay, root-resource order, explicitly unordered membership order, approved aliases and equivalent aware timezone representations are stable in the measured cases. Original text/offsets remain meaningful and unchanged; changing the source's order/content is not a replay. No NFC/case/whitespace normalization changes original evidence.

Two contents claiming one source document/nonmissing version are refused together. Different facts at the same mention/interpretation key or different deadlines at one obligation key are conflicting replay. New document contents/version or an explicit new interpretation produce new IDs; no completed status exists to inherit. Explicit equivalence/supersession is representable but does not choose an active revision or establish transitive biological identity. Supersession convention is left supersedes right; constructors do not medically verify the assertion.

The in-memory registry also rejects mixed namespaces and contradictory patient-ownership declarations for supported patient-owned logical resource types across versions. This is internal consistency, **not proof of real source ownership**. A future clinical caller must still pass T04's actual configured-source/store ownership validation. Shared/multi-patient document or profile-specific exceptions remain unresolved outside this patient-report contract.

Serialization accepts only known types and exact fields, uses the existing duplicate-key/nonfinite JSON defenses, and verifies every supplied ID against reconstructed content. It refuses source override, extra completion/status fields, unknown schema/type, excessive depth or oversize payload. Source text cap: **128,000 UTF-8 bytes per revision**; JSON envelope cap: **512,000 UTF-8 bytes**, depth 32, bounded collections. Nothing is silently truncated. This is a contract artifact, not a universal report-import feature.

## Synthetic examples and before/after evidence

Four executable/roundtripped examples are in [docs/examples/t05_contract_examples.json]($WORKSPACE/clinloopai-phase1b-t05-20261201/docs/examples/t05_contract_examples.json), reproducible with [generate_examples.py]($WORKSPACE/phase1b-t05-20261201-evidence/generate_examples.py):

- Two left-breast mentions with two R018 result obligations and a separate procedure milestone; independent source recommendations/deadlines retained.
- Korean/English plural statement with minimum two targets, unknown exact count and no invented individual members or deadline.
- New report revision with explicit supersession assertion, plus one procedure's multi-target assertion; no identity merge or closure.
- Historical coarse “closed” R018 record preserved as `unresolved_legacy_scope`, with no lesion assignments or inherited clinical completion.

| Case | T04 baseline | T05 result |
|---|---|---|
| Generic biopsy for two left masses, current engine | One coarse R018 **open**, deadline `2026-01-31T09:00:00` | Exactly the same active count/status/deadline |
| Partial mixed-hospital FIT/colonoscopy input | Refused by T04 | Still refused |
| Valid same-source FIT/colonoscopy control | Closed | Still closed |
| Two findings / same rule, contract representation | No typed contract API | Distinct mention and obligation IDs coexist; this is manually constructed representation, not newly implemented extraction |
| Unknown plural group | No typed unknown-cardinality contract | Unknown/minimum count retained, zero fabricated members |
| Same span reinterpreted twice as two targets | Early T05 implementation incorrectly accepted explicit group | Explicit and unresolved group modes both refuse after independent RED probe |
| One source report/reference claims two patient owners | Early T05 collection accepted contradictory declarations | Atomic refusal preserves prior registry state |

Exact active before/after receipts: [before-active-behavior.json]($WORKSPACE/phase1b-t05-20261201-evidence/before-active-behavior.json), [after-active-behavior.json]($WORKSPACE/phase1b-t05-20261201-evidence/after-active-behavior.json), [before_after_contract_probe.py]($WORKSPACE/phase1b-t05-20261201-evidence/before_after_contract_probe.py). They deliberately show no active-engine instance migration.

## Independent tests, failures and full verification

**123 new contract cases pass:** 103 independently specified cases before core implementation, two parent-integrated group regressions from the fresh reviewer, and 18 parent identity/adversarial cases. Three additional parameter cases verify all new modules require clinical source review. The independent initial RED was a missing-contract **collection failure**, not 103 executed failures or clinical incidents. Parent primitive RED initially had 8 failures from absent API, then 2 failures/8 passes for absent value types. A first root-CWD test invocation and failed relative write path are retained as tooling errors, not clinical evidence.

Meaningful later RED cases: one hash-collision patient-context failure; one mixed-root namespace failure; three new source-review classification failures; two duplicate-anchor group failures; five ownership-contradiction failures with one valid positive control passing. Each was repaired and rerun. The independent reviewer also identified incomplete group count/context and biological-reference type constraints before implementation; both were incorporated. Group-fix scratch RED/GREEN and findings are retained under `reviewer-probes/`. No external cross-model/provider call or human clinical review was performed.

Focused run: **215 passed** (contracts, R018, source collision/namespace and source-review tests). Final complete offline container suite: **1,738 main tests passed, 211 subtests passed, 91 main skips, zero failures/errors**, API import preflight passed; 3 pre-existing deprecation warnings. All 18 R018 and all 60 T04 regressions pass. These source/test files remain byte-identical to T04.

The 90 Git/Node skips were selected by exact test IDs and rerun on host: **90 passed, none skipped**. Combined: **1,828 distinct passing main cases +211 subtests**, with **one optional imaging case skipped** because torchxrayvision/model weights are unavailable. No weights were downloaded. JUnit's container `tests=2040` includes subtests and skipped cases and must not be added as another main-test count.

Environment: existing image `sha256:7ec614f9248949fc6d3ff7f87db429a7db1a13df4dee7d3c15234cf458cb348d`, Python 3.12.15; all **102 applicable lock entries match** installed packages. Four existing pinned test-tool wheels were installed only into ephemeral `/tmp`. Containers used read-only root/source, non-root UID, no network/capabilities/ports/shared-service mounts; only new evidence was writable. Complementary host uses Python 3.11/pytest 7.4 plus Git/Node; it is not the same locked runtime.

Full command and reproducible runner: [offline_verify.py]($WORKSPACE/phase1b-t05-20261201-evidence/offline_verify.py); logs [full-suite.txt]($WORKSPACE/phase1b-t05-20261201-evidence/full-suite.txt), [full-suite.xml]($WORKSPACE/phase1b-t05-20261201-evidence/full-suite.xml), [host-supplement.txt]($WORKSPACE/phase1b-t05-20261201-evidence/host-supplement.txt), [host-supplement-command.json]($WORKSPACE/phase1b-t05-20261201-evidence/host-supplement-command.json), [container-dependencies.json]($WORKSPACE/phase1b-t05-20261201-evidence/container-dependencies.json), [verification-summary.json]($WORKSPACE/phase1b-t05-20261201-evidence/verification-summary.json). Warnings are existing Starlette/httpx, BioMCP transport and `datetime.utcnow` deprecations. No required relevant executable case remains blocked. Actual clinical/model/source/pilot validation was intentionally not undertaken in T05.

Intermediate evidence is preserved. Before the final owner guard, the full container already passed 1,732 cases +211 subtests; final adds six owner/positive-control cases. The initial host selection incorrectly treated `ReportStudyTests` as a module path and exited before running tests; selection was corrected using real file boundaries, then all 90 passed. No test expectation was weakened, frozen label changed, safety test deleted/skipped or dependency threshold lowered. Existing tests changed only by adding the three source-review classification parameters.

Required benchmark ran on final bytes: **300 seeded synthetic trajectories, 207 train/93 holdout**, all four comparators scored 1.0 on that generator. This verifies old benchmark execution and generated figures, **not the new instance contracts or clinical accuracy/recall**. The active engine is unchanged; the benchmark supplies no evidence that T06–T12 are complete. [synthetic-benchmark.txt]($WORKSPACE/phase1b-t05-20261201-evidence/synthetic-benchmark.txt). Earlier benchmark/check receipts are retained with `pre-owner-` prefixes.

## Changed-file inventory, compatibility and review gate

Implementation commit has 11 changed files; the documentation follow-up adds this report. Full hashes are in [changed-files.json]($WORKSPACE/phase1b-t05-20261201-evidence/changed-files.json); final inventory includes the report in [final-changed-files.json]($WORKSPACE/phase1b-t05-20261201-evidence/final-changed-files.json).

| File | Purpose |
|---|---|
| `src/clinloop_engine/clinical_identity.py` (new) | Source/patient/document/revision/evidence and validated clinical-value records. |
| `src/clinloop_engine/obligation_instances.py` (new) | Finding/group/coverage/deadline/obligation/completion/legacy/relationship records. |
| `src/clinloop_engine/clinical_contract_codec.py` (new) | Strict data-only codec and atomic in-memory conflict/ownership registry. |
| `tests/test_clinical_identity_contracts.py` (new) | 18 source/evidence/collision/ownership cases. |
| `tests/test_obligation_instances.py` (new) | 105 independent and reviewer-derived clinical representation/invalid-state cases. |
| `tests/test_clinical_review_packet.py` | Three additional classification parameters; existing assertions retained. |
| `scripts/clinical_review_packet.py` | Classify new contract modules as clinician-review-required. |
| `docs/TYPED_OBLIGATION_CONTRACTS.md` (new) | Complete v1 architecture/API/identity/limits and activation boundaries. |
| `docs/examples/t05_contract_examples.json` (new) | Four explicitly synthetic strict roundtrip examples. |
| `docs/reviews/phase1b-t05-20261201.json` (new) | Exact-source pending review packet for this delta. |
| `data/safety_release_status.json` | Candidate digest/test provenance; clinical use remains false. |

This source review packet contains **four pending files, three requiring clinician review, zero approvals**. Existing T04/R018 clinical review requirements remain pending; this incremental packet does not replace them or approve a release. [review-packet-check.json]($WORKSPACE/phase1b-t05-20261201-evidence/review-packet-check.json) and [software-review.json]($WORKSPACE/phase1b-t05-20261201-evidence/software-review.json) record exact-source verification and five-axis engineering review.

No old event/loop IDs, patient URLs, audit history, source compartments, sync cursors, caches, API payloads or SQLite schemas are migrated or rekeyed. Unknown legacy provenance must not be guessed; `LegacyObligation` requires a trusted context and cannot promote an unbound historical database. The new records do not restore a closed status or manufacture target equivalence.

## Limitations, roadmap and pause

This is **structural representability and validation**, not extraction accuracy. Valid contracts can still contain medically wrong assertions, wrong source ownership declarations not contradicted by other inputs, unsupported unit meanings or unjustified recommendations. Institution configuration, source truth, clinical judgment, policy versions and provenance need independent verification. Text spans are not original PDF/image/OCR coordinates; T03 remains pending. Bounds and duplicated nested text may refuse larger contract packets; no unlimited-document claim is made.

Distinct source mentions do not prove distinct biological targets. Even `all_explicit` only represents declared membership, not verified coverage or performed care. Supersession assertions do not resolve amendments/deletions, choose an active clinical episode, establish longitudinal equivalence or transfer completion. FHIR profile reconciliation is T17; patient/team authorization T18/T19; independent instance-level evaluation T12/T13 and a separately approved silent-pilot package T21 remain necessary for Korea/US institutions.

**Recommended next task after user review: T06 — extract reviewed R018 breast target/action facts into these contracts with original evidence anchors**, using English/Korean paired synthetic fixtures and explicit unresolved cardinality/links. Do not implement T07 closure, T08 graph/browser, T09 persistence, T10 UI or T11/T12 migrations automatically. T03 is separately queued; Checkpoint A and full Phase 1B are unfinished.

Original roadmap and checklist are updated in place: [plan.md]($WORKSPACE/phase1-clinical-safety-20261201/tasks/plan.md), [todo.md]($WORKSPACE/phase1-clinical-safety-20261201/tasks/todo.md). **Pause here for user review.**
