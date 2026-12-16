"""Offline synthetic verification in an ephemeral, source-read-only container."""
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import subprocess
import sys

install = subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--target=/tmp/test-tools', *map(str, sorted(Path('/wheels').glob('*.whl')))], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
Path('/evidence/test-tool-install.txt').write_text(install.stdout)
install.check_returncode()
sys.path.insert(0, '/tmp/test-tools')
os.environ['PYTHONPATH'] = '/tmp/test-tools:/workspace'
from packaging.requirements import Requirement
for key in list(os.environ):
    if key.startswith('CLINLOOP'):
        os.environ.pop(key)
root = Path('/workspace')
evidence = Path('/evidence')
versions = {}
for line in (root / 'requirements.lock').read_text().splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '==' not in line:
        continue
    req = Requirement(line)
    if req.marker and not req.marker.evaluate():
        continue
    name, version = req.name, next(iter(req.specifier)).version
    try:
        actual = metadata.version(name)
    except metadata.PackageNotFoundError:
        actual = None
    versions[name] = {'expected': version, 'installed': actual, 'matches': version == actual}
(evidence / 'container-dependencies.json').write_text(json.dumps({'python': sys.version, 'packages': versions}, indent=2))
preflight = subprocess.run([sys.executable, '-B', '-c', 'import src.clinloop_engine.api'], cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(evidence / 'api-preflight.txt').write_text(preflight.stdout + '\nEXIT ' + str(preflight.returncode) + '\n')
print('API_PREFLIGHT_EXIT', preflight.returncode, flush=True)
cmd = [sys.executable, '-B', '-m', 'pytest', 'tests/', 'src/tests/', '-q', '-ra', '-p', 'no:cacheprovider', '--basetemp=/tmp/phase1b-pytest', '--junitxml=/evidence/full-suite.xml']
result = subprocess.run(cmd, cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
(evidence / 'full-suite.txt').write_text(result.stdout)
print(result.stdout, flush=True)
print('FULL_SUITE_EXIT', result.returncode, flush=True)
sys.exit(result.returncode or preflight.returncode)
