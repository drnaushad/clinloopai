"""Independently frozen T20 counterexamples; synthetic, mocked transport only."""
import copy
import json
import os
from unittest import mock

import numpy as np
import pytest

from src.clinloop_engine import governance, imaging_ai, demo_reader, public_model_gateway
from src.clinloop_engine.clinical_ontology import OBLIGATION_RULES


@pytest.mark.parametrize('name', ['imaging_ai.py', 'research_second_reader.py', 'model_json.py'])
def test_enabled_decision_source_change_invalidates_rule_receipt(name):
    rule = next(r for r in OBLIGATION_RULES if r.rule_id == 'R047')
    with mock.patch.dict(os.environ, {'CLINLOOP_PROFILE': 'research', 'CLINLOOP_IMAGING_MODELS': 'vlm'}):
        before = governance.rule_fingerprint(rule)
        original = governance._cached
        def changed(kind, path, load):
            return 'synthetic-changed-decision-source' if path.endswith('/' + name) else original(kind, path, load)
        with mock.patch.object(governance, '_cached', side_effect=changed):
            assert governance.rule_fingerprint(rule) != before


@pytest.mark.parametrize('key,first,second', [
    ('CLINLOOP_PROFILE', 'core', 'research'),
    ('CLINLOOP_VLM_MODEL', 'synthetic-model-a', 'synthetic-model-b'),
    ('CLINLOOP_SECOND_READER_MODEL', 'synthetic-reader-a', 'synthetic-reader-b'),
])
def test_enabled_configuration_change_invalidates_rule_receipt(key, first, second):
    rule = next(r for r in OBLIGATION_RULES if r.rule_id == 'R047')
    with mock.patch.dict(os.environ, {'CLINLOOP_PROFILE': 'research', 'CLINLOOP_IMAGING_MODELS': 'vlm', key: first}):
        before = governance.rule_fingerprint(rule)
        with mock.patch.dict(os.environ, {key: second}):
            assert governance.rule_fingerprint(rule) != before


def test_equal_size_restored_timestamp_edit_cannot_reuse_review_hash(tmp_path):
    path = tmp_path / 'synthetic-decision.py'
    path.write_bytes(b'FIRST=1\n')
    before = governance._cached('sha256', str(path), governance._sha256_file)
    stamp = path.stat()
    path.write_bytes(b'OTHER=2\n')
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    assert governance._cached('sha256', str(path), governance._sha256_file) != before


def vlm(api='ollama'):
    with mock.patch.dict(os.environ, {'CLINLOOP_VLM_URL': 'http://127.0.0.1:11434',
                                     'CLINLOOP_VLM_MODEL': 'synthetic-vlm', 'CLINLOOP_VLM_API': api}):
        return imaging_ai.VisionLanguageModel()


def response(payload):
    return mock.Mock(status_code=200, json=mock.Mock(return_value=payload))


@pytest.mark.parametrize('payload', [
    {'message': {'content': '{"findings":[]}'}},
    {'model': 'synthetic-vlm', 'done': False, 'message': {'content': '{"findings":[]}'}},
    {'model': 'synthetic-vlm', 'done': True, 'done_reason': 'length', 'message': {'content': '{"findings":[]}'}},
    {'model': 'wrong-synthetic-model', 'done': True, 'done_reason': 'stop', 'message': {'content': '{"findings":[]}'}},
])
def test_ollama_missing_incomplete_or_wrong_model_is_unavailable(payload):
    with mock.patch('requests.post', return_value=response(payload)):
        with pytest.raises(imaging_ai.ImagingError):
            vlm()._call('synthetic prompt', 'synthetic-png')


@pytest.mark.parametrize('model,finish', [('synthetic-vlm', 'length'), ('wrong-synthetic-model', 'stop'), ('synthetic-vlm', None)])
def test_openai_incomplete_or_wrong_model_is_unavailable(model, finish):
    payload = {'model': model, 'choices': [{'finish_reason': finish, 'message': {'content': '{"findings":[]}'}}]}
    with mock.patch('requests.post', return_value=response(payload)):
        with pytest.raises(imaging_ai.ImagingError):
            vlm('openai')._call('synthetic prompt', 'synthetic-png')


@pytest.mark.parametrize('api', ['ollama', 'openai'])
def test_vlm_transport_forbids_redirect_following(api):
    payload = {'model': 'synthetic-vlm', 'done': True, 'done_reason': 'stop',
               'message': {'content': '{"findings":[]}'},
               'choices': [{'finish_reason': 'stop', 'message': {'content': '{"findings":[]}'}}]}
    with mock.patch('requests.post', return_value=response(payload)) as post:
        vlm(api)._call('synthetic prompt', 'synthetic-png')
    assert post.call_args.kwargs.get('allow_redirects') is False


def test_vendor_transport_forbids_redirect_following():
    model = imaging_ai.HTTPImagingModel({'name': 'synthetic', 'url': 'http://127.0.0.1:1'})
    with mock.patch('requests.post', return_value=response({'findings': []})) as post:
        model.predict(None, None, b'synthetic-dicom')
    assert post.call_args.kwargs.get('allow_redirects') is False


def test_vlm_prompt_does_not_convert_uncertainty_into_negative():
    assert 'If unsure, say present false' not in vlm().prompt({'modality': 'DX'})


@pytest.mark.parametrize('answer', ['{"description":"incomplete"}', '{"findings":"invalid"}',
                                    '{"findings":[42]}', '{"findings":[],"findings":[]}'])
def test_malformed_vlm_findings_are_unavailable(answer):
    model = vlm()
    with mock.patch.object(model, '_call', return_value=answer), \
         mock.patch.object(imaging_ai, 'dicom_summary', return_value={'regions': ['chest'], 'modality': 'DX'}), \
         mock.patch.object(imaging_ai, 'preview_png', return_value='data:image/png;base64,synthetic'):
        with pytest.raises(imaging_ai.ImagingError):
            model.predict(None, np.zeros((2, 2)), b'synthetic')


@pytest.mark.parametrize('mutation', ['missing_metadata', 'fabricated_quote', 'negated_quote'])
def test_saved_reading_is_reverified_before_public_display(mutation):
    cat = copy.deepcopy(demo_reader.catalog())
    c = cat['cases'][0]
    c['text'] = 'No biopsy is recommended.'
    c['saved_reading']['items'] = [{'category': 'biopsy_or_workup', 'quote': 'No biopsy is recommended.', 'reason': 'synthetic'}]
    if mutation == 'missing_metadata':
        cat['model'] = {}
    elif mutation == 'fabricated_quote':
        c['saved_reading']['items'][0]['quote'] = 'Fabricated synthetic biopsy request.'
    with mock.patch.object(demo_reader, '_catalog', cat), mock.patch.object(demo_reader, 'rules_for', return_value=[]):
        out = public_model_gateway.report(c['id'])['model_reading']
    assert out.get('available') is False
    assert out.get('items') == []
