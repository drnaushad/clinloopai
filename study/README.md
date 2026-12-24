# Offline reproduction

Use the parent repository environment and the locked local versions. No install or inference is required to replay. Copy the checkout into an isolated scratch directory before regenerating derived outputs. From the checkout root:

    (cd study && sha256sum -c SHA256SUMS)
    python -B -m study.evaluate
    (cd study && sha256sum -c original.sha256)
    python -B -m study.secondary
    python -B -m study.scope
    python -B -m pytest -q -p no:cacheprovider tests/test_second_reader*.py study experiments_collab tests/test_{t08_graph,graph*,catalogue*,t12_instance_accuracy_acceptance,public_model_gateway,model_origin,t20_release_integrity}.py

Only use bash for brace expansion. The suite requires local test socket access. ordered.log records 319 passes. verification.log records the initial order-sensitive legacy API test failure when study and graph tests ran first. isolated.log records the eight passing isolated checks. tests.log is an interrupted sandbox run. The legacy test now scopes synthetic accounts to its own fixture instead of relying on import order. Run bash study/regress.sh from the repository root. Both final.log and reverse.log record 319 passes. No reference checks were weakened.

For an authorized fresh local run use commit 940a391 in an isolated empty output checkout and python -B -m study.infer. Never overwrite the recorded responses. Model digests are in experiments_collab/installed.json. Evaluate the new responses using the later analysis scripts in a separate scratch copy. No public service integration is required. Output may vary. Only the bundled synthetic inputs are in scope.

Inspect errors.json for the complete first-pass matched and unmatched ledger, cases_scored.json for evidence spans and graph decisions, development.json for historical edge disposition and results.json for language strata, power scenarios, perturbations and intervals. A graph field named active denotes experimental source linkage only. Secondary branches remain offline and are not part of the deployed app. No model output is safe to execute.
