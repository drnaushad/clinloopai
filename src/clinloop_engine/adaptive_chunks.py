"""Inactive T15/T16 exact-source requests with global, revision-bound span IDs.

Planning coverage is not model processing or clinical completeness. No transport.
"""
import hashlib,json
from pathlib import Path
from .long_document import plan_document
from .span_selection import build_manifest,ACTIONS
from .structured_selection import SYSTEM,verify_generated_selection
from .target_intelligence import build_catalog,require
from .source_envelope import canonical
from .model_json import strict_object

VERSION='clinloop.adaptive-chunks.v1'

def plan_requests(envelope,revision,model,*,budget_bytes=1400,max_chunks=16):
    require(type(model) is str and bool(model) and type(budget_bytes) is int and 1<=budget_bytes<=1400
            and type(max_chunks) is int and 1<=max_chunks<=16)
    source=plan_document(envelope,revision,budget_bytes=budget_bytes,context_tokens=8192,output_tokens=600).to_dict()
    require(len(source['chunks'])<=max_chunks)
    manifest=build_manifest(revision);catalog=build_catalog(revision,profile='s04')
    finding_spans={f.mention.evidence.id for f in catalog._report.findings};requests=[]
    for chunk in source['chunks']:
        local=[s for s in manifest['spans'] if chunk['start']<=s['start']<chunk['end']]
        rows=[s for s in manifest['spans'] if s in local or s['source_span_id'] in finding_spans]
        actions=[s['id'] for s in local];ids=[s['id'] for s in rows]
        action_property={'type':'string',**({'enum':actions} if actions else {})}
        target_property={'type':'string',**({'enum':ids} if ids else {})}
        schema={'type':'object','additionalProperties':False,'required':['items','abstain'],'properties':{
          'items':{'type':'array','maxItems':30 if actions else 0,'items':{'type':'object','additionalProperties':False,
           'required':['action_span_id','target_span_ids','action'],'properties':{
            'action_span_id':action_property,'target_span_ids':{'type':'array','maxItems':200 if ids else 0,'items':target_property},
            'action':{'type':'string','enum':sorted(ACTIONS)}}}},'abstain':{'type':'boolean'}}}
        # Full original window and full original clause/finding anchors. Never
        # truncate a cross-boundary clause to fit a request; refuse it explicitly.
        prompt=canonical({'source_window':{'start':chunk['start'],'end':chunk['end'],'text':chunk['text']},
                          'spans':[{'id':s['id'],'quote':s['quote'],'start':s['start'],'end':s['end']} for s in rows],
                          'action_span_ids_for_this_window':actions})
        bound=len((SYSTEM+prompt).encode('utf8'))+600+512
        row={'id':chunk['id'],'start':chunk['start'],'end':chunk['end'],'original_window':chunk['text'],
             'allowed_action_ids':actions,'provided_span_ids':ids,'input_byte_bound':bound,
             'status':'planned' if bound<=8192 else 'refused','refusal_reason':None if bound<=8192 else 'complete_source_context_exceeds_request_budget'}
        if bound<=8192:
            row['payload']={'model':model,'system':SYSTEM,'prompt':prompt,'format':schema,'stream':False,'keep_alive':'30s',
                'options':{'temperature':0,'seed':20261214,'num_ctx':8192,'num_predict':600,'top_p':0.9,'repeat_penalty':1.1}}
        requests.append(row)
    result={'profile':VERSION,'envelope_id':envelope.id,'revision_id':revision.id,'manifest_id':manifest['id'],
            'model':model,'budget_bytes':budget_bytes,'max_chunks':max_chunks,'coverage':source['coverage'],
            'original_source_bytes':len(revision.original_text.encode('utf8')),'source_plan_id':hashlib.sha256(canonical(source).encode()).hexdigest(),
            'contract_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'requests':requests,
            'inference_complete':False,'source_document_complete':'unknown',
            'budget_basis':'conservative input-byte screen, not tokenizer-certified model attention; schema overhead unqualified',
            'clinical_use_authorized':False,'authorizes_closure':False}
    result['id']=hashlib.sha256(canonical(result).encode()).hexdigest()
    require(len(canonical(result).encode())<=512000)
    return result


def verify_chunk(envelope,revision,plan,chunk_id,raw):
    require(type(plan) is dict)
    expected=plan_requests(envelope,revision,plan.get('model'),budget_bytes=plan.get('budget_bytes'),max_chunks=plan.get('max_chunks'))
    require(canonical(plan)==canonical(expected))
    chunk=next((c for c in plan['requests'] if c['id']==chunk_id),None)
    require(chunk is not None and chunk['status']=='planned')
    output=strict_object(raw)
    # Full semantic verifier still owns target/action/identity acceptance. Window
    # selection cannot borrow an action owned by a different source window.
    checked=verify_generated_selection(revision,plan['manifest_id'],raw)
    require(all(item['action_span_id'] in chunk['allowed_action_ids']
                and all(t in chunk['provided_span_ids'] for t in item['target_span_ids']) for item in output['items']))
    checked.update(chunk_id=chunk_id,plan_id=plan['id'],window_start=chunk['start'],window_end=chunk['end'])
    return checked
