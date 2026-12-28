# Timing conflicts and event-date reconciliation

Offline fictional study. [Frozen protocol](LOCK.md) · [Labels](design.csv) · [Verifier](policy.py) · [Results](evidence/summary.json) · [Receipt](receipt.json)

## Historical investigation

The reader checked all 13,824 preceding input hashes and post-audit proof sets. The [selected ledger](evidence/historical.jsonl) retains 6,912 histories with 9,936 withheld paths and 6,480 missed targets. A path is a target plus exact event and version pairs for performance, reporting and review. A target is missed if no valid path is retained for that history and target.

|Historical cause|Withheld paths|Missed targets|
|---|---:|---:|
|Changed event day, including 288 final-stage cases classified under late timing|1,152|576|
|Premature successor under the older availability time|576|288|
|Possible withdrawal alone|864|432|
|Withdrawal with another archived, artifact or pending timing decision|3,888|2,592|
|Withdrawal linked by parent or target change|3,456|2,592|

Identical observations yielded no further historical recovery. A hypothetical independent decision explicitly replacing the previous audit classification for a dated event recovered 1,152 paths and 576 targets. This left 8,784 paths and 5,904 targets unresolved. The prior study supplied no such authority. Neither historical labels nor the source ledgers were altered.

## Mechanism

The previous reader ended availability review on the first inadmissible timing pair. The new reader distinguishes broken receipt integrity from a well-formed record with a disputed clinical interpretation. A malformed or cross-key receipt stops recovery. Otherwise unresolved revisions and archived forks block all records connected through event identity, chain, target or parent references. A separate eligible component can still use its original verified timing evidence. Every addition requires two complete, matching reissues and continuous custody for the same fixed source history. Mixed resolver protocols retain the earlier decision.

A distinct optional decision binds the packet sequence, exact previous audit and old and current event digests. It can resolve an older date discrepancy only with unchanged availability, identity and remaining fields. Both dates must satisfy the study start and parent availability constraints. Later withdrawals, ambiguous copies, multiple semantic changes and premature actions remain unresolved. The callbacks simulate trusted custody. No real trust service or clinical workflow was connected.

## Fresh paired challenge

The [fresh ledger](evidence/fresh.jsonl) counts 16,128 fictional histories once each, with paired English and Korean notices. Decisions agreed in both languages. Denominators are 29,232 exact paths and 22,680 history-target pairs.

|Arm|Valid retained|Withheld|Missed targets|Unsupported paths|
|---|---:|---:|---:|---:|
|Previous reader|10,584|18,648|13,104|0|
|Isolated timing checks, identical observations|13,104|16,128|10,584|0|
|Plus separate simulated date decisions|15,624|13,608|9,072|0|

The algorithm recovered 2,520 paths and targets, reducing withholding 13.5% and missed targets 19.2%. Additional evidence recovered 2,520 further paths and 1,512 targets. All 15,120 flagged histories remained flagged. Review time was unmeasured. Remaining holds include unresolved context changes, premature dates, missing dispositions, withdrawals and connected dependencies.

[Chronology stress test](evidence/twins.json) replayed the 4,032 histories with any gain, holding identity and links fixed while combining earliest observed event dates and latest availability times. This deliberately invalidated 1,008 reference paths. All 5,040 newly retained paths remained supported. This is a paired stress test on existing observations. It adds no independent cases.

## Reproduction and limitations

Run `bash publication/lineage/verify.sh` from the repository or extracted package with Python 3.11 and pytest. It verifies hashes, runs focused tests, a separate raw recount, [mutations](evidence/mutations.json), timing stress checks and an eight-worker deterministic byte replay. The wider selected repository suite runs via `bash publication/run.sh`.

The fresh challenge overrepresents timing faults. Compare arms within each cohort. Structured bilingual notices and simulated approvals cannot demonstrate natural-language performance, clinical benefit or institutional readiness. Omissions shared by every feed remain undetectable. Actual records, clinical activation and deployment are outside this study.
