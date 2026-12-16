from pathlib import Path
import shutil,subprocess,tempfile,json,hashlib
ROOT=Path(__file__).resolve().parent.parent/'clinloopai-phase1b-t18-20261203'; E=Path(__file__).resolve().parent
p=ROOT/'src/clinloop_engine/authorization.py';raw=p.read_text()
mutants=[('drop-postcallback-policy-freshness',"require(fresh.allowed and post_root==root and post['revision']==state['revision'])","require(True)",'test_callback_cannot_change_policy_then_return_stale_result or test_expiry_during_callback_rejects_output or test_mutated_principal_during_callback_rejects_output'),('allow-deferred-output',"payload=canonical(result);require(len(payload.encode('utf8'))<=512000)\n                            result=json.loads(payload)","payload='null'\n                            result=result",'test_lazy_or_nonfinite_callback_output_is_refused')]
results=[]
for name,old,new,test in mutants:
    d=Path(tempfile.mkdtemp(prefix='t18-postguard-mutant-'))
    try:
        for dirname in ('src','tests','data'):shutil.copytree(ROOT/dirname,d/dirname,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        assert old in raw,name
        (d/'src/clinloop_engine/authorization.py').write_text(raw.replace(old,new,1))
        run=subprocess.run(['python','-m','pytest','tests/test_t18_enforcement_boundaries.py','-q','-k',test],cwd=d,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (E/('independent-mutant-'+name+'.txt')).write_text(run.stdout)
        results.append({'mutation':name,'returncode':run.returncode,'killed':run.returncode==1 and 'failed' in run.stdout and 'ERROR collecting' not in run.stdout})
    finally:shutil.rmtree(d)
(E/'independent-postguard-mutations.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw.encode()).hexdigest(),'results':results},indent=2)+'\n')
print(results);assert all(r['killed'] for r in results)
