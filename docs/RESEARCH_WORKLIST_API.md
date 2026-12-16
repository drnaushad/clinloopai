# T10 research worklist API and UI v1

This is an offline synthetic research preview, not the public website. Production services and worklists do not import it. Start only with a **new** output directory:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m src.clinloop_engine.research_preview \
  --port 18767 --output /tmp/clinloop-t10-new-synthetic-preview
```

Open `http://127.0.0.1:18767/research/`. Existing output directories are refused; no existing DB startup or upload interface exists. Restart recovery is tested by reopening the T09 store and recreating the adapter; the CLI intentionally creates a fresh preview instead of accepting arbitrary existing databases. Keep artifacts if needed and stop only this task-owned process. Never register this app with production, expose it externally or use real records.

## Projection and versioning

`ResearchWorklist(store)` consumes an existing source-bound T09 research store. `summary(patient_id, cursor=None, limit=10)` returns all stored instance IDs in deterministic obligation-ID order, including historical-only IDs. It copies the most recently accepted backend assessment per ID without matching or frontend clinical recomputation. `history(patient_id, obligation_id, view_id=..., cursor=None, limit=10)` paginates immutable accepted versions in sequence order. `relations(patient_id, view_id=..., cursor=None, limit=10)` exposes explicit T09 source assertions, never inferred supersession.

View IDs bind exact source/patient/head/all workflow versions/relations. Cursors additionally bind endpoint, obligation, page size and offset. Any conflicting write invalidates continuation/action views. Cursors and hashes are consistency bindings, not authenticated authorization tokens. No clinical timestamps are invented or numerically ordered from opaque source versions.

## HTTP routes

| Method/path | Input | Output schema |
|---|---|---|
| GET /research/v1/patients | None; fixed seed roster only | clinloop.t10.patients.v1 |
| GET /research/v1/worklist | patient_id, optional cursor/limit | clinloop.t10.worklist.v1 |
| GET /research/v1/history | patient_id, obligation_id, view_id, optional cursor/limit | clinloop.t10.history.v1 |
| GET /research/v1/relations | patient_id, view_id, optional cursor/limit | clinloop.t10.relations.v1 |
| GET /research/v1/evidence | patient_id, obligation_id, snapshot_id, optional offset/limit | clinloop.t10.evidence.v1 |
| POST /research/v1/workflow | JSON fields below; matching Origin/application-json | clinloop.t10.workflow.v1 |

All research envelopes deny clinical use/closure. Patient-scoped envelopes carry patient_id, patient_identity and source_namespace. List envelopes include items/total/next_cursor/view_id/head_snapshot_id. Page limits1–100; strict integers, no duplicate/unknown query fields. List response over512000 escaped UTF8 bytes fails413; reduce page size. If a single summary remains too large, it is explicitly unsupported by this bounded summary profile, never truncated. Original snapshot remains intact and versioned evidence retrieval is available with known IDs.

Summary items: obligation_id, rule_id, finding_ids, target_mention_ids, required_action, required_milestone, exact deadline, coverage_status, quality_state, reasons, covered_mentions, missing_mentions, report_revision, assessment as_of, workflow, latest_snapshot_id, history_count, historical_only and historical_context. Historical-only coverage describes the last stored assessment, not current clinical truth. Original evidence carries full omitted details.

Coverage values are supported/partial/unresolved/rejected/conflicting/unsupported. Supported names only the **tracked milestone**, never whole-care completion. Administrative states are new/acknowledged/deferred/needs_review, with version/actor/reason. No close/complete action exists in research; existing production close semantics remain unchanged.

POST exact body: patient_id, obligation_id, view_id, expected_version (nonnegative integer), state, actor (1–128 chars), reason (1–2048 chars). Body <=512000 bytes; duplicate keys, nonfinite numbers and unknown fields refused. One atomic transaction validates view/CAS, performs T09 workflow/audit, records access and returns the new view/workflow.409 means stale; refresh rather than automatically replay. A lost response may have committed: refresh first.

Errors are generic: {error:{code:invalid|stale|oversized|unavailable,message:Research request requires review}} on research handlers;400/409/413/500. Containment403, unsupported method405 and absent routes404 do not expose source data. Framework-native absent-route bodies may differ. No server logs include patient/source values; access history remains in the copied synthetic database with existing audit-chain semantics.

## Exact evidence protocol

Evidence belongs to the exact requested patient, obligation and snapshot; both relational membership and immutable validated snapshot membership are checked. Snapshot bytes are exactly T08 canonical Unicode JSON, not translated, summarized, salvaged or promoted as a clinical object. Envelope fields: obligation_id/snapshot_id/encoding=base64/offset/total_bytes/next_offset/content_sha256/data plus scoped safety fields. offset starts0, is strict nonnegative int less than total; chunk limit1–48000. Each chunk is a slice of original UTF8 bytes, which may split a multibyte character. Decode UTF8 only after complete assembly.

Backend binds exact source/patient/snapshot membership. Client verifies every response <=512000 wire bytes, every decoded chunk<=48000, matching patient/obligation/snapshot, consistent length/hash, contiguous offsets and complete final length; then SHA256 and fatal UTF8. Complete artifacts are separately bounded to20,000,000 bytes (maximum417 default-sized chunks). Unsupported oversized/corrupt/incomplete responses show a localized review error and no partial evidence. No wire limit was raised; T08 external reader remains capped at512000. Hashes are integrity checks, not hospital signatures.

## UI and accessibility

English/Korean UI copy follows existing slate/cyan panels, semantic forms, explicit labels, visible focus, live status and >=44px targets. No model or rule evaluation runs in JavaScript. Language changes preserve exact original source in the labelled section. Opaque IDs remain literal provenance; unknown enums show localized review fallback. Patient switching clears old rows/evidence synchronously. Generations and request tickets also guard pagination/history/writes and digest completion; credentials are omitted, fetch is same-origin/no-store and redirects fail.

Source evidence uses an untruncated, keyboard-focusable preformatted pane with contained horizontal scrolling to avoid wrapping layout stalls on long JSON. Runtime checks cover widths320/390/768/1024/1440 in both languages and720CSSpx effective zoom layout, AX tree, native labels, focus/keyboard, target sizes and zero runtime errors. These checks do **not** constitute a full WCAG conformance audit: axe/pa11y and named screen-reader pairs were unavailable offline. Human accessibility, translation, clinical workflow and source-profile reviews remain pending.

## Evidence and limits

See PHASE1B_T10_CHECKPOINT_20261202.md, pending exact-source review packet, frozen23-family reference, API/transaction/HTTP/Node tests, CDP screenshots, mutation and benchmark receipts. This remains the narrow T06/T07 synthetic breast profile. No real-record authorization, authenticated Epic mappings, independent clinical validation or hospital readiness is claimed. Full-history projection scans, cold snapshot validation and long source navigation need larger qualification. Pause before T11.
