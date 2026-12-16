"""Independent regressions for final action/source assertion projection slice."""
import json
import pytest
from t07_cases import make_case,SOURCE,AS_OF,resource
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.research_graph import GraphError,read_snapshot
from src.clinloop_engine.coverage_context import canonical_json,digest


def source_packet():
    return analyse_snapshot(make_case()[2],SOURCE,'p',as_of=AS_OF).to_dict()


def action_packet():
    bundle={'resourceType':'Bundle','type':'collection','entry':[{'resource':resource('Patient','p')},{'resource':resource('DiagnosticReport','r',conclusion='Left breast mass A 12 mm. Specialist review of mass A is recommended.',status='final',issued='2026-11-01T00:00:00Z')}]}
    return analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF).to_dict()


def reject(data):
    data['snapshot_id']=digest(canonical_json({k:v for k,v in data.items() if k!='snapshot_id'}))
    with pytest.raises(GraphError):read_snapshot(json.dumps(data))


def test_adversarial_slice_source_assertions_cannot_silently_disappear():
    data=source_packet()
    assert any(e['kind']=='source_assertion' for e in data['graph']['relationships'])
    data['graph']['relationships']=[e for e in data['graph']['relationships'] if e['kind']!='source_assertion']
    reject(data)


def test_adversarial_slice_action_edge_loss_rejected():
    data=action_packet()
    assert any(e['kind']=='extracted_action' for e in data['graph']['relationships'])
    data['graph']['relationships']=[e for e in data['graph']['relationships'] if e['kind']!='extracted_action']
    reject(data)


def test_adversarial_slice_action_payload_must_match_extraction():
    data=action_packet()
    node=next(n for n in data['graph']['nodes'] if n['kind']=='ActionMention')
    assert node['data']['action']=='specialist_review'
    node['data']['action']='biopsy_unspecified'
    # Full T06 extraction remains specialist_review at the unchanged span.
    reject(data)
