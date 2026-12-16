from test_t18_independent_policy import env,apply,grant
from src.clinloop_engine.authorization import PolicyError
import pytest

def test_deleted_terminal_decision_receipt_fails_closed(env):
    e=env;apply(e,grant(e));e['policy'].decide(e['principal'](),e['patient'],'read')
    db=e['research']._db
    last=db.execute("SELECT id FROM audit_log WHERE action GLOB 't18:*' ORDER BY id DESC LIMIT 1").fetchone()[0]
    db.execute('DELETE FROM audit_log WHERE id=?',(last,));db.commit()
    assert not e['policy'].verify_integrity()
    calls=[]
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',lambda:calls.append('leak'))
    assert calls==[]
