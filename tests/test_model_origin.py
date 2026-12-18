from unittest.mock import patch
import pytest
from scripts import verify_model_origin as origin
from src.clinloop_engine import public_model_gateway as gateway


@pytest.mark.parametrize('issue', ['missing','duplicate','clinical','version','offline','valid'])
def test_origin_check(issue):
    with patch.object(gateway, 'installed_model_names', return_value=set(gateway.PUBLIC_MODELS)):
        data = gateway.models()
    if issue == 'missing':
        data['models'].pop()
    if issue == 'duplicate':
        data['models'].append(data['models'][0])
    if issue == 'clinical':
        data['validated_for_clinical_use'] = True
    if issue == 'version':
        data['prompt_version'] = 'legacy'
    if issue == 'offline':
        data['models'][0]['installed'] = False
    with patch.object(origin, 'fetch', side_effect=[gateway.health(),data]):
        if issue == 'valid':
            assert origin.verify(None)['models'] == 15
        else:
            with pytest.raises(ValueError):
                origin.verify(None)
