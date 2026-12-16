import pytest
from test_t17_independent_lifecycle import store,rows,apply
from src.clinloop_engine.source_lifecycle import verify_lifecycle_integrity,LifecycleWorklist


def test_corrupt_non_t17_audit_event_cannot_be_clean_journal(store):
    apply(store,rows(),{'p':None},complete=True)
    store._db.execute("UPDATE audit_log SET actor='tampered' WHERE id=(SELECT min(id) FROM audit_log)")
    assert verify_lifecycle_integrity(store) is False
    with pytest.raises(ValueError):LifecycleWorklist(store).summary('p')


def test_audited_receipt_replacement_rejected_even_with_fresh_cas(store):
    from src.clinloop_engine.source_lifecycle import _put,_get
    apply(store,rows(),{'p':None},complete=True)
    batch,key=store._db.execute('SELECT digest,payload FROM t17_batches').fetchone()
    receipt=_get(store,key)
    receipt['authorizes_closure']=True
    replacement=_put(store,receipt)
    store._db.execute('UPDATE t17_batches SET payload=? WHERE digest=?',(replacement,batch))
    assert verify_lifecycle_integrity(store) is False
    with pytest.raises(ValueError):LifecycleWorklist(store).summary('p')
