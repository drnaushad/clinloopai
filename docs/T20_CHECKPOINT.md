# T20 — release integrity and clinical-safety engineering checkpoint

**Bounded synthetic engineering acceptance complete. Clinical release is blocked.** This is not hospital readiness, clinical accuracy, scope-exclusion approval or deployment permission.

Baseline `ca26a7f383a7fbe54a93c1bc49b3309e133829e3`. Isolated branch `feature/phase1b-t20-release-integrity-20261204`. Implementation commits: `069547a1b14116c49c0c6cd11c51a94a7090097b` (see exact commit list in receipt), `03004a4dd19314c9fe5d49f71c7a66e2da4c5659` and `af125ef9c64eaffcdf1a0e5d74b5ee4bcc5ac0fb`. No prior workspace was reused for edits.

## Plain language

Old review fingerprints could survive relevant code/configuration changes, an image-model response could be incomplete or from the wrong model, and an old saved reading could be displayed without rechecking its evidence. These defects are repaired. Missing/uncertain evidence remains unavailable, not a clean negative result. Original reports and all clinical closure barriers remain intact.

New manifests identify exact source, configuration, dependencies and evidence. A separately trusted digest is required to verify them. The synthetic manifest permits **offline fixed-synthetic verification only**. The clinical manifest always refuses release. A hash or a passing test cannot manufacture human approval.

## Verified results

- **3,015 locked +141 exact host =3,156 main tests**, **334 subtests**; **70** new T20 cases. All **102** locked installed package versions match. One optional imaging capability remains unavailable/excluded.
- Independent frozen packet:25 initial cases (24RED/1retained control),8 subsequent inventory/configuration counterexamples,4 archival-completeness/bounded-read counterexamples and5 inventory-delta checks. With20 artifact tests, independent host run **62passed, zero skipped**. Original packet SHA remains unchanged.
- **12/12 copied-source mutations killed by assertions**:8 release/inventory/eligibility controls and4 clinical review/VLM/archival guards. Accepted source never mutated.
- Actual synthetic API/parser/copied-store tests exercise malicious HTML/RTF, blocked network paths, inert prompt-injection evidence, exact original bytes after SQLite online backup/restore, audit/access/policy integrity, expired sessions, exclusive0600 files and resource refusals. Actual localhost VLM protocol servers are stand-ins, not model inference. **Zero model inference calls.**
- Historical300 synthetic cases (207development/93holdout): every non-provenance field matches T19B. Only `provenance.ruleset_version` changes. No measured clinical accuracy or superiority claim.
- **25 protected workspaces /19,143 tracked fingerprints unchanged.** T19B authorization matrix and pending11proposal states unchanged. Available historical heads/statuses and current T19B head/status preserved; older manifests support content fingerprints only.
- Git-missing copied-fixture cases run in the exact host complement. Host global pip check has unrelated package conflicts and is not a qualified runtime. pip-audit/current advisories are unavailable; no clean vulnerability/origin attestation is claimed.

[Machine receipt](../qualification/t20/t20-acceptance-receipt.json) · [architecture/limits](ADR_T20_RELEASE_INTEGRITY.md) · [risk register](T20_RISK_REGISTER.json) · [traceability](T20_TRACEABILITY.md) · [T01 dispositions](T01_SAFEGUARD_DISPOSITIONS.json) · [independent final review](../qualification/t20/independent-terminal-delta-review.md) · [reproducible commands](../qualification/t20/COMMANDS.md).

## Exact engineering changes

Governance hashes package decision code and configuration bytes, including source/model/prompt/profile effects; timestamp/size alone cannot preserve review identity. VLM checks model identity, completion/stop metadata, strict JSON, explicit findings and uncertainty; vendor/VLM redirects are disabled. Existing finite-value/wrong-patient guards remain. The old optional research transports are still excluded, not declared qualified.

Saved synthetic readings use current source/quote/assertion verification, preserve archived dropped/incomplete/uncertain status, label historical metadata and never claim new inference. Category overlap explicitly leaves instance coverage unverified. Public live-read failures and outreach guard logging use fixed messages. The historical test-only handler remains byte-identical.

The release scanner includes physical ignored source, unknown import-shadow directories, all packaged/deployment files and runtime status reports. It rejects symlinks, known secret/key signatures and excessive files/bytes, and bounds reads before allocation. Both modes forbid expanded configuration. Current qualification/t20 output is excluded from recursive self-hashing; external archive/receipt pins are recorded separately, and require independent custody.

T01 now has explicit dispositions for63historical paths and47individually enumerated historical regression behaviors. Superseded research contracts and release-excluded legacy features are distinguished from retained behavior; neither absent test names nor an exclusion proposal is treated as proof of equivalence or approval.

Detailed first failing runs are retained. Integration fixture corrections changed no policy: a service ingests; a separately granted human retrieves evidence/context; decoded Unicode/base64 is compared exactly. The original VLM stand-in server gained required model/completion metadata; every old assertion stays unchanged. Host API attempts stalled under the restricted host and were interrupted; container API tests passed and are the actual evidence.

## Remaining release blockers

All eleven XP01–XP11 proposals remain `pending_user_release_decision`. Eight exact-source human reviews remain pending. Independent clinical validation, institution/site intended use, security/privacy/regulatory review where applicable, current dependency advisories/origin verification, production identity-provider lifecycle, encryption/retention, external audit anchoring and post-restore revocation reconciliation remain required.

A coordinated complete-database rollback can revive old grants; local hashes cannot independently detect that. No clinical restore/cutover is authorized. No automatic deletion is introduced; real-data retention requires approved site policy. Secret-signature probes are bounded detection, not proof of absence of every secret. Model weights/provider locality, hospital load and clinical efficacy remain unqualified.

Unqualified inference, unsupported Epic synchronization, imaging and emergency access remain disabled in the supported release modes. No real records, credentials, paid calls, downloads, push, deployment, shared migration/restart or clinical activation. **Paused before T21.**
