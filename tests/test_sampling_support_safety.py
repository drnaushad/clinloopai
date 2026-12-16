"""New synthetic development cases for the inactive T07 matching path."""
from dataclasses import replace

import pytest

from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.clinical_identity import EvidenceSpan, ReferenceLink, SourceReference
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.fhir_ingest import bundle_to_events
import t07_cases as cases


def assess(*, text=None, quote=None, status='final', issued=None, procedure=None,
           incomplete=False, episode=None, note_encounter=None, extra_episode=False,
           conflicting_code=None, correction=None):
    obligation, (candidate,), bundle, _ = cases.make_case()
    resources = {entry['resource']['id']: entry['resource'] for entry in bundle['entry']}
    note = resources['notep1']
    if conflicting_code:
        note['extension'].append(cases.code(*conflicting_code))
    if correction:
        report = dict(note, id='counterexample', status='corrected', conclusion=correction)
        bundle['entry'].append({'resource': report})
        resources['p1']['report'].append(cases.ref('DiagnosticReport/counterexample'))
    note['status'] = status
    if note_encounter:
        note['encounter'] = cases.ref(note_encounter)
    if extra_episode:
        resources['e0']['episodeOfCare'].append(cases.ref('EpisodeOfCare/ep2'))
    if issued is not None:
        note['issued'] = issued
    if procedure:
        resources['p1'].update(procedure)
    if text:
        note['conclusion'] = text
        revision = replace(candidate.evidence.revision, original_text=text,
                           text_status='incomplete' if incomplete else 'complete')
        start = text.index(quote) if quote else 0
        candidate = replace(candidate, evidence=EvidenceSpan(
            revision, start, start + len(quote or text), quote or text))
    if episode:
        refs = (SourceReference(obligation.patient, episode),) if episode != 'ambiguous' else ()
        link = ReferenceLink(obligation.patient, 'episode',
                             'source_asserted' if refs else 'unresolved', refs,
                             obligation.recommendation, reason='Source episode in dispute')
        obligation = replace(obligation, episode=link)
    result = match_obligation(obligation, (candidate,), CoverageContext.from_fhir(
        bundle, cases.SOURCE), as_of=cases.AS_OF)
    assert not result.authorizes_closure
    return result


@pytest.mark.parametrize('text', [
    'Breast biopsy was never performed.',
    'Breast biopsy could not be completed.',
    'Breast biopsy was deferred.',
    'Breast biopsy declined by patient.',
    'Breast biopsy will be performed tomorrow.',
    'Breast biopsy has yet to be performed.',
    'Breast biopsy completion unconfirmed.',
    'Breast biopsy was not successfully completed.',
    'Biopsy not carried out.',
    'Breast biopsy incomplete.',
    'Biopsy failed.',
    'Biopsy was not done as the patient declined.',
    '유방 생검 미완료.',
    '유방 생검은 시행되지 않았습니다.',
    '유방 생검 시행 보류.',
    '유방 조직검사 거부함.',
    '유방 생검 시행할 예정임.',
    '유방 생검 시행 못함.',
    '유방 생검 미실시.',
    '유방 생검 시행 불가능.',
    '유방 생검 연기.',
])
def test_contrary_sampling_note_cannot_confirm_completed_procedure(text):
    assert assess(text=text).status == 'conflicting'


@pytest.mark.parametrize('text', [
    'Breast biopsy was never performed.',
    'Breast biopsy will be performed tomorrow.',
    '유방 생검 미완료.',
    '유방 생검 보류.',
])
def test_fhir_status_cannot_overrule_contrary_action_text(text):
    procedure = dict(resourceType='Procedure', id='dev', code={'text': text},
                     subject={'reference': 'Patient/synthetic'}, status='completed',
                     performedDateTime='2026-11-10T12:00:00Z')
    events, warnings = bundle_to_events([procedure])
    assert warnings and not any(e['event_type'] == 'breast_biopsy'
                                for e in events.get('synthetic', []))


@pytest.mark.parametrize('params', [
    dict(text='Biopsy was not performed.', quote='performed'),
    dict(text='Biopsy performed. Correction: Biopsy not performed.', quote='Biopsy performed.'),
    dict(text='유방 생검 시행하지 않았음.', quote='유방 생검'),
    dict(text='Biopsy performed.', incomplete=True),
    dict(status='preliminary'), dict(status='partial'), dict(status='unknown'),
    dict(issued='2026-11-08T07:00:00Z'),
    dict(issued='2026-11-10T13:00:00+00:61'),
    dict(procedure={'performedDateTime': '2026-11-10T09:00:00+01:75'}),
    dict(procedure={'performedDateTime': '2026-11-10T09:00:00Z', 'performedString': 'uncertain'}),
    dict(procedure={'performedDateTime': None, 'performedPeriod': None}),
    dict(procedure={'performedDateTime': '2026-11-10T10:00:00-00:00'}),
    dict(procedure={'performedDateTime': '2026-11-10T10:00:00+14:03'}),
    dict(episode='ambiguous'), dict(episode='Encounter/e0/_history/9'),
    dict(episode='EpisodeOfCare/ep2', extra_episode=True),
    dict(note_encounter='Encounter/old'),
    dict(procedure={'note': [{'text': 'Biopsy was not performed.'}]}),
    dict(procedure={'note': [{'text': '유방 조직검사 미시행.'}]}),
    dict(procedure={'note': [{'text': None}]}),
    dict(procedure={'performedDateTime': None}),
    dict(conflicting_code=('laterality', 'right')),
    dict(conflicting_code=('action', 'fine_needle_aspiration')),
    dict(correction='Biopsy not performed.'),
])
def test_unreconciled_evidence_cannot_supply_target_coverage(params):
    result = assess(**params)
    assert result.status in {'unresolved', 'conflicting', 'rejected'}
    assert not result.covered_mentions


@pytest.mark.parametrize('text', [
    'Breast biopsy completed without complication.', '유방 생검 시행함. 합병증 없음.',
    'Breast biopsy was performed. No evidence of malignancy.',
    'Breast biopsy performed. Pathology results pending.',
    'Breast biopsy performed. Awaiting pathology.',
    'Breast biopsy performed. Awaiting biopsy results.',
    '유방 생검 이미 완료. 병리 결과 대기 중.',
])
def test_consistent_record_preserves_support_without_closure(text):
    assert assess(text=text).status == 'supported'


def test_selected_episode_matches_even_when_another_episode_exists():
    assert assess(episode='EpisodeOfCare/ep1', extra_episode=True).status == 'supported'


def test_invalid_period_start_does_not_silently_disappear():
    obligation, candidates, bundle, _ = cases.make_case()
    proc = next(e['resource'] for e in bundle['entry'] if e['resource']['id'] == 'p1')
    proc['performedPeriod'] = {'start': '', 'end': proc.pop('performedDateTime')}
    result = match_obligation(obligation, candidates, CoverageContext.from_fhir(
        bundle, cases.SOURCE), as_of=cases.AS_OF)
    assert result.status == 'unresolved'


def test_procedure_note_veto_applies_to_fhir_mapping_too():
    proc = dict(resourceType='Procedure', id='proc', code={'text': 'Breast biopsy'},
                subject={'reference': 'Patient/synthetic'}, status='completed',
                performedDateTime='2026-11-10T12:00:00Z',
                note=[{'text': 'Biopsy was not done.'}])
    events, warnings = bundle_to_events([proc])
    assert warnings and not events.get('synthetic')


@pytest.mark.parametrize('variant,milestone', [
    ('final_supported', 'final_result_available'),
    ('review_supported', 'result_reviewed'),
])
def test_downstream_claim_cannot_reuse_contradicted_sampling(variant, milestone):
    obligation, candidates, bundle, _ = cases.make_case(variant, milestone)
    note = next(e['resource'] for e in bundle['entry'] if e['resource']['id'] == 'notep1')
    note['conclusion'] = 'Correction. Breast biopsy was never performed.'
    outcome = match_obligation(obligation, candidates, CoverageContext.from_fhir(
        bundle, cases.SOURCE), as_of=cases.AS_OF)
    assert outcome.status == 'conflicting'
    assert not outcome.authorizes_closure


def test_unrelated_negative_note_does_not_contaminate_other_target():
    from src.clinloop_engine.obligation_instances import CoverageRequirement
    obligation, candidates, bundle, labels = cases.make_case('two_procedures_ab')
    note = next(e['resource'] for e in bundle['entry'] if e['resource']['id'] == 'notep2')
    note['conclusion'] = 'Breast biopsy was never performed.'
    revision = replace(candidates[1].evidence.revision, original_text=note['conclusion'])
    other = replace(candidates[1], evidence=EvidenceSpan(
        revision, 0, len(note['conclusion']), note['conclusion']))
    for label, expected in [('A', 'supported'), ('B', 'conflicting')]:
        item = replace(obligation, coverage=CoverageRequirement(labels[label], 'all_explicit'))
        outcome = match_obligation(item, (candidates[0], other), CoverageContext.from_fhir(
            bundle, cases.SOURCE), as_of=cases.AS_OF)
        assert outcome.status == expected
        assert not outcome.authorizes_closure


def test_negative_note_survives_graph_replay_as_non_support():
    from src.clinloop_engine.research_pipeline import analyse_snapshot
    from src.clinloop_engine.research_graph import read_snapshot
    _, _, bundle, _ = cases.make_case()
    note = next(e['resource'] for e in bundle['entry'] if e['resource']['id'] == 'notep1')
    note['conclusion'] = '유방 생검 미실시.'
    graph = analyse_snapshot(bundle, cases.SOURCE, 'p', as_of=cases.AS_OF)
    document = read_snapshot(graph.dumps())
    assert document['browser']['rows'] == document['detector']['rows']
    row, = document['browser']['rows']
    assert row['status'] == 'conflicting'
    assert not row['covered_mentions'] and len(row['missing_mentions']) == 2
    assert not row['authorizes_closure']


@pytest.mark.parametrize('suffix', [
    'possibly by 2029-06-15T09:00:00Z',
    'with deadline unconfirmed',
    'with timing uncertain',
])
def test_uncertain_timing_does_not_erase_a_recommendation(suffix):
    from src.clinloop_engine.adaptive_hybrid import extract_rules
    item, _, _, _ = cases.make_case()
    text = 'Left breast mass K 14 mm. Core biopsy of mass K recommended ' + suffix + '.'
    revision = replace(item.recommendation.revision, original_text=text)
    recommendation, = extract_rules(revision).obligations
    assert recommendation.deadline.due_at is None
    assert not recommendation.authorizes_closure
