import pytest
from test_t17_independent_lifecycle import store,rows,apply
from src.clinloop_engine.source_lifecycle import verify_lifecycle_integrity,LifecycleWorklist

def test_missing_journal_head_is_not_clean_state(store):
    apply(store,rows(),{'p':None},complete=True)
    store._db.execute("DELETE FROM t17_heads WHERE patient='p'")
    assert verify_lifecycle_integrity(store) is False
    with pytest.raises(ValueError):LifecycleWorklist(store).summary('p')
