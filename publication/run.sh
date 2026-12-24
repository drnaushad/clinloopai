#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python -B publication/gate.py
python -B -m publication.smoke
timeout 150s python -B -m pytest -p publication.pytest_plugin -p no:cacheprovider -q publication study experiments_collab tests/test_{target_coverage_matching,t07*,t08*,t21*,graph*,catalogue*,t12_instance_accuracy_acceptance,second_reader*,public_model_gateway,model_origin,t20_release_integrity}.py
