# ADR T12: Exact all-eligible instance scoring beside legacy scoring

Status: implemented for synthetic engineering verification; independent clinical/statistical review pending.

Use a separate schema-v2 pure evaluator. Preserve every existing engine, dataset scorer, schema-v1 rule/timeline metric and frozen historical label. Public input is an independently prepared complete cohort; model-generated identity declarations cannot become verified clinical identity merely by entering the evaluator.

Exact grounded relationships form complete bipartite equivalence components. Credit only forced K(1,1) edges, expose ambiguous matches, retain all unmatched reference/prediction instances and count duplicate extras. No fuzzy weights or rule-level collapse. Outcome states never resolve identity ties or erase detection errors. Exact original T05/T07 contracts have an explicit projection; unresolved T11 target/episode fields stay unresolved and closure stays false.

Separate false closure against matched adjudicated open truth from unsupported closed claims; their denominators and possible overlap are explicit. Missing predictions become unrun; missing references, duplicate cases and conflicting group declarations refuse scoring. Every eligible obligation remains visible. Undefined rates remain null. Whole-patient bootstrap and paired draws require complete declared grouping; undefined draws withhold affected intervals.

The independent reference author froze hand totals before implementation. A separate exhaustive assignment oracle checks the matching result independently of its graph proof. Actual model inference and extraction accuracy are outside these scripted scorer tests. Site/template/development independence remains externally unestablished and is not an E03 clinical validation claim. This task does not establish the T13 reference/error-ledger system, a second clinical matcher or a production score endpoint. No dependencies or clinical persistence change.
