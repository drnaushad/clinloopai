"""Run only exact container-skipped Git/Node cases on host; no patient data."""
from pathlib import Path
import os,json,subprocess,sys,xml.etree.ElementTree as ET
base=Path(__file__).resolve().parent.parent;root=base/'clinloopai-phase1b-t19b-20261204';e=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from scripts.safety_release_check import build,source_digest
assert source_digest(root)==(e/'tested-source-sha256.txt').read_text().strip()
status=build(root,e/'full-suite.xml',source_digest(root));status['candidate']='2026-12-03 Phase1B T19B isolated synthetic instance research UI draft'
(root/'data/safety_release_status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
args=[];optional=[]
for t in ET.parse(e/'full-suite.xml').getroot().iter('testcase'):
 if t.find('skipped') is None:continue
 if 'torchxrayvision' in t.attrib['name']:optional.append(t.attrib);continue
 parts=t.attrib['classname'].split('.')
 for i in range(len(parts),0,-1):
  file='/'.join(parts[:i])+'.py'
  if (root/file).is_file():
   args.append('::'.join([file,*parts[i:],t.attrib['name']]));break
 else:raise RuntimeError('Cannot resolve exact skipped test')
command=['python3','-B','-m','pytest','-q','-ra','-p','no:cacheprovider','--import-mode=importlib','--junitxml='+str(e/'host-supplement.xml'),*args]
(e/'host-supplement-command.json').write_text(json.dumps(command,indent=2)+'\n');(e/'optional-skips.json').write_text(json.dumps(optional,indent=2)+'\n')
env={k:v for k,v in os.environ.items() if not k.startswith('CLINLOOP')};env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONPATH']=str(root/'src')+':'+str(root/'tests')
r=subprocess.run(command,cwd=root,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
(e/'host-supplement.txt').write_text(r.stdout);print(r.stdout);sys.exit(r.returncode)
