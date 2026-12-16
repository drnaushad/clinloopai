# Phase 1B T10 checkpoint: instance-aware research API/UI

2 December 2026, Asia/Seoul. **Bounded inactive engineering acceptance complete. Pause before T11.**

## Simple-language result

Each stored obligation appears separately, even when two tasks use the same rule or a newer report no longer includes an older ID. Historical tasks remain visible with an identity-uncertainty warning. Coverage comes from the saved backend assessment. Acknowledging or deferring a task never completes clinical care or changes coverage.

The isolated preview supports English/Korean, paginated worklists/history and exact original evidence on demand. It is synthetic research software, disconnected from production routes, worklists and stores. Hospital readiness and clinical accuracy are not established.

## Exact baseline and commits

- Verified baseline `2f1f19e74d4eae2b4dc4cf3c444675f4b117f3da`; isolated branch `feature/phase1b-t10-research-worklist-20261202`, workspace `$WORKSPACE/clinloopai-phase1b-t10-20261202`.
- Implementation checkpoint `8c2d360d8ec8c10035b2c51197370a4b8684dbb3`. Local implementation commits:
  - `b45870bb218ba82aeb01c5d42572238b55c3ec18 feat(research): project all persisted obligation instances with versioned evidence`
  - `d9b57a53206e279af9fe476d66aa4a7e2a4940d2 feat(research): add isolated bilingual instance worklist interface`
  - `8c2d360d8ec8c10035b2c51197370a4b8684dbb3 feat(research): wire synthetic-only preview with audited atomic actions`
- Tested source SHA256 `b0428f614f5697e99c35e00abdb82ee2c8df3458e816ca028192924bc64064ec` includes research HTML/JS/CSS/seed, source, tests and safety scripts. Final documentation commit is recorded externally in [checkpoint-receipt.json]($WORKSPACE/phase1b-t10-20261202-evidence/checkpoint-receipt.json).
- Twelve protected workspaces,7,288 tracked fingerprints (including6,602 historical),128 indexed T09 evidence artifacts and106 baseline source files remain unchanged. Dependency locks, browser engine manifest and active R018/T04–T09 safeguards preserved.

## Architecture and clinical semantics

`research_worklist.py` projects T09 indexes and immutable assessments, without extraction or matching on reads. The unchanged actual T06→T05→T07→T08→T09 pipeline creates the accepted synthetic data. Summary rows preserve obligation IDs, finding/target membership, action/milestone, original deadline, quality, assessment status/reasons, workflow version, source and revision context. Original evidence carries complete omitted details.

Enumerate **all** persisted obligation IDs. Select the last accepted stored assessment for each ID and explicitly label absence from current head as historical identity unresolved. Do not infer biological equivalence, supersession, retirement, current truth or completion. T09 source-asserted relations remain accessible through paginated API, without granting state transfer. C09 correction/reassessment history preserves prior witnesses. M04 whole-report revisions create new T05 IDs; old states remain on old IDs, new IDs start new. No rule-level deduplication or frontend clinical engine exists.

The view hash binds source, patient, head, all patient workflow versions and source assertions. Page cursors bind view/endpoint/obligation/page size/offset. One existing T09 atomic transaction validates full view and per-instance expected_version, then performs administrative state/audit and HTTP access recording. Concurrent writes using one view produce one winner. A failed outer transaction or access recording cannot leave a partial state change. No automatic write retry occurs; a lost response requires refresh before deciding whether to act again.

`research_preview.py` exclusively creates new synthetic source-bound/copied databases from a fixed hash-pinned seed, with no existing DB input or upload path. CLI binds127.0.0.1; Host/Origin/content-type/CSP/no-cache checks apply. Pure adapter reads are nonmutating; HTTP uses an isolated access_recorder bound to the copied store through existing LoopStore.record_access. Importing production clinical_api's global store would violate isolation. This adaptation preserves read-audit intent and existing deduplication semantics. It is **not** T18/T19 patient/team authorization.

## Wire/evidence and UI

Every JSON envelope remains <=512,000 escaped UTF8 bytes. Summaries/history are paginated; no source truncation or raised T08 reader limit. Evidence is the exact canonical T08 snapshot, requested by patient/obligation/snapshot and validated against both index and immutable membership. Base64 chunks contain <=48,000 original bytes. Browser assembles <=20MB, validates contiguous offsets, complete length/hash and UTF8 before display. Chunking may split multibyte characters; decoding occurs after full assembly. Original English/Korean text remains unchanged in its labelled source pane.

Generation/request tickets reject stale patient/page/history/evidence/action replies, including digest completion. Patient selection immediately removes old rows/evidence. Known UI enum/status/milestone copy is localized; unknown values use a localized review fallback. IDs stay literal provenance. textContent rendering avoids source HTML interpretation. Compact controls follow existing conventions; source JSON remains complete in a focusable horizontally scrolling pane.

## Frozen acceptance, review and root-cause fixes

Independent23-family reference and initial missing-module RED preceded implementation. A q-patient fixture setup correction was recorded before implementation, preserving its first receipt. Frozen reference SHA256 `38b9b582d98620136a828c93370ef7a4a13d9cbc15d7d7cd6999ade69727ab34`; independent tests SHA256 `fbcbb7e3e24f270622072580c1654a0bd69cd8b7b247fbc5e4c8b35b3365c69f`. No prior source/reference expectation was weakened.

Independent adversarial RED tests exposed trusting an index's membership without checking immutable snapshot membership (including warm cache), and malformed JSON types escaping controlled errors. Exact immutable membership sets and typed boundary validation fixed both. HTTP audit failure initially surfaced as400 instead of500; a generic unavailable error and transaction rollback regression fixed that boundary.

Independent UI review found that an initial implementation incorrectly applied512000 to the entire reconstructed artifact. Two focused Node regressions failed before correction to separate20MB assembly and512000 per-envelope bounds. The existing malformed-length test stayed unchanged. Actual browser tests found empty first-page cursor serialization and long-line wrapping layout stalls; omit empty cursors and use contained raw-source scrolling, preserving full text.

The final preview fixture check found B/C as_of2026-11-05 preceded a2026-11-10 procedure: unchanged T07 correctly rejected future evidence. A new RED test required actual partial/supported previews, then only those two fixed assessment dates changed to original independent AS_OF2026-12-02 plus the pinned seed checksum. No clinical code changed. Reconstructing the previous checksum constant reproduces the exact independently reviewed backend hash; reverting only the two dates reproduces the previous seed hash. This mechanical delta was verified by the primary engineer, not falsely claimed as a new independent clinical review. The earlier passing full run/screenshots are retained. Final full acceptance and browser artifacts use the corrected fixture.

Independent review covers projection, HTTP, UI, source binding and final CSS layout. Exact-source human review remains pending:5 entries,3 clinician-required,0 approvals. No runtime clinical signoff created. Offline same-model independent review and mutations were used under the user's delegated choice; no external/paid calls occurred.

## Final acceptance

| Check | Result |
|---|---:|
| New T10 Python main cases |68 passed |
| Additional Node cases inside one Python wrapper |18 passed |
| Locked full suite |2,144 main +211 subtests passed |
| Locked skips |109;108 exact Git/Node cases passed on host |
| Combined distinct main cases |2,252 passed |
| Optional unavailable |One imaging dependency/weights case; no downloads |
| Locked dependency versions |102 matches;0 mismatches |
| Mutations |10/10 detected; assertion failures, no harness errors |
| Historical benchmark |300 seeded cases;207 train/93 holdout; exit0 |
| Protected sources/workspaces |106 existing source files;12 workspaces;7,288 fingerprints unchanged |

Three locked-suite warnings remain logged. Counts exclude repeated focused/review/mutation runs; Node18 is reported separately, not added to Python main counts. XML aggregate totals include211 subtests. [Verification summary]($WORKSPACE/phase1b-t10-20261202-evidence/verification-summary.json) reconciles exact skip IDs and counts. The legacy benchmark is synthetic regression evidence, not instance-level clinical accuracy.

## Browser/runtime evidence and bounded performance

Final loopback preview18767:10 language/viewport combinations at320/390/768/1024/1440 widths, no body overflow or runtime errors, native labels/nonempty controls,>=44px targets, visible keyboard focus, AX tree and720CSSpx effective zoom layout. Seven screenshots retained. EnglishA/KoreanC/largeB source bytes match independently reconstructed backend chunks and SHA across both UI languages. A real admin write changed only administrative state/version; patient switching cleared the DOM synchronously.

Large B evidence: **947,888 UTF8 bytes in20 chunks**, actual partial coverage; Korean C actual supported sampling milestone. Largest measured API JSON body: 64,699 bytes. Compact worklist fetch+render:120.5ms; large evidence fetch/hash/DOM render:347.8ms. These are bounded single-host observations, not production guarantees; the final browser and locked-suite runs overlapped and may contend for resources.

Adapter benchmark:4 sizes×3 independent runs,3 immutable snapshots each, page limit2. Times below are milliseconds, median of3 run observations; wire size includes escaping/envelope. Complete evidence timing includes cold validation and cached subsequent chunking. Network/render timing is measured separately above. All pagination/reconstruction/restart assertions passed.

| Tasks | Snapshot bytes | Page bytes | Summary ms | Cold chunk ms | Warm chunk ms | Full evidence ms | Action ms | Restart+summary ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 177201 | 2006 | 0.341 | 16.67 | 0.165 | 17.7 | 1.02 | 51.937 |
| 2 | 395117 | 3486 | 0.78 | 33.595 | 0.161 | 36.001 | 0.943 | 106.014 |
| 4 | 975819 | 3848 | 2.314 | 71.56 | 0.158 | 77.552 | 1.178 | 225.283 |
| 8 | 2716703 | 3848 | 7.312 | 175.178 | 0.162 | 192.39 | 1.086 | 538.513 |

At8 tasks, the snapshot is~2.72MB while a2-row page is3,848 bytes. Max benchmark wire body64,692 bytes. Full-history scans/restart integrity and cold validation still grow with history; no hospital capacity or memory profiling claim is made. Raw cached snapshot payload is bounded20MB; total Python/browser memory includes object/metadata overhead.

## Deliverables and pending work

New code: research_worklist.py, research_preview.py, research/index.html/worklist.js/worklist.css, hash-pinned synthetic seed. Safety scripts now include research assets in exact-source digest and classify new backend/JS for clinical review. New frozen/reference/transaction/HTTP/Node/source-binding tests; generated safety status still denies clinical use. Exact changed paths/hashes are in the external inventory.

- [ADR]($WORKSPACE/clinloopai-phase1b-t10-20261202/docs/ADR_T10_RESEARCH_WORKLIST.md), [API/preview contract]($WORKSPACE/clinloopai-phase1b-t10-20261202/docs/RESEARCH_WORKLIST_API.md), [machine API contract]($WORKSPACE/clinloopai-phase1b-t10-20261202/docs/examples/t10-api-contract.json).
- [Checkpoint receipt]($WORKSPACE/phase1b-t10-20261202-evidence/checkpoint-receipt.json), [traceability]($WORKSPACE/phase1b-t10-20261202-evidence/requirement-test-traceability.json), [test inventory]($WORKSPACE/phase1b-t10-20261202-evidence/test-inventory.json), [commands]($WORKSPACE/phase1b-t10-20261202-evidence/verification-commands.json).
- [Adversarial source review]($WORKSPACE/phase1b-t10-20261202-evidence/t10-adversarial-final-review-receipt.json), [CSS addendum]($WORKSPACE/phase1b-t10-20261202-evidence/t10-adversarial-css-final-addendum.json), [final fixture delta]($WORKSPACE/phase1b-t10-20261202-evidence/final-fixture-delta-review.json), [mutations]($WORKSPACE/phase1b-t10-20261202-evidence/mutation-summary.json).
- [Browser runtime]($WORKSPACE/phase1b-t10-20261202-evidence/ui-browser-results.json), [English desktop screenshot]($WORKSPACE/phase1b-t10-20261202-evidence/ui-en-1440.png), [Korean mobile screenshot]($WORKSPACE/phase1b-t10-20261202-evidence/ui-ko-390.png), [large original source]($WORKSPACE/phase1b-t10-20261202-evidence/ui-original-source-large.png), [API benchmark]($WORKSPACE/phase1b-t10-20261202-evidence/api-benchmark.json).
- [Preservation]($WORKSPACE/phase1b-t10-20261202-evidence/preservation-check.json), [changed-file hashes]($WORKSPACE/phase1b-t10-20261202-evidence/changed-file-inventory.json), [synthetic DB hashes]($WORKSPACE/phase1b-t10-20261202-evidence/synthetic-database-manifest.json), [evidence index]($WORKSPACE/phase1b-t10-20261202-evidence/evidence-sha256.json), [pending human review]($WORKSPACE/clinloopai-phase1b-t10-20261202/docs/reviews/phase1b-t10-20261202.json).

No unresolved blocker remains against bounded synthetic T10 engineering criteria. Independent clinical/source-profile/database/translation/accessibility/site reviews remain pending. axe/pa11y and named screen-reader pairs were unavailable offline: native/AX checks are not a full WCAG conformance certification. Source assertions are not authenticated hospital claims; internal checksums are not anti-rewrite signatures. No true patient/care-team authorization, universal report extraction, report completeness/OCR qualification, clinical accuracy or hospital readiness is claimed. T09 Python3.11/3.12/SQLite.serialize qualification limits remain. Headless loopback HTTP is not production hosting. Histories/relations require explicit UI/API navigation; relation assertions are available through API, not a separate adjudication UI. Large original JSON is complete but needs further clinical usability testing.

**Pause before T11.** Next separately approved task: second-reader multiplicity end to end. T03, T12/T17–T21 and Checkpoint B human/clinical gates remain pending. No push, merge, deployment, shared migration/restart, real records, credentials, downloads or paid calls occurred. Only task-owned synthetic previews were started/stopped for verification.
