"""Independent synthetic T03 acceptance: extraction fidelity, never clinical truth.

Frozen before implementation. Mock extractors deliberately disagree; actual parser
checks are separate and skip explicitly when optional tools are unavailable.
"""
import hashlib
import importlib.util
import io
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from src.clinloop_engine import document_reader as legacy
from src import research_file_import as research


REFERENCES = (
    ('omission', 'SYNTHETIC\nLeft breast 8 mm mass. Biopsy recommended.\n', 'SYNTHETIC\n'),
    ('laterality', 'SYNTHETIC left breast mass.', 'SYNTHETIC right breast mass.'),
    ('units', 'SYNTHETIC lesion 8 mm.', 'SYNTHETIC lesion 8 cm.'),
    ('negation', 'SYNTHETIC No pneumothorax.', 'SYNTHETIC pneumothorax.'),
    ('unicode', '  SYNTHETIC 좌측 유방 종괴 8 mm.\n가 e\u0301 🫁\r\n', 'SYNTHETIC 우측 유방 종괴 8 mm.\n가 é 🫁\n'),
)


def page(text, images=False):
    result = Mock(width=200, height=200, images=[{}] if images else [])
    result.extract_text.return_value = text
    return result


def context(pages):
    result = Mock()
    result.__enter__ = Mock(return_value=SimpleNamespace(pages=pages))
    result.__exit__ = Mock(return_value=False)
    return result


def extract(which, pages, ocr=None):
    """Fake only parser/OCR boundaries; execute real legacy/research orchestration."""
    fake = SimpleNamespace(open=Mock(return_value=context(pages)))
    with patch.dict(sys.modules, {'pdfplumber': fake}), \
         patch.object(legacy, 'ocr_available', return_value=True), \
         patch.object(legacy, '_ocr_image', side_effect=ocr) as old_ocr, \
         patch.object(research, '_ocr', side_effect=ocr) as new_ocr:
        result = (legacy.extract_text(b'%PDF-synthetic', 'report.pdf') if which == 'legacy'
                  else research.import_document(b'%PDF-synthetic', 'report.pdf', 'kor+eng'))
    return result, old_ocr if which == 'legacy' else new_ocr


def records(which, output):
    return output['page_records'] if which == 'legacy' else output['pages']


@pytest.mark.parametrize('which', ['legacy', 'research'])
@pytest.mark.parametrize('name,native,ocr', REFERENCES, ids=[r[0] for r in REFERENCES])
def test_omitted_or_contradictory_evidence_is_separate_exact_and_blocked(which, name, native, ocr):
    result, worker = extract(which, [page(native, True)], [(ocr, 97)])
    record = records(which, result)[0]
    assert record['native_text'] == native
    assert record['ocr_text'] == ocr
    assert record['representations'] == [{'method': 'pdf-text', 'text': native}, {'method': 'ocr', 'text': ocr}]
    assert record['reconciliation'] == 'discrepant'
    assert record['completeness'] == 'complete'  # extraction succeeded, semantic agreement did not
    assert record['text'] == result['text']
    assert native in result['text'] or ocr in result['text']  # compatibility projection, never authoritative
    assert result['requires_representation_review'] is True
    assert worker.call_count == 1
    if which == 'research':
        assert result['text_review_allowed'] is False
        assert result['model_input_within_limit'] is False


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_original_unicode_whitespace_never_normalized_in_native_only_representation(which):
    native = '  SYNTHETIC 좌측 유방\r\n가 e\u0301 🫁  \n'
    result, worker = extract(which, [page(native)])
    record = records(which, result)[0]
    assert record['native_text'] == record['text'] == native
    assert record['ocr_text'] is None
    assert record['representations'] == [{'method': 'pdf-text', 'text': native}]
    assert record['reconciliation'] == 'single'
    assert record['completeness'] == 'complete'
    assert result['text'] == native
    worker.assert_not_called()


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_equal_views_retained_separately_without_duplicate_compatibility_truth(which):
    native = 'SYNTHETIC left lesion 8 mm.\n'
    result, _ = extract(which, [page(native, True)], [(native, 90)])
    record = records(which, result)[0]
    assert record['native_text'] == record['ocr_text'] == native
    assert len(record['representations']) == 2
    assert record['reconciliation'] == 'consistent'
    assert result['text'] == native
    assert result['requires_representation_review'] is False


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_every_native_and_scanned_page_has_stable_order_and_separate_views(which):
    result, _ = extract(which, [page('SYNTHETIC first\n'), page('', True)], [('SYNTHETIC 둘째\n', 80)])
    items = records(which, result)
    assert [item['number'] for item in items] == [1, 2]
    assert items[0]['native_text'] == 'SYNTHETIC first\n'
    assert items[1]['native_text'] == ''
    assert items[1]['ocr_text'] == 'SYNTHETIC 둘째\n'
    assert items[1]['reconciliation'] == 'single'
    assert result['pages' if which == 'legacy' else 'page_count'] == 2


@pytest.mark.parametrize('which', ['legacy', 'research'])
@pytest.mark.parametrize('failure', ['empty_ocr', 'ocr_exception', 'native_exception', 'missing_page', 'over_pages', 'over_native', 'over_ocr', 'dual_budget'])
def test_partial_failed_or_oversized_input_refuses_instead_of_returning_complete(which, failure):
    pages = [page('SYNTHETIC previous complete page'), page('SYNTHETIC native', True)]
    ocr = [('SYNTHETIC OCR', 90)]
    if failure == 'empty_ocr': ocr = [('', None)]
    elif failure == 'ocr_exception': ocr = [RuntimeError('SYNTHETIC_SECRET')]
    elif failure == 'native_exception': pages[1].extract_text.side_effect = RuntimeError('SYNTHETIC_SECRET')
    elif failure == 'missing_page': pages[1] = None
    elif failure == 'over_pages': pages = [page('SYNTHETIC')] * 21
    elif failure == 'over_native': pages = [page('N' * 120001, True)]
    elif failure == 'over_ocr': ocr = [('O' * 120001, 90)]
    elif failure == 'dual_budget': pages = [page('N' * 60001, True)]; ocr = [('O' * 60001, 90)]
    error = legacy.DocumentError if which == 'legacy' else research.ImportFailure
    with pytest.raises(error) as caught:
        extract(which, pages, ocr)
    assert 'SYNTHETIC_SECRET' not in str(caught.value)


def tiny_pdf():
    """Actual two-page native-text PDF, constructed without an optional writer."""
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Count 2 /Kids [4 0 R 6 0 R] >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for label in ('SYNTHETIC FIRST 8 mm', 'SYNTHETIC SECOND 12 mm'):
        stream = ('BT /F1 12 Tf 20 100 Td (' + label + ') Tj ET').encode()
        stream_id = len(objects) + 2
        objects += [f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 3 0 R >> >> /Contents {stream_id} 0 R >>'.encode(),
                    f'<< /Length {len(stream)} >>\nstream\n'.encode() + stream + b'\nendstream']
    data = bytearray(b'%PDF-1.4\n'); offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data)); data.extend(f'{index} 0 obj\n'.encode() + obj + b'\nendobj\n')
    start = len(data); data.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]: data.extend(f'{offset:010d} 00000 n \n'.encode())
    data.extend(f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF'.encode())
    return bytes(data)


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_actual_generated_native_pdf_separate_from_mock_extraction(which):
    pytest.importorskip('pdfplumber')
    content = tiny_pdf()
    result = legacy.extract_text(content, 'synthetic.pdf') if which == 'legacy' else research.import_document(content, 'synthetic.pdf')
    items = records(which, result)
    assert len(items) == 2
    assert [item['native_text'] for item in items] == ['SYNTHETIC FIRST 8 mm', 'SYNTHETIC SECOND 12 mm']
    assert all(item['ocr_text'] is None for item in items)
    if which == 'research': assert result['sha256'] == hashlib.sha256(content).hexdigest()
