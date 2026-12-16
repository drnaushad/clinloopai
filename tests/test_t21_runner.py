"""Actual synthetic preparation/scoring file round trips; no models or real labels."""
import importlib
from pathlib import Path
from copy import deepcopy
import json
import pytest
from tests.test_t21_independent import inputs


def test_private_exclusive_prepare_and_all_eligible_score_roundtrip(tmp_path):
    runner=importlib.import_module('scripts.prepare_clinical_study')
    packet,manifest,arms,commitment,design=inputs()
    p=tmp_path/'request.json';p.write_text(json.dumps({'packet':packet,'manifest':manifest,'design':design,'release_pin':'a'*64}))
    out=tmp_path/'study.json';result=runner.prepare(p,out)
    assert out.stat().st_mode&0o777==0o600
    assert result['gate']['real_enrollment_authorized'] is False
    assert len(result['review_packets'])==len(packet['cases'])*2
    before=out.read_bytes()
    with pytest.raises(FileExistsError):runner.prepare(p,out)
    assert out.read_bytes()==before
    run=tmp_path/'predictions.json';run.write_text(json.dumps({'arms':arms,'commitment':commitment}))
    metrics=tmp_path/'metrics.json';score=runner.score(out,run,metrics,reps=20)
    assert score['evaluation']['metrics']['arms']['llm-only']['metrics']['fn']==4
    assert metrics.stat().st_mode&0o777==0o600
    assert score['clinical_metrics_authorized'] is False
    broken=json.loads(out.read_text());broken['design']['case_metadata']['case_en_positive']['site']='tamper'
    out.write_text(json.dumps(broken))
    with pytest.raises(ValueError):runner.score(out,run,tmp_path/'bad.json',reps=20)
    assert not (tmp_path/'bad.json').exists()


def test_malformed_and_oversized_files_never_leave_a_success_packet(tmp_path):
    runner=importlib.import_module('scripts.prepare_clinical_study')
    for raw in [b'{"packet":1,"packet":2}',b'X'*512001]:
        request=tmp_path/'request.json';request.write_bytes(raw)
        with pytest.raises(ValueError):runner.prepare(request,tmp_path/'out.json')
        assert not (tmp_path/'out.json').exists()
