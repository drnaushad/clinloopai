"""Two actual processes, full100pages each; combined600s and2GiB perworker."""
from pathlib import Path
import sys,json,time,hashlib,subprocess,resource,os
E=Path(__file__).absolute().parent;ROOT=E.parents[2]
def pins():
 paths=sorted((ROOT/'src').rglob('*.py'))+[E/'component_store.py',E/'component_plan.py',Path(__file__).absolute()]
 return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
def bounds():resource.setrlimit(resource.RLIMIT_AS,(2147483648,2147483648))
def worker(mode):
 before=pins();assert before==json.loads((E/'final-reader-pins.json').read_text())
 sys.path[:0]=[str(E),str(ROOT/'qualification/completion/performance')]
 import component_store as m
 import measure_component_store as b
 from datetime import datetime,timezone
 start=time.perf_counter();root=E/'artifacts/10000-final';build={'generation':m.head(root)};assert build['generation'] is not None
 a=m.Archive(root,b.SOURCE,'p');cursor=None;ids=[];h=hashlib.sha256();pages=0;maximum=0
 while True:
  page=a.summary(limit=100,cursor=cursor);h.update(m.json_bytes(page));ids.extend(x['obligation_id'] for x in page['items']);pages+=1;maximum=max(maximum,len(m.wire(page)));cursor=page['next_cursor']
  assert page['clinical_use_authorized'] is False and page['authorizes_closure'] is False and page['view_id']==build['generation']
  if cursor is None:break
 assert pages==100 and len(ids)==len(set(ids))==10000 and ids==sorted(ids) and maximum<=512000
 read_seconds=time.perf_counter()-start
 # Publication allows independent paging while the build worker pages too.
 # Compare the independently collected digest only against its completed receipt.
 deadline=time.monotonic()+60
 while not (E/'build_final.json').exists() and time.monotonic()<deadline:time.sleep(0.05)
 expected=json.loads((E/'build_final.json').read_text());assert expected['status']=='completed_qualified_subset_only'
 assert expected['generation']==build['generation'];build=expected
 assert h.hexdigest()==build['ordered_complete_response_sha256']
 result={'mode':mode,'full_pagination_seconds':read_seconds,'pages':pages,'obligations':len(ids),'max_wire_bytes':maximum,'response_sha256':h.hexdigest(),'generation':build['generation']}
 if mode=='read_replay_recovery':
  assert m.build_archive(root,b.workload(10000),b.SOURCE,'p',as_of=datetime(2026,12,5,tzinfo=timezone.utc),expected_generation=build['generation'])==build['generation']
  orphan=root/'generations'/('0'*64);orphan.mkdir();(orphan/'manifest.json').write_text('{}');stage=root/'.stage-interrupted';stage.mkdir();(stage/'partial').write_text('unpublished')
  assert m.head(root)==build['generation'] and m.Archive(root,b.SOURCE,'p').summary(limit=100)['view_id']==build['generation']
  result.update(identical_replay_same_head=True,uncommitted_orphan_and_stage_invisible=True,automatic_orphan_recovery=False,process_kill_recovery_tested=False)
 assert before==pins(),'source files changed during worker'
 result.update(worker_seconds=time.perf_counter()-start,peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,executed_source_sha256=before,source_pins_stable_through_execution=True,application_qualification=False,clinical_use_authorized=False)
 print(json.dumps(result))
if len(sys.argv)>1:worker(sys.argv[1])
else:
 assert not (E/'final-reader.json').exists();start=time.perf_counter();results=[];status='passed'
 for mode in ('read_replay_recovery','fresh_process_restart'):
  try:
   p=subprocess.run([sys.executable,__file__,mode],capture_output=True,text=True,timeout=600-(time.perf_counter()-start),preexec_fn=bounds,env={**os.environ,'PYTHONPATH':str(ROOT)})
   (E/(mode+'.stdout.txt')).write_text(p.stdout);(E/(mode+'.stderr.txt')).write_text(p.stderr)
   if p.returncode!=0:status='failed';results.append({'mode':mode,'returncode':p.returncode});break
   results.append(json.loads(p.stdout))
  except subprocess.TimeoutExpired as error:
   (E/(mode+'.stdout.txt')).write_bytes(error.stdout or b'');(E/(mode+'.stderr.txt')).write_bytes(error.stderr or b'');status='timeout';break
 result={'status':status,'runs':results,'combined_seconds':time.perf_counter()-start,'combined_budget_seconds':600,'address_space_bytes_per_worker':2147483648,'actual_process_restart':len(results)==2 and status=='passed','application_qualification':False,'clinical_use_authorized':False}
 (E/'final-reader.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':status,'combined_seconds':result['combined_seconds']}))
