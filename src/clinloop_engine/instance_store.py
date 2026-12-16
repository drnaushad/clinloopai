"""T09 additive SQLite research persistence, never clinical completion logic.

Uses LoopStore's existing write lock, nested transactions and audit chain.
No active runtime imports this module. Source configuration is out of band;
restored JSON remains read-only evidence, not an activated T08 snapshot.
"""
from __future__ import annotations
from contextlib import closing,contextmanager
from datetime import datetime
import json,sqlite3,math
from .loop_store import LoopStore
from .source_identity import SourceIdentity
from .clinical_identity import PatientIdentity
from .coverage_context import canonical_json,digest,owner
from .research_pipeline import ResearchSnapshot
from .research_graph import validate_graph,FIELDS
from .instance_migration import VERSION,PersistenceError,require,readonly,SCHEMA

STATES={'new','acknowledged','deferred','needs_review'}

def object_hash(payload):return digest('clinloop.t09.object.v1:'+payload)

def _validate_typed_data(data):
    """Validate internal T08/CAS data without accepting an uploaded JSON packet.

    T08's model-JSON reader retains its unchanged 512KB effective limit. Actual
    ResearchSnapshot objects and hash-checked CAS reconstructions are a distinct
    typed boundary, bounded here to20MB and checked by the full T08 validator.
    No dictionary/string is accepted by ingest; no result becomes publishable.
    """
    require(len(canonical_json(data).encode('utf-8'))<=20000000)
    validate_graph(data)


class ResearchInstanceStore:
    """One source-bound copied database; all keys additionally patient-scoped."""
    def __init__(self,path: str,source: SourceIdentity):
        require(type(source) is SourceIdentity)
        with closing(readonly(path)) as db:
            try:
                meta=db.execute('SELECT version,namespace,institution,source FROM t09_meta WHERE singleton=1').fetchone()
                require(meta==(VERSION,source.key,source.institution,source.source))
                # Validate the entire versioned schema before LoopStore opens it.
                for statement in SCHEMA:
                    name=statement.split('(')[0].split()[2]
                    row=db.execute('SELECT sql FROM sqlite_master WHERE name=?',(name,)).fetchone()
                    require(row is not None and row[0]==statement)
            except sqlite3.DatabaseError:raise PersistenceError() from None
        self.source=source;self._legacy=LoopStore(path,source_identity=source);self._db=self._legacy._db;self._lock=self._legacy._lock
        self._db.execute('PRAGMA foreign_keys=ON')
        try:require(self.verify_integrity())
        except BaseException:self.close();raise
    def close(self):
        """Close this connection, never a clinical loop."""
        with self._lock:self._db.close()
    def _partition(self,patient_id):return PatientIdentity(self.source,patient_id).id
    def _put(self,partition,value):
        """Immutable content-addressed JSON DAG. Small values remain inline.

        Graph nodes and rows are shared even when small; large repeated strings
        (e.g. exact source facts) are stored once per patient compartment.
        """
        def token(v):
            encoded=canonical_json(v)
            shared=isinstance(v,dict) and ('obligation_id' in v or {'id','kind','data'}<=set(v))
            return ['r',self._put(partition,v)] if len(encoded.encode())>=1024 or shared else ['v',v]
        if isinstance(value,dict):payload={'type':'object','value':[[k,token(v)] for k,v in sorted(value.items())]}
        elif isinstance(value,list):payload={'type':'array','value':[token(v) for v in value]}
        else:payload={'type':'value','value':value}
        encoded=canonical_json(payload);key=object_hash(encoded)
        old=self._db.execute('SELECT payload FROM t09_objects WHERE partition=? AND digest=?',(partition,key)).fetchone()
        require(old is None or old[0]==encoded)
        if old is None:self._db.execute('INSERT INTO t09_objects VALUES(?,?,?)',(partition,key,encoded))
        return key
    def _get(self,partition,key):
        # Reparse eliminates internal memo aliases from returned writable values.
        return json.loads(canonical_json(self._walk_object(partition,key,materialize=True)))

    def _verify_object(self,partition,key,*,fields=()):
        """Fresh bounded CAS traversal without constructing an off-page value.

        Shares the materializer's grammar/hash/depth/reference-budget checks.
        No result or authority survives this call or its SQLite read snapshot.
        """
        self._walk_object(partition,key,materialize=False,fields=fields)

    def _walk_object(self,partition,key,*,materialize,fields=()):
        memo={};visiting=set();budget=[200000]
        def constant(value):
            raise ValueError('Research persistence requires reconciliation')
        def finite_number(value):
            number=float(value);require(math.isfinite(number));return number
        def get(id,depth=0):
            require(depth<=96 and budget[0]>0 and id not in visiting);budget[0]-=1
            if id in memo:return memo[id]
            row=self._db.execute('SELECT payload FROM t09_objects WHERE partition=? AND digest=?',(partition,id)).fetchone()
            require(row is not None and object_hash(row[0])==id)
            value=json.loads(row[0],parse_constant=constant,parse_float=finite_number);visiting.add(id)
            def decode(t):
                require(isinstance(t,list) and len(t)==2 and t[0] in {'r','v'})
                return get(t[1],depth+1) if t[0]=='r' else t[1]
            if value['type']=='object':
                require(all(isinstance(k,str) for k,v in value['value']))
                require(len({k for k,v in value['value']})==len(value['value']))
                if id==key:require(set(fields)<={k for k,v in value['value']})
                if materialize:out={k:decode(v) for k,v in value['value']}
                else:
                    for k,v in value['value']:decode(v)
                    out=None
            elif value['type']=='array':
                require(id!=key or not fields)
                if materialize:out=[decode(v) for v in value['value']]
                else:
                    for v in value['value']:decode(v)
                    out=None
            else:
                require(value['type']=='value' and (id!=key or not fields))
                out=value['value'] if materialize else None
            visiting.remove(id);memo[id]=out;return out
        return get(key)
    @contextmanager
    def _reading(self):
        """One consistent SQLite read snapshot even during another writer."""
        with self._lock:
            outer=not self._db.in_transaction
            if outer:self._db.execute('BEGIN')
            try:yield
            finally:
                if outer:self._db.rollback()
    def head(self,patient_id):
        with self._lock:
            row=self._db.execute('SELECT snapshot_id FROM t09_heads WHERE partition=?',(self._partition(patient_id),)).fetchone()
            return row[0] if row else None
    def history(self,patient_id):
        with self._lock:return [dict(r) for r in self._db.execute('SELECT snapshot_id,as_of,parent_id FROM t09_snapshots WHERE partition=? ORDER BY seq',(self._partition(patient_id),))]
    def load(self,patient_id,snapshot_id=None):
        """Exact read-only T08 data round trip; never a ResearchSnapshot object."""
        partition=self._partition(patient_id)
        with self._reading():
            sid=snapshot_id if snapshot_id is not None else self.head(patient_id)
            row=self._db.execute('SELECT root FROM t09_snapshots WHERE partition=? AND snapshot_id=?',(partition,sid)).fetchone();require(row is not None)
            data=self._get(partition,row[0]);_validate_typed_data(data);require(data['snapshot_id']==sid and data['patient_identity']==partition and data['source_namespace']==self.source.key)
            return data
    def ingest(self,snapshot: ResearchSnapshot,*,expected_head: str | None):
        """Atomic CAS append. Replay never rewinds head or resets workflows."""
        require(type(snapshot) is ResearchSnapshot)
        data=snapshot.to_dict();_validate_typed_data(data);patient=data['patient_id'];partition=self._partition(patient);sid=data['snapshot_id']
        require(data['source_namespace']==self.source.key and data['patient_identity']==partition)
        with self._legacy.atomic():
            existing=self._db.execute('SELECT root FROM t09_snapshots WHERE partition=? AND snapshot_id=?',(partition,sid)).fetchone()
            if existing:
                require(self._get(partition,existing[0])==data);return sid
            previous=self.head(patient);require(previous==expected_head)
            if previous:
                prior=self._db.execute('SELECT as_of FROM t09_snapshots WHERE partition=? AND snapshot_id=?',(partition,previous)).fetchone()
                require(datetime.fromisoformat(data['as_of'])>=datetime.fromisoformat(prior[0]))
            nodes={n['id']:n for n in data['graph']['nodes']};documents={}
            resources=[n['data']['resource'] for n in nodes.values() if 'resource' in n['data']]
            self._legacy.validate_resources(resources)
            for r in resources:
                reference=r['resourceType']+'/'+r['id'];version=r.get('meta',{}).get('versionId') or '';claim=digest(canonical_json(r))
                old=self._db.execute('SELECT digest FROM t09_resources WHERE reference=? AND version=?',(reference,version)).fetchone()
                require(old is None or old[0]==claim)
                self._db.execute('INSERT OR IGNORE INTO t09_resources VALUES(?,?,?)',(reference,version,claim))
                patient_ref='Patient/'+r['id'] if r['resourceType']=='Patient' else owner(r)
                if patient_ref:
                    require(patient_ref=='Patient/'+patient)
                    old=self._db.execute('SELECT patient_id FROM t09_owners WHERE reference=?',(reference,)).fetchone();require(old is None or old[0]==patient)
                    self._db.execute('INSERT OR IGNORE INTO t09_owners VALUES(?,?)',(reference,patient))
            for n in nodes.values():
                if n['kind']=='DocumentRevision':
                    doc=nodes[n['data']['document']['record_id']];ref=nodes[doc['data']['reference']['record_id']]['data']['reference']
                    documents.setdefault(ref,set()).add(n['id'])
            for doc,revisions in documents.items():
                seen={r[0] for r in self._db.execute('SELECT revision_id FROM t09_revisions WHERE partition=? AND document=?',(partition,doc))}
                current={r[0] for r in self._db.execute('SELECT revision_id FROM t09_revisions WHERE partition=? AND document=? AND snapshot_id=?',(partition,doc,previous))}
                require(not seen or not revisions<=seen or bool(revisions&current))
            root=self._put(partition,data)
            self._db.execute('INSERT INTO t09_snapshots(partition,snapshot_id,as_of,parent_id,root) VALUES(?,?,?,?,?)',(partition,sid,data['as_of'],previous,root))
            for n in nodes.values():
                if n['kind'] not in FIELDS:continue
                payload=self._put(partition,n);old=self._db.execute('SELECT payload FROM t09_records WHERE partition=? AND record_id=?',(partition,n['id'])).fetchone()
                require(old is None or old[0]==payload)
                self._db.execute('INSERT OR IGNORE INTO t09_records VALUES(?,?,?)',(partition,n['id'],payload))
            for row in data['detector']['rows']:
                oid=row['obligation_id'];definition=self._put(partition,nodes[oid]);old=self._db.execute('SELECT definition FROM t09_instances WHERE partition=? AND obligation_id=?',(partition,oid)).fetchone();require(old is None or old[0]==definition)
                self._db.execute('INSERT OR IGNORE INTO t09_instances VALUES(?,?,?,?,?)',(partition,oid,row['rule_id'],row['required_milestone'],definition))
                self._db.execute('INSERT INTO t09_assessments VALUES(?,?,?,?,?)',(partition,sid,oid,row['status'],self._put(partition,row)))
                self._db.execute("INSERT OR IGNORE INTO t09_workflow VALUES(?,?,'new',0,'offline-research','')",(partition,oid))
            for doc,revisions in documents.items():
                for revision in sorted(revisions):self._db.execute('INSERT INTO t09_revisions VALUES(?,?,?,?)',(partition,sid,doc,revision))
            self._db.execute('INSERT INTO t09_heads VALUES(?,?,?) ON CONFLICT(partition) DO UPDATE SET snapshot_id=excluded.snapshot_id',(partition,patient,sid))
            self._legacy._audit('offline-research','research','t09:snapshot',None,{'partition':partition,'snapshot_id':sid,'parent_id':previous,'root':root,'clinical_use_authorized':False})
        return sid
    def workflow(self,patient_id,obligation_id):
        with self._lock:
            row=self._db.execute('SELECT state,version,actor,reason FROM t09_workflow WHERE partition=? AND obligation_id=?',(self._partition(patient_id),obligation_id)).fetchone();require(row is not None);return dict(row)
    def set_workflow(self,patient_id,obligation_id,state,*,expected_version:int,actor:str,reason:str):
        require(state in STATES and type(expected_version) is int and isinstance(actor,str) and 0<len(actor)<=128 and isinstance(reason,str) and 0<len(reason)<=2048)
        partition=self._partition(patient_id)
        with self._legacy.atomic():
            current=self.workflow(patient_id,obligation_id);require(current['version']==expected_version)
            version=expected_version+1
            self._db.execute('UPDATE t09_workflow SET state=?,version=?,actor=?,reason=? WHERE partition=? AND obligation_id=?',(state,version,actor,reason,partition,obligation_id))
            self._legacy._audit(actor,'research','t09:workflow',None,{'partition':partition,'obligation_id':obligation_id,'state':state,'version':version,'reason_hash':digest(reason),'clinical_use_authorized':False})
        return version
    def legacy_links(self):
        with self._lock:return [dict(r) for r in self._db.execute('SELECT * FROM t09_legacy_links ORDER BY legacy_key')]
    def relate(self,patient_id,old_id,new_id,kind,*,evidence_ref,actor):
        require(kind in {'supersedes','amends','unchanged_target'} and old_id!=new_id and isinstance(actor,str) and 0<len(actor)<=128 and isinstance(evidence_ref,str) and '/_history/' in evidence_ref)
        partition=self._partition(patient_id)
        with self._legacy.atomic():
            for oid in (old_id,new_id):self.workflow(patient_id,oid)
            # Exact versioned resource must occur in the stored patient history.
            reference,version=evidence_ref.split('/_history/')
            known=False
            for item in self.history(patient_id):
                data=self.load(patient_id,item['snapshot_id'])
                known=known or any(n['data'].get('reference')==reference and n['data'].get('version')==version for n in data['graph']['nodes'] if 'resource' in n['data'])
            require(known)
            relation_id=digest(canonical_json([partition,old_id,new_id,kind,evidence_ref]))
            old=self._db.execute('SELECT * FROM t09_relations WHERE partition=? AND relation_id=?',(partition,relation_id)).fetchone()
            if old:return dict(old)
            self._db.execute("INSERT INTO t09_relations VALUES(?,?,?,?,?,?,?,'source_asserted')",(partition,relation_id,old_id,new_id,kind,evidence_ref,actor))
            self._legacy._audit(actor,'research','t09:relation',None,{'partition':partition,'relation_id':relation_id,'clinical_use_authorized':False})
            return dict(self._db.execute('SELECT * FROM t09_relations WHERE partition=? AND relation_id=?',(partition,relation_id)).fetchone())
    def relations(self,patient_id):
        with self._lock:return [dict(r) for r in self._db.execute('SELECT * FROM t09_relations WHERE partition=? ORDER BY relation_id',(self._partition(patient_id),))]
    def verify_integrity(self):
        """Replay indexes and audit against immutable snapshots, not closure logic.

        No signature or external trusted anchor: whole-DB rewrite/tail truncation
        with all anchors rewritten cannot be excluded by an internal hash chain.
        """
        try:
            with self._reading():
                require(self._legacy.verify_audit_chain() and self._db.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not self._db.execute('PRAGMA foreign_key_check').fetchall())
                # Check every object, including unreferenced objects, without
                # repeatedly expanding every subtree (which is quadratic).
                object_rows={(r['partition'],r['digest']):r['payload'] for r in self._db.execute('SELECT * FROM t09_objects')}
                for (partition,key),payload in object_rows.items():
                    require(object_hash(payload)==key);obj=json.loads(payload)
                    require(set(obj)=={'type','value'} and obj['type'] in {'object','array','value'})
                    tokens=[v for k,v in obj['value']] if obj['type']=='object' else obj['value'] if obj['type']=='array' else []
                    for token in tokens:
                        require(isinstance(token,list) and len(token)==2 and token[0] in {'r','v'})
                        if token[0]=='r':require((partition,token[1]) in object_rows)
                heads={};records={};instances={};revisions=set();resources={};owners={};snapshots=[];assessments={}
                for stored in self._db.execute('SELECT * FROM t09_snapshots ORDER BY seq'):
                    partition=stored['partition'];data=self._get(partition,stored['root']);_validate_typed_data(data);sid=data['snapshot_id']
                    require(sid==stored['snapshot_id'] and partition==data['patient_identity'] and data['source_namespace']==self.source.key and data['as_of']==stored['as_of'])
                    require(stored['parent_id']==heads.get(partition,{}).get('snapshot_id'))
                    if partition in heads:require(datetime.fromisoformat(data['as_of'])>=datetime.fromisoformat(heads[partition]['as_of']))
                    heads[partition]={'snapshot_id':sid,'patient_id':data['patient_id'],'as_of':data['as_of']}
                    snapshots.append({'partition':partition,'snapshot_id':sid,'parent_id':stored['parent_id'],'root':stored['root'],'clinical_use_authorized':False})
                    nodes={n['id']:n for n in data['graph']['nodes']}
                    for n in nodes.values():
                        key=(partition,n['id'])
                        if n['kind'] in FIELDS:
                            require(key not in records or records[key]==n);records[key]=n
                        if n['kind']=='DocumentRevision':
                            doc=nodes[n['data']['document']['record_id']];ref=nodes[doc['data']['reference']['record_id']]['data']['reference'];revisions.add((partition,sid,ref,n['id']))
                        resource=n['data'].get('resource')
                        if resource is not None:
                            ref=resource['resourceType']+'/'+resource['id'];ver=resource.get('meta',{}).get('versionId') or '';claim=digest(canonical_json(resource));resource_key=(ref,ver)
                            require(resource_key not in resources or resources[resource_key]==claim);resources[resource_key]=claim
                            person='Patient/'+resource['id'] if resource['resourceType']=='Patient' else owner(resource)
                            if person:
                                require(person=='Patient/'+data['patient_id']);require(ref not in owners or owners[ref]==data['patient_id']);owners[ref]=data['patient_id']
                    for row in data['detector']['rows']:
                        key=(partition,row['obligation_id']);node=nodes[row['obligation_id']]
                        expected=(row['rule_id'],row['required_milestone'],node)
                        require(key not in instances or instances[key]==expected);instances[key]=expected
                        assessments[(partition,sid,row['obligation_id'])]=row
                actual_heads={r['partition']:(r['patient_id'],r['snapshot_id']) for r in self._db.execute('SELECT * FROM t09_heads')}
                require(actual_heads=={p:(h['patient_id'],h['snapshot_id']) for p,h in heads.items()})
                actual_records={(r['partition'],r['record_id']):self._get(r['partition'],r['payload']) for r in self._db.execute('SELECT * FROM t09_records')};require(actual_records==records)
                actual_instances={(r['partition'],r['obligation_id']):(r['rule_id'],r['milestone'],self._get(r['partition'],r['definition'])) for r in self._db.execute('SELECT * FROM t09_instances')};require(actual_instances==instances)
                actual_assessments={}
                for row in self._db.execute('SELECT * FROM t09_assessments'):
                    data=self._get(row['partition'],row['payload']);require(data['status']==row['status']);actual_assessments[(row['partition'],row['snapshot_id'],row['obligation_id'])]=data
                require(actual_assessments==assessments)
                require({tuple(r) for r in self._db.execute('SELECT * FROM t09_revisions')}==revisions)
                require({(r['reference'],r['version']):r['digest'] for r in self._db.execute('SELECT * FROM t09_resources')}==resources)
                require({r['reference']:r['patient_id'] for r in self._db.execute('SELECT * FROM t09_owners')}==owners)
                audit=list(self._db.execute("SELECT actor,action,detail FROM audit_log WHERE action GLOB 't09:*' ORDER BY id"))
                require([json.loads(r['detail']) for r in audit if r['action']=='t09:snapshot']==[{**s,'source_identity':self.source.descriptor()} for s in snapshots])
                events={};relation_events={}
                for row in audit:
                    detail=json.loads(row['detail'])
                    if row['action']=='t09:workflow':
                        key=(detail['partition'],detail['obligation_id']);require(key in instances and detail['state'] in STATES and detail['version']==events.get(key,{}).get('version',0)+1)
                        events[key]={**detail,'actor':row['actor']}
                    elif row['action']=='t09:relation':relation_events[(detail['partition'],detail['relation_id'])]=row['actor']
                workflows={(r['partition'],r['obligation_id']):r for r in self._db.execute('SELECT * FROM t09_workflow')};require(set(workflows)==set(instances))
                for key,row in workflows.items():
                    event=events.get(key)
                    if event:require(all(row[k]==event[k] for k in ('state','version','actor')) and digest(row['reason'])==event['reason_hash'])
                    else:require(row['state']=='new' and row['version']==0 and row['actor']=='offline-research' and row['reason']=='')
                actual_relations={}
                for row in self._db.execute('SELECT * FROM t09_relations'):
                    require(row['status']=='source_asserted' and row['kind'] in {'supersedes','amends','unchanged_target'} and row['old_id']!=row['new_id'])
                    require((row['partition'],row['old_id']) in instances and (row['partition'],row['new_id']) in instances)
                    require(row['relation_id']==digest(canonical_json([row['partition'],row['old_id'],row['new_id'],row['kind'],row['evidence_ref']])))
                    actual_relations[(row['partition'],row['relation_id'])]=row['actor']
                require(actual_relations==relation_events)
                migrations=[json.loads(r['detail']) for r in audit if r['action']=='t09:migration'];require(len(migrations)==1)
                meta=self._db.execute('SELECT * FROM t09_meta WHERE singleton=1').fetchone();require(meta['version']==VERSION and meta['namespace']==self.source.key and meta['institution']==self.source.institution and meta['source']==self.source.source)
                migration=migrations[0];require(migration['preimage']==meta['preimage'] and migration['preimage_hash']==meta['preimage_hash'] and migration['schema_version']==VERSION)
                legacy=[tuple(r) for r in self._db.execute('SELECT legacy_key,patient_id,obligation_id,status FROM t09_legacy_links ORDER BY legacy_key')]
                require(digest(canonical_json(legacy))==migration['legacy_links_hash'])
                for key,patient,oid,status in legacy:
                    require(oid is None and status=='unresolved' and self._db.execute('SELECT patient_id FROM loops WHERE loop_key=?',(key,)).fetchone()[0]==patient)
            return True
        except (ValueError,TypeError,KeyError,sqlite3.DatabaseError,RecursionError,IndexError):return False
