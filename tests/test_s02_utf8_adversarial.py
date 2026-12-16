"""Independent UTF-8/T16 trust-boundary attacks; synthetic only."""
import pytest
from test_s02_text_roundtrip import make
from src.clinloop_engine.source_envelope import SourceEnvelope,canonical,sha
from src.clinloop_engine.long_document import plan_document


def forged(env,change):
    manifest=env.manifest();blobs=dict(env._blobs);change(manifest,blobs)
    for rep in manifest['representations']:
        rep['id']=sha(canonical([manifest['source'],manifest['patient'],manifest['original']['sha256'],{k:v for k,v in rep.items() if k!='id'}]).encode())
    return SourceEnvelope._make(manifest,blobs)


def test_native_utf8_representation_cannot_differ_from_original_even_with_valid_hashes():
    env,rev=make('Recommend MRI.')
    def alter(m,b):
        raw=b'Recommend CT. ';assert len(raw)==len(env.original_bytes())
        b[sha(raw)]=raw;m['original']['sha256']=sha(raw)
    with pytest.raises(ValueError):plan_document(forged(env,alter),rev)


def test_utf8_method_cannot_be_relabelled_as_pdf_format():
    env,rev=make('Recommend MRI.')
    with pytest.raises(ValueError):plan_document(forged(env,lambda m,b:m.update(format='pdf')),rev)


def test_text_format_cannot_use_pdf_method():
    env,rev=make('Recommend MRI.')
    def alter(m,b):m['representations'][0]['method']='pdf-text'
    with pytest.raises(ValueError):plan_document(forged(env,alter),rev)


def test_text_format_cannot_have_two_native_representations():
    env,rev=make('Recommend MRI.')
    def alter(m,b):
        rep=dict(m['representations'][0]);rep['language']='en';m['representations'].append(rep)
    with pytest.raises(ValueError):plan_document(forged(env,alter),rev)
