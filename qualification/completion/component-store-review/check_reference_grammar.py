"""Bounded manual review probes within malformed-reference contract; no clinical data."""
from pathlib import Path
import importlib.util,sys,os,tempfile,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]))
spec=importlib.util.spec_from_file_location('frozen_component_review_test',D/'test_frozen_component_archive.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
if os.environ.get('COMPONENT_REVIEW_API'):t.PATH=Path(os.environ['COMPONENT_REVIEW_API'])
m=t.api();results=[]
for token in ['Encounter/','BodyStructure/','UnknownType/','Encounter/legal-id.']:
    rows=t.resources(1);rows[1]['conclusion']+=' '+token
    with tempfile.TemporaryDirectory() as directory:
        try:t.build(m,Path(directory)/'archive',rows);refused=False
        except ValueError:refused=True
    results.append({'token':token,'refused':refused})
print(json.dumps(results));assert all(r['refused'] for r in results)
