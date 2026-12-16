"""Offline exact frozen-source/request/response audit; no app imports/network."""
from pathlib import Path
import json,hashlib,base64,zlib,collections
Q=Path(__file__).resolve().parent

def audit():
 p=json.loads((Q/'protocol.json').read_text());receipt=json.loads((Q/'source-snapshot-receipt.json').read_text());archive=(Q/'frozen-source.json.zlib.b64').read_bytes()
 assert hashlib.sha256((Q/'protocol.json').read_bytes()).hexdigest()==receipt['protocol_sha256']
 assert hashlib.sha256(archive).hexdigest()==receipt['archive_sha256']
 decoded=zlib.decompress(base64.b64decode(archive));assert hashlib.sha256(decoded).hexdigest()==receipt['decoded_json_sha256'];files=json.loads(decoded)
 assert set(files)==set(p['source_hashes'])
 for name,b64 in files.items():assert hashlib.sha256(base64.b64decode(b64)).hexdigest()==p['source_hashes'][name]
 assert hashlib.sha256(json.dumps(p['source_hashes'],sort_keys=True,separators=(',',':')).encode()).hexdigest()==receipt['source_hash_map_sha256']
 assert len(p['cells'])==64 and p['retries']==0;counts=collections.Counter();pairs=0
 for c in p['cells']:
  id=c['id'];r=json.loads((Q/'actual'/(id+'-record.json')).read_text());assert all(r[k]==c[k] for k in ['id','model','case_id','split','purpose','repeat','structured']);counts[r['status']]+=1
  if 'request' in c:assert hashlib.sha256(json.dumps(c['request'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==c['request_sha256']
  if (Q/'actual'/(id+'-request.json')).exists():
   assert json.loads((Q/'actual'/(id+'-request.json')).read_text())==c
   raw=(Q/'actual'/(id+'-response.bytes')).read_bytes();assert len(raw)==r['response_bytes'] and hashlib.sha256(raw).hexdigest()==r['response_sha256'];pairs+=1
   if 'response' in r:assert json.loads(raw)==r['response']
  else:assert r['status'] in {'refused','unrun'} and not r['submission_attempted'] and not r['actual_inference']
  if r['actual_inference']:assert r['response']['model']==c['model'] and r['response']['done'] is True
 result={'frozen_files_verified':len(files),'planned_cells_verified':64,'request_response_pairs_verified':pairs,'statuses':dict(counts),'network_calls':0,'clinical_use_authorized':False};print(json.dumps(result));return result
if __name__=='__main__':audit()
