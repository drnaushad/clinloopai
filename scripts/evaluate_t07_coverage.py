"""Task-local frozen synthetic coverage counts, not T12 or clinical accuracy."""
import argparse,importlib.util,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.clinloop_engine.coverage_context import CoverageContext,canonical_json,digest
from src.clinloop_engine.clinical_coverage import match_obligation
spec=importlib.util.spec_from_file_location('t07_evaluation_cases',ROOT/'tests/t07_cases.py');support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)


def evaluate():
    path=ROOT/'tests/fixtures/t07_coverage_reference.json';reference=json.loads(path.read_text());rows=[];outputs=[]
    totals={'expected_decisions':len(reference['cases']),'expected_supported':0,'correctly_supported':0,'incorrectly_supported':0,'supported_incorrectly_rejected_or_unresolved':0,'unnecessary_unresolved_or_conflicting':0,'expected_partial':0,'correct_partial':0,'observed_partial':0,'observed_unresolved':0,'observed_conflicting':0,'observed_rejected':0,'observed_unsupported':0,'status_mismatches':0,'covered_target_mismatches':0,'processing_failures':0,'provenance_failures_in_supported':0,'supported_fact_checks':0,'supported_span_checks':0}
    axes={'wrong_target':['r07','r08','r12','r13','r14','r30','r46','r47'],'wrong_patient':['r05','r37'],'wrong_source':['r06','r29'],'wrong_episode':['r09','r11','r21','r38'],'wrong_milestone':['r15','r16','r17','r18','r19','r44']};axis_counts={key:{'case_ids':ids,'denominator':0,'incorrectly_supported':0} for key,ids in axes.items()}
    for case in reference['cases']:
        expected=case['expected_status'];totals['expected_supported']+=expected=='supported';totals['expected_partial']+=expected=='partial'
        for key,families in axes.items():axis_counts[key]['denominator']+=case['id'] in families
        try:
            o,c,b,labels=support.make_case(case['variant'],case['required_milestone']);ctx=CoverageContext.from_fhir(b,support.SOURCE);r=match_obligation(o,c,ctx,as_of=support.AS_OF)
        except Exception as error:
            totals['processing_failures']+=1;rows.append({'id':case['id'],'processing_failure':type(error).__name__});continue
        actual=r.status;covered={key for key,m in labels.items() if m.id in r.covered_mentions};correct_covered=covered==set(case['expected_covered_targets'])
        totals['correctly_supported']+=expected=='supported' and actual=='supported' and correct_covered
        false_support=actual=='supported' and (expected!='supported' or not correct_covered)
        totals['incorrectly_supported']+=false_support;totals['supported_incorrectly_rejected_or_unresolved']+=expected=='supported' and actual!='supported';totals['unnecessary_unresolved_or_conflicting']+=expected=='supported' and actual in {'unresolved','conflicting'}
        totals['correct_partial']+=expected==actual=='partial' and correct_covered
        if actual!='supported':totals['observed_'+actual]+=1
        totals['status_mismatches']+=actual!=expected;totals['covered_target_mismatches']+=not correct_covered
        for key,families in axes.items():axis_counts[key]['incorrectly_supported']+=false_support and case['id'] in families
        if actual=='supported':
            for d in r.decisions:
                if d.status not in {'supported','partial'}:continue
                if not d.facts:totals['provenance_failures_in_supported']+=1
                for f in d.facts:
                    totals['supported_fact_checks']+=1
                    resource=ctx.resolve(f.reference.reference)
                    if not f.reference.version or f.resource_sha256!=digest(canonical_json(resource)):totals['provenance_failures_in_supported']+=1
                for s in d.supporting_evidence:
                    totals['supported_span_checks']+=1
                    if s.quote!=s.revision.original_text[s.start:s.end]:totals['provenance_failures_in_supported']+=1
        rows.append({'id':case['id'],'family':case['family'],'expected':expected,'actual':actual,'covered_target_labels':sorted(covered),'candidate_decisions':len(r.decisions),'reasons':r.reasons});outputs.append({'id':case['id'],'decision':r.to_dict()})
    return {'scope':'48 independently specified synthetic assessments only; no clinical accuracy, sensitivity, patient-safety certification or hospital readiness. T12 remains pending.','reference_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'counts':totals,'error_axes':axis_counts,'unexecuted':0,'cases':rows},outputs


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args();report,outputs=evaluate();args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/'t07-synthetic-counts.json').write_text(json.dumps(report,indent=2)+'\n');(args.output_dir/'t07-decisions.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'counts':report['counts'],'axes':report['error_axes']},indent=2))
    if report['counts']['processing_failures'] or report['counts']['status_mismatches'] or report['counts']['covered_target_mismatches']:raise SystemExit(1)
if __name__=='__main__':main()
