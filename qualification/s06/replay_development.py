"""Development-only counterfactual replay; no new inference, no held-out access."""
from pathlib import Path
import sys,json,hashlib
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'qualification/s05')]
from cohort import CASES,revision,save
from evaluate import rules
from src.clinloop_engine import target_intelligence as target
from src.clinloop_engine.span_selection import build_manifest,verify_selection
from src.clinloop_engine.model_json import strict_object
from run import hashes
from src.clinloop_engine.span_alignment import verify_aligned_selection
from src.validation.reference_integrity import freeze_predictions,evaluate_reference
Q=R/'qualification/s05';OUT=Path(__file__).resolve().parent

def run():
 protocol=json.loads((Q/'protocol.json').read_text());assert protocol['source_hashes']==hashes(), 'Frozen S05 source changed'
 assert hashlib.sha256((Q/'reference-manifest.json').read_bytes()).hexdigest()==protocol['reference_manifest_sha256']
 packet=json.loads((Q/'reference-packet.json').read_text());manifest=json.loads((Q/'reference-manifest.json').read_text());rows=[];arms={}
 # Held-out records are not opened or re-scored by this prospective adapter.
 for model in protocol['models']:
  for profile in ['opaque','aliases']:
   name=model+'/'+profile;arms[name]={}
   for c in CASES:
    if c['split']!='development':continue
    cell=next(x for x in protocol['cells'] if x['model']==model and x['profile']==profile and x['case_id']==c['id'] and not x['repeat']);record_path=Q/'actual'/(cell['id']+'-record.json');record=json.loads(record_path.read_text());rev=revision(c);m=build_manifest(rev,profile=profile)
    assert m['id']==cell['manifest_id'] and m['revision_id']==cell['revision_id']
    assert all(record[k]==cell[k] for k in ['id','model','case_id','profile','repeat'])
    assert record['status'] in {'accepted','failed','unrun'}
    if record['actual_inference']:
     assert json.loads((Q/'actual'/(cell['id']+'-request.json')).read_text())==cell
     raw=(Q/'actual'/(cell['id']+'-response.bytes')).read_bytes()
     assert hashlib.sha256(raw).hexdigest()==record['response_sha256'] and len(raw)==record['response_bytes']
     if 'response' in record:assert json.loads(raw)==record['response']
    else:assert record['status']=='unrun'
    if record['status']=='accepted':
     assert record['actual_inference'] is True and record['response']['model']==model and record['response']['done'] is True and record['response']['done_reason']=='stop'
     assert strict_object(record['response']['response'],fenced=True)==record['parsed']
     assert verify_selection(rev,cell['manifest_id'],record['parsed'],profile=profile)==record['verified']
    row=dict(cell_id=cell['id'],case_id=c['id'],model=model,profile=profile,original_status=record['status'],record_sha256=hashlib.sha256(record_path.read_bytes()).hexdigest(),new_actual_inference=False,counterfactual_recovery=True)
    if record['status']=='accepted' and not record['parsed']['abstain']:
     v=verify_aligned_selection(rev,m['id'],record['parsed'],profile=profile);catalog=target.build_catalog(rev,profile='s04');report=target.reconcile(rev,catalog.id,v['selection'],profile='s04');selected=set(v['selection']['candidate_ids']);accepted=[o for o in report.obligations if o.coverage.mode=='all_explicit' and any(k.id in selected and k.action_evidence==o.recommendation and k.finding_ids==tuple(t.id for t in o.coverage.required_mentions) for k in catalog.candidates)]
     arms[name][c['id']]=rules(c,report,accepted);row.update(before_selected=len(record['verified']['selection']['candidate_ids']),after_selected=len(selected),derived_span_resolutions=v['derived_span_resolutions'],remaining_rejections=v['rejections'])
    else:arms[name][c['id']]=dict(status=record['status'] if record['status']!='accepted' else 'review_required',instances=[])
    rows.append(row)
 commitment=freeze_predictions(arms,manifest);metrics=evaluate_reference(packet,manifest,arms,commitment,partition='development',reps=100,seed=20261204)
 save(OUT/'development-predictions.json',arms);save(OUT/'development-commitment.json',commitment);save(OUT/'development-results.json',metrics)
 save(OUT/'development-replay.json',dict(schema='clinloop.s06.counterfactual.v1',actual_inference=False,counterfactual_recovery=True,evaluation_replayed=False,clinical_use_authorized=False,models_qualified=[],rows=rows,alignment_source_sha256=hashlib.sha256((R/'src/clinloop_engine/span_alignment.py').read_bytes()).hexdigest(),limitation='Prospective exact-clause adapter evaluated on development only. Original 104-call inference and S05 scores unchanged. Fresh frozen actual qualification required.'))
 print(json.dumps(dict(development_cells=len(rows),span_alignments=sum(len(x.get('derived_span_resolutions',[])) for x in rows),new_selected=sum(x.get('after_selected',0)-x.get('before_selected',0) for x in rows),actual_inference=False)))
if __name__=='__main__':run()
