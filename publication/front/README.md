# Mixed timing decisions and withheld-path audit

Offline fictional study. [Precommitted design](LOCK.md) · [Generator](cases.py) · [Reader](policy.py) · [Counts](evidence/summary.json) · [Receipt](receipt.json)

## Why 24,768 paths and 16,128 targets remained withheld

The replay checked all 20,736 previous source hashes and final decisions. The 15,552 selected histories have 46,656 exact reference paths and 36,288 history-target pairs. One path is a sequence of performed, reported and reviewed event keys and versions. A target is missed only if it has no retained proof. Both readers retained 21,888 paths and 20,160 targets. No historical recovery was justified by the same observations.

The original reference describes the full fictional source. A separate stress analysis treats every visible later withdrawal as genuine and uses the earliest event dates and latest result availability for dependency checks. It measures ambiguity under the observed revisions without changing the original reference.

|Reason for historical hold|Paths|
|---|---:|
|Event may precede its parent's availability|6,912|
|Result may become available after its dependent event|6,912|
|Possible later withdrawal|6,912|
|Valid under the stress assumptions but sharing a disputed target|4,032|
|Total|24,768|

The first three conditions removed support for 12,096 targets in the alternative history. The remaining 4,032 target gaps reflect the connected-component safeguard. A safe resolution needs authoritative temporal ordering, withdrawal disposition or evidence separating the affected targets. None is inferred here. The original 16,128 misses stay in the benchmark.

## Change to the reader

The prior recovery check required a uniform set of joint time revisions. In a mixed packet, an unrelated change to just one field could prevent the recovery of another fully authorized correction. The candidate preserves prior proofs and validates the entire packet, source scope, log continuity, complete renewed inventories and receipt ancestry. It checks which fields actually changed. A change to availability needs the corresponding audit, a date change also needs date review, and changes to both require explicit joint review. The simulation supplies no additional observations to the candidate.

Malformed envelopes, duplicate mappings or identity changes stop additional recovery. Infeasible timing, missing decisions and unresolved conflicts propagate through key, target, chain and parent links. Only disconnected complete paths with a single confirmed version per key can gain support. Flags persist. There are no workflow or clinical actions.

## Fresh paired comparison

The challenge crosses eight conditions on two chains, three target-sharing patterns and 120 variants with a third chain. Each of 23,040 generated histories is counted once across controlled English and Korean renderings. There are 69,120 reference paths and 53,760 history-target pairs.

|Same observations|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|39,000|30,120|20,280|0|
|Mixed timing reader|40,320|28,800|19,200|0|

The reader recovered 1,320 exact paths and 1,080 targets, reducing withholding by 4.4% and missed targets by 5.3%. All 22,950 flags persisted. Staff workload was unmeasured. All paired language decisions agreed. No extra decisions were simulated to boost the comparison.

[Stress results](evidence/twins.json) break down the remaining holds. Timing or withdrawal assumptions invalidated 17,280 paths. Another 5,760 lacked explicit joint decisions and 5,760 were blocked by connected disputes. In the summary file, connected_holds combines the last two categories. No eligible paths remained withheld under the scripted criteria. This is conformance to the constructed rules. It does not establish clinical accuracy. The challenge deliberately balances failure families. Comparisons are meaningful within a cohort. Structured notices cannot measure natural-language generalization or establish independent custody. Common loss upstream of all sources remains undetectable.

## Reproduction and packaging

[Compact ledger](evidence/paths.csv) stores exact membership masks in sorted reference order (weights 1, 2 and 4). Each row retains the source history index and target pattern. The full decision files are distributed separately from the checkout in the research archive, pinned by [SHA-256](evidence/LEDGERS.sha256). The first selected suite encountered the T20 release size limit while the raw ledgers were written inside the checkout. The packaging change keeps those files outside the release inventory. No limit, policy or test was changed.

From the extracted package use Python 3.11 and pytest. Run `bash publication/front/verify.sh ledgers` to verify the included ledgers and stress analysis. Run `bash publication/front/verify.sh` to also regenerate the complete paired benchmark in a scratch directory. The separate selected regression suite requires the full repository and `bash publication/run.sh`. The five final mutation checks cover shared-target isolation, revision ordering, duplicates, role tags and changed episodes. An explicit validity check was redundant with full-record comparison. A development example already had legitimate prior availability-only support, so its test verifies that support remains unchanged.

The previous checkout already contained a 26,335,740-byte historical ledger above the 16 MiB single-file cap. This was confirmed when the test still failed after moving the new ledgers. The current package keeps that earlier file as lossless gzip. The original manifest remains in `publication/bounds/ORIGINAL.sha256`. The reader verification checks the decompressed SHA-256 against the original. The historical commit still contains the original plain JSONL. The clean benchmark replay used the pre-compression research code. The packaged reader rechecks the identical source bytes and reference counts.
