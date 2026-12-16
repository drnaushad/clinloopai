"""Bounded terminal inventory delta checks; no runtime activation."""
from pathlib import Path

import pytest

from src.clinloop_engine import release_integrity as release


@pytest.mark.parametrize('name', ['unknown_shadow/__init__.py', 'data/research_release_status.json',
                                 'data/engineering_release_status.json', 'data/safety_release_status.json'])
def test_shadow_package_and_runtime_status_changes_invalidate_manifest(tmp_path, name):
    for required in ['requirements.lock', 'docs/regulatory/sbom.cdx.json', name]:
        path = tmp_path / required
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('synthetic baseline')
    manifest = release.build(tmp_path, 'synthetic-demo')
    (tmp_path / name).write_text('synthetic changed artifact')
    with pytest.raises(release.ReleaseError):
        release.verify(tmp_path, manifest, release.digest(manifest))


def test_only_explicit_derived_archive_is_excluded_from_recursive_attestation(tmp_path):
    for name in ['requirements.lock', 'docs/regulatory/sbom.cdx.json', 'qualification/t20/archive.txt']:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('synthetic baseline')
    manifest = release.build(tmp_path, 'synthetic-demo')
    assert 'qualification/t20/archive.txt' not in manifest['artifacts']
    assert manifest['artifacts']['docs/regulatory/sbom.cdx.json']['kind'] == 'verification_evidence'
    (tmp_path / 'qualification/t20/archive.txt').write_text('derived receipt updated')
    assert release.verify(tmp_path, manifest, release.digest(manifest))['clinical_use_authorized'] is False
    sibling = tmp_path / 'qualification/t20-other.py'
    sibling.write_text('# new nonexcluded synthetic evidence')
    with pytest.raises(release.ReleaseError):
        release.verify(tmp_path, manifest, release.digest(manifest))
