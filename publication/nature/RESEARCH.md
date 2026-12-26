# N01–N02 • Prior art and formal contract

## Evidence search

The [search ledger](literature.json) records nine PubMed searches on 25 December 2026, including empty queries, the returned PMID lists, screening titles and DOI metadata. Up to eight hits per query were requested for metadata, yielding 49 unique records after deduplication. Screening was purposive, by one research assistant, with title and abstract inspection of selected records. Web searches supplemented computer science and journal sources. No claim of systematic completeness, primary discovery or exhaustive coverage of Korean literature. Before submission, independent reviewers should repeat screening with controlled vocabulary, citation chaining and dedicated informatics databases, retain exclusions by reason, and verify full texts.

|Prior contribution|Implication for the proposed experiment|
|---|---|
|[PubMed, automated follow-up tracking](https://doi.org/10.2214/AJR.18.20586), [closed-loop communication](https://doi.org/10.2214/AJR.18.20692) and [additional imaging intervention](https://doi.org/10.1001/jamanetworkopen.2023.6178)|Tracking recommendations and completion already has precedents. Evaluate the exact reason support changes.|
|[PubMed, amended pathology report routing](https://doi.org/10.1309/AJCPY55EVINJCLGX)|A corrected version and evidence of review by the intended person are distinct facts. The present synthetic review record has no authenticated clinician.|
|[PubMed, cue scope](https://doi.org/10.1016/j.artmed.2023.102682), [i2b2 temporal evaluation](https://doi.org/10.1136/amiajnl-2013-001628) and [temporal relation review](https://doi.org/10.1016/j.jbi.2020.103488)|Evaluate uncertainty and time separately from entity recognition.|
|[Hypergraph transformers for clinical prediction](https://pubmed.ncbi.nlm.nih.gov/37350881/) and [self-explaining hypergraphs](https://proceedings.mlr.press/v287/yu25a.html)|Higher-order medical representations already exist. Our symbolic evidence dependencies address a different task from disease prediction.|
|[Doyle, truth maintenance](https://www.sciencedirect.com/science/article/pii/0004370279900080)|Retraction of a justification and preservation of alternative support are established reasoning concepts.|
|[PubMed, simulated diagnostic dialogue](https://doi.org/10.1038/s41586-025-08866-7), [dynamic clinical simulator](https://doi.org/10.1038/s41591-026-04252-6), [medical agents](https://doi.org/10.1038/s41586-026-10675-5)|Simulated AI evaluation is an active field. A local replay cannot substitute for external authorship or human comparison.|

**Defensible contribution.** A falsifiable suite for testing whether every necessary evidence dependency survives amendments, with a transparent non-graph baseline, correlated bilingual failures and replayable negative results. The study does not establish a new class of reasoning algorithm.

## Semantics

A context fixes site, patient, episode, action, index day, observation cutoff and required targets. A fact stores these attributes plus a local logical key, version, chain, kind, occurrence day, known day, validity and explicit parent key/version. All time values are integer simulation days. Keys are unique within the synthetic patient partition. Versions are positive ordered integers in this generator. Real FHIR version identifiers must never be cast to this order without a verified source contract.

1. Keep only site- and patient-matched records known by the observation horizon. Within each logical key, collapse identical rows. An unknown version or conflicting highest version blocks the key. A newer invalid record masks earlier records.
2. Require the current record to match episode, action and a named target, and to occur within the index window. A witness has three ordered stages, performed, reported and reviewed. Each child cites its exact parent's version and shares the chain. Its occurrence cannot precede the parent's availability.
3. With W(t) the valid witness triples for target t and M the counterfactual mask, t is supported iff some w in W(t) has empty intersection with M. Full support requires this for every target. A mask is applied after version resolution. Removing a fact never revives a superseded revision. A corrected report breaks a stale review until a new qualified review is supplied.
4. Appending an event can change the selected row of at most one logical key. Every witness involving this key lies in the old or new target bucket because all three stages share a target. Recomputing those buckets suffices under this fixed context. Changes of patient, cutoff or required targets need a fresh graph. This argument fails if cross-target edges are allowed.
5. At a fixed snapshot, enlarging a mask cannot add a witness, since disjointness from the larger mask implies disjointness from the smaller. Adding new versions to the history can either establish or invalidate support. This is a dependency analysis, not causal inference about care.

The relational comparator enumerates triples under the same predicate with anti-joins over the visible versions. It shares event schema validation with the graph. Enumerating triples and tracing parents should have identical truth values. Divergence is an implementation failure. Neither computation establishes treatment success or grants clinical authority. The counterexamples use explicit linkage and do not test discovery of those links in natural language.
