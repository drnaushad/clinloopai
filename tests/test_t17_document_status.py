from copy import deepcopy
from test_t09_independent import packet, snapshot
import pytest

@pytest.mark.parametrize('status',['entered-in-error','cancelled','superseded'])
def test_retracted_document_is_not_a_completion_witness(status):
    data=deepcopy(packet())
    note=next(e['resource'] for e in data['entry'] if e['resource']['id']=='notep1' and e['resource']['resourceType']=='DiagnosticReport')
    note['status']=status
    result=snapshot(data).to_dict()
    assert all(row['status']!='supported' for row in result['detector']['rows'])

def test_incomplete_acquisition_cannot_store_supported_graph(tmp_path):
    from test_t09_independent import legacy, SOURCE, AS_OF
    from src.clinloop_engine.instance_migration import migrate_copy
    from src.clinloop_engine.instance_store import ResearchInstanceStore
    from src.clinloop_engine.source_lifecycle import reconcile_sources
    migrate_copy(legacy(tmp_path/'old.db'),tmp_path/'copy.db',SOURCE)
    store=ResearchInstanceStore(str(tmp_path/'copy.db'),SOURCE)
    try:
        reconcile_sources(store,[e['resource'] for e in packet()['entry']],expected_heads={'p':None},as_of=AS_OF,complete=False)
        assert all(r['status']!='supported' for r in store.load('p')['detector']['rows'])
    finally:store.close()
