"""Actual immutable UTF-8 envelope integration, no parser or model mocks."""
import json
from pathlib import Path
import importlib.util
import pytest
from src.clinloop_engine.long_document import plan_document,process_document

def make(text):
 spec=importlib.util.spec_from_file_location('s02_run_fixture',Path(__file__).resolve().parents[1]/'qualification/s02/run.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m.make_case({'text':text,'site':'synthetic-site','patient':'synthetic-p','document_id':'synthetic-doc'})

@pytest.mark.parametrize('text',['SYNTHETIC. Recommend MRI.','합성 기록 🩺. 초음파 검사를 권고합니다.','SYNTHETIC text.\n'*700+'Recommend MRI.'],ids=['en','ko-unicode','long'])
def test_utf8_original_envelope_complete_unicode_roundtrip(text):
 env,rev=make(text);assert env.original_bytes()==text.encode()
 plan=plan_document(env,rev);assert ''.join(c['text'] for c in plan.to_dict()['chunks'])==text
 result=process_document(env,rev);assert result.to_dict()['status']=='complete' and result.extraction.to_dict()['original_text']==text
