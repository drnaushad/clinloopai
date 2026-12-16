"""Read-only audit of every frozen historical request; no historical repairs."""
from pathlib import Path
import sys,json,hashlib,collections,re
C=Path(__file__).resolve().parent.parent;R=C/'clinloopai-scientific-s01-s02-20261204';H=C/'clinloopai-local-qualification-20261203';Q=H/'qualification/local-20261203';E=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from src.clinloop_engine import research_second_reader as reader
from src.clinloop_engine.long_document import _verify_output,plan_document
from src.clinloop_engine.model_json import strict_object
sys.path.insert(0,str(R/'tests'));from test_t16_independent_long_document import make
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
p=load(Q/'protocol.json');packet=load(Q/'common-reference.json');docs={d['id']:d for d in packet['documents']};cases={c['id']:c for c in packet['cases']};ledger=[];totals=collections.Counter();models={}
for model in p['models']:
 counts=collections.Counter()
 for file in sorted((Q/'raw'/model.replace(':','_')).glob('*/*-record.json')):
  rec=load(file);request=file.with_name(file.name.replace('-record.json','-request.json'));req=load(request);raw=file.with_name(file.name.replace('-record.json','-response.bytes'));assert sha(raw)==rec['response_sha256']
  text=req['payload']['prompt'][len(p['prompts']['prompt_prefix']):];assert req['payload']['prompt'].startswith(p['prompts']['prompt_prefix']) and req['payload']['system']==p['prompts']['system']
  cid=file.parent.name.removeprefix('repeat-');doc=docs[cases[cid]['document_ids'][0]];env,rev=make(doc['text']);chunks=plan_document(env,rev).to_dict()['chunks'];chunk=next(ch for ch in chunks if ch['id']==req['chunk_id']);assert text==chunk['text'];assert text==doc['text'][req['chunk_start']:req['chunk_end']]
  labels=[];items=[];data=rec.get('response',{})
  if rec.get('http_status')!=200 or not raw.read_bytes():labels.append('transport_failure')
  if not(data.get('done') is True and data.get('done_reason')=='stop'):labels.append('generation_incomplete')
  try:
   parsed=strict_object(data.get('response',''),fenced=True)
   valid=set(parsed)=={'items','abstain'} and type(parsed['items']) is list and len(parsed['items'])<=30 and type(parsed['abstain']) is bool and not(parsed['abstain'] and parsed['items'])
   if not valid:raise ValueError()
  except (TypeError,ValueError):parsed=None;labels.append('schema_failure')
  if parsed and parsed['abstain']:labels.append('explicit_abstention')
  if parsed and not parsed['items'] and not parsed['abstain']:labels.append('empty_nonabstaining_response')
  for index,item in enumerate(parsed['items'] if parsed else []):
   tags=[];quote=item.get('quote') if type(item) is dict else None
   shape=type(item) is dict and set(item)=={'category','action','quote','start','end'}
   action=item.get('action') if shape else None
   if not shape or type(action) is not str or action not in reader.ACTION or item['category']!=reader.ACTION[action][0]:tags.append('item_schema_or_action_failure')
   occurrences=[m.start() for m in re.finditer('(?='+re.escape(quote)+')',doc['text'])] if type(quote) is str and quote else []
   local=[m.start() for m in re.finditer('(?='+re.escape(quote)+')',text)] if type(quote) is str and quote else []
   if not occurrences:tags.append('quotation_not_exact_in_original')
   elif len(occurrences)>1:tags.append('repeated_quote_ambiguous')
   if shape and not(type(item['start']) is int and type(item['end']) is int and 0<=item['start']<item['end']<=len(text) and text[item['start']:item['end']]==quote):tags.append('offset_failure')
   recovered=False
   if shape and len(occurrences)==1 and len(local)==1 and action in reader.ACTION:
    corrected={**item,'start':local[0],'end':local[0]+len(quote)}
    try:
     checked,state=_verify_output({'done':True,'done_reason':'stop','items':[corrected],'abstain':False},chunk,rev)
     recovered=bool(checked) and state=='complete'
    except (ValueError,TypeError,KeyError):pass
    tags.append('localization_recoverable_review_only' if recovered else 'semantic_verifier_refusal_after_localization')
   if recovered:tags.append('target_episode_unresolved_by_contract')
   # Quote mismatch does not prove a semantic hallucination or comprehension failure.
   items.append({'index':index,'labels':tags,'occurrences_in_original':len(occurrences),'localization_recoverable_review_only':recovered,'strict_target_credit':False})
   counts.update(tags)
  counts.update(labels);ledger.append({'model':model,'case':file.parent.name,'record':str(file.relative_to(H)),'record_sha256':sha(file),'request_sha256':sha(request),'response_sha256':sha(raw),'labels':labels,'items':items,'historical_modified':False,'comprehension_human_adjudication':'unavailable'})
 models[model]=dict(counts);totals.update(counts)
assert len(ledger)==96
out={'schema':'clinloop.s01.audit.v1','baseline':'eb4f3731848a3f32cd3afe788b58f044c146a989','historical_commit':'e9f71c67c247c9f3b0b10ca6ff591ec5a9556636','requests':len(ledger),'models':models,'counts':dict(totals),'ledger':ledger,'counterfactual_only':True,'historical_scores_unchanged':True,'semantic_hallucination_and_comprehension_adjudication':'unavailable; altered quotes not automatically hallucinations','hybrid_policy':'T16 retains deterministic extraction, but historical evaluation deliberately sets entire hybrid failed if inference incomplete; rules-only still independently scored. Do not relabel degraded union complete.','target_linkage':'T11 proposals intentionally unresolved; localization cannot create subtype/target/episode identity','source_locations':['src/clinloop_engine/research_second_reader.py:58-98','src/clinloop_engine/long_document.py:113-149,211-321','qualification/evaluate_local.py:84-101','src/validation/instance_accuracy.py','src/validation/reference_integrity.py']}
(E/'s01-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'requests':96,'models':models,'totals':dict(totals)},indent=2))
