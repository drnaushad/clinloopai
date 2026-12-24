#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python -B publication/gate.py
scratch=$(mktemp -d)
echo "Isolated replay at $scratch"
git archive HEAD | tar -x -C "$scratch"
cd "$scratch"
python -B -m study.evaluate
(cd study && sha256sum -c original.sha256)
python -B -m experiments_collab.score
(cd experiments_collab && sha256sum -c replay.sha256)
MPLCONFIGDIR="$scratch/plot-cache" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 180s python -B src/run_benchmark.py >benchmark.log
tail -3 benchmark.log
