from pathlib import Path
import json,hashlib,subprocess
E=Path(__file__).resolve().parent;C=E.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],text=True)
previous=json.loads((C/'phase1b-t16-20261203-evidence/preservation-source-manifest.json').read_text())
checks=[]
for item in previous:
 p=Path(item['path']);bad=[f for f,h in item['tracked_fingerprints'].items() if not (p/f).is_file() or sha(p/f)!=h]
 checks.append({'path':str(p),'files':len(item['tracked_fingerprints']),'mismatches':bad})
extra=[]
for name in ['clinloopai-phase1b-t16-20261203','clinloopai-local-qualification-20261203','clinloopai-epic-qualification-20261203']:
 p=C/name;files={f:sha(p/f) for f in git(p,'ls-files').splitlines() if (p/f).is_file()};extra.append({'path':str(p),'head':git(p,'rev-parse','HEAD').strip(),'status':git(p,'status','--porcelain'),'tracked_fingerprints':files})
old=json.loads((C/'phase1b-t16-20261203-evidence/protected-before.json').read_text())
for row in old:
 p=Path(row['path']);checks.append({'path':str(p),'head_unchanged':git(p,'rev-parse','HEAD')==row['head'],'status_unchanged':git(p,'status','--porcelain')==row['status']})
prior_evidence=[]
for folder in ['phase1b-t16-20261203-evidence']:
 p=C/folder
 prior_evidence.extend({'path':str(f),'sha256':sha(f)} for f in sorted(p.rglob('*')) if f.is_file())
result={'schema':'clinloop.t17.preservation.v1','prior_source_checks':checks,'new_protected':extra,'prior_evidence':prior_evidence}
(E/'preservation-before.json').write_text(json.dumps(result,indent=2)+'\n')
assert all(not x.get('mismatches') and x.get('head_unchanged',True) and x.get('status_unchanged',True) for x in checks)
print('preserved old tracked',sum(x.get('files',0) for x in checks),'new',sum(len(x['tracked_fingerprints']) for x in extra),'evidence',len(prior_evidence))
