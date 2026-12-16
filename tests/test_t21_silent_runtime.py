"""Synthetic T21 study harness; actual ASGI denials, no patient data/backend."""
from unittest.mock import patch
from fastapi.testclient import TestClient
import pytest

def test_actual_silent_harness_has_no_clinical_model_or_data_channels():
    from src.validation.clinical_study import create_silent_study_app
    paths=['/api/v1/worklist','/api/v1/patients/p/graph','/api/v1/export','/api/v1/fhir/sync',
        '/cds-services','/api/v1/outreach/send','/api/v1/loops/x/close','/api/v1/agent/evidence-synthesis',
        '/api/v1/local-llm/generate','/api/v2/sources/'+'a'*64+'/patients/p/summary',
        '/api/v2/sources/'+'a'*64+'/patients/p/job-run','/api/v2/sources/'+'a'*64+'/patients/p/export']
    with patch('requests.sessions.Session.request',side_effect=AssertionError('Network forbidden')):
        with TestClient(create_silent_study_app()) as c:
            for path in paths:
                for method in ['GET','POST','PUT','DELETE']:
                    r=c.request(method,path,content=b'SYNTHETIC_PRIVATE_VALUE')
                    assert r.status_code>=400 and 'SYNTHETIC_PRIVATE_VALUE' not in r.text
                    assert r.headers['cache-control']=='no-store'
            status=c.get('/study/status').json()
            assert status['real_enrollment_authorized'] is False
            assert status['clinical_metrics_authorized'] is False
            assert status['patient_channels_enabled'] is False
            assert status['emergency_access_enabled'] is False


def test_negative_annotations_require_complete_source_and_no_extra_label_fields():
    from tests.test_t21_independent import inputs
    from src.validation.clinical_study import annotation_record
    p,*_=inputs();c=next(c for c in p['cases'] if c['id']=='case_incomplete')
    labels={**c['reference'],'instances':[]}
    with pytest.raises(ValueError):annotation_record(p,c['id'],c['annotations'][0]['reviewer_id'],labels,{})
