# When all visible sources omit a correction

**Research projection only.** No EHR access, deployment, patient interaction or clinical authorization. This is a software test of structured record transfer. The local [specification](LOCK.md) and [expected labels](design.csv) precede the new implementation. The continuity experiment is supplementary.

## Why 72 unsafe paths survived

The [individual discrepancy ledger](evidence/audit.json) reconstructs the 144 prior shared-loss conditions from the frozen generator. A complete source contains a fact that changes eligibility, but the exported records and the second inventory are both made after that fact is lost. They agree. The prior engine then sees an eligible old sequence. A same-count substitution can present the same sequence without changing the event count.

| Hidden change | Cases | Why the previous sequence is inadmissible |
|---|---:|---|
| Withdrawal | 12 | Highest version voids an earlier record |
| Same-version collision | 12 | No unique authoritative highest variant |
| Unknown version | 12 | Newness cannot be established |
| Reassignment | 12 | Old target or parent no longer matches |
| Late amendment | 12 | Updated linkage invalidates the sequence by cutoff |
| Equal-count substitution | 12 | The visible valid record replaced an invalid source record |

There were 24 errors per stage. In 36 of 72, another valid path still supported the same target. All 72 errors map to **only four distinct visible input hashes**. Treating the discrepancies as independent patients would be misleading. Adding simulated independent origin receipts to these same cells yielded zero spurious paths, preserving 168 of 204 valid paths versus 180 previously. All 36 withheld paths remain unresolved, not completed. No changes were made to the old receipts.

## Engineering change

[Origin capture](policy.py) emits sequence numbers, logical keys and content digests for fictional events before the simulated loss. A separately held checkpoint commits the partition and cutoff, epoch, count and ordered chain head. Entries do not contain clinical truth labels. Every discrepant key is excluded before selecting revisions. The result is checked to be a subset of the prior two-source policy. A receipt can block a path but cannot establish one. The old graph, source partitions, stage checks, evidence and revision rules remain unchanged. The original input is never overwritten.

The conservative research entry point is [guarded_read](continuity.py). No custody provider is configured. It holds the packet on unavailable or unverified provenance, invalid sequence, stale or missing expected checkpoints, or a broken prior prefix. A new epoch here means another export of the same fixed event scope. Changes to the observation window and history compaction require separate contracts. A real entry point would need authenticated custody, capture completeness, independent source architecture, revocation and durable monotonic checkpoints outside the data delivery channel. Hashes alone provide none of those assurances.

The [notice reader](notices.py) requires canonical English or Korean fields, native stage and status labels, explicit identities, exact values and one-to-one agreement with the structured packet. It withholds unsupported text. It does not interpret arbitrary narrative reports, translated prose or scans. Original fictional strings can be regenerated from [cases.py](cases.py) and render() and checked against each [paired text hash](evidence/decisions.jsonl).

## Frozen confirmation

The new set comprises 1,536 fictional histories, presented twice in controlled English and Korean formats. The factorial generator crosses 16 patterns with three stages, two alternative-path conditions, two unrelated-target conditions and eight fixture variations across four procedure labels. These are new histories from project-authored templates. They inherit concepts from the earlier challenge. There were 9,984 notices per language and zero paired disagreements. No inference about language proficiency follows.

| Condition | Spurious paths | Spurious targets | Valid paths retained / 2,112 | Missed supported targets / 1,824 | Flagged packets |
|---|---:|---:|---:|---:|---:|
| Previous two-source agreement | 768 | 384 | 1,920 | 96 | 0 |
| Additional complete pre-loss capture | 0 | 0 | 1,824 | 144 | 1,056 |
| Capture shares the omission | 768 | 384 | 1,920 | 96 | 0 |

[Raw counts](evidence/summary.json) use each history once. The complete capture result is conditional on extra information. The 288 valid paths withheld comprise 96 missing facts, 96 observed conflicts introduced in transfer and 96 harmless lost older versions. The last group accounts for the additional 96 withheld paths versus baseline. Reconciliation flags are a workload cost. In 3,072 additional missing or truncated log checks the result was a hold. Reverse duplicate input delivery preserved the scoped decisions. A conventional join and SQLite agreed on retained targets. The exact path reference used the hand-specified family rules. The generated notices and parser share vocabulary, and the source log was simulated from the complete fictional record. These are conformance tests without evidence of real-world accuracy, superiority or improved care.

## Supplementary rollback experiment

A [separate boundary check](boundary.py) ran the guarded entry point on all 3,072 language presentations with a simulated trusted prior prefix and reproduced the expected scoped paths. Repeating them without a custodian caused holds throughout.

[Continuity results](evidence/continuity.json) concern only the 768 positive error challenges. A trusted previously complete capture followed by an incomplete export caused all 768 packets to be held, suppressing all 768 spurious and all 768 valid paths in these packets. Unverified lineage also caused full holds. This is loss of availability, not recovery. If the same correction is absent from every observation including previously trusted records, the unobservable change still escapes in all 768 examples. A name, extra vote or matching hash does not solve this. In that situation the records with and without the original correction have identical visible inputs. Only evidence outside that failure boundary can distinguish them.

## Reproduction

Run `bash publication/origin/verify.sh` from the checkout or extracted research package root with Python 3.11 and pytest. It checks hashes, compares all fresh decisions byte for byte in a new temporary workspace, and runs focused regression tests. The full repository also supports `bash publication/run.sh` and `bash publication/reproduce.sh`. See [receipt](receipt.json). External replication, clinician-authored documents, clinician comparison and oversight remain pending.
