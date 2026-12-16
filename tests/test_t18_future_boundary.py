from test_t18_independent_policy import env,apply,grant,NOW

def test_scheduled_deny_bounds_decision_validity_without_revision_change(env):
    e=env;apply(e,grant(e),grant(e,'future-deny',effect='deny',start=NOW+10,end=NOW+30))
    principal=e['principal']();decision=e['policy'].decide(principal,e['patient'],'read')
    assert decision.allowed and decision.valid_until<=NOW+10
    e['clock'].now=NOW+10
    assert not e['policy'].revalidate(decision,principal,e['patient'],'read')
