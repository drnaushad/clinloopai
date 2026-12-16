"""Independent T18 acceptance, frozen before source implementation; synthetic only."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import importlib.util
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from src.clinloop_engine.principal_auth import Subject, IdentityConfig, IdentityVerifier
from src.clinloop_engine.authorization import Account, PolicyStore, PolicyError
from src.clinloop_engine.clinical_identity import PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.auth import User
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.instance_migration import migrate_copy

_spec=importlib.util.spec_from_file_location('t18_t09_fixture',Path(__file__).with_name('test_t09_independent.py'))
t09=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(t09)
NOW=1900000000


class Clock:
    def __init__(self):self.now=float(NOW)
    def __call__(self):return self.now


@pytest.fixture
def env(tmp_path):
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    config=IdentityConfig('https://identity.synthetic.invalid','t18-synthetic',t09.SOURCE.institution,(('key-1',public),))
    clock=Clock(); verifier=IdentityVerifier(config,clock=clock)
    subjects={name:Subject(config.issuer,name) for name in ('manager','manager2','alice','bob','robot')}
    accounts=[Account(subjects[name],kind='service' if name=='robot' else 'human',manager=name.startswith('manager')) for name in subjects]
    path=tmp_path/'policy.db';migrate_copy(str(t09.legacy(tmp_path/'legacy.db')),str(path),t09.SOURCE)
    research=ResearchInstanceStore(str(path),t09.SOURCE)
    policy=PolicyStore.initialize(research,config,accounts,clock=clock)
    def token(name='alice',**claims):
        payload={'iss':config.issuer,'sub':name,'aud':config.audience,'iat':NOW,'nbf':NOW,'exp':NOW+600,'jti':'session-'+name}
        payload.update(claims)
        return jwt.encode(payload,key,algorithm='RS256',headers={'kid':'key-1','typ':'at+jwt'})
    def principal(name='alice',**claims):return verifier.authenticate(token(name,**claims))
    result={'policy':policy,'research':research,'path':path,'config':config,'clock':clock,'verifier':verifier,'subjects':subjects,'token':token,'principal':principal,'key':key,'patient':PatientIdentity(t09.SOURCE,'p')}
    yield result
    research.close()


def grant(e,id='allow',*,who='alice',kind='principal',patient=None,role='viewer',actions=None,effect='allow',start=NOW-1,end=NOW+300):
    return {'op':'grant','id':id,'subject_kind':kind,'subject':e['subjects'][who].id if kind=='principal' else who,'patient':patient or e['patient'],'role':role,'actions':['read'] if actions is None else actions,'effect':effect,'starts_at':start,'expires_at':end}


def apply(e,*commands,actor='manager',revision=None):
    return e['policy'].apply(e['principal'](actor),list(commands),expected_revision=e['policy'].revision if revision is None else revision,reason='synthetic review',provenance='independent synthetic acceptance')


def member(e,id='member',who='alice',team='team-a',end=NOW+300):
    return {'op':'membership','id':id,'member':e['subjects'][who].id,'team':team,'starts_at':NOW-1,'expires_at':end}


def allowed(e,who='alice',patient=None,action='read'):
    return e['policy'].decide(e['principal'](who),patient or e['patient'],action).allowed


def test_absent_forged_claims_manager_and_unknown_action_deny(env):
    e=env
    for name in ('alice','manager','robot'):
        assert not e['policy'].decide(e['principal'](name,roles=['admin'],team='team-a',institution=e['config'].institution),e['patient'],'read').allowed
    for action in ('emergency','break_glass','READ','unknown'):
        assert not allowed(e,action=action)
    for fake in (User('alice','admin'),{'sub':'alice','role':'admin'},None):
        assert not e['policy'].decide(fake,e['patient'],'read').allowed


def test_exact_namespace_patient_and_action_scope(env):
    e=env;apply(e,grant(e))
    assert allowed(e)
    for patient in (PatientIdentity(t09.SOURCE,'other'),PatientIdentity(SourceIdentity('other-hospital',t09.SOURCE.source),'p'),PatientIdentity(SourceIdentity(t09.SOURCE.institution,'other-source'),'p'),'Patient/p',{'local_id':'p'}):
        assert not e['policy'].decide(e['principal'](),patient,'read').allowed
    for action in ('model','audit','workflow','ingest'):assert not allowed(e,action=action)


@pytest.mark.parametrize('case',['human-service','service-human','service-team','self-grant','self-membership','viewer-model','unknown-action'])
def test_invalid_privilege_changes_are_atomic(env,case):
    e=env;bad={'human-service':grant(e,'bad',role='service',actions=['model']), 'service-human':grant(e,'bad',who='robot'), 'service-team':member(e,who='robot'), 'self-grant':grant(e,'bad',who='manager'), 'self-membership':member(e,who='manager'), 'viewer-model':grant(e,'bad',actions=['model']), 'unknown-action':grant(e,'bad',actions=['emergency'])}[case]
    revision=e['policy'].revision
    with pytest.raises(PolicyError):apply(e,grant(e),bad)
    assert e['policy'].revision==revision
    assert not allowed(e)
    assert e['policy'].verify_integrity()


def test_manager_requires_explicit_clinical_grant_from_other_manager(env):
    e=env;assert not allowed(e,'manager2')
    apply(e,grant(e,who='manager2'))
    assert allowed(e,'manager2')
    with pytest.raises(PolicyError):apply(e,grant(e,'alice-write'),actor='alice')


def test_team_membership_expiry_and_revoke(env):
    e=env;apply(e,grant(e,who='team-a',kind='team'))
    assert not allowed(e)
    apply(e,member(e,end=NOW+10));assert allowed(e)
    decision=e['policy'].decide(e['principal'](),e['patient'],'read')
    e['clock'].now=NOW+10
    assert not allowed(e)
    assert not e['policy'].revalidate(decision,e['principal'](),e['patient'],'read')


def test_deny_overrides_team_and_direct_allow(env):
    e=env;apply(e,grant(e),member(e),grant(e,'deny-team',kind='team',who='team-a',effect='deny'))
    assert not allowed(e)
    apply(e,{'op':'revoke','kind':'grant','id':'deny-team'})
    assert allowed(e)
    apply(e,grant(e,'deny-person',effect='deny'))
    assert not allowed(e)


@pytest.mark.parametrize('operation',['grant','membership','session','disable'])
def test_revocation_invalidates_previously_allowed_decision(env,operation):
    e=env;apply(e,member(e),grant(e,kind='team',who='team-a'))
    principal=e['principal']();decision=e['policy'].decide(principal,e['patient'],'read');assert decision.allowed
    command={'grant':{'op':'revoke','kind':'grant','id':'allow'},'membership':{'op':'revoke','kind':'membership','id':'member'},'session':{'op':'revoke_session','subject':e['subjects']['alice'].id,'session':'session-alice'},'disable':{'op':'disable','subject':e['subjects']['alice'].id}}[operation]
    apply(e,command)
    assert not e['policy'].revalidate(decision,principal,e['patient'],'read')
    assert not allowed(e)


def test_decision_is_immutable_and_not_transferable(env):
    e=env;apply(e,grant(e));p=e['principal']();d=e['policy'].decide(p,e['patient'],'read')
    assert d.allowed
    with pytest.raises((FrozenInstanceError,AttributeError)):d.allowed=False
    assert e['policy'].revalidate(d,p,e['patient'],'read')
    assert not e['policy'].revalidate(d,e['principal']('bob'),e['patient'],'read')
    assert not e['policy'].revalidate(d,p,PatientIdentity(t09.SOURCE,'other'),'read')
    assert not e['policy'].revalidate(d,p,e['patient'],'model')
    apply(e,grant(e,'other',who='bob'))
    assert not e['policy'].revalidate(d,p,e['patient'],'read')


def test_grant_and_token_expiry_boundary_and_clock_rollback(env):
    e=env;apply(e,grant(e,end=NOW+10));assert allowed(e)
    e['clock'].now=NOW+10;assert not allowed(e)
    e['clock'].now=NOW;assert not allowed(e)


def test_stale_cas_rejects_without_partial_change(env):
    e=env;revision=e['policy'].revision;apply(e,grant(e))
    with pytest.raises(PolicyError):apply(e,grant(e,'bob',who='bob'),revision=revision)
    assert not allowed(e,'bob')
    assert e['policy'].verify_integrity()


def test_enforce_denied_never_calls_operation_and_allowed_calls_once(env):
    e=env;calls=[]
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',lambda:calls.append('leak'))
    assert calls==[]
    apply(e,grant(e))
    assert e['policy'].enforce(e['principal'](),e['patient'],'read',lambda:calls.append('read') or 17)==17
    assert calls==['read']


def test_audit_failure_prevents_callback_and_rolls_back_policy(env,monkeypatch):
    e=env;apply(e,grant(e));revision=e['policy'].revision;calls=[]
    def fail(*args,**kwargs):raise RuntimeError('synthetic audit unavailable')
    monkeypatch.setattr(e['research']._legacy,'_audit',fail)
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',lambda:calls.append('leak'))
    with pytest.raises(PolicyError):apply(e,grant(e,'bob',who='bob'))
    assert calls==[]
    assert e['policy'].revision==revision


def test_callback_failure_rolls_back_nested_write(env):
    e=env;apply(e,grant(e));db=e['research']._db
    before=db.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    def fail():
        with e['research']._legacy.atomic():
            db.execute("INSERT INTO loops(loop_key,patient_id,rule_id,workflow_state,owner) VALUES ('synthetic-failed','p','R018','new','fixture')")
        raise RuntimeError('synthetic callback failure')
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',fail)
    assert db.execute("SELECT count(*) FROM loops WHERE loop_key='synthetic-failed'").fetchone()[0]==0
    assert db.execute('SELECT count(*) FROM audit_log').fetchone()[0]>before
    assert e['policy'].verify_integrity()


def test_policy_restart_preserves_grants_and_rejects_config_change(env):
    e=env;apply(e,grant(e));reopened=PolicyStore(e['research'],e['config'],clock=e['clock'])
    assert reopened.decide(e['principal'](),e['patient'],'read').allowed
    with pytest.raises(PolicyError):PolicyStore.initialize(e['research'],e['config'],[],clock=e['clock'])
    config=IdentityConfig(e['config'].issuer,'different-audience',e['config'].institution,e['config'].public_keys)
    with pytest.raises(PolicyError):PolicyStore(e['research'],config,clock=e['clock'])


@pytest.mark.parametrize('mutation',['iat-bool','exp-bool','nbf-future','iat-future','expired','too-long','issuer','audience','missing-jti'])
def test_identity_strict_claim_refusals(env,mutation):
    e=env;claims={'iat-bool':{'iat':True},'exp-bool':{'exp':True},'nbf-future':{'nbf':NOW+1},'iat-future':{'iat':NOW+1},'expired':{'exp':NOW},'too-long':{'exp':NOW+3601},'issuer':{'iss':'https://attacker.invalid'},'audience':{'aud':'other'},'missing-jti':{'jti':None}}[mutation]
    with pytest.raises(ValueError):e['verifier'].authenticate(e['token'](**claims))


@pytest.mark.parametrize('algorithm',['none','HS256','wrong-kid','wrong-type','tampered'])
def test_identity_rejects_algorithm_key_type_and_signature_confusion(env,algorithm):
    e=env;payload=jwt.decode(e['token'](),options={'verify_signature':False});headers={'kid':'key-1','typ':'at+jwt'}
    if algorithm=='none':token=jwt.encode(payload,key='',algorithm='none',headers=headers)
    elif algorithm=='HS256':token=jwt.encode(payload,key=b'synthetic-secret',algorithm='HS256',headers=headers)
    elif algorithm=='wrong-kid':token=jwt.encode(payload,e['key'],algorithm='RS256',headers={**headers,'kid':'attacker'})
    elif algorithm=='wrong-type':token=jwt.encode(payload,e['key'],algorithm='RS256',headers={**headers,'typ':'JWT'})
    else:
        parts=e['token']().split('.');parts[1]=jwt.encode({**payload,'sub':'manager'},key='',algorithm='none').split('.')[1];token='.'.join(parts)
    with pytest.raises(ValueError):e['verifier'].authenticate(token)


def test_two_concurrent_writers_cannot_both_spend_same_revision(env):
    e=env;other=ResearchInstanceStore(str(e['path']),t09.SOURCE)
    try:
        second=PolicyStore(other,e['config'],clock=e['clock']);revision=e['policy'].revision
        from threading import Barrier
        gate=Barrier(2)
        def write(policy,command):
            gate.wait()
            try:
                policy.apply(e['principal']('manager'),[command],expected_revision=revision,reason='synthetic race',provenance='independent synthetic acceptance')
                return 'committed'
            except PolicyError:return 'rejected'
        with ThreadPoolExecutor(max_workers=2) as pool:
            a=pool.submit(write,e['policy'],grant(e,'a'))
            b=pool.submit(write,second,grant(e,'b',who='bob'))
            assert sorted([a.result(),b.result()])==['committed','rejected']
        assert e['policy'].revision==revision+1
        assert sum([allowed(e),allowed(e,'bob')])==1
        assert e['policy'].verify_integrity()
    finally:other.close()


def test_complete_policy_table_loss_is_not_clean_or_rebootstrapable(env):
    e=env;apply(e,grant(e));db=e['research']._db
    tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 't18_%'")]
    assert tables, 'T18 policy state must have an identifiable additive schema'
    for table in tables:
        assert table.replace('_','').isalnum()
        db.execute('DROP TABLE '+table)
    db.commit()
    assert not e['policy'].verify_integrity()
    with pytest.raises(PolicyError):PolicyStore(e['research'],e['config'],clock=e['clock'])
    with pytest.raises(PolicyError):PolicyStore.initialize(e['research'],e['config'],[],clock=e['clock'])
    calls=[]
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',lambda:calls.append('leak'))
    assert calls==[]


def test_deleting_policy_audit_receipt_fails_integrity_and_authorization(env):
    e=env;apply(e,grant(e));db=e['research']._db
    rows=db.execute("SELECT id FROM audit_log WHERE action GLOB 't18:*' ORDER BY id").fetchall()
    assert rows, 'Policy changes require a T09 audit anchor'
    db.execute('DELETE FROM audit_log WHERE id=?',(rows[-1][0],));db.commit()
    assert not e['policy'].verify_integrity()
    calls=[]
    with pytest.raises(PolicyError):e['policy'].enforce(e['principal'](),e['patient'],'read',lambda:calls.append('leak'))
    assert calls==[]


def test_service_explicit_scope_is_separate_from_human_scope(env):
    e=env;apply(e,grant(e,who='robot',role='service',actions=['ingest','model']))
    assert allowed(e,'robot',action='model')
    assert allowed(e,'robot',action='ingest')
    for action in ('read','list','workflow','assign','export','audit'):
        assert not allowed(e,'robot',action=action)


def test_copied_exact_principal_type_cannot_forge_manager_authority(env):
    from dataclasses import fields
    e=env;alice=e['principal']();forged=object.__new__(type(alice))
    for field in fields(alice):object.__setattr__(forged,field.name,getattr(alice,field.name))
    object.__setattr__(forged,'subject',e['subjects']['manager'])
    with pytest.raises(PolicyError):
        e['policy'].apply(forged,[grant(e)],expected_revision=e['policy'].revision,reason='synthetic forgery',provenance='independent synthetic acceptance')
    assert not allowed(e)
