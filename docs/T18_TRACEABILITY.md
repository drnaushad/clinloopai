# T18 acceptance traceability

| Contract | Implementation | Verification |
|---|---|---|
| A01 exact source/patient/institution/action scope | PatientIdentity-bound grants; deny-first policy; no source alias inference | independent exact_namespace_patient_and_action_scope; forged roles/owner/FHIR input denial |
| A02 absent/stale/revoked/forged authority | process-bound verified principals; explicit accounts; fresh grant/member/session checks | absent_forged; exact-type forgery; revoke four forms; stale decisions; identity strict claims/signature confusion |
| Manager/service separation and no delegation | seeded managers; per-role caps; no account/manager command; self/team safeguards | invalid_privilege_changes_atomic; manager explicit clinical grant; service positive+negative cases |
| No processing before authorization | short synchronous enforce callback; bounded detached JSON; recheck before output | callback sentinel denial/audit failure; nested rollback; deferred/nonfinite/expiry/principal/policy-change output refusal |
| Versioned decisions/cache invalidation | revision/root/subject/credential/patient/action/time bindings; no allow cache | immutable+nontransferable decision; stale CAS; scheduled deny boundary; clock rollback |
| Atomic policy changes/audit provenance | copied T09 SQLite transactions; CAS states; separate access audit head | two actual concurrent writers; failure rollback; reopen; table/root/audit loss; terminal decision deletion |
| Disabled emergency access | unknown actions refused; no role bypass | emergency/break_glass denial; invalid command atomicity |
| Production containment and T19 contract | opt-in auth adapter; no active endpoint/store/model integration | explicit adapter tests; full locked regressions; documented route-inventory and durable-preaudit obligations |

Independent semantic references and first failing tests were frozen before policy
implementation. Detailed test names, RED/GREEN logs, review reconciliation,
mutation receipts and exact source hashes are in `qualification/t18`. Existing
T04–T17 tests/reference bytes and all protected workspaces remain preserved.

Engineering acceptance does not approve a hospital deployment. Institution-managed
identity provisioning, policy choices, provider lifecycle, external audit anchoring,
security/privacy review and real route enforcement remain pending.
