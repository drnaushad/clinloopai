"""T10 data-only projection of T09 research history; no clinical recomputation.

This adapter is not authorization. Only the separate synthetic preview consumes
it; it must never be registered with production APIs or worklists.
"""
from __future__ import annotations
import base64
import hashlib
import json
from collections import OrderedDict
from .coverage_context import canonical_json,digest
from .instance_store import ResearchInstanceStore,STATES

MAX_WIRE=512000

class WorklistError(ValueError):
    def __init__(self,code='invalid'):
        self.code=code
        super().__init__('Research request requires review')

def require(ok,code='invalid'):
    if not ok:raise WorklistError(code)

def identifier(value):
    require(isinstance(value,str) and 0<len(value)<=512)
    return value

def wire(value):
    """Count actual escaped UTF8 bytes, including envelope, never truncate."""
    raw=json.dumps(value,allow_nan=False).encode('utf8')
    require(len(raw)<=MAX_WIRE,'oversized')
    return raw

class ResearchWorklist:
    def __init__(self,store:ResearchInstanceStore):
        require(type(store) is ResearchInstanceStore)
        self.store=store
        # Immutable, validated original snapshots only; bounded aggregate cache.
        self._evidence_cache=OrderedDict()
        self._cache_bytes=0

    def _base(self,patient,kind):
        identifier(patient)
        partition=self.store._partition(patient)
        return {'schema':'clinloop.t10.'+kind+'.v1','patient_id':patient,
                'patient_identity':partition,'source_namespace':self.store.source.key,
                'clinical_use_authorized':False,'authorizes_closure':False}

    def _view(self,patient):
        partition=self.store._partition(patient)
        workflows=[list(r) for r in self.store._db.execute(
            'SELECT obligation_id,version FROM t09_workflow WHERE partition=? ORDER BY obligation_id',(partition,))]
        relations=[list(r) for r in self.store._db.execute('SELECT relation_id,status FROM t09_relations WHERE partition=? ORDER BY relation_id',(partition,))]
        return digest(canonical_json([self.store.source.key,partition,self.store.head(patient),workflows,relations]))

    def _page(self,base,items,*,kind,oid,cursor,limit,project=None):
        require(type(limit) is int and 1<=limit<=100)
        binding=[base['patient_identity'],base['view_id'],kind,oid,limit]
        offset=0
        if cursor is not None:
            require(isinstance(cursor,str) and len(cursor)<2048)
            try:
                token=json.loads(base64.b64decode(cursor,validate=True))
                require(set(token)=={'offset','binding','checksum'})
                offset=token['offset'];require(type(offset) is int and 0<offset<len(items))
                require(token['binding']==binding,'stale')
                require(token['checksum']==digest(canonical_json([binding,offset])))
            except (ValueError,TypeError,KeyError):raise WorklistError('stale') from None
        selected=items[offset:offset+limit]
        next_at=offset+len(selected)
        if project is not None:selected=[project(item) for item in selected]
        token=None if next_at>=len(items) else base64.b64encode(canonical_json(
            {'offset':next_at,'binding':binding,'checksum':digest(canonical_json([binding,next_at]))}).encode()).decode()
        result={**base,'items':selected,'total':len(items),'next_cursor':token}
        wire(result)
        return result

    def _rows(self,patient,oid=None):
        partition=self.store._partition(patient)
        query='''SELECT a.obligation_id,a.snapshot_id,a.payload,s.seq,s.as_of
                 FROM t09_assessments a JOIN t09_snapshots s
                 ON s.partition=a.partition AND s.snapshot_id=a.snapshot_id
                 WHERE a.partition=?'''
        args=[partition]
        if oid is not None:query+=' AND a.obligation_id=?';args.append(oid)
        return self.store._db.execute(query+' ORDER BY s.seq,a.obligation_id',args).fetchall()

    def summary(self,patient_id,*,cursor=None,limit=10):
        require(type(limit) is int and 1<=limit<=100)
        with self.store._reading():
            base=self._base(patient_id,'worklist');base.update(view_id=self._view(patient_id),head_snapshot_id=self.store.head(patient_id))
            latest={};counts={}
            for r in self._rows(patient_id):latest[r['obligation_id']]=r;counts[r['obligation_id']]=counts.get(r['obligation_id'],0)+1
            items=sorted(latest.items());workflows={}
            fields=('obligation_id','rule_id','required_milestone','required_action','deadline','quality_state','report_revision','covered_mentions','missing_mentions','reasons','finding_ids','required_mentions','status')
            for oid,r in items:
                self.store._verify_object(base['patient_identity'],r['payload'],fields=fields)
                workflows[oid]=self.store.workflow(patient_id,oid)
            def project(entry):
                oid,r=entry
                row=self.store._get(base['patient_identity'],r['payload'])
                historical=r['snapshot_id']!=base['head_snapshot_id']
                item={k:row[k] for k in ['obligation_id','rule_id','required_milestone','required_action','deadline','quality_state','report_revision','covered_mentions','missing_mentions','reasons','finding_ids']}
                item.update(target_mention_ids=row['required_mentions'],coverage_status=row['status'],
                            workflow=workflows[oid],latest_snapshot_id=r['snapshot_id'],
                            history_count=counts[oid],historical_only=historical,
                            historical_context='absent_from_current_snapshot_identity_unresolved' if historical else None,as_of=r['as_of'])
                return item
            return self._page(base,items,kind='summary',oid=None,cursor=cursor,limit=limit,project=project)

    def history(self,patient_id,obligation_id,*,view_id,cursor=None,limit=10):
        identifier(obligation_id);identifier(view_id)
        with self.store._reading():
            base=self._base(patient_id,'history');base.update(view_id=self._view(patient_id),head_snapshot_id=self.store.head(patient_id))
            require(view_id==base['view_id'],'stale')
            rows=self._rows(patient_id,obligation_id);require(rows)
            for r in rows:
                self.store._verify_object(base['patient_identity'],r['payload'],fields=('status','report_revision'))
            def project(r):
                row=self.store._get(base['patient_identity'],r['payload'])
                return {'snapshot_id':r['snapshot_id'],'as_of':r['as_of'],'coverage_status':row['status'],'report_revision':row['report_revision']}
            return self._page(base,rows,kind='history',oid=obligation_id,cursor=cursor,limit=limit,project=project)

    def relations(self,patient_id,*,view_id,cursor=None,limit=10):
        with self.store._reading():
            base=self._base(patient_id,'relations');base.update(view_id=self._view(patient_id),head_snapshot_id=self.store.head(patient_id))
            require(view_id==base['view_id'],'stale')
            # Source assertions only, not inferred lifecycle decisions.
            return self._page(base,self.store.relations(patient_id),kind='relations',oid=None,cursor=cursor,limit=limit)

    def evidence(self,patient_id,obligation_id,*,snapshot_id,offset=0,limit=48000):
        identifier(obligation_id);identifier(snapshot_id)
        require(type(offset) is int and offset>=0 and type(limit) is int and 1<=limit<=48000)
        with self.store._reading():
            base=self._base(patient_id,'evidence');partition=base['patient_identity']
            require(self.store._db.execute('SELECT 1 FROM t09_assessments WHERE partition=? AND snapshot_id=? AND obligation_id=?',(partition,snapshot_id,obligation_id)).fetchone() is not None)
            key=(partition,snapshot_id)
            if key in self._evidence_cache:
                raw,checksum,members=self._evidence_cache.pop(key);self._evidence_cache[key]=(raw,checksum,members)
            else:
                snapshot=self.store.load(patient_id,snapshot_id)
                members=frozenset(r['obligation_id'] for r in snapshot['detector']['rows'])
                raw=canonical_json(snapshot).encode('utf8');checksum=hashlib.sha256(raw).hexdigest()
                while self._evidence_cache and self._cache_bytes+len(raw)>20000000:
                    _,(old,_,_)=self._evidence_cache.popitem(last=False);self._cache_bytes-=len(old)
                if len(raw)<=20000000:
                    self._evidence_cache[key]=(raw,checksum,members);self._cache_bytes+=len(raw)
            require(obligation_id in members)
            require(offset<len(raw))
            end=min(offset+limit,len(raw))
            result={**base,'obligation_id':obligation_id,'snapshot_id':snapshot_id,'encoding':'base64','offset':offset,
                    'total_bytes':len(raw),'content_sha256':checksum,'next_offset':None if end==len(raw) else end,
                    'data':base64.b64encode(raw[offset:end]).decode()}
            wire(result);return result

    def action(self,patient_id,obligation_id,*,view_id,expected_version,state,actor,reason):
        identifier(patient_id);identifier(obligation_id);identifier(view_id)
        require(isinstance(state,str) and state in STATES and type(expected_version) is int and expected_version>=0)
        require(isinstance(actor,str) and 0<len(actor)<=128 and isinstance(reason,str) and 0<len(reason)<=2048)
        with self.store._legacy.atomic():
            require(view_id==self._view(patient_id),'stale')
            try:self.store.set_workflow(patient_id,obligation_id,state,expected_version=expected_version,actor=actor,reason=reason)
            except ValueError:raise WorklistError('stale') from None
            result={**self._base(patient_id,'workflow'),'obligation_id':obligation_id,'workflow':self.store.workflow(patient_id,obligation_id),'view_id':self._view(patient_id)}
            wire(result);return result
