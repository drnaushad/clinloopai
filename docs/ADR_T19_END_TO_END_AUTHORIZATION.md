# T19 — fail-closed serving boundary and scoped research operations

Status: isolated synthetic engineering implementation, inactive clinically. Baseline `0cd29accde6815b280d933367548eeaa334bb5b7`. No institution approval, real identity-provider qualification or production activation.

## Root causes and repair

Legacy `api.py` mounted broad role-token routes, global counts/worklists and a static root. Its lifespan automatically scheduled four workers, outside request authorization. Patient graph/documents/pilot/audit routes trusted coarse roles and global stores. A shared-token research gateway executable allowed report processing without T18 patient entitlements. Wrapping only detail endpoints would leave indirect access paths open.

The default `src.clinloop_engine.api:app` now exposes only the T19 app. Unconfigured, it denies patient routes and runs no workers. Configured through trusted Python construction `authorized_api.create_app(policy,verifier)`, it accepts only an exact T18 policy/verifier pair bound to one copied T09 source. HTTP/env values never create policy authority. No static root, legacy router, CDS, MCP or model transport is mounted. Legacy handler definitions are retained as libraries; only a noncallable route/exception/middleware specification is retained for historical synthetic regression reconstruction. `tests/legacy_api_fixture.py` creates that historical app without the original worker lifespan; its only startup seed is explicit in-memory demo data. It is not a serving entrypoint or security evidence. Twenty-seven historical test imports change; inverse substitution reconstructs every original byte, preserving assertions. No assertion, expectation or test is removed.

This is a deliberate compatibility break at the supported serving boundary: old patient URLs return unavailable, even with administrator or former public-role tokens. Availability is not restored by an insecure fallback. Public static synthetic website assets and the separate fixed-report-only public model gateway remain unchanged. The T10 preview still creates only fresh, hash-frozen synthetic seeds, with no hospital/upload configuration. Neither grants access to a hospital store. The former shared-token report gateway CLI now exits unavailable; its pure factory is retained for historical offline synthetic tests, not mounted or approved for serving patient data.

## Enabled paths and action requirements

Every scoped path is `/api/v2/sources/{exact_source_namespace}/patients/{exact_local_id}/{operation}`. No alternate-ID discovery, implicit patient alias, owner-selected scope, wildcard, all-patient roster or aggregate is offered.

| Operation | Method | Required explicit T18 actions | Projection |
|---|---|---|---|
| summary | GET | list AND count | T10 paginated instance summaries/count for this patient |
| history | GET | read | Original T09/T10 instance revision history |
| relations | GET | graph | T10 patient-partitioned graph relation page |
| evidence | GET | evidence | Exact versioned T10 evidence chunks/hash; no truncation |
| export | GET | export AND list AND count | Same paginated summary projection only, not original reports |
| workflow | POST | workflow | Version-checked administrative state; actor from verified identity |
| audit | GET | audit | Patient-selected event id/time plus fixed generic action only |

Graph traversal never uses a caller-selected global root. Evidence identifiers must belong to the scoped patient/snapshot/obligation. Summary's total requires count permission before content retrieval; no unauthorized roster preload or hidden global counts. Backend assessments and R018/T04–T18 clinical safeguards are unchanged. Clinical closure remains unavailable. New `ResearchWorklist` per request avoids shared authorization/response caches; immutable data still follows exact source partitions. Pagination and evidence retrieval check authority independently on each request.

Uploads, attachments not represented by the versioned evidence contract, ingestion, external model context, EHR/PACS calls, pilot exports/administration, global searches/analytics, policy changes over HTTP and background sync/escalation/scanning are **unavailable**. This qualifies containment of those route families, not their functional reintroduction. The matrix records disabled paths explicitly; an allowed test is not fabricated for an unavailable operation. Restoring any such feature requires its own scoped contract and tests. T20 approval alone must not silently enable them.

## Request and transaction lifecycle

1. Pure ASGI gate validates exact path/method/source and one bearer header. Trusted verifier produces the T18 opaque principal. All required actions are checked before request-body parsing or adapter execution. Unknown paths and malformed scopes are content-free audited denials when a policy store is available; unavailable authorization always denies.
2. Boundary commits scope-specific T18 decision audits before the local callback. It then holds the existing SQLite writer lock, checks access-ledger integrity and atomically revalidates all actions against the same policy revision.
3. Scoped access recorder runs before adapter retrieval. The fixed local adapter operation executes inside nested existing transactions. Detached finite JSON must fit the unchanged512000-byte wire boundary. Authority/expiry is checked again before commit; workflow writes roll back on stale views, failed audit, expiry or invalid output.
4. Access-log id/hash head is bound into the existing hash-chained T18 completion audit. Ordinary access-row alteration and terminal/all-row deletion after the first T19 anchor deny future callbacks. T18 root/head binding remains authoritative. Whole-database coordinated rollback/rewrite still requires external anchoring. Pre-T19 access history has only its prior chain guarantees; it cannot acquire retroactive external authenticity.
5. On callback failure, all tentative local state changes roll back. Durable scope preaudit remains; a separate generic failure outcome is attempted after rollback. If audit storage itself is unavailable, failure recording may be unavailable and no output is released. Do not claim successful access or authoritative outcome in that state.
6. ASGI buffers bounded response bytes, revalidates original scope/revision and audit integrity before sending and emits generic errors with no report content. Responses are no-store/no-cache; no redirects, file streams, lazy outputs or shared response caches. Policy revocation linearizes at authorization checks/writer locking. Network delivery cannot be atomic with revocation after the final check, nor can delivered data be recalled. Disconnect does not imply a committed workflow action was undone; callers refresh its version before retry.

No external side effect, long model call, active ingestion worker or streaming transport is qualified by this short local transaction boundary. No blanket callback authority is exposed over HTTP. Legacy libraries are not an entitlement authority; arbitrary trusted Python execution that mounts their routers lies outside the remote threat model and is forbidden in a supported serving composition.

## Disproved assumptions

Independent synthetic tests reproduced and fixed:

- Patient-filtered legacy access-log rows could include other patients and free-form detail. Safe audit projection removes co-patient/actor/client/detail fields; no synthetic claim that SQL filtering alone suffices.
- T18 policy audit integrity did not check the separate legacy access ledger. Boundary now checks both chains.
- Local access-chain verification accepted terminal deletion. T19 completion audit anchors the access head.
- A retained callable legacy app could be launched directly. Runtime now retains only a noncallable regression specification, and the default app is fail-closed.
- Callback failure rolled back its outcome event. Durable preaudit plus separate postrollback failure receipt distinguishes attempt/completion.

## Browser and operational containment

The exact UI asset allowlist is `/research/`, `/research/authorized.js`; `/health` returns fixed research status only. Credentials are memory-only; no local/session storage or cookie authentication. Patient/source/token changes synchronously clear results and abort requests; generation checks reject delayed stale responses. Text rendering uses textContent; clinical evidence remains original rather than translated/recomputed. Labels/status support English/Korean. Fresh-profile Chrome/CDP tests use actual synthetic ASGI data; a controlled deferred fetch is separately identified as a UI race simulation. No signed-in personal browser or credentials are accessed.

Supported container launch disables access URL logs; deployments must do the same in proxies/APM and must never log token/query/body content. This task does not configure real proxies or authorize serving. Human security/privacy/institutional reviews, real provider lifecycle and independent penetration/load tests remain pending. API performance includes current T09 imports and full audit verification, with no hospital SLA/scalability claim.

## Security basis

[OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) supports default denial, per-request checks and static-resource protection. [RFC9111](https://www.rfc-editor.org/rfc/rfc9111.html) defines no-store caching semantics. These inform implementation; they are not a compliance certification or permission to process real patient data.

Pause before T20. No push, merge, deployment, shared database migration/restart, real records, credentials, model calls or clinical activation.
