"""Explicit UTF8 original kind; no PDF/OCR impersonation or completeness claim."""
import hashlib
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.clinical_identity import PatientIdentity
from src.clinloop_engine.document_sources import page_record,summary

def test_utf8_original_kind_round_trip():
 raw='왼쪽 유방 Ω mass A\nBiopsy recommended.'.encode();source=SourceIdentity('synthetic','source')
 pages=[page_record(1,raw.decode(),None,method='utf8-text')]
 extraction={'kind':'text','sha256':hashlib.sha256(raw).hexdigest(),'page_count':1,'pages':pages,**summary(pages)}
 env=SourceEnvelope.from_extraction(raw,extraction,source,patient=PatientIdentity(source,'p'),synthetic_only=True)
 assert env.original_bytes()==raw
 assert env.manifest()['original']['mime']=='text/plain; charset=utf-8'
 assert env.manifest()['completeness']['source_document_complete']=='unknown'
 assert env.manifest()['representations'][0]['method']=='utf8-text'

def test_utf8_view_must_equal_original():
 import pytest
 raw=b'original evidence';source=SourceIdentity('synthetic','source')
 pages=[page_record(1,'invented text',None,method='utf8-text')]
 extraction={'kind':'text','sha256':hashlib.sha256(raw).hexdigest(),'page_count':1,'pages':pages,**summary(pages)}
 with pytest.raises(ValueError):SourceEnvelope.from_extraction(raw,extraction,source,patient=PatientIdentity(source,'p'),synthetic_only=True)
