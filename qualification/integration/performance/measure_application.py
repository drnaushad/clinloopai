"""Frozen host-only actual application measurement; outputs outside source tree."""
from pathlib import Path
import sys, json, time, importlib.util, resource, cProfile, pstats, io
R=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(R),str(R/'tests')]
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
t=module('integration_t19',R/'tests/test_t19_independent.py')
from fastapi.testclient import TestClient
from src.clinloop_engine.source_lifecycle import reconcile_sources,LifecycleWorklist
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.research_worklist import ResearchWorklist,wire
from datetime import timedelta

def run(n,d):
 d.mkdir(parents=True,exist_ok=True);g=t.t18.env.__wrapped__(d);e=next(g);s=e['research'];result={'requested_obligations':n,'synthetic_only':True,'clinical_use_authorized':False}
 def timed(f):
  start=time.perf_counter();v=f();return v,time.perf_counter()-start
 t.permit(e,['list','count','workflow'])
 text=' '.join(f'Left breast mass {l} {i+7} mm. Core biopsy of mass {l} recommended; Encounter/e.' for i,l in enumerate('ABCD'))
 rows=[dict(resourceType='Patient',id='p',meta={'versionId':'v1'})]+[dict(resourceType='DiagnosticReport',id='r'+str(i),meta={'versionId':'v1'},status='final',subject={'reference':'Patient/p'},issued='2026-11-01T00:00:00Z',conclusion=text) for i in range(n//4)]
 original=ResearchWorklist.summary;calls=[]
 def counted(*a,**kw):calls.append(1);return original(*a,**kw)
 ResearchWorklist.summary=counted
 try:
  with TestClient(t.app_for(e)) as c:
   response,elapsed=timed(lambda:c.get(t.endpoint(e),headers=t.auth(e,'bob')))
   assert response.status_code>=400 and not calls;result['denied_empty_seconds']=elapsed
  start=time.perf_counter()
  try:
   receipt=reconcile_sources(s,rows,expected_heads={'p':None},as_of=t.t18.t09.AS_OF,complete=True,extraction_profile='s04')
  except ValueError as error:
   result.update(status='contract_refused',build_seconds=time.perf_counter()-start,refusal_type=type(error).__name__,head_after=s.head('p'),instances=s._db.execute('SELECT COUNT(*) FROM t09_instances').fetchone()[0]);assert result['head_after'] is None and result['instances']==0
   return result
  result['build_seconds']=time.perf_counter()-start;result['instances']=s._db.execute('SELECT COUNT(*) FROM t09_instances').fetchone()[0];assert result['instances']==n
  w=LifecycleWorklist(s)
  first,result['store_first_page_seconds']=timed(lambda:w.summary('p',limit=10));assert first['total']==n
  def pages(get):
   cursor=None;seen=[];largest=0
   while True:
    p=get(cursor);seen.extend(i['obligation_id'] for i in p['items']);largest=max(largest,len(wire(p)));cursor=p['next_cursor']
    if cursor is None:break
   assert len(seen)==len(set(seen))==n;return {'ids':seen,'max_wire_bytes':largest}
  plain,result['store_full_pagination_seconds']=timed(lambda:pages(lambda cur:w.summary('p',limit=10,cursor=cur)))
  with TestClient(t.app_for(e)) as c:
   headers=t.auth(e)
   def api(cur):
    r=c.get(t.endpoint(e),headers=headers,params={'limit':10,**({'cursor':cur} if cur else {})});assert r.status_code==200;return r.json()
   profile=cProfile.Profile();profile.enable();http,result['api_full_pagination_seconds']=timed(lambda:pages(api));profile.disable();assert plain['ids']==http['ids'];result['max_wire_bytes']=http['max_wire_bytes']
   out=io.StringIO();pstats.Stats(profile,stream=out).sort_stats('cumulative').print_stats(30);(d/'api-profile.txt').write_text(out.getvalue())
   before=len(calls);response,result['denied_populated_seconds']=timed(lambda:c.get(t.endpoint(e),headers=t.auth(e,'bob')));assert response.status_code>=400 and len(calls)==before
   p=api(None);i=p['items'][0];body={'obligation_id':i['obligation_id'],'view_id':p['view_id'],'expected_version':0,'state':'acknowledged','reason':'synthetic performance fixture'}
   response,result['workflow_seconds']=timed(lambda:c.post(t.endpoint(e,'workflow'),headers=headers,json=body));assert response.status_code==200
   stale=c.get(t.endpoint(e),headers=headers,params={'limit':10,'cursor':p['next_cursor']});assert stale.status_code>=400
   result['stale_cursor_status']=stale.status_code
  _,result['duplicate_reconciliation_seconds']=timed(lambda:reconcile_sources(s,rows,expected_heads={'p':s.head('p')},as_of=t.t18.t09.AS_OF,complete=True,extraction_profile='s04'))
  # Restart uses another actual store handle and its unchanged full verifier.
  reopened,result['restart_seconds']=timed(lambda:ResearchInstanceStore(str(e['path']),s.source));reopened.close()
  result['status']='completed';return result
 finally:
  result['peak_rss_KiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  result['database_file_bytes']=sum(p.stat().st_size for p in d.glob('*.db*'))
  ResearchWorklist.summary=original
  try:next(g)
  except StopIteration:pass
if __name__=='__main__':
 print(json.dumps(run(int(sys.argv[1]),Path(sys.argv[2])),indent=2),flush=True)
