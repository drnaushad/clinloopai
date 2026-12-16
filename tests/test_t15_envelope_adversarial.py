"""Independent malformed-extraction and immutable-envelope counterexamples."""
import copy
import pytest

from tests.test_t15_source_envelope import make, extraction


@pytest.mark.parametrize('field,value', [('kind', []), ('kind', {}), ('pages', [None]), ('pages', [42]), ('page_count', True)])
def test_malformed_top_level_metadata_has_generic_refusal(field, value):
    data = extraction(); data[field] = value
    with pytest.raises(ValueError): make(data)


@pytest.mark.parametrize('field,value', [('method', []), ('method', {}), ('representations', None), ('representations', []), ('native_text', '\ud800'), ('ocr_text', []), ('number', True)])
def test_malformed_representation_metadata_has_generic_refusal(field, value):
    data = extraction(); data['pages'][0][field] = value
    with pytest.raises(ValueError): make(data)


@pytest.mark.parametrize('method', [[], {}, None, True])
def test_malformed_derivative_method_has_generic_refusal(method):
    source = make(); rep = source.manifest()['representations'][0]['id']
    with pytest.raises(ValueError): source.derive(rep, 'SYNTHETIC derived', method=method, language='en')


def test_frozen_object_fields_cannot_be_reassigned():
    source = make(); original = source.original_bytes(); version = source.id
    with pytest.raises((AttributeError, TypeError)): source._manifest = '{}'
    with pytest.raises((AttributeError, TypeError)): source._blobs = ()
    assert source.original_bytes() == original and source.id == version
