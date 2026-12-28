# Reassessing linked paths across separately rooted timing approvals

Fictional offline study. [Frozen design](LOCK.md) · [Reader](policy.py) · [Historical causes](evidence/historical.json) · [Counts](evidence/summary.json) · [Stress replay](evidence/audit.json)

## Historical investigation

The [preceding study](../fragments/README.md) had 51,456 held paths across 30,720 histories. The full pinned replay and per-target recount confirm 7,680 premature events, 7,680 delayed results, 11,520 unresolved withdrawals, 11,520 absent joint decisions and 13,056 additional paths linked to those disputes. A path requires an exact performed, reported and reviewed version chain. Targets count once per history even when several paths are held.

Of 29,304 missed targets, 12,300 lose support under conservative timing and withdrawal assumptions. Of the remaining 17,004, only 7,620 had no underlying dispute except missing joint authority. Even if every such approval were valid, at most 11,244 paths on those 7,620 missed targets could be reconsidered. The other 9,384 have an alternative supporting path in that reconstruction but remain linked to a timing or withdrawal dispute. No added approvals are assumed. No historical recovery is claimed.

## Independent receipt ancestry

The earlier implementation checks joint fragments against one shared audit and date document. Two edits of different events can have separately issued availability audits. Each date decision then names its own audit and each joint decision names both ancestors. Combining the decisions under one parent would change the evidence they refer to. Processing only one root leaves the other event unresolved.

The timing-only research reader validates up to 16 roots, each covering one exact predecessor and successor. It checks original, reissued and retry snapshots, pins providers and verifies the role, pair, time changes and complete ancestry within each branch. Original event digests and parent hashes remain unchanged. An event key cannot appear under two roots. Both versions must satisfy the existing chronology checks. A two-field change without joint authority remains disputed. Unresolved versions propagate through keys, parent links, chains and targets before reassessment. No support is added unless the full version-specific path is independently corroborated. Existing verified paths and review flags persist. The reader does not issue approvals or close a care pathway.

## Study boundaries

Controlled English and Korean event notices share structured source fields. Agreement checks the paired decisions, not general medical language understanding. Five layouts range from three distinct targets to three paths on one target. Each history is counted once. The frozen generator includes forward and reverse corrections, missing approvals, chronology failures and withdrawals. Timing, distribution and translation patterns are artificial. The graph engine is shared with the adverse replay, while its chronology and source reconstruction are checked separately from the reader. Providers simulate trusted independent authorities. Hash equality alone cannot establish authority or prove a missing correction never existed. No external clinical validation, deployment or workload improvement is implied.

## Reproduction

From the extracted archive run `bash publication/branches/verify.sh ledgers` with Python 3.11 and pytest. Add `--replay` for a deterministic eight-worker rebuild of all decisions. The raw historical hold ledger is pinned by the preceding study. Use distinct history and target pairs with target_missed equal to one in the CSV. The full checkout runs `bash publication/run.sh`. The focused tests include altered roles and keys, mismatched parents, overlapping roots, provider mutation and failed calls. Six development mutations challenge chronology, absent authority, stale binding, overlap, transitive blocking and loss of recovery.

## Results on identical fresh inputs

33,280 histories provide 99,840 reference paths and 66,560 history-target pairs. The comparator pools all paths verified separately by the earlier reader. This is stricter than using the first timing branch alone.

|Method|Retained|Withheld|Missed targets|Flags|
|---|---:|---:|---:|---:|
|First branch|20,357|79,483|48,110|33,215|
|All previous results pooled|29,445|70,395|39,715|33,215|
|Joint graph reassessment|36,816|63,024|36,556|33,215|

Of 28,080 histories with multiple timing roots, 3,510 improved over pooling. Withholding fell 10.47% and target misses fell 7.95%. All gains arose in shared-target layouts. Three distinct targets showed zero incremental benefit. No prior proof was lost, no credit exceeded the adverse reconstruction, and no controlled language decision differed. Every scripted eligible proof was retained. That ceiling is conditional on the generator and should not be interpreted as proof of generalization.

Remaining holds comprise 12,480 each for early events, delayed results, missing joint approvals and possible withdrawals, plus 13,104 linked disputes. Among the missed targets, 18,135 lose all support in the adverse reconstruction and 18,421 have possible support but unresolved evidence. Neither the number of flags nor clinical workload was reduced by this study. Raw loss counts between the old and fresh workloads are not a trend because the fault mixes differ.
