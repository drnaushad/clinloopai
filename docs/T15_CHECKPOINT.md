# T03 → T15 engineering checkpoint — 3 December 2026

Simple language: original files and each extracted text view remain separate. The app checks hashes before returning the original, shows native/OCR disagreements, and blocks incomplete or conflicting inputs. A readable preview does not prove the report is complete. This work uses synthetic records only and does not authorize patient-care use.

Baseline `c0ace097151eb4211f1036b70dfdd815f304acef`. T03 implementation/accepted checkpoint `485e2bdd3389748f975a7be44a6cdc46d7a589d9`. T15 implementation `bc865cb559aa71d11db5848dad320dec8cf1b99f`. Exact tested-source digest `a1ce0dacbc3f40a2bd6bcc3f7fe11defd9855ecf4a2f045e828243263b9febaa` is bound in the final machine-readable receipt. Branch `feature/phase1b-t03-t15-document-evidence-20261203`.

## Actionable root causes and repairs

| Cause | Repair |
|---|---|
| OCR replaced selectable native findings | T03 `document_sources.py`, `document_reader.py`, `research_file_import.py` preserve both exact views; missing-page declarations/conflicts block filing/model entry. |
| Gateway discarded original bytes after extraction | T15 `source_envelope.py` and gateway retain immutable content-addressed originals in bounded synthetic-only process memory; on-demand exact chunk retrieval. |
| Text provenance lacked original/page/version linkage | Envelope units, independent representation IDs, exact Unicode spans, explicit derived lineage and recoverable parent manifests. |
| Research graph could not reference binary provenance | `document_provenance.py` read-only overlay binds actual T05 evidence to existing validated T08 revision/source/patient; no clinical graph change. |
| UI displayed one selected text as the source | Separate literal native/OCR views, discrepancy and unknown completeness notices, verified original retrieval, stale-read rejection; legacy/unversioned and edited-source completeness blocked. |
| Malformed method/kind could throw TypeError | Independent counterexamples require string validation before set membership and generic refusal. |

Scientific interpretation: these tests measure representation fidelity, provenance integrity and containment, not clinical sensitivity/specificity. Exact reconstruction compares stored artifacts with input bytes; it does not claim OCR character or medical interpretation accuracy. Mocked bilingual references and actual installed extraction measurements are reported separately. No held-out clinical labels were tuned or human approvals fabricated.

## Final bounded verification

2,641 distinct main tests passed (2,525 locked-container tests plus the exact 116-test host complement), with 334 subtests passed. The only remaining skip is the pre-existing optional torchxrayvision/weights case; no download was attempted. All 102 applicable locked dependency versions match. T15 adds 94 main tests, including two Node wrappers exercising 15 individual UI/reader cases. T03 adds 59 main tests.

All six independently designed core/graph mutations and three gateway/UI mutations were assertion-detected on the final source; zero execution errors receive credit. The historical seeded 300-case / 207-train / 93-holdout benchmark passes with unchanged definitions and references. Actual generated-file measurements reconstruct original/artifact bytes with zero loss or addition; this is not OCR accuracy. Six isolated Chrome fixture/language cases and twelve desktop/mobile screenshots pass with no runtime exceptions.

Seventeen earlier workspaces, 10,954 tracked fingerprints and 8,442 T14 evidence files are preserved. One existing TIFF assertion was expanded for the additive metadata without changing its original four required fields; all other existing test/fixture bytes remain unchanged.

Independent core review found malformed type and confidence issues; both were repaired against frozen tests. The final confidence delta and gateway/UI source were reviewed by the root engineer. Additional independent exact-source gateway review could not finish because the reviewer reached its usage limit; this remains visible in the review receipt. Human clinical/privacy review remains pending.

## Evidence and requirements

Evidence root: `$WORKSPACE/phase1b-t03-t15-20261203-evidence`.

- `t03-acceptance-receipt.json` and immutable `t03-acceptance/`: T03 gate, full locked suite/host complement, historical benchmark, actual extraction and six assertion-killed mutations.
- `t15-reference-freeze.json`, `t15-graph-adversarial-freeze.json`, gateway freeze: independently frozen synthetic cases and RED evidence.
- `t15-actual-measurements.json`: actual generated native/scanned/mixed PDF parsing and OCR, complete original/artifact reconstruction, storage and descriptive latency.
- `t15-browser-results.json`, screenshots/accessibility tree: isolated Chrome runtime, EN/KO and desktop/mobile. Gateway transport mocked using actual-parser fixtures; no provider inference.
- Final acceptance receipt, traceability, exact-source review, mutation, full locked suite, exact host complement, historical benchmark and preservation records identify authoritative results and hashes.

L03 is supported by separate native/OCR/page evidence and conflict/missing-page refusal. L04 is bounded by original wire/resource caps and unchanged 6,000-byte model limit, not long-report inference. L05 retains originals, chronology by explicit version lineage, and existing meaningful formatting/non-text refusals; supplied translations are distinct derived views. See ADR for API and retention details.

Pending: independent qualified document/OCR, bilingual clinical, privacy/security and institutional review; actual Korean OCR qualification; authentic source completeness, hospital source mapping and T18/T19 patient/team authorization. No clinical validation, hospital approval, external model inference or production activation is claimed. Pause before T16.
