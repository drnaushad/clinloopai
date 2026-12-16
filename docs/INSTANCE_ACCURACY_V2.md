# T12 schema-v2 instance evaluation

Inactive, synthetic-only engineering implementation. Clinical accuracy and hospital readiness are not established. Baseline `a9c4659d262cd539ad6062d4017375c1a644cd5d`. Pause before T13.

## Simple explanation

If two distinct masses need follow-up, one output cannot earn credit for both. An output with an unknown target or episode earns no verified instance credit. Duplicate output is counted as extra output. When several equally valid assignments exist, the evaluator shows the ambiguity instead of choosing the most flattering answer.

Every independently enumerated reference task remains in the denominator, including failed, refused, unavailable, review-required and unprocessed cases. Missing prediction entries become unrun; missing references or duplicate case/instance IDs stop scoring. A missed task cannot be cancelled by a correct workflow status.

## Scope and trusted boundary

`src/validation/instance_accuracy.py` is a new opt-in, pure evaluator. No models, endpoints, stores, production workflows or clinical decisions are called. Legacy `accuracy_harness.py`, dataset evaluation, historical report-rule/timeline scoring and all pre-existing reference labels remain unchanged. Rule-presence and instance metrics have different units and must not be presented as equivalent improvements.

Reference cases and prediction maps are independently provided, normalized evaluation packets. Required instance fields are id, rule, source, patient, finding, action, episode, milestone, grounded, coverage, closed, deadline and workflow. Identity strings must represent externally verified source/patient/finding/episode relationships. Null identities remain eligible but cannot form a match. Identifier equality and a grounded declaration are not authentication or proof of clinical truth. A finding key is a source/revision-scoped anchor, never an unverified biological mapping.

Optional recommendation and rule_version qualifiers must agree, including absence; one-sided omission cannot downgrade a declared qualifier. Omitted and null qualifiers normalize identically. Hand-computable packets may omit both; actual T05 projection always retains recommendation/revision-bearing identity and rule version. IDs are unique within each case and side. The sampling unit is (case, reference instance); repeated longitudinal assessments are not independent patients.

`from_obligation` accepts actual T05 ObligationInstance and optional matching T07 CoverageAssessment objects. Foreign/serialized contracts cannot override them. Source/patient, original recommendation ID, rule version, deadline, action and milestone are retained. Default verified_links=False leaves target/episode unknown. Even explicit synthetic verification cannot invent unknown T11 target groups or episode bindings. All-explicit coverage and source-asserted single episode references can be projected only with that separate declaration. Research closure is always false. Source assertions and evaluation declarations still require external adjudication; this is not another clinical matcher.

## Matching and graph proof

Candidates require grounded prediction and exact, non-null rule/source/patient/finding/action/episode/milestone equality plus qualifier agreement. Coverage, closure, deadline and workflow are outcomes, not rewards for changing identity. No fuzzy, category-only or rule-only clinical equivalence is inferred.

Only proven exact semantic duplicate predictions are collapsed to one graph vertex: every normalized field except output ID must agree and the identity must be complete. Extras still count FP and duplicates. Unknown identities do not prove equivalence. Contradictory closure/grounding/deadline/workflow outputs remain separate, so arbitrary output order cannot select a favourable claim.

Exact equivalence makes disjoint complete bipartite components K(m,n). Their maximum matching cardinality is min(m,n), every edge is possible in an optimum, and only K(1,1) has an edge present in every optimum. Only those forced edges earn TP. Other possible edges are exposed as ambiguous; their predictions remain FP and references FN. A completeness guard rejects reuse of this proof for future fuzzy graph edges. The independent oracle enumerates every assignment for29 bounded graphs rather than using the implementation's graph algorithm.

## Metric definitions and denominators

| Quantity | Definition and unit |
|---|---|
| TP | Forced verified reference/prediction pairs |
| FP | All accepted prediction instances minus TP; includes duplicate extras and ambiguous outputs |
| FN | All eligible reference instances minus TP, including abstention/unrun |
| Precision | TP/(TP+FP); null when no accepted predictions |
| Recall | TP/(TP+FN); null when no reference instances |
| F1 | 2TP/(2TP+FP+FN); null for zero total denominator |
| Duplicates | Extra exact semantic outputs with complete known identity; conflicting outputs excluded |
| Incorrect linkage | Known, grounded, unmatched, nonduplicate prediction with reference instances present, no exact candidate and no ambiguous edge; a conservative composite diagnostic, not a causal attribution to one field |
| Grounding errors | Accepted outputs with grounded=false; denominator all accepted predictions |
| Partial coverage | Accepted outputs reporting partial; reference_partial_coverage is separately enumerated |
| Coverage/workflow errors | State disagreement on forced pairs, with matched denominator and unassessed reference states reported separately |
| False closure | Awarded pair whose prediction claims closed and adjudicated reference is not closed; distinct all-nonclosed-reference and matched-nonclosed-reference rates |
| Unsupported closure | Any closed proposal lacking an awarded match, grounded evidence, supported predicted coverage or supported reference coverage; denominator all closure claims, including nonaccepted proposals |
| Deadline errors | Different aware UTC instants, missing due date or invented due date on forced pairs; denominator matched pairs with either due date. All reference deadlines and unassessed reference deadlines also reported |
| Abstention | Eligible cases whose status is not accepted, including missing prediction entries |
| Processing coverage | (accepted+review_required)/all eligible cases; accepted-only rate also separate |

False and unsupported closure can overlap (an open reference with partial evidence can be both). They are not disjoint patient counts and must not be summed as such. An unmatched claim is unsupported, not an adjudicated false closure. No true-negative instance universe is defined, so instance specificity/accuracy are not invented.

The primary extraction estimand is verified-instance detection, requiring grounding and complete identity; it is not a separate estimate of unverified textual mention recall. Evidence-grounding counts, coverage matching, clinical closure, deadlines and administrative workflow errors are reported separately and never cancel detection FN/FP. State error rates are conditional on matched pairs; unassessed states/deadlines expose the remaining all-eligible denominator instead of treating unprocessed care as correct.

Micro metrics pool instance counts. Macro case/rule/language metrics average defined unit values only, explicitly reporting defined, undefined and total units. Per-rule groups use the identical eligible case frame; language is declared en/ko/mixed/unspecified and is never guessed. Missing identity fields cannot be repaired using evaluation labels.

## Uncertainty and paired comparison

Intervals resample whole declared patient clusters, retaining every case within a selected cluster. Source/patient assignments cannot contradict declared patient groups. Missing grouping or fewer than two clusters yields unavailable intervals; case IDs are never substituted. Percentile95% intervals are computed for micro precision/recall/F1 only, using explicit seed and replicate count. Every draw must have a defined denominator for that estimand; otherwise that interval is unavailable with defined/undefined draw counts. No interval is supplied for rare closure events or macro means in this task.

`paired_compare` scores arms against identical reference packets and eligible IDs. Comparisons are B minus A, with identical whole-cluster draws across arms. Undefined point/draw differences remain unavailable. Modes mocked, recorded_inference and rules_only are caller declarations; the evaluator itself never runs inference or authenticates checkpoints. The recorded_inference label is not a qualification claim.

Declared groups do not establish patient, site, template-family or temporal independence. T12 refuses missing references, duplicate cases and contradictory patient grouping, but does not implement the T13 independent-reference/error-ledger program or validate development/site/template leakage. Full E03 independence remains externally unestablished. Synthetic bootstrap checks are mathematical bookkeeping tests, not validated population uncertainty or generalization.

## Reproduction and bounds

Python API: evaluate(reference_cases,predictions,eligible_case_ids=...,reference_scope=...,mode='mocked',reps=200,seed=42). Empty explicit reference lists are valid negative cases; an empty cohort produces unavailable zero-denominator metrics. Each side is bounded to200instances per case, at most5000cases,1–10000bootstrap replicates. These are computational containment bounds, not hospital capacity promises.

CLI: `python3 -B scripts/evaluate_instance_accuracy.py --packet docs/examples/t12-packet-v2.json --output /tmp/NEW-t12-results.json --reps 200 --seed 42`. Choose a new exclusive output path. CLI requires schema_version2, literal synthetic_only=true, explicit reference manifest/scope/mode and at least two arms. It reuses the existing strict512000-byte JSON reader and refuses duplicate keys, nonfinite values or oversized inputs without truncation. Output contains exact packet/core/runner hashes. The synthetic flag is a user declaration, not a de-identification mechanism.

Frozen independent fixture, hand expectations, oracle, RED/GREEN logs, mutations, exact review, locked suite and historical benchmark are linked from the T12 checkpoint. Examples and fixture outputs are deliberately erroneous scripted predictions, not rules/LLM/hybrid clinical performance. No reference labels were changed and no model was tuned or invoked. Actual extraction/LLM performance, target authenticity, clinical adjudication, calibration, complete E03 validation and hospital access/clinical gates remain pending.
