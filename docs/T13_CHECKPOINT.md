# T13 checkpoint — 3 December 2026

T13 bounded synthetic engineering is complete. In simple terms: the offline evaluator now refuses changed, leaking, incomplete or unresolved reference packets before reporting scores, preserves every eligible miss, and binds error/change records to original source text. This does not establish that a medical label is correct or that the app is ready for patient care.

Verified baseline: `27c650feea8097c40c88bd334a3b0664fbafa74e`. Implementation: `8bc27fa3596d462b184859733bdc26a59532aa36`. Isolated branch: `feature/phase1b-t13-reference-integrity-20261203`. Tested-source SHA-256: `13210e00fcec0c8eb28ba6239d7c4a3de79aab928a21696c50e79754f3d6163a`.

## Delivered contracts and evidence

[Reference and annotation/adjudication contract](REFERENCE_INTEGRITY.md), including ADR and ledger semantics. [Paired protocol, ablations, SAP and external clinical-benefit framework](T13_SCIENTIFIC_PROTOCOL.md). Source: `src/validation/reference_integrity.py`; offline staged runner: `scripts/reference_study.py`. Both require exact-source clinical review. `scripts/clinical_review_packet.py` only adds their review classification. No production path imports these modules. Legacy CJS and T12 scoring remain unchanged.

The independently authored fixture and acceptance tests were hashed before implementation. Eight exposed synthetic cases cover EN/KO, negative, ambiguous, incomplete, multi-target and longitudinal sources; seven development cases contain eight eligible reference obligations. A simulated evaluation partition tests isolation only, not genuine sealing. Two declared synthetic reviewers and one synthetic adjudicator are never represented as clinicians.

Actual final staged CLI round trip, deterministic replay and ledger-chain checks are retained in [raw results](../../phase1b-t13-20261203-evidence/staged-final/raw-evaluation.json) and [summary](../../phase1b-t13-20261203-evidence/staged-final/scientific-summary.json). Intentionally flawed mocked baseline: TP7/FP1/FN1; candidate: TP4/FP3/FN4. Twenty source-bound events preserve all misses/FPs and five between-arm changes. These values demonstrate scorer behavior, not rules, LLM or hybrid medical accuracy. No model ran. Every event's causal/clinical disposition remains pending.

## Independent findings and repairs

| Reproduced engineering defect | Root cause and bounded repair | Regression evidence |
|---|---|---|
| Manifest schema `true` accepted as integer `1` | Python value equality conflated JSON types; canonical commitment comparison binds exact types in `evaluate_reference` | adversarial manifest type tests |
| Malformed prediction items raised uncontrolled exceptions | `.get` ran before validating items; `_runs` now invokes existing typed T12 item validation first | malformed item adversarial cases |
| Lone surrogate escaped generic rejection | UTF-8 length encoding preceded checked encoding; `_bytes` now rejects first | invalid Unicode case |
| KO case metadata accepted over EN source documents | Case-language metadata lacked source-language consistency gate; `_validate` requires explicit source-derived declaration consistency | contradictory language case |
| Prepared 511,000-byte packet could not reload | Pretty serialization inflated it to 517,475 bytes; compact bounded UTF-8 serialization and pre-write validation retain the existing 512,000-byte reader | independent RED runner test plus exact 512000/512001-byte probes |

Sixteen independent T12 counterexample tests found no confirmed scorer defect. They challenge ambiguity, multiplicity, missing cases, duplicates, namespace/linkage, deadline normalization, closure denominators and undefined/paired cluster intervals. Existing T12 module and all frozen historical labels remain byte-identical. Do not equate false closure with unsupported closure or interpret zero observed events as a safety bound.

## Verification and preservation

48 new main tests; final locked suite 2,287 main passed, 115 skipped, 334 subtests passed; exact host complement 114 passed. Combined 2,401 distinct main tests; zero failures/errors. One optional torchxrayvision/weights test remains unavailable, excluded from capability claims, with no downloads. All 102 locked dependency versions match. Historical seeded 300-case benchmark (207 train/93 holdout) passed unchanged and is not instance-level clinical validation.

Ten isolated retained safety mutations were killed by assertion failures, zero test errors. Independent adversarial exact-source review has no remaining bounded engineering blockers. The final documentation clarification merely states processing status appears on miss/abstention events; its exact hash/delta is retained separately. No paid cross-model review was used; independent fresh-context engineering review plus mutations were used offline. Human review remains distinct and pending.

Fifteen protected workspaces, 9,452 fingerprints and 8,116 prior T12 evidence artifacts remain intact. All 110 baseline source files and 233 baseline test/fixture files are unchanged; dependency locks and legacy scorers unchanged. Only additive reference source/runner/tests/docs and review/research-status metadata changed. Original roadmap retains earlier checkpoint text; only the T13 acceptance section is marked complete plus a new checkpoint heading.

Evidence directory: [verification receipt](../../phase1b-t13-20261203-evidence/checkpoint-receipt.json), [test summary](../../phase1b-t13-20261203-evidence/verification-summary.json), [preservation](../../phase1b-t13-20261203-evidence/preservation-check.json), [traceability](../../phase1b-t13-20261203-evidence/traceability.json), [mutation receipt](../../phase1b-t13-20261203-evidence/t13-mutation-summary.json), [final adversarial review](../../phase1b-t13-20261203-evidence/t13-adversarial-final-review.md), [reproducible commands](../../phase1b-t13-20261203-evidence/verification-commands.json). Detailed logs, frozen RED evidence, source hashes and exact host test inventory remain there. Evidence links assume the preserved sibling workspace layout; copies require carrying that directory.

## Remaining limits and stop point

Three exact-source human file reviews are pending, two clinician-required, zero approvals. Earlier reviews remain pending. Reviewer identities/qualifications, true independence, semantic/temporal leakage assessment, clinical reference truth, genuinely unseen held-out cohorts, actual inference, statistical approval, hospital privacy/security/regulatory and study authorization remain external requirements. Checksums bind declarations, not their truth or chronology. Site/template checks apply only to declared axes; real external claims need independently audited metadata. All current cases are exposed synthetic fixtures.

T03 completeness, T14–T21, patient/care-team authorization and clinical validation remain incomplete. No clinical approval or patient-benefit claim. No real data, credentials, paid calls, downloads, push, merge, deployment, shared migration or service restart. Pause before **T14 — Align Korean and English procedure/assertion mapping**; separate authorization required.
