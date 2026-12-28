# Reconciliation by connected component

Offline research only. [Design lock](LOCK.md) · [Reference labels](design.csv) · [Reader](policy.py) · [Results](evidence/summary.json) · [Verification receipt](receipt.json)

## Historical investigation

The [selected ledger](evidence/historical.jsonl) contains 3,360 distinct histories from the previous 10,752, each with at least one withheld proof after the prior additional-information arm. The 4,704 withheld paths include 3,360 directly disputed paths and 1,344 connected ones. A path identifies the target and ordered key-version pairs for performance, report and review. A missed target has no retained path.

|Reason|Withheld|Missed targets|Withheld after simulated time audit|
|---|---:|---:|---:|
|Availability time changed|672|336|0|
|Changed availability plus missing independent event|1,008|672|0|
|Possible later withdrawal|672|336|672|
|Later withdrawal plus gap|1,008|672|1,008|
|Possible reassignment plus withdrawal and gap|1,344|1,008|1,344|

Original observations supported no additional historical paths. In a counterfactual arm the simulator provided exact independent availability corrections. These recovered 1,680 paths and 1,008 targets. The remaining 3,024 paths and 2,016 targets need authoritative withdrawal or reassignment histories. Original labels and ledgers remain unchanged.

## What changed

The previous packet-wide decision check required all contradictory copies to be explained together. The new reader evaluates exact existing dispositions per connected component. It preserves accepted proofs and flags, requires both reissues to verify against the same origin, and propagates holds through keys, parent references, targets and chains. Only a complete path outside unresolved components can gain credit. Missing authority, invalid receipts and conflicting archived versions cannot clear a dispute. No closure or workflow operation runs.

The separate hypothetical audit binds the old and new digest pair to the packet sequence. Only the version and availability timestamp may differ. Both times must permit downstream events. Altered event dates, unknown versions and withdrawals cannot be repaired through this channel. The simulation does not demonstrate independent custody in a real institution.

## Fresh paired challenge

The [fresh ledger](evidence/fresh.jsonl) contains 13,824 histories, each evaluated with English and Korean structured notices and counted once. Both renderings agreed throughout. There are 25,056 reference paths and 19,440 history-target pairs.

|Arm|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|9,936|15,120|10,368|0|
|Component reader, identical evidence|11,232|13,824|9,072|0|
|Component reader plus simulated audit|15,120|9,936|6,480|0|

With identical evidence the reader recovered 1,296 paths and targets. This reduced missed targets 12.5% and withholding 8.6%. A further 3,888 valid paths required simulated evidence. All 12,960 flags persisted. No staff-time savings were measured. Fault families were intentionally balanced and differ from prior cohorts. Compare arms within this cohort only.

The [counterfactual challenge](evidence/twins.json) treats later withdrawals as genuine in 5,184 existing histories. Ignoring the withdrawals would introduce 5,184 invalid paths. The reader credited zero invalid paths in these worlds and retained 864 additional paths under identical evidence. Even with simulated audits 3,024 valid paths remained held in those worlds. These cases are reused and excluded from the main denominators.

## Verification and limits

Run `bash publication/reconcile/verify.sh` from the repository or extracted bundle with Python 3.11 and pytest. It verifies hashes, recounts raw outcomes separately, runs focused tests, [mutations](evidence/mutations.json), counterexamples and deterministic four-worker replay. The wider selected suite runs via `bash publication/run.sh` in the repository.

The first run stopped at a denominator assertion using the number of paths instead of histories. The corrected run reproduced the historical ledger byte for byte. A development test also exposed an archived fork receiving credit when both timestamps had receipts. The repair blocks the entire connected dispute. The final proof sets include no unsupported credit in the tested worlds. Common omissions across all sources remain unobservable. Controlled notices and simulated decisions do not establish free-text generalization, hospital safety or clinical benefit.
