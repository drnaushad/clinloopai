"""Additional synthetic cache/metadata regressions, frozen before fixes."""
from test_t11_store_independent import api,store,copied,Model,invoke,packet,tables,AS_OF,SOURCE
from copy import deepcopy


def test_checkpoint_changes_during_cache_lookup_refuses_reuse(api,store):
    model=Model();invoke(api,store,model)
    before=tables(store._db);calls=model.calls
    identities=iter([{'model':'synthetic','digest':'a'*64},{'model':'synthetic','digest':'b'*64}])
    model.checkpoint_identity=lambda:next(identities)
    out=invoke(api,store,model)
    assert out['available'] is False and not out['cache_reused']
    assert model.calls==calls and tables(store._db)==before


def test_missing_report_time_abstains_without_exception(api):
    data=packet();del data['entry'][1]['resource']['issued']
    out=api.build_snapshot(data,SOURCE,'p',Model(),as_of=AS_OF)
    assert out['available'] is False and out['snapshot'] is None
    assert out['abstentions']
