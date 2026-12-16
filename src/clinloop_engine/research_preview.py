"""Explicit loopback-only T10 synthetic preview. Never imported by production.

No existing database, credentials, environment source, upload, model or hospital
connection is accepted. This is containment, not patient/team authorization.
"""
from __future__ import annotations
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
import hashlib,json,sqlite3,tempfile
from fastapi import FastAPI,Request
from fastapi.responses import Response
from .source_identity import SourceIdentity
from .loop_store import LoopStore
from .instance_migration import migrate_copy
from .instance_store import ResearchInstanceStore
from .research_pipeline import analyse_snapshot
from .research_worklist import ResearchWorklist,WorklistError,wire,require,MAX_WIRE
from .model_json import strict_object

ASSETS=Path(__file__).resolve().parents[2]/'research'
SEED_SHA='aa1323ba81b7fcd786e139515b07965a9daa04c0cddee825c990f7bdd3b35488'


def create_preview(output:Path|None=None):
    """Exclusively create disposable synthetic DBs; no existing-path startup."""
    raw=(ASSETS/'synthetic-seed.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==SEED_SHA)
    seed=json.loads(raw);require(seed['synthetic_only'] is True)
    if output is None:output=Path(tempfile.mkdtemp(prefix='clinloop-t10-synthetic-'))
    else:output=Path(output);output.mkdir(parents=False,exist_ok=False)
    source=SourceIdentity('clinloop-t10-synthetic','loopback-preview')
    legacy=LoopStore(str(output/'legacy.sqlite'),source_identity=source);legacy._db.close()
    migrate_copy(output/'legacy.sqlite',output/'research.sqlite',source)
    store=ResearchInstanceStore(str(output/'research.sqlite'),source)
    try:
        for patient in seed['patients']:
            for snap in patient['snapshots']:
                # Fixed synthetic recipe exercises chunked original-source retrieval.
                if patient.get('source_repeat'):
                    snap['bundle']['entry'][0]['resource'].setdefault('extension',[]).append({'url':'urn:clinloop:synthetic:t10:verbatim','valueString':'원본 Ω synthetic source only '*patient['source_repeat']})
                packet=analyse_snapshot(snap['bundle'],source,patient['patient_id'],as_of=datetime.fromisoformat(snap['as_of']))
                store.ingest(packet,expected_head=store.head(patient['patient_id']))
    except BaseException:store.close();raise
    adapter=ResearchWorklist(store);roster={p['patient_id']:p['label_key'] for p in seed['patients']}
    @asynccontextmanager
    async def lifespan(app):
        try:yield
        finally:store.close()
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.state.store=store;app.state.adapter=adapter;app.state.output=output
    def error(code,status):return Response(wire({'error':{'code':code,'message':'Research request requires review'}}),status_code=status,media_type='application/json')
    def reply(value):return Response(wire(value),media_type='application/json')
    def access_recorder(action,patient=None):
        # Equivalent read-audit contract, deliberately bound to this copied
        # synthetic store instead of clinical_api.get_store()/production globals.
        try:store._legacy.record_access('synthetic-reviewer','research',action,[patient] if patient else list(roster),client='127.0.0.1',detail={'synthetic_only':True})
        except (ValueError,sqlite3.DatabaseError):raise WorklistError('unavailable') from None
    def params(request,allowed):
        keys=list(request.query_params.keys());require(set(keys)<=set(allowed))
        require(all(len(request.query_params.getlist(k))==1 for k in keys))
        return request.query_params
    def patient(value):require(isinstance(value,str) and value in roster);return value
    def integer(value,default):
        if value is None:return default
        require(value.isascii() and value.isdecimal() and len(value)<=8)
        return int(value)
    @app.middleware('http')
    async def containment(request:Request,call_next):
        response=None
        if request.url.hostname not in {'127.0.0.1','localhost','::1'}:response=error('invalid',403)
        elif request.method not in {'GET','POST'}:response=error('invalid',405)
        elif request.method=='POST' and (request.headers.get('origin')!=str(request.base_url).rstrip('/') or request.headers.get('content-type','').split(';')[0]!='application/json'):response=error('invalid',403)
        if response is None:
            try:response=await call_next(request)
            except (ValueError,sqlite3.DatabaseError,KeyError,TypeError):response=error('unavailable',500)
        for k,v in {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}.items():response.headers[k]=v
        return response
    @app.exception_handler(WorklistError)
    async def controlled_error(request,exc):return error(exc.code,{'invalid':400,'stale':409,'oversized':413}.get(exc.code,500))
    @app.exception_handler(ValueError)
    async def invalid_error(request,exc):return error('invalid',400)
    @app.get('/research/')
    def index():return Response((ASSETS/'index.html').read_bytes(),media_type='text/html')
    @app.get('/research/{asset}')
    def asset(asset:str):
        if asset not in {'worklist.css','worklist.js'}:return error('invalid',404)
        return Response((ASSETS/asset).read_bytes(),media_type='text/css' if asset.endswith('.css') else 'text/javascript')
    @app.get('/research/v1/patients')
    def patients():
        result={'schema':'clinloop.t10.patients.v1','clinical_use_authorized':False,'authorizes_closure':False,'source_namespace':source.key,
                'items':[{'patient_id':pid,'label':label,'label_key':label} for pid,label in roster.items()]}
        wire(result);access_recorder('t10:patients');return reply(result)
    @app.get('/research/v1/worklist')
    def summary(request:Request):
        q=params(request,{'patient_id','cursor','limit'});pid=patient(q.get('patient_id'))
        result=adapter.summary(pid,cursor=q.get('cursor'),limit=integer(q.get('limit'),10));access_recorder('t10:summary',pid);return reply(result)
    @app.get('/research/v1/history')
    def history(request:Request):
        q=params(request,{'patient_id','obligation_id','view_id','cursor','limit'});pid=patient(q.get('patient_id'))
        result=adapter.history(pid,q.get('obligation_id'),view_id=q.get('view_id'),cursor=q.get('cursor'),limit=integer(q.get('limit'),10));access_recorder('t10:history',pid);return reply(result)
    @app.get('/research/v1/relations')
    def relations(request:Request):
        q=params(request,{'patient_id','view_id','cursor','limit'});pid=patient(q.get('patient_id'))
        result=adapter.relations(pid,view_id=q.get('view_id'),cursor=q.get('cursor'),limit=integer(q.get('limit'),10));access_recorder('t10:relations',pid);return reply(result)
    @app.get('/research/v1/evidence')
    def evidence(request:Request):
        q=params(request,{'patient_id','obligation_id','snapshot_id','offset','limit'});pid=patient(q.get('patient_id'))
        result=adapter.evidence(pid,q.get('obligation_id'),snapshot_id=q.get('snapshot_id'),offset=integer(q.get('offset'),0),limit=integer(q.get('limit'),48000));access_recorder('t10:evidence',pid);return reply(result)
    @app.post('/research/v1/workflow')
    async def action(request:Request):
        raw=bytearray()
        async for chunk in request.stream():
            raw.extend(chunk);require(len(raw)<=MAX_WIRE,'oversized')
        try:body=strict_object(raw.decode('utf8'))
        except (UnicodeError,ValueError):raise WorklistError() from None
        require(set(body)=={'patient_id','obligation_id','view_id','expected_version','state','actor','reason'})
        pid=patient(body['patient_id'])
        with store._legacy.atomic():
            result=adapter.action(**body);access_recorder('t10:workflow',pid)
        return reply(result)
    return app

if __name__=='__main__':
    import argparse,uvicorn
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path);parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args();require(1024<=args.port<=65535)
    uvicorn.run(create_preview(args.output),host='127.0.0.1',port=args.port,access_log=False,log_level='warning',proxy_headers=False)
