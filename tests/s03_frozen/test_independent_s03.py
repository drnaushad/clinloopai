"""Frozen independent S03 behavior references. Synthetic and inactive only."""
import dataclasses
import json
from pathlib import Path
import pytest
from src.clinloop_engine.clinical_identity import DocumentIdentity, DocumentRevision, PatientIdentity, SourceReference
from src.clinloop_engine.source_identity import SourceIdentity

PACKET = json.loads(Path(__file__).with_name('independent-reference-packet.json').read_text())
SOURCE = SourceIdentity('independent-s03', 'ehr', ('https://s03.synthetic.invalid/fhir',))

def revision(case, version='1', patient_id='patient-one'):
    patient = PatientIdentity(SOURCE, patient_id)
    return DocumentRevision(DocumentIdentity(SourceReference(patient, 'DiagnosticReport/' + case['id'].replace('_','-'))), version, case['text'])

def api():
    from src.clinloop_engine.target_intelligence import build_catalog, reconcile
    return build_catalog, reconcile

def verify_span(ev, rev):
    assert ev.revision.id == rev.id and ev.patient == rev.patient
    assert ev.quote == rev.original_text[ev.start:ev.end]

def covers(ev, rev, quote):
    verify_span(ev, rev)
    start = rev.original_text.index(quote)
    return ev.start <= start and ev.end >= start + len(quote)

def check(case, result, rev):
    assert result.revision == rev
    assert result.authorizes_closure is False and result.completeness == 'not_established'
    assert result.to_dict()['authorizes_closure'] is False
    labels = {}
    assert len(result.findings) == len(case['findings'])
    for key, quote in case['findings'].items():
        matches = [f for f in result.findings if covers(f.mention.evidence, rev, quote)]
        assert len(matches) == 1, (case['id'], key)
        labels[key] = matches[0].mention.id
    assert len(result.actions) == len(case['actions'])
    for expected in case['actions']:
        matches = [a for a in result.actions if covers(a.evidence, rev, expected['quote'])]
        assert len(matches) == 1, (case['id'], expected)
        a = matches[0]
        assert (a.action, a.assertion) == (expected['action'], expected['assertion'])
        assert set(a.finding_ids) == {labels[k] for k in expected['targets']}
    explicit = [o for o in result.obligations if o.coverage.mode == 'all_explicit']
    unresolved = [o for o in result.obligations if o.coverage.mode == 'unresolved_group']
    assert len(unresolved) == case['unresolved_obligations']
    assert len(explicit) == len(case['obligations'])
    for expected in case['obligations']:
        matches = [o for o in explicit if o.action == expected['action'] and {m.id for m in o.coverage.required_mentions} == {labels[expected['target']]}]
        assert len(matches) == 1, (case['id'], expected)
        o = matches[0]
        verify_span(o.recommendation, rev)
        assert o.episode.status == ('source_asserted' if expected['episode'] else 'unresolved')
        assert [r.reference for r in o.episode.references] == ([expected['episode']] if expected['episode'] else [])
        if expected['episode']:
            assert expected['episode'] in o.episode.evidence.quote
            verify_span(o.episode.evidence, rev)
    for o in result.obligations:
        assert o.authorizes_closure is False
        assert o.deadline.due_at is None
    if unresolved:
        assert result.issues

@pytest.mark.parametrize('case', PACKET['cases'], ids=lambda c:c['id'])
def test_frozen_bilingual_references(case):
    build, reconcile = api()
    rev = revision(case)
    catalog = build(rev)
    assert catalog.revision_id == rev.id
    assert isinstance(catalog.candidates, tuple)
    assert catalog == build(rev)
    assert dataclasses.is_dataclass(catalog)
    with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
        catalog.id = 'forged'
    for candidate in catalog.candidates:
        assert isinstance(candidate.finding_ids, tuple)
        verify_span(candidate.action_evidence, rev)
    check(case, reconcile(rev, catalog.id), rev)

@pytest.mark.parametrize('selection', [
    {'candidate_ids': [], 'abstain': False, 'offsets':[0,1]},
    {'candidate_ids': [], 'abstain': False, 'target':'mass B'},
    {'candidate_ids': ['unknown'], 'abstain': False},
    {'candidate_ids': [], 'abstain': 'false'},
    {'candidate_ids': (), 'abstain': False},
    {'candidate_ids': [], 'abstain': False, 'episode':'Encounter/forged'},
])
def test_untrusted_selection_refused(selection):
    build, reconcile = api()
    rev = revision(PACKET['cases'][0])
    with pytest.raises(ValueError):
        reconcile(rev, build(rev).id, selection=selection)

def test_stale_revision_patient_and_duplicate_selection_refused():
    build, reconcile = api()
    case = PACKET['cases'][0]
    rev = revision(case); catalog = build(rev)
    for changed in (revision(case,version='2'), revision(case,patient_id='other')):
        with pytest.raises(ValueError):
            reconcile(changed, catalog.id)
    assert catalog.candidates
    cid = catalog.candidates[0].id
    with pytest.raises(ValueError):
        reconcile(rev, catalog.id, selection={'candidate_ids':[cid,cid], 'abstain':False})

def test_abstain_retains_review_facts_and_safety():
    build, reconcile = api()
    case=PACKET['cases'][0]; rev=revision(case)
    result=reconcile(rev,build(rev).id,selection={'candidate_ids':[], 'abstain':True})
    assert len(result.findings)==2 and len(result.actions)==1
    assert not any(o.coverage.mode=='all_explicit' for o in result.obligations)
    assert result.issues and result.authorizes_closure is False
