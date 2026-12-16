"""Independent metadata-size/type counterexamples; OCR score is not accuracy."""
import pytest
from tests.test_t15_source_envelope import make, extraction, OCR


@pytest.mark.parametrize('confidence', [{}, [], True, -1, 101, float('nan'), float('inf')])
def test_ocr_confidence_must_be_bounded_finite_scalar_metadata(confidence):
    data = extraction(ocr=OCR)
    data['pages'][0]['confidence'] = confidence
    with pytest.raises(ValueError): make(data)


def test_native_extraction_cannot_claim_an_ocr_confidence():
    data = extraction(); data['pages'][0]['confidence'] = 99
    with pytest.raises(ValueError): make(data)
