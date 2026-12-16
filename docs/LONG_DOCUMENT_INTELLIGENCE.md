# T16 — Complete-source long-document research processing

Status: bounded synthetic engineering; inactive for clinical use. LLM/tokenizer qualification and clinical/privacy approvals remain pending. No production endpoint, patient worklist or clinical closure engine is changed.

## Architecture and identity

`clinloop_engine.long_document.plan_document` accepts an immutable T15 SourceEnvelope and optional actual T05 DocumentRevision. It verifies original/CAS hashes, contiguous units, original representation IDs and reconstructed T03 completeness. Derived translation/normalization cannot substitute for original evidence. Source/patient/text mismatch, explicit incomplete T05 revision, known page gaps, native/OCR disagreement or unsupported non-text scope refuses planning. Unknown source completeness stays unknown.

A plan contains version/contract digest, envelope/revision/source/patient identity and exhaustive contiguous Unicode code-point intervals. Chunks retain exact text and original representation/page offsets; inserted page separators are separately identified. Concatenating chunks reconstructs every code point. Repeated wording never establishes biological identity. Mutating a returned dictionary cannot mutate the frozen plan; supplying another revision's or altered plan fails recomputation.

Cuts prefer supported section boundaries and line boundaries; an overlong line is split at a code-point boundary within the byte budget. The full-original deterministic reconciliation sees all sections, including findings and late recommendations separated across chunks. It never uses a summary as original evidence.

## Budgets and processing states

Research file import retains 5 MiB/20 page-frame/120,000 extracted-byte and existing image/pixel/parser limits. Each planned chunk is at most 6,000 UTF-8 bytes (default requested budget5,000), further reduced by context capacity after output reservation and the actual T11 prompt/system byte upper bound plus512 framing reserve. UTF-8 bytes are a conservative token estimate; no tokenizer counts are claimed. At most128 chunks and at most1 retry are allowed. No original context window or external provider limit is raised.

`process_document` requires an explicit same-source/patient T05 revision. Every chunk receives complete/failed/abstained status, exact interval, attempts and cache-hit receipt. Partial success is incomplete; no failure is removed from coverage. Overall complete means this configured processing stage finished, not a complete originating clinical report, negative examination, correct diagnosis or closed care pathway. Original `source_document_complete=unknown` and `authorizes_closure=false` remain.

The default offline mode runs actual T06/T14 extraction on the whole verified original. An opt-in versioned T16 soft-wrap view replaces only supported action-continuation newlines with same-length spaces for search. Exact EvidenceSpan quotes retain the original newline and Unicode offsets. Blank lines/section headings are not joined. Existing extraction callers retain their original default profile, IDs and behavior. Negated, historical, completed and recommended facts remain distinct; contradictory same-target assertions are retained and flagged, never retired by inference.

## Injected second-reader research

Optional explicitly supplied runners execute in owned spawned workers using locked cloudpickle for trusted in-process callables with positive per-attempt deadlines up to30 seconds (default5), bounded256,000-byte structured output and reaping/termination on timeout. Startup/deserialization has a separate5-second readiness budget; no untrusted pickle data is accepted from files or APIs. Startup failures also close both pipe endpoints and the unstarted process. Total call amplification is at most256 attempts over128 chunks with one retry; this is not a production throughput promise. This trusted offline callable boundary is not an untrusted code sandbox or hospital model transport. A worker may be reused only across chunks of the same document call, never across documents or patients; errors/timeouts terminate it and final cleanup is unconditional. A whole-original T11 identifier preflight abstains before any runner/cache access rather than silently redacting and invalidating offsets. No provider is configured/enabled here and no actual LLM inference was executed for acceptance.

Strict done/stop/items/abstain validation precedes actual T11 quote/assertion verification. Local spans are translated into actual full-original T05 EvidenceSpans. Resulting R058 review_requested instances remain unresolved and separate from deterministic R018 sampling_performed obligations. No target, episode, deadline, completion or clinical authority is supplied by model JSON. Duplicate elimination uses established exact span/action/category identity, not wording or rule.

Replay cache is optional bounded process memory:128 entries/2 MiB. Reuse requires an explicit stable T11 checkpoint identity, contract/plan/revision/chunk identity, canonical payload digest and exact binding; payloads are freshly verified. Corrupt cache or changed checkpoint fails visibly. The expected checkpoint is checked inside the owned worker before and after execution as well as in the parent, so child-local drift cannot seed the cache. No checkpoint means no cache reuse. No database migration is introduced. Semantic result IDs exclude latency/cache counters but bind source, extraction, proposals and chunk outcomes.

## Research API boundary

`POST /review/files/plan` accepts `{envelope_id,synthetic_only:true,local_processing_allowed:true,budget_bytes?,context_tokens?,output_tokens?}`. It uses the existing opt-in setup/loopback peer/local Host/exact Origin/bearer boundary, strict schema, 16,000-byte request cap and at most512,000-byte response. It returns `processing_state=planned_only`, `model_inference_enabled=false` and a plan ID. Missing/evicted/restarted source requires reimport (410). Inconsistent/incomplete source or budget refuses (422). It neither invents a patient/document mapping nor runs clinical extraction for unassigned gateway imports.

Actual identity-bound processing is the offline Python API above. The existing UI and provider review remain limited to6,000 bytes. A planning response does not enable model inference or complete clinical report analysis in that UI. No long-document cloud model is qualified or enabled. Patient/team authorization remains T18/T19, independent of synthetic declarations.

Independent T15 boundary probes reproduced failed-worker `detail` reflection; the gateway now returns a constant generic422 for string, object and list error details. Surrogate requests were already rejected by the installed Pydantic contract. No fabricated surrogate defect is claimed.

## Scientific verification and limitations

Ten development documents comprise six independently frozen EN/KO/mixed long references and four separately identified root-authored soft-wrap RED cases. T12/T13 evaluation binds exact original anchors, identical cohorts and all eligible denominators; no held-out test was used for tuning. Documentary action/assertion metrics are separate from strict target-bound documentary obligations. The latter retains two unresolved/conflicting target cases without TP credit. Synthetic document context is not authenticated patient/lesion/episode identity.

Actual full-original baseline extraction is compared directly with actual candidate extraction. Existing6,000-byte ingress refusal is a separate arm, never a cropped-text or invented LLM baseline. On the10-document development set, action-fact TP/FP/FN6/4/4→10/0/0; strict documentary-obligation3/2/4→5/2/2. These are engineering fixture results, not medical accuracy or clinical benefit. One source/patient cluster makes patient-clustered intervals unavailable. No closed-care claims exist, so false-closure clinical performance is unmeasured.

Synthetic chunk timeout/cache/prompt-injection/output tests use mocked runners. The deterministic clinical profile remains bounded to existing breast-report contracts; readable text from another specialty does not establish an interpreted examination. Actual model inference, tokenizer fidelity, broad clinical recall, external validation, Korean OCR accuracy, hospital throughput and institutional approvals remain pending. Unrecognized layouts, semantic wraps and ambiguous source relationships remain visible original evidence for human review. Preserve R018 containment and stop before T17.
