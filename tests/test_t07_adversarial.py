"""Independent frozen T07 safety expectations; synthetic source packets only.

These expectations were written before corrections. A research-profile support
label never authenticates clinical truth or authorizes active closure.
"""
import importlib.util
from pathlib import Path
import pytest

_spec = importlib.util.spec_from_file_location('t07_adversarial_support', Path(__file__).with_name('t07_cases.py'))
support = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(support)


def assess(obligation, candidates, bundle):
    from src.clinloop_engine.coverage_context import CoverageContext
    from src.clinloop_engine.clinical_coverage import match_obligation
    return match_obligation(obligation, candidates, CoverageContext.from_fhir(bundle, support.SOURCE), as_of=support.AS_OF)


def rows(bundle, kind):
    return [entry['resource'] for entry in bundle['entry'] if entry['resource']['resourceType'] == kind]


def assert_not_supported(result):
    assert result.authorizes_closure is False
    assert result.to_dict()['clinical_use_authorized'] is False
    assert result.status != 'supported', result.to_dict()


def test_final_result_cannot_borrow_sampling_before_new_recommendation():
    obligation, candidates, bundle, _ = support.make_case('final_supported', 'final_result_available')
    # Explicit same-pathway links do not establish that October sampling fulfilled
    # a November recommendation, even when its report was issued in November.
    rows(bundle, 'Procedure')[0]['performedDateTime'] = '2026-10-01T00:00:00Z'
    assert_not_supported(assess(obligation, candidates, bundle))


@pytest.mark.parametrize('collected_at', ['2026-11-11T00:00:00Z', '2027-01-01T00:00:00Z'])
def test_final_result_respects_specimen_collection_chronology(collected_at):
    obligation, candidates, bundle, _ = support.make_case('final_supported', 'final_result_available')
    # Specimens explicitly attributed to the Nov 10 procedure cannot have been
    # collected later, especially after result availability/as_of.
    for specimen in rows(bundle, 'Specimen'):
        if specimen['id'] in {'sA', 'sB'}:
            specimen['collection'] = {'collectedDateTime': collected_at}
    assert_not_supported(assess(obligation, candidates, bundle))


def test_result_review_cannot_complete_before_its_execution_starts():
    obligation, candidates, bundle, _ = support.make_case('review_supported', 'result_reviewed')
    rows(bundle, 'Task')[0]['executionPeriod']['start'] = '2026-11-14T00:00:00Z'
    assert_not_supported(assess(obligation, candidates, bundle))


def test_episode_evidence_without_resource_version_cannot_establish_support():
    obligation, candidates, bundle, _ = support.make_case('one_procedure_both')
    for resource in rows(bundle, 'Encounter') + rows(bundle, 'EpisodeOfCare'):
        resource.pop('meta', None)
    # Required pathway evidence has no preserved resource version. Matching
    # cannot represent this absent provenance as fully established support.
    assert_not_supported(assess(obligation, candidates, bundle))


def test_final_result_requires_versioned_underlying_procedure_pathway():
    # Cycle2 follow-up to A04: the top-level result's valid encounter must not
    # hide missing provenance in the specimen-producing procedure's own pathway.
    obligation, candidates, bundle, _ = support.make_case('final_supported', 'final_result_available')
    encounter = support.resource('Encounter', 'specimen-encounter', status='finished', episodeOfCare=[support.ref('EpisodeOfCare/ep1')])
    encounter.pop('meta')
    bundle['entry'].append({'resource': encounter})
    rows(bundle, 'Procedure')[0]['encounter'] = support.ref('Encounter/specimen-encounter')
    assert_not_supported(assess(obligation, candidates, bundle))
