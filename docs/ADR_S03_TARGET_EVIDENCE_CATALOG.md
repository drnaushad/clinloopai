# S03: constrain selection to immutable source-grounded relationships

Status: inactive research draft; clinical approval pending.

Decision: add an opt-in target evidence catalogue rather than changing production or historical extraction. Exact revision/patient/source evidence IDs and semantic source digests identify candidates. A strict selection schema permits only candidate IDs and abstention. Deterministic source grammar establishes possible edges; the model cannot create edges. Clinical coverage remains the existing T07 engine. Multiple targets yield independent obligations; uncertain candidates remain separate review records.

Rejected: free model offsets; first/nearest target; equivalence inferred from proximity; borrowing episodes; silently discarding unselected obligations; increasing context limits to hide incomplete processing; weakening required fields to accept failed inference.

Consequence: bounded precision safeguards cause abstention and limited recall. Source completeness and clinical truth remain unestablished. Clinical validation and complete model qualification cannot be replaced by synthetic acceptance tests. See docs/S03_TARGET_INTELLIGENCE.md and qualification/s03/receipt.json.
