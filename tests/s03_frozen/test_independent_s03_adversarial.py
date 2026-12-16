"""Additional independently authored regressions; original frozen refs untouched."""
import importlib.util
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('s03_frozen_support',Path(__file__).with_name('test_independent_s03.py'))
support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)


def extract(text):
    build,reconcile=support.api()
    rev=support.revision({'id':'additional_adversarial','text':text})
    return reconcile(rev,build(rev).id)


def test_incidental_genitive_is_not_the_procedure_argument():
    result=extract('Left breast mass A measures 10 mm. Core needle biopsy is recommended, with photographs of mass A for teaching.')
    assert len(result.actions)==1 and result.actions[0].assertion=='recommended'
    assert result.actions[0].finding_ids==(), 'photographs of mass A does not say biopsy of mass A'
    assert len(result.obligations)==1
    assert result.obligations[0].coverage.mode=='unresolved_group'


def test_overlength_episode_token_cannot_be_truncated_into_source_assertion():
    raw='Encounter/'+'x'*65
    result=extract('Left breast mass A measures 10 mm. Core needle biopsy of mass A is recommended, '+raw+'.')
    assert len(result.obligations)==1
    episode=result.obligations[0].episode
    assert episode.status=='unresolved'
    assert episode.references==(), 'No partial valid prefix of an invalid reference may be fabricated'

@pytest.mark.parametrize('kind', ['BodyStructure','Specimen'])
def test_action_reference_cannot_contradict_unique_finding_reference(kind):
    result=extract('Left breast mass A measures 10 mm, '+kind+'/first. Core needle biopsy of mass A is recommended, '+kind+'/other.')
    assert len(result.actions)==1 and result.actions[0].assertion=='recommended'
    assert result.actions[0].finding_ids==()
    assert len(result.obligations)==1
    assert result.obligations[0].coverage.mode=='unresolved_group'
    assert kind+'/other' in result.actions[0].evidence.quote
    links=[l for l in result.findings[0].mention.links if l.kind=={'BodyStructure':'target','Specimen':'specimen'}[kind]]
    assert len(links)==1 and links[0].status=='source_asserted'
    assert links[0].references[0].reference==kind+'/first'
