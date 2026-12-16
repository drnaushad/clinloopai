"""Synthetic API conflict refusal must be a generic client rejection, never a write."""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from src.clinloop_engine import imaging_api as api
from src.clinloop_engine import document_reader as reader

def test_conflicting_outside_report_returns_422_before_storage(monkeypatch):
    monkeypatch.setattr(api,'_require_external_identity',lambda:None)
    monkeypatch.setattr(api,'_patient_resource',lambda _: {'resourceType':'Patient','id':'synthetic-p'})
    monkeypatch.setattr(api,'_decode',lambda _:b'synthetic-document')
    monkeypatch.setattr(reader,'extract_text',lambda *args:{'text':'SYNTHETIC OCR text','method':'ocr','requires_representation_review':True})
    monkeypatch.setattr(reader,'parse_report',lambda _: {'title':'SYNTHETIC report','date':None,'conclusion':'SYNTHETIC OCR findings','pathology':False})
    store=Mock();monkeypatch.setattr(api,'get_store',store)
    access=Mock();request=SimpleNamespace(patient_id='synthetic-p',filename='synthetic.pdf',content_base64='x',title=None,date=None,conclusion=None,confirmed=True)
    with pytest.raises(HTTPException) as exc:
        api.file_outside_report(request,SimpleNamespace(name='synthetic navigator',role='navigator'),access)
    assert exc.value.status_code==422 and 'SYNTHETIC OCR findings' not in str(exc.value.detail)
    store.assert_not_called();access.assert_called_once()
