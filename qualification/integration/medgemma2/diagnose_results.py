"""Post-score descriptive error axes; never changes predictions or reference truth."""
from pathlib import Path
import json,hashlib,collections
Q=Path(__file__).resolve().parent;REF=Q.parent/'reference'
def run():
 p=json.loads((Q/'protocol.json').read_text());packet=json.loads((REF/'frozen-reference.json').read_text());docs={d['id']:d for d in packet['documents']};cohort=[c for c in packet['cases'] if c['partition']=='evaluation'];errors=json.loads((Q/'error-ledger.json').read_text());rows=[]
 for model in p['models']:
  d=Q/'derived'/model.replace(':','_');predictions=json.loads((d/'predictions.json').read_text());results=json.loads((d/'results.json').read_text())
  for case in cohort:
   cid=case['id'];refs=case['reference']['instances'];cell=next(c for c in p['cells'] if c['model']==model and c['case_id']==cid and c['purpose']=='primary');record=json.loads((Q/'actual'/(cell['id']+'-record.json')).read_text());processing=next(x for x in errors if x['model']==model and x['case_id']==cid);arms={}
   context=[]
   for docid in case['document_ids']:
    document=docs[docid];text=document['text'];assert hashlib.sha256(text.encode()).hexdigest()==document['sha256'];context.append(dict(document_id=docid,version=document['version'],sha256=document['sha256'],start=0,end=len(text),quote=text,anchor_role='complete_case_context_not_prediction_support'))
   for arm,bycase in predictions.items():
    pred=bycase[cid];out=pred['instances'];score=next(c for c in results['metrics']['arms'][arm]['cases'] if c['case_id']==cid);axes=[]
    if pred['status']!='accepted':axes.append('processing_'+pred['status'])
    if not refs and out:axes.append('recommendation_false_positive_in_reference_negative_case')
    if any(r['finding'] is None or r['episode'] is None for r in refs):axes.append('reference_unknown_identity_retained_in_denominator')
    if any(not x['grounded'] for x in out):axes.append('raw_proposal_source_action_not_grounded')
    comparisons=[]
    for ref in refs:
     # Candidate alignment is descriptive only: same source-patient-label-action,
     # not an adjudicated match or a change to the exact endpoint.
     candidates=[x for x in out if all(x[k]==ref[k] for k in ['source','patient','finding','action'])]
     detail={'reference_id':ref['id'],'reference_unknown_fields':[k for k in ['finding','episode'] if ref[k] is None],'known_reference_episode':ref['episode'],'known_reference_deadline':ref['deadline'],'same_label_action_candidate_ids':[x['id'] for x in candidates],'candidate_differences':[]}
     if not candidates:detail['candidate_alignment']='none; cannot attribute exact miss solely to episode/deadline'
     for x in candidates:
      differences={k:{'reference':ref[k],'prediction':x[k]} for k in ['finding','action','episode','deadline'] if x[k]!=ref[k]}
      detail['candidate_differences'].append({'prediction_id':x['id'],'differences':differences})
      if ref['episode'] is not None and x['episode'] is None:axes.append('source_explicit_episode_unattached_on_same_label_action_candidate')
      if ref['deadline'] is not None and x['deadline'] is None:axes.append('source_explicit_deadline_unattached_not_identity_endpoint')
     comparisons.append(detail)
    arms[arm]={'status':pred['status'],'metrics':score['metrics'],'observed_axes':sorted(set(axes)),'references':refs,'reference_evidence':case['evidence'],'predictions':out,'prediction_evidence':pred.get('evidence',{}),'descriptive_candidate_comparisons':comparisons,'causal_adjudication':'not_established; axes describe recorded fields, not clinical causality'}
   rows.append({'model':model,'case_id':cid,'language':case['reference']['language'],'source_anchors':context,'model_processing':{k:record.get(k) for k in ['status','actual_inference','schema_valid','semantic_verified','semantic_error_type','semantic_error_message','error_type','error_message','reason']},'verified_item_rejections':record.get('verified',{}).get('rejections',[]),'policy_completeness':processing,'arms':arms})
 result={'scope':'post-score source-grounded descriptive error axes; no model calls, reference/prediction changes, parser tuning, or causal clinical adjudication','endpoint_note':'deadline errors are separate from exact identity matching; unknown finding/episode identities cannot earn a forced exact match','rows':rows,'rows_count':len(rows),'clinical_use_authorized':False}
 (Q/'case-source-error-ledger.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Wrote',len(rows),'model/case source-grounded rows')
if __name__=='__main__':run()
