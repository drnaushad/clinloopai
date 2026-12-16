"""Actual localhost NDJSON -> T05–T10 research projection, synthetic only."""
import json,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from test_t09_independent import two_targets,legacy,AS_OF
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.epic_profile import EpicProfile,EpicBulkFHIRClient
from src.clinloop_engine.source_lifecycle import reconcile_epic_export,LifecycleWorklist

def test_actual_http_source_graph_store_worklist(tmp_path):
    resources=[e['resource'] for e in two_targets()['entry']];seen=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,code,body=b'',**headers):
            self.send_response(code)
            for k,v in headers.items():self.send_header(k,v)
            self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def do_DELETE(self):seen.append(('DELETE',self.path));self.send(202)
        def do_GET(self):
            seen.append(('GET',self.path));path=urlsplit(self.path).path
            if path.endswith('$export'):
                assert '_since' not in parse_qs(urlsplit(self.path).query)
                self.send(202,**{'Content-Location':jobs+'/owned'})
            elif path.endswith('/owned'):
                self.send(200,json.dumps({'transactionTime':AS_OF.isoformat(),'requiresAccessToken':True,'output':[{'type':r['resourceType'],'url':jobs+'/owned/'+r['resourceType']} for r in resources]}).encode())
            else:
                r=next(r for r in resources if r['resourceType']==path.rsplit('/',1)[1]);self.send(200,(json.dumps(r)+'\n').encode())
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}/api/FHIR/R4';jobs=base.removesuffix('/R4')+'/BulkRequest'
    source=SourceIdentity('t17-synthetic-http','epic',(base,jobs));migrate_copy(legacy(tmp_path/'legacy.db',source),tmp_path/'research.db',source)
    store=ResearchInstanceStore(str(tmp_path/'research.db'),source)
    types=['Patient','DiagnosticReport'];cap={'resourceType':'CapabilityStatement','fhirVersion':'4.0.1','rest':[{'mode':'server','resource':[{'type':t,'interaction':[{'code':'search-type'}]} for t in types]}]}
    profile=EpicProfile.negotiate(types,[f'system/{t}.read' for t in types],cap,dict.fromkeys(['kickoff','status','file','delete'],True))
    client=EpicBulkFHIRClient(base,profile=profile,group_id='synthetic',bulk_request_base=jobs,source_identity=source)
    try:
        result=reconcile_epic_export(client,store,expected_heads={'p':None},as_of=AS_OF)
        assert result['clinical_use_authorized'] is False
        view=LifecycleWorklist(store).summary('p');assert view['total']==2
        assert len({r['obligation_id'] for r in view['items']})==2
        assert store.verify_integrity() and store._legacy.mirror_size()==0
        assert seen[-1]==('DELETE','/api/FHIR/BulkRequest/owned')
    finally:store.close();server.shutdown();server.server_close();thread.join()
