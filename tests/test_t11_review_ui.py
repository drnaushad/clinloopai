"""T11 display and exact-source human-review containment."""
from pathlib import Path
import subprocess
import shutil
import pytest
from test_t10_review_binding import repository
from scripts.clinical_review_packet import build

@pytest.mark.skipif(not shutil.which('git'),reason='Git required for exact source review')
def test_t11_reader_requires_pending_exact_clinical_review(tmp_path):
    base=repository(tmp_path);p=tmp_path/'src/clinloop_engine/research_second_reader.py'
    p.parent.mkdir(parents=True);p.write_text('SYNTHETIC = True\n')
    packet=build(tmp_path,base)
    assert packet['files'][0]['requires_clinician'] is True
    assert packet['files'][0]['decision']=='pending'

@pytest.mark.skipif(not shutil.which('node'),reason='Node required')
def test_t11_bilingual_action_and_review_milestone_labels():
    js="""const assert=require('node:assert/strict');const {copy}=require('./research/worklist.js');
    for(const k of ['mri','ct','ultrasound','xray','pet','specialist_referral','communicate','pathology_review','review_requested']){
      assert.equal(typeof copy.en[k],'string');assert.equal(typeof copy.ko[k],'string');
      assert(!/[가-힣]/.test(copy.en[k]));assert(/[가-힣]/.test(copy.ko[k]));
      assert.notEqual(copy.en[k],copy.en.unknown);assert.notEqual(copy.ko[k],copy.ko.unknown);
    }"""
    out=subprocess.run(['node','-e',js],cwd=Path(__file__).parents[1],capture_output=True,text=True)
    assert out.returncode==0,out.stderr
