# P0–P3 checkpoint · 25 December 2026

**Decision: hold clinical use and journal submission.** The following engineering checks use authored synthetic data. Hospital evaluation has not begun. The [register](site_register.json) lists zero enrolled sites and nine open decisions.

## P0 · Source and claim integrity

The isolated [triage experiment](triage.py) checks context before invoking the graph. A separate audit still builds the original graph for every document. On the 32-report collaboration set the guard withheld all nine raw edges on negative reports and retained 3/27 total edges. On the separate 48-report study it withheld all ten such edges and retained 2/22 total. Each retained link matched a category and source line. This cannot establish correct target, due date or closure. Most raw edges remained unresolved. Legacy generation and deployment are unchanged.

Replaying the pinned lead and second reader against the original expanded rules yielded 35 unique additional category–line proposals across 27/48 reports. One matched the reference (ko12, line 2). Both models agreed on 11 proposals across ten reports, none matching. The later deterministic scope reader already captured the Korean mention. Removing its discoveries from the extra proposals leaves 0/34 matches. This is a post hoc comparison. Hold automatic model recovery. No new inference ran.

A separate review rule preserves explicit specialty consultations adjacent to a cancelled biopsy for human review. It recovered two development labels. The [frozen challenge](scope_cases.json) exercised four suggestions and twelve refusals in eight translated pairs. These small, internally authored examples overlap the development grammar. They cannot establish generalization.

## P1 · Evidence milestones

The [downstream tests](test_milestones.py) at 50db458 exposed six false supports in 18 synthetic cases. Communication relied on dispatch time and membership in a recipient set. The [matcher](../src/clinloop_engine/clinical_coverage.py) at c347d3f now requires a single exact patient reference and receipt between dispatch and evaluation. Sent-only, multiple recipients, malformed shape, extra identifier, early and future receipt all lose support. Tested in both input orders. The strict subset may reject legitimate metadata or proxies. Receipt cannot prove comprehension. Explicitly coded Task evidence remains a separate research assumption requiring site adjudication. No clinical closure is authorized.

## P2 · Site planning sensitivity

[Simulation and monitoring](rehearsal.py) and [raw results](rehearsal.json) accompany the [proposed site plan](../study/SITE_PLAN.md). Each of 5,000 repetitions per cell assumes 100 eligible patients per independent site, 85% independent ascertainment, 20% discordant paired decisions, and a signed patient difference of −1, 0 or +1. Site means have equal weight. An independent random shift of ±4 percentage points models heterogeneity. Two-sided one-sample t test over site means at 5%. Seed 719.

|Sites|Site shift|Null rejection|Rejection with hypothetical +5 points|
|---|---|---|---|
|8|0|4.64%|71.42%|
|8|±4 points|5.00%|47.50%|
|16|0|4.80%|97.00%|
|16|±4 points|4.80%|83.98%|

Monte Carlo standard error is at most 0.71 percentage points per cell. These scenarios show sensitivity to heterogeneity. A statistician must replace assumptions with independent pilot estimates, address informative missingness, unequal enrollment, site selection and multiplicity, and lock the design before data access.

## P3 · Oversight and reproducibility

Five synthetic incident classes halt the rehearsal even after a later clean batch. Missing, malformed, skipped and unreconciled counts hold processing. The helper assumes a complete, ordered in-memory ledger. It cannot authenticate custody, detect a missing final batch or restart any service. The T21 harness tests silent-channel denials. External monitors, real workflow observations, independent review, prospective outcomes, author verification and submission remain outstanding.

Run from repository root at 9186e9dafc7f681c71da75ab08af54ad32dced30. Keep generated files outside the frozen directories.

```sh
python -B publication/gate.py
python -B -m publication.rehearsal | cmp - publication/rehearsal.json
bash publication/run.sh
bash publication/reproduce.sh
```

See [verification receipt](verification.json). The host benchmark completed with pandas warnings for older numexpr and bottleneck. No dependency changes. The selected regression suite is narrower than all repository tests.
