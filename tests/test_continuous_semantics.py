"""Frozen synthetic continuous-development cases; no clinical-use authority."""
from datetime import datetime, timezone
import pytest
from src.clinloop_engine.clinical_identity import DocumentIdentity, DocumentRevision, PatientIdentity, SourceReference
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.target_intelligence import build_catalog, reconcile


def parse(recommendation, *, profile='s04'):
    patient = PatientIdentity(SourceIdentity('continuous-development', 'research', ()), 'synthetic')
    revision = DocumentRevision(DocumentIdentity(SourceReference(patient, 'DiagnosticReport/development')), 'v1',
        'Left breast mass A measures 11 mm. ' + recommendation)
    catalog = build_catalog(revision, profile=profile)
    return reconcile(revision, catalog.id, profile=profile)


@pytest.mark.parametrize('suffix', [
    ', episode: Encounter/current', '; episode: EpisodeOfCare/current',
    ', 진료에피소드: Encounter/current', '; 진료에피소드: EpisodeOfCare/current',
])
def test_explicit_labelled_action_local_episode(suffix):
    result = parse('Core biopsy of mass A recommended' + suffix + '.')
    obligation = result.obligations[0]
    assert obligation.coverage.mode == 'all_explicit'
    assert obligation.episode.status == 'source_asserted'
    assert obligation.episode.references[0].reference.endswith('/current')
    evidence = obligation.episode.evidence
    assert result.revision.original_text[evidence.start:evidence.end] == evidence.quote
    assert not result.authorizes_closure


@pytest.mark.parametrize('suffix', [
    '. Episode: Encounter/unrelated', '\nEpisode: Encounter/unrelated',
    ', possible episode: Encounter/uncertain', ', not episode: Encounter/negative',
    ', episode: Encounter/one or Encounter/two',
])
def test_unsupported_or_nonpositive_episode_never_inherits_authority(suffix):
    result = parse('Core biopsy of mass A recommended' + suffix + '.')
    assert all(o.episode.status != 'source_asserted' for o in result.obligations)


@pytest.mark.parametrize('cue', ['due by ', 'deadline: ', '기한: '])
def test_exact_recommendation_local_deadline_paraphrases(cue):
    result = parse('Core biopsy of mass A recommended ' + cue + '2026-12-17T15:00:00+09:00.')
    deadline = result.obligations[0].deadline
    assert deadline.due_at == datetime(2026, 12, 17, 6, tzinfo=timezone.utc)
    assert deadline.basis == 'source_recommendation'
    assert cue in deadline.evidence.quote
    assert result.revision.original_text[deadline.evidence.start:deadline.evidence.end] == deadline.evidence.quote


@pytest.mark.parametrize('phrase', [
    'not by 2026-12-17T15:00:00+09:00',
    'possibly by 2026-12-17T15:00:00+09:00',
    'by 2026-12-17T15:00:00+09:00 or 2026-12-18T15:00:00+09:00',
    'by 2026-12-17', 'within two weeks',
    '. Deadline: 2026-12-17T15:00:00+09:00',
])
def test_nonpositive_ambiguous_partial_or_neighboring_deadline_unresolved(phrase):
    result = parse('Core biopsy of mass A recommended ' + phrase + '.')
    assert result.obligations[0].deadline.due_at is None


def test_prior_profile_does_not_adopt_new_labelled_suffix():
    result = parse('Core biopsy of mass A recommended, episode: Encounter/current.', profile='s03')
    assert result.obligations[0].episode.status == 'unresolved'


@pytest.mark.parametrize('suffix', [
    ';\n\n episode: Encounter/separate',
    '\n\n; episode: Encounter/separate',
    ', episode: Encounter/one; no episode: Encounter/one',
    '; episode: Encounter/one; episode: Encounter/two',
])
def test_episode_suffix_respects_paragraphs_and_entire_sentence(suffix):
    result = parse('Core biopsy of mass A recommended' + suffix + '.')
    assert all(o.episode.status != 'source_asserted' for o in result.obligations)


@pytest.mark.parametrize('later_action', ['specialist review', 'follow-up visit'])
def test_episode_veto_context_does_not_transfer_later_action_deadline(later_action):
    result = parse('Core biopsy of mass A recommended; episode: Encounter/current; '
                   + later_action + ' recommended by 2026-12-22T00:00:00Z.')
    biopsy = next(o for o in result.obligations if o.action == 'core_needle_biopsy')
    assert biopsy.deadline.due_at is None
