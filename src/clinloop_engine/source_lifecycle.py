"""T17 synthetic-only source reconciliation; never clinical authorization.

Opaque server version labels are equality tokens, never clocks. Conservative
invalidation is sticky pending independently verified reconciliation (T18+).
Original facts and T09 snapshots are immutable; administrative state is separate.
"""
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
import json,sqlite3
from .coverage_context import CoverageContext, canonical_json, digest, owner
from .clinical_identity import _instant
from .instance_store import ResearchInstanceStore
from .instance_migration import require
from .research_pipeline import analyse_snapshot
from .research_worklist import ResearchWorklist, wire

_SUMMARY_READ=ContextVar('clinloop_lifecycle_summary_read',default=None)

NEGATIVE={'cancelled','canceled','entered-in-error','not-done','retracted','superseded'}
SCHEMA=(
 'CREATE TABLE IF NOT EXISTS t17_objects(digest TEXT PRIMARY KEY,payload TEXT NOT NULL)',
 'CREATE TABLE IF NOT EXISTS t17_batches(digest TEXT PRIMARY KEY,payload TEXT NOT NULL)',
 'CREATE TABLE IF NOT EXISTS t17_heads(patient TEXT PRIMARY KEY,digest TEXT NOT NULL,invalidated INTEGER NOT NULL CHECK(invalidated IN (0,1)))',
)

@dataclass(frozen=True)
class Transition:
    state:str
    invalidates_prior:bool
    allows_completion:bool=False


def classify_transition(previous,current,*,trusted_order=False):
    require(isinstance(current,dict) and type(trusted_order) is bool)
    if previous is None:return Transition('initial',current.get('status') in NEGATIVE)
    require(isinstance(previous,dict))
    require((previous.get('resourceType'),previous.get('id'))==(current.get('resourceType'),current.get('id')))
    if canonical_json(previous)==canonical_json(current):return Transition('duplicate',False)
    if previous.get('meta',{}).get('versionId')==current.get('meta',{}).get('versionId'):
        return Transition('conflict',True)
    status=current.get('status')
    if status in NEGATIVE:return Transition('retracted' if status in {'entered-in-error','retracted','superseded'} else 'cancelled',True)
    if trusted_order and status in {'corrected','amended'}:return Transition(status,True)
    return Transition('unknown',True)


def _resources(snapshot):
    return [n['data']['resource'] for n in snapshot['graph']['nodes'] if 'resource' in n['data']]


def _key(r):return r['resourceType']+'/'+r['id']
def _patient(r):
    value='Patient/'+r['id'] if r['resourceType']=='Patient' else owner(r)
    return value.split('/',1)[1] if value else None


def _setup(store):
    for statement in SCHEMA:store._db.execute(statement)


def _put(store,value):
    raw=canonical_json(value);key=digest(raw)
    old=store._db.execute('SELECT payload FROM t17_objects WHERE digest=?',(key,)).fetchone()
    require(old is None or old[0]==raw)
    store._db.execute('INSERT OR IGNORE INTO t17_objects VALUES(?,?)',(key,raw))
    return key


def _get(store,key):
    row=store._db.execute('SELECT payload FROM t17_objects WHERE digest=?',(key,)).fetchone()
    require(row is not None and digest(row[0])==key)
    return json.loads(row[0])


def reconcile_sources(store,resources,*,expected_heads,as_of,complete=False,extraction_profile='legacy'):
    """Atomic bounded supplied synthetic feed -> actual T05–T10 projection.

    ``complete`` is transport accounting, not clinical completeness. This API
    does not authenticate a hospital or create aliases. Unordered changes and
    conflicting revisions are retained/quarantined, not promoted to truth.
    """
    require(type(store) is ResearchInstanceStore and isinstance(resources,list) and 0<len(resources)<=5000)
    require(extraction_profile in {'legacy','s04'})
    require(type(complete) is bool and isinstance(expected_heads,dict) and 0<len(expected_heads)<=20)
    require(isinstance(as_of,datetime));as_of=_instant(as_of)
    require(len(canonical_json(resources).encode())<=32*1024*1024)
    # Full T04/T07 validation before any partition selection or SQL mutation.
    bundle={'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in resources]}
    CoverageContext.from_fhir(bundle,store.source)
    for patient in expected_heads:store._partition(patient)
    owners={}
    for r in resources:
        patient=_patient(r)
        require(patient is None or patient in expected_heads)
        if patient is not None:
            require(_key(r) not in owners or owners[_key(r)]==patient);owners[_key(r)]=patient
    raw_input=sorted({canonical_json(r) for r in resources})
    request=[store.source.descriptor(),raw_input,complete,extraction_profile,as_of.isoformat()]
    batch=digest(canonical_json(request))
    with store._legacy.atomic():
        _setup(store)
        for patient,head in expected_heads.items():require(store.head(patient)==head)
        # Existing ownership is authoritative. No reassignment mapping is inferred.
        for ref,patient in owners.items():
            old=store._db.execute('SELECT patient_id FROM t09_owners WHERE reference=?',(ref,)).fetchone()
            require(old is None or old[0]==patient)
        require(verify_lifecycle_integrity(store))
        old_batch=store._db.execute('SELECT payload FROM t17_batches WHERE digest=?',(batch,)).fetchone()
        if old_batch is not None:
            for patient in expected_heads:
                current=store._db.execute('SELECT digest FROM t17_heads WHERE patient=?',(patient,)).fetchone()
                require(current is not None and _get(store,current[0])['batch']==batch)
            return {**_get(store,old_batch[0]),'replayed':True}
        require(_put(store,request)==batch)
        receipts={}
        for patient in sorted(expected_heads):
            head=store.head(patient)
            journal=store._db.execute('SELECT digest,invalidated FROM t17_heads WHERE patient=?',(patient,)).fetchone()
            if journal:
                prior=_get(store,journal[0]);require(prior.get('extraction_profile','legacy')==extraction_profile);active={k:_get(store,v) for k,v in prior['active'].items()}
                invalidated=bool(journal[1]);blocked=set(prior.get('blocked',[]))
            else:
                active={_key(r):r for r in _resources(store.load(patient))} if head else {}
                invalidated=False;blocked=set()
            incoming={}
            for r in resources:
                if _patient(r)==patient or _patient(r) is None:
                    incoming.setdefault(_key(r),{})[canonical_json(r)]=r
            states={};originals=[]
            for ref,versions in sorted(incoming.items()):
                values=list(versions.values());originals.extend(_put(store,r) for r in values)
                if len(values)!=1:
                    states[ref]='conflict';active.pop(ref,None);blocked.add(ref);invalidated=True;continue
                current=values[0];prior=active.get(ref)
                decision=classify_transition(prior,current)
                # Quarantine any changed positive unless authoritative ordering is
                # supplied by a future qualified adapter. Hashes never stand in
                # for source version IDs. Negative claims remove current support.
                if ref in blocked or decision.state in {'conflict','unknown','corrected','amended','cancelled','retracted'} or current.get('status') in NEGATIVE:
                    active.pop(ref,None);blocked.add(ref);invalidated=True
                else:active[ref]=current
                states[ref]=decision.state
            absent=set(active)-set(incoming)
            if absent:
                invalidated=True
                # Missing evidence is not deletion. Retained in CAS + history,
                # but cannot continue to authorize current graph support.
                for ref in absent:active.pop(ref);blocked.add(ref)
            if not complete:invalidated=True
            require('Patient/'+patient in active)
            selected=list(active.values())
            snapshot=analyse_snapshot({'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in selected]},store.source,patient,as_of=as_of,source_complete=complete,extraction_profile=extraction_profile)
            sid=store.ingest(snapshot,expected_head=head)
            state={'schema':'clinloop.t17.lifecycle.v1','patient':patient,'source':store.source.descriptor(),
                'previous':journal[0] if journal else None,'batch':batch,'snapshot_id':sid,
                'active':{k:_put(store,v) for k,v in sorted(active.items())},'originals':sorted(set(originals)),
                'states':states,'blocked':sorted(blocked),'absent_evidence':sorted(absent),'transport_complete':complete,
                'invalidated':invalidated,'clinical_use_authorized':False,'authorizes_closure':False}
            if extraction_profile!='legacy':state['extraction_profile']=extraction_profile
            key=_put(store,state)
            store._db.execute('INSERT INTO t17_heads VALUES(?,?,?) ON CONFLICT(patient) DO UPDATE SET digest=excluded.digest,invalidated=excluded.invalidated',(patient,key,int(invalidated)))
            receipts[patient]={'head_snapshot_id':sid,'lifecycle_head':key,'invalidated':invalidated,'states':states}
        result={'schema':'clinloop.t17.receipt.v1','batch':batch,'patients':receipts,'replayed':False,'clinical_use_authorized':False,'authorizes_closure':False}
        store._db.execute('INSERT INTO t17_batches VALUES(?,?)',(batch,_put(store,result)))
        store._legacy._audit('offline-research','research','t17:reconciliation',None,result)
        return result


def verify_lifecycle_integrity(store):
    """Hash/CAS/source/patient/history checks; no clinical recomputation."""
    require(type(store) is ResearchInstanceStore)
    try:
        with store._reading():
            require(store._legacy.verify_audit_chain())
            audits={}
            for row in store._db.execute("SELECT detail FROM audit_log WHERE action='t17:reconciliation' ORDER BY id"):
                receipt=json.loads(row[0]);require(receipt.pop('source_identity')==store.source.descriptor())
                require(receipt['batch'] not in audits);audits[receipt['batch']]=receipt
            tables={row[0] for row in store._db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('t17_heads','t17_batches','t17_objects')")}
            if not tables:return not audits
            require(tables=={'t17_heads','t17_batches','t17_objects'})
            require({row[0] for row in store._db.execute('SELECT digest FROM t17_batches')}==set(audits))
            for row in store._db.execute('SELECT digest,payload FROM t17_objects'):
                require(digest(row[1])==row[0])
            terminal={};parents=set()
            for row in store._db.execute('SELECT digest,payload FROM t17_batches'):
                receipt=_get(store,row[1]);require(receipt['batch']==row[0] and canonical_json(receipt)==canonical_json(audits[row[0]]))
                request=_get(store,row[0]);require(request[0]==store.source.descriptor())
                for patient,entry in receipt['patients'].items():
                    state=_get(store,entry['lifecycle_head'])
                    require(state['patient']==patient and state['batch']==row[0])
                    terminal[entry['lifecycle_head']]=patient
                    if state['previous'] is not None:parents.add(state['previous'])
            actual={key:patient for patient,key in store._db.execute('SELECT patient,digest FROM t17_heads')}
            require(actual=={key:patient for key,patient in terminal.items() if key not in parents})
            for patient,key,invalidated in store._db.execute('SELECT patient,digest,invalidated FROM t17_heads'):
                state=_get(store,key)
                require(type(state['invalidated']) is bool and state['invalidated'] is bool(invalidated))
                require(state['snapshot_id']==store.head(patient))
                visited=set()
                while key is not None:
                    require(key not in visited and len(visited)<5000);visited.add(key)
                    state=_get(store,key)
                    require(state['patient']==patient and state['source']==store.source.descriptor())
                    require(store.load(patient,state['snapshot_id']) is not None)
                    for ref,obj in state['active'].items():
                        resource=_get(store,obj);require(_key(resource)==ref and _patient(resource) in {patient,None})
                    for obj in state['originals']:_get(store,obj)
                    key=state['previous']
            return True
    except (ValueError,KeyError,TypeError,IndexError,sqlite3.DatabaseError):return False


class LifecycleWorklist(ResearchWorklist):
    """One backend authority; obsolete coverage stays explicitly historical."""
    def _lifecycle(self,patient):
        require(verify_lifecycle_integrity(self.store))
        if self.store._db.execute("SELECT 1 FROM sqlite_master WHERE name='t17_heads'").fetchone() is None:return None
        row=self.store._db.execute('SELECT digest,invalidated FROM t17_heads WHERE patient=?',(patient,)).fetchone()
        if row:
            state=_get(self.store,row[0])
            require(state['invalidated'] is bool(row[1]) and state['snapshot_id']==self.store.head(patient))
        return row

    def _view(self,patient):
        row=self._lifecycle(patient)
        scope=_SUMMARY_READ.get()
        if scope is not None and scope['owner'] is self and scope['patient']==patient:
            scope['row']=row
        return digest(canonical_json([super()._view(patient),list(row) if row else None]))

    def summary(self,patient_id,*,cursor=None,limit=10):
        with self.store._reading():
            # A dynamic call scope, never a cache: _view always verifies anew.
            scope={'owner':self,'patient':patient_id}
            token=_SUMMARY_READ.set(scope)
            try:
                result=super().summary(patient_id,cursor=cursor,limit=limit)
                require('row' in scope)
                row=scope['row']
            finally:
                _SUMMARY_READ.reset(token)
            ever_supported={r[0] for r in self.store._db.execute("SELECT DISTINCT obligation_id FROM t09_assessments WHERE partition=? AND status='supported'",(self.store._partition(patient_id),))}
            for item in result['items']:
                if item['historical_only'] or row and row[1]:
                    item['historical_coverage_status']=item['coverage_status']
                    item['coverage_status']='unresolved'
                    item['covered_mentions']=[]
                    item['missing_mentions']=item['target_mention_ids'][:]
                    item['reasons']=sorted(set(item['reasons'])|{'source_lifecycle_requires_reconciliation'})
                    item['support_current']=False
                    item['requires_reassessment']=True
                    item['reopened_for_review']=item['obligation_id'] in ever_supported
                else:item['support_current']=True
            wire(result);return result


def reconcile_epic_export(client,store,*,expected_heads,as_of):
    """Opt-in synthetic bridge. Successful complete staging precedes all writes.

    Resource/profile coverage remains explicitly limited by negotiation. No
    production route, legacy worklist/mirror or sync cursor is changed.
    """
    from .epic_profile import EpicBulkFHIRClient
    require(type(store) is ResearchInstanceStore and isinstance(client,EpicBulkFHIRClient))
    require(client.source_identity.descriptor()==store.source.descriptor())
    client.bind(store._legacy)
    with client.staged_changes(as_of.isoformat()) as staged:
        require(staged.patients==set(expected_heads))
        rows=[resource for _,_,_,resource in staged.rows()]
        result=reconcile_sources(store,rows,expected_heads=expected_heads,as_of=as_of,complete=True)
        return {**result,'negotiated_types':list(client.profile.resource_types),
                'unsupported_profile_types':list(client.profile.unsupported),
                'clinical_document_completeness':'unknown'}
