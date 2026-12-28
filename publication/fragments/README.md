# Joint approval fragments on linked revision histories

Offline fictional research. [Frozen design](LOCK.md) · [Reader](policy.py) · [Historical audit](evidence/historical.json) · [Paired results](evidence/summary.json) · [Adverse replay](evidence/audit.json)

## Where the original losses occurred

The [prior replay](../mixed/README.md) reproduced 25,920 held paths and 17,184 missed history-target pairs across 25,200 histories. Each path requires a performed event, result and review with exact keys, versions, parents and target. Labels describe the fictional complete history. In the adverse reconstruction, 8,316 missed targets lose all support when using earliest event times, latest availability and possible withdrawals. The other 8,868 remain withheld under the authority and connectivity rules.

There were 5,040 paths each with premature events, delayed availability, unresolved withdrawal and absent joint authority. A further 5,760 were connected to a disputed target. Of the 17,184 missed targets, 2,520 had one absent joint approval alone, 84 had two, and 1,440 had a missing approval plus one connected path. Thus even if all those approvals were legitimately supplied, at most 4,044 targets and 5,568 paths in those missed targets could qualify by that mechanism alone. No historical permissions were filled in. The recorded candidate already reached the prior scripted ceiling.

## What changed

Two different events on one target can each have a correction to both event time and availability. If the joint approvals arrive separately, a single receipt leaves the other event disputed. Even combining the resulting path lists misses the shared dependency. The new reader checks at most 16 receipt fragments and 256 decisions, binding each to the same scope, revision snapshot, availability audit and event-day approval. It rejects overlapping event keys. It materializes a temporary decision list and invokes the frozen graph checks before allowing additional credit. Original receipt digests remain distinct from the internal view digest. The first result survives if composition fails. This assumes trusted, simulated providers and a complete upstream snapshot. Receipt hashes do not authenticate an issuer.

## Verification

From the extracted archive use Python 3.11 and pytest with `bash publication/fragments/verify.sh ledgers`. Add `--replay` for the eight-worker bilingual run. The selected repository regression command is `bash publication/run.sh`. The prior research archive permits full historical reconstruction. This archive carries the pinned prior hold CSV and the new raw ledger. A history-target is missed if none of its exact paths is retained. Deduplicate rows by history and target when counting misses.

The initial development test exposed an invalid set conversion for nested path lists. Exact path comparisons now preserve list structure. Removing the duplicate check initially survived because the downstream reader also refused repeats. An added test checks rejection before projection. The final mutations cover stale bindings, wrong roles, duplicate projection and loss of recovery.

## Paired comparison

Each of 30,720 fictional histories has three paths and one to three targets. Across 92,160 paths and 61,440 target instances, the first receipt arm held 59,421 paths and missed 34,481 targets. Taking the union of independently verified paths across all individual receipts is a stronger comparator. Both comparisons use the same underlying observations.

|Arm|Retained|Held|Missed targets|Review flags|
|---|---:|---:|---:|---:|
|Individual results pooled|37,104|55,056|30,792|30,660|
|Joint graph reassessment|40,704|51,456|29,304|30,660|

Pooling was sufficient when all three targets were distinct. Every gain beyond pooling arose in shared-target histories. Reassessment gained 1,296 paths when all three targets matched and 768 for each of the three two-target layouts. Overall the relative reductions were 6.54% for holds and 4.83% for misses. Both controlled language renderings agreed on all histories. No workload reduction was demonstrated.

The generator deliberately stresses shared targets, fragmentation and adverse timelines. The split and both labels exercise the same kind of double timing change and receive extra weight. Raw losses across cohorts cannot be compared as a trend. The exercise tests structured graph reconciliation, not free-text comprehension, clinical effectiveness or independent institutional authority. No inference or treatment action was enabled.

The initial recount compared the joint document binding with its root ticket. The corrected audit reconstructs the ticket, availability and event-day documents, then derives the joint binding and verifies each fragment and view digest. No raw decisions or reference labels changed.

Of 11,520 histories with separate approvals, 1,632 improved beyond pooling. The adverse replay found zero unsupported or lost proofs. Remaining holds comprised 7,680 premature events, 7,680 delayed results, 11,520 unresolved withdrawals, 11,520 missing joint approvals and 13,056 connected disputes. All paths meeting the scripted evidence ceiling were retained. Among 29,304 misses, 12,300 targets lost support in the adverse world and 17,004 remained withheld despite a possible supporting path. They require additional independent evidence before reassessment.
