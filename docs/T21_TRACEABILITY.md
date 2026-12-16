# T21 requirement-to-contract-to-test matrix

| Requirement | Source / preparation artifact | Acceptance evidence |
|---|---|---|
| Two blind bilingual readers + independent adjudication | clinical_study.blinded_packet, annotation_record, adjudication_form; protocol annotation guide | frozen test_t21_independent; test_t21_annotation_independent divergent/agree/tamper controls |
| Exact patient/site/document/template/time separation | validate_design plus unchanged T13 freeze_reference | mandatory/exhaustive/malformed/overlap/offset/site/template adversarial tests |
| All eligible instances, missing arms/cases and pending gold | dry_run reuses original commitment and T13/T12 | exact scorer equality/7case denominator/unrun/pending/stale/foreign tests; existing T12/T13 suite |
| Instance metrics, paired cluster uncertainty and rare safety | unchanged instance_accuracy/reference_integrity; rare_event_upper | hand-computable bounds and numerical input refusals; existing independent scorer audit; SAP explains invalid clustering/undefined estimates |
| Actual LLM/hybrid/graph comparison without fabrication | actual-arm unavailable; historical qualification audit | actual-label refusal; qualification-blockers.json hashes96requests/no qualified configs/73invalid Epic IDs |
| Retrospective multicenter + prospective silent-pilot design | T21_CLINICAL_VALIDATION_PROTOCOL, T21_STATISTICAL_ANALYSIS_PLAN, T21_SITE_AND_SILENT_PILOT | Proposed sample-size assumptions/endpoints/monitoring; no enrolled patient or clinical benefit estimate |
| External approvals/release eligibility | study_gate + T20 inherited blocked release | forged caller approvals/invalid pin tests; all real authority flags false |
| P01 synthetic silence and urgent referral record | silent_projection + create_silent_study_app (no-data harness only) | route/job/card/action/outreach/graph/export/cache/worker unit denies; actual raw-ASGI + TestClient denial; urgent no-send/missing metadata tests |
| P02 provenance/restore/retry/failure preparation | immutable committed coordinator/review artifacts; inherited T09–T20 copy-only recovery contracts | exclusive0600 prepare/score round trips; malformed/oversized/stale/self-rehashed tamper refusals; unchanged full T09/T18/T19/T20 tests. Actual site restore/contact/cursor/acquisition not qualified |
| Historical requirements and old misleading recommendations | T21_HISTORICAL_REQUIREMENTS; notices in legacy protocol/runbook | T01–T20 evidence preserved; old numeric defaults never become current approval |
| Human review, no optimization/activation | pending exact-source review packet; no production routes/stores/models | hashes/locked suite/host complement/mutations/benchmark/receipt; all11exclusions stay pending |

Hashes/declared reviewer names/metadata do not authenticate identity, true independent sealing or clinical truth. Actual source flow, institution approvals and site P01/P02 installation qualification remain release blockers. Synthetic frame dates, labels and metrics are hand-computable test data, not clinician labels or actual model inference. No source expectations, frozen labels, dependency locks or existing scorer tests are weakened.
