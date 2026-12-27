# Dense graph updates and exact ordered paths

This isolated research study uses fictional structured events. The outcome is support for one linked performed, reported and reviewed sequence. It does not authorize clinical use. The [frozen protocol](LOCK.md) pins the FactoredTables comparator from d2a96af80eba5f0652e037c48595f4291d6a2903. The prior 1.54% memory and 5.98% streaming differences are paired medians from [the previous experiment](../factored/summary.json).

## Findings

The original comparison passed both predeclared performance gates. On larger dense streams peak allocations were 6.95% lower and streaming took 3.22% less time than the pinned FactoredTables. Mixed reductions were 14.54% and 7.10%. Relative to the prior FactoredGraph, dense peak fell 9.19% and streaming took 13.85% less time. These are medians of paired within-input ratios, not differences between independent averages.

| Input | Pinned table bytes | Graph bytes | Pinned stream ms | Graph stream ms | Old export ms | New export ms |
|---|---:|---:|---:|---:|---:|---:|
| 1100001 | 18,493,424 | 15,792,456 | 565.11 | 532.26 | 1.7899 | 1.7432 |
| 1100002 | 18,522,016 | 15,850,888 | 572.46 | 531.80 | 1.7734 | 1.7699 |
| 1100003 | 18,576,168 | 15,876,080 | 576.64 | 525.33 | 1.8051 | 1.7780 |
| dense12288 | 8,386,016 | 8,280,844 | 95.04 | 88.32 | 0.0341 | 0.0814 |
| diverse | 8,386,016 | 8,280,844 | 94.41 | 89.22 | 0.0573 | 0.0937 |
| dense16384 | 12,323,648 | 11,292,852 | 132.27 | 128.44 | 0.0581 | 0.1226 |
| dense20480 | 14,338,880 | 13,342,044 | 172.53 | 166.97 | 0.0802 | 0.1648 |

**Trade-offs.** Median repeated dense export rose from 0.0581 to 0.1226 ms. Multiple sorted runs require multiple copy operations. Mixed export was essentially unchanged (1.790 to 1.770 ms). The largest stress retained all 10,240 supported proofs after 10,240 report retractions. No output was truncated. The single shifted-time probe reduced peak by 1.25% and streaming time by 5.50% against pinned tables.

The implementation changes transfer to conventional tables. When those tables received the same record and validation optimizations (DirectTables), the graph used 12.71% more peak and 6.15% more stream time in the dense paired comparison. On mixed workloads graph peak was 1.48% lower and stream time 0.34% higher. The tables answer a less demanding support-only query. No general efficiency advantage over storage-matched tables is established. The graph's additional output is the ordered, versioned proof set. If retrieval is unnecessary, the support-only baseline remains competitive. No tuning followed confirmation.

All 73,681 replay histories, including 12,288 fresh ones, matched at 1,747,959 prefixes and 1,697,668 single-fact masks. The performance inputs accounted for 470,522 separate updates. Regression checks passed, including the million-event restart replay of the historical ledger. That restart check does not qualify the new in-memory projection for persistence.

## Investigation and implementation

The old graph paid for reverse links, immutable path triples and ordering, while the tables maintained Boolean support. The graph allocated a separate parent tuple even on invalid or retracted rows. Two-version keys consumed an additional high-version dictionary entry. Insertion and retraction shifted a potentially long list of unrelated proofs. Measured times varied across reruns. The exact historical percentages are not constants.

1. [Development 1](dev1.jsonl) stored child IDs in singleton records. Copying and stripping the resulting tuples and handling promotion made this slower. Rejected.
2. [Development 2](dev2.jsonl) stores parent ID and version in separate slots. The highest revision for a pair follows from the two version values unless blocked. The separate high-version index starts on the third distinct variant. Same-revision disagreement and missing versions retain the existing blocking semantics. The projection preserves all source fields through the detached history API. Exact dictionary validation checks all 13 names and types without building a temporary set. Nonstandard containers and mismatches go through the historical validator, including missing or substituted fields.
3. [Development 3](dev3.jsonl) maintains large sorted proof lists in runs. Binary search over the runs' last triples selects the affected run. A 513th item triggers a split. Removal requires full triple equality. Empty runs disappear. A small remaining run returns to the original small-list representation. Full export joins already ordered runs into a detached list without sorting or reconstructing paths. During splits, moving directory entries still scales with the number of runs. Deletions can leave underfilled runs.

The [engine](engine.py) shares the new storage and validation changes with DirectTables to measure transfer. The development files use the order FactoredTables, FactoredGraph, DirectTables, DirectGraph for allocation arrays. No development adjustments used prospective events. Historical files and evidence remain in place.

## Method and scope

Three new mixed inputs each contain 12,288 targets. Three shuffled single-target inputs contain 12,288, 16,384 and 20,480 alternative paths. Half the reports are subsequently retracted. One supplemental run changes the observation window and shifts each chain by a distinct time interval, using the same 12,288-path structure. These are new seeds of known families. Four warmup passes precede eight rotated timings per arm. Streaming returns a complete detached support list on every update. Final-only reads once. The primary peak covers ingestion and a final detached ID list under tracemalloc. An extra peak includes one complete proof export. Prebuilt inputs, process RSS, network transport and persistence are outside those measurements. A separate build measures first export and nine subsequent exports after warmup. Percent changes use the median of within-input ratios, not the ratio of medians. Shared-host timing observations are descriptive.

[Replay](checks.json) compares IDs at every prefix against both tables, and full paths and snapshots against FrontierGraph. It tests final truth, independent SQL joins, history, reverse duplicate replay and evidence removal. Timing workloads add their own per-update ID checks, sampled paths, final history equality across all arms, grouped masks and minimum masks. [Focused tests](test_edges.py) include skipped and conflicting revisions, 720 input permutations, split and collapse, ownership, invalid fields and patient isolation. Fault checks cover [join conditions](mutations.json), [record and removal errors](faults.json), two revision mutations and [block corruption](block_faults.json). Passing these tests cannot exclude shared implementation or generator defects. No third-party inference, patient data, service changes or clinical activation were used.

## Reproduction

Use the repository root. Run timing separately on an idle host. The benchmark prints fresh observations to standard output.

```bash
bash publication/edges/verify.sh
python -B -m publication.edges.bench
bash publication/indexed/verify.sh
bash publication/reproduce.sh
bash publication/run.sh
```

[Paired summary](summary.json) · [All timings and workload hashes](benchmarks.jsonl) · [Receipt](receipt.json) · [Checksums](SHA256SUMS)
