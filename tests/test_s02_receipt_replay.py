"""Interrupted qualification receipts must preserve original failure on replay."""
import json
from test_s02_runner_adversarial import load_run

def test_interrupted_receipt_reconciliation_is_idempotent(tmp_path):
 m=load_run();(tmp_path/'x-request.json').write_text('{}');(tmp_path/'x-response.bytes').write_bytes(b'{partial');(tmp_path/'x-record.json').write_text('{"actual_inference":true,"status":"started"}')
 m.reconcile_interrupted(tmp_path)
 before={f.name:f.read_bytes() for f in tmp_path.iterdir()}
 m.reconcile_interrupted(tmp_path)
 assert {f.name:f.read_bytes() for f in tmp_path.iterdir()}==before
 assert json.loads((tmp_path/'x-interrupted-initial.json').read_text())['status']=='started'

import pytest
@pytest.mark.parametrize('raw',[b'',b'{partial',b'[]'])
def test_torn_record_survives_recovery_and_replay(tmp_path,raw):
 m=load_run();(tmp_path/'x-request.json').write_text('{}');(tmp_path/'x-response.bytes').write_bytes(b'{partial');(tmp_path/'x-record.json').write_bytes(raw)
 m.reconcile_interrupted(tmp_path)
 out=json.loads((tmp_path/'x-record.json').read_text());assert out['status']=='interrupted'
 assert (tmp_path/'x-interrupted-original-record.bytes').read_bytes()==raw
 before={f.name:f.read_bytes() for f in tmp_path.iterdir()};m.reconcile_interrupted(tmp_path)
 assert {f.name:f.read_bytes() for f in tmp_path.iterdir()}==before
