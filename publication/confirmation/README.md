# When every source misses a correction

Offline research component only. No clinical decision, service or deployment changed. [Frozen protocol](LOCK.md) · [Family labels](design.csv) · [Implementation](policy.py) · [Counts](evidence/summary.json)

## Why 768 unsafe paths survived

[Historical replay](evidence/audit.jsonl) pairs each failure with a valid history having exactly the same visible data. Each of withdrawal, collision, unknown version, redirected target, amendment, substitution, double omission and changed episode contributed 96 errors. In 384 histories a second valid path supported the same target, hiding the error from target-level scoring. A reader cannot distinguish these twins from their common inputs. Integrity checks on those inputs cannot establish that the producer recorded all corrections.

The experimental reader requires an additional current revision inventory through a separate trusted callback for that partition and epoch. In the experiment we simulate it from full events before loss, without labels. This provided evidence against all 768 invalid paths. If this inventory shares the omission, all 768 survive. If unavailable, the reader defers support for review. Deferral earns no detection credit. A real system would need an independently governed capture point with verified origin, freshness and completeness, including monitoring for shared upstream filters. No such connection has been established here.

## Paired challenge

3,840 new generated histories across 20 families, each rendered twice in controlled English and Korean. The unit is a history. 5,568 valid exact paths and 4,608 distinct history-target pairs. The path requires linked performance, report and review. The graph checks exact paths against the design labels. Conventional tables and SQL cross-check target sets. Reversing input with duplicates must preserve the recovery result. Zero paired language differences. These are deterministic conformance checks, with repeated structures and no independent clinician labels or natural-language accuracy estimates.

|Evidence available|Valid retained|Valid withheld|Unsafe paths|Unsupported targets|Missed targets|Histories flagged|
|---|---:|---:|---:|---:|---:|---:|
|Old reader, shared omissions|5,184|384|1,920|960|192|0|
|No confirmation available|0|5,568|0|0|4,608|3,840|
|Independent correct register, other feeds share loss|4,800|768|0|0|384|2,688|
|Register also shares loss|5,184|384|1,920|960|192|0|
|Old reader, intact origin|4,800|768|0|0|384|2,688|
|Intact origin, correct register and archive|5,184|384|0|0|192|2,688|

Only the final two rows measure the recovery gain with intact source history. Both preserve every unaffected path. Recovery restores 192 single-history and 192 multiple-history losses. It requires both transport inventories to support the path and full agreement between log and register. Every missing event must be retrieved, digest-matched, in scope, unambiguous and strictly older than a known present head. A missing current record or conflicting extra variant still withholds 192 paths each. Flags persist for audit even on repaired keys. We measured no reduction in flagged histories or staff time. Neither the register nor the archive is an inference about an unseen clinical event.

## Reproduce

From checkout or extracted bundle run `bash publication/confirmation/verify.sh` with Python 3.11 and pytest. It checks hashes, regenerates both ledgers and counts in a fresh directory, compares bytes, runs focused tests and checks five targeted mutations. See [paired outputs](evidence/decisions.jsonl), [receipt](receipt.json) and [mutations](evidence/mutations.json). In the full repository run `bash publication/run.sh` for the wider selected synthetic suite. The earlier [origin study](../origin/README.md) remains unchanged.
