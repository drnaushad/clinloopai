# Joint chronology and independent path recovery

Research-only fictional experiment. [Design lock](LOCK.md) · [Generator](cases.py) · [Reader](policy.py) · [Raw totals](evidence/summary.json) · [Verification](receipt.json)

## Where the previous reader withheld evidence

The runner checked all 18,432 previous input hashes and final decisions. The [selected ledger](evidence/historical.jsonl) includes every one of the 10,368 histories with at least one withheld path. Each path requires performed, reported and reviewed evidence with exact keys and versions. A missed target has no retained proof. Parallel paths account for the difference between counts.

|Observed obstacle|Withheld paths|Missed targets|
|---|---:|---:|
|No joint decision, alone or with a second correction|2,880|1,728|
|Premature event or late availability, alone or with a second correction|5,760|3,456|
|Bridge or changed target|4,608|3,456|
|Possible withdrawal|1,152|576|
|Total|14,400|9,216|

None of the historical packets had two separable joint decisions where one was eligible and another chronologically impossible. Same observations gave no additional historical credit. Hypothetical complete decisions on the unsigned pairs reduced remaining holds to 11,520 paths and 7,488 targets. That arm supplies extra information in simulation. It cannot establish that the missing decisions exist.

## Reconciliation

The old joint reader rejected an entire group when one pair failed chronology. The new offline wrapper first preserves every previous proof and flag. It requires complete reissues, original evidence, continuity, patient and source agreement and the exact authorized event pairs at all three review stages. Malformed or mismatched evidence cannot grant any additional credit. Only groups of true two-field timing changes with unambiguous old and new versions qualify.

Within those groups, the reader checks each timing pair under both dates and availability values. It propagates unresolved observations through the union of original and corrected keys, parents, chains and targets. Only disconnected, fully corroborated paths may gain support. The reader records the blocked component, cleared keys and receipt digest. No clinical action is enabled.

## Fresh factorial challenge

The [decision ledger](evidence/fresh.jsonl.gz) contains 20,736 distinct fictional histories, each with three paths. The generator crosses six conditions on two chains, three target-sharing patterns and 192 variants, with a third intact or revised chain. All matched English and Korean renderings are counted once per history. There are 62,208 reference paths and 48,384 history-target pairs.

|Arm|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|24,960|37,248|25,920|0|
|Revised reader, identical observations|30,720|31,488|20,736|0|
|Plus simulated missing decisions|37,440|24,768|16,128|0|

The algorithm alone recovered 5,760 paths and 5,184 targets. This reduced withholding 15.5% and missed targets 20%. Additional hypothetical decisions accounted for a further 6,720 paths and 4,608 targets. Paired decisions agreed throughout. All 20,448 review flags remained. No labor savings were measured.

The [stress analysis](evidence/twins.json) used the earliest observed dates and latest availability, checking same-row time ordering separately and including all visible later withdrawals as genuine. It invalidated 20,736 reference paths in this alternative world. Zero credited paths were unsupported. Even there 4,032 valid paths remained held under the added-evidence arm. They share dependencies with unresolved evidence. These are reused observations, not extra independent cases.

## Limits and replay

These are balanced fictional fault combinations, with more paths per history than the previous study. Compare arms within each cohort. Controlled English and Korean notices cannot demonstrate free-text accuracy. Simulated custody and missing decisions do not prove clinical authority or completeness. Shared omissions are still unobservable. No clinical action, deployment or model call occurred.

Run `bash publication/bounds/verify.sh` from the extracted archive or repository with Python 3.11 and pytest. It checks hashes, focused cases, independent ledger totals, [mutations](evidence/mutations.json), stress analysis and a deterministic eight-worker replay. The wider repository command is `bash publication/run.sh`. The selected suite ran before the final episode-specific test. A development fixture with only a clock change already had valid prior support. Its assertion now requires preserving that exact support. Removing the explicit validity check alone was masked by full-record equality. The final mutation set exercises five distinct controls.
