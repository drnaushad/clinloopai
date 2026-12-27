# Dense memory and exact evidence retention

Synthetic single-writer research. The [predeclared comparison](LOCK.md) uses the exact PartitionTables from 5e45baebe6cf46eea1a1aeb251d1cf0c6c919363, the implementation behind the prior 4.37% gap. [Timing receipt](benchmarks.jsonl) contains generation hashes, counts and per-arm observations. [Summary](summary.json) includes all comparisons.

## Confirmation results

The prior 4.37% excess was reproduced on the historical inputs. The graph used less traced memory and streamed faster than the pinned packed tables on every new input. All primary criteria passed.

| Median paired change vs pinned packed tables | Dense | Mixed |
|---|---:|---:|
| Ingestion peak | −10.70% | −12.39% |
| Time including all intermediate reads | −16.31% | −9.48% |
| Time with only final read | −18.85% | −19.95% |

Against the previous WitnessGraph, the graph reduced median paired peak by 12.99% dense and 9.88% mixed. Median repeated evidence export was 0.03064 ms for dense workloads and 1.41588 ms for mixed. Paired export times fell 4.17% and 3.36% respectively. This small timing difference should not be treated as evidence of export superiority. One input in each family regressed, by 9.55% at 8,192 alternatives and 0.49% for mixed seed 1010003. Timing checks covered 319,946 updates. In the supplemental shifted-time run the graph still used 4.19% less peak and 16.33% less time than pinned tables.

**Transfer check.** Giving the conventional tables the same representation and validation changes reduced their memory too. Against these FactoredTables, the graph used 1.54% more peak and 5.98% more streaming time on the dense median paired comparison. At 6,144 alternatives the memory difference was +9.72%, at 8,192 it was −0.35% and at 10,240 it was +1.54%. On mixed streams it used 4.05% less peak and 0.78% less time. The faster table-only option lacks evidence paths. These results establish improvement relative to the named baseline and do not establish universal graph superiority.

The 61,393-history replay matched 1,451,424 intermediate states and 1,409,732 evidence removal queries, including 10,240 fresh histories with 247,864 updates. There were 7,398 fully supported histories. No measured loss of evidence or supported IDs occurred.

## Source of the previous gap

The archived WitnessGraph kept a reverse dependency index, an ordered list of immutable proofs, and a second map from review key to proof for multi-path targets. PartitionTables kept supported IDs and performed existence joins. On the historical 5,120-path workload, the prior graph used 4,119,648 traced bytes versus 3,947,320 for packed tables. The additional dictionary was still allocated after half the reports were retracted. A historical allocation trace attributed [51,904 bytes](profile.json) to that map on this input.

[Development round 1](dev1.json) removed redundant fields. The graph used 3,628,288 bytes on that workload. [Round 2](dev2.json) also removed the multi-path lookup and separated invalidation from positive verification, reaching 3,576,168 bytes. These are development workloads from the previous study. New confirmation inputs were frozen before either iteration.

## What changed

* [Projection](engine.py) validates the full input before factoring. Within each source site and patient, a valid matching episode and action can be recovered from the owned context. An event with identical occurrence and knowledge days uses six fields. A delayed event stores both days in seven fields. Invalid or mismatched records retain all ten values, remain in history and cannot contribute support. Missing fields are rejected. Arbitrary timestamps are retained without relying on repeated synthetic dates.
* Removal follows the exact old action, report and review references. Binary search locates the sorted triple. A match is required before deletion, including for competing reviews. Only eligible new edges can establish support. The reverse version index and detached ordered exports remain intact. Sorted list shifts still have linear worst-case cost. Export does not require rebuilding, consulting an LLM or reinterpreting report text.
* FactoredTables uses the same row representation and direct validation with a conventional existence join. It tests transfer of the storage improvement. Both tables return IDs only. The graphs also maintain all evidence paths, snapshots and evidence removal queries.
* The optimized scalar validation keeps the prior field set, strict types, positive revisions, time ordering, patient, site and cutoff checks. [Differential tests](test_factored.py) cover malformed values, missing fields, late evidence, detached history, multi-path retractions, cycles, conflicts, fan-out and 720 revision permutations. Future changes to the underlying event contract must be reflected here.

## Method and boundaries

The confirmation streams use three previously unseen 10,240-target seeds and three randomly ordered dense workloads with 6,144, 8,192 and 10,240 alternatives. Each dense input retracts half its reports. A supplemental 6,144-path input gives each triplet a distinct time shift with a correspondingly extended observation window. It is paired with its source workload and is not a fourth independent sample. These are fresh generated structured events from the same families, without clinician labels or real clinical records.

The benchmark checks support on every update, periodic and final paths, history, snapshots and masks. Four warmup passes precede eight rotating timed passes for streaming and final-only ingestion. An independent measurement records the first detached path read and nine repeated reads after warmup. The main memory measure is peak Python allocation traced during ingest and a final ID read, excluding prebuilt inputs. Additional peak measurements include a complete proof export. These are not RSS, serialized payloads or persistence costs. Ratios are paired within each input before taking the median. The small set of host-specific timing observations does not support statistical or clinical superiority claims.

The [differential replay](checks.json) includes all 51,153 past histories plus 10,240 new ones. It checks exact prefix results against tables, full paths and snapshots against the earlier FrontierGraph, final construction truth, SQLite, history, reverse duplicate replay, minimum masks and individual evidence removals. [Twelve injected faults](mutations.json), two revision mutations in the focused tests and [four new fault challenges](faults.json) probe these safeguards. The compared implementations share some code and synthetic generators. The outcome here is support for a performed, reported and reviewed sequence only.

## Reproduction

From the research checkout, run the following commands. Repeating the benchmark produces new timing observations. Keep those separate from the recorded data.

```bash
bash publication/factored/verify.sh
python -B -m publication.factored.bench
bash publication/indexed/verify.sh
bash publication/reproduce.sh
bash publication/run.sh
```

[Verification receipt](receipt.json) · [File hashes](SHA256SUMS) · [Prior study](../witness/README.md)
