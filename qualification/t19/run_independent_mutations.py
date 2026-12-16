"""Bounded synthetic copied-source mutants, no repository implementation edits."""
import pathlib,hashlib,json,subprocess,sys,time
ROOT=pathlib.Path.cwd();OUT=ROOT.parent/'phase1b-t19-20261203-evidence'/'independent-mutations';OUT.mkdir(exist_ok=True)
api=ROOT/'src/clinloop_engine/authorized_api.py';runtime=ROOT/'src/clinloop_engine/api.py'
base=api.read_text();legacy=runtime.read_text()
mutants=[
('summary-count',base,"'summary':('list','count')","'summary':('list',)",'summary_requires_both'),
('source-binding',base,'if source!=self.boundary.policy.store.source.key:raise PolicyError()','if False:raise PolicyError()','summary_is_allowed_only'),
('final-disclosure',base,'if not all(self.boundary.policy.revalidate(d,principal,patient,a) for d,a in zip(checks,actions)):raise PolicyError()','if False:raise PolicyError()','response_serialization_expiry'),
('access-chain',base,'if not legacy.verify_access_chain():raise PolicyError()','if False:raise PolicyError()','tampered_access_chain'),
('access-anchor',base,'if expected is not None:','if False:','tail_deletion'),
('workflow-scope',base,"'workflow':('workflow',)","'workflow':('list','count')",'workflow_requires_permission'),
('audit-projection',base,"return {'records':[{'id':r['id'],'ts':r['ts'],'action':'authorized_access'} for r in rows if patient in r['patients']], 'clinical_use_authorized':False}","return {'records':rows,'clinical_use_authorized':False}",'audit_route_cannot_disclose'),
('default-entrypoint',legacy,'app = create_authorized_app()','pass # MUTANT: historical application remains deployed','default_serving_object'),
]
runner=OUT/'execute_mutant.py';runner.write_text('''import sys,types,pathlib,pytest\nsys.path.insert(0,str(pathlib.Path.cwd()))\npath=pathlib.Path(sys.argv[1]);name=sys.argv[2];original=sys.argv[3];selector=sys.argv[4]\nmodule=types.ModuleType(name);module.__file__=original;module.__package__='src.clinloop_engine';sys.modules[name]=module\nexec(compile(path.read_text(),original,'exec'),module.__dict__)\nimport src.clinloop_engine as parent\nsetattr(parent,name.rsplit('.',1)[-1],module)\nraise SystemExit(pytest.main(['tests/test_t19_independent.py','-q','-k',selector]))\n''')
results=[]
for name,source,old,new,selector in mutants:
 if source.count(old)!=1:raise RuntimeError((name,source.count(old)))
 changed=source.replace(old,new);path=OUT/(name+'.py');path.write_text(changed)
 original=runtime if name=='default-entrypoint' else api;module='src.clinloop_engine.'+('api' if name=='default-entrypoint' else 'authorized_api')
 started=time.monotonic();result=subprocess.run([sys.executable,'-B',str(runner),str(path),module,str(original),selector],capture_output=True,text=True,timeout=45)
 (OUT/(name+'.log')).write_text(result.stdout+result.stderr)
 record={'name':name,'selector':selector,'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'mutant_sha256':hashlib.sha256(changed.encode()).hexdigest(),'exit':result.returncode,'seconds':round(time.monotonic()-started,3),'killed':result.returncode==1 and 'failed' in result.stdout}
 results.append(record);print(json.dumps(record),flush=True)
(OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(0 if all(r['killed'] for r in results) else 1)
