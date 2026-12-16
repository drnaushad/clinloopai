"""Independent adversarial acceptance additions after exact source review."""
import copy

import pytest
from test_t17_independent_lifecycle import api, rows, apply, view, store


def test_quarantined_reference_does_not_resurrect_in_distinct_batch(store):
    original = rows()
    apply(store, original, {'p': None})
    changed = copy.deepcopy(original)
    note = next(r for r in changed if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')
    note['conclusion'] = 'Same-version conflicting synthetic source.'
    apply(store, changed, {'p': store.head('p')}, day=1)
    # Different batch hash deliberately bypasses exact-batch replay shortcuts.
    next(r for r in changed if r['resourceType'] == 'ServiceRequest' and r['id'] == 'o0')['meta']['versionId'] = 'unrelated-new-version'
    apply(store, changed, {'p': store.head('p')}, day=2)
    current = store.load('p')
    assert all(r['status'] != 'supported' for r in current['detector']['rows'])
    assert all(i['coverage_status'] != 'supported' for i in view(store)['items'])
    assert not any(n['kind'] == 'DocumentRevision' and n['data'].get('original_text') == note['conclusion'] for n in current['graph']['nodes'])


def test_historical_replay_never_reports_prior_clean_authority(store):
    original = rows()
    first = apply(store, original, {'p': None})
    changed = copy.deepcopy(original)
    next(r for r in changed if r['resourceType'] == 'DiagnosticReport' and r['id'] == 'notep1')['conclusion'] = 'Conflicting original version.'
    apply(store, changed, {'p': store.head('p')}, day=1)
    try:
        replay = apply(store, original, {'p': store.head('p')}, day=2)
    except ValueError:
        return  # Explicit stale-batch refusal is safe.
    assert replay['patients']['p']['invalidated'] is True
    assert replay['patients']['p']['head_snapshot_id'] == store.head('p')
    assert all(i['coverage_status'] != 'supported' for i in view(store)['items'])


def test_hashed_journal_state_binds_sql_authority_flag(store):
    apply(store, rows(), {'p': None}, complete=False)
    assert api().verify_lifecycle_integrity(store) is True
    with store._legacy.atomic():
        store._db.execute('UPDATE t17_heads SET invalidated=0 WHERE patient=?', ('p',))
    assert api().verify_lifecycle_integrity(store) is False
    try:
        result = view(store)
    except ValueError:
        return
    assert all(i['coverage_status'] != 'supported' and i.get('support_current') is not True for i in result['items'])
