"""Additional independent counterexamples from T20 repaired-source review.

Original tests/test_t20_independent.py is frozen and remains unchanged.
"""
import importlib
import os
import shutil
from pathlib import Path
import subprocess
from unittest import mock

import pytest

from src.clinloop_engine import governance, release_integrity as release
from src.clinloop_engine.clinical_ontology import OBLIGATION_RULES


@pytest.fixture
def package(tmp_path):
    if not shutil.which('git'):
        pytest.skip('Git fixture unavailable; exact host complement must execute these assertions')
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    for name, text in {'src/engine.py': '# synthetic\n', 'requirements.lock': 'synthetic==1\n',
                       'docs/regulatory/sbom.cdx.json': '{}'}.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp_path


@pytest.mark.parametrize('name', ['sw.js', 'smart/runtime.js', 'render.yaml'])
def test_packaged_runtime_or_deployment_change_invalidates_manifest(package, name):
    p = package / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text('synthetic baseline')
    manifest = release.build(package, 'synthetic-demo')
    p.write_text('synthetic changed runtime')
    with pytest.raises(release.ReleaseError):
        release.verify(package, manifest, release.digest(manifest))


def test_gitignored_python_source_cannot_escape_artifact_identity(package):
    (package / '.gitignore').write_text('src/ignored_runtime.py\n')
    manifest = release.build(package, 'synthetic-demo')
    (package / 'src/ignored_runtime.py').write_text('# synthetic new runtime input\n')
    with pytest.raises(release.ReleaseError):
        release.verify(package, manifest, release.digest(manifest))


def test_manifest_declares_an_existing_synthetic_factory(package):
    manifest = release.build(package, 'synthetic-demo')
    module_name, name = manifest['entrypoint'].split(':')
    assert callable(getattr(importlib.import_module(module_name), name, None))


@pytest.mark.parametrize('key, first, second', [
    ('CLINLOOP_VLM_REGULATORY', 'Research use only', 'MFDS-approved product'),
    ('CLINLOOP_SECOND_READER_LOOKBACK_DAYS', '30', '90'),
    ('CLINLOOP_OLLAMA_URL', 'http://127.0.0.1:11434', 'http://127.0.0.2:11434'),
])
def test_additional_enabled_behavior_configuration_invalidates_review(key, first, second):
    rule = next(r for r in OBLIGATION_RULES if r.rule_id == 'R047')
    with mock.patch.dict(os.environ, {'CLINLOOP_PROFILE': 'research', 'CLINLOOP_IMAGING_MODELS': 'vlm',
                                     'CLINLOOP_SECOND_READER': 'silent', key: first}):
        before = governance.rule_fingerprint(rule)
        with mock.patch.dict(os.environ, {key: second}):
            assert governance.rule_fingerprint(rule) != before
