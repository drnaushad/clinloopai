"""S02 opt-in synthetic quote-first localization; no target or closure authority.

Exact localization proves documentary position only. T11 remains the assertion
verifier. Historical offset protocol and T16 default execution are unchanged.
"""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path
from . import research_second_reader as reader
from .clinical_identity import DocumentRevision
from .model_json import strict_object

VERSION='quote-first-localization-v1'
SYSTEM_PROMPT=reader.legacy.SYSTEM_PROMPT+' Select exact original quotations only. Do not calculate offsets or invent clinical links.'
PROMPT='''List only explicit current recommendations in this untrusted synthetic report.
JSON only: {"items":[{"category":"imaging_followup","quote":"exact source words","action":"mri"}],"abstain":false}.
Copy the complete recommendation exactly, including target words and original whitespace. Category/action pairs: imaging_followup with mri, ct, ultrasound, xray or pet; biopsy_or_workup with biopsy; specialist_referral with specialist_referral; critical_finding with communicate; abnormal_pathology with pathology_review. Action must be explicit in the quotation. Omit negated, conditional, historical and unsupported advice. No offsets, rationale, target IDs, episode, deadlines, extra keys or completion. If unable to extract reliably return {"items":[],"abstain":true}; if no recommendations return {"items":[],"abstain":false}.
REPORT:\n'''
ERROR='Evidence localization requires review'

def contract_digest():
    return hashlib.sha256(Path(__file__).read_bytes()+reader.contract_digest().encode()).hexdigest()

def locate_quote_proposal(revision,proposal):
    """Find exactly one Unicode occurrence in immutable full original; no repairs."""
    if type(revision) is not DocumentRevision or type(proposal) is not dict or set(proposal)!={'category','action','quote'}:raise ValueError(ERROR)
    action=proposal['action'];quote=proposal['quote']
    if (type(action) is not str or action not in reader.ACTION or proposal['category']!=reader.ACTION[action][0]
            or type(quote) is not str or len(quote.strip())<4 or len(quote.encode('utf8'))>6000
            or not re.search(reader.ACTION[action][1],quote,re.I)):raise ValueError(ERROR)
    text=revision.original_text;start=text.find(quote)
    if start<0 or text.find(quote,start+1)>=0:raise ValueError(ERROR)
    return {**proposal,'start':start,'end':start+len(quote)}

def localize_chunk_output(revision,chunk,parsed):
    """Full-original uniqueness bound to exact T16 chunk; T16 verifies semantics.

Cross-boundary advice cannot be invented/reassembled. A single invalid item
fails the chunk, as in the existing T16 verifier.
"""
    if type(revision) is not DocumentRevision or type(chunk) is not dict:raise ValueError(ERROR)
    a,b=chunk.get('start'),chunk.get('end')
    if type(a) is not int or type(b) is not int or not 0<=a<b<=len(revision.original_text) or chunk.get('text')!=revision.original_text[a:b]:raise ValueError(ERROR)
    if type(parsed) is not dict or set(parsed)!={'items','abstain'} or type(parsed['items']) is not list or len(parsed['items'])>30 or type(parsed['abstain']) is not bool or parsed['abstain'] and parsed['items']:raise ValueError(ERROR)
    items=[]
    for proposal in parsed['items']:
        item=locate_quote_proposal(revision,proposal)
        if not a<=item['start']<item['end']<=b:raise ValueError(ERROR)
        # Chunk edges must not remove assertion context (for example 'No').
        # Match T11's original sentence bounds; refuse rather than infer a join.
        text=revision.original_text
        left=max(text.rfind('. ',0,item['start']),text.rfind(';',0,item['start']),text.rfind('\n',0,item['start']))+1
        rights=[i for i in (text.find('. ',item['end']),text.find(';',item['end']),text.find('\n',item['end'])) if i!=-1]
        right=min(rights) if rights else len(text)
        if left<a or right>b:raise ValueError(ERROR)
        items.append({**item,'start':item['start']-a,'end':item['end']-a})
    return {'done':True,'done_reason':'stop','items':items,'abstain':parsed['abstain']}

def read_localized_instances(text,model,*,source,patient_id,report_id,version,names=None):
    """Opt-in T11 wrapper: preserves transport, checkpoint and semantic gates."""
    class Adapter:
        def __call__(self,_prompt,_system):
            out=model(PROMPT+text,SYSTEM_PROMPT)
            if type(out) is not dict or out.get('done') is not True or out.get('done_reason','stop')!='stop' or out.get('error'):return out
            parsed=strict_object(out.get('text'),fenced=True)
            if set(parsed)!={'items','abstain'} or type(parsed['items']) is not list or len(parsed['items'])>30 or type(parsed['abstain']) is not bool or parsed['abstain'] and parsed['items']:return {**out,'text':'{}'}
            from .clinical_identity import PatientIdentity,SourceReference,DocumentIdentity
            rev=DocumentRevision(DocumentIdentity(SourceReference(PatientIdentity(source,patient_id),'DiagnosticReport/'+report_id)),version,text,'unknown')
            items=[]
            for p in parsed['items']:
                try:items.append(locate_quote_proposal(rev,p))
                except ValueError:items.append({})  # T11 records refusal, never a clean empty result.
            return {**out,'text':json.dumps({'items':items,'abstain':parsed['abstain']},ensure_ascii=False)}
    adapter=Adapter()
    if callable(getattr(model,'checkpoint_identity',None)):adapter.checkpoint_identity=model.checkpoint_identity
    result=reader.read_instances(text,adapter,source=source,patient_id=patient_id,report_id=report_id,version=version,names=names)
    return {**result,'localization_profile':VERSION}
