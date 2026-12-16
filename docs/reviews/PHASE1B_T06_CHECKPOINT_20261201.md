# Phase 1B T06 engineering checkpoint — 1 December 2026

## In simple language

The new inactive extractor can keep two documented breast masses and their biopsy requests separate. It preserves the original words, distinguishes biopsy types and keeps uncertainty visible. It does not decide that a procedure completed care. The running application, clinical closure logic and hospital data were not changed. This is completion of the bounded T06 engineering slice, not hospital readiness. Pause before T07.

## Exact baseline and preservation

T05 implementation `263307f7673913293232cc211e9daef5c61c5bb7`; clean documented checkpoint/base `72962de5f93ed99db57c7c8156a95e044a11d4a9`. Receipt, branch, working tree, ancestry and prior report/API/examples were verified before implementation. New independent clone `clinloopai-phase1b-t06-20261201`, branch `feature/phase1b-t06-breast-extraction-20261201`. Implementation commit `2a5cde45b1d23d6d97a0f464c5715d80d908274e`. Final documentation SHA is in the external checkpoint receipt.

Eight protected workspaces (the original seven plus T05) retain their Git inventories and all 4,626 tracked-file fingerprints. All 80 previously indexed T05 evidence files match. All 98 existing source files, dependencies, browser manifest, R018 containment, T04 source isolation and T05 contracts remain byte-identical. See external `baseline.json`, `preservation-check.json` and before/after manifests. New clone has its own Git directory; no old checkout was reset or cleaned.

## Root causes and engineering response

| Existing source location | Limitation | T06 response |
|---|---|---|
| `radiology.py:987`, category loop around1001 | Report text is cleaned; BI-RADS is one report-level value | New original-revision span extraction; local assessment only when evidenced, overall assessment separate |
| `radiology.py:799` | Biopsy extraction returns the first usable match | Retain each action with its own span/assertion and authored target/group binding |
| `radiology.py:749` | One generic interval/modality recommendation; fallback interval can be inferred | T06 generates no missing recommendation or deadline |
| `radiology.py:1449`, rule-keyed add near1501 | Obligation dictionary is keyed by rule rather than finding instance | Inactive T05 instances per source action/scope; no graph/store/worklist migration |
| `fhir_ingest.py:495` | DiagnosticReport mapping is per report, not a lesion-instance pipeline | Separate supplied-resource adapter, retaining typed/versioned resource relationships without assigning them to narrative targets |
| `closure_scope.py:64` | Existing containment intentionally cannot prove individual multi-target closure | Kept byte-identical; T06 cannot bypass it or authorize closure |

T05 contracts were confirmed suitable for immutable source identity, revision evidence, cardinality, local mentions, unresolved groups and inactive obligations. Breast-specific clock/quadrant/BI-RADS/order facts use sidecars rather than altering the codec or identity definitions. Details: `docs/BREAST_TARGET_EXTRACTION.md`. The new modules are `src/clinloop_engine/breast_extraction.py` and `breast_fhir.py`; AST inventory confirms no old engine module imports them.

## Before and after — synthetic only

“Left breast mass A at 2 o’clock measuring12mm. Left breast mass B at4o’clock measuring8mm. Biopsy of both masses is recommended.” The old mapper exposes a report and at most one generic biopsy recommendation, not two typed target instances. T06 retains two source mentions, exact measurements/location evidence and one explicit two-member group recommendation. A generic completed same-side biopsy still cannot prove either target completed.

“좌측 유방2시 방향 종괴 A12mm. 좌측 유방4시 방향 종괴 B8mm. 두 종괴 모두 조직검사를 권고합니다.” The paired synthetic Korean report preserves the same document-level structure without translating or changing its original evidence. The actual fixture texts, precise offsets and IDs are in `docs/examples/t06_extraction_examples.json`; runnable legacy/new outputs are in external `before-after-examples.json`.

An overall BI-RADS4 after two findings is not redistributed to either lesion. Undistinguished plural masses produce an unresolved minimum-two group and no invented individuals. Repeated sections remain separate mentions with biological equivalence unknown. Missing order/specimen/subject/episode relationships remain unresolved; source assertions are not verified longitudinal identity. Completed, historical, planned, conditional and uncertain action statements do not become unconditional sampling obligations.

## Independent references and measured results

An independent author froze32 reports/16 EN/KO pairs before implementation:46 finding mentions,44 all-action facts and36 recommendations. Fixture SHA256 `f04c0746dac19834c95dbc7013362b7fb43a84390681bc1a1c331c3b20e0ff11` remains unchanged. One test-helper amendment replaced underscores in synthetic FHIR document IDs with hyphens; every expected clinical label is unchanged and before/after hashes are retained. Initial RED was honest missing-module collection failure, not evaluated clinical scenarios. Parent boundary and independent adversarial tests then captured actual failures before corrections.

Final frozen-reference raw counts:

- Expected/extracted/aligned mentions:46/46/46; missed0, extra0.
- Expected/extracted all action facts:44/44; recommendations36/36; missed/extra actions0/0.
- Incorrect action type/assertion, recommendation linkage, anatomy/laterality, measurement and BI-RADS assignment:0 in these cases.
- Exact span checks154; failures0. Six action-target abstentions, including negated/unspecified/plural targets.
- Correctly distinguished current target **mentions**34 in reports with independently established synthetic cardinality; missed/extra0. Eight reports have unknown physical-target count. This does not identify biological lesions or diagnose malignancy.
- Expected unresolved plural groups 2; extracted groups with unknown exact cardinality 4. The additional 2 are intentional unassigned-action placeholders (one EN and one KO), not fabricated lesions. Conflicting known-count scopes additionally stay unresolved.
- Processing failures0. All16/16 paired output signatures match the selected semantic fields; this is synthetic parity, not Korean/English clinical accuracy.

No historical benchmark reference label was modified. `scripts/evaluate_t06_synthetic_extraction.py` is a task-local raw-count report, not the T12 formal evaluation architecture. A deliberate wrong-link/error injection test verifies failures remain visible. Full per-case counts and source outputs remain in external evidence.

## Clinical challenge coverage

The32text families below cover the approved narrative scenarios; repeated import/resource order and cross-patient/source conflicts have separate supplied-FHIR tests. Corrected revision IDs and exact original spans remain distinct. No live patient or Epic test was performed.

| Synthetic family | Reference cases |
|---|---|
| anatomical_quadrant | p13_en, p13_ko |
| bilateral_findings | p04_en, p04_ko |
| completed_procedure | p15_en, p15_ko |
| conditional_recommendation | p08_en, p08_ko |
| conflicting_laterality | p10_en, p10_ko |
| corrected_amended_revision | p12_en, p12_ko |
| different_report_sections | p16_en, p16_ko |
| different_sizes_locations | p01_en, p01_ko |
| distinct_identical_descriptions | p03_en, p03_ko |
| explicit_group_coverage | p01_en, p01_ko |
| explicit_specimen_references | p11_en, p11_ko |
| finding_specific_birads | p04_en, p04_ko |
| historical_biopsy_unrelated | p06_en, p06_ko |
| identical_recommendation_wording | p03_en, p03_ko |
| missing_lesion_reference | p05_en, p05_ko |
| mixed_language | p13_en, p13_ko |
| negated_findings | p07_en, p07_ko |
| negated_recommendation | p07_en, p07_ko |
| new_vs_historical | p06_en, p06_ko |
| one_target_multiple_actions | p14_en, p14_ko |
| planned_procedure | p15_en, p15_ko |
| plural_unresolved_group | p09_en, p09_ko |
| possible_repeated_target | p16_en, p16_ko |
| repeated_source_positions | p03_en, p03_ko |
| report_birads_unassigned | p05_en, p05_ko |
| sampling_not_interchangeable | p02_en, p02_ko |
| separate_recommendations | p02_en, p02_ko |
| two_left_both | p01_en, p01_ko |
| uncertain_finding | p08_en, p08_ko |
| uncertain_recommendation | p14_en, p14_ko |
| unknown_cardinality | p09_en, p09_ko |
| unresolved_mention_equivalence | p16_en, p16_ko |

## Verification and review

Final pinned Python3.12.15 container, network disabled, read-only source, no ports/shared services: **1,873 main tests passed plus 211 subtests;94 skipped,3 pre-existing warnings**. All 102 applicable locked dependency versions match. Host exact Git/Node supplement: **93 passed**. Union: **1,966 distinct main tests plus 211 subtests**, with one optional torchxrayvision/weights case unavailable. Counts do not double-count the 135 focused new T06 tests,123 existing T05 cases,60 T04 cases or18 R018 containment cases already covered by the complete suite.

All existing radiology/report interpretation, FHIR ingestion/source boundaries, lung-nodule and containment tests passed in the locked suite. The warnings concern Starlette/httpx, BioMCP transport deprecation and datetime.utcnow. A redundant broad host run stalled in old integration cases and was interrupted (exit 130); no complete success is claimed for it. The applicable tests passed in the authoritative locked environment. One earlier full run before the final reference-span correction passed 1,872 main+211subtests; its receipts are preserved separately.

Required old synthetic benchmark completed (300 seeded trajectories,207 train/93 holdout). All four comparators reached1.0 on this easy generator, which does not establish clinical performance and does not exercise the inactive extractor. Its run used the same unchanged active source files. Matplotlib/fontconfig reported temporary-cache fallback in the read-only container; benchmark exit 0 and figures/results were retained.

Independent adversarial review initially found11 failing cases: FNA/core negation, recommendation versus unperformed care, scheduled future dates, overall BI-RADS, adjacent anatomy negation, contradictory-side/alternative/absent target linkage, duplicate FHIR aliases and lost origin revisions. All11 were independently rerun green before the final extra refinements. The reviewer correctly distinguished literal mention binding from verified target coverage after discussion; final conflicting-scope/shared-side/multidimension/reference-span tests were parent-verified. The final extra delegated pass was unavailable due agent usage limit; no final independent clinical approval is implied. Evidence retains the review, RED/green transcripts and the reconciled concern.

Exact-source pending review packet: `docs/reviews/phase1b-t06-20261201.json`: four source/script files pending, three clinician-required, zero approvals. Classification tests include both new modules and the raw-count evaluator. No prior approval was copied; no runtime rule sign-off or clinical gate was enabled.

## Remaining limitations and next approved boundary

The parser is bounded deterministic grammar and can miss unfamiliar wording, ellipsis, nested/mixed assertions, implied unit/section context or Korean forms. It does not enumerate every unparsed fact and never declares a negative or complete report. Shared-unit dimension values have evidence but no anatomical axis labels. Input/output contracts and supported FHIR text paths are bounded; attachments/OCR, general structured-profile mapping and vendor-effective Epic configuration remain unresolved. Source-owned resource links and local labels are not hospital truth, authorization or verified target coverage.

T03 original/OCR completeness, T07 matching, T08 graph, T09 persistence, T10 worklist, T11 reader migration, T12 formal instance evaluation, T14 broad bilingual interpretation, T18/T19 patient/team authorization and T21 independent clinical/site validation remain pending. No universal-report, high clinical recall, regulatory approval, clinical safety certification or hospital readiness is claimed. This extraction must stay inactive until subsequent approved integration and human validation.

**Recommended next task after user review: T07 target/milestone coverage matching**, using synthetic wrong-target/partial-group/uncertain-episode tests first. Do not start it automatically. The original 21-task plan/todo are updated in place; historical checkpoints remain. No GitHub push, PR merge, deployment, shared-service restart, database migration, model download, paid call, credential access or real patient access occurred.

## Changed-file inventory

- `data/safety_release_status.json`
- `docs/BREAST_TARGET_EXTRACTION.md`
- `docs/examples/t06_extraction_examples.json`
- `docs/reviews/phase1b-t06-20261201.json`
- `scripts/clinical_review_packet.py`
- `scripts/evaluate_t06_synthetic_extraction.py`
- `src/clinloop_engine/breast_extraction.py`
- `src/clinloop_engine/breast_fhir.py`
- `tests/fixtures/r018_target_extraction_v1.json`
- `tests/test_breast_extraction_adversarial.py`
- `tests/test_breast_extraction_boundaries.py`
- `tests/test_breast_fhir_extraction.py`
- `tests/test_breast_target_extraction.py`
- `tests/test_clinical_review_packet.py`
- `tests/test_t06_synthetic_counts.py`
- `docs/reviews/PHASE1B_T06_CHECKPOINT_20261201.md` (this checkpoint)

External authorized roadmap updates only: original `phase1-clinical-safety-20261201/tasks/plan.md` and `todo.md`. Exact implementation/final commit hashes, final source digest, inventory hashes, roadmaps and external evidence index are in the checkpoint receipt.
