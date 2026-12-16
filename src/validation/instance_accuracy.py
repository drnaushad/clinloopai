"""Inactive schema-v2 all-eligible instance evaluation, not clinical decisions.

Relationships and reference truth must be independently verified by the caller.
Exact identifiers/grounding declarations are not authentication or medical truth.
Legacy schema-v1 scoring remains untouched. No model or clinical store is called.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from itertools import combinations
import hashlib
import json
import math
import random
import networkx as nx

IDENTITY = ('rule', 'source', 'patient', 'finding', 'action', 'episode', 'milestone')
QUALIFIERS = ('recommendation', 'rule_version')
STATES = ('accepted', 'review_required', 'refused', 'failed', 'unavailable', 'unrun')
COVERAGE = {'supported', 'partial', 'unresolved', 'unsupported', 'rejected', 'conflicting'}
REQUIRED = set(IDENTITY) | {'id', 'grounded', 'coverage', 'closed', 'deadline', 'workflow'}
COUNTS = ('duplicates', 'incorrect_linkage', 'false_closure', 'unsupported_closure',
          'partial_coverage', 'deadline_errors', 'grounding_errors', 'abstention',
          'coverage_errors', 'workflow_errors', 'ambiguous_predictions',
          'unresolved_identity', 'rejected_proposals', 'unassessed_reference_states')
ERROR = 'Evaluation packet requires review'


def ratio(n, d):
    return n / d if d else None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _instant(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(ERROR)
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(ERROR)
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        raise ValueError(ERROR) from None


def _item(value):
    if not isinstance(value, dict) or not REQUIRED <= set(value) or set(value) - REQUIRED - set(QUALIFIERS):
        raise ValueError(ERROR)
    result = deepcopy(value)
    if not _text(result['id']) or any(v is not None and not _text(v) for v in (result[k] for k in (*IDENTITY, *QUALIFIERS) if k in result)):
        raise ValueError(ERROR)
    if not _text(result['rule']) or type(result['grounded']) is not bool or type(result['closed']) is not bool or not isinstance(result['coverage'],str) or result['coverage'] not in COVERAGE:
        raise ValueError(ERROR)
    if result['workflow'] is not None and not _text(result['workflow']):
        raise ValueError(ERROR)
    for key in QUALIFIERS:
        result.setdefault(key, None)
    result['deadline'] = _instant(result['deadline'])
    return result


def _known(item):
    return all(_text(item[k]) for k in IDENTITY)


def _same(a, b):
    return _known(a) and _known(b) and all(a[k] == b[k] for k in IDENTITY) and all(a.get(k) == b.get(k) for k in QUALIFIERS)


def _matching(refs, preds):
    """Exact equivalence forms disjoint complete bipartite components.

    For a component K(m,n), every edge belongs to an optimal matching of size
    min(m,n); only K(1,1) has an edge present in every optimal matching. This
    avoids arbitrary tie-breaking and repeated whole-graph matching searches.
    The completeness guard prevents this proof being reused for fuzzy edges.
    """
    graph = nx.Graph()
    for r in refs:
        for p in preds:
            if p['grounded'] and _same(r, p):
                graph.add_edge(('reference', r['id']), ('prediction', p['id']))
    forced = []; ambiguous = []; maximum = 0
    for nodes in nx.connected_components(graph):
        left = sorted(node[1] for node in nodes if node[0]=='reference')
        right = sorted(node[1] for node in nodes if node[0]=='prediction')
        if graph.subgraph(nodes).number_of_edges() != len(left)*len(right):
            raise ValueError(ERROR)
        maximum += min(len(left),len(right))
        edges = [(r,p) for r in left for p in right]
        (forced if len(left)==len(right)==1 else ambiguous).extend(edges)
    return sorted(forced), sorted(ambiguous), maximum


def _case(reference, prediction):
    refs = sorted(reference['instances'], key=lambda i: i['id'])
    accepted = prediction['status'] == 'accepted'
    proposals = sorted(prediction['instances'], key=lambda i: i['id'])
    outputs = proposals if accepted else []
    candidates = []; duplicate_ids = []; seen = set()
    for item in outputs:
        # Unknown identities cannot establish equivalence, even identical wording.
        key = _canonical({k:v for k,v in item.items() if k != 'id'}) if _known(item) else None
        if key is not None and key in seen:
            duplicate_ids.append(item['id'])
        else:
            candidates.append(item)
            if key is not None:
                seen.add(key)
    pairs, ambiguous, maximum = _matching(refs, candidates)
    rmap = {r['id']:r for r in refs}; assigned = {pid:rmap[rid] for rid,pid in pairs}
    ambiguous_predictions = {pid for _,pid in ambiguous}
    counts = dict.fromkeys(COUNTS, 0)
    counts.update(duplicates=len(duplicate_ids), partial_coverage=sum(p['coverage']=='partial' for p in outputs),
                  grounding_errors=sum(not p['grounded'] for p in outputs),
                  abstention=int(not accepted), rejected_proposals=len(proposals) if not accepted else 0,
                  ambiguous_predictions=len(ambiguous_predictions), unresolved_identity=sum(not _known(p) for p in outputs),
                  unassessed_reference_states=len(refs)-len(pairs))
    counts['incorrect_linkage'] = sum(bool(refs) and p['grounded'] and _known(p) and p['id'] not in duplicate_ids and p['id'] not in ambiguous_predictions and p['id'] not in assigned and not any(_same(r,p) for r in refs) for p in outputs)
    deadline_pairs = due_pairs = 0
    for pid, ref in assigned.items():
        pred = next(p for p in outputs if p['id']==pid)
        counts['coverage_errors'] += pred['coverage'] != ref['coverage']
        counts['workflow_errors'] += pred['workflow'] != ref['workflow']
        if ref['deadline'] is not None or pred['deadline'] is not None:
            deadline_pairs += 1
            counts['deadline_errors'] += pred['deadline'] != ref['deadline']
        due_pairs += ref['deadline'] is not None
    for pred in proposals:
        if not pred['closed']:
            continue
        ref = assigned.get(pred['id'])
        counts['false_closure'] += ref is not None and not ref['closed']
        counts['unsupported_closure'] += ref is None or not pred['grounded'] or pred['coverage'] != 'supported' or ref['coverage'] != 'supported'
    tp = len(pairs)
    return {'case_id':reference['id'], 'status':prediction['status'], 'language':reference['language'],
            'patient_group':reference.get('patient_group'), 'metrics':{'tp':tp,'fp':len(outputs)-tp,'fn':len(refs)-tp},
            'counts':counts, 'matches':[{'reference_id':r,'prediction_id':p} for r,p in pairs],
            'ambiguous_edges':[{'reference_id':r,'prediction_id':p} for r,p in ambiguous],
            'maximum_candidate_matching_size':maximum, 'duplicate_prediction_ids':duplicate_ids,
            'denominators':{'eligible_cases':1,'reference_instances':len(refs),'predicted_instances':len(outputs),
                'all_proposals':len(proposals),'closed_claims':sum(p['closed'] for p in proposals),
                'nonclosed_reference_instances':sum(not r['closed'] for r in refs),
                'matched_nonclosed_reference_instances':sum(not rmap[r]['closed'] for r,_ in pairs),
                'matched_instances':tp,'reference_partial_coverage':sum(r['coverage']=='partial' for r in refs),
                'reference_deadlines':sum(r['deadline'] is not None for r in refs),
                'matched_deadline_pairs':deadline_pairs,'unassessed_reference_deadlines':sum(r['deadline'] is not None for r in refs)-due_pairs}}


def _aggregate(cases):
    totals = {k:sum(c['metrics'][k] for c in cases) for k in ('tp','fp','fn')}
    tp, fp, fn = (totals[k] for k in ('tp','fp','fn'))
    metrics = {**totals,'precision':ratio(tp,tp+fp),'recall':ratio(tp,tp+fn),'f1':ratio(2*tp,2*tp+fp+fn)}
    counts = {k:sum(c['counts'][k] for c in cases) for k in COUNTS}
    keys = ('eligible_cases','reference_instances','predicted_instances','all_proposals','closed_claims',
            'nonclosed_reference_instances','matched_nonclosed_reference_instances','matched_instances',
            'reference_partial_coverage','reference_deadlines','matched_deadline_pairs','unassessed_reference_deadlines')
    denoms = {k:sum(c['denominators'][k] for c in cases) for k in keys}
    statuses = Counter(c['status'] for c in cases)
    processed = statuses['accepted'] + statuses['review_required']
    coverage = {s:statuses[s] for s in STATES}
    coverage.update(total=len(cases),processed=processed,rate=ratio(processed,len(cases)),accepted_rate=ratio(statuses['accepted'],len(cases)))
    rates = {'grounding_error_rate':ratio(counts['grounding_errors'],denoms['predicted_instances']),
             'false_closure_rate_all_nonclosed_references':ratio(counts['false_closure'],denoms['nonclosed_reference_instances']),
             'false_closure_rate_matched_nonclosed_references':ratio(counts['false_closure'],denoms['matched_nonclosed_reference_instances']),
             'unsupported_closure_rate_claims':ratio(counts['unsupported_closure'],denoms['closed_claims']),
             'coverage_error_rate_matched':ratio(counts['coverage_errors'],denoms['matched_instances']),
             'workflow_error_rate_matched':ratio(counts['workflow_errors'],denoms['matched_instances']),
             'deadline_error_rate_matched':ratio(counts['deadline_errors'],denoms['matched_deadline_pairs'])}
    return {'metrics':metrics,'counts':counts,'denominators':denoms,'processing_coverage':coverage,'rates':rates}


def _validate(reference_cases, predictions, eligible):
    if not isinstance(reference_cases,list) or not isinstance(predictions,dict) or not isinstance(eligible,(list,tuple)):
        raise ValueError(ERROR)
    if any(not _text(i) for i in eligible) or len(set(eligible))!=len(eligible):
        raise ValueError(ERROR)
    cases = deepcopy(reference_cases);seen=set(); ownership={}
    for case in cases:
        if not isinstance(case,dict) or not _text(case.get('id')) or case['id'] in seen or not isinstance(case.get('instances'),list) or not isinstance(case.get('language'),str) or case.get('language') not in {'en','ko','mixed','unspecified'}:
            raise ValueError(ERROR)
        seen.add(case['id']);case['instances']=[_item(i) for i in case['instances']]
        if len({i['id'] for i in case['instances']})!=len(case['instances']):raise ValueError(ERROR)
        group=case.get('patient_group')
        if group is not None and not _text(group):raise ValueError(ERROR)
        for item in case['instances']:
            if not item['grounded']:raise ValueError(ERROR)
            if group is not None and item['source'] is not None and item['patient'] is not None:
                patient=(item['source'],item['patient'])
                if patient in ownership and ownership[patient]!=group:raise ValueError(ERROR)
                ownership[patient]=group
    if seen!=set(eligible) or set(predictions)-seen:raise ValueError(ERROR)
    result={}
    for cid in sorted(seen):
        pred=predictions.get(cid,{'status':'unrun','instances':[]})
        if not isinstance(pred,dict) or set(pred)!={'status','instances'} or pred['status'] not in STATES or not isinstance(pred['instances'],list):raise ValueError(ERROR)
        items=[_item(i) for i in pred['instances']]
        if len({i['id'] for i in items})!=len(items):raise ValueError(ERROR)
        if len(items)>200:raise ValueError(ERROR)
        result[cid]={'status':pred['status'],'instances':items}
    if len(cases)>5000 or any(len(c['instances'])>200 for c in cases):raise ValueError(ERROR)
    return sorted(cases,key=lambda c:c['id']),result


def _macro(groups):
    result={}
    for metric in ('precision','recall','f1'):
        values=[g['metrics'][metric] for g in groups if g['metrics'][metric] is not None]
        result[metric]={'value':ratio(sum(values),len(values)),'defined_units':len(values),'undefined_units':len(groups)-len(values),'total_units':len(groups)}
    return result


def _interval(values, reps):
    defined=sorted(v for v in values if v is not None)
    result={'defined_replicates':len(defined),'undefined_replicates':reps-len(defined),'low':None,'high':None,'status':'unavailable'}
    if len(defined)==reps:
        result.update(status='available',low=defined[math.floor(.025*(reps-1))],high=defined[math.ceil(.975*(reps-1))])
    else:result['reason']='Some patient-cluster draws have undefined denominators; conditional interval refused'
    return result


def _cluster_draws(cases,reps,seed):
    groups=defaultdict(list)
    for c in cases:
        if not _text(c.get('patient_group')):return None
        groups[c['patient_group']].append(c['case_id'])
    if len(groups)<2:return None
    rng=random.Random(seed);keys=sorted(groups)
    return [[cid for _ in keys for cid in groups[rng.choice(keys)]] for _ in range(reps)]


def _intervals(cases,reps,seed):
    draws=_cluster_draws(cases,reps,seed)
    if draws is None:return {'status':'unavailable','reason':'Complete patient grouping and at least two declared clusters required; no identifiers invented'}
    index={c['case_id']:c for c in cases};values={k:[] for k in ('precision','recall','f1')}
    for draw in draws:
        m=_aggregate([index[cid] for cid in draw])['metrics']
        for k in values:values[k].append(m[k])
    intervals={k:_interval(v,reps) for k,v in values.items()}
    return {'status':'available' if any(v['status']=='available' for v in intervals.values()) else 'unavailable',
            'method':'95% whole-patient-cluster percentile bootstrap; all draws must be defined for each interval',
            'replicates':reps,'seed':seed,'patient_groups':len({c['patient_group'] for c in cases}),'metrics':intervals,
            'independence_verified':False,'limit':'Grouping declarations are not authentication; bounded synthetic intervals do not demonstrate clinical generalization'}


def evaluate(reference_cases,predictions,*,eligible_case_ids,reference_scope,mode='mocked',reps=200,seed=42):
    """Score a complete independently enumerated cohort; never invoke inference."""
    if not _text(reference_scope) or not isinstance(mode,str) or mode not in {'mocked','recorded_inference','rules_only'} or type(reps) is not int or not 1<=reps<=10000 or type(seed) is not int:raise ValueError(ERROR)
    refs,preds=_validate(reference_cases,predictions,eligible_case_ids)
    cases=[_case(r,preds[r['id']]) for r in refs]
    result={'schema_version':2,'definition':'forced exact source-patient-finding-action-episode-milestone matching v1',
            'reference_scope':reference_scope,'sampling_frame':'all_eligible','mode':mode,'inference_executed_by_evaluator':False,
            'provenance_verified':False,'clinical_accuracy_established':False,'clinical_use_authorized':False,
            'cohort_sha256':hashlib.sha256(_canonical(refs).encode()).hexdigest(),**_aggregate(cases),'cases':cases}
    result['by_language']={lang:_aggregate([c for c in cases if c['language']==lang]) for lang in sorted({c['language'] for c in cases})}
    rules=sorted({i['rule'] for r in refs for i in r['instances']}|{i['rule'] for p in preds.values() for i in p['instances']})
    result['by_rule']={rule:_aggregate([_case({**r,'instances':[i for i in r['instances'] if i['rule']==rule]},
        {**preds[r['id']],'instances':[i for i in preds[r['id']]['instances'] if i['rule']==rule]}) for r in refs]) for rule in rules}
    result['macro']={'case':_macro([_aggregate([c]) for c in cases]),'rule':_macro(list(result['by_rule'].values())),'language':_macro(list(result['by_language'].values()))}
    result['intervals']=_intervals(cases,reps,seed)
    return result


def paired_compare(reference_cases,arms,**kwargs):
    """Identical frozen reference cohort and identical bootstrap draws for each arm."""
    if not isinstance(arms,dict) or len(arms)<2 or any(not _text(k) for k in arms):raise ValueError(ERROR)
    results={name:evaluate(reference_cases,pred,**kwargs) for name,pred in sorted(arms.items())}
    first=next(iter(results.values()));draws=_cluster_draws(first['cases'],kwargs.get('reps',200),kwargs.get('seed',42));comparisons=[]
    for a,b in combinations(results,2):
        differences={k:results[b]['metrics'][k]-results[a]['metrics'][k] if results[a]['metrics'][k] is not None and results[b]['metrics'][k] is not None else None for k in ('precision','recall','f1')}
        ci={'status':'unavailable','reason':'Complete patient grouping and at least two declared clusters required'}
        if draws is not None:
            ia={c['case_id']:c for c in results[a]['cases']};ib={c['case_id']:c for c in results[b]['cases']};values={k:[] for k in differences}
            for draw in draws:
                ma=_aggregate([ia[c] for c in draw])['metrics'];mb=_aggregate([ib[c] for c in draw])['metrics']
                for k in values:values[k].append(mb[k]-ma[k] if ma[k] is not None and mb[k] is not None else None)
            ci={'status':'available' if any(all(v is not None for v in x) for x in values.values()) else 'unavailable','method':'paired whole-patient-cluster percentile bootstrap; B minus A','metrics':{k:_interval(v,len(draws)) for k,v in values.items()}}
        comparisons.append({'A':a,'B':b,'difference_B_minus_A':differences,'intervals':ci})
    return {'schema_version':2,'cohort_sha256':first['cohort_sha256'],'arms':results,'comparisons':comparisons,'clinical_use_authorized':False,'inference_executed_by_evaluator':False}


def from_obligation(obligation, assessment=None, *, verified_links=False, workflow=None):
    """Project actual T05/T07 contracts, without inventing biological identity.

    verified_links is an independent synthetic reference-packet declaration,
    never authenticated hospital provenance. Default unresolved links earn no
    matching credit. Research contracts can never assert clinical closure.
    """
    from ..clinloop_engine.obligation_instances import ObligationInstance
    from ..clinloop_engine.clinical_coverage import CoverageAssessment
    if type(obligation) is not ObligationInstance or type(verified_links) is not bool:
        raise ValueError(ERROR)
    if assessment is not None and (type(assessment) is not CoverageAssessment or assessment.obligation != obligation):
        raise ValueError(ERROR)
    episode = obligation.episode
    return _item({'id':obligation.id,'rule':obligation.rule_id,'rule_version':obligation.rule_version,
        'source':obligation.patient.namespace,'patient':obligation.patient.id,
        'finding':obligation.coverage.id if verified_links and obligation.coverage.mode=='all_explicit' else None,
        'action':obligation.action,'episode':episode.references[0].id if verified_links and episode.status=='source_asserted' else None,
        'milestone':obligation.milestone,'recommendation':obligation.recommendation.id,
        'grounded':True,'coverage':assessment.status if assessment is not None else 'unresolved',
        'closed':False,'deadline':obligation.deadline.due_at.isoformat() if obligation.deadline.due_at else None,
        'workflow':workflow})
