"""Offline exclusive synthetic evaluation output and exact review binding."""
from pathlib import Path
import importlib
import json
import shutil
import pytest
from test_t10_review_binding import repository
from scripts.clinical_review_packet import build
from test_t12_adversarial import packet


def content():
    refs,preds=packet()
    return {'schema_version':2,'synthetic_only':True,'reference_scope':'synthetic runner contract',
            'eligible_case_ids':['case-A'],'reference_cases':refs,'arms':{'rules_only':preds,'llm_only':{},'hybrid':preds},'mode':'mocked'}


def test_versioned_exclusive_runner_roundtrip(tmp_path):
    api=importlib.import_module('scripts.evaluate_instance_accuracy')
    source=tmp_path/'input.json';dest=tmp_path/'result.json';source.write_text(json.dumps(content()))
    result=api.run(source,dest,reps=10)
    assert json.loads(dest.read_text())==result
    assert result['schema_version']==2 and set(result['arms'])=={'rules_only','llm_only','hybrid'}
    assert result['arms']['llm_only']['metrics']['fn']==1
    assert result['arms']['hybrid']['metrics']['tp']==1
    with pytest.raises(FileExistsError):api.run(source,dest,reps=10)

@pytest.mark.parametrize('change',[{'schema_version':1},{'synthetic_only':False},{'synthetic_only':1},{'extra':'forbidden'}])
def test_runner_refuses_wrong_schema_or_scope(tmp_path,change):
    api=importlib.import_module('scripts.evaluate_instance_accuracy');source=tmp_path/'input.json';dest=tmp_path/'result.json'
    source.write_text(json.dumps({**content(),**change}))
    with pytest.raises(ValueError):api.run(source,dest,reps=10)
    assert not dest.exists()

@pytest.mark.skipif(not shutil.which('git'),reason='Git required for exact source review')
@pytest.mark.parametrize('file',['src/validation/instance_accuracy.py','scripts/evaluate_instance_accuracy.py'])
def test_t12_requires_pending_exact_source_human_review(tmp_path,file):
    base=repository(tmp_path);p=tmp_path/file;p.parent.mkdir(parents=True);p.write_text('SYNTHETIC=True\n')
    packet=build(tmp_path,base)
    assert packet['files'][0]['requires_clinician'] is True and packet['files'][0]['decision']=='pending'
