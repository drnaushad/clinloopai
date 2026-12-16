"""Cycle2 synthetic disproofs: archive incompleteness and physical read bounds."""
from copy import deepcopy
from pathlib import Path
from unittest import mock

import pytest

from src.clinloop_engine import demo_reader, release_integrity as release


@pytest.mark.parametrize('metadata', [{'dropped': 3}, {'verification_incomplete': True}, {'uncertain': True}])
def test_saved_incomplete_or_uncertain_archive_is_not_a_clean_empty_reading(metadata):
    case = deepcopy(demo_reader.catalog()['cases'][0])
    case['saved_reading'].update({'items': [], 'dropped': 0, 'verification_incomplete': False, **metadata})
    out = demo_reader.verified_saved_reading(case)
    assert out['available'] is False
    assert out['items'] == []


def test_file_growth_between_stat_and_read_cannot_cause_unbounded_read(tmp_path):
    for name in ['requirements.lock', 'docs/regulatory/sbom.cdx.json', 'src/runtime.py']:
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b'initial')
    target = tmp_path / 'src/runtime.py'
    original = Path.open
    observed = []

    class WatchRead:
        def __init__(self, handle): self.handle = handle
        def __enter__(self): return self
        def __exit__(self, *args): self.handle.close()
        def read(self, size=-1):
            result = self.handle.read(size)
            observed.append(len(result))
            return result

    def changing_open(path, mode='r', *args, **kwargs):
        if path == target and mode == 'rb':
            with original(path, 'wb') as writer: writer.write(b'X' * 64)
            return WatchRead(original(path, mode, *args, **kwargs))
        return original(path, mode, *args, **kwargs)

    with mock.patch.object(release, 'MAX_FILE_BYTES', 32), mock.patch.object(Path, 'open', changing_open):
        with pytest.raises(release.ReleaseError):
            release.build(tmp_path, 'synthetic-demo')
    assert observed and max(observed) <= 33
