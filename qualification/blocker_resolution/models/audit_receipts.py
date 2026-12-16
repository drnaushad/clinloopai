"""Offline archive/raw-response audit; never imports app code or calls inference."""
import base64
import hashlib
import json
from pathlib import Path
import zlib
Q=Path(__file__).resolve().parent

def audit():
 p=json.loads((Q/'protocol.json').read_text());receipt=json.loads((Q/'source-snapshot-receipt.json').read_text())
 assert hashlib.sha256((Q/'protocol.json').read_bytes()).hexdigest()==receipt['protocol_sha256']
 archive=(Q/'inference-source-snapshot.json.zlib.b64').read_bytes()
 assert hashlib.sha256(archive).hexdigest()==receipt['archive_sha256']
 decoded=zlib.decompress(base64.b64decode(archive));assert hashlib.sha256(decoded).hexdigest()==receipt['decoded_json_sha256']
 files=json.loads(decoded);assert set(files)==set(p['source_hashes'])
 for name,b64 in files.items():assert hashlib.sha256(base64.b64decode(b64)).hexdigest()==p['source_hashes'][name]
 assert len(p['cells'])==48
 for c in p['cells']:
  id=c['id'];r=json.loads((Q/'actual'/(id+'-record.json')).read_text());raw=(Q/'actual'/(id+'-response.bytes')).read_bytes()
  assert json.loads((Q/'actual'/(id+'-request.json')).read_text())==c
  assert all(r[k]==c[k] for k in ['id','model','case_id','repeat','profile'])
  assert len(raw)==r['response_bytes'] and hashlib.sha256(raw).hexdigest()==r['response_sha256']
  assert json.loads(raw)==r['response']
  assert r['submission_attempted'] and r['actual_inference'] and r['response']['done']
  assert r['response']['model']==c['model'] and r['response']['done_reason']=='stop'
 print(json.dumps({'frozen_files_verified':len(files),'request_response_pairs_verified':len(p['cells']),'actual_generations':48,'network_calls':0}))
if __name__=='__main__':audit()
