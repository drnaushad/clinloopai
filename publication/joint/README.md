# Joint timing decisions and component isolation

Fictional research only. [Frozen protocol](LOCK.md) · [Reference labels](design.csv) · [Reader](policy.py) · [Counts](evidence/summary.json) · [Receipt](receipt.json)

## Audit of historical holds

All 16,128 previous input hashes and post-date outcomes were checked. The [selected ledger](evidence/historical.jsonl) contains 9,072 histories with 13,608 missing paths and 9,072 missed targets. A path identifies a target and its exact performed, reported and reviewed event versions. Missing targets have no retained valid path.

|Reason|Withheld paths|Missed targets|Paths recovered with simulated evidence|
|---|---:|---:|---:|
|Missing date decision, alone or paired|2,520|1,512|2,520|
|Both times changed|1,512|1,008|1,512|
|Late availability, alone or paired|2,520|1,512|0|
|Premature event date|1,512|1,008|0|
|Shared chain or changed target|4,032|3,024|0|
|Possible withdrawal|1,512|1,008|0|

There was no recovery from identical historical observations. Counterfactual evidence left 9,576 withheld paths and 6,552 missed targets. It was generated only for the separate comparison arm. No historical label or original ledger changed.

## Engineering change

The previous date reader stopped on the first chronologically inadmissible correction. The new reader rejects malformed receipt envelopes globally. Within a well-formed envelope, it keeps inadmissible or unreviewed corrections and forks blocked across connected event keys, chain identifiers, parent references and targets. An independent component can still use its own verified dates. Both reissues must match the fixed original inventory under continuous custody.

Joint date and availability changes require a separate simulated decision bound to the exact export sequence, previous reviews and event digests. Identity and non-time content must match. The older version must precede the current version. The earliest date must respect parent availability and the latest availability must precede dependent events or coincide with them. Both availability values must accommodate both event dates. No clinical action or target closure is enabled.

## Fresh paired evaluation

The [raw ledger](evidence/fresh.jsonl) covers 18,432 generated histories, counted once each across controlled English and Korean notices. Both renderings agreed. There were 34,560 reference paths and 26,496 history-target pairs.

|Arm|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|13,824|20,736|13,824|0|
|Isolated decisions, identical observations|16,128|18,432|11,520|0|
|Plus simulated date and joint decisions|20,160|14,400|9,216|0|

Identical evidence recovered 2,304 paths and targets, reducing withheld paths 11.1% and missed targets 16.7%. Extra information recovered another 4,032 paths and 2,304 targets. All 17,280 flags persisted. There was no measured workload reduction. Unresolved holds include missing decisions, impossible timing, possible withdrawals and linked or redirected evidence.

The [timing stress test](evidence/twins.json) combined earliest dates with latest availability across 5,184 histories with gains, keeping links fixed. This invalidated 1,152 reference paths. All 6,336 gained paths remained supported. These are repeated conditions on the same cohort.

## Verification and limits

Run `bash publication/joint/verify.sh` from the checkout or extracted archive with Python 3.11 and pytest. It checks hashes, independent counts, focused cases, [mutations](evidence/mutations.json), stress analysis and byte replay. The repository also supports `bash publication/run.sh`. The selected suite passed before one final focused test was added. An initial mutation removing a redundant version check was masked by the existing version checks in both timing helpers. The final set isolates the parent and child checks separately. Repeating an entire date list also exercised a different duplicate check. A new test repeats only the unresolved record.

The cohort deliberately overrepresents conflicting decisions. Compare arms within cohorts. Simulated callbacks provide no hospital authentication or independent clinician adjudication. The evaluation cannot establish free-text language accuracy, clinical safety, patient benefit or detection of omissions shared by every source.
