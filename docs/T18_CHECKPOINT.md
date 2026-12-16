# T18 — Patient and care-team authorization checkpoint

## Engineering result

T18 is complete within its isolated synthetic engineering scope. A signed login establishes identity; it does not grant clinical access. Explicit institution/source/patient grants are required. A manager without a clinical grant cannot read a patient's information. Team expiry, revocation, explicit denials and stale sessions are enforced. Emergency access is disabled.

Baseline: `4fb6416c976cc8543cb82de8967fdd27f2afa522`.
Identity implementation: `b7e3faab719330cea17d102ae487a82548f8bdde`.
Policy implementation: `036c096362353c8f25da329f20425653c7c5954c`.
Branch: `feature/phase1b-t18-authorization-20261203`.

## Architecture and exact review

[ADR](ADR_T18_PATIENT_TEAM_AUTHORIZATION.md) records the threat model, trusted provisioning, role/action matrix, expiry boundaries, versioned decisions and emergency policy. [Traceability](T18_TRACEABILITY.md) maps requirements to tests. Additive immutable policy snapshots, compare-and-swap revisions, revocation history and hash-bound audit receipts use existing T09/LoopStore transactions. No original clinical evidence is duplicated or patient mapping inferred. Caller roles and FHIR references confer no authority.

Opaque verified principal provenance prevents reconstructed contexts from acquiring privileges. Every decision checks policy integrity, principal freshness and exact source-qualified identity. Callback enforcement rejects deferred outputs, checks permission again before release and holds bounded detached results until transaction commit. The callback profile is restricted to short, synchronous, local research operations: its initial audit INSERT is not independently durable before the callback, so external effects, long model calls and streaming are unqualified. No production endpoint calls this policy yet.

The independent reviewer froze 19 synthetic semantic cases before implementation; independently authored tests first failed because the module was absent. Adversarial findings produced fixes for exact-type principal forgery, post-callback expiry/freshness, deferred output and terminal audit deletion. Final exact-source hashes and review notes are recorded. Twelve selected mutations were killed across successive reviewed revisions; this is not exhaustive penetration testing. No human approval was synthesized.

## Reproducible verification

- Focused: **66 passed**. Final locked suite: **2,782 passed +334 subtests**; exact Git/Node host complement: **116 passed**. Total **2,898 main tests**, no failures; one optional torchxrayvision capability remains unavailable and excluded.
- All **102** pinned installed dependency versions match. No dependency changes/downloads. Existing local image and archived wheels only, with container network disabled and source mounted read-only.
- Historical 300-case synthetic benchmark (207 development/93 holdout): every non-provenance field equals T17. This checks historical compatibility, not hospital performance.
- Bounded measured matrix: 20 patients, 20 allowed/20 denied decisions, zero unexpected decisions; 20 guarded callbacks. Median decision 1.44ms; reopen integrity check 2.75ms; SQLite/WAL 1,627,712bytes. See raw results for timings/RSS; no clinical accuracy inference.
- 22 previous workspaces retain **15,592** tracked fingerprints; 179 prior public T17 evidence files unchanged. Available saved heads/statuses also verified. Older manifests preserve content fingerprints only; no new historical head claims.

From this workspace, run the copied evidence scripts with the original evidence directory preserved: `python3 -B ../phase1b-t18-20261203-evidence/host_verify.py`; container commands and offline install/test steps are in `qualification/t18/offline_verify.py` and `offline_benchmark_final.py`. Full command, JUnit, raw measurement and RED/GREEN logs are preserved. Container digest: `sha256:7ec614f9248949fc6d3ff7f87db429a7db1a13df4dee7d3c15234cf458cb348d`. The original runners expect the sibling evidence layout and existing archived wheel directory; they do not fetch dependencies.

[Machine receipt](../qualification/t18/t18-acceptance-receipt.json) · [pending human review](../qualification/t18/pending-human-review-status.json) · [independent review](../qualification/t18/independent-design-review.md) · [performance](../qualification/t18/bounded-security-performance.json) · [preservation](../qualification/t18/preservation-after.json).

## Remaining gates and stop

Accountable security, clinical, privacy and institution policy reviews remain pending. Synthetic offline bootstrap is not an institution-approved entitlement authority. Real provider provisioning/rotation/logout, audit anchoring against coordinated whole-database rollback and T19 enforcement across every route/list/count/graph/export/model/action remain unqualified. T19 must address durable pre-audit and long-running operations before real processing. Historical Epic 64-character identity/full-file acquisition blockers remain unchanged.

No production activation, emergency bypass, real records, credentials, external model calls, network sandbox calls, shared migration/restart, push or deployment occurred. **Paused before T19; separate approval required.** Engineering acceptance does not authorize clinical use.
