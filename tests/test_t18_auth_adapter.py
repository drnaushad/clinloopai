from test_t18_identity import identity,sign
from src.clinloop_engine import auth
import pytest

def test_explicit_principal_authentication_never_uses_legacy_role(identity):
    key,config,verifier=identity
    p=auth.authenticate_principal(sign(key,roles=['admin']),verifier)
    assert p.config_digest==config.id and not isinstance(p,auth.User)

@pytest.mark.parametrize('verifier',[None,{'roles':['admin']},lambda token:auth.User('forged','admin')])
def test_no_caller_supplied_verifier_or_role_fallback(verifier):
    with pytest.raises(ValueError):auth.authenticate_principal('synthetic-invalid',verifier)
