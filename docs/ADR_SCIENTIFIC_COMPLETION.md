# ADR: grounded deadline metadata and isolated component archives

Status: bounded synthetic engineering accepted where explicitly measured; clinical and production acceptance withheld. Baseline `37e4655a9aa34e39a872e4d849a254e6551d5eab`. Implementation commits: `daa8e9b` (grammar), `69dca16` (projection), `d835195` (offline archive).

## Clinical extraction

A complete standalone timezone-qualified deadline may follow a single explicit episode reference in a recommendation. This metadata exception preserves the episode relationship without accepting arbitrary trailing clauses. The entire evidence context still vetoes negation, uncertainty, multiple timestamps and conflicting episodes. Unsupported relative dates and target identities remain unresolved. Original evidence spans remain exact Unicode slices.

The known diagnostic cohort is now development evidence: restoring 6/9 to 7/9 is not a fresh held-out gain. The separately frozen ten-case evaluation produced the same 10 TP, 1 FP and 1 FN for baseline and candidate. Reference labels and historical results are unchanged.

## Worklist materialization

An integrity-only traversal and the materializer share the same bounded content-addressed grammar. All reachable off-page content is freshly checked in the consistent read transaction. Only selected page values are constructed. Nonfinite numbers and malformed object keys fail closed. Public summary composition, authorization hooks and lifecycle verification remain intact; there is no durable integrity or authorization cache.

This reduces projection work but does not remove the linear integrity scan or the dominant lifecycle validation cost. Plain projection improved in the measured small workload; the full lifecycle workload was effectively unchanged. The previous 2× target remains unmet.

## Offline component archive

The prototype exists under `qualification/completion/performance`, outside application endpoints, stores and worklists. It accepts only a closed grammar of initial English report fixtures with exact source-qualified patient identity and independent explicit documentary relationships. Unknown prose, ambiguous or malformed references, cross-document pointers and shared nonpatient identities across components are refused. It is not a bilingual clinical interpreter or a second decision engine.

Each component uses actual existing T07/T08 assessment and graph construction, copied T09 storage, exact snapshot round-trip checks and the existing public child worklist. Canonical input resources, databases and projections are sealed by an immutable generation manifest. An interprocess lock and expected-head comparison protect publication; the head changes only after a complete generation exists. Every aggregate page freshly validates all generation files before and after disclosure. Cursors bind to generation, source, patient and limit. Evidence retrieval uses the exact obligation/snapshot pair.

Appending reports must retain every existing source resource in identical canonical JSON bytes, the patient record and the assessment time. Existing component groups are preserved; new reports form new groups rather than repacking earlier reports. Old obligation IDs and component source/snapshot commitments must remain present. This keeps previously issued evidence references resolvable. The prototype receives parsed synthetic resource objects; it does not claim to preserve an original HTTP serialization or an attachment that was never supplied. Exact report text remains unchanged. No existing report amendment, cancellation, retraction, workflow change or clinical reassessment is implemented by this prototype. Those operations are refused; established application lifecycle contracts remain separate.

The old monolithic resource, snapshot and wire limits are unchanged. The component workload has independent unique episodes and is distinct from the old shared-episode workload. Its results cannot replace the old capacity refusals or establish hospital-scale clinical support. Full-generation file verification remains linear in archive bytes per page; it is deliberately conservative.

## Boundaries and deferred requirements

This archive has no T18 authorization adapter and must not be exposed as a patient-data service. Synthetic isolation is not clinical access authority. Local content hashes are not an externally anchored audit service or protection against an adversary able to rewrite the entire trusted root. Interrupted publication preserves the prior visible head; unreferenced generations are retained, not automatically deleted. Hardware power-loss durability and hostile concurrent filesystem replacement are not qualified by the synthetic interruption tests.

Arbitrary connected patient graphs, cross-component clinical reconciliation, mutable authorized workflows, retention, migration and production deployment remain outside acceptance. New engineering must preserve historical unresolved obligations and original evidence rather than reinterpret missing records as retirement or completion.

Actual-model qualification is blocked by a timeout and the unavailable GPU driver; Epic qualification is blocked by the absent configured sandbox key. No retry, cloud fallback, driver repair, shared restart or production activation is introduced.
