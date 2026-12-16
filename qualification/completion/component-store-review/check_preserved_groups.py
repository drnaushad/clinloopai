"""Parent-approved final scope: append new groups while retaining exact prior groups."""
from pathlib import Path
import importlib.util,sys,os,tempfile,json
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parents[2]))
spec=importlib.util.spec_from_file_location('frozen_component_review_test',D/'test_frozen_component_archive.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
if os.environ.get('COMPONENT_REVIEW_API'):t.PATH=Path(os.environ['COMPONENT_REVIEW_API'])
m=t.api();out=[]
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)/'archive';head=t.build(m,root,t.resources(2));a=t.archive(m,root);items=a.summary(limit=100)['items'];item=items[0]
    before=a.evidence(item['obligation_id'],snapshot_id=item['latest_snapshot_id']);_,old=t.manifest(root)
    tuple_of=lambda c:(c['source_sha256'],c['snapshot_id'],c['snapshot_sha256'])
    old_components={tuple_of(c) for c in old['components']}
    try:
        t.build(m,root,t.resources(3),expected=head);_,new=t.manifest(root)
        retained=old_components<={tuple_of(c) for c in new['components']}
        try:exact_evidence=a.evidence(item['obligation_id'],snapshot_id=item['latest_snapshot_id'])==before
        except ValueError:exact_evidence=False
        retained_ids={i['obligation_id'] for i in items}<={i['obligation_id'] for i in a.summary(limit=100)['items']}
        source_membership=all(c.get('source_file')==c['directory']+'/source.json' and c['source_file'] in new['files'] for c in new['components'])
        out.append({'case':'default25-old2-plus-new1-preserves-old-group','passed':retained and exact_evidence and retained_ids and source_membership,'component_tuples_preserved':retained,'old_snapshot_evidence_exact':exact_evidence,'old_ids_preserved':retained_ids,'canonical_source_membership':source_membership})
    except ValueError:out.append({'case':'default25-old2-plus-new1-preserves-old-group','passed':False,'reason':'valid additivegroup append refused'})
print(json.dumps(out));assert all(r['passed'] for r in out)
