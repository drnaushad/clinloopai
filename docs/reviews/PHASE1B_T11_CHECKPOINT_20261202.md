# Phase 1B T11 checkpoint: instance-aware research second reader

2 December 2026. **Bounded inactive engineering acceptance complete. Pause before T12.**

## Simple result

MRI and CT recommendations remain separate tasks. Identical words at different source positions also remain separate. Repeated output for the same exact task is stored once. An existing rule alone cannot hide another recommendation. Unknown patient/lesion/episode/deadline relationships are never invented; no task or clinical care is declared complete.

This is a synthetic-only research improvement, not a production repair release, qualified model or hospital approval. The production legacy entry points remain unchanged.

## Exact baseline and local implementation

- Baseline `823c885431ea3b3e50e13970a0be7acd556d0355` verified against preserved T10 checkpoint/evidence.
- Workspace `$WORKSPACE/clinloopai-phase1b-t11-20261202`; branch `feature/phase1b-t11-instance-second-reader-20261202`.
- Implementation commit `aab8fa66d8468b00615162abc60ca6465e2014f2`. Later checkpoint-only commit is identified in the external receipt to avoid self-reference.
- Tested source SHA-256 `fd6fe47eb6d3e172675b7c8b30cdb28a11f1103fce63fc4a7da0c54d303b7f10`.
- 13 prior workspaces, 7,996 tracked fingerprints and 167 T10 indexed evidence artifacts preserved. Of108 baseline src files,107 unchanged; only LoopStore receives an optional research instance key/full-quote path. Defaults, database schema, locks, legacy reader and R018 containment remain unchanged.

## Root causes and bounded repair

| Legacy source | Root cause | Inactive T11 replacement |
|---|---|---|
| second_reader.py:252 | Category-only output index collapses distinct recommendations | research_second_reader.py:58 exact typed source span/revision/action IDs |
| second_reader.py:263 | Rule/category membership suppresses unrelated tasks | :104 only proven typed documentary task equivalence |
| second_reader.flag_resource | Category-based flag IDs collide | instance_flag creates source/obligation IDs and versioned source reference; data only |
| loop_store.py:1414 | Patient/report/category silent key collides; quote capped300 | Optional instance_id key at1418; full opt-in exact quote, legacy default retained |

Real T05 contracts feed T07 unresolved assessment, T08 graph/snapshot, copied T09 persistence and existing T10 API/UI. Generic profile adapters avoid falsely claiming deterministic breast extraction or inventing targets. Each accepted recommendation remains R058/review_requested, unknown target cardinality, episode and deadline; no clinical support, closure, external resource filing or production registration.

Strict JSON/offset/action checks, source sentence assertion guards, full input/checkpoint cache binding and atomic ingest/suggestions/cache/audit preserve current safeguards. Independent adversarial REDs exposed historical/conditional/modal/question leakage, unrelated MRI review/acquisition confusion, nonboolean transport completion, abstention caching, checkpoint drift on cache hit and missing date handling. All raised cases now pass at exact reviewed source hashes. No reference labels/assertions were weakened. Store fixture setup was amended before implementation for T09 resource ownership and immutable revision contracts; original freeze and amendment receipts are retained.

## Acceptance and honest metrics

| Check | Result |
|---|---:|
| New T11 main cases |68 |
| Locked suite |2,210 main +211 subtests passed |
| Exact host Git/Node complement |110 passed of111 locked skips |
| Combined distinct main cases |2,320 passed |
| Remaining optional skip |1 unavailable imaging dependency/weights; no downloads |
| Dependency versions |102/102 locked matches |
| Targeted mutations |10/10 detected by assertion failures;0 harness errors |
| Historical seeded benchmark |300 cases;207train/93holdout; unchanged runner exit0 |
| Frozen mocked challenge |8cases;6expected instances;TP6 FP0 FN0;duplicates0;unsupported0;abstentions4 |

Mocked precision6/6 and recall6/6 apply only to the six scripted expected instances in this eight-case contract test. No real model inference ran. These are not model clinical accuracy or T12 formal evaluation. All eligible frozen cases remain in the denominator; source-context and wrong-action abstentions are visible. M01 and M02 legacy category readers each return1 candidate versus2 source-distinct typed instances now. M03 retains the other task when a single exact typed task is already tracked; rule/category alone suppresses neither. Repeated focused/mutation/review runs are not added to the distinct test count. Existing Node18 checks remain nested within one Python main wrapper. Three locked warnings retained.

## Browser and bounded performance

Actual run_second_reader -> T09 -> T10 API -> Chrome/CDP worklist: both MRI/CT IDs visible in English/Korean, exact source span/chunk/hash round trip, no runtime errors or frontend clinical recomputation. Four screenshots retained. Only owned loopback preview/Chrome were started and stopped. Unknown group-cardinality reason still uses the existing localized generic fallback; coverage visibly remains unresolved. This is not accessibility requalification or hospital authorization.

Mocked transport, real extraction/contracts/persistence,1/2/4/8recommendations ×3 fresh copied databases. Descriptive median milliseconds, not a hospital capacity claim:

| Recommendations | Cold validate+store ms | Cache ms | Restart+verify ms | Snapshot bytes | SQLite bytes |
|---:|---:|---:|---:|---:|---:|
|1|17.49|4.00|5.62|24992|397312|
|2|28.55|6.34|8.39|39281|417792|
|4|49.74|11.10|13.80|67283|471040|
|8|92.97|20.49|24.09|123299|544768|

All twelve bounded samples preserve exact restart reconstruction and cache reuse without another model call. Full-history read/restart cost still grows. Existing512,000-byte per-envelope wire limit and chunking remain unchanged.

## Evidence and reproduction

- [Architecture/limits](../INSTANCE_SECOND_READER.md), [ADR](../ADR_T11_INSTANCE_SECOND_READER.md), [before/after examples](../examples/t11-before-after.md).
- [Receipt]($WORKSPACE/phase1b-t11-20261202-evidence/checkpoint-receipt.json), [requirement-to-test traceability]($WORKSPACE/phase1b-t11-20261202-evidence/requirement-test-traceability.json), [verification]($WORKSPACE/phase1b-t11-20261202-evidence/verification-summary.json), [commands]($WORKSPACE/phase1b-t11-20261202-evidence/verification-commands.json), [preservation]($WORKSPACE/phase1b-t11-20261202-evidence/preservation-check.json).
- [Frozen reference](../../tests/fixtures/t11_second_reader_reference.json), [mocked raw metrics]($WORKSPACE/phase1b-t11-20261202-evidence/t11-mocked-contract-metrics.json), [derived ratios]($WORKSPACE/phase1b-t11-20261202-evidence/mocked-ratios.json), [mutations]($WORKSPACE/phase1b-t11-20261202-evidence/t11-mutation-summary.json).
- [Core independent review]($WORKSPACE/phase1b-t11-20261202-evidence/adversarial-cycle3-receipt.md), [UI/review/doc artifact review]($WORKSPACE/phase1b-t11-20261202-evidence/adversarial-artifact-receipt.md), [browser receipt]($WORKSPACE/phase1b-t11-20261202-evidence/t11-ui-integration-receipt.json), [bounded scaling]($WORKSPACE/phase1b-t11-20261202-evidence/t11-bounded-scaling.json).
- [English MRI screenshot]($WORKSPACE/phase1b-t11-20261202-evidence/t11-ui-en-mri.png), [Korean MRI screenshot]($WORKSPACE/phase1b-t11-20261202-evidence/t11-ui-ko-mri.png).

Use the exact offline runner/image/mounts recorded in commands. Reproduction needs fresh exclusive copied synthetic output destinations; preserve prior evidence and scratch copies. Test-tool wheels are existing local files, loaded only into the ephemeral container. No shared environment installation or network downloads. A restricted-host mixed focused run was interrupted at TestClient event-loop access; its partial log is retained and excluded. Completed75case focused run and final pinned full suite are authoritative.

## Pending gates and next task

Four exact-source T11 human reviews remain pending, with zero approvals; earlier T10/clinical reviews remain pending. Clinical-use status is false. Assertion heuristics can miss valid complex/bilingual recommendations. Input6000UTF8bytes,20report/30day lookback and30item limits remain. Changed-by-redaction text abstains rather than guessing offsets. No real model qualification, all-report coverage, OCR/completeness, biological target binding, calibrated clinical accuracy, source authentication, production retention/authorization or independent clinical validation is claimed.

Next: **T12 instance-level evaluation beside preserved historical scoring**, only after separate approval. T03, T12–T21 and Checkpoint B/hospital gates remain incomplete. No push, merge, deployment, shared migration/restart or real-record access occurred.
