# S03 checkpoint — 2026-12-04

Bounded inactive engineering verified. Baseline `565707d84ab75fd952315f5fd10be49dbe624a35`; implementation `b2053f142fbbf89762b3cf15faa85c0f6b78a28a`; tested source `4710a87f3984586506b374464a11a10ebf9ef59a1c27a37b1e47cbb21df59d72`. No model or clinical qualification.

Opt-in evidence catalog replaces model-generated offsets with immutable revision-bound source-span IDs and explicit candidate relationships. Source-supported multi-target obligations remain independent; ambiguous, contradictory, invalid or unselected relationships remain visible for review. Original evidence and independent rules are preserved. No production registration, shared-store change, inferred completion or clinical activation.

Verification: **3,234 locked +141 exact host =3,375 main tests**,334 subtests,102/102 locked versions. Independent24 also passed the pinned environment (20overlap main,4additional evidence tests);11/11 targeted mutants killed. One initially masked survivor and its coverage repair remain recorded. Historical benchmark nonprovenance fields unchanged;29 protected workspaces/24,400 fingerprints unchanged. Sole optional torchxrayvision component unavailable.

Fresh evaluation has4cases and5eligible obligations:2fully known,3identity-unresolved. All5retained; unchanged T12/T13 strict diagnostics TP2/FP3/FN3, P/R/F1=.40. This is **source-identity completeness, not clinical accuracy**; unknown identities cannot receive exact credit. Source support and abstention are reported separately; no invented true positives or clinician labels.

Actual MedGemma4B constrained selector:4frozen sequential requests,1valid/3rejected, strict TP0/FP1/FN5, processing1/4. All outputs/failures are preserved. This is not unconstrained LLM-only evaluation. Complete counterbalanced/reproducibility qualification remains S05. S02 historical scores and5unrun Qwen supplementary cases remain unchanged.

Evidence: [architecture](S03_TARGET_INTELLIGENCE.md), [ADR](ADR_S03_TARGET_EVIDENCE_CATALOG.md), [receipt](../qualification/s03/receipt.json), [traceability](../qualification/s03/traceability.json), [scientific summary](../qualification/s03/scientific-summary.json), [reproduction](../qualification/s03/COMMANDS.md), compressed experiment and verification archives with decoded SHA256 pins. Detailed original logs: `$WORKSPACE/phase2-s03-20261204-evidence`.

Pending: independent evaluator/runner additional review was attempted but did not execute due agent usage limit; author review is explicit. Human clinical/bilingual review, external sealed labels, S05 model qualification, all historical institutional/release gates and T19B exclusions remain open. No clinical accuracy or approval claimed. No push/deployment/shared-service changes. **Pause before S04.**
