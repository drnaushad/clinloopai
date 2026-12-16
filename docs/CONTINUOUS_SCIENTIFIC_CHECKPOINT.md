# Continuous graph and scientific engineering checkpoint

Baseline: `51f740cc58d97aecc7404478e8e8aedd8ebdb144`. Isolated branch `research/continuous-graph-science-20261204`. Synthetic engineering only; no clinical qualification or production activation. Final verification counts and exact commits are in `qualification/continuous/receipt.json`.

## Delivered scope

Opt-in S04 parsing recognizes explicit action-local English/Korean episode labels and more timezone-qualified deadline wording. Episode evidence cannot cross paragraph boundaries; later explicit conflicting or negative episode claims remain visible. Positive deadline evidence stays inside the original recommendation segment, while the full same-line evidence can veto contradictions. Date-only, relative, unassociated deadlines and unsupported target relationships remain unresolved. No biological target equivalence, source authentication, positive opaque-version ordering, inferred completion, or broader-report clinical capability was introduced.

Independent review reproduced three new grammar failure modes and a pre-existing negative-deadline defect. Initial RED snapshots, fixes and adverse probes are preserved. The original three grammar cycles were followed by one separately frozen, one-cycle repair of the independently demonstrated pre-existing veto defect under the continuous engineering authorization; no accuracy threshold, reference or inference budget changed. Exact extraction source hash: `06e46240d07a955a45d93f720d7cd89cec39eb4b1e3332a84c67e4866df8cda8`.

Lifecycle pagination now validates the journal once per consistent SQLite read transaction. A private ContextVar holds that call's result only until the public base summary returns, then resets in a finally block. Every `_view` still verifies integrity; there is no persistent authority cache. The public summary path remains intact for expiry, audit and failure hooks. All off-page evidence is still decoded/checked, and all existing source/patient/version, workflow, coverage, historical visibility and wire-reader contracts remain authoritative.

An initial protected-helper refactor broke four existing security fault-injection tests by bypassing public summary composition. Those tests were preserved. The corrected dynamic-scope design passes fresh independent hook, cleanup, nested-instance, tamper and concurrency probes. The failed full run remains archived. Model inference finished and was scored against the pre-repair source snapshot before this unrelated worklist composition repair.

## Measured graph/store performance and bounds

The fixed workload uses four independent obligations per report, one source-qualified synthetic patient, actual T07/T08 graph validation, T09 persistence and T17 lifecycle worklists. Paired reads use the identical copied database, unchanged 512000-byte page boundary and identical complete ordered response hashes. No fake assessment rows or validation bypasses are used.

| Workload | Baseline | Final candidate | Result |
|---|---:|---:|---|
| 100 obligations, all ten pages, median of three reads | 11.1836s | 5.6457s | 1.981x; exact response SHA256 equal |
| 1000 obligations | refused | refused | serialized snapshot exceeds existing20000000-byte persistence boundary |
| 10000 obligations | refused | refused | source bundle exceeds existing1000-resource CoverageContext boundary |

At100: copied database4485120bytes; final peak child RSS76388KiB, restart0.6125s, maximum page13424bytes. Child processes were bounded to2GiB address space and120seconds per cell, with900seconds overall. Both larger candidate attempts left no patient head; actual restart, rollback and store/journal integrity checks passed. These are explicit capacity refusals, not completed large-scale latency benchmarks.

The frozen2x pagination target was **not met** (1.981x). Two independently frozen selected-materialization budgets also remain unmet. They are retained verbatim with their original failures. Slicing before validation would weaken off-page corruption detection; that change was rejected. No new indexes, unsafe cross-request cache or incremental clinical invalidation shortcuts were added. Larger graph sharding/materialized projections require a separate provenance/invalidation design. This is not hospital-scale qualification.

## Fresh scientific evaluation

Independent frozen references:16 cases,8 per partition,4EN/4KO each,9 eligible obligation instances per partition, including zero-positive, multiple-target and unsupported/conflicting-identity cases. All source texts are at most273UTF8bytes. Patient/source/document/site/template partitions are separated. Reviewer/adjudication slots are explicit engineering simulations, not fabricated clinicians or external sealing.

Strict documentary endpoint: source-authored finding label/action/episode, not biological identity. Unchanged T12/T13 scorers retain every eligible obligation and every failed/unprocessed case. Unknown relationships receive no exact credit. Full precision/recall/F1, counts, patient-clustered exploratory intervals, language/rule breakdowns, grounding, linkage, closure, deadline, coverage and workflow counts are preserved in the machine-readable results.

Actual deterministic baseline/candidate on identical references:

| Partition | Baseline TP/FP/FN; P/R/F1 | Candidate TP/FP/FN; P/R/F1 |
|---|---|---|
| Development | 7/4/2; .6364/.7778/.7000 | 6/5/3; .5455/.6667/.6000 |
| Evaluation | 7/2/2; .7778/.7778/.7778 | 6/3/3; .6667/.6667/.6667 |

Stricter semantics lose one exact match on this cohort; no superiority or recall improvement is claimed. Extraction source was independently hash-reviewed before these metrics were opened, and no extraction/prompt change followed evaluation inspection. Raw references were not changed to conceal the loss. Further optimization needs fresh development evidence; this frozen evaluation must not become tuning data.

## Actual installed local-model qualification

Fresh experiment:64 primary calls (four models ×16cases) plus8 selected EN/KO repeats. Four Williams model orders across four-case blocks; identical frozen endpoint, full original text, span-only prompt and generation parameters across models. No answer edges are exposed. The prompt is unchanged from S05; seed20261205, temperature0, context8192, output600, response128000bytes, no retries. Every planned case remains eligible.

All 72 planned generations were confirmed in170.94s, none unrun.33 responses passed the structured contract;39 failed. Per-call client-worker wall-clock boundary30s, per-model240s and total960s. The owned worker is killed on timeout and all later requests stop, because server-side cancellation cannot be guaranteed. There were no timeouts. Local model digests, complete original request/response bytes, token counts, latency, before/after device-wide memory and all failures remain pinned. Device samples are not model-process peaks; the conservative input-byte screen is not tokenizer-certified context completeness.

| Model | Valid /18 calls | Verified V1 eval TP/FP/FN | Aligned eval TP/FP/FN | Aligned precision / recall / F1 |
|---|---:|---:|---:|---:|
| MedGemma27B | 15 | 6/0/3 | 6/0/3 | 1/.6667/.8 |
| MedGemma4B | 0 | 0/0/9 | 0/0/9 | unavailable/0/0 |
| Qwen2.5 14B | 18 | 0/0/9 | 3/0/6 | 1/.3333/.5 |
| EXAONE3.5 7.8B | 0 | 0/0/9 | 0/0/9 | unavailable/0/0 |

These are actual fresh calls; V1 and aligned verification use the same raw responses. They are not the earlier development counterfactual or a comparison with incompatible historical cohorts. Model-only proposals are constrained source-span selections, not unrestricted LLM-only report analysis. Raw proposal, rules-only, verified-V1, verified-aligned, hybrid and graph-verified arms use identical references. Failed inference does not turn independent rules into complete hybrid processing.

Selected MedGemma27B and Qwen EN/KO repeat pairs had equal parsed and verified selections; small-model pairs were unavailable, so no general repeatability claim follows.

All four models remain unqualified. Zero verified false closure/wrong linkage is not evidence of clinical sensitivity: this inference cohort supplies no qualified completion witnesses, and conservative rejection reduces coverage. Actual original-report and partial-completion lifecycle tests remain separate. No model or graph can create clinical completion; T07 remains the sole assessment engine.

Model experiment source commit: `1d68c2b80ea76555634508d2f84ed7df9d5afe0c`. Its source hashes include all src Python files and the harness/reference bytes. Final worklist-composition code differs from that snapshot; extraction, span-verification, graph/scorers, prompts, references and model digests are unchanged. `replay_frozen.py` reconstructs the exact frozen commit in a temporary directory, re-scores archived raw outputs without inference, and verifies all four result artifacts equal the originals. Current-tree preflight must fail closed on changed source, rather than silently rewriting the experiment's provenance.

## Verification and remaining blockers

Final exact-source locked suite, host Git/Node complement, dependency pins, historical benchmark and preservation results are recorded in the receipt. Independent review included126 semantic checks (34new/author+probe cases and92 historical, overlaps reported),10 handcrafted no-inference harness/scorer checks, and19 passing performance/composition checks plus2 unmet materialization budgets. Targeted mutation receipts preserve each distinct failure and guard; repeated mutants/runs are not added to a headline case count. Two initial model-protocol accounting defects and an incomplete dependency hash set were fixed before inference; RED evidence remains.

No UI code changed or live-site/browser success was claimed. Existing API/authorization, authentication GC-deadlock, concurrent grant/revocation, replay, recovery and audit tests run in the locked suite. Host TestClient attempts that hung were interrupted and retained as nonpasses; offline runtime verification is authoritative.

Open: the missed2x goal; unbounded materialization and single-patient snapshot/source ceilings; no completed1000/10000-obligation qualification; lost strict match and incomplete EN/KO vocabulary/report coverage; unsupported relative deadlines, authoritative longitudinal source/target reconciliation; model schema reliability/recall; genuine external controlled labels, clinician/security reviews, multicenter validation and institutional silent-pilot/release approvals. Eleven T19B exclusion proposals and all historical Epic/model/imaging/emergency-access and T20/T21 gates remain pending. No paid APIs, downloads, credentials, real records, push, deployment, shared migration, service restart or clinical activation occurred.
