"""Bounded single-patient actual source→graph/store→paged worklist experiment.

Each size uses four obligations/report, retaining all established wire/source/graph
limits. No imported fake rows, bypassed graph validation, or shared databases.
"""
from pathlib import Path
import sys,subprocess,json,time,hashlib,resource,statistics,os
R=Path(__file__).resolve().parents[2];E=R.parent/'phase2-completion-20261205-evidence';BASE=R.parent/'clinloopai-scientific-continuous-20261204'
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def child(root,mode,directory,n):
 sys.path[:0]=[str(root),str(root/'tests')]
 from t07_cases import SOURCE,AS_OF
 from src.clinloop_engine.loop_store import LoopStore
 from src.clinloop_engine.instance_migration import migrate_copy
 from src.clinloop_engine.instance_store import ResearchInstanceStore
 from src.clinloop_engine.source_lifecycle import reconcile_sources,LifecycleWorklist,verify_lifecycle_integrity
 d=Path(directory);path=d/'copied.db'
 if mode=='build':
  LoopStore(str(d/'legacy.db'),source_identity=SOURCE)._db.close();migrate_copy(d/'legacy.db',path,SOURCE);store=ResearchInstanceStore(str(path),SOURCE)
  text=' '.join(f'Left breast mass {l} {i+7} mm. Core biopsy of mass {l} recommended; Encounter/e.' for i,l in enumerate('ABCD'))
  rows=[dict(resourceType='Patient',id='p',meta={'versionId':'v1'})]+[dict(resourceType='DiagnosticReport',id='r'+str(i),meta={'versionId':'v1'},status='final',subject={'reference':'Patient/p'},issued='2026-11-01T00:00:00Z',conclusion=text) for i in range(n//4)]
  t=time.perf_counter();reconcile_sources(store,rows,expected_heads={'p':None},as_of=AS_OF,complete=True,extraction_profile='s04');elapsed=time.perf_counter()-t
  count=store._db.execute('SELECT COUNT(*) FROM t09_instances').fetchone()[0];assert count==n;assert verify_lifecycle_integrity(store) and store.verify_integrity();store.close();return dict(status='completed',instances=count,write_seconds=elapsed,db_bytes=path.stat().st_size,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 t=time.perf_counter();store=ResearchInstanceStore(str(path),SOURCE);restart=time.perf_counter()-t;times=[];digests=[];page_max=0
 for repeat in range(3 if n==100 else 1):
  t=time.perf_counter();cursor=None;count=0;w=LifecycleWorklist(store);digest=hashlib.sha256()
  while True:
   p=w.summary('p',limit=10,cursor=cursor);raw=json.dumps(p,sort_keys=True,separators=(',',':')).encode();assert len(json.dumps(p).encode())<=512000;page_max=max(page_max,len(json.dumps(p).encode()));digest.update(raw);count+=len(p['items']);cursor=p['next_cursor']
   if cursor is None:break
  assert count==n;times.append(time.perf_counter()-t);digests.append(digest.hexdigest())
 assert len(set(digests))==1;store.close();return dict(status='completed',instances=n,full_pagination_seconds=times,median_seconds=statistics.median(times),complete_response_sha256=digests[0],max_page_wire_bytes=page_max,restart_seconds=restart,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
 E.mkdir(exist_ok=True);work=E/'scale-copied-synthetic';work.mkdir(exist_ok=True);output={};started=time.monotonic()
 for n in [100,1000,10000]:
  d=work/str(n);d.mkdir(exist_ok=False);output[str(n)]={}
  for mode,root in [('build',BASE),('baseline',BASE),('candidate',R)]:
   if mode!='build' and output[str(n)]['build']['status']!='completed':output[str(n)][mode]=dict(status='unrun',reason='upstream_resource_or_contract_boundary');continue
   remaining=min(120,900-(time.monotonic()-started))
   if remaining<=0:output[str(n)][mode]=dict(status='unrun',reason='total_budget');continue
   command=[sys.executable,'-B',__file__,'--child',str(root),mode,str(d),str(n)]
   def bounded():resource.setrlimit(resource.RLIMIT_AS,(2147483648,2147483648))
   t=time.monotonic()
   try:
    result=subprocess.run(command,text=True,capture_output=True,timeout=remaining,preexec_fn=bounded);(d/(mode+'.stdout.txt')).write_text(result.stdout);(d/(mode+'.stderr.txt')).write_text(result.stderr)
    value=json.loads(result.stdout) if result.returncode==0 else dict(status='refused_or_failed',exit=result.returncode,reason_type='see_original_stderr')
   except subprocess.TimeoutExpired as error:
    (d/(mode+'.stdout.txt')).write_bytes(error.stdout or b'');(d/(mode+'.stderr.txt')).write_bytes(error.stderr or b'');value=dict(status='incomplete_timeout',reason='120second_or_remaining_total_boundary')
   value['wall_seconds']=time.monotonic()-t;output[str(n)][mode]=value;save(E/'scalability.json',dict(synthetic_only=True,source_baseline='37e4655a9aa34e39a872e4d849a254e6551d5eab',single_patient=True,obligations_per_report=4,hard_child_memory_bytes=2147483648,per_cell_seconds=120,results=output));print(n,mode,value['status'],round(value['wall_seconds'],2),flush=True)
  a,b=output[str(n)].get('baseline',{}),output[str(n)].get('candidate',{})
  if a.get('status')==b.get('status')=='completed':
   assert a['complete_response_sha256']==b['complete_response_sha256'];output[str(n)]['paired_speedup']=a['median_seconds']/b['median_seconds']
  save(E/'scalability.json',dict(synthetic_only=True,source_baseline='37e4655a9aa34e39a872e4d849a254e6551d5eab',single_patient=True,obligations_per_report=4,hard_child_memory_bytes=2147483648,per_cell_seconds=120,results=output))
if __name__=='__main__':
 if '--child' in sys.argv:
  try:print(json.dumps(child(Path(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5]))))
  except Exception as error:raise
 else:main()
