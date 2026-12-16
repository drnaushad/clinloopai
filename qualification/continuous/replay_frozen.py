"""Re-score historical raw responses with their EXACT frozen source; no inference."""
from pathlib import Path
import sys,subprocess,tempfile,zipfile,io,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent
COMMIT='1d68c2b80ea76555634508d2f84ed7df9d5afe0c'
def run():
 archive=subprocess.check_output(['git','archive','--format=zip',COMMIT],cwd=R)
 with tempfile.TemporaryDirectory(prefix='clinloop-frozen-replay-') as directory:
  root=Path(directory)
  with zipfile.ZipFile(io.BytesIO(archive)) as z:
   assert all((root/n).resolve().is_relative_to(root) for n in z.namelist());z.extractall(root)
  target=root/'qualification/continuous';shutil.copytree(Q/'actual',target/'actual')
  p=subprocess.run([sys.executable,'-B',str(target/'evaluate.py')],cwd=root,text=True,capture_output=True,timeout=120)
  assert p.returncode==0,p.stderr
  for name in ['scientific-results.json','resource-results.json','error-ledger.json','graph-verification.json']:
   assert json.loads((target/name).read_text())==json.loads((Q/name).read_text()),name
  print('Frozen model-source replay matches all four recorded result artifacts; no model called.')
if __name__=='__main__':run()
