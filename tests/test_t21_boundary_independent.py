"""Independent coordinator custody and no-data ASGI boundary counterexamples."""
import asyncio
from copy import deepcopy
import json
from unittest.mock import patch

import pytest

from tests.test_t21_independent import inputs
from scripts.prepare_clinical_study import prepare, score
from src.validation.reference_integrity import digest
from src.validation.clinical_study import create_silent_study_app


@pytest.mark.parametrize('mutation', ['review_prediction', 'review_truth', 'gate', 'validation', 'coordinator_flag'])
def test_rehashed_coordinator_tamper_cannot_bypass_reconstructed_boundaries(tmp_path, mutation):
    packet, manifest, arms, commitment, design = inputs()
    request = tmp_path / 'request.json'
    request.write_text(json.dumps({'packet': packet, 'manifest': manifest, 'design': design, 'release_pin': 'a' * 64}))
    study = tmp_path / 'study.json'
    value = prepare(request, study)
    if mutation == 'review_prediction': value['review_packets'][0]['predictions'] = arms['hybrid']
    elif mutation == 'review_truth': value['review_packets'][0]['reference'] = packet['cases'][0]['reference']
    elif mutation == 'gate': value['gate']['real_enrollment_authorized'] = True
    elif mutation == 'validation': value['design_validation']['external_sealing_verified'] = True
    else: value['coordinator_only'] = False
    # A plain self-hash cannot legitimize an inconsistent blind form or gate.
    value['sha256'] = digest({k: v for k, v in value.items() if k != 'sha256'})
    study.write_text(json.dumps(value))
    predictions = tmp_path / 'predictions.json'
    predictions.write_text(json.dumps({'arms': arms, 'commitment': commitment}))
    destination = tmp_path / 'metrics.json'
    with pytest.raises(ValueError): score(study, predictions, destination, reps=20)
    assert not destination.exists()


@pytest.mark.parametrize('path,method', [('/api/v1/worklist', 'GET'), ('/api/v1/outreach/send', 'POST'),
    ('/api/v2/sources/p/patients/p/job-run', 'POST'), ('/cds-services', 'OPTIONS'),
    ('/study/status', 'POST'), ('/study/status', 'HEAD'), ('/study/status?patient=p', 'GET')])
def test_raw_asgi_denies_patient_routes_without_host_threadpool_or_network(path, method):
    app = create_silent_study_app()
    clean_path, _, query = path.partition('?')
    scope = {'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
        'scheme': 'http', 'method': method, 'path': clean_path, 'raw_path': clean_path.encode(),
        'query_string': query.encode(), 'root_path': '', 'headers': [],
        'server': ('synthetic.invalid', 80), 'client': ('127.0.0.1', 123)}
    sent = []
    async def receive(): return {'type': 'http.request', 'body': b'SYNTHETIC_PRIVATE_MARKER', 'more_body': False}
    async def send(message): sent.append(message)
    with patch('socket.socket.connect', side_effect=AssertionError('Network forbidden')):
        asyncio.run(app(scope, receive, send))
    start = next(message for message in sent if message['type'] == 'http.response.start')
    assert start['status'] == 403
    assert dict(start['headers'])[b'cache-control'] == b'no-store'
    assert b'SYNTHETIC_PRIVATE_MARKER' not in b''.join(message.get('body', b'') for message in sent)
