# Complete revision components and MedLlama 2 report review

[Study design](LOCK.md) · [Historical audit](evidence/historical.json) · [Matched results](evidence/summary.json) · [Independent recount](evidence/audit.json) · [Model outputs](evidence/medllama-fresh.jsonl)

## Why the prior study withheld 65,277 paths

The [two-request study](../paired/README.md) remains a failed superiority test. Replaying the hash-checked archive reproduced 14,400 holds each for early events, delayed results and possible withdrawals, 11,237 missing timing approvals and 10,840 connected paths. A reference path requires exact performed, reported and reviewed event versions. Multiple paths can support one target in a history.

Of 37,294 missed targets, 20,925 lose all support under conservative timing and withdrawals. Of 16,369 with possible support, 3,949 are blocked solely by absent approvals and their connected disputes. This group requires one approval for 3,703 targets, two for 201 and three for 45. At most 5,815 historical paths on these missed targets could be reconsidered if every such approval were supplied. The remaining 12,420 targets still have a linked timing or withdrawal dispute. No historical credit or approval was added.

All 44 discordant outcomes reproduced. Fourteen histories gained one path only under the paired graph, nine gained two only under FIFO and 21 exchanged the target covered. Reserving a previously productive single approval could exclude another target needing an inseparable pair. Counting only total targets concealed that conflict.

## Engineering change and limits

The new planner computes the full set of unresolved event keys reaching each path by event, parent, chain and target dependency. It skips a request when a different unresolved dispute still prevents the component from becoming eligible. For this experiment the planner may request up to three exact joint approvals. It chooses before it sees any simulated responses. More than three required keys trigger an explicit budget conflict and fallback to the previous paired strategy. This fallback has a development test and no cohort performance claim. The only graph evidence credited comes from the existing revision verifier after receipt checks. Stale, duplicate, incomplete and cross-bound responses never stand in for missing evidence.

The new study varies timing, assertion availability and target sharing over related controlled templates. It counts English and Korean versions once per fictional history. It evaluates the graph separately from model output. The reference audit enumerates all feasible subsets independently from the planner and reconstructs receipt ancestry and adverse times. Three simultaneous approvals are an explicit budget change. It is impossible to infer an advantage at a fixed two-request limit from the new comparison. No treatment decisions, deployment, institutional authority or clinical claims follow.

## Model selection and safety

In the local checkout open **Analyse → Choose a model and review a written report**. Connect a user-controlled local Ollama endpoint in **Report review**. Use only fictional reports. MedLlama 2 is preselected in both languages when available. Choose another installed model explicitly if it is absent. Connection and review are user actions. The selector never downloads or starts a model on its own. Choices are separate by page session and language. The public report catalogue remains limited to fixed synthetic text. Recorded outputs and separately pinned institutional model settings retain their original attribution.

The six written categories are laboratory, radiology, pathology, ECG interpretation, discharge summary and other written reports. The preview limit remains 6,000 UTF-8 bytes and the model-specific limit can be smaller. No silent truncation. PDF, DOCX, scans and DICOM report documents still require the appropriate local file tools and completeness checks. Raw image pixels and ECG signals are outside text review. Other user-configured providers retain their existing consent flow.

The installed medllama2:latest digest matched the frozen inventory. Its 4,096-token context could not fit the previous conservative reservation of 4,207 units even before the report and category. The revised budget preserves full input, schema and 512 units of template margin, allowing 768 to 2,048 output tokens on this model. Incomplete generations are rejected. The [initial two actual responses](evidence/medllama-initial.jsonl) were rejected on source checks. One invented a deadline prefix and the other translated Korean source text and reversed the assertion. The [development retry](evidence/medllama-development.jsonl) constrained output to original passages. Only exact, unique source passages can be displayed. The model cannot assign assertions, link follow-up or set deadlines through this local passage view. Other structured readers retain existing checks.

Across the [12 fresh fictional reports](fictional.json), actual local MedLlama 2 selected all 12 designated finding sentences but only 3 of 12 recommendation sentences (0/6 English, 3/6 Korean). It also selected three Korean headers. Independent rule-based reminders surfaced all 12 recommendations. These are sentence-selection counts on small templated inputs, not clinical accuracy. The [browser checks](evidence/browser.log) used intercepted requests and simulated replies for 15 models × 6 categories × 2 languages. Real inference was limited to MedLlama 2. No evidence of superiority over other models is claimed.

## Reproduction

Run `bash publication/complete/verify.sh ledgers` from the extracted archive. Use Python 3.11, pytest and Node. Add `--replay` to repeat the eight-worker simulation. The separate full repository suite uses `bash publication/run.sh`. The archived raw file counts held paths per history and target. Deduplicate history-target pairs with target_missed equal to one when counting misses. To recount model outputs offline use `node publication/complete/recount-model.cjs`. Actual inference requires an authorized local Ollama instance and the pinned digest, using `node publication/complete/medllama.cjs`. The browser test uses Playwright and `node tests/local_model_choice_browser.cjs` with CHROMIUM_EXECUTABLE when necessary.

## Fresh matched results

The fresh cohort contains 40,960 histories, 122,880 reference paths and 81,920 history-target pairs. Each paired rendering produced identical decisions. The two-request results remain below parity for paths. The three-request comparison passed the separately frozen criteria.

|Policy|Attempts|Responses|Verified paths|Held paths|Missed targets|
|---|---:|---:|---:|---:|---:|
|No requests|0|0|36,352|86,528|50,912|
|FIFO up to two|25,360|18,902|53,040|69,840|39,908|
|Graph up to two|18,160|13,471|53,024|69,856|39,901|
|FIFO up to three|25,600|19,059|53,272|69,608|39,771|
|Graph up to three|18,640|13,826|53,272|69,608|39,771|

The candidate retained the exact same paths and targets as three-request FIFO using 6,960 fewer simulated requests (27.2%). Relative to the two-request graph, 480 extra requests gained 248 paths and 130 targets. All proof identities found by either two-request strategy were retained. A third request was made in 240 histories, and 21 histories required all three favorable receipts to gain any path. The adverse recount found zero unsupported paths. All 40,880 review flags remained. Fewer requests do not establish a clinician workload reduction.

Residual holds include 15,360 each for premature events, delayed results and possible withdrawals, 11,774 missing approvals and 11,754 connected paths. Of the missed targets, 22,320 lose support under adverse reconstruction. Another 17,451 have possible support but insufficient verified evidence. No further path qualified under the scripted rules. Fresh totals cannot be directly compared with the earlier cohort's raw losses.
