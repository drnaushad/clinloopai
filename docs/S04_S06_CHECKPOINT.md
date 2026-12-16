# S04–S06 consolidated synthetic engineering checkpoint

Baseline `fab2bc1f2f55cca5254a6e2663a13525b43642a5`. Isolated branch `research/s04-s06-clinical-loop-20261204`; original and prior workspaces preserved. This completes the bounded engineering/measurement loop, **not** clinical or model qualification. No production change, push, deployment, real record or shared migration/restart.

## What changed, in simple language

Two findings stay as two follow-up obligations. The engine only connects a recommendation to a finding when the original report supports that connection. It keeps uncertainty and original text. Evidence withdrawn later cannot keep an item looking completed. An older replay cannot restore that support. Authorized users can still inspect exact historical witnesses; revoked users cannot. Workflow acknowledgement does not mean clinical completion.

One full-suite test exposed an authentication freeze caused by garbage collection re-entering a lock. A small lock repair fixes that failure while preserving identity checks. A deterministic test and independent reverse mutation reproduce it.

## Exact engineering scope

S04 opt-in extraction carries explicit source relations through T05–T09 and T17 to authorized T19B worklists. It supports bounded breast-sampling terminology, EN/KO labels, enumerated targets, exact recommendation-local absolute deadlines, same-revision explicit repeated references and contradictions. No cross-document target equivalence, new identity authority or positive opaque-version ordering is inferred. Missing or conflicting identity remains unresolved.

The actual integration test executes upload/original evidence/model-context routes, manually authored synthetic FHIR ingestion, graph assessment, copied-store persistence, authorized summaries, partial target-specific coverage, retraction, reopening, replay and revocation. The source→FHIR transformation is explicitly authored in the fixture; this is not a universal automatic report converter. Existing T07 milestone semantics remain authoritative. No second clinical decision engine was added.

See [ADR](ADR_S04_S06_CLINICAL_LOOP.md), [traceability](S04_S06_TRACEABILITY.md) and [commands](../qualification/autonomous/COMMANDS.md).

## Scientific findings

Fresh independent synthetic references: 12 cases, 14 obligations; development/evaluation each 6 cases and 7 obligations. Reference identity is **source-authored documentary label/action/episode**, not biological lesion equivalence. T13 annotation/adjudication declarations are explicitly simulated engineering records, not fabricated clinician labels. There is no externally controlled sealing.

Actual deterministic baseline and candidate were scored with unchanged T12/T13 on this identical endpoint. Evaluation baseline S03: TP0/FP7/FN7; S04: TP5/FP2/FN2, precision=recall=F1=5/7. Development S03: TP0/FP6/FN7; S04: TP5/FP2/FN2. These endpoint-specific synthetic results are incompatible with historical S03 headline definitions and establish no clinical accuracy or superiority. Unknown reference identities receive no unsupported exact credit. Full scores, patient-clustered intervals and paired outputs are in qualification/autonomous/baseline-comparison.json and S05 results.

### Actual installed-model experiment — frozen V1

104/104 sequential actual requests: 96 counterbalanced primary cells plus 8 selected repeats. Four Williams model orders, both opaque/short-alias span profiles, identical original text/ordered source quotes and reference endpoints. 44 parsed contract-valid responses, 60 failures; all remain in denominators. No retry, cloud fallback or download. Measured total289.89s. Token and sampled device-memory records are preserved.

| Installed model | Valid primary opaque / aliases (each /12) | Raw proposal evaluation TP/FP/FN opaque | Raw proposal evaluation TP/FP/FN aliases |
|---|---:|---:|---:|
| MedGemma27B | 7 / 6 | 0/3/7 | 1/1/6 |
| MedGemma4B | 0 / 0 | 0/0/7 | 0/0/7 |
| Qwen2.5 14B | 12 / 12 | 0/7/7 | 0/7/7 |
| EXAONE3.5 7.8B | 2 / 0 | 0/1/7 | 0/0/7 |

Every V1 verified-model evaluation panel has TP0/FP0/FN7; precision unavailable, recall/F1 zero. Raw-proposal precision is unavailable when no proposal exists. Models are constrained proposal selectors, not unrestricted LLM-only extractors. Graph verification adds no completion authority. Failed inference leaves rules available independently but cannot claim complete hybrid processing. All four models remain unqualified and disabled for clinical inference.

Mechanical request classification:59 schema/serialization,41 unsupported source relation,3 verified source selection,1 span/item contract rejection. These are engineering categories, not clinically adjudicated hallucination severities. Selected MedGemma27B/Qwen repeats were reproducible when both parsed; unavailable repeats cannot establish reliability. Inference cases contain no qualified completion witnesses: zero false closure is not a clinical sensitivity claim.

### Prospective S06 development-only repair

Valid model outputs sometimes select the complete original recommendation clause rather than its longer explicitly episode-qualified action span. A separate versioned adapter links only that exact same occurrence with a unique source-supported suffix. Every semantic gate stays intact. Raw originals, derived resolution and duplicate-origin indices remain available.

Provenance-checked **development-only counterfactual** replay:48 cells,14 span alignments,8 additional verified candidates. Qwen aliases development TP5/FP0/FN2, precision1, recall5/7, F1=5/6; one deadline error remains. This is **not new actual inference or held-out qualification**. No evaluation record is opened by that adapter/replay. Frozen S05 V1 source, raw outputs and scores remain unchanged. New actual qualification requires a fresh frozen protocol/resource allocation; the104-call budget is exhausted.

## Verification

- Final source-bound pinned locked suite:3262 passed,334 subtests passed;142 skipped in container. Exact host complement:141 passed. One unavailable optional torchxrayvision test remains; imaging stays disabled.
- All102/102 dependency pins match. API import passed. Independent final offline safety run:83 passed (reported separately, not inflated by repeated runs).
- Targeted final safety mutations:27/27 killed across S04(8), span selection(6), scorer/provenance(3), alignment(4), integration(5), registry lock(1). Two alignment guard mutations require explicit mocked upstream unit conditions. Earlier masked-survivor and failing logs remain preserved.
- Focused actual API/store suite:48 passed. Existing browser/Node assertions run in the exact host complement; no new UI code or live website claim.
- Historical300-case cohort benchmark (93 held-out cases scored):all nonprovenance values identical to accepted S03 benchmark.
- All30 protected workspaces,25816 tracked fingerprints unchanged. No inherited reference/test removal, dependency change or threshold weakening.
- Initial major suite was blocked at89% by the real authentication deadlock. Owned test subprocess was interrupted for traceback capture. After the RED/GREEN repair, the exact final suite completed in186.05s. This repeat was required by the discovered bug, not a hidden discarded failure.

Original frozen development D01/D02 identity-completeness tests remain RED for standalone unlabelled references; D05 unassociated standalone deadline stays unmet. Their original labels/logs remain preserved and their obligations remain in all scientific denominators. The83-test independent safety run does not silently claim those separate capability tests passed.

## Bounded performance and remaining gates

Actual graph/store/lifecycle/worklist round trips at1/10/50/100 obligations preserve paging completeness,512000-byte wire limit, exact replay and restart integrity. At100:database5431296bytes, Python traced allocations peak30706899bytes, write18.91s under allocation tracing, full10-page read12.77s, replay0.63s, restart-integrity1.32s, maxpage13424bytes. These are bounded engineering measurements; no hospital-scale claim. Write timings include allocation tracing; samples ran alongside regression verification and are not isolated performance comparisons. Integrity/provenance reads and full row materialization remain a scaling limitation; no unsafe authorization/cache shortcut was introduced.

The frozen model runner has request/read timeouts and chunk checks, **not a hard end-to-end wallclock watchdog**. Its byte heuristic is not tokenizer-certified completeness; GPU samples are device-wide before/after, not process peaks. Preserve measured durations. A future version must qualify watchdog/context accounting before a larger run.

Open: broader clinical language/report coverage, unsupported identity/deadline associations, clinical target/episode adjudication, source authenticity and trusted revision ordering, new actual-model qualification, production-scale profiling, genuine externally controlled bilingual labels, clinician/security review, multicenter retrospective evidence and authorized silent-pilot approvals. Prior Epic incompatibilities, eleven T19B exclusion proposals, imaging/emergency-access exclusions and T20/T21 institutional/release gates remain unchanged. See qualification/autonomous/risk-register.json.

Optimization stops at the approved bounded resource/evidence boundary. No clinical use is approved. See qualification/autonomous/receipt.json for exact commit/source hashes and verification receipts.
