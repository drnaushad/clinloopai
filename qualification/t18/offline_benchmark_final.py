import os
from pathlib import Path
import shutil
import subprocess
import sys
root = Path('/tmp/phase1b-benchmark')
root.mkdir()
shutil.copytree('/workspace/src', root / 'src', ignore=shutil.ignore_patterns('__pycache__'))
for key in list(os.environ):
    if key.startswith('CLINLOOP'):
        os.environ.pop(key)
r = subprocess.run([sys.executable, '-B', str(root / 'src/run_benchmark.py')], cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
Path('/evidence/accepted-historical-benchmark.txt').write_text(r.stdout)
if (root / 'results').exists():
    shutil.copytree(root / 'results', '/evidence/accepted-historical-benchmark-results')
print(r.stdout, flush=True)
print('BENCHMARK_EXIT', r.returncode, flush=True)
sys.exit(r.returncode)
