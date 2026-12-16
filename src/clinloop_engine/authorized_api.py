"""T19 bounded authorized research API. No production activation or external jobs.

Only explicit source/patient operations are mounted. Legacy global routes, static
roots, EHR/PACS, uploads and model transports are unavailable, never fallbacks.
Trusted verifier/policy are constructor inputs, not environment or HTTP claims.
"""
from __future__ import annotations
import json,re
from pathlib import Path
from types import MappingProxyType
from fastapi import FastAPI,Request
from fastapi.responses import Response
from .authorization import PolicyStore,PolicyError
from .principal_auth import IdentityVerifier
from .clinical_identity import PatientIdentity
from .research_worklist import ResearchWorklist,wire,WorklistError,MAX_WIRE
from .model_json import strict_object

ACTIONS=MappingProxyType({'summary':('list','count'),'history':('read',),'relations':('graph',),
    'evidence':('evidence',),'export':('export','list','count'),'workflow':('workflow',),'audit':('audit',),'document-upload':('ingest',),'document-evidence':('evidence',),'model-context':('model','evidence'),'fhir-ingest':('ingest',),'analytics':('list','count'),'job-enqueue':('ingest',),'job-status':('ingest',),'job-run':('ingest',),'job-cancel':('ingest',)})
PATH=re.compile(r'/api/v2/sources/([0-9a-f]{64})/patients/([A-Za-z0-9.-]{1,64})/(summary|history|relations|evidence|export|workflow|audit|document-upload|document-evidence|model-context|fhir-ingest|analytics|job-enqueue|job-status|job-run|job-cancel)')
HEADERS={'Cache-Control':'no-store','Pragma':'no-cache','X-Content-Type-Options':'nosniff',
    'Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"}
ASSETS=Path(__file__).resolve().parents[2]/'research'

def error(status=403):return Response(b'{"detail":"Request unavailable"}',status_code=status,media_type='application/json',headers=HEADERS)

class AuthorizationBoundary:
    """Local synchronous operations only. Durable preaudit, atomic scoped work.

    No asynchronous/deferred/external callback is qualified. Revocation linearizes
    against the same SQLite writer lock; disclosure is checked again by the gate.
    Network delivery is not an atomic transaction with policy revocation.
    """
    def __init__(self,policy,verifier):
        if type(policy) is not PolicyStore or type(verifier) is not IdentityVerifier or verifier.config.id!=policy.config.id:
            raise PolicyError()
        if not policy.verify_integrity():raise PolicyError()
        self.policy,self.verifier=policy,verifier

    def access_integrity(self):
        legacy=self.policy.store._legacy
        if not legacy.verify_access_chain():raise PolicyError()
        expected=None
        for raw, in self.policy.store._db.execute("SELECT detail FROM audit_log WHERE action='t18:operation_completed' ORDER BY id"):
            detail=json.loads(raw)
            if 't19_access_head' in detail:expected=detail['t19_access_head']
        if expected is not None:
            row=self.policy.store._db.execute('SELECT id,hash FROM access_log ORDER BY id DESC LIMIT 1').fetchone()
            if (list(row) if row else None)!=expected:raise PolicyError()

    def run(self,principal,patient,actions,operation):
        # Each decision commits separately BEFORE the first data callback. The
        # final all-action recheck is one transaction: no partial scope approval.
        decisions=[self.policy.decide(principal,patient,a) for a in actions]
        if not decisions or not all(d.allowed for d in decisions):raise PolicyError()
        try:
            with self.policy.store._legacy.atomic():
                self.access_integrity()
                if not all(self.policy.revalidate(d,principal,patient,a) for d,a in zip(decisions,actions)):raise PolicyError()
                def local():
                    self.policy.store._legacy.record_access(principal.subject.id,'explicit-grant','t19:'+','.join(actions),[patient.local_id],detail={'synthetic_only':True})
                    value=operation()
                    wire(value)  # bounded, detached JSON BEFORE any mutation commits
                    if not self.policy.store._legacy.verify_access_chain():raise PolicyError()
                    if not all(self.policy.revalidate(d,principal,patient,a) for d,a in zip(decisions,actions)):raise PolicyError()
                    return value
                result=self.policy.enforce(principal,patient,actions[0],local)
                state,root=self.policy._state();_,stamp=self.policy._time()
                head=self.policy.store._db.execute('SELECT id,hash FROM access_log ORDER BY id DESC LIMIT 1').fetchone()
                self.policy._record(principal.subject.id,'policy','t18:operation_completed',None,
                    {'root':root,'revision':state['revision'],'observed_at':stamp,'t19_access_head':list(head) if head else None})
                return result
        except Exception:
            # Preserve an outcome after rolling back all tentative local writes.
            # Preaudit survives even if this separate failure receipt cannot commit.
            try:
                with self.policy.store._legacy.atomic():
                    state,root=self.policy._state();_,stamp=self.policy._time()
                    self.policy._record(principal.subject.id,'policy','t18:operation_failed',None,
                        {'root':root,'revision':state['revision'],'observed_at':stamp,'boundary':'t19-local'})
            except Exception:pass
            raise PolicyError() from None

class Gate:
    """Pure ASGI gate: authorize before body parsing; buffer before disclosure."""
    def __init__(self,app,boundary):self.app,self.boundary=app,boundary
    async def __call__(self,scope,receive,send):
        if scope['type']=='lifespan':return await self.app(scope,receive,send)
        if scope['type']!='http':
            if scope['type']=='websocket':await send({'type':'websocket.close','code':1008})
            return
        path=scope.get('path','');method=scope.get('method');headers=scope.get('headers',[])
        public=method=='GET' and path in {'/health','/research/','/research/authorized.js'}
        context=None
        if not public:
            match=PATH.fullmatch(path)
            if match is None:
                if self.boundary is not None:
                    try:self.boundary.policy.decide(None,None,'read')
                    except Exception:return await error(503)(scope,receive,send)
                return await error()(scope,receive,send)
            if self.boundary is None:return await error(503)(scope,receive,send)
            try:
                source,local,operation=match.groups()
                if source!=self.boundary.policy.store.source.key:raise PolicyError()
                if method!=('POST' if operation in {'workflow','document-upload','fhir-ingest','job-enqueue','job-run','job-cancel'} else 'GET'):raise PolicyError()
                tokens=[v for k,v in headers if k.lower()==b'authorization']
                if len(tokens)!=1 or not tokens[0].startswith(b'Bearer '):raise PolicyError()
                principal=self.boundary.verifier.authenticate(tokens[0][7:].decode('ascii'))
                patient=PatientIdentity(self.boundary.policy.store.source,local);actions=ACTIONS[operation]
                checks=[self.boundary.policy.decide(principal,patient,a) for a in actions]
                if not all(d.allowed for d in checks):raise PolicyError()
                context=(principal,patient,actions,operation,checks)
                scope.setdefault('state',{})['t19_context']=context
            except Exception:
                try:self.boundary.policy.decide(None,None,'read')
                except Exception:return await error(503)(scope,receive,send)
                return await error()(scope,receive,send)
        messages=[];size=0
        async def hold(message):
            nonlocal size
            if message['type']=='http.response.body':
                size+=len(message.get('body',b''))
                if size>MAX_WIRE:raise PolicyError()
            messages.append(message)
        try:
            await self.app(scope,receive,hold)
            if context:
                principal,patient,actions,_,_=context
                # Never reuse an allowed response after expiry/revocation or a
                # policy change during execution/serialization.
                checks=context[4]
                with self.boundary.policy.store._reading():self.boundary.access_integrity()
                if not all(self.boundary.policy.revalidate(d,principal,patient,a) for d,a in zip(checks,actions)):raise PolicyError()
            if not messages or any(m.get('status',200)>=400 for m in messages):
                status=next((m['status'] for m in messages if m['type']=='http.response.start'),503)
                return await error(status if status in {400,403,409,413,503} else 503)(scope,receive,send)
        except Exception:return await error(503)(scope,receive,send)
        for message in messages:
            if message['type']=='http.response.start':
                message['headers']=[(k,v) for k,v in message.get('headers',[]) if k.lower() not in {b'cache-control',b'pragma',b'content-security-policy',b'referrer-policy',b'x-content-type-options'}]
                message['headers'] += [(k.lower().encode(),v.encode()) for k,v in HEADERS.items()]
            await send(message)

def create_app(policy=None,verifier=None,*,extraction_profile='legacy'):
    """No implicit configuration. Unconfigured app serves fixed health/UI only.

    Accepts the T18 copied research policy; never opens a configured hospital DB,
    creates grants, starts workers or accepts caller-provided authority.
    """
    boundary=None if policy is None and verifier is None else AuthorizationBoundary(policy,verifier)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(Gate,boundary=boundary)
    sources=None
    if boundary is not None:
        try:
            from .authorized_sources import AuthorizedSources
            sources=AuthorizedSources(policy,extraction_profile=extraction_profile)
        except Exception:
            # Missing/corrupt source store never opens any new operation.
            sources=None
    @app.get('/health')
    def health():return {'status':'research-only','authorization_configured':boundary is not None,'clinical_use_authorized':False}
    @app.get('/research/')
    def page():return Response((ASSETS/'authorized.html').read_bytes(),media_type='text/html')
    @app.get('/research/authorized.js')
    def script():return Response((ASSETS/'authorized.js').read_bytes(),media_type='application/javascript')
    @app.api_route('/api/v2/sources/{source}/patients/{patient}/{operation}',methods=['GET','POST'])
    async def execute(request:Request,source:str,patient:str,operation:str):
        principal,identity,actions,_,_=request.state.t19_context
        from .source_lifecycle import LifecycleWorklist
        adapter=LifecycleWorklist(boundary.policy.store)  # no cross-session response/evidence cache
        allowed={'summary':{'cursor','limit'},'export':{'cursor','limit'},'history':{'obligation_id','view_id','cursor','limit'},
            'relations':{'view_id','cursor','limit'},'evidence':{'obligation_id','snapshot_id','offset','limit'},'workflow':set(),'audit':{'limit'},'document-upload':set(),'document-evidence':{'document_id','blob_sha256','offset','limit'},'model-context':{'document_id'},'fhir-ingest':set(),'analytics':set(),'job-enqueue':set(),'job-status':{'job_id'},'job-run':set(),'job-cancel':set()}[operation]
        q=request.query_params
        if not set(q)<=allowed or any(len(q.getlist(k))!=1 for k in q):return error(400)
        def integer(key,default):
            value=q.get(key)
            if value is None:return default
            if not value.isascii() or not value.isdecimal() or len(value)>8:raise WorklistError()
            return int(value)
        body=None
        if operation in {'workflow','document-upload','fhir-ingest','job-enqueue','job-run','job-cancel'}:
            if request.headers.get('content-type','').split(';')[0]!='application/json':return error(400)
            raw=bytearray()
            async for chunk in request.stream():
                raw.extend(chunk)
                if len(raw)>MAX_WIRE:return error(413)
            try:
                body=strict_object(raw.decode('utf8'))
                if operation=='workflow' and set(body)!={'obligation_id','view_id','expected_version','state','reason'}:return error(400)
            except (ValueError,UnicodeError):return error(400)
        def local():
            if operation in {'document-upload','document-evidence','model-context','fhir-ingest','analytics','job-enqueue','job-status','job-run','job-cancel'}:
                if sources is None:raise PolicyError()
                if operation=='document-upload':return sources.upload(identity,body)
                if operation=='document-evidence':return sources.evidence(identity,q)
                if operation=='model-context':return sources.context(identity,q)
                if operation=='fhir-ingest':return sources.ingest(identity,body)
                if operation=='analytics':return sources.analytics(identity)
                return sources.job(identity,principal,operation,body,q)
            if operation in {'summary','export'}:return adapter.summary(patient,cursor=q.get('cursor'),limit=integer('limit',10))
            if operation=='history':return adapter.history(patient,q.get('obligation_id'),view_id=q.get('view_id'),cursor=q.get('cursor'),limit=integer('limit',10))
            if operation=='relations':return adapter.relations(patient,view_id=q.get('view_id'),cursor=q.get('cursor'),limit=integer('limit',10))
            if operation=='evidence':return adapter.evidence(patient,q.get('obligation_id'),snapshot_id=q.get('snapshot_id'),offset=integer('offset',0),limit=integer('limit',48000))
            if operation=='workflow':return adapter.action(patient,actor=principal.subject.id,**body)
            limit=integer('limit',50)
            if not 1<=limit<=100:raise WorklistError()
            rows=boundary.policy.store._legacy.access_log(patient_id=patient,limit=limit)
            # Legacy records may mention several patients and contain free text.
            # Never return those fields, even when the row contains this patient.
            return {'records':[{'id':r['id'],'ts':r['ts'],'action':'authorized_access'} for r in rows if patient in r['patients']], 'clinical_use_authorized':False}
        # SQLite callbacks run off the event loop, remain serialized with policy
        # changes and roll back on expiry/output/audit failure.
        from starlette.concurrency import run_in_threadpool
        try:value=await run_in_threadpool(boundary.run,principal,identity,actions,local)
        except (PolicyError,WorklistError):return error(403)
        return Response(wire(value),media_type='application/json')
    return app
