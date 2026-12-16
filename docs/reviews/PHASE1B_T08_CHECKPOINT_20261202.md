# Phase 1B T08 — Instance-preserving research graph checkpoint

2 December 2026, Asia/Seoul. **Bounded inactive engineering checkpoint complete. Human clinical/source-profile review pending; no clinical use authorized. Pause before T09.**

## Simple explanation

The research pathway keeps each documented finding and each follow-up task separate. Two masses under the same rule are not one task. Sampling A repeatedly does not cover B. One properly evidenced procedure may support sampling A+B, but that does not establish final pathology, clinician review or patient communication. Missing or conflicting evidence stays visible. Original report text, task IDs, required targets, deadlines, source versions and reasons remain available.

This work adds an isolated offline research graph and equal detector/browser data contracts. It does not change the running website, activate the research matcher, migrate a worklist or authorize patient care. No push, merge, deployment, shared restart, database migration, real-patient/hospital/credential access, model download or paid call occurred.

## Exact baseline and preservation

T07 implementation: `64140ecbcb5b46aebaf73ce66343427bdf0aa30c`. Full T07 checkpoint/base: `dfe32a8877e4c008c2864554aaabd8df13cb7811`, clean branch `feature/phase1b-t07-target-coverage-20261202`. Ancestry, full hash and external receipt were checked. All95 indexed T07 evidence artifacts matched. T07 review/coverage API, T06 extraction API, T05 contracts/source identity, T05–T07 examples, R018/T04 reports, original plan/todo and verification/mutation receipts informed the work.

New independent clone: `$WORKSPACE/clinloopai-phase1b-t08-20261202`. Branch: `feature/phase1b-t08-research-graph-20261202`. Implementation commit: `767dfd3dc54ded2a22a873218bb65101618aadac`. Final documentation/checkpoint hash is recorded in external `checkpoint-receipt.json` after this report is committed, avoiding a self-referential hash.

All10 protected workspaces preserve Git HEAD/tree/branches/worktrees/status and5,929 tracked file fingerprints, including all5,271 historical fingerprints. All102 existing source files are byte-identical to T07. Dependency locks, active browser manifest, R018 containment, T04 source isolation and T05/T06/T07 code/tests are unchanged. Existing untracked attachments were not opened or modified. Historical repository graphs were navigation only, without a new model call/rebuild; they were not treated as the current clinical graph. Exact receipts: `baseline.json`, `preservation-check.json`, `historical-graph-navigation.json`, before/after inventories and source manifests in `$WORKSPACE/phase1b-t08-20261202-evidence`.

## Current-source causes and architecture decision

See `T08_CURRENT_GRAPH_ARCHITECTURE.md` for exact baseline line references, source hashes, caller/frontend analysis and source-derived complexity; `../ADR_T08_RESEARCH_GRAPH.md` records A/B/C alternatives.

- Active `temporal_hypergraph.py:144` derives completion from first qualifying timestamps per event type; its HE sequence IDs and flat trigger/details cannot express typed target/milestone proof. Not every legacy dictionary is rule-keyed: hyperedges are retained by HE ID, while many detail maps are rule-keyed.
- `loop_detector.py:169` derives missing categories from follow-up event types. `browser_analyse.py:29` exports legacy category/status/deadline fields. `patient_graph.py:123` adds presentation relationships and recomputes category missingness. None establishes individual target coverage. Active callers, stores, browser loader/manifest and patient-switch generation safeguards remain unchanged.
- T06 retains all supplied canonical resources; T07 context identity includes all supplied resources and resolve reparses/scans its snapshot. T08 validates the full packet first, then partitions patient data before actual extraction/matching. Otherwise an unrelated patient's event could change this patient's graph or filtering could hide known cross-patient contradictions.

Selected **B: isolated research projection**. A would spread a risky active migration across detector, browser, store and UI. C would introduce infrastructure without solving missing source evidence. No external graph database, dependency change or new release framework was introduced. Graph construction consumes actual T07 assessments and has no independent completion algorithm.

## Implementation and safety invariants

`research_pipeline.py:31` validates full-source context before selecting explicitly owned resources and referenced actors. An unowned event linked explicitly to selected documentary evidence may be examined as a claim; it never inherits ownership. T07 abstains on missing owners. Nonselected patient resources intentionally remain outside this patient artifact; the input is not destroyed or reassigned.

`research_pipeline.py:66` builds documentary candidates from actual supplied source text and explicitly mapped research milestones. It does not invent annotations, targets, versions, episodes, specimens or report text. Missing documentary/milestone profiles stay explicit issues. `:117` runs actual T06 extractor -> unchanged T05 instances -> actual T07 matcher -> T08 projection. No caller coverage flag or injected assessment/obligation is accepted by this public offline function.

`research_graph.py:61` builds immutable candidate nodes/role-labelled hyperedges with full-content collision guards. T05 IDs are reused. Anatomy/Cardinality/unresolved Deadline are context-free value records and may share IDs across separate source artifacts; every node is additionally source/patient-scoped, so bare IDs are never cross-patient join keys. Graph-specific identities include the unhashed patient key, kind and canonical identity content.

`research_graph.py:87` preserves every extracted finding/action/group/obligation; applicable supplied patient/document/revision/event/target/episode/order/procedure/specimen/result resources; original canonical resources; source assertions; conditional snapshot target bindings; rule/version/action/milestone; T07 assessments, decisions, source facts, reasons and covered/missing memberships. Unknown groups retain cardinality without invented individual tasks. Repeated source anchors and report amendments remain distinct.

`research_graph.py:193` uses the static T05 constructors/registry to verify typed records, IDs, source versions, patient identity, fields and cardinality. `:240` validates exact required structural links, source-reference claims, extracted action correspondence, assessment/decision/witness links, coverage membership, original deadlines/recommendation spans, full source fact values/hashes/versions, graph endpoints/types/roles, source/patient partition, all surfaces and inactive flags. It never independently recomputes T07 clinical coverage. Missing relationships cannot be hidden by recalculating an artifact checksum.

`research_pipeline.py:105` provides canonical immutable snapshots, fresh exported copies and an immutable obligation-ID query index. `:145` provides per-consumer generation tickets and lock-protected compare-and-publish. A failed candidate cannot partially replace the previous same-patient snapshot. Switching patients immediately clears old visible data; stale same-patient, other-patient and other-session responses are rejected. Wire artifacts are read-only dictionaries and cannot be published. Arbitrary in-process Python execution is outside this isolation boundary; the checksum is not feed authentication.

Full schema, direction/participant cardinalities, diagrams, time semantics and output contract: `../RESEARCH_INSTANCE_GRAPH.md`. Before/after examples: `../examples/t08_research_graph_examples.json`. Full actual graph/detector/browser/extraction payloads for six scenarios: external `t08-examples.json`.

## Temporal and coverage semantics

The graph preserves authored/issued, clinical occurrence, procedure start/end, result availability, source version, assessment as-of and deadline separately in original fields. Unknown/partial source dates are retained without invented precision. Ingestion time is not supplied or fabricated. Input order does not establish chronology. Changed/corrected snapshots recompute coverage without carrying earlier support; T07 does not choose an authoritative latest version. Persistent revision/deletion lifecycle policy remains T09/T17.

All six T07 states survive: supported, partial, unresolved, conflicting, rejected, unsupported. Only the requested milestone is assessed. Detector and browser rows are equal data projections, with original instance/finding/rule/source/patient/revision/action/milestone/deadline/membership/status/reason/evidence fields and a shared graph snapshot/context/as-of envelope. Every envelope/assessment denies clinical use, closure and whole-care completion. There is no completed-care badge or active risk/status change.

C10 is exercised at an honest explicit T05 deadline boundary with the actual T07 matcher: `supported_late` is an inactive quality observation when all known qualifying candidate witness times exceed the given deadline. Coverage is not recomputed and deadlines/outreach/escalation are unchanged. T06 itself continues to emit unresolved deadlines. I04 covers resource order, duplicate replay, equivalent timezone semantics, stable identities and canonical serialization. Timezone lexical changes legitimately change original source witnesses/hashes, while equivalent clinical results and instance counts remain stable.

## Independent references and measured synthetic outcomes

An independent author froze all30 requested families before implementation. Reference SHA256: `6e6fc923607f8a7c8db286f6166a4a864df4aa74ee1406f7f9010d71ecc6a91e`; unchanged. Independent tests pass44/44; final independent engineering review ran81 focused tests before three additional parent mutation-guard tests. All84 new T08 tests are included in the final locked suite, not extra unique counts.

Real E2E tests use the supplied source packets only from the old helper, then actual T06/T05/T07/T08. Old manually constructed helper obligations are not substituted into E2E. Explicit dated deadlines, corrupt artifact injection, publication failures and stale responses are identified component/contract tests. T06 only emits sampling obligations, so final/review/informed positive matcher controls remain T07 tests; no full-care narrative extraction is invented.

Task-local evaluator collapses repeated family aliases into11 unique frozen source packets with explicit expected status. It is not a30-patient cohort or T12 formal evaluation. Raw results:

| Measure | Result |
|---|---:|
| Expected/emitted findings | 20 / 20 |
| Expected/emitted obligations | 11 / 11 |
| Lost / duplicated instances | 0 / 0 |
| Invalid accepted relationships / cross-partition errors | 0 / 0 |
| Unsupported completion indications / coverage-state mismatches | 0 / 0 |
| Missing available source witnesses / deadline preservation failures | 0 / 0 |
| Serialization / processing / deterministic replay failures | 0 / 0 / 0 |
| Unavailable processing in this11-packet subset | 0 |

Zero unavailable processing does not mean all source evidence was available: some expected assessments correctly remain unsupported/unresolved. Provenance measures check source conservation and structural consistency, not independently established clinical truth. Full case-level counts, exact decisions, packet IDs and methodology: external `t08-synthetic-counts.json`, evaluator script, frozen fixture and `requirement-test-traceability.json`. All30 family mappings, exact test method names/lines, receipts, risks and review status are also summarized in `T08_REQUIREMENT_TRACEABILITY.md`.

## Independent adversarial review and scratch mutations

Independent review found5 initial semantic reader defects: omitted milestone relationships, dangling typed fields, lost required target membership, altered embedded patient identity and lost decision/witness graph. A third/final bounded slice review found3 analogous omissions for source assertion/action projections. All8 were corrected with independent RED/GREEN regressions. Final exact graph-source review SHA256: `c2f0644eebff6a3f0b66f353c377306fe627cfc2b2a7570df651579dca84025a`. No remaining demonstrated defect within that bounded engineering review. This is not a clinician approval or exhaustive proof.

Eight mutations were introduced only in newly copied disposable scratch trees. Tests detected8/8: rule-ID deduplication, source/patient partition, target membership, coverage status, required milestone, source revision, stale generation and premature atomic replacement. Each caused one pytest failure and zero collection errors. Seven were assertion/expected-exception failures; rule-ID deduplication was caught earlier by the graph consistency guard raising GraphError during the test. That distinction is recorded rather than calling all eight assertion failures. Intentional mutant failures are not outstanding final-suite failures or additional pass counts. Exact edits, scratch paths/hashes, commands, logs and XML: external mutation runner/summary.

User previously delegated optional cross-model choice. Independent fresh-context offline agents plus mutation testing were retained; no external model CLI, paid call, credential or download was used. Same-model engineering review has correlated blind spots; clinical reviewers and real independent datasets remain necessary.

## Complete verification and failure history

Pinned offline image `sha256:7ec614f9248949fc6d3ff7f87db429a7db1a13df4dee7d3c15234cf458cb348d`, Python3.12.15, source read-only, network disabled, no ports, dropped capabilities, ephemeral temporary state, no shared service/database mounts:

- **2,031 main tests passed +211 subtests;100 main tests skipped;3 existing warnings; zero failures/errors.** API import passed; all102 applicable installed lock entries match.
- Exact host Git/Node complement: **99 passed, zero skipped/failures**. Union: **2,130 distinct main tests plus211 subtests**. One optional torchxrayvision/weights test remains unavailable; no model download. Host Python3.11.7/pytest7.4 differs from container runtime.
-84 new T08 tests,3 review-classification parameters,44 independent tests,81 reviewer-focused tests and repeated focused runs already belong to that union. No count inflation. Container XML reports2342 including subtest counters, but has2131 main testcase records; these are not additional test denominators.
- Historical seeded benchmark ran:300 trajectories,207train/93holdout, all4 easy comparator scores1.0. This checks old-engine execution only; it does not establish T08 clinical accuracy or solve the historical generator's task limitations. No labels changed.

All failure/attempt logs are preserved. Before implementation, the new module import was unavailable (RED). Parent intermediate tests twice incorrectly required context-free value IDs to be disjoint across sources; the assertions were corrected to allow unchanged T05 value identities, while clinical patient identities remain distinct. New query/action/source-edge/fact guards and3 review-classification cases had deliberate RED steps. Five independent semantic regressions and three later source/action regressions failed before their fixes. A T05 reconstruction draft incorrectly assumed every value had a non-null patient; two parent runs and one premature reviewer run each reported73 failed/2passed while integrating that guard. `getattr(...,None)` corrected the value/optional context handling; valid-graph positive controls passed afterward. This was a transient implementation failure, not evidence obtained by rejecting every artifact. The first graph benchmark wrapper supplied the legacy mapper's tuple rather than its patient event list; the runner was fixed and that failed attempt retained. Subsequent benchmark measurement was repeated after graph additions, then once with equal tracemalloc instrumentation for both paths; all attempts are distinguished. No clinical reference labels, tests or safeguards were weakened to obtain green. Final locked/host/benchmark runs had no interruptions; optional imaging is the one unexecuted capability. Warnings are the prior Starlette/httpx, BioMCP transport and datetime.utcnow deprecations.

Tested source digest: `a75e4dcb2659b7098d11cdabd23e8dbbed6cf6eb0ed9c63a89c48e37315d12be`. Exact main test inventory, commands, locks and receipts are external. Local source digest and pending review packet are checked again after commits.

## Reproducible performance and limitations

Workloads replicate the synthetic packet with deterministic resource identities, keeping one patient and separate document/target/pathway identities. Four sizes, three serial repeats each, seed42, perf_counter timings, equal tracemalloc instrumentation for legacy/research builds;30 indexed queries per run. Host: Intel(R) Core(TM) i9-14900K, 32 logical CPUs, Python3.11.7, Linux; complete hardware/config in `benchmark-hardware.json` and `benchmark_graph.py`. Peak memory means traced Python allocations, not process RSS. Table timings are medians; full repeated samples are in `graph-benchmark.json`.

| Replicas | Resources | Findings/tasks | Nodes/relations | Candidate comparisons | Build s | Match s | Projection/validation s | Query µs | Peak MiB | Serialized bytes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 20 | 2/1 | 150/88 | 1 | 0.223 | 0.040 | 0.159 | 33 | 1.72 | 177,201 |
| 2 | 39 | 4/2 | 289/175 | 4 | 0.496 | 0.113 | 0.335 | 51 | 3.08 | 395,117 |
| 4 | 77 | 8/4 | 573/355 | 16 | 1.292 | 0.430 | 0.761 | 87 | 6.98 | 975,819 |
| 8 | 153 | 16/8 | 1165/739 | 64 | 4.385 | 2.220 | 1.930 | 161 | 17.91 | 2,716,703 |

The unchanged legacy graph on the SAME packets emitted1/2/4/8 flat events and zero legacy hyperedges: these custom research packets do not exercise equivalent active-rule semantics. Its median builds were approximately0.003/0.004/0.008/0.016s. These timings are descriptive only; no speed ratio or equivalent-work claim is justified. The historical300-trajectory benchmark separately exercises the active legacy rules.

T08 uses node/edge dictionaries, document indexes and instance-indexed queries; validation uses coverage/decision indexes instead of repeatedly scanning every relationship per row. Inherited T07 resource resolution still repeatedly parses/scans snapshots; candidate comparisons grow1/4/16/64. Full T07 candidate reasons and witnesses are deliberately retained, rather than dropping evidence to report speed gains. Complete decisions are repeated across three auditable output views, so8 tasks already serialize to about2.7MB. These are measured bottlenecks, not a claim of hospital scalability. No unmeasured extrapolation to thousands of patients, concurrent hospital traffic or latency SLA is made. Broader immutable resolver indexes, source-qualified candidate partitioning and compact output transport need separately validated work before a hospital-scale pilot. Input remains bounded by T07's1000resources/2MB source profile; the20MB reader bound is a technical artifact limit, not a clinical workload certification.

## Remaining risks and next task

1. Snapshot verification is conditional on custom synthetic annotations, not authenticated Epic/FHIR mappings, patient identity truth or biological lesion equivalence. Real missing/incorrect annotations, vendor profiles and authoritative amendment/retraction policy need T17/source/site qualification.
2. T06 is narrow EN/KO breast-report grammar; no universal report interpretation, full-care milestone extraction, broader linguistic sensitivity, OCR completeness or complete negative result is claimed. T03 remains unfinished. Exact original scoped canonical resources/text are preserved, not original HTTP/PDF/image bytes.
3. Graph reader consistency is not a signature or a defense against arbitrary code execution in the host process. There is no production endpoint or hospital access-control upgrade. T18/T19 patient/care-team restrictions and operational/site controls remain pending.
4. Measured scaling and repeated evidence serialization are not suitable evidence for a hospital throughput claim. Formal instance scoring (T12), independent clinician labels, calibration/recall and precision studies, representative site data, safety-case review and silent-pilot criteria remain pending. Synthetic zero errors do not establish clinical accuracy or hospital readiness in South Korea or the United States.
5. Four exact-source files are pending human review, three clinician-required; zero approvals or runtime signoffs were created. Prior approvals were not copied. All production clinical activation remains unauthorized.

**Recommended next task after your review: T09 additive, reversible persistence of typed instances and source/revision provenance, tested solely on copied synthetic databases with rollback/audit evidence. Do not start automatically.** T10 worklist/UI, T11 second reader, T12 formal evaluation and T17–T21 source/authorization/clinical validation remain separate. Original21-task plan/todo are updated in place for bounded inactive T08 completion while preserving their history and incomplete tasks.

## Artifact map

Repository: architecture analysis, ADR, full schema/diagrams/API, compact before/after examples, frozen30-family reference, four focused test modules, task-local evaluator, exact-source pending review packet and this checkpoint. External: baseline/ancestry receipt, all10-workspace fingerprints/state, prior95-artifact verification, full/host XML/logs/locks, test inventory, raw counts and full E2E outputs, repeated graph/historical benchmark outputs,8 mutant copies/edits/results, independent RED/GREEN reviews, requirement traceability, source/changed-file manifests, original roadmap backups/hashes, final receipt and artifact checksums.

Final changed-file manifest and complete indexed evidence hashes are recorded externally after this documentation commit. Scratch trees are preserved; only mutation files/hashes are indexed in their manifest, avoiding thousands of duplicate baseline files in the evidence index. No prior work was deleted, reset or overwritten.
