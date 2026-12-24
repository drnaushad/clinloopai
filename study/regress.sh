set -eu
common=(study experiments_collab tests/test_{t08_graph,graph*,catalogue*,t12_instance_accuracy_acceptance}.py)
extra=(tests/test_{public_model_gateway,model_origin,t20_release_integrity}.py)
timeout 120s python -B -m pytest -q -p no:cacheprovider "${common[@]}" tests/test_second_reader*.py "${extra[@]}" >study/final.log
timeout 120s python -B -m pytest -q -p no:cacheprovider tests/test_second_reader*.py "${common[@]}" "${extra[@]}" >study/reverse.log
