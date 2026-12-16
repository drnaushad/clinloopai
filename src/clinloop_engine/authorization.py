"""T18 inactive, synthetic-only patient/care-team policy. No production caller.

Identity, app entitlements and clinical sign-off are separate. This module
operates only on explicitly initialized copied T09 research databases. Nothing
here authorizes clinical closure, authenticates an institution, or enables an
emergency bypass. T19 must wire every route and real provider lifecycle.
"""
from dataclasses import dataclass
import json,sqlite3,time
from .principal_auth import Subject,IdentityConfig,verified_principal,canonical,digest,opaque,epoch
from .clinical_identity import PatientIdentity
from .instance_store import ResearchInstanceStore

VERSION='clinloop.t18.policy.v1'
ACTIONS=frozenset({'read','list','count','graph','evidence','export','model','workflow','assign','audit','ingest'})
VIEW=frozenset({'read','list','count','graph','evidence'})
ROLES={'viewer':VIEW,'navigator':VIEW|{'workflow'},'clinician':VIEW|{'workflow','assign','export','model'},
       'researcher':VIEW|{'export','model'},'service':frozenset({'ingest','model'}),'auditor':frozenset({'audit'})}
SCHEMA=(
 'CREATE TABLE t18_meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),source TEXT NOT NULL,config TEXT NOT NULL,bootstrap TEXT NOT NULL)',
 'CREATE TABLE t18_objects(digest TEXT PRIMARY KEY,payload TEXT NOT NULL)',
 'CREATE TABLE t18_head(singleton INTEGER PRIMARY KEY CHECK(singleton=1),revision INTEGER NOT NULL,root TEXT NOT NULL)',
 'CREATE TABLE t18_access_head(singleton INTEGER PRIMARY KEY CHECK(singleton=1),audit_id INTEGER NOT NULL,audit_hash TEXT NOT NULL)',
)
ERROR='Access requires authorized review'
class PolicyError(ValueError):
    def __init__(self):super().__init__(ERROR)
def require(ok):
    if not ok:raise PolicyError()
def token(value):
    try:opaque(value)
    except (ValueError,TypeError):raise PolicyError() from None

@dataclass(frozen=True)
class Account:
    subject:Subject
    kind:str='human'
    manager:bool=False
    def __post_init__(self):
        require(type(self.subject) is Subject and self.kind in {'human','service'} and type(self.manager) is bool)
        require(not self.manager or self.kind=='human')

@dataclass(frozen=True)
class Decision:
    allowed:bool
    reason:str
    revision:int
    policy_hash:str
    valid_until:float
    principal_id:str|None
    credential_digest:str|None
    patient_id:str|None
    source_namespace:str
    action:str|None
    schema:str='clinloop.t18.decision.v1'
    clinical_use_authorized:bool=False
    authorizes_closure:bool=False

class PolicyStore:
    def __init__(self,store,config,*,clock=time.time):
        require(type(store) is ResearchInstanceStore and type(config) is IdentityConfig and callable(clock))
        require(store.source.institution==config.institution)
        self.store,self.config,self.clock=store,config,clock
        require(self.verify_integrity())

    @classmethod
    def initialize(cls,store,config,accounts,*,clock=time.time):
        require(type(store) is ResearchInstanceStore and type(config) is IdentityConfig and callable(clock))
        require(config.institution==store.source.institution and isinstance(accounts,(tuple,list)) and 1<=len(accounts)<=1000)
        require(all(type(a) is Account and a.subject.issuer==config.issuer for a in accounts))
        require(len({a.subject.id for a in accounts})==len(accounts) and any(a.manager for a in accounts))
        try:
            now=epoch(clock())
            with store._legacy.atomic():
                require(not store._db.execute("SELECT 1 FROM sqlite_master WHERE name GLOB 't18_*'").fetchone())
                require(not store._db.execute("SELECT 1 FROM audit_log WHERE action GLOB 't18:*'").fetchone())
                require(store._legacy.verify_audit_chain())
                for statement in SCHEMA:store._db.execute(statement)
                state={'schema':VERSION,'source':store.source.descriptor(),'config':config.id,'revision':0,
                    'accounts':{a.subject.id:{'kind':a.kind,'manager':a.manager,'disabled':False} for a in accounts},
                    'grants':{},'memberships':{},'revoked_sessions':[]}
                raw=canonical(state);root=digest(raw)
                store._db.execute('INSERT INTO t18_objects VALUES(?,?)',(root,raw))
                store._db.execute('INSERT INTO t18_meta VALUES(1,?,?,?)',(canonical(store.source.descriptor()),config.id,root))
                store._db.execute('INSERT INTO t18_head VALUES(1,0,?)',(root,))
                store._legacy._audit('trusted-bootstrap','policy','t18:init',None,
                    {'root':root,'previous':None,'revision':0,'config':config.id,'observed_at':now})
                audit=store._db.execute('SELECT id,hash FROM audit_log ORDER BY id DESC LIMIT 1').fetchone()
                store._db.execute('INSERT INTO t18_access_head VALUES(1,?,?)',tuple(audit))
            return cls(store,config,clock=clock)
        except Exception:raise PolicyError() from None

    def _record(self,*args):
        self.store._legacy._audit(*args)
        row=self.store._db.execute('SELECT id,hash FROM audit_log ORDER BY id DESC LIMIT 1').fetchone()
        updated=self.store._db.execute('UPDATE t18_access_head SET audit_id=?,audit_hash=? WHERE singleton=1',tuple(row))
        require(updated.rowcount==1)

    def _object(self,key):
        row=self.store._db.execute('SELECT payload FROM t18_objects WHERE digest=?',(key,)).fetchone()
        require(row is not None and digest(row[0])==key)
        return json.loads(row[0])

    def verify_integrity(self):
        try:
            with self.store._reading():
                require(self.store._legacy.verify_audit_chain())
                names={r[0] for r in self.store._db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name GLOB 't18_*'")}
                require(names=={'t18_meta','t18_objects','t18_head','t18_access_head'})
                for sql in SCHEMA:
                    name=sql.split('(')[0].split()[2]
                    require(self.store._db.execute('SELECT sql FROM sqlite_master WHERE name=?',(name,)).fetchone()[0]==sql)
                meta=self.store._db.execute('SELECT source,config,bootstrap FROM t18_meta WHERE singleton=1').fetchone()
                require(meta is not None and meta[0]==canonical(self.store.source.descriptor()) and meta[1]==self.config.id)
                previous=None;revision=-1;roots=set();last_time=0
                for action,raw in self.store._db.execute("SELECT action,detail FROM audit_log WHERE action GLOB 't18:*' ORDER BY id"):
                    detail=json.loads(raw);require(detail['source_identity']==self.store.source.descriptor())
                    stamp=epoch(detail['observed_at']);require(stamp>=last_time);last_time=stamp
                    if action not in {'t18:init','t18:change'}:
                        require(action in {'t18:decision','t18:operation_failed','t18:operation_completed','t18:management_denied'} and detail['revision']==revision and detail['root']==previous)
                        continue
                    require((revision==-1)==(action=='t18:init'))
                    require(type(detail['revision']) is int and detail['revision']==revision+1 and detail['previous']==previous)
                    state=self._object(detail['root'])
                    require(state['schema']==VERSION and state['revision']==detail['revision'] and state['config']==self.config.id and state['source']==self.store.source.descriptor())
                    if revision==-1:require(detail['root']==meta[2])
                    roots.add(detail['root']);previous=detail['root'];revision=detail['revision']
                require(previous is not None)
                last=self.store._db.execute("SELECT id,hash FROM audit_log WHERE action GLOB 't18:*' ORDER BY id DESC LIMIT 1").fetchone()
                access_head=self.store._db.execute('SELECT audit_id,audit_hash FROM t18_access_head WHERE singleton=1').fetchone()
                require(last is not None and access_head is not None and tuple(last)==tuple(access_head))
                head=self.store._db.execute('SELECT revision,root FROM t18_head WHERE singleton=1').fetchone()
                require(head is not None and tuple(head)==(revision,previous))
                require({r[0] for r in self.store._db.execute('SELECT digest FROM t18_objects')}==roots)
                return True
        except (ValueError,KeyError,TypeError,AttributeError,IndexError,sqlite3.DatabaseError):return False

    def _state(self):
        require(self.verify_integrity())
        row=self.store._db.execute('SELECT revision,root FROM t18_head WHERE singleton=1').fetchone()
        return self._object(row[1]),row[1]

    @property
    def revision(self):
        with self.store._reading():return self._state()[0]['revision']

    def _time(self):
        floor=0.
        for raw, in self.store._db.execute("SELECT detail FROM audit_log WHERE action GLOB 't18:*'"):
            floor=max(floor,epoch(json.loads(raw)['observed_at']))
        try:
            now=epoch(self.clock())
            return (now if now>=floor else None),max(now,floor)
        except (ValueError,TypeError):return None,floor

    def _account(self,principal,state,now):
        if now is None or not verified_principal(principal,self.config):return None
        if not principal.issued_at<=now<principal.expires_at:return None
        account=state['accounts'].get(principal.subject.id)
        if account is None or account['disabled']:return None
        if digest(canonical([principal.subject.id,principal.session])) in state['revoked_sessions']:return None
        return account

    def _decision(self,principal,patient,action,state,root,now):
        account=self._account(principal,state,now)
        trusted=verified_principal(principal,self.config)
        patient_ok=type(patient) is PatientIdentity and patient.source.descriptor()==self.store.source.descriptor()
        valid=account is not None and patient_ok and type(action) is str and action in ACTIONS
        until=float(principal.expires_at) if account else (now or 0.)
        matches=[]
        if valid:
            teams=set();possible_teams=set()
            for member in state['memberships'].values():
                if member['member']==principal.subject.id and not member['revoked']:
                    possible_teams.add(member['team'])
                    if now<member['starts_at']:until=min(until,member['starts_at'])
                if member['member']==principal.subject.id and not member['revoked'] and member['starts_at']<=now<member['expires_at']:
                    teams.add(member['team']);until=min(until,member['expires_at'])
            for grant in state['grants'].values():
                possible=(grant['subject_kind']=='principal' and grant['subject']==principal.subject.id or
                    grant['subject_kind']=='team' and account['kind']=='human' and grant['subject'] in possible_teams)
                if possible and not grant['revoked'] and grant['patient_id']==patient.id and action in grant['actions'] and now<grant['starts_at']:
                    until=min(until,grant['starts_at'])
                if grant['revoked'] or not grant['starts_at']<=now<grant['expires_at'] or grant['patient_id']!=patient.id or action not in grant['actions']:continue
                if grant['subject_kind']=='principal' and grant['subject']==principal.subject.id or grant['subject_kind']=='team' and account['kind']=='human' and grant['subject'] in teams:
                    matches.append(grant);until=min(until,grant['expires_at'])
        permitted=bool(valid and any(g['effect']=='allow' for g in matches) and not any(g['effect']=='deny' for g in matches))
        return Decision(permitted,'permitted' if permitted else 'denied',state['revision'],root,until,
            principal.subject.id if trusted else None,principal.credential_digest if trusted else None,
            patient.id if patient_ok else None,self.store.source.key,action if type(action) is str and action in ACTIONS else None)

    def _audit_decision(self,decision,stamp):
        self._record(decision.principal_id or 'unverified','policy','t18:decision',None,
            {'root':decision.policy_hash,'revision':decision.revision,'observed_at':stamp,'allowed':decision.allowed,
             'target_digest':digest(canonical([decision.source_namespace,decision.patient_id,decision.action])),
             'credential_digest':decision.credential_digest})

    def decide(self,principal,patient,action):
        try:
            with self.store._legacy.atomic():
                state,root=self._state();now,stamp=self._time()
                result=self._decision(principal,patient,action,state,root,now);self._audit_decision(result,stamp)
                return result
        except Exception:raise PolicyError() from None

    def revalidate(self,decision,principal,patient,action):
        try:
            with self.store._legacy.atomic():
                state,root=self._state();now,stamp=self._time();fresh=self._decision(principal,patient,action,state,root,now)
                self._audit_decision(fresh,stamp)
                return bool(type(decision) is Decision and decision.allowed and fresh.allowed and decision.revision==fresh.revision
                    and decision.policy_hash==fresh.policy_hash and decision.principal_id==fresh.principal_id
                    and decision.credential_digest==fresh.credential_digest and decision.patient_id==fresh.patient_id
                    and decision.source_namespace==fresh.source_namespace and decision.action==fresh.action
                    and now is not None and now<decision.valid_until)
        except Exception:return False

    def _command(self,state,command,actor_id,now):
        require(type(command) is dict and type(command.get('op')) is str)
        op=command['op']
        fields={'grant':{'op','id','subject_kind','subject','patient','role','actions','effect','starts_at','expires_at'},
            'membership':{'op','id','member','team','starts_at','expires_at'},'revoke':{'op','kind','id'},
            'revoke_session':{'op','subject','session'},'disable':{'op','subject'}}
        require(op in fields and set(command)==fields[op])
        if op in {'grant','membership'}:
            token(command['id']);require(command['id'] not in state['grants'] and command['id'] not in state['memberships'])
            start,end=epoch(command['starts_at']),epoch(command['expires_at'])
            require(0<=start<end and end>now and end-start<=86400 and start<=now+86400)
        if op=='grant':
            p=command['patient'];kind=command['subject_kind'];subject=command['subject'];role=command['role'];actions=command['actions']
            require(type(p) is PatientIdentity and p.source.descriptor()==self.store.source.descriptor())
            require(type(kind) is str and kind in {'principal','team'});token(subject)
            require(type(role) is str and role in ROLES and type(actions) is list and 0<len(actions)<=len(ACTIONS))
            require(all(type(a) is str and a in ROLES[role] for a in actions) and len(set(actions))==len(actions))
            require(command['effect'] in {'allow','deny'})
            if kind=='principal':
                require(subject in state['accounts'] and subject!=actor_id)
                require((state['accounts'][subject]['kind']=='service')==(role=='service'))
            else:
                require(role!='service')
                # A manager may not manufacture their own clinical assignment
                # through an already scheduled or current team membership.
                require(not any(m['member']==actor_id and m['team']==subject and not m['revoked'] for m in state['memberships'].values()))
            row={k:command[k] for k in ['subject_kind','subject','role','effect']}
            row.update(patient_id=p.id,patient_local_id=p.local_id,actions=sorted(actions),starts_at=start,expires_at=end,revoked=False)
            state['grants'][command['id']]=row
            return {'op':op,'id':command['id'],**row}
        if op=='membership':
            member=command['member'];token(member);token(command['team'])
            require(member in state['accounts'] and state['accounts'][member]['kind']=='human' and member!=actor_id)
            row={'member':member,'team':command['team'],'starts_at':start,'expires_at':end,'revoked':False}
            state['memberships'][command['id']]=row
            return {'op':op,'id':command['id'],**row}
        if op=='revoke':
            require(type(command['kind']) is str and command['kind'] in {'grant','membership'});token(command['id'])
            rows=state['grants' if command['kind']=='grant' else 'memberships'];require(command['id'] in rows)
            require(not rows[command['id']]['revoked']);rows[command['id']]['revoked']=True
        else:
            token(command['subject']);require(command['subject'] in state['accounts'])
            if op=='disable':state['accounts'][command['subject']]['disabled']=True
            else:
                token(command['session']);key=digest(canonical([command['subject'],command['session']]))
                require(key not in state['revoked_sessions']);state['revoked_sessions'].append(key);state['revoked_sessions'].sort()
        return {k:(digest(v) if k=='session' else v) for k,v in command.items()}

    def apply(self,actor,commands,*,expected_revision,reason,provenance):
        denied=False;revision=None
        try:
            with self.store._legacy.atomic():
                state,root=self._state();now,stamp=self._time();original_revision=state['revision']
                account=self._account(actor,state,now)
                actor_id=actor.subject.id if verified_principal(actor,self.config) else 'unverified'
                try:
                    require(account is not None and account['manager'] and account['kind']=='human')
                    require(type(expected_revision) is int and expected_revision==original_revision)
                    require(type(commands) is list and 1<=len(commands)<=100);token(reason);token(provenance)
                    normalized=[self._command(state,c,actor_id,now) for c in commands]
                    require(len(state['grants'])<=2000 and len(state['memberships'])<=2000 and len(state['revoked_sessions'])<=2000)
                except (PolicyError,ValueError,TypeError,KeyError):denied=True
                if denied:
                    self._record(actor_id,'policy','t18:management_denied',None,
                        {'root':root,'revision':original_revision,'observed_at':stamp})
                else:
                    state['revision']+=1;revision=state['revision'];raw=canonical(state);new=digest(raw)
                    self.store._db.execute('INSERT INTO t18_objects VALUES(?,?)',(new,raw))
                    updated=self.store._db.execute('UPDATE t18_head SET revision=?,root=? WHERE singleton=1 AND revision=? AND root=?',(revision,new,original_revision,root))
                    require(updated.rowcount==1)
                    self._record(actor_id,'policy','t18:change',None,
                        {'root':new,'previous':root,'revision':revision,'observed_at':stamp,'config':self.config.id,
                         'commands_digest':digest(canonical(normalized)),'reason_digest':digest(reason),'provenance_digest':digest(provenance)})
            if denied:raise PolicyError()
            return revision
        except Exception:raise PolicyError() from None

    def enforce(self,principal,patient,action,operation):
        """Synthetic synchronous guard; output withheld until atomic audit commit.

        The decision audit INSERT precedes callback, but is tentative until outer
        commit. This is NOT a durable preaudit for external model/EHR side effects.
        T19 must establish that separate boundary before any such activation.
        """
        failed=False;result=None
        try:
            require(callable(operation))
            with self.store._legacy.atomic():
                state,root=self._state();now,stamp=self._time();decision=self._decision(principal,patient,action,state,root,now)
                self._audit_decision(decision,stamp)
                if not decision.allowed:failed=True
                else:
                    try:
                        with self.store._legacy.atomic():
                            result=operation()
                            payload=canonical(result);require(len(payload.encode('utf8'))<=512000)
                            result=json.loads(payload)  # No deferred stream/callback escapes.
                            post,post_root=self._state();post_now,post_stamp=self._time()
                            fresh=self._decision(principal,patient,action,post,post_root,post_now)
                            require(fresh.allowed and post_root==root and post['revision']==state['revision'])
                        self._record(decision.principal_id,'policy','t18:operation_completed',None,
                            {'root':root,'revision':state['revision'],'observed_at':post_stamp})
                    except Exception:
                        failed=True
                        _,stamp=self._time()
                        self._record(decision.principal_id,'policy','t18:operation_failed',None,
                            {'root':root,'revision':state['revision'],'observed_at':stamp})
            if failed:raise PolicyError()
            return result
        except Exception:raise PolicyError() from None
