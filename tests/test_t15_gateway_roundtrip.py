"""Mocked parser transport, actual envelope/cache/API contracts; synthetic only."""
import base64,hashlib,json
from types import SimpleNamespace
import pytest
from tests.test_t15_gateway_provenance import gateway,evidence
from src.clinloop_engine.document_sources import page_record,summary


def install(monkeypatch):
    def worker(_args,*,input,**_kwargs):
        pages=[page_record(1,'SYNTHETIC 원문 '+input.hex(),None)]
        doc={'kind':'pdf','page_count':1,'pages':pages,'sha256':hashlib.sha256(input).hexdigest(),**summary(pages)}
        return SimpleNamespace(returncode=0,stdout=json.dumps({'ok':True,'document':doc}).encode())
    monkeypatch.setattr('src.research_report_gateway.subprocess.run',worker)


def upload(client,raw):
    r=client.post('/review/files/import',json={'extension':'pdf','content_base64':base64.b64encode(raw).decode(),'synthetic_only':True,'local_processing_allowed':True})
    assert r.status_code==200,r.text
    return r.json()['source_envelope']


def test_original_and_representation_roundtrip_and_manifest_digest(monkeypatch):
    install(monkeypatch);c,transport=gateway();raw=b'%PDF-SYNTHETIC-original';ref=upload(c,raw)
    assert hashlib.sha256(ref['manifest_json'].encode()).hexdigest()==ref['envelope_id']
    for artifact,expected in [(ref['manifest']['original']['sha256'],raw),
        (ref['manifest']['representations'][0]['blob_sha256'],('SYNTHETIC 원문 '+raw.hex()).encode())]:
        restored=b''
        while len(restored)<len(expected):
            r=c.post('/review/files/evidence',json=evidence(envelope_id=ref['envelope_id'],artifact_sha256=artifact,offset=len(restored),limit=7))
            assert r.status_code==200
            got=r.json();chunk=base64.b64decode(got['content_base64']);assert hashlib.sha256(chunk).hexdigest()==got['chunk_sha256']
            restored+=chunk;assert got['complete']==(restored==expected)
        assert restored==expected
    transport.post.assert_not_called()


def test_source_membership_restart_and_stale_identity_fail_explicitly(monkeypatch):
    install(monkeypatch);c,_=gateway();a=upload(c,b'%PDF-SYNTHETIC-A');b=upload(c,b'%PDF-SYNTHETIC-B')
    assert c.post('/review/files/evidence',json=evidence(envelope_id=a['envelope_id'],artifact_sha256=b['manifest']['original']['sha256'])).status_code==422
    fresh,_=gateway();assert fresh.post('/review/files/evidence',json=evidence(envelope_id=a['envelope_id'],artifact_sha256=a['manifest']['original']['sha256'])).status_code==410
    assert upload(c,b'%PDF-SYNTHETIC-A')['envelope_id']==a['envelope_id']


def test_bounded_cache_evicts_without_rebinding_unknown_source(monkeypatch):
    install(monkeypatch);c,_=gateway();refs=[upload(c,('%PDF-SYNTHETIC-'+str(i)).encode()) for i in range(9)]
    for ref,status in [(refs[0],410),(refs[-1],200)]:
        assert c.post('/review/files/evidence',json=evidence(envelope_id=ref['envelope_id'],artifact_sha256=ref['manifest']['original']['sha256'])).status_code==status


@pytest.mark.parametrize('defect',['sha','page','confidence'])
def test_bad_extraction_never_creates_an_envelope(monkeypatch,defect):
    def worker(_args,*,input,**_kwargs):
        pages=[page_record(1,'SYNTHETIC original',None)];doc={'kind':'pdf','page_count':1,'pages':pages,'sha256':hashlib.sha256(input).hexdigest(),**summary(pages)}
        if defect=='sha':doc['sha256']='f'*64
        elif defect=='page':doc['page_count']=2
        else:pages[0]['confidence']={}
        return SimpleNamespace(returncode=0,stdout=json.dumps({'ok':True,'document':doc}).encode())
    monkeypatch.setattr('src.research_report_gateway.subprocess.run',worker);c,_=gateway()
    r=c.post('/review/files/import',json={'extension':'pdf','content_base64':base64.b64encode(b'%PDF-SYNTHETIC').decode(),'synthetic_only':True,'local_processing_allowed':True})
    assert r.status_code==422 and 'SYNTHETIC original' not in r.text
