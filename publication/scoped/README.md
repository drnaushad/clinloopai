# Separating unrelated paths from disputed revisions

Offline fictional research. [Frozen protocol](LOCK.md) · [Labels](design.csv) · [Reader](policy.py) · [Results](evidence/summary.json) · [Receipt](receipt.json)

## Historical cases

All 8,640 previous source hashes and prior decisions were checked against the frozen generator. The [selected ledger](evidence/historical.jsonl) includes every history with a withheld path. Each family accounted for 480 withheld paths and 240 missed targets. In the other half a parallel proof already supported that target.

|Discrepancy|Original evidence alone|Separate counterfactual input|Paths recovered with that input|
|---|---|---|---:|
|Incomplete retry|Hold|Complete independently confirmed retry|480|
|Missing supersession evidence|Hold|Exact old and current event pair with explicit decision|480|
|Contradictory transport copy|Hold|Exact artifact disposition|480|
|Changed event day|Hold|No authoritative explanation available|0|
|Possible later withdrawal|Hold|No authoritative chronology available|0|

Historical results remain 2,400 withheld and 1,200 missed under the original evidence. Simulating the extra inputs leaves 960 withheld and 480 missed. These simulations substitute hypothetical complete inputs for comparison and do not alter any original evidence.

## Mechanism

The prior verifier requires every extra observation in the packet to be resolved before adding a recovered path. This can withhold a fully evidenced second target because of an unrelated correction. The research wrapper retains prior proofs and flags. It takes a single snapshot per provider and requires both renewed inventories to exactly match the fixed origin history, including every revision. It checks parsed notices, partition, transport, authority, continuous checkpoints and graph agreement. It builds connected components over event keys, targets, chains and parent references from both original and confirmed rows. An unresolved component stays blocked. Only complete disjoint paths involving entirely absent keys and one known version per path key may be restored. The receipt preserves the disputed and blocked keys. No clinical closure action occurs.

## Fresh controlled comparison

[Raw decisions](evidence/fresh.jsonl) cover 10,752 generated histories, each in English and Korean, counted once. There were 18,816 valid reference paths and 14,784 history-target pairs. All paired decisions agreed. The frozen design intentionally overrepresents simultaneous faults. Compare arms within the cohort only.

|Arm|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|8,736|10,080|6,720|0|
|New reader, identical evidence|10,080|8,736|5,376|0|
|New reader with additional simulated evidence|14,112|4,704|3,024|0|

The algorithm alone recovered 1,344 valid paths, reducing withheld support 13.3% and missed targets 20%. The additional evidence arm separately supplied 4,032 more valid paths. All 9,408 flagged histories remained flagged. Staff workload was unmeasured. Remaining holds involve changed content, possible withdrawals and connected paths including retargeted events. Releasing them requires reliable event-level history or independent resolution of the dispute.

[Counterexamples](evidence/twins.json) keep the same observed packets and treat the conflicting event as genuine in 2,016 mixed histories. Ignoring the event would credit 2,016 invalid paths. The new reader recovered 672 disjoint paths and credited zero invalid ones in these worlds. It also withheld 1,344 valid paths conservatively. These are reused conditions, excluded from the main denominators.

## Limits and reproducibility

No independent authority or clinician was connected. These are scripted event notices, without clinical free-text evaluation. A correction missing from every feed is still undetectable. The experiment measures deterministic conformance under specified data faults. It cannot establish hospital readiness, patient benefit or clinical error rates.

Run `bash publication/scoped/verify.sh` from the checkout or extracted package with Python 3.11 and pytest. This verifies hashes, raw ledger counts, focused tests, [mutations](evidence/mutations.json), counterexamples and byte replay. Four contiguous shards preserve input order. The selected full-repository regression command is `bash publication/run.sh`. A development fixture initially placed review before report availability. That timing is now a refusal regression, with a separate chronological fixture for positive recovery.
