"""Frozen 600s/2GiB subprocesses; new artifact paths only, never overwrites."""
import sys,subprocess,resource,time,json,hashlib,os
from pathlib import Path
E=Path(__file__).absolute().parent;ROOT=E.parents[2]
def bounds():resource.setrlimit(resource.RLIMIT_AS,(2147483648,2147483648))
def pins():
 paths=sorted((ROOT/'src').rglob('*.py'))+[E/'component_store.py',E/'component_plan.py',Path(__file__).absolute()]
 return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
def worker(mode):
 execution_pins=pins()
 if mode=='build_final':assert execution_pins==json.loads((E/'final-execution-pins.json').read_text())
 sys.path.insert(0,str(E));sys.path.insert(1,str(ROOT/'qualification/completion/performance'))
 import component_store as m
 import measure_component_store as bench
 from datetime import datetime,timezone
 start=time.perf_counter();root=E/'artifacts'/('10000-final' if mode=='build_final' else '10000')
 if mode in ('build','build_final'):
  assert not root.exists();root.parent.mkdir(exist_ok=True);r=bench.cell(10000,root)
 else:
  a=m.Archive(root,bench.SOURCE,'p');cursor=None;seen=[];h=hashlib.sha256();pages=0
  while True:
   page=a.summary(limit=100,cursor=cursor);h.update(m.json_bytes(page));seen.extend(x['obligation_id'] for x in page['items']);pages+=1;cursor=page['next_cursor']
   assert len(m.wire(page))<=512000 and page['clinical_use_authorized'] is False
   if cursor is None:break
  assert len(seen)==len(set(seen))==10000 and seen==sorted(seen) and pages==100
  original=json.loads((E/'build.json').read_text());assert h.hexdigest()==original['ordered_complete_response_sha256']
  r={'pages':pages,'obligations':len(seen),'ordered_complete_response_sha256':h.hexdigest()}
  if mode=='replay_recovery':
   old=m.head(root);assert m.build_archive(root,bench.workload(10000),bench.SOURCE,'p',as_of=datetime(2026,12,5,tzinfo=timezone.utc),expected_generation=old)==old
   orphan=root/'generations'/('0'*64);orphan.mkdir();(orphan/'manifest.json').write_text('{}');stage=root/'.stage-interrupted';stage.mkdir();(stage/'partial').write_text('unpublished')
   assert m.head(root)==old and m.Archive(root,bench.SOURCE,'p').summary(limit=100)['view_id']==old
   r['replay_same_head']=True;r['uncommitted_orphan_and_stage_ignored']=True;r['automatic_orphan_recovery_implemented']=False
 assert pins()==execution_pins,'Source files changed during worker'
 r.update(executed_source_sha256=execution_pins,source_pins_stable_through_execution=True,mode=mode,wall_seconds=time.perf_counter()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,synthetic_only=True,clinical_use_authorized=False,candidate_sha256=hashlib.sha256((E/'component_store.py').read_bytes()).hexdigest())
 print(json.dumps(r))
if len(sys.argv)>2:worker(sys.argv[2])
else:
 mode=sys.argv[1];assert not (E/(mode+'.json')).exists();start=time.perf_counter()
 try:
  p=subprocess.run([sys.executable,__file__,'worker',mode],capture_output=True,text=True,timeout=600,preexec_fn=bounds,env={**os.environ,'PYTHONPATH':str(ROOT)})
  (E/(mode+'.stdout.txt')).write_text(p.stdout);(E/(mode+'.stderr.txt')).write_text(p.stderr)
  r=json.loads(p.stdout) if p.returncode==0 else {'status':'failed','returncode':p.returncode}
 except subprocess.TimeoutExpired as e:
  (E/(mode+'.stdout.txt')).write_bytes(e.stdout or b'');(E/(mode+'.stderr.txt')).write_bytes(e.stderr or b'');r={'status':'timeout','budget_seconds':600}
 (E/(mode+'.json')).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'mode':mode,'status':r.get('status','complete'),'wall_seconds':time.perf_counter()-start}))
