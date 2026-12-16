"""Task-local raw synthetic T08 integration counts, not formal T12 accuracy."""
from __future__ import annotations
import argparse,importlib.util,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.research_graph import read_snapshot,validate_graph

def evaluate(output: Path) -> dict:
    """Measure unique frozen E2E packets; family/property tests reported apart."""
    spec=importlib.util.spec_from_file_location('t08_source_packets',ROOT/'tests/t07_cases.py');packets=importlib.util.module_from_spec(spec);spec.loader.exec_module(packets)
    path=ROOT/'tests/fixtures/t08_graph_reference.json';reference=json.loads(path.read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='6e6fc923607f8a7c8db286f6166a4a864df4aa74ee1406f7f9010d71ecc6a91e'
    cases={}
    for case in reference['cases']:
        if 'status' in case['expected']:cases.setdefault(case['variant'],case)
    results=[];counts={k:0 for k in ['expected_findings','emitted_findings','expected_obligations','emitted_obligations','lost_instances','duplicate_instances','incorrect_relationships','cross_partition_relationship_errors','unsupported_completion_indications','coverage_state_mismatches','missing_source_witnesses','deadline_preservation_failures','serialization_failures','processing_failures','deterministic_replay_failures','unavailable_processing']}
    examples={}
    for variant,case in cases.items():
        source_variant={'final_without_sampling':'final_supported','no_evidence':'one_procedure_both'}.get(variant,variant)
        bundle=packets.make_case(source_variant)[2]
        if variant in {'final_without_sampling','no_evidence'}:bundle['entry']=[e for e in bundle['entry'] if e['resource']['resourceType']!='Procedure']
        expected_findings=0 if variant=='unknown_group' else 2
        counts['expected_findings']+=expected_findings;counts['expected_obligations']+=1
        try:
            snapshot=analyse_snapshot(bundle,packets.SOURCE,'p',as_of=packets.AS_OF);data=snapshot.to_dict();rows=data['detector']['rows']
            findings=[f['id'] for r in data['extraction']['reports'] for f in r['findings']];obligations=[r['obligation_id'] for r in rows]
            counts['emitted_findings']+=len(findings);counts['emitted_obligations']+=len(obligations)
            counts['lost_instances']+=max(0,expected_findings-len(findings))+max(0,1-len(obligations))
            counts['duplicate_instances']+=len(findings)-len(set(findings))+len(obligations)-len(set(obligations))
            counts['coverage_state_mismatches']+=int(len(rows)!=1 or rows[0]['status']!=case['expected']['status'])
            counts['cross_partition_relationship_errors']+=sum(n['source_namespace']!=data['source_namespace'] or n['patient_identity']!=data['patient_identity'] for n in data['graph']['nodes'])
            counts['unsupported_completion_indications']+=int(any(data[k] is not False for k in ['authorizes_closure','clinical_use_authorized','whole_care_pathway_complete']))
            try:validate_graph(data)
            except ValueError:counts['incorrect_relationships']+=1
            try:counts['serialization_failures']+=int(read_snapshot(snapshot.dumps())!=data)
            except ValueError:counts['serialization_failures']+=1
            counts['deterministic_replay_failures']+=int(analyse_snapshot(bundle,packets.SOURCE,'p',as_of=packets.AS_OF).dumps()!=snapshot.dumps())
            for row in rows:
                counts['deadline_preservation_failures']+=int(row['deadline']['due_at'] is not None or row['deadline']['basis']!='unresolved')
                for decision in row['assessment']['decisions']:
                    counts['missing_source_witnesses']+=int(not decision['supporting_evidence'])
                    if decision['status'] in {'supported','partial'}:counts['missing_source_witnesses']+=int(not decision['facts'])
            results.append({'case_id':case['id'],'variant':variant,'expected_findings':expected_findings,'emitted_findings':len(findings),'expected_obligations':1,'emitted_obligations':len(obligations),'expected_status':case['expected']['status'],'status':rows[0]['status'] if rows else None,'snapshot_id':data['snapshot_id'],'nodes':len(data['graph']['nodes']),'relationships':len(data['graph']['relationships'])})
            if variant in {'one_procedure_both','only_a','generic_biopsy','two_procedures_a','unknown_group','amended_conflict'}:examples[variant]=data
        except (ValueError,TypeError,KeyError):counts['processing_failures']+=1;results.append({'case_id':case['id'],'processing':'failed'})
    summary={'unit':'unique frozen end-to-end source packet; repeated family aliases collapsed','cases_executed':len(cases),'counts':counts,'results':results,'reference_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'limitations':'Subset has explicit frozen status. 30 full families use E2E plus separate properties/component tests; this is not T12 or clinical accuracy. Missing source witnesses checks availability and graph invariants, not independently adjudicated clinical truth.'}
    output.mkdir(parents=True,exist_ok=True);(output/'t08-synthetic-counts.json').write_text(json.dumps(summary,indent=2));(output/'t08-examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2));return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
    print(json.dumps(evaluate(args.output_dir)['counts'],indent=2))
