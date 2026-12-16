# T13 prospective scientific evaluation and error-analysis protocol

Version 1, synthetic engineering preparation only. No enrolled patients, executed external validation, actual LLM inference, clinician labels or claimed clinical benefit.

## Locked design before independent test access

Define intended user, report types, setting, clinical action, eligibility, source completeness, follow-up horizon and safety boundaries before data collection. Register cohort construction, software/rules hashes, model/provider/checkpoint and prompts, decoding, retry/abstention rules, input context, tool access, compute/token budget, exclusion rules and analysis plan before opening references. Preserve patient/document/site and template lineage plus chronological acquisition windows; explicitly audit duplicates and semantic near-duplicates across development and evaluation. Hold entire patients and institutions/time periods out where the estimand requires it. No training or prompt tuning against the locked reference set. All current synthetic fixtures are development/contract demonstrations, including sealed_simulation.

Two qualified independent annotators plus separate adjudication establish complete instance references. Record qualifications and agreement before adjudication; include positive, negative, uncertain, incomplete, English, Korean, mixed-language, multi-target and longitudinal reports. Do not force an uncertain finding to a certain target or invent patient mappings. Retain source text and original disagreements. Incomplete negative documents cannot establish absence. Record reasons for every ineligible case prospectively; never exclude failed/refused/unprocessed eligible reports from denominators. Pending labels stop confirmatory scoring, rather than disappearing.

## Fair paired arms and ablations

Rules-only, LLM-only and hybrid must use the same eligible cohort, source versions, available clinical history, target definitions and evaluation cutoff. Separate raw extraction, grounded interpretation, linkage/coverage and administrative workflow. Freeze an actual output for each arm, including errors, refusals and missing processing; record mocked outputs as mocked. No provider calls occur in T13. Planned ablations remove one component at a time (language normalization, target extraction, temporal linking, provenance checks or retrieval) only inside offline synthetic experiments; do not disable R018 or production containment. Report all prespecified comparisons, not the best arm or subgroup alone.

## Statistical analysis plan pending statistician approval

Primary offline estimands: all-eligible instance recall and precision, with F1 secondary; prespecify clinical safety outcomes separately. Report exact TP/FP/FN, eligible cases/instances, processing coverage, duplicates, linkage errors, ambiguous assignments, false closure and unsupported closure with explicit denominators, plus conditional state/deadline errors and unassessed counts. Keep historical rule-level scores in a different table with their original definitions. Use deterministic T12 matching without unsupported ambiguous credit. Compare paired differences on the identical cohort, whole-patient cluster resampling and fixed seeds; missing patient groups or insufficient/undefined resamples yield unavailable intervals. Current bootstrap covers precision/recall/F1 only; it is not a rare-event safety bound or site-level generalization estimate.

Report micro, case-macro, rule-macro and prespecified EN/KO/mixed and report-type strata with counts and uncertainty. Prespecify multiplicity control, clinically meaningful effect, sample-size rationale and acceptable false-closure bound with an independent statistician before enrollment. Do not derive clinical sample size or safety thresholds from these tiny synthetic fixtures. Repeated site/patient/time correlation and rare events may require hierarchical or exact methods beyond this harness; label these analyses pending rather than manufacturing intervals. Sensitivity analyses must retain uncertain references visibly and show exclusions rather than alter confirmatory labels. Publish failures and missing processing.

## External validation and measurable patient benefit

Plan independently governed South Korean and United States cohorts with complete sources, local clinical terminology, site/patient/temporal isolation and qualified bilingual annotation. Patient identity, consent/waiver, legal basis, institutional authorization, care-team access, security and regulatory assessment are separate gates; a synthetic namespace is not authorization. Run a prospective silent pilot before any care-changing workflow. Keep clinicians responsible for decisions; independently monitor missed follow-up and unsupported closures, incident escalation and stopping rules.

Offline F1 cannot show patient benefit. A subsequent authorized clinical study should prespecify time to appropriate follow-up, missed follow-up, inappropriate completion, review burden/minutes, alert burden and disparities, with a credible comparator and adjudication. Predefine how death, transfer, lost follow-up and competing events affect denominators. Human-factors and implementation outcomes accompany accuracy. Only completed authorized studies may support clinical effectiveness claims.

## Reporting framework

Use [TRIPOD-LLM](https://www.nature.com/articles/s41591-024-03425-5) for transparent LLM study reporting, including data/model/prompt and evaluation descriptions. Use [DECIDE-AI](https://www.nature.com/articles/s41591-022-01772-9) when reporting a future early-stage live clinical evaluation, including workflow and human factors. These reporting guidelines do not validate this app or grant clinical authorization. Sources consulted 2026-12-03; no guideline checklist or external data was downloaded into the application.

Pending owners: clinical PI and bilingual annotators, independent adjudicator, biostatistician, hospital safety/privacy/security leads and local regulatory reviewers. No names, credentials, approvals or labels are fabricated.
