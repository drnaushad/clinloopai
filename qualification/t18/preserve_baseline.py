from pathlib import Path
import hashlib,json,subprocess
E=Path(__file__).resolve().parent;C=E.parent;R=C/'clinloopai-phase1b-t17-20261203'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior=json.loads((C/'phase1b-t17-20261203-evidence/preservation-before.json').read_text());old=json.loads((C/'phase1b-t16-20261203-evidence/preservation-source-manifest.json').read_text());records=old+prior['new_protected']
def git(*args):return subprocess.check_output(['git','-C',str(R),*args],text=True)
records.append({'path':str(R),'head':git('rev-parse','HEAD'),'status':git('status','--porcelain'),'tracked_fingerprints':{n:sha(R/n) for n in git('ls-files').splitlines() if (R/n).is_file()}})
assert git('rev-parse','HEAD').strip()=='4fb6416c976cc8543cb82de8967fdd27f2afa522' and git('status','--porcelain')==''
for r in records:
 for n,h in r['tracked_fingerprints'].items():assert sha(Path(r['path'])/n)==h
files=[]
for p in sorted((C/'phase1b-t17-20261203-evidence').rglob('*')):
 if 'private' in p.relative_to(C/'phase1b-t17-20261203-evidence').parts or '__pycache__' in p.parts:continue
 if p.is_file():files.append({'path':str(p),'sha256':sha(p)})
(E/'preservation-before.json').write_text(json.dumps({'workspaces':records,'prior_evidence':files},indent=2)+'\n')
print('Protected',len(records),'workspaces;',sum(len(r['tracked_fingerprints']) for r in records),'tracked fingerprints;',len(files),'prior public evidence files.')
