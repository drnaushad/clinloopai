# T18 — patient and care-team policy, separated from authentication

Status: inactive synthetic engineering contract. Baseline
`4fb6416c976cc8543cb82de8967fdd27f2afa522`. Production route enforcement is T19.

## Problem and trust boundaries

Existing `auth.User` carries a display name and ranked role. The OIDC adapter maps
provider groups to that role; neither establishes patient or care-team entitlement.
Caller-selected owner filters and FHIR references must never provide access rights.
This change adds an opt-in identity context and a separately provisioned policy.
It does not claim the existing routes have acquired patient authorization.

Assets: original reports, graph/store/worklist records, models, exports, workflow
changes and patient-scoped audit. Threats: forged identities/roles, wrong source or
institution, excessive delegation, service/human confusion, stale grants/sessions,
conflicting allows/denies, concurrency, deferred output and erased audit history.

Trusted inputs are startup identity configuration, offline institution-managed
account seeds, source-bound copied T09 stores and a trusted clock. HTTP/JSON,
JWT claims, legacy `User`, FHIR relationships, team/owner names and model output
are not policy authorities. This is a synthetic policy prototype; no institution
or clinician approval has been fabricated.

## Decisions

1. `principal_auth` accepts one explicit access-JWT profile: pinned RSA public keys,
   RS256, `typ=at+jwt`, known `kid`, exact issuer/audience, nonempty exact subject
   and session ID, integer iat/nbf/exp, no clock skew and lifetime at most3600s.
   Duplicate JSON keys, unknown headers, wrong token types, algorithm confusion,
   signatures and malformed times refuse. No discovery/network/credential file.
   Institution comes from trusted configuration. Role/team/tenant token claims
   never create app grants. Actual provider profiles/rotation remain unqualified.
2. Subjects use exact issuer+subject identities, not truncated names. Principal
   handles are immutable and checked against a process-local weak issuance
   registry bound to exact object identity, complete fields and configuration
   digest. Reconstructed or mutated handles refuse; restart requires authentication.
   Arbitrary malicious Python execution remains outside this in-process boundary.
3. Policy bootstrap occurs only in a copied T09 research database. Server-seeded
   human managers may change policy; service identities cannot manage it. No API
   command can add managers/accounts or delegate managerial authority. Management
   does not grant clinical access. A different manager must explicitly grant a
   manager clinical scope. Self-grants/self-membership and indirect team self-grants
   refuse. Human and service roles/memberships cannot be interchanged.
4. Grants bind exact T05 PatientIdentity, source namespace, principal or explicit
   team, role cap, actions, allow/deny, start, expiry and revocation. Memberships
   are explicit expiring server-managed records. Source/tenant mismatches refuse;
   no wildcard or inferred FHIR/team assignment exists. Eligible denies override
   eligible allows. Scheduled starts bound decision expiry; revoked IDs cannot
   be reused. Bounded leases are at most86400s; institutional alternatives need review.
5. Role caps are explicit, not ranked inheritance:

   | Role | Maximum permitted actions (each still needs explicit grant) |
   |---|---|
   | viewer | read,list,count,graph,evidence |
   | navigator | viewer actions,workflow |
   | clinician | viewer actions,workflow,assign,export,model |
   | researcher | viewer actions,export,model |
   | service | ingest,model |
   | auditor | audit |

   A workflow permission is not clinical approval or permission to bypass R018.
   Policy managers do not implicitly get any of these clinical actions.
6. Four additive tables hold immutable content-addressed policy states, source/
   configuration/bootstrap metadata, a revision/head and last T18 audit ID/hash.
   Full prior states and T09 legacy records remain intact. Atomic changes use
   expected revision CAS inside the existing SQLite write transaction. Commands
   are fully validated before state writes. Denied management attempts are audited
   without patient content. Reasons/provenance are stored as digests, not approval proof.
7. Every decision rechecks current state and hash-chained audit bindings; there is
   no allow cache. Decisions bind principal/credential, source/patient/action,
   revision, policy hash and time. They are not bearer capabilities. Revoking a
   grant/membership/session or disabling an account takes effect on the next check.
   Audited observed time detects ordinary clock rollback. Terminal audit deletion,
   missing state/tables/heads and altered roots fail closed. Coordinated whole-DB
   rollback/rewrite still requires independent external audit anchoring.
8. `enforce` is a short synchronous synthetic callback contract: evaluate and insert
   a tentative decision audit before callback; hold the same policy transaction;
   nested-savepoint rollback on failure; recheck identity/session/time/scope/root
   before release; require detached JSON under512000bytes. Deferred streams,
   nonfinite values and stale output refuse. Output is withheld until outer commit.
   Audit INSERT is **not durable before callback**: external model/network/EHR side
   effects are unqualified. T19 needs durable preaudit plus a separate lifecycle
   design before such activation. No callback here accesses real patient data.

## Emergency access

Disabled. `emergency`/`break_glass` are unknown actions and cannot be granted.
A future institution-approved policy must define eligible identities, precise
patient/action scope, strong authentication, reason, short expiry, independent
review, audit/notification, revocation and downtime handling. Medical urgency or
an admin role alone must not create a bypass. No such path is enabled by T18.

## T19 enforcement obligations

Bind the verifier/policy from trusted startup configuration. Resolve alternate
IDs through institution/source-qualified minimal metadata, never fetch report
content to decide access. Scope list/count queries before fetching and recheck
individual detail/graph/evidence/export/model/workflow/audit/background paths.
Reject stale responses after patient/session switching. Integrate provider logout,
revocation, key rotation, real access recording and externally anchored audits.
Long-running processing and streamed evidence need preaudit and per-boundary
revalidation, not a cached allowed Decision. Preserve R018 clinical containment.

## Authoritative security basis

The [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
supports deny-by-default and checking each request. [RFC8725](https://www.rfc-editor.org/rfc/rfc8725.html)
requires audience/issuer validation and distinct validation profiles for different
JWT uses. These principles guide this bounded design; no standards compliance,
penetration-test certification or hospital security approval is claimed.
