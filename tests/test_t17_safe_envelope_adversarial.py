import copy
import pytest
from src.clinloop_engine.safe_clinical_text import extract_safe_clinical_text
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.long_document import plan_document

RAW=b'<p>A &amp; B</p>'
SOURCE=SourceIdentity('synthetic-institution','synthetic-source')

def test_safe_method_cannot_bypass_reparse_via_legacy_kind():
 extraction=extract_safe_clinical_text(RAW,'html');extraction['kind']='pdf';extraction.pop('safe_text')
 with pytest.raises(ValueError):SourceEnvelope.from_extraction(RAW,extraction,SOURCE,synthetic_only=True)


def test_plan_rejects_forged_mapping_even_if_content_addressed_envelope_is_rebuilt():
 extraction=extract_safe_clinical_text(RAW,'html')
 env=SourceEnvelope.from_extraction(RAW,extraction,SOURCE,synthetic_only=True)
 manifest=env.manifest();manifest['safe_text']['mapping'][0]['byte_start']=0
 forged=SourceEnvelope._make(manifest,dict(env._blobs))
 with pytest.raises(ValueError):plan_document(forged)
