# Choosing one revision to verify

[Protocol](LOCK.md) · [Planner](policy.py) · [Prior causes](evidence/historical.json) · [Paired results](evidence/summary.json) · [Independent recount](evidence/audit.json)

## Prior holds

The [preceding study](../branches/README.md) reached its scripted evidence ceiling. Its hash-checked raw replay reproduced 63,024 holds, including 12,480 each for premature events, delayed availability, possible withdrawals and absent joint decisions. A further 13,104 paths were connected to unresolved disputes.

Of 36,556 distinct missed history-target pairs, 18,135 lost all support under the adverse chronology and withdrawal reconstruction. Another 18,421 had a possible path that could not be established with the available authority. Of those, 7,657 were blocked only by absent joint decisions and their downstream effects. Within this subgroup 7,215 required one approval, 429 required two and 13 required three. Even if every required decision were supplied and valid, that subgroup represents at most 10,803 paths. The other 10,764 targets still had a separate dispute. These are conditional upper bounds, not recovered historical targets or independent clinical labels.

## Mechanism and limits

For each missing joint approval, the planner temporarily removes just that unresolved event from the graph's dispute seeds. All original observations remain present. Parent, target, chain and event links propagate every other dispute. Among feasible choices the planner first prefers an additional target and then the most paths. A tie retains shuffled audit order. A remaining connected blocker can make a request futile under the single-request budget. This optimization concerns evidence yield only. It has no urgency or harm model and should not prioritize clinical care.

A request never provides credit. The response must match the source and predecessor/successor pair, roles, availability audit, event-day approval and exact reissue ticket. The frozen reader rechecks chronology, history and support. Unavailable or invalid responses leave prior support intact. No external requests are made. The comparison harness simulates two policies separately, with at most one request each. A common valid or unavailable response is reused for identical requests.

All 35,840 fresh histories use fictional structured notices in controlled English and Korean. Each history counts once. Each chain requires exact performed, reported and reviewed versions. Three chains can share targets. The generator reuses related templates, enriches missing joint decisions and simulates a common per-history availability condition. All returned study approvals are favorable. Invalid responses appear in separate development tests. This cannot establish actual hospital availability, free-text language parity, clinical effectiveness or reduced clinician workload. Requests, flags and target misses measure different things.

## Verification

The separate recount enumerates all possible single approvals using synthetic labels, reconstructs response digests from the original observations and checks the chosen request and exact path eligibility. The adverse timeline uses earliest events, latest availability and possible withdrawals. It reuses the existing graph reference evaluator. This is a software cross-check without independent human adjudication.

Run `bash publication/priority/verify.sh ledgers` from the extracted archive with Python 3.11 and pytest. Add `--replay` for the eight-worker rebuild. Use `bash publication/run.sh` for the selected checkout regression suite. In the final CSV count distinct history and target pairs with target_missed equal to one. The raw results name the starting arm first, the first-in-order arm prior and the graph arm candidate.

## Fresh paired results

The 35,840 histories contain 107,520 exact reference paths and 71,680 history-target pairs. Both selection policies can request at most one decision per history. A response is generated only under the frozen availability simulation.

|Policy|Requests|Responses|Verified paths|Withheld paths|Missed targets|
|---|---:|---:|---:|---:|---:|
|No request|0|0|31,808|75,712|44,548|
|First missing approval|18,690|14,017|43,814|63,706|36,633|
|Graph-guided|12,418|9,295|44,276|63,244|36,292|

The graph made 6,272 fewer simulated requests (33.56%) and gained a net 462 paths and 341 targets over first-in-order selection. All 35,770 review flags persisted. The two controlled renderings agreed. The exhaustive audit found no unsupported credits or dropped starting proofs. [Identity comparison](evidence/tradeoffs.json) found 731 paths and 536 targets exclusive to graph selection, and 269 paths and 195 targets exclusive to first-in-order selection. No history lost total path or target count, but 195 histories exchanged one target for another. Equal counts cannot establish equal clinical value. Keep unresolved targets visible. Do not use the yield heuristic to defer care.

The remaining 63,244 holds include 13,440 each for premature events, delayed results and possible withdrawals, 13,105 absent approvals and 9,819 connected disputes. Of 36,292 missed targets, 19,530 lose all reference support in the adverse history. The other 16,762 have possible support but unresolved evidence. Additional approvals or better chronology may change those results. The generator, availability assumptions and absence of independent human labels limit transportability. No historical case was relabeled.
