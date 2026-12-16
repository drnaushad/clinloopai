"""T08 pre-implementation contracts, synthetic only."""
import copy,random
import pytest
from t07_cases import make_case,SOURCE,OTHER,AS_OF,resource,ref
from src.clinloop_engine import research_pipeline as pipeline
from src.clinloop_engine.research_graph import GraphError,read_snapshot,validate_graph

def run(variant='one_procedure_both',source=SOURCE):
    _,_,bundle,_=make_case(variant)
    return pipeline.analyse_snapshot(bundle,source,'p',as_of=AS_OF)

def test_real_pipeline_keeps_group_and_missing_target():
    data=run('only_a').to_dict();rows=data['detector']['rows']
    assert len(rows)==1 and rows[0]['status']=='partial'
    assert len(rows[0]['required_mentions'])==2 and len(rows[0]['missing_mentions'])==1
    assert rows==data['browser']['rows']
    assert len([n for n in data['graph']['nodes'] if n['kind']=='ObligationInstance'])==1
    assert not data['authorizes_closure'] and not data['whole_care_pathway_complete']

def test_roundtrip_is_read_only_and_not_publishable():
    snapshot=run();assert read_snapshot(snapshot.dumps())==snapshot.to_dict()
    session=pipeline.ResearchSession();ticket=session.begin(SOURCE,'p')
    with pytest.raises(GraphError):session.publish(ticket,read_snapshot(snapshot.dumps()))
    assert session.current is None

@pytest.mark.parametrize('seed',range(8))
def test_resource_permutations_replay_and_partition(seed):
    _,_,bundle,_=make_case();baseline=pipeline.analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF).dumps()
    altered=copy.deepcopy(bundle);random.Random(seed).shuffle(altered['entry']);altered['entry']+=copy.deepcopy(altered['entry'][:3])
    altered['entry'].append({'resource':resource('Observation','unrelated',subject=ref('Patient/q'),status='final',valueString='Unrelated synthetic patient text.')})
    assert pipeline.analyse_snapshot(altered,SOURCE,'p',as_of=AS_OF).dumps()==baseline

def test_source_and_patient_identity_do_not_alias():
    a=run();b=run(source=OTHER)
    assert a.to_dict()['patient_identity']!=b.to_dict()['patient_identity']
    # T05 Anatomy/Cardinality are context-free values; clinical IDs are scoped.
    shared={n['id'] for n in a.to_dict()['graph']['nodes']} & {n['id'] for n in b.to_dict()['graph']['nodes']}
    assert all(n['kind'] in {'Anatomy','Cardinality','Deadline'} for n in a.to_dict()['graph']['nodes'] if n['id'] in shared)

def test_snapshot_state_not_mutable_via_export():
    s=run();x=s.to_dict();x['detector']['rows'].clear();x['graph']['nodes'].clear()
    assert s.to_dict()['detector']['rows']

@pytest.mark.parametrize('defect',['dangling','incompatible','partition','status','membership','milestone','version'])
def test_graph_and_output_invariants_reject_corruption(defect):
    data=run('only_a').to_dict()
    if defect=='dangling':data['graph']['relationships'][0]['participants'][0]['node_id']='missing'
    elif defect=='incompatible':data['graph']['nodes'][0]['kind']='NoSuchType'
    elif defect=='partition':data['graph']['nodes'][0]['patient_identity']='other'
    elif defect=='status':data['browser']['rows'][0]['status']='supported'
    elif defect=='membership':data['detector']['rows'][0]['missing_mentions']=[]
    elif defect=='milestone':data['browser']['rows'][0]['required_milestone']='patient_informed'
    else:data['detector']['rows'][0]['report_revision']='obsolete'
    from src.clinloop_engine.coverage_context import canonical_json,digest
    data['snapshot_id']=digest(canonical_json({k:v for k,v in data.items() if k!='snapshot_id'}))
    with pytest.raises(GraphError):validate_graph(data)

def test_atomic_failure_and_stale_same_patient_and_patient_switch():
    s=pipeline.ResearchSession();old=s.begin(SOURCE,'p');snapshot=run()
    assert s.publish(old,snapshot);saved=s.current
    fresh=s.begin(SOURCE,'p');assert not s.publish(old,snapshot);assert s.current is saved
    with pytest.raises(GraphError):s.publish(fresh,{'graph':{}})
    assert s.current is saved
    other=s.begin(SOURCE,'q');assert s.current is None
    assert not s.publish(fresh,snapshot);assert not s.publish(other,snapshot)
    assert s.current is None

def test_correction_does_not_inherit_supported_graph():
    original=run();changed=run('amended_conflict')
    assert original.to_dict()['detector']['rows'][0]['status']=='supported'
    assert changed.to_dict()['detector']['rows'][0]['status']!='supported'
    assert original.to_dict()['snapshot_id']!=changed.to_dict()['snapshot_id']

def test_unavailable_profile_never_manufactures_annotations():
    _,_,bundle,_=make_case('generic_biopsy');before=copy.deepcopy(bundle)
    data=pipeline.analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF).to_dict()
    assert bundle==before and data['detector']['rows'][0]['status']=='unresolved'
    assert all(not row['authorizes_closure'] for row in data['detector']['rows'])


def test_whole_packet_validation_precedes_patient_partition():
    _,_,bundle,_=make_case()
    bundle['entry'].append({'resource':resource('DiagnosticReport','foreign',subject=ref('Patient/q'),conclusion='Synthetic other patient report.')})
    next(e['resource'] for e in bundle['entry'] if e['resource']['resourceType']=='Procedure')['report'].append(ref('DiagnosticReport/foreign'))
    with pytest.raises(ValueError):pipeline.analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF)


def test_actual_invalid_snapshot_failure_preserves_previous():
    s=pipeline.ResearchSession();ticket=s.begin(SOURCE,'p');old=run();assert s.publish(ticket,old)
    # Explicit object-boundary injection; not end-to-end evidence qualification.
    broken=object.__new__(pipeline.ResearchSnapshot);object.__setattr__(broken,'_payload','{}')
    with pytest.raises(GraphError):s.publish(ticket,broken)
    assert s.current is old


def test_shared_actor_is_not_patient_identity_or_coverage():
    _,_,bundle,_=make_case('generic_biopsy')
    data=pipeline.analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF).to_dict()
    assert data['detector']['rows'][0]['status']=='unresolved'
    assert len([n for n in data['graph']['nodes'] if n['kind']=='PatientIdentity'])==1


def test_indexed_query_preserves_assessment_and_is_copy():
    s=run('only_a');row=s.to_dict()['detector']['rows'][0]
    assert s.query_obligation(row['obligation_id'])==row
    x=s.query_obligation(row['obligation_id']);x['missing_mentions'].clear()
    assert s.query_obligation(row['obligation_id'])==row
    assert s.query_obligation('unavailable') is None


def test_consistently_forged_source_fact_is_rejected_against_source_resource():
    import json
    from src.clinloop_engine.coverage_context import canonical_json,digest
    data=run().to_dict();victim=next(n for n in data['graph']['nodes'] if n['kind']=='SourceFact')
    old=copy.deepcopy(victim['data']);replacement=copy.deepcopy(old)
    raw=json.loads(old['value_json']);raw['meta']['versionId']='obsolete';replacement['value_json']=canonical_json(raw)
    replacement['resource_sha256']=digest(replacement['value_json'])
    def walk(v):
        if isinstance(v,dict):
            if v==old:v.clear();v.update(replacement)
            else:
                for child in v.values():walk(child)
        elif isinstance(v,list):
            for child in v:walk(child)
    walk(data)
    data['snapshot_id']=digest(canonical_json({k:v for k,v in data.items() if k!='snapshot_id'}))
    with pytest.raises(GraphError):validate_graph(data)


def test_source_pathway_edges_are_assertions_separate_from_coverage():
    data=run().to_dict()
    edges=[e for e in data['graph']['relationships'] if e['kind']=='source_assertion']
    assert edges and all(e['status']=='source_asserted' for e in edges)
    assert any('/episodeOfCare/' in e['provenance']['pointer'] for e in edges)


def test_non_obligating_action_is_preserved_in_graph_without_invented_task():
    text='Left breast mass A 12 mm. Specialist review of mass A is recommended.'
    bundle={'resourceType':'Bundle','type':'collection','entry':[{'resource':resource('Patient','p')},{'resource':resource('DiagnosticReport','r',conclusion=text,status='final',issued='2026-11-01T00:00:00Z')}]}
    data=pipeline.analyse_snapshot(bundle,SOURCE,'p',as_of=AS_OF).to_dict()
    assert not data['detector']['rows']
    assert any(n['kind']=='ActionMention' and n['data']['action']=='specialist_review' for n in data['graph']['nodes'])


@pytest.mark.parametrize('defect',['unsupported_status','required_milestone','source_revision'])
def test_consistently_corrupt_research_rows_rejected(defect):
    from src.clinloop_engine.coverage_context import canonical_json,digest
    data=run('only_a').to_dict()
    rows=data['detector']['rows']+data['browser']['rows']+[n['data']['row'] for n in data['graph']['nodes'] if n['kind']=='Assessment']
    for row in rows:
        if defect=='unsupported_status':row['status']='supported';row['assessment']['status']='supported'
        elif defect=='required_milestone':row['required_milestone']='patient_informed';row['assessment']['required_milestone']='patient_informed'
        else:row['report_revision']='obsolete-revision'
    if defect=='unsupported_status':
        for edge in data['graph']['relationships']:
            if edge['kind']=='milestone_coverage':edge['status']='supported'
    data['snapshot_id']=digest(canonical_json({k:v for k,v in data.items() if k!='snapshot_id'}))
    with pytest.raises(GraphError):validate_graph(data)
