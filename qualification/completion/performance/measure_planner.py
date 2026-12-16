"""Three separate bounded synthetic planner cells; no graph/store scalability claim."""
from pathlib import Path
import sys,time,json,resource,subprocess,statistics,hashlib
from component_plan import plan
from src.clinloop_engine.source_identity import SourceIdentity
SOURCE=SourceIdentity('completion-scale-synthetic','ehr')

def measure(n):
 text=' '.join(f'Left breast mass {label} {i+7} mm. Core biopsy of mass {label} recommended; Encounter/e.' for i,label in enumerate('ABCD'))
 rows=[{'resourceType':'Patient','id':'p','meta':{'versionId':'1'}}]+[{'resourceType':'DiagnosticReport','id':'r'+str(i),'meta':{'versionId':'1'},'status':'final','subject':{'reference':'Patient/p'},'issued':'2026-11-01T00:00:00Z','conclusion':text} for i in range(n//4)]
 samples=[];digests=[]
 for _ in range(7):
  start=time.perf_counter();result=plan(rows,SOURCE,'p');samples.append(time.perf_counter()-start);digests.append(result['manifest_digest'])
 assert len(set(digests))==1
 return {'status':'planner_completed_only','requested_obligations':n,'source_reports':n//4,'components':len(result['components']),'samples_seconds':samples,'median_seconds':statistics.median(samples),'peak_rss_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'manifest_bytes':len(json.dumps(result).encode()),'manifest_sha256':result['manifest_digest'],'graph_build_completed':False,'store_or_pagination_completed':False}

if __name__=='__main__':
 if len(sys.argv)>1:print(json.dumps(measure(int(sys.argv[1]))))
 else:
  result={'schema':'clinloop.completion.planner-measurements.v1','synthetic_only':True,'planning_only':True,'results':{}}
  for n in (100,1000,10000):
   def bounds():resource.setrlimit(resource.RLIMIT_AS,(2147483648,2147483648))
   p=subprocess.run([sys.executable,__file__,str(n)],capture_output=True,text=True,timeout=30,preexec_fn=bounds)
   assert p.returncode==0,p.stderr;result['results'][str(n)]=json.loads(p.stdout)
  print(json.dumps(result,indent=2))
