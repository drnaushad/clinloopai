# When past evidence stops supporting follow-up
## A synthetic study of version-aware target matching and bilingual referral extraction

Research draft, 25 December 2026. No patient records, author attestations, clinician labels, clinical decisions or patient outcomes.

### Abstract

We asked whether matching the right target was sufficient when supporting evidence could later be withdrawn. In a scripted test, retaining any historical match yielded unsupported full sampling support in 10,000 of 80,000 incomplete histories. All occurred after a retraction. Resolving versions at the cutoff removed these errors in the tested projection. In a separate set of 10,000 English–Korean report pairs, an existing referral reader achieved F1 0.595. A single repeated Korean conditional construction accounted for all 1,250 false positives. In a separate four-pair forced-choice probe, none of 15 local models exceeded the deterministic reader. These are reproducible failure mechanisms. Their frequency in practice is unknown.

### Question and design

The [previous study](../../study/MANUSCRIPT.md) examined whether better candidate discovery came from the model or verifier. Here we separate three questions. Does history preserve obsolete support? Can a reader distinguish an explicit request from a conditional plan? Do local models select the correct line? Each question uses its own denominator. Existing research on [matching recommended examinations](https://pubmed.ncbi.nlm.nih.gov/31452006/) and [follow-up interventions](https://pubmed.ncbi.nlm.nih.gov/37815566/) motivates separating technical linkage from actual completion. No systematic review or priority claim is made.

### Methods

The [protocol](PLAN.md) and local prompts preceded inference. The [generator](cohort.py) was committed before scale and language scoring. It produced 100,000 synthetic identities using eight namespaces with overlapping local patient numbers. Each history has ten records and one requirement for both targets A and B. A qualifying sample must belong to episode 1, occur between index and due day inclusive, and be visible at cutoff. We compared existence of any in-window procedure, the union of all eligible historical target mentions, and the latest visible revision of each logical event. The new SQLite projection computes target-set inclusion. The projection assumes one obligation per patient, one fixed action, unique version numbers, ordered versions and a known cutoff. A missing target blocks full support. No system is authorized to act on this result.

The existing T06–T08 research pipeline separately processed two synthetic FHIR source fixtures, eight site identities and eight evidence states with reverse-order replay. These 128 snapshots test software invariants. Clinical history diversity remains two underlying fixtures. We changed the simulated site identity while preserving the local patient identifier.

The bilingual reader received the source text alone. Each of eight paired forms recurred with 16 specialty names and variable headers. Four forms were positive, four challenged current unconditional referral language. Gold labels denote the original line or zero. Wrong positive lines count as both a false positive and a missed positive. Unavailable results remain in positive denominators. Metric definitions are in [score.py](score.py). Identifier order encodes template position. Future learned systems must remove headers, split whole families and keep translations together. We report descriptive counts only because repeated renderings cannot support independent-patient intervals.

For the model probe we used one fresh set of eight short reports with no header. A single constrained integer identified a referral line or absence. Model order followed installed pins. Report order alternated forward and backward. Each call used a fixed seed, temperature zero and up to 16 output tokens. There were no retries. Constrained generation and disabled thinking limit interpretation, especially for reasoning models. This experiment cannot isolate model size, training or language bias.

### Results

[Figure 1](figure1.pdf) shows separate graph and extraction results.

|Sampling control|TP|FP|FN|TN|
|---|---:|---:|---:|---:|
|Any event|20,000|80,000|0|0|
|Historical target union|20,000|10,000|0|70,000|
|Latest visible evidence|20,000|0|0|80,000|

Every generated history had an in-window sample. This deliberately disadvantages the first control. Historical union falsely retained target B after withdrawal. Version-aware matching agreed with the scripted target mask for all ten families. Insert time was 1.54 s for one million events. Reading 200 pages took 0.403 s. Reopening the 37,736,448-byte database and reading 289 differently sized pages took 0.400 s with identical output digest. Single-host, warm-cache timings exclude API, authorization, concurrent writers and full graph construction. [Scale receipt](scale.json).

Only 16/128 FHIR states supported both targets. A missing target left partial support. Conflicting episode, voided evidence, shipment with an explicitly unperformed procedure, missing time and incomplete acquisition withheld full support. Reversing entries preserved the projections. [State ledger](transfer.json).

|Language|TP|FP|FN|Precision|Recall|F1|
|---|---:|---:|---:|---:|---:|---:|
|English|2,266|0|2,734|1.000|0.453|0.624|
|Korean|2,500|1,250|2,500|0.667|0.500|0.571|
|Combined|4,766|1,250|5,234|0.792|0.477|0.595|

Both languages missed every requested-opinion and assessment form. These two families account for 5,000 misses. English additionally missed 234 consultation requests. The Korean false positives all arose from one form expressing recurrence as a prerequisite. Counts describe template weighting. [Failure ledger](bilingual.json).

All 120 model responses were syntactically valid. In 160.94 s of summed client time the local runtime reported 7,789 prompt tokens and 240 generated tokens. MedGemma2 26B and Qwen3.5 4B each tied scoped rules at 3 TP, 0 FP, 1 FN. No model exceeded that F1 of 0.857. Three readers selected no positives. Agreement in counts does not prove equivalence. See [Figure 2](figure2.pdf), [model results](comparison.json) and [raw returns](calls.jsonl).

### Secondary safety analysis

After inspecting failure families, we froze [16 further pairs](AMENDMENT.md). A review-only proposal checks additional conditional endings and explicit standalone specialty requests. The original reader had 9 TP, 4 FP, 7 FN. The proposal had 16 TP, 0 FP, 0 FN. The same team designed the challenge and implementation. The examples closely reflect the implementation vocabulary. This check cannot establish generalization or replace the original score. Whole-document suppression can still lose unrelated positive statements. No production route changed.

### Implications and limits

The experiment supports a narrow engineering conclusion. A valid target association can become stale without any change in target identity. The graph benchmark did not test exposure to unexpected sites, unsigned revisions, simultaneous conflicting versions or real care. The language benchmark tests referral syntax across specialty names, without specialty-specific diagnostic reasoning. No evidence establishes model superiority, patient benefit or readiness for clinical use. Independent bilingual reviewers should adjudicate the fictional excerpts before a methods submission. New externally authored, family-disjoint cases and separate clinical governance are needed for stronger claims.

### Availability and declarations

[Reproduction and reviewer instructions](README.md) describe the local artifacts. The data are generated. No human study took place. Authors must verify contributions, competing interests, funding, availability permissions, AI assistance disclosures and journal fit. This draft has not been submitted.
