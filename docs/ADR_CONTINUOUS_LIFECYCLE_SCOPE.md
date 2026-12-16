# Decision: scoped lifecycle verification without changing public composition

Status: bounded inactive synthetic engineering; human review pending.

Validate the entire current journal once inside each summary read transaction. Preserve ResearchWorklist.summary as the public projection boundary and existing fault-injection/expiry/audit hooks. `_view` always verifies and optionally records its result in a private owner-and-patient-qualified dynamic ContextVar. Summary resets the token in finally; success, exception and nested-instance contexts return to their prior state. No persistent authority cache, SQL schema/index change, skipped off-page evidence validation or frontend assessment is added.

The initial protected-helper design preserved response bytes but bypassed existing public hooks; four locked security tests caught the regression. Restore the original base implementation and retain the entire failed run. Independent fresh tests and mutations verify public hook invocation and exact dynamic-context release. Existing T18/T19 authority decisions remain before and after disclosure. SQLite read locking/transactions remain authoritative for store consistency.

Preserve snapshot/source limits. Larger graphs require an independently specified immutable partition manifest, versioned materialized projections, change dependency index and atomic invalidation semantics. Increasing limits or dropping historical validation would hide the measured capacity failure and is rejected. The retained change materially improves lifecycle reads, but the frozen2x target and selected-materialization budgets remain unmet; do not relabel acceptance as complete scalability.
