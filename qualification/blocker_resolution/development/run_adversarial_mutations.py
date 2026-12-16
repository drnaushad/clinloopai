"""In-memory isolated mutations; never edit reviewed source files."""
import subprocess,sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];D=Path(__file__).parent
mutants={
 'raw-action-side-veto':("side=base._laterality(view.text)","side=base._laterality(ev.quote)"),
 'normalize-original-resource-identity':("try:ref=SourceReference(revision.patient,raw)","try:ref=SourceReference(revision.patient,NormalizedView(raw).text)"),
}
results=[]
for name,(old,new) in mutants.items():
 code="import sys,pytest\nimport src.clinloop_engine.target_intelligence as t\nfrom pathlib import Path\ns=Path(t.__file__).read_text();assert s.count("+repr(old)+")==1\nexec(compile(s.replace("+repr(old)+","+repr(new)+"),t.__file__,'exec'),t.__dict__)\nraise SystemExit(pytest.main(['-q','qualification/blocker_resolution/development/test_independent_adversarial_review.py']))"
 proc=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True)
 (D/('mutation-'+name+'.txt')).write_text(proc.stdout+proc.stderr)
 results.append(dict(mutant=name,returncode=proc.returncode,killed=proc.returncode==1,output='mutation-'+name+'.txt'))
report=dict(schema='independent-adversarial-mutations.v1',method='Separate subprocess, source mutation executed in imported module namespace only; source files untouched',results=results)
(D/'adversarial-review-cycle2-mutations.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
