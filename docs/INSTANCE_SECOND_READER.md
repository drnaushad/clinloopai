# T11 instance-aware research second reader

Status: inactive synthetic research implementation; independent clinical and human source review pending. Baseline `823c885431ea3b3e50e13970a0be7acd556d0355`. No clinical use authorized. T12 is not implemented here.

## Simple explanation

“Recommend MRI” and “Recommend CT” now remain two separate review tasks, even though both are imaging follow-up. Two identical recommendations at different places in a report also remain separate. Repeated output for exactly the same source task is stored once. A task is never removed just because another task uses the same rule.

These are proposals for a human to review. The reader does not know that an MRI belongs to a particular biological lesion, that a biopsy was completed, or that follow-up is finished. Unknown targets, episodes and deadlines stay unknown. The original report remains available unchanged, including English and Korean text.

## Opt-in contract and actual pipeline

`src/clinloop_engine/research_second_reader.py` accepts the existing explicitly supplied local-model callable. It does not register with production, select/download models, run inference automatically, or expose a new HTTP endpoint. The legacy active and silent reader entry points are unchanged. Model output is untrusted JSON, never a trusted clinical contract.

`read_instances(text, model, source=..., patient_id=..., report_id=..., version=..., names=...)` validates an exact object with only `items` and boolean `abstain`. Each item has exactly category, action, quote, start and end. Offsets are original Python Unicode code points, end exclusive. Exact case/spacing and source substring are required. Duplicate JSON keys, extra fields, invalid or boolean offsets, unsupported action/category, incomplete transport and checkpoint drift fail verification.

Accepted output contains real T05 EvidenceSpan and ObligationInstance values. Identity binds source/patient/report/revision/text/span/action, not category or wording. T05 TargetGroup remains unresolved with unknown cardinality, no invented members; episode and deadline remain unresolved. Milestone `review_requested` and rule/version R058/llm-source-review-v1 denote a review task, never clinical coverage or diagnosis. No lesion identity or finding is fabricated from model wording.

`uncovered_instances` suppresses only actual typed tasks with identical patient, recommendation, coverage, action, milestone and episode identity. Category strings, rule IDs, other patient/source/revision and unknown correspondence do not establish equivalence.

`build_snapshot` uses actual T04 partitioning, T05 contracts, T07 match_obligation, T08 graph validation and ResearchSnapshot. Generic reader extraction serialization has its own profile. No breast-specific ActionMention provenance is manufactured; action/recommendation edges and original evidence remain in the graph. No second coverage engine is introduced.

`run_second_reader` accepts only the existing isolated ResearchInstanceStore. Actual T09 ingest, independent workflow and immutable revisions feed unchanged T10 paginated summaries, API and bilingual UI. Historical tasks remain visible. Per-item preliminary Observation artifacts have instance-based IDs and versioned source references; they are returned as data only. Neither external clinical resources nor legacy loops are written.

## Persistence, cache and concurrency

The existing LoopStore method has one optional keyword-only `instance_id`. The default legacy key, schema and quote behavior remain unchanged. Opt-in IDs include the source/patient/report/category/typed instance and preserve full verified quotes. T09 source ownership, version immutability, CAS head, audit integrity and transactional rollback remain authoritative.

The cache binds full input bundle, patient/source, as-of, complete reader contract, checkpoint and typed tracked tasks. Its immutable payload is in the existing patient-partitioned content-addressed store; the legacy status has only a compact pointer. Cache hits require current head, exact item membership, verified content and a fresh checkpoint comparison. Unknown checkpoint, any abstention or incomplete verification cannot be clean cached completion. Exact replay does not republish suggestions or change audit/history. Model work is outside the transaction; all snapshot, suggestion, cache and audit writes occur atomically, including caller-owned outer rollback. Concurrent head changes fail rather than overwrite.

## Assertion and completeness limits

The source sentence is checked, so clipping “Recommend MRI” out of a negated or conditional sentence does not create a task. Historical/modal/question/review-versus-acquisition and ambiguous multi-modality quotes abstain. These are conservative lexical safeguards, not a general linguistic proof. A model must propose sufficiently narrow exact spans. False abstentions and unsupported English/Korean constructions remain expected. No fabricated offsets are mapped back when identifier scrubbing changes the source; the report abstains pending a verified mapping capability.

Existing transport/model interfaces and locks are unchanged. Boundaries remain 6000 UTF8 report bytes, 30 returned items, 20 eligible reports per run and 30-day lookback. Only recognized final/amended/corrected/appended DiagnosticReports are eligible; other profiles/times explicitly require review. Whole source resources are retained. This does not solve T03 document completeness, long reports, OCR, image interpretation, all report types or model hallucination generally.

The research UI localizes action/milestone labels; original evidence is not translated or modified. Unknown reason codes use the existing safe localized fallback. `unknown_or_unresolved_group_cardinality` currently appears as a generic unrecognized value while coverage and target state remain unresolved. T18/T19 authorization is not replaced by synthetic isolation.

## Verification and remaining gates

Frozen independent references precede implementation. See the T11 checkpoint and external evidence receipt for exact hashes, RED/GREEN logs, actual T05–T10 round trips, adversarial fixes, mutation kills, full locked regression, exact host complement, historical benchmark, browser screenshots and bounded performance measurements.

The eight-case mocked challenge has six expected positive span/action instances. Raw TP/FP/FN, duplicates, unsupported proposals and abstentions are reported without excluding negative cases. No real model inference was performed. A perfect mocked contract result is not clinical accuracy, model recall, or hospital readiness. Formal instance scoring, model qualification, independently adjudicated bilingual datasets, clinical/source/operations review and site authorization remain pending T12 onward. R018 containment remains unchanged. Pause before T12.
