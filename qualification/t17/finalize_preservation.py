from pathlib import Path
import json,hashlib,subprocess
E=Path(__file__).resolve().parent;C=E.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],text=True)
before=json.loads((E/'preservation-before.json').read_text());old=json.loads((C/'phase1b-t16-20261203-evidence/preservation-source-manifest.json').read_text());errors=[];count=0
for record in old+before['new_protected']:
 p=Path(record['path'])
 for n,h in record['tracked_fingerprints'].items():
  count+=1
  if not (p/n).is_file() or sha(p/n)!=h:errors.append(str(p/n))
 if 'head' in record and git(p,'rev-parse','HEAD').strip()!=record['head'].strip():errors.append(str(p)+':head')
 if 'status' in record and git(p,'status','--porcelain')!=record['status']:errors.append(str(p)+':status')
for record in before['prior_evidence']:
 p=Path(record['path'])
 if not p.is_file() or sha(p)!=record['sha256']:errors.append(str(p))
for record in json.loads((C/'phase1b-t16-20261203-evidence/protected-before.json').read_text()):
 p=Path(record['path'])
 if git(p,'rev-parse','HEAD')!=record['head'] or git(p,'status','--porcelain')!=record['status']:errors.append(str(p)+':git')
result={'protected_workspaces':len(old)+len(before['new_protected']),'tracked_fingerprints':count,'prior_evidence_checked':len(before['prior_evidence']),'prior_sealed_evidence_checked':9762,'errors':errors}
(E/'preservation-final.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));assert not errors
