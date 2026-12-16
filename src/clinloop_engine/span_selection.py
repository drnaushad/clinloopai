"""Inactive S06 span-only interface; aliases are source-bound names, never identity.

Models see immutable original text and spans, not deterministic candidate edges.
Only the existing S04 explicit-source reconciler can accept a proposed relation.
"""
from pathlib import Path
import hashlib,json
from .breast_extraction import _clauses
from .clinical_identity import EvidenceSpan
from .target_intelligence import build_catalog,require,contract_digest
from .coverage_context import canonical_json

VERSION='clinloop.span-selection.v1'
ACTIONS={'core_needle_biopsy','fine_needle_aspiration','vacuum_assisted_biopsy','excisional_biopsy','biopsy_unspecified','specialist_review'}

def build_manifest(revision,*,profile='aliases'):
    require(profile in {'opaque','aliases'})
    catalog=build_catalog(revision,profile='s04');report=catalog._report
    spans={e.id:e for e in [*(f.mention.evidence for f in report.findings),*(a.evidence for a in report.actions)]}
    for start,end in _clauses(revision.original_text):
        evidence=EvidenceSpan(revision,start,end,revision.original_text[start:end]);spans[evidence.id]=evidence
    ordered=sorted(spans.values(),key=lambda e:(e.start,e.end,e.id))
    rows=[{'id':'s'+str(i) if profile=='aliases' else e.id,'source_span_id':e.id,'start':e.start,'end':e.end,'quote':e.quote} for i,e in enumerate(ordered)]
    data={'schema':VERSION,'profile':profile,'revision_id':revision.id,'catalog_id':catalog.id,'original_text':revision.original_text,'spans':rows,'contract_digest':hashlib.sha256(Path(__file__).read_bytes()+contract_digest().encode()).hexdigest(),'clinical_use_authorized':False,'authorizes_closure':False}
    data['id']=hashlib.sha256(canonical_json(data).encode()).hexdigest()
    require(len(canonical_json(data).encode())<=512000)
    return data

def verify_selection(revision,manifest_id,output,*,profile='aliases'):
    manifest=build_manifest(revision,profile=profile);require(type(manifest_id) is str and manifest_id==manifest['id'])
    require(type(output) is dict and set(output)=={'items','abstain'} and type(output['items']) is list and len(output['items'])<=30 and type(output['abstain']) is bool and not(output['abstain'] and output['items']))
    spans={s['id']:s['source_span_id'] for s in manifest['spans']};catalog=build_catalog(revision,profile='s04')
    findings={f.mention.evidence.id:f.mention.id for f in catalog._report.findings};selected=set();rejections=[]
    seen=set()
    for i,item in enumerate(output['items']):
        require(type(item) is dict and set(item)=={'action_span_id','target_span_ids','action'})
        action,targets=item['action_span_id'],item['target_span_ids']
        require(type(action) is str and action in spans and type(targets) is list and len(targets)<=200 and all(type(t) is str and t in spans for t in targets) and len(targets)==len(set(targets)) and type(item['action']) is str and item['action'] in ACTIONS)
        key=canonical_json(item);require(key not in seen);seen.add(key)
        linked=set();unsupported=False
        for t in targets:
            matches=[c.id for c in catalog.candidates if c.action_evidence.id==spans[action] and c.action==item['action'] and c.finding_ids==(findings.get(spans[t]),)]
            if not matches:unsupported=True
            linked.update(matches)
        if not targets or unsupported:rejections.append({'item_index':i,'reason':'source_relationship_unresolved'})
        else:selected.update(linked)
    return {'manifest_id':manifest_id,'selection':{'candidate_ids':sorted(selected),'abstain':output['abstain']},'rejections':rejections,'raw_items':json.loads(canonical_json(output['items'])),'clinical_use_authorized':False,'authorizes_closure':False}
