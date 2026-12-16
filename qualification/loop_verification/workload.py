"""Run in each checkout separately to avoid module reuse."""
from pathlib import Path
import json,sys,runpy
root=Path.cwd()
sys.path[:0]=[str(root),str(root/'tests')]
tests=runpy.run_path(str(Path(__file__).resolve().parents[2]/'tests/test_sampling_followup_counterexamples.py'))
counts={}
for i,(text,pos) in enumerate(tests['CASES']):
    lang='en' if i<12 else 'ko'
    group=counts.setdefault(lang,dict(tp=0,fp=0,tn=0,fn=0,review=0))
    supported=tests['assess'](text=text).status=='supported'
    group['review']+=int(not supported)
    group[('t' if supported==pos else 'f')+('p' if supported else 'n')]+=1
print(json.dumps(counts))
