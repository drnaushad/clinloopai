# Verified evidence paths in a compact synthetic graph

Research only. The outcome is support for an explicitly linked performed → reported → reviewed sequence. This does not establish completion of any broader clinical pathway. These synthetic experiments do not measure patient benefit, clinician accuracy, language understanding or production behavior.

## Results

All frozen primary criteria passed for the research projection. The previously reported 0.53% overhead against OrderedTables reversed on the development case and on every larger dense input. The new packed tables remain a stronger memory control.

| Median of input medians | Original tables | Earlier FrontierGraph | Previous CompactGraph | Packed tables | WitnessGraph |
|---|---:|---:|---:|---:|---:|
| Mixed peak bytes | 34,575,488 | 38,577,808 | 33,880,464 | 14,915,640 | 14,727,760 |
| Mixed stream ms | 487.74 | 449.31 | 437.50 | 382.18 | 397.96 |
| Mixed first export ms | unavailable | 3.119 | 14.829 | unavailable | 1.765 |
| Mixed repeated export ms | unavailable | 2.939 | 13.789 | unavailable | 0.991 |
| Dense peak bytes | 9,096,480 | 10,425,872 | 9,019,272 | 3,345,136 | 3,453,792 |
| Dense stream ms | 64.03 | 49.39 | 49.37 | 52.31 | 48.76 |
| Dense first export ms | unavailable | 0.949 | 2.662 | unavailable | 0.0123 |
| Dense repeated export ms | unavailable | 0.928 | 2.590 | unavailable | 0.0065 |

Median paired reductions against the original tables were 57.40% peak and 18.41% stream time on mixed streams and 62.03% peak and 23.85% stream time on dense streams. Repeat exports took 92.82% less time on mixed inputs and 99.75% less on dense inputs versus CompactGraph. These are detached in-memory tuple paths, excluding network, file serialization and user interface rendering. Cold export also improved. 223,191 timing-workload updates were checked separately from the smaller-history replay.

Against packed tables the graph used 1.11% less memory on mixed inputs and **4.37% more memory on dense inputs** (range 3.25% to 10.71%, rounded). Retaining exact alternative witnesses, reverse links and ordering costs memory. Packed tables only maintain supported IDs. The graph used less streaming time in two of three inputs in each family against this stronger control. At 4,096 paths the new graph took 47.01 ms versus 45.87 for packed tables and 46.73 for CompactGraph. At 5,120 it took 56.26 versus 67.41 and 59.23 respectively. The discordant case took 30.87 ms versus 2,786.81 for packed tables and 5,098.55 for original tables. Unsuccessful scans magnify the benefit of indexed reassessment there. No uniform speed or memory dominance is established. Maintaining large ordered lists can still require linear shifts on insertion or removal. These data support a time and memory trade-off for evidence-bearing workloads. Much of the memory gain transfers to conventional tables.

## Why the costs appeared

The compact predecessor stored a large set of successful review IDs in dense cases. That set retained space after retractions. Every full export then resolved all those leaves against the active version store, rebuilt the three-part tuples and sorted them again. A development replay of 2,304 paths reproduced 5,086,584 bytes against 5,060,040 for ordered tables. It took 1.41 ms to export versus 0.13 ms for the earlier materialized graph in that run. Timings vary by run.

[Implementation](engine.py) validates the complete input before using partition-local storage. The source site and patient come from the validated immutable-by-ownership context, and each logical key comes from the version index. Fixed-position immutable rows retain the other ten fields, including a detached parent pair. History restores the public row schema with a new mutable parent list. Two distinct variants share a pair before promotion to version buckets on the third distinct row. Unknown versions remain blocking. Equal-revision disagreement stays unresolved until supported by a newer unambiguous revision.

Only a verified path enters the result index. It shares exact immutable report and action references with the row store. An empty target retains its bucket. One path is stored directly. Alternatives use a leaf lookup and a sorted list, maintained together on insertion, replacement and retraction. Each export creates a detached dictionary and lists. Counterfactual masks query the same proof index. No result depends on an earlier export or a mutable caller-owned cache.

## Development ledger

The [protocol](LOCK.md) predates the changes. Development used only historical workloads and constructed cases. The four raw development files record the same 2,304-path and 3,072-target inputs.

| Local revision | Design | Evidence |
|---|---|---|
| 92567f1 | Factor partition constants, maintain ordered proofs | [1](dev1.json) |
| 7e2d045 | Try deferred sorting with invalidation. Rejected because first reads still sort | [2](dev2.json) |
| 6211e7d | Immutable positional events, eager ordering and matched tuple joins | [3](dev3.json) |
| cecdc91 | Specialize two-revision history in both packed implementations | [4](dev4.json) |

## Evaluation and interpretation

Three new 8,192-target mixed streams use unseen seeds from the prior generator. Three single-target stresses rename keys and chains and shuffle intact triplets and later retractions at 3,072, 4,096 and 5,120 paths. Half the reports are retracted. One more 3,072-path stress breaks all review chains. These workloads are fresh variants of known structures, not independently authored reports. The discordant case is separate because repeated unsuccessful existence scans have very different costs.

The baseline OrderedTables and the new PartitionTables return supported IDs. Only the three graph methods expose all witness paths. PartitionTables shares the final packed history and uses a direct per-target existence join. Comparisons against it test whether a general storage optimization explains an apparent graph advantage. Streaming reads the full ID list after each event. Final-only reads once after ingestion. Each cell rotates five arms for four warmups and eight timed observations. The rotations are not perfectly balanced. Full export uses a separately rebuilt graph, one cold observation, one more warmup and nine timed exports. Allocation peaks are traced separately during construction and final ID read, excluding prebuilt rows. Export peak includes construction plus a full export. These are Python allocation measurements, not process RSS or database size. Percentages are medians of paired per-input ratios. Timings on a shared host are descriptive.

## Verification

[Replay](checks.json) covers 51,153 histories including 8,192 fresh histories. Across 1,203,560 prefixes the candidate agreed with both table controls on supported IDs and with FrontierGraph on snapshots, support and all paths. Final states matched expected and SQL results. There were 6,224 fully supported histories. The replay also checks history, duplicate reverse ingestion, minimum masks and 1,168,967 individual evidence removals. The larger timing cells check each ID result, periodic and final paths, final snapshots and history, grouped masks and minimum masks separately.

[Tests](test_witness.py) include detached multi-path exports, reference isolation, shared versions, collisions, cyclic links, fan-out, retractions, three or more revisions and 720 operation orders with repeated submissions. [Twelve injected faults](mutations.json) plus two separate version-index mutations were detected. Shared validation code and synthetic generators limit the independence of these comparisons.

## Reproduce

Use the checkout root. The verification script checks hashes and deterministic replay. Timing runs emit fresh observations and can take several minutes.

```bash
bash publication/witness/verify.sh
python -B -m publication.witness.bench
bash publication/indexed/verify.sh
bash publication/reproduce.sh
bash publication/run.sh
```

[Timing data](benchmarks.jsonl) · [Summary](summary.json) · [Receipt](receipt.json)
