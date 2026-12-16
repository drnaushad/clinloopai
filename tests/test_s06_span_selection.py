"""S06 source-bound span alias development refs, before implementation."""
import pytest
from test_s04_semantics import make
from src.clinloop_engine.target_intelligence import build_catalog
TEXT='Left breast mass A measures 10 mm. Right breast mass B measures 8 mm. Core biopsy of mass A recommended, Encounter/e.'

def api():
 from src.clinloop_engine.span_selection import build_manifest,verify_selection
 return build_manifest,verify_selection

@pytest.mark.parametrize('profile',['opaque','aliases'])
def test_exact_proposals_map_to_existing_relation_without_model_offsets(profile):
 build,verify=api();rev=make(TEXT);m=build(rev,profile=profile);catalog=build_catalog(rev,profile='s04');c=catalog.candidates[0]
 action=next(s['id'] for s in m['spans'] if s['source_span_id']==c.action_evidence.id)
 finding=catalog._report.findings[0].mention
 target=next(s['id'] for s in m['spans'] if s['source_span_id']==finding.evidence.id)
 output={'items':[{'action_span_id':action,'target_span_ids':[target],'action':c.action}],'abstain':False}
 result=verify(rev,m['id'],output,profile=profile)
 assert result['selection']=={'candidate_ids':[c.id],'abstain':False}
 assert result['rejections']==[]
 assert m==build(rev,profile=profile)
 assert all(rev.original_text[s['start']:s['end']]==s['quote'] for s in m['spans'])

@pytest.mark.parametrize('mutation',['unknown','duplicate','offsets','wrong-patient','wrong-profile'])
def test_untrusted_or_stale_output_refused(mutation):
 build,verify=api();rev=make(TEXT);m=build(rev);output={'items':[],'abstain':False}
 if mutation=='unknown':output['items']=[{'action_span_id':'unknown','target_span_ids':[],'action':'core_needle_biopsy'}]
 if mutation=='duplicate':output['items']=[{'action_span_id':m['spans'][-1]['id'],'target_span_ids':[m['spans'][0]['id']]*2,'action':'core_needle_biopsy'}]
 if mutation=='offsets':output['offsets']=[0,10]
 if mutation=='wrong-patient':
  from dataclasses import replace
  from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
  rev=DocumentRevision(DocumentIdentity(SourceReference(PatientIdentity(rev.patient.source,'other'),'DiagnosticReport/development')),'v1',TEXT)
 with pytest.raises(ValueError):verify(rev,m['id'],output,profile='opaque' if mutation=='wrong-profile' else 'aliases')


def test_wrong_target_rejected_but_raw_proposal_preserved_and_rules_available():
 build,verify=api();rev=make(TEXT);m=build(rev);catalog=build_catalog(rev,profile='s04');a=catalog.candidates[0].action_evidence.id;b=next(f.mention.evidence.id for f in catalog._report.findings if f.label=='B');ids={s['source_span_id']:s['id'] for s in m['spans']}
 proposal={'action_span_id':ids[a],'target_span_ids':[ids[b]],'action':'core_needle_biopsy'}
 output={'items':[proposal],'abstain':False};result=verify(rev,m['id'],output)
 assert result['selection']['candidate_ids']==[] and len(result['rejections'])==1
 assert result['raw_items']==[proposal]
 assert build_catalog(rev,profile='s04')==catalog
