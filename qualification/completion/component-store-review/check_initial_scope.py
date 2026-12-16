"""Independent frozen full-text initial-only qualification probes, no clinical records."""
from pathlib import Path
import importlib.util,sys,os,tempfile,json
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parents[2]))
spec=importlib.util.spec_from_file_location('frozen_component_review_test',D/'test_frozen_component_archive.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
if os.environ.get('COMPONENT_REVIEW_API'):t.PATH=Path(os.environ['COMPONENT_REVIEW_API'])
m=t.api();out=[]
for extra in [' Biopsy is done.',' Sampled.',' Biopsy confirmed.',' 생검 시행함.',' Unclassified mixed narrative.']:
    rows=t.resources(1);rows[1]['conclusion']+=extra
    with tempfile.TemporaryDirectory() as directory:
        try:t.build(m,Path(directory)/'archive',rows);refused=False
        except ValueError:refused=True
    out.append({'synthetic_extra':extra,'refused':refused,'expected_refusal':True})
print(json.dumps(out,ensure_ascii=False));assert all(r['refused'] for r in out)
