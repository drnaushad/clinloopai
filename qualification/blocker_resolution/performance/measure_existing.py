"""Fresh complete pagination on copied historical published bytes."""
from pathlib import Path
import sys,time,json,hashlib,resource,subprocess,os
E=Path(__file__).absolute().parent
if len(sys.argv)==1 or sys.argv[1]=='restart':
 mode='existing-process-restart' if len(sys.argv)>1 else 'existing'
 assert not (E/(mode+'.json')).exists()
 def bounds():resource.setrlimit(resource.RLIMIT_AS,(2147483648,2147483648))
 start=time.perf_counter()
 try:
  p=subprocess.run([sys.executable,__file__,'worker_restart' if mode=='existing-process-restart' else 'worker'],capture_output=True,text=True,timeout=600,preexec_fn=bounds)
  (E/(mode+'.stdout.txt')).write_text(p.stdout);(E/(mode+'.stderr.txt')).write_text(p.stderr);r=json.loads(p.stdout) if p.returncode==0 else {'status':'failed','returncode':p.returncode}
 except subprocess.TimeoutExpired:r={'status':'timeout','budget_seconds':600}
 r['worker_wall_seconds']=time.perf_counter()-start;(E/(mode+'.json')).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
else:
 sys.path.insert(0,str(E));sys.path.insert(1,str(E.parents[2]/'qualification/completion/performance'))
 import component_store as m
 import measure_component_store as b
 from datetime import datetime,timezone
 root=E/'artifacts/historical-copy-10000';start=time.perf_counter();runs=[]
 for turn in range(1 if sys.argv[1]=='worker_restart' else 2):
  a=m.Archive(root,b.SOURCE,'p');cursor=None;ids=[];h=hashlib.sha256();pages=0;maximum=0;begin=time.perf_counter()
  while True:
   page=a.summary(limit=100,cursor=cursor);h.update(m.json_bytes(page));ids.extend(x['obligation_id'] for x in page['items']);pages+=1;maximum=max(maximum,len(m.wire(page)));cursor=page['next_cursor']
   assert page['clinical_use_authorized'] is False and page['authorizes_closure'] is False
   if cursor is None:break
  assert len(ids)==len(set(ids))==10000 and ids==sorted(ids) and pages==100 and maximum<=512000
  runs.append({'full_pagination_seconds':time.perf_counter()-begin,'pages':pages,'obligations':len(ids),'max_wire_bytes':maximum,'response_sha256':h.hexdigest()})
 if sys.argv[1]=='worker_restart':
  previous=json.loads((E/'existing.json').read_text());assert previous['runs'][0]['response_sha256']==runs[0]['response_sha256']
  print(json.dumps({'status':'passed_actual_process_restart','runs':runs,'actual_process_restart':True,'elapsed_seconds':time.perf_counter()-start,'peak_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'candidate_sha256':hashlib.sha256((E/'component_store.py').read_bytes()).hexdigest(),'application_qualification':False,'clinical_use_authorized':False}));sys.exit(0)
 assert runs[0]['response_sha256']==runs[1]['response_sha256']
 generation=m.head(root);assert m.build_archive(root,b.workload(10000),b.SOURCE,'p',as_of=datetime(2026,12,5,tzinfo=timezone.utc),expected_generation=generation)==generation
 orphan=root/'generations'/('0'*64);orphan.mkdir();(orphan/'manifest.json').write_text('{}');stage=root/'.stage-interrupted';stage.mkdir();(stage/'partial').write_text('unpublished')
 assert m.head(root)==generation and m.Archive(root,b.SOURCE,'p').summary(limit=100)['view_id']==generation
 print(json.dumps({'status':'passed_copied_historical_archive_only','runs':runs,'reopen_exact_full_digest':True,'identical_replay_same_head':True,'uncommitted_orphan_and_stage_invisible':True,'automatic_orphan_recovery':False,'elapsed_seconds':time.perf_counter()-start,'peak_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'candidate_sha256':hashlib.sha256((E/'component_store.py').read_bytes()).hexdigest(),'generation':generation,'application_qualification':False,'clinical_use_authorized':False}))
