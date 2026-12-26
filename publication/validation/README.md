# Independent-evidence checkpoint • 26 December 2026

**Decision.** The engineering checks passed. Clinical benefit and superiority over conventional methods remain unproven. No claim of independent clinical validation or journal readiness is supported. Read the [original study draft](../nature/MANUSCRIPT.md) with this supplement.

## External case provenance

The five scenarios in [Tung et al., JMIR 2024, Table 1](https://doi.org/10.2196/57721) were written by Singapore General Hospital clinicians for a different discharge-letter experiment. The [article](https://www.jmir.org/2024/1/e57721/) reports that the full dataset is available from the corresponding author on reasonable request. We used the public table only. See [attribution, CC BY 4.0 license and adapted text](external.json). No real records were used. Literature discovery used public medical terms. Other candidate corpora did not establish the required combination of clinician authorship, fictional origin, available records and endpoint-specific adjudication.

- The frozen candidate returned zero current recommendations for all ten adapted summaries. Earlier rules and the previous proposal each flagged the English version of case 5, which reports a past referral. The earlier readers failed the zero-overcall criterion on these adaptations.
- The [two short original historical excerpts](excerpts.py) were selected post hoc. All three readers withheld new recommendations. The case 5 error did not reproduce on the shorter original excerpt. Word choice and context differ. Do not attribute the adaptation error to the source authors.
- These are five externally originated scenarios with project-authored paraphrases, translations and negative interpretations. They contain no positive examples of the tested endpoint and no independently adjudicated ClinLoopAI labels. They do not establish sensitivity, human agreement or real-world performance.

## Computational validation

[Primary protocol](LOCK.md) and [generator](cases.py) preceded the [results](result.json). Twenty branch patterns were composed into 4,096 synthetic histories with 14,332 targets, of which 6,096 had complete supporting paths. All target sets agreed between generator labels, frozen graph, conventional tables, full indexed recomputation and SQLite. Exactly 515 histories had full support. The graph overcredited none of the 3,581 incomplete histories. Graph and table states agreed with recomputation at 99,120 input prefixes. These are correlated software checks with shared data conventions. SQL was checked on final states. The Python table implementation shares schema validation with the graph.

|Primary median milliseconds for continuous updates|Graph|Incremental tables|
|---|---:|---:|
|8 targets, 51 events|0.92|0.45|
|64 targets, 453 events|13.12|3.87|
|256 targets, 1,749 events|118.01|17.49|

The table baseline was faster across all six primary timing cells. The graph also constructs witness paths and returns more fields. Timing tests measured ingestion and support queries, excluding storage, authorization and user-interface latency. Two warmup runs and eight measured runs per primary cell.

[Secondary protocol](EXTENSION.md) separated the support-only projection from masked full queries. On 1,024 fresh generated histories the isolated cache agreed at 24,789 prefixes. A second experiment added shared-root pathways. For each supported target, taking every distinct performed root gives a minimum mask because every witness has exactly one such root, and witnesses with different roots cannot share a downstream fact in this single-parent schema. This argument does not extend to arbitrary multi-parent evidence graphs. Exhaustive search matched the construction on 1,509 augmented targets. These masks express dependency, not clinical causation or a proposal to delete data.

|Secondary continuous updates, median ms|Graph|Cached graph|Incremental tables|
|---|---:|---:|---:|
|12 targets, 78 events|1.44|1.14|0.65|
|96 targets, 670 events|23.11|10.02|5.81|
|384 targets, 2,665 events|270.75|49.22|30.83|

The cached graph was 5.50 times as fast as the original graph in the largest continuous workload. Incremental tables were still faster. The cache added overhead on all three final-only measurements. Two warmup runs and six measured runs per secondary cell. No general performance advantage. See [raw samples](secondary.json).

## Human comparison remains pending

The site register contains zero enrollments and the two earlier 296-row packets contain no returned labels. The new [planning rehearsal](design.json) crosses arm order with independent case rotation. Each scenario appears twice per arm, period and language. The resulting 36 slots and 432 decisions are placeholders. There were no participants. Artificial effect checks inject one error among six incomplete scenarios per arm overall. In the first development test the expected difference was mistakenly set to one half instead of one sixth. The test expectation was corrected after verifying the allocation. No observed human difference, significance or power claim is available. See [coordinator instructions](COORDINATOR.md).

## Reproducibility

From the research repository root with existing dependencies, run the following. No inference or clinical data connection is required. The timed programs print JSON. Compare counts, hashes and semantic agreement rather than expecting identical timings.

```sh
(cd publication/validation && sha256sum -c SHA256SUMS)
python -B -m publication.validation.run
python -B -m publication.validation.extension
python -B -m publication.validation.trial
python -B -m publication.validation.excerpts
bash publication/run.sh
bash publication/reproduce.sh
```

The [receipt](receipt.json) identifies the source and local checks. The original 720 model calls were rescored from stored outputs. No fresh model inference was needed. The earlier 20,000-report bilingual ledger matched byte-for-byte. The million-event scale workload matched its committed decision digest on both pagination passes. The original benchmark completed with pandas warnings about installed numexpr and bottleneck versions. No dependencies changed.
