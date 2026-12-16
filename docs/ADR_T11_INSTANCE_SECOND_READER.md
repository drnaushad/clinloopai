# ADR T11: Source-anchored, inactive second-reader instances

Status: implemented for bounded synthetic engineering verification; human clinical/source review pending.

## Decision

Add an explicitly invoked research reader rather than modify the production active reader. Reuse existing transport and T04–T10 contracts; no model/dependency changes or schema migration. The trusted boundary is an in-process source-anchored T05 instance. A model supplies only exact span, action/category and abstention, never identity, biological linkage, deadline or completion.

Deduplicate by stable typed recommendation/coverage/action identity; retain identical words at different offsets. Suppress only proven typed documentary task equivalence, never category/rule membership. Distinct target semantics remain unresolved when biological linkage is unknown. Revisions receive new instances; old workflow cannot transfer automatically.

Use real T07 unresolved-group assessment, T08 graph and immutable snapshot, copied T09 storage and unchanged T10 worklist projection. Generic extraction adapters avoid false breast-profile provenance. All accepted actions remain review_requested. Preliminary flags are data-only and never filed to clinical resources. LoopStore's legacy keys remain default; optional typed IDs isolate research suggestions and preserve full source quotes.

Cache only complete, abstention-free reads under verified full-context/checkpoint identity; recheck checkpoint immediately before a hit returns. Store immutable result payload by content hash and legacy pointer under T09's outer atomic transaction. Expected-head CAS protects both compute/write races and stale callers. No production route/import/activation is added.

## Alternatives and consequences

Porting October category/quote deduplication wholesale would discard newer strict JSON, provenance/checkpoint and context safeguards, and still merge repeated words at different spans. Changing production behavior before independent model/clinical qualification would violate containment. Inventing individual lesion targets from a model phrase would weaken T05–T08 identity safety. Each alternative was rejected.

Conservative action/advice validation may abstain on valid complex clauses; the source stays available for review. This is explicitly bounded research behavior, not completeness or medical accuracy. Legacy production category behavior persists until a separately approved activation/migration. Existing T09 private CAS/read interfaces and T08 internal projection are reused to avoid duplicate persistence or clinical logic; integration tests cover this coupling. Full-history scaling, hospital access controls and real model qualification remain separate tasks. See INSTANCE_SECOND_READER.md and the T11 checkpoint.
