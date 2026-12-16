"""Fresh development counterexamples; no sealed evaluation inputs used."""
from datetime import datetime,timezone
import pytest
from src.clinloop_engine.clinical_identity import DocumentIdentity,DocumentRevision,PatientIdentity,SourceReference
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine import target_intelligence as target

def parse(tail):
    patient=PatientIdentity(SourceIdentity('fresh-independent-review','research',()),'synthetic-review')
    text='📌 Independent development note.\nLeft breast lesion X measures 19 mm.\nCore biopsy of lesion X recommended'+tail+'.'
    r=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/independent')),'opaque-review',text)
    c=target.build_catalog(r,profile='s04');return target.reconcile(r,c.id,profile='s04')

@pytest.mark.parametrize('phrase', ['by 2031-04-06T13:45:00Z','due at 2031-04-06T13:45:00Z','deadline: 2031-04-06T22:45:00+09:00','기한: 2031-04-06T13:45:00Z','2031-04-06T13:45:00Z까지'])
def test_explicit_single_episode_exact_metadata_has_original_positions(phrase):
    report=parse('; episode: Encounter/reviewer; '+phrase);o=report.obligations[0]
    assert o.coverage.mode=='all_explicit' and o.episode.status=='source_asserted'
    assert o.deadline.due_at==datetime(2031,4,6,13,45,tzinfo=timezone.utc)
    for e in [o.recommendation,o.episode.evidence,o.deadline.evidence]:
        assert report.revision.original_text[e.start:e.end]==e.quote
    assert not report.authorizes_closure

@pytest.mark.parametrize('tail',[
    '; Encounter/reviewer; appointment by 2031-04-06T13:45:00Z',
    '; Encounter/reviewer; the visit is due at 2031-04-06T13:45:00Z',
    '; Encounter/reviewer; if feasible by 2031-04-06T13:45:00Z',
    '; Encounter/reviewer; deadline: 2031-04-06T13:45:00',
    '; Encounter/reviewer; 2031-04-06T13:45:00Z',
    '; Encounter/reviewer; deadline: 2031-04-06T13:45:00Z; Encounter/elsewhere',
    '; Encounter/reviewer; deadline: 2031-04-06T13:45:00Z; Encounter/reviewer',
    '; Encounter/reviewer; no deadline: 2031-04-06T13:45:00Z',
    '; Encounter/reviewer; deadline: 2031-04-06T13:45:00Z or later',
    '; Encounter/reviewer; deadline: 2031-04-06T13:45:00Z possibly',
    '; Encounter/reviewer;\n\ndeadline: 2031-04-06T13:45:00Z',
    ';\n\nEncounter/reviewer; deadline: 2031-04-06T13:45:00Z',
    '; deadline: 2031-04-06T13:45:00Z',
])
def test_suffix_never_promotes_other_occurrence_or_unsupported_time(tail):
    report=parse(tail);assert report.obligations
    assert all(o.deadline.due_at is None for o in report.obligations)

@pytest.mark.parametrize('tail',[
    ' by 2031-04-06T13:45:00Z; Encounter/reviewer; no deadline applies',
    ' by 2031-04-06T13:45:00Z; Encounter/reviewer; not by 2031-04-06T13:45:00Z',
    ' by 2031-04-06T13:45:00Z; Encounter/reviewer; deadline: 2031-04-07T13:45:00Z',
    ' by 2031-04-06T13:45:00Z; Encounter/reviewer; episode: Encounter/elsewhere',
])
def test_whole_context_can_veto_even_when_first_action_had_deadline(tail):
    report=parse(tail);assert all(o.deadline.due_at is None for o in report.obligations)
