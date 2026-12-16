"""New development-only precision repair; does not alter frozen S05 scoring."""
from copy import deepcopy
import pytest
from test_s04_semantics import make
from src.clinloop_engine.span_selection import build_manifest,verify_selection
from src.clinloop_engine.target_intelligence import build_catalog
TEXT='Left breast mass A measures 10 mm. Right breast mass B measures 8 mm. Core biopsy of mass A recommended; Encounter/current.'
def make_selection(text=TEXT):
 rev=make(text);m=build_manifest(rev);a=next(s for s in m['spans'] if s['quote']=='Core biopsy of mass A recommended');f=next(s for s in m['spans'] if s['quote'].startswith('Left breast mass A'));out={'items':[{'action_span_id':a['id'],'target_span_ids':[f['id']],'action':'core_needle_biopsy'}],'abstain':False};return rev,m,out

def test_complete_clause_maps_to_same_source_occurrence_preserving_raw_model_evidence():
 from src.clinloop_engine.span_alignment import verify_aligned_selection
 rev,m,out=make_selection();original=deepcopy(out)
 assert verify_selection(rev,m['id'],out)['selection']['candidate_ids']==[]
 result=verify_aligned_selection(rev,m['id'],out)
 assert result['selection']['candidate_ids']==[build_catalog(rev,profile='s04').candidates[0].id]
 assert result['raw_items']==out['items'] and out==original and len(result['derived_span_resolutions'])==1
 out['items'][0]['target_span_ids'].clear();assert result['raw_items'][0]['target_span_ids']

@pytest.mark.parametrize('change',['wrong-target','wrong-action','negative-episode','repeated-target'])
def test_alignment_never_supplies_missing_or_contradictory_semantic_links(change):
 from src.clinloop_engine.span_alignment import verify_aligned_selection
 text=TEXT
 if change=='negative-episode':text=text.replace('Encounter/current.','Encounter/current is not the relevant episode.')
 if change=='repeated-target':text=text.replace('Right breast mass B measures 8 mm.','Right breast mass A measures 8 mm.')
 rev,m,out=make_selection(text)
 if change=='wrong-target':out['items'][0]['target_span_ids']=[next(s['id'] for s in m['spans'] if s['quote'].startswith('Right breast'))]
 if change=='wrong-action':out['items'][0]['action']='fine_needle_aspiration'
 assert verify_aligned_selection(rev,m['id'],out)['selection']['candidate_ids']==[]


def test_arbitrary_valid_span_is_not_a_recommendation_prefix():
 from src.clinloop_engine.span_alignment import verify_aligned_selection
 rev,m,out=make_selection();out['items'][0]['action_span_id']=next(s['id'] for s in m['spans'] if s['quote']=='Encounter/current')
 assert verify_aligned_selection(rev,m['id'],out)['selection']['candidate_ids']==[]
