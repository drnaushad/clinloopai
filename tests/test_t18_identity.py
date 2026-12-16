from datetime import datetime,timezone
import pytest,jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from src.clinloop_engine.principal_auth import IdentityConfig,IdentityVerifier,Subject

NOW=1800000000
@pytest.fixture
def identity():
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    config=IdentityConfig('https://synthetic.example/issuer','clinloop-research','hospital-a',(('key-a',public),))
    return key,config,IdentityVerifier(config,clock=lambda:NOW)
def sign(key,**overrides):
    claims={'iss':'https://synthetic.example/issuer','sub':'alice','aud':'clinloop-research','iat':NOW,'nbf':NOW,'exp':NOW+300,'jti':'session-a',**overrides}
    return jwt.encode(claims,key,algorithm='RS256',headers={'typ':'at+jwt','kid':'key-a'})
def test_exact_identity_ignores_role_and_team_claims(identity):
    key,config,verifier=identity
    principal=verifier.authenticate(sign(key,roles=['admin'],team='all',institution='hospital-b'))
    assert principal.subject==Subject(config.issuer,'alice') and principal.institution=='hospital-a'
    assert not hasattr(principal,'role') and not hasattr(principal,'team')
@pytest.mark.parametrize('claims',[{'exp':NOW},{'iat':NOW+1},{'nbf':NOW+1},{'exp':True},{'iat':True},{'exp':NOW+3601},{'iss':'https://wrong.example'},{'aud':'other'},{'sub':''},{'jti':''}])
def test_invalid_claims_refused(identity,claims):
    key,_,verifier=identity
    with pytest.raises(ValueError):verifier.authenticate(sign(key,**claims))
def test_wrong_signing_key_refused(identity):
    _,_,verifier=identity;foreign=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    with pytest.raises(ValueError):verifier.authenticate(sign(foreign))
