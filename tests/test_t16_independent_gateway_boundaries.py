"""Independent T15 gateway boundary probes, synthetic only, no HTTP/inference."""
import json
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from src import research_report_gateway as gateway


def endpoint(path):
    transport=Mock()
    app=gateway.create_app({'token':'synthetic-independent-'+'x'*32,'api_key':'synthetic-never-sent','model':'synthetic','origin':'https://clinloopai.app'},transport)
    return next(r.endpoint for r in app.routes if getattr(r,'path',None)==path),transport


def test_surrogate_request_refuses_with_validation_or_generic_422_before_provider():
    handler,transport=endpoint('/review/analyze')
    try:
        req=gateway.Input(text='SYNTHETIC \ud800 source',report_type='radiology-text',synthetic_only=True,external_api_allowed=True)
    except ValidationError:
        return
    with pytest.raises(HTTPException) as caught:handler(req)
    assert caught.value.status_code==422
    transport.post.assert_not_called()

@pytest.mark.parametrize('detail',['SYNTHETIC-private-parser-exception',{'parser':'SYNTHETIC-private-parser-exception'},['SYNTHETIC-private-parser-exception']])
def test_untrusted_worker_error_detail_is_never_reflected(monkeypatch,detail):
    handler,transport=endpoint('/review/files/import')
    monkeypatch.setattr(gateway.subprocess,'run',lambda *args,**kwargs:SimpleNamespace(returncode=0,stdout=json.dumps({'ok':False,'detail':detail}).encode()))
    req=gateway.FileImport(extension='pdf',content_base64='c3ludGhldGlj',synthetic_only=True,local_processing_allowed=True)
    with pytest.raises(HTTPException) as caught:handler(req)
    assert caught.value.status_code==422
    assert 'SYNTHETIC-private-parser-exception' not in json.dumps(caught.value.detail)
    transport.post.assert_not_called()
