"""Synthetic HTTP opt-in planning; no model/provider execution."""
import pytest
from tests.test_t15_gateway_provenance import gateway
from tests.test_t15_gateway_roundtrip import install,upload


def request(ref,**extra):
    return {'envelope_id':ref['envelope_id'],'synthetic_only':True,'local_processing_allowed':True,**extra}


def test_gateway_returns_exact_complete_plan_without_inference_or_patient_invention(monkeypatch):
    install(monkeypatch);c,transport=gateway();ref=upload(c,b'%PDF-SYNTHETIC-long-plan')
    r=c.post('/review/files/plan',json=request(ref));assert r.status_code==200,r.text
    data=r.json();assert data['processing_state']=='planned_only' and data['model_inference_enabled'] is False
    assert data['patient'] is None and data['revision_id'] is None
    assert data['coverage']['complete'] is True and data['authorizes_closure'] is False
    assert data['envelope_id']==ref['envelope_id'];assert len(r.content)<=512000
    transport.post.assert_not_called()


@pytest.mark.parametrize('change',[{'synthetic_only':False},{'local_processing_allowed':False},{'budget_bytes':True},{'budget_bytes':6001},{'context_tokens':1},{'provider':'openai'},{'patient_id':'invented'}])
def test_plan_request_refuses_unsafe_or_unqualified_inputs(monkeypatch,change):
    install(monkeypatch);c,transport=gateway();ref=upload(c,b'%PDF-SYNTHETIC-long-plan')
    assert c.post('/review/files/plan',json=request(ref,**change)).status_code in {403,422}
    transport.post.assert_not_called()


@pytest.mark.parametrize('enabled,peer,headers',[(False,'127.0.0.1',{}),(True,'192.168.0.1',{}),(True,'127.0.0.1',{'Authorization':''}),(True,'127.0.0.1',{'Origin':'https://evil.test'})])
def test_planning_uses_existing_file_boundary(enabled,peer,headers):
    c,transport=gateway(enabled,peer)
    assert c.post('/review/files/plan',headers=headers,json=request({'envelope_id':'0'*64})).status_code in {401,403}
    transport.post.assert_not_called()
