"""Synthetic derived-version replay; no model or translation quality claims."""
import json
import pytest
from tests.test_t15_source_envelope import make


def test_each_prior_canonical_manifest_is_reconstructable_without_overwriting():
    a=make();rep=a.manifest()['representations'][0]['id']
    b=a.derive(rep,'SYNTHETIC translation',method='translation',language='en')
    c=b.derive(rep,'SYNTHETIC normalized',method='normalization',language='ko')
    assert json.loads(c.read(a.id))==a.manifest()
    assert json.loads(c.read(b.id))==b.manifest()
    assert c.manifest()['ancestor_envelope_ids']==[a.id,b.id]
    assert a.manifest()['ancestor_envelope_ids']==[]


def test_derived_version_chain_is_bounded_without_silent_pruning():
    a=make();rep=a.manifest()['representations'][0]['id']
    for i in range(20):a=a.derive(rep,'SYNTHETIC '+str(i),method='translation',language='en')
    before=a.id
    with pytest.raises(ValueError):a.derive(rep,'SYNTHETIC over',method='translation',language='en')
    assert a.id==before
