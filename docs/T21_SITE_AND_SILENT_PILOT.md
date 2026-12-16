# T21 site preparation and silent-pilot acceptance records

Uninitiated proposals for South Korea and the United States. No hospital, real-data connection, ethics approval or legal determination is asserted. Obtain jurisdiction-specific institutional advice; this is an engineering checklist, not legal guidance.

| Record | South Korea site preparation | US site preparation | Current state |
|---|---|---|---|
| Accountable institution/PI | Named site, departments, specialty and Korean-language qualifications | Named site, departments, specialty and English/mixed-language qualifications | Unassigned |
| Ethics and data authority | Local ethics/IRB, consent/waiver and lawful processing/transfer/retention determination | Local ethics/IRB, consent/waiver, data-use/privacy and transfer/retention determination | Pending external verification |
| Regulatory/intended use | Institutional specialist assessment of applicable Korean requirements and product claims | Institutional specialist assessment of applicable US requirements and product claims | Pending; no classification/approval inferred |
| Reference custody | Two verified independent bilingual specialty reviewers, third adjudicator, external custodian | Two verified independent specialty reviewers, third adjudicator, external custodian | Pending |
| Patient/source identity | Source namespace, authoritative hospital ownership/version/alias verification | Same, including vendor-specific validated FHIR identities | Pending; no truncation/invented mapping |
| Data flow and security | Raw bytes→immutable envelope→authorized research store→restricted review; encryption, SSO, least privilege and audit/retention | Same; no cross-site raw evidence export without separate authority | No real data authorized |
| Release and acquisition | Exact reviewed source/config/dependency/model receipts and independently pinned artifact; fail-closed admission | Same; authentication alone does not qualify Epic sync or content completeness | Blocked by T20/T17 and XP01–11 |
| Restore/rollback | Copied synthetic drill first; external current-policy/anchor/revocation check before any future cutover | Same | Synthetic T09/T20 evidence only; no clinical cutover |
| Safety route | Named usual-care recipient, human contact method, on-call coverage and escalation documentation | Same | Proposed, no messages sent |
| Study monitoring | Approved sampling frame, SAP, sentinel incident and stop/restart authority | Same | Pending; no automatic go-live defaults |

## Synthetic P01/P02 rehearsal and limits

`create_silent_study_app()` mounts only a fixed `/study/status`, no patient sources, models, stores or background workers. Every clinical route/method is denied before body processing. It cannot accept trusted grants or switch to clinical mode. Actual ASGI tests probe patient summaries/graph, exports, FHIR sync, cards, outreach, close actions, agent/model endpoints and queued-job paths. The policy helper separately refuses patient surfaces and permits only synthetic review documentation. Urgent metadata completeness never authorizes sending or emergency access.

Study packets and prediction commitments round-trip through the bounded512000-byte strict reader, exact hash/config/design revalidation and exclusive0600 outputs. Tampering, missing/pending gold, wrong-source dates, held-out leakage, stale prediction commitments, forged approval booleans and unqualified actual-arm labels fail closed. Exact T09/T18/T19/T20 copied-store rollback/restart/revocation/audit tests run in the full suite; they remain attributable to those implementations, not new hospital proof.

This no-data harness is deliberately separate from legacy clinical applications. Passing it **does not prove** that setting a silent-mode environment variable makes an existing hospital deployment safe. No existing service is reconfigured. Real P01/P02 installation qualification still requires a complete mounted-route/job/card/cache/proxy/log inventory; authorized review-only graph/export controls; failure/retry/cursor/restore drills against copied site-format data; degraded acquisition visibility; actual human safety-route exercises; and independent security/clinical acceptance of the exact release. Network delivery/revocation races and coordinated whole-database rollback require external safeguards.

Before a future prospective pilot, the coordinator must verify all independent approvals and current gates, freeze cohorts/source cutoffs/model budgets and confirm every patient-bearing path stays silent. Any attempted disclosure/action or integrity failure pauses the study. Missing acquisition windows and offline models remain explicit failed/unrun cases. There is no command in T21 to activate an institutional pilot, model, EHR connector or clinical workflow.
