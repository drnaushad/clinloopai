"""Independent copied-module mutations; repository implementations untouched."""
import pathlib,hashlib,json,subprocess,sys,time
ROOT=pathlib.Path.cwd();OUT=ROOT.parent/'phase1b-t19b-20261204-evidence'/'independent-mutations';OUT.mkdir(exist_ok=True)
paths={'sources':ROOT/'src/clinloop_engine/authorized_sources.py','api':ROOT/'src/clinloop_engine/authorized_api.py'}
bases={k:p.read_text() for k,p in paths.items()}
foreign=next(line for line in bases['sources'].splitlines() if "require(r.get('id')==patient.local_id if r['resourceType']=='Patient'" in line)
mutants=[
('context-evidence-cap','api',"'model-context':('model','evidence')","'model-context':('model',)",'model_context_is_local'),
('fhir-foreign-patient','sources',foreign,'   pass # MUTANT foreign Patient ownership not validated','fhir_ingest_refuses_whole_crosspatient'),
('fhir-request-cas','sources','require(self.store.head(patient.local_id)==expected)','pass # MUTANT caller expected head ignored','fhir_ingest_uses_real'),
('job-credential-pin','sources',"row['owner']==principal.subject.id and row['credential']==principal.credential_digest","row['owner']==principal.subject.id",'job_is_pinned'),
('job-policy-root','sources',"require(self.policy._state()[1]==row['policy_root'])","pass # MUTANT policy-root pin removed",'job_is_pinned'),
('job-version-cas','sources',"body['expected_version']==row['version'] and ","",'job_cancel_cas'),
('source-head-anchor','sources','require(expected is not None and expected==self._head())','require(expected is not None)','source_integrity_faults'),
('blob-content-digest','sources','require(row is not None and sha(row[0])==key);return row[0]','require(row is not None);return row[0]','source_integrity_faults'),
]
runner=OUT/'execute_mutant.py';runner.write_text('''import sys,types,pathlib,pytest\nsys.path.insert(0,str(pathlib.Path.cwd()))\npath=pathlib.Path(sys.argv[1]);name=sys.argv[2];original=sys.argv[3];selector=sys.argv[4]\nmodule=types.ModuleType(name);module.__file__=original;module.__package__='src.clinloop_engine';sys.modules[name]=module\nexec(compile(path.read_text(),original,'exec'),module.__dict__)\nimport src.clinloop_engine as parent\nsetattr(parent,name.rsplit('.',1)[-1],module)\nraise SystemExit(pytest.main(['tests/test_t19b_independent.py','-q','-k',selector]))\n''')
results=[]
for name,kind,old,new,selector in mutants:
 source=bases[kind]
 if source.count(old)!=1:raise RuntimeError((name,source.count(old)))
 changed=source.replace(old,new);path=OUT/(name+'.py');path.write_text(changed)
 module='src.clinloop_engine.'+('authorized_sources' if kind=='sources' else 'authorized_api')
 started=time.monotonic();result=subprocess.run([sys.executable,'-B',str(runner),str(path),module,str(paths[kind]),selector],capture_output=True,text=True,timeout=45)
 (OUT/(name+'.log')).write_text(result.stdout+result.stderr)
 record={'name':name,'selector':selector,'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'mutant_sha256':hashlib.sha256(changed.encode()).hexdigest(),'exit':result.returncode,'seconds':round(time.monotonic()-started,3),'killed':result.returncode==1 and 'failed' in result.stdout}
 results.append(record);print(json.dumps(record),flush=True)
(OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(0 if all(r['killed'] for r in results) else 1)
