"""Supplement to frozen independent reference, not replacement of its result.

The original exact-text oracle omitted a terminal block separator. The frozen
implementation-author contract explicitly included every block close separator.
Root adjudicated that the terminal mapped structural newline is permissible:
no clinical characters disappear and no source assertion is introduced. The
original 13-pass/1-fail result and original test/reference hashes are retained.
"""
import importlib


def test_terminal_block_separator_is_exactly_one_mapped_structural_newline():
    raw = b'<p>No mass.</p><p>A &amp; B &#xACB0;&#xC808;.</p>'
    api = importlib.import_module('src.clinloop_engine.safe_clinical_text')
    result = api.extract_safe_clinical_text(raw, 'html')
    # Explicitly accepted deviation from the original frozen oracle. Interior
    # whitespace and all clinical characters remain strictly hand specified.
    assert result['text'] == 'No mass.\nA & B 결절.\n'
    assert result['extraction_complete'] is True
    final = result['safe_text']['mapping'][-1]
    assert final == {'start': len(result['text']) - 1, 'end': len(result['text']),
                     'byte_start': len(raw) - 4, 'byte_end': len(raw), 'kind': 'structural'}
    assert raw[final['byte_start']:final['byte_end']] == b'</p>'
    api.validate_safe_extraction(raw, result)
