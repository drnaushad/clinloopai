"""Independent synthetic printed-pagination gap acceptance, frozen before repair.

Printed labels can establish a contradiction or gap, never prove the uploaded
source contains every page of the real-world report. Clinical scores aren't pages.
"""
from unittest.mock import patch

import pytest

from tests.test_t03_document_preservation import extract, page


@pytest.mark.parametrize('which', ['legacy', 'research'])
@pytest.mark.parametrize('labels', [('Page 1 of 3', 'Page 3 of 3'), ('PAGE 1 / 3', 'PAGE 3 / 3')])
def test_explicit_printed_missing_page_blocks_complete_source(which, labels):
    result, _ = extract(which, [page('SYNTHETIC\n' + label) for label in labels])
    assert result['extraction_complete'] is True
    assert result['source_document_complete'] == 'incomplete'
    assert result['requires_representation_review'] is True
    assert result['text_review_allowed'] is False
    assert result['page_accounting']['missing_pages'] == [2]
    if which == 'research': assert result['model_input_within_limit'] is False


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_consistent_printed_sequence_does_not_prove_original_report_complete(which):
    result, _ = extract(which, [page('SYNTHETIC Page 1 of 2'), page('SYNTHETIC Page 2 of 2')])
    assert result['extraction_complete'] is True
    assert result['source_document_complete'] == 'unknown'
    assert result['page_accounting']['missing_pages'] == []
    assert result['page_accounting']['conflicting_labels'] is False
    assert result['requires_representation_review'] is False


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_clinical_fraction_not_interpreted_as_pagination(which):
    result, _ = extract(which, [page('SYNTHETIC BI-RADS 3 of 6; pain 1/10; 3 of 6 cores positive.')])
    assert result['source_document_complete'] == 'unknown'
    assert result['page_accounting']['missing_pages'] == []
    assert result['page_accounting']['conflicting_labels'] is False
    assert result['requires_representation_review'] is False


@pytest.mark.parametrize('which', ['legacy', 'research'])
def test_native_and_ocr_printed_page_identity_disagreement_is_explicit(which):
    result, _ = extract(which, [page('SYNTHETIC Page 1 of 2', True)], [('SYNTHETIC Page 2 of 2', 99)])
    assert result['extraction_complete'] is True
    assert result['source_document_complete'] == 'incomplete'
    assert result['page_accounting']['conflicting_labels'] is True
    assert result['requires_representation_review'] is True
    assert result['text_review_allowed'] is False


@pytest.mark.parametrize('flag', [
    {'requires_representation_review': True},
    {'extraction_complete': False},
    {'text_review_allowed': False},
    {'source_document_complete': 'incomplete'},
])
def test_file_clinical_note_cannot_forward_incomplete_or_conflicting_source(flag):
    pytest.importorskip('fastapi')
    from src.clinloop_engine import imaging_api
    from src.clinloop_engine import document_reader
    req = imaging_api.ClinicalNote(patient_id='synthetic', content_base64='JVBERi1zeW50aGV0aWM=', filename='report.pdf')
    extracted = {'text': 'SYNTHETIC No follow-up required.', 'method': 'ocr', 'confidence': 99, **flag}
    with patch.object(document_reader, 'extract_text', return_value=extracted):
        with pytest.raises(imaging_api.HTTPException) as caught:
            imaging_api._note_text(req)
    assert caught.value.status_code == 422
