"""Bounded current T08 graph. Each source report has its own recommendation."""
from pathlib import Path
import sys,json,time,resource
Q=Path(__file__).resolve().parent
R=Q.parents[1]
sys.path[:0]=[str(R),str(R/'tests')]
import t07_cases as t
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.research_graph import read_snapshot,GraphError
b=t.make_case('only_a')[2]
original=next(e['resource'] for e in b['entry'] if e['resource']['id']=='original')
data=[]
for n in (1,10,50):
    bundle={'resourceType':'Bundle','type':'collection','entry':[
        {'resource':dict(original,id=f'demo-{i}',result=[],basedOn=[])} for i in range(n)]}
    start=time.perf_counter()
    g=analyse_snapshot(bundle,t.SOURCE,'p',as_of=t.AS_OF)
    created=time.perf_counter()
    raw=g.dumps()
    try:
        rows=read_snapshot(raw)['detector']['rows']
        wire='accepted'
    except GraphError:
        assert len(raw.encode())>512000
        wire='refused_over_512000'
        rows=g.to_dict()['detector']['rows']
    read=time.perf_counter()
    assert len({x['obligation_id'] for x in rows})==len(rows)==n
    assert all(not r['authorizes_closure'] and not r['covered_mentions'] for r in rows)
    for row in rows:assert g.query_obligation(row['obligation_id'])==row
    data.append(dict(obligations=n,wire=wire,build_seconds=created-start,read_or_fallback_seconds=read-created,
                     all_queries_seconds=time.perf_counter()-read,bytes=len(raw.encode()),
                     peak_process_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
print(json.dumps(data,indent=2))
