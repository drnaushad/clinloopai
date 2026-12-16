"""Independent T17 lifecycle acceptance, frozen before implementation.

Hand references are in the separate immutable T17 evidence packet. Actual
T07/T08/T09 source packets exercise source -> graph -> stored worklist behavior.
"""
import copy
from datetime import timedelta
import importlib

import pytest

from test_t09_independent import SOURCE, AS_OF, packet, legacy
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore


def api():
    return importlib.import_module('src.clinloop_engine.source_lifecycle')


def document(version='v9', status='final', text='Synthetic source fact.'):
    return {'resourceType': 'DiagnosticReport', 'id': 'same',
            'subject': {'reference': 'Patient/p'}, 'status': status,
            'meta': {'versionId': version}, 'conclusion': text}


@pytest.mark.parametrize('status,state', [
    ('corrected', 'corrected'), ('amended', 'amended'),
    ('cancelled', 'cancelled'), ('entered-in-error', 'retracted'),
])
def test_lifecycle_update_invalidates_prior_and_never_completes(status, state):
    old = document()
    new = document('v10', status, 'Synthetic replacement fact.')
    decision = api().classify_transition(old, new, trusted_order=status in {'corrected', 'amended'})
    assert decision.state == state
    assert decision.invalidates_prior is True
    assert decision.allows_completion is False
    with pytest.raises((AttributeError, TypeError)):
        decision.allows_completion = True


def test_exact_replay_duplicate_is_not_new_authority():
    old = document()
    decision = api().classify_transition(old, copy.deepcopy(old))
    assert decision.state == 'duplicate'
    assert decision.invalidates_prior is False
    assert decision.allows_completion is False


@pytest.mark.parametrize('version', ['v9', None])
def test_same_version_changed_bytes_is_conflict_even_when_status_says_final(version):
    old, new = document(), document(text='Conflicting same-version fact.')
    if version is None:
        old.pop('meta'); new.pop('meta')
    decision = api().classify_transition(old, new)
    assert decision.state == 'conflict'
    assert decision.invalidates_prior is True
    assert decision.allows_completion is False


@pytest.mark.parametrize('before,after', [('9', '10'), ('10', '9'), ('z', 'a')])
def test_opaque_server_version_order_never_proves_positive_update(before, after):
    decision = api().classify_transition(document(before), document(after))
    assert decision.state == 'unknown'
    assert decision.invalidates_prior is True
    assert decision.allows_completion is False


@pytest.fixture
def store(tmp_path):
    original = legacy(tmp_path / 'original.db')
    migrated = tmp_path / 'research.db'
    migrate_copy(original, migrated, SOURCE)
    result = ResearchInstanceStore(str(migrated), SOURCE)
    yield result
    result.close()


def rows(variant='one_procedure_both'):
    return [copy.deepcopy(e['resource']) for e in packet(variant)['entry']]


def apply(store, resources, expected, day=0, complete=True):
    return api().reconcile_sources(store, resources, expected_heads=expected,
                                   as_of=AS_OF + timedelta(days=day), complete=complete)


def view(store):
    return api().LifecycleWorklist(store).summary('p', limit=100)


def dump(store):
    return tuple(store._db.iterdump())


@pytest.mark.parametrize('status', ['entered-in-error', 'cancelled'])
def test_documentary_support_loss_rebuilds_actual_graph_and_worklist(store, status):
    original = rows()
    apply(store, original, {'p': None})
    first = store.head('p')
    old_graph = store.load('p', first)
    before = view(store)
    assert before['items'] and any(i['coverage_status'] == 'supported' for i in before['items'])
    assert any(r['status'] == 'supported' for r in old_graph['detector']['rows'])
    changed = copy.deepcopy(original)
    note = next(r for r in changed if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')
    note['meta']['versionId'] = 'opaque-retracted'
    note['status'] = status
    apply(store, changed, {'p': first}, day=1)
    after = view(store)
    assert after['view_id'] != before['view_id']
    assert all(i['coverage_status'] != 'supported' for i in after['items'])
    assert all(r['status'] != 'supported' for r in store.load('p')['detector']['rows'])
    assert store.load('p', first) == old_graph
    assert all(i['workflow']['state'] in {'new', 'acknowledged', 'deferred', 'needs_review'} for i in after['items'])
    assert store.verify_integrity()


def test_same_version_conflict_cannot_leave_supported_current_worklist(store):
    original = rows()
    apply(store, original, {'p': None})
    first = store.head('p')
    old = store.load('p', first)
    changed = copy.deepcopy(original)
    next(r for r in changed if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')['conclusion'] = 'Conflicting synthetic source.'
    apply(store, changed, {'p': first}, day=1)
    assert all(i['coverage_status'] != 'supported' for i in view(store)['items'])
    assert store.load('p', first) == old
    assert store.verify_integrity()


def test_unversioned_changed_payload_quarantines_instead_of_overwriting_t09(store):
    original = rows()
    for r in original:
        r.pop('meta', None)
    apply(store, original, {'p': None})
    first = store.head('p')
    old = store.load('p', first)
    changed = copy.deepcopy(original)
    next(r for r in changed if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')['conclusion'] = 'Changed unversioned synthetic source.'
    apply(store, changed, {'p': first}, day=1)
    assert all(i['coverage_status'] != 'supported' for i in view(store)['items'])
    assert store.load('p', first) == old
    assert store.verify_integrity()


def second_patient(resources):
    def rewrite(value):
        if isinstance(value, list):
            return [rewrite(v) for v in value]
        if isinstance(value, dict):
            out = {k: rewrite(v) for k, v in value.items()}
            if 'reference' in out:
                typ, local = out['reference'].split('/', 1)
                out['reference'] = typ + '/' + ('q' if typ == 'Patient' else 'q-' + local)
            if 'resourceType' in out:
                out['id'] = 'q' if out['resourceType'] == 'Patient' else 'q-' + out['id']
            return out
        return value
    return rewrite(resources)


def test_second_patient_failure_rolls_back_actual_t09_and_journal(store, monkeypatch):
    # Seed initialized lifecycle journal, then prove real nested SQLite rollback
    # after the second patient has actually ingested (not a fake transaction).
    original = rows()
    apply(store, original, {'p': None})
    first = store.head('p')
    baseline = dump(store)
    original_ingest = store.ingest
    visits = []
    def fail_after_second(snapshot, *, expected_head):
        sid = original_ingest(snapshot, expected_head=expected_head)
        visits.append(snapshot.to_dict()['patient_id'])
        if snapshot.to_dict()['patient_id'] == 'q':
            raise RuntimeError('Synthetic second-patient crash')
        return sid
    monkeypatch.setattr(store, 'ingest', fail_after_second)
    changed = copy.deepcopy(original)
    next(r for r in changed if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')['meta']['versionId'] = 'new'
    with pytest.raises(RuntimeError, match='Synthetic second-patient crash'):
        apply(store, changed + second_patient(original), {'p': first, 'q': None}, day=1)
    assert visits == ['p', 'q']
    assert dump(store) == baseline
    assert store.head('p') == first and store.head('q') is None
    assert store.verify_integrity()


def test_stale_expected_head_is_atomic_refusal(store):
    original = rows()
    apply(store, original, {'p': None})
    baseline = dump(store)
    with pytest.raises(ValueError):
        apply(store, original, {'p': 'stale-synthetic-head'}, day=1)
    assert dump(store) == baseline


def test_reassignment_preserves_existing_t04_owner_and_all_state(store):
    original = rows()
    apply(store, original, {'p': None})
    first = store.head('p')
    baseline = dump(store)
    reassigned = copy.deepcopy(original)
    next(r for r in reassigned if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')['subject'] = {'reference': 'Patient/q'}
    with pytest.raises(ValueError):
        apply(store, reassigned, {'p': first, 'q': None}, day=1)
    assert dump(store) == baseline
    assert store.verify_integrity()


def test_complete_batch_absence_never_deletes_history_or_closes_workflow(store):
    original = rows()
    apply(store, original, {'p': None})
    first = store.head('p')
    old_graph = store.load('p', first)
    apply(store, [r for r in original if r['resourceType'] == 'Patient'], {'p': first}, day=1, complete=True)
    assert store.load('p', first) == old_graph
    assert all(i['workflow']['state'] in {'new', 'acknowledged', 'deferred', 'needs_review'} for i in view(store)['items'])
    assert store.verify_integrity()
