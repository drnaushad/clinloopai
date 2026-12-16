# Phase 1B T07: inactive target and milestone matching checkpoint

2 December 2026, Asia/Seoul. Engineering draft; no clinical use authorized.

## In simple language

The new research matcher asks **which finding, which patient, which episode, which procedure and which step of care** the evidence actually supports. One procedure may address both documented masses; two procedures sampling only A cannot complete B. An order, sampling, final result, review and informing the patient remain different steps. Missing relationships stay unresolved. Every result keeps the original task, source evidence and deadline.

This is completion of the bounded **inactive T07 engineering slice**. The running application still uses its unchanged R018 containment barrier. Nothing was pushed, merged, deployed, migrated or restarted. No patient record, hospital system, credential, paid model or new model weight was accessed. Pause before T08.

## Verified baseline and protected work

T06 implementation: `2a5cde45b1d23d6d97a0f464c5715d80d908274e`.

Full T06 checkpoint/base: `45cebe9162c64b5ac16675123044b4241201f86a`, clean branch `feature/phase1b-t06-breast-extraction-20261201`. Full ancestry and the external receipt were checked; all 67 indexed T06 evidence artifacts matched. T06 review/API, T05 contract/source-identity documents and examples, R018/T04 reports and original plan/todo were consulted. The historical graph was queried as navigation only; its November graph predates T05/T06 and was not used as current-source proof.

New independent clone: `clinloopai-phase1b-t07-20261202`; branch `feature/phase1b-t07-target-coverage-20261202`. Implementation commit: `64140ecbcb5b46aebaf73ce66343427bdf0aa30c`. Final documentation commit is recorded in the external checkpoint receipt.

Nine protected workspaces include the earlier eight plus T06. Their Git branch/worktree/status inventories and 5,271 tracked-file fingerprints match; the user's earlier 4,626 fingerprints remain included. All 100 existing source files, dependency locks, browser manifest, R018, T04, T05 and T06 modules/tests remain unchanged. Only new modules implement T07; the review-classification script/tests and local draft provenance metadata change additionally. No old source or evidence was deleted, reset or cleaned.

## Exact engineering causes and change locations

| Source | Legacy limitation / reusable behavior | T07 action |
|---|---|---|
| `closure_scope.py:64` | Conservative supplied-reference/side predicate; cannot verify source/pathway/target truth | Remains byte-identical and authoritative in the active application |
| `temporal_hypergraph.py:144` | `satisfied_at` takes qualifying times by event type, without a typed individual-target milestone proof | New research output separates evidence qualification from coverage membership; no graph activation |
| `temporal_hypergraph.py:580` | Existing patient/status/time/region checks filter candidates but rely on coarse event/detail scope | Reuse principles; add separate source-owned, versioned target, pathway and applicable specimen proof |
| `loop_detector.py:169` | Missing follow-up explanation derives from event-type fulfillment, not complete target-instance membership | Preserve active output; supply new covered/missing mention IDs for future T08 |
| `obligation_instances.py` | T05 identities, source evidence, cardinality and deadline contracts are reusable but source assertions are not verified coverage | Reuse unchanged T05 contracts and local collision registry; no serialization/migration weakening |
| `breast_extraction.py`, `breast_fhir.py` | T06 correctly preserves local mentions and source relationships but intentionally does not verify coverage | Bind exact report/version/span/hash annotations to supplied source targets in a separate research context |

New public types and functions are documented in `docs/VERIFIED_COVERAGE_MATCHING.md`: `CoverageContext`, `SourceFact`, `CandidateDecision`, `CoverageAssessment` and `match_obligation`. Matching decisions preserve source/patient identity, original/candidate evidence, report/resource versions, required action/milestone, target membership, episode/order witnesses and concise acceptance/rejection/abstention reasons. Unsupported and unavailable evidence remain distinguishable from contradictory or explicitly rejected evidence. No confidence score participates.

## Clinical reasoning and data flow

```mermaid
flowchart LR
  A[T06 exact finding and T05 obligation] --> B[Versioned source mention annotation]
  S[Trusted config plus supplied synthetic snapshot] --> B
  S --> C[Source and patient ownership]
  E[Candidate resource and original documentary evidence] --> C
  B --> C
  C --> D[Exact action and required milestone]
  D --> T[Time, status and amendment checks]
  T --> P[Explicit episode or order relationship]
  P --> R[Target and applicable specimen coverage]
  R --> U[Union of qualified target members]
  U --> V[Typed decision with preserved evidence and deadline]
  V --> H[Research review only; no clinical closure]
```

**Verified here is conditional research verification of relationships inside the supplied snapshot.** It is not authenticated clinical truth. A fixed `urn:clinloop:research:t07:*` source profile defines explicit target, action, laterality, milestone and exact mention-coordinate/hash annotations. These are custom research extensions, not standard `Procedure.focus`/`Procedure.specimen`, an Epic permission expansion, a clinical ontology mapping or an approved equivalence policy. Unverified caller target strings and T05 source assertions cannot establish coverage without the supplied-source annotation chain. Endpoints and patient ownership still use unchanged T04 controls. There is no network reference resolution.

Different encounters may share an explicitly owned EpisodeOfCare; different orders may connect through a bounded, acyclic ServiceRequest.basedOn pathway. Equal encounter/side, similar words/sizes and procedure counts do not establish target coverage. Versions are mandatory for accepted proof resources; missing/contradictory authority stays unresolved/conflicting. No biological equivalence is inferred across amendments.

The profile separately supports follow-up recommended, order placed, appointment scheduled, sampling performed, final result available, responsible-clinician review, patient informed and documented care plan. Only the milestone in the obligation is assessed. The existing T05 `pathology_result_available` code is also explicit; it is not silently equated to another milestone. No rule is assigned every stage automatically. Coded Task attestations are conditional source assertions, not proof of clinician licensure, patient receipt or hospital authorization.

## Before and after: synthetic examples

| Case | Prior foundation | New inactive decision |
|---|---|---|
| Two left masses, one generic same-side biopsy | Active R018 barrier correctly holds; no verified instance coverage | Unresolved target link; original obligation/deadline retained |
| Procedure explicitly/source-verifiably samples A only | T06 retains both mentions but does not assess care coverage | Partial: A supported, B missing |
| One source-verifiable completed procedure samples A+B | Conservative source-assertion foundation cannot by itself certify coverage | Supported **sampling milestone** for both, with qualified proof; overall pathway not complete |
| Two procedures both sample A | Count cannot prove B | Partial; B still missing |
| Sampling complete but obligation requires final pathology | Distinct clinical stages cannot be inferred | Rejected for wrong milestone |
| Final result available but review required | No review evidence | Rejected for wrong milestone |
| Correct final specimen/procedure/pathway chain | Source facts preserved | Supported final-result milestone only |
| Final result plus responsible source actor review | Coded review with exact related result | Supported review milestone only |
| Old procedure before a new recommendation | Same side/episode is insufficient | Rejected; not reused for the new obligation |
| Corrected/deleted supporting version | No inherited completed flag | Fresh assessment conflicts/rejects/abstains as source facts require |

Exact positive and negative outputs are in `docs/examples/t07_coverage_examples.json`; all 48 decisions, source reason codes and witnesses are in external `t07-decisions.json`. Original source text and codepoint spans are unchanged. English/Korean/mixed positive controls use equivalent structured relationships without translating the evidence or inferring procedure equivalence from language.

## Independent synthetic reference and denominators

An independent author froze48 case/family expectations before matcher implementation, including all 30 requested scenario families and C01–C09. Fixture SHA256: `f6ccf39c5f1f4d86dffdff1f392a9fdbbde88a984f1ab85cee247cc57ad56f1a`; unchanged. Parent-built source packets implement those pre-existing semantic variants; they are not independent real-world clinical annotations. Test/evaluation data are synthetic only.

Unit: one whole-obligation research coverage assessment per frozen case, not one procedure, sentence or test execution.

| Measurement | Raw result |
|---|---|
| Expected supported assessments | 11/48 |
| Correctly supported | 11/11 expected supported |
| Incorrectly supported | 0/37 expected non-supported whole obligations |
| Expected supported incorrectly rejected, held unresolved or conflicting | 0/11 |
| Known partial group decisions | 4/4 expected |
| Unresolved | 12/12 expected |
| Conflicting | 3/3 expected |
| Rejected | 17/17 expected |
| No available / unsupported evidence | 1/1 expected |
| Wrong-target falsely supported | 0/8 selected target challenge cases |
| Wrong-patient falsely supported | 0/2 patient/ownership challenge cases |
| Wrong-source falsely supported | 0/2 source challenge cases |
| Wrong-episode falsely supported | 0/4 episode challenge cases |
| Wrong-milestone falsely supported | 0/6 milestone challenge cases |
| Supported provenance checks | 148 version/hash fact checks  + 24 exact span checks; 0 failures |
| Processing failures / unexecuted frozen cases | 0/48 / 0 |

Error-axis groups overlap and are not additive; exact case IDs are in `t07-synthetic-counts.json`. False full coverage and unnecessary unresolved alerts are separate counts. The six independent adversarial cases and parent boundary checks are additional tests, not silently added to the frozen 48 denominator. No clinical sensitivity, precision, patient safety certification, universal report support or hospital readiness is inferred. T12 formal instance-level evaluation remains pending.

## C01–C09 coverage

| Acceptance | Frozen cases / additional test |
|---|---|
| C01 | r01 |
| C02 | r02, r25 |
| C03 | r03 |
| C04 | r33 |
| C05 | r08, r09, r21 |
| C06 | r07, r46, r47 |
| C07 | r05, r12, r13, r37 |
| C08 | r15, r16, r17, r18, r19, r39 |
| C09 | r20, r45, r48 |

Additional tests cover separate same-rule obligations, immutable source/obligation/deadline replay, rejected evidence provenance, all eight milestone positive controls, order cycles, source aliases, T06 adapter compatibility and the actual unchanged FHIR-to-detector R018 path. C09 is research reassessment with an immutable provenance record; persistent clinical audit/graph reconciliation is deferred to T09/T17. Existing active audit-chain containment regressions remain passing. The original plan's active-path replacement language is explicitly staged behind future authorization rather than implemented here.

## Adversarial review and tested mutations

Independent review found four defect families: a final report borrowing pre-recommendation sampling; impossible specimen collection chronology; an inverted review interval; missing versioned pathway witnesses. Five initial cases failed before corrections. A second cycle exposed the same provenance problem in the underlying sampling procedure of a final result:5 passed / 1 failed. All 6 subsequently passed an independent rerun; no remaining Required finding in that bounded review. Parent refinements additionally preserve source facts on rejection, prevent reviewing B through an A-only final result, require responsible actor referents, preserve conflicting mention links and extra-target anatomy, and retain version-aware documentary links. This is software review, not clinician approval. Optional cross-model review was offered; the user delegated judgment, so verification stayed offline with no external model/CLI or paid call.

Eight mutations were applied **only to disposable scratch source copies**, weakening one mandatory predicate family at a time. Each produced regression assertion failures, not collection/runtime errors. The implementation workspace and protected sources were never mutated.

| Weakened safety family | Failed assertions in final scratch run | Errors |
|---|---:|---:|
| source_identity | 2 | 0 |
| patient_identity | 1 | 0 |
| target_coverage | 17 | 0 |
| episode_relationship | 1 | 0 |
| required_action | 2 | 0 |
| required_milestone | 7 | 0 |
| temporal_validity | 2 | 0 |
| contradiction_handling | 1 | 0 |

All 8 tested mutation families were detected. This is not exhaustive mutation testing; combinations, other profile implementations and clinical populations were untested. Scratch paths, exact substituted functions, SHA256, pytest XML and complete logs remain in `mutation-summary.json` and the runner. Earlier pre-provenance mutation logs are retained separately. Mutation failures are intentional verification evidence, not outstanding final test failures or extra passing test cases.

## Full verification and failure history

Final existing pinned image `sha256:7ec614f9248949fc6d3ff7f87db429a7db1a13df4dee7d3c15234cf458cb348d`, Python 3.12.15: **1,947 main tests passed,211 subtests passed,97 main cases skipped,3 existing warnings**; zero failures/errors, API import preflight passed. All 102 applicable installed lock entries match. Source was read-only; network, ports and capabilities disabled; temporary state only; no shared service/database mounts. Exact source digest is in external `tested-source-sha256.txt` and `verification-summary.json`.

Host complement selected the exact 96 Git/Node skipped case IDs from container XML: **96 passed**. Combined: **2,043 distinct main tests plus211 subtests**. One optional torchxrayvision/weights case remains unavailable; no weight was downloaded. Container XML `tests=2255` includes subtests/skips and must not be added to the main count. The 74 new T07 tests,3 new review-classification parameter cases,6 independent adversarial cases, R018/T04/T05/T06 and focused reruns already belong to the full union; do not double-count them. Host Python 3.11/pytest 7.4 differs from the locked runtime.

Required historical synthetic benchmark completed on the final source: 300 seeded trajectories,207 train / 93 holdout; all four comparators scored 1.0 on that easy old generator. It checks old-engine execution, not T07 clinical matching accuracy. No historical benchmark references changed.

Recorded intermediate failures: 49 missing-module RED tests before implementation;4 parent boundary failures before corresponding corrections; independent 5 then 1 adversarial failures; one rejected-evidence provenance regression;3 review-classification failures before adding clinician-required modules/evaluator. A new integration assertion initially compared an ISO deadline string to a datetime; the test was corrected to parse the string without changing its expected date or production code. All reference clinical expectations remain unchanged. No test or safety assertion was skipped/deleted to obtain green. Final T07 full/host/focused runs had no interruptions; optional imaging remains the one unexecuted capability. Three warnings concern pre-existing Starlette/httpx, BioMCP transport and datetime.utcnow deprecations.

Exact-source packet `docs/reviews/phase1b-t07-20261202.json` has four pending source/script files (three clinician-required), zero human approvals and no runtime clinical signoffs. Earlier review approvals are not copied. This checkpoint does not authorize hospital use.

## Remaining limits and next task

1. This fixed synthetic annotation/profile is not an authenticated hospital feed or a validated Epic mapping. Real data will often lack required mention/target/specimen/version evidence. Clinical profile mapping and authoritative amendment/deletion reconciliation need source-specific human review; current conservative version handling can over-abstain.
2. The matcher cannot establish biological equivalence, clinical procedure appropriateness, pathology concordance, clinician licensure, actual patient receipt or a correct care plan. Exact action codes have no equivalence policy. Multi-side/bilateral and unsupported source profiles remain unresolved. Clinical costs of conservative conflict vetoes and source gaps are unmeasured.
3. Explicit chronology has no invented timing tolerance; source conventions for date-only records, procedure starts/completion, delayed collection documentation and amendments require specialist/source-profile review. Arbitrary malformed/vendor-specific FHIR conformance is not certified. Unknown source information cannot be filled by model confidence.
4. T03 complete original/OCR preservation, T08 detector/browser/graph migration, T09 persistence/audit migration, T10 worklist, T11 reader, T12 formal evaluation, T14 broad bilingual interpretation, T17 source lifecycle policy, T18/T19 patient/team restrictions and T21 independent clinical/site validation remain pending. No hospital silent pilot or real-patient activation occurred.

**Recommended next task after user review: T08 identity-preserving detector/browser/graph integration**, in a separately approved isolated workspace, keeping activation and human clinical acceptance explicit. Do not begin automatically. Original 21-task plan/todo are updated in place with this bounded research result; other incomplete tasks remain incomplete.

## Changed-file inventory

- `data/safety_release_status.json`
- `docs/VERIFIED_COVERAGE_MATCHING.md`
- `docs/examples/t07_coverage_examples.json`
- `docs/reviews/phase1b-t07-20261202.json`
- `scripts/clinical_review_packet.py`
- `scripts/evaluate_t07_coverage.py`
- `src/clinloop_engine/clinical_coverage.py`
- `src/clinloop_engine/coverage_context.py`
- `tests/fixtures/t07_coverage_reference.json`
- `tests/t07_cases.py`
- `tests/test_clinical_review_packet.py`
- `tests/test_t07_adversarial.py`
- `tests/test_t07_boundaries.py`
- `tests/test_t07_inactive_integration.py`
- `tests/test_target_coverage_matching.py`
- `docs/reviews/PHASE1B_T07_CHECKPOINT_20261202.md` (this report)

External authorized updates only: original `phase1-clinical-safety-20261201/tasks/plan.md`/`todo.md` and new `phase1b-t07-20261202-evidence`. Exact final hashes, clean branch, inventories, preservation receipts, commands and artifact checksums are in external `checkpoint-receipt.json` and `evidence-sha256.json`.

Tested source SHA256: `5b39eb3011718c11f9de20f6b021db853bb323659f6812f92ca93f4ac30fe1ea`.
