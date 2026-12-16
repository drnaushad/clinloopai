# T07 research target and milestone coverage

Inactive draft, 2 December 2026. `match_obligation(obligation, candidates, context, as_of=...)` evaluates one immutable T05 obligation against supplied T05 completion-evidence records and a validated, immutable `CoverageContext`. It does not update a graph, database, worklist, browser or clinical status. Every assessment and decision has `authorizes_closure=False`; exported `clinical_use_authorized` and `whole_care_pathway_complete` are false even when research coverage is supported.

## Meaning of verified in this profile

Verification means **explicit relationships and provenance checked within a supplied research snapshot**. It does not authenticate a hospital feed, establish that a lesion truly exists, certify a procedure, verify a clinician's credentials, or approve clinical use. Source configuration is supplied out of band through unchanged T04 `SourceIdentity`. User-uploaded JSON, source assertions, T05 constructors and this matcher cannot establish institutional authenticity. Clinical integration, source-profile approval, access control and independent clinical validation remain future gates.

The compiled `urn:clinloop:research:t07:*` extensions are synthetic research definitions, not official FHIR fields, Epic permissions or approved clinical equivalence policies. No nonexistent `Procedure.focus` or `Procedure.specimen` relationship is invented. Applicable specimen relationships use DiagnosticReport.specimen, Procedure.report, Specimen.request and the explicit research target extension. All resources are supplied offline; no URL is fetched.

## Data flow

```mermaid
flowchart TD
  S[Trusted source configuration plus supplied synthetic FHIR] --> C[T04 validation and immutable versioned snapshot]
  O[T05 obligation from T06 exact report extraction] --> A[Find exact source report revision and mention annotation]
  C --> A
  E[T05 candidate evidence and original source spans] --> G[Source and patient checks]
  C --> G
  A --> G
  G --> M[Action and required milestone checks]
  M --> T[Status, time and amendment checks]
  T --> P[Explicit episode or order pathway]
  P --> R[Target, anatomy and applicable specimen relationships]
  R --> D[Typed candidate decisions with reasons and source facts]
  D --> U[Union of verified required mention coverage]
  U --> V[Supported / partial / unresolved / rejected / conflicting / unsupported]
  V --> H[Research output for review; active R018 barrier unchanged]
```

This is a local bounded relationship traversal, not T08 graph migration.

## Public interface

- `CoverageContext.from_fhir(data, source)` validates source/known ownership before alias normalization, rejects ambiguous aliases and conflicting resource/version payloads, preserves canonical JSON source copies, and exposes an immutable snapshot. Only fresh parsed copies are returned. Snapshot ID is bound to its source and canonical resources; resource input order and identical replay do not alter it.
- `CandidateDecision` preserves obligation/candidate identities, both source/patient contexts, required action/milestone, original report spans, candidate reference/version, accepted target mentions, reason codes, explicit pathway descriptions and versioned `SourceFact` witnesses. Rejected candidates retain available source facts; no source-bearing exception text is used as a reason.
- `CoverageAssessment` preserves the original obligation/deadline, all distinct candidate decisions, covered/missing required mention IDs, snapshot identity and aware as-of instant. No completion timestamp or deadline is invented. Unknown dates remain unknown. The unchanged T05 codec is not extended; new outputs are data-only views and live immutable records.
- Coverage states are typed literals: supported, partial, unresolved, rejected, conflicting, unsupported. They describe the **requested milestone**, never the whole care pathway or a deployed clinical closure.

## Explicit mention-to-target binding

An unverified caller reference, label, `CompletionEvidence.asserted_targets` or source-stated T05 link cannot authorize coverage. Each required finding needs an explicit supplied Observation annotation:

1. The exact source DiagnosticReport revision has the same unaltered `conclusion` as the T05 `DocumentRevision` and includes the annotation in `result`.
2. The final Observation has a research `mention` extension with exact integer `start`/`end` Unicode coordinates and `text-sha256`; it has `derivedFrom` referencing that exact report version.
3. Observation.focus identifies exactly one explicitly same-patient, versioned BodyStructure. Its coded research laterality agrees with the finding. Distinct required mentions cannot silently share a biological target ID.
4. Conflicting source/caller target assertions remain conflicting. A changed report or annotation without a verified revision relationship remains unresolved; no source ordering, similar wording or model confidence supplies equivalence.

The research extensions are `target` (`valueReference` to BodyStructure), `action`, `laterality`, `milestone` (`valueCode`) and `mention` (nested coordinate/hash values). Source-annotated target identity is still conditional on the truth of the trusted source's annotations. Such annotations do not currently exist for all real reports; unavailable annotations cause manual reconciliation, not invented lesions.

## Candidate qualification

All applicable checks must succeed:

- Unhashed institution/source identifiers and patient IDs match the trusted context; resource ownership is checked separately from caller assertions. Missing owners are not inherited. Cross-source/cross-patient candidates are rejected; mixed supplied source packets are refused before matching.
- Candidate documentary text/version matches a supplied source document. The source event explicitly references that document through the supported report/focus/about/output relationship, including version consistency. All accepted facts retain source resource versions and canonical content hashes.
- Source-coded action equals the obligation action. Generic biopsy, core biopsy and FNA are separate; no substitution policy is supplied.
- Required milestone and source resource/status agree. Planned/scheduled/cancelled sampling cannot be performed sampling. A performed procedure cannot be a final report; a final result cannot be clinician review or notification.
- Original recommendation issue time and source completion time establish temporal applicability. Future/earlier unrelated evidence is rejected; missing time abstains. Known inverted Procedure/Task intervals, specimen collection chronology and invalidated versions cannot be ignored. There is no invented timing tolerance or new deadline threshold. In this narrow profile, a Procedure.performedDateTime is the declared completion instant; a known specimen collection after that instant conflicts. Broader timing conventions require a separately reviewed source profile.
- Same encounter can establish an episode relationship but never target coverage by itself. Different encounters can share an explicitly supplied EpisodeOfCare; different orders can share an explicit, owned, acyclic ServiceRequest.basedOn pathway. Traversal is bounded to32orders. Conflicting episode/order relationships abstain; neither side nor proximity supplies a pathway.
- Candidate target references need explicit source provenance, exact intended target membership and consistent laterality. Single-side research profile requires unambiguous left/right; bilateral/missing side stays unresolved. A procedure may cover several same-side targets when each target relationship is explicit.
- Final results require an owned specimen → target and order → completed procedure → final report chain, with compatible target sets, dates and relevant episode. Responsible-clinician review additionally links the final result and a supplied responsible actor through Task.owner and ServiceRequest.requester. This checks source responsibility assertions, not licensure or patient/team authorization.

## Milestones

Only the milestone requested by the obligation is assessed. No rule is automatically assigned all milestones.

| Required milestone | Narrow supported source profile |
|---|---|
| followup_recommended | Completed coded Task with owned report focus and exact source evidence |
| order_placed | Completed coded Task with active/completed ServiceRequest focus |
| appointment_scheduled | Completed coded Task with booked/arrived/fulfilled Appointment focus |
| sampling_performed | Completed Procedure with actual performed date/period |
| final_result_available / pathology_result_available | Explicitly coded final/amended/corrected/appended DiagnosticReport and verified applicable specimen/procedure chain; the two codes are not silently substituted |
| result_reviewed | Completed coded Task, linked final result and responsible source actor |
| patient_informed | Completed coded Task attestation, or completed coded Communication with explicit patient recipient and final result relationship |
| care_plan_documented | Completed coded Task linked to final result |

Positive synthetic controls exercise all eight semantic stages. Task/Communication coding is an explicit research attestation, not extraction of hidden clinical meaning from arbitrary text. Missing/unmapped source profiles stay unsupported/unresolved. No model, paid API, downloaded weight, production system or clinical credential is used.

## Multiple targets and aggregation

Only independently qualified candidates contribute their known target members. One event can support A+B; two events can support A and B collectively; repeated sampling of A leaves B uncovered. Duplicate evidence/reimport is idempotent and multiple documents about one procedure cannot manufacture another target. Separate same-rule obligations retain independent identities and decisions.

Known covered subset yields partial. Unknown group membership/cardinality never yields supported. Contradictory relevant candidate evidence vetoes a supported aggregate for reconciliation. Completely unrelated rejected candidates do not count as coverage. This conservative veto may increase unresolved alerts; its real-world cost is unmeasured. Decisions and original evidence remain available, without resetting deadlines or hiding underlying findings.

Reassessment uses a fresh immutable source snapshot; changed/deleted/corrected evidence does not inherit an earlier supported result. T07 returns a reviewable reason/provenance record. Persisted audit events, amendment reconciliation policy and migration of old clinical state remain T09/T17; no database history was altered here.

## Scope and limitations

The matcher supports a **bounded supplied-resource research profile**, not arbitrary FHIR conformance or authenticated Epic integration. Only DiagnosticReport recommendation text is bound by this profile; DocumentReference/Observation text and other target-annotation profiles require separate review. Missing versions, unresolved aliases, plural undistinguished targets and unsupported profile shapes cannot establish support. Historical version sets have no automatic authoritative winner. Full validation/handling of arbitrary malformed or vendor-specific resources is not certified.

No clinical sensitivity, patient-safety certification, universal report support, biological identity guarantee, clinical equivalence policy, OCR completeness, bilingual clinical validation, team authorization or hospital readiness is claimed. English/Korean/mixed evidence uses the same structured requirements without translation or NLP-based procedure equivalence. T03, T08–T12, T14, T17–T21 remain pending. Human line-by-line source review remains pending. The active R018 containment path remains authoritative.
