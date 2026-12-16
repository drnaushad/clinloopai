# Phase 1B T12 checkpoint: instance-level scientific evaluation

2 December 2026. **Bounded inactive synthetic engineering acceptance complete. Pause before T13.**

## Simple result

The scorer now checks each task separately. One output cannot earn credit for two reference tasks. Ambiguous relationships receive no unsupported credit. Missing, refused, failed, review-required and unprocessed cases remain visible. A wrong administrative status cannot hide a missed task.

False closure means a matched reference establishes that the task is open but the output claims closed. An unmatched or unverified closure is unsupported, not automatically adjudicated false. They have separate denominators and may overlap. This software does not approve clinical care or establish app/model accuracy.

## Baseline, commits and preservation

- Verified baseline `a9c4659d262cd539ad6062d4017375c1a644cd5d`; isolated workspace `$WORKSPACE/clinloopai-phase1b-t12-20261202`; branch `feature/phase1b-t12-instance-evaluation-20261202`.
- Core commit `8cceeb4e555d64a7447bf42e7447eb282dfa94a9`; reproducible runner/contract implementation `5c63305a5cab31d9656f003a44156cf73056feb1`. Later checkpoint commit is recorded in the external receipt to avoid a self-referential hash.
- Tested source SHA-256 `b6d907152237a0105b8fa19c61b66903e98c1d83c1dddfba1d7ea6ce63c34611`.
- 14 prior workspaces, 8,717 tracked fingerprints and 8,089 T11 evidence artifacts unchanged; all109 existing source files preserved. Legacy rule-level scoring, T04–T11 contracts, R018 safeguards, dependency locks and historical labels unchanged. Existing accuracy documentation receives only an additive versioned section.

## Architecture and definitions

New src/validation/instance_accuracy.py is a pure, opt-in schema-v2 evaluator. scripts/evaluate_instance_accuracy.py reads explicit synthetic schema-v2 packets with the existing512000-byte strict JSON reader, writes exclusive new output, records input/core/runner hashes and never invokes models or clinical stores. Existing review tooling classifies both for pending exact human review.

Candidate identity requires grounded output and exact known rule/source/patient/finding/action/episode/milestone with matching recommendation/rule-version qualifiers. Exact semantic duplicates count extra FP; conflicting claims remain distinct. Exact equality forms complete bipartite K(m,n) components. Only edges forced in every optimum earn TP (K1,1); other possible edges remain explicit ambiguity. A separate brute-force assignment oracle verifies this rule independently.

TP/FP/FN measure verified-instance extraction. Evidence grounding, incorrect linkage, partial/mismatched coverage, false/unsupported closure, workflow and deadline errors have separate counts and denominators. Conditional state/deadline rates show unmatched reference states/deadlines explicitly. Micro pools instances; macro case/rule/language averages report defined/undefined units. No instance TN universe or artificial zero-denominator accuracy is invented.

Declared patient clusters are resampled whole, keeping all their cases; paired arms share exact reference cohorts and cluster draws. Precision/recall/F1 intervals require complete groups,>=2clusters and all draws defined for that metric; otherwise unavailable. Source/group declarations do not authenticate identity, independence or clinical truth. Actual T05/T07 projection rejects serialized/foreign contracts and preserves T11 unresolved target/episode identity and no-closure semantics.

Detailed definitions and denominators: [INSTANCE_ACCURACY_V2.md](../INSTANCE_ACCURACY_V2.md). [ADR](../ADR_T12_INSTANCE_EVALUATION.md). [Runnable synthetic packet](../examples/t12-packet-v2.json). [Historical documentation additive note](../ACCURACY_EVALUATION.md).

## Independent hand verification and raw results

Independent author froze28synthetic cases and10test methods before the scorer existed. Fixture SHA256 `5fae18188e8c1b87c312a1b9ed784411711ebfcbf706335d7819585b16091407`; frozen tests `41bad80df84950474959ecea6f44b8b35b750817c33694b2ca048695d076b219`. Missing-module RED receipt retained. A follow-up oracle, authored without implementation access, exhaustively enumerates29small graphs and independently checks macro/cluster/paired estimands. Frozen labels unchanged.

| Hand challenge quantity | Observed = independently expected |
|---|---:|
| Cases / reference instances / accepted predictions |28 /29 /24 |
| TP /FP /FN |8 /16 /21 |
| Precision /recall /F1 |8/24 /8/29 /16/53 |
| Duplicates /incorrect linkage |1 /8 |
| False closure /unsupported closure |3 /6 |
| Partial coverage /deadline errors /grounding errors |1 /2 /1 |
| Nonaccepted cases /processed cases |6 /23 of28 |

These outputs intentionally contain errors to test the scorer. They are **not model performance** and must not be compared to the different T11 mocked challenge or historical rule-level benchmark as accuracy improvement/regression. All reference obligations remain included. Default fixture patient groups are absent, so official challenge intervals are unavailable; separate hand-declared cluster examples exercise computation without pretending authentic clinical grouping.

Paired rules_only/llm_only/hybrid demonstration uses the identical frozen cohort and predetermined alternating scripted availability. No actual rules/model/hybrid inference ran and no model was tuned to labels. The paired API supports recorded outputs; independently qualified outputs and reference cohorts remain future work.

## Verification and software factory evidence

| Check | Result |
|---|---:|
| New T12 main tests /new subtests |33 /81 |
| Final locked full suite |2,241 main +292 subtests passed |
| Exact Git/Node host complement |112 passed of113 locked skips |
| Combined distinct main cases |2,353 passed |
| Optional unavailable |1 imaging dependency/weights case; no downloads |
| Locked dependency versions |102/102matches |
| Mutations |10/10 detected by assertion failures;0harness errors |
| Historical benchmark |300seeded cases;207train/93holdout;unchanged runner exit0 |
| Human review |3pending;0approved;earlier reviews remain pending |

Repeated focused/mutation runs are excluded from distinct counts;292subtests include81new nested checks and are not added as main cases. Three locked warnings retained. No existing tests were skipped, weakened or relabelled. T12 bridge development corrected only new test setup to use the actual make_case tuple and dataclasses.asdict; frozen independent labels/tests were unchanged.

Independent design review corrected the false/unsupported closure distinction before final freeze. Code review caught omission/null qualifier inconsistency and uncontrolled malformed-enum errors; focused REDs preceded fixes. Current exact source was independently reviewed after correction. No further actionable findings in bounded core, runner and documentation reviews. Cross-model CLI review was not used: prior user delegated that choice; offline independent same-model review, brute-force oracle and mutations were used. Human clinical/statistical review is still pending.

## Bounded scorer timing

Pure scoring on one host, no model/extraction, median of3per scenario. These are descriptive computational observations, not hospital throughput/clinical performance. Missing grouping avoids bootstrap work in this timing workload.

| Instances per side | Distinct ms /forced TP | Dense ambiguous ms /forced TP | Ambiguous edges |
|---:|---:|---:|---:|
|1|0.21 /1|0.20 /1|0|
|8|0.93 /8|1.01 /0|64|
|32|5.85 /32|8.28 /0|1024|
|100|40.70 /100|69.53 /0|10000|
|200|150.26 /200|268.76 /0|40000|

Dense ambiguity output grows O(mn);200×200 produces40000explicit edges and roughly2MB of offline result JSON. No HTTP endpoint/wire-reader limit changed. Current caps do not establish worst-case memory/runtime suitability for hospitals.

## Evidence, limitations and next task

- [Machine receipt]($WORKSPACE/phase1b-t12-20261202-evidence/checkpoint-receipt.json), [verification]($WORKSPACE/phase1b-t12-20261202-evidence/verification-summary.json), [traceability]($WORKSPACE/phase1b-t12-20261202-evidence/requirement-test-traceability.json), [commands]($WORKSPACE/phase1b-t12-20261202-evidence/verification-commands.json), [preservation]($WORKSPACE/phase1b-t12-20261202-evidence/preservation-check.json).
- [Versioned raw paired results]($WORKSPACE/phase1b-t12-20261202-evidence/scientific-results-v2.json), [hand summary]($WORKSPACE/phase1b-t12-20261202-evidence/scientific-summary.json), [clustered example]($WORKSPACE/phase1b-t12-20261202-evidence/clustered-example.json), [benchmark]($WORKSPACE/phase1b-t12-20261202-evidence/scorer-benchmark.json), [documented CLI output]($WORKSPACE/phase1b-t12-20261202-evidence/documented-example-result.json).
- [Freeze]($WORKSPACE/phase1b-t12-20261202-evidence/reference-freeze.json), [oracle]($WORKSPACE/phase1b-t12-20261202-evidence/reference-oracle-summary.json), [mutations]($WORKSPACE/phase1b-t12-20261202-evidence/t12-mutation-summary.json), [core review]($WORKSPACE/phase1b-t12-20261202-evidence/t12-adversarial-final-review.json), [runner review]($WORKSPACE/phase1b-t12-20261202-evidence/runner-artifact-review-receipt.json), [documentation review]($WORKSPACE/phase1b-t12-20261202-evidence/documentation-claim-review-receipt.json).

No engineering blockers remain within the bounded T12 contract. Real extraction/LLM performance, authentic source/target identity, full E03 patient/site/template/temporal independence, independent clinical/statistical adjudication, rare-event interval qualification, model calibration, T03 completeness and T18/T19 hospital authorization remain unestablished. T13 independent reference/versioning/error-ledger work has not been implemented. The original roadmap is updated with T12 only; Checkpoint B/clinical deployment remains pending.

Next **T13**, only after separate approval. No paid calls, downloads, real records, shared migration/restart, push, merge, deployment or clinical activation occurred.
