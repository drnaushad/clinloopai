# ClinLoopAI research and publication review

[Complete revision components and MedLlama 2](complete/README.md)

[Preserving individual proofs across paired requests](paired/README.md)

[Choosing one revision to verify](priority/README.md)

[Separate timing approval chains](branches/README.md)

[Reconciling separate joint approvals](fragments/README.md)

[Combining timing and supersession evidence](mixed/README.md)

[Mixed revision evidence and withheld-path audit](front/README.md)

[Joint chronology and independent path recovery](bounds/README.md)

[Joint timing decisions and component isolation](joint/README.md)

[Timing conflicts and event-date reconciliation](lineage/README.md)

[Reconciliation by connected component and availability-time audit](reconcile/README.md)

[Separating unrelated paths from disputed revisions](scoped/README.md)

[Revision reconciliation and withdrawal counterexamples](revision/README.md)

[Independent correction checks and selective reissue](reissue/README.md)

[Confirmation under shared omissions and verified history recovery](confirmation/README.md)

[Shared omissions and origin-capture verification](origin/README.md)

[Upstream omissions, common-source failures and independent review materials](upstream/README.md)

[Can a correct target hide a withdrawn report? Evidence-transfer experiment and independent study proposal](transfer/README.md)

[Dense update and ordered path study](edges/README.md)

[Dense graph memory and exact path verification](factored/README.md)

[Verified evidence paths and dense memory study](witness/README.md)

[Compact hypergraph memory and speed verification](compact/README.md)

[27 December larger fictional benchmark and exact-version graph optimization](frontier/README.md)

[27 December indexed graph performance and equivalence study](indexed/README.md)

[External-source and conventional benchmark validation](validation/README.md)

[N01–N10 synthetic study, verification and remaining requirements](nature/README.md)

[Synthetic benchmark, 15-model comparison and methods manuscript](atlas/README.md)

[25 December verification and remaining external gates](STATUS.md)

**Hold submission to Nature and Nature Medicine.** The engineering draft supports a methods discussion. The available evidence cannot establish externally generalizable accuracy, a benefit from model collaboration, or clinical utility. See [publication priorities](ROADMAP.md).

## Research claim

Does matching each diagnostic target to specific completion evidence reduce unsupported closure at an acceptable review workload? This is a testable hypothesis. The existing [manuscript](../study/MANUSCRIPT.md) addresses extraction, a narrower question. Keep the hypotheses separate.

The 48-report experiment has 24 bilingual pairs and 34 source mentions. Expanded deterministic verification produced 33 TP, zero FP and one FN. The two-model hybrid produced 32 TP, zero FP and two FN. Its recall difference from expanded rules was −2.9 points, with a descriptive paired interval from −8.8 to 0.0. The original catalogue had 23 TP and two FP. Only two of 22 raw edges qualified in this study. Additional review affected 42/48 reports. Neither endpoint measured completed care. Two mixed-context referral misses persisted in later development. The 15-model collaboration used a separate cohort of 32 reports. Results and denominators are not interchangeable.

## Longitudinal supplement

[Protocol](protocol.md) was committed at 00a5e47 before running [timeline.py](timeline.py). Two original T07 cases generated 11 evidence states each under the same as-of date. The software test enumerates paired counterfactual snapshots. It does not simulate different biological patients or actual electronic record update traffic.

|State in each language|Target-aware support|Any completed procedure in window|
|---|---|---|
|Index alone|Unsupported|No|
|A alone or B alone|Partial|Yes|
|Both|Supported for sampling only|Yes|
|Withdraw B after both|Partial, B missing|Yes|
|Unscoped procedure|Unresolved|Yes|
|Other side or target|Rejected|Yes|
|Earlier, future or voided|Rejected|No|

Only the two fully supported states had sampling support. The deliberately weak time-only control accepted 14 states, including 12 without full target support. No clinical closure was authorized. The repeated perturbations are correlated. This difference is a software invariant demonstration, not an estimate of clinical risk reduction. See [all states](timeline.json).

## Related work and novelty

[Automated recommendation extraction](https://doi.org/10.1007/s10278-021-00423-8), [matching later examinations](https://pubmed.ncbi.nlm.nih.gov/31452006/) and [GPT-4o follow-up recommendations](https://doi.org/10.1038/s41598-026-40317-9) already exist. A [cluster randomized intervention](https://pubmed.ncbi.nlm.nih.gov/37815566/) measured actual completion. Our proposed contribution needs a direct comparison on wrong-target completion under revision and incomplete records. The [PubMed snapshot](literature.json) captures nine metadata records from one targeted query on 24 December 2026. It is not a systematic review or evidence of priority.

[Nature](https://www.nature.com/nature/for-authors/editorial-criteria-and-processes) places weight on scientific significance and broad interest. [Nature Medicine](https://www.nature.com/nm/aims) emphasizes original work addressing human health. Neither a synthetic benchmark nor a plugin installation demonstrates patient benefit.

## Tooling

- Run `python -B publication/gate.py` for pinned counts, `bash publication/reproduce.sh` for isolated historical replay and benchmark, and `bash publication/run.sh` for the MCP handshake and focused regression suite. Reproduction uses committed HEAD. No new inference occurs.
- The opt-in pytest plugin verifies the frozen studies before the suite. The local pre-commit hook checks staged paths and pinned worktree evidence. Pre-push blocks direct main, Pages and tag pushes and checks frozen paths. They are local guardrails, not mandatory server protections or complete secret scanning. This checkout has core.hooksPath configured. A new clone needs `git config --local core.hooksPath .githooks` after reviewing the files.
- Project skills are `clinloop-replay` and `clinloop-publication`. The project Codex configuration launches `python -B -m publication.server` over stdio from the repository root in a trusted workspace. Only aggregate synthetic evidence and closed release gates are offered. No patient lookup, uploads, model execution, remote protocols or grant tools. A running client may need to reopen the project. Tested via MCP SDK 2.3.0 on the host. The locked SDK 1.30.0 branch requires separate verification.
- PubMed is for public research queries. BioMCP may supplement discovery with public literature identifiers. The legacy local BioMCP sample server contains static examples. Do not cite those as guidelines. No EHR or PACS connector is enabled. Zotero is optional for human reference management.
