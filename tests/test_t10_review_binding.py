"""Exact-source receipts must include the separate research assets."""
import shutil,subprocess
from pathlib import Path
import pytest
from scripts.safety_release_check import source_digest
from scripts.clinical_review_packet import build
pytestmark=pytest.mark.skipif(not shutil.which('git'),reason='Git required for exact source review')

def repository(p):
    subprocess.run(['git','init','-q',str(p)],check=True)
    subprocess.run(['git','-C',str(p),'config','user.email','synthetic@example.invalid'],check=True)
    subprocess.run(['git','-C',str(p),'config','user.name','Synthetic'],check=True)
    (p/'base').write_text('synthetic')
    subprocess.run(['git','-C',str(p),'add','.'],check=True);subprocess.run(['git','-C',str(p),'commit','-qm','base'],check=True)
    return subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()

@pytest.mark.parametrize('asset',['worklist.js','worklist.css','synthetic-seed.json'])
def test_t10_research_assets_are_in_exact_source_digest(tmp_path,asset):
    repository(tmp_path);d=tmp_path/'research';d.mkdir();p=d/asset;p.write_text('synthetic v1')
    before=source_digest(tmp_path);p.write_text('synthetic v2');assert source_digest(tmp_path)!=before

@pytest.mark.parametrize('file',['src/clinloop_engine/research_worklist.py','src/clinloop_engine/research_preview.py','research/worklist.js'])
def test_t10_source_requires_pending_exact_clinical_review(tmp_path,file):
    base=repository(tmp_path);p=tmp_path/file;p.parent.mkdir(parents=True);p.write_text('SYNTHETIC = true;')
    packet=build(tmp_path,base);assert len(packet['files'])==1
    assert packet['files'][0]['file']==file
    assert packet['files'][0]['requires_clinician'] is True
    assert packet['files'][0]['decision']=='pending'
