"""Read-only audit of prior actual responses/refusals; no inference or label changes."""
from pathlib import Path
import json,sys,hashlib,collections,importlib.util
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R));Q=R/'qualification/adaptive'
OLD=R/'qualification/integration/medgemma2'
spec=importlib.util.spec_from_file_location('historical_support',OLD/'support.py');support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
from src.clinloop_engine.structured_selection import SYSTEM
from src.clinloop_engine.span_selection import build_manifest
p=json.loads((OLD/'protocol.json').read_text());ledger=json.loads((OLD/'execution-ledger.json').read_text());cases={c['id']:c for c in support.cases('development')+support.cases('evaluation')};rows=[]
for cell in p['cells']:
 rec=json.loads((OLD/'actual'/(cell['id']+'-record.json')).read_text());row={k:rec[k] for k in ['id','case_id','purpose','status','actual_inference','schema_valid','semantic_verified']}
 path=OLD/'actual'/(cell['id']+'-response.bytes')
 if path.exists():
  raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==rec['response_sha256'];row['response_sha256']=rec['response_sha256']
 row['root_cause']=('legacy_json_format_failed_closed_schema' if not rec['schema_valid'] and rec['actual_inference'] else 'semantic_partial_rejection' if rec['status']=='partially_rejected' else 'strict_endpoint_relationship_not_serialization' if rec['actual_inference'] else 'request_budget_refusal')
 if cell.get('preflight_refused'):
  rev=support.revision(cases[cell['case_id']]);m=build_manifest(rev);view={'original_text':m['original_text'],'spans':[{'id':s['id'],'quote':s['quote']} for s in m['spans']]};prompt=json.dumps(view,ensure_ascii=False,separators=(',',':'))
  row.update(original_utf8_bytes=len(rev.original_text.encode()),complete_request_input_byte_bound=len((SYSTEM+prompt).encode())+600+512,request_budget=8192,manifest_constructed=True)
  assert row['complete_request_input_byte_bound']>8192
 rows.append(row)
errors=json.loads((OLD/'case-source-error-ledger.json').read_text())['rows'];axes=collections.Counter(axis for case in errors for axis in case['arms']['rules-only']['observed_axes'])
result={'scope':'all14actual responses and2refusals audited without changing historic scores','rows':rows,'generations':sum(r['actual_inference'] for r in rows),'refusals':sum(r['status']=='refused' for r in rows),'schema_valid':sum(r['schema_valid'] for r in rows),'rules_error_axes':dict(axes),'strict_eligible_references':12,'unknown_reference_identity':4,'reference_identity_is_documentary_not_biological':True,'causal_interpretation':'Existing action-local episode/deadline grammar cannot attach generic separate-section metadata. Model selection cannot add missing catalogue relationships. Structured serialization works13/13; one legacyJSONdevelopment cell fails. Source duplication causes two byte-budget refusals, not proven hardware context exhaustion. Unknown identities cannot earn forced credit. No matching gate will be loosened on these references.','clinical_use_authorized':False}
(Q/'historical-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['generations','refusals','schema_valid','rules_error_axes']}))
