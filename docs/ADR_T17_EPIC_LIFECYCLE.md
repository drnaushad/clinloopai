# T17: source-profile acquisition and conservative lifecycle authority

Status: bounded synthetic engineering; no production route or clinical authority.
Baseline: cb9a5adbffbfff379276b3a0324e27dc32811410. Prior sandbox evidence:
0b6237ee12e3bd1caf96278962bc43dc7584533d. Existing T04–T16 contracts remain authoritative.

## Decisions

1. `epic_profile.py` is explicitly opt-in. It negotiates exact returned SMART
   read scopes against R4 search capabilities; requested scopes are never granted
   scopes. Four Bulk operations require explicit qualification evidence.
   Group exports omit `_since`; unsupported types/categories/manifests are visible.
   No production `client_from_env` selection changes.
2. Freeze 40 files (previous actual manifest:33),32MiB,5000 resources,20 patients,
   180 acquisition seconds. Keep inherited bounded line/manifest readers. Sandbox
   execution adds60 total HTTP requests, reserves owned cleanup and allows10s
   cleanup after acquisition deadline. Server Retry-After can cause safe refusal.
   Strict ownership/origin checks apply before file reads. Any error outcome,
   unsupported pagination/deletion manifest, malformed record or budget breach
   refuses whole staging. DELETE202 means accepted, not verified physical erasure.
3. Keep strict global64-character validation. Original identifiers/identifier
   arrays/versions remain byte-preserved. No aliases are inferred from hashes,
   similar identifiers, truncation or repeated names. An existing authoritative
   crosswalk may be preserved as source evidence, but no unqualified alias is
   applied. Current vendor66-character observations remain quarantined. Their
   conversion requires Epic-authoritative identifiers, not a local workaround.
4. `safe_clinical_text.py` implements bounded inert HTML/RTF subsets. Unknown,
   hidden/active/contradictory semantics refuse the entire text view. No renderer,
   script, external fetch or object activation exists. T15 retains original bytes;
   each derived Unicode character maps to its original byte lexeme, including
   entity/control and structural-separator mappings. Refusal still retains bytes.
   Plans reparse originals and bind exactly one original representation/unit.
   Translation/normalization remain separately derived views. Original source
   document completeness stays unknown; wire limits are unchanged.
5. `source_lifecycle.py` adds three tables only to copied T09 synthetic databases:
   immutable content-addressed objects, batch receipts and patient journal heads.
   T09 schemas, original snapshots, evidence, legacy keys and workflow state are
   unchanged. Journal state binds source, patient, original object hashes, explicit
   unknown server versions, active/blocked references and prior journal head.
   Content hashes are local content identities, never server revision IDs.
6. Same-version changes (including absent versions), multiple conflicting versions,
   corrections/amendments without qualified ordering, negative lifecycle states
   and absent evidence invalidate support conservatively. Opaque version strings
   are never numerically ordered. Reassignments refuse atomically under existing
   T04/T09 owners. No target equivalence, deletion, retirement or completion is
   inferred. Quarantine is sticky; repeated imports cannot resurrect a blocked
   reference. This deliberately sacrifices recall pending verified reconciliation.
7. `reconcile_epic_export` stages the full eligible cohort before one actual
   T05/T06/T07/T08 analysis and nested T09 SQLite transaction. Any second-patient
   failure rolls back graph, journal, audit and workflow together. No mirror or
   legacy cursor/worklist is written. `complete=False` is degraded acquisition,
   not a successful partial feed: graph construction receives no completion
   candidates. Full transport coverage still does not prove clinical completeness.
8. `LifecycleWorklist` supplies backend current authority; it never recomputes
   clinical rules in the frontend. Historical obligations remain visible and
   unresolved, retaining original historical assessments/evidence separately.
   Journal head participates in view/CAS tokens; stale old batch receipts refuse.
   Raw historical T09 snapshots intentionally preserve their original claims and
   must not be presented as current authority without journal checks.

## Official specifications checked

- [Epic developer guidelines](https://fhir.epic.com/Documentation?docId=developerguidelines):
  the ID setting affects both client registrations; source-effective IDs still
  require actual qualification. No registration was changed in T17.
- [Epic Bulk Data](https://fhir.epic.com/Documentation?docId=fhir_bulk_data&section=Using_the_Bulk_Data_APIs):
  Group-only export, no `_since`, resource Search plus four Bulk operations,
  polling/file/cleanup behavior and export quotas. A complete export can exhaust
  the daily Group/client quota; no unbounded retries are justified.
- [Observation search](https://fhir.epic.com/Specifications?api=1061) and
  [vital signs](https://fhir.epic.com/Specifications?api=973): category-qualified
  searches. Other unqualified categories remain unsupported rather than silently
  omitted as if the entire clinical record were complete.
- [Public synthetic test cohort](https://fhir.epic.com/Documentation?docId=testpatients).

## Consequences and remaining boundaries

No new production endpoint/store/worklist, LLM configuration or clinical closure
is enabled. No migration runs against a shared database. T18/T19 authorization,
clinician review, authentic patient/target crosswalks, vendor-effective64-ID
configuration, actual complete live file qualification and hospital validation
remain external gates. Unknown positive revision order is not resolved by local
arrival time or a caller assertion. Silent pilot/clinical deployment is not approved.
