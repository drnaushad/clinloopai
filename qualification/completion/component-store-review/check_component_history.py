"""Frozen final-cycle history safety: preserve components or refuse regrouping."""
from pathlib import Path
import importlib.util,sys,os,tempfile,json
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parents[2]))
spec=importlib.util.spec_from_file_location('frozen_component_review_test',D/'test_frozen_component_archive.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
if os.environ.get('COMPONENT_REVIEW_API'):t.PATH=Path(os.environ['COMPONENT_REVIEW_API'])
m=t.api();out=[];original_limit=m.planner.MAX_REPORTS_PER_COMPONENT
try:
    m.planner.MAX_REPORTS_PER_COMPONENT=1
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)/'archive';head=t.build(m,root,t.resources(2));a=t.archive(m,root);items=a.summary(limit=100)['items'];item=items[0]
        before=a.evidence(item['obligation_id'],snapshot_id=item['latest_snapshot_id'])
        t.build(m,root,t.resources(3),expected=head)
        after=a.evidence(item['obligation_id'],snapshot_id=item['latest_snapshot_id'])
        out.append({'case':'allowed-append-retains-prior-evidence-exact','passed':before==after and {i['obligation_id'] for i in items}<={i['obligation_id'] for i in a.summary(limit=100)['items']}})
    m.planner.MAX_REPORTS_PER_COMPONENT=original_limit
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)/'archive';head=t.build(m,root,t.resources(2));a=t.archive(m,root);before=a.summary()
        try:t.build(m,root,t.resources(3),expected=head);refused=False
        except ValueError:refused=True
        out.append({'case':'partial-component-regrouping-refused','passed':refused and (root/'HEAD').read_text().strip()==head and a.summary()==before})
finally:m.planner.MAX_REPORTS_PER_COMPONENT=original_limit
print(json.dumps(out));assert all(r['passed'] for r in out)
