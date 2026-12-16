"""Offline Node safety/race checks for isolated synthetic T10 UI."""
from pathlib import Path
import shutil
import subprocess
import pytest

@pytest.mark.skipif(not shutil.which('node'), reason='Node required')
def test_t10_ui_node():
    result = subprocess.run(['node', '--test', 'tests/test_t10_ui.cjs', 'tests/test_t10_ui_adversarial.cjs'], cwd=Path(__file__).parents[1], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
