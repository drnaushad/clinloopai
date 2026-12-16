"""S06 prospective development-only source-clause alignment, not S05 scoring.

Keep V1 inference/verification immutable. Link a complete original clause to a
unique same-occurrence action with an explicitly appended episode suffix. Never
match a quotation by fuzzy text, position proximity, target or inferred episode.
"""
import hashlib,json
from pathlib import Path
from .span_selection import build_manifest,verify_selection
from .target_intelligence import build_catalog
from .breast_extraction import _clauses
from .coverage_context import canonical_json

VERSION='clinloop.span-alignment.development.v1'

def verify_aligned_selection(revision,manifest_id,output,*,profile='aliases'):
    initial=verify_selection(revision,manifest_id,output,profile=profile)
    manifest=build_manifest(revision,profile=profile);spans={s['id']:s for s in manifest['spans']}
    ids={s['source_span_id']:s['id'] for s in manifest['spans']}
    clauses=set(_clauses(revision.original_text));catalog=build_catalog(revision,profile='s04')
    transformed=json.loads(canonical_json(output));resolutions=[]
    for i,item in enumerate(transformed['items']):
        selected=spans[item['action_span_id']]
        if (selected['start'],selected['end']) not in clauses:continue
        matches=[a for a in catalog._report.actions if a.assertion=='recommended' and a.action==item['action'] and a.evidence.start==selected['start'] and selected['end']<a.evidence.end and revision.original_text[selected['end']:a.evidence.end].lstrip().startswith(';')]
        if len(matches)!=1:continue
        action=matches[0];item['action_span_id']=ids[action.evidence.id]
        resolutions.append({'item_index':i,'selected_source_span_id':selected['source_span_id'],'action_fact_span_id':action.evidence.id,'basis':'complete_original_clause_same_occurrence_explicit_episode_suffix'})
    origins=[];unique=[];keys={}
    for index,item in enumerate(transformed['items']):
        key=canonical_json(item)
        if key in keys:origins[keys[key]].append(index)
        else:keys[key]=len(unique);unique.append(item);origins.append([index])
    transformed['items']=unique
    result=verify_selection(revision,manifest_id,transformed,profile=profile) if resolutions else initial
    if resolutions:
        for rejection in result['rejections']:rejection['item_index']=origins[rejection['item_index']][0]
    result['canonical_proposal_origins']=origins
    result['raw_items']=json.loads(canonical_json(output['items']))
    result['derived_span_resolutions']=resolutions
    result['alignment_profile']=VERSION
    result['alignment_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result['new_actual_inference']=False
    return result
