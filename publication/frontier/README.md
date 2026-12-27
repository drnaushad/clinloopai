# ClinLoopAI • Larger fictional evidence streams

27 December 2026. Isolated research checkout. [Figure](timing.pdf) · [Timing data](benchmarks.json) · [Safety results](checks.json) · [Receipt](receipt.json)

## Finding

After both algorithms received the same ordering optimization, the new graph still had a lower median elapsed time on every one of 11 paired inputs, both for continuous updates and at the final state. At 3,072 targets the median stream time across three workload medians fell from 241.15 to 93.49 ms. The improved conventional control took 102.17 ms. This is an 8.5% reduction relative to the control. The new graph retains full alternative evidence paths and exact-version invalidation. It used about 11% more traced Python heap than the matched tables at that size. No production implementation changed.

## Why the old graph trailed

On the original seed 154384, [20 paired runs](profile.json) reproduced 9.87 ms for IndexedGraph and 9.15 ms for FastTables. The difference is 8.0% relative to table time, or a 7.4% reduction relative to graph time. The gap persisted when querying only at the end (8.15 vs 7.54 ms). Shared input validation is expensive in both. The graph additionally allocated dependency sets, scheduled reviews even when parents were absent and assembled partial witness paths before establishing eligibility. The tables only have to establish whether a match exists. Both sorted 241 times in the profiled stream. Repeated sorting is a shared bottleneck, not an explanation for the entire difference.

[Development 1](dev1.json) updated sorted membership only when support changed and delayed checks for missing report parents. [Development 2](dev2.json) built the witness tuple only after both parent references and the full chronology qualified. [Development 3](dev3.json) stored one child directly and promoted to a set only for multiple children, with the inverse on removal. The development medians for the graph were 8.45, 8.19 and 7.42 ms respectively. These are sequential development observations on one input. They cannot isolate the causal effect of each change.

## Algorithm and containment

[FrontierGraph and OrderedTables](engine.py) reuse the original validated, single-writer history store. Unordered versions, tied conflicts, revisions, wrong source or patient and invalid evidence keep their previous treatment. The graph records a reverse dependency even for a child arriving before its parent. It propagates only through the fixed performed → reported → reviewed chain. Before activating a new version it removes the old dependency and invalidates the affected leaves. Both joins verify stage, parent key and version, target, episode/action eligibility, chain and knowledge time. Full alternative paths remain queryable even when the target is already supported.

The list returned on each call is a detached copy. Inserting or deleting an ID still costs linear time in the size of the supported set. Ordinary list requests can dominate very large streams. Full snapshots still calculate missing targets and blocked keys. No change to clinical authority. This is an experimental Python projection, with no claim for hospital data, arbitrary cyclic graphs, unordered FHIR history, concurrency, persistence, or API latency.

## Measurements

[Design fixed locally before implementation](LOCK.md), with no external preregistration. Three new deterministic seeds per size, eight recorded rotations per arm after warmup. Median of three input medians for ordinary rows. The last two each use one stress input. Reported milliseconds include construction, validated ingestion and a complete detached ordered supported list after every event. Each list was checked outside the timer. The 1,024-path inputs place many alternatives under one target.

|Targets or topology|Events per input|Prior graph|Original tables|Matched tables|New graph|
|---|---:|---:|---:|---:|---:|
|768|5,151–5,302|24.01|24.04|18.11|16.21|
|1,536|10,399–10,577|69.08|68.55|41.64|38.11|
|3,072|21,173–21,423|241.15|238.48|102.17|93.49|
|Valid alternatives|3,584|11.60|11.36|11.18|9.67|
|All chains discordant|3,584|10.73|509.28|533.82|9.57|

The extreme discordant workload forces the conventional existential join to repeatedly search an entire bucket. An index providing similar dependency information could also improve that implementation. The previous graph was already strong in this case. The result is topology dependent.

At 3,072 targets the final-only medians were 83.35 ms for the previous graph, 81.19 ms for original tables, 85.72 ms for matched tables and 77.46 ms for the new graph. The graph-only comparison returning 32 complete snapshots took 121.07 vs 106.70 ms. Peak Python allocation was traced separately during ingestion plus the final list, excluding input generation. At this size the graph fell from 15,863 to 13,711 KiB, versus 12,352 KiB for matched tables. See [summaries and per-input ratios](summary.json). Final-only ordering maintenance can cost more for tables. Differences on this host are descriptive, without a population-level confidence claim.

## Safety and reproducibility

[Equivalence replay](check.py) included 12,288 new histories and 10,193 prior cases. All 510,391 prefixes agreed on supported targets and original graph snapshots and paths. Final construction expectations and a separate SQLite query agreed, including 2,704 fully supported cases. Zero unsupported full-support results occurred among the remaining 19,777 fictional histories. Single-fact removal agreed in 495,774 checks. Reverse ingestion, duplicate replay, minimum masks, history ownership and invalidation remained consistent. In the new histories alone review recalculations fell from 123,224 to 78,501. The timing workloads separately checked 118,233 updates against all four arms and sampled full evidence. Their counts are excluded from the smaller-history denominators.

All [12 deliberate changes](mutations.json) altered their expected results, including stale parent versions, missing notifications, wrong chain/target, chronology, stale lists and lost siblings. These are deterministic checks on repeated patterns. No claims of externally adjudicated accuracy, human benefit, or clinical superiority.

From the research repository root with the existing dependencies:

```bash
set -eo pipefail
(cd publication/frontier && sha256sum -c SHA256SUMS)
python -B -m publication.frontier.check | cmp - publication/frontier/checks.json
python -B -m publication.frontier.challenge | cmp - publication/frontier/mutations.json
python -B -m publication.frontier.report | cmp - publication/frontier/summary.json
python -B -m publication.frontier.profile
python -B -m publication.frontier.bench
bash publication/indexed/verify.sh
bash publication/reproduce.sh
bash publication/run.sh
```

Timing commands use prebuilt fictional inputs and print fresh results. Repeat on an idle host. The supplement assumes the pinned research source. No rerun of LLM inference is necessary. Clinical validation with independent people remains outside these computer-only checks.
