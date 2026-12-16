"""Raw counts against frozen synthetic T06 annotations; not clinical accuracy.

This is a task-local challenge check, not the T12 evaluation architecture. The
reference digest is recorded; no labels or historical benchmarks are changed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.clinloop_engine.breast_extraction import extract_report
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity


def evaluate(reference, extractor=extract_report):
    source=SourceIdentity('synthetic-t06-evaluation','ehr')
    counts={k:0 for k in ('reports','expected_mentions','extracted_mentions','matched_mentions','missed_mentions','extra_mentions','incorrect_anatomy_laterality','incorrect_assertion','incorrect_measurements','incorrect_birads','expected_actions','extracted_actions','expected_recommendations','extracted_recommendations','missed_actions','extra_actions','incorrect_action_assertion_or_type','incorrect_recommendation_linkage','span_checks','span_failures','expected_unresolved_group_cardinality','extracted_unresolved_group_cardinality','processing_failures','action_target_abstentions','correctly_distinguished_current_target_mentions','missed_current_target_mentions','extra_current_target_mentions','unknown_physical_target_reports')}
    outputs=[];details=[];pairs={}
    def anchor(text,e):
        start=-1
        for _ in range(e.get('occurrence',0)+1):start=text.index(e['quote'],start+1)
        return start,start+len(e['quote'])
    def aligned(ev,text,e):
        a,b=anchor(text,e);return ev.start<=a and ev.end>=b
    for case in reference['cases']:
        counts['reports']+=1;counts['expected_mentions']+=len(case['mentions']);counts['expected_actions']+=len(case['actions'])
        counts['expected_recommendations']+=sum(a['assertion'] in {'recommended','conditional','uncertain'} for a in case['actions'])
        counts['expected_unresolved_group_cardinality']+=sum(g['exact'] is None for g in case['groups'])
        patient=PatientIdentity(source,'p');revision=DocumentRevision(DocumentIdentity(SourceReference(patient,'Report/'+case['id'].replace('_','-'))),case.get('revision','1'),case['text'])
        try:result=extractor(revision);output=result.to_dict()
        except Exception as error:
            counts['processing_failures']+=1;details.append({'id':case['id'],'processing_error_type':type(error).__name__});continue
        outputs.append({'id':case['id'],'output':output})
        counts['extracted_mentions']+=len(result.findings);counts['extracted_actions']+=len(result.actions);counts['extracted_recommendations']+=len(result.recommendations)
        counts['extracted_unresolved_group_cardinality']+=sum(g.cardinality.exact is None for g in result.groups)
        mapped={};used=set();case_errors={}
        for e in case['mentions']:
            matches=[f for f in result.findings if aligned(f.mention.evidence,case['text'],e)]
            if len(matches)!=1:counts['missed_mentions']+=1;continue
            f=matches[0];used.add(f.mention.id);mapped[anchor(case['text'],e)]=f.mention.id;counts['matched_mentions']+=1
            counts['incorrect_anatomy_laterality']+=f.mention.anatomy.laterality!=e['laterality']
            counts['incorrect_assertion']+=f.mention.assertion!=e['assertion']
            counts['incorrect_measurements']+=sorted((m.value,m.unit) for m in f.mention.measurements)!=sorted((m['value'],m['unit']) for m in e['measurements'])
            counts['incorrect_birads']+=(f.birads.value if f.birads else None)!=e.get('birads')
        counts['extra_mentions']+=len(result.findings)-len(used)
        used_actions=set()
        for e in case['actions']:
            matches=[(i,a) for i,a in enumerate(result.actions) if aligned(a.evidence,case['text'],e)]
            if len(matches)!=1:counts['missed_actions']+=1;continue
            i,a=matches[0];used_actions.add(i)
            counts['incorrect_action_assertion_or_type']+=(a.action,a.assertion)!=(e['action'],e['assertion'])
            expected={mapped.get(anchor(case['text'],target)) for target in e['finding_quotes']}
            if set(a.finding_ids)!=expected:counts['incorrect_recommendation_linkage']+=1
        counts['extra_actions']+=len(result.actions)-len(used_actions)
        spans=[f.mention.evidence for f in result.findings]+[m.evidence for f in result.findings for m in f.mention.measurements]+[f.birads.evidence for f in result.findings if f.birads]+[s for f in result.findings for s in (f.clock,f.quadrant) if s]+[l.evidence for f in result.findings for l in f.mention.links if l.evidence]+[a.evidence for a in result.actions]+[g.evidence for g in result.groups]+[a.evidence for a in result.report_assessments]
        counts['span_checks']+=len(spans);counts['span_failures']+=sum(s.revision.id!=revision.id or s.quote!=case['text'][s.start:s.end] for s in spans)
        counts['action_target_abstentions']+=sum(not a.finding_ids for a in result.actions)
        if case['physical_target_count'] is None:counts['unknown_physical_target_reports']+=1
        else:
            expected_current=[e for e in case['mentions'] if e['assertion']=='present'];correct=sum(anchor(case['text'],e) in mapped for e in expected_current)
            counts['correctly_distinguished_current_target_mentions']+=correct
            counts['missed_current_target_mentions']+=len(expected_current)-correct
            counts['extra_current_target_mentions']+=max(0,sum(f.mention.assertion=='present' for f in result.findings)-correct)
        signature={'findings':[(f.mention.assertion,f.mention.anatomy.laterality,sorted((m.value,m.unit) for m in f.mention.measurements),f.birads.value if f.birads else None) for f in result.findings],
            'actions':[(a.action,a.assertion,len(a.finding_ids),a.group_id is not None) for a in result.actions],
            'groups':sorted((g.cardinality.exact or 0,g.cardinality.minimum or 0,g.assignment,len(g.members)) for g in result.groups),
            'report_assessments':[a.value for a in result.report_assessments]}
        pairs.setdefault(case['pair_id'],[]).append(signature)
        details.append({'id':case['id'],'mentions':len(result.findings),'actions':len(result.actions),'recommendations':len(result.recommendations),'target_assignment_abstentions':sum(not a.finding_ids for a in result.actions),'issues':list(result.issues),'physical_target_identity':'not_inferred'})
    parity={'pairs':len(pairs),'comparable_pairs':sum(len(v)==2 for v in pairs.values()),'matched_pairs':sum(len(v)==2 and v[0]==v[1] for v in pairs.values())}
    return {'scope':'Frozen synthetic statements only; no clinical sensitivity, recall, precision or hospital readiness claim. Physical biological identity not inferred. T12 pending.', 'counts':counts,'bilingual_parity':parity,'cases':details},outputs


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    path=ROOT/'tests/fixtures/r018_target_extraction_v1.json';report,outputs=evaluate(json.loads(path.read_text()))
    report['reference_sha256']=hashlib.sha256(path.read_bytes()).hexdigest();a.output_dir.mkdir(exist_ok=True,parents=True)
    (a.output_dir/'t06-synthetic-counts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (a.output_dir/'t06-structured-outputs.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'counts':report['counts'],'parity':report['bilingual_parity']},indent=2))
    if report['counts']['processing_failures']:raise SystemExit(1)

if __name__=='__main__':main()
