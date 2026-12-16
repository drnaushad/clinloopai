"""Run exact synthetic document UI and evidence reader cases in the host complement."""
from pathlib import Path
import shutil,subprocess
import pytest


@pytest.mark.skipif(not shutil.which('node'),reason='Node required for document evidence UI checks')
@pytest.mark.parametrize('name',['test_t15_document_ui.cjs','test_t15_evidence_reader.cjs'])
def test_t15_javascript(name):
    r=subprocess.run(['node','tests/'+name],cwd=Path(__file__).parents[1],capture_output=True,text=True,timeout=30)
    assert r.returncode==0,r.stdout+r.stderr
