# Scientific completion checkpoint — 2026-12-10

This bounded synthetic engineering checkpoint is complete. Overall scientific, scale and clinical qualification remain incomplete. Work stops at the frozen resource limits and verified external blockers below. The application has not been deployed or approved for patient care.

## Simple explanation

The rules parser lost a valid link when a report placed an explicit deadline after an episode identifier. The repair restores that link only for complete, supported English/Korean metadata. Contradictions and uncertain identities still prevent a positive match. Worklist pages now construct selected evidence while checking all stored evidence for corruption. A separately reviewed offline archive demonstrates a limited way to preserve independent report components; it is outside the application.

## Exact source and verification

Baseline: `37e4655a9aa34e39a872e4d849a254e6551d5eab`. See [machine-readable receipt](../qualification/completion/receipt.json) for full implementation commits, reviewed source hashes and reproducible evidence. Semantic repair `daa8e9b`; worklist repair `69dca16`; frozen actual-model experiment `6deb374`; restricted archive `d835195`; separately frozen recovery inspection `68fdccb`. The final evidence commit is reported in the accompanying completion message, because a commit cannot contain its own hash.

- `src/clinloop_engine/target_intelligence.py:86,228`: exact episode/deadline suffix recognition, with full-context negative/conflict vetoes and unchanged original evidence spans.
- `src/clinloop_engine/instance_store.py:79,87`: shared bounded CAS grammar, off-page integrity traversal, finite-number and string-key validation.
- `src/clinloop_engine/research_worklist.py:56,88,111`: selected-row projection under consistent reads, complete off-page checks, unchanged history/workflow/cursor authority.

Locked verification on 2026-12-05: **3,307 passes + 141 exact host-complement passes = 3,448 main passes**, with **334 separate subtests**. All 102 dependency pins match. The one remaining unavailable optional imaging test stays disabled. All 612 historical numerical fields are unchanged, without exclusions. Current application/test digest is identical to that locked run. Final 2026-12-10 qualification batch: **93 passes**; these overlapping focused checks are not added to the main total. Independent RED/GREEN, adversarial and targeted mutation receipts are linked in the receipt and traceability. No reference labels or test assertions were weakened.

## Scientific results

The reused nine-reference diagnostic improved **6 TP → 7 TP**. It is development evidence, not a fresh gain. On the fresh independently authored synthetic cohort, both baseline and candidate have **10 TP, 1 FP, 1 FN; precision/recall/F1 = 0.9091**. English: 4 TP/1 FP/1 FN across five references; Korean: 6 TP/0 FP/0 FN across six. These tiny strata cannot establish language parity or clinical accuracy. Unknown identity remains unmatched rather than receiving invented credit.

The four-model protocol planned 48 cells. Its first MedGemma 27B request timed out after approximately 28.291 seconds: **1 submission, 0 confirmed generations, 1 failure, 47 unrun**. The no-retry stop rule was followed. Every eligible reference remains in scoring; model-dependent arms have 0/10 processed cases, undefined precision and operational recall zero, not an estimate of model comprehension. Tokens and GPU memory are unavailable. Later read-only diagnostics showed an unusable NVIDIA driver. No ranking, qualified LLM configuration or complete hybrid processing is claimed. Existing rules remain independently available. Historical model scores/raw failures are preserved.

## Performance and recovery

The old full lifecycle 100-obligation workload is effectively unchanged: 5.6555s → 5.6492s median full pagination, 1.0011×. Projection-only ablation is 81.441ms → 55.226ms, 1.4747×. Both selected-materialization budgets now pass; the earlier 2× overall goal remains unmet. Old 1,000/10,000 monolithic refusals remain; candidate failed writes publish no head and restart with integrity intact. Bounds were not raised.

The separate offline archive uses a closed initial English synthetic-report grammar, independent documentary episodes and immutable append-only component groups. It is not equivalent to a connected clinical-patient graph, an authorized application API, or a mutable lifecycle store.

| Obligations | Actual bounded result | Build | Full pagination | Peak RSS | Archive bytes |
| --- | --- | --- | --- | --- | --- |
| 100 | Complete restricted subset | 4.169s | 0.038s / 1 page | 77,964 KiB | 5,213,082 |
| 1,000 | Complete restricted subset | 41.115s | 3.351s / 10 pages | 89,412 KiB | 52,221,488 |
| 10,000 | **Timeout at 600.105s** | Unavailable | **Incomplete** | Unavailable | 522,442,736 after timeout |

A separately frozen read-only recovery inspection took 5.095s wall time, verified the committed 100-component manifest, all sealed files and 10,000 distinct obligation IDs, and retrieved exactly the first 100-item page (123,576 bytes). It did not resume pagination or convert the original nonpass into a pass. Raw archives remain locally preserved and ignored; compact manifests, original canonical source resources, stdout/stderr and hashes are committed. Canonical resource preservation does not prove original HTTP serialization or absent attachment preservation. Rehashing the complete generation per page remains a scaling bottleneck; no authority/integrity cache was introduced.

## External and clinical blockers

Epic requalification stopped before OAuth: the configured non-production signing-key file is absent, so **zero requests and zero resources** were processed. Historical identifier/alias and Bulk Data completeness issues remain. No production endpoint was accessed. A functioning owner-controlled key/runtime is required for a new authorized bounded qualification.

General connected-patient scaling, temporal reassessment and mutable authorized component workflows remain engineering gaps. Broad report types, biological identity authority and implicit/relative deadlines require new independently labelled evidence. The restricted archive rejects revisions, retractions, cancellations, mixed/unknown prose and unsupported relationships; existing T17 safeguards remain authoritative elsewhere.

All eleven T19B exclusion proposals and T20/T21 release/study gates remain pending. Independent accountable clinical/security review, external datasets, institutional authority, ethics/privacy decisions and prospective silent validation are still required. Synthetic tests do not establish hospital readiness, patient benefit or publication acceptance. No human labels, approvals or clinical results were fabricated.

## Deliverables and preservation

[Engineering manuscript](SCIENTIFIC_ENGINEERING_MANUSCRIPT.md), [figures/results](../qualification/completion/manuscript/results.md), [study addendum](SCIENTIFIC_COMPLETION_STUDY_ADDENDUM.md), [ADR](ADR_SCIENTIFIC_COMPLETION.md), [traceability](../qualification/completion/traceability.json), [commands](../qualification/completion/COMMANDS.md), [risks](../qualification/completion/risk-register.json), [pending reviews](../qualification/completion/pending-human-review.json).

All 32 prior workspaces / 28,822 tracked files remain unchanged. No real records, paid calls, downloads, push, deployment, shared-service changes or clinical activation occurred. Stop here until the remaining evidence, resource or human-approval barriers are resolved under a new bounded qualification protocol.
