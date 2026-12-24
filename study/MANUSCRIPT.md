# Does an additional model improve bilingual follow-up evidence extraction beyond an expanded rule set?

**Engineering research draft • synthetic data only • no clinical or external validation**

## Abstract

An evidence reader that can select only deterministic candidates has a structural ceiling on recall. We compared unconstrained source-line proposals, lexical retrieval of demonstrations, deterministic verification and a two-model gate on 24 English–Korean scenario pairs. Across 34 annotated category–line pairs, the original catalogue returned 23 correct and two incorrect mentions. A context guard removed the two errors. A separately specified referral verifier increased matched mentions to 33. Requiring two models to agree on additional verified referrals produced 32 matches. Neither expanded method had a false positive in this small challenge. A subsequent stress set exposed both overblocking and an unhandled conditional. Model agreement added no observed benefit beyond the expanded verifier. Conservative rule-edge eligibility left most graph edges unresolved. These experiments do not estimate clinical sensitivity, diagnostic accuracy, or patient benefit.

## Motivation

Clinical follow-up requires establishing that the right action occurred for the correct target. Earlier work evaluated [matching recommendations to later imaging](https://pubmed.ncbi.nlm.nih.gov/31452006/) and [collaborative tracking of pulmonary nodules](https://pubmed.ncbi.nlm.nih.gov/30779667/). A [cluster randomized trial](https://pubmed.ncbi.nlm.nih.gov/37815566/) studied completion of overdue follow-up in practice. Our narrower technical question concerns the attribution of gains when both a verifier and an inference model change. No priority claim or systematic review is asserted.

## Methods

The authors generated 48 short synthetic text reports in 24 bilingual pairs, 12 positive and 12 negative pairs. Targets were hand-specified during generation. No clinician adjudication occurred. Reports represent 48 separate artificial patient identifiers, with each translation pair forming a statistical cluster. These challenge samples deliberately emphasize referral variants and assertion traps. No inference model received the answer file. The protocol, documents, labels, role routing, model digests and inference script were locked at 940a391 before generation. Scoring and verification code were finalized during inference, before aggregate scoring. This was an internal engineering freeze without external custody or preregistration. Developers knew the examples. First-pass results are preserved separately from post-hoc work.

The local language lead was MedGemma 27B for English and EXAONE 4.5 33B for Korean. Qwen 3.5 27B served as the second reader. The local gateway enforced structured generation with temperature zero. The retrieval comparator used lexical scoring to retrieve two synthetic examples from a 12-example library. This small retrieval ablation cannot represent all RAG methods. Each reader used original numbered lines. Duplicated, out-of-range or malformed selections failed the response. Known patient, report, revision, prompt and model identifiers bound proposals to inputs. No generated text was accepted as primary evidence.

The deterministic catalogue used the existing v9.1 evidence verifier. The guarded arm diverted potentially negated, uncertain, historical, conditional, amended, instructional and indication contexts before allowing research links. The expanded rule arm added a restricted whole-clause referral grammar with original quote verification. The hybrid allowed additional referrals only when language lead, second reader and that verifier agreed. Models therefore could propose outside the original catalogue, while the hybrid remained a subset of the expanded rules. Neither model could close care or veto a guarded finding. Raw outputs remain untrusted research evidence.

The mention endpoint required exact category and line agreement. Failed responses contributed no predictions and retained all references. Recall differences use 5,000 paired resamples of the 24 translation clusters, reporting descriptive percentile intervals. This endpoint cannot measure lesion identity, specimen concordance or completed care. Graph eligibility uses a distinct endpoint, with one report per artificial patient, FHIR conversion, rule hyperedges and a one-day evaluation horizon. A link requires a single supported source match and a non-abstaining detector. Raw edges are retained for audit. Separate historical two-target FHIR fixtures test sampling milestones and changes to procedure evidence.

## Results

|Method|TP|FP|FN|Precision|Recall|F1|
|---|---:|---:|---:|---:|---:|---:|
|Language lead|21|21|13|.500|.618|.553|
|Lead with retrieval|19|17|15|.528|.559|.543|
|Second reader|28|24|6|.538|.824|.651|
|Original deterministic catalogue|23|2|11|.920|.676|.780|
|Guarded catalogue|23|0|11|1.000|.676|.807|
|Expanded verifier|33|0|1|1.000|.971|.985|
|Hybrid|32|0|2|1.000|.941|.970|

![Matched and unmatched source mentions](figure.png)

**Figure 1.** Counts share a denominator of 34 reference mentions for recall. Unmatched outputs are false positives. The graph-link endpoint is excluded.

There were 144 calls, 4,340 recorded generated tokens and 388 seconds of summed request time. Twenty responses failed the generation or structural checks, including 19 invalid links and one generation failure. The hybrid recall difference versus the original catalogue was +26.5 percentage points (descriptive interval +8.8 to +50.0). Against the expanded verifier it was −2.9 points (−8.8 to 0.0). Hybrid recall was 17/17 in English and 15/17 in Korean. A Korean referral was missed by the lead and a separate Korean pathology term lay outside the verifier. These data cannot establish language bias, particularly because different models served each language. Forty-two reports triggered additional review. No human time was measured.

Among 27 historical edges the guard retained three eligible links and diverted 24, including all nine negative-case edges. The earlier nine historical mention anchors used looser criteria, so these counts are not directly comparable. On fresh reports two of 22 raw edges qualified. All ten edges on negative reports were diverted. Underlying legacy inference remains unchanged. Diversion is containment, not proof of correct graph reasoning.

Twelve synthetic coverage scenarios separated supported, partial, rejected, unresolved and conflicting states. Five procedure perturbations in each of two languages removed milestone support, including deletion, voiding, changing target and moving the procedure outside the valid interval. Restoration of the untouched packet restored support. This is counterfactual testing of software invariants, not a causal effect on patients. Five thousand layout perturbations derive from only 20 prior reports. One hundred were routed through the full graph check. Neither count increases independent patient sample size.

## Failure analysis and next experiment

After first-pass inspection, the Korean pathology extension found 16 of 22 references with one false positive on a separate 32-report challenge. A Korean conditional escaped the guard. Mixed negative and positive assertions caused excessive abstention. After that set became development evidence, a scoped verifier allowed explicitly distinct specimens or named unrelated negative findings and expanded conditional detection. Development performance was 20/22 with no false positives. Two valid referral mentions next to a cancelled biopsy remained unresolved. The new 20-report check yielded 10/10 and zero false positives. Its templates overlap development and the design is internal. It tests the scoped deterministic verifier only. Neither later experiment updates the original hybrid score.

Clinical deployment is unwarranted. The current design cannot establish completion, and a rule requiring extra agreement can lose sensitivity. Future work should compare adjudicated false closure, recognition of true completion and review time simultaneously under external governance. The proposed protocol is in [SITE_PLAN.md](SITE_PLAN.md). External bilingual adjudication, institutional permissions, safety oversight and independent replication are pending. Human authors must verify contributions, disclosures, regulatory status and citations before submission.
