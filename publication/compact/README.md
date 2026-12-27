# Compact version-aware hypergraph

Research code only. Generated finite events represent a performed action, a report and a review. Support applies to that linked sequence only. There are no patient records or clinical labels. No application, API, deployment, LLM or clinical policy was changed.

## Confirmation results

Three new 7,168-target streams contained 147,735 updates in total. Both primary criteria passed in each stream. Counts below include every event and method. Medians are across three workload medians. Paired changes are calculated before aggregation, so they can differ from the ratio of the displayed medians.

| Measure | Ordered tables | Prior graph | Compact graph | Median paired change vs tables |
|---|---:|---:|---:|---:|
| Peak traced bytes | 29,065,616 | 32,925,840 | 28,585,704 | −1.65% |
| Stream ms | 352.92 | 323.88 | 300.08 | −14.26% |
| Final only ms | 235.59 | 214.40 | 192.05 | −20.38% |
| Export all witness paths ms | unavailable | 1.77 | 8.87 | unavailable |
| Peak bytes including witness export | unavailable | 33,560,600 | 30,110,760 | unavailable |

The compact graph saved 13.2% of peak traced memory compared with the prior graph at this size. It performed more checks on arriving reviews but allocated fewer objects. Exporting all witnesses cost about five times as much elapsed time, with 10.3% lower peak than the prior graph. Consider the read mix before choosing this projection.

In the separate single-target test with 2,304 competing paths, the compact graph took 23.12 ms versus 27.00 ms for tables and 22.81 ms for the prior graph. Its peak exceeded tables by 26,568 bytes (0.53%). For discordant paths it took 21.49 ms versus 2,768.91 ms for tables, with 2.07% lower peak. The large discordant advantage is specific to repeated unsuccessful existence joins. No universal memory or speed advantage follows.

## Allocation diagnosis

[Development allocation traces](dev1.json) reproduce the earlier gap on 3,072 targets. Ordered tables used 12,541,976 bytes and the prior graph used 13,936,872, up 11.1%. The original graph separately stored parent revision tuples (567,280 bytes), witness allocations (538,208 bytes), a map of active rows (415,088 bytes) and other indexes. These are allocation sites, not independent causal savings. Both algorithms use the same validated history. Copying event dictionaries accounts for about 9.1 MB in each.

[CompactGraph](engine.py) consults the existing single-row or highest-revision store directly. It excludes blocked, versionless and ineligible rows. Only successful review IDs are retained per target. Witness paths are reconstructed on demand using the exact parent IDs and versions in the graph-owned history. The primary index keeps a single child directly and promotes shared parent keys to version buckets. After detaching a link, a lone remaining child can use the direct representation again. A revision change invalidates affected descendants. Only a validated two-link join can establish support. Ordering, input validation, isolation, version conflict handling and history ownership use the same base as the matched tables.

## Development and confirmation

The [first protocol](LOCK.md) was frozen before development. The first implementation reduced peak allocations by 3.4% and elapsed stream time by 6.8% relative to tables at 6,144 targets (median paired ratios). Its key-only reverse index rechecked unrelated revisions. A separate constructed [stress case](stress.py) with 512 reviews pointing to 64 revisions exposed 67,072 checks against 1,024 for the prior graph. [Follow-up criteria](FOLLOWUP.md) were frozen before changing the index. Version buckets reduced this to 1,536 checks, including 512 checks on arrival before the parent existed. All 581 prefix states matched, including collisions and unknown revisions. This stress test is development evidence.

## Equivalence and scope

[Final replay](verification2.json) covers 42,961 histories, including 22,481 historical, 16,384 first-stage and 4,096 further fictional histories. All 1,005,979 prefixes matched on support, graph snapshots and witnesses. All final states agreed with construction expectations and the separate SQLite query. There were 5,230 fully supported histories. All 977,123 single-fact removal checks agreed, as did reverse duplicate ingestion, minimum masks and history. The initial receipt pools its new cases with the old 4,096 named fresh. The final receipt separates them. Never add rounds together. [Twelve mutations](mutations2.json) and [two additional version faults](test_compact.py) were caught. Passing differential checks cannot exclude shared generator or shared validation defects.

Timings use prebuilt fictional events and the existing matched OrderedTables, FrontierGraph and CompactGraph. Each stream is read after every update. Final-only runs read once. The prior runner collects 9 timed runs per algorithm in rotating order after 4 warmups. Reported percentage changes use median within-input ratios across the three seeds. Python tracemalloc separately measures ingestion plus the final detached result, excluding input generation. It does not measure process RSS. Full witness export measures creation of a detached path dictionary, separately from result reads, and export peak includes ingestion. The tables return supported IDs only. Timings are descriptive on a shared host. Some first-stage timing overlapped independent correctness checks. Both rounds reuse the historical generator with new seeds and sizes. These experiments do not establish performance on different report families, live workloads, concurrent writes or patient outcomes.

## Reproduction

From the research checkout, run the following commands. Timing draws vary. Keep fresh timing files separate.

```bash
bash publication/compact/verify.sh
python -B -m publication.compact.bench
bash publication/indexed/verify.sh
bash publication/reproduce.sh
bash publication/run.sh
```

The initial implementation, check and benchmark sources are at a64318b0250b1586c873d54ae37991cde4b541b2. The confirmation implementation is at ba6cc6eccdbb80c297b4ff2cd50c7aed879d6216. See [raw first-stage measurements](benchmarks.jsonl), [confirmation](benchmarks2.jsonl), [paired summary](summary.json) and [receipt](receipt.json).
