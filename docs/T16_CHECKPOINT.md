# T16 engineering checkpoint — 3 December 2026

Simple language: the research engine can now keep and process every character of a bounded long source, including late recommendations. It preserves the original file/text and records failed chunks. It asks for review when evidence conflicts or target identity is unclear. The public report-review UI has not been enabled for long-document LLM analysis.

Baseline `e67130d06348099bb19cb6d6c0f996b2565f8a50`. Isolated branch `feature/phase1b-t16-long-document-20261203`. Exact implementation/checkpoint commits and tested-source digest are recorded in the verification receipt.

## Root causes and modifications

| Reproduced cause | Repair |
|---|---|
| Existing gateway/T11 refuse inputs beyond6,000 bytes; no complete-source execution path | New `long_document.py` uses T15 envelopes, bounded section-aware plans, exact source coverage, exhaustive processing receipts and whole-original T06/T14 reconciliation. Existing refusal/UI/provider caps remain. |
| A supported recommendation/negation broken across physical lines loses its predicate | Opt-in T16 soft-wrap extraction profile in `breast_extraction.py`; raw quotes/offsets unchanged and old default output/IDs preserved. |
| Valid second-reader results failed on a nonexistent identity accessor | Independent positive-runner RED tests require the actual T05 logical reference; verified local offsets now bind to full-original typed spans/instances. |
| Contradiction check expected performed while actual T14 emits completed | Completed/negated same-target assertions remain visible and require reconciliation. |
| Healthy envelope metadata could hide a known incomplete T05 revision or forged page status | Reject explicit incomplete revisions and recompute T03 page/representation completeness before planning. |
| Forked runner execution from a threaded host raised a Python safety warning; child-local model changes were invisible in parent memory | Spawned workers using the existing locked dependency; readiness/deadline/output/payload bounds, startup cleanup, parent and child checkpoint verification. |
| Per-chunk spawn startup exceeded an unchanged two-second test; identifier checks occurred after callbacks | Reuse one owned worker per document only, destroy on timeout/completion, and reject identifier-marked whole sources before callback/cache access. |
| T15 failed-worker detail could echo arbitrary string/object/list data | Constant generic422; independent probes and mutation verify no reflected worker detail. |

The API exposes authenticated local planning only. Identity-bound processing remains the offline research API; unassigned gateway originals cannot become invented patient/episode mappings. No production calls, model downloads, shared migrations or clinical activation occurred.

## Evidence and reproducibility

Evidence root: `$WORKSPACE/phase1b-t16-20261203-evidence`.

- Independent reference freeze, supplemental positive-runner/revision/gateway freezes and RED logs precede their repairs. Original six-case labels remain unchanged.
- `t16-independent-session-final-review.json`, `t16-independent-session-mutation-results.json`: exact-source adversarial review, repaired findings, old-default output preservation and six disposable assertion-killed mutations; tool errors receive no credit.
- `scientific-summary.json`, projection packets/manifests/prediction commitments/error ledgers: actual baseline/candidate deterministic extraction through T12/T13. Ten development cases, one patient cluster; no model inference or clinical accuracy claim.
- `bounded-workload-measurements.json`: English/Korean/near-limit workloads at3,000/5,000-byte chunk budgets, exact coverage, descriptive latency, Python peak memory and conservative token estimates. The initial oversized workload was refused; its failed attempt is retained separately.
- Full locked suite, exact host complement, historical benchmark, traceability, hashes, preservation and pending exact-source human-review records are bound in the final acceptance receipt.

Reproduce from this checkout using the evidence `offline_verify.py`, `host_verify.py`, `offline_benchmark.py`, `t16_evaluate.py` and `t16_measure.py`. The offline image digest, local wheel paths and exact commands are saved in verification logs/receipts. No network package retrieval is required.

## Scientific interpretation and pending reviews

Action-fact TP/FP/FN6/4/4→10/0/0; strict documentary-obligation3/2/4→5/2/2 on the declared synthetic development cohort. The two unresolved target cases remain uncredited; care closure was not evaluated. Wider medical accuracy, patient benefit and hospital readiness are not established. All LLM/tokenizer configurations remain unqualified and disabled for long-document inference; mocked runner tests do not qualify a model.

Qualified bilingual clinical/document, privacy/security, model/tokenizer and institutional reviews remain pending, along with independent external validation and T18/T19 authorization. Engineering acceptance does not grant clinical approval. Pause before T17.

Final verification: 2,597 locked-container tests plus116 exact host-complement tests =2,713 passing tests,334 passing subtests,one optional unavailable imaging dependency. Three pre-existing deprecation warnings remain. Six final independent safety mutants were assertion-killed;54 focused independent/relevant tests passed. Eighteen protected workspaces,11,733 fingerprints,8,079 previous evidence files and259 baseline test/fixture files remain unchanged.
