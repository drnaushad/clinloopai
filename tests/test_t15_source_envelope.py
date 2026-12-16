"""Independent T15 synthetic source-envelope acceptance, frozen before code.

These fixtures model extraction results; they do not claim actual OCR accuracy.
T03 actual parser/OCR integration is tested separately.
"""
import copy
import hashlib
import importlib

import pytest

from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.clinical_identity import PatientIdentity
from src.clinloop_engine.document_sources import page_record, summary

SOURCE = SourceIdentity('synthetic-institution', 'synthetic-upload')
ORIGINAL = b'%PDF-synthetic-original\x00\xff\n'
NATIVE = '  SYNTHETIC 좌측 유방\n가 e\u0301 🫁 8 mm.\r\n'
OCR = 'SYNTHETIC 우측 유방 8 cm.\n'


def extraction(texts=(NATIVE,), ocr=None):
    pages = [page_record(number, text, ocr if number == 1 else None) for number, text in enumerate(texts, 1)]
    return {'kind': 'pdf', 'pages': pages, 'page_count': len(pages),
            'sha256': hashlib.sha256(ORIGINAL).hexdigest(), **summary(pages)}


def make(data=None, content=ORIGINAL, source=SOURCE, **kwargs):
    cls = importlib.import_module('src.clinloop_engine.source_envelope').SourceEnvelope
    return cls.from_extraction(content, extraction() if data is None else data, source,
                               synthetic_only=kwargs.pop('synthetic_only', True), **kwargs)


def test_original_exact_bytes_hash_and_manifest_are_deterministic_immutable_snapshots():
    data = extraction(ocr=OCR)
    envelope = make(data)
    manifest = envelope.manifest()
    assert envelope.original_bytes() == ORIGINAL
    assert manifest['original']['sha256'] == hashlib.sha256(ORIGINAL).hexdigest()
    assert manifest['original']['byte_length'] == len(ORIGINAL)
    assert manifest['source'] == SOURCE.descriptor()
    assert manifest['patient'] is None
    assert manifest['synthetic_only'] is True
    assert envelope.id == make(data).id
    data['pages'][0]['representations'][0]['text'] = 'SYNTHETIC mutated caller'
    manifest['representations'].clear()
    assert len(envelope.manifest()['representations']) == 2
    assert envelope.id == make(extraction(ocr=OCR)).id


def test_unicode_evidence_span_belongs_to_exact_representation_and_page():
    envelope = make(extraction(ocr=OCR))
    manifest = envelope.manifest()
    native = next(r for r in manifest['representations'] if r['method'] == 'pdf-text')
    start = NATIVE.index('가'); end = NATIVE.index('8 mm') + 4
    got = envelope.evidence(native['id'], start, end)
    assert got['representation_id'] == native['id']
    assert got['original_sha256'] == hashlib.sha256(ORIGINAL).hexdigest()
    assert got['page'] == 1 and got['method'] == 'pdf-text'
    assert (got['start'], got['end'], got['quote']) == (start, end, NATIVE[start:end])
    assert envelope.read(native['blob_sha256']) == NATIVE.encode('utf-8')


def test_duplicate_text_storage_never_collapses_page_identity():
    envelope = make(extraction(('SYNTHETIC same', 'SYNTHETIC same')))
    a, b = envelope.manifest()['representations']
    assert a['blob_sha256'] == b['blob_sha256']
    assert a['id'] != b['id']
    assert (envelope.evidence(a['id'], 0, 9)['page'], envelope.evidence(b['id'], 0, 9)['page']) == (1, 2)


def test_byte_read_chunks_round_trip_original_and_unicode_without_truncation():
    envelope = make()
    manifest = envelope.manifest()
    for sha, expected in [(manifest['original']['sha256'], ORIGINAL),
                          (manifest['representations'][0]['blob_sha256'], NATIVE.encode())]:
        actual = b''.join(envelope.read(sha, offset=i, limit=3) for i in range(0, len(expected), 3))
        assert actual == expected
        assert envelope.read(sha, offset=len(expected), limit=3) == b''


@pytest.mark.parametrize('start,end', [(-1, 1), (0, 0), (3, 2), (0, 10000), (True, 2), (0, False), ('0', 2)])
def test_invalid_unicode_spans_refuse(start, end):
    envelope = make(); rep = envelope.manifest()['representations'][0]
    with pytest.raises(ValueError): envelope.evidence(rep['id'], start, end)


@pytest.mark.parametrize('offset,limit', [(-1, 2), (True, 2), (0, 0), (0, -1), (0, 65537), (0, True), ('0', 1)])
def test_invalid_or_oversized_chunk_requests_refuse(offset, limit):
    envelope = make()
    with pytest.raises(ValueError): envelope.read(envelope.manifest()['original']['sha256'], offset=offset, limit=limit)


def test_unknown_blob_and_representation_never_resolve_by_similarity():
    envelope = make()
    with pytest.raises(ValueError): envelope.read('a' * 64)
    with pytest.raises(ValueError): envelope.evidence('unknown-representation', 0, 1)


def test_translation_creates_new_version_keeps_original_and_exact_parent():
    envelope = make()
    rep = envelope.manifest()['representations'][0]
    translated = 'SYNTHETIC left breast 8 mm.'
    derived = envelope.derive(rep['id'], translated, method='translation', language='en')
    assert derived.id != envelope.id
    assert derived.original_bytes() == envelope.original_bytes() == ORIGINAL
    assert derived.manifest()['parent_envelope_id'] == envelope.id
    assert envelope.manifest()['parent_envelope_id'] is None
    added = [r for r in derived.manifest()['representations'] if r['id'] not in {q['id'] for q in envelope.manifest()['representations']}]
    assert len(added) == 1
    child = added[0]
    assert child['parent_ids'] == [rep['id']]
    assert child['method'] == 'translation' and child['language'] == 'en'
    assert derived.read(child['blob_sha256']) == translated.encode()
    assert derived.evidence(child['id'], 0, len(translated))['quote'] == translated
    assert envelope.read(rep['blob_sha256']) == NATIVE.encode()
    assert envelope.id == make().id


@pytest.mark.parametrize('method', ['normalization', 'translation'])
def test_derived_views_never_authorize_original_completeness_or_reconciliation(method):
    envelope = make(extraction(ocr=OCR))
    derived = envelope.derive(envelope.manifest()['representations'][0]['id'], 'SYNTHETIC derived', method=method, language='en')
    for obj in (envelope, derived):
        completeness = obj.manifest()['completeness']
        assert completeness['requires_representation_review'] is True
        assert completeness['source_document_complete'] == 'unknown'


@pytest.mark.parametrize('method,text', [('pdf-text', 'SYNTHETIC forged original'), ('translation', '\ud800'), ('translation', 'x' * 120001)])
def test_derivation_refuses_forged_original_invalid_unicode_or_oversize(method, text):
    envelope = make()
    with pytest.raises(ValueError): envelope.derive(envelope.manifest()['representations'][0]['id'], text, method=method, language='en')


def test_patient_remains_explicit_and_source_bound():
    patient = PatientIdentity(SOURCE, 'synthetic-patient')
    envelope = make(patient=patient)
    assert envelope.manifest()['patient'] is not None
    assert envelope.id != make().id
    other = PatientIdentity(SourceIdentity('other-hospital', 'synthetic-upload'), 'synthetic-patient')
    with pytest.raises(ValueError): make(patient=other)


@pytest.mark.parametrize('flag', [False, None, 1, 'true'])
def test_synthetic_only_boundary_requires_explicit_boolean_true(flag):
    with pytest.raises(ValueError): make(synthetic_only=flag)


@pytest.mark.parametrize('change', ['hash', 'count', 'order', 'text_mismatch', 'empty', 'too_many', 'oversized_original', 'unknown_source'])
def test_invalid_extraction_identity_or_limits_fail_closed_without_source_text(change):
    data = extraction(); content = ORIGINAL; source = SOURCE
    if change == 'hash': data['sha256'] = '0' * 64
    elif change == 'count': data['page_count'] = 2
    elif change == 'order': data['pages'][0]['number'] = 2
    elif change == 'text_mismatch': data['pages'][0]['native_text'] = 'SYNTHETIC contradictory caller metadata'
    elif change == 'empty': content = b''
    elif change == 'too_many':
        data['pages'] = [page_record(i, 'SYNTHETIC', None) for i in range(1, 22)]
        data['page_count'] = 21
    elif change == 'oversized_original': content = b'x' * (20 * 1024 * 1024 + 1)
    elif change == 'unknown_source': source = None
    with pytest.raises(ValueError) as caught: make(data, content, source)
    assert NATIVE not in str(caught.value) and OCR not in str(caught.value)
