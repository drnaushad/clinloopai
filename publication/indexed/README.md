# ClinLoopAI • Indexed evidence graph verification

27 December 2026 · isolated synthetic research · [figure](comparison.pdf) · [receipt](receipt.json)

## Decision

For support-only workloads the optimized tables remain competitive. The new graph is useful when the caller also needs every evidence path, alternative support after withdrawal, or frequent changes to a large set of unsuccessful candidates. No accuracy advantage, universal speed advantage or clinical benefit was demonstrated. Keep the candidate isolated. No public app, patient workflow, authorization or model setting changed.

## Bottlenecks and changes

The [baseline profile](profile.json) measures the previous 384-target workload. In the original graph, snapshot generation took 76.4% of profiled time. The cached version had eliminated most repeated projection work. It still copied every field recursively, serialized every event to JSON, rescanned revisions and rebuilt a complete target bucket for a local change. Deep copying accounted for 49.6% and JSON serialization 10.6% of its profiled time. These are overlapping cumulative profiler measurements under instrumentation. Conventional tables also spent time copying but could stop after finding a single valid path.

[IndexedGraph](engine.py) retains the existing validator and context checks. Each accepted record is owned by the engine. The only mutable nested event field in the validated schema is a parent pair, copied explicitly. New nested fields would require revisiting this assumption. The optimized history stores each distinct in-scope version, with secondary revision buckets allocated only on the second distinct record for that key. Unknown order blocks a key, the highest equal-version conflict blocks it and an explicitly higher ordered revision can resolve a tied conflict. The synthetic integer ordering does not apply to opaque hospital revision IDs.

A reverse index connects each exact parent key and revision to its active children. Updates inspect old and new dependencies. For the fixed three-stage schema, each changed fact can affect only a review at distance zero, one or two. The graph removes the old witness before recomputing each affected leaf. A complete path must still satisfy the target, episode, action, chain, validity, date and parent-version checks. A counterfactual mask disables known evidence without reviving older versions. Supported target IDs are sorted on change and copied on return. The ordinary table control received the same history, ownership and supported-set optimizations. It checks for existence of support within a target bucket.

## Methods and measurements

[Locked study](PLAN.md) · [primary timings](timings.json) · [memory follow-up](SECONDARY.md) · [final raw samples](secondary.json)

Primary candidate at 2a47614. Final implementation at 4393719. The secondary comparison uses new seeds, so compare arms **within each workload**. One Python process, prebuilt records, two warmups, eight rotating measurements, median wall time for ingestion plus a supported-list query after every event. A separate pass traces the peak Python heap during ingestion plus one query. Neither includes an API, database service, model, concurrent traffic or access-control overhead.

|Synthetic workload|Events|Prior cached graph ms|Original tables ms|Matched tables ms|New graph ms|
|---|---:|---:|---:|---:|---:|
|12 targets|91|1.42|0.82|0.32|0.33|
|96 targets|638|9.68|5.56|2.04|2.13|
|384 targets|2,603|48.75|30.78|10.06|10.93|
|One target, 512 paths with alternatives|1,792|417.61|16.52|5.90|5.94|
|One target, 512 paths with no valid match|1,792|177.15|138.62|127.61|5.43|

At 384 targets the original and new graphs took 273.85 and 74.14 ms for full snapshots after every update. The new graph used 1,955 KiB versus 2,491 KiB for the prior graph and 1,526 KiB for matched tables. The supported-list comparison gives the matched conventional implementation an 8% lower median time. Preserving all evidence paths still has a cost. In the no-match stress test, every review carried a discordant chain. Tables had to search the target bucket on each change. The reverse index avoided these repeated unsuccessful scans. This is a deliberately extreme example. Another conventional implementation could also adopt a reverse index. No claim of a novel algorithm follows from these results.

## Verification and external limits

[Detailed counts](verification.json) · [adversarial tests](test_safety.py) · [first mutation run](first-mutations.json) · [second mutation run](mutations.json)

The final matrix included 4,096 prior histories, 4,096 fresh histories drawn from the same 20 pattern generator, 2,000 earlier N-series scenarios and one dense stress history. All 213,924 prefixes matched on ordered support. Complete snapshots and witness paths agreed with the frozen graph. Independent SQLite queries and construction labels matched all final target sets. There were 1,272 fully supported histories and zero unsupported declarations among the other 8,921. All 207,964 distinct single-fact mask comparisons matched. These dependent checks establish software equivalence within the generator. They provide no patient-level sensitivity estimate.

Eleven of twelve in-memory faults were initially detected. A stale parent revision fault was masked because the reverse index independently checked the revision when a parent arrived late. A parent-first order isolated the check. All twelve were detected in the second round. Other tests covered conflicting versions in every arrival order, source isolation, shared branches, unordered versions, defensive copies and JSON history replay. No durability, multi-writer or crash recovery claim for this in-memory candidate.

The previous [clinician study](../validation/COORDINATOR.md) remains pending. Local replays use only fictional material and stored model outputs. No new clinician observations were generated. Real reviewers can evaluate fictional cases under an independently approved process. They must establish their own labels and outcomes. Automated tests cannot supply those judgments.

## Reproduction

Run from the research checkout. No third-party service or fresh inference is needed for the computational comparisons. The ZIP is a supplement requiring the source checkout.

```bash
set -eo pipefail
(cd publication/indexed && sha256sum -c SHA256SUMS)
bash publication/indexed/verify.sh
python -B -m publication.indexed.profile
python -B -m publication.indexed.bench
bash publication/run.sh
bash publication/reproduce.sh
```

Use commit 2a47614 for the primary timing design and 4393719 for the final design. Times and memory vary by host. The verify script compares archived decisions and hashes. The selected suite includes localhost API and MCP checks. The legacy replay used an isolated archive and produced pandas warnings about the existing numexpr and bottleneck versions. No dependencies changed.
