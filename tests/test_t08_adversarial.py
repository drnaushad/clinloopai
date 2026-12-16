"""Independent T08 semantic corruption regressions; checksum validity is not integrity.

These component-boundary tests start with the real T06->T07 pipeline and refresh
only the envelope checksum after a semantic defect, so guards cannot pass merely
by rejecting every changed byte. No caller-provided clinical truth is introduced.
"""
from copy import deepcopy
import json
import pytest
from t07_cases import make_case, SOURCE, AS_OF
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.research_graph import GraphError, read_snapshot
from src.clinloop_engine.coverage_context import canonical_json, digest


def packet(variant='only_a'):
    return analyse_snapshot(make_case(variant)[2], SOURCE, 'p', as_of=AS_OF).to_dict()


def reject(data):
    data['snapshot_id'] = digest(canonical_json({k:v for k,v in data.items() if k!='snapshot_id'}))
    with pytest.raises(GraphError):
        read_snapshot(json.dumps(data))


def test_adversarial_missing_milestone_relationship_rejected():
    data=packet()
    data['graph']['relationships']=[e for e in data['graph']['relationships'] if e['kind']!='milestone_coverage']
    reject(data)


def test_adversarial_dangling_typed_record_reference_rejected():
    data=packet()
    # FindingMention.anatomy remains a serialized reference after its node and
    # edge disappear. All surviving explicit edge participants remain present.
    victim=next(n['id'] for n in data['graph']['nodes'] if n['kind']=='Anatomy')
    data['graph']['nodes']=[n for n in data['graph']['nodes'] if n['id']!=victim]
    data['graph']['relationships']=[e for e in data['graph']['relationships'] if all(p['node_id']!=victim for p in e['participants'])]
    reject(data)


def test_adversarial_missing_required_membership_not_accepted():
    data=packet()
    row=data['detector']['rows'][0]
    assert len(row['required_mentions'])==2 and len(row['missing_mentions'])==1
    missing=row['missing_mentions'][0]
    # All three views agree with each other, but contradict the unchanged T05
    # CoverageRequirement/TargetGroup requiring A AND B.
    for r in [row,data['browser']['rows'][0]]+[n['data']['row'] for n in data['graph']['nodes'] if n['kind']=='Assessment']:
        r['required_mentions']=[x for x in r['required_mentions'] if x!=missing]
        r['finding_ids']=[x for x in r['finding_ids'] if x!=missing]
        r['missing_mentions']=[]
        r['assessment']['missing_mentions']=[]
    for e in data['graph']['relationships']:
        if e['kind']=='milestone_coverage':
            e['participants']=[p for p in e['participants'] if not(p['node_id']==missing and p['role'] in {'required','missing'})]
    reject(data)


def test_adversarial_embedded_patient_identity_mismatch_rejected():
    data=packet()
    node=next(n for n in data['graph']['nodes'] if n['kind']=='PatientIdentity')
    node['data']['local_id']='different-patient'
    # Outer graph labels remain patient p; inner typed identity no longer does.
    reject(data)


def test_adversarial_decision_graph_loss_rejected():
    data=packet()
    victims={n['id'] for n in data['graph']['nodes'] if n['kind']=='Decision'}
    assert victims
    data['graph']['nodes']=[n for n in data['graph']['nodes'] if n['id'] not in victims]
    data['graph']['relationships']=[e for e in data['graph']['relationships'] if e['kind']!='candidate_witness']
    for e in data['graph']['relationships']:
        e['participants']=[p for p in e['participants'] if p['node_id'] not in victims]
    # Nested assessments retain decisions, while graph lost every candidate and
    # supporting-witness link. The validator must compare both representations.
    reject(data)
