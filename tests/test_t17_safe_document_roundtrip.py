"""Integration contracts frozen before additive T15/T16/gateway wiring."""
import base64,copy
import pytest
from src.clinloop_engine.safe_clinical_text import extract_safe_clinical_text
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.long_document import plan_document
from src.research_file_import import import_document
from tests.test_t15_gateway_provenance import gateway,evidence

SOURCE=SourceIdentity('synthetic-institution','synthetic-t17')

@pytest.mark.parametrize('kind,raw',[('html','<p>결절 &amp; e\u0301</p>'.encode()),('rtf',br'{\rtf1\ansi Review \u44208?\u51208?}')])
def test_original_envelope_evidence_and_plan_mapping_roundtrip(kind,raw):
 extraction=import_document(raw,'synthetic.'+kind)
 envelope=SourceEnvelope.from_extraction(raw,extraction,SOURCE,synthetic_only=True)
 m=envelope.manifest();assert envelope.original_bytes()==raw
 assert m['safe_text']==extraction['safe_text']
 rep=m['representations'][0]
 assert rep['extractor_profile']==extraction['safe_text']['profile']
 ev=envelope.evidence(rep['id'],0,2)
 assert ev['original_byte_spans']==extraction['safe_text']['mapping'][:2]
 plan=plan_document(envelope,budget_bytes=8).to_dict()
 assert ''.join(c['text'] for c in plan['chunks'])==extraction['text']
 assert [row for c in plan['chunks'] for s in c['source_spans'] for row in s['original_byte_spans']]==extraction['safe_text']['mapping']
 m['safe_text']['mapping'].clear();assert envelope.manifest()['safe_text']['mapping']
 forged=copy.deepcopy(extraction);forged['safe_text']['mapping'][0]['byte_end']=len(raw)+1
 with pytest.raises(ValueError):SourceEnvelope.from_extraction(raw,forged,SOURCE,synthetic_only=True)

@pytest.mark.parametrize('raw,kind',[(b'<p>A<script>hidden</script></p>','html'),(br'{\rtf1\ansi\v hidden}','rtf')])
def test_refused_documents_preserve_original_and_block_plan(raw,kind):
 extraction=import_document(raw,'synthetic.'+kind)
 env=SourceEnvelope.from_extraction(raw,extraction,SOURCE,synthetic_only=True)
 assert env.original_bytes()==raw and not env.manifest()['representations']
 assert env.manifest()['safe_text']['status']!='complete'
 with pytest.raises(ValueError):plan_document(env)

@pytest.mark.parametrize('kind,raw',[('html',b'<p>Exact &amp; source.</p>'),('rtf',br'{\rtf1\ansi Exact source.}'),('html',b'<script>hidden</script>')])
def test_real_worker_gateway_roundtrip_and_no_provider(kind,raw):
 client,transport=gateway()
 response=client.post('/review/files/import',json={'extension':kind,'content_base64':base64.b64encode(raw).decode(),'synthetic_only':True,'local_processing_allowed':True})
 assert response.status_code==200,response.text
 result=response.json();ref=result['source_envelope']
 restored=client.post('/review/files/evidence',json=evidence(envelope_id=ref['envelope_id'],artifact_sha256=ref['manifest']['original']['sha256']))
 assert restored.status_code==200 and base64.b64decode(restored.json()['content_base64'])==raw
 planned=client.post('/review/files/plan',json={'envelope_id':ref['envelope_id'],'synthetic_only':True,'local_processing_allowed':True})
 assert planned.status_code==(200 if result['text_review_allowed'] else 422)
 transport.post.assert_not_called()


def test_oversized_mapping_response_is_refused_without_expanding_wire_limit():
 client,transport=gateway();raw=b'<p>'+b'A'*8000+b'</p>'
 response=client.post('/review/files/import',json={'extension':'html','content_base64':base64.b64encode(raw).decode(),'synthetic_only':True,'local_processing_allowed':True})
 assert response.status_code==422
 transport.post.assert_not_called()
