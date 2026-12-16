# T17 Epic transport profile (research only)

`epic_profile.py` is opt-in and is not activated by `client_from_env`.
Construct `EpicProfile.negotiate(requested_types, auth.granted_scopes,
capability_statement, bulk_permissions)` after obtaining an OAuth token.
The four explicit permission keys are `kickoff`, `status`, `file`, `delete`.
These booleans are supplied authorization evidence, not OAuth scope claims or
proof that an operation succeeded. Unknown/missing grants authorize nothing.
The exact returned scope sequence is retained immutably; missing scope remains
`None`. Requested types missing the exact resource read/search grant, advertised
R4 search capability or current adapter support remain in `unsupported`.
Extra server grants never expand the requested resource list.

Use `EpicFHIRClient(base, profile=profile, ...)` only with an explicitly authorized
patient. Observation searches use laboratory and vital-signs categories. Search
paging retains the existing strict source/identity/byte/resource guards. A global
change feed is refused. A category subset is not a claim of record completeness.

Use `EpicBulkFHIRClient(base, profile=profile, group_id=group,
bulk_request_base=bulk_base, source_identity=identity, auth=auth, store=store)`.
`identity.endpoints` must include both exact R4 and BulkRequest endpoints on the
same origin. Kickoff uses Group export, Accept application/fhir+json and Prefer
respond-async; it never sends `_since` or `_outputFormat`. Only issued job URLs
are polled or deleted. Output/error URLs must be children of the exact owned
job. Cleanup acceptance is not proof of asynchronous deletion completion.

Frozen acquisition ceilings: 40 total output/error files, 32 MiB downloaded data,
5000 resources/outcomes, 20 distinct patients, 180 seconds. Callers may lower
ceilings; raising them is refused. An error manifest triggers bounded NDJSON
OperationOutcome inspection, a sanitized count/hash ledger and refusal of the
entire import, including warning-only errors. Pagination/deleted/outcome content
is refused explicitly. Empty error files also cause refusal. All resources are
staged before mutation by the inherited client. No partial cursor promotion is
allowed. Strict 64-character resource/patient IDs remain unchanged; vendor IDs
of length66 are refused and never truncated or transformed. No aliases are
introduced. Missing meta.versionId remains unknown.

The profile does not add Binary/CarePlan/Provenance import support, MIME
conversion or clinical interpretation. The sandbox's missing ImagingStudy,
CarePlan and Provenance grants cannot be inferred from capability metadata.

Official sources checked on 3 December2026:

- [Epic Bulk Data tutorial](https://fhir.epic.com/Documentation?docId=fhir_bulk_data):
  Group export only/no `_since`; four bulk operations plus per-resource R4 Search
  and authorized Group; category laboratory/vital-signs examples; request-bound
  file URLs; error OperationOutcome files;24-hour default Group quota; cleanup.
- [Epic Observation specification](https://fhir.epic.com/Specifications?api=973)
  and [Epic errors](https://fhir.epic.com/Specifications?api=1061): dynamically
  rendered parameter tables were unavailable to this read. The tutorial's
  category examples and prior qualification's actual400/200 category probe
  support the bounded category strategy; these do not establish every category
  supported by every Epic deployment.

No credentials, live EHR requests or external writes are part of these tests.
