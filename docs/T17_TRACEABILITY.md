# T17 requirement-to-evidence traceability

| Requirement | Implementation | Independent/actual verification |
|---|---|---|
| I01 source/patient/alias isolation | T04 unchanged; source_lifecycle ownership preflight; opt-in Epic profile | independent_lifecycle wrong owner/atomic refusal; profile66-ID refusal; actual73 raw66-ID Observations rejected |
| I02 strict references, versions, provenance | T04/T05/T15; safe_clinical_text; immutable journal objects | independent_document_safety; independent_safe_envelope_review; exact Unicode/entity/RTF/forged-map tests |
| I03 lifecycle and reassignment | classify_transition; blocked references; unchanged T09 owner ledger | independent_lifecycle retraction/conflict/missing version/reassignment; direct document-status regression |
| I04 deterministic replay/order | batch/object digests; stale replay refusal; no version sorting | independent_lifecycle_review; concurrency_recovery; shuffled/replay existing T04–T16 suite |
| P02 atomic loss-of-evidence state | complete staging; nested T09 transaction; LifecycleWorklist head binding | independent second-patient after-ingest crash; stale head; missing-source history; incomplete graph; actual localhost Epic roundtrip |
| Epic scope/category/Group/export budgets | EpicProfile/EpicFHIRClient/EpicBulkFHIRClient |31 new profile tests +40 SMART/Bulk regressions; real localhost33-file stage; frozen sandbox policy and sanitized live receipts |
| Secure HTML/RTF originals | research_file_import -> T15 envelope -> T16 plan -> bounded gateway | actual worker HTTP roundtrips in locked suite;117 direct extraction/provenance tests; previous actual synthetic Epic wrappers2/2 |
| E03/scientific regression | unchanged T12/T13 evaluators/frozen synthetic development packets | scientific-summary.json; original strict target ambiguity retained; no clinician labels or sealed reference tuning |
| Adversarial containment | independent exact-source review, disposable mutations |11 selected safety mutations killed;4 additional final audit-binding challenges killed; exploratory redundant-defense mutation result retained separately |
| Reproducibility/preservation | exact source digest, locks, host complement, historical benchmark | machine-readable checkpoint receipt, hashes, source preservation report, pending human review packet |

Test names above omit the `test_t17_` prefix for readability. Detailed RED failures,
reference corrections, commands, source hashes and complete logs are in the
checkpoint evidence directory. Reference corrections preserve original files,
hashes and failures; no skipped/xfail safety assertion or reduced threshold was used.
