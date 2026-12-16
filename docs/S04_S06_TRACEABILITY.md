# S04–S06 requirement-to-evidence map

All acceptance here is bounded synthetic engineering. Clinical and model qualification remain blocked.

| Requirement / root cause | Modification | Regression / acceptance evidence |
|---|---|---|
| Cross-section episode clause lost after semicolon | S04 exact extended action evidence | test_s04_semantics; independent suffix/negation mutants; original source slices exact |
| Korean labels/particles and enumerated targets | S04 grammar, independent mentions | frozen EN/KO packet; test_s04_semantics; no unsafe measurement distribution |
| Wrong target/specimen/episode or invalid token prefix | sticky unresolved references, whole-token matching, all-link signatures | independent/test_s04_adversarial; 8/8 S04 mutants; no positive fallback |
| Same-time replay vs later reassessment | as_of/profile in T17 request identity | test_integration_reassessment_frozen; replay/idempotency/restart tests; time-key mutant killed |
| Withdrawn evidence still appeared supported | lifecycle-aware authorized API and analytics | actual API/store tests; summary/analytics mutants killed; current support masked, history retained |
| Uncoordinated ingest desynchronized journal | refuse direct ingest after journal head exists | actual authorized ingest regression; guard-removal mutant killed |
| Reopening lost older support | query persisted supported history | test_integration_reopening_frozen; history-removal mutant killed |
| Complete authorized document-to-graph chain | opt-in profile through existing pipeline | test_s04_end_to_end: immutable bytes, model context without inference, manually authored FHIR, two obligations, one sampling support, retraction, replay, revocation |
| Span/quotation fidelity and no supplied candidate answers | span_selection V1 | 8 author + 20 independent tests; 6 mutants killed; stale/foreign/duplicate/extra-field inputs refused |
| Mutable raw proposal alias | canonical detached snapshot | independent raw-mutation RED/GREEN, mutation killed |
| Counterbalanced actual model comparison | frozen S05 protocol, 104 requests, T12/T13 all-eligible scorer | protocol.json; raw response bytes; scientific-results.json; full errors retained; no qualified models |
| Dropped false proposals inflated raw-LLM metrics | keep nonaction/unextended proposals as ungrounded | independent/test_s05_evaluator; 15 tests, 3 mutants; provenance preflight |
| Exact source clause vs episode-extended span mismatch | separate prospective span_alignment | 6 author + 12 independent tests; 4 mutants (2 guard tests use mocked upstream conditions); original raw preserved |
| Counterfactual vs actual inference separation | development-only provenance-checked replay | qualification/s06/development-replay.json; no evaluation-record replay, no new inference |
| Authentication GC deadlock | RLock instead of nonreentrant Lock | test_s06_principal_registry; independent forced-GC RED/GREEN; reverse mutation deadlocks within bounded subprocess |
| Persistence/scaling/recovery | existing T07/08/09/17 round trip | scalability.json at 1/10/50/100 obligations; exact replay, paging completeness, restart integrity; latency limitation retained |
| Previous contracts and historical behavior | final pinned locked suite, exact host complement, 300-case benchmark | qualification/autonomous/receipt.json, COMMANDS.md and archived evidence |

The original frozen development adapters retain unsupported D01/D02 identity failures; D05 standalone deadline remains unmet. These are not removed from scientific denominators or rewritten to make tests green. Independent final 83-test safety run excludes those separate capability-acceptance adapters explicitly. Main suite and independent tests are reported separately rather than treating repeated runs as new cases.
