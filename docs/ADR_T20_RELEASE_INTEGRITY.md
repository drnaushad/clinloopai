# T20: exact-artifact qualification, with clinical release denied

Status: engineering draft; accountable clinical/security/institutional reviews pending. No activation. Baseline ca26a7f383a7fbe54a93c1bc49b3309e133829e3.

## Decision and trust boundaries

`release_integrity.py` inventories physical checkout/package bytes, including ignored runtime additions, root scripts/configuration, smart/, parsers, prompts, model catalogues, profiles, rules, gateways, authorization, dependencies, SBOM and verification evidence. It rejects symlinks, missing dependencies/SBOM, private-key blocks/known access-key signatures, unsafe database/key files, oversized files, excessive node counts/total bytes and mismatched file lengths. Reads allocate at most MAX_FILE_BYTES+1. Inventory is deterministic and independent of Git ignores. Unknown top-level directories and import-shadow packages are also inventoried. Generated qualification/t20 outputs are explicitly excluded to avoid recursive self-attestation; their independent external receipt/archive hashes must be pinned separately. Runtime status files are included, even though historical source-digest scripts exclude their own generated reports. No model files/weights are downloaded or inspected through inference.

`synthetic-demo` declares the actual `research_preview:create_preview` fixed-synthetic factory. Its eligibility means **offline synthetic verification only**, not permission to deploy, process user reports, enable models, or reuse existing packaging defaults. `clinical-release` has no clinical entrypoint and always fails `--require-eligible`. Both retain all eleven XP01–XP11 proposals pending. Modes/configurations cannot be widened by manifest booleans. An independently supplied digest pin is required; verification rebuilds the expected manifest and compares exact bytes/schema/configuration. A caller who can replace both package and trusted pin is outside this local hash mechanism; institutional signatures/independent anchoring remain mandatory. Never use a manifest's self-reported hash as its trust authority.

No current Dockerfile, mutable base image tag, render.yaml, release workflow or old public-model composition is qualified for clinical deployment. Their exact bytes are inventoried, not approved. Optional weight downloads/build arguments remain unused. No build, deployment workflow, DNS, services, shared data or cloud endpoints changed.

## Clinical review and cached identity

Governance binds all packaged Python decision modules, bundled JSON configuration, external configuration bytes and hashed supplied CLINLOOP settings. Sign-off vote count/enforcement are separate policy checks, not changes to a medical definition. Source hashing reads actual bytes; restored timestamps cannot preserve an old content fingerprint. Missing required files fail closed. T11/T16 separately bind their prompts/parser contracts, source envelopes, source identity and checkpoint digests; no qualification of a model name is inferred. Release inventory also binds all of these modules/configurations. External model-name aliases and archived digest strings are not live installed-weight attestations. **All clinical inference is disabled.**

Historical clinical sign-offs are never rewritten/copied. The new review packet is pending, source/hunk-bound, and still cannot supply institutional validation. Decision code changes remain clinician drafts.

## VLM and saved readings

The excluded research VLM adapter rejects wrong/missing model identifiers, absent/incomplete stop metadata, invalid/duplicate structured JSON, missing/malformed finding arrays, null/uncertain findings and nonfinite confidence. Redirects are disabled on both VLM protocols and vendor POST. Original finite-output/patient checks remain. Uncertainty is requested as null, never false. Model errors cannot produce a successful empty/negative finding.

These are defensive repairs, **not VLM qualification**: older direct research transports still lack current pinned-weight/site network/provider assurance and fully qualified response/compute budgets. XP04 remains pending; they cannot be selected by either T20 release mode. Strict source rules stay authoritative.

Public saved catalogue readings are reverified using current source/quote/assertion checks, with original text intact. Historical model/prompt metadata stays historical. Missing metadata, fabricated/negated/ambiguous evidence and pre-existing dropped/incomplete/uncertain statuses yield unavailable with no items, including the empty-array case. Category overlap explicitly says instance coverage unverified. No new inference is claimed. The byte-identical legacy handler test fixture remains unmodified and excluded; it is not the supported server. Unhandled public live-read errors and outreach guard logs use fixed messages; no exception payload is returned/logged by the changed paths.

## Recovery, privacy and resource boundaries

T09 SQLite online backup includes committed WAL; new copied files are exclusively created mode0600. T20 exercises actual T19B original blob retrieval and policy/audit integrity after restart/restore, refusal to overwrite, expired sessions and original archive preservation. Existing rollback tests exercise anchored preimages and tamper refusal. No shared database changes. Restoring an older complete database can revive old grants/audit heads: **no clinical cutover is authorized** until independent current-policy/anchor verification and revocation reconciliation occur. Local hash chains cannot detect a coordinated whole-database rewind.

Original bytes, derived text, source/patient-qualified memberships, workflow, policy grants, audit/access journals, queues and backups are sensitive in a real deployment. Synthetic copies only are permitted here. No automatic erasure is implemented: immutable evidence and audit retention require institution/jurisdiction-specific schedules, legal hold, encryption/key lifecycle and verified deletion across replicas/backups. Retention/deletion approval and real identity-provider logout/key rotation remain release blockers. No claim of HIPAA/PIPA or medical-device compliance.

Malicious HTML/RTF runs through actual inert parsers; scripts, embeds and external fetches are rejected. Network-denying probes show source text/prompt injection is retained as evidence without tool execution. Context remains local, explicitly no inference/no closure. This does not prove an arbitrary future model resists injection. Existing wire512000, source256000 and extraction120000-byte limits remain unchanged. No hospital load/SLA qualification is claimed.

## Dependency and evidence limits

The unchanged requirements.lock and generated CycloneDX SBOM identify pinned components; locked-container verification checks installed versions. Existing image and offline wheel hashes are recorded. `pip check` is package consistency, not a vulnerability scan. pip-audit/advisory freshness and independent artifact-origin verification are unavailable under no-download/no-network constraints and remain clinical blockers; no clean-vulnerability or supply-chain attestation is fabricated. Secret probes scan package bytes for defined signatures without printing matches; this is not proof of absence of every secret or a history-wide credential investigation. No credential stores were opened.

Separate exact-source review, frozen independent tests, RED/GREEN logs, attack probes, copied-source mutations, full locked suite, exact host complement and historical benchmark are machine-linked in the receipt. Human/clinical approval fields remain pending. T21 is not implemented.
