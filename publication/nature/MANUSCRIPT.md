# When a corrected report invalidates prior review
## Separating evidence dependencies from bilingual referral recognition in a synthetic benchmark

Methods draft, 26 December 2026. Research only. No participating hospitals, patients or clinician ratings.

### Abstract

A documented review may refer to a superseded result. We evaluated whether a target remains supported when a dependency changes and whether language readers distinguish unconditional requests from conditional plans. Across 2,000 scripted histories, two implementations of the same evidence predicate agreed at every one of 14,860 event prefixes. Both identified all 240 fully supported histories and withheld full support in the other 1,760. A comparator checking current procedure performance alone overcredited 960 histories. Separately, on 12 English–Korean scenario pairs, adding one retrieved example to 15 local models yielded 25 additional exact matches and 13 additional false positives across 360 paired predictions. The data demonstrate a distinction between finding a recommendation and verifying subsequent evidence. They cannot establish comparative clinical effectiveness.

### Motivation

[Follow-up tracking](https://doi.org/10.2214/AJR.18.20586), [amendment communication](https://doi.org/10.1309/AJCPY55EVINJCLGX) and [clinical temporal extraction](https://doi.org/10.1016/j.jbi.2020.103488) have distinct failure modes. A question for longitudinal decision support is whether the evidence cited by a later action is still valid. Prior work includes [truth maintenance](https://www.sciencedirect.com/science/article/pii/0004370279900080) and [clinical hypergraph modeling](https://pubmed.ncbi.nlm.nih.gov/37350881/). We test explicit support dependencies with a non-graph comparator. [Search and mathematical assumptions](RESEARCH.md).

### Methods

The internal [protocol](PROTOCOL.md) fixed the model probes and comparison before local inference. There was no external registration. All fictional cases were authored within the project. Developers knew the cases. Freezing prevents retrospective edits, but cannot provide independent assessment. The graph and referral experiments have different inputs and labels. They do not constitute an integrated end-to-end evaluation.

**Structured evidence.** Twenty action vocabularies, 25 modifications to target B and four variants of target A generated 2,000 trajectories. Each target needs a performed action, a report and a documented review, sharing identity, episode and chain. Parent versions and time order must agree. A complete alternative remains valid after withdrawal of another path. A contradictory highest revision or unknown version blocks the affected key. We compared a time-window trigger, historical target union, current action, explicit relational joins and incremental witness sets. For each input prefix we compared target sets with full relational recomputation. We also reversed input order, replayed duplicates and disabled individual facts without reviving older versions. Historical controls deliberately omit requirements. They diagnose common shortcuts and are unsuitable as equivalent clinical systems.

**Language.** Each of 24 short reports contained two source lines. Twelve reports contained an unconditional request. The outcome was exact line or zero for no current request. An incorrect positive line for a positive case counted as both FP and FN. Abstentions did not remove reference positives. The context-sensitive candidate could withhold ambiguous reports. The optional review experiment proposed each additional line selected by at least two distinct direct readers only when the candidate returned zero. No model changed the graph.

Each installed model received every document directly and with one language-matched example retrieved by character-bigram Jaccard similarity from three demonstrations. Order alternated across model and pair. Retrieval also changed prompt length and demonstration content, so the effect of retrieval quality alone cannot be identified. Generation used an integer constraint, zero temperature, seed 2512, 1,024 context tokens and a maximum of 16 generated tokens. Reasoning mode was disabled. Single attempts do not establish run-to-run reproducibility. The paired F1 analysis resampled translation pairs 2,000 times within reference-positive and negative strata. Percentiles describe sensitivity to these 12 scenarios. No multiplicity-adjusted winner was prespecified.

### Results

[Comparison figure](comparison.pdf) · [Graph results](graph.json) · [All model results](outcomes.json)

|Evidence criterion|Fully supported correctly|Unsupported full support|Incorrect target sets|
|---|---:|---:|---:|
|Any performed action|240|1,760|1,760|
|Historical performance union|240|1,360|1,560|
|Current performance|240|960|1,340|
|Full relational predicate|240|0|0|
|Incremental dependency graph|240|0|0|

For example, in the replacement scenario the performed action remains valid. The review cites report version 1 while version 2 is current. Reconfirming the new version restores support. A separate chain also permits support after a retraction. Of 5,940 individual fact-mask applications, 2,940 eliminated target support and 3,000 retained it via alternatives. These are dependent perturbations. The graph demonstrated exact replay and interpretable dependencies. No accuracy advantage over the full relational predicate or speed advantage was demonstrated.

The first safety challenges detected nine of eleven injected mistakes. Version mismatch and invalidation defects were initially hidden by overlapping checks. Two additional development cases isolated those conditions. All eleven were then detected. The second round is a regression result.

|Reader|TP|FP|FN|F1|Available|
|---|---:|---:|---:|---:|---:|
|Previous rules|2|0|10|0.286|24/24|
|Candidate rules|4|0|8|0.500|20/24|
|All direct model calls|76|80|104|0.452|360/360|
|All retrieval calls|101|93|79|0.540|360/360|

The pooled model rows repeat the same 24 documents 15 times. They describe request-level errors, not independent cases. Model time totaled 417.94 client seconds, with 57,869 prompt and 1,440 generated tokens reported. Direct recall was 36/90 English and 40/90 Korean. With retrieval it was 55/90 English and 46/90 Korean. Models and scenarios were not sampled from wider populations.

Qwen3.5 27B with retrieval had the highest observed F1 (11 TP, 1 FP, 1 FN, F1 0.917). It misread an English conditional referral and missed a Korean dermatology request. Its paired F1 change from direct prompting was +0.285 with descriptive percentiles +0.047 to +0.693. Selecting this contrast after observing results introduces selection bias. MedGemma2 26B with retrieval matched all 12 positives and proposed four incorrect lines. EXAONE 4.5 33B went from 3 TP and 1 FP to 11 TP and 4 FP. No default change is supported.

The candidate preserved referrals adjacent to unrelated negatives and cancelled biopsies. It missed eight reference positives, including requests surrounded by unknown text and requests after a prior declined referral. Its paired F1 difference from previous rules was +0.214 with percentiles −0.500 to +0.800. Two previous correct mentions were lost. The review queue generated 16 additional line suggestions, three correct and 13 incorrect. Ten models voted for one English referral whose preceding line made it conditional. Model agreement is insufficient evidence for acceptance. Keep this queue disabled outside analysis.

### Interpretation

The stronger evidence contract, rather than a graph-specific prediction benefit, explains the structured result. A software invariant test cannot estimate the incidence of unsafe clinical closure. Twenty labels share one workflow abstraction. Neither identities nor parent links were inferred from raw medical documents. The language task evaluates fictional referral mentions without patient-level longitudinal context. The results do not warrant deployment or claims about diagnostic accuracy or patient benefit.

Important next falsification tests are independent, family-disjoint bilingual challenges, adversarial same-patient records with incomplete cross-site data, externally governed clinician evaluation, and assessment of the workload of resolving conflicting evidence. See the [proposed study](HUMAN_STUDY.md).

### Data and declarations

The local supplement contains all model prompts by reconstruction, digest pins, outputs, generated reference code, outcomes and study-design files. No external data release, author verification, contributor signoff, funding statement, institutional determination or journal submission is represented. AI assistance was used for design, implementation, test generation, analysis and drafting. Accountable authors must independently verify the manuscript and complete declarations.
