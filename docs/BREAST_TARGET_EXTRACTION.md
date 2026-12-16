# T06 inactive breast target extraction profile

Draft `breast-text-draft.v1` and `breast-fhir-supplied-draft.v1`. Synthetic engineering only. No patient-care authorization, diagnostic interpretation, longitudinal lesion identification, completion matching or clinical completeness proof.

## Boundary and rationale

The current engine maps report-level BI-RADS and one biopsy recommendation into rule-keyed obligations. T06 adds separate **inactive** modules instead of changing that clinical behavior. `breast_extraction.extract_report(DocumentRevision)` returns immutable finding/action sidecars containing T05 `FindingMention`, `TargetGroup` and `ObligationInstance` records. `breast_fhir.extract_fhir(data, trusted_source, patient_id)` accepts a supplied synthetic packet. Neither is imported by the active clinical path. T05 identity/codec and R018 containment remain unchanged.

An evidence anchor identifies a documented assertion. Two different anchors do not prove two biological lesions. A label such as “mass A” is local to its document/revision. Labels, identical descriptions, clock positions, measurements, same-side procedures and shared encounters never establish longitudinal identity or completed care.

## Supported narrative profile

- Explicit breast mass/lesion descriptions containing breast/유방, with English, Korean or mixed terminology. Retain absent, historical, conditional, uncertain and contradictory findings as assertions rather than normal/abnormal diagnoses.
- Preserve original Unicode text; evidence uses exact half-open codepoint offsets. No normalization, report cleaning, truncation, OCR or translation occurs. Supplied text is limited by the existing T05 128,000 UTF-8 byte contract.
- Recognize left/right/bilateral/unknown/conflicting laterality; clock positions; four named quadrants; explicit mm/cm measurements, including a shared unit in `12 × 9 × 8 mm`. No conversion, rounding, invented dimensions or size-derived lesion identity. Repeated equal dimension values share an evidence/value fact; dimension axis identities are not modeled.
- A single BI-RADS assessment in a finding clause can attach locally. Explicit overall/report-level assessments remain report assessments. Multiple assessments in one ambiguous clause remain unassigned. No BI-RADS-derived recommendation is generated.
- Preserve generic biopsy, core needle biopsy, FNA and specialist-review action facts separately. They are not interchangeable. Retain recommendation, conditional, uncertain, planned, completed, historical and negated assertions. Completed wording remains a statement, never completion evidence for closure.
- Only unconditional sampling recommendations create inactive draft R018 source-obligation candidates. This is not a claim that the existing clinical R018 eligibility rule fired. The milestone is sampling performed; final pathology, episode verification and deadlines are not invented. Specialist review, conditional/uncertain advice, plans, history and negations do not become unconditional sampling obligations.
- A unique explicit authored target label can bind an action to a document mention. An immediately adjacent single finding/action block can bind locally; an unqualified action after multiple contiguous findings remains unresolved. Alternative “A or B”, absent targets and contradictory action-side assignments cannot become conjunctive target coverage. Conflicting finding labels can still identify the document mention, but their obligation scope stays unresolved.
- An explicit “both” recommendation can declare a two-member group only with two unambiguous current documented members. Repeated labels/possibly repeated descriptions do not establish separate members. Undistinguished plurals retain minimum-two unresolved groups; no individual finding records are fabricated. Multiple sections remain separate mentions, with biological equivalence explicitly unestablished.
- Explicit supported text references are preserved as source assertions when a unique authored local label binds them. Specimen/BodyStructure/episode reference kinds use T05 `ReferenceLink`; ServiceRequest remains a typed reference sidecar. Contradictory or missing links do not establish coverage.

## FHIR supplied-resource profile

This adapter calls the unchanged T04 source validator before canonicalization and adds rejection of ambiguous fullUrl aliases and conflicting duplicate resource/version payloads. The trusted source namespace is supplied out of band. Approved absolute aliases and relative references retain the same source-scoped identity. No HTTP, credential, SMART/Epic permission, database or background-job operation exists here.

Supported structured relationship fields:

| Resource | Relationship fields |
|---|---|
| DiagnosticReport | result, basedOn, specimen, encounter |
| Observation | focus, derivedFrom, specimen, basedOn, encounter |
| BodyStructure | explicitly owned source facts retained; no invented relationship |
| ServiceRequest | basedOn, replaces, encounter, specimen |
| Procedure | basedOn, partOf, report, encounter, focalDevice |
| Specimen | request, parent |
| Encounter | partOf, basedOn |
| DocumentReference | context |

Each edge preserves version-qualified origin, target, source namespace/patient and original JSON pointer. `source_asserted` means a uniquely supplied referent has the same explicit patient owner, not that the relation is clinically verified. Missing/unowned/version-ambiguous referents remain unresolved. Known cross-patient or unauthorized source references are refused. Contained/opaque unresolved references are retained in the separate source packet without resolution. Duplicate aliases are refused before they can depend on resource order.

Exact narrative text paths are DiagnosticReport.conclusion, Observation.valueString and DocumentReference.description; the last is explicitly an excerpt. Structured resources are retained as canonical JSON copies in `original_resources`, not misrepresented as original byte-identical JSON uploads or narrative spans. Attachments, HTML narrative, imaging pixels, PDF/OCR and URL content are not fetched or concatenated. Report-level FHIR edges are not copied to individual mentions. Structured-to-narrative target reconciliation belongs to T07; completeness/OCR preservation to T03. This is a bounded supplied-resource profile, not general FHIR conformance certification or a live Epic integration repair.

## Output and limitations

`ReportExtraction` provides findings, all action facts, filtered recommendations, groups, inactive obligations, report assessments, issues and the unchanged revision. `to_dict()` exports data-only spans and IDs without repeating the full original report in every nested contract. Live typed records remain available to the unchanged T05 codec when a caller explicitly requests its bounded serialization. Both result types always report `completeness='not_established'` and `authorizes_closure=False`.

This deterministic grammar cannot understand every clinical sentence, section convention, abbreviation, implied unit, nested negation, ellipsis, contradiction or Korean morphological form. Unsupported statements can be missed; an issue does not enumerate every omitted fact. There is **no complete negative-finding result**, no guarantee of absence, no OCR assurance, no bilingual clinical validation and no universal-report claim. Partial findings must never replace clinician review of the preserved original source. T14 broader assertion mapping, T12 independent instance evaluation, T18/T19 authorization and T21 clinical/site validation remain pending. The existing application has not been clinically upgraded or deployed by this inactive checkpoint.

## Reproduce synthetic engineering evidence

Run `python -B -m pytest tests/test_breast_target_extraction.py tests/test_breast_fhir_extraction.py tests/test_breast_extraction_boundaries.py tests/test_breast_extraction_adversarial.py tests/test_t06_synthetic_counts.py -q -p no:cacheprovider` with bytecode disabled. Run `python -B scripts/evaluate_t06_synthetic_extraction.py --output-dir <new evidence directory>` for raw counts against the frozen independent fixture. Neither this check nor the old synthetic trajectory benchmark measures clinical sensitivity or hospital performance.
