"""Reproduce authentication weakref cleanup re-entry without real credentials."""
from pathlib import Path
import subprocess,sys

def test_registry_gc_callback_can_reenter_without_deadlock():
 code='''
import gc
from types import SimpleNamespace
from src.clinloop_engine import principal_auth as a

def principal():
 p=object.__new__(a.AuthenticatedPrincipal)
 for k,v in dict(subject=SimpleNamespace(issuer='https://synthetic.invalid',subject='synthetic'),institution='synthetic',config_digest='synthetic',session='synthetic',issued_at=1,expires_at=2,credential_digest='synthetic').items():object.__setattr__(p,k,v)
 return p
# Keep the old principal alive only through a cycle, so collection invokes the
# real registered weakref callback while registering a different principal.
gc.disable();old=principal();a._register(old);old_id=id(old);object.__setattr__(old,'cycle',old);del old
current=principal();original=a._principal_digest

def collect_while_digesting(p):
 gc.collect()
 return original(p)
a._principal_digest=collect_while_digesting
a._register(current)
assert old_id not in a._issued
entry=a._issued[id(current)];assert entry[0]() is current and entry[1]==original(current)
object.__setattr__(current,'session','tampered')
assert entry[1]!=original(current)
print('GC_REENTRY_SAFE')
'''
 result=subprocess.run([sys.executable,'-B','-c',code],cwd=Path(__file__).resolve().parents[1],text=True,capture_output=True,timeout=5)
 assert result.returncode==0,result.stdout+result.stderr
 assert 'GC_REENTRY_SAFE' in result.stdout
