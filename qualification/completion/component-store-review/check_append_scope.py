"""Frozen final-cycle append-only resource immutability probes, synthetic source only."""
from pathlib import Path
from datetime import timedelta
import importlib.util,sys,os,tempfile,json,copy
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parents[2]))
spec=importlib.util.spec_from_file_location('frozen_component_review_test',D/'test_frozen_component_archive.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
if os.environ.get('COMPONENT_REVIEW_API'):t.PATH=Path(os.environ['COMPONENT_REVIEW_API'])
m=t.api();out=[]
for variant in ['omission','report-version','report-text','patient-version','asof-reversal']:
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)/'archive';head=t.build(m,root,t.resources(2));before=t.archive(m,root).summary();rows=t.resources(3);asof=t.AS_OF
        if variant=='omission':rows=t.resources(1)
        elif variant=='report-version':rows[1]['meta']['versionId']='revised-opaque'
        elif variant=='report-text':rows[1]['conclusion']=rows[1]['conclusion'].replace('3 mm','99 mm')
        elif variant=='patient-version':rows[0]['meta']['versionId']='changed-patient-version'
        else:asof=asof-timedelta(days=1)
        try:m.build_archive(root,rows,t.SOURCE,'synthetic-p',as_of=asof,expected_generation=head);refused=False
        except ValueError:refused=True
        unchanged=(root/'HEAD').read_text().strip()==head and t.archive(m,root).summary()==before
        out.append({'variant':variant,'refused':refused,'previous_head_and_summary_unchanged':unchanged,'expected':True})
print(json.dumps(out));assert all(r['refused'] and r['previous_head_and_summary_unchanged'] for r in out)
