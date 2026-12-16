# T14 checkpoint — 3 December 2026

T14 bounded synthetic engineering is complete. In simple language: tested Korean and English procedure statements now retain their biopsy method and whether sampling was done, planned, cancelled, historical, conditional or uncertain. Contradictory or unknown evidence requests review; it cannot fill missing identity or completion evidence. This is not validated medical-report interpretation or hospital approval.

Baseline: `c0eb8fac565dc93cabb09dc16f0824182948a7d9`. Implementation: `b241267b59039c30233431ce1af6fd35b2dc7f16`. Branch: `feature/phase1b-t14-bilingual-semantics-20261203`. Tested-source digest: `535e06b2725c76ecefef76813e8a683cfaefe4c1a4d6bd5c18e5a21c0b18c2b8`.

## Root causes and modifications

| Reproduced cause | Repair and source location |
|---|---|
| English-only breast Procedure branch; spaced Korean core terms and completion morphology missed | Shared bounded `breast_semantics.py` vocabulary/assertions, reused in `fhir_ingest._map_procedure` and T06 extraction. Method preserved separately from coarse legacy event. Core/FNA/generic/VAB/excision never substituted. |
| Adjacent substring-only negation missed passive/auxiliary English and Korean phrases; finding “no change” misread as absence | Scoped `breast_semantics.assertion` and `breast_extraction._assertion`; performed-without-complications stays completed, cannot-exclude stays uncertain. Unknown terms are not guessed. |
| Action splitting discarded earlier “or” and assigned the last alternative confidently | Full-clause alternative state retained in `extract_report`; alternatives remain uncertain without unconditional obligations. |
| Search normalization and already-original envelope offsets were mixed | `report_text.NormalizedView` search/original mapping; combined ReferenceLink envelopes slice original coordinates directly. Original FHIR identity spelling is never normalized into a new reference. |
| Raw Procedure types, candidate narrative and anatomy could contradict research extensions without veto | `clinical_coverage._action_check`, `_target_check` and candidate qualification now apply veto-only consistency checks. Existing source/patient/target/episode/milestone gates remain required. Unknown external codes do not acquire authority from display strings. |
| Rejected selected breast mappings were silent; coarse explicit extension could resurrect them | FHIR ingest marks feed incompleteness and generic human-review warnings, and stops explicit override of the rejected selected mapping. |
| New shared module absent from generated browser dependency closure | Regenerated existing `js/engine_manifest.json` using unchanged generator; all 25 package files and exact source hashes verified. No new download or runtime dependency. |

[Versioned architecture, alias/assertion contract and limits](BILINGUAL_BREAST_SEMANTICS.md). T06 interpretation profile is v2; source/patient/document identities and originals remain unchanged. Versioned derived IDs may change; no old instance/store is migrated or superseded. Existing general text readers, T12/T13 scoring and reference labels remain unchanged. No new API, worklist, authorization bypass or clinical engine is activated.

## Scientific development evidence

Independently hand-specified 28-case development fixture and its 42 acceptance cases were frozen before implementation: RED20 failed/22 passed. Further independent RED counterexamples covered raw codes, candidate assertions, alternative scope, Unicode, feed visibility, passive negation and anatomy. Supplemental other-organ controls extend coverage. References are engineering labels, not clinician labels. All are exposed development data; there is no held-out clinical test set.

Actual pre-edit baseline extraction was captured before source changes. [Final paired T12/T13 evaluation](../../phase1b-t14-20261203-evidence/scientific-evaluation-final/summary.json) reuses unchanged scorers and commitments, original text, all eligible cases, per-language denominators and source-bound error ledgers. No LLM or mocked model outputs were used; this measures actual deterministic extraction on synthetic development statements.

| Projection | Baseline TP / FP / FN | Candidate TP / FP / FN | Precision / recall / F1 before → after |
|---|---|---|---|
| Action/assertion semantic facts, 28 references | 15 / 12 / 13 | 28 / 0 / 0 | .5556 / .5357 / .5455 → 1 / 1 / 1 |
| Completed-sampling semantic facts, 13 references across all 28 cases | 5 / 2 / 8 | 13 / 0 / 0 | .7143 / .3846 / .5 → 1 / 1 / 1 |

These are explicitly semantic-fact projections, not validated clinical obligations or care closure. EN/KO absolute recall gaps .35 and .3143 become0 on this small fixed frame. Mixed-language metadata is explicit; the frozen fixture is unmodified. Four appropriate uncertain/conditional facts remain after repair versus10 previously; scorer processing-abstention status is0 because both runners processed every case, not because all clinical evidence is certain.

All28 cases retain the same actual source/patient cluster: confidence intervals are unavailable, rather than inventing independent patients. Exact T12 linkage mismatches12/2 before versus0 after include method/assertion identity errors, not wrong-patient/lesion events. Actual target-binding mismatches are separately0. All closed flags arefalse, closed-claim denominators0; false-closure0 therefore does not establish care-closure safety. Existing R018 integration/containment tests run separately. Grounding means exact transcription witnesses, not independently adjudicated semantic entailment. No clinical accuracy or superiority claim.

[Raw action results](../../phase1b-t14-20261203-evidence/scientific-evaluation-final/action_assertion_facts/results.json), [source-bound error analysis](../../phase1b-t14-20261203-evidence/scientific-evaluation-final/source-bound-error-analysis.json). Raw commitments/manifests and ledgers are retained beside these files. Earlier v1–v3 development runner attempts are retained and superseded by final evidence; a v1 summary-key error was corrected without changing reference labels.

## Verification and preservation

87 new main tests. Final pinned offline suite: 2,374 main passed,115 skipped,334 subtests passed; exact host Git/Node complement114 passed. Combined2,488 distinct main tests, zero final failures/errors;102 locked dependency versions match. One optional torchxrayvision/weights case remains unavailable, with no download or capability claim. Historical seeded300-case benchmark (207training/93holdout) passed; it retains historical rule-level definitions and is not clinical instance evaluation. Its core source was unchanged by the subsequent manifest-only repair.

The first full run identified the stale generated manifest; complete RED logs/XML are retained separately. Final locked acceptance was rerun after the generated metadata repair. An attempted host whole-page packaging run was interrupted because restricted TestClient execution hangs; isolated manifest tests and authoritative offline container tests passed. No test/reference was weakened. Independent exact-source adversarial review passed40 frozen cases with no remaining blocking defect in its bounded scope. Ten isolated retained safety mutations were killed through31 assertion failures, zero test errors. Existing dependency locks and test infrastructure were reused.

Sixteen prior workspaces,10,198 fingerprints and8,264 T13 evidence artifacts are preserved. All238 existing tests/fixtures unchanged. Of111 baseline source files,107 unchanged; four source files intentionally repaired, plus one additive shared module. R018 barrier, closure scope, identity/instance/store contracts and historical scorers/reference labels are byte-identical. Original roadmap updated additively and T14 acceptance marked complete; earlier checkpoint text preserved.

Evidence: [receipt](../../phase1b-t14-20261203-evidence/checkpoint-receipt.json), [verification](../../phase1b-t14-20261203-evidence/verification-summary.json), [preservation](../../phase1b-t14-20261203-evidence/preservation-check.json), [traceability](../../phase1b-t14-20261203-evidence/traceability.json), [independent review](../../phase1b-t14-20261203-evidence/t14-independent-final-review.json), [mutations](../../phase1b-t14-20261203-evidence/t14-mutation-summary.json), [commands](../../phase1b-t14-20261203-evidence/verification-commands.json). Sibling evidence directory layout must accompany a relocated checkout.

## Pending reviews and stop point

Six exact-source file reviews are pending, five clinician-required, zero approvals. Earlier clinical/statistical reviews remain pending. The parser is bounded and cannot interpret every medical paraphrase; unsupported codes and source profiles abstain. Unicode mapping is not a universal grapheme/OCR algorithm. Source completeness, biological identity, true clinical translation equivalence, actual model qualification, independent bilingual clinical datasets, patient/team authorization and hospital/privacy/security/regulatory approval are not established.

No real records, credentials, paid calls, downloads, push, merge, deployment, shared migration/restart or clinical activation. R018 containment remains authoritative. Pause before **T15 — Introduce a complete-document source envelope**; separate authorization required.
