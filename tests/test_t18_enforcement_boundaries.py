from test_t18_independent_policy import env,apply,grant
from src.clinloop_engine.authorization import PolicyError
import pytest

@pytest.mark.parametrize('value',[lambda:iter([1]),lambda:(x for x in ['secret']),lambda:float('nan')])
def test_lazy_or_nonfinite_callback_output_is_refused(env,value):
    e=env;apply(e,grant(e))
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',value)
    assert e['policy'].verify_integrity()

def test_callback_cannot_change_policy_then_return_stale_result(env):
    e=env;apply(e,grant(e,who='manager2'));revision=e['policy'].revision
    def change_then_return():
        apply(e,{'op':'revoke','kind':'grant','id':'allow'},actor='manager')
        return {'patient_content':'synthetic only'}
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal']('manager2'),e['patient'],'read',change_then_return)
    assert e['policy'].revision==revision
    assert e['policy'].verify_integrity()

def test_expiry_during_callback_rejects_output(env):
    e=env;apply(e,grant(e,end=1900000001));principal=e['principal']()
    def slow():e['clock'].now=1900000001;return {'synthetic':'data'}
    with pytest.raises(PolicyError):e['policy'].enforce(principal,e['patient'],'read',slow)
    assert e['policy'].verify_integrity()

def test_mutated_principal_during_callback_rejects_output(env):
    e=env;apply(e,grant(e));principal=e['principal']()
    def mutate():object.__setattr__(principal,'session','forged');return {'synthetic':'data'}
    with pytest.raises(PolicyError):e['policy'].enforce(principal,e['patient'],'read',mutate)
    assert e['policy'].verify_integrity()
