# ADR T10: Isolated instance-aware research projection

Status: bounded synthetic engineering implementation; clinical/source-profile/access review pending. Baseline `2f1f19e74d4eae2b4dc4cf3c444675f4b117f3da`.

## Decision

Add `ResearchWorklist` and a separate `research_preview` factory, never register them with the production application. Preserve every existing source file and all T04–T09 contracts. Consume T09's immutable assessments and indexed history without calling extraction/matching on reads. One authoritative backend assessment remains T07 through the actual T05–T09 pipeline.

A worklist row is one obligation ID, not one rule. Enumerate every stored instance; select its last accepted assessment and label absence from the current head as historical identity unresolved. Such absence, support, or a source-asserted relation cannot imply retirement, completion or biological equivalence. Historical instances retain separate workflow. Expose paginated assessment history and source assertions; immutable evidence is retrievable by exact patient/obligation/snapshot membership.

## Concurrency and boundaries

Bind a view to source, patient, current head, every patient workflow version and source-asserted relation. Bind cursor to view/endpoint/obligation/page size/offset. An administrative action begins an existing T09 atomic write transaction, compares the full view and expected workflow version, then updates only the selected obligation. No close/resolved state, automatic retry or clinical assessment override exists. A timeout has unknown write outcome: refresh before deciding whether to act again.

Browser generation and per-request tickets reject stale replies across patient/page/history/evidence/action changes, including after digest verification. Switching patients clears visible rows/evidence immediately. Rendering uses textContent, localized control/status copy and safe unknown-value fallback. Original source is preserved separately with its exact language.

Every JSON envelope, including escaping and metadata, remains <=512,000 UTF8 bytes. Summaries exclude full assessments/source; history is paginated. Evidence chunks contain <=48,000 original UTF8 bytes encoded as base64, pinned by snapshot, complete length and SHA-256. Reassemble <=20,000,000 bytes, verify offsets/length/hash/fatal UTF8 before display. This does not raise T08's existing JSON-reader cap or promote wire data into a trusted clinical object. Keep an immutable snapshot byte/membership cache with <=20MB aggregate raw payload. Complete reconstructability is retained; oversized envelopes fail explicitly without truncation.

## Containment and audit

Preview startup only creates a new exclusive synthetic directory, legacy source-bound database and copied research database from a hash-pinned bundled synthetic seed. No supplied database path, uploads, credentials, models or hospital endpoints are accepted. CLI binds127.0.0.1; Host/Origin/content-type checks, no-cache/CSP headers and no CORS reduce accidental exposure. These are containment, not T18/T19 patient/team authorization.

Pure adapter reads do not mutate clinical/storage state. HTTP identifiable reads call an isolated access_recorder using existing LoopStore.record_access, bound exclusively to the synthetic store; importing production clinical_api's global get_store would violate isolation. Writes and access recording share one outer transaction. Audit failure withholds data and rolls back writes. Existing repeat-access deduplication semantics are retained. Original production access recorder and endpoints remain unchanged.

## Verification and consequences

Frozen independent API/reference and UI tests preceded implementation. Adversarial tests caught exact-membership trust, malformed types, and the distinction between per-envelope limits and complete artifact size. Actual browser testing caught empty cursor serialization and wrapping layout stalls. The original-source pane preserves a full long JSON line with contained horizontal scrolling. Fixed synthetic procedure dates must precede their assessment as-of; final fixtures exercise partial and supported milestones without conferring clinical completion.

Existing T09 private read/index/CAS transaction interfaces are deliberately reused inside one isolated adapter to avoid another persistence schema or second engine. This coupling is documented and covered by actual round trips; it is not a new public production store contract. Full history scans and validation/cold evidence cost grow with retained data. Small synthetic benchmarks do not establish hospital scalability or clinical accuracy. No GC, production retention, authenticated provenance, universal report understanding or clinical authorization is provided. T03/T11–T21 and human reviews remain pending. Pause before T11.
