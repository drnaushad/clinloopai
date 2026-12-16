# T19 — authorization enforcement checkpoint

Default-deny serving boundary and seven scoped research operations are implemented and verified. **This is not full functional requalification of every legacy route.** Unsupported features remain unavailable rather than falling back to coarse roles. No clinical or production activation occurred.

Baseline `0cd29accde6815b280d933367548eeaa334bb5b7`; implementation `8e545106462b48889cd284308f5d97863dc79a57`. Branch `feature/phase1b-t19-enforcement-20261203`.

## Simple explanation

A login or administrator title cannot open a patient's record. The server requires an explicit current grant for the exact institution, source, patient and action. It checks permission before reading and before releasing results. Revocation, expiry, failed auditing and wrong identifiers deny access. Emergency access remains disabled. The original report is accessible only through its authorized versioned evidence path.

## Engineering evidence

- Locked **2,934** + exact host **116** = **3,050** passing main tests; **334** passing subtests; no final failures. One optional imaging capability remains unavailable. **102** pinned dependencies match; no dependency downloads/changes.
- **152** new T19 tests including **25** independent HTTP tests. Independent24-case packet was frozen before implementation. **8/8** copied-source mutations killed; exact reviewed source hashes preserved.
- Actual fresh-profile Chrome/CDP exercised the actual T09/T18/T19 API: allowed summary, wrong-patient denial, synchronous clearing, no persisted credentials, three viewport widths and no runtime exceptions. A delayed-response UI race is separately marked as mocked fetch, not actual inference.
- Historical300-case benchmark (207 development/93 holdout): every non-provenance field equals T18. This is compatibility evidence, not clinical accuracy.
- **23** protected workspaces / **16,681** tracked fingerprints;179 prior public T17 and77 T18 evidence files unchanged. Saved heads/statuses checked where available; older records preserve file fingerprints only.
- Ten actual synthetic summary requests: median27.55ms, max38.65ms,2006-byte payload. SQLite/WAL2,245,712bytes; peak process RSS1,683,996KiB includes existing pipeline/import dependencies. No load or hospital SLA claim.

[Architecture and threat model](ADR_T19_END_TO_END_AUTHORIZATION.md) · [endpoint/policy/test matrix](T19_AUTHORIZATION_MATRIX.json) · [machine receipt](../qualification/t19/t19-acceptance-receipt.json) · [independent findings](../qualification/t19/independent-final-security-review.md) · [browser results](../qualification/t19/browser-runtime.json) · [commands](../qualification/t19/COMMANDS.md).

## Actual safety defects reproduced and fixed

Legacy patient-filtered audit rows disclosed co-patient details; damaged access-ledger chains did not block reads; terminal ledger deletion escaped chain-only verification. Tests reproduced all three. Safe audit projection and access-head binding into existing T18 audit receipts now fail closed. A callable legacy app was removed from the supported runtime composition, and failed callbacks retain durable preaudit plus attempted postrollback outcome. Scoped workflow updates roll back on expiry/audit/output failure.

The default app schedules none of the four old background jobs and mounts no legacy/static root. Historical tests reconstruct only old routes in an explicit synthetic fixture with no original worker lifespan. Their27 import adaptations preserve every other byte/assertion. A mixed focused run initially collected T19 before legacy token setup and exposed existing import-time token ordering (9 legacy401s); this is retained in logs, not hidden. The final normal locked suite passes all historical assertions; no authentication tests were weakened.

## Completion boundaries and pending acceptance

Seven enabled families (summary/count, history, graph relations, evidence, summary export, administrative workflow, generic patient audit) have allowed/denied tests, expiry/revocation and actual persistence integration. The119 baseline decorators and36 worker/library candidates are inventoried. Unknown paths fail closed before body parsing. Public fixed synthetic demo gateways remain isolated; they confer no hospital authority.

The roadmap's broad criterion requiring positive and negative qualification for **all** patient route families remains pending for legacy uploads, active model contexts, EHR/PACS, ingestion, broad pilot/admin/global analytics and workers. Those functions are blocked, not declared working. No positive-path test or clinical approval is fabricated for unavailable features. Restoring them safely remains a scoped engineering follow-up; this checkpoint must not be treated as full legacy feature acceptance.

Human institutional/privacy/security/clinical reviews, real identity-provider lifecycle, external audit anchoring and independent penetration/load tests remain pending. The local guard does not qualify streaming or external side effects. Network delivery cannot be atomic with later revocation; an already committed authorized workflow action is not undone by disconnect. Pre-T19 history cannot gain retroactive authenticity. See ADR for exact limits.

No real records, credentials, model calls, external sandbox calls, paid calls/downloads, push, merge, deployment, shared migration or service restart. **Paused before T20.**
