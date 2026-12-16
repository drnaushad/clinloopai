"""Independent T08 expectations, frozen before implementation.

All ``analyse_snapshot`` checks use actual T06 extraction and T07 matching.
The old helper supplies only synthetic FHIR resources, never its manually built
obligations/candidates. Graph validation/session checks are component boundaries.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pytest

import importlib.util
_spec=importlib.util.spec_from_file_location("t08_independent_source_packets",Path(__file__).with_name("t07_cases.py"))
_packets=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_packets)
SOURCE,OTHER,AS_OF,make_case,resource=(_packets.SOURCE,_packets.OTHER,_packets.AS_OF,_packets.make_case,_packets.resource)
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.research_graph import GraphError, validate_graph, read_snapshot

REFERENCE = Path(__file__).parent / 'fixtures/t08_graph_reference.json'
FROZEN_SHA = '6e6fc923607f8a7c8db286f6166a4a864df4aa74ee1406f7f9010d71ecc6a91e'


def bundle(variant='one_procedure_both'):
    return deepcopy(make_case(variant)[2])


def analyse(data=None, source=SOURCE, patient='p', as_of=AS_OF):
    return analyse_snapshot(bundle() if data is None else data, source, patient, as_of=as_of)


def rows(value):
    return value.to_dict()['detector']['rows']


def only(variant='one_procedure_both'):
    result = analyse(bundle(variant))
    assert len(rows(result)) == 1
    return result, rows(result)[0]


def text_packet(text):
    return {'resourceType':'Bundle','type':'collection','entry':[
        {'resource':resource('Patient','p')},
        {'resource':resource('DiagnosticReport','report',status='final',issued='2026-11-01T00:00:00Z',conclusion=text)}]}


def test_t08_independent_reference_frozen():
    assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest() == FROZEN_SHA
    reference=json.loads(REFERENCE.read_text())
    assert len(reference['cases']) == 30
    assert reference['acceptance_mapping']['C10'] == ['t08-18','t08-28']


@pytest.mark.parametrize('variant,status,covered,missing',[
    ('one_procedure_both','supported',2,0),
    ('unknown_group','unresolved',0,0),
    ('generic_biopsy','unresolved',0,2),
    ('only_a','partial',1,1),
    ('two_procedures_a','partial',1,1),
    ('earlier_episode','rejected',0,2),
    ('wrong_target','rejected',0,2),
    ('contradictory_side','conflicting',0,2),
    ('amended_conflict','conflicting',0,2),
    ('missing_date','unresolved',0,2),
    ('planned','rejected',0,2),
    ('cancelled','rejected',0,2),
    ('revision_no_equivalence','unresolved',0,2),
    ('missing_patient','unresolved',0,2),
    ('missing_episode','unresolved',0,2),
])
def test_t08_independent_e2e_coverage(variant,status,covered,missing):
    result,row=only(variant)
    assert row['status'] == status
    assert len(row['covered_mentions']) == covered
    assert len(row['missing_mentions']) == missing
    assert row['required_milestone'] == 'sampling_performed'
    assert row['assessment']['status'] == status
    assert row['assessment']['covered_mentions'] == row['covered_mentions']
    assert row['assessment']['missing_mentions'] == row['missing_mentions']
    assert result.to_dict()['extraction']['reports']


def test_t08_independent_two_same_rule_findings_survive():
    result=analyse(text_packet('Left breast mass A 12 mm. Biopsy of mass A is recommended. Left breast mass B 8 mm. Biopsy of mass B is recommended.'))
    out=rows(result)
    assert len(out)==2
    assert len({r['obligation_id'] for r in out})==2
    assert {r['rule_id'] for r in out}=={'R018'}
    assert len({m for r in out for m in r['finding_ids']})==2


def test_t08_independent_multiple_actions_one_finding():
    result=analyse(text_packet('Left breast mass A 12 mm. Core needle biopsy of mass A is recommended. Fine needle aspiration of mass A is recommended.'))
    out=rows(result)
    assert len(out)==2
    assert {r['required_action'] for r in out}=={'core_needle_biopsy','fine_needle_aspiration'}
    assert len({r['obligation_id'] for r in out})==2
    assert len({m for r in out for m in r['finding_ids']})==1


def test_t08_independent_identical_wording_distinct_spans():
    result=analyse(text_packet('Left breast mass 12 mm. Left breast mass 12 mm. Biopsy of both masses is recommended.'))
    findings=result.to_dict()['extraction']['reports'][0]['findings']
    assert len(findings)==2
    assert len({f['id'] for f in findings})==2
    assert len({f['evidence']['start'] for f in findings})==2
    assert rows(result)[0]['status']=='unresolved'
    assert rows(result)[0]['required_mentions']==[]


def test_t08_independent_no_candidates_is_unsupported():
    data=bundle()
    data['entry']=[e for e in data['entry'] if e['resource']['resourceType']!='Procedure']
    result=analyse(data)
    assert rows(result)[0]['status']=='unsupported'
    assert rows(result)[0]['covered_mentions']==[]


def test_t08_independent_final_result_not_sampling():
    data=bundle('final_supported')
    data['entry']=[e for e in data['entry'] if e['resource']['resourceType']!='Procedure']
    result=analyse(data)
    assert rows(result)[0]['status']=='rejected'
    assert rows(result)[0]['covered_mentions']==[]
    assert rows(result)[0]['required_milestone']=='sampling_performed'


@pytest.mark.parametrize('variant',['duplicate_import','resource_reorder'])
def test_t08_independent_replay_permutation(variant):
    assert analyse().to_dict()==analyse(bundle(variant)).to_dict()


def test_t08_independent_timezone_invariance():
    data=bundle()
    for e in data['entry']:
        r=e['resource']
        for field in ('issued','performedDateTime','authoredOn'):
            if field in r:
                dt=datetime.fromisoformat(r[field].replace('Z','+00:00'))
                # Equivalent instant with a different authored lexical timezone.
                from datetime import timedelta
                r[field]=dt.astimezone(timezone(timedelta(hours=9))).isoformat()
    a,b=analyse().to_dict(),analyse(data).to_dict()
    assert [r['obligation_id'] for r in a['detector']['rows']]==[r['obligation_id'] for r in b['detector']['rows']]
    assert [r['status'] for r in a['detector']['rows']]==[r['status'] for r in b['detector']['rows']]
    # Source witness hashes may differ because original lexical evidence differs.
    assert len(a['graph']['relationships'])==len(b['graph']['relationships'])


def test_t08_independent_source_isolation():
    a,b=analyse(),analyse(source=OTHER)
    assert {r['obligation_id'] for r in rows(a)}.isdisjoint({r['obligation_id'] for r in rows(b)})
    for out in (a.to_dict(),b.to_dict()):
        assert all(n['source_namespace']==out['source_namespace'] for n in out['graph']['nodes'])


def test_t08_independent_unrelated_patient_ignored():
    data=bundle()
    data['entry'].append({'resource':resource('Procedure','unrelated',subject={'reference':'Patient/q'},status='completed')})
    a,b=analyse().to_dict(),analyse(data).to_dict()
    assert a['detector']['rows']==b['detector']['rows']
    # Snapshot context may witness all supplied resources, but graph instances for p stay unchanged.
    assert a['graph']==b['graph']


def test_t08_independent_late_evidence_new_snapshot():
    after=bundle();before=deepcopy(after)
    before['entry']=[e for e in before['entry'] if e['resource']['resourceType']!='Procedure']
    a,b=analyse(before),analyse(after)
    assert rows(a)[0]['status']=='unsupported'
    assert rows(b)[0]['status']=='supported'
    assert a.to_dict()['snapshot_id']!=b.to_dict()['snapshot_id']
    assert rows(a)[0]['obligation_id']==rows(b)[0]['obligation_id']


@pytest.mark.parametrize('variant',['english','korean','mixed_language'])
def test_t08_independent_language_preserved(variant):
    result,row=only(variant)
    assert row['status']=='supported'
    assert len(row['covered_mentions'])==2
    for decision in row['assessment']['decisions']:
        assert decision['supporting_evidence']
        for witness in decision['supporting_evidence']:
            assert witness['quote']
            assert witness['end']-witness['start']==len(witness['quote'])


def test_t08_independent_projection_consistency_no_closure():
    result,row=only()
    out=result.to_dict()
    assert out['schema']=='clinloop.research.snapshot.v1'
    assert out['inactive'] is True
    for flag in ('clinical_use_authorized','authorizes_closure','whole_care_pathway_complete'):
        assert out[flag] is False
        assert row['assessment'][flag] is False
    assert row['clinical_state']=='inactive_research'
    assert out['detector']['rows']==out['browser']['rows']
    assert row['assessment']['obligation_id']==row['obligation_id']
    assert row['deadline']['due_at'] is None
    assert row['deadline']['basis']=='unresolved'
    assert row['assessment']['recommendation']
    node_ids={n['id'] for n in out['graph']['nodes']}
    assert row['obligation_id'] in node_ids
    assert len(node_ids)==len(out['graph']['nodes'])
    edges=out['graph']['relationships']
    assert len({e['id'] for e in edges})==len(edges)
    assert all(p['node_id'] in node_ids for e in edges for p in e['participants'])


def test_t08_independent_json_roundtrip_and_mutation_isolation():
    result=analyse();data=result.to_dict()
    assert read_snapshot(json.dumps(data,ensure_ascii=False))==data
    data['detector']['rows'].clear()
    assert len(rows(result))==1


def test_t08_independent_dangling_graph_rejected():
    data=analyse().to_dict()
    assert data['graph']['relationships']
    data['graph']['relationships'][0]['participants'][0]['node_id']='invented-dangling-node'
    rehash(data)
    with pytest.raises((ValueError,GraphError)):
        validate_graph(data)


def test_t08_independent_duplicate_identity_conflict_rejected():
    data=analyse().to_dict()
    node=deepcopy(data['graph']['nodes'][0]);node['data']={'conflicting':'collision'}
    data['graph']['nodes'].append(node)
    rehash(data)
    with pytest.raises((ValueError,GraphError)):
        validate_graph(data)


def test_t08_independent_participant_type_rejected():
    data=analyse().to_dict()
    assert data['graph']['relationships']
    data['graph']['relationships'][0]['participants'][0]['role']='invented-incompatible-role'
    rehash(data)
    with pytest.raises((ValueError,GraphError)):
        validate_graph(data)


def rehash(data):
    # Recompute the envelope checksum so rejection must reach graph semantics.
    from src.clinloop_engine.coverage_context import canonical_json, digest
    data['snapshot_id']=digest(canonical_json({k:v for k,v in data.items() if k!='snapshot_id'}))


def test_t08_independent_explicit_deadline_c10_boundary():
    """Typed-contract boundary: T06 itself never supplies this dated deadline."""
    from dataclasses import replace
    from src.clinloop_engine.breast_fhir import extract_fhir
    from src.clinloop_engine.clinical_identity import PatientIdentity
    from src.clinloop_engine.obligation_instances import Deadline
    from src.clinloop_engine.coverage_context import CoverageContext
    from src.clinloop_engine.clinical_coverage import match_obligation
    from src.clinloop_engine.research_graph import _project

    data=bundle();extraction=extract_fhir(data,SOURCE,'p')
    original=next(r for r in extraction.reports if r.obligations)
    obligation=original.obligations[0]
    deadline=Deadline(datetime(2026,11,5,tzinfo=timezone.utc),'source_recommendation',obligation.recommendation)
    dated=replace(obligation,deadline=deadline)
    changed_report=replace(original,obligations=(dated,))
    changed_extraction=replace(extraction,reports=tuple(changed_report if r is original else r for r in extraction.reports))
    context=CoverageContext.from_fhir(data,SOURCE)
    # The fixture's manually constructed CANDIDATES are used only at this named
    # component boundary; the assessment still comes from the actual T07 matcher.
    candidates=make_case()[1]
    assessment=match_obligation(dated,candidates,context,as_of=AS_OF)
    assert assessment.status=='supported'
    projected=_project(changed_extraction,context,PatientIdentity(SOURCE,'p'),(assessment,),as_of=AS_OF)
    row=projected['detector']['rows'][0]
    assert row['quality_state']=='supported_late'
    assert row['deadline']['due_at']==deadline.due_at.isoformat()
    assert row['deadline']['evidence']=={'record_id':obligation.recommendation.id}
    nodes={n['id']:n for n in projected['graph']['nodes']}
    witness=nodes[obligation.recommendation.id]['data']
    assert witness['quote']==obligation.recommendation.quote
    assert witness['start']==obligation.recommendation.start
    assert witness['end']==obligation.recommendation.end
    assert row['assessment']==assessment.to_dict()
    assert row['clinical_state']=='inactive_research'
    assert row['authorizes_closure'] is False
    assert projected['inactive'] is True
    assert projected['whole_care_pathway_complete'] is False
    assert projected['clinical_use_authorized'] is False
    # Public pipeline retains the real T06 unknown deadline; no extraction claim.
    assert rows(analyse(data))[0]['deadline']['due_at'] is None


def test_t08_independent_failed_build_preserves_last_snapshot():
    from src.clinloop_engine.research_pipeline import ResearchSession
    session=ResearchSession();first=analyse()
    assert session.publish(session.begin(SOURCE,'p'),first)
    session.begin(SOURCE,'p')
    invalid=bundle();changed=deepcopy(invalid['entry'][0])
    changed['resource']['invalid_collision']='different bytes same identity'
    invalid['entry'].append(changed)
    with pytest.raises(ValueError):
        analyse(invalid)
    assert session.current is first
    assert session.current.to_dict()==first.to_dict()


def test_t08_independent_stale_same_patient_response_rejected():
    from src.clinloop_engine.research_pipeline import ResearchSession
    session=ResearchSession();old=session.begin(SOURCE,'p')
    old_result=analyse();current=session.begin(SOURCE,'p')
    new_result=analyse(bundle('only_a'))
    assert session.publish(current,new_result)
    assert session.publish(old,old_result) is False
    assert session.current is new_result


def test_t08_independent_patient_switch_rejects_stale_response():
    from src.clinloop_engine.research_pipeline import ResearchSession
    session=ResearchSession();old=session.begin(SOURCE,'p');old_result=analyse()
    assert session.publish(old,old_result)
    new=session.begin(SOURCE,'q')
    assert session.current is None
    assert session.publish(old,old_result) is False
    assert session.publish(new,old_result) is False
    assert session.current is None


def test_t08_independent_cross_session_ticket_rejected():
    from src.clinloop_engine.research_pipeline import ResearchSession
    left,right=ResearchSession(),ResearchSession()
    ticket=left.begin(SOURCE,'p');right.begin(SOURCE,'p')
    assert right.publish(ticket,analyse()) is False
    assert left.current is None and right.current is None


def test_t08_independent_cross_partition_graph_rejected():
    data=analyse().to_dict()
    data['graph']['nodes'][0]['patient_identity']='foreign-patient'
    rehash(data)
    with pytest.raises(GraphError):
        validate_graph(data)


def test_t08_independent_same_institution_two_patient_snapshots():
    data=bundle()
    def rename(node):
        if isinstance(node,dict):
            for key,value in list(node.items()):
                if key=='reference' and value=='Patient/p':node[key]='Patient/q'
                else:rename(value)
            if node.get('resourceType')=='Patient' and node.get('id')=='p':node['id']='q'
        elif isinstance(node,list):
            for item in node:rename(item)
    rename(data)
    left,right=analyse().to_dict(),analyse(data,patient='q').to_dict()
    assert left['patient_identity']!=right['patient_identity']
    assert {r['obligation_id'] for r in left['detector']['rows']}.isdisjoint({r['obligation_id'] for r in right['detector']['rows']})
    assert right['detector']['rows'][0]['status']=='supported'
    for out in (left,right):
        assert all(n['patient_identity']==out['patient_identity'] for n in out['graph']['nodes'])


def test_t08_independent_all_supplied_source_witnesses_preserved():
    from src.clinloop_engine.coverage_context import canonical_json
    data=bundle();out=analyse(data).to_dict()
    originals={canonical_json(n['data']['original_resource']) for n in out['graph']['nodes'] if n['kind']=='SourceResource' and 'original_resource' in n['data']}
    assert originals=={canonical_json(e['resource']) for e in data['entry']}
    for row in out['detector']['rows']:
        assert row['assessment']['recommendation']['revision_id']==row['report_revision']
        for decision in row['assessment']['decisions']:
            assert decision['candidate_reference'].endswith('/_history/1')
            assert decision['supporting_evidence']
            assert all(f['resource_sha256'] for f in decision['facts'])


def test_t08_independent_unknown_group_retains_cardinality():
    out=analyse(bundle('unknown_group')).to_dict()
    nodes={n['id']:n for n in out['graph']['nodes']}
    groups=[n for n in nodes.values() if n['kind']=='TargetGroup']
    assert groups
    assert not [n for n in nodes.values() if n['kind']=='FindingMention']
    for group in groups:
        assert group['data']['assignment']=='unresolved'
        assert group['data']['members']==[]
        cardinality=nodes[group['data']['cardinality']['record_id']]['data']
        assert cardinality=={'exact':None,'minimum':2}
    assert out['detector']['rows'][0]['status']=='unresolved'
