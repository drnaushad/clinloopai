"""Independent T03 RED: extraction ambiguity may not become a filed report.

All values synthetic; no parser, network, database or clinical approval involved.
"""
import pytest
from src.clinloop_engine.document_reader import DocumentError, outside_report_resource


PARSED = {'title': 'Breast ultrasound', 'date': '2026-12-01',
          'conclusion': 'SYNTHETIC OCR says no follow-up.', 'pathology': False}


@pytest.mark.parametrize('flags', [
    {'requires_representation_review': True},
    {'extraction_complete': False},
    {'text_review_allowed': False},
    {'requires_representation_review': True, 'extraction_complete': True,
     'text_review_allowed': False},
])
@pytest.mark.parametrize('confirmed', [None, 'synthetic navigator'])
def test_discrepant_or_incomplete_extraction_cannot_be_filed_even_if_confirmed(flags, confirmed):
    extracted = {'method': 'ocr', 'confidence': 99.9, **flags}
    with pytest.raises(DocumentError):
        outside_report_resource('synthetic-patient', b'synthetic report', extracted,
                                dict(PARSED), confirmed_by=confirmed)


def test_legacy_manual_resource_contract_remains_compatible():
    result = outside_report_resource('synthetic-patient', b'synthetic report',
                                    {'method': 'pdf-text'}, dict(PARSED))
    assert result['conclusion'] == PARSED['conclusion']
    assert result['subject']['reference'] == 'Patient/synthetic-patient'


def test_explicit_complete_consistent_extraction_stays_compatible():
    result = outside_report_resource('synthetic-patient', b'synthetic report',
        {'method': 'pdf-text', 'requires_representation_review': False,
         'extraction_complete': True, 'text_review_allowed': True}, dict(PARSED))
    assert result['conclusion'] == PARSED['conclusion']
