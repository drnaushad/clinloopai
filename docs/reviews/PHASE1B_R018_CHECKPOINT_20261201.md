# Phase 1B first safety checkpoint — R018 containment

1 December 2026. **Engineering draft; pending independent human clinical review. No clinical use authorized.** This is the requested preservation/containment checkpoint (T01/T02), not completion of Checkpoint A, all 21 tasks, or hospital readiness. T03 remains pending.

## Simple explanation

Previously, a report describing two different left-breast masses could disappear from the active worklist after one generic left-breast biopsy. Knowing the side does not tell us which mass was sampled. The repaired candidate keeps that follow-up open when target linkage is missing. Giving it two generic biopsy records still does not establish coverage. It keeps the original report, procedure events, original deadline and audit trail.

This stricter rule also leaves a single-mass report unresolved if its biopsy has only a matching side. That deliberate tradeoff prevents unproven closure but can increase manual reconciliation and false unresolved alerts. It needs clinician assessment before any clinical use. The change does not diagnose cancer, establish pathology concordance, or guarantee that every mass has been extracted.

## Preserved baseline and exact workspace

- New independent clone: `$WORKSPACE/clinloopai-phase1b-r018-20261201`.
- Branch: `fix/phase1b-r018-containment-20261201`.
- Parent: `a6b150ae29744754e697a13b7e2e6425963fafb7`; base tree `21c820c62a3dbdd6b3ae22d76f25300dbb485e02`.
- The checkpoint commit is recorded in `$WORKSPACE/phase1b-clinical-safety-20261201-evidence/checkpoint-receipt.json` after committing this document, avoiding a self-referential hash.
- Protected original `2e991a36c99a7b342ed05c9818035789a56ff316`, October `bbb75e0ab3e89f0ccb2a3def3a19505dec7945e3`, November candidate `a6b150a`, and earlier improvement/accuracy workspaces remain preserved. Before/after receipts compare heads, tree IDs, branches, worktrees, status and previously inventoried tracked-source bytes. Existing untracked attachments were not opened.
- Previously verified GitHub main `b7c7669272b205142afd4f823f10857671f429aa` and draft PR #69 were not modified or re-fetched in this checkpoint. This is not a fresh claim about their present remote state.
- All dependency files and their SHA-256 hashes are unchanged. No blind cherry-pick was performed. The 63-path October carry-forward inventory is `$WORKSPACE/phase1b-clinical-safety-20261201-evidence/october-carry-forward-matrix.json`. It records pending reconciliation rather than claiming all old safeguards are implemented. Second-reader multiplicity (T11), native/OCR preservation (T03), VLM/saved-reading/error/privacy/source-bound review safeguards (T20) remain explicit work. Older approval metadata is preserved historically and is not carried into new approval records.

## Mechanism and minimal modification

In `src/clinloop_engine/closure_scope.py:77–93`, explicit supplied `lesion_refs` and `specimen_refs` are checked for subset coverage. The old control flow placed the R018 linkage requirement in an `elif` belonging to the laterality condition. Whenever a trigger had a recognized side and the biopsy had the same side, that `elif` never ran. A generic left biopsy therefore passed despite `linked == False`.

The repair makes the R018 linkage requirement an independent `if` at line 92. The existing wrong-side, ambiguous-side, supplied-reference coverage and malformed-reference refusals remain intact. No event-count heuristic, language-dependent repair, model invocation or relaxed FHIR check was introduced. Other rules retain their existing predicate behavior.

The caller `temporal_hypergraph.py:602–606` already excludes refused evidence and adds a human-reconciliation note. Existing patient equality, evaluation-time, completion-status and review-required guards at lines 581–600 remain unchanged. `risk_scorer.py:230–236` propagates review notes where its escalation policy permits; the direct browser path may display `open` rather than `needs_human_review`. Both retain the obligation. No claim is made that every UI uses an identical review label. R018 still has the existing breast-biopsy milestone and 30-day quality target; neither its clinical definition nor its deadline was changed.

## Before and after

| Synthetic scenario | Original condition | Repaired condition |
|---|---|---|
| Two left masses; no biopsy; English/Korean/mixed | Open | Open |
| Two left masses; one generic left biopsy; all three languages | Incorrectly closed | Open; retained in worklist |
| Two left masses; two generic left biopsies; all three languages | Incorrectly closed | Open; procedure count is not coverage proof |
| Duplicate/reordered reimport | Could resolve the worklist obligation | Remains unresolved; original deadline preserved |
| Explicit internal required targets a+b, one event covering a+b | Scope accepted | Scope accepted |
| Explicit partial/wrong target or wrong side | Refused | Refused |
| Other-patient or incomplete procedure | Refused | Refused |
| Positive FIT plus completed colonoscopy (R017) | Closes | Still closes |

The explicit-target positive control tests an internal supplied-scope contract, not a verified FHIR procedure-to-lesion/specimen resolution pathway. No nonexistent `Procedure.focus` field was invented. All nine language/count cases retain the same deadline, `2026-01-31T09:00:00`. The full synthetic trace is `$WORKSPACE/phase1b-clinical-safety-20261201-evidence/before-after-behavior.json`.

## Test sequence, outcomes and limits

1. Existing baseline closure/graph/accuracy subset: **66 passed** before production repair.
2. Independently authored new regression file ran before production changes: **7 failed, 11 passed**. Six failures were the one/two-biopsy English/Korean/mixed cases; one was repeated import. `r018-red-independent.txt` retains RED evidence.
3. First repair run: **29 passed, 2 failed**. Both old failures demanded side-only single-target closure. Their expectations were explicitly tightened to unresolved linkage; Korean side extraction assertions and explicit-reference positive controls remain. No frozen clinical reference answer was changed and no test was skipped/deleted to obtain green.
4. Focused combined regression run: **84 passed**. Includes all 18 new tests, original closure checks, graph invariants and accuracy-harness tests.
5. Mutation sensitivity: restoring only the old `elif` in a disposable copy recreates **7 failures, 11 passes**. The implementation workspace was not mutated.
6. Initial container attempt could not run pytest because the runtime image lacks test tools. Four pinned test-only wheels were downloaded with approved network access, hashed and installed only into ephemeral `/tmp/test-tools`. Application dependencies and shared environments were not changed.
7. First full suite: **2 failed, 1553 passed, 87 skipped; 211 subtests passed**. One failure correctly caught a stale browser source manifest; regenerated only the closure-module hash. The other came from the runner setting `CLINLOOP_WEB_ROOT=/workspace` while a security test expected static serving disabled. Removed inherited ClinLoop settings from the runner; did not change API code or assertions.
8. Final offline Python 3.12 full suite: **1555 passed, 87 skipped, 211 subtests passed, 3 warnings**. API import preflight passed. Applicable installed dependencies match all **102** lock entries. Image ID: `sha256:7ec614f9248949fc6d3ff7f87db429a7db1a13df4dee7d3c15234cf458cb348d`.
9. Host supplement selected exactly the 86 Git/Node-dependent skipped cases. First run: **85 passed, 1 failed** because the historical release receipt correctly rejected modified bytes. Refreshed local draft provenance with clinical authorization false and retained the historical receipt separately. Final supplement: **86 passed, zero skipped/failures**. Host Python 3.11/pytest 7.4 and installed Node/Git differ from container Python 3.12/pytest 9.1.1; these are complementary runs, not one homogeneous environment.
10. Across those complementary runs: **1641 distinct main tests passed; one main test remains skipped; 211 container subtests passed**. JUnit counts the 211 subtests in its 1853 container total; do not add them again. The optional `test_torchxrayvision_if_installed` remains skipped because its package/weights are unavailable. No weights were downloaded. Three existing deprecations concern Starlette/httpx, BioMCP transport and `datetime.utcnow`.
11. Required seeded synthetic benchmark completed: 300 generated trajectories; 207 train / 93 holdout. All four models scored 1.0 on the legacy task. This easy generator-based benchmark does not test full target-instance extraction, does not distinguish the R018 clinical problem adequately and establishes no clinical accuracy/recall. Historical references were not edited. Output is in `$WORKSPACE/phase1b-clinical-safety-20261201-evidence/synthetic-benchmark-results`.

The full container ran with network disabled, source read-only, no ports, dropped capabilities, read-only root, no shared service mounts and temporary state only. The host supplement exercises local synthetic fixtures and mocked browser checks, not a signed-in Epic session or a live website. No live LLM/Epic/HAPI accuracy claim is made. No test failures remain in these reported final runs; unavailable optional imaging and independent clinical/site evaluation remain limitations.

## Changed application-candidate files and why

| File | Purpose |
|---|---|
| `src/clinloop_engine/closure_scope.py` | Independent R018 supplied-linkage requirement and explicit limits in its docstring; one executable conditional changed. |
| `tests/test_r018_containment.py` | 18 synthetic regression cases through mapping, detector, graph, in-memory worklist and audit plus explicit internal coverage controls. |
| `tests/test_closure_scope.py` | Tighten two old side-only positive expectations; preserve Korean side discrimination and review evidence assertions. |
| `js/engine_manifest.json` | Rebind browser integrity check to the repaired closure-source bytes; no loader relaxation. |
| `data/safety_release_status.json` | New local draft source/test receipt; clinical authorization false, independent validation pending. Historical receipt retained in evidence. |
| `docs/reviews/phase1b-r018-20261201.json` | Exact-source pending human review packet, one changed clinical source file; no approvals generated. |
| `docs/reviews/PHASE1B_R018_CHECKPOINT_20261201.md` | This checkpoint, evidence, limitations and next actions. |

Separate authorized planning/evidence changes: original `phase1-clinical-safety-20261201/tasks/plan.md` and `todo.md` status updates; new sibling evidence folder. Generated test wheels, logs, hashes and benchmark figures stay outside the application Git commit.

## Remaining hazards and clinical review

- **Cross-hospital namespace collision is not repaired.** Identical local patient/resource IDs may still collide when server identity is discarded. No hospital records may be processed under a claim that this is resolved.
- **Separate target instances are not implemented.** A report with two masses still yields the old report/rule-level obligation. Retaining that row does not prove separate recall of both masses. Trigger and specimen extraction may be incomplete; matching supplied IDs does not prove complete coverage of the original narrative or trustworthy episode/source linkage. Explicitly but incorrectly supplied IDs remain a residual risk.
- **Korean breast-procedure terminology difference is not repaired.** New bilingual examples establish containment equivalence for these synthetic fixtures; they do not establish bilingual extraction sensitivity or precision.
- Native/OCR replacement (T03), same-category second-reader loss (T11), instance evaluation (T12), patient/team access restrictions, full FHIR/Epic integration reconciliation and institutional controls remain pending. Existing functionality is regression-tested, not certified for clinical use.
- Only the existing tracked sampling milestone is tested. Ordered/scheduled/performed/final-pathology/concordance/reviewed/patient-informed states and separate clinical episodes require later architecture and specialist definition.
- Conservative nonclosure may increase alert burden; actual target-level false closure, recall, precision, coverage and clinician workload need prespecified independent adjudication. The legacy benchmark and passing tests cannot supply these estimates.
- The new source-bound packet is **PENDING_HUMAN_REVIEW**: one clinical file, zero approvals. Breast radiology/pathology specialists must review exact lines and accepted evidence/milestone policy. Clinical informatics must review FHIR/source mapping, patient-safety owners must assess workload/escalation, and independent clinical/statistical and Korean/US site privacy/security/ethics/regulatory leads must review later validation/pilot protocols. AI test authorship is not independent licensed clinical review.

## Checkpoint decision and next task

Pause here as requested. T01 preservation/inventory is recorded with behavior reconciliation still partial; T02 has verified narrow engineering containment with clinical review pending; T03 and the rest of Checkpoint A are not complete. Do not begin broad obligation/schema migration on the strength of these results.

Recommended next slice: **T04 trusted source-namespace isolation**, beginning with failing two-hospital/identical-local-ID fixtures and atomic refusal/quarantine where identity is unresolved. Carry institution/source/patient provenance through the smallest ingestion boundary before T05–T10 instance/persistence migration. T03 native/OCR preservation remains separately queued and must not be forgotten. A later checkpoint should also strengthen positive controls with genuinely supported FHIR target/specimen/episode relationships before considering automatic target-specific closure clinically qualified.

No push, merge, deployment, shared-service restart, model download, paid model request, real patient access or clinical approval occurred.
