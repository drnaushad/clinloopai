"""Second independent synthetic challenge and cross-domain controls."""
import json
from pathlib import Path
import pytest
from test_t07_boundaries import s, resource, run
from test_sampling_support_safety import assess
from test_graph_milestone_invariants import partial_snapshot, data, reject, rows
from src.clinloop_engine.browser_analyse import analyse_bundle


@pytest.mark.parametrize('scenario', ['proof','event','partition','authority','relations'])
def test_consistent_substitution(data,scenario):
    if scenario=='authority':
        data['extraction']['authorizes_closure']=True
    elif scenario=='relations':
        data['extraction']['relationships'].clear()
    else:
        copies=[r['assessment'] for r in rows(data)]
        decisions=[a['decisions'][0] for a in copies]
        decisions.extend(n['data'] for n in data['graph']['nodes'] if n['kind']=='Decision')
        if scenario=='partition':
            for a in copies:a['patient_id']='wrong'
        for d in decisions:
            if scenario=='proof':d['supporting_evidence'][1]=d['supporting_evidence'][0]
            if scenario=='event':d['candidate_reference']='DiagnosticReport/notep1/_history/1'
    reject(data)


def test_ambiguous_amendment_stays_unresolved():
    from src.clinloop_engine.research_pipeline import analyse_snapshot
    snap=analyse_snapshot(s.make_case('amended_conflict')[2],s.SOURCE,'p',as_of=s.AS_OF,extraction_profile='s04')
    assert any(r['status']=='unresolved' and not r['covered_mentions'] for r in snap.to_dict()['detector']['rows'])


@pytest.mark.parametrize('text,positive',[
    ('Breast biopsy performed. Correction: specimen not collected.',False),
    ('Specimen could not be obtained.',False),
    ('유방 생검 시행함. 정정: 검체가 채취되지 않았습니다.',False),
    ('유방 생검을 못했습니다.',False),
    ('Breast biopsy performed. No tissue damage.',True),
    ('Breast biopsy performed. Patient didn’t need analgesia.',True)])
def test_clause_scope(text,positive):
    assert (assess(text=text).status=='supported')==positive


@pytest.mark.parametrize('defect',['side','type','stage','specimen','date','version','collection'])
def test_result_qualifiers(defect):
    o,c,b,_=s.make_case('review_supported','result_reviewed')
    result=resource(b,'DiagnosticReport','pathology')
    sp=resource(b,'Specimen','sA')
    if defect=='side':result['code']={'text':'Right breast biopsy'}
    if defect=='type':result['code']={'text':'Breast fine needle aspiration'}
    if defect=='stage':result['extension'][-1]=s.code('milestone','appointment_scheduled')
    if defect=='specimen':sp['status']='unsatisfactory'
    if defect=='date':sp['collection']={'collectedPeriod':{'start':'','end':'2026-11-10T12:00:00Z'}}
    if defect=='version':resource(b,'DiagnosticReport','notep1')['extension'][0]=s.ext('target','BodyStructure/A/_history/99')
    if defect=='collection':sp['collection']={'bodySite':{'text':'Right breast'}}
    assert run(o,c,b).status not in {'supported','partial'}


@pytest.mark.parametrize('name,rule,kind,initial,removed',[
    ('lung-nodule','R003','DiagnosticReport','open',None),
    ('positive-fit','R017','Observation','open',None),
    ('warfarin-inr','R007','Observation','closed','open')])
def test_legacy_retraction_controls(name,rule,kind,initial,removed):
    bundle=json.loads((Path(__file__).resolve().parents[1]/'demo/examples'/f'{name}.json').read_text())
    source=next(e['resource'] for e in bundle['entry'] if e['resource']['resourceType']==kind)
    def state():
        results=analyse_bundle(bundle,'2026-09-01T00:00:00')['detections']
        return [d['status'] for d in results if d['rule_id']==rule]
    assert state()==[initial]
    source['status']='entered-in-error'
    assert state()==([removed] if removed else [])
