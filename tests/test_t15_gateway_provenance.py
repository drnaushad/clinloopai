"""Independent synthetic T15 gateway provenance/security references.

Transport mocked, not extraction accuracy; endpoint remains local-only and never
requires or contacts a model provider. Frozen before endpoint implementation.
"""
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
from src.research_report_gateway import create_app

TOKEN='synthetic_t15_gateway_'+'x'*32
ORIGIN='https://clinloopai.app'


def gateway(enabled=True,peer='127.0.0.1'):
    transport=Mock()
    app=create_app({'token':TOKEN,'origin':ORIGIN,'local_setup':enabled},transport)
    return TestClient(app,base_url='http://127.0.0.1:18127',client=(peer,55000),
        headers={'Origin':ORIGIN,'Authorization':'Bearer '+TOKEN}),transport


def evidence(**change):
    return {'envelope_id':'0'*64,'artifact_sha256':'1'*64,'offset':0,'limit':65536,
            'synthetic_only':True,**change}


@pytest.mark.parametrize('enabled,peer,headers',[
    (False,'127.0.0.1',{}),(True,'192.168.1.5',{}),
    (True,'127.0.0.1',{'Authorization':''}),
    (True,'127.0.0.1',{'Origin':'https://evil.test'})])
def test_evidence_retrieval_is_opt_in_authenticated_loopback_only(enabled,peer,headers):
    c,transport=gateway(enabled,peer)
    r=c.post('/review/files/evidence',headers=headers,json=evidence())
    assert r.status_code in (401,403)
    transport.post.assert_not_called()


@pytest.mark.parametrize('change',[
    {'synthetic_only':False},{'synthetic_only':'true'},{'offset':True},
    {'offset':-1},{'limit':0},{'limit':65537},{'limit':True},
    {'artifact_sha256':'../synthetic'},{'provider':'openai'},
    {'api_key':'synthetic-secret-must-not-echo'}])
def test_evidence_shape_consent_and_chunk_limits_are_strict(change):
    c,transport=gateway()
    r=c.post('/review/files/evidence',json=evidence(**change))
    assert r.status_code in (403,422)
    assert 'synthetic-secret-must-not-echo' not in r.text
    transport.post.assert_not_called()
