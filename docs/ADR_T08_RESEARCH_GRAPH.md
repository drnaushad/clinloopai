# ADR T08 — Isolated instance-preserving research projection

Status: engineering draft, clinical review pending. Baseline dfe32a8877e4c008c2864554aaabd8df13cb7811. See current-source architecture report for exact old source lines/hashes.

A. Extending the active temporal hypergraph would mix event-type closure with typed target/milestone evidence and require a response/UI migration. It could change active R018 behavior before source profiles, access control and clinical review. Rejected for this checkpoint.

B. Selected: new `research_pipeline.py` and `research_graph.py`, imported by offline synthetic tests/tools only. Run actual T06 extraction, unchanged T05 identity/registry and actual T07 matching. Materialize T07 decisions as a versioned immutable patient-partitioned hypergraph plus equal detector/browser research rows. The graph has no clinical completion algorithm. Every relationship carries explicit role participants and provenance. A session publishes a validated whole snapshot using a generation ticket and lock. No production endpoint, activation switch, browser script, dependency, database or service changes.

C. Replacement engine or external database would expand migration/operational risk without solving missing source evidence. Rejected; no Neo4j or new infrastructure.

Full-source validation precedes partitioning. Patient-owned resources and explicitly referenced source actors are included; unowned event claims explicitly linked to selected evidence may be examined but never inherit ownership. Unrelated patients cannot affect this patient's graph. Input has T07's 1,000-resource/2MB bound; this is not bulk hospital ingestion. Original scoped resources remain canonical source copies, not original HTTP/PDF/OCR bytes. Nonselected resources are intentionally outside this patient's artifact, not destroyed or reassigned.

T05 IDs are reused. Anatomy/Cardinality are context-free value IDs; every node additionally carries source namespace and patient identity. They cannot be joined across partitions by ID alone. Graph-only IDs include unhashed patient identity key, kind and canonical key; duplicate keys with conflicting content fail. No display labels, rule IDs or lesion similarity replace obligation IDs.

Snapshot identity binds complete canonical output including context, as-of time, source versions, T07 assessments and evidence. It is an integrity checksum, not a signature/authentication. Wire artifacts are data-only and cannot be published to a ResearchSession. Internal Python code is trusted; no claim is made that an adversarial plugin with arbitrary Python execution can be contained.

Clinical occurrence, authored/issued, procedure start/end, result availability and unknown/partial dates remain verbatim in source resources. As-of is an aware UTC instant. Ingestion time is not supplied or invented; it does not affect clinical ordering. Deadlines are original T05 values; T06 produces unknown deadlines. A separate quality annotation can say supported_late only for an explicit deadline and qualifying candidate witnesses entirely after it; it neither derives coverage nor changes deadlines. Ambiguous timeliness remains unresolved. Persistent source lifecycle/revision winner policy is T09/T17.

Indexes: immutable node/edge dictionaries, source resource/document lookups, obligation-instance maps. Traversal validation is linear in graph participants apart from sorting. T07 repeatedly parses/scans resources; this inherited cost is measured, not hidden or optimized by dropping clinical candidates. All candidate decisions remain available. Production-scale indexing requires separate measured work; small synthetic benchmarks do not establish hospital scalability.

Remaining safety boundary: snapshot-verified means relationships checked inside a supplied synthetic `urn:clinloop:research:t07:*` profile. No hospital authentication, biological equivalence, real Epic mapping, clinician approval, patient/team authorization, report completeness or clinical accuracy claim. T03/T09–T21 remain outside this checkpoint.
