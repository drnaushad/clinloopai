from pathlib import Path
import sys,importlib.util,json,time,resource,hashlib
R=Path(__file__).resolve().parents[3];sys.path[:0]=[str(R),str(R/'tests'),str(R/'qualification/completion/performance')]
s=importlib.util.spec_from_file_location('integration_archive',R/'qualification/completion/performance/component_store.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.research_worklist import wire
root=Path(sys.argv[1]);out=Path(sys.argv[2]);generation=(root/'HEAD').read_text().strip();manifest=json.loads((root/'generations'/generation/'manifest.json').read_text());source=SourceIdentity(manifest['source']['institution'],manifest['source']['source'])
a=m.Archive(root,source,'p');start=time.perf_counter();loaded=a._load();restart=time.perf_counter()-start
state={'status':'running','application_qualification':False,'clinical_use_authorized':False,'generation':generation,'restart_verify_seconds':restart,'pages_completed':0,'items_completed':0,'max_wire_bytes':0};cursor=None;ids=[];digest=hashlib.sha256();pages_start=time.perf_counter()
while True:
 p=a.summary(cursor=cursor,limit=100);raw=wire(p);digest.update(raw);ids.extend(i['obligation_id'] for i in p['items']);state.update(pages_completed=state['pages_completed']+1,items_completed=len(ids),max_wire_bytes=max(state['max_wire_bytes'],len(raw)),pagination_elapsed_seconds=time.perf_counter()-pages_start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);out.write_text(json.dumps(state,indent=2)+'\n');cursor=p['next_cursor']
 if cursor is None:break
assert len(ids)==len(set(ids))==10000 and state['pages_completed']==100 and (root/'HEAD').read_text().strip()==generation
state.update(status='completed',complete_response_sha256=digest.hexdigest(),total_seconds=time.perf_counter()-start);out.write_text(json.dumps(state,indent=2)+'\n');print(json.dumps(state),flush=True)
