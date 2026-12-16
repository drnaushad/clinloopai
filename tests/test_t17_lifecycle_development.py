from copy import deepcopy
import pytest
from src.clinloop_engine.source_lifecycle import classify_transition

@pytest.mark.parametrize('status',['cancelled','entered-in-error','not-done'])
def test_negative_never_completes(status):
    old={'resourceType':'Procedure','id':'p','status':'completed','meta':{'versionId':'a'}}
    new={**old,'status':status,'meta':{'versionId':'b'}}
    result=classify_transition(old,new)
    assert result.invalidates_prior and result.allows_completion is False

def test_missing_versions_conflict_not_replacement():
    old={'resourceType':'DiagnosticReport','id':'x','conclusion':'A'}
    assert classify_transition(old,{**old,'conclusion':'B'}).state=='conflict'
    assert classify_transition(old,deepcopy(old)).state=='duplicate'

def test_opaque_versions_never_ordered():
    old={'resourceType':'DiagnosticReport','id':'x','meta':{'versionId':'999'}}
    result=classify_transition(old,{**old,'meta':{'versionId':'1000'}})
    assert result.state=='unknown' and result.invalidates_prior
