"""Independent journal loss variants found during terminal-head fix review."""
import pytest
from test_t17_independent_lifecycle import store, rows, apply
from src.clinloop_engine.source_lifecycle import verify_lifecycle_integrity, LifecycleWorklist


def test_missing_journal_head_table_cannot_be_clean_legacy_state(store):
    apply(store, rows(), {'p': None}, complete=True)
    store._db.execute('DROP TABLE t17_heads')
    assert verify_lifecycle_integrity(store) is False
    with pytest.raises(ValueError):
        LifecycleWorklist(store).summary('p')


def test_erased_journal_receipt_index_cannot_erase_audited_history(store):
    apply(store, rows(), {'p': None}, complete=True)
    store._db.execute('DELETE FROM t17_heads')
    store._db.execute('DELETE FROM t17_batches')
    assert verify_lifecycle_integrity(store) is False
    with pytest.raises(ValueError):
        LifecycleWorklist(store).summary('p')


def test_all_journal_tables_absent_cannot_hide_audited_reconciliation(store):
    apply(store, rows(), {'p': None}, complete=True)
    for name in ('t17_heads', 't17_batches', 't17_objects'):
        store._db.execute('DROP TABLE ' + name)
    assert verify_lifecycle_integrity(store) is False
    with pytest.raises(ValueError):
        LifecycleWorklist(store).summary('p')
