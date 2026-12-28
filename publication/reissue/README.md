# When can withheld evidence be recovered?

Offline fictional research. [Precommitted design](LOCK.md) · [Reference families](design.csv) · [Reader](policy.py) · [Results](evidence/summary.json) · [Receipt](receipt.json)

## Historical investigation

The [old ledger](../confirmation/evidence/decisions.jsonl) contains 3,840 histories. The replay checks every identifier, source hash and prior proof set, retaining all 384 histories with a withheld path. In half of each family another valid path still supported the target. Thus 384 path errors translate into 192 missed targets.

| Historical defect | Paths withheld | Targets missed | Extra evidence required |
|---|---:|---:|---|
| Missing performed, reported or reviewed event |192|96|Complete independently reissued event history|
| Additional contradictory same-version record |192|96|Reissue plus explicit independent rejection of that exact artifact|

Reissue alone recovered the first 192 paths. Supplying simulated artifact dispositions recovered the remaining 192 in a counterfactual arm. No original ledger changed. No disposition was available historically. The [replay](evidence/historical.jsonl) shows what added information would suffice under the simulation assumptions.

## Fresh challenge

6,144 distinct fictional histories in 16 prespecified families, each presented in English and Korean. Each history contributes once. Matched controlled notices agreed in every case. The unit of evidence is a target plus the ordered event IDs and versions across performance, reporting and review. Denominators are 9,984 valid paths and 8,064 distinct history-target pairs.

| Arm | Valid paths retained | Withheld | Missed targets | Unsupported paths |
|---|---:|---:|---:|---:|
| Previous verification |6,912|3,072|1,536|0|
| Complete reissue where available |7,680|2,304|1,152|0|
| Plus scripted artifact decisions where available |8,448|1,536|768|0|

The combination halved both error counts. All 5,376 previously flagged histories remained flagged. Review time was unmeasured. Each unresolved family contributed 384 withheld paths and 192 missed targets. A possible newer withdrawal needs an authoritative chronology. An unexplained conflict needs an explicit disposition. An older competing version needs reconciliation with the full source history. An incomplete replacement needs a complete re-export. No case was dropped.

## Safety boundary

A separate callback binds the old and new packets and immutable log. The next epoch must continue the exact previous checkpoint, reproduce the original inventory and agree with both renewed transport manifests and register. Original and replacement notices are independently parsed. Recovery requires a complete new graph proof and retention of every prior proof. A contradictory withdrawal requires a second decision naming its digest and the exact reissue, with an otherwise identical positive version. No changed head, unsupported equivalence or clinical closure is allowed. Failed additional checks preserve prior holds and unrelated valid evidence.

These callbacks simulate trust. No external authority, signing infrastructure or clinician adjudication was connected. Counts measure the value of supplying extra evidence under controlled faults. They cannot establish natural-language accuracy, independence in a hospital, workload reduction or clinical safety. A negative control reproduces unsafe credit when all sources omit the same withdrawal. No hash establishes that the event was captured.

## Reproduction

Run `bash publication/reissue/verify.sh` from the repository or extracted bundle with Python 3.11 and pytest. This checks hashes, recounts [raw decisions](evidence/fresh.jsonl) separately, runs focused tests and [mutations](evidence/mutations.json), and regenerates both ledgers and summary for byte comparison. The full checkout also supports `bash publication/run.sh`. A valid older checkpoint replaced an initially malformed test input to isolate the continuity check. The final focused suite catches all five mutations. The wider selected suite ran before this last test refinement. The underlying reader was unchanged.
