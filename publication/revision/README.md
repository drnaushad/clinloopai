# Revision reconciliation under incomplete evidence

Offline research only. [Design lock](LOCK.md) · [Frozen labels](design.csv) · [Verifier](policy.py) · [Raw counts](evidence/summary.json) · [Verification receipt](receipt.json)

## Historical investigation

The runner scans the previous 6,144 histories, checks each source hash and prior result against its original ledger, and selects all 1,536 with withheld support. Each has one withheld path. An alternate valid path still supports the same target in half the histories, explaining the 768 missed targets.

|Original error family|Paths|Missed targets|Additional evidence simulated|Paths recovered|
|---|---:|---:|---|---:|
|Incomplete first reissue|384|192|Complete next export under continuous custody|384|
|Unresolved contradictory copy|384|192|Exact transport artifact disposition|384|
|Older version in place of current event|384|192|Explicit supersession, same event fields apart from version|384|
|Possible later withdrawal|384|192|No reliable resolution|0|

The [historical replay](evidence/historical.jsonl) is a counterfactual analysis. The extra observations were supplied by the simulation. Historical records and prior evidence remain unchanged.

## Decision boundary

The first reader remains authoritative on its accepted paths. A retry can add a complete performed, reported and reviewed path only under the original registered snapshot. The verifier checks the patient and source context, exact notices, both transport inventories, immutable event log, registry and successive checkpoints. Each decision binds the original export, first replacement, retry and log. Every discarded observation needs its own exact decision. A superseded observation must have a strictly lower known version and otherwise identical content. An erroneous withdrawal copy must match an already present positive event at the same version. A genuine new source revision needs a separate assessment. Invalid additional evidence preserves prior decisions and flags. No clinical action runs.

## Why later withdrawals stay blocked

[Paired counterexamples](evidence/twins.json) hold visible evidence fixed and change whether the later withdrawal is genuine. In the genuine-withdrawal worlds, overriding the block would introduce 384 historical and 480 fresh invalid paths, producing 192 and 240 unsupported targets respectively. The reader accepted none, even when supplied with an erroneous simulated artifact or supersession decision. These are repeated conditions on existing cases, excluded from cohort denominators. Resolving these cases needs an authoritative account of the later event, including its disposition and subsequent revision history. Majority agreement or a retry of an older export cannot establish that history.

## Fresh cohort

The [fresh ledger](evidence/fresh.jsonl) contains 8,640 distinct fictional histories in 18 scripted families. Each was evaluated in English and Korean and counted once. Both renderings produced identical decisions. There were 14,400 reference paths and 11,520 distinct history-target pairs.

|Arm|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|9,600|4,800|2,400|0|
|Retry alone|10,560|3,840|1,920|0|
|Retry and available simulated decisions|12,000|2,400|1,200|0|

The paired reduction in withheld paths and missed targets was 50%. All 7,680 flags remained. No review-time benefit was measured. Five families contributed 480 withheld paths and 240 missed targets each. An incomplete retry needs complete source data. An unsigned archive link needs explicit supersession evidence. Changed historical content needs source reconciliation. A pending collision needs a specific disposition. A later withdrawal needs a new authoritative history.

This measures a reader with additional simulated information. It does not isolate an algorithm-only improvement. The balanced fault frequencies are artificial. Controlled bilingual notices cannot establish free-text extraction quality. The sources and decisions share a simulator. No independent institution or clinician supplied evidence. When every feed omits the same withdrawal, a negative control still produces unsafe support. No clinical qualification follows.

## Reproduction

From the repository or extracted bundle run `bash publication/revision/verify.sh` with Python 3.11 and pytest. The script verifies file hashes, focused cases, [seven mutations](evidence/mutations.json), counterexamples, independent ledger recount and byte replay. The full repository supports `bash publication/run.sh` for selected regressions. Repeated runs write only to a fresh scratch directory.
