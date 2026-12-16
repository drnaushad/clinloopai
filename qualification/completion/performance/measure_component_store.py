"""Bounded ACTUAL qualified-subset archive experiment; no monolith equivalence.
Protocol: component-protocol.json. All original application limits unchanged.
"""
from pathlib import Path
from datetime import datetime,timezone
import sys,subprocess,json,time,resource,hashlib,sqlite3,os,shutil
import component_store as m
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.research_worklist import wire
E=Path(__file__).absolute().parent
SOURCE=SourceIdentity('completion-component-scale-synthetic','offline-research')

def provenance():
 root=E.parents[2]
 paths=[E/'component_store.py',E/'component_plan.py',E/'component-protocol.json',Path(__file__).absolute()]+sorted((root/'src').rglob('*.py'))
 return {'execution_environment':'host Python; separate from pinned-container locked-suite verification',
         'python_version':sys.version,'python_executable':sys.executable,'sys_platform':sys.platform,
         'os_uname':list(os.uname()),'sqlite_version':sqlite3.sqlite_version,
         'memory_measurement':'ru_maxrss peak CPU-process RSS KiB; not GPU memory',
         'fixed_as_of':'2026-12-05T00:00:00+00:00',
         'source_sha256':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
         'locked_suite_declared_source_digest':(root/'qualification/completion/tested-source-sha256.txt').read_text().strip()}


def workload(n):
 patient={'resourceType':'Patient','id':'p','meta':{'versionId':'1'}};reports=[]
 for report in range(n//4):
  text=' '.join(f'Left breast mass {label} {i+7} mm. Core biopsy of mass {label} recommended; Encounter/e{report}; .' for i,label in enumerate('ABCD'))
  reports.append({'resourceType':'DiagnosticReport','id':'r'+str(report),'meta':{'versionId':'1'},'status':'final','subject':{'reference':'Patient/p'},'issued':'2026-11-01T00:00:00Z','conclusion':text})
 return [patient]+reports

def cell(n,root):
 rows=workload(n);start=time.perf_counter();generation=m.build_archive(root,rows,SOURCE,'p',as_of=datetime(2026,12,5,tzinfo=timezone.utc),expected_generation=None);build_seconds=time.perf_counter()-start
 directory=Path(root)/'generations'/generation;manifest=json.loads((directory/'manifest.json').read_bytes())
 actual=sum(len(c['obligation_ids']) for c in manifest['components']);assert actual==n
 assert len(manifest['components'])==(n//100) and all(len(c['obligation_ids'])==100 for c in manifest['components'])
 source_bytes=m.json_bytes(rows);assert hashlib.sha256(source_bytes).hexdigest()==manifest['original_source_sha256']
 a=m.Archive(root,SOURCE,'p');cursor=None;seen=[];response=hashlib.sha256();page_max=0;pages=0;start=time.perf_counter()
 while True:
  page=a.summary(limit=100,cursor=cursor);response.update(m.json_bytes(page));page_max=max(page_max,len(wire(page)));seen.extend(r['obligation_id'] for r in page['items']);pages+=1;cursor=page['next_cursor']
  if cursor is None:break
 read_seconds=time.perf_counter()-start;assert len(seen)==len(set(seen))==n and seen==sorted(seen)
 # Restart reproduces the exact first response without a request authority cache.
 first=m.Archive(root,SOURCE,'p').summary(limit=100);assert first==a.summary(limit=100)
 disk_bytes=sum(p.stat().st_size for p in directory.rglob('*') if p.is_file())
 return {'status':'completed_qualified_subset_only','requested_obligations':n,'actual_graph_store_obligations':actual,'source_reports':n//4,'components':len(manifest['components']),'component_obligations':[len(c['obligation_ids']) for c in manifest['components']],'generation':generation,'original_source_sha256':manifest['original_source_sha256'],'component_snapshot_sha256':[c['snapshot_sha256'] for c in manifest['components']],'graph_snapshot_roundtrip_verified':True,'public_child_worklist_used':True,'full_pagination_completed':True,'pages':pages,'page_limit':100,'max_wire_bytes':page_max,'ordered_complete_response_sha256':response.hexdigest(),'build_seconds':build_seconds,'full_pagination_seconds':read_seconds,'peak_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'archive_bytes':disk_bytes,'application_qualification':False,'restart_validation':'exact first page only; not full restart pagination','host_provenance':provenance()}

if __name__=='__main__':
 if len(sys.argv)>1:print(json.dumps(cell(int(sys.argv[1]),Path(sys.argv[2]))))
 else:
  started=time.monotonic();work=E/'component-scale-artifacts';work.mkdir(exist_ok=True);receipts=E/'component-scale-receipts';receipts.mkdir(exist_ok=True);results={}
  for n in (100,1000,10000):
   budget=min(600 if n==10000 else 120,900-(time.monotonic()-started))
   if budget<=0:results[str(n)]={'status':'unrun_total_boundary'};continue
   def bounds():resource.setrlimit(resource.RLIMIT_AS,(2147483648,2147483648))
   root=work/str(n);require_new=not root.exists();assert require_new,'No retries or overwrites'
   start=time.monotonic()
   try:
    p=subprocess.run([sys.executable,__file__,str(n),str(root)],capture_output=True,text=True,timeout=budget,preexec_fn=bounds)
    (work/f'{n}.stdout.txt').write_text(p.stdout);(work/f'{n}.stderr.txt').write_text(p.stderr)
    results[str(n)]=json.loads(p.stdout) if p.returncode==0 else {'status':'refused_or_failed','returncode':p.returncode,'reason':'see_original_stderr'}
   except subprocess.TimeoutExpired as error:
    (work/f'{n}.stdout.txt').write_bytes(error.stdout or b'');(work/f'{n}.stderr.txt').write_bytes(error.stderr or b'');results[str(n)]={'status':'incomplete_timeout','budget_seconds':budget}
   for suffix in ('stdout.txt','stderr.txt'):
    artifact=work/f'{n}.{suffix}'
    if artifact.exists():shutil.copyfile(artifact,receipts/f'{n}.{suffix}')
   if results[str(n)].get('status')=='completed_qualified_subset_only':
    generation=results[str(n)]['generation'];directory=root/'generations'/generation
    for filename in ('manifest.json','original-source.json'):
     shutil.copyfile(directory/filename,receipts/f'{n}.{filename}')
    index={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in receipts.glob(str(n)+'.*') if p.is_file()}
    (receipts/f'{n}.receipt-sha256.json').write_text(json.dumps(index,indent=2)+'\n')
   results[str(n)]['wall_seconds']=time.monotonic()-start
   output={'schema':'clinloop.completion.actual-component-scale.v1','synthetic_only':True,'planning_only':False,'application_qualification':False,'workload':'NEW strict initial-report-only independent unique documentary episodes; NOT old shared Encounter/e monolithic workload','limits':'old per-component source/typedgraph/store/wire bounds unchanged; separate frozen offline protocol','results':results}
   (E/'component-actual-measurements.json').write_text(json.dumps(output,indent=2)+'\n');print(n,results[str(n)]['status'],results[str(n)]['wall_seconds'],flush=True)
