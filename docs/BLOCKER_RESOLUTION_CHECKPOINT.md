# Engineering blocker resolution — 2026-12-13

The bounded local engineering checkpoint is complete. GPU access and the existing Epic sandbox key work when checked in their correct namespaces. The restricted offline archive now completes10,000obligations/all100pages within the frozen budget. Independent review found and helped repair two intermediate safety defects. No website, shared service, production store or clinical configuration was changed. Hospital readiness and model qualification remain incomplete.

Baseline:`187da6e4151a1ceed242190f22355a4d09ace085`. Parser/source commit:`ea22c650df091fa9ea3d7b99dc623671687c970c`. The final evidence commit is supplied in the completion message; a receipt cannot contain its own Git hash. See the [machine receipt](../qualification/blocker_resolution/receipt.json), [commands](../qualification/blocker_resolution/COMMANDS.md), [traceability](../qualification/blocker_resolution/traceability.json) and [ADR](ADR_BLOCKER_RESOLUTION.md).

## What changed, in simple language

The GPU error was reproduced inside the sandbox, where NVIDIA device files are hidden. The host sees the RTX A4500, matching driver/library595.112.07 and Ollama0.33.3. No driver repair or restart was needed. This current diagnosis does not explain every historical driver mismatch or timeout.

The Epic key was in the existing Docker volume rather than the host path. It remains0600, owned by serviceUID10001. An offline check under that owner verified the public key and key ID. No key was copied, regenerated, exposed or given broader permissions. One newly frozen synthetic sandbox experiment succeeded:44requests,5,778,005bytes,3,288validated resources,7synthetic patients,53.41seconds, successful owned-export cleanup and no shared mirror mutation.

A biopsy phrase saying “not advised” had been interpreted as a recommendation because its negative vocabulary was incomplete. Search-only normalization also now recognizes decomposed Korean target labels. Exact original quotations and FHIR identities remain unchanged. Independent review caught a temporary mismatch where normalized labels bypassed a raw-text laterality check; the veto now uses the same lexical view. Unsupported identity still requires review.

## Scientific results and limits

Twelve independently authored synthetic development cases were frozen before repairs:10/12passed before,12/12after. Twenty-three author regressions and19independent adversarial tests pass; three distinct targeted mutations are detected. An incorrect author-test expectation about Korean FHIR IDs was corrected against the unchanged authoritative ASCII identity contract, with the original RED evidence preserved. The independent reference packet was not changed.

The unchanged ten-case/eleven-reference evaluation remains10TP/1FP/1FN,precision/recall/F1=0.9091. The remaining FP/FN is an unresolved mandatory identity. The scorer deliberately withholds credit; no target mapping or reference label was invented. This is not an accuracy gain on an independent clinical cohort.

All48new local generations completed in162.15seconds, without retries, downloads or cloud calls. The replication reused the unchanged evaluation packet and original requests; it is not a fresh independent test. Its exact older source is archived. Later parser improvements were not qualified by these calls.

| Model | Strict graph TP/FP/FN | Precision | Recall | F1 | Median request latency |
|---|---|---|---|---|---|
| MedGemma27B | 6/0/5 | 1.000 | 0.545 | 0.706 | 4.55s |
| MedGemma4B | 0/0/11 | unavailable | 0 | 0 | 0.89s |
| Qwen14B | 5/0/6 | 1.000 | 0.455 | 0.625 | 1.69s |
| EXAONE7.8B | 0/0/11 | unavailable | 0 | 0 | 1.04s |

All48outputs parse as JSON objects;27fail selection structure (25top-level,2item-schema). Acceptance includes abstention. These failures remain in denominators. Graph scores equal aligned verification by design, and model-only scoring is gated span selection. No model is qualified. Device-wide before/after memory samples and actual token counts are retained; process/device peaks are unknown. Small synthetic counts and zero observed closure/link errors do not establish clinical safety or superiority. See [actual results](../qualification/blocker_resolution/models/RESULTS.md), [error ledger](../qualification/blocker_resolution/science/model-failure-ledger.json), [candidate scorer output](../qualification/blocker_resolution/science/candidate-summary.json) and [manuscript](SCIENTIFIC_ENGINEERING_MANUSCRIPT.md).

## Performance, integrity and recovery

Profiling found repeated ancestor path checks dominated the archive reader. The new offline copy uses descriptor traversal and still freshly hashes every file before and after each page. Independent review reproduced a directory-replacement race in the first candidate. Final device/inode checks bind all traversed directories and ancestors to the live generation; removing that defense is detected by mutation tests. No integrity cache or limit increase was introduced.

The final pinned source built2,500reports/100components/10,000obligations in424.837s and returned all100pages in106.242s:533.290s total,114,144KiB peakRSS,123,580-byte maximum page. Independent full read took105.231s; a separate fresh-process full restart read took103.635s. Every ordered ID and response digest matches. Exact replay preservesHEAD, and uncommitted orphan/stage data does not replace it. This is not process-kill or power-loss recovery qualification.

The independent reader overlapped final build pagination, and host cache/activity were uncontrolled. No end-to-end speedup ratio is claimed. Two new bounded builds were performed; the first remains nonaccepted evidence. All raw task archives were atomically relocated externally with byte/metadata verification. Historical source/archive files remain unchanged. See [performance receipt](../qualification/blocker_resolution/performance/result.json), [conditions](../qualification/blocker_resolution/performance/measurement-conditions.json) and [relocation](../qualification/blocker_resolution/performance/relocation.json).

This remains an English initial-report-only immutable offline archive. It is outside application endpoints and T18/T19 authorization. General connected-patient graphs, mutable lifecycle reconciliation and hospital throughput remain unqualified. Original monolithic capacity refusals remain unchanged.

## Verification and remaining actions

Final locked suite:3,330passes,142skips,334separate subtests; exact Git/Node host complement:141passes. Main total3,471; all102dependency pins match. One optional imaging case remains unavailable/disabled. Final focused batch34passes is overlapping evidence and is not added. All612historical numerical fields remain identical. The initial stale-manifest failure, redundant interrupted host probe and release-inventory refusal are preserved. The manifest was regenerated with the unchanged builder. Raw data moved outside the source package; release scanning and limits were not weakened.

The Epic subset includes8negotiated resource types. Binary remains adapter-unsupported, and ImagingStudy/CarePlan/Provenance lack scopes. Exact-content audit found729DocumentReference and9DiagnosticReport representations, no server report version IDs and482referenced attachment URLs not fetched. Completeness remains unknown. No complete report-analysis or source-to-clinical-graph sync is claimed.

No GPU reload, new key or permission relaxation is requested. Next engineering work requires development-only schema/extraction improvements, a new independently controlled evaluation, and separate latest-source model qualification. Broad linked-patient application scaling and attachment/version reconciliation remain open. Human actions are independent clinical/security/methodological review, authoritative identity adjudication and institution/app-owner approval for any expanded sandbox scope or governed clinical study. All eleven T19B exclusion proposals and T20/T21 clinical-release/study gates remain pending.

All32prior protected workspaces/28,822tracked files plus the1,823-file baseline checkout remain unchanged. No real records, paid APIs, downloads, push, deployment or clinical activation occurred.
