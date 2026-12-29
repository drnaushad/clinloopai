# Preserving individual proofs when requesting paired revisions

[Design](LOCK.md) · [Planner](policy.py) · [Historical audit](evidence/historical.json) · [Matched counts](evidence/summary.json) · [Independent recount](evidence/audit.json)

## Why the prior graph still held 63,244 paths

The [prior experiment](../priority/README.md) was replayed against its hashes. The 63,244 withheld paths comprise 13,440 each for premature events, delayed results and possible withdrawals, 13,105 missing joint approvals and 9,819 additional connected paths. Each target is counted once per fictional history even if several paths fail.

Among 36,292 missed targets, 19,530 lose all support in the adverse reconstruction. Of the other 16,762, 5,170 have only missing approvals or downstream effects. Within this subgroup 4,078 require one missing decision, 1,050 require two and 42 require three. Even perfect resolution of this subgroup could reconsider at most 7,520 paths on these missed targets. The other 11,592 still have a linked timing or withdrawal dispute. No historical approval was generated.

In all 195 target exchanges, the earlier graph gained two paths for one target while FIFO gained a single path for another. The former ranker broke a tie on target count by path count. These exchanges occurred 91, 47 and 57 times in XXZ, XYX and XYY layouts respectively. No new reading of the prior documents can make an absent receipt valid.

## What changed

The planner maps each missing proof to the entire set of unresolved revision keys that can reach it through an event, parent, chain or target. A change is schedulable only if its chronology passes and every blocking key can be covered within the budget. The planner reserves productive choices from both previous single-request strategies. Among remaining possibilities it maximizes additional distinct targets and then paths, preferring fewer requests and using input order for ties. The limit of 16 roots bounds enumeration to at most 137 subsets of size zero, one or two. No selection changes a source row.

The simulation pins all supplied evidence, runs the existing single-request comparators, then plans without consulting returned approvals. A response is shared across simulated policies only for the exact same predecessor and successor in the same case. Reassessment checks the exact joint approval, both parent documents, the reissue ticket and the prior graph reader. Each unresolved key still blocks connected gains. A partial response can help an independent component but cannot fill in the other receipt. The planner has no authority to close care or determine patient urgency.

## Limits and reproduction

The five arms share 38,400 new fictional histories, each rendered as controlled English and Korean notices. Related templates, simulated authorities and favorable decisions whenever a response is available limit generalization. Availability varies by predecessor under the same precommitted function for every policy. The earlier experiment used common availability per history. Differences across cohorts do not measure progress. The independent recount enumerates receipt subsets using the fictional reference labels. It verifies response hashes, actual credited paths and adverse replay using the existing graph evaluator. It is not independent human adjudication.

Use Python 3.11 and pytest. From the extracted archive run `bash publication/paired/verify.sh ledgers`. Add `--replay` for full inference-free decision regeneration. The selected repository regression command is `bash publication/run.sh`. The CSV records individual held paths. Count distinct history and target pairs where target_missed equals one. No autonomous treatment or live data access is enabled.

## Negative primary result

The full 38,400-row decision file was written before the original batch superiority assertion failed. The frozen assertion is unchanged. Counts were reconstructed directly from the completed file because that check preceded summary export. The regular verification command checks the archive and recount. With `--replay`, the tool also compares the regenerated raw decisions and returns the failed superiority status. A successful ledger verification does not imply that the candidate passed.

|Policy|Requests|Responses|Verified paths|Withheld paths|Missed targets|
|---|---:|---:|---:|---:|---:|
|Starting evidence|0|0|34,080|81,120|47,730|
|FIFO, one|20,025|15,013|46,890|68,310|39,221|
|Graph, one|13,305|9,977|47,393|67,807|38,838|
|FIFO, up to two|23,775|17,848|49,948|65,252|37,299|
|Graph, up to two|17,025|12,763|49,923|65,277|37,294|

The planned comparison covered 115,200 paths and 76,800 distinct history-target pairs. Against the single-request graph, the candidate gained 2,530 paths and 1,544 targets at the cost of 3,720 extra attempts. Against two-request FIFO it saved 6,750 requests (28.4%) and missed five fewer targets but withheld 25 more paths. All 38,325 flags persisted. The paired language checks passed on controlled renderings.

[All 44 discordant histories](evidence/conflicts.csv) illustrate the opportunity cost. In 14, only the graph recovered a target. In nine, only FIFO succeeded with two paths. In 21, each policy recovered a different target, FIFO with two paths and the graph with one. In these layouts, protecting a single independent target leaves insufficient budget for both approvals on a competing target. The graph cannot anticipate which replies will arrive. Counting targets alone conceals identity exchanges. No patient priority can be inferred from path multiplicity.

Keep this candidate research-only. Do not replace the existing policy. A future independently frozen study should test whether deferring conflicts for review or explicitly permitting a third request is worthwhile. Such options change the resource budget and are outside this comparison.

The adverse recount found zero unsupported credits, zero lost proofs from either single-request policy and 614 histories where no individual returned receipt alone would have yielded the observed gain. Remaining holds include 14,400 each for premature events, delayed availability and possible withdrawals, 11,237 missing approvals and 10,840 connected disputes. Of 37,294 missed targets, 20,925 lose support under adverse assumptions and 16,369 retain possible support without sufficient evidence. These are controlled conformance counts, not clinical outcome estimates.
