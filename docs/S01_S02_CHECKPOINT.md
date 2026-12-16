# S01/S02 checkpoint

S01 audit accepted; S02 bounded inactive research engineering verified. **Scientific model qualification and full paired comparison remain incomplete. No model is approved or clinically activated.**

Baseline `eb4f3731848a3f32cd3afe788b58f044c146a989`; S01 commits8299fcd/af08772; S02 implementation `cedc1e108a11cbc2aab1bde6074f3a0f7b311f79`. Exact tested source `7cfe90915f68769cf3b96a34c140c1487e8416697b59cdec64cc4f06b332b8d1`. See [receipt](../qualification/s02/receipt.json), [traceability](S02_TRACEABILITY.md), [ADR](ADR_S02_EVIDENCE_LOCALIZATION.md), [audit](S01_ROOT_CAUSE_AUDIT.md).

## Actual results and their limits

All96 historical request/record/raw-output triples audited, not modified. Of47 parsed proposals,22 have exact quotation/bad offsets;21 pass existing semantic checks after counterfactual localization. That is review-only documentary recoverability, not clinical truth. Altered quotation, model comprehension and target linkage remain separate problems. Exact S01 replay uses protected T21 baseline and matches original audit bytes.

Fresh synthetic2development/6evaluation cases, with distinct declared patient/site/document/template partitions. Actual local generation attempted61primary+15supplementary requests;73 returned stop. Primary run interrupted by torn receipt; frozen execution source and all partial bytes survive. Recovery now uses atomic saves and preserves original malformed receipts idempotently. Missing cases normalize to unrun in analysis only. Original primary scores remain unchanged: candidate documentary0TP/5FN per model, with failed/unrun processing explicit. No cherry-picked completed-case denominator.

Exploratory supplementary candidate documentary endpoint (six cases/five source recommendations):

| Model | TP / FP / FN | Precision / recall / F1 | Processing |
|---|---|---|---|
|medgemma:27b|3 /0 /2|1.000 /0.600 /0.750|4/6 accepted;2failed;0unrun|
|medgemma:4b|0 /0 /5|unavailable /0.000 /0.000|0/6 accepted;6failed;0unrun|
|qwen2.5:14b|0 /0 /5|unavailable /0.000 /0.000|0/6 accepted;1failed;5unrun|
|exaone3.5:7.8b|0 /0 /5|unavailable /0.000 /0.000|1/6 accepted;5failed;0unrun|

MedGemma4B uses its unchanged primary candidate cohort; other models use whole six-case supplementary cohorts, never favorable per-case mixtures. Unchanged baseline LLM documentary TP=0. Rules-only remains available independently (2TP/1FP/3FN documentary). Supplement order and unequal exposure confound comparisons; precision1.0 on three synthetic predictions is not clinical accuracy or superiority. Strict endpoint retains six target-specific references and every candidate has0TP; unresolved target/episode assignments earn no credit. Graph construction uses the same candidates and validates no-closure containment, not incremental benefit.

Raw diagnostics in each scientific-results file explicitly describe the primary run; stage-separated supplementary attempts, tokens and recorded call latency are in [execution ledger](../qualification/s02/execution-ledger.json). 44,779 prompt and2,461 output tokens reported across responses; missing/incomplete receipts remain unavailable. Raw before/after system GPU samples, response hashes, raw repeat comparisons and T12/T13 case/EN-KO/paired-bootstrap ledgers are retained. No actual inference is replaced with a mock. Monetary compute cost is unpriced. Sparse synthetic clustered intervals are exploratory; clinical false-closure performance and genuine human comprehension adjudication remain unavailable.

## Verification and blockers

3,202locked+141exacthost=3,343 main tests,334subtests;102pinned versions match; one historical optional imaging case unavailable. Initial host ASGI focus blocked in the unsupported host runtime and was terminated; all such cases passed in the locked container. First full-suite pass retained; final rerun followed actual receipt defects/new regressions. Four original warnings preserved. Seven nonredundant mutants killed; eighth redundant guard removal survives an independent existing guard, not counted as a kill.28protected workspaces/23,008tracked fingerprints unchanged. Historical300-case benchmark non-provenance fields identical; ruleset-version provenance differs.

Exact source human reviews, all11T19B exclusion decisions and prior clinical/site/privacy/statistical/release gates remain pending. No production endpoint/UI changes, push, credentials, real records, downloads, service restart or clinical activation. Unknown/repeated/cross-boundary evidence refuses. Qwen supplementary5unrun cases prevent complete actual paired qualification; no superiority or publication-ready evidence is claimed. Further counterbalanced qualification needs its own frozen protocol; no evaluation-reference tuning. Pause before S03.
