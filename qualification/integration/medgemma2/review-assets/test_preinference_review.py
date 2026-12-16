"""Independent extension review: synthetic public-development inputs only."""
from pathlib import Path
from copy import deepcopy
import sys
from unittest.mock import patch
Q=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Q))
import inference,support

def test_single_model_visits_each_case_once_without_rotation_duplicates():
    assert Path(inference.__file__).resolve().parent==Q
    development=support.cases('development')
    evaluation=[]
    for i in range(12):
        c=deepcopy(development[0 if i<6 else 2]);c.update(id=f'REVIEW-{i}',split='evaluation');evaluation.append(c)
    with patch.object(inference,'cases',side_effect=lambda p:development if p=='development' else evaluation):
        cells=inference.prepare_cells()
    primary=[c for c in cells if c['purpose']=='primary']
    assert len(primary)==12
    assert sorted(c['case_id'] for c in primary)==sorted(c['id'] for c in evaluation)
    assert len({c['id'] for c in cells})==16
    assert {c['model'] for c in cells}=={'medgemma2:26b'}
    assert len([c for c in cells if c['repeat']])==2
    assert len([c for c in cells if c['split']=='development'])==2

def test_extension_freeze_preserves_limits_and_all_eligible_policy(tmp_path):
    saved=[]
    with patch.object(inference,'Q',tmp_path),patch.object(inference,'prepare_cells',return_value=[]),patch.object(inference,'hashes',return_value={'sentinel':'hash'}),patch.object(inference,'save',side_effect=lambda p,v:saved.append(v)):
        inference.freeze()
    p=saved[0]
    assert p['request_max']==16 and p['retries']==0
    assert p['per_call_seconds']==120 and p['per_model_seconds']==300 and p['total_seconds']==300
    assert p['clinical_use_authorized'] is False
    assert 'schema-valid nonabstaining' in p['raw_policy']
    assert '0additionalpositiveinstances' in p['incremental_benefit_ceiling']
