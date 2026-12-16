"""Known incomplete T05 revision never becomes clean long-document processing."""
import importlib.util
from pathlib import Path
import pytest
from src.clinloop_engine.clinical_identity import DocumentRevision
spec=importlib.util.spec_from_file_location('t16_status_helpers',Path(__file__).with_name('test_t16_independent_long_document.py'))
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)


def test_known_incomplete_revision_refuses_even_with_exact_envelope_text():
    env,rev=helpers.make('SYNTHETIC left breast mass A 11 mm.')
    incomplete=DocumentRevision(rev.document,rev.version,rev.original_text,'incomplete')
    with pytest.raises(ValueError):helpers.api().plan_document(env,incomplete)
    with pytest.raises(ValueError):helpers.api().process_document(env,incomplete)
